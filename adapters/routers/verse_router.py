from dataclasses import asdict
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from adapters.repositories.supabase_book_repo import SupabaseBookRepository
from adapters.repositories.supabase_verse_explanation_repo import SupabaseVerseExplanationRepository
from adapters.repositories.supabase_verse_repo import SupabaseVerseRepository
from adapters.repositories.supabase_user_repo import SupabaseUserRepository
from adapters.services.anthropic_verse_explainer import (
    AnthropicVerseExplainer,
    VerseExplanationRefusedError,
    VerseExplanationUnavailableError,
)
from domain.entities.verse import Verse
from domain.repositories.book_repository import IBookRepository
from domain.repositories.verse_repository import IVerseRepository
from infrastructure.auth import get_current_user_id
from use_cases.advance_progress import TOTAL_VERSES
from use_cases.check_plan import CheckPlan
from use_cases.get_chapter import GetChapter
from use_cases.get_daily_verse import GetDailyVerse
from use_cases.get_verse_explanation import GetVerseExplanation
from use_cases.mark_verse_read import MarkVerseRead

router = APIRouter()


def _enrich_verse(verse: Verse, verse_repo: IVerseRepository, book_repo: IBookRepository) -> Dict[str, Any]:
    """Ajoute référence (livre/chapitre), position dans le livre, et l'id du
    chapitre suivant — ce dernier permet au frontend de savoir s'il doit
    précharger un nouveau chapitre ou si le verset du jour reste dans le
    chapitre déjà en cache."""
    reference = book_repo.get_reference(verse.chapter_id)
    book_start, book_end = book_repo.get_verse_range(reference["book_id"])

    next_chapter_id = verse.chapter_id
    if verse.global_order < TOTAL_VERSES:
        next_verse = verse_repo.get_verse_by_global_order(verse.global_order + 1)
        next_chapter_id = next_verse.chapter_id

    return {
        **asdict(verse),
        **reference,
        "book_verse_position": verse.global_order - book_start + 1,
        "book_total_verses": book_end - book_start + 1,
        "next_chapter_id": next_chapter_id,
    }


@router.get("/today")
def get_today_verse(user_id: str = Depends(get_current_user_id)):
    verse_repo = SupabaseVerseRepository()
    use_case = GetDailyVerse(verse_repo=verse_repo, user_repo=SupabaseUserRepository())
    try:
        verse = use_case.execute(user_id)
    except ValueError:
        # Pas encore de user_progress (onboarding pas termine) — cas attendu,
        # pas une panne serveur. Le frontend ne devrait de toute facon pas
        # appeler cet endpoint avant la fin de l'onboarding.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Onboarding pas encore terminé.",
        ) from None
    return _enrich_verse(verse, verse_repo, SupabaseBookRepository())

@router.get("/chapter/{chapter_id}")
def get_chapter(chapter_id: int, user_id: str = Depends(get_current_user_id)):
    use_case = GetChapter(verse_repo=SupabaseVerseRepository())
    verses = use_case.execute(chapter_id)
    reference = SupabaseBookRepository().get_reference(chapter_id)
    return {"verses": [asdict(v) for v in verses], **reference}

@router.get("/{verse_id}/explanation")
def get_verse_explanation(verse_id: int, language: str = "fr", user_id: str = Depends(get_current_user_id)):
    plan_status = CheckPlan(user_repo=SupabaseUserRepository()).execute(user_id)
    if plan_status != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Fonctionnalité réservée au plan actif")

    use_case = GetVerseExplanation(
        explanation_repo=SupabaseVerseExplanationRepository(),
        verse_repo=SupabaseVerseRepository(),
        book_repo=SupabaseBookRepository(),
        explainer=AnthropicVerseExplainer(),
    )
    try:
        explanation = use_case.execute(verse_id, language)
    except VerseExplanationRefusedError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Impossible de générer une explication pour ce verset. Réessaie.",
        ) from None
    except VerseExplanationUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Le service est temporairement indisponible. Réessaie plus tard.",
        ) from None
    return asdict(explanation)

@router.post("/read")
def mark_verse_read(user_id: str = Depends(get_current_user_id)):
    verse_repo = SupabaseVerseRepository()
    use_case = MarkVerseRead(
        user_repo=SupabaseUserRepository(),
        verse_repo=verse_repo,
    )
    try:
        result = use_case.execute(user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Onboarding pas encore terminé.",
        ) from None
    return {
        "next_global_order": result["next_global_order"],
        "streak": result["streak"],
        "verse": _enrich_verse(result["verse"], verse_repo, SupabaseBookRepository()),
    }
