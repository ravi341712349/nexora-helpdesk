from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from app.core.config import settings
from app.models import UserRole
from tests.conftest import auth_headers, make_user


def test_register_customer_and_prevent_role_escalation(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Jane Doe",
            "email": "Jane.Doe@Company.com",
            "password": "Password123",
            "role": "ADMIN",  # attempted escalation — must be ignored
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "jane.doe@company.com"
    assert data["user"]["role"] == "CUSTOMER"
    assert "password_hash" not in data["user"]


def test_register_duplicate_email_conflict(client: TestClient) -> None:
    payload = {
        "full_name": "Dup User",
        "email": "dup@company.com",
        "password": "Password123",
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    dup = client.post("/api/v1/auth/register", json=payload)
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "CONFLICT"


def test_login_valid_and_invalid_credentials(client: TestClient, db_session) -> None:
    make_user(
        db_session,
        email="login@test.io",
        full_name="Login User",
        password="CorrectPassword9",
    )

    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "login@test.io", "password": "CorrectPassword9"},
    )
    assert ok.status_code == 200
    token = ok.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "login@test.io"

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "login@test.io", "password": "WrongPassword1"},
    )
    assert bad.status_code == 401


def test_inactive_user_cannot_login_or_use_token(client: TestClient, db_session) -> None:
    inactive = make_user(
        db_session,
        email="inactive@test.io",
        full_name="Inactive User",
        password="Password123",
        is_active=False,
    )
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@test.io", "password": "Password123"},
    )
    assert res.status_code == 403

    me = client.get("/api/v1/auth/me", headers=auth_headers(inactive))
    assert me.status_code == 403


def test_jwt_verification_rejects_missing_invalid_expired_tokens(client: TestClient, db_session) -> None:
    user = make_user(db_session, email="jwt@test.io", full_name="JWT User")

    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401

    now = datetime.now(timezone.utc)
    expired = jwt.encode(
        {
            "sub": str(user.id),
            "role": UserRole.CUSTOMER.value,
            "iat": int((now - timedelta(hours=2)).timestamp()),
            "exp": int((now - timedelta(hours=1)).timestamp()),
            "type": "access",
        },
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


def test_rbac_blocks_non_admin_from_admin_routes(client: TestClient, seeded_actors) -> None:
    cust = seeded_actors["customer_one"]
    agent = seeded_actors["agent_one"]
    admin = seeded_actors["admin"]

    for endpoint in ["/api/v1/admin/dashboard", "/api/v1/admin/users", "/api/v1/admin/analytics"]:
        assert client.get(endpoint, headers=auth_headers(cust)).status_code == 403
        assert client.get(endpoint, headers=auth_headers(agent)).status_code == 403
        assert client.get(endpoint, headers=auth_headers(admin)).status_code == 200
