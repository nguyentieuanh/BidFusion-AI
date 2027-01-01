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

            doc_rows = session.execute(text(
                "SELECT file_name, file_path FROM tender_documents "
                "WHERE tender_id = :id AND content_type = 'application/pdf' "
                "ORDER BY created_at"
            ), {"id": state["tender_id"]}).fetchall()
            if not doc_rows:
                return {"errors": ["No PDF document"], "status": "error"}

            # Load capabilities
            capabilities = _load_capabilities(session, str(company_id))

        work_dir = Path(tempfile.mkdtemp(prefix=f"bf_{state['tender_id'][:8]}_"))

        # Download all PDFs
        pdf_files = []
        for file_name, file_path in doc_rows:
            pdf_data = minio_client.download_file(file_path)
            local_path = work_dir / file_name
            local_path.write_bytes(pdf_data)
            pdf_files.append({
                "file_name": file_name,
                "file_path": file_path,
                "local_path": str(local_path),
            })

        # Route PDFs (single file → skip routing)
        from app.agents.shared.pdf_router import route_pdfs
        pdf_files = route_pdfs(pdf_files)

        # Primary PDF = first "hsmt" role file
        primary = next((p for p in pdf_files if p["role"] == "hsmt"), pdf_files[0])

        return {
            "tender_title": title, "tender_code": code, "estimated_value": value,
            "procuring_entity": entity, "company_id": str(company_id),
            "pdf_path": primary["local_path"], "pdf_files": pdf_files,
            "work_dir": str(work_dir),
            "capabilities": capabilities,
            "current_node": "load_data",
            "node_timings": {**state.get("node_timings", {}), "load_data": round(time.time() - t0, 1)},
        }
    finally:
        engine.dispose()


# ============================================================
# Node: run_understand — calls Stage 1 sub-graph
# ============================================================

def _update_progress(tender_id: str, current_node: str, step: int, total_steps: int = 8):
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

    _update_progress(state["tender_id"], "extract_pdf", 1, 8)
    logger.info("[pipeline/run_understand]")
    t0 = time.time()

    pdf_files = state.get("pdf_files", [])
    all_requirements: list[dict] = []
    tender_info: dict = {}
    primary_sub_state: dict = {}

    for pdf in pdf_files:
        role = pdf.get("role", "hsmt")

        if role == "hsmt":
            # Main HSMT → full pipeline (PDF → TOC → requirements)
            logger.info(f"[understand] Processing HSMT: {pdf['file_name']}")
            sub_graph = build_understand_graph().compile()
            sub_state = sub_graph.invoke({
                "pdf_path": pdf["local_path"],
                "work_dir": state["work_dir"],
                "errors": [],
                "node_timings": {},
            })
            primary_sub_state = sub_state
            all_requirements.extend(sub_state.get("requirements", []))

        elif role == "thong_bao":
            # Thông báo mời thầu → extract tender metadata
            logger.info(f"[understand] Processing TBMT: {pdf['file_name']}")
            tender_info = _extract_tender_info(pdf["local_path"], state["work_dir"])

        elif role == "ky_thuat":
            # Yêu cầu kỹ thuật → extract as additional requirements
            logger.info(f"[understand] Processing KT: {pdf['file_name']}")
            sub_graph = build_understand_graph().compile()
            sub_state = sub_graph.invoke({
                "pdf_path": pdf["local_path"],
                "work_dir": state["work_dir"],
                "errors": [],
                "node_timings": {},
            })
            # Merge requirements, offset IDs to avoid collision
            kt_reqs = sub_state.get("requirements", [])
            offset = len(all_requirements)
            for i, req in enumerate(kt_reqs):
                req["id"] = f"KT-{offset + i + 1:03d}"
                req["group"] = req.get("group") or "Kỹ thuật"
            all_requirements.extend(kt_reqs)

        else:
            logger.info(f"[understand] Skipping: {pdf['file_name']} (role={role})")

    # Always extract tender info if not already done (from HSMT first pages)
    if not tender_info and primary_sub_state.get("markdown_path"):
        _update_progress(state["tender_id"], "extract_info", 3)
        logger.info("[understand] Extracting tender info from HSMT first pages")
        tender_info = _extract_tender_info_from_markdown(primary_sub_state["markdown_path"])

    # Auto-fill tender fields in DB
    if tender_info:
        logger.info(f"[understand] Auto-fill tender fields: {list(k for k,v in tender_info.items() if v)}")
        _update_tender_fields(state["tender_id"], tender_info)

    return {
        "markdown_path": primary_sub_state.get("markdown_path"),
        "total_pages": primary_sub_state.get("total_pages"),
        "extraction_method": primary_sub_state.get("extraction_method"),
        "toc": primary_sub_state.get("toc"),
        "requirements": all_requirements,
        "tender_info": tender_info,
        "current_node": "run_understand",
        "node_timings": {**state.get("node_timings", {}), **primary_sub_state.get("node_timings", {}),
                         "run_understand_total": round(time.time() - t0, 1)},
    }


TENDER_INFO_PROMPT = (
    'Trích xuất thông tin chung của gói thầu từ hồ sơ. Trả JSON thuần:\n'
    '{"ten_goi_thau":"tên đầy đủ","ma_tbmt":"mã thông báo mời thầu nếu có",'
    '"chu_dau_tu":"tên chủ đầu tư/bên mời thầu","dia_chi":"địa chỉ",'
    '"gia_tri_du_kien":0,"thoi_gian_nop":"ngày giờ hạn nộp HSDT",'
    '"hinh_thuc":"đấu thầu rộng rãi/hạn chế/chào hàng...",'
    '"nguon_von":"nguồn vốn","thoi_gian_thuc_hien":"thời gian thực hiện hợp đồng",'
    '"bao_dam_du_thau":0,"phuong_thuc":"1 giai đoạn 1 túi hồ sơ/2 túi..."}\n\n'
    'Chỉ điền giá trị tìm thấy, để "" nếu không có. gia_tri_du_kien và bao_dam_du_thau là số VND.\n\n'
)


