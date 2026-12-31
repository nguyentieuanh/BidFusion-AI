"""
Main Pipeline Graph — composes Stage 1 (Understand) + Stage 2 (Verify).

Flow:
  load_data → [Stage 1: understand] → [Stage 2: verify] → save_results
                                                              ↓
                                                        handle_error (on failure)

Each stage is a sub-graph with its own typed state.
The main graph maps state between sub-graphs.
"""
import json
import logging
import sys
import tempfile
import time
from pathlib import Path

from langgraph.graph import StateGraph, END

from app.agents.pipeline.state import PipelineState

logger = logging.getLogger(__name__)


# ============================================================
# Node: load_data — fetch tender + PDF from DB/MinIO
# ============================================================

def node_load_data(state: PipelineState) -> dict:
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.core.storage import minio_client

    logger.info(f"[pipeline/load_data] tender={state['tender_id']}")
    t0 = time.time()

    engine = create_engine(
        settings.DATABASE_URL_SYNC.replace("postgresql://", "postgresql+psycopg2://"),
        echo=False,
    )
    try:
        with Session(engine) as session:
            row = session.execute(text(
                "SELECT title, tender_code, estimated_value, procuring_entity, company_id "
                "FROM tenders WHERE id = :id"
            ), {"id": state["tender_id"]}).fetchone()
            if not row:
                return {"errors": ["Tender not found"], "status": "error"}

            title, code, value, entity, company_id = row

            doc_row = session.execute(text(
                "SELECT file_name, file_path FROM tender_documents "
                "WHERE tender_id = :id AND content_type = 'application/pdf' LIMIT 1"
            ), {"id": state["tender_id"]}).fetchone()
            if not doc_row:
                return {"errors": ["No PDF document"], "status": "error"}

            file_name, file_path = doc_row

            # Load capabilities
            capabilities = _load_capabilities(session, str(company_id))

        pdf_data = minio_client.download_file(file_path)
        work_dir = Path(tempfile.mkdtemp(prefix=f"bf_{state['tender_id'][:8]}_"))
        pdf_path = work_dir / file_name
        pdf_path.write_bytes(pdf_data)

        return {
            "tender_title": title, "tender_code": code, "estimated_value": value,
            "procuring_entity": entity, "company_id": str(company_id),
            "pdf_path": str(pdf_path), "work_dir": str(work_dir),
            "capabilities": capabilities,
            "current_node": "load_data",
            "node_timings": {**state.get("node_timings", {}), "load_data": round(time.time() - t0, 1)},
        }
    finally:
        engine.dispose()


# ============================================================
# Node: run_understand — calls Stage 1 sub-graph
# ============================================================

def _update_progress(tender_id: str, current_node: str, step: int, total_steps: int = 5):
    """Update tender with current pipeline progress so frontend can poll it."""
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session
    from app.config import settings

    engine = create_engine(
        settings.DATABASE_URL_SYNC.replace("postgresql://", "postgresql+psycopg2://"),
        echo=False,
    )
    try:
        with Session(engine) as session:
            progress = json.dumps({"current_node": current_node, "step": step, "total_steps": total_steps}, ensure_ascii=False)
            session.execute(text(
                "UPDATE tenders SET ai_analysis_result = :a, updated_at = now() WHERE id = :id"
            ), {"a": json.dumps({"status": "analyzing", "progress": {"current_node": current_node, "step": step, "total_steps": total_steps}}, ensure_ascii=False), "id": tender_id})
            session.commit()
    except Exception:
        pass
    finally:
        engine.dispose()


def node_run_understand(state: PipelineState) -> dict:
    from app.agents.understanding.graph import build_understand_graph

    _update_progress(state["tender_id"], "extract_pdf", 1)
    logger.info("[pipeline/run_understand]")
    t0 = time.time()

    sub_graph = build_understand_graph().compile()
    sub_state = sub_graph.invoke({
        "pdf_path": state["pdf_path"],
        "work_dir": state["work_dir"],
        "errors": [],
        "node_timings": {},
    })

    return {
        "markdown_path": sub_state.get("markdown_path"),
        "total_pages": sub_state.get("total_pages"),
        "extraction_method": sub_state.get("extraction_method"),
        "toc": sub_state.get("toc"),
        "requirements": sub_state.get("requirements", []),
        "current_node": "run_understand",
        "node_timings": {**state.get("node_timings", {}), **sub_state.get("node_timings", {}),
                         "run_understand_total": round(time.time() - t0, 1)},
    }


