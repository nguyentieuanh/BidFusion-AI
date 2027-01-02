"""
Capability RAG: Embed hồ sơ năng lực doanh nghiệp → Qdrant.

Nghiệp vụ đúng:
- Hồ sơ năng lực DN (HĐ, nhân sự, chứng chỉ, tài chính) = BẰNG CHỨNG → embed vào Qdrant
- Yêu cầu HSMT = CÂU HỎI → dùng để query Qdrant tìm bằng chứng phù hợp
- LLM nhận: yêu cầu + top-K bằng chứng retrieved → đánh giá 3 tầng

Collection: capability_{company_id[:8]}
Mỗi vector payload: text, type (contract/personnel/financial/cert/partner/equipment), source_id, metadata
"""
import json
import logging
import time
from dataclasses import dataclass, field

from datetime import date

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue, MatchAny

from app.config import settings
from app.agents.shared.rag_indexer import _embed_texts, EMBED_DIM

logger = logging.getLogger(__name__)

COLLECTION_PREFIX = "capability_"


@dataclass
class EvidenceChunk:
    text: str
    evidence_type: str  # contract, personnel, financial, certification, partner, equipment
    source_id: str = ""
    source_name: str = ""
    metadata: dict = field(default_factory=dict)


def build_evidence_chunks(capabilities: dict) -> list[EvidenceChunk]:
    """
    Chuyển hồ sơ năng lực DN thành chunks để embed.
    Mỗi HĐ, nhân sự, chứng chỉ... = 1 chunk với text mô tả đầy đủ.
    """
    chunks: list[EvidenceChunk] = []

    # Company overview
    company = capabilities.get("company", {})
    if company:
        text = f"Doanh nghiệp: {company.get('name', '')}. MST: {company.get('tax_code', '')}. "
        text += f"Vốn điều lệ: {company.get('charter_capital', 0):,} VND. "
        text += f"Lĩnh vực: {', '.join(company.get('industry', []) or [])}. "
        text += f"Công ty mẹ: {company.get('parent_company', '')}. "
        if company.get("established_date"):
            text += f"Thành lập: {company['established_date']}. "
        if company.get("address"):
            text += f"Địa chỉ: {company['address']}. "
        if company.get("description"):
            text += f"Giới thiệu: {company['description']}"
        chunks.append(EvidenceChunk(
            text=text, evidence_type="company",
            source_id=str(company.get("id", "")),
            source_name=company.get("name", ""),
        ))

    # Contracts — mỗi HĐ là 1 chunk
    for c in capabilities.get("contracts", []):
        val = c.get("contract_value", 0) or 0
        text = f"Hợp đồng: {c.get('contract_name', '')}. "
        text += f"Số HĐ: {c.get('contract_number', '')}. "
        text += f"Khách hàng: {c.get('client_name', '')}. "
        text += f"Giá trị: {val:,} VND. "
        text += f"Phạm vi: {c.get('scope', '')}. "
        text += f"Ký: {c.get('signed_date', '')}. Nghiệm thu: {c.get('completion_date', '')}. "
        text += f"Trạng thái: {c.get('status', '')}."
        if c.get("relevant_keywords"):
            kw = c["relevant_keywords"] if isinstance(c["relevant_keywords"], list) else []
            text += f" Từ khóa: {', '.join(kw)}."

        chunks.append(EvidenceChunk(
            text=text, evidence_type="contract",
            source_id=str(c.get("id", "")),
            source_name=c.get("contract_name", ""),
            metadata={"value": val, "client": c.get("client_name", "")},
        ))

    # Personnel — mỗi người = 1 chunk
    for p in capabilities.get("personnel", []):
        certs = p.get("certifications", []) or []
        if isinstance(certs, str):
            certs = [certs]
        text = f"Nhân sự: {p.get('full_name', '')}. "
        text += f"Vị trí: {p.get('position', '')}. "
        text += f"Chứng chỉ: {', '.join(certs) if certs else 'Không có'}. "
        text += f"Kinh nghiệm: {p.get('years_experience', 0)} năm. "
        text += f"Học vấn: {p.get('education', '')}. "
        text += f"Trạng thái: {p.get('availability', '')}."

        chunks.append(EvidenceChunk(
            text=text, evidence_type="personnel",
            source_id=str(p.get("id", "")),
            source_name=p.get("full_name", ""),
            metadata={"certifications": certs, "experience": p.get("years_experience", 0)},
        ))

    # Financials — mỗi năm = 1 chunk
    for f in capabilities.get("financials", []):
        equity = f.get("equity", 0) or 0
        revenue = f.get("revenue", 0) or 0
        text = f"Tài chính năm {f.get('year', '')}. "
        text += f"Vốn chủ sở hữu: {equity:,} VND. "
        text += f"Doanh thu: {revenue:,} VND. "
        text += f"Kiểm toán: {'Có' if f.get('audited') else 'Chưa'}"
        if f.get("auditor"):
            text += f" bởi {f['auditor']}"
        text += "."

        chunks.append(EvidenceChunk(
            text=text, evidence_type="financial",
            source_id=str(f.get("id", "")),
            source_name=f"BCTC {f.get('year', '')}",
            metadata={"equity": equity, "year": f.get("year")},
        ))

    # Certifications — with dynamic expiry check
    today = date.today()
    for c in capabilities.get("certifications", []):
        text = f"Chứng chỉ: {c.get('cert_name', '')}. "
        text += f"Cấp bởi: {c.get('issuer', '')}. "
        text += f"Ngày cấp: {c.get('issue_date', '')}. Hết hạn: {c.get('expiry_date', '')}. "
        text += f"Phạm vi: {c.get('scope', '')}. "

        # Dynamic expiry check — flag expired even if DB says status='valid'
        expiry = c.get("expiry_date")
        expired = False
        if expiry:
            try:
                exp_date = date.fromisoformat(str(expiry)[:10])
                if exp_date < today:
                    expired = True
            except (ValueError, TypeError):
                pass

        if expired:
            text += "Trạng thái: ⚠️ ĐÃ HẾT HẠN."
        else:
            text += f"Trạng thái: {c.get('status', '')}."

        chunks.append(EvidenceChunk(
            text=text, evidence_type="certification",
            source_id=str(c.get("id", "")),
            source_name=c.get("cert_name", ""),
        ))

    # Partners
    for p in capabilities.get("partners", []):
        text = f"Đối tác: {p.get('partner_name', '')}. "
        text += f"Loại: {p.get('partnership_type', '')}. "
        text += f"Năng lực: {p.get('capability', '')}. "
        text += f"Hợp tác từ: {p.get('cooperation_since', '')}."

        chunks.append(EvidenceChunk(
            text=text, evidence_type="partner",
            source_id=str(p.get("id", "")),
            source_name=p.get("partner_name", ""),
        ))

    # Equipment
    for e in capabilities.get("equipment", []):
        text = f"Thiết bị: {e.get('equipment_name', '')}. "
        text += f"Số lượng: {e.get('quantity', 0)}. "
        text += f"Tình trạng: {e.get('status_label', '')}. "
        text += f"Mô tả: {e.get('description', '')}."

        chunks.append(EvidenceChunk(
            text=text, evidence_type="equipment",
            source_id=str(e.get("id", "")),
            source_name=e.get("equipment_name", ""),
        ))

    # Approved supplementary suggestions (guarantee/legal/declaration)
    for s in capabilities.get("approved_suggestions", []):
        cap_type = s.get("capability_type", "")
        summary = s.get("summary", "")
        evidence = s.get("evidence_text", "")
        data = s.get("suggested_data", {})

        text = f"{cap_type}: {summary}. {evidence}" if evidence else f"{cap_type}: {summary}."
        if data.get("description"):
            text += f" {data['description']}"
        if data.get("content_summary"):
            text += f" {data['content_summary']}"

        chunks.append(EvidenceChunk(
            text=text, evidence_type=cap_type,
            source_id=str(s.get("id", "")),
            source_name=summary or cap_type,
            metadata=data,
        ))

    logger.info(f"Built {len(chunks)} evidence chunks from capabilities")
    return chunks


