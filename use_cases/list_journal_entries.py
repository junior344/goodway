from typing import List

from domain.entities.journal_entry import JournalEntry
from domain.repositories.journal_entry_repository import IJournalEntryRepository

class ListJournalEntries:
    def __init__(self, journal_entry_repo: IJournalEntryRepository):
        self.journal_entry_repo = journal_entry_repo

    def execute(self, user_id: str) -> List[JournalEntry]:
        return self.journal_entry_repo.list_by_user(user_id)
