"""
Node 1: TOC Extraction — Đọc 5-10 trang đầu để lấy mục lục HSMT.

Output: JSON file chứa mục lục + page ranges + priority levels.
Dùng làm index cho các node sau, tránh gửi toàn bộ văn bản vào LLM.
"""
import json
import logging
from pathlib import Path

from app.agents.shared.llm_client import call_llm_json

logger = logging.getLogger(__name__)

TOC_EXTRACTION_PROMPT = """Bạn là AI đọc hiểu hồ sơ mời thầu (HSMT) Việt Nam.

Dưới đây là NỘI DUNG 10 TRANG ĐẦU của một bộ HSMT. Nhiệm vụ của bạn:

1. Tìm MỤC LỤC trong văn bản (thường ở trang 2-3, có dạng liệt kê Phần/Chương/Mục kèm số trang).
2. Nếu KHÔNG có mục lục rõ ràng, hãy phân tích cấu trúc heading để suy ra mục lục.
3. Với mỗi mục, xác định:
   - Trang bắt đầu và kết thúc (ước tính nếu không rõ)
   - Mức ưu tiên đọc:
     * "P0" = đọc đầu tiên (Bảng dữ liệu đấu thầu, Tiêu chuẩn đánh giá)
     * "P1" = đọc khi cần đánh giá sâu (Yêu cầu kỹ thuật, TOR)
     * "P2" = đọc khi chuẩn bị hồ sơ (Điều kiện hợp đồng, Biểu mẫu)

Trả về JSON (không markdown):
{
  "co_muc_luc": true/false,
  "trang_muc_luc": số trang chứa mục lục (null nếu không có),
  "tong_so_trang": số trang ước tính toàn bộ HSMT,
  "cau_truc": [
    {
      "stt": 1,
      "ten": "Tên phần/chương",
      "ten_viet_tat": "E-BDL",
      "trang_bat_dau": 4,
      "trang_ket_thuc": 10,
      "muc_do": "P0",
      "vai_tro": "Thông tin tổng quan gói thầu",
      "chua": ["giá trị", "hình thức", "deadline"]
    }
  ]
}

Lưu ý:
- Nếu HSMT có cấu trúc 3 phần (Thủ tục đấu thầu / Yêu cầu kỹ thuật / Hợp đồng), ghi rõ.
- E-BDL (Bảng dữ liệu đấu thầu) và TCDG (Tiêu chuẩn đánh giá) LUÔN là P0.
- Biểu mẫu, phụ lục là P2.
- Nếu không chắc trang kết thúc, ước tính dựa trên mục tiếp theo.

NỘI DUNG 10 TRANG ĐẦU:
"""


def extract_toc(markdown_path: str, output_dir: str | None = None) -> dict:
    """
    Đọc 10 trang đầu từ file .md, gửi LLM trích xuất mục lục.
    Lưu kết quả ra toc.json cùng thư mục.

    Returns: dict chứa cấu trúc mục lục
    """
    md_path = Path(markdown_path)
    content = md_path.read_text(encoding="utf-8")

    # Lấy 10 trang đầu từ markdown
    pages = content.split("# Trang ")
    # pages[0] = metadata, pages[1] = "1\n...", pages[2] = "2\n..."
    first_pages = []
    for i, page in enumerate(pages[1:11], 1):  # Trang 1-10
        first_pages.append(f"# Trang {page}")

    first_10_pages = "\n".join(first_pages)
    total_pages_in_md = len(pages) - 1  # Exclude metadata section

    logger.info(f"TOC extraction: sending {len(first_pages)} pages ({len(first_10_pages)} chars) to LLM")

    # Call LLM
    prompt = TOC_EXTRACTION_PROMPT + first_10_pages
    toc_data = call_llm_json(step="extract_toc", 
        prompt=prompt,
        model="V Flash",  # Rẻ, nhanh, context đủ
        temperature=0,
        max_tokens=3000,
    )

    # Enrich with actual page count
    if isinstance(toc_data, dict):
        toc_data["tong_so_trang_thuc"] = total_pages_in_md

    # Save toc.json
    out_dir = Path(output_dir) if output_dir else md_path.parent
    toc_path = out_dir / (md_path.stem + "_toc.json")
    toc_path.write_text(json.dumps(toc_data, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"TOC saved: {toc_path} ({len(toc_data.get('cau_truc', []))} sections)")

    return toc_data


def get_pages_for_priority(
    markdown_path: str,
    toc_data: dict,
    priority: str = "P0",
) -> str:
    """
    Lấy NỘI DUNG chỉ các trang thuộc mức ưu tiên nhất định.
    Dùng toc.json để biết cần đọc trang nào.

    Returns: Markdown text chỉ chứa các trang cần thiết
    """
    md_path = Path(markdown_path)
    content = md_path.read_text(encoding="utf-8")

    # Parse page ranges from TOC
    target_pages: set[int] = set()
    for section in toc_data.get("cau_truc", []):
        if section.get("muc_do") == priority:
            start = section.get("trang_bat_dau", 1)
            end = section.get("trang_ket_thuc", start + 5)
            target_pages.update(range(start, end + 1))

    if not target_pages:
        logger.warning(f"No pages found for priority {priority}")
        return ""

    logger.info(f"Loading {len(target_pages)} pages for {priority}: {sorted(target_pages)}")

    # Extract only target pages from markdown
    pages = content.split("# Trang ")
    selected = []
    for page in pages[1:]:  # Skip metadata
        try:
            page_num = int(page.split("\n")[0].strip())
            if page_num in target_pages:
                selected.append(f"# Trang {page}")
        except ValueError:
            continue

    result = "\n".join(selected)
    logger.info(f"Extracted {len(selected)} pages, {len(result)} chars for {priority}")
    return result


def get_pages_for_section(
    markdown_path: str,
    toc_data: dict,
    section_name: str,
) -> str:
    """
    Lấy nội dung một section cụ thể theo tên (fuzzy match).

    Returns: Markdown text của section đó
    """
    section_name_lower = section_name.lower()

    for section in toc_data.get("cau_truc", []):
        ten = (section.get("ten", "") or "").lower()
        viet_tat = (section.get("ten_viet_tat", "") or "").lower()

        if section_name_lower in ten or section_name_lower in viet_tat:
            return get_pages_for_priority(
                markdown_path,
                {"cau_truc": [section]},
                section.get("muc_do", "P0"),
            )

    logger.warning(f"Section '{section_name}' not found in TOC")
    return ""
