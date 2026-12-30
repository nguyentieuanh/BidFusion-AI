"""
PDF Processing Pipeline:
  Upload PDF → Router (text vs scanned) → Extract text with bbox → Save .md

Output: Markdown file with text content + source coordinates for LLM processing.
"""
import logging
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

logger = logging.getLogger(__name__)


@dataclass
class TextBlock:
    """A block of text with its position on the page."""
    text: str
    page: int
    bbox: tuple[float, float, float, float]  # (x0, y0, x1, y1) normalized 0-1
    font_size: float = 0
    is_bold: bool = False
    block_type: str = "text"  # text, heading, table_cell


@dataclass
class PageResult:
    """Extraction result for a single page."""
    page_number: int
    width: float
    height: float
    blocks: list[TextBlock] = field(default_factory=list)
    has_text: bool = False
    text_coverage: float = 0.0  # 0-1, how much of page has extractable text
    tables: list[list[list[str]]] = field(default_factory=list)


@dataclass
class ExtractionResult:
    """Full document extraction result."""
    file_path: str
    total_pages: int
    extraction_method: str  # "pymupdf" or "vnpt_ocr"
    pages: list[PageResult] = field(default_factory=list)
    markdown_path: str = ""
    errors: list[str] = field(default_factory=list)


def detect_pdf_type(pdf_path: str) -> str:
    """
    Detect if PDF is text-based or scanned (image-based).

    Strategy: Check first few pages for extractable text.
    If <20% of pages have meaningful text → scanned.
    """
    doc = pymupdf.open(pdf_path)
    try:
        total = min(doc.page_count, 5)  # Check first 5 pages
        pages_with_text = 0

        for i in range(total):
            page = doc[i]
            text = page.get_text("text").strip()
            # Count meaningful chars (not just whitespace/numbers)
            meaningful = len([c for c in text if c.isalpha()])
            if meaningful > 50:  # At least 50 alpha chars
                pages_with_text += 1

        ratio = pages_with_text / total if total > 0 else 0
        logger.info(f"PDF type detection: {pages_with_text}/{total} pages with text, ratio={ratio:.2f}")

        if ratio >= 0.5:
            return "text"
        else:
            return "scanned"
    finally:
        doc.close()


def extract_with_pymupdf(pdf_path: str) -> ExtractionResult:
    """
    Extract text from text-based PDF using PyMuPDF with layout preservation.
    Returns text blocks with bbox coordinates.
    """
    doc = pymupdf.open(pdf_path)
    result = ExtractionResult(
        file_path=pdf_path,
        total_pages=doc.page_count,
        extraction_method="pymupdf",
    )

    try:
        for page_idx in range(doc.page_count):
            page = doc[page_idx]
            w, h = page.rect.width, page.rect.height
            page_result = PageResult(
                page_number=page_idx + 1,
                width=w,
                height=h,
            )

            # Extract text blocks with positions
            blocks_raw = page.get_text("dict", flags=pymupdf.TEXT_PRESERVE_WHITESPACE)["blocks"]
            for block in blocks_raw:
                if block["type"] != 0:  # Skip image blocks
                    continue

                for line in block.get("lines", []):
                    line_text = ""
                    max_font_size = 0
                    is_bold = False

                    for span in line.get("spans", []):
                        line_text += span["text"]
                        max_font_size = max(max_font_size, span["size"])
                        if "bold" in span.get("font", "").lower() or span.get("flags", 0) & 16:
                            is_bold = True

                    line_text = line_text.strip()
                    if not line_text:
                        continue

                    bbox = line["bbox"]
                    # Normalize bbox to 0-1
                    norm_bbox = (
                        round(bbox[0] / w, 4),
                        round(bbox[1] / h, 4),
                        round(bbox[2] / w, 4),
                        round(bbox[3] / h, 4),
                    )

                    # Detect if heading
                    block_type = "text"
                    if max_font_size >= 14 or (is_bold and max_font_size >= 11):
                        block_type = "heading"

                    page_result.blocks.append(TextBlock(
                        text=line_text,
                        page=page_idx + 1,
                        bbox=norm_bbox,
                        font_size=round(max_font_size, 1),
                        is_bold=is_bold,
                        block_type=block_type,
                    ))

            # Extract tables via pdfplumber
            try:
                import pdfplumber
                with pdfplumber.open(pdf_path) as plumber:
                    if page_idx < len(plumber.pages):
                        tables = plumber.pages[page_idx].extract_tables() or []
                        page_result.tables = [
                            [[cell or "" for cell in row] for row in table]
                            for table in tables
                        ]
            except Exception as e:
                logger.warning(f"Table extraction failed page {page_idx + 1}: {e}")

            # Calculate text coverage
            total_text = " ".join(b.text for b in page_result.blocks)
            page_result.has_text = len(total_text.strip()) > 20
            page_result.text_coverage = min(1.0, len(total_text) / 500) if total_text else 0

            result.pages.append(page_result)

    finally:
        doc.close()

    return result


