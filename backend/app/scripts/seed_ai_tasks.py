"""Seed default AI tasks for the demo company."""
import asyncio

from sqlalchemy import select

from app.core.database import async_session_factory
from app.models.ai_task import AITask
from app.models.company import Company

DEFAULT_TASKS = [
    {
        "name": "Quét và lọc cơ hội mới",
        "model_name": "V Flash",
        "reasoning_mode": "Không suy luận",
        "instructions": "Đọc thông báo mời thầu từ nguồn đã kết nối. Với mỗi gói thầu, xác định đối tượng mua sắm (không phải ngành của bên mua). So khớp với bộ lọc cơ hội của doanh nghiệp. Xếp mức phù hợp (Cao / Trung bình / Thấp) và nêu lý do ngắn gọn. Nếu không chắc chắn, xếp Trung bình để người dùng quyết định.",
        "requires_approval": False,
        "is_active": True,
    },
    {
        "name": "Đọc hồ sơ mời thầu",
        "model_name": "V Swift",
        "reasoning_mode": "Có suy luận",
        "instructions": "Đọc toàn bộ văn bản HSMT đã được OCR/extract. Trích xuất từng yêu cầu kèm trang nguồn (bbox nếu có). Phân loại yêu cầu theo 6 nhóm: Tư cách, Năng lực, Tài chính, Kỹ thuật, Biểu mẫu, Hợp đồng. Xác định loại: Bắt buộc (đạt/không đạt) hoặc Chấm điểm (tối đa X điểm). Nếu thông tin mơ hồ hoặc mâu thuẫn giữa các phần, đánh dấu cần làm rõ. Không tự suy đoán thông tin không có trong văn bản.",
        "requires_approval": True,
        "is_active": True,
    },
    {
        "name": "Đối chiếu năng lực",
        "model_name": "V Swift",
        "reasoning_mode": "Có suy luận",
        "instructions": "So từng yêu cầu HSMT với hồ sơ năng lực doanh nghiệp theo ba lớp:\n1. Liên quan: bằng chứng có cùng lĩnh vực không?\n2. Hợp lệ: bằng chứng có đúng phạm vi, giá trị, thời hạn không?\n3. Đáp ứng: bằng chứng có thực sự thỏa mãn điều kiện pháp lý không?\n\nKhông gộp 3 lớp thành 1 điểm. Mỗi yêu cầu kết luận: Đạt / Không đạt / Chưa đủ căn cứ / Có mâu thuẫn. Trích dẫn nguồn cụ thể (tên HĐ, tên nhân sự, số chứng chỉ).",
        "requires_approval": True,
        "is_active": True,
    },
    {
        "name": "Phân tích chiến lược cạnh tranh",
        "model_name": "V Pro",
        "reasoning_mode": "Suy luận mức trung bình",
        "instructions": "Dựa trên kết quả đối chiếu năng lực, phân tích:\n- Điểm mạnh: năng lực nào vượt yêu cầu?\n- Điểm yếu: năng lực nào thiếu hoặc yếu?\n- Việc cần làm: bổ sung gì để cải thiện?\n\nKhông suy đoán về đối thủ cạnh tranh. Chỉ dùng dữ liệu đã có. Nếu thiếu thông tin, nêu rõ cần bổ sung gì.",
        "requires_approval": True,
        "is_active": True,
    },
    {
        "name": "Giải thích phương án lựa chọn gói",
        "model_name": "V Flash",
        "reasoning_mode": "Không suy luận",
        "instructions": "Giải thích kết quả tính toán tối ưu danh mục gói thầu bằng lời dễ hiểu. Nêu rõ:\n- Tại sao chọn các gói này?\n- Tại sao không chọn các gói khác?\n- Ràng buộc nào đang giới hạn (giờ công, nhân sự, tài chính)?\n\nKhông tự thay đổi con số. Chỉ diễn giải kết quả solver.",
        "requires_approval": False,
        "is_active": True,
    },
]


async def seed() -> None:
    async with async_session_factory() as session:
        # Find company
        result = await session.execute(select(Company).limit(1))
        company = result.scalar_one_or_none()
        if not company:
            print("No company found, skip seeding AI tasks")
            return

        # Check if already seeded
        result = await session.execute(
            select(AITask).where(AITask.company_id == company.id).limit(1)
        )
        if result.scalar_one_or_none():
            print("AI tasks already seeded")
            return

        for task_data in DEFAULT_TASKS:
            task = AITask(company_id=company.id, **task_data)
            session.add(task)
            print(f"  Created: {task_data['name']} ({task_data['model_name']})")

        await session.commit()
        print(f"\nSeeded {len(DEFAULT_TASKS)} AI tasks for {company.name}")


if __name__ == "__main__":
    asyncio.run(seed())
