from tests.fakes import FakeUserRepository
from use_cases.delete_account import DeleteAccount


def test_soft_deletes_user(user_factory):
    user = user_factory(deleted_at=None)
    repo = FakeUserRepository({user.id: user})

    DeleteAccount(user_repo=repo).execute(user.id)

    assert repo.get_by_id(user.id).deleted_at is not None
