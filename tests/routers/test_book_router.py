from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from main import app
from tests.routers._auth_helper import auth_headers

client = TestClient(app)


def test_list_books_without_token_is_rejected():
    response = client.get("/books")
    assert response.status_code == 422


def test_list_books_returns_books(monkeypatch, book_factory):
    genesis = book_factory(id=1, order_index=1)

    mock_book_repo = MagicMock()
    mock_book_repo.list_books.return_value = [genesis]

    monkeypatch.setattr("adapters.routers.book_router.SupabaseBookRepository", lambda: mock_book_repo)

    response = client.get("/books", headers=auth_headers())

    assert response.status_code == 200
    assert response.json() == [{"id": 1, "name_fr": "Genèse", "name_en": "Genesis", "testament": "old", "order_index": 1}]


def test_get_first_verse_preview_without_token_is_rejected():
    response = client.get("/books/1/first-verse")
    assert response.status_code == 422


def test_get_first_verse_preview_returns_preview(monkeypatch, verse_factory):
    verse = verse_factory(id=100, chapter_id=10, number=1)

    mock_book_repo = MagicMock()
    mock_book_repo.get_first_verse.return_value = verse
    mock_book_repo.get_reference.return_value = {
        "book_name_fr": "Genèse",
        "book_name_en": "Genesis",
        "chapter_number": 1,
    }

    monkeypatch.setattr("adapters.routers.book_router.SupabaseBookRepository", lambda: mock_book_repo)

    response = client.get("/books/1/first-verse", headers=auth_headers())

    assert response.status_code == 200
    assert response.json()["book_name_fr"] == "Genèse"
    assert response.json()["verse_number"] == 1
    mock_book_repo.get_first_verse.assert_called_once_with(1)
