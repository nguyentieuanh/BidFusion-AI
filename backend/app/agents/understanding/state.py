from typing import Any, TypedDict


class UnderstandingState(TypedDict, total=False):
    raw_documents: list[dict[str, Any]]
    document_map: dict[str, Any]
    structured_tender_data: dict[str, Any]
    requirements: list[dict[str, Any]]
    classified_requirements: list[dict[str, Any]]
    ambiguity_flags: list[dict[str, Any]]
    errors: list[str]
