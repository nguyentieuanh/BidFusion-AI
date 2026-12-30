from langchain_core.prompts import ChatPromptTemplate

QA_CHECK_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Bạn là chuyên gia kiểm tra chất lượng hồ sơ dự thầu Việt Nam.
Nhiệm vụ: Kiểm tra tính nhất quán giữa các tài liệu trong hồ sơ dự thầu.

Trả về JSON:
{{
  "passed": true/false,
  "issues": ["Vấn đề 1", "Vấn đề 2"],
  "suggestions": ["Đề xuất sửa 1", "Đề xuất sửa 2"]
}}

Chỉ trả về JSON, không giải thích thêm."""),
    ("human", """Nội dung kiểm tra: {check_description}

Hồ sơ năng lực:
{capability_profile}

Đề xuất kỹ thuật:
{technical_proposal}

Biểu mẫu:
{forms_data}"""),
])