# ============================================================
# Node: run_verify — calls Stage 2 sub-graph
# ============================================================

def node_run_verify(state: PipelineState) -> dict:
    from app.agents.evidence_matching.graph import build_verify_graph

    # Skip verify if no requirements extracted
    if not state.get("requirements"):
        logger.warning("[pipeline/run_verify] SKIPPED — 0 requirements extracted")
        return {
            "matching_results": [],
            "matching_summary": {"total": 0, "passed": 0, "failed": 0, "insufficient": 0, "gaps": 0},
            "win_probability": {"win_probability": None, "reasoning": "Không trích xuất được tiêu chí đánh giá từ HSMT"},
            "current_node": "run_verify",
            "node_timings": {**state.get("node_timings", {}), "run_verify_total": 0},
        }

    _update_progress(state["tender_id"], "match_evidence", 3)
    logger.info("[pipeline/run_verify]")
    t0 = time.time()

    sub_graph = build_verify_graph().compile()
    sub_state = sub_graph.invoke({
        "requirements": state.get("requirements", []),
        "company_id": state["company_id"],
        "capabilities": state.get("capabilities", {}),
        "tender_title": state.get("tender_title", ""),
        "tender_code": state.get("tender_code", ""),
        "estimated_value": state.get("estimated_value", 0),
        "procuring_entity": state.get("procuring_entity", ""),
        "errors": [],
        "node_timings": {},
    })

    return {
        "capability_collection": sub_state.get("capability_collection"),
        "matching_results": sub_state.get("matching_results", []),
        "matching_summary": sub_state.get("matching_summary", {}),
        "win_probability": sub_state.get("win_probability", {}),
        "current_node": "run_verify",
        "node_timings": {**state.get("node_timings", {}), **sub_state.get("node_timings", {}),
                         "run_verify_total": round(time.time() - t0, 1)},
    }


# ============================================================
# Node: save_results — persist to DB
# ============================================================

def node_save_results(state: PipelineState) -> dict:
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.agents.shared.cost_tracker import get_tracker

    logger.info("[pipeline/save_results]")
    t0 = time.time()

    cost_summary = get_tracker().summary()
    win_prob = state.get("win_probability", {})

    analysis_result = {
        "status": "completed",
        "toc": state.get("toc", {}),
        "requirements": state.get("requirements", []),
        "matching": {
            "matching_results": state.get("matching_results", []),
            "summary": state.get("matching_summary", {}),
        },
        "win_probability": win_prob,
        "cost": cost_summary,
        "node_timings": state.get("node_timings", {}),
    }

    engine = create_engine(
        settings.DATABASE_URL_SYNC.replace("postgresql://", "postgresql+psycopg2://"),
        echo=False,
    )
    try:
        with Session(engine) as session:
            session.execute(text(
                "UPDATE tenders SET status = :s, ai_analysis_result = :a, "
                "win_probability = :wp, win_probability_basis = :wpb, updated_at = now() "
                "WHERE id = :id"
            ), {
                "s": "ANALYZED",
                "a": json.dumps(analysis_result, ensure_ascii=False, default=str),
                "wp": win_prob.get("win_probability"),
                "wpb": win_prob.get("confidence_level", "scoring_model"),
                "id": state["tender_id"],
            })
            session.commit()
    finally:
        engine.dispose()

    logger.info(f"[pipeline/save_results] DONE — "
                f"{len(state.get('requirements',[]))} reqs, "
                f"win={win_prob.get('win_probability')}, "
                f"cost=${cost_summary.get('total_cost_usd',0):.4f}")

    return {
        "cost": cost_summary, "status": "completed",
        "node_timings": {**state.get("node_timings", {}), "save_results": round(time.time() - t0, 1)},
    }


