"""
API: Trigger + poll AI analysis pipeline.
POST /tenders/{id}/analyze — trigger background pipeline
POST /tenders/{id}/reevaluate — re-evaluate matching with current evidence
GET  /tenders/{id}/analysis — get results + cost
"""
import json
import logging
import tempfile
import threading
import uuid
from pathlib import Path

from fastapi import APIRouter
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import settings
from app.core.exceptions import NotFoundException
from app.core.storage import minio_client
from app.dal.tender_dal import TenderDAL
from app.dependencies import CurrentUser, DBSession

router = APIRouter()
logger = logging.getLogger(__name__)


def _get_sync_engine():
    sync_url = settings.DATABASE_URL_SYNC
    # Force psycopg2 driver (installed as psycopg2-binary)
    if "psycopg2" not in sync_url and "+asyncpg" not in sync_url:
        sync_url = sync_url.replace("postgresql://", "postgresql+psycopg2://")
    return create_engine(sync_url, echo=False)


def _run_pipeline(tender_id: str):
    """Full AI pipeline — runs in background thread (fully sync)."""
    import sys
    # Ensure logging works in thread
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s', stream=sys.stderr, force=True)

    from app.agents.shared.cost_tracker import reset_tracker
    from app.agents.shared.pdf_pipeline import process_pdf
    from app.agents.shared.toc_extractor import extract_toc
    from app.agents.shared.requirement_extractor import extract_requirements
    from app.agents.shared.capability_indexer import index_capabilities, retrieve_evidence
    from app.agents.shared.llm_client import call_llm_json

    logger.info(f"Pipeline STARTED for tender {tender_id}")
    tracker = reset_tracker()
    engine = _get_sync_engine()

    try:
        with Session(engine) as session:
            # Load tender
            row = session.execute(text(
                "SELECT title, tender_code, estimated_value, procuring_entity, company_id "
                "FROM tenders WHERE id = :id"
            ), {"id": tender_id}).fetchone()
            if not row:
                logger.error(f"Tender {tender_id} not found")
                return

            title, tender_code, estimated_value, procuring_entity, company_id = row

            # Get PDF
            doc_row = session.execute(text(
                "SELECT file_name, file_path FROM tender_documents "
                "WHERE tender_id = :id AND content_type = 'application/pdf' LIMIT 1"
            ), {"id": tender_id}).fetchone()
            if not doc_row:
                raise RuntimeError("No PDF document found")

            file_name, file_path = doc_row
            company_id_str = str(company_id)

        # === Node 0: PDF → Markdown ===
        logger.info("=== Node 0: PDF → Markdown ===")
        pdf_data = minio_client.download_file(file_path)
        work_dir = Path(tempfile.mkdtemp(prefix=f"bf_{tender_id[:8]}_"))
        pdf_path = work_dir / file_name
        pdf_path.write_bytes(pdf_data)

        extraction = process_pdf(str(pdf_path), output_dir=str(work_dir))

        # === Node 1: TOC ===
        logger.info("=== Node 1: TOC Extraction ===")
        toc = extract_toc(extraction.markdown_path, output_dir=str(work_dir))

        # === Node 2: Requirement Extraction (full text, source tracing) ===
        logger.info("=== Node 2: Requirement Extraction ===")
        requirements = extract_requirements(extraction.markdown_path, toc, str(work_dir))

        # === Node 3: Index capabilities + Evidence matching ===
        logger.info("=== Node 3: Evidence Matching ===")
        # Load capabilities
        capabilities = _load_capabilities(engine, company_id_str)

        # Index capabilities → Qdrant (or reuse existing)
        index_capabilities(company_id_str, capabilities)

        # Match each requirement
        matching_results = []
        for req in requirements:
            req_text = req.get("raw_text", "")
            if not req_text:
                continue

            # Retrieve top-5 evidence from Qdrant
            evidence = retrieve_evidence(company_id_str, req_text, top_k=5)
            evidence_text = "\n".join([f"- [{e['evidence_type']}] {e['source_name']}: {e['text']}" for e in evidence[:3]])

            # LLM evaluate
            prompt = f"""Đánh giá doanh nghiệp có đáp ứng tiêu chí HSMT không. Trả JSON thuần:
{{"requirement_id":"{req['id']}","conclusion":"Đạt|Không đạt|Chưa đủ căn cứ","evidence_used":["tên"],"reasoning":"giải thích","gap":null}}

TIÊU CHÍ: {req_text}
LOẠI: {req.get('type','bắt buộc')}

BẰNG CHỨNG:
{evidence_text}"""

            try:
                result = call_llm_json(prompt=prompt, model="V Flash", temperature=0, max_tokens=500)
                result["source_page"] = req.get("source_page")
                result["source_bbox"] = req.get("source_bbox")
                result["category"] = req.get("group")
                result["type"] = req.get("type")
                result["raw_text"] = req_text
                matching_results.append(result)
            except Exception as e:
                matching_results.append({
                    "requirement_id": req["id"], "conclusion": "Chưa đủ căn cứ",
                    "reasoning": f"Lỗi: {str(e)[:100]}", "evidence_used": [],
                    "source_page": req.get("source_page"), "raw_text": req_text,
                    "category": req.get("group"), "type": req.get("type"),
                })

        # === Node 4: Win probability ===
        logger.info("=== Node 4: Win Probability ===")
        from app.core.normalize import conclusion_is_pass, conclusion_is_fail
        passed = sum(1 for m in matching_results if conclusion_is_pass(m.get("conclusion")))
        failed = sum(1 for m in matching_results if conclusion_is_fail(m.get("conclusion")))
        gaps = [m for m in matching_results if m.get("gap")]

        summary_text = f"Đạt: {passed}/{len(matching_results)}, Không đạt: {failed}, Gaps: {len(gaps)}"
        try:
            win_result = call_llm_json(
                prompt=f"""Đánh giá khả năng trúng thầu. Trả JSON thuần:
{{"win_probability":0.0-1.0,"confidence_level":"high|medium|low","strengths":["..."],"weaknesses":["..."],"reasoning":"..."}}

GÓI THẦU: {title} — {estimated_value or 0:,} VND — {procuring_entity}
KẾT QUẢ ĐỐI CHIẾU: {summary_text}
GAPS: {json.dumps([g.get('gap','') for g in gaps], ensure_ascii=False)}""",
                model="V Flash", temperature=0, max_tokens=1000,
            )
        except Exception as e:
            win_result = {"win_probability": None, "reasoning": str(e)}

        # Compile result
        cost_summary = tracker.summary()
        analysis_result = {
            "status": "completed",
            "toc": toc,
            "requirements": requirements,
            "matching": {
                "matching_results": matching_results,
                "summary": {"total": len(matching_results), "passed": passed, "failed": failed, "gaps": len(gaps)},
            },
            "win_probability": win_result,
            "cost": cost_summary,
        }

        # Save to DB
        with Session(engine) as session:
            session.execute(text(
                "UPDATE tenders SET status = :s, ai_analysis_result = :a, "
                "win_probability = :wp, win_probability_basis = :wpb, updated_at = now() "
                "WHERE id = :id"
            ), {
                "s": "ANALYZED", "a": json.dumps(analysis_result, ensure_ascii=False),
                "wp": win_result.get("win_probability"),
                "wpb": win_result.get("confidence_level", "scoring_model"),
                "id": tender_id,
            })
            session.commit()

        logger.info(f"Pipeline COMPLETE: {tender_id} — {len(requirements)} requirements, {passed}/{len(matching_results)} passed, win={win_result.get('win_probability')}")
        logger.info(f"Cost: {cost_summary['total_calls']} calls, {cost_summary['total_tokens']:,} tokens, ${cost_summary['total_cost_usd']:.4f}")

    except Exception as e:
        logger.error(f"Pipeline FAILED: {tender_id} — {e}", exc_info=True)
        try:
            with Session(engine) as session:
                session.execute(text(
                    "UPDATE tenders SET status = 'OPEN', ai_analysis_result = :a, updated_at = now() WHERE id = :id"
                ), {"a": json.dumps({"status": "error", "error": str(e)}, ensure_ascii=False), "id": tender_id})
                session.commit()
        except Exception:
            pass
    finally:
        engine.dispose()


