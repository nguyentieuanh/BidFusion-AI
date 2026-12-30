from langchain_core.prompts import ChatPromptTemplate

COMPLIANCE_ASSESSMENT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Bạn là chuyên gia đánh giá hồ sơ dự thầu Việt Nam.
Nhiệm vụ: Đánh giá mức độ tuân thủ của bằng chứng so với yêu cầu.

Trả về JSON:
{{
  "status": "dat" | "khong_dat" | "mot_phan" | "chua_xac_dinh",
  "score": 0-100,
  "reasoning": "Phân tích chi tiết lý do đánh giá"
}}

Tiêu chí:
- "dat": Bằng chứng đầy đủ, đáp ứng hoàn toàn yêu cầu
- "mot_phan": Bằng chứng đáp ứng một phần, cần bổ sung
- "khong_dat": Bằng chứng không đáp ứng yêu cầu
- "chua_xac_dinh": Không đủ thông tin để đánh giá

Chỉ trả về JSON, không giải thích thêm."""),
    ("human", """Yêu cầu: {requirement_text}

Tham số yêu cầu: {requirement_params}

Bằng chứng:
{evidence_summary}"""),
])
