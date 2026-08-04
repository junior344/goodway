from domain.repositories.user_repository import IUserRepository


class DeleteAccount:
    def __init__(self, user_repo: IUserRepository):
        self.user_repo = user_repo

    def execute(self, user_id: str) -> None:
        self.user_repo.soft_delete(user_id)