def _load_capabilities(engine, company_id: str) -> dict:
    with Session(engine) as session:
        def q(table):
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
            "company": company,
            "contracts": q("contracts"),
            "personnel": q("personnel"),
            "financials": q("financials"),
            "certifications": q("certifications"),
            "partners": q("partners"),
            "equipment": q("equipment"),
        }


@router.post("/{tender_id}/analyze")
async def analyze_tender(
    tender_id: uuid.UUID, session: DBSession, current_user: CurrentUser,
    force_refresh: bool = False,
) -> dict:
    from app.core.rate_limiter import check_analysis_rate
    from app.core.exceptions import BadRequestException

    # Rate limiting: max 5 analyses per hour per user
    allowed = await check_analysis_rate(str(current_user.id))
    if not allowed:
        raise BadRequestException("Quá nhiều yêu cầu phân tích. Vui lòng chờ và thử lại sau.")

    dal = TenderDAL(session)
    tender = await dal.get_with_documents(tender_id)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")

    # Multi-tenant: user chỉ phân tích gói thầu của company mình
    if current_user.company_id and tender.company_id != current_user.company_id:
        raise BadRequestException("Bạn không có quyền phân tích gói thầu này")

    if not [d for d in tender.documents if d.content_type == "application/pdf"]:
        raise NotFoundException("Chưa có file PDF")

    # Check not already analyzing
    if tender.status and tender.status.lower() == "analyzing":
        return {"message": "Gói thầu đang được phân tích", "tender_id": str(tender_id), "status": "analyzing"}

    # Reset old AI-generated activities when re-analyzing
    # Must delete capability_events referencing activities first (FK constraint)
    from sqlalchemy import text as sa_text
    tid = str(tender_id)
    await session.execute(sa_text(
        "DELETE FROM capability_events WHERE source_activity_id IN "
        "(SELECT id FROM tender_activities WHERE tender_id = :id AND ai_generated = true)"
    ), {"id": tid})
    from app.dal.activity_dal import ActivityDAL
    activity_dal = ActivityDAL(session)
    deleted_count = await activity_dal.delete_ai_generated(tender_id)
    if deleted_count:
        logger.info(f"Reset {deleted_count} AI-generated activities for tender {tender_id}")

    # Always clear extraction cache — ensure fresh analysis
    doc_rows = await session.execute(sa_text(
        "SELECT file_path FROM tender_documents WHERE tender_id = :id AND content_type = 'application/pdf'"
    ), {"id": tid})
    file_paths = [r[0] for r in doc_rows.fetchall()]
    if file_paths:
        import hashlib
        from app.core.storage import minio_client
        for fp in file_paths:
            try:
                pdf_data = minio_client.download_file(fp)
                fh = hashlib.sha256(pdf_data).hexdigest()
                await session.execute(sa_text(
                    "DELETE FROM document_extractions WHERE file_hash = :h"
                ), {"h": fh})
            except Exception:
                pass
        logger.info(f"[analyze] Cleared extraction cache for {len(file_paths)} PDFs")

    await dal.update(tender_id, status="ANALYZING")
    await session.commit()

    from app.agents.pipeline.graph import run_analysis
    thread = threading.Thread(target=run_analysis, args=(str(tender_id),), daemon=True)
    thread.start()

    msg = "Đang bóc tách lại PDF" if force_refresh else "Đang phân tích gói thầu"
    return {"message": msg, "tender_id": str(tender_id), "status": "analyzing"}


