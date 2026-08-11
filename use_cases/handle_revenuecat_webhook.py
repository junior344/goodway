from datetime import datetime, timezone
from typing import Optional

from domain.repositories.user_repository import IUserRepository

# Types d'événements RevenueCat qui accordent/prolongent l'accès premium.
# https://www.revenuecat.com/docs/integrations/webhooks/event-types-and-fields
PREMIUM_EVENT_TYPES = {
    "INITIAL_PURCHASE",
    "RENEWAL",
    "PRODUCT_CHANGE",
    "UNCANCELLATION",
    "NON_RENEWING_PURCHASE",
}


class HandleRevenueCatWebhook:
    def __init__(self, user_repo: IUserRepository):
        self.user_repo = user_repo

    def execute(self, app_user_id: str, event_type: str, expiration_at_ms: Optional[int]) -> None:
        if not app_user_id or event_type not in PREMIUM_EVENT_TYPES:
            # EXPIRATION/CANCELLATION : rien à faire — CheckPlan compare déjà
            # plan_expires_at à la date du jour, l'accès se coupe tout seul
            # dès que la date est dépassée, pas besoin de repasser plan="free".
            return

        expires_at = (
            datetime.fromtimestamp(expiration_at_ms / 1000, tz=timezone.utc)
            if expiration_at_ms is not None
            else None
        )
        self.user_repo.update_subscription(app_user_id, "premium", expires_at)
