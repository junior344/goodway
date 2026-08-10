from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from domain.entities.book import Book
from domain.entities.user import User
from domain.entities.verse import Verse
from infrastructure import auth as auth_module
from tests.jwt_test_utils import TEST_PUBLIC_KEY


@pytest.fixture(autouse=True)
def _fake_jwks(monkeypatch):
    monkeypatch.setattr(
        auth_module._jwks_client,
        "get_signing_key_from_jwt",
        lambda token: SimpleNamespace(key=TEST_PUBLIC_KEY),
    )


def make_user(**overrides) -> User:
    defaults = dict(
        id="user-1",
        email="user@example.com",
        name="Jean Dupont",
        avatar_url=None,
        language="fr",
        level=None,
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


def make_book(**overrides) -> Book:
    defaults = dict(
        id=1,
        name_fr="Genèse",
        name_en="Genesis",
        testament="old",
        order_index=1,
    )
    defaults.update(overrides)
    return Book(**defaults)


@pytest.fixture
def verse_factory():
    return make_verse


@pytest.fixture
def book_factory():
    return make_book
