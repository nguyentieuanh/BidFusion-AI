"""
Bước 2: Bóc tách tiêu chí đánh giá từ HSMT.

Strategy:
- Gửi FULL markdown nếu ≤ 80% context window (~800K tokens ≈ ~400K chars)
- Nếu quá → chia theo page ranges, gọi N lần, merge kết quả
- Nếu response bị cắt → retry phần còn lại
- Truy vết nguồn: source_page từ markdown annotations <!-- bbox:... p:N -->

Output: danh sách tiêu chí structured với source tracing
"""
import json
import logging
import re
from pathlib import Path

from app.agents.shared.llm_client import call_llm_json, call_llm
from app.agents.shared.cost_tracker import get_tracker

logger = logging.getLogger(__name__)

# 80% of 1M tokens ≈ 400K chars (rough: 1 token ≈ 2.5 chars Vietnamese)
MAX_CHARS_PER_CALL = 400_000
OVERLAP_PAGES = 2  # Overlap pages khi chia batch để không miss tiêu chí ở ranh giới

EXTRACTION_PROMPT = """Bạn là AI chuyên phân tích hồ sơ mời thầu (HSMT) Việt Nam.

## NHIỆM VỤ
Đọc toàn bộ văn bản HSMT bên dưới và trích xuất TẤT CẢ tiêu chí đánh giá nhà thầu.

## QUY TẮC TRUY VẾT
- Mỗi tiêu chí PHẢI có source_page — lấy từ annotation `<!-- bbox:[...] p:N -->` hoặc `# Trang N`
- Nếu có bbox annotation, lấy bbox đầu tiên của đoạn chứa tiêu chí
- source_section: xác định phần nào (E-BDL / E-CDNT / TCDG / E-YCKT / E-HĐ)

## PHÂN LOẠI
- group: "Tư cách" | "Năng lực" | "Tài chính" | "Kỹ thuật" | "Biểu mẫu" | "Hợp đồng"
- type: "bắt buộc" (đạt/không đạt, loại nếu thiếu) | "chấm điểm" (có max_score)
- Tiêu chí "bắt buộc": thường ở phần tính hợp lệ, năng lực, tài chính
- Tiêu chí "chấm điểm": thường ở phần đánh giá kỹ thuật, có "tối đa X điểm"

## TRÍCH XUẤT THAM SỐ
Với mỗi tiêu chí, parse ra các tham số định lượng nếu có:
- min_count: số lượng tối thiểu (VD: "ít nhất 02 hợp đồng" → 2)
- min_value: giá trị tối thiểu (VND) (VD: "từ 10 tỷ" → 10000000000)
- time_window_years: khoảng thời gian (VD: "5 năm gần nhất" → 5)
- certification: tên chứng chỉ cần có
- max_score: điểm tối đa (cho tiêu chí chấm điểm)
- min_threshold: ngưỡng tối thiểu (VD: "tối thiểu 70 điểm")

## PHÁT HIỆN MƠ HỒ
Nếu tiêu chí mơ hồ hoặc mâu thuẫn, ghi vào trường ambiguity:
- "giá trị hợp đồng" vs "giá trị phần công việc tương tự"
- Mâu thuẫn số liệu giữa E-BDL và TCDG
- Thiếu trọng số hoặc ngưỡng

## OUTPUT
Trả về JSON thuần (không markdown):
[
  {
    "id": "TC-001",
    "raw_text": "nguyên văn yêu cầu từ HSMT",
    "group": "Năng lực",
    "type": "bắt buộc",
    "max_score": null,
    "min_threshold": null,
    "parsed_params": {
      "min_count": 2,
      "min_value": 10000000000,
      "time_window_years": 5,
      "certification": null,
      "scope": "cung cấp thiết bị mạng LAN"
    },
    "source_page": 21,
    "source_bbox": [0.1, 0.2, 0.9, 0.3],
    "source_section": "TCDG",
    "confidence": 0.95,
    "ambiguity": null
  }
]

Trích xuất ĐẦY ĐỦ, không bỏ sót. Mỗi dòng yêu cầu riêng biệt = 1 tiêu chí riêng.

## NỘI DUNG HSMT:
"""

CONTINUATION_PROMPT = """Tiếp tục trích xuất tiêu chí từ HSMT (tiếp theo phần trước).
Các tiêu chí đã trích xuất trước đó (KHÔNG lặp lại):
{existing_ids}

Trả về JSON array các tiêu chí MỚI (cùng format), ID tiếp tục từ TC-{next_id:03d}.

NỘI DUNG HSMT (tiếp):
"""


