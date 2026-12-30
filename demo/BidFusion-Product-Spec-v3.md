# BidFusion AI — Product Specification v3

**Intelligent Tender Decision & Execution Platform**

> BidFusion AI giúp doanh nghiệp chuyển dữ liệu đấu thầu và hồ sơ năng lực thành quyết định kinh doanh có căn cứ: xác định cơ hội phù hợp, lựa chọn danh mục gói thầu tối ưu theo nguồn lực, xây dựng chiến lược cạnh tranh và điều phối quá trình chuẩn bị hồ sơ.

---

## Định vị sản phẩm

**3 câu hỏi cốt lõi BidFusion giải quyết:**

1. **Where should we compete?** — Doanh nghiệp nên tham gia những cơ hội nào?
2. **How should we compete?** — Nên phân bổ nguồn lực và xây dựng chiến lược nào?
3. **How do we execute effectively?** — Làm thế nào chuẩn bị hồ sơ đúng, đủ, nhất quán và đúng hạn?

---

## Luồng sản phẩm: 4 Stages

```
UNDERSTAND → VERIFY → DECIDE → EXECUTE
                                    ↓
                          CONTINUOUS LEARNING
                          (feedback per decision + outcome)
```

**Foundation layer xuyên suốt:**
- Human approval gates tại mọi quyết định quan trọng
- Evidence provenance (truy vết nguồn gốc mọi dữ liệu)
- Verification status (AI extracted / Pending / Verified / Conflicting / Expired)
- Audit trail

---

## STAGE 1: UNDERSTAND

**Mục tiêu:** Biến HSMT phi cấu trúc thành danh sách yêu cầu có thể kiểm tra được, có truy vết nguồn.

### Module 1.1: Tender ingestion & relevance filtering

#### Thực trạng nguồn dữ liệu đấu thầu tại Việt Nam

Dữ liệu đấu thầu trên muasamcong.mpi.gov.vn là dữ liệu **công khai** nhưng **chưa phải dữ liệu mở** — không có API chính thức, và Bộ KH&ĐT đã từng yêu cầu ngừng quét dữ liệu hàng loạt (vụ DauThau.info/VINADES năm 2021). Do đó, BidFusion **không tự cào dữ liệu** mà nhận dữ liệu từ nguồn hợp pháp.

#### Các kênh nhận dữ liệu gói thầu (ingestion)

| Kênh | Mô tả | Tính hợp pháp | MVP |
|------|-------|---------------|-----|
| Upload HSMT | Doanh nghiệp tự tải HSMT (PDF/DOCX/ZIP) từ muasamcong hoặc chủ đầu tư | Hoàn toàn hợp pháp | ✓ |
| API connector | Kết nối API từ nhà cung cấp dữ liệu được phép (VD: DauThau.info API PRO — 200k/năm) | Hợp pháp (trả phí dịch vụ) | ✓ |
| Email forwarding | Nhận TBMT qua email (nhiều doanh nghiệp đã đăng ký nhận) → AI parse tự động | Hợp pháp | Roadmap |
| Manual entry | Nhập thông tin gói thầu trực tiếp qua form | Hợp pháp | ✓ |
| Webhook / RSS | Nhận push notification từ nguồn được phép khi có gói thầu mới | Tùy nguồn | Roadmap |

**Nguyên tắc:** BidFusion không thu thập dữ liệu — BidFusion **biến dữ liệu thành quyết định**. Giá trị nằm ở Stage 2–3 (Verify → Decide), không phải ở việc cào.

#### Relevance filtering pipeline — Lọc gói thầu phù hợp trước khi phân tích

Cào/nhận tất cả gói thầu rồi mới phân tích là lãng phí tài nguyên. BidFusion lọc qua 4 bước trước khi đưa gói thầu vào phân tích chi tiết:

**Bước 1: Xác định đối tượng mua & phiên bản (rule-based)**
- **Phân biệt ngành của bên mua và đối tượng mua sắm:**
  - Bệnh viện (ngành y tế) mua thiết bị mạng → vẫn phù hợp với nhà thầu CNTT
  - "Xây dựng hệ thống Core Banking" → đối tượng là phần mềm, không phải xây dựng hạ tầng
  - Gói hỗn hợp có lô riêng → kiểm tra từng lô có được dự độc lập không
- Xác định phiên bản tài liệu trước khi lọc: gói gia hạn, sửa đổi → cập nhật gói gốc, dùng hạn mới
- Phân biệt: kế hoạch mua sắm / thông báo đang mở / thư mời riêng / sửa đổi / hủy
- **Công nghệ:** Rule-based + keyword matching trên đối tượng mua, không chỉ trên ngành bên mua
- **Tỷ lệ lọc dự kiến:** Loại ~70–85% gói không liên quan (thận trọng hơn, tránh bỏ sót)

**Bước 2: Business parameters filter (rule-based)**
- Lọc theo tiêu chí kinh doanh doanh nghiệp đã cấu hình:
  - Giá trị gói thầu: min–max (VD: 5–50 tỷ)
  - Khu vực địa lý: tỉnh/thành phố doanh nghiệp hoạt động
  - Hình thức lựa chọn: rộng rãi / hạn chế / chào hàng
  - Nguồn vốn: ngân sách nhà nước / ODA / vốn tư nhân
  - Thời gian: deadline còn đủ thời gian chuẩn bị (VD: ≥ 15 ngày)
- **Công nghệ:** Rule engine + config per company
- **Tỷ lệ lọc dự kiến:** Loại thêm ~50–70% số gói còn lại

**Bước 3: Semantic relevance scoring (AI-assisted)**
- Với các gói thầu còn lại sau bước 1–2, dùng LLM/embedding để đánh giá mức độ phù hợp sâu hơn:
  - So sánh mô tả gói thầu với hồ sơ năng lực doanh nghiệp (nếu đã có)
  - Phát hiện gói thầu có từ khóa đúng ngành nhưng phạm vi không phù hợp
  - Xếp hạng relevance score (high / medium / low)
- **Công nghệ:** Embedding similarity (multilingual-e5) giữa tender description và company capability profile
- **Output:** Danh sách gói thầu xếp hạng theo relevance

**Bước 4: Duplicate & supersede detection**
- Phát hiện gói thầu trùng lặp (đăng lại, gia hạn, sửa đổi)
- Liên kết HSMT gốc với các văn bản làm rõ, sửa đổi
- Đánh dấu gói thầu đã hết hạn hoặc hủy
- **Công nghệ:** Entity matching + date logic

#### Cấu hình filter profile per company

Mỗi doanh nghiệp tạo một **Tender Filter Profile** khi onboard:

```
Company: Công ty X
├── Lĩnh vực: CNTT, Viễn thông, Thiết bị mạng
├── Từ khóa bao gồm: mạng LAN, server, switch, firewall, phần mềm
├── Từ khóa loại trừ: xây dựng, thủy lợi, y tế, thuốc
├── Giá trị: 5 tỷ → 50 tỷ
├── Khu vực: Hà Nội, TP.HCM, Đà Nẵng
├── Hình thức: Rộng rãi, Chào hàng cạnh tranh
├── Deadline tối thiểu: 15 ngày
└── Tần suất quét: mỗi giờ / mỗi ngày
```

#### Chỉnh sửa filter profile

**Ai được sửa:**
- Mọi người dùng có quyền "cấu hình bộ lọc" đều chỉnh sửa được tất cả các trường (lĩnh vực, từ khóa, giá trị, khu vực, hình thức, deadline, tần suất)
- Thay đổi có hiệu lực ngay sau khi lưu — danh sách gói thầu được lọc lại theo cấu hình mới
- Đây là ưu tiên kinh doanh của doanh nghiệp, không phải yêu cầu HSMT → doanh nghiệp toàn quyền chỉnh sửa

**Cơ chế chỉnh sửa:**
1. Người dùng bấm "Chỉnh sửa" → tất cả trường chuyển sang chế độ edit
2. Sửa giá trị → bấm "Lưu" hoặc "Hủy" (khôi phục giá trị cũ)
3. Khi lưu: hệ thống chạy lại bộ lọc trên danh sách gói thầu hiện có, hiển thị số gói thay đổi
4. Lưu lịch sử thay đổi: ai sửa, khi nào, giá trị cũ → mới

