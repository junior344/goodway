from abc import ABC, abstractmethod
from domain.entities.user import User

class IUserRepository(ABC):

    @abstractmethod
    def get_by_id(self, user_id: str) -> User:
        pass

    @abstractmethod
    def update_streak(self, user_id: str, current: int, longest: int) -> None:
        pass

    @abstractmethod
    def update_progress(self, user_id: str, verse_id: int) -> None:
        pass
