from typing import List
from domain.entities.verse import Verse
from domain.repositories.verse_repository import IVerseRepository
from infrastructure.supabase_client import get_supabase

class SupabaseVerseRepository(IVerseRepository):

    def get_verse_by_global_order(self, global_order: int, language: str) -> Verse:
        supabase = get_supabase()
        data = (
            supabase.table("verses")
            .select("*")
            .eq("global_order", global_order)
            .eq("language", language)
            .single()
            .execute()
            .data
        )
        return Verse(**data)

    def get_verses_by_chapter(self, chapter_id: int, language: str) -> List[Verse]:
        supabase = get_supabase()
        data = (
            supabase.table("verses")
            .select("*")
            .eq("chapter_id", chapter_id)
            .eq("language", language)
            .order("number")
            .execute()
            .data
        )
        return [Verse(**v) for v in data]
