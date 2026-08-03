from domain.entities.verse import Verse
from domain.repositories.verse_repository import IVerseRepository
from domain.repositories.user_repository import IUserRepository

class GetDailyVerse:
    def __init__(self, verse_repo: IVerseRepository, user_repo: IUserRepository):
        self.verse_repo = verse_repo
        self.user_repo = user_repo

    def execute(self, user_id: str) -> Verse:
        current_verse_id = self.user_repo.get_current_verse_id(user_id)
        return self.verse_repo.get_verse_by_id(current_verse_id)
