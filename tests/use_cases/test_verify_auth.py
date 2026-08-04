from tests.fakes import FakeUserRepository
from use_cases.verify_auth import VerifyAuth


def test_returns_existing_user_without_creating(user_factory):
    user = user_factory(id="user-1")
    repo = FakeUserRepository({user.id: user})

    result = VerifyAuth(repo).execute(
        user_id="user-1", email="other@example.com", name="Other", avatar_url=None,
    )

    assert result is user
    assert repo.created_calls == []


def test_creates_user_on_first_verify():
    repo = FakeUserRepository()

    result = VerifyAuth(repo).execute(
        user_id="user-1", email="new@example.com", name="Jean", avatar_url="http://img",
    )

    assert result.id == "user-1"
    assert result.email == "new@example.com"
    assert result.plan == "trial"
    assert repo.created_calls == [{
        "user_id": "user-1",
        "email": "new@example.com",
        "name": "Jean",
        "avatar_url": "http://img",
        "language": "en",
    }]
