"""Re-upload real PDFs to MinIO, replacing generated ones."""
import asyncio
from pathlib import Path

from sqlalchemy import select, delete

from app.core.database import async_session_factory
from app.core.storage import minio_client
from app.models.tender import Tender, TenderDocument

PDF_DIR = Path(__file__).resolve().parent.parent.parent / "data_demo" / "tenders" / "pdfs"

TENDER_CODE_TO_PDF = {
    "IB2400523001": "HSMT_Vista_Internet_CNTT.pdf",
    "IB2400523002": "HSMT_KhiTuong_ATTT.pdf",
    "IB2400523003": "HSMT_BVPhoi_ThietBi_CNTT.pdf",
    "IB2400523004": "HSMT_NPT_Template.pdf",
    "IB2400523005": "HSMT_HaiQuan_CNTT.pdf",
}


async def reseed() -> None:
    minio_client.ensure_bucket()

    async with async_session_factory() as session:
        for tender_code, pdf_name in TENDER_CODE_TO_PDF.items():
            pdf_path = PDF_DIR / pdf_name
            if not pdf_path.exists():
                print(f"  SKIP {pdf_name}: not found")
                continue

            stmt = select(Tender).where(Tender.tender_code == tender_code)
            result = await session.execute(stmt)
            tender = result.scalar_one_or_none()
            if not tender:
                print(f"  SKIP {tender_code}: not in DB")
                continue

            # Delete old documents for this tender
            await session.execute(
                delete(TenderDocument).where(TenderDocument.tender_id == tender.id)
            )

            # Upload real PDF
            file_data = pdf_path.read_bytes()
            object_name = f"tenders/{tender.id}/{pdf_name}"
            minio_client.upload_file(object_name, file_data, "application/pdf")

            doc = TenderDocument(
                tender_id=tender.id,
                file_name=pdf_name,
                file_path=object_name,
                file_size=len(file_data),
                content_type="application/pdf",
            )
            session.add(doc)
            await session.flush()
            print(f"  {tender_code} → {pdf_name} ({len(file_data) // 1024}KB)")

        await session.commit()
        print("\nDone — real PDFs uploaded to MinIO.")


if __name__ == "__main__":
    asyncio.run(reseed())
