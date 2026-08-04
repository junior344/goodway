from datetime import datetime, timedelta, timezone

import pytest

from domain.entities.user import User
from domain.entities.verse import Verse
from infrastructure.settings import settings


@pytest.fixture(autouse=True)
def _fixed_jwt_secret(monkeypatch):
    monkeypatch.setattr(settings, "supabase_jwt_secret", "test-secret-key-for-unit-tests-only")


def make_user(**overrides) -> User:
    defaults = dict(
        id="user-1",
        email="user@example.com",
        name="Jean Dupont",
        avatar_url=None,
        language="fr",
        plan="trial",
        trial_started_at=datetime.now(timezone.utc) - timedelta(days=1),
        plan_expires_at=None,
        current_streak=0,
        longest_streak=0,
        last_read_at=None,
        created_at=datetime.now(timezone.utc),
        deleted_at=None,
    )
    defaults.update(overrides)
    return User(**defaults)


def make_verse(**overrides) -> Verse:
    defaults = dict(
        id=1,
        chapter_id=1,
        number=1,
        text_fr="Au commencement...",
        text_en="In the beginning...",
        global_order=1,
    )
    defaults.update(overrides)
    return Verse(**defaults)


@pytest.fixture
def user_factory():
    return make_user


@pytest.fixture
def verse_factory():
    return make_verse
