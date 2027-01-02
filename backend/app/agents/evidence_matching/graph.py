"""
Stage 2: VERIFY — Đối chiếu yêu cầu HSMT với năng lực DN.

Sub-graph: index_capabilities → match_evidence → calculate_win
Input: requirements, company_id, tender info
Output: matching_results, matching_summary, win_probability

v2.1: Canonical taxonomy + deterministic financial checks +
      hybrid retrieval (MatchAny filter, rerank, expanded top_k).
"""
import logging
import time
from datetime import date
from typing import TypedDict

from langgraph.graph import StateGraph, END

from app.agents.shared.capability_indexer import index_capabilities, retrieve_evidence
from app.agents.shared.canonical_taxonomy import (
    classify_requirement, get_allowed_types,
)
from app.agents.shared.deterministic_checks import (
    evaluate_financial_requirement, detect_external_attachment,
)
from app.agents.shared.eligibility_prompt import ELIGIBILITY_INSTRUCTION
from app.agents.shared.eligibility_score import compute_eligibility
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
    """For each requirement: retrieve evidence → LLM evaluate.

    Phân loại (canonical_key) chỉ dùng để filter Qdrant + thêm context cho AI.
    Tất cả tiêu chí đều được AI đánh giá — không skip.
    """
    requirements = state.get("requirements", [])
    company_id = state["company_id"]
    capabilities = state.get("capabilities", {})
    financials = capabilities.get("financials", [])
    today_iso = date.today().isoformat()
    logger.info(f"[verify/match_evidence] {len(requirements)} requirements")
    t0 = time.time()

    matching_results: list[dict] = []
    for req in requirements:
        req_text = req.get("raw_text", "")
        if not req_text:
            continue

        # Classify → dùng để filter Qdrant + context
        canonical_key = req.get("canonical_key") or classify_requirement(req)
        allowed_types = get_allowed_types(canonical_key)
        attachment = detect_external_attachment(req_text)

        base_fields = {
            "source_page": req.get("source_page"),
            "source_bbox": req.get("source_bbox"),
            "category": req.get("group"),
            "type": req.get("type"),
            "raw_text": req_text,
            "canonical_key": canonical_key,
            "needs_attachment_parse": attachment["needs_attachment_parse"],
        }

        # Thêm context tài chính nếu là tiêu chí financial
        financial_context = ""
        fin_result = evaluate_financial_requirement(req, financials, canonical_key)
        if fin_result is not None:
            financial_context = (
                f"\n\nKIỂM TRA SỐ HỌC (Python):\n"
                f"Kết luận: {fin_result['conclusion']}\n"
                f"Chi tiết: {fin_result['reasoning']}\n"
                f"Bằng chứng: {', '.join(fin_result.get('evidence_used', []))}"
            )

        # Retrieve evidence từ Qdrant (filter theo canonical_key)
        evidence = retrieve_evidence(
            company_id, req_text, top_k=5,
            allowed_types=allowed_types if allowed_types else None,
            canonical_key=canonical_key,
        )
        evidence_text = "\n".join([
            f"- [{e['evidence_type']}] {e['source_name']}: {e['text']}"
            for e in evidence
        ])

        prompt = (
            f'HÔM NAY LÀ: {today_iso}\n\n'
            f'Đánh giá DN có đáp ứng tiêu chí HSMT không. Trả JSON thuần:\n'
            f'{{"requirement_id":"{req["id"]}","conclusion":"Đạt|Không đạt|Chưa đủ căn cứ",'
            f'"evidence_used":["tên"],"reasoning":"giải thích","gap":null}}\n\n'
            f'TIÊU CHÍ: {req_text}\nLOẠI: {req.get("type","bắt buộc")}\n'
            f'PHÂN LOẠI: {canonical_key}\n\n'
            f'BẰNG CHỨNG TỪ HỒ SƠ NĂNG LỰC:\n{evidence_text}'
            f'{financial_context}'
        )

        try:
            result = call_llm_json(prompt=prompt, temperature=0, max_tokens=500, step="match_evidence")
            result.update(base_fields)
            result["concluded_by"] = "ai"
            result["ai_conclusion"] = result.get("conclusion")
            matching_results.append(result)
        except Exception as e:
            matching_results.append({
                "requirement_id": req["id"], "conclusion": "Chưa đủ căn cứ",
                "reasoning": f"Lỗi: {str(e)[:100]}", "evidence_used": [],
                "gap": None, "concluded_by": "ai", "ai_conclusion": "Chưa đủ căn cứ",
                **base_fields,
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
    """LLM viết mô tả; tỷ lệ đáp ứng điều kiện được tính bằng công thức."""
    import json
    summary = state.get("matching_summary", {})
    logger.info("[verify/calculate_win]")
    t0 = time.time()

    try:
        matching_results = state.get("matching_results", [])
        req_lines = []
        for m in matching_results:
            rid = m.get("requirement_id", "?")
            conclusion = m.get("conclusion", "?")
            rtext = (m.get("raw_text") or "")[:80]
            req_lines.append(f"- {rid} ({m.get('type') or 'bắt buộc'}): {conclusion} — {rtext}")
        req_summary = "\n".join(req_lines)

        gaps = [m for m in matching_results if m.get("gap")]

        win_result = call_llm_json(step="calculate_win",
            prompt=(
                ELIGIBILITY_INSTRUCTION
                + f'GÓI THẦU: {state.get("tender_title") or ""} — '
                f'{state.get("estimated_value") or 0:,} VND — {state.get("procuring_entity") or ""}\n\n'
                f'TỔNG QUAN: Đạt={summary.get("passed",0)}/{summary.get("total",0)}, '
                f'Không đạt={summary.get("failed",0)}, Chưa đủ căn cứ={summary.get("insufficient",0)}, '
                f'Gaps={summary.get("gaps",0)}\n\n'
                f'CHI TIẾT TỪNG TIÊU CHÍ:\n{req_summary}\n\n'
                f'GAPS: {json.dumps([g.get("gap","") for g in gaps], ensure_ascii=False)}'
            ),
            temperature=0,
        )
    except Exception as e:
        win_result = {"reasoning": str(e)}

    win_result.update(compute_eligibility(state.get("matching_results", [])))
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
