import json
from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.shared.embeddings import get_embeddings
from app.agents.shared.vector_store import search_vectors
from app.agents.document.prompts.capability_profile import CAPABILITY_PROFILE_PROMPT
from app.agents.document.state import DocumentState


async def generate_capability(state: DocumentState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    tender_data = state.get("tender_data", {})
    compliance_results = state.get("compliance_results", [])
    llm = get_llm(VNPTModel.V_SWIFT)
    embeddings = get_embeddings()

    try:
        query = "hồ sơ năng lực công ty kinh nghiệm dự án nhân sự thiết bị"
        query_vector = await embeddings.aembed_query(query)
        rag_results = await search_vectors(
            collection_name="company_profile",
            query_vector=query_vector,
            limit=10,
        )
        context = "\n---\n".join(
            r.payload.get("text", "") for r in rag_results if r.payload
        )
    except Exception:
        context = ""

    try:
        chain = CAPABILITY_PROFILE_PROMPT | llm
        result = await chain.ainvoke({
            "tender_info": json.dumps(tender_data, ensure_ascii=False, indent=2)[:5000],
            "compliance_summary": json.dumps(compliance_results, ensure_ascii=False, indent=2)[:3000],
            "company_context": context[:5000],
        })
        capability_profile = result.content
    except Exception as e:
        errors.append(f"generate_capability: Lỗi tạo hồ sơ năng lực: {e}")
        capability_profile = ""

    return {"capability_profile": capability_profile, "errors": errors}
