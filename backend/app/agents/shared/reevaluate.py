"""
Cascade re-evaluation: khi HSNL thay đổi → re-evaluate các tiêu chí
FAILED/INSUFFICIENT ở tất cả gói thầu đang mở của company.

v2.1: Re-index Qdrant trước khi đánh giá lại, dùng canonical_taxonomy +
      deterministic_checks + compute_eligibility. Hỗ trợ include_passed.

Chạy trong background thread (sync SQLAlchemy).
"""
import json
import logging
import time
from datetime import date, datetime, timezone

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import settings
from app.agents.shared.capability_indexer import index_capabilities, retrieve_evidence
from app.agents.shared.canonical_taxonomy import classify_requirement, get_allowed_types
from app.agents.shared.deterministic_checks import evaluate_financial_requirement
from app.agents.shared.eligibility_prompt import ELIGIBILITY_INSTRUCTION
from app.agents.shared.eligibility_score import compute_eligibility
from app.agents.shared.llm_client import call_llm_json
from app.agents.shared.visibility import refresh_scores, visible_results
from app.core.normalize import conclusion_is_pass

logger = logging.getLogger(__name__)


def _sync_engine():
    url = settings.DATABASE_URL_SYNC
    if "psycopg2" not in url and "+asyncpg" not in url:
        url = url.replace("postgresql://", "postgresql+psycopg2://")
    return create_engine(url, echo=False)


def reevaluate_current_tender(
    tender_id: str, company_id: str, requirement_id: str | None,
    include_passed: bool = False,
) -> dict:
    """
    Re-evaluate the current tender after activity completion.

    Args:
        requirement_id: If given, re-evaluate only that requirement (any status).
        include_passed: If True, re-evaluate ALL requirements including PASS
            (detects downgrade when evidence removed/expired).

    Called from background thread.
    """
    logger.info(f"[reevaluate_current] tender={tender_id[:8]} req={requirement_id} include_passed={include_passed}")

    # Track cost for this reevaluation
    from app.agents.shared.cost_tracker import reset_tracker, get_tracker
    reset_tracker()

    engine = _sync_engine()
    try:
        # Re-index Qdrant from DB before re-evaluation
        capabilities = _load_capabilities(engine, company_id)
        if capabilities:
            index_capabilities(company_id, capabilities)
            logger.info(f"[reevaluate_current] Re-indexed Qdrant for company={company_id[:8]}")

        with Session(engine) as session:
            row = session.execute(text(
                "SELECT title, ai_analysis_result FROM tenders WHERE id = :id"
            ), {"id": tender_id}).fetchone()
            if not row:
                return {"error": "Tender not found"}
            title, analysis_json = row

        result = _reevaluate_tender(
            engine, tender_id, title, company_id, analysis_json,
            capabilities=capabilities,
            target_requirement_id=requirement_id,
            include_passed=include_passed,
        )
        logger.info(
            f"[reevaluate_current] tender={tender_id[:8]}: "
            f"{result['reevaluated']} re-evaluated, {result['upgraded']} upgraded"
        )
        return result
    except Exception as e:
        logger.error(f"[reevaluate_current] FAILED: {e}", exc_info=True)
        return {"error": str(e)}
    finally:
        engine.dispose()


def _load_capabilities(engine, company_id: str) -> dict:
    """Load capabilities from DB for re-indexing."""
    try:
        with Session(engine) as session:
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

            # Approved supplementary suggestions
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
    except Exception as e:
        logger.warning(f"[_load_capabilities] Failed: {e}")
        return {}