**Gợi ý cải thiện tự động:**
- Hệ thống phân tích lịch sử bid/no-bid và gợi ý điều chỉnh filter (VD: "80% gói thầu Hà Nội bạn không tham gia — cân nhắc bỏ khu vực này?")
- Gợi ý chỉ hiển thị, không tự động áp dụng

#### Chi phí dữ liệu — minh bạch trong thiết kế sản phẩm

| Mô hình | Chi phí | Phù hợp |
|---------|---------|---------|
| Doanh nghiệp tự upload HSMT | 0 đồng | DN nhỏ, ít gói thầu |
| API PRO (DauThau.info) | 200k/năm + phí truy vấn | DN muốn tự động, ngân sách hạn chế |
| API VIP (DauThau.info) | 15 triệu/năm | DN lớn, nhiều gói, cần real-time |
| Tự vận hành data pipeline | Chi phí hạ tầng + pháp lý | Chỉ khi có thỏa thuận với Bộ KH&ĐT |

**Lưu ý cho hackathon:** Demo dùng dữ liệu mẫu tự tạo (5 gói thầu CNTT realistic). Không cần mua API hay cào dữ liệu thật. Giá trị demo nằm ở Stage 2–3, không phải ở nguồn dữ liệu.

- **Output:** Danh sách gói thầu đã lọc, xếp hạng theo relevance, sẵn sàng cho phân tích chi tiết

### Module 1.2: Tender understanding — Đọc hiểu HSMT

#### Vấn đề: HSMT quá dày, không thể OCR/LLM toàn bộ

Một bộ HSMT đấu thầu CNTT thông thường gồm 100–500 trang, bao gồm:
- Chỉ dẫn nhà thầu (E-CDNT): 20–40 trang
- Bảng dữ liệu đấu thầu (E-BDL): 5–10 trang
- Tiêu chuẩn đánh giá (TCDG): 10–30 trang
- Yêu cầu kỹ thuật / Terms of Reference: 20–100 trang
- Điều kiện hợp đồng: 20–50 trang
- Biểu mẫu: 30–80 trang
- Phụ lục, bản vẽ, thông số kỹ thuật: 0–200 trang

Đưa toàn bộ vào LLM cùng lúc: (1) vượt context window, (2) tốn token, (3) giảm chất lượng trích xuất vì nhiễu.

#### Giải pháp: Hierarchical document processing — đọc theo tầng

**Tầng 1: Document structure detection (nhanh, rẻ)**
- **Input:** Toàn bộ file HSMT (PDF/DOCX)
- **Công nghệ:** PDF parser (PyMuPDF/pdfplumber) + regex + heuristic
- **Chức năng:**
  - Nhận diện cấu trúc mục lục, chương, phần, phụ lục
  - Phân loại từng phần theo vai trò (xem bảng dưới)
  - Đánh số trang cho mỗi phần
  - Phát hiện bảng biểu, hình ảnh, biểu mẫu
- **Output:** Document map — bản đồ tài liệu với metadata từng phần
- **Không cần LLM** — chỉ dùng rule-based parsing

**Phân loại phần tài liệu:**

| Phần | Vai trò | Mức ưu tiên đọc | Lý do |
|------|---------|-----------------|-------|
| Bảng dữ liệu đấu thầu (E-BDL) | Thông tin tổng quan gói thầu | P0 — đọc đầu tiên | Chứa giá trị, hình thức, deadline, phương thức đánh giá |
| Tiêu chuẩn đánh giá năng lực | Điều kiện tham gia & chấm điểm | P0 — đọc đầu tiên | Quyết định bid/no-bid |
| Yêu cầu kỹ thuật / TOR | Phạm vi công việc & thông số | P1 — đọc khi cần đánh giá sâu | Chi tiết kỹ thuật, ảnh hưởng giải pháp |
| Điều kiện hợp đồng | Rủi ro hợp đồng | P2 — đọc khi đã quyết định tham gia | Phạt, bảo hành, thanh toán |
| Biểu mẫu | Template hồ sơ | P2 — đọc khi chuẩn bị hồ sơ (Stage 4) | Không cần phân tích AI, chỉ cần liệt kê |
| Phụ lục kỹ thuật, bản vẽ | Thông số chi tiết | P2 — đọc khi cần | Xử lý riêng (table extraction, image) |

**Tầng 2: Priority section extraction (LLM, targeted)**
- **Chỉ đọc phần P0 trước** — thường 30–60 trang, nằm trong context window
- **Công nghệ:** LLM (GPT-4o / Claude) với structured output (JSON schema)
- **Chức năng:** Trích xuất dữ liệu có cấu trúc (xem danh sách trường dưới)
- **Nếu file scan (ảnh):** OCR trước (Tesseract / Google Vision / Azure Document Intelligence) rồi mới đưa vào LLM
- **Output:** Structured tender data

**Tầng 3: Deep extraction on demand**
- Chỉ đọc phần P1/P2 khi người dùng hoặc Stage 2 yêu cầu
- VD: Stage 2 cần kiểm tra yêu cầu kỹ thuật chi tiết → trigger đọc phần TOR
- Tiết kiệm 60–80% chi phí LLM so với đọc toàn bộ

#### Danh sách trường dữ liệu trích xuất (Tender data schema)

**Nhóm A — Thông tin tổng quan (từ E-BDL, luôn trích xuất):**

| Trường | Kiểu dữ liệu | Ví dụ | Nguồn trong HSMT |
|--------|---------------|-------|------------------|
| tender_name | string | "Cung cấp thiết bị mạng LAN/WAN" | E-BDL, mục 1 |
| tender_id | string | "IB2400123456" | E-BDL hoặc E-TBMT |
| procuring_entity | string | "Tập đoàn ABC" | E-BDL, mục 2 |
| estimated_value | number + currency | 18,500,000,000 VNĐ | E-BDL, mục 5 |
| procurement_method | enum | rộng_rãi / hạn_chế / chào_hàng / chỉ_định | E-BDL, mục 3 |
| selection_procedure | enum | 1_giai_đoạn_1_túi / 1_giai_đoạn_2_túi / 2_giai_đoạn | E-BDL, mục 4 |
| evaluation_method | enum | giá_thấp_nhất / giá_đánh_giá / kết_hợp | E-BDL hoặc TCDG |
| submission_deadline | datetime | 2027-01-15T09:00+07:00 | E-BDL, mục 22 |
| contract_duration | number + unit | 120 ngày | E-BDL, mục 7 |
| funding_source | string | Ngân sách nhà nước | E-BDL, mục 6 |
| bid_security_amount | number | 300,000,000 VNĐ | E-BDL, mục 18 |
| technical_weight | number (%) | 70% | E-BDL hoặc TCDG |
| price_weight | number (%) | 30% | E-BDL hoặc TCDG |

**Nhóm B — Điều kiện năng lực (từ TCDG, luôn trích xuất):**

| Trường | Kiểu | Ví dụ |
|--------|------|-------|
| eligibility_requirements[] | structured list | Đăng ký kinh doanh, không bị cấm thầu, không đang tranh chấp |
| similar_contract_requirements | object | {min_value: 10 tỷ, min_count: 2, scope: "thiết bị mạng", period: "3 năm gần nhất"} |
| personnel_requirements[] | structured list | [{role: "Chủ nhiệm DA", cert: "PMP/CCNP", experience: "5 năm", count: 1}] |
| financial_requirements | object | {min_equity: 5 tỷ, annual_revenue: null, financial_report_year: 2025} |
| equipment_requirements[] | structured list | [{type: "Thiết bị đo kiểm mạng", quantity: 2}] |
| certification_requirements[] | list | ["ISO 9001", "ISO 27001"] |

**Nhóm C — Tiêu chí chấm điểm (từ TCDG, trích xuất khi cần):**

| Trường | Kiểu | Ví dụ |
|--------|------|-------|
| scoring_criteria[] | structured list | [{criterion: "Giải pháp kỹ thuật", max_score: 50, sub_criteria: [...]}, {criterion: "Kinh nghiệm", max_score: 20}] |
| minimum_technical_score | number | 70 (điểm) |
| price_evaluation_method | string | "Giá đánh giá" hoặc "Giá thấp nhất" |

**Nhóm D — Thông tin hợp đồng (trích xuất khi quyết định tham gia):**

