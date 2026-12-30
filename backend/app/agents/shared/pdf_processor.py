import re
from dataclasses import dataclass, field
from typing import Any

import fitz
import pdfplumber


@dataclass
class PageContent:
    page_number: int
    text: str
    tables: list[list[list[str]]] = field(default_factory=list)


@dataclass
class Section:
    title: str
    level: int
    start_page: int
    end_page: int
    content: str


@dataclass
class DocumentStructure:
    total_pages: int
    toc: list[dict[str, Any]]
    sections: list[Section]
    pages: list[PageContent]


def extract_text_by_page(pdf_path: str) -> list[PageContent]:
    pages: list[PageContent] = []
    doc = fitz.open(pdf_path)
    try:
        for i, page in enumerate(doc):
            text = page.get_text("text")
            pages.append(PageContent(page_number=i + 1, text=text))
    finally:
        doc.close()

    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            tables = page.extract_tables() or []
            cleaned = [
                [[cell or "" for cell in row] for row in table]
                for table in tables
            ]
            if i < len(pages):
                pages[i].tables = cleaned

    return pages


_SECTION_PATTERN = re.compile(
    r"^(Chương|Phần|Mục|Điều|Gói thầu|CHƯƠNG|PHẦN|MỤC|ĐIỀU)\s+(\w+)[.:]\s*(.*)",
    re.MULTILINE,
)

_HEADING_PATTERNS = [
    (re.compile(r"^(CHƯƠNG|PHẦN)\s+", re.MULTILINE), 1),
    (re.compile(r"^(Mục|MỤC)\s+", re.MULTILINE), 2),
    (re.compile(r"^(Điều|ĐIỀU)\s+", re.MULTILINE), 3),
    (re.compile(r"^\d+\.\d+\.?\s+", re.MULTILINE), 4),
]


def detect_document_structure(pages: list[PageContent]) -> DocumentStructure:
    toc: list[dict[str, Any]] = []
    sections: list[Section] = []

    for page in pages:
        for pattern, level in _HEADING_PATTERNS:
            for match in pattern.finditer(page.text):
                line_end = page.text.find("\n", match.start())
                title = page.text[match.start(): line_end if line_end != -1 else match.start() + 200].strip()
                toc.append({
                    "title": title,
                    "level": level,
                    "page": page.page_number,
                })

    for i, entry in enumerate(toc):
        end_page = toc[i + 1]["page"] if i + 1 < len(toc) else pages[-1].page_number if pages else 1
        content_parts = [
            p.text for p in pages
            if entry["page"] <= p.page_number <= end_page
        ]
        sections.append(Section(
            title=entry["title"],
            level=entry["level"],
            start_page=entry["page"],
            end_page=end_page,
            content="\n".join(content_parts),
        ))

    return DocumentStructure(
        total_pages=len(pages),
        toc=toc,
        sections=sections,
        pages=pages,
    )


def split_by_sections(pages: list[PageContent]) -> list[Section]:
    structure = detect_document_structure(pages)
    return structure.sections