def run_cascade_reevaluation(company_id: str, event_id: str, source_tender_id: str | None = None) -> dict:
    """
    Re-evaluate FAILED/INSUFFICIENT requirements across all ANALYZED tenders
    for the given company. Returns summary of changes.

    Called from background thread after activity completion.
    """
    logger.info(f"[reevaluate] START company={company_id[:8]} event={event_id[:8]}")
    t0 = time.time()
    engine = _sync_engine()
    summary = {"tenders_checked": 0, "requirements_reevaluated": 0, "upgraded": 0, "details": []}

    try:
        with Session(engine) as session:
            # Find all ANALYZED tenders for this company
            rows = session.execute(text(
                "SELECT id, title, ai_analysis_result FROM tenders "
                "WHERE company_id = :cid AND UPPER(status) = 'ANALYZED' "
                "AND ai_analysis_result IS NOT NULL"
            ), {"cid": company_id}).fetchall()

            # Exclude the source tender — it's already re-evaluated by reevaluate_current_tender
            if source_tender_id:
                rows = [r for r in rows if str(r[0]) != source_tender_id]

            if not rows:
                logger.info("[reevaluate] No other ANALYZED tenders to cascade")
                return summary

            summary["tenders_checked"] = len(rows)

        # Process each tender (OTHER tenders only)
        for tender_id, tender_title, analysis_json in rows:
            tender_detail = _reevaluate_tender(
                engine, str(tender_id), tender_title, company_id, analysis_json,
            )
            if tender_detail["upgraded"] > 0:
                summary["details"].append(tender_detail)
                summary["requirements_reevaluated"] += tender_detail["reevaluated"]
                summary["upgraded"] += tender_detail["upgraded"]

        # Update the event record with reevaluation results
        with Session(engine) as session:
            session.execute(text(
                "UPDATE capability_events SET reevaluation_result = :r WHERE id = :eid"
            ), {"r": json.dumps(summary, ensure_ascii=False), "eid": event_id})
            session.commit()

        elapsed = round(time.time() - t0, 1)
        logger.info(
            f"[reevaluate] DONE in {elapsed}s: "
            f"{summary['tenders_checked']} tenders, "
            f"{summary['requirements_reevaluated']} re-evaluated, "
            f"{summary['upgraded']} upgraded"
        )
        return summary

    except Exception as e:
        logger.error(f"[reevaluate] FAILED: {e}", exc_info=True)
        return summary
    finally:
        engine.dispose()


