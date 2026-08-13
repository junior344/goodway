import httpx

from domain.repositories.push_notifier import IPushNotifier

_EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"


class ExpoPushNotifier(IPushNotifier):
    def send(self, push_token: str, title: str, body: str) -> bool:
        response = httpx.post(
            _EXPO_PUSH_URL,
            json={"to": push_token, "title": title, "body": body},
            headers={"accept": "application/json", "content-type": "application/json"},
            timeout=10.0,
        )
        response.raise_for_status()
        ticket = response.json().get("data", [{}])[0]
        if ticket.get("status") == "error" and ticket.get("details", {}).get("error") == "DeviceNotRegistered":
            return False
        return True