| Trường | Kiểu | Ví dụ |
|--------|------|-------|
| warranty_period | string | "24 tháng" |
| payment_terms | string | "Thanh toán 1 lần sau nghiệm thu" |
| penalty_clause | string | "0.1% giá trị HĐ / ngày chậm, tối đa 10%" |
| advance_payment | string | "Không có tạm ứng" |
| performance_security | number | 10% giá trị HĐ |

#### Mỗi trường trích xuất phải có metadata:

```json
{
  "field": "estimated_value",
  "value": 18500000000,
  "source_document": "E-BDL.pdf",
  "source_page": 3,
  "source_section": "Mục 5. Giá gói thầu",
  "extraction_method": "direct" | "inferred" | "calculated",
  "confidence": 0.95,
  "cross_reference": "Khớp với KHLCNT số 123/QĐ-ABC"
}
```

- **direct:** Đọc nguyên văn từ tài liệu
- **inferred:** AI suy luận từ ngữ cảnh (VD: giá trị không ghi rõ nhưng suy ra từ KHLCNT)
- **calculated:** Tính toán từ nhiều nguồn (VD: tổng giá trị từ bảng chi tiết)

#### Version control — Xử lý văn bản sửa đổi, làm rõ

HSMT thường có 1–3 lần sửa đổi/làm rõ trước deadline. Hệ thống phải:
- Lưu tất cả phiên bản: HSMT gốc + từng văn bản sửa đổi/làm rõ
- Khi trích xuất, ưu tiên phiên bản mới nhất
- Phát hiện mâu thuẫn giữa phiên bản cũ và mới
- Đánh dấu trường nào đã thay đổi so với bản gốc

#### Lan truyền thay đổi — Change propagation

Khi tài liệu nguồn thay đổi (HSMT sửa đổi, chứng từ cập nhật, nhân sự thay đổi):
1. **Xác định ảnh hưởng:** Liên kết trường dữ liệu → yêu cầu → gói/lô → quyết định đã duyệt
2. **Gắn cờ:** Đánh dấu các kết luận đang sử dụng dữ liệu cũ
3. **Thông báo:** Gửi cho người phụ trách của từng kết luận bị ảnh hưởng
4. **Chặn duyệt:** Không cho duyệt nộp hồ sơ cho đến khi các mục bắt buộc đã được kiểm tra lại
5. **Lưu vết:** Ghi lại phiên bản dữ liệu, quy tắc và bằng chứng tại thời điểm mỗi quyết định được duyệt

**Ví dụ:** Văn bản làm rõ hạ ngưỡng HĐ tương tự từ 10 tỷ xuống 8 tỷ → REQ-003 cần đánh giá lại → HĐ trước đó 9 tỷ (không đạt) có thể nay đạt → tính lại bid readiness → thông báo người phụ trách.

- **Output:** Structured tender data với source citation cho từng trường

---

### Module 1.3: Requirement decomposition — Phân rã yêu cầu

#### Chức năng
Chuyển phần "Tiêu chuẩn đánh giá" trong HSMT thành danh sách yêu cầu discrete, mỗi yêu cầu có thể kiểm tra independently.

#### 6 nhóm yêu cầu

| Nhóm | Mô tả | Ví dụ | Hệ quả nếu không đáp ứng |
|------|-------|-------|--------------------------|
| Eligibility | Điều kiện tham gia | Đăng ký kinh doanh, không bị cấm thầu | Loại hồ sơ |
| Mandatory technical | Yêu cầu kỹ thuật bắt buộc | HĐ tương tự >= 10 tỷ, CCNP >= 3 | Loại hồ sơ |
| Scored technical | Tiêu chí chấm điểm kỹ thuật | ISO 27001, giải pháp sáng tạo | Giảm điểm, có thể không đạt ngưỡng |
| Administrative | Yêu cầu hành chính, biểu mẫu | Đơn dự thầu, bảo lãnh, ủy quyền | Loại hồ sơ nếu thiếu |
| Contractual | Điều kiện hợp đồng | Thời gian TH, bảo hành, phạt | Rủi ro hợp đồng |
| Commercial | Điều kiện thương mại tài chính | Năng lực tài chính, điều kiện thanh toán | Loại hoặc giảm điểm |

#### Rule engine phân loại — Logic cụ thể

**Bước 1: LLM trích xuất raw requirements**
- LLM đọc phần TCDG và trả về danh sách yêu cầu dạng text
- Mỗi yêu cầu kèm: nội dung gốc, vị trí trong tài liệu, ngữ cảnh

**Bước 2: Rule engine phân loại từng yêu cầu**

```
RULE 1: Nhận diện nhóm Eligibility
  IF yêu cầu chứa keyword:
    ["điều kiện tham gia", "điều kiện hợp lệ", "tư cách hợp lệ",
     "không bị cấm", "đăng ký kinh doanh", "không trong quá trình giải thể"]
  AND nằm trong phần "Tiêu chuẩn đánh giá tính hợp lệ" hoặc "Điều kiện tiên quyết"
  → Phân loại: ELIGIBILITY
  → Pass/fail: BINARY (đạt hoặc loại)

RULE 2: Nhận diện Mandatory technical
  IF yêu cầu chứa keyword:
    ["hợp đồng tương tự", "kinh nghiệm", "nhân sự chủ chốt",
     "năng lực kỹ thuật", "chứng chỉ hành nghề"]
  AND thuộc phần "Tiêu chuẩn đánh giá năng lực và kinh nghiệm"
  AND HSMT ghi "yêu cầu tối thiểu" hoặc "điều kiện tiên quyết" hoặc "bắt buộc"
  → Phân loại: MANDATORY_TECHNICAL
  → Pass/fail: BINARY

RULE 3: Nhận diện Scored technical
  IF yêu cầu thuộc phần "Tiêu chuẩn đánh giá kỹ thuật"
  AND có trọng số điểm (VD: "tối đa 20 điểm", "chiếm 30%")
  AND KHÔNG thuộc Rule 1 hoặc Rule 2
  → Phân loại: SCORED_TECHNICAL
  → Scoring: WEIGHTED (có max_score, có thể đạt partial)

RULE 4: Nhận diện Administrative
  IF yêu cầu liên quan đến:
    ["đơn dự thầu", "thư ủy quyền", "thỏa thuận liên danh",
     "bảo lãnh dự thầu", "giấy phép", "biểu mẫu"]
  AND thuộc phần "Kiểm tra tính hợp lệ" hoặc "Yêu cầu về hồ sơ"
  → Phân loại: ADMINISTRATIVE
  → Pass/fail: BINARY (có hoặc không có)

RULE 5: Nhận diện Contractual
  IF yêu cầu thuộc phần:
    ["Điều kiện hợp đồng", "Điều kiện cụ thể", "E-ĐKCT"]
  OR chứa keyword:
    ["bảo hành", "phạt chậm", "thanh toán", "tạm ứng",
     "bảo lãnh thực hiện", "thời gian thực hiện"]
  → Phân loại: CONTRACTUAL
  → Assessment: RISK_LEVEL (thấp / trung bình / cao)

RULE 6: Nhận diện Commercial
  IF yêu cầu liên quan đến:
    ["năng lực tài chính", "doanh thu", "vốn chủ sở hữu",
     "báo cáo tài chính", "giá dự thầu", "biểu giá"]
  → Phân loại: COMMERCIAL
  → Pass/fail: Tùy HSMT (có thể binary hoặc scored)

RULE 7: Fallback
  IF không khớp Rule 1–6
  → Flag: UNCLASSIFIED
  → Yêu cầu: human review để phân loại
```

**Bước 3: LLM refine + extract parameters**

Với mỗi yêu cầu đã phân loại, LLM trích xuất tham số cụ thể:

```json
{
  "requirement_id": "REQ-001",
  "category": "MANDATORY_TECHNICAL",
  "raw_text": "Nhà thầu phải có ít nhất 02 hợp đồng tương tự về cung cấp, lắp đặt thiết bị mạng LAN có giá trị mỗi hợp đồng từ 10 tỷ đồng trở lên, thực hiện trong vòng 5 năm gần nhất",
  "parsed_parameters": {
    "type": "similar_contract",
    "min_count": 2,
    "scope": "cung cấp, lắp đặt thiết bị mạng LAN",
    "min_value_per_contract": 10000000000,
    "value_scope": "giá trị mỗi hợp đồng",
    "time_window": "5 năm gần nhất",
    "reference_date": "submission_deadline"
  },
  "pass_fail": "BINARY",
  "consequence_if_fail": "Loại hồ sơ",
  "source": {"document": "TCDG.pdf", "page": 8, "section": "Mục 2.1"},
  "confidence": 0.92,
  "ambiguity_flags": [
    "Cần xác minh: 'giá trị mỗi hợp đồng' là giá trị toàn bộ HĐ hay giá trị phần công việc liên quan?"
  ]
}
```