def extract_with_vnpt_ocr(pdf_path: str) -> ExtractionResult:
    """
    Extract text from scanned PDF using VNPT SmartReader OCR API.
    Upload → OCR scan-table → parse results.
    """
    from app.agents.shared.vnpt_ocr import upload_file, ocr_scan_table

    result = ExtractionResult(
        file_path=pdf_path,
        total_pages=0,
        extraction_method="vnpt_ocr",
    )

    try:
        # Upload to VNPT
        upload_result = upload_file(pdf_path)
        file_hash = upload_result["hash"]
        file_type = upload_result["fileType"]
        logger.info(f"VNPT upload OK: hash={file_hash}, type={file_type}")

        # OCR with table detection
        ocr_result = ocr_scan_table(file_hash, file_type)
        num_pages = ocr_result.get("num_of_pages", 0) or ocr_result.get("total_page_num", 0)
        result.total_pages = num_pages

        # Parse phrases into TextBlocks grouped by page
        pages_dict: dict[int, PageResult] = {}
        for phrase in ocr_result.get("phrases", []):
            for cell in phrase.get("cells", []):
                text = cell.get("text", "").strip()
                if not text:
                    continue

                page_id = cell.get("page_id", 1)
                if page_id not in pages_dict:
                    pages_dict[page_id] = PageResult(
                        page_number=page_id,
                        width=1.0,  # VNPT returns normalized coords
                        height=1.0,
                        has_text=True,
                    )

                # Get bbox (VNPT returns {page_id: [x0, y0, x1, y1]})
                bboxes = cell.get("bboxes", {})
                bbox_values = bboxes.get(str(page_id), [0, 0, 1, 1])
                bbox = tuple(bbox_values) if len(bbox_values) == 4 else (0, 0, 1, 1)

                font_styles = cell.get("font_styles", [])
                is_bold = "bold" in font_styles

                pages_dict[page_id].blocks.append(TextBlock(
                    text=text,
                    page=page_id,
                    bbox=bbox,
                    is_bold=is_bold,
                    block_type="heading" if is_bold else "text",
                ))

        result.pages = [pages_dict[k] for k in sorted(pages_dict.keys())]

    except Exception as e:
        logger.error(f"VNPT OCR failed: {e}")
        result.errors.append(str(e))

    return result


