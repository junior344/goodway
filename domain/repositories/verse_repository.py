from abc import ABC, abstractmethod
from typing import List
from domain.entities.verse import Verse

class IVerseRepository(ABC):

    @abstractmethod
    def get_verse_by_id(self, verse_id: int) -> Verse:
        pass

    @abstractmethod
    def get_verse_by_global_order(self, global_order: int) -> Verse:
        pass

    @abstractmethod
    def get_verses_by_chapter(self, chapter_id: int) -> List[Verse]:
        pass

    @abstractmethod
    def get_verses_by_ids(self, verse_ids: List[int]) -> List[Verse]:
        pass
