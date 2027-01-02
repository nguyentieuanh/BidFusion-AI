"""
Main Pipeline Graph — composes Stage 1 (Understand) + Stage 2 (Verify).

Flow:
  load_data → [Stage 1: understand] → [Stage 2: verify] → save_results
                                                              ↓
                                                        handle_error (on failure)

Each stage is a sub-graph with its own typed state.
The main graph maps state between sub-graphs.
"""
import hashlib
import json
import logging
import re
import sys
import tempfile
import time
from pathlib import Path

from langgraph.graph import StateGraph, END

from app.agents.pipeline.state import PipelineState
from app.agents.shared.tender_checks import (
    MISSING_CRITERIA_REASON, has_evaluation_criteria, parse_closing_time,
)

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

        # Download all PDFs + compute SHA-256 hash
        pdf_files = []
        for file_name, file_path in doc_rows:
            pdf_data = minio_client.download_file(file_path)
            local_path = work_dir / file_name
            local_path.write_bytes(pdf_data)
            file_hash = hashlib.sha256(pdf_data).hexdigest()
            pdf_files.append({
                "file_name": file_name,
                "file_path": file_path,
                "local_path": str(local_path),
                "file_hash": file_hash,
                "file_size": len(pdf_data),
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


# ============================================================
# Stage 1 Cache — SHA-256 file hash
# ============================================================

def _lookup_extraction_cache(file_hash: str) -> dict | None:
    """Look up cached Stage 1 results by SHA-256 hash. Returns dict or None."""
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session
    from app.config import settings

    engine = create_engine(
        settings.DATABASE_URL_SYNC.replace("postgresql://", "postgresql+psycopg2://"),
        echo=False,
    )
    try:
        with Session(engine) as session:
            row = session.execute(text(
                "SELECT total_pages, extraction_method, toc, requirements, "
                "tender_info, markdown_content, pdf_role "
                "FROM document_extractions WHERE file_hash = :h"
            ), {"h": file_hash}).fetchone()
            if not row:
                return None
            return {
                "total_pages": row[0],
                "extraction_method": row[1],
                "toc": row[2],
                "requirements": row[3] or [],
                "tender_info": row[4] or {},
                "markdown_content": row[5],
                "pdf_role": row[6],
            }
    except Exception as e:
        logger.warning(f"[cache] Lookup failed: {e}")
        return None
    finally:
        engine.dispose()


def _save_extraction_cache(
    file_hash: str, file_name: str, file_size: int, pdf_role: str,
    total_pages: int | None, extraction_method: str | None,
    toc: dict | None, requirements: list | None,
    tender_info: dict | None, markdown_content: str | None,
) -> None:
    """Store Stage 1 results for future reuse by any tender/company."""
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session
    from app.config import settings
    import uuid as _uuid

    engine = create_engine(
        settings.DATABASE_URL_SYNC.replace("postgresql://", "postgresql+psycopg2://"),
        echo=False,
    )
    try:
        with Session(engine) as session:
            session.execute(text(
                "INSERT INTO document_extractions "
                "(id, file_hash, file_name, file_size, total_pages, extraction_method, "
                "toc, requirements, tender_info, markdown_content, pdf_role, created_at, updated_at) "
                "VALUES (:id, :h, :fn, :fs, :tp, :em, :toc, :req, :ti, :md, :role, now(), now()) "
                "ON CONFLICT (file_hash) DO UPDATE SET "
                "requirements = :req, tender_info = :ti, toc = :toc, updated_at = now()"
            ), {
                "id": str(_uuid.uuid4()), "h": file_hash, "fn": file_name, "fs": file_size,
                "tp": total_pages, "em": extraction_method,
                "toc": json.dumps(toc, ensure_ascii=False, default=str) if toc else None,
                "req": json.dumps(requirements, ensure_ascii=False, default=str) if requirements else None,
                "ti": json.dumps(tender_info, ensure_ascii=False, default=str) if tender_info else None,
                "md": markdown_content, "role": pdf_role,
            })
            session.commit()
            logger.info(f"[cache] Saved: {file_name} hash={file_hash[:12]}")
    except Exception as e:
        logger.warning(f"[cache] Save failed: {e}")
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
        file_hash = pdf.get("file_hash", "")

        # ── Check Stage 1 cache ──
        cached = _lookup_extraction_cache(file_hash) if file_hash else None
        if cached:
            logger.info(f"[cache HIT] {pdf['file_name']} hash={file_hash[:12]} → skip Stage 1")
            # Restore markdown to work_dir
            md_path = Path(state["work_dir"]) / f"{Path(pdf['file_name']).stem}.md"
            if cached["markdown_content"]:
                md_path.write_text(cached["markdown_content"], encoding="utf-8")

            if role == "hsmt":
                primary_sub_state = {
                    "markdown_path": str(md_path),
                    "total_pages": cached["total_pages"],
                    "extraction_method": cached["extraction_method"],
                    "toc": cached["toc"],
                    "requirements": cached["requirements"],
                    "node_timings": {"extract_pdf": 0, "extract_toc": 0, "extract_requirements": 0},
                }
                all_requirements.extend(cached["requirements"])
            elif role == "thong_bao":
                tender_info = cached.get("tender_info") or {}
            elif role == "ky_thuat":
                kt_reqs = cached["requirements"]
                offset = len(all_requirements)
                for i, req in enumerate(kt_reqs):
                    req["id"] = f"KT-{offset + i + 1:03d}"
                    req["group"] = req.get("group") or "Kỹ thuật"
                all_requirements.extend(kt_reqs)
            continue

        # ── Cache MISS — run Stage 1 ──
        logger.info(f"[cache MISS] {pdf['file_name']} hash={file_hash[:12] if file_hash else '?'}")

        if role == "hsmt":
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

            # Save to cache
            md_content = None
            if sub_state.get("markdown_path"):
                md_content = Path(sub_state["markdown_path"]).read_text(encoding="utf-8")
            _save_extraction_cache(
                file_hash=file_hash, file_name=pdf["file_name"],
                file_size=pdf.get("file_size", 0), pdf_role=role,
                total_pages=sub_state.get("total_pages"),
                extraction_method=sub_state.get("extraction_method"),
                toc=sub_state.get("toc"), requirements=sub_state.get("requirements"),
                tender_info=None, markdown_content=md_content,
            )

        elif role == "thong_bao":
            logger.info(f"[understand] Processing TBMT: {pdf['file_name']}")
            tender_info = _extract_tender_info(pdf["local_path"], state["work_dir"])
            _save_extraction_cache(
                file_hash=file_hash, file_name=pdf["file_name"],
                file_size=pdf.get("file_size", 0), pdf_role=role,
                total_pages=None, extraction_method=None,
                toc=None, requirements=None,
                tender_info=tender_info, markdown_content=None,
            )

        elif role == "ky_thuat":
            logger.info(f"[understand] Processing KT: {pdf['file_name']}")
            sub_graph = build_understand_graph().compile()
            sub_state = sub_graph.invoke({
                "pdf_path": pdf["local_path"],
                "work_dir": state["work_dir"],
                "errors": [],
                "node_timings": {},
            })
            kt_reqs = sub_state.get("requirements", [])
            offset = len(all_requirements)
            for i, req in enumerate(kt_reqs):
                req["id"] = f"KT-{offset + i + 1:03d}"
                req["group"] = req.get("group") or "Kỹ thuật"
            all_requirements.extend(kt_reqs)

            md_content = None
            if sub_state.get("markdown_path"):
                md_content = Path(sub_state["markdown_path"]).read_text(encoding="utf-8")
            _save_extraction_cache(
                file_hash=file_hash, file_name=pdf["file_name"],
                file_size=pdf.get("file_size", 0), pdf_role=role,
                total_pages=sub_state.get("total_pages"),
                extraction_method=sub_state.get("extraction_method"),
                toc=sub_state.get("toc"), requirements=kt_reqs,
                tender_info=None, markdown_content=md_content,
            )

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

# ── HSMT section extraction ──
# Theo Luật Đấu thầu 2023 + TT01/2024, HSMT chuẩn gồm 8 chương.
# Thông tin chung nằm ở 2 nơi:
#   1. Cover (trang 1-2): tên gói thầu, mã TBMT, dự án
#   2. Chương II - Bảng dữ liệu đấu thầu (BDL): TẤT CẢ giá trị cụ thể
#      (E-CDNT 1.1=chủ đầu tư, 1.2=tên gói, 3=nguồn vốn, 10=BĐDT, 14=TG thực hiện...)
# Chương I chỉ là template chung, ghi "quy định tại E-BDL" → bỏ qua.

_BDL_HEADER_RE = re.compile(
    r"^#{1,3}\s+(?:Chương\s*II\b|BẢNG DỮ LIỆU|Bảng dữ liệu)",
)
_NEXT_CHAPTER_RE = re.compile(
    r"^#{1,3}\s+(?:Chương\s*III\b|TIÊU CHUẨN ĐÁNH GIÁ|Tiêu chuẩn đánh giá)",
)
_PAGE_RE = re.compile(r"^#\s*Trang\s+(\d+)")


def _extract_cover_and_bdl(md_text: str, max_chars: int = 18000) -> tuple[str, str]:
    """Extract cover pages (1-2) + Chương II BDL section from HSMT markdown.

    Returns (extracted_text, method_label).
    If BDL not found, returns cover + first 15K chars as fallback.
    """
    lines = md_text.split("\n")

    # Pass 1: find page boundaries, BDL start/end line indices
    page_line_starts: dict[int, int] = {}  # page_number → first_line_idx
    bdl_start: int | None = None
    bdl_end: int | None = None

    for i, line in enumerate(lines):
        pm = _PAGE_RE.match(line)
        if pm:
            page_num = int(pm.group(1))
            if page_num not in page_line_starts:
                page_line_starts[page_num] = i

        if _BDL_HEADER_RE.match(line):
            # Verify this is the real BDL section by looking for E-CDNT
            # references in the next ~20 lines. TOC/description entries
            # won't have these structured field codes.
            has_ecdnt = False
            for j in range(i + 1, min(i + 20, len(lines))):
                if re.search(r"E-CDNT|Tên\s+(?:Chủ đầu tư|gói thầu)", lines[j]):
                    has_ecdnt = True
                    break
            if has_ecdnt:
                bdl_start = i
        elif bdl_start is not None and bdl_end is None and _NEXT_CHAPTER_RE.match(line):
            bdl_end = i

    # Cover = trang 1-2
    cover_end = page_line_starts.get(3, page_line_starts.get(2, 0))
    if cover_end == 0:
        # No page markers → take first 5K chars
        cover_text = md_text[:5000]
    else:
        cover_text = "\n".join(lines[:cover_end])

    # BDL section
    if bdl_start is not None:
        if bdl_end is None:
            # BDL found but no Chương III → take up to 10K chars from BDL start
            bdl_text = "\n".join(lines[bdl_start:])[:10000]
        else:
            bdl_text = "\n".join(lines[bdl_start:bdl_end])

        combined = cover_text + "\n\n--- CHƯƠNG II: BẢNG DỮ LIỆU ĐẤU THẦU ---\n\n" + bdl_text
        # Cap total
        if len(combined) > max_chars:
            combined = combined[:max_chars] + "\n... (cắt bớt)"
        method = f"cover+BDL (BDL từ dòng {bdl_start})"
        return combined, method

    # No BDL found → fallback: cover + tiếp tục đọc
    fallback = md_text[:max_chars]
    method = "cover+fallback (không tìm thấy BDL)"
    return fallback, method


def _extract_tender_info(pdf_path: str, work_dir: str) -> dict:
    """Extract general tender info from standalone TBMT PDF.

    TBMT thường ngắn (1-5 trang), không có cấu trúc chương → gửi toàn bộ.
    """
    from app.agents.shared.pdf_pipeline import process_pdf
    from app.agents.shared.llm_client import call_llm_json

    try:
        extraction = process_pdf(pdf_path, output_dir=work_dir)
        md_text = Path(extraction.markdown_path).read_text()

        # TBMT thường ngắn — gửi hết hoặc cap 20K
        prompt_text = md_text[:20000]
        logger.info(f"[extract_tender_info] TBMT: {len(prompt_text):,} chars → AI")

        result = call_llm_json(
            step="extract_toc",
            prompt=TENDER_INFO_PROMPT + f'NỘI DUNG (Thông báo mời thầu):\n{prompt_text}',
            max_tokens=1000,
        )
        logger.info(f"[extract_tender_info] Extracted from TBMT: {list(result.keys())}")
        return result
    except Exception as e:
        logger.warning(f"[extract_tender_info] Failed: {e}")
        return {}


def _extract_tender_info_from_markdown(markdown_path: str) -> dict:
    """Extract general tender info from HSMT markdown.

    Theo cấu trúc HSMT chuẩn (TT01/2024):
      1. Lấy cover (trang 1-2): tên gói, mã TBMT
      2. Tìm Chương II (BDL): chứa toàn bộ giá trị cụ thể
      3. Gộp cover + BDL → gửi AI extract
      4. Fallback: nếu không tìm được BDL → gửi 18K chars đầu
    """
    from app.agents.shared.llm_client import call_llm_json

    try:
        md_text = Path(markdown_path).read_text()

        extracted, method = _extract_cover_and_bdl(md_text)
        logger.info(f"[extract_tender_info] HSMT {method}: {len(extracted):,} chars → AI")

        result = call_llm_json(
            step="extract_toc",
            prompt=TENDER_INFO_PROMPT + f'NỘI DUNG ({method}):\n{extracted}',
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

def _read_pdf_texts(pdf_files: list[dict]) -> list[str]:
    import pymupdf

    texts: list[str] = []
    for pdf in pdf_files:
        with pymupdf.open(pdf["local_path"]) as document:
            texts.extend(page.get_text() for page in document)
    return texts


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

    # Thiếu HSMT (vd. chỉ có Thông báo mời thầu) thì không đưa ra xác suất
    has_criteria = has_evaluation_criteria(_read_pdf_texts(state.get("pdf_files", [])))
    if has_criteria is False:
        win_prob = {"win_probability": None, "reasoning": MISSING_CRITERIA_REASON}
    closing_time = parse_closing_time(state.get("tender_info", {}).get("thoi_gian_nop"))

    analysis_result = {
        "status": "completed",
        "document_check": {"has_evaluation_criteria": has_criteria},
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
                "win_probability = :wp, win_probability_basis = :wpb, updated_at = now(), "
                "submission_deadline = COALESCE(submission_deadline, :deadline) "
                "WHERE id = :id"
            ), {
                "deadline": closing_time,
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

    # Approved supplementary suggestions (guarantee/legal/declaration)
    # Bỏ qua khi chưa có migration tạo bảng capability_suggestions
    has_suggestions = session.execute(text("SELECT to_regclass('capability_suggestions')")).scalar() is not None
    sugg_rows = session.execute(text(
            "SELECT id, capability_type, summary, evidence_text, suggested_data "
            "FROM capability_suggestions WHERE company_id = :cid AND status = 'approved'"
    ), {"cid": company_id}).fetchall() if has_suggestions else []
    approved_suggestions = []
    for row in sugg_rows:
        d = dict(row._mapping)
        for k, v in d.items():
            if hasattr(v, 'isoformat'): d[k] = v.isoformat()
            elif hasattr(v, 'hex'): d[k] = str(v)
        approved_suggestions.append(d)

    return {
        "company": company, "contracts": q("contracts"), "personnel": q("personnel"),
        "financials": q("financials"), "certifications": q("certifications"),
        "partners": q("partners"), "equipment": q("equipment"),
        "approved_suggestions": approved_suggestions,
    }