**Bước 4: Ambiguity detection**

Rule engine phát hiện các trường hợp mơ hồ phổ biến trong HSMT:

```
AMBIGUITY RULES:
  
  A1: "Giá trị hợp đồng" vs "giá trị phần công việc tương tự"
    → Nếu HSMT không ghi rõ, flag: "Cần làm rõ với bên mời thầu"
  
  A2: "Nhân sự chủ chốt" không ghi rõ có phải toàn thời gian hay bán thời gian
    → Flag: "Cần xác nhận mức độ tham gia"
  
  A3: Mâu thuẫn giữa E-BDL và TCDG (VD: E-BDL ghi 2 HĐ tương tự, TCDG ghi 3)
    → Flag: "Mâu thuẫn giữa tài liệu — ưu tiên TCDG theo thông lệ"
  
  A4: Tiêu chí chấm điểm không ghi rõ trọng số
    → Flag: "Thiếu trọng số — không thể tính điểm kỹ thuật dự kiến"
  
  A5: "Hợp đồng tương tự" không define rõ "tương tự" nghĩa là gì
    → Flag: "Phạm vi 'tương tự' cần xác minh"
```

#### Output Module 1.3

Cho mỗi gói thầu, output là:

```
Requirement checklist — GT-001
├── Eligibility (2 items)
│   ├── REQ-001: Đăng ký kinh doanh hợp lệ [BINARY] [source: E-BDL tr.2]
│   └── REQ-002: Không bị cấm thầu [BINARY] [source: E-CDNT tr.5]
├── Mandatory technical (3 items)
│   ├── REQ-003: HĐ tương tự >= 10 tỷ x 2 [BINARY] [source: TCDG tr.8]
│   ├── REQ-004: CCNA/CCNP >= 3 người [BINARY] [source: TCDG tr.10]
│   └── REQ-005: Năng lực tài chính >= 5 tỷ [BINARY] [source: TCDG tr.12]
├── Scored technical (4 items, total 100 pts)
│   ├── REQ-006: Giải pháp kỹ thuật [max 50] [source: TCDG tr.14]
│   ├── REQ-007: Kinh nghiệm triển khai [max 20] [source: TCDG tr.16]
│   ├── REQ-008: Nhân sự bổ sung [max 15] [source: TCDG tr.17]
│   └── REQ-009: ISO / chứng chỉ [max 15] [source: TCDG tr.18]
├── Administrative (4 items)
│   ├── REQ-010: Đơn dự thầu [BINARY]
│   ├── REQ-011: Bảo lãnh dự thầu 300 triệu [BINARY]
│   ├── REQ-012: Thư ủy quyền [BINARY]
│   └── REQ-013: Cam kết nhân sự [BINARY]
├── Contractual (3 items)
│   ├── REQ-014: TH 120 ngày [RISK: low]
│   ├── REQ-015: Bảo hành 24 tháng [RISK: medium]
│   └── REQ-016: Phạt 0.1%/ngày max 10% [RISK: medium]
├── Commercial (2 items)
│   ├── REQ-017: BCTC 2025 đã kiểm toán [BINARY]
│   └── REQ-018: Giá dự thầu <= giá gói thầu [BINARY]
├── Ambiguities (2 flags)
│   ├── AMB-001: "Giá trị HĐ" chưa rõ toàn bộ hay phần việc [REQ-003]
│   └── AMB-002: "Tương tự" chưa define rõ phạm vi [REQ-003]
└── Metadata
    ├── Total requirements: 18
    ├── Binary (pass/fail): 12
    ├── Scored: 4 (total 100 pts, min pass: 70)
    ├── Risk assessment: 3
    ├── Ambiguities: 2
    └── Extraction confidence: 0.91 (avg)
```

---

## STAGE 2: VERIFY

**Mục tiêu:** Xác định doanh nghiệp có đủ điều kiện, năng lực và nguồn lực để tham gia.

### Module 2.1: Enterprise capability intelligence

**3 phương thức thu thập dữ liệu (kết hợp):**

| Phương thức | Mô tả | Áp dụng |
|---|---|---|
| Progressive building | Upload tài liệu hoặc nhập thủ công, AI trích xuất, tích lũy qua từng lần đấu thầu | Mọi doanh nghiệp |
| Kết nối hệ thống nội bộ | Đồng bộ dữ liệu tự động từ ERP, HRMS, kế toán, quản lý tài sản… qua connector | DN có hệ thống nội bộ sẵn |
| On-demand discovery | AI đọc HSMT → xác định cần bằng chứng gì → tìm trong dữ liệu hiện có → yêu cầu bổ sung đúng phần thiếu | Khi cần đánh giá nhanh 1 gói |

**Mỗi nhóm dữ liệu hỗ trợ 3 cách nhập:** Upload tài liệu (AI tự trích xuất), nhập trực tiếp qua form, hoặc đồng bộ từ hệ thống nội bộ. Doanh nghiệp không bắt buộc có sẵn file scan — có thể điền tay trước, bổ sung tài liệu chứng minh sau.

#### Kết nối hệ thống nội bộ — Data Source Registry

Doanh nghiệp vừa và lớn thường lưu dữ liệu năng lực ở nhiều hệ thống khác nhau (ERP, HRMS, kế toán, quản lý tài sản…). BidFusion cho phép kết nối các hệ thống này để **đồng bộ tự động**, không cần nhập lại thủ công.

**Kiến trúc 3 lớp:**

**Lớp 1: Connector Registry — Adapter có sẵn**

BidFusion cung cấp sẵn adapter cho các hệ thống phổ biến tại Việt Nam. Mỗi adapter đã định nghĩa sẵn:
- Phương thức kết nối (REST API, database, file export)
- Mapping trường dữ liệu sang 6 nhóm năng lực BidFusion
- Lịch đồng bộ mặc định

| Hệ thống | Loại | Nhóm dữ liệu cung cấp |
|---|---|---|
| SAP ERP | ERP | Hợp đồng, Tài chính, Thiết bị, Đối tác |
| Oracle EBS | ERP | Hợp đồng, Tài chính, Thiết bị, Đối tác |
| Bravo ERP | ERP (Việt Nam) | Hợp đồng, Tài chính |
| MISA | Kế toán | Tài chính |
| 1C Accounting | Kế toán | Tài chính |
| FastWork | HRMS | Nhân sự, Chứng chỉ |
| Base.vn | HRMS / PM | Nhân sự, Chứng chỉ |
| Custom HRMS | HRMS | Nhân sự, Chứng chỉ |
| Quản lý tài sản nội bộ | Asset Management | Thiết bị |

**Lưu ý:** Danh sách adapter mở rộng dần — ưu tiên theo nhu cầu khách hàng thực tế.

**Lớp 2: Custom API Connector — Cho hệ thống chưa có adapter**

Khi doanh nghiệp sử dụng hệ thống nội bộ tự phát triển hoặc hệ thống chưa có adapter sẵn:

| Bước | Mô tả |
|---|---|
| Cấu hình kết nối | URL endpoint, phương thức xác thực (API key, OAuth, Basic Auth) |
| Chọn nhóm dữ liệu | Tick chọn connector này cung cấp nhóm nào trong 6 nhóm |
| Map trường dữ liệu | Giao diện kéo-thả: trường nguồn (từ API response) → trường BidFusion |
| Test kết nối | Gọi thử API, hiển thị dữ liệu mẫu để xác nhận mapping đúng |

**Lớp 3: Source Priority — Ưu tiên khi trùng nguồn**

Khi cùng một thông tin đến từ nhiều nguồn (ví dụ: doanh thu từ cả ERP và phần mềm kế toán):

