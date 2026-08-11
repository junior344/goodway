from domain.repositories.journal_entry_repository import IJournalEntryRepository


class DeleteJournalEntry:
    def __init__(self, journal_entry_repo: IJournalEntryRepository):
        self.journal_entry_repo = journal_entry_repo

    def execute(self, user_id: str, entry_id: int) -> None:
        self.journal_entry_repo.delete_entry(user_id, entry_id)
