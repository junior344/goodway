from fastapi import APIRouter, Depends
from pydantic import BaseModel

from adapters.repositories.supabase_journal_entry_repo import SupabaseJournalEntryRepository
from adapters.repositories.supabase_pinned_verse_repo import SupabasePinnedVerseRepository
from infrastructure.auth import get_current_user_id
from use_cases.add_journal_entry import AddJournalEntry
from use_cases.list_journal_entries import ListJournalEntries
from use_cases.list_pinned_verses import ListPinnedVerses
from use_cases.pin_verse import PinVerse
from use_cases.unpin_verse import UnpinVerse

router = APIRouter()


class PinVerseRequest(BaseModel):
    verse_id: int


class AddJournalEntryRequest(BaseModel):
    verse_id: int
    content: str


@router.post("/pins")
def pin_verse(request: PinVerseRequest, user_id: str = Depends(get_current_user_id)):
    use_case = PinVerse(pinned_verse_repo=SupabasePinnedVerseRepository())
    return use_case.execute(user_id, request.verse_id)


@router.delete("/pins/{verse_id}")
def unpin_verse(verse_id: int, user_id: str = Depends(get_current_user_id)):
    use_case = UnpinVerse(pinned_verse_repo=SupabasePinnedVerseRepository())
    use_case.execute(user_id, verse_id)
    return {"status": "ok"}


@router.get("/pins")
def list_pins(user_id: str = Depends(get_current_user_id)):
    use_case = ListPinnedVerses(pinned_verse_repo=SupabasePinnedVerseRepository())
    return use_case.execute(user_id)


@router.post("/journal")
def add_journal_entry(request: AddJournalEntryRequest, user_id: str = Depends(get_current_user_id)):
    use_case = AddJournalEntry(journal_entry_repo=SupabaseJournalEntryRepository())
    return use_case.execute(user_id, request.verse_id, request.content)


@router.get("/journal")
def list_journal_entries(user_id: str = Depends(get_current_user_id)):
    use_case = ListJournalEntries(journal_entry_repo=SupabaseJournalEntryRepository())
    return use_case.execute(user_id)
