from datetime import datetime, timedelta, timezone
from domain.entities.user import User
from domain.repositories.user_repository import IUserRepository

class UpdateStreak:
    def __init__(self, user_repo: IUserRepository):
        self.user_repo = user_repo

    def execute(self, user_id: str) -> dict[str, int]:
        user = self.user_repo.get_by_id(user_id)
        now = datetime.now(timezone.utc)

        if user.last_read_at is None:
            new_streak = 1
        else:
            diff = (now.date() - user.last_read_at.date()).days
            if diff == 0:
                # Déjà lu aujourd'hui
                return {"current": user.current_streak, "longest": user.longest_streak}
            elif diff == 1:
                new_streak = user.current_streak + 1
            else:
                new_streak = 1  # série cassée

        new_longest = max(new_streak, user.longest_streak)
        self.user_repo.update_streak(user_id, new_streak, new_longest)
        return {"current": new_streak, "longest": new_longest}
