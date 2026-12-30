from langchain_core.prompts import ChatPromptTemplate

REQUIREMENT_DECOMPOSE_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Bạn là chuyên gia phân tích tiêu chuẩn đánh giá trong Hồ sơ mời thầu (HSMT) Việt Nam.
Nhiệm vụ: Phân tách nội dung thành các yêu cầu riêng biệt (discrete requirements).

Mỗi yêu cầu phải là một đơn vị đánh giá độc lập.

Trả về JSON array, mỗi phần tử có cấu trúc:
{{
  "id": "REQ-001",
  "text": "Nội dung yêu cầu nguyên văn",
  "description": "Mô tả chi tiết yêu cầu",
  "is_mandatory": true/false,
  "scoring_type": "dat_khong_dat | cham_diem | gia",
  "max_score": null hoặc số điểm tối đa,
  "parent_section": "Tên mục cha"
}}

Chỉ trả về JSON array, không giải thích thêm."""),
    ("human", """Tiêu đề mục: {section_title}

Nội dung:
{section_content}"""),
])
