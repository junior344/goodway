from dataclasses import asdict

from fastapi import APIRouter, Depends
from adapters.repositories.supabase_book_repo import SupabaseBookRepository
from adapters.repositories.supabase_verse_repo import SupabaseVerseRepository
from adapters.repositories.supabase_user_repo import SupabaseUserRepository
from infrastructure.auth import get_current_user_id
from use_cases.get_chapter import GetChapter
from use_cases.get_daily_verse import GetDailyVerse
from use_cases.mark_verse_read import MarkVerseRead

router = APIRouter()

@router.get("/today")
def get_today_verse(user_id: str = Depends(get_current_user_id)):
    use_case = GetDailyVerse(
        verse_repo=SupabaseVerseRepository(),
        user_repo=SupabaseUserRepository()
    )
    verse = use_case.execute(user_id)
    book_repo = SupabaseBookRepository()
    reference = book_repo.get_reference(verse.chapter_id)
    book_start, book_end = book_repo.get_verse_range(reference["book_id"])
    return {
        **asdict(verse),
        **reference,
        "book_verse_position": verse.global_order - book_start + 1,
        "book_total_verses": book_end - book_start + 1,
    }

@router.get("/chapter/{chapter_id}")
def get_chapter(chapter_id: int, user_id: str = Depends(get_current_user_id)):
    use_case = GetChapter(verse_repo=SupabaseVerseRepository())
    verses = use_case.execute(chapter_id)
    reference = SupabaseBookRepository().get_reference(chapter_id)
    return {"verses": [asdict(v) for v in verses], **reference}

@router.post("/read")
def mark_verse_read(user_id: str = Depends(get_current_user_id)):
    use_case = MarkVerseRead(
        user_repo=SupabaseUserRepository(),
        verse_repo=SupabaseVerseRepository(),
    )
    return use_case.execute(user_id)
