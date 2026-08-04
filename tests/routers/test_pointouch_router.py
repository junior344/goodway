from datetime import datetime, timezone
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from domain.entities.journal_entry import JournalEntry
from domain.entities.pinned_verse import PinnedVerse
from main import app
from tests.routers._auth_helper import auth_headers

client = TestClient(app)


def test_pin_requires_auth():
    response = client.post("/pointouch/pins", json={"verse_id": 1})
    assert response.status_code == 422


def test_pin_verse_uses_authenticated_user(monkeypatch):
    pinned = PinnedVerse(id=1, user_id="user-1", verse_id=42, pinned_at=datetime.now(timezone.utc))
    mock_repo = MagicMock()
    mock_repo.pin.return_value = pinned
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabasePinnedVerseRepository", lambda: mock_repo)

    response = client.post("/pointouch/pins", json={"verse_id": 42}, headers=auth_headers())

    assert response.status_code == 200
    mock_repo.pin.assert_called_once_with("user-1", 42)


def test_unpin_verse_uses_authenticated_user(monkeypatch):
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
    mock_repo.list_by_user.assert_called_once_with("user-1")


def test_add_journal_entry_uses_authenticated_user(monkeypatch):
    entry = JournalEntry(id=1, user_id="user-1", verse_id=7, content="note", created_at=datetime.now(timezone.utc))
    mock_repo = MagicMock()
    mock_repo.add_entry.return_value = entry
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabaseJournalEntryRepository", lambda: mock_repo)

    response = client.post(
        "/pointouch/journal", json={"verse_id": 7, "content": "note"}, headers=auth_headers()
    )

    assert response.status_code == 200
    mock_repo.add_entry.assert_called_once_with("user-1", 7, "note")


def test_list_journal_entries_uses_authenticated_user(monkeypatch):
    mock_repo = MagicMock()
    mock_repo.list_by_user.return_value = []
    monkeypatch.setattr("adapters.routers.pointouch_router.SupabaseJournalEntryRepository", lambda: mock_repo)

    response = client.get("/pointouch/journal", headers=auth_headers())

    assert response.status_code == 200
    mock_repo.list_by_user.assert_called_once_with("user-1")
