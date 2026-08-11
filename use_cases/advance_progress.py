from domain.entities.verse import Verse
from domain.repositories.user_repository import IUserRepository
from domain.repositories.verse_repository import IVerseRepository

TOTAL_VERSES = 31102

class AdvanceProgress:
    def __init__(self, user_repo: IUserRepository, verse_repo: IVerseRepository):
        self.user_repo = user_repo
        self.verse_repo = verse_repo

    def execute(self, user_id: str) -> Verse:
        current_verse_id = self.user_repo.get_current_verse_id(user_id)
        current_verse = self.verse_repo.get_verse_by_id(current_verse_id)

        next_global_order = min(current_verse.global_order + 1, TOTAL_VERSES)
        next_verse = self.verse_repo.get_verse_by_global_order(next_global_order)

        self.user_repo.update_progress(user_id, next_verse.id)
        return next_verse
