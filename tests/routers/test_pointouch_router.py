from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from domain.entities.journal_entry import JournalEntry
from domain.entities.pinned_verse import PinnedVerse
from main import app
from tests.routers._auth_helper import auth_headers

client = TestClient(app)


def _mock_verse_and_book_repos(monkeypatch, verse, reference):
    mock_verse_repo = MagicMock()
    mock_verse_repo.get_verses_by_ids.return_value = [verse]
    mock_book_repo = MagicMock()
    mock_book_repo.get_reference.return_value = reference
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabaseVerseRepository", lambda: mock_verse_repo)
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabaseBookRepository", lambda: mock_book_repo)
    return mock_verse_repo, mock_book_repo


def _mock_active_plan_user(monkeypatch, user_factory):
    user = user_factory(id="user-1", plan="trial", trial_started_at=datetime.now(timezone.utc) - timedelta(days=1))
    mock_user_repo = MagicMock()
    mock_user_repo.get_by_id.return_value = user
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabaseUserRepository", lambda: mock_user_repo)
    return mock_user_repo


def test_pin_requires_auth():
    response = client.post("/pointouch/pins", json={"verse_id": 1})
    assert response.status_code == 422


def test_writing_with_blocked_plan_is_forbidden(monkeypatch, user_factory):
    # Ecrire (epingler/ajouter une note) reste reserve au plan actif — mais lire
    # (GET /pins, GET /journal) doit rester ouvert, voir test_list_pins_works_with_blocked_plan.
    user = user_factory(id="user-1", plan="free", trial_started_at=None, plan_expires_at=None)
    mock_user_repo = MagicMock()
    mock_user_repo.get_by_id.return_value = user
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabaseUserRepository", lambda: mock_user_repo)

    response = client.post("/pointouch/pins", json={"verse_id": 42}, headers=auth_headers())

    assert response.status_code == 403


def test_list_pins_works_with_blocked_plan(monkeypatch):
    # La consultation de Pointouch reste accessible meme plan bloque : l'app
    # affiche le contenu existant derriere un filtre non-interactif plutot
    # qu'un ecran de blocage plein — donc pas de gate CheckPlan ici.
    mock_repo = MagicMock()
    mock_repo.list_by_user.return_value = []
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabasePinnedVerseRepository", lambda: mock_repo)

    response = client.get("/pointouch/pins", headers=auth_headers())

    assert response.status_code == 200


def test_pin_verse_uses_authenticated_user(monkeypatch, verse_factory, user_factory):
    _mock_active_plan_user(monkeypatch, user_factory)
    pinned = PinnedVerse(id=1, user_id="user-1", verse_id=42, pinned_at=datetime.now(timezone.utc))
    verse = verse_factory(id=42, chapter_id=5, number=16)
    mock_repo = MagicMock()
    mock_repo.pin.return_value = pinned
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabasePinnedVerseRepository", lambda: mock_repo)
    _mock_verse_and_book_repos(
        monkeypatch, verse, {"book_name_fr": "Jean", "book_name_en": "John", "chapter_number": 3}
    )

    response = client.post("/pointouch/pins", json={"verse_id": 42}, headers=auth_headers())

    assert response.status_code == 200
    body = response.json()
    assert body["verse_id"] == 42
    assert body["book_name_fr"] == "Jean"
    assert body["verse_number"] == 16
    mock_repo.pin.assert_called_once_with("user-1", 42)


def test_unpin_verse_uses_authenticated_user(monkeypatch, user_factory):
    _mock_active_plan_user(monkeypatch, user_factory)
    mock_repo = MagicMock()
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabasePinnedVerseRepository", lambda: mock_repo)

    response = client.delete("/pointouch/pins/42", headers=auth_headers())

    assert response.status_code == 200
    mock_repo.unpin.assert_called_once_with("user-1", 42)


def test_list_pins_uses_authenticated_user(monkeypatch):
    mock_repo = MagicMock()
    mock_repo.list_by_user.return_value = []
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabasePinnedVerseRepository", lambda: mock_repo)

    response = client.get("/pointouch/pins", headers=auth_headers())

    assert response.status_code == 200
    assert response.json() == []
    mock_repo.list_by_user.assert_called_once_with("user-1")


def test_list_pins_attaches_verse_details(monkeypatch, verse_factory):
    pinned = PinnedVerse(id=1, user_id="user-1", verse_id=42, pinned_at=datetime.now(timezone.utc))
    verse = verse_factory(id=42, chapter_id=5, number=16)
    mock_repo = MagicMock()
    mock_repo.list_by_user.return_value = [pinned]
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabasePinnedVerseRepository", lambda: mock_repo)
    _mock_verse_and_book_repos(
        monkeypatch, verse, {"book_name_fr": "Jean", "book_name_en": "John", "chapter_number": 3}
    )

    response = client.get("/pointouch/pins", headers=auth_headers())

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["book_name_fr"] == "Jean"
    assert body[0]["chapter_number"] == 3
    assert body[0]["verse_number"] == 16


def test_add_journal_entry_uses_authenticated_user(monkeypatch, verse_factory, user_factory):
    _mock_active_plan_user(monkeypatch, user_factory)
    entry = JournalEntry(id=1, user_id="user-1", verse_id=7, content="note", created_at=datetime.now(timezone.utc))
    verse = verse_factory(id=7, chapter_id=1, number=1)
    mock_repo = MagicMock()
    mock_repo.add_entry.return_value = entry
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabaseJournalEntryRepository", lambda: mock_repo)
    _mock_verse_and_book_repos(
        monkeypatch, verse, {"book_name_fr": "Genèse", "book_name_en": "Genesis", "chapter_number": 1}
    )

    response = client.post(
        "/pointouch/journal", json={"verse_id": 7, "content": "note"}, headers=auth_headers()
    )

    assert response.status_code == 200
    body = response.json()
    assert body["content"] == "note"
    assert body["book_name_fr"] == "Genèse"
    mock_repo.add_entry.assert_called_once_with("user-1", 7, "note")


def test_list_journal_entries_uses_authenticated_user(monkeypatch):
    mock_repo = MagicMock()
    mock_repo.list_by_user.return_value = []
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabaseJournalEntryRepository", lambda: mock_repo)

    response = client.get("/pointouch/journal", headers=auth_headers())

    assert response.status_code == 200
    assert response.json() == []
    mock_repo.list_by_user.assert_called_once_with("user-1")


def test_delete_journal_entry_uses_authenticated_user(monkeypatch, user_factory):
    _mock_active_plan_user(monkeypatch, user_factory)
    mock_repo = MagicMock()
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabaseJournalEntryRepository", lambda: mock_repo)

    response = client.delete("/pointouch/journal/9", headers=auth_headers())

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    mock_repo.delete_entry.assert_called_once_with("user-1", 9)
