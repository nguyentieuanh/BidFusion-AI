from typing import Any

from app.agents.document.state import DocumentState


DOCUMENT_TYPES = [
    {
        "id": "capability_profile",
        "name": "Hồ sơ năng lực",
        "priority": 1,
        "depends_on": [],
    },
    {
        "id": "technical_proposal",
        "name": "Đề xuất kỹ thuật",
        "priority": 1,
        "depends_on": [],
    },
    {
        "id": "forms",
        "name": "Biểu mẫu",
        "priority": 2,
        "depends_on": [],
    },
]


async def dependency_plan(state: DocumentState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    tender_data = state.get("tender_data", {})

    try:
        required_docs = list(DOCUMENT_TYPES)

        tieu_chuan = tender_data.get("tieu_chuan_danh_gia", [])
        if isinstance(tieu_chuan, list):
            for tc in tieu_chuan:
                tc_lower = str(tc).lower()
                if "năng lực" in tc_lower:
                    for doc in required_docs:
                        if doc["id"] == "capability_profile":
                            doc["priority"] = 0
                elif "kỹ thuật" in tc_lower:
                    for doc in required_docs:
                        if doc["id"] == "technical_proposal":
                            doc["priority"] = 0

        required_docs.sort(key=lambda d: d["priority"])

        plan = {
            "documents": required_docs,
            "generation_order": [d["id"] for d in required_docs],
            "parallel_groups": [
                [d["id"] for d in required_docs if d["priority"] == p]
                for p in sorted(set(d["priority"] for d in required_docs))
            ],
        }
    except Exception as e:
        errors.append(f"dependency_plan: Lỗi lập kế hoạch: {e}")
        plan = {"documents": DOCUMENT_TYPES, "generation_order": [], "parallel_groups": []}

    return {"dependency_plan": plan, "errors": errors}