def _reevaluate_tender(
    engine, tender_id: str, tender_title: str, company_id: str, analysis_json,
    capabilities: dict | None = None,
    target_requirement_id: str | None = None,
    include_passed: bool = False,
) -> dict:
    """Re-evaluate requirements for one tender.

    Args:
        target_requirement_id: Re-evaluate only this requirement (any status).
        include_passed: Re-evaluate ALL including PASS (detect downgrades).
        capabilities: Pre-loaded capabilities dict (for financial checks).
    """
    detail = {"tender_id": tender_id, "title": tender_title, "reevaluated": 0, "upgraded": 0, "downgraded": 0, "changes": []}

    try:
        analysis = json.loads(analysis_json) if isinstance(analysis_json, str) else analysis_json
    except (json.JSONDecodeError, TypeError):
        return detail

    matching = analysis.get("matching", {})
    matching_results = matching.get("matching_results", [])
    requirements = analysis.get("requirements", [])
    if not matching_results:
        return detail

    financials = (capabilities or {}).get("financials", [])
    today_iso = date.today().isoformat()

    # Tiêu chí đã xoá mềm: không chấm lại, không tính vào số liệu và mô tả
    with Session(engine) as session:
        hidden = {row[0] for row in session.execute(text(
            "SELECT requirement_id FROM tender_deletions WHERE tender_id = :id "
            "AND requirement_id IS NOT NULL AND restored_at IS NULL AND superseded_at IS NULL"
        ), {"id": tender_id})}

    # Filter requirements to re-evaluate
    to_reevaluate = []
    for i, m in enumerate(matching_results):
        if target_requirement_id:
            # Targeted: re-evaluate this specific requirement (any status)
            if m.get("requirement_id") == target_requirement_id:
                to_reevaluate.append((i, m))
        else:
            # Chỉ re-evaluate Không đạt + Chưa đủ căn cứ — Pass giữ nguyên
            conclusion = m.get("conclusion", "")
            if not conclusion_is_pass(conclusion):
                to_reevaluate.append((i, m))

    to_reevaluate = [(i, m) for i, m in to_reevaluate if m.get("requirement_id") not in hidden]
    if not to_reevaluate:
        return detail

    logger.info(f"[reevaluate] Tender {tender_id[:8]}: {len(to_reevaluate)} requirements to re-evaluate")
    changed = False

    for idx, req in to_reevaluate:
        req_text = req.get("raw_text", "")
        if not req_text:
            continue

        detail["reevaluated"] += 1
        old_conclusion = req.get("conclusion", "")

        # Classify → filter Qdrant + context
        canonical_key = req.get("canonical_key") or classify_requirement(req)
        allowed_types = get_allowed_types(canonical_key)

        # Financial context (bổ sung cho AI, không thay thế)
        financial_context = ""
        fin_result = evaluate_financial_requirement(req, financials, canonical_key)
        if fin_result is not None:
            financial_context = (
                f"\n\nKIỂM TRA SỐ HỌC (Python):\n"
                f"Kết luận: {fin_result['conclusion']}\n"
                f"Chi tiết: {fin_result['reasoning']}\n"
                f"Bằng chứng: {', '.join(fin_result.get('evidence_used', []))}"
            )

        # Retrieve evidence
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
            f'{{"requirement_id":"{req.get("requirement_id", "")}","conclusion":"Đạt|Không đạt|Chưa đủ căn cứ",'
            f'"evidence_used":["tên"],"reasoning":"giải thích","gap":null}}\n\n'
            f'TIÊU CHÍ: {req_text}\nLOẠI: {req.get("type", "bắt buộc")}\n'
            f'PHÂN LOẠI: {canonical_key}\n\n'
            f'BẰNG CHỨNG (MỚI CẬP NHẬT):\n{evidence_text}'
            f'{financial_context}'
        )

        try:
            result = call_llm_json(prompt=prompt, temperature=0, max_tokens=500, step="reevaluate")
            new_conclusion = result.get("conclusion", "")

            matching_results[idx].update({
                "conclusion": new_conclusion,
                "reasoning": result.get("reasoning", ""),
                "evidence_used": result.get("evidence_used", []),
                "gap": result.get("gap") if not conclusion_is_pass(new_conclusion) else None,
                "reevaluated_at": datetime.now(timezone.utc).isoformat(),
                "previous_conclusion": old_conclusion,
                "canonical_key": canonical_key,
                "concluded_by": "ai",
                "ai_conclusion": new_conclusion,
            })
            changed = True
            _track_change(detail, req, old_conclusion, new_conclusion, result.get("reasoning", ""))

        except Exception as e:
            logger.warning(f"[reevaluate] LLM error for req {req.get('requirement_id')}: {e}")

    if changed:
        # Recount (chỉ trên tiêu chí còn hiệu lực)
        analysis["matching"]["matching_results"] = matching_results
        refresh_scores(analysis, hidden)
        active = visible_results(matching_results, hidden)
        passed = analysis["matching"]["summary"]["passed"]
        failed = analysis["matching"]["summary"]["failed"]
        total = len(active)
        analysis["matching"]["last_reevaluated_at"] = datetime.now(timezone.utc).isoformat()

        # LLM win probability (SmartBot via step config)
        try:
            req_lines = []
            for m in active:
                conclusion = m.get("conclusion", "?")
                rtext = (m.get("raw_text") or "")[:80]
                upgraded = ""
                if m.get("previous_conclusion"):
                    upgraded = f" [MỚI CẬP NHẬT: trước={m['previous_conclusion']}]"
                req_lines.append(f"- ({m.get('type') or 'bắt buộc'}) {conclusion}{upgraded} — {rtext}")

            remaining_gaps = [
                m.get("gap", "") for m in active
                if m.get("gap") and not conclusion_is_pass(m.get("conclusion", ""))
            ]

            win_result = call_llm_json(step="calculate_win",
                prompt=(
                    ELIGIBILITY_INSTRUCTION
                    + 'Dựa trên kết quả đối chiếu MỚI NHẤT.\n'
                    f'GÓI THẦU: {tender_title}\n\n'
                    f'TỔNG QUAN: Đạt={passed}/{total}, Không đạt={failed}, '
                    f'Chưa đủ căn cứ={total - passed - failed}, Gaps={len(remaining_gaps)}\n\n'
                    f'CHI TIẾT TỪNG TIÊU CHÍ:\n' + "\n".join(req_lines) + '\n\n'
                    f'GAPS CÒN LẠI: {json.dumps(remaining_gaps, ensure_ascii=False) if remaining_gaps else "Không còn gap"}'
                ),
                temperature=0,
            )
        except Exception as e:
            logger.warning(f"[reevaluate] Eligibility description LLM failed: {e}")
            win_result = {"reasoning": f"Đạt {passed}/{total} tiêu chí."}

        win_result.update(compute_eligibility(active))

        analysis["win_probability"] = win_result
        analysis.pop("description_stale", None)

        # Accumulate cost from this reevaluation
        from app.agents.shared.cost_tracker import get_tracker
        reeval_cost = get_tracker().summary()
        old_cost = analysis.get("cost", {})
        analysis["cost"] = {
            "total_cost_usd": round((old_cost.get("total_cost_usd", 0) or 0) + (reeval_cost.get("total_cost_usd", 0) or 0), 6),
            "total_calls": (old_cost.get("total_calls", 0) or 0) + (reeval_cost.get("total_calls", 0) or 0),
            "total_tokens": (old_cost.get("total_tokens", 0) or 0) + (reeval_cost.get("total_tokens", 0) or 0),
            "total_duration_s": round((old_cost.get("total_duration_s", 0) or 0) + (reeval_cost.get("total_duration_s", 0) or 0), 1),
            "details": (old_cost.get("details", []) or []) + (reeval_cost.get("details", []) or []),
        }

        # Save
        with Session(engine) as session:
            session.execute(text(
                "UPDATE tenders SET ai_analysis_result = :a, "
                "win_probability = :wp, updated_at = now() "
                "WHERE id = :tid"
            ), {
                "a": json.dumps(analysis, ensure_ascii=False, default=str),
                "wp": win_result.get("win_probability"),
                "tid": tender_id,
            })
            session.commit()

        _sync_activities_after_reevaluation(engine, tender_id, detail.get("changes", []))
        logger.info(f"[reevaluate] Updated tender {tender_id[:8]}: {detail['upgraded']} upgraded, {detail['downgraded']} downgraded")

    return detail


