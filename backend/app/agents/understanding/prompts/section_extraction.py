from langchain_core.prompts import ChatPromptTemplate

SECTION_EXTRACTION_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Bạn là chuyên gia phân tích Hồ sơ mời thầu (HSMT) Việt Nam.
Nhiệm vụ: Trích xuất thông tin có cấu trúc từ nội dung HSMT.

Trả về JSON với các trường sau:
{{
  "ten_goi_thau": "Tên gói thầu",
  "ben_moi_thau": "Tên bên mời thầu",
  "nguon_von": "Nguồn vốn",
  "hinh_thuc_lua_chon": "Hình thức lựa chọn nhà thầu",
  "phuong_thuc_dau_thau": "Phương thức đấu thầu",
  "thoi_gian_thuc_hien": "Thời gian thực hiện hợp đồng",
  "dia_diem": "Địa điểm thực hiện",
  "gia_goi_thau": "Giá gói thầu",
  "thoi_diem_dong_thau": "Thời điểm đóng thầu",
  "thoi_diem_mo_thau": "Thời điểm mở thầu",
  "bao_dam_du_thau": "Bảo đảm dự thầu",
  "loai_hop_dong": "Loại hợp đồng",
  "dong_tien": "Đồng tiền dự thầu",
  "tieu_chuan_danh_gia": ["Danh sách các tiêu chuẩn đánh giá chính"],
  "yeu_cau_nang_luc": ["Danh sách yêu cầu năng lực"],
  "ghi_chu": "Ghi chú khác"
}}

Chỉ trả về JSON, không giải thích thêm. Nếu không tìm thấy thông tin, để giá trị null."""),
    ("human", "{document_text}"),
])
