"""Câu lệnh đánh giá điều kiện dự thầu, dùng chung cho phân tích lần đầu và đối chiếu lại."""
from typing import Final

ELIGIBILITY_INSTRUCTION: Final = (
    "Đánh giá ĐIỀU KIỆN DỰ THẦU: đối chiếu hồ sơ năng lực của nhà thầu với yêu cầu của hồ sơ mời thầu.\n"
    "Chưa có hồ sơ dự thầu, nên KHÔNG nhận định về việc trúng hay trượt thầu và "
    "KHÔNG dùng cụm \"khả năng trúng thầu\" ở bất kỳ trường nào.\n"
    "Viết \"reasoning\" bằng tiếng Việt, thành một đoạn, theo đúng thứ tự:\n"
    "1. Phần đã đáp ứng, kèm số tiêu chí đạt (x/y).\n"
    "2. Phần không đạt, rồi phần chưa đủ căn cứ; nêu rõ còn thiếu giấy tờ, chứng từ gì.\n"
    "3. Kết luận: \"Đủ điều kiện dự thầu\" chỉ khi mọi tiêu chí bắt buộc đều Đạt, ngược lại là "
    "\"Chưa đủ điều kiện dự thầu\" kèm việc cần bổ sung trước thời điểm đóng thầu.\n"
    "\"strengths\" và \"weaknesses\" cũng theo các quy tắc trên.\n"
    "\"win_probability\" là mức độ đáp ứng điều kiện dự thầu (0.0-1.0).\n"
    "Chỉ dùng số liệu được cung cấp, văn phong trung tính, không dùng từ như \"fatal\".\n"
    "Trả JSON thuần:\n"
    "{\"win_probability\":0.0-1.0,\"confidence_level\":\"high|medium|low\","
    "\"strengths\":[\"...\"],\"weaknesses\":[\"...\"],\"reasoning\":\"...\"}\n\n"
)
