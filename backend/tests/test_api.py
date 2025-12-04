"""
API endpoint tests.
"""

import pytest


class TestHealthEndpoints:
    """Tests for health check endpoints."""

    def test_root(self, client):
        """Test root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data

    def test_health_live(self, client):
        """Test liveness probe."""
        response = client.get("/health/live")
        assert response.status_code == 200
        assert response.json()["status"] == "alive"


class TestAuthEndpoints:
    """Tests for authentication endpoints."""

    def test_login(self, client):
        """Test login endpoint."""
        response = client.post(
            "/auth/login",
            json={"email": "newuser@example.com", "name": "New User"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_get_me_unauthorized(self, client):
        """Test /me endpoint without auth."""
        response = client.get("/auth/me")
        assert response.status_code == 401

    def test_get_me_authorized(self, client, auth_headers):
        """Test /me endpoint with auth."""
        response = client.get("/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@example.com"


class TestConversationEndpoints:
    """Tests for conversation endpoints."""

    def test_list_conversations_unauthorized(self, client):
        """Test listing conversations without auth."""
        response = client.get("/conversations")
        assert response.status_code == 401

    def test_list_conversations_empty(self, client, auth_headers):
        """Test listing conversations when empty."""
        response = client.get("/conversations", headers=auth_headers)
        assert response.status_code == 200
        assert response.json() == []


class TestAdminEndpoints:
    """Tests for admin endpoints."""

    def test_list_videos_unauthorized(self, client):
        """Test listing videos without auth."""
        response = client.get("/admin/videos")
        assert response.status_code == 401

    def test_list_videos_empty(self, client, auth_headers):
        """Test listing videos when empty."""
        response = client.get("/admin/videos", headers=auth_headers)
        assert response.status_code == 200
        assert response.json() == []
