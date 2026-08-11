from abc import ABC, abstractmethod
from typing import List, Tuple

from domain.entities.book import Book
from domain.entities.verse import Verse


class IBookRepository(ABC):

    @abstractmethod
    def list_books(self) -> List[Book]:
        pass

    @abstractmethod
    def get_by_id(self, book_id: int) -> Book:
        pass

    @abstractmethod
    def get_first_verse(self, book_id: int) -> Verse:
        pass

    @abstractmethod
    def get_reference(self, chapter_id: int) -> dict:
        pass

    @abstractmethod
    def get_verse_range(self, book_id: int) -> Tuple[int, int]:
        """Retourne (premier global_order, dernier global_order) des versets du livre."""
        pass
