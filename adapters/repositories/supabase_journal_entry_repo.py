from datetime import datetime
from typing import Any, Dict, List

from domain.entities.journal_entry import JournalEntry
from domain.repositories.journal_entry_repository import IJournalEntryRepository
from infrastructure.supabase_client import get_supabase, execute_with_retry


def _to_journal_entry(data: Dict[str, Any]) -> JournalEntry:
    return JournalEntry(
        id=int(data["id"]),
        user_id=str(data["user_id"]),
        verse_id=int(data["verse_id"]),
        content=str(data["content"]),
        created_at=datetime.fromisoformat(str(data["created_at"])),
    )


class SupabaseJournalEntryRepository(IJournalEntryRepository):

    def add_entry(self, user_id: str, verse_id: int, content: str) -> JournalEntry:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("journal_entries")
            .upsert(
                {"user_id": user_id, "verse_id": verse_id, "content": content},
                on_conflict="user_id,verse_id",
            )
            .execute()
        ).data
        if not data or not isinstance(data[0], dict):
            raise ValueError(f"Échec de l'ajout de la note: user_id={user_id}, verse_id={verse_id}")
        return _to_journal_entry(data[0])

    def list_by_user(self, user_id: str) -> List[JournalEntry]:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("journal_entries")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        ).data
        return [_to_journal_entry(e) for e in data if isinstance(e, dict)]

    def delete_entry(self, user_id: str, entry_id: int) -> None:
        supabase = get_supabase()
        execute_with_retry(
            lambda: supabase.table("journal_entries")
            .delete()
            .eq("id", entry_id)
            .eq("user_id", user_id)
            .execute()
        )
