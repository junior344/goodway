from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    supabase_url: str
    supabase_service_key: str
    # Valeur exacte du header Authorization que RevenueCat doit envoyer
    # (configuré dans RevenueCat Dashboard → Project Settings → Webhooks).
    # Optionnel tant que RevenueCat n'est pas configuré : le webhook refuse
    # alors toute requête (voir adapters/routers/webhook_router.py).
    revenuecat_webhook_secret: Optional[str] = None

settings = Settings()  # pyright: ignore[reportCallIssue] — champs fournis par .env à l'exécution
