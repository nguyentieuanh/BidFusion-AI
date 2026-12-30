import pytest
from httpx import AsyncClient

from app.models.user import User
from tests.conftest import get_auth_header


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_register(client: AsyncClient):
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "new@test.com",
            "username": "newuser",
            "password": "Password1",
            "full_name": "New User",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "new@test.com"
    assert data["status"] == "waiting"


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient, active_user: User):
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": active_user.email,
            "username": "other",
            "password": "Password1",
            "full_name": "Other",
        },
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_login_active_user(client: AsyncClient, active_user: User):
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "testuser@bidfusion.ai", "password": "user123"},
    )
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_login_waiting_user(client: AsyncClient, waiting_user: User):
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "waiting@bidfusion.ai", "password": "user123"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient, active_user: User):
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "testuser@bidfusion.ai", "password": "wrong"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_me(client: AsyncClient, active_user: User):
    headers = get_auth_header(active_user)
    resp = await client.get("/api/v1/auth/me", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == active_user.email


@pytest.mark.asyncio
async def test_get_me_no_token(client: AsyncClient):
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_approve_user(client: AsyncClient, admin_user: User, waiting_user: User):
    headers = get_auth_header(admin_user)
    resp = await client.post(
        f"/api/v1/users/{waiting_user.id}/approve", headers=headers
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "active"


@pytest.mark.asyncio
async def test_approve_non_admin(client: AsyncClient, active_user: User, waiting_user: User):
    headers = get_auth_header(active_user)
    resp = await client.post(
        f"/api/v1/users/{waiting_user.id}/approve", headers=headers
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_list_users_admin(client: AsyncClient, admin_user: User):
    headers = get_auth_header(admin_user)
    resp = await client.get("/api/v1/users", headers=headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
