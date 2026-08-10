from typing import Any, Dict

from domain.repositories.book_repository import IBookRepository


class GetFirstVersePreview:
    def __init__(self, book_repo: IBookRepository):
        self.book_repo = book_repo

    def execute(self, book_id: int) -> Dict[str, Any]:
        verse = self.book_repo.get_first_verse(book_id)
        reference = self.book_repo.get_reference(verse.chapter_id)
        return {
            "book_name_fr": reference["book_name_fr"],
            "book_name_en": reference["book_name_en"],
            "chapter_number": reference["chapter_number"],
            "verse_number": verse.number,
            "text_fr": verse.text_fr,
            "text_en": verse.text_en,
        }
