from datetime import datetime, timedelta, timezone

import jwt

from infrastructure.settings import settings


def make_token(sub="user-1", **claims):
    payload = {
        "sub": sub,
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    payload.update(claims)
    return jwt.encode(payload, settings.supabase_jwt_secret, algorithm="HS256")


def auth_headers(sub="user-1", **claims):
    return {"Authorization": f"Bearer {make_token(sub, **claims)}"}
