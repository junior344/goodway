from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from main import app
from tests.routers._auth_helper import auth_headers

client = TestClient(app)


def test_verify_bootstraps_new_user(monkeypatch, user_factory):
    mock_repo = MagicMock()
    mock_repo.find_by_id.return_value = None
    created = user_factory(id="user-1", email="new@example.com", plan="trial")
    mock_repo.create.return_value = created
    mock_repo.has_progress.return_value = False
    monkeypatch.setattr("adapters.routers.auth_router.SupabaseUserRepository", lambda: mock_repo)

    headers = auth_headers(email="new@example.com", user_metadata={"full_name": "Jean"})
    response = client.post("/auth/verify", headers=headers)

    assert response.status_code == 200
    assert response.json()["email"] == "new@example.com"
    assert response.json()["has_onboarded"] is False
    mock_repo.create.assert_called_once()


def test_verify_returns_existing_user_without_creating(monkeypatch, user_factory):
    existing = user_factory(id="user-1", email="existing@example.com", plan="premium")
    mock_repo = MagicMock()
    mock_repo.find_by_id.return_value = existing
    mock_repo.has_progress.return_value = True
    monkeypatch.setattr("adapters.routers.auth_router.SupabaseUserRepository", lambda: mock_repo)

    response = client.post("/auth/verify", headers=auth_headers())

    assert response.status_code == 200
    assert response.json()["email"] == "existing@example.com"
    assert response.json()["has_onboarded"] is True
    mock_repo.create.assert_not_called()


def test_verify_without_token_is_rejected():
    response = client.post("/auth/verify")
    assert response.status_code == 422
