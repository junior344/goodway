import pytest

from tests.fakes import FakeUserRepository
from use_cases.update_language import UpdateLanguage


def test_updates_language(user_factory):
    user = user_factory(language="fr")
    repo = FakeUserRepository({user.id: user})

    result = UpdateLanguage(user_repo=repo).execute(user.id, "en")

    assert result.language == "en"
    assert repo.get_by_id(user.id).language == "en"


def test_rejects_invalid_language(user_factory):
    user = user_factory(language="fr")
    repo = FakeUserRepository({user.id: user})

    with pytest.raises(ValueError):
        UpdateLanguage(user_repo=repo).execute(user.id, "de")

    assert repo.get_by_id(user.id).language == "fr"
