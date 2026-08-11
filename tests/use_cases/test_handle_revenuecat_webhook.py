from datetime import datetime, timezone

from tests.fakes import FakeUserRepository
from use_cases.handle_revenuecat_webhook import HandleRevenueCatWebhook


def test_initial_purchase_grants_premium(user_factory):
    user = user_factory(id="user-1", plan="trial")
    repo = FakeUserRepository({user.id: user})

    expiration_ms = int(datetime(2026, 9, 1, tzinfo=timezone.utc).timestamp() * 1000)
    HandleRevenueCatWebhook(user_repo=repo).execute(
        app_user_id="user-1", event_type="INITIAL_PURCHASE", expiration_at_ms=expiration_ms
    )

    updated = repo.get_by_id("user-1")
    assert updated.plan == "premium"
    assert updated.plan_expires_at == datetime(2026, 9, 1, tzinfo=timezone.utc)


def test_renewal_updates_expiration(user_factory):
    user = user_factory(id="user-1", plan="premium")
    repo = FakeUserRepository({user.id: user})

    expiration_ms = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp() * 1000)
    HandleRevenueCatWebhook(user_repo=repo).execute(
        app_user_id="user-1", event_type="RENEWAL", expiration_at_ms=expiration_ms
    )

    assert repo.update_subscription_calls == [("user-1", "premium", datetime(2026, 10, 1, tzinfo=timezone.utc))]


def test_expiration_event_is_ignored(user_factory):
    user = user_factory(id="user-1", plan="premium")
    repo = FakeUserRepository({user.id: user})

    HandleRevenueCatWebhook(user_repo=repo).execute(
        app_user_id="user-1", event_type="EXPIRATION", expiration_at_ms=None
    )

    assert repo.update_subscription_calls == []


def test_missing_app_user_id_is_ignored(user_factory):
    user = user_factory(id="user-1", plan="trial")
    repo = FakeUserRepository({user.id: user})

    HandleRevenueCatWebhook(user_repo=repo).execute(
        app_user_id="", event_type="INITIAL_PURCHASE", expiration_at_ms=None
    )

    assert repo.update_subscription_calls == []
