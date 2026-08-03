from datetime import datetime, timezone
from typing import Optional

from domain.entities.user import User
from domain.repositories.user_repository import IUserRepository
from infrastructure.supabase_client import get_supabase


def _parse_datetime(value: object) -> Optional[datetime]:
    if not isinstance(value, str):
        return None
    return datetime.fromisoformat(value)


def _parse_int(value: object) -> int:
    if isinstance(value, (int, float, str)):
        return int(value)
    raise ValueError(f"Valeur entière invalide: {value!r}")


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
        if not isinstance(data, dict):
            raise ValueError(f"Utilisateur introuvable: {user_id}")
        return User(
            id=str(data["id"]),
            email=str(data["email"]),
            language=str(data["language"]),
            plan=str(data["plan"]),
            trial_started_at=_parse_datetime(data.get("trial_started_at")),
            plan_expires_at=_parse_datetime(data.get("plan_expires_at")),
            current_streak=_parse_int(data["current_streak"]),
            longest_streak=_parse_int(data["longest_streak"]),
            last_read_at=_parse_datetime(data.get("last_read_at")),
        )

    def update_streak(self, user_id: str, current: int, longest: int) -> None:
        supabase = get_supabase()
        supabase.table("users").update({
            "current_streak": current,
            "longest_streak": longest,
            "last_read_at": datetime.now(timezone.utc).isoformat()
        }).eq("id", user_id).execute()

    def get_current_verse_id(self, user_id: str) -> int:
        supabase = get_supabase()
        data = (
            supabase.table("user_progress")
            .select("current_verse_id")
            .eq("user_id", user_id)
            .single()
            .execute()
            .data
        )
        if not isinstance(data, dict):
            raise ValueError(f"Progression introuvable pour l'utilisateur: {user_id}")
        return _parse_int(data["current_verse_id"])

    def update_progress(self, user_id: str, verse_id: int) -> None:
        supabase = get_supabase()
        supabase.table("user_progress").update({
            "current_verse_id": verse_id
        }).eq("user_id", user_id).execute()
