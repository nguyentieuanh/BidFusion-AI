import pytest
from app.dal.user_dal import UserDAL
from app.models.user import UserStatus


@pytest.mark.asyncio
async def test_user_dal_create(db_session):
    dal = UserDAL(db_session)
    user = await dal.create(
        email="daltest@test.com",
        username="daltest",
        hashed_password="hashed",
        full_name="DAL Test",
    )
    assert user.email == "daltest@test.com"
    assert user.status == UserStatus.WAITING


@pytest.mark.asyncio
async def test_user_dal_get_by_email(db_session):
    dal = UserDAL(db_session)
    await dal.create(
        email="find@test.com",
        username="findme",
        hashed_password="hashed",
        full_name="Find Me",
    )
    found = await dal.get_by_email("find@test.com")
    assert found is not None
    assert found.username == "findme"


@pytest.mark.asyncio
async def test_user_dal_get_by_email_not_found(db_session):
    dal = UserDAL(db_session)
    found = await dal.get_by_email("nonexistent@test.com")
    assert found is None


@pytest.mark.asyncio
async def test_user_dal_update(db_session):
    dal = UserDAL(db_session)
    user = await dal.create(
        email="update@test.com",
        username="updateme",
        hashed_password="hashed",
        full_name="Update Me",
    )
    updated = await dal.update(user.id, status=UserStatus.ACTIVE)
    assert updated.status == UserStatus.ACTIVE


@pytest.mark.asyncio
async def test_user_dal_get_by_status(db_session):
    dal = UserDAL(db_session)
    await dal.create(
        email="waiting1@test.com",
        username="waiting1",
        hashed_password="hashed",
        full_name="Waiting 1",
    )
    waiting = await dal.get_by_status(UserStatus.WAITING)
    assert len(waiting) >= 1
