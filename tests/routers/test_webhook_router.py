from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_rejects_without_matching_secret(monkeypatch):
    monkeypatch.setattr("adapters.routers.webhook_router.settings.revenuecat_webhook_secret", "the-secret")

    response = client.post(
        "/webhooks/revenuecat",
        json={"event": {"type": "INITIAL_PURCHASE", "app_user_id": "user-1"}},
        headers={"Authorization": "Bearer wrong-secret"},
    )

    assert response.status_code == 401


def test_rejects_when_secret_not_configured(monkeypatch):
    monkeypatch.setattr("adapters.routers.webhook_router.settings.revenuecat_webhook_secret", None)

    response = client.post(
        "/webhooks/revenuecat",
        json={"event": {"type": "INITIAL_PURCHASE", "app_user_id": "user-1"}},
        headers={"Authorization": "Bearer anything"},
    )

    assert response.status_code == 401


def test_accepts_matching_secret_and_updates_subscription(monkeypatch):
    monkeypatch.setattr("adapters.routers.webhook_router.settings.revenuecat_webhook_secret", "the-secret")
    mock_repo = MagicMock()
    monkeypatch.setattr("adapters.routers.webhook_router.SupabaseUserRepository", lambda: mock_repo)

    response = client.post(
        "/webhooks/revenuecat",
        json={
            "event": {
                "type": "INITIAL_PURCHASE",
                "app_user_id": "user-1",
                "expiration_at_ms": 1893456000000,
            }
        },
        headers={"Authorization": "Bearer the-secret"},
    )

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    mock_repo.update_subscription.assert_called_once()
    assert mock_repo.update_subscription.call_args[0][0] == "user-1"
    assert mock_repo.update_subscription.call_args[0][1] == "premium"