def index_capabilities(company_id: str, capabilities: dict) -> str:
    """
    Embed hồ sơ năng lực DN → Qdrant.

    Uses stable hash IDs (sha256 of source_table:record_id) so upsert
    overwrites existing points without needing to delete first.
    Activity evidence points (from uploads) are preserved.
    """
    from app.agents.shared.qdrant_sync import _build_point_id

    chunks = build_evidence_chunks(capabilities)
    if not chunks:
        logger.warning("No capability chunks to index")
        return ""

    collection_name = f"{COLLECTION_PREFIX}{company_id[:8]}"
    client = QdrantClient(url=settings.QDRANT_URL)

    # Ensure collection exists (create only if missing)
    try:
        client.get_collection(collection_name)
    except Exception:
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=EMBED_DIM, distance=Distance.COSINE),
        )

    # Embed all chunks in 1 batch
    texts = [c.text for c in chunks]
    vectors = _embed_texts(texts, node="capability_index")

    # Upsert with stable hash IDs (deterministic, no delete needed)
    now_iso = date.today().isoformat()
    points = []
    for chunk, vec in zip(chunks, vectors):
        pid = _build_point_id(chunk.evidence_type, chunk.source_id)
        points.append(PointStruct(
            id=pid,
            vector=vec,
            payload={
                "text": chunk.text,
                "evidence_type": chunk.evidence_type,
                "source_table": chunk.evidence_type,
                "source_id": chunk.source_id,
                "source_name": chunk.source_name,
                "status": "active",
                "db_updated_at": now_iso,
                "company_id": company_id,
                "metadata": chunk.metadata,
                "point_source": "capability_index",
            },
        ))

    client.upsert(collection_name=collection_name, points=points)
    logger.info(f"Indexed {len(points)} capability chunks → {collection_name} (evidence points preserved)")
    return collection_name


