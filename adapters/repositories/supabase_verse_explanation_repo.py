from datetime import datetime
from typing import Any, Dict, Optional

from domain.entities.verse_explanation import VerseExplanation
from domain.repositories.verse_explanation_repository import IVerseExplanationRepository
from infrastructure.supabase_client import get_supabase, execute_with_retry


def _to_verse_explanation(data: Dict[str, Any]) -> VerseExplanation:
    return VerseExplanation(
        id=int(data["id"]),
        verse_id=int(data["verse_id"]),
        language=str(data["language"]),
        content=str(data["content"]),
        generated_at=datetime.fromisoformat(str(data["generated_at"])),
    )


class SupabaseVerseExplanationRepository(IVerseExplanationRepository):

    def find_by_verse_and_language(self, verse_id: int, language: str) -> Optional[VerseExplanation]:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("verse_explanations")
            .select("*")
            .eq("verse_id", verse_id)
            .eq("language", language)
            .limit(1)
            .execute()
        ).data
        if not data:
            return None
        return _to_verse_explanation(data[0])

    def save(self, verse_id: int, language: str, content: str) -> VerseExplanation:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("verse_explanations")
            .upsert(
                {"verse_id": verse_id, "language": language, "content": content},
                on_conflict="verse_id,language",
            )
            .execute()
        ).data
        if not data or not isinstance(data[0], dict):
            raise ValueError(f"Échec de l'enregistrement de l'explication: verse_id={verse_id}, language={language}")
        return _to_verse_explanation(data[0])
