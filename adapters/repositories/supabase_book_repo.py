from typing import Any, Dict, List, Tuple

from domain.entities.book import Book
from domain.entities.verse import Verse
from domain.repositories.book_repository import IBookRepository
from infrastructure.supabase_client import get_supabase, execute_with_retry


def _to_book(data: Dict[str, Any]) -> Book:
    return Book(
        id=int(data["id"]),
        name_fr=str(data["name_fr"]),
        name_en=str(data["name_en"]),
        testament=str(data["testament"]),
        order_index=int(data["order_index"]),
    )


def _to_verse(data: Dict[str, Any]) -> Verse:
    return Verse(
        id=int(data["id"]),
        chapter_id=int(data["chapter_id"]),
        number=int(data["number"]),
        text_fr=str(data["text_fr"]),
        text_en=str(data["text_en"]),
        global_order=int(data["global_order"]),
    )


class SupabaseBookRepository(IBookRepository):

    def list_books(self) -> List[Book]:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("books")
            .select("*")
            .order("order_index")
            .execute()
        ).data
        return [_to_book(b) for b in data if isinstance(b, dict)]

    def get_by_id(self, book_id: int) -> Book:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("books")
            .select("*")
            .eq("id", book_id)
            .single()
            .execute()
        ).data
        if not isinstance(data, dict):
            raise ValueError(f"Livre introuvable: id={book_id}")
        return _to_book(data)

    def get_first_verse(self, book_id: int) -> Verse:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("verses")
            .select("*, chapters!inner(book_id)")
            .eq("chapters.book_id", book_id)
            .order("global_order")
            .limit(1)
            .execute()
        ).data
        if not data or not isinstance(data[0], dict):
            raise ValueError(f"Aucun verset pour le livre: id={book_id}")
        return _to_verse(data[0])

    def get_reference(self, chapter_id: int) -> Dict[str, Any]:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("chapters")
            .select("number, books(id, name_fr, name_en)")
            .eq("id", chapter_id)
            .single()
            .execute()
        ).data
        if not isinstance(data, dict) or not isinstance(data.get("books"), dict):
            raise ValueError(f"Référence introuvable: chapter_id={chapter_id}")
        return {
            "book_id": int(data["books"]["id"]),
            "book_name_fr": str(data["books"]["name_fr"]),
            "book_name_en": str(data["books"]["name_en"]),
            "chapter_number": int(data["number"]),
        }

    def get_verse_range(self, book_id: int) -> Tuple[int, int]:
        supabase = get_supabase()
        first = execute_with_retry(
            lambda: supabase.table("verses")
            .select("global_order, chapters!inner(book_id)")
            .eq("chapters.book_id", book_id)
            .order("global_order")
            .limit(1)
            .execute()
        ).data
        last = execute_with_retry(
            lambda: supabase.table("verses")
            .select("global_order, chapters!inner(book_id)")
            .eq("chapters.book_id", book_id)
            .order("global_order", desc=True)
            .limit(1)
            .execute()
        ).data
        if not first or not last:
            raise ValueError(f"Aucun verset pour le livre: id={book_id}")
        return int(first[0]["global_order"]), int(last[0]["global_order"])
