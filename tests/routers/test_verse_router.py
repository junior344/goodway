from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from main import app
from tests.routers._auth_helper import auth_headers

client = TestClient(app)


def test_get_today_verse_without_token_is_rejected():
    response = client.get("/verse/today")
    assert response.status_code == 422


def test_get_today_verse_with_invalid_token_is_unauthorized():
    response = client.get("/verse/today", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401


def test_get_today_verse_returns_current_verse(monkeypatch, verse_factory):
    verse = verse_factory(id=42, number=16, global_order=100)

    mock_user_repo = MagicMock()
    mock_user_repo.get_current_verse_id.return_value = 42
    mock_verse_repo = MagicMock()
    mock_verse_repo.get_verse_by_id.return_value = verse

    monkeypatch.setattr("adapters.routers.verse_router.SupabaseUserRepository", lambda: mock_user_repo)
    monkeypatch.setattr("adapters.routers.verse_router.SupabaseVerseRepository", lambda: mock_verse_repo)

    response = client.get("/verse/today", headers=auth_headers())

    assert response.status_code == 200
    assert response.json()["id"] == 42
    mock_user_repo.get_current_verse_id.assert_called_once_with("user-1")


def test_get_chapter_without_token_is_rejected():
    response = client.get("/verse/chapter/5")
    assert response.status_code == 422


def test_get_chapter_returns_ordered_verses(monkeypatch, verse_factory):
    v1 = verse_factory(id=2, chapter_id=5, number=1)
    v2 = verse_factory(id=1, chapter_id=5, number=2)

    mock_verse_repo = MagicMock()
    mock_verse_repo.get_verses_by_chapter.return_value = [v1, v2]

    monkeypatch.setattr("adapters.routers.verse_router.SupabaseVerseRepository", lambda: mock_verse_repo)

    response = client.get("/verse/chapter/5", headers=auth_headers())

    assert response.status_code == 200
    assert [v["id"] for v in response.json()] == [2, 1]
    mock_verse_repo.get_verses_by_chapter.assert_called_once_with(5)
