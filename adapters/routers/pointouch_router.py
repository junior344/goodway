from dataclasses import asdict
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from adapters.repositories.supabase_book_repo import SupabaseBookRepository
from adapters.repositories.supabase_journal_entry_repo import SupabaseJournalEntryRepository
from adapters.repositories.supabase_pinned_verse_repo import SupabasePinnedVerseRepository
from adapters.repositories.supabase_user_repo import SupabaseUserRepository
from adapters.repositories.supabase_verse_repo import SupabaseVerseRepository
from infrastructure.auth import get_current_user_id
from use_cases.add_journal_entry import AddJournalEntry
from use_cases.check_plan import CheckPlan
from use_cases.delete_journal_entry import DeleteJournalEntry
from use_cases.list_journal_entries import ListJournalEntries
from use_cases.list_pinned_verses import ListPinnedVerses
from use_cases.pin_verse import PinVerse
from use_cases.unpin_verse import UnpinVerse

router = APIRouter()


def require_active_plan(user_id: str = Depends(get_current_user_id)) -> str:
    """Ecrire dans Pointouch (épingler, ajouter/supprimer une note) est réservé
    au plan actif — la consultation (GET /pins, GET /journal) reste ouverte à
    tous : l'app affiche le contenu existant derriere un filtre non-interactif
    plutôt qu'un ecran de blocage plein, donc les lectures ne doivent pas
    renvoyer 403. Sans ce garde sur les écritures, n'importe quel client pouvait
    appeler ces endpoints directement en contournant le paywall cote app."""
    plan_status = CheckPlan(user_repo=SupabaseUserRepository()).execute(user_id)
    if plan_status != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Fonctionnalité réservée au plan actif")
    return user_id


class PinVerseRequest(BaseModel):
    verse_id: int


class AddJournalEntryRequest(BaseModel):
    verse_id: int
    # Limite arbitraire mais generaliste : evite qu'un client (bugue ou malveillant)
    # ne stocke des blobs de texte demesures dans journal_entries.
    content: str = Field(min_length=1, max_length=5000)


def _attach_verse_details(entries: List[Any]) -> List[Dict[str, Any]]:
    """Ajoute texte + référence (livre/chapitre/verset) à des entités qui n'ont
    qu'un verse_id (PinnedVerse, JournalEntry) — même logique que l'enrichissement
    de /verse/today, mais en lot pour éviter une requête par entrée."""
    if not entries:
        return []
    verse_repo = SupabaseVerseRepository()
    book_repo = SupabaseBookRepository()
    verse_ids = list({e.verse_id for e in entries})
    verses_by_id = {v.id: v for v in verse_repo.get_verses_by_ids(verse_ids)}
    reference_cache: Dict[int, dict] = {}
    result = []
    for entry in entries:
        verse = verses_by_id.get(entry.verse_id)
        if verse is None:
            continue
        if verse.chapter_id not in reference_cache:
            reference_cache[verse.chapter_id] = book_repo.get_reference(verse.chapter_id)
        reference = reference_cache[verse.chapter_id]
        result.append({
            **asdict(entry),
            "verse_number": verse.number,
            "text_fr": verse.text_fr,
            "text_en": verse.text_en,
            "book_name_fr": reference["book_name_fr"],
            "book_name_en": reference["book_name_en"],
            "chapter_number": reference["chapter_number"],
        })
    return result


@router.post("/pins")
def pin_verse(request: PinVerseRequest, user_id: str = Depends(require_active_plan)):
    use_case = PinVerse(pinned_verse_repo=SupabasePinnedVerseRepository())
    pin = use_case.execute(user_id, request.verse_id)
    return _attach_verse_details([pin])[0]


@router.delete("/pins/{verse_id}")
def unpin_verse(verse_id: int, user_id: str = Depends(require_active_plan)):
    use_case = UnpinVerse(pinned_verse_repo=SupabasePinnedVerseRepository())
    use_case.execute(user_id, verse_id)
    return {"status": "ok"}


@router.get("/pins")
def list_pins(user_id: str = Depends(get_current_user_id)):
    use_case = ListPinnedVerses(pinned_verse_repo=SupabasePinnedVerseRepository())
    return _attach_verse_details(use_case.execute(user_id))


@router.post("/journal")
def add_journal_entry(request: AddJournalEntryRequest, user_id: str = Depends(require_active_plan)):
    use_case = AddJournalEntry(journal_entry_repo=SupabaseJournalEntryRepository())
    entry = use_case.execute(user_id, request.verse_id, request.content)
    return _attach_verse_details([entry])[0]


@router.get("/journal")
def list_journal_entries(user_id: str = Depends(get_current_user_id)):
    use_case = ListJournalEntries(journal_entry_repo=SupabaseJournalEntryRepository())
    return _attach_verse_details(use_case.execute(user_id))


@router.delete("/journal/{entry_id}")
def delete_journal_entry(entry_id: int, user_id: str = Depends(require_active_plan)):
    use_case = DeleteJournalEntry(journal_entry_repo=SupabaseJournalEntryRepository())
    use_case.execute(user_id, entry_id)
    return {"status": "ok"}
