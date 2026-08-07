# =============================================================================
# tests.test_auth_complaints — Comprehensive tests for Developer 1 Ownership
# =============================================================================
# Verifies:
#   - User registration (duplicate protection, role validations)
#   - User login and JWT access token issuance
#   - Authentication and route security
#   - Complaint creation, fetching, and updating
#   - Role-Based Access Control (Citizens vs. Officers vs. Admins)
#   - In-app Notification auto-generation on status changes
#   - Immutable Timeline Audit Logging
#   - File storage paths mapping inside DB
# =============================================================================

from __future__ import annotations

import asyncio
from typing import AsyncGenerator
import pytest
import pytest_asyncio
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from main import create_app
from models.base import Base
from models.user import User, UserRole
from schemas.common import APIResponse
from utils.dependencies import get_db

# ---------------------------------------------------------------------------
# Database Configuration for Tests (In-Memory SQLite)
# ---------------------------------------------------------------------------
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a clean in-memory database and yield a session for each test."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestSessionLocal() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Configure TestClient with dependency override for database session."""
    app = create_app()

    # Override get_db dependency to use the test session
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# AUTHENTICATION & USERS TESTS
# ---------------------------------------------------------------------------
class TestAuthentication:
    """Tests registration, login, token authentication, and RBAC middleware."""

    @pytest.mark.asyncio
    async def test_register_citizen_success(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "name": "Citizen User",
                "email": "citizen@sathark.org",
                "password": "securepassword123",
                "role": "citizen",
                "phone": "+919999999999",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["name"] == "Citizen User"
        assert data["data"]["email"] == "citizen@sathark.org"
        assert data["data"]["role"] == "citizen"
        assert "password_hash" not in data["data"]

    @pytest.mark.asyncio
    async def test_register_duplicate_email_fails(self, client: AsyncClient):
        # Register first time
        await client.post(
            "/api/v1/auth/register",
            json={
                "name": "Citizen User",
                "email": "citizen@sathark.org",
                "password": "securepassword123",
                "role": "citizen",
            },
        )
        # Register second time
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "name": "Another Name",
                "email": "citizen@sathark.org",
                "password": "securepassword123",
                "role": "citizen",
            },
        )
        assert response.status_code == 409
        assert response.json()["success"] is False

    @pytest.mark.asyncio
    async def test_register_invalid_role_fails(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "name": "Bad Role User",
                "email": "badrole@sathark.org",
                "password": "securepassword123",
                "role": "super-admin",
            },
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_login_success(self, client: AsyncClient):
        # Register first
        await client.post(
            "/api/v1/auth/register",
            json={
                "name": "Officer User",
                "email": "officer@sathark.org",
                "password": "officerpassword",
                "role": "officer",
            },
        )
        # Login
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "officer@sathark.org",
                "password": "officerpassword",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "access_token" in data["data"]
        assert data["data"]["token_type"] == "bearer"
        assert data["data"]["user"]["role"] == "officer"

    @pytest.mark.asyncio
    async def test_login_wrong_password_fails(self, client: AsyncClient):
        await client.post(
            "/api/v1/auth/register",
            json={
                "name": "Citizen User",
                "email": "citizen@sathark.org",
                "password": "securepassword123",
                "role": "citizen",
            },
        )
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "citizen@sathark.org",
                "password": "wrongpassword",
            },
        )
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# COMPLAINTS, NOTIFICATIONS, & TIMELINE INTEGRATED TESTS
# ---------------------------------------------------------------------------
class TestComplaintManagement:
    """Tests full lifecycle of complaints, RBAC ownership, and side effects."""

    async def _get_auth_headers(self, client: AsyncClient, email: str, name: str, role: str) -> dict[str, str]:
        """Helper to register, login, and return authorization headers."""
        await client.post(
            "/api/v1/auth/register",
            json={
                "name": name,
                "email": email,
                "password": "password123",
                "role": role,
            },
        )
        login_res = await client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "password123"},
        )
        token = login_res.json()["data"]["access_token"]
        return {"Authorization": f"Bearer {token}"}

    @pytest.mark.asyncio
    async def test_complaint_lifecycle_and_rbac(self, client: AsyncClient):
        # 1. Create auth headers for Citizen, Officer, and Admin
        citizen_headers = await self._get_auth_headers(client, "citizen@life.org", "Citizen Joy", "citizen")
        officer_headers = await self._get_auth_headers(client, "officer@life.org", "Officer Roy", "officer")
        admin_headers = await self._get_auth_headers(client, "admin@life.org", "Admin Chief", "admin")

        # 2. Citizen creates a complaint
        complaint_payload = {
            "title": "Open drain on MG road",
            "text": "An open drain near lane 3 is causing hazard.",
            "category": "sanitation",
            "modality": "text",
            "latitude": 12.9716,
            "longitude": 77.5946,
            "address": "MG Road, Bengaluru",
        }
        create_res = await client.post(
            "/api/v1/complaints/",
            json=complaint_payload,
            headers=citizen_headers,
        )
        assert create_res.status_code == 201
        complaint = create_res.json()["data"]
        complaint_id = complaint["id"]
        assert complaint["status"] == "submitted"
        assert complaint["title"] == "Open drain on MG road"

        # 3. Citizen can view their own complaint
        get_res = await client.get(f"/api/v1/complaints/{complaint_id}", headers=citizen_headers)
        assert get_res.status_code == 200
        assert get_res.json()["data"]["title"] == "Open drain on MG road"

        # 4. Another Citizen CANNOT view this complaint (Ownership Isolation)
        other_citizen_headers = await self._get_auth_headers(client, "other@life.org", "Other Citizen", "citizen")
        bad_get = await client.get(f"/api/v1/complaints/{complaint_id}", headers=other_citizen_headers)
        assert bad_get.status_code == 403

        # 5. Officer CAN view this complaint
        officer_get = await client.get(f"/api/v1/complaints/{complaint_id}", headers=officer_headers)
        assert officer_get.status_code == 200

        # 6. Citizen updates complaint details while still in "submitted" status
        update_res = await client.put(
            f"/api/v1/complaints/{complaint_id}",
            json={"title": "Severe open drain on MG road", "category": "roads"},
            headers=citizen_headers,
        )
        assert update_res.status_code == 200
        assert update_res.json()["data"]["title"] == "Severe open drain on MG road"
        assert update_res.json()["data"]["category"] == "roads"

        # 7. Citizen CANNOT transition the complaint status directly
        bad_status_update = await client.put(
            f"/api/v1/complaints/{complaint_id}",
            json={"status": "in_progress"},
            headers=citizen_headers,
        )
        assert bad_status_update.status_code == 403

        # 8. Officer transitions status to "assigned"
        assign_res = await client.put(
            f"/api/v1/complaints/{complaint_id}",
            json={"status": "assigned"},
            headers=officer_headers,
        )
        assert assign_res.status_code == 200
        assert assign_res.json()["data"]["status"] == "assigned"

        # 9. Citizen CANNOT edit complaint once status is no longer "submitted"
        bad_edit = await client.put(
            f"/api/v1/complaints/{complaint_id}",
            json={"title": "Attempt edit after assignment"},
            headers=citizen_headers,
        )
        assert bad_edit.status_code == 403

        # 10. Officer transitions status to "resolved"
        resolve_res = await client.put(
            f"/api/v1/complaints/{complaint_id}",
            json={"status": "resolved"},
            headers=officer_headers,
        )
        assert resolve_res.status_code == 200

        # 11. Verify Timeline Events logged (auto-actions check)
        timeline_res = await client.get(f"/api/v1/timeline/{complaint_id}", headers=citizen_headers)
        assert timeline_res.status_code == 200
        timeline_data = timeline_res.json()["data"]
        events = [e["event"] for e in timeline_data["events"]]
        # Verify the sequence of key lifecycle timeline events
        assert any("submitted" in ev.lower() or "created" in ev.lower() for ev in events)
        assert any("status changed from 'submitted' to 'assigned'" in ev.lower() for ev in events)
        assert any("status changed from 'assigned' to 'resolved'" in ev.lower() for ev in events)

        # 12. Verify Citizen Notifications generated (auto-actions check)
        notif_res = await client.get("/api/v1/notifications/", headers=citizen_headers)
        assert notif_res.status_code == 200
        notifications = notif_res.json()["data"]["items"]
        titles = [n["title"] for n in notifications]
        assert "Complaint Received" in titles
        assert "Complaint Updated" in titles
        assert "Complaint Resolved" in titles
        # Unread notifications count verification
        assert notif_res.json()["data"]["unread_count"] > 0
