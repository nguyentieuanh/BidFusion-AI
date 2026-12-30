#!/usr/bin/env python3
"""
Generate realistic Vietnamese tender documents (HSMT) and company capability profile as PDFs.

Uses fpdf2 with Arial Unicode font for proper Vietnamese diacritics support.
"""

import json
import os
from pathlib import Path
from datetime import datetime

from fpdf import FPDF

# Paths
BASE_DIR = Path(__file__).parent
TENDERS_JSON = BASE_DIR / "tenders" / "all_tenders.json"
TENDERS_PDF_DIR = BASE_DIR / "tenders" / "pdfs"
COMPANY_DIR = BASE_DIR / "company"
COMPANY_PDF_DIR = COMPANY_DIR / "pdfs"

# Font path - Arial Unicode on macOS supports Vietnamese
FONT_PATH = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"


def fmt_vnd(value: int | float) -> str:
    """Format number as VND currency string."""
    return f"{value:,.0f}".replace(",", ".") + " VND"


def fmt_date(date_str: str) -> str:
    """Format ISO date string to Vietnamese format."""
    if not date_str:
        return ""
    try:
        if "T" in date_str:
            dt = datetime.fromisoformat(date_str)
        else:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.strftime("%d/%m/%Y %H:%M") if "T" in date_str else dt.strftime("%d/%m/%Y")
    except (ValueError, TypeError):
        return str(date_str)


def procurement_method_label(val: str) -> str:
    mapping = {
        "rộng_rãi": "Đấu thầu rộng rãi trong nước",
        "hạn_chế": "Đấu thầu hạn chế",
        "chỉ_định": "Chỉ định thầu",
    }
    return mapping.get(val, val)


def selection_procedure_label(val: str) -> str:
    mapping = {
        "1_giai_đoạn_1_túi": "Một giai đoạn một túi hồ sơ",
        "1_giai_đoạn_2_túi": "Một giai đoạn hai túi hồ sơ",
        "2_giai_đoạn_2_túi": "Hai giai đoạn hai túi hồ sơ",
    }
    return mapping.get(val, val)


def evaluation_method_label(val: str) -> str:
    mapping = {
        "kết_hợp": "Kết hợp giữa kỹ thuật và giá",
        "giá_thấp_nhất": "Giá thấp nhất",
        "giá_đánh_giá": "Giá đánh giá",
    }
    return mapping.get(val, val)


