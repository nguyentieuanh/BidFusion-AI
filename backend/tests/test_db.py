import pytest
from sqlalchemy import text


@pytest.mark.asyncio
async def test_db_connection(db_session):
    result = await db_session.execute(text("SELECT 1"))
    assert result.scalar() == 1


@pytest.mark.asyncio
async def test_tables_exist(db_session):
    result = await db_session.execute(
        text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")
    )
    tables = [row[0] for row in result.fetchall()]
    assert "users" in tables
    assert "companies" in tables
    assert "tenders" in tables
    assert "contracts" in tables
