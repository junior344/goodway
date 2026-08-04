from domain.entities.pinned_verse import PinnedVerse
from domain.repositories.pinned_verse_repository import IPinnedVerseRepository

class PinVerse:
    def __init__(self, pinned_verse_repo: IPinnedVerseRepository):
        self.pinned_verse_repo = pinned_verse_repo

    def execute(self, user_id: str, verse_id: int) -> PinnedVerse:
        return self.pinned_verse_repo.pin(user_id, verse_id)
