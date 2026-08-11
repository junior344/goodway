from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from main import app
from tests.routers._auth_helper import auth_headers

client = TestClient(app)


def test_get_me_requires_auth():
    response = client.get("/user/me")
    assert response.status_code == 422


def test_get_me_returns_profile_and_plan_status(monkeypatch, user_factory):
    user = user_factory(
        plan="trial",
        trial_started_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = user
    monkeypatch.setattr("adapters.routers.user_router.SupabaseUserRepository", lambda: mock_repo)

    response = client.get("/user/me", headers=auth_headers())

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == user.id
    assert body["plan_status"] == "active"


def test_update_language_uses_authenticated_user(monkeypatch, user_factory):
    user = user_factory(language="en")
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = user
    monkeypatch.setattr("adapters.routers.user_router.SupabaseUserRepository", lambda: mock_repo)

    response = client.patch("/user/language", json={"language": "en"}, headers=auth_headers())

    assert response.status_code == 200
    mock_repo.update_language.assert_called_once_with("user-1", "en")


def test_update_language_rejects_unknown_language():
    response = client.patch("/user/language", json={"language": "de"}, headers=auth_headers())
    assert response.status_code == 422


def test_get_streak_uses_authenticated_user(monkeypatch, user_factory):
    user = user_factory(current_streak=3, longest_streak=5, last_read_at=None)
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = user
    mock_repo.get_progress_started_at.return_value = None
    monkeypatch.setattr("adapters.routers.user_router.SupabaseUserRepository", lambda: mock_repo)

    response = client.get("/user/streak", headers=auth_headers())

    assert response.status_code == 200
    assert response.json() == {"current": 3, "longest": 5, "last_read_at": None, "started_at": None}


def test_start_onboarding_creates_progress_and_sets_level(monkeypatch, verse_factory):
    verse = verse_factory(id=100)
    mock_user_repo = MagicMock()
    mock_book_repo = MagicMock()
    mock_book_repo.get_first_verse.return_value = verse
    monkeypatch.setattr("adapters.routers.user_router.SupabaseUserRepository", lambda: mock_user_repo)
    monkeypatch.setattr("adapters.routers.user_router.SupabaseBookRepository", lambda: mock_book_repo)

    response = client.post(
        "/user/onboarding",
        json={"level": "regular", "book_id": 1},
        headers=auth_headers(),
    )

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    mock_book_repo.get_first_verse.assert_called_once_with(1)
    mock_user_repo.create_progress.assert_called_once_with("user-1", 100)
    mock_user_repo.update_level.assert_called_once_with("user-1", "regular")


def test_start_onboarding_rejects_unknown_level():
    response = client.post(
        "/user/onboarding",
        json={"level": "beginner", "book_id": 1},
        headers=auth_headers(),
    )
    assert response.status_code == 422


def test_delete_me_uses_authenticated_user(monkeypatch):
    mock_repo = MagicMock()
    monkeypatch.setattr("adapters.routers.user_router.SupabaseUserRepository", lambda: mock_repo)

    response = client.delete("/user/me", headers=auth_headers())

    assert response.status_code == 200
    mock_repo.soft_delete.assert_called_once_with("user-1")
