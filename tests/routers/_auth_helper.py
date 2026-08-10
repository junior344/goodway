from tests.jwt_test_utils import make_token


def auth_headers(sub="user-1", **claims):
    return {"Authorization": f"Bearer {make_token(sub, **claims)}"}
