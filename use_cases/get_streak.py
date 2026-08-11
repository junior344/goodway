from domain.entities.streak import Streak
from domain.repositories.user_repository import IUserRepository


class GetStreak:
    def __init__(self, user_repo: IUserRepository):
        self.user_repo = user_repo

    def execute(self, user_id: str) -> Streak:
        user = self.user_repo.get_by_id(user_id)
        return Streak(
            current=user.current_streak,
            longest=user.longest_streak,
            last_read_at=user.last_read_at,
            started_at=self.user_repo.get_progress_started_at(user_id),
        )
