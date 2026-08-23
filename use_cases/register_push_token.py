from typing import Optional

from domain.repositories.user_repository import IUserRepository


class RegisterPushToken:
    def __init__(self, user_repo: IUserRepository):
        self.user_repo = user_repo

    def execute(self, user_id: str, push_token: Optional[str]) -> None:
        self.user_repo.update_push_token(user_id, push_token)