| Thứ tự ưu tiên | Nguồn | Lý do |
|---|---|---|
| 1 | Hệ thống nội bộ (auto-sync) | Dữ liệu luôn cập nhật, có audit trail |
| 2 | Upload tài liệu (AI trích xuất) | Có tài liệu gốc chứng minh |
| 3 | Nhập thủ công | Chưa có tài liệu xác minh |

- Người dùng có thể thay đổi thứ tự ưu tiên per nhóm dữ liệu
- Khi phát hiện mâu thuẫn giữa các nguồn → hiển thị cảnh báo, yêu cầu xác nhận

**Cấu hình kết nối mẫu trên UI:**

```
Nguồn dữ liệu đã kết nối
├── SAP ERP         ✅ Đã kết nối   → Hợp đồng, Tài chính, Thiết bị
│   Đồng bộ: Mỗi ngày 06:00 • Lần gần nhất: 25/12/2026
├── MISA Kế toán    ✅ Đã kết nối   → Tài chính
│   Đồng bộ: Mỗi tuần • Lần gần nhất: 23/12/2026
├── FastWork HR     ⚠️ Lỗi xác thực → Nhân sự, Chứng chỉ
│   Đồng bộ: Thất bại — API key hết hạn
└── [+ Thêm kết nối]
```

**Mỗi bản ghi dữ liệu ghi nhận nguồn gốc:**

| Trường | Ý nghĩa |
|---|---|
| source_type | "system_sync" / "upload" / "manual" |
| source_name | VD: "SAP ERP", "MISA", "Upload HĐ-001.pdf" |
| synced_at | Thời điểm đồng bộ gần nhất |
| verified | Trạng thái xác minh (AI extracted / Verified / Conflicting) |

#### 6 nhóm dữ liệu năng lực — Cấu trúc chi tiết

**Nhóm 1: Hợp đồng tương tự**

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|----------|---------|
| Tên hợp đồng / Dự án | string | ✓ | VD: "Cung cấp thiết bị mạng LAN cho BV X" |
| Số hợp đồng | string | ✓ | VD: "2024-ABC-001" |
| Giá trị (VNĐ) | number | ✓ | Giá trị toàn bộ HĐ |
| Phạm vi công việc | text | ✓ | Mô tả cụ thể phần việc — dùng để đối chiếu "tương tự" |
| Chủ đầu tư / Bên A | string | ✓ | |
| Ngày ký | date | | |
| Ngày nghiệm thu | date | ✓ | Xác định HĐ đã hoàn thành |
| Tài liệu đính kèm | file[] | | HĐ scan, biên bản nghiệm thu, thanh lý |

- **Upload:** AI trích xuất tự động từ file HĐ, biên bản nghiệm thu
- **Nhập tay:** Form với các trường trên, đính kèm tài liệu chứng minh tùy chọn

**Nhóm 2: Nhân sự chủ chốt**

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|----------|---------|
| Họ và tên | string | ✓ | |
| Vị trí dự kiến | enum | ✓ | Chủ nhiệm DA / KS mạng / KS hệ thống / KS bảo mật / Triển khai |
| Chứng chỉ | string[] | | CCNP, PMP, CISSP, CEH... |
| Ngày hết hạn chứng chỉ | date | | Hệ thống cảnh báo khi sắp hết hạn |
| Năm kinh nghiệm | number | ✓ | |
| Dự án đã tham gia | ref[] | | Liên kết với Nhóm 1 |
| CV đính kèm | file | | |

- **Upload:** AI trích xuất từ CV, bản scan chứng chỉ, quyết định bổ nhiệm
- **Nhập tay:** Form, có thể bổ sung CV/chứng chỉ scan sau

**Nhóm 3: Năng lực tài chính**

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|----------|---------|
| Năm BCTC | number | ✓ | VD: 2025 |
| Vốn chủ sở hữu (VNĐ) | number | ✓ | Từ bảng cân đối kế toán |
| Doanh thu năm (VNĐ) | number | | |
| Đã kiểm toán? | boolean | ✓ | Nhiều HSMT yêu cầu BCTC kiểm toán |
| Đơn vị kiểm toán | string | | VD: Deloitte, KPMG |
| BCTC đính kèm | file | | File scan BCTC đã kiểm toán |

- **Upload:** AI trích xuất số liệu từ BCTC PDF
- **Nhập tay:** Điền trực tiếp số liệu tài chính

**Nhóm 4: Chứng chỉ doanh nghiệp**

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|----------|---------|
| Tên chứng chỉ | string | ✓ | ISO 9001, ISO 27001, Cisco Gold Partner... |
| Tổ chức cấp | string | ✓ | TUV, BSI, hãng sản xuất... |
| Ngày cấp | date | | |
| Ngày hết hạn | date | | Hệ thống cảnh báo khi sắp hết hạn |
| File scan | file | | Bản scan chứng chỉ |

**Nhóm 5: Thiết bị & hạ tầng**

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|----------|---------|
| Loại thiết bị | string | ✓ | VD: Thiết bị đo kiểm mạng, xe chuyên dụng |
| Số lượng | number | ✓ | |
| Tình trạng | enum | | Đang hoạt động / Bảo trì / Hỏng |
| Tài liệu sở hữu | file | | Hóa đơn, giấy đăng ký |

**Nhóm 6: Đối tác & thầu phụ**

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|----------|---------|
| Tên đối tác | string | ✓ | |
| Loại quan hệ | enum | ✓ | Nhà cung cấp / Thầu phụ / Liên danh / Đối tác chiến lược |
| Năng lực chính | text | | Lĩnh vực, chứng chỉ, thế mạnh |
| Lịch sử hợp tác | text | | Số dự án, thời gian hợp tác |
| Thỏa thuận hợp tác | file | | MOU, thỏa thuận khung |

#### Verification status cho mỗi thông tin

| Trạng thái | Ý nghĩa | Hiển thị |
|---|---|---|
| AI extracted | AI đã trích xuất từ tài liệu, chưa xác nhận | Tag xanh dương |
| Pending verification | Chờ người có thẩm quyền xác nhận | Tag vàng |
| Verified | Đã xác nhận, có tài liệu chứng minh | Tag xanh lá |
| Conflicting | Có dữ liệu mâu thuẫn giữa các nguồn | Tag đỏ |
| Expired / Outdated | Hết hiệu lực hoặc quá cũ (chứng chỉ, BCTC) | Tag xám |

#### On-demand discovery flow

1. AI đọc HSMT → trích xuất danh sách yêu cầu (từ Module 1.3)
2. Ánh xạ mỗi yêu cầu → loại bằng chứng cần thiết trong 6 nhóm
3. Tìm kiếm trong capability repository hiện có (RAG + Knowledge Graph)
4. Đánh giá 3 tầng: Relevance → Validity → Compliance
5. Chỉ ra gap — yêu cầu chưa có bằng chứng → yêu cầu user bổ sung **đúng phần thiếu** (không yêu cầu upload toàn bộ hồ sơ)

### Module 2.2: Evidence matching engine

**Đây là module tạo khác biệt lớn nhất của Stage 2.**

**3 tầng đánh giá (KHÔNG gộp chung):**

| Tầng | Câu hỏi | Ví dụ |
|------|---------|-------|
| Semantic relevance | Bằng chứng có liên quan về nội dung không? | "Tích hợp API ngân hàng" liên quan đến "Core Banking" |
| Evidence validity | Bằng chứng có hợp lệ không? (thời hạn, phạm vi, giá trị) | HĐ 8 tỷ nhưng phần thiết bị mạng chỉ 4.5 tỷ (< 5 tỷ yêu cầu) |
| Requirement compliance | Thực sự đáp ứng điều kiện pháp lý chưa? | 3 dự án API ≠ 3 dự án Core Banking |

**Tại sao phải tách 3 tầng?**

Một hệ thống chỉ dùng semantic search sẽ cho kết quả sai ở case sau:
- HSMT yêu cầu: "3 hợp đồng Core Banking"
- Doanh nghiệp có: "3 dự án tích hợp API ngân hàng"
- Semantic relevance: CAO (cùng lĩnh vực ngân hàng)
- Evidence validity: CÓ THỂ hợp lệ (cần kiểm tra phạm vi)
- Requirement compliance: KHÔNG ĐẠT (API ≠ Core Banking)

Nếu gộp chung, hệ thống sẽ kết luận "phù hợp 85%" — sai và nguy hiểm.

