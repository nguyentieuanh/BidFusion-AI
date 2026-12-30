from typing import Any, TypedDict


class DocumentState(TypedDict, total=False):
    tender_data: dict[str, Any]
    compliance_results: list[dict[str, Any]]
    portfolio: dict[str, Any]
    dependency_plan: dict[str, Any]
    capability_profile: str
    technical_proposal: str
    filled_forms: list[dict[str, Any]]
    qa_results: list[dict[str, Any]]
    errors: list[str]
