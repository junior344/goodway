from domain.repositories.pinned_verse_repository import IPinnedVerseRepository

class UnpinVerse:
    def __init__(self, pinned_verse_repo: IPinnedVerseRepository):
        self.pinned_verse_repo = pinned_verse_repo

    def execute(self, user_id: str, verse_id: int) -> None:
        self.pinned_verse_repo.unpin(user_id, verse_id)
