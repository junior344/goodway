from abc import ABC, abstractmethod
from typing import Optional
from domain.entities.verse_explanation import VerseExplanation

class IVerseExplanationRepository(ABC):

    @abstractmethod
    def find_by_verse_and_language(self, verse_id: int, language: str) -> Optional[VerseExplanation]:
        pass

    @abstractmethod
    def save(self, verse_id: int, language: str, content: str) -> VerseExplanation:
        pass
