from typing import Any, TypedDict


class EvidenceMatchingState(TypedDict, total=False):
    requirements: list[dict[str, Any]]
    company_id: str
    evidence_results: list[dict[str, Any]]
    scored_evidence: list[dict[str, Any]]
    validity_results: list[dict[str, Any]]
    compliance_results: list[dict[str, Any]]
    gaps: list[dict[str, Any]]
    errors: list[str]
