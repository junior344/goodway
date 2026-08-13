from dataclasses import replace
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from domain.entities.book import Book
from domain.entities.journal_entry import JournalEntry
from domain.entities.pinned_verse import PinnedVerse
from domain.entities.user import User
from domain.entities.verse import Verse
from domain.entities.verse_explanation import VerseExplanation
from domain.repositories.book_repository import IBookRepository
from domain.repositories.journal_entry_repository import IJournalEntryRepository
from domain.repositories.pinned_verse_repository import IPinnedVerseRepository
from domain.repositories.push_notifier import IPushNotifier
from domain.repositories.user_repository import IUserRepository
from domain.repositories.verse_explainer import IVerseExplainer
from domain.repositories.verse_explanation_repository import IVerseExplanationRepository
from domain.repositories.verse_repository import IVerseRepository


class FakeVerseRepository(IVerseRepository):
    def __init__(self, verses: List[Verse]):
        self._by_id = {v.id: v for v in verses}
        self._by_global_order = {v.global_order: v for v in verses}

    def get_verse_by_id(self, verse_id: int) -> Verse:
        return self._by_id[verse_id]

    def get_verse_by_global_order(self, global_order: int) -> Verse:
        return self._by_global_order[global_order]

    def get_verses_by_chapter(self, chapter_id: int) -> List[Verse]:
        return sorted(
            (v for v in self._by_id.values() if v.chapter_id == chapter_id),
            key=lambda v: v.number,
        )

    def get_verses_by_ids(self, verse_ids: List[int]) -> List[Verse]:
        return [self._by_id[i] for i in verse_ids if i in self._by_id]


class FakeUserRepository(IUserRepository):
    def __init__(self, users: Optional[Dict[str, User]] = None):
        self._users: Dict[str, User] = dict(users or {})
        self._progress: Dict[str, int] = {}
        self._progress_started_at: Dict[str, datetime] = {}
        self.created_calls: List[dict] = []
        self.update_streak_calls: List[Tuple[str, int, int]] = []
        self.update_subscription_calls: List[Tuple[str, str, Optional[datetime]]] = []
        self.create_progress_calls: List[Tuple[str, int]] = []
        self.update_level_calls: List[Tuple[str, str]] = []
        self.update_push_token_calls: List[Tuple[str, Optional[str]]] = []

    def get_by_id(self, user_id: str) -> User:
        if user_id not in self._users:
            raise ValueError(f"Utilisateur introuvable: {user_id}")
        return self._users[user_id]

    def find_by_id(self, user_id: str) -> Optional[User]:
        return self._users.get(user_id)

    def create(
        self,
        user_id: str,
        email: str,
        name: Optional[str],
        avatar_url: Optional[str],
        language: str,
    ) -> User:
        user = User(
            id=user_id,
            email=email,
            name=name,
            avatar_url=avatar_url,
            language=language,
            level=None,
            plan="trial",
            trial_started_at=datetime.now(timezone.utc),
            plan_expires_at=None,
            current_streak=0,
            longest_streak=0,
            last_read_at=None,
            created_at=datetime.now(timezone.utc),
            deleted_at=None,
        )
        self._users[user_id] = user
        self.created_calls.append({
            "user_id": user_id,
            "email": email,
            "name": name,
            "avatar_url": avatar_url,
            "language": language,
        })
        return user

    def update_streak(self, user_id: str, current: int, longest: int) -> None:
        self.update_streak_calls.append((user_id, current, longest))
        user = self._users[user_id]
        self._users[user_id] = replace(user, current_streak=current, longest_streak=longest)

    def update_subscription(self, user_id: str, plan: str, plan_expires_at: Optional[datetime]) -> None:
        self.update_subscription_calls.append((user_id, plan, plan_expires_at))
        user = self._users[user_id]
        self._users[user_id] = replace(user, plan=plan, plan_expires_at=plan_expires_at)

    def get_current_verse_id(self, user_id: str) -> int:
        return self._progress[user_id]

    def update_progress(self, user_id: str, verse_id: int) -> None:
        self._progress[user_id] = verse_id

    def create_progress(self, user_id: str, start_verse_id: int) -> None:
        self.create_progress_calls.append((user_id, start_verse_id))
        self._progress[user_id] = start_verse_id
        self._progress_started_at.setdefault(user_id, datetime.now(timezone.utc))

    def has_progress(self, user_id: str) -> bool:
        return user_id in self._progress

    def get_progress_started_at(self, user_id: str) -> Optional[datetime]:
        return self._progress_started_at.get(user_id)

    def set_progress_started_at(self, user_id: str, started_at: datetime) -> None:
        self._progress_started_at[user_id] = started_at

    def set_current_verse(self, user_id: str, verse_id: int) -> None:
        self._progress[user_id] = verse_id

    def update_language(self, user_id: str, language: str) -> None:
        user = self._users[user_id]
        self._users[user_id] = replace(user, language=language)

    def update_level(self, user_id: str, level: str) -> None:
        self.update_level_calls.append((user_id, level))
        user = self._users[user_id]
        self._users[user_id] = replace(user, level=level)

    def soft_delete(self, user_id: str) -> None:
        user = self._users[user_id]
        self._users[user_id] = replace(user, deleted_at=datetime.now(timezone.utc))

    def update_push_token(self, user_id: str, push_token: Optional[str]) -> None:
        self.update_push_token_calls.append((user_id, push_token))
        user = self._users[user_id]
        self._users[user_id] = replace(user, push_token=push_token)

    def list_for_streak_reminder(self) -> List[User]:
        today = datetime.now(timezone.utc).date()
        return [
            u
            for u in self._users.values()
            if u.push_token
            and u.deleted_at is None
            and (u.last_read_at is None or u.last_read_at.date() < today)
        ]


