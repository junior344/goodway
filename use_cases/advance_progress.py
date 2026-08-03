from domain.repositories.user_repository import IUserRepository
from domain.repositories.verse_repository import IVerseRepository

TOTAL_VERSES = 31102

class AdvanceProgress:
    def __init__(self, user_repo: IUserRepository, verse_repo: IVerseRepository):
        self.user_repo = user_repo
        self.verse_repo = verse_repo

    def execute(self, user_id: str, current_global_order: int) -> int:
        next_order = min(current_global_order + 1, TOTAL_VERSES)
        self.user_repo.update_progress(user_id, next_order)
        return next_order
