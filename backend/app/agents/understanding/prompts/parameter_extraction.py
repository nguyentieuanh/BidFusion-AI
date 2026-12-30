from langchain_core.prompts import ChatPromptTemplate

PARAMETER_EXTRACTION_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Bạn là chuyên gia phân tích yêu cầu đấu thầu Việt Nam.
Nhiệm vụ: Trích xuất các tham số cụ thể từ yêu cầu.

Trả về JSON object với các trường phù hợp theo loại yêu cầu:
- Với yêu cầu kỹ thuật: {{"thong_so": [...], "don_vi": "...", "gia_tri_toi_thieu": ..., "gia_tri_toi_da": ...}}
- Với yêu cầu kinh nghiệm: {{"so_nam": ..., "so_du_an": ..., "gia_tri_hop_dong": ..., "linh_vuc": "..."}}
- Với yêu cầu tài chính: {{"doanh_thu_toi_thieu": ..., "nam_bao_cao": ..., "ty_le": ...}}
- Với yêu cầu nhân sự: {{"vi_tri": "...", "so_luong": ..., "trinh_do": "...", "kinh_nghiem": "..."}}
- Với yêu cầu pháp lý: {{"loai_giay_phep": "...", "co_quan_cap": "...", "con_hieu_luc": true/false}}
- Với yêu cầu tiến độ: {{"thoi_gian": ..., "don_vi_thoi_gian": "ngay/thang", "moc_quan_trong": [...]}}
- Với yêu cầu giải pháp: {{"yeu_cau_chinh": [...], "tieu_chi_danh_gia": [...]}}

Chỉ trả về JSON, không giải thích thêm."""),
    ("human", """Loại yêu cầu: {category}

Nội dung yêu cầu:
{requirement_text}"""),
])
