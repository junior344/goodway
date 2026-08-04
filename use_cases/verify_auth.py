from typing import Optional

from domain.entities.user import User
from domain.repositories.user_repository import IUserRepository

DEFAULT_LANGUAGE = "en"

class VerifyAuth:
    def __init__(self, user_repo: IUserRepository):
        self.user_repo = user_repo

    def execute(
        self,
        user_id: str,
        email: str,
        name: Optional[str],
        avatar_url: Optional[str],
    ) -> User:
        existing = self.user_repo.find_by_id(user_id)
        if existing is not None:
            return existing
        return self.user_repo.create(
            user_id=user_id,
            email=email,
            name=name,
            avatar_url=avatar_url,
            language=DEFAULT_LANGUAGE,
        )
