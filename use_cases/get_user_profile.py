from dataclasses import asdict
from typing import Any, Dict

from domain.repositories.user_repository import IUserRepository
from use_cases.check_plan import CheckPlan


class GetUserProfile:
    def __init__(self, user_repo: IUserRepository):
        self.user_repo = user_repo
        self.check_plan = CheckPlan(user_repo=user_repo)

    def execute(self, user_id: str) -> Dict[str, Any]:
        user = self.user_repo.get_by_id(user_id)
        plan_status = self.check_plan.execute(user_id)
        return {**asdict(user), "plan_status": plan_status}