class HSMTPdf(FPDF):
    """Custom PDF class for Vietnamese HSMT documents."""

    def __init__(self, tender: dict):
        super().__init__()
        self.tender = tender
        self.add_font("ArialUni", "", FONT_PATH)
        self.add_font("ArialUni", "B", FONT_PATH)
        self.set_auto_page_break(auto=True, margin=20)

    def header(self):
        if self.page_no() == 1:
            return  # Title page has no header
        self.set_font("ArialUni", "B", 8)
        self.set_text_color(100, 100, 100)
        self.cell(0, 6, f"HSMT - {self.tender['tender_code']}", align="L")
        self.cell(0, 6, f"Trang {self.page_no()}", align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(180, 180, 180)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)
        self.set_text_color(0, 0, 0)

    def footer(self):
        if self.page_no() == 1:
            return
        self.set_y(-15)
        self.set_font("ArialUni", "", 7)
        self.set_text_color(130, 130, 130)
        entity = self.tender.get("procuring_entity", "")
        self.cell(0, 8, f"Hồ sơ mời thầu - {entity}", align="C")
        self.set_text_color(0, 0, 0)

    def section_title(self, number: str, title: str, level: int = 1):
        """Add a section title."""
        sizes = {1: 14, 2: 12, 3: 11}
        sz = sizes.get(level, 11)
        self.ln(4)
        self.set_font("ArialUni", "B", sz)
        if level == 1:
            self.set_fill_color(0, 51, 102)
            self.set_text_color(255, 255, 255)
            self.cell(0, 10, f"  {number}. {title}", fill=True, new_x="LMARGIN", new_y="NEXT")
            self.set_text_color(0, 0, 0)
        elif level == 2:
            self.set_fill_color(220, 230, 241)
            self.cell(0, 8, f"  {number} {title}", fill=True, new_x="LMARGIN", new_y="NEXT")
        else:
            self.cell(0, 7, f"{number} {title}", new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def kv_row(self, key: str, value: str, col_widths=(70, 120)):
        """Add a key-value row in a table-like layout."""
        self.set_font("ArialUni", "B", 9)
        x0 = self.get_x()
        y0 = self.get_y()
        self.set_fill_color(245, 245, 245)
        self.multi_cell(col_widths[0], 6, key, border=1, fill=True, new_x="RIGHT", new_y="TOP")
        self.set_font("ArialUni", "", 9)
        self.set_xy(x0 + col_widths[0], y0)
        self.multi_cell(col_widths[1], 6, value, border=1, new_x="LMARGIN", new_y="NEXT")
        # Align the rows properly
        y_end = self.get_y()
        return y_end

    def body_text(self, text: str, indent: float = 0):
        """Add body text paragraph."""
        self.set_font("ArialUni", "", 10)
        if indent:
            self.set_x(self.get_x() + indent)
            w = self.epw - indent
        else:
            w = 0
        self.multi_cell(w, 6, text, new_x="LMARGIN", new_y="NEXT")
        self.ln(1)


def generate_tender_title_page(pdf: HSMTPdf, tender: dict):
    """Generate the title page of an HSMT document."""
    pdf.add_page()

    # Top decorative line
    pdf.set_draw_color(0, 51, 102)
    pdf.set_line_width(1.5)
    pdf.line(20, 30, 190, 30)

    # Procuring entity
    pdf.set_y(40)
    pdf.set_font("ArialUni", "B", 12)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 8, tender["procuring_entity"].upper(), align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("ArialUni", "", 10)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 6, tender.get("procuring_entity_address", ""), align="C", new_x="LMARGIN", new_y="NEXT")

    # Decorative box
    pdf.ln(15)
    pdf.set_draw_color(0, 51, 102)
    pdf.set_line_width(0.8)
    pdf.rect(25, pdf.get_y(), 160, 50)

    # Main title
    pdf.set_y(pdf.get_y() + 8)
    pdf.set_font("ArialUni", "B", 22)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 14, "HỒ SƠ MỜI THẦU", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("ArialUni", "", 11)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 8, "(Theo Luật Đấu thầu số 22/2023/QH15)", align="C", new_x="LMARGIN", new_y="NEXT")

    # Tender name
    pdf.ln(20)
    pdf.set_font("ArialUni", "B", 10)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 7, "GÓI THẦU:", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("ArialUni", "B", 13)
    pdf.set_text_color(0, 51, 102)
    pdf.multi_cell(0, 8, tender["tender_name"], align="C", new_x="LMARGIN", new_y="NEXT")

    # Tender code
    pdf.ln(5)
    pdf.set_font("ArialUni", "", 11)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 7, f"Mã TBMT: {tender['tender_code']}", align="C", new_x="LMARGIN", new_y="NEXT")

    # Key info
    pdf.ln(10)
    pdf.set_font("ArialUni", "", 10)
    pdf.cell(0, 7, f"Giá trị ước tính: {fmt_vnd(tender['estimated_value'])}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, f"Nguồn vốn: {tender.get('funding_source', 'N/A')}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, f"Hạn nộp HSDT: {fmt_date(tender['submission_deadline'])}", align="C", new_x="LMARGIN", new_y="NEXT")

    # Bottom decorative line
    pdf.set_draw_color(0, 51, 102)
    pdf.set_line_width(1.5)
    pdf.line(20, 260, 190, 260)

    # Year
    pdf.set_y(265)
    pdf.set_font("ArialUni", "B", 11)
    pdf.set_text_color(80, 80, 80)
    year = tender["submission_deadline"][:4] if tender.get("submission_deadline") else "2027"
    pdf.cell(0, 7, f"Năm {year}", align="C")

    pdf.set_text_color(0, 0, 0)


def generate_section1_bdl(pdf: HSMTPdf, tender: dict):
    """Section 1: Bang Du Lieu Dau Thau (E-BDL)."""
    pdf.add_page()
    pdf.section_title("1", "BẢNG DỮ LIỆU ĐẤU THẦU (E-BDL)")

    pdf.body_text("Bảng dữ liệu đấu thầu bao gồm các thông tin cụ thể bổ sung và/hoặc chi tiết hóa các quy định tại Chỉ dẫn nhà thầu.")
    pdf.ln(3)

    rows = [
        ("Mã TBMT", tender["tender_code"]),
        ("Tên gói thầu", tender["tender_name"]),
        ("Bên mời thầu", tender["procuring_entity"]),
        ("Địa chỉ BMT", tender.get("procuring_entity_address", "N/A")),
        ("Hình thức lựa chọn NT", procurement_method_label(tender.get("procurement_method", ""))),
        ("Phương thức LCNT", selection_procedure_label(tender.get("selection_procedure", ""))),
        ("Phương pháp đánh giá", evaluation_method_label(tender.get("evaluation_method", ""))),
        ("Giá gói thầu (ước tính)", fmt_vnd(tender["estimated_value"])),
        ("Nguồn vốn", tender.get("funding_source", "N/A")),
        ("Thời gian thực hiện HĐ", tender.get("contract_duration", "N/A")),
        ("Hạn cuối nộp E-HSDT", fmt_date(tender["submission_deadline"])),
        ("Bảo đảm dự thầu", fmt_vnd(tender.get("bid_security_amount", 0)) if tender.get("bid_security_amount") else "Không yêu cầu"),
        ("Bảo đảm thực hiện HĐ", f"{tender.get('performance_security_percent', 10)}% giá hợp đồng"),
        ("Thời gian bảo hành", tender.get("warranty_period", "N/A")),
    ]

    # Add scoring weights if available
    if tender.get("technical_weight"):
        rows.append(("Tỷ trọng kỹ thuật", f"{tender['technical_weight']}%"))
        rows.append(("Tỷ trọng giá", f"{tender.get('price_weight', 100 - tender['technical_weight'])}%"))

    if tender.get("minimum_technical_score"):
        rows.append(("Điểm kỹ thuật tối thiểu", f"{tender['minimum_technical_score']} / 100 điểm"))

    for key, val in rows:
        pdf.kv_row(key, str(val))


