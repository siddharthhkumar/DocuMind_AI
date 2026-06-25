"""Tests for Authentication & Authorization API."""

from datetime import datetime, timezone
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.db.models import User
from app.db.session import get_db
from app.main import app

client = TestClient(app)

# Create a mock session to be yielded by the get_db override
mock_session = AsyncMock(spec=AsyncSession)


async def override_get_db():
    """FastAPI dependency override to yield mock database session."""
    yield mock_session


@pytest.fixture(autouse=True)
def setup_mocks(monkeypatch):
    """Set required environment variables and register dependency overrides."""
    monkeypatch.setenv("GEMINI_API_KEY", "test_key_12345")
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/documind")
    monkeypatch.setenv("JWT_SECRET_KEY", "test_secret_key_12345_longer_secret_for_security_requirements_of_python_jose")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")

    # Clear any previous mock calls
    mock_session.reset_mock()

    # Register FastAPI dependency override
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


def test_signup_success():
    """Test successful user registration."""
    user_id = uuid.uuid4()
    mock_user = User(
        id=user_id,
        email="test@example.com",
        hashed_password="hashed_password_mock",
        full_name="Test User",
        is_active=True,
        is_superuser=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    with (
        patch("app.api.v1.auth.auth_service.get_user_by_email", new_callable=AsyncMock) as mock_get_email,
        patch("app.api.v1.auth.auth_service.create_user", new_callable=AsyncMock) as mock_create,
    ):
        mock_get_email.return_value = None
        mock_create.return_value = mock_user

        response = client.post(
            "/api/v1/auth/signup",
            json={"email": "test@example.com", "password": "password123", "full_name": "Test User"},
        )

    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_signup_email_taken():
    """Test signup fails when email is already registered."""
    mock_user = User(
        id=uuid.uuid4(),
        email="test@example.com",
        hashed_password="hashed_password_mock",
        full_name="Test User",
    )

    with patch("app.api.v1.auth.auth_service.get_user_by_email", new_callable=AsyncMock) as mock_get_email:
        mock_get_email.return_value = mock_user

        response = client.post(
            "/api/v1/auth/signup",
            json={"email": "test@example.com", "password": "password123", "full_name": "Test User"},
        )

    assert response.status_code == 400
    assert response.json()["detail"] == "A user with this email address already exists."


def test_login_success():
    """Test successful login with form data."""
    mock_user = User(
        id=uuid.uuid4(),
        email="test@example.com",
        hashed_password="hashed_password_mock",
        full_name="Test User",
    )

    with patch("app.api.v1.auth.auth_service.authenticate_user", new_callable=AsyncMock) as mock_auth:
        mock_auth.return_value = mock_user

        response = client.post(
            "/api/v1/auth/login",
            data={"username": "test@example.com", "password": "password123"},
        )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_failure():
    """Test login failure with invalid credentials."""
    with patch("app.api.v1.auth.auth_service.authenticate_user", new_callable=AsyncMock) as mock_auth:
        mock_auth.return_value = None

        response = client.post(
            "/api/v1/auth/login",
            data={"username": "test@example.com", "password": "wrongpassword"},
        )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_read_current_user_success():
    """Test retrieving profile with a valid token."""
    user_id = uuid.uuid4()
    mock_user = User(
        id=user_id,
        email="test@example.com",
        hashed_password="hashed_password_mock",
        full_name="Test User",
        is_active=True,
        is_superuser=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    # Use key configured in test env mock
    token = create_access_token(
        data={"sub": str(user_id)},
    )

    # Setup the database execution mock specifically for this test
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_user
    mock_session.execute.return_value = mock_result

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
 
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["full_name"] == "Test User"
 
 
def test_read_current_user_invalid_token():
    """Test retrieving profile with an invalid/expired token."""
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid_token_value"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"


def test_refresh_token_success():
    """Test refreshing tokens using a valid refresh token."""
    from app.core.security import create_refresh_token
    user_id = uuid.uuid4()
    mock_user = User(
        id=user_id,
        email="test@example.com",
        hashed_password="hashed_password_mock",
        full_name="Test User",
        is_active=True,
    )

    token = create_refresh_token(data={"sub": str(user_id)})

    # Mock database session return value
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_user
    mock_session.execute.return_value = mock_result

    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": token},
    )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_refresh_token_invalid():
    """Test refreshing tokens with an invalid refresh token returns 401."""
    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "invalid_refresh_token_string"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired refresh token"
