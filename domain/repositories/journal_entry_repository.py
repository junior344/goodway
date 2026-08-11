from abc import ABC, abstractmethod
from typing import List
from domain.entities.journal_entry import JournalEntry

class IJournalEntryRepository(ABC):

    @abstractmethod
    def add_entry(self, user_id: str, verse_id: int, content: str) -> JournalEntry:
        pass

    @abstractmethod
    def list_by_user(self, user_id: str) -> List[JournalEntry]:
        pass

    @abstractmethod
    def delete_entry(self, user_id: str, entry_id: int) -> None:
        pass
