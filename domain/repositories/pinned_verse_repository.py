from abc import ABC, abstractmethod
from typing import List
from domain.entities.pinned_verse import PinnedVerse

class IPinnedVerseRepository(ABC):

    @abstractmethod
    def pin(self, user_id: str, verse_id: int) -> PinnedVerse:
        pass

    @abstractmethod
    def unpin(self, user_id: str, verse_id: int) -> None:
        pass

    @abstractmethod
    def list_by_user(self, user_id: str) -> List[PinnedVerse]:
        pass
