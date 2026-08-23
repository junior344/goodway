from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from domain.entities.verse_explanation import VerseExplanation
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
    verse = verse_factory(id=42, chapter_id=5, number=16, global_order=100)
    next_verse = verse_factory(id=43, chapter_id=5, number=17, global_order=101)

    mock_user_repo = MagicMock()
    mock_user_repo.get_current_verse_id.return_value = 42
    mock_verse_repo = MagicMock()
    mock_verse_repo.get_verse_by_id.return_value = verse
    mock_verse_repo.get_verse_by_global_order.return_value = next_verse
    mock_book_repo = MagicMock()
    mock_book_repo.get_reference.return_value = {
        "book_id": 9,
        "book_name_fr": "Jean",
        "book_name_en": "John",
        "chapter_number": 3,
    }
    mock_book_repo.get_verse_range.return_value = (50, 150)

    monkeypatch.setattr("adapters.routers.verse_router.SupabaseUserRepository", lambda: mock_user_repo)
    monkeypatch.setattr("adapters.routers.verse_router.SupabaseVerseRepository", lambda: mock_verse_repo)
    monkeypatch.setattr("adapters.routers.verse_router.SupabaseBookRepository", lambda: mock_book_repo)

    response = client.get("/verse/today", headers=auth_headers())

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == 42
    assert body["book_name_fr"] == "Jean"
    assert body["chapter_number"] == 3
    assert body["book_verse_position"] == 51
    assert body["book_total_verses"] == 101
    assert body["next_chapter_id"] == 5
    mock_user_repo.get_current_verse_id.assert_called_once_with("user-1")
    mock_book_repo.get_reference.assert_called_once_with(5)
    mock_book_repo.get_verse_range.assert_called_once_with(9)
    mock_verse_repo.get_verse_by_global_order.assert_called_once_with(101)


def test_get_today_verse_next_chapter_id_differs_at_chapter_boundary(monkeypatch, verse_factory):
    verse = verse_factory(id=42, chapter_id=5, number=21, global_order=100)
    next_verse = verse_factory(id=43, chapter_id=6, number=1, global_order=101)

    mock_user_repo = MagicMock()
    mock_user_repo.get_current_verse_id.return_value = 42
    mock_verse_repo = MagicMock()
    mock_verse_repo.get_verse_by_id.return_value = verse
    mock_verse_repo.get_verse_by_global_order.return_value = next_verse
    mock_book_repo = MagicMock()
    mock_book_repo.get_reference.return_value = {
        "book_id": 9,
        "book_name_fr": "Jean",
        "book_name_en": "John",
        "chapter_number": 3,
    }
    mock_book_repo.get_verse_range.return_value = (50, 150)

    monkeypatch.setattr("adapters.routers.verse_router.SupabaseUserRepository", lambda: mock_user_repo)
    monkeypatch.setattr("adapters.routers.verse_router.SupabaseVerseRepository", lambda: mock_verse_repo)
    monkeypatch.setattr("adapters.routers.verse_router.SupabaseBookRepository", lambda: mock_book_repo)

    response = client.get("/verse/today", headers=auth_headers())

    assert response.status_code == 200
    assert response.json()["next_chapter_id"] == 6


def test_get_today_verse_without_onboarding_is_not_found(monkeypatch):
    # Aucune ligne user_progress tant que l'onboarding n'est pas termine —
    # doit renvoyer une 404 propre, jamais un 500 (voir get_current_verse_id).
    mock_user_repo = MagicMock()
    mock_user_repo.get_current_verse_id.side_effect = ValueError("Progression introuvable")
    monkeypatch.setattr("adapters.routers.verse_router.SupabaseUserRepository", lambda: mock_user_repo)

    response = client.get("/verse/today", headers=auth_headers())

    assert response.status_code == 404


def test_get_chapter_without_token_is_rejected():
    response = client.get("/verse/chapter/5")
    assert response.status_code == 422


def test_get_chapter_returns_ordered_verses(monkeypatch, verse_factory):
    v1 = verse_factory(id=2, chapter_id=5, number=1)
    v2 = verse_factory(id=1, chapter_id=5, number=2)

    mock_verse_repo = MagicMock()
    mock_verse_repo.get_verses_by_chapter.return_value = [v1, v2]
    mock_book_repo = MagicMock()
    mock_book_repo.get_reference.return_value = {
        "book_name_fr": "Jean",
        "book_name_en": "John",
        "chapter_number": 3,
    }

    monkeypatch.setattr("adapters.routers.verse_router.SupabaseVerseRepository", lambda: mock_verse_repo)
    monkeypatch.setattr("adapters.routers.verse_router.SupabaseBookRepository", lambda: mock_book_repo)

    response = client.get("/verse/chapter/5", headers=auth_headers())

    assert response.status_code == 200
    body = response.json()
    assert [v["id"] for v in body["verses"]] == [2, 1]
    assert body["book_name_fr"] == "Jean"
    assert body["chapter_number"] == 3
    mock_verse_repo.get_verses_by_chapter.assert_called_once_with(5)
    mock_book_repo.get_reference.assert_called_once_with(5)


