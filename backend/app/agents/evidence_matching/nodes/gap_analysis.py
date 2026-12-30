from typing import Any

from app.agents.evidence_matching.state import EvidenceMatchingState


async def gap_analysis(state: EvidenceMatchingState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    compliance_results = state.get("compliance_results", [])
    requirements = state.get("requirements", [])
    gaps: list[dict[str, Any]] = []

    req_map = {r.get("id", ""): r for r in requirements}

    for cr in compliance_results:
        req_id = cr.get("requirement_id", "")
        req = req_map.get(req_id, {})
        status = cr.get("status", "")
        score = cr.get("score", 0)

        if status in ("khong_du_bang_chung", "khong_dat", "loi"):
            severity = "critical" if req.get("is_mandatory", False) else "warning"
            gaps.append({
                "requirement_id": req_id,
                "requirement_text": req.get("text", "")[:200],
                "category": req.get("category", ""),
                "gap_type": status,
                "severity": severity,
                "current_score": score,
                "max_score": req.get("max_score"),
                "suggestion": _suggest_action(status, req),
            })
        elif status == "mot_phan" and score < (req.get("max_score", 100) or 100) * 0.7:
            gaps.append({
                "requirement_id": req_id,
                "requirement_text": req.get("text", "")[:200],
                "category": req.get("category", ""),
                "gap_type": "partial",
                "severity": "improvement",
                "current_score": score,
                "max_score": req.get("max_score"),
                "suggestion": "Bổ sung thêm bằng chứng để tăng điểm",
            })

    gaps.sort(key=lambda g: {"critical": 0, "warning": 1, "improvement": 2}.get(g["severity"], 3))

    return {"gaps": gaps, "errors": errors}


def _suggest_action(status: str, req: dict[str, Any]) -> str:
    category = req.get("category", "")
    suggestions = {
        "TCDG_KyThuat": "Chuẩn bị tài liệu kỹ thuật, catalog, datasheet sản phẩm",
        "TCDG_KinhNghiem": "Thu thập hợp đồng tương tự, biên bản nghiệm thu",
        "TCDG_TaiChinh": "Chuẩn bị báo cáo tài chính, xác nhận ngân hàng",
        "TCDG_NhanSu": "Chuẩn bị CV, bằng cấp, chứng chỉ nhân sự",
        "TCDG_PhapLy": "Chuẩn bị giấy phép, chứng nhận còn hiệu lực",
        "TCDG_TienDo": "Xây dựng kế hoạch tiến độ chi tiết",
        "TCDG_GiaiPhap": "Soạn giải pháp kỹ thuật chi tiết",
    }
    base = suggestions.get(category, "Bổ sung bằng chứng phù hợp")
    if status == "khong_du_bang_chung":
        return f"THIẾU BẰNG CHỨNG: {base}"
    return base
