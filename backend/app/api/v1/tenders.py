import uuid
from pathlib import Path

from fastapi import APIRouter, Query, UploadFile, File
from fastapi.responses import FileResponse, Response

from app.core.exceptions import NotFoundException, ForbiddenException
from app.core.storage import minio_client
from app.dal.tender_dal import TenderDAL
from app.dependencies import CurrentUser, DBSession
from app.models.tender import TenderDocument
from app.schemas.tender import (
    TenderCreate,
    TenderDeactivate,
    TenderListResponse,
    TenderResponse,
    TenderStatusUpdate,
    TenderUpdate,
)

router = APIRouter()

DEMO_PDF_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data_demo" / "tenders" / "pdfs"

TENDER_CODE_TO_PDF = {
    "IB2400523001": "HSMT_Vista_Internet_CNTT.pdf",      # 130 trang, HSMT CNTT thực tế (vista.gov.vn)
    "IB2400523002": "HSMT_KhiTuong_ATTT.pdf",            # 100 trang, hồ sơ ATTT (mae.gov.vn)
    "IB2400523003": "HSMT_BVPhoi_ThietBi_CNTT.pdf",      # 7 trang, chào giá thiết bị CNTT (benhvienphoi)
    "IB2400523004": "HSMT_NPT_Template.pdf",              # 83 trang, E-HSMT template chuẩn (npt.com.vn)
    "IB2400523005": "HSMT_HaiQuan_CNTT.pdf",              # 5 trang, gói thầu Hải quan (mof.gov.vn)
}


@router.get("", response_model=list[TenderListResponse])
async def list_tenders(
    session: DBSession,
    current_user: CurrentUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    include_deactivated: bool = Query(False),
) -> list[TenderListResponse]:
    dal = TenderDAL(session)
    if current_user.company_id:
        tenders = await dal.get_by_company(
            current_user.company_id, offset=(page - 1) * page_size, limit=page_size
        )
    else:
        tenders = await dal.get_all(offset=(page - 1) * page_size, limit=page_size)
    if not include_deactivated:
        tenders = [t for t in tenders if (t.status or "").upper() != "NO_BID"]
    return [TenderListResponse.model_validate(t) for t in tenders]


@router.get("/{tender_id}", response_model=TenderResponse)
async def get_tender(
    tender_id: uuid.UUID, session: DBSession, current_user: CurrentUser
) -> TenderResponse:
    dal = TenderDAL(session)
    tender = await dal.get_by_id(tender_id)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")
    return TenderResponse.model_validate(tender)


@router.patch("/{tender_id}", response_model=TenderResponse)
async def update_tender(
    tender_id: uuid.UUID,
    data: TenderUpdate,
    session: DBSession,
    current_user: CurrentUser,
) -> TenderResponse:
    """Cập nhật thông tin chung gói thầu."""
    dal = TenderDAL(session)
    updates = data.model_dump(exclude_none=True)
    if not updates:
        tender = await dal.get_by_id(tender_id)
        if not tender:
            raise NotFoundException("Gói thầu không tồn tại")
        return TenderResponse.model_validate(tender)
    tender = await dal.update(tender_id, **updates)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")
    await session.commit()
    return TenderResponse.model_validate(tender)


@router.delete("/{tender_id}", status_code=204)
async def delete_tender(
    tender_id: uuid.UUID, session: DBSession, current_user: CurrentUser,
):
    """Xóa gói thầu và tất cả dữ liệu liên quan (chỉ draft/no_bid)."""
    from sqlalchemy import text as sa_text

    dal = TenderDAL(session)
    tender = await dal.get_by_id(tender_id)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")
    if tender.status and tender.status.lower() not in ("draft", "no_bid"):
        raise ForbiddenException("Chỉ xóa được gói thầu nháp hoặc đã bỏ theo dõi")

    # Delete related records (order matters for foreign keys)
    tid = str(tender_id)
    await session.execute(sa_text("DELETE FROM capability_events WHERE source_tender_id = :id"), {"id": tid})
    await session.execute(sa_text("DELETE FROM capability_events WHERE source_activity_id IN (SELECT id FROM tender_activities WHERE tender_id = :id)"), {"id": tid})
    await session.execute(sa_text("DELETE FROM tender_activities WHERE tender_id = :id"), {"id": tid})
    await session.execute(sa_text("DELETE FROM tender_documents WHERE tender_id = :id"), {"id": tid})
    await dal.delete(tender_id)
    await session.commit()


@router.post("", response_model=TenderResponse, status_code=201)
async def create_tender(
    data: TenderCreate, session: DBSession, current_user: CurrentUser
) -> TenderResponse:
    if not current_user.company_id:
        raise ForbiddenException("Bạn chưa thuộc công ty nào")
    dal = TenderDAL(session)
    tender = await dal.create(
        **data.model_dump(exclude_none=True),
        company_id=current_user.company_id,
        created_by=current_user.id,
    )
    await session.commit()
    return TenderResponse.model_validate(tender)


