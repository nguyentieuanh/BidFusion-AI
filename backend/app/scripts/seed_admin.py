import asyncio

from app.core.database import async_session_factory
from app.core.security import hash_password
from app.dal.user_dal import UserDAL
from app.models.user import UserRole, UserStatus


async def seed_admin() -> None:
    async with async_session_factory() as session:
        dal = UserDAL(session)
        existing = await dal.get_by_email("admin@bidfusion.ai")
        if existing:
            print("Admin user already exists")
            return

        await dal.create(
            email="admin@bidfusion.ai",
            username="admin",
            hashed_password=hash_password("admin123"),
            full_name="System Admin",
            role=UserRole.ADMIN,
            status=UserStatus.ACTIVE,
        )
        await session.commit()
        print("Admin user created: admin@bidfusion.ai / admin123")


if __name__ == "__main__":
    asyncio.run(seed_admin())
