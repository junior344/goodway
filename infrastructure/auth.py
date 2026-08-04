from typing import Any, Dict

import jwt
from fastapi import Depends, Header, HTTPException, status

from infrastructure.settings import settings


def decode_supabase_jwt(token: str) -> Dict[str, Any]:
    try:
        return jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide ou expiré",
        ) from exc


def get_current_token_payload(authorization: str = Header(...)) -> Dict[str, Any]:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="En-tête Authorization invalide, format attendu: Bearer <token>",
        )
    return decode_supabase_jwt(token)


def get_current_user_id(payload: Dict[str, Any] = Depends(get_current_token_payload)) -> str:
    user_id = payload.get("sub")
    if not isinstance(user_id, str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide: sub manquant",
        )
    return user_id