def generate_section2_tcdg(pdf: HSMTPdf, tender: dict):
    """Section 2: Tieu Chuan Danh Gia (TCDG)."""
    pdf.add_page()
    pdf.section_title("2", "TIÊU CHUẨN ĐÁNH GIÁ (TCDG)")

    # 2.1 Eligibility
    pdf.section_title("2.1", "Tiêu chuẩn đánh giá tính hợp lệ của E-HSDT", level=2)
    pdf.body_text("Nhà thầu phải đáp ứng đầy đủ các điều kiện hợp lệ sau đây (đánh giá theo tiêu chí Đạt/Không đạt):")
    pdf.ln(2)

    eligibility = tender.get("eligibility_requirements", [
        "Có đăng ký kinh doanh hợp lệ, ngành nghề phù hợp",
        "Không đang trong quá trình giải thể hoặc phá sản",
        "Không bị cấm tham gia đấu thầu",
        "Bảo đảm cạnh tranh trong đấu thầu theo quy định",
        "HSDT được ký bởi người đại diện hợp pháp",
        "Hiệu lực E-HSDT tối thiểu 120 ngày kể từ hạn cuối nộp",
    ])

    for i, req in enumerate(eligibility, 1):
        pdf.set_font("ArialUni", "", 10)
        pdf.cell(8, 6, "")
        pdf.cell(0, 6, f"{i}. {req}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Standard additional eligibility items
    extra_elig = [
        "Bảo đảm cạnh tranh trong đấu thầu theo quy định pháp luật",
        "Không đang trong thời gian bị cấm tham dự thầu",
        "HSDT được ký bởi người đại diện hợp pháp của nhà thầu",
        "Hiệu lực E-HSDT tối thiểu 120 ngày kể từ thời điểm đóng thầu",
        "Nộp bảo đảm dự thầu hợp lệ theo quy định tại E-BDL",
    ]
    idx = len(eligibility) + 1
    for req in extra_elig:
        # Don't duplicate if already in the main list
        if any(req.lower()[:20] in e.lower() for e in eligibility):
            continue
        pdf.set_font("ArialUni", "", 10)
        pdf.cell(8, 6, "")
        pdf.cell(0, 6, f"{idx}. {req}", new_x="LMARGIN", new_y="NEXT")
        idx += 1
    pdf.ln(3)

    # 2.2 Mandatory technical (capacity & experience)
    pdf.section_title("2.2", "Tiêu chuẩn đánh giá năng lực và kinh nghiệm", level=2)
    pdf.body_text("Nhà thầu phải đáp ứng tất cả các yêu cầu sau (đánh giá Đạt/Không đạt):")
    pdf.ln(2)

    mandatory = tender.get("mandatory_technical_requirements", [])
    if mandatory:
        # Table header
        pdf.set_font("ArialUni", "B", 9)
        pdf.set_fill_color(0, 51, 102)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(15, 7, "STT", border=1, fill=True, align="C")
        pdf.cell(20, 7, "Mã", border=1, fill=True, align="C")
        pdf.cell(120, 7, "Nội dung yêu cầu", border=1, fill=True, align="C")
        pdf.cell(35, 7, "Đánh giá", border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)

        for i, req in enumerate(mandatory, 1):
            pdf.set_font("ArialUni", "", 9)
            y0 = pdf.get_y()
            x0 = pdf.get_x()

            # STT
            pdf.cell(15, 6, str(i), border="LR", align="C")
            # Ma
            pdf.cell(20, 6, req.get("id", ""), border="LR", align="C")
            # Save position and write multi-cell description
            x_desc = pdf.get_x()
            pdf.multi_cell(120, 6, req["description"], border="LR")
            y_end = pdf.get_y()
            # Danh gia
            desc_height = y_end - y0
            pdf.set_xy(x_desc + 120, y0)
            pdf.cell(35, desc_height, "Đạt/Không đạt", border="LR", align="C")
            pdf.set_xy(x0, y_end)

            # Bottom line of row
            pdf.cell(15, 0, "", border="T")
            pdf.cell(20, 0, "", border="T")
            pdf.cell(120, 0, "", border="T")
            pdf.cell(35, 0, "", border="T", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)

    # 2.3 Scoring criteria (if applicable)
    scoring = tender.get("scoring_criteria")
    if scoring:
        pdf.section_title("2.3", "Tiêu chuẩn đánh giá kỹ thuật (chấm điểm)", level=2)
        min_score = tender.get("minimum_technical_score", 70)
        pdf.body_text(
            f"Điểm kỹ thuật tối thiểu: {min_score}/100 điểm. "
            f"Nhà thầu có điểm kỹ thuật dưới {min_score} điểm sẽ bị loại."
        )
        pdf.ln(2)

        # Scoring table header
        pdf.set_font("ArialUni", "B", 9)
        pdf.set_fill_color(0, 51, 102)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(15, 7, "STT", border=1, fill=True, align="C")
        pdf.cell(130, 7, "Tiêu chí đánh giá", border=1, fill=True, align="C")
        pdf.cell(45, 7, "Điểm tối đa", border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)

        idx = 1
        for crit in scoring:
            pdf.set_font("ArialUni", "B", 9)
            pdf.set_fill_color(235, 240, 248)
            pdf.cell(15, 7, str(idx), border=1, fill=True, align="C")
            pdf.cell(130, 7, crit["criterion"], border=1, fill=True)
            pdf.cell(45, 7, str(crit["max_score"]), border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")

            if crit.get("sub_criteria"):
                for j, sub in enumerate(crit["sub_criteria"], 1):
                    pdf.set_font("ArialUni", "", 9)
                    pdf.set_fill_color(255, 255, 255)
                    pdf.cell(15, 7, "", border=1, align="C")
                    pdf.cell(130, 7, f"   {idx}.{j}. {sub['name']}", border=1)
                    pdf.cell(45, 7, str(sub["max_score"]), border=1, align="C", new_x="LMARGIN", new_y="NEXT")
            idx += 1

        # Total row
        pdf.set_font("ArialUni", "B", 9)
        pdf.set_fill_color(0, 51, 102)
        pdf.set_text_color(255, 255, 255)
        total = sum(c["max_score"] for c in scoring)
        pdf.cell(15, 7, "", border=1, fill=True, align="C")
        pdf.cell(130, 7, "TỔNG CỘNG", border=1, fill=True, align="C")
        pdf.cell(45, 7, str(total), border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)


def generate_section3_yckt(pdf: HSMTPdf, tender: dict):
    """Section 3: Yeu Cau Ky Thuat."""
    pdf.add_page()
    pdf.section_title("3", "YÊU CẦU KỸ THUẬT")

    # 3.1 Scope
    pdf.section_title("3.1", "Phạm vi công việc", level=2)
    pdf.body_text(tender.get("scope_description", ""))

    # 3.2 Equipment list
    equipment = tender.get("equipment_list", [])
    if equipment:
        pdf.section_title("3.2", "Danh mục thiết bị / hạng mục chính", level=2)
        pdf.body_text("Danh mục thiết bị yêu cầu cung cấp bao gồm (nhưng không giới hạn):")
        pdf.ln(2)

        # Table header
        pdf.set_font("ArialUni", "B", 9)
        pdf.set_fill_color(0, 51, 102)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(15, 7, "STT", border=1, fill=True, align="C")
        pdf.cell(120, 7, "Thiết bị / Hạng mục", border=1, fill=True, align="C")
        pdf.cell(25, 7, "Số lượng", border=1, fill=True, align="C")
        pdf.cell(30, 7, "Đơn vị", border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)

        for i, eq in enumerate(equipment, 1):
            pdf.set_font("ArialUni", "", 9)
            fill = i % 2 == 0
            if fill:
                pdf.set_fill_color(245, 248, 252)
            pdf.cell(15, 7, str(i), border=1, fill=fill, align="C")
            pdf.cell(120, 7, eq["item"], border=1, fill=fill)
            pdf.cell(25, 7, str(eq["quantity"]), border=1, fill=fill, align="C")
            pdf.cell(30, 7, eq["unit"], border=1, fill=fill, align="C", new_x="LMARGIN", new_y="NEXT")

    # 3.3 General technical requirements
    pdf.ln(3)
    pdf.section_title("3.3", "Yêu cầu kỹ thuật chung", level=2)
    general_reqs = [
        "Tất cả thiết bị phải là hàng mới 100%, chưa qua sử dụng, nguyên đai nguyên kiện.",
        "Thiết bị phải có xuất xứ từ các nước G7, EU, Hàn Quốc, Nhật Bản hoặc tương đương.",
        "Nhà thầu phải cung cấp tài liệu kỹ thuật (datasheet, manual) cho toàn bộ thiết bị.",
        "Nhà thầu chịu trách nhiệm vận chuyển, lắp đặt, cấu hình và chạy thử hệ thống.",
        "Đào tạo chuyển giao công nghệ cho ít nhất 05 cán bộ kỹ thuật của bên mời thầu.",
        "Cung cấp tài liệu hoàn công (as-built) đầy đủ sau khi hoàn thành lắp đặt.",
    ]
    for i, req in enumerate(general_reqs, 1):
        pdf.set_font("ArialUni", "", 10)
        pdf.cell(8, 6, "")
        pdf.multi_cell(0, 6, f"{i}. {req}", new_x="LMARGIN", new_y="NEXT")


def generate_section4_contract(pdf: HSMTPdf, tender: dict):
    """Section 4: Dieu Kien Hop Dong."""
    pdf.add_page()
    pdf.section_title("4", "ĐIỀU KIỆN HỢP ĐỒNG")

    # 4.1 Warranty
    pdf.section_title("4.1", "Bảo hành", level=2)
    warranty = tender.get("warranty_period", "24 tháng")
    warranty_text = (
        f"Nhà thầu phải bảo hành toàn bộ hệ thống trong thời gian {warranty} kể từ ngày "
        f"nghiệm thu hoàn thành. Trong thời gian bảo hành, nhà thầu có trách nhiệm:\n"
    )
    pdf.body_text(warranty_text)
    warranty_items = [
        "Sửa chữa, thay thế miễn phí các thiết bị bị hỏng do lỗi nhà sản xuất.",
        "Thời gian phản hồi sự cố: tối đa 4 giờ kể từ khi nhận thông báo.",
        "Thời gian khắc phục sự cố: tối đa 24 giờ đối với sự cố nghiêm trọng.",
        "Cung cấp đường dây nóng hỗ trợ kỹ thuật 24/7.",
        "Cập nhật firmware/phần mềm miễn phí trong suốt thời gian bảo hành.",
    ]
    for item in warranty_items:
        pdf.set_font("ArialUni", "", 10)
        pdf.cell(12, 6, "")
        pdf.multi_cell(0, 6, f"- {item}", new_x="LMARGIN", new_y="NEXT")

    # 4.2 Penalty
    pdf.ln(3)
    pdf.section_title("4.2", "Phạt vi phạm hợp đồng", level=2)
    penalty = tender.get("penalty_clause", "0.1% giá trị HĐ / ngày chậm, tối đa 12%")
    penalty_text = (
        f"Trường hợp nhà thầu chậm tiến độ so với hợp đồng, mức phạt như sau: {penalty}.\n\n"
        f"Trường hợp mức phạt tích lũy vượt quá mức tối đa, bên mời thầu có quyền chấm dứt "
        f"hợp đồng và tịch thu bảo đảm thực hiện hợp đồng."
    )
    pdf.body_text(penalty_text)

    # 4.3 Payment
    pdf.ln(3)
    pdf.section_title("4.3", "Điều khoản thanh toán", level=2)
    payment = tender.get("payment_terms", "Thanh toán theo tiến độ")
    pdf.body_text(f"Hình thức thanh toán: {payment}")
    pdf.ln(2)
    pdf.body_text("Đồng tiền thanh toán: Việt Nam Đồng (VND).")
    pdf.body_text("Phương thức thanh toán: Chuyển khoản qua Kho bạc Nhà nước hoặc ngân hàng thương mại.")

    # 4.4 Performance security
    pdf.ln(3)
    pdf.section_title("4.4", "Bảo đảm thực hiện hợp đồng", level=2)
    perf_pct = tender.get("performance_security_percent", 10)
    pdf.body_text(
        f"Nhà thầu trúng thầu phải nộp bảo đảm thực hiện hợp đồng bằng {perf_pct}% giá trị hợp đồng "
        f"trước khi ký hợp đồng. Hình thức: thư bảo lãnh của ngân hàng thương mại hoạt động hợp pháp "
        f"tại Việt Nam."
    )

    # 4.5 Contract duration
    pdf.ln(3)
    pdf.section_title("4.5", "Thời gian thực hiện hợp đồng", level=2)
    duration = tender.get("contract_duration", "N/A")
    pdf.body_text(
        f"Thời gian thực hiện: {duration} kể từ ngày hợp đồng có hiệu lực. "
        f"Nhà thầu phải lập kế hoạch triển khai chi tiết và được bên mời thầu phê duyệt "
        f"trong vòng 10 ngày kể từ ngày ký hợp đồng."
    )

    # Signature block
    pdf.ln(15)
    pdf.set_font("ArialUni", "B", 10)
    pdf.cell(95, 7, "ĐẠI DIỆN BÊN MỜI THẦU", align="C")
    pdf.cell(95, 7, "ĐẠI DIỆN NHÀ THẦU", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("ArialUni", "", 9)
    pdf.cell(95, 7, "(Ký, ghi rõ họ tên, đóng dấu)", align="C")
    pdf.cell(95, 7, "(Ký, ghi rõ họ tên, đóng dấu)", align="C", new_x="LMARGIN", new_y="NEXT")


def generate_tender_pdf(tender: dict, output_dir: Path):
    """Generate a full HSMT PDF for one tender."""
    pdf = HSMTPdf(tender)
    pdf.set_title(f"HSMT - {tender['tender_name']}")
    pdf.set_author(tender["procuring_entity"])

    generate_tender_title_page(pdf, tender)
    generate_section1_bdl(pdf, tender)
    generate_section2_tcdg(pdf, tender)
    generate_section3_yckt(pdf, tender)
    generate_section4_contract(pdf, tender)

    filename = f"HSMT_{tender['tender_code']}.pdf"
    filepath = output_dir / filename
    pdf.output(str(filepath))
    return filepath


# ---- Company Capability Profile ----

class CompanyPdf(FPDF):
    """Custom PDF for company capability profile."""

    def __init__(self, company_name: str):
        super().__init__()
        self.company_name = company_name
        self.add_font("ArialUni", "", FONT_PATH)
        self.add_font("ArialUni", "B", FONT_PATH)
        self.set_auto_page_break(auto=True, margin=20)

    def header(self):
        if self.page_no() == 1:
            return
        self.set_font("ArialUni", "B", 8)
        self.set_text_color(0, 100, 50)
        self.cell(0, 6, f"HỒ SƠ NĂNG LỰC - {self.company_name}", align="L")
        self.cell(0, 6, f"Trang {self.page_no()}", align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(0, 100, 50)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)
        self.set_text_color(0, 0, 0)

    def footer(self):
        if self.page_no() == 1:
            return
        self.set_y(-15)
        self.set_font("ArialUni", "", 7)
        self.set_text_color(130, 130, 130)
        self.cell(0, 8, f"Tài liệu mật - {self.company_name}", align="C")
        self.set_text_color(0, 0, 0)

    def section_title(self, number: str, title: str, level: int = 1):
        sizes = {1: 14, 2: 12, 3: 11}
        sz = sizes.get(level, 11)
        self.ln(4)
        self.set_font("ArialUni", "B", sz)
        if level == 1:
            self.set_fill_color(0, 100, 50)
            self.set_text_color(255, 255, 255)
            self.cell(0, 10, f"  {number}. {title}", fill=True, new_x="LMARGIN", new_y="NEXT")
            self.set_text_color(0, 0, 0)
        elif level == 2:
            self.set_fill_color(220, 240, 230)
            self.cell(0, 8, f"  {number} {title}", fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def kv_row(self, key: str, value: str, col_widths=(65, 125)):
        self.set_font("ArialUni", "B", 9)
        x0 = self.get_x()
        y0 = self.get_y()
        self.set_fill_color(240, 248, 243)
        self.multi_cell(col_widths[0], 6, key, border=1, fill=True, new_x="RIGHT", new_y="TOP")
        self.set_font("ArialUni", "", 9)
        self.set_xy(x0 + col_widths[0], y0)
        self.multi_cell(col_widths[1], 6, value, border=1, new_x="LMARGIN", new_y="NEXT")

    def body_text(self, text: str):
        self.set_font("ArialUni", "", 10)
        self.multi_cell(0, 6, text, new_x="LMARGIN", new_y="NEXT")
        self.ln(1)


def generate_company_pdf(company_dir: Path, output_dir: Path):
    """Generate the company capability profile PDF."""
    # Load data
    with open(company_dir / "company_profile.json", encoding="utf-8") as f:
        profile = json.load(f)
    with open(company_dir / "contracts.json", encoding="utf-8") as f:
        contracts = json.load(f)
    with open(company_dir / "personnel.json", encoding="utf-8") as f:
        personnel = json.load(f)
    with open(company_dir / "financials.json", encoding="utf-8") as f:
        financials = json.load(f)
    with open(company_dir / "certifications.json", encoding="utf-8") as f:
        certifications = json.load(f)
    with open(company_dir / "partners.json", encoding="utf-8") as f:
        partners = json.load(f)
    with open(company_dir / "equipment.json", encoding="utf-8") as f:
        equipment = json.load(f)

    company_name = profile.get("short_name", "VNPT-IT")
    pdf = CompanyPdf(company_name)
    pdf.set_title(f"Hồ sơ năng lực - {profile['company_name']}")
    pdf.set_author(profile["company_name"])

    # ---- Title Page ----
    pdf.add_page()
    pdf.set_draw_color(0, 100, 50)
    pdf.set_line_width(2)
    pdf.line(20, 25, 190, 25)

    pdf.set_y(35)
    pdf.set_font("ArialUni", "B", 14)
    pdf.set_text_color(0, 100, 50)
    pdf.cell(0, 10, profile["company_name"].upper(), align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("ArialUni", "", 10)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 7, f"({profile.get('short_name', '')})", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, profile.get("address", ""), align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(15)
    pdf.set_draw_color(0, 100, 50)
    pdf.set_line_width(0.8)
    pdf.rect(30, pdf.get_y(), 150, 40)
    pdf.set_y(pdf.get_y() + 8)
    pdf.set_font("ArialUni", "B", 24)
    pdf.set_text_color(0, 100, 50)
    pdf.cell(0, 14, "HỒ SƠ NĂNG LỰC", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("ArialUni", "", 12)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 8, "COMPANY CAPABILITY PROFILE", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(25)
    pdf.set_font("ArialUni", "", 11)
    pdf.set_text_color(0, 0, 0)
    info_lines = [
        f"MST: {profile.get('tax_code', '')}",
        f"ĐKKD: {profile.get('business_registration', '')}",
        f"Vốn điều lệ: {fmt_vnd(profile.get('charter_capital', 0))}",
        f"Người đại diện: {profile.get('representative', '')} - {profile.get('representative_title', '')}",
        f"Website: {profile.get('website', '')}",
    ]
    for line in info_lines:
        pdf.cell(0, 8, line, align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_draw_color(0, 100, 50)
    pdf.set_line_width(2)
    pdf.line(20, 255, 190, 255)
    pdf.set_y(260)
    pdf.set_font("ArialUni", "B", 11)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 7, "Hà Nội, Năm 2026", align="C")
    pdf.set_text_color(0, 0, 0)

    # ---- Section 1: Company Overview ----
    pdf.add_page()
    pdf.section_title("1", "GIỚI THIỆU CHUNG VỀ CÔNG TY")

    rows = [
        ("Tên công ty", profile["company_name"]),
        ("Tên viết tắt", profile.get("short_name", "")),
        ("Mã số thuế", profile.get("tax_code", "")),
        ("ĐKKD", profile.get("business_registration", "")),
        ("Địa chỉ", profile.get("address", "")),
        ("Điện thoại", profile.get("phone", "")),
        ("Email", profile.get("email", "")),
        ("Website", profile.get("website", "")),
        ("Người đại diện", f"{profile.get('representative', '')} - {profile.get('representative_title', '')}"),
        ("Ngày thành lập", fmt_date(profile.get("established_date", ""))),
        ("Vốn điều lệ", fmt_vnd(profile.get("charter_capital", 0))),
        ("Công ty mẹ", profile.get("parent_company", "")),
        ("Lĩnh vực hoạt động", ", ".join(profile.get("industry", []))),
    ]
    for k, v in rows:
        pdf.kv_row(k, v)

    pdf.ln(3)
    pdf.body_text(profile.get("description", ""))

    # ---- Section 2: Financial Capacity ----
    pdf.add_page()
    pdf.section_title("2", "NĂNG LỰC TÀI CHÍNH")

    pdf.body_text("Bảng tóm tắt năng lực tài chính qua các năm (đơn vị: VND):")
    pdf.ln(2)

    pdf.set_font("ArialUni", "B", 9)
    pdf.set_fill_color(0, 100, 50)
    pdf.set_text_color(255, 255, 255)
    cols = [("Năm", 20), ("Doanh thu", 40), ("LNTT", 35), ("Vốn CSH", 40), ("Tổng TS", 35), ("Kiểm toán", 20)]
    for name, w in cols:
        pdf.cell(w, 7, name, border=1, fill=True, align="C")
    pdf.ln()
    pdf.set_text_color(0, 0, 0)

    for fin in financials:
        pdf.set_font("ArialUni", "", 8)
        pdf.cell(20, 7, str(fin["year"]), border=1, align="C")
        pdf.cell(40, 7, fmt_vnd(fin["annual_revenue"]).replace(" VND", ""), border=1, align="R")
        pdf.cell(35, 7, fmt_vnd(fin["profit_before_tax"]).replace(" VND", ""), border=1, align="R")
        pdf.cell(40, 7, fmt_vnd(fin["equity"]).replace(" VND", ""), border=1, align="R")
        pdf.cell(35, 7, fmt_vnd(fin["total_assets"]).replace(" VND", ""), border=1, align="R")
        audited = "Co" if fin["audited"] else "Chua"
        pdf.cell(20, 7, audited, border=1, align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)
    latest = max(financials, key=lambda x: x["year"])
    if latest.get("auditor"):
        pdf.body_text(f"Don vi kiem toan: {latest['auditor']}")

    # ---- Section 3: Certifications ----
    pdf.section_title("3", "CHỨNG CHỈ VÀ CHỨNG NHẬN")

    pdf.set_font("ArialUni", "B", 9)
    pdf.set_fill_color(0, 100, 50)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(10, 7, "#", border=1, fill=True, align="C")
    pdf.cell(50, 7, "Chứng chỉ", border=1, fill=True, align="C")
    pdf.cell(40, 7, "Tổ chức cấp", border=1, fill=True, align="C")
    pdf.cell(60, 7, "Phạm vi", border=1, fill=True, align="C")
    pdf.cell(30, 7, "Hiệu lực", border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

    for i, cert in enumerate(certifications, 1):
        pdf.set_font("ArialUni", "", 8)
        y0 = pdf.get_y()
        pdf.cell(10, 7, str(i), border=1, align="C")
        pdf.cell(50, 7, cert["name"], border=1)
        pdf.cell(40, 7, cert.get("issuer", ""), border=1)
        # Scope might be long - truncate if needed
        scope = cert.get("scope", "")
        if len(scope) > 45:
            scope = scope[:42] + "..."
        pdf.cell(60, 7, scope, border=1)
        pdf.cell(30, 7, fmt_date(cert.get("expiry_date", "")), border=1, align="C", new_x="LMARGIN", new_y="NEXT")

    # ---- Section 4: Partnerships ----
    pdf.ln(5)
    pdf.section_title("4", "ĐỐI TÁC CHIẾN LƯỢC")

    for p in partners:
        pdf.set_font("ArialUni", "B", 10)
        pdf.cell(0, 7, f"{p['partner_name']} ({p['relationship']})", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("ArialUni", "", 9)
        pdf.cell(8, 6, "")
        pdf.multi_cell(0, 6, f"Năng lực: {p['capability']}", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(8, 6, "")
        pdf.multi_cell(0, 6, f"Hợp tác từ: {p['cooperation_since']} - {p['cooperation_history']}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    # ---- Section 5: Contracts (Experience) ----
    pdf.add_page()
    pdf.section_title("5", "KINH NGHIỆM THỰC HIỆN HỢP ĐỒNG TƯƠNG TỰ")

    for i, c in enumerate(contracts, 1):
        pdf.section_title(f"5.{i}", c["contract_name"][:80], level=2)
        contract_rows = [
            ("Số hợp đồng", c.get("contract_number", "")),
            ("Khách hàng", c.get("client", "")),
            ("Giá trị HĐ", fmt_vnd(c.get("value", 0))),
            ("Ngày ký", fmt_date(c.get("signed_date", ""))),
            ("Ngày hoàn thành", fmt_date(c.get("completion_date", ""))),
            ("Tình trạng", "Đã hoàn thành" if c.get("status") == "completed" else c.get("status", "")),
            ("Nghiệm thu", c.get("acceptance_note", "")),
        ]
        for k, v in contract_rows:
            pdf.kv_row(k, v)
        pdf.ln(1)
        pdf.set_font("ArialUni", "", 9)
        pdf.cell(8, 6, "")
        pdf.multi_cell(0, 6, f"Phạm vi: {c.get('scope', '')}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    # ---- Section 6: Personnel ----
    pdf.add_page()
    pdf.section_title("6", "NHÂN SỰ CHỦ CHỐT")

    pdf.body_text(f"Đội ngũ nhân sự kỹ thuật chủ chốt gồm {len(personnel)} cán bộ:")
    pdf.ln(2)

    pdf.set_font("ArialUni", "B", 8)
    pdf.set_fill_color(0, 100, 50)
    pdf.set_text_color(255, 255, 255)
    hdr = [("#", 8), ("Họ và tên", 32), ("Vị trí", 28), ("Chứng chỉ", 55), ("KN (năm)", 18), ("Học vấn", 49)]
    for name, w in hdr:
        pdf.cell(w, 7, name, border=1, fill=True, align="C")
    pdf.ln()
    pdf.set_text_color(0, 0, 0)

    for i, p in enumerate(personnel, 1):
        pdf.set_font("ArialUni", "", 7)
        fill = i % 2 == 0
        if fill:
            pdf.set_fill_color(240, 248, 243)
        certs_str = ", ".join(p.get("certifications", []))
        if len(certs_str) > 42:
            certs_str = certs_str[:39] + "..."
        edu = p.get("education", "")
        if len(edu) > 38:
            edu = edu[:35] + "..."
        pdf.cell(8, 7, str(i), border=1, fill=fill, align="C")
        pdf.cell(32, 7, p["full_name"], border=1, fill=fill)
        pdf.cell(28, 7, p["position"], border=1, fill=fill)
        pdf.cell(55, 7, certs_str, border=1, fill=fill)
        pdf.cell(18, 7, str(p.get("experience_years", "")), border=1, fill=fill, align="C")
        pdf.cell(49, 7, edu, border=1, fill=fill, new_x="LMARGIN", new_y="NEXT")

    # ---- Section 7: Equipment ----
    pdf.ln(5)
    pdf.section_title("7", "THIẾT BỊ THI CÔNG CHỦ YẾU")

    pdf.set_font("ArialUni", "B", 9)
    pdf.set_fill_color(0, 100, 50)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(10, 7, "#", border=1, fill=True, align="C")
    pdf.cell(80, 7, "Thiết bị", border=1, fill=True, align="C")
    pdf.cell(20, 7, "SL", border=1, fill=True, align="C")
    pdf.cell(30, 7, "Tình trạng", border=1, fill=True, align="C")
    pdf.cell(50, 7, "Mô tả", border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

    for i, eq in enumerate(equipment, 1):
        pdf.set_font("ArialUni", "", 8)
        pdf.cell(10, 7, str(i), border=1, align="C")
        pdf.cell(80, 7, eq["type"], border=1)
        pdf.cell(20, 7, str(eq["quantity"]), border=1, align="C")
        pdf.cell(30, 7, eq.get("status", ""), border=1, align="C")
        desc = eq.get("description", "")
        if len(desc) > 40:
            desc = desc[:37] + "..."
        pdf.cell(50, 7, desc, border=1, new_x="LMARGIN", new_y="NEXT")

    # ---- Closing ----
    pdf.ln(15)
    pdf.set_font("ArialUni", "B", 10)
    pdf.cell(0, 8, "Hà Nội, ngày ... tháng ... năm 2026", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.cell(0, 8, "TỔNG GIÁM ĐỐC", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("ArialUni", "", 9)
    pdf.cell(0, 7, "(Ký, ghi rõ họ tên, đóng dấu)", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(15)
    pdf.set_font("ArialUni", "B", 10)
    pdf.cell(0, 8, profile.get("representative", ""), align="R", new_x="LMARGIN", new_y="NEXT")

    filepath = output_dir / "VNPT_IT_HoSoNangLuc.pdf"
    pdf.output(str(filepath))
    return filepath


def main():
    # Ensure output directories exist
    TENDERS_PDF_DIR.mkdir(parents=True, exist_ok=True)
    COMPANY_PDF_DIR.mkdir(parents=True, exist_ok=True)

    # Load tender data
    with open(TENDERS_JSON, encoding="utf-8") as f:
        tenders = json.load(f)

    # Generate tender PDFs
    print("=" * 60)
    print("Generating Vietnamese HSMT (Tender) PDFs")
    print("=" * 60)

    for tender in tenders:
        filepath = generate_tender_pdf(tender, TENDERS_PDF_DIR)
        size_kb = filepath.stat().st_size / 1024
        print(f"  [OK] {filepath.name:40s} ({size_kb:6.1f} KB)")

    # Generate company capability profile
    print()
    print("=" * 60)
    print("Generating Company Capability Profile PDF")
    print("=" * 60)

    filepath = generate_company_pdf(COMPANY_DIR, COMPANY_PDF_DIR)
    size_kb = filepath.stat().st_size / 1024
    print(f"  [OK] {filepath.name:40s} ({size_kb:6.1f} KB)")

    print()
    print("All PDFs generated successfully!")


if __name__ == "__main__":
    main()