**Công nghệ:**
- RAG (vector search): Tìm bằng chứng theo ngữ nghĩa
- Knowledge graph: Liên kết quan hệ HĐ → dự án → nhân sự → chứng chỉ
- LLM: Re-rank và đánh giá ngữ cảnh
- Rule engine: Kiểm tra điều kiện xác định (ngưỡng giá trị, thời hạn, số lượng)

**Output mỗi requirement:**
- Semantic relevance score
- Evidence validity: Valid / Insufficient / Expired / Missing
- Compliance status: Compliant / Likely compliant (needs verification) / Non-compliant / No evidence

### Module 2.3: Bid readiness assessment

#### 6 câu hỏi đánh giá — không gộp thành 1 điểm

| # | Câu hỏi | Nội dung kiểm tra | Công nghệ |
|---|---------|-------------------|-----------|
| 1 | Gói thầu có đúng hướng kinh doanh? | Đối tượng mua, phạm vi, địa bàn, quy mô phù hợp DN | Rule engine + config |
| 2 | Các điều kiện bắt buộc có được đáp ứng? | Số lượng, ngưỡng giá trị, thời hạn, tư cách — theo đúng cách tính HSMT | Rule engine |
| 3 | Tài liệu có chứng minh đúng yêu cầu? | Đúng DN, đúng phạm vi, đúng giá trị được tính, còn hiệu lực | RAG + LLM + Rule |
| 4 | Sản phẩm/giải pháp định chào có đáp ứng? | Đối chiếu thông số, chức năng, tiến độ, bảo hành | LLM + Rule |
| 5 | Có đủ người, thời gian và tiền? | Lịch nhân sự theo tuần, chuyên môn, vốn, bảo lãnh | Resource model |
| 6 | Đủ khả năng rồi, có đáng tham gia? | Lợi nhuận vs chi phí tham dự, rủi ro hợp đồng | Scoring + LLM |

**Lưu ý:** Câu 1–5 đánh giá sự thật khách quan (có/không đáp ứng). Câu 6 là quyết định kinh doanh (nên/không nên). Hai loại này không trộn lẫn.

#### 4 trạng thái cho mỗi điều kiện

| Trạng thái | Ý nghĩa | Hành động tiếp theo |
|---|---|---|
| **ĐẠT** | Có tài liệu được xác nhận đáp ứng yêu cầu | Lưu tài liệu nguồn và người xác nhận |
| **KHÔNG ĐẠT** | Có căn cứ xác nhận không đáp ứng | Ghi rõ phạm vi: 1 HĐ không đạt ≠ DN không có năng lực |
| **CHƯA ĐỦ CĂN CỨ** | Thiếu chứng từ, thiếu dữ liệu hoặc chưa xác minh | Giao người bổ sung, có hạn xử lý. Không tự động loại |
| **CÓ MÂU THUẪN** | Hai tài liệu ghi thông tin khác nhau | Chỉ rõ nội dung không thống nhất, chờ người phụ trách kiểm tra |

**Nguyên tắc:**
- Không gộp thành 1 điểm tổng (VD: 82/100)
- "Chưa đủ căn cứ" dẫn đến yêu cầu bổ sung, không tự động loại
- Một HĐ không đạt ngưỡng ≠ DN không có năng lực (cần kiểm tra HĐ khác)
- Điều kiện chưa đến hạn không bị coi là "không đạt"

#### 4 loại quyết định

| Quyết định | Mô tả | Điều kiện |
|---|---|---|
| **THAM GIA** | Phê duyệt nhân sự và ngân sách | Các điều kiện bắt buộc đã được xác nhận ĐẠT |
| **TIẾP TỤC CÓ ĐIỀU KIỆN** | Cho phép bổ sung chứng từ / xử lý yêu cầu còn thiếu | Có phương án bổ sung + người phụ trách + hạn xử lý |
| **TẠM GÁC** | Lưu để xem xét lại sau | Chờ bên mời thầu trả lời, chờ gia hạn, chờ bổ sung nhân sự |
| **KHÔNG THAM GIA** | Nêu rõ lý do | Phân biệt: không đáp ứng bắt buộc / thiếu nguồn lực / lợi nhuận không phù hợp |

**Output:** Bid readiness report — kết luận theo từng câu hỏi, kèm tài liệu chứng minh, phần thiếu, người phụ trách và quyết định đề xuất.

---

## STAGE 3: DECIDE (Core differentiator)

**Mục tiêu:** Chọn danh mục gói thầu tối ưu, xây dựng chiến lược cạnh tranh và kịch bản giá.

### Module 3.1: Portfolio selection (Layer A)

**Bài toán tối ưu:**

```
max Σ xᵢ · P(winᵢ) · (Rᵢ - Cᵢ)

subject to:
  Σ xᵢ · hᵢⱼ ≤ Hⱼ    ∀j (nhân sự j)
  xᵢ · eligibleᵢ = xᵢ   (chỉ chọn gói đủ điều kiện)
  xᵢ ∈ {0,1}

  + ràng buộc deadline
  + ràng buộc kỹ năng chuyên môn
  + ràng buộc năng lực triển khai (nếu có dữ liệu)
```

**Công nghệ:** OR-Tools (CBC/SCIP solver), heuristic cho >20 gói

**Về P(win) — xác suất thắng:**

| Tình huống | Cách xử lý |
|---|---|
| Có dữ liệu lịch sử đấu thầu | Predictive model (logistic regression / gradient boosting) |
| Có 1 phần dữ liệu | Scoring model có trọng số, chuyên gia calibrate |
| Không có dữ liệu | Đánh giá định tính (cao / trung bình / thấp), GHI RÕ là ước lượng |

**QUAN TRỌNG:** Không bao giờ tạo ra con số như "73%" khi không có cơ sở dữ liệu. Demo phải thể hiện điều này — hiển thị P(win) kèm theo cơ sở (scoring model / expert estimate / historical data) và mức độ tin cậy.

### Module 3.2: What-if simulator

**Cho phép người dùng thay đổi giả định và xem kết quả thay đổi:**
- Thay đổi tổng giờ công khả dụng
- Thay đổi giá dự thầu của 1 gói
- Thêm/bớt nhân sự thuê ngoài
- Thêm/loại 1 gói thầu khỏi danh mục
- Thay đổi biên lợi nhuận mục tiêu
- Mô phỏng liên danh với đối tác

**Solver tính toán lại → LLM giải thích vì sao kết quả thay đổi.**

### Module 3.3: Winning strategy (Layer B)

**Phân tích cạnh tranh cho từng gói thầu đã chọn:**
- Điểm mạnh: kinh nghiệm, nhân sự, giải pháp
- Điểm yếu: chứng chỉ thiếu, giá trị HĐ tương tự chưa đủ
- Winning factor recommendation: DN nên tập trung cải thiện gì để tăng cạnh tranh
- Competitor intelligence: chỉ từ dữ liệu công khai, KHÔNG để LLM suy đoán

### Module 3.4: Pricing intelligence (Layer C)

**3 tầng phân tích giá:**

| Tầng | Chức năng | Công nghệ |
|------|-----------|-----------|
| Cost estimation | Tính chi phí từ dữ liệu đầu vào (vật tư, nhân công, quản lý, dự phòng) | Cost model (tính toán) |
| Price scenarios | Mô phỏng 3 mức giá (cạnh tranh / cân bằng / bảo toàn LN) | Cost model + assumptions |
| Competitive benchmark | So sánh với giá trúng thầu các gói tương tự (NẾU CÓ dữ liệu) | Statistical analysis |

**Caveat bắt buộc trong UI:**
"Kịch bản giá dựa trên chi phí đã khai báo. AI không tự đề xuất giá tối ưu khi thiếu dữ liệu chi phí thực tế và dữ liệu giá đối thủ."

### Output Stage 3:
- Danh mục gói thầu được chọn + lý do
- Chiến lược cạnh tranh cho từng gói
- Kịch bản giá với trade-off
- **Human approval gate — 2 cấp phê duyệt tách biệt:**
  - **Duyệt chuẩn bị:** Cho phép bố trí nhân sự và ngân sách để chuẩn bị hồ sơ. Chưa phải cam kết nộp.
  - **Duyệt nộp (ở cuối Stage 4):** Phê duyệt cuối cùng trước khi nộp — giá dự thầu, cam kết pháp lý, phiên bản tài liệu cuối.

