"""Upload demo PDFs to MinIO and create tender_documents records."""
import asyncio
from pathlib import Path

from sqlalchemy import select

from app.core.database import async_session_factory
from app.core.storage import minio_client
from app.models.tender import Tender, TenderDocument

PDF_DIR = Path(__file__).resolve().parent.parent.parent / "data_demo" / "tenders" / "pdfs"

TENDER_CODE_TO_PDF = {
    "IB2400523001": "HSMT_IB2400523001.pdf",
    "IB2400523002": "HSMT_IB2400523002.pdf",
    "IB2400523003": "HSMT_IB2400523003.pdf",
    "IB2400523004": "HSMT_IB2400523004.pdf",
    "IB2400523005": "HSMT_IB2400523005.pdf",
}


async def seed_pdfs() -> None:
    minio_client.ensure_bucket()

    async with async_session_factory() as session:
        for tender_code, pdf_name in TENDER_CODE_TO_PDF.items():
            pdf_path = PDF_DIR / pdf_name
            if not pdf_path.exists():
                print(f"  SKIP {pdf_name}: file not found")
                continue

            # Find tender by code
            stmt = select(Tender).where(Tender.tender_code == tender_code)
            result = await session.execute(stmt)
            tender = result.scalar_one_or_none()
            if not tender:
                print(f"  SKIP {tender_code}: tender not in DB")
                continue

            # Check if document already exists
            stmt = select(TenderDocument).where(
                TenderDocument.tender_id == tender.id,
                TenderDocument.file_name == pdf_name,
            )
            result = await session.execute(stmt)
            if result.scalar_one_or_none():
                print(f"  EXISTS {pdf_name} for {tender_code}")
                continue

            # Upload to MinIO
            file_data = pdf_path.read_bytes()
            object_name = f"tenders/{tender.id}/{pdf_name}"
            minio_client.upload_file(object_name, file_data, "application/pdf")

            # Create DB record
            doc = TenderDocument(
                tender_id=tender.id,
                file_name=pdf_name,
                file_path=object_name,
                file_size=len(file_data),
                content_type="application/pdf",
            )
            session.add(doc)
            await session.flush()
            print(f"  UPLOADED {pdf_name} ({len(file_data) // 1024}KB) → MinIO: {object_name}")

        await session.commit()
        print("\nAll PDFs uploaded to MinIO and linked to tenders.")


if __name__ == "__main__":
    asyncio.run(seed_pdfs())
