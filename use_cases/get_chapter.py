from typing import List

from domain.entities.verse import Verse
from domain.repositories.verse_repository import IVerseRepository


class GetChapter:
    def __init__(self, verse_repo: IVerseRepository):
        self.verse_repo = verse_repo

    def execute(self, chapter_id: int) -> List[Verse]:
        return self.verse_repo.get_verses_by_chapter(chapter_id)
