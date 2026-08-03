from domain.entities.verse import Verse
from domain.repositories.verse_repository import IVerseRepository
from domain.repositories.user_repository import IUserRepository

class GetDailyVerse:
    def __init__(self, verse_repo: IVerseRepository, user_repo: IUserRepository):
        self.verse_repo = verse_repo
        self.user_repo = user_repo

    def execute(self, user_id: str) -> Verse:
        user = self.user_repo.get_by_id(user_id)
        # current_verse_id stocké dans user_progress → on récupère via user
        # Pour la V1 : on retourne le verset à la position actuelle
        return self.verse_repo.get_verse_by_global_order(
            global_order=user.current_global_order,
            language=user.language
        )
