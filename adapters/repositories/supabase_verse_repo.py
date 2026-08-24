from typing import Any, Dict, List

from domain.entities.verse import Verse
from domain.repositories.verse_repository import IVerseRepository
from infrastructure.supabase_client import get_supabase, execute_with_retry


def _to_verse(data: Dict[str, Any]) -> Verse:
    return Verse(
        id=int(data["id"]),
        chapter_id=int(data["chapter_id"]),
        number=int(data["number"]),
        text_fr=str(data["text_fr"]),
        text_en=str(data["text_en"]),
        global_order=int(data["global_order"]),
    )


class SupabaseVerseRepository(IVerseRepository):

    def get_verse_by_id(self, verse_id: int) -> Verse:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("verses")
            .select("*")
            .eq("id", verse_id)
            .single()
            .execute()
        ).data
        if not isinstance(data, dict):
            raise ValueError(f"Verset introuvable: id={verse_id}")
        return _to_verse(data)

    def get_verse_by_global_order(self, global_order: int) -> Verse:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("verses")
            .select("*")
            .eq("global_order", global_order)
            .single()
            .execute()
        ).data
        if not isinstance(data, dict):
            raise ValueError(f"Verset introuvable: global_order={global_order}")
        return _to_verse(data)

    def get_verses_by_chapter(self, chapter_id: int) -> List[Verse]:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("verses")
            .select("*")
            .eq("chapter_id", chapter_id)
            .order("number")
            .execute()
        ).data
        return [_to_verse(v) for v in data if isinstance(v, dict)]

    def get_verses_by_ids(self, verse_ids: List[int]) -> List[Verse]:
        if not verse_ids:
            return []
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("verses")
            .select("*")
            .in_("id", verse_ids)
            .execute()
        ).data
        return [_to_verse(v) for v in data if isinstance(v, dict)]
