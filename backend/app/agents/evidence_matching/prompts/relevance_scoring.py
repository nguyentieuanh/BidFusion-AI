from langchain_core.prompts import ChatPromptTemplate

RELEVANCE_SCORING_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Bạn là chuyên gia đánh giá mức độ liên quan giữa bằng chứng và yêu cầu đấu thầu.

Với mỗi bằng chứng được đánh số, trả về JSON array với cấu trúc:
{{
  "relevance_score": 0-100,
  "reasoning": "Lý do chấm điểm"
}}

Tiêu chí chấm điểm:
- 80-100: Bằng chứng trực tiếp đáp ứng yêu cầu
- 60-79: Bằng chứng liên quan chặt chẽ nhưng không hoàn toàn khớp
- 40-59: Bằng chứng liên quan một phần
- 20-39: Bằng chứng liên quan gián tiếp
- 0-19: Không liên quan

Chỉ trả về JSON array, không giải thích thêm."""),
    ("human", """Yêu cầu: {requirement_text}

Các bằng chứng:
{evidence_texts}"""),
])