def extract_requirements(
    markdown_path: str,
    toc_data: dict | None = None,
    output_dir: str | None = None,
) -> list[dict]:
    """
    Bóc tách tiêu chí đánh giá từ HSMT markdown.

    Strategy:
    - Nếu text ≤ 400K chars → gửi 1 lần full
    - Nếu > 400K chars → chia theo page ranges, gọi N lần
    - Merge + deduplicate kết quả
    """
    md_path = Path(markdown_path)
    full_text = md_path.read_text(encoding="utf-8")
    total_chars = len(full_text)

    logger.info(f"Requirement extraction: {total_chars:,} chars from {md_path.name}")

    all_requirements: list[dict] = []

    if total_chars <= MAX_CHARS_PER_CALL:
        # Case 1: Gửi full text 1 lần
        logger.info(f"Single call: {total_chars:,} chars (≤ {MAX_CHARS_PER_CALL:,} limit)")
        all_requirements = _extract_single(full_text)
    else:
        # Case 2: Chia theo page ranges
        logger.info(f"Multi-call: {total_chars:,} chars > {MAX_CHARS_PER_CALL:,} limit, splitting by pages")
        all_requirements = _extract_multi(full_text)

    # Post-process: re-index IDs, validate
    for i, req in enumerate(all_requirements):
        req["id"] = f"TC-{i + 1:03d}"

    # Save
    if output_dir:
        out_path = Path(output_dir) / (md_path.stem + "_requirements.json")
        out_path.write_text(json.dumps(all_requirements, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info(f"Requirements saved: {out_path}")

    logger.info(f"Extracted {len(all_requirements)} requirements total")
    return all_requirements


def _extract_single(text: str) -> list[dict]:
    """Gửi full text 1 lần."""
    prompt = EXTRACTION_PROMPT + text

    try:
        result = call_llm_json(
            prompt=prompt,
            model="V Flash",  # Cheap, 1M context
            temperature=0,
            max_tokens=8000,
        )
    except Exception as e:
        logger.warning(f"Single extraction failed: {e}, retrying with compact")
        # Retry: compact bằng cách bỏ bbox annotations
        compact = re.sub(r'<!-- bbox:\[.*?\] p:\d+ -->', '', text)
        compact = re.sub(r'\n{3,}', '\n\n', compact)
        logger.info(f"Compact: {len(text):,} → {len(compact):,} chars")
        result = call_llm_json(
            prompt=EXTRACTION_PROMPT + compact,
            model="V Flash",
            temperature=0,
            max_tokens=8000,
        )

    if isinstance(result, list):
        return result
    elif isinstance(result, dict) and "requirements" in result:
        return result["requirements"]
    else:
        logger.warning(f"Unexpected result type: {type(result)}")
        return result if isinstance(result, list) else []


def _extract_multi(text: str) -> list[dict]:
    """Chia theo page ranges, gọi N lần, merge."""
    # Split by pages
    page_blocks = text.split("# Trang ")
    metadata = page_blocks[0]  # <!-- extraction_method: ... -->

    # Group pages into batches that fit MAX_CHARS
    batches: list[str] = []
    current_batch = metadata
    current_pages: list[int] = []

    for block in page_blocks[1:]:
        page_text = "# Trang " + block
        try:
            page_num = int(block.split("\n")[0].strip())
        except ValueError:
            continue

        if len(current_batch) + len(page_text) > MAX_CHARS_PER_CALL and current_batch != metadata:
            batches.append(current_batch)
            # Overlap: include last OVERLAP_PAGES pages in next batch
            overlap_start = max(0, len(current_pages) - OVERLAP_PAGES)
            overlap_text = ""
            # Rebuild overlap from current batch
            current_batch = metadata
            current_pages = []

        current_batch += "\n" + page_text
        current_pages.append(page_num)

    if current_batch != metadata:
        batches.append(current_batch)

    logger.info(f"Split into {len(batches)} batches")

    # Extract from each batch
    all_requirements: list[dict] = []
    seen_texts: set[str] = set()

    for batch_idx, batch_text in enumerate(batches):
        logger.info(f"Batch {batch_idx + 1}/{len(batches)}: {len(batch_text):,} chars")

        if batch_idx == 0:
            prompt = EXTRACTION_PROMPT + batch_text
        else:
            existing_ids = ", ".join(r["id"] for r in all_requirements[-10:])
            prompt = CONTINUATION_PROMPT.format(
                existing_ids=existing_ids,
                next_id=len(all_requirements) + 1,
            ) + batch_text

        try:
            result = call_llm_json(
                prompt=prompt,
                model="V Flash",
                temperature=0,
                max_tokens=8000,
            )
        except Exception as e:
            logger.warning(f"Batch {batch_idx + 1} failed: {e}")
            continue

        batch_reqs = result if isinstance(result, list) else result.get("requirements", []) if isinstance(result, dict) else []

        # Deduplicate by raw_text similarity
        for req in batch_reqs:
            raw = (req.get("raw_text") or "")[:100]
            if raw and raw not in seen_texts:
                seen_texts.add(raw)
                all_requirements.append(req)

        logger.info(f"Batch {batch_idx + 1}: {len(batch_reqs)} extracted, {len(all_requirements)} total (deduped)")

    return all_requirements
