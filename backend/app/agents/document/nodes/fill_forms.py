import json
from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.document.state import DocumentState

FORM_TEMPLATES = [
    {
        "id": "don_du_thau",
        "name": "Đơn dự thầu",
        "fields": ["ten_nha_thau", "dia_chi", "dien_thoai", "gia_du_thau", "thoi_gian_hieu_luc", "bao_dam_du_thau"],
    },
    {
        "id": "bang_ke_kinh_nghiem",
        "name": "Bảng kê khai kinh nghiệm",
        "fields": ["ten_hop_dong", "ben_giao_thau", "gia_tri", "thoi_gian", "tinh_trang"],
    },
    {
        "id": "bang_ke_nhan_su",
        "name": "Bảng kê khai nhân sự chủ chốt",
        "fields": ["ho_ten", "vi_tri", "trinh_do", "kinh_nghiem", "chung_chi"],
    },
]


async def fill_forms(state: DocumentState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    tender_data = state.get("tender_data", {})
    compliance_results = state.get("compliance_results", [])
    llm = get_llm(VNPTModel.V_FLASH)
    filled_forms: list[dict[str, Any]] = []

    for template in FORM_TEMPLATES:
        try:
            prompt = (
                f"Điền biểu mẫu '{template['name']}' dựa trên thông tin gói thầu và kết quả đánh giá.\n"
                f"Các trường cần điền: {', '.join(template['fields'])}\n\n"
                f"Thông tin gói thầu: {json.dumps(tender_data, ensure_ascii=False)[:3000]}\n\n"
                f"Trả về JSON object với key là tên trường, value là giá trị điền vào. "
                f"Nếu không có thông tin, để giá trị '[CẦN BỔ SUNG]'."
            )
            result = await llm.ainvoke(prompt)
            form_data = json.loads(result.content)
            filled_forms.append({
                "template_id": template["id"],
                "template_name": template["name"],
                "data": form_data,
                "status": "filled",
            })
        except json.JSONDecodeError:
            filled_forms.append({
                "template_id": template["id"],
                "template_name": template["name"],
                "data": {},
                "status": "parse_error",
            })
        except Exception as e:
            errors.append(f"fill_forms: Lỗi điền biểu mẫu '{template['name']}': {e}")
            filled_forms.append({
                "template_id": template["id"],
                "template_name": template["name"],
                "data": {},
                "status": "error",
            })

    return {"filled_forms": filled_forms, "errors": errors}
