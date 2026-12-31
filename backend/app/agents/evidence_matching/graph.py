"""
Stage 2: VERIFY — Đối chiếu yêu cầu HSMT với năng lực DN.

Sub-graph: index_capabilities → match_evidence → calculate_win
Input: requirements, company_id, tender info
Output: matching_results, matching_summary, win_probability
"""
import json
import logging
import time
from typing import TypedDict

from langgraph.graph import StateGraph, END

from app.agents.shared.capability_indexer import index_capabilities, retrieve_evidence
from app.agents.shared.llm_client import call_llm_json
from app.core.normalize import conclusion_is_pass, conclusion_is_fail

logger = logging.getLogger(__name__)


class VerifyState(TypedDict, total=False):
    # Input
    requirements: list[dict]
    company_id: str
    tender_title: str
    tender_code: str
    estimated_value: int
    procuring_entity: str
    capabilities: dict
    # Output
    capability_collection: str
    matching_results: list[dict]
    matching_summary: dict
    win_probability: dict
    # Meta
    errors: list[str]
    node_timings: dict


def node_index_capabilities(state: VerifyState) -> dict:
    """Embed company capabilities → Qdrant."""
    logger.info(f"[verify/index_capabilities] company={state['company_id']}")
    t0 = time.time()
    collection = index_capabilities(state["company_id"], state["capabilities"])
    return {
        "capability_collection": collection,
        "node_timings": {**state.get("node_timings", {}), "index_capabilities": round(time.time() - t0, 1)},
    }


def node_match_evidence(state: VerifyState) -> dict:
    """For each requirement: query Qdrant → LLM evaluate."""
    requirements = state.get("requirements", [])
    company_id = state["company_id"]
    logger.info(f"[verify/match_evidence] {len(requirements)} requirements")
    t0 = time.time()

    matching_results: list[dict] = []
    for req in requirements:
        req_text = req.get("raw_text", "")
        if not req_text:
            continue

        evidence = retrieve_evidence(company_id, req_text, top_k=5)
        evidence_text = "\n".join([
            f"- [{e['evidence_type']}] {e['source_name']}: {e['text']}"
            for e in evidence[:3]
        ])

        prompt = (
            f'Đánh giá DN có đáp ứng tiêu chí HSMT không. Trả JSON thuần:\n'
            f'{{"requirement_id":"{req["id"]}","conclusion":"Đạt|Không đạt|Chưa đủ căn cứ",'
            f'"evidence_used":["tên"],"reasoning":"giải thích","gap":null}}\n\n'
            f'TIÊU CHÍ: {req_text}\nLOẠI: {req.get("type","bắt buộc")}\n\n'
            f'BẰNG CHỨNG:\n{evidence_text}'
        )

        try:
            result = call_llm_json(prompt=prompt, model="V Flash", temperature=0, max_tokens=500, step="match_evidence")
            result.update({
                "source_page": req.get("source_page"),
                "source_bbox": req.get("source_bbox"),
                "category": req.get("group"),
                "type": req.get("type"),
                "raw_text": req_text,
            })
            matching_results.append(result)
        except Exception as e:
            matching_results.append({
                "requirement_id": req["id"], "conclusion": "Chưa đủ căn cứ",
                "reasoning": f"Lỗi: {str(e)[:100]}", "evidence_used": [],
                "gap": None, "source_page": req.get("source_page"),
                "raw_text": req_text, "category": req.get("group"), "type": req.get("type"),
            })

    passed = sum(1 for m in matching_results if conclusion_is_pass(m.get("conclusion")))
    failed = sum(1 for m in matching_results if conclusion_is_fail(m.get("conclusion")))
    insufficient = len(matching_results) - passed - failed
    gaps = sum(1 for m in matching_results if m.get("gap"))

    summary = {"total": len(matching_results), "passed": passed, "failed": failed, "insufficient": insufficient, "gaps": gaps}
    logger.info(f"[verify/match_evidence] {passed} passed, {failed} failed, {gaps} gaps")

    return {
        "matching_results": matching_results,
        "matching_summary": summary,
        "node_timings": {**state.get("node_timings", {}), "match_evidence": round(time.time() - t0, 1)},
    }


def node_calculate_win(state: VerifyState) -> dict:
    """LLM estimates win probability."""
    summary = state.get("matching_summary", {})
    gaps = [m for m in state.get("matching_results", []) if m.get("gap")]
    logger.info(f"[verify/calculate_win]")
    t0 = time.time()

    try:
        matching_results = state.get("matching_results", [])
        # Build per-requirement detail
        req_lines = []
        for m in matching_results:
            rid = m.get("requirement_id", "?")
            conclusion = m.get("conclusion", "?")
            rtext = (m.get("raw_text") or "")[:80]
            req_lines.append(f"- {rid}: {conclusion} — {rtext}")
        req_summary = "\n".join(req_lines)

        win_result = call_llm_json(step="calculate_win", 
            prompt=(
                f'Đánh giá khả năng trúng thầu. Trả JSON thuần:\n'
                f'{{"win_probability":0.0-1.0,"confidence_level":"high|medium|low",'
                f'"strengths":["..."],"weaknesses":["..."],"reasoning":"..."}}\n\n'
                f'GÓI THẦU: {state.get("tender_title") or ""} — '
                f'{state.get("estimated_value") or 0:,} VND — {state.get("procuring_entity") or ""}\n\n'
                f'TỔNG QUAN: Đạt={summary.get("passed",0)}/{summary.get("total",0)}, '
                f'Không đạt={summary.get("failed",0)}, Gaps={summary.get("gaps",0)}\n\n'
                f'CHI TIẾT TỪNG TIÊU CHÍ:\n{req_summary}\n\n'
                f'GAPS: {json.dumps([g.get("gap","") for g in gaps], ensure_ascii=False)}'
            ),
            model="V Flash", temperature=0, max_tokens=1000,
        )
    except Exception as e:
        win_result = {"win_probability": None, "reasoning": str(e)}

    logger.info(f"[verify/calculate_win] win={win_result.get('win_probability')}")
    return {
        "win_probability": win_result,
        "node_timings": {**state.get("node_timings", {}), "calculate_win": round(time.time() - t0, 1)},
    }


def build_verify_graph() -> StateGraph:
    graph = StateGraph(VerifyState)
    graph.add_node("index_capabilities", node_index_capabilities)
    graph.add_node("match_evidence", node_match_evidence)
    graph.add_node("calculate_win", node_calculate_win)
    graph.set_entry_point("index_capabilities")
    graph.add_edge("index_capabilities", "match_evidence")
    graph.add_edge("match_evidence", "calculate_win")
    graph.add_edge("calculate_win", END)
    return graph
