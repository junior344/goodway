from fastapi import APIRouter, Depends
from adapters.repositories.supabase_verse_repo import SupabaseVerseRepository
from adapters.repositories.supabase_user_repo import SupabaseUserRepository
from infrastructure.auth import get_current_user_id
from use_cases.get_daily_verse import GetDailyVerse

router = APIRouter()

@router.get("/today")
def get_today_verse(user_id: str = Depends(get_current_user_id)):
    use_case = GetDailyVerse(
        verse_repo=SupabaseVerseRepository(),
        user_repo=SupabaseUserRepository()
    )
    verse = use_case.execute(user_id)
    return verse
