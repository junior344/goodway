from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_rejects_without_matching_secret(monkeypatch):
    monkeypatch.setattr("adapters.routers.notifications_router.settings.internal_notifications_secret", "the-secret")

    response = client.post(
        "/notifications/streak-reminders?variant=morning",
        headers={"Authorization": "Bearer wrong-secret"},
    )

    assert response.status_code == 401


def test_rejects_when_secret_not_configured(monkeypatch):
    monkeypatch.setattr("adapters.routers.notifications_router.settings.internal_notifications_secret", None)

    response = client.post(
        "/notifications/streak-reminders?variant=morning",
        headers={"Authorization": "Bearer anything"},
    )

    assert response.status_code == 401


def test_rejects_unknown_variant():
    response = client.post(
        "/notifications/streak-reminders?variant=noon",
        headers={"Authorization": "Bearer anything"},
    )

    assert response.status_code == 422


def test_accepts_matching_secret_and_returns_sent_count(monkeypatch):
    monkeypatch.setattr("adapters.routers.notifications_router.settings.internal_notifications_secret", "the-secret")
    mock_repo = MagicMock()
    mock_repo.list_for_streak_reminder.return_value = []
    monkeypatch.setattr("adapters.routers.notifications_router.SupabaseUserRepository", lambda: mock_repo)

    response = client.post(
        "/notifications/streak-reminders?variant=evening",
        headers={"Authorization": "Bearer the-secret"},
    )

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "sent": 0}
