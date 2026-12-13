import pytest
import jwt
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import User
from app.config import JWT_ALGORITHM, JWT_SECRET


@pytest.fixture
def client(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        with testing_session() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client, testing_session
    app.dependency_overrides.clear()
    engine.dispose()


def test_register_returns_user_without_exposing_password(client) -> None:
    test_client, testing_session = client
    response = test_client.post(
        "/api/auth/register",
        json={"email": "new.user@example.com", "password": "CorrectHorseBatteryStaple!42"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new.user@example.com"
    assert body["role"] == "USER"
    assert "id" in body
    assert "password" not in body

    with testing_session() as session:
        user = session.query(User).filter_by(email="new.user@example.com").one()
        assert user.hashed_password != "CorrectHorseBatteryStaple!42"


def test_register_rejects_duplicate_email(client) -> None:
    test_client, _ = client
    payload = {"email": "duplicate@example.com", "password": "SafePassword!123"}

    first_response = test_client.post("/api/auth/register", json=payload)
    duplicate_response = test_client.post("/api/auth/register", json=payload)

    assert first_response.status_code == 201
    assert duplicate_response.status_code == 409


def test_login_returns_token_for_valid_credentials(client) -> None:
    test_client, _ = client
    payload = {"email": "login@example.com", "password": "SafePassword!123"}
    registration = test_client.post("/api/auth/register", json=payload)

    response = test_client.post("/api/auth/login", json=payload)

    assert registration.status_code == 201
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_rejects_invalid_password(client) -> None:
    test_client, _ = client
    test_client.post(
        "/api/auth/register",
        json={"email": "login@example.com", "password": "SafePassword!123"},
    )

    response = test_client.post(
        "/api/auth/login",
        json={"email": "login@example.com", "password": "incorrect"},
    )

    assert response.status_code == 401


def test_current_user_requires_valid_token_and_reports_role(client) -> None:
    test_client, _ = client
    assert test_client.get("/api/auth/me").status_code == 401
    registered = test_client.post(
        "/api/auth/register",
        json={"email": "Me.User@example.com", "password": "SafePassword!123"},
    )
    login = test_client.post(
        "/api/auth/login",
        json={"email": "me.user@example.com", "password": "SafePassword!123"},
    )
    assert registered.status_code == 201
    response = test_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "USER"


def test_registration_rejects_short_password(client) -> None:
    test_client, _ = client
    response = test_client.post(
        "/api/auth/register",
        json={"email": "short@example.com", "password": "123"},
    )
    assert response.status_code == 422


def test_invalid_and_expired_tokens_are_rejected(client) -> None:
    test_client, _ = client
    assert test_client.get("/api/auth/me", headers={"Authorization": "Bearer malformed"}).status_code == 401
    expired = jwt.encode({"sub": "missing", "exp": 1}, JWT_SECRET, algorithm=JWT_ALGORITHM)
    assert test_client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
