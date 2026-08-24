from datetime import datetime
from typing import Any, Dict, List

from domain.entities.pinned_verse import PinnedVerse
from domain.repositories.pinned_verse_repository import IPinnedVerseRepository
from infrastructure.supabase_client import get_supabase, execute_with_retry


def _to_pinned_verse(data: Dict[str, Any]) -> PinnedVerse:
    return PinnedVerse(
        id=int(data["id"]),
        user_id=str(data["user_id"]),
        verse_id=int(data["verse_id"]),
        pinned_at=datetime.fromisoformat(str(data["pinned_at"])),
    )


class SupabasePinnedVerseRepository(IPinnedVerseRepository):

    def pin(self, user_id: str, verse_id: int) -> PinnedVerse:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("pinned_verses")
            .upsert(
                {"user_id": user_id, "verse_id": verse_id},
                on_conflict="user_id,verse_id",
            )
            .execute()
        ).data
        if not data or not isinstance(data[0], dict):
            raise ValueError(f"Échec de l'épinglage: user_id={user_id}, verse_id={verse_id}")
        return _to_pinned_verse(data[0])

    def unpin(self, user_id: str, verse_id: int) -> None:
        supabase = get_supabase()
        execute_with_retry(
            lambda: supabase.table("pinned_verses")
            .delete()
            .eq("user_id", user_id)
            .eq("verse_id", verse_id)
            .execute()
        )

    def list_by_user(self, user_id: str) -> List[PinnedVerse]:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("pinned_verses")
            .select("*")
            .eq("user_id", user_id)
            .order("pinned_at", desc=True)
            .execute()
        ).data
        return [_to_pinned_verse(p) for p in data if isinstance(p, dict)]
