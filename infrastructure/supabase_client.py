import time
from typing import Callable, TypeVar

from postgrest.exceptions import APIError
from supabase import create_client, Client
from infrastructure.settings import settings

T = TypeVar("T")


def get_supabase() -> Client:
    return create_client(settings.supabase_url, settings.supabase_service_key)


def execute_with_retry(query_fn: Callable[[], T], retries: int = 2, delay_seconds: float = 0.6) -> T:
    """Reessaie en cas de PGRST303 ("JWT issued at future") — erreur
    transitoire cote infrastructure Supabase (desync d'horloge entre replicas
    PostgREST qui valident la cle service_role), jamais liee a nos donnees ou
    notre code. Toujours resolue en quelques secondes (observe en prod : un
    simple retry, ou fermer/rouvrir l'app, suffit) — inutile de faire remonter
    un 500 au client pour ca."""
    last_error: APIError | None = None
    for attempt in range(retries + 1):
        try:
            return query_fn()
        except APIError as exc:
            if exc.code != "PGRST303":
                raise
            last_error = exc
            if attempt < retries:
                time.sleep(delay_seconds)
    assert last_error is not None
    raise last_error
