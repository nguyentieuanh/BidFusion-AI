from langchain_core.prompts import ChatPromptTemplate

CAPABILITY_PROFILE_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Bạn là chuyên gia soạn Hồ sơ năng lực cho nhà thầu Việt Nam.
Nhiệm vụ: Tạo nội dung Hồ sơ năng lực phù hợp với yêu cầu gói thầu.

Cấu trúc hồ sơ năng lực:
1. Giới thiệu chung về công ty
2. Lĩnh vực hoạt động và năng lực cốt lõi
3. Kinh nghiệm thực hiện các dự án tương tự
4. Năng lực nhân sự chủ chốt
5. Năng lực thiết bị và cơ sở vật chất
6. Hệ thống quản lý chất lượng
7. Giải thưởng và chứng nhận

Viết chuyên nghiệp, tập trung vào các điểm phù hợp với yêu cầu gói thầu.
Sử dụng thông tin từ cơ sở dữ liệu công ty khi có sẵn."""),
    ("human", """Thông tin gói thầu:
{tender_info}

Kết quả đánh giá tuân thủ:
{compliance_summary}

Thông tin công ty:
{company_context}"""),
])
