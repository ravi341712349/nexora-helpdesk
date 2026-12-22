"""Integration test fixtures using an isolated test database.

If PostgreSQL at TEST_DATABASE_URL is reachable, tests run directly against it.
Otherwise, tests automatically fall back to an isolated temporary SQLite database
so the entire suite runs deterministically in offline/local environments without
touching development data.
"""

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import TicketCategory, User, UserRole


def _build_test_engine():
    pg_url = os.getenv("TEST_DATABASE_URL", settings.test_database_url)
    if pg_url.startswith("postgresql"):
        try:
            pg_engine = create_engine(pg_url, pool_pre_ping=True, connect_args={"connect_timeout": 2})
            with pg_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return pg_engine, "postgresql"
        except Exception:
            pass

    sqlite_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    return sqlite_engine, "sqlite"


test_engine, TEST_DB_DIALECT = _build_test_engine()
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(autouse=True)
def setup_test_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[Session, None, None]:
    # Isolate uploaded files per test
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(settings, "upload_dir", str(upload_dir))

    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def db_session(setup_test_db: Session) -> Session:
    return setup_test_db


@pytest.fixture()
def client(setup_test_db: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield setup_test_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def make_user(
    db: Session,
    *,
    email: str,
    full_name: str,
    role: UserRole = UserRole.CUSTOMER,
    password: str = "StrongPass1!",
    department: str | None = None,
    is_active: bool = True,
) -> User:
    user = User(
        email=email.lower(),
        full_name=full_name,
        role=role,
        password_hash=hash_password(password),
        department=department,
        is_active=is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(subject=user.id, role=user.role.value)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def seeded_actors(db_session: Session) -> dict[str, object]:
    admin = make_user(
        db_session,
        email="admin@test.io",
        full_name="Admin User",
        role=UserRole.ADMIN,
        department="Operations",
    )
    agent_one = make_user(
        db_session,
        email="agent1@test.io",
        full_name="Agent One",
        role=UserRole.AGENT,
        department="Tier 1",
    )
    agent_two = make_user(
        db_session,
        email="agent2@test.io",
        full_name="Agent Two",
        role=UserRole.AGENT,
        department="Tier 2",
    )
    customer_one = make_user(
        db_session,
        email="cust1@test.io",
        full_name="Customer One",
        role=UserRole.CUSTOMER,
        department="Acme",
    )
    customer_two = make_user(
        db_session,
        email="cust2@test.io",
        full_name="Customer Two",
        role=UserRole.CUSTOMER,
        department="Northstar",
    )
    cat_tech = TicketCategory(
        name="Technical Support",
        slug="technical-support",
        description="API and software issues",
        default_sla_hours=8,
        is_active=True,
    )
    cat_billing = TicketCategory(
        name="Billing",
        slug="billing",
        description="Invoices and charges",
        default_sla_hours=24,
        is_active=True,
    )
    db_session.add_all([cat_tech, cat_billing])
    db_session.commit()
    db_session.refresh(cat_tech)
    db_session.refresh(cat_billing)

    return {
        "admin": admin,
        "agent_one": agent_one,
        "agent_two": agent_two,
        "customer_one": customer_one,
        "customer_two": customer_two,
        "cat_tech": cat_tech,
        "cat_billing": cat_billing,
    }
