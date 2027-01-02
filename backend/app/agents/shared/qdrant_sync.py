"""
Qdrant Sync — event-driven delta sync between DB and Qdrant.

Thay vì rebuild toàn bộ collection mỗi lần, sync chỉ record bị thay đổi.
Mỗi CRUD operation trigger sync_single() chạy background.

Point ID: stable hash từ (source_table, record_id) → cùng record luôn
có cùng point ID, cho phép upsert không cần delete trước.
"""
import hashlib
import json
import logging
import threading
from datetime import date

from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct

from app.config import settings
from app.agents.shared.rag_indexer import _embed_texts, EMBED_DIM
from app.agents.shared.capability_indexer import COLLECTION_PREFIX, EvidenceChunk

logger = logging.getLogger(__name__)


def _build_point_id(source_table: str, record_id: str) -> int:
    """Deterministic point ID from source. Same record → same ID always."""
    key = f"{source_table}:{record_id}"
    return int(hashlib.sha256(key.encode()).hexdigest()[:12], 16)


def _get_client() -> QdrantClient:
    return QdrantClient(url=settings.QDRANT_URL)


def _ensure_collection(client: QdrantClient, collection_name: str):
    """Create collection if not exists."""
    from qdrant_client.models import Distance, VectorParams
    try:
        client.get_collection(collection_name)
    except Exception:
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=EMBED_DIM, distance=Distance.COSINE),
        )


# ── Single record sync ──

def sync_single(company_id: str, source_table: str, record_id: str, action: str = "upsert"):
    """Sync 1 record to Qdrant. Call from background thread.

    Args:
        action: "upsert" (create/update) or "delete" (soft-delete)
    """
    collection_name = f"{COLLECTION_PREFIX}{company_id[:8]}"
    client = _get_client()
    _ensure_collection(client, collection_name)
    point_id = _build_point_id(source_table, record_id)

    if action == "delete":
        # Soft delete: set status="deleted"
        try:
            client.set_payload(
                collection_name=collection_name,
                payload={"status": "deleted"},
                points=[point_id],
            )
            logger.info(f"[qdrant_sync] Soft-deleted {source_table}:{record_id[:8]} (point {point_id})")
        except Exception as e:
            logger.warning(f"[qdrant_sync] Delete failed: {e}")
        return

    # Upsert: load record from DB → build chunk → embed → upsert
    try:
        record = _load_record_from_db(company_id, source_table, record_id)
        if not record:
            logger.warning(f"[qdrant_sync] Record not found: {source_table}:{record_id[:8]}")
            return

        chunk = _build_single_chunk(source_table, record)
        if not chunk:
            return

        vectors = _embed_texts([chunk.text], node="qdrant_sync")
        if not vectors:
            return

        now_iso = date.today().isoformat()
        client.upsert(
            collection_name=collection_name,
            points=[PointStruct(
                id=point_id,
                vector=vectors[0],
                payload={
                    "text": chunk.text,
                    "evidence_type": chunk.evidence_type,
                    "source_table": source_table,
                    "source_id": chunk.source_id,
                    "source_name": chunk.source_name,
                    "status": "active",
                    "db_updated_at": now_iso,
                    "company_id": company_id,
                    "metadata": chunk.metadata,
                    "point_source": "capability_sync",
                },
            )],
        )
        logger.info(f"[qdrant_sync] Upserted {source_table}:{record_id[:8]} → {collection_name}")

    except Exception as e:
        logger.warning(f"[qdrant_sync] Upsert failed for {source_table}:{record_id[:8]}: {e}")


def sync_single_background(company_id: str, source_table: str, record_id: str, action: str = "upsert"):
    """Fire-and-forget sync in background thread."""
    threading.Thread(
        target=sync_single,
        args=(company_id, source_table, record_id, action),
        daemon=True,
    ).start()


# ── Load single record from DB ──

def _load_record_from_db(company_id: str, source_table: str, record_id: str) -> dict | None:
    """Load 1 record from DB by table + ID."""
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session

    engine = create_engine(
        settings.DATABASE_URL_SYNC.replace("postgresql://", "postgresql+psycopg2://"),
        echo=False,
    )
    try:
        with Session(engine) as session:
            if source_table == "suggestions":
                row = session.execute(text(
                    "SELECT id, capability_type, summary, evidence_text, suggested_data "
                    "FROM capability_suggestions WHERE id = :id AND company_id = :cid"
                ), {"id": record_id, "cid": company_id}).fetchone()
            elif source_table == "company":
                row = session.execute(text(
                    "SELECT * FROM companies WHERE id = :cid"
                ), {"cid": company_id}).fetchone()
            else:
                row = session.execute(text(
                    f"SELECT * FROM {source_table} WHERE id = :id AND company_id = :cid"
                ), {"id": record_id, "cid": company_id}).fetchone()

            if not row:
                return None

            d = dict(row._mapping)
            for k, v in d.items():
                if hasattr(v, 'isoformat'):
                    d[k] = v.isoformat()
                elif hasattr(v, 'hex'):
                    d[k] = str(v)
            return d
    except Exception as e:
        logger.warning(f"[qdrant_sync] DB load failed: {e}")
        return None
    finally:
        engine.dispose()


# ── Build single chunk ──