def _track_change(detail: dict, req: dict, old_conclusion: str, new_conclusion: str, reasoning: str):
    """Track upgrade/downgrade changes."""
    if conclusion_is_pass(new_conclusion) and not conclusion_is_pass(old_conclusion):
        detail["upgraded"] += 1
        detail["changes"].append({
            "requirement_id": req.get("requirement_id"),
            "raw_text": req.get("raw_text", "")[:100],
            "old_conclusion": old_conclusion,
            "new_conclusion": new_conclusion,
            "new_reasoning": reasoning,
            "direction": "upgrade",
        })
    elif not conclusion_is_pass(new_conclusion) and conclusion_is_pass(old_conclusion):
        detail["downgraded"] += 1
        detail["changes"].append({
            "requirement_id": req.get("requirement_id"),
            "raw_text": req.get("raw_text", "")[:100],
            "old_conclusion": old_conclusion,
            "new_conclusion": new_conclusion,
            "new_reasoning": reasoning,
            "direction": "downgrade",
        })


def _sync_activities_after_reevaluation(engine, tender_id: str, changes: list[dict]):
    """Mark activities as SKIPPED when their requirement was upgraded to Đạt."""
    if not changes:
        return

    upgraded_req_ids = [c["requirement_id"] for c in changes if c.get("requirement_id")]
    if not upgraded_req_ids:
        return

    try:
        with Session(engine) as session:
            # Find TODO/IN_PROGRESS activities linked to upgraded requirements
            placeholders = ", ".join(f":r{i}" for i in range(len(upgraded_req_ids)))
            params = {"tid": tender_id}
            params.update({f"r{i}": rid for i, rid in enumerate(upgraded_req_ids)})

            result = session.execute(text(
                f"UPDATE tender_activities SET status = 'DONE', "
                f"completion_type = 'auto_reevaluate', "
                f"completion_note = 'AI tự động hoàn thành — tiêu chí đã Đạt sau đánh giá lại từ hồ sơ năng lực', "
                f"completed_at = now(), "
                f"updated_at = now() "
                f"WHERE tender_id = :tid AND requirement_id IN ({placeholders}) "
                f"AND UPPER(status) IN ('TODO', 'IN_PROGRESS')"
            ), params)
            skipped = result.rowcount
            session.commit()

            if skipped:
                logger.info(f"[sync_activities] Skipped {skipped} activities for upgraded requirements: {upgraded_req_ids}")
    except Exception as e:
        logger.warning(f"[sync_activities] Failed: {e}")