@router.patch("/{tender_id}/status", response_model=TenderResponse)
async def update_tender_status(
    tender_id: uuid.UUID,
    data: TenderStatusUpdate,
    session: DBSession,
    current_user: CurrentUser,
) -> TenderResponse:
    dal = TenderDAL(session)
    tender = await dal.update(tender_id, status=data.status)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")
    await session.commit()
    return TenderResponse.model_validate(tender)


@router.post("/{tender_id}/deactivate", response_model=TenderResponse)
async def deactivate_tender(
    tender_id: uuid.UUID,
    data: TenderDeactivate,
    session: DBSession,
    current_user: CurrentUser,
) -> TenderResponse:
    """Bỏ theo dõi gói thầu kèm lý do."""
    from datetime import datetime, timezone

    dal = TenderDAL(session)
    tender = await dal.get_by_id(tender_id)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")
    if current_user.company_id and tender.company_id != current_user.company_id:
        raise ForbiddenException("Bạn không có quyền thao tác gói thầu này")

    await dal.update(
        tender_id,
        status="NO_BID",
        decision="deactivated",
        decision_reason=data.reason,
        decision_by=current_user.id,
        decision_at=datetime.now(timezone.utc),
    )
    await session.commit()
    tender = await dal.get_by_id(tender_id)
    return TenderResponse.model_validate(tender)


@router.post("/{tender_id}/reactivate", response_model=TenderResponse)
async def reactivate_tender(
    tender_id: uuid.UUID,
    session: DBSession,
    current_user: CurrentUser,
) -> TenderResponse:
    """Theo dõi lại gói thầu đã bỏ."""
    dal = TenderDAL(session)
    tender = await dal.get_by_id(tender_id)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")

    # Reactivate to previous meaningful status
    new_status = "ANALYZED" if tender.ai_analysis_result else "OPEN"
    await dal.update(
        tender_id,
        status=new_status,
        decision=None,
        decision_reason=None,
    )
    await session.commit()
    tender = await dal.get_by_id(tender_id)
    return TenderResponse.model_validate(tender)


@router.post("/{tender_id}/upload", status_code=201)
async def upload_tender_document(
    tender_id: uuid.UUID,
    session: DBSession,
    current_user: CurrentUser,
    file: UploadFile = File(...),
) -> dict:
    dal = TenderDAL(session)
    tender = await dal.get_by_id(tender_id)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")

    file_data = await file.read()
    object_name = f"tenders/{tender_id}/{file.filename}"
    minio_client.upload_file(object_name, file_data, file.content_type or "application/octet-stream")

    doc = TenderDocument(
        tender_id=tender_id,
        file_name=file.filename,
        file_path=object_name,
        file_size=len(file_data),
        content_type=file.content_type,
    )
    session.add(doc)
    await session.flush()
    await session.commit()

    return {
        "id": str(doc.id),
        "file_name": doc.file_name,
        "file_size": doc.file_size,
        "message": "Tải lên thành công",
    }


@router.get("/{tender_id}/documents")
async def list_tender_documents(
    tender_id: uuid.UUID, session: DBSession, current_user: CurrentUser
) -> list[dict]:
    dal = TenderDAL(session)
    tender = await dal.get_with_documents(tender_id)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")
    return [
        {
            "id": str(doc.id),
            "file_name": doc.file_name,
            "file_size": doc.file_size,
            "content_type": doc.content_type,
            "created_at": doc.created_at.isoformat() if doc.created_at else None,
        }
        for doc in tender.documents
    ]


@router.get("/{tender_id}/pdf")
async def get_tender_pdf(
    tender_id: uuid.UUID,
    session: DBSession,
    token: str = Query(..., description="JWT token for iframe auth"),
) -> Response:
    from app.core.security import decode_access_token
    payload = decode_access_token(token)
    if not payload:
        raise NotFoundException("Token không hợp lệ")
    dal = TenderDAL(session)
    tender = await dal.get_with_documents(tender_id)
    if not tender:
        raise NotFoundException("Gói thầu không tồn tại")

    # Try MinIO first (production path)
    pdf_docs = [d for d in tender.documents if d.content_type == "application/pdf"]
    if pdf_docs:
        doc = pdf_docs[0]
        file_data = minio_client.download_file(doc.file_path)
        # Sanitize filename for HTTP header (Latin-1 safe)
        from urllib.parse import quote
        safe_name = quote(doc.file_name, safe="")
        return Response(
            content=file_data,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"inline; filename*=UTF-8''{safe_name}",
                "Access-Control-Allow-Origin": "*",
            },
        )

    # Fallback: demo PDFs from filesystem
    pdf_name = TENDER_CODE_TO_PDF.get(tender.tender_code or "")
    if pdf_name:
        pdf_path = DEMO_PDF_DIR / pdf_name
        if pdf_path.exists():
            return FileResponse(
                path=str(pdf_path),
                media_type="application/pdf",
                filename=pdf_name,
                headers={"Access-Control-Allow-Origin": "*"},
            )

    raise NotFoundException("Chưa có file PDF cho gói thầu này")