# ============================================================
# Node: handle_error
# ============================================================

def node_handle_error(state: PipelineState) -> dict:
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session
    from app.config import settings

    errors = state.get("errors", [])
    logger.error(f"[pipeline/handle_error] {errors}")

    engine = create_engine(
        settings.DATABASE_URL_SYNC.replace("postgresql://", "postgresql+psycopg2://"),
        echo=False,
    )
    try:
        with Session(engine) as session:
            session.execute(text(
                "UPDATE tenders SET status = 'OPEN', "
                "ai_analysis_result = :a, updated_at = now() WHERE id = :id"
            ), {
                "a": json.dumps({"status": "error", "errors": errors}, ensure_ascii=False),
                "id": state["tender_id"],
            })
            session.commit()
    finally:
        engine.dispose()

    return {"status": "error"}


# ============================================================
# Routing
# ============================================================

def should_continue(state: PipelineState) -> str:
    if state.get("errors"):
        return "handle_error"
    return "continue"


# ============================================================
# Build main graph
# ============================================================

def build_pipeline_graph() -> StateGraph:
    """
    Main pipeline graph:
      load_data → run_understand → run_verify → save_results
                                                      ↓
                                                handle_error
    """
    graph = StateGraph(PipelineState)

    graph.add_node("load_data", node_load_data)
    graph.add_node("run_understand", node_run_understand)
    graph.add_node("run_verify", node_run_verify)
    graph.add_node("save_results", node_save_results)
    graph.add_node("handle_error", node_handle_error)

    graph.set_entry_point("load_data")
    graph.add_conditional_edges("load_data", should_continue, {
        "continue": "run_understand",
        "handle_error": "handle_error",
    })
    graph.add_edge("run_understand", "run_verify")
    graph.add_edge("run_verify", "save_results")
    graph.add_edge("save_results", END)
    graph.add_edge("handle_error", END)

    return graph


# ============================================================
# Runner — entry point called from API
# ============================================================

def run_analysis(tender_id: str):
    """Run full analysis pipeline. Called from background thread."""
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s',
                        stream=sys.stderr, force=True)

    from app.agents.shared.cost_tracker import reset_tracker
    reset_tracker()

    logger.info(f"Pipeline STARTED (LangGraph) — tender={tender_id}")

    graph = build_pipeline_graph()
    compiled = graph.compile()

    try:
        final_state = compiled.invoke({
            "tender_id": tender_id,
            "errors": [],
            "status": "running",
            "node_timings": {},
        })
        logger.info(f"Pipeline COMPLETE — status={final_state.get('status')}, "
                     f"timings={final_state.get('node_timings')}")
    except Exception as e:
        logger.error(f"Pipeline CRASHED — {e}", exc_info=True)
        node_handle_error({"tender_id": tender_id, "errors": [str(e)]})


# ============================================================
# Helper
# ============================================================

def _load_capabilities(session, company_id: str) -> dict:
    from sqlalchemy import text

    def q(table: str) -> list[dict]:
        rows = session.execute(text(f"SELECT * FROM {table} WHERE company_id = :cid"), {"cid": company_id}).fetchall()
        result = []
        for row in rows:
            d = dict(row._mapping)
            for k, v in d.items():
                if hasattr(v, 'isoformat'): d[k] = v.isoformat()
                elif hasattr(v, 'hex'): d[k] = str(v)
            result.append(d)
        return result

    company_row = session.execute(text("SELECT * FROM companies WHERE id = :cid"), {"cid": company_id}).fetchone()
    company = {}
    if company_row:
        company = dict(company_row._mapping)
        for k, v in company.items():
            if hasattr(v, 'isoformat'): company[k] = v.isoformat()
            elif hasattr(v, 'hex'): company[k] = str(v)

    return {
        "company": company, "contracts": q("contracts"), "personnel": q("personnel"),
        "financials": q("financials"), "certifications": q("certifications"),
        "partners": q("partners"), "equipment": q("equipment"),
    }