---

## STAGE 4: EXECUTE

**Mục tiêu:** Chuyển chiến lược đã duyệt thành hồ sơ dự thầu hoàn chỉnh, kiểm tra chéo giữa các tài liệu, và quản lý phiên bản cho đến khi nộp.

### Module 4.1: Dependency-aware planning

Phân tích HSMT → tạo danh sách tài liệu cần chuẩn bị, xác định phụ thuộc, đề xuất phân công.

**Danh sách tài liệu tự động:**
- Từ HSMT, hệ thống xác định bộ tài liệu cần chuẩn bị (giải pháp KT, bảng giá, HSNL, đơn dự thầu, biểu mẫu…)
- Xác định phụ thuộc giữa các tài liệu: giải pháp KT phải xong trước bảng giá, bảng giá xong trước đơn dự thầu
- Đề xuất người phụ trách theo chuyên môn và khả dụng
- Hạn nội bộ cho từng tài liệu (tính ngược từ deadline nộp)

**Công nghệ:** Rule engine + resource model

### Module 4.2: Document workspace — Vùng làm việc tài liệu

**Đây là nơi thực sự soạn/upload/quản lý tài liệu hồ sơ dự thầu.**

Mỗi tài liệu trong kế hoạch chuẩn bị có 1 vùng làm việc riêng, bao gồm:

| Thành phần | Mô tả |
|---|---|
| Upload file | Kéo thả hoặc chọn file — hỗ trợ .docx, .xlsx, .pdf |
| Danh sách phiên bản | Lịch sử upload: ai, khi nào, bản nào mới nhất, bản nào cũ |
| AI đề xuất bản nháp | Hệ thống tự soạn nháp từ dữ liệu đã xác minh (nếu đủ dữ liệu) |
| Trạng thái phụ thuộc | Hiện rõ tài liệu này cần dữ liệu đầu vào từ đâu, đã sẵn sàng chưa |
| QA tự động | Mỗi khi upload bản mới → hệ thống tự chạy kiểm tra chéo (Module 4.3) |

**Phân loại tài liệu theo cách tạo:**

| Loại | Cách tạo | Ví dụ |
|---|---|---|
| AI tự tạo | Trích xuất/tổng hợp tự động từ dữ liệu có sẵn | Phân tích HSMT (từ Stage 1), HSNL (từ Stage 2) |
| AI đề xuất nháp + người dùng sửa | AI soạn bản nháp, người dùng review/sửa/upload bản mới | Giải pháp kỹ thuật, bảng giá |
| AI điền biểu mẫu + người dùng ký | AI điền thông tin vào template HSMT | Đơn dự thầu, thư ủy quyền, cam kết nhân sự |
| Người dùng tự soạn | Hệ thống chỉ kiểm tra chéo | Tài liệu đặc thù, bài trình bày |

**Luồng làm việc 1 tài liệu:**

```
1. Hệ thống tạo tài liệu trong kế hoạch + xác định dữ liệu đầu vào
   ↓
2a. AI đề xuất bản nháp (nếu đủ dữ liệu đầu vào)
   HOẶC
2b. Người dùng upload bản nháp
   ↓
3. QA tự động kiểm tra chéo → hiển thị lỗi/cảnh báo
   ↓
4. Người dùng sửa + upload bản mới (lặp lại bước 3)
   ↓
5. Không còn lỗi nghiêm trọng → tài liệu sẵn sàng
```

**Nguồn dữ liệu đầu vào per tài liệu:**

| Tài liệu | Dữ liệu đầu vào | Nguồn |
|---|---|---|
| Phân tích HSMT | HSMT gốc | Stage 1 upload |
| Giải pháp kỹ thuật | HSMT + kết quả phân tích | Stage 1 |
| Hồ sơ năng lực | Dữ liệu 6 nhóm năng lực | Stage 2 (SAP, MISA, nhập tay…) |
| Bảng giá dự thầu | Giải pháp KT + chi phí doanh nghiệp | Stage 4 (giải pháp KT) + dữ liệu chi phí DN |
| Đơn dự thầu + biểu mẫu | Bảng giá + HSNL + thông tin DN | Stage 4 (bảng giá, HSNL) + Stage 2 |

**NGUYÊN TẮC:** AI chỉ soạn nội dung từ dữ liệu ĐÃ XÁC MINH. Không tự tạo chứng chỉ, kinh nghiệm, cam kết không có thật. Mỗi nội dung AI soạn kèm trích dẫn nguồn cụ thể (tài liệu nào, trang nào).

**Công nghệ:** LLM + RAG (evidence-based generation)

### Module 4.3: Cross-document quality assurance

**3 nguồn dữ liệu đối chiếu:**

| Nguồn | Vai trò |
|---|---|
| HSMT gói thầu | Yêu cầu gốc — tiêu chuẩn đánh giá, biểu mẫu, điều kiện |
| Hồ sơ năng lực (Stage 2) | Dữ liệu chứng minh — HĐ, nhân sự, tài chính, chứng chỉ (kể cả từ hệ thống nội bộ) |
| Tài liệu đang soạn (Stage 4) | Nội dung hồ sơ — giải pháp KT, bảng giá, đơn dự thầu, biểu mẫu |

**Thời điểm chạy QA:**
- Tự động mỗi khi upload bản mới trong Document workspace
- Thủ công khi người dùng bấm "Kiểm tra lại"
- Bắt buộc chạy trước khi duyệt nộp (Module 4.4)

**5 loại kiểm tra:**

| Loại | Mô tả | Ví dụ |
|------|-------|-------|
| Trích dẫn số liệu | Số liệu trong hồ sơ khớp với tài liệu gốc | HĐ ghi 15 tỷ nhưng scan ghi 12.3 tỷ |
| Thông tin thực thể | Tên công ty, nhân sự, dự án nhất quán giữa các tài liệu | "Bệnh viện X" vs "BV Đa khoa X" |
| Thời hạn hiệu lực | Chứng chỉ, BCTC, giấy phép còn hiệu lực tại thời điểm mở thầu | CCNP hết hạn 1 tháng sau deadline |
| Độ phủ yêu cầu | Mỗi yêu cầu HSMT có tài liệu đáp ứng | Thiếu tài liệu chứng minh ISO 27001 |
| Biểu mẫu đúng cấu trúc | Đúng template, đúng định dạng HSMT quy định | Đơn dự thầu đúng mẫu |

**Mỗi kết quả QA kèm truy vết nguồn:**
- Chỉ rõ nội dung nào, ở tài liệu nào, trang nào, mâu thuẫn với tài liệu nào
- VD: "Bảng kinh nghiệm tr.2 ↔ HĐ scan #2024-ABC tr.1"

**4 mức nghiêm trọng:**

| Mức | Ý nghĩa | Ví dụ |
|-----|---------|-------|
| **Nghiêm trọng** | Có thể khiến hồ sơ bị loại — phải sửa trước khi nộp | Thiếu điều kiện bắt buộc, sai số liệu chứng minh |
| **Cảnh báo** | Có rủi ro hoặc mâu thuẫn — nên sửa | Chứng chỉ sắp hết hạn, tên không nhất quán |
| **Đạt** | Đã kiểm tra, không phát hiện vấn đề | Tên DN nhất quán trong tất cả tài liệu |
| **Chờ kiểm tra** | Chưa kiểm tra được — không mặc định là Đạt | Nội dung mới soạn chưa đủ để đối chiếu |

**Công nghệ:** Rule engine (số liệu, format) + LLM (ngữ nghĩa, thực thể)

### Module 4.4: Submission readiness gate

Checklist cuối cùng trước khi nộp:
- Tất cả lỗi Nghiêm trọng đã giải quyết
- Tất cả mục Chờ kiểm tra đã kiểm tra xong
- Mọi tài liệu có phiên bản cuối
- Người có thẩm quyền đã xác nhận nội dung
- **Human approval bắt buộc** (Duyệt nộp): cam kết pháp lý, giá dự thầu, phiên bản tài liệu cuối
- Nút "Xuất báo cáo sẵn sàng" — tạo báo cáo tổng hợp trạng thái hồ sơ

### Output Stage 4:
- Hồ sơ dự thầu hoàn chỉnh (tất cả file trong Document workspace)
- Báo cáo QA với 4 mức nghiêm trọng
- Báo cáo sẵn sàng nộp (checklist + trạng thái)