def test_mark_verse_read_without_token_is_rejected():
    response = client.post("/verse/read")
    assert response.status_code == 422


def test_mark_verse_read_advances_progress_and_streak(monkeypatch, user_factory, verse_factory):
    user = user_factory(id="user-1", current_streak=0, longest_streak=0, last_read_at=None)
    v1 = verse_factory(id=1, chapter_id=1, number=1, global_order=1)
    v2 = verse_factory(id=2, chapter_id=1, number=2, global_order=2)
    v3 = verse_factory(id=3, chapter_id=1, number=3, global_order=3)

    mock_user_repo = MagicMock()
    mock_user_repo.get_current_verse_id.return_value = 1
    mock_user_repo.get_by_id.return_value = user

    mock_verse_repo = MagicMock()
    mock_verse_repo.get_verse_by_id.return_value = v1
    mock_verse_repo.get_verse_by_global_order.side_effect = lambda global_order: {2: v2, 3: v3}[global_order]

    mock_book_repo = MagicMock()
    mock_book_repo.get_reference.return_value = {
        "book_id": 9,
        "book_name_fr": "Jean",
        "book_name_en": "John",
        "chapter_number": 1,
    }
    mock_book_repo.get_verse_range.return_value = (1, 10)

    monkeypatch.setattr("adapters.routers.verse_router.SupabaseUserRepository", lambda: mock_user_repo)
    monkeypatch.setattr("adapters.routers.verse_router.SupabaseVerseRepository", lambda: mock_verse_repo)
    monkeypatch.setattr("adapters.routers.verse_router.SupabaseBookRepository", lambda: mock_book_repo)

    response = client.post("/verse/read", headers=auth_headers())

    assert response.status_code == 200
    body = response.json()
    assert body["next_global_order"] == 2
    assert body["streak"] == {"current": 1, "longest": 1}
    assert body["verse"]["id"] == 2
    assert body["verse"]["book_name_fr"] == "Jean"
    assert body["verse"]["next_chapter_id"] == 1
    mock_user_repo.update_progress.assert_called_once_with("user-1", 2)
    mock_user_repo.update_streak.assert_called_once_with("user-1", 1, 1)


def test_mark_verse_read_without_onboarding_is_not_found(monkeypatch):
    mock_user_repo = MagicMock()
    mock_user_repo.get_current_verse_id.side_effect = ValueError("Progression introuvable")
    monkeypatch.setattr("adapters.routers.verse_router.SupabaseUserRepository", lambda: mock_user_repo)

    response = client.post("/verse/read", headers=auth_headers())

    assert response.status_code == 404


def test_get_verse_explanation_blocked_plan_is_forbidden(monkeypatch, user_factory):
    user = user_factory(id="user-1", plan="free", trial_started_at=None, plan_expires_at=None)
    mock_user_repo = MagicMock()
    mock_user_repo.get_by_id.return_value = user
    monkeypatch.setattr("adapters.routers.verse_router.SupabaseUserRepository", lambda: mock_user_repo)

    response = client.get("/verse/16/explanation", headers=auth_headers())

    assert response.status_code == 403


def test_get_verse_explanation_active_plan_returns_cached_explanation(monkeypatch, user_factory):
    user = user_factory(id="user-1", plan="trial", trial_started_at=datetime.now(timezone.utc) - timedelta(days=1))
    mock_user_repo = MagicMock()
    mock_user_repo.get_by_id.return_value = user

    cached = VerseExplanation(
        id=1, verse_id=16, language="fr", content="Explication en cache.", generated_at=datetime.now(timezone.utc)
    )
    mock_explanation_repo = MagicMock()
    mock_explanation_repo.find_by_verse_and_language.return_value = cached
    mock_explainer = MagicMock()

    monkeypatch.setattr("adapters.routers.verse_router.SupabaseUserRepository", lambda: mock_user_repo)
    monkeypatch.setattr("adapters.routers.verse_router.SupabaseVerseExplanationRepository", lambda: mock_explanation_repo)
    monkeypatch.setattr("adapters.routers.verse_router.AnthropicVerseExplainer", lambda: mock_explainer)

    response = client.get("/verse/16/explanation?language=fr", headers=auth_headers())

    assert response.status_code == 200
    assert response.json()["content"] == "Explication en cache."
    mock_explanation_repo.find_by_verse_and_language.assert_called_once_with(16, "fr")
    mock_explainer.generate.assert_not_called()