def _build_single_chunk(source_table: str, record: dict) -> EvidenceChunk | None:
    """Build 1 evidence chunk from 1 DB record."""
    today = date.today()

    if source_table == "company":
        text = f"Doanh nghiệp: {record.get('name', '')}. MST: {record.get('tax_code', '')}. "
        text += f"Vốn điều lệ: {record.get('charter_capital', 0):,} VND. "
        text += f"Lĩnh vực: {', '.join(record.get('industry', []) or [])}. "
        text += f"Công ty mẹ: {record.get('parent_company', '')}. "
        if record.get("description"):
            text += f"Giới thiệu: {record['description']}"
        return EvidenceChunk(text=text, evidence_type="company",
                           source_id=str(record.get("id", "")),
                           source_name=record.get("name", ""))

    elif source_table == "contracts":
        val = record.get("contract_value", 0) or 0
        text = f"Hợp đồng: {record.get('contract_name', '')}. "
        text += f"Số HĐ: {record.get('contract_number', '')}. "
        text += f"Khách hàng: {record.get('client_name', '')}. "
        text += f"Giá trị: {val:,} VND. "
        text += f"Phạm vi: {record.get('scope', '')}. "
        text += f"Ký: {record.get('signed_date', '')}. Nghiệm thu: {record.get('completion_date', '')}. "
        text += f"Trạng thái: {record.get('status', '')}."
        return EvidenceChunk(text=text, evidence_type="contract",
                           source_id=str(record.get("id", "")),
                           source_name=record.get("contract_name", ""),
                           metadata={"value": val, "client": record.get("client_name", "")})

    elif source_table == "personnel":
        certs = record.get("certifications", []) or []
        if isinstance(certs, str):
            try:
                certs = json.loads(certs)
            except Exception:
                certs = [certs]
        text = f"Nhân sự: {record.get('full_name', '')}. "
        text += f"Vị trí: {record.get('position', '')}. "
        text += f"Chứng chỉ: {', '.join(certs) if certs else 'Không có'}. "
        text += f"Kinh nghiệm: {record.get('years_experience', 0)} năm. "
        text += f"Học vấn: {record.get('education', '')}."
        return EvidenceChunk(text=text, evidence_type="personnel",
                           source_id=str(record.get("id", "")),
                           source_name=record.get("full_name", ""),
                           metadata={"certifications": certs, "experience": record.get("years_experience", 0)})

    elif source_table == "financials":
        equity = record.get("equity", 0) or 0
        revenue = record.get("revenue", 0) or 0
        text = f"Tài chính năm {record.get('year', '')}. "
        text += f"Vốn chủ sở hữu: {equity:,} VND. "
        text += f"Doanh thu: {revenue:,} VND. "
        text += f"Kiểm toán: {'Có' if record.get('audited') else 'Chưa'}"
        if record.get("auditor"):
            text += f" bởi {record['auditor']}"
        text += "."
        return EvidenceChunk(text=text, evidence_type="financial",
                           source_id=str(record.get("id", "")),
                           source_name=f"BCTC {record.get('year', '')}",
                           metadata={"equity": equity, "year": record.get("year")})

    elif source_table == "certifications":
        expiry = record.get("expiry_date")
        expired = False
        if expiry:
            try:
                exp_date = date.fromisoformat(str(expiry)[:10])
                if exp_date < today:
                    expired = True
            except (ValueError, TypeError):
                pass
        text = f"Chứng chỉ: {record.get('cert_name', '')}. "
        text += f"Cấp bởi: {record.get('issuer', '')}. "
        text += f"Ngày cấp: {record.get('issue_date', '')}. Hết hạn: {expiry}. "
        text += f"Phạm vi: {record.get('scope', '')}. "
        text += f"Trạng thái: {'⚠️ ĐÃ HẾT HẠN' if expired else record.get('status', '')}."
        return EvidenceChunk(text=text, evidence_type="certification",
                           source_id=str(record.get("id", "")),
                           source_name=record.get("cert_name", ""))

    elif source_table == "partners":
        text = f"Đối tác: {record.get('partner_name', '')}. "
        text += f"Loại: {record.get('partnership_type', '')}. "
        text += f"Năng lực: {record.get('capability', '')}. "
        text += f"Hợp tác từ: {record.get('cooperation_since', '')}."
        return EvidenceChunk(text=text, evidence_type="partner",
                           source_id=str(record.get("id", "")),
                           source_name=record.get("partner_name", ""))

    elif source_table == "equipment":
        text = f"Thiết bị: {record.get('equipment_name', '')}. "
        text += f"Số lượng: {record.get('quantity', 0)}. "
        text += f"Tình trạng: {record.get('status_label', '')}. "
        text += f"Mô tả: {record.get('description', '')}."
        return EvidenceChunk(text=text, evidence_type="equipment",
                           source_id=str(record.get("id", "")),
                           source_name=record.get("equipment_name", ""))

    elif source_table == "suggestions":
        cap_type = record.get("capability_type", "")
        summary = record.get("summary", "")
        evidence = record.get("evidence_text", "")
        data = record.get("suggested_data", {}) or {}
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except Exception:
                data = {}
        text = f"{cap_type}: {summary}. {evidence}" if evidence else f"{cap_type}: {summary}."
        if data.get("description"):
            text += f" {data['description']}"
        if data.get("content_summary"):
            text += f" {data['content_summary']}"
        return EvidenceChunk(text=text, evidence_type=cap_type,
                           source_id=str(record.get("id", "")),
                           source_name=summary or cap_type,
                           metadata=data)

    logger.warning(f"[qdrant_sync] Unknown source_table: {source_table}")
    return None
