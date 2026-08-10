from typing import List

from domain.entities.book import Book
from domain.repositories.book_repository import IBookRepository


class ListBooks:
    def __init__(self, book_repo: IBookRepository):
        self.book_repo = book_repo

    def execute(self) -> List[Book]:
        return self.book_repo.list_books()