# ── Hybrid retrieval config ──
SCORE_THRESHOLD = 0.45
RERANK_SEMANTIC_WEIGHT = 0.70
RERANK_KEYWORD_WEIGHT = 0.30
RERANK_MIN_SCORE = 0.40
# These canonical keys get expanded top_k (8 instead of 5)
EXPANDED_TOP_K_KEYS = {"NHAN_SU_CHU_CHOT", "HD_TUONG_TU", "THIET_BI"}


def _keyword_score(requirement_text: str, evidence_text: str) -> float:
    """Simple keyword overlap score between requirement and evidence."""
    req_words = set(requirement_text.lower().split())
    ev_words = set(evidence_text.lower().split())
    if not req_words:
        return 0.0
    overlap = len(req_words & ev_words)
    return min(overlap / max(len(req_words), 1), 1.0)


def retrieve_evidence(
    company_id: str,
    requirement_text: str,
    top_k: int = 5,
    allowed_types: list[str] | None = None,
    canonical_key: str | None = None,
    evidence_type_filter: str | None = None,
) -> list[dict]:
    """Hybrid retrieval: semantic search + keyword rerank + score threshold.

    Args:
        allowed_types: List of evidence_type values for Qdrant MatchAny filter.
        canonical_key: If in EXPANDED_TOP_K_KEYS, auto-expands top_k to 8.
        evidence_type_filter: Legacy single-type filter (backward compat).
    """
    collection_name = f"{COLLECTION_PREFIX}{company_id[:8]}"
    client = QdrantClient(url=settings.QDRANT_URL)

    # Auto-expand top_k for certain requirement types
    if canonical_key and canonical_key in EXPANDED_TOP_K_KEYS:
        top_k = max(top_k, 8)

    query_vec = _embed_texts([requirement_text], node="evidence_query")[0]

    # Build filter — only active points
    conditions = [FieldCondition(key="status", match=MatchValue(value="active"))]
    if allowed_types:
        conditions.append(FieldCondition(
            key="evidence_type", match=MatchAny(any=allowed_types),
        ))
    elif evidence_type_filter:
        conditions.append(FieldCondition(
            key="evidence_type", match=MatchValue(value=evidence_type_filter),
        ))

    search_filter = Filter(must=conditions) if conditions else None

    results = client.query_points(
        collection_name=collection_name,
        query=query_vec,
        limit=top_k,
        query_filter=search_filter,
    )

    # Hybrid rerank: semantic + keyword
    evidence = []
    for hit in results.points:
        semantic = hit.score
        if semantic < SCORE_THRESHOLD:
            continue

        ev_text = hit.payload["text"]
        kw_score = _keyword_score(requirement_text, ev_text)
        final = RERANK_SEMANTIC_WEIGHT * semantic + RERANK_KEYWORD_WEIGHT * kw_score

        if final < RERANK_MIN_SCORE:
            continue

        evidence.append({
            "text": ev_text,
            "evidence_type": hit.payload["evidence_type"],
            "source_id": hit.payload.get("source_id", ""),
            "source_name": hit.payload.get("source_name", ""),
            "score": round(final, 4),
            "semantic_score": round(semantic, 4),
            "keyword_score": round(kw_score, 4),
            "metadata": hit.payload.get("metadata", {}),
        })

    # Sort by final score descending
    evidence.sort(key=lambda e: e["score"], reverse=True)

    logger.info(
        f"Evidence query: '{requirement_text[:40]}...' → "
        f"{len(evidence)}/{len(results.points)} results after rerank "
        f"(top: {evidence[0]['score'] if evidence else 0})"
    )
    return evidence


def retrieve_evidence_context(
    company_id: str, requirement_text: str, top_k: int = 5,
    allowed_types: list[str] | None = None, canonical_key: str | None = None,
) -> str:
    """Format retrieved evidence as text context for LLM."""
    evidence = retrieve_evidence(
        company_id, requirement_text, top_k,
        allowed_types=allowed_types, canonical_key=canonical_key,
    )
    if not evidence:
        return "(Không tìm thấy bằng chứng phù hợp trong hồ sơ năng lực)"

    parts = []
    for e in evidence:
        parts.append(f"[{e['evidence_type'].upper()} — {e['source_name']} — score:{e['score']}]\n{e['text']}")

    return "\n\n---\n\n".join(parts)
