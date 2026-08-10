from domain.repositories.book_repository import IBookRepository
from domain.repositories.user_repository import IUserRepository


class StartOnboarding:
    def __init__(self, user_repo: IUserRepository, book_repo: IBookRepository):
        self.user_repo = user_repo
        self.book_repo = book_repo

    def execute(self, user_id: str, level: str, book_id: int) -> None:
        first_verse = self.book_repo.get_first_verse(book_id)
        self.user_repo.create_progress(user_id, first_verse.id)
        self.user_repo.update_level(user_id, level)
