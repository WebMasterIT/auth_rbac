import uuid
from datetime import datetime, timezone
import jwt
from django.conf import settings


def _make(user, token_type, lifetime):
    now = datetime.now(timezone.utc)
    jti = str(uuid.uuid4())
    payload = {
        "sub": str(user.id),
        "type": token_type,
        "jti": jti,
        "iat": now,
        "exp": now + lifetime,
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return token, jti, payload["exp"]


def make_access_token(user):
    token, _, _ = _make(user, "access", settings.ACCESS_TOKEN_LIFETIME)
    return token


def make_refresh_token(user):
    token, jti, exp = _make(user, "refresh", settings.REFRESH_TOKEN_LIFETIME)
    return token, jti, exp


def issue_pair(user):
    refresh, _, _ = make_refresh_token(user)
    return {"access": make_access_token(user), "refresh": refresh}


def decode_token(token):
    return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
