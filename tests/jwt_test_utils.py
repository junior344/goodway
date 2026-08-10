from datetime import datetime, timedelta, timezone

import jwt
from cryptography.hazmat.primitives.asymmetric import ec

# Paire de clés ES256 dédiée aux tests, pour simuler la signature Supabase
# (JWKS asymétrique) sans appel réseau : infrastructure.auth._jwks_client
# est mocké (voir conftest.py) pour toujours renvoyer TEST_PUBLIC_KEY.
TEST_PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())
TEST_PUBLIC_KEY = TEST_PRIVATE_KEY.public_key()

_OTHER_PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())


def make_token(sub="user-1", exp_delta=timedelta(hours=1), bad_signature=False, **claims):
    payload = {
        "sub": sub,
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + exp_delta,
    }
    payload.update(claims)
    signing_key = _OTHER_PRIVATE_KEY if bad_signature else TEST_PRIVATE_KEY
    return jwt.encode(payload, signing_key, algorithm="ES256")