class FakePinnedVerseRepository(IPinnedVerseRepository):
    def __init__(self):
        self._pins: Dict[Tuple[str, int], PinnedVerse] = {}
        self._next_id = 1

    def pin(self, user_id: str, verse_id: int) -> PinnedVerse:
        key = (user_id, verse_id)
        if key not in self._pins:
            self._pins[key] = PinnedVerse(
                id=self._next_id,
                user_id=user_id,
                verse_id=verse_id,
                pinned_at=datetime.now(timezone.utc),
            )
            self._next_id += 1
        return self._pins[key]

    def unpin(self, user_id: str, verse_id: int) -> None:
        self._pins.pop((user_id, verse_id), None)

    def list_by_user(self, user_id: str) -> List[PinnedVerse]:
        return [p for (u, _), p in self._pins.items() if u == user_id]


class FakeJournalEntryRepository(IJournalEntryRepository):
    def __init__(self):
        self._entries: List[JournalEntry] = []
        self._next_id = 1

    def add_entry(self, user_id: str, verse_id: int, content: str) -> JournalEntry:
        entry = JournalEntry(
            id=self._next_id,
            user_id=user_id,
            verse_id=verse_id,
            content=content,
            created_at=datetime.now(timezone.utc),
        )
        self._next_id += 1
        self._entries.append(entry)
        return entry

    def list_by_user(self, user_id: str) -> List[JournalEntry]:
        return [e for e in self._entries if e.user_id == user_id]

    def delete_entry(self, user_id: str, entry_id: int) -> None:
        self._entries = [e for e in self._entries if not (e.id == entry_id and e.user_id == user_id)]


class FakeVerseExplanationRepository(IVerseExplanationRepository):
    def __init__(self):
        self._by_key: Dict[Tuple[int, str], VerseExplanation] = {}
        self._next_id = 1

    def find_by_verse_and_language(self, verse_id: int, language: str) -> Optional[VerseExplanation]:
        return self._by_key.get((verse_id, language))

    def save(self, verse_id: int, language: str, content: str) -> VerseExplanation:
        explanation = VerseExplanation(
            id=self._next_id,
            verse_id=verse_id,
            language=language,
            content=content,
            generated_at=datetime.now(timezone.utc),
        )
        self._next_id += 1
        self._by_key[(verse_id, language)] = explanation
        return explanation


class FakeVerseExplainer(IVerseExplainer):
    def __init__(self, response: str = "Explication générée."):
        self.response = response
        self.calls: List[Tuple[str, str, str]] = []

    def generate(self, reference: str, text: str, language: str) -> str:
        self.calls.append((reference, text, language))
        return self.response


class FakePushNotifier(IPushNotifier):
    def __init__(self, invalid_tokens: Optional[List[str]] = None):
        self._invalid_tokens = set(invalid_tokens or [])
        self.calls: List[Tuple[str, str, str]] = []

    def send(self, push_token: str, title: str, body: str) -> bool:
        self.calls.append((push_token, title, body))
        return push_token not in self._invalid_tokens


class FakeBookRepository(IBookRepository):
    def __init__(
        self,
        books: List[Book],
        first_verses: Optional[Dict[int, Verse]] = None,
        references: Optional[Dict[int, dict]] = None,
        verse_ranges: Optional[Dict[int, Tuple[int, int]]] = None,
    ):
        self._books = {b.id: b for b in books}
        self._first_verses = dict(first_verses or {})
        self._references = dict(references or {})
        self._verse_ranges = dict(verse_ranges or {})

    def list_books(self) -> List[Book]:
        return sorted(self._books.values(), key=lambda b: b.order_index)

    def get_by_id(self, book_id: int) -> Book:
        return self._books[book_id]

    def get_first_verse(self, book_id: int) -> Verse:
        return self._first_verses[book_id]

    def get_reference(self, chapter_id: int) -> dict:
        return self._references[chapter_id]

    def get_verse_range(self, book_id: int) -> Tuple[int, int]:
        return self._verse_ranges[book_id]
