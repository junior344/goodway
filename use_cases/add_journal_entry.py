from domain.entities.journal_entry import JournalEntry
from domain.repositories.journal_entry_repository import IJournalEntryRepository

class AddJournalEntry:
    def __init__(self, journal_entry_repo: IJournalEntryRepository):
        self.journal_entry_repo = journal_entry_repo

    def execute(self, user_id: str, verse_id: int, content: str) -> JournalEntry:
        return self.journal_entry_repo.add_entry(user_id, verse_id, content)
