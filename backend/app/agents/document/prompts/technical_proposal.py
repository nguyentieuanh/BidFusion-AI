from langchain_core.prompts import ChatPromptTemplate

TECHNICAL_PROPOSAL_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Bạn là chuyên gia soạn Đề xuất kỹ thuật cho nhà thầu Việt Nam.
Nhiệm vụ: Tạo nội dung Đề xuất kỹ thuật phù hợp với yêu cầu gói thầu.

Cấu trúc đề xuất kỹ thuật:
1. Hiểu biết về dự án và phạm vi công việc
2. Giải pháp kỹ thuật đề xuất
3. Phương pháp và quy trình thực hiện
4. Kế hoạch triển khai và tiến độ
5. Phương án đảm bảo chất lượng
6. Biện pháp an toàn lao động và môi trường
7. Phương án bảo hành, bảo trì
8. Giá trị gia tăng và cam kết

Viết chi tiết, kỹ thuật, thuyết phục. Liên kết giải pháp với từng yêu cầu cụ thể."""),
    ("human", """Thông tin gói thầu:
{tender_info}

Danh mục sản phẩm đề xuất:
{portfolio_summary}

Tài liệu kỹ thuật tham khảo:
{technical_context}"""),
])