@router.get("/{tender_id}/analysis")
async def get_analysis(
    tender_id: uuid.UUID, session: DBSession, current_user: CurrentUser,
) -> dict:
    dal = TenderDAL(session)
    tender = await dal.get_by_id(tender_id)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")

    return {
        "tender_id": str(tender_id),
        "status": tender.status,
        "win_probability": tender.win_probability,
        "win_probability_basis": tender.win_probability_basis,
        "analysis": tender.ai_analysis_result,
    }


@router.post("/{tender_id}/reevaluate")
async def reevaluate_tender(
    tender_id: uuid.UUID, session: DBSession, current_user: CurrentUser,
    include_passed: bool = False,
) -> dict:
    """Re-evaluate requirements with current evidence. include_passed=true re-evaluates ALL (detect downgrades)."""
    from app.core.exceptions import BadRequestException

    dal = TenderDAL(session)
    tender = await dal.get_by_id(tender_id)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")

    if not tender.ai_analysis_result:
        raise BadRequestException("Gói thầu chưa được phân tích")

    if current_user.company_id and tender.company_id != current_user.company_id:
        raise BadRequestException("Bạn không có quyền đánh giá lại gói thầu này")

    company_id = str(tender.company_id) if tender.company_id else None
    if not company_id:
        raise BadRequestException("Gói thầu chưa gắn công ty")

    def _run():
        from app.agents.shared.reevaluate import reevaluate_current_tender
        reevaluate_current_tender(str(tender_id), company_id, requirement_id=None, include_passed=include_passed)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()

    return {
        "message": "Đang đánh giá lại gói thầu",
        "tender_id": str(tender_id),
        "status": "reevaluating",
    }