---

## CONTINUOUS LEARNING

### Feedback loop 2 cấp:

**Cấp 1: Per-decision feedback (ngay lập tức)**
- AI đánh giá 1 yêu cầu là "đáp ứng"
- Chuyên gia xác nhận hoặc bác bỏ
- Hệ thống cập nhật rule và model
- → Cải thiện chất lượng đọc hiểu, matching, đánh giá

**Cấp 2: Outcome feedback (sau đấu thầu)**
- Kết quả: trúng / trượt / bị loại / rút hồ sơ
- Nguyên nhân (nếu biết): giá, kỹ thuật, năng lực, tài liệu
- So sánh giá dự thầu với giá trúng thầu (khi công khai)
- So sánh giờ công dự kiến vs thực tế
- → Cải thiện scoring model, pricing benchmark, resource estimate

---

## AI METHODOLOGY

### Nguyên tắc: Đúng công nghệ cho đúng bài toán

| Module | Công nghệ | Lý do |
|--------|-----------|-------|
| Tender understanding | LLM (V Swift / V Pro) + OCR | HSMT phi cấu trúc, cần hiểu ngữ cảnh tiếng Việt |
| Requirement decomposition | LLM (V Flash) + Rule engine | V Flash cho phân rã nhanh, rule phân loại |
| Evidence matching | RAG + Knowledge graph + LLM (V Swift) | Semantic search + quan hệ entity + re-rank |
| Eligibility check | Rule engine | Điều kiện xác định, không cần AI |
| Portfolio optimization | OR-Tools solver | Constraint satisfaction, không phải LLM |
| What-if + giải thích | Solver + LLM (V Flash) | Thuật toán tính, LLM giải thích |
| Pricing | Cost model | Từ dữ liệu chi phí, không AI sinh giá |
| Document copilot | LLM (V Swift) + RAG | Soạn thảo từ dữ liệu xác minh |
| Cross-document QA | Rule + LLM (V Flash) | Rule kiểm tra format/số liệu, LLM kiểm tra ngữ nghĩa |

### Phân bổ mô hình AI — VNPT API Track 2

Cuộc thi yêu cầu gọi mô hình qua cổng VNPT, chỉ dùng 3 mô hình: V Flash, V Swift, V Pro.

| Mô hình | Context window | Phân công | Lý do |
|---------|---------------|-----------|-------|
| V Flash | 128K tokens | Phân rã yêu cầu, giải thích kết quả, QA format | Nhanh, rẻ, context lớn — phù hợp batch processing |
| V Swift | 64K tokens | Đọc HSMT, evidence matching, soạn thảo | Cân bằng chất lượng/tốc độ cho nghiệp vụ chính |
| V Pro | 64K tokens | Điều khoản phức tạp, mâu thuẫn, case khó | Chất lượng cao nhất cho quyết định quan trọng |

**Lưu ý triển khai:**
- Chia HSMT thành sections (đã có document map ở Module 1.2), mỗi section nằm trong context window
- Khi kết quả bị cắt hoặc lỗi → ghi "chưa xử lý xong", KHÔNG mặc định đã đạt
- Khóa API lưu phía server, không đặt trong client
- Giới hạn 10 phút/task theo yêu cầu cuộc thi

### RAG pipeline chi tiết:
1. HSMT requirement → embedding query (tìm kiếm theo nội dung trong tài liệu nội bộ)
2. Vector search trong capability repository
3. Knowledge graph traverse: HĐ → dự án → nhân sự → chứng chỉ
4. LLM (V Swift) re-rank: đánh giá semantic match + confidence score
5. 3-layer evaluation: relevance → validity → compliance
6. Output: evidence + source citation + confidence + compliance status

### Optimization formulation:
- Solver: OR-Tools (CBC/SCIP)
- Variables: xᵢ ∈ {0,1} (tham gia gói i hay không)
- Objective: max Σ xᵢ · Pᵢ · (Rᵢ - Cᵢ)
- Constraints: resource, eligibility, deadline, skill-match
- Scale: exact solution cho ≤20 gói, heuristic cho >20 gói

### Đo lường hiệu quả:

| Stage | Metric | Cách đo |
|-------|--------|---------|
| 1 - Understand | Requirement extraction precision/recall | So với chuyên gia gán nhãn HSMT mẫu |
| 2 - Verify | Evidence match precision; gap detection recall | Test set có label (3 tầng: relevance/validity/compliance) |
| 3 - Decide | EV danh mục vs phương án thủ công; thời gian ra quyết định | A/B trên dữ liệu lịch sử (nếu có) |
| 4 - Execute | Tỷ lệ phát hiện lỗi cross-doc; thời gian chuẩn bị | Test cases mâu thuẫn đã biết trước |

---

## MVP SCOPE CHO HACKATHON

### Làm tốt (phải có):
1. **Stage 1:** Đọc 1 bộ HSMT, trích xuất yêu cầu có cấu trúc (6 nhóm), có source citation
2. **Stage 2:** Evidence matching 3 tầng trên dữ liệu năng lực mẫu, 4-axis readiness
3. **Stage 3:** Portfolio optimization với 5 gói thầu, what-if simulator interactive

### Làm đơn giản (chứng minh khả năng):
4. **Stage 4:** Checklist + dependency graph + 1 ví dụ document copilot + QA check

### Để lại roadmap:
- ERP/HRM integration
- Predictive win probability model
- Competitor intelligence chuyên sâu
- Delivery capacity planning
- Full learning loop

### Demo lý tưởng:
Cho hệ thống 5 gói thầu, hồ sơ năng lực 1 doanh nghiệp, dữ liệu nguồn lực nhóm.
1. AI phân tích yêu cầu của 5 gói (Stage 1)
2. Tìm bằng chứng, chỉ ra 3 tầng: relevant nhưng không valid, valid nhưng không compliant (Stage 2)
3. Người dùng thay đổi 1 giả định → hệ thống tính lại và giải thích tại sao chiến lược thay đổi (Stage 3)
4. Hệ thống tạo kế hoạch chuẩn bị hồ sơ cho danh mục đã duyệt (Stage 4)

---

## 10 CÂU HỎI BAN GIÁM KHẢO VÀ CÁCH TRẢ LỜI

| # | Câu hỏi | Cách trả lời |
|---|---------|--------------|
| 1 | Tại sao cần BidFusion khi đã có ChatGPT? | ChatGPT đọc 1 file, BidFusion tối ưu trên nhiều gói thầu đồng thời với evidence-backed matching |
| 2 | Không có dữ liệu lịch sử thì dự đoán P(win) thế nào? | Giai đoạn đầu: scoring model + expert calibration. Predictive model chỉ khi đủ dữ liệu. Demo ghi rõ cơ sở |
| 3 | Làm sao biết trích xuất đúng 100%? | Không khẳng định 100%. Mọi thông tin có confidence level + human verification. Đo bằng precision/recall trên test set |
| 4 | Tìm thấy bằng chứng liên quan có nghĩa là đáp ứng? | KHÔNG. Phân biệt 3 tầng: relevance, validity, compliance. Demo minh họa case sai |
| 5 | Giá đề xuất có đáng tin cậy? | Không đề xuất giá tối ưu. Chỉ mô phỏng kịch bản từ dữ liệu chi phí. Ghi rõ caveat |
| 6 | Dữ liệu nội bộ không đầy đủ thì sao? | On-demand discovery: chỉ tìm đúng phần thiếu theo từng gói. Progressive building qua từng lần |
| 7 | Ai chịu trách nhiệm nếu AI sai? | Human approval gate tại mọi quyết định quan trọng. AI đề xuất, con người quyết định |
| 8 | Đo lường ROI thế nào? | Metric trung gian: thời gian tiết kiệm, lỗi phát hiện, độ chính xác matching. Không khẳng định "tăng 30% trúng thầu" |
| 9 | Triển khai được cho nhiều ngành? | Bắt đầu với CNTT cho cơ quan nhà nước (HSMT chuẩn hóa, dữ liệu công khai). Mở rộng sau |
| 10 | Tại sao cần Knowledge Graph? | Quan hệ HĐ-dự án-nhân sự-chứng chỉ cần traverse, không chỉ search. MVP có thể bắt đầu bằng relational DB + vector DB |
