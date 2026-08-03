from datetime import datetime, timedelta, timezone
from domain.entities.user import User
from domain.repositories.user_repository import IUserRepository

TRIAL_DURATION_DAYS = 30

class CheckPlan:
    def __init__(self, user_repo: IUserRepository):
        self.user_repo = user_repo

    def execute(self, user_id: str) -> str:
        """
        Retourne: 'active' | 'blocked'
        """
        user = self.user_repo.get_by_id(user_id)
        now = datetime.now(timezone.utc)

        if user.plan == "trial" and user.trial_started_at:
            trial_end = user.trial_started_at + timedelta(days=TRIAL_DURATION_DAYS)
            if now < trial_end:
                return "active"

        if user.plan == "premium" and user.plan_expires_at:
            if now < user.plan_expires_at:
                return "active"

        return "blocked"
