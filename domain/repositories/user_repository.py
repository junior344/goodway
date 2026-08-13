from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional
from domain.entities.user import User

class IUserRepository(ABC):

    @abstractmethod
    def get_by_id(self, user_id: str) -> User:
        pass

    @abstractmethod
    def find_by_id(self, user_id: str) -> Optional[User]:
        pass

    @abstractmethod
    def create(
        self,
        user_id: str,
        email: str,
        name: Optional[str],
        avatar_url: Optional[str],
        language: str,
    ) -> User:
        pass

    @abstractmethod
    def update_streak(self, user_id: str, current: int, longest: int) -> None:
        pass

    @abstractmethod
    def update_subscription(self, user_id: str, plan: str, plan_expires_at: Optional[datetime]) -> None:
        pass

    @abstractmethod
    def get_current_verse_id(self, user_id: str) -> int:
        pass

    @abstractmethod
    def update_progress(self, user_id: str, verse_id: int) -> None:
        pass

    @abstractmethod
    def create_progress(self, user_id: str, start_verse_id: int) -> None:
        pass

    @abstractmethod
    def has_progress(self, user_id: str) -> bool:
        pass

    @abstractmethod
    def get_progress_started_at(self, user_id: str) -> Optional[datetime]:
        pass

    @abstractmethod
    def update_language(self, user_id: str, language: str) -> None:
        pass

    @abstractmethod
    def update_level(self, user_id: str, level: str) -> None:
        pass

    @abstractmethod
    def soft_delete(self, user_id: str) -> None:
        pass

    @abstractmethod
    def update_push_token(self, user_id: str, push_token: Optional[str]) -> None:
        pass

    @abstractmethod
    def list_for_streak_reminder(self) -> List[User]:
        """Utilisateurs avec un push token enregistré n'ayant pas encore lu aujourd'hui (UTC)."""
        pass
