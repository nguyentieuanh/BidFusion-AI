import json
from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.shared.embeddings import get_embeddings
from app.agents.shared.vector_store import search_vectors
from app.agents.document.prompts.technical_proposal import TECHNICAL_PROPOSAL_PROMPT
from app.agents.document.state import DocumentState


async def generate_proposal(state: DocumentState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    tender_data = state.get("tender_data", {})
    portfolio = state.get("portfolio", {})
    llm = get_llm(VNPTModel.V_SWIFT)
    embeddings = get_embeddings()

    try:
        query = "giải pháp kỹ thuật phương pháp thực hiện triển khai dự án"
        query_vector = await embeddings.aembed_query(query)
        rag_results = await search_vectors(
            collection_name="technical_library",
            query_vector=query_vector,
            limit=10,
        )
        context = "\n---\n".join(
            r.payload.get("text", "") for r in rag_results if r.payload
        )
    except Exception:
        context = ""

    try:
        chain = TECHNICAL_PROPOSAL_PROMPT | llm
        result = await chain.ainvoke({
            "tender_info": json.dumps(tender_data, ensure_ascii=False, indent=2)[:5000],
            "portfolio_summary": json.dumps(portfolio, ensure_ascii=False, indent=2)[:3000],
            "technical_context": context[:5000],
        })
        technical_proposal = result.content
    except Exception as e:
        errors.append(f"generate_proposal: Lỗi tạo đề xuất kỹ thuật: {e}")
        technical_proposal = ""

    return {"technical_proposal": technical_proposal, "errors": errors}
