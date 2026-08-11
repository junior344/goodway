from typing import Any, Dict

from domain.repositories.user_repository import IUserRepository
from domain.repositories.verse_repository import IVerseRepository
from use_cases.advance_progress import AdvanceProgress
from use_cases.update_streak import UpdateStreak


class MarkVerseRead:
    def __init__(self, user_repo: IUserRepository, verse_repo: IVerseRepository):
        self.advance_progress = AdvanceProgress(user_repo=user_repo, verse_repo=verse_repo)
        self.update_streak = UpdateStreak(user_repo=user_repo)

    def execute(self, user_id: str) -> Dict[str, Any]:
        next_verse = self.advance_progress.execute(user_id)
        streak = self.update_streak.execute(user_id)
        return {"next_global_order": next_verse.global_order, "streak": streak, "verse": next_verse}
