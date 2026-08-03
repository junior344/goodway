from domain.entities.user import User
from domain.repositories.user_repository import IUserRepository
from infrastructure.supabase_client import get_supabase

class SupabaseUserRepository(IUserRepository):

    def get_by_id(self, user_id: str) -> User:
        supabase = get_supabase()
        data = (
            supabase.table("users")
            .select("*")
            .eq("id", user_id)
            .single()
            .execute()
            .data
        )
        return User(**data)

    def update_streak(self, user_id: str, current: int, longest: int) -> None:
        supabase = get_supabase()
        from datetime import datetime, timezone
        supabase.table("users").update({
            "current_streak": current,
            "longest_streak": longest,
            "last_read_at": datetime.now(timezone.utc).isoformat()
        }).eq("id", user_id).execute()

    def update_progress(self, user_id: str, verse_id: int) -> None:
        supabase = get_supabase()
        supabase.table("user_progress").update({
            "current_verse_id": verse_id
        }).eq("user_id", user_id).execute()