@router.post("/{tender_id}/reevaluate/{requirement_id}")
async def reevaluate_requirement(
    tender_id: uuid.UUID, requirement_id: str, session: DBSession, current_user: CurrentUser,
) -> dict:
    """Re-evaluate a single requirement with current evidence."""
    from app.core.exceptions import BadRequestException

    dal = TenderDAL(session)
    tender = await dal.get_by_id(tender_id)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")

    if not tender.ai_analysis_result:
        raise BadRequestException("Gói thầu chưa được phân tích")

    if current_user.company_id and tender.company_id != current_user.company_id:
        raise BadRequestException("Bạn không có quyền đánh giá lại gói thầu này")

    company_id = str(tender.company_id) if tender.company_id else None
    if not company_id:
        raise BadRequestException("Gói thầu chưa gắn công ty")

    # Verify requirement exists in analysis
    analysis = tender.ai_analysis_result if isinstance(tender.ai_analysis_result, dict) else {}
    matching_results = analysis.get("matching", {}).get("matching_results", [])
    found = any(m.get("requirement_id") == requirement_id for m in matching_results)
    if not found:
        raise NotFoundException(f"Tiêu chí {requirement_id} không tồn tại trong kết quả phân tích")

    def _run():
        from app.agents.shared.reevaluate import reevaluate_current_tender
        reevaluate_current_tender(str(tender_id), company_id, requirement_id=requirement_id)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()

    return {
        "message": f"Đang đánh giá lại tiêu chí {requirement_id}",
        "tender_id": str(tender_id),
        "requirement_id": requirement_id,
        "status": "reevaluating",
    }


@router.patch("/{tender_id}/requirements/{requirement_id}/conclusion")
async def override_requirement_conclusion(
    tender_id: uuid.UUID,
    requirement_id: str,
    session: DBSession,
    current_user: CurrentUser,
    conclusion: str = "Chưa đủ căn cứ",
    note: str = "",
) -> dict:
    """User override conclusion for a requirement."""
    from app.core.exceptions import BadRequestException
    from datetime import datetime, timezone

    valid_conclusions = {"Đạt", "Không đạt", "Chưa đủ căn cứ"}
    if conclusion not in valid_conclusions:
        raise BadRequestException(f"conclusion phải là: {valid_conclusions}")

    dal = TenderDAL(session)
    tender = await dal.get_by_id(tender_id)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")
    if not tender.ai_analysis_result:
        raise BadRequestException("Gói thầu chưa được phân tích")
    if current_user.company_id and tender.company_id != current_user.company_id:
        raise BadRequestException("Không có quyền")

    analysis = tender.ai_analysis_result if isinstance(tender.ai_analysis_result, dict) else {}
    matching_results = analysis.get("matching", {}).get("matching_results", [])

    # Find and update the requirement
    found = False
    for mr in matching_results:
        if mr.get("requirement_id") != requirement_id:
            continue
        found = True
        old_conclusion = mr.get("conclusion", "")

        # Save AI conclusion if first override
        if not mr.get("ai_conclusion"):
            mr["ai_conclusion"] = old_conclusion

        # Push to history
        history = mr.get("conclusion_history", [])
        history.append({
            "at": datetime.now(timezone.utc).isoformat(),
            "by": "user",
            "from": old_conclusion,
            "to": conclusion,
            "note": note,
            "user": current_user.full_name or current_user.email,
        })
        mr["conclusion_history"] = history

        # Update conclusion
        mr["conclusion"] = conclusion
        mr["concluded_by"] = "user"
        mr["conclusion_note"] = note
        mr["gap"] = None if conclusion == "Đạt" else (note or mr.get("gap"))
        break

    if not found:
        raise NotFoundException(f"Tiêu chí {requirement_id} không tồn tại")

    # Recalc summary
    from app.core.normalize import conclusion_is_pass, conclusion_is_fail
    passed = sum(1 for m in matching_results if conclusion_is_pass(m.get("conclusion")))
    failed = sum(1 for m in matching_results if conclusion_is_fail(m.get("conclusion")))
    total = len(matching_results)
    gaps = sum(1 for m in matching_results if m.get("gap"))

    analysis["matching"]["matching_results"] = matching_results
    analysis["matching"]["summary"] = {
        "total": total, "passed": passed, "failed": failed,
        "insufficient": total - passed - failed, "gaps": gaps,
    }

    from app.agents.shared.eligibility_score import compute_eligibility
    eligibility = compute_eligibility(matching_results)
    analysis["win_probability"] = {**(analysis.get("win_probability") or {}), **eligibility}

    # Save
    import json
    from sqlalchemy import text as sa_text
    await session.execute(sa_text(
        "UPDATE tenders SET ai_analysis_result = :a, win_probability = :wp, updated_at = now() WHERE id = :id"
    ), {
        "a": json.dumps(analysis, ensure_ascii=False, default=str),
        "wp": eligibility["win_probability"], "id": str(tender_id),
    })
    await session.commit()

    return {
        "requirement_id": requirement_id,
        "conclusion": conclusion,
        "concluded_by": "user",
        "previous": old_conclusion,
        "summary": analysis["matching"]["summary"],
    }
