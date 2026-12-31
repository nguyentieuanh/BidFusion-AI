"""Pipeline state — shared across all nodes in the main graph."""
from typing import TypedDict


class PipelineState(TypedDict, total=False):
    # Input
    tender_id: str

    # Loaded from DB
    company_id: str
    tender_title: str
    tender_code: str
    estimated_value: int
    procuring_entity: str
    pdf_path: str
    work_dir: str
    capabilities: dict

    # Stage 1: Understand
    markdown_path: str
    total_pages: int
    extraction_method: str
    toc: dict
    requirements: list[dict]

    # Stage 2: Verify
    capability_collection: str
    matching_results: list[dict]
    matching_summary: dict
    win_probability: dict

    # Pipeline meta
    errors: list[str]
    status: str
    current_node: str
    node_timings: dict
    cost: dict
