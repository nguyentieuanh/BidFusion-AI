"""
Cascade re-evaluation: khi HSNL thay đổi → re-evaluate các tiêu chí
FAILED/INSUFFICIENT ở tất cả gói thầu đang mở của company.

Chạy trong background thread (sync SQLAlchemy).
"""
import json
import logging
import time
from datetime import datetime, timezone

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import settings
from app.agents.shared.capability_indexer import retrieve_evidence
from app.agents.shared.llm_client import call_llm_json
from app.core.normalize import conclusion_is_pass, conclusion_is_fail

logger = logging.getLogger(__name__)


def _sync_engine():
    url = settings.DATABASE_URL_SYNC
    if "psycopg2" not in url and "+asyncpg" not in url:
        url = url.replace("postgresql://", "postgresql+psycopg2://")
    return create_engine(url, echo=False)


def reevaluate_current_tender(tender_id: str, company_id: str, requirement_id: str | None) -> dict:
    """
    Re-evaluate the current tender after activity completion.
    If requirement_id is provided, only re-evaluate that specific requirement.
    Otherwise, re-evaluate all FAILED/INSUFFICIENT requirements.
    Then recalculate win probability.

    Called from background thread.
    """
    logger.info(f"[reevaluate_current] tender={tender_id[:8]} req={requirement_id}")
    engine = _sync_engine()
    try:
        with Session(engine) as session:
            row = session.execute(text(
                "SELECT title, ai_analysis_result FROM tenders WHERE id = :id"
            ), {"id": tender_id}).fetchone()
            if not row:
                return {"error": "Tender not found"}
            title, analysis_json = row

        result = _reevaluate_tender(
            engine, tender_id, title, company_id, analysis_json,
            target_requirement_id=requirement_id,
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
    target_requirement_id: str | None = None,
) -> dict:
    """Re-evaluate requirements for one tender.

    If target_requirement_id is given, re-evaluate only that requirement (regardless of status).
    Otherwise, re-evaluate all FAILED/INSUFFICIENT requirements.
    """
    detail = {"tender_id": tender_id, "title": tender_title, "reevaluated": 0, "upgraded": 0, "changes": []}

    try:
        analysis = json.loads(analysis_json) if isinstance(analysis_json, str) else analysis_json
    except (json.JSONDecodeError, TypeError):
        return detail

    matching = analysis.get("matching", {})
    matching_results = matching.get("matching_results", [])
    if not matching_results:
        return detail

    # Filter requirements to re-evaluate
    to_reevaluate = []
    for i, m in enumerate(matching_results):
        if target_requirement_id:
            # Targeted: re-evaluate this specific requirement (any status)
            if m.get("requirement_id") == target_requirement_id:
                to_reevaluate.append((i, m))
        else:
            # Cascade: only re-evaluate FAILED or INSUFFICIENT
            conclusion = m.get("conclusion", "")
            if conclusion_is_fail(conclusion) or (
                not conclusion_is_pass(conclusion) and not conclusion_is_fail(conclusion)
            ):
                to_reevaluate.append((i, m))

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

        # Retrieve fresh evidence from updated Qdrant
        evidence = retrieve_evidence(company_id, req_text, top_k=5)
        evidence_text = "\n".join([
            f"- [{e['evidence_type']}] {e['source_name']}: {e['text']}"
            for e in evidence[:3]
        ])

        prompt = (
            f'Đánh giá DN có đáp ứng tiêu chí HSMT không. Trả JSON thuần:\n'
            f'{{"requirement_id":"{req.get("requirement_id", "")}","conclusion":"Đạt|Không đạt|Chưa đủ căn cứ",'
            f'"evidence_used":["tên"],"reasoning":"giải thích","gap":null}}\n\n'
            f'TIÊU CHÍ: {req_text}\nLOẠI: {req.get("type", "bắt buộc")}\n\n'
            f'BẰNG CHỨNG (MỚI CẬP NHẬT):\n{evidence_text}'
        )

        try:
            result = call_llm_json(prompt=prompt, model="V Flash", temperature=0, max_tokens=500, step="reevaluate")
            new_conclusion = result.get("conclusion", "")

            # Always update the matching result with fresh evaluation
            matching_results[idx]["conclusion"] = new_conclusion
            matching_results[idx]["reasoning"] = result.get("reasoning", "")
            matching_results[idx]["evidence_used"] = result.get("evidence_used", [])
            matching_results[idx]["gap"] = result.get("gap") if not conclusion_is_pass(new_conclusion) else None
            matching_results[idx]["reevaluated_at"] = datetime.now(timezone.utc).isoformat()
            matching_results[idx]["previous_conclusion"] = old_conclusion
            changed = True

            # Track upgrades (was fail/insufficient → now pass)
            if conclusion_is_pass(new_conclusion) and not conclusion_is_pass(old_conclusion):
                detail["upgraded"] += 1
                detail["changes"].append({
                    "requirement_id": req.get("requirement_id"),
                    "raw_text": req_text[:100],
                    "old_conclusion": old_conclusion,
                    "new_conclusion": new_conclusion,
                    "new_reasoning": result.get("reasoning", ""),
                })

        except Exception as e:
            logger.warning(f"[reevaluate] LLM error for req {req.get('requirement_id')}: {e}")

    # If anything changed, update the tender's analysis and win_probability
    if changed:
        # Recount
        passed = sum(1 for m in matching_results if conclusion_is_pass(m.get("conclusion")))
        failed = sum(1 for m in matching_results if conclusion_is_fail(m.get("conclusion")))
        total = len(matching_results)
        gaps = sum(1 for m in matching_results if m.get("gap"))

        analysis["matching"]["matching_results"] = matching_results
        analysis["matching"]["summary"] = {
            "total": total, "passed": passed, "failed": failed,
            "insufficient": total - passed - failed, "gaps": gaps,
        }
        analysis["matching"]["last_reevaluated_at"] = datetime.now(timezone.utc).isoformat()

        # Recalculate win probability — with full context
        try:
            # Build detailed per-requirement status for LLM
            req_lines = []
            for m in matching_results:
                rid = m.get("requirement_id", "?")
                conclusion = m.get("conclusion", "?")
                rtext = (m.get("raw_text") or "")[:80]
                upgraded = ""
                if m.get("previous_conclusion"):
                    upgraded = f" [MỚI CẬP NHẬT: trước={m['previous_conclusion']}]"
                req_lines.append(f"- {rid}: {conclusion}{upgraded} — {rtext}")
            req_summary = "\n".join(req_lines)

            # Remaining gaps (only from requirements that are still NOT passed)
            remaining_gaps = [
                m.get("gap", "") for m in matching_results
                if m.get("gap") and not conclusion_is_pass(m.get("conclusion", ""))
            ]

            win_result = call_llm_json(step="calculate_win", 
                prompt=(
                    f'Đánh giá khả năng trúng thầu dựa trên kết quả đối chiếu MỚI NHẤT. Trả JSON thuần:\n'
                    f'{{"win_probability":0.0-1.0,"confidence_level":"high|medium|low",'
                    f'"strengths":["..."],"weaknesses":["..."],"reasoning":"..."}}\n\n'
                    f'GÓI THẦU: {tender_title}\n\n'
                    f'TỔNG QUAN: Đạt={passed}/{total}, Không đạt={failed}, '
                    f'Chưa đủ căn cứ={total - passed - failed}, Gaps còn lại={len(remaining_gaps)}\n\n'
                    f'CHI TIẾT TỪNG TIÊU CHÍ:\n{req_summary}\n\n'
                    f'LƯU Ý: Các tiêu chí đánh dấu [MỚI CẬP NHẬT] là DN vừa bổ sung bằng chứng thành công. '
                    f'Hãy cân nhắc tiến bộ này khi đánh giá khả năng trúng thầu.\n\n'
                    f'GAPS CÒN LẠI: {json.dumps(remaining_gaps, ensure_ascii=False) if remaining_gaps else "Không còn gap"}'
                ),
                model="V Flash", temperature=0, max_tokens=1000,
            )
            analysis["win_probability"] = win_result
        except Exception as e:
            logger.warning(f"[reevaluate] Win probability recalc failed: {e}")
            win_result = analysis.get("win_probability", {})

        # Save updated analysis to DB
        with Session(engine) as session:
            session.execute(text(
                "UPDATE tenders SET ai_analysis_result = :a, "
                "win_probability = :wp, updated_at = now() "
                "WHERE id = :tid"
            ), {
                "a": json.dumps(analysis, ensure_ascii=False),
                "wp": win_result.get("win_probability") if isinstance(win_result, dict) else None,
                "tid": tender_id,
            })
            session.commit()

        # Sync activities: mark upgraded requirements' activities as SKIPPED
        _sync_activities_after_reevaluation(engine, tender_id, detail.get("changes", []))

        logger.info(f"[reevaluate] Updated tender {tender_id[:8]}: {detail['upgraded']} requirements upgraded")

    return detail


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