def extraction_to_markdown(result: ExtractionResult) -> str:
    """
    Convert extraction result to Markdown with source citations.

    Format:
    ```
    # Page 1

    **Heading text** <!-- bbox:[0.1,0.05,0.9,0.08] p:1 -->

    Regular text content <!-- bbox:[0.1,0.1,0.9,0.12] p:1 -->

    | Col1 | Col2 | Col3 |
    |------|------|------|
    | val  | val  | val  |
    ```
    """
    lines: list[str] = []
    lines.append(f"<!-- extraction_method: {result.extraction_method} -->")
    lines.append(f"<!-- total_pages: {result.total_pages} -->")
    lines.append(f"<!-- source: {Path(result.file_path).name} -->")
    lines.append("")

    for page in result.pages:
        lines.append(f"# Trang {page.page_number}")
        lines.append("")

        for block in page.blocks:
            bbox_str = f"{block.bbox[0]:.3f},{block.bbox[1]:.3f},{block.bbox[2]:.3f},{block.bbox[3]:.3f}"
            cite = f"<!-- bbox:[{bbox_str}] p:{block.page} -->"

            if block.block_type == "heading":
                # Detect heading level by font size
                if block.font_size >= 16:
                    lines.append(f"## {block.text} {cite}")
                elif block.font_size >= 12 or block.is_bold:
                    lines.append(f"### {block.text} {cite}")
                else:
                    lines.append(f"**{block.text}** {cite}")
            else:
                lines.append(f"{block.text} {cite}")

            lines.append("")

        # Render tables
        for table_idx, table in enumerate(page.tables):
            if not table or not table[0]:
                continue
            lines.append(f"<!-- table:{table_idx + 1} p:{page.page_number} -->")

            # Header row
            header = table[0]
            lines.append("| " + " | ".join(str(c).strip() for c in header) + " |")
            lines.append("|" + "|".join("---" for _ in header) + "|")

            # Data rows
            for row in table[1:]:
                cells = [str(c).strip() if c else "" for c in row]
                # Pad if needed
                while len(cells) < len(header):
                    cells.append("")
                lines.append("| " + " | ".join(cells[:len(header)]) + " |")

            lines.append("")

        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def process_pdf(pdf_path: str, output_dir: str | None = None) -> ExtractionResult:
    """
    Main pipeline entry point:
    1. Detect PDF type (text vs scanned)
    2. Route to appropriate extractor
    3. Save markdown output

    Returns ExtractionResult with markdown_path set.
    """
    pdf_path = str(pdf_path)
    logger.info(f"Processing PDF: {pdf_path}")

    # Step 1: Router — detect PDF type
    pdf_type = detect_pdf_type(pdf_path)
    logger.info(f"PDF type: {pdf_type}")

    # Step 2: Extract based on type
    if pdf_type == "text":
        result = extract_with_pymupdf(pdf_path)
    else:
        # Try VNPT OCR first, fallback to PyMuPDF if fails
        try:
            result = extract_with_vnpt_ocr(pdf_path)
            if not result.pages or result.errors:
                logger.warning("VNPT OCR returned no pages, falling back to PyMuPDF")
                result = extract_with_pymupdf(pdf_path)
        except Exception as e:
            logger.warning(f"VNPT OCR failed ({e}), falling back to PyMuPDF")
            result = extract_with_pymupdf(pdf_path)

    # Step 3: Convert to markdown
    markdown = extraction_to_markdown(result)

    # Step 4: Save .md file
    if output_dir:
        out_dir = Path(output_dir)
    else:
        out_dir = Path(tempfile.mkdtemp(prefix="bidfusion_"))

    out_dir.mkdir(parents=True, exist_ok=True)
    md_filename = Path(pdf_path).stem + ".md"
    md_path = out_dir / md_filename

    md_path.write_text(markdown, encoding="utf-8")
    result.markdown_path = str(md_path)

    # Stats
    total_blocks = sum(len(p.blocks) for p in result.pages)
    total_tables = sum(len(p.tables) for p in result.pages)
    total_chars = sum(len(b.text) for p in result.pages for b in p.blocks)
    logger.info(
        f"Extraction complete: {result.total_pages} pages, "
        f"{total_blocks} blocks, {total_tables} tables, "
        f"{total_chars} chars, method={result.extraction_method}"
    )
    logger.info(f"Markdown saved: {result.markdown_path}")

    return result
