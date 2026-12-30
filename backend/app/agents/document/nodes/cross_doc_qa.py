import json
from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.document.prompts.qa_check import QA_CHECK_PROMPT
from app.agents.document.state import DocumentState


CONSISTENCY_RULES = [
    {
        "id": "company_name_match",
        "description": "Tên công ty phải nhất quán trong tất cả tài liệu",
    },
    {
        "id": "bid_price_match",
        "description": "Giá dự thầu phải nhất quán giữa đơn dự thầu và bảng giá",
    },
    {
        "id": "personnel_match",
        "description": "Danh sách nhân sự phải nhất quán giữa hồ sơ năng lực và bảng kê",
    },
    {
        "id": "date_consistency",
        "description": "Các mốc thời gian phải hợp lý và nhất quán",
    },
]


async def cross_doc_qa(state: DocumentState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    capability_profile = state.get("capability_profile", "")
    technical_proposal = state.get("technical_proposal", "")
    filled_forms = state.get("filled_forms", [])
    llm = get_llm(VNPTModel.V_FLASH)
    qa_results: list[dict[str, Any]] = []

    forms_text = json.dumps(
        [{"name": f.get("template_name", ""), "data": f.get("data", {})} for f in filled_forms],
        ensure_ascii=False,
        indent=2,
    )[:5000]

    for rule in CONSISTENCY_RULES:
        try:
            chain = QA_CHECK_PROMPT | llm
            result = await chain.ainvoke({
                "check_description": rule["description"],
                "capability_profile": capability_profile[:3000],
                "technical_proposal": technical_proposal[:3000],
                "forms_data": forms_text,
            })
            check_result = json.loads(result.content)
            qa_results.append({
                "rule_id": rule["id"],
                "description": rule["description"],
                "passed": check_result.get("passed", False),
                "issues": check_result.get("issues", []),
                "suggestions": check_result.get("suggestions", []),
            })
        except json.JSONDecodeError:
            qa_results.append({
                "rule_id": rule["id"],
                "description": rule["description"],
                "passed": False,
                "issues": ["Không thể phân tích kết quả kiểm tra"],
                "suggestions": [],
            })
        except Exception as e:
            errors.append(f"cross_doc_qa: Lỗi kiểm tra '{rule['id']}': {e}")

    return {"qa_results": qa_results, "errors": errors}