def _extract_tender_info(pdf_path: str, work_dir: str) -> dict:
    """Extract general tender info from standalone TBMT PDF."""
    from app.agents.shared.pdf_pipeline import process_pdf
    from app.agents.shared.llm_client import call_llm_json

    try:
        extraction = process_pdf(pdf_path, output_dir=work_dir)
        md_text = Path(extraction.markdown_path).read_text()[:20000]
        result = call_llm_json(
            step="extract_toc",
            prompt=TENDER_INFO_PROMPT + f'NỘI DUNG:\n{md_text}',
            max_tokens=1000,
        )
        logger.info(f"[extract_tender_info] Extracted from TBMT: {list(result.keys())}")
        return result
    except Exception as e:
        logger.warning(f"[extract_tender_info] Failed: {e}")
        return {}


def _extract_tender_info_from_markdown(markdown_path: str) -> dict:
    """Extract general tender info from first 15-20 pages of HSMT markdown."""
    from app.agents.shared.llm_client import call_llm_json

    try:
        md_text = Path(markdown_path).read_text()
        # Take first ~50K chars (roughly 15-20 pages) — thông tin chung có thể nằm ở BDL trang 20+
        md_first = md_text[:50000]
        result = call_llm_json(
            step="extract_toc",
            prompt=TENDER_INFO_PROMPT + f'NỘI DUNG (15-20 trang đầu HSMT):\n{md_first}',
            max_tokens=1000,
        )
        logger.info(f"[extract_tender_info] Extracted from HSMT: {list(result.keys())}")
        return result
    except Exception as e:
        logger.warning(f"[extract_tender_info] Failed: {e}")
        return {}


def _update_tender_fields(tender_id: str, info: dict):
    """Auto-fill tender DB fields from extracted info. Title + code always overwrite."""
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session
    from app.config import settings

    updates = {}
    field_map = {
        "ten_goi_thau": "title",
        "chu_dau_tu": "procuring_entity",
        "dia_chi": "procuring_entity_address",
        "hinh_thuc": "procurement_method",
        "nguon_von": "funding_source",
        "ma_tbmt": "tender_code",
    }

    engine = create_engine(
        settings.DATABASE_URL_SYNC.replace("postgresql://", "postgresql+psycopg2://"),
        echo=False,
    )
    try:
        with Session(engine) as session:
            # Read current tender to only fill empty fields
            row = session.execute(text(
                "SELECT title, tender_code, estimated_value, procuring_entity, "
                "submission_deadline, bid_security_amount, procurement_method, funding_source "
                "FROM tenders WHERE id = :id"
            ), {"id": tender_id}).fetchone()
            if not row:
                return

            current = dict(zip(
                ["title", "tender_code", "estimated_value", "procuring_entity",
                 "submission_deadline", "bid_security_amount", "procurement_method", "funding_source"],
                row,
            ))

            set_clauses = []
            params = {"id": tender_id}

            # Fields that always overwrite (AI knows better than filename)
            always_overwrite = {"title", "tender_code"}

            for info_key, db_field in field_map.items():
                val = info.get(info_key)
                if not val:
                    continue
                if db_field in always_overwrite or not current.get(db_field):
                    set_clauses.append(f"{db_field} = :{db_field}")
                    params[db_field] = val

            # Numeric fields
            if info.get("gia_tri_du_kien") and not current.get("estimated_value"):
                val = info["gia_tri_du_kien"]
                if isinstance(val, (int, float)) and val > 0:
                    set_clauses.append("estimated_value = :estimated_value")
                    params["estimated_value"] = int(val)

            if info.get("bao_dam_du_thau") and not current.get("bid_security_amount"):
                val = info["bao_dam_du_thau"]
                if isinstance(val, (int, float)) and val > 0:
                    set_clauses.append("bid_security_amount = :bid_security_amount")
                    params["bid_security_amount"] = int(val)

            if set_clauses:
                sql = f"UPDATE tenders SET {', '.join(set_clauses)}, updated_at = now() WHERE id = :id"
                session.execute(text(sql), params)
                session.commit()
                logger.info(f"[update_tender_fields] Updated: {', '.join(set_clauses)}")
    except Exception as e:
        logger.warning(f"[update_tender_fields] Failed: {e}")
    finally:
        engine.dispose()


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

    _update_progress(state["tender_id"], "match_evidence", 5, 8)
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

    # PDF routing info
    pdf_routing = []
    for pdf in state.get("pdf_files", []):
        pdf_routing.append({"file_name": pdf["file_name"], "role": pdf.get("role", "hsmt")})

    # Load full extraction if available
    extraction = {}
    work_dir = state.get("work_dir", "")
    md_path = state.get("markdown_path", "")
    if work_dir and md_path:
        from app.agents.shared.requirement_extractor import get_full_extraction
        extraction = get_full_extraction(md_path, work_dir)

    analysis_result = {
        "status": "completed",
        "pdf_routing": pdf_routing,
        "tender_info": state.get("tender_info", {}),
        "toc": state.get("toc", {}),
        "requirements": state.get("requirements", []),
        "documents_required": extraction.get("documents_required", []),
        "technical_specs": extraction.get("technical_specs", []),
        "commercial_terms": extraction.get("commercial_terms", {}),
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
