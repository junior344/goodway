from fastapi import APIRouter, Depends

from adapters.repositories.supabase_book_repo import SupabaseBookRepository
from infrastructure.auth import get_current_user_id
from use_cases.get_first_verse_preview import GetFirstVersePreview
from use_cases.list_books import ListBooks

router = APIRouter()


@router.get("")
def list_books(user_id: str = Depends(get_current_user_id)):
    use_case = ListBooks(book_repo=SupabaseBookRepository())
    return use_case.execute()


@router.get("/{book_id}/first-verse")
def get_first_verse_preview(book_id: int, user_id: str = Depends(get_current_user_id)):
    use_case = GetFirstVersePreview(book_repo=SupabaseBookRepository())
    return use_case.execute(book_id)
