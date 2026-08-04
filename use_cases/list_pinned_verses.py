from typing import List

from domain.entities.pinned_verse import PinnedVerse
from domain.repositories.pinned_verse_repository import IPinnedVerseRepository

class ListPinnedVerses:
    def __init__(self, pinned_verse_repo: IPinnedVerseRepository):
        self.pinned_verse_repo = pinned_verse_repo

    def execute(self, user_id: str) -> List[PinnedVerse]:
        return self.pinned_verse_repo.list_by_user(user_id)
