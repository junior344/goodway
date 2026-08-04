from domain.entities.user import User
from domain.repositories.user_repository import IUserRepository

VALID_LANGUAGES = {"fr", "en"}


class UpdateLanguage:
    def __init__(self, user_repo: IUserRepository):
        self.user_repo = user_repo

    def execute(self, user_id: str, language: str) -> User:
        if language not in VALID_LANGUAGES:
            raise ValueError(f"Langue invalide: {language!r}")
        self.user_repo.update_language(user_id, language)
        return self.user_repo.get_by_id(user_id)
