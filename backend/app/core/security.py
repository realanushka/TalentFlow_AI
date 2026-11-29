"""Verifies Supabase access tokens (JWTs) against the project's public JWKS keys."""

import asyncio
import uuid
from dataclasses import dataclass
from typing import Any

import jwt
from jwt import PyJWKClient

from app.core.config import settings
from app.core.errors import AppError, Unauthorized

ALLOWED_ALGORITHMS = ["ES256", "RS256"]
AUDIENCE = "authenticated"


class AuthNotConfigured(AppError):
    status, code, title = 500, "auth_not_configured", "Authentication is not configured"


@dataclass(frozen=True)
class AuthUser:
    id: uuid.UUID
    email: str


_jwks_client: PyJWKClient | None = None


def _get_jwks_client() -> PyJWKClient:
    global _jwks_client
    if _jwks_client is None:
        if not settings.SUPABASE_JWKS_URL:
            raise AuthNotConfigured("SUPABASE_JWKS_URL is not set")
        # Keys are cached in memory; a new `kid` triggers one refetch.
        _jwks_client = PyJWKClient(settings.SUPABASE_JWKS_URL, cache_keys=True, lifespan=3600)
    return _jwks_client


def get_signing_key(token: str) -> Any:
    """Return the public key that signed `token`. Replaced in tests."""
    return _get_jwks_client().get_signing_key_from_jwt(token).key


async def verify_token(token: str) -> AuthUser:
    issuer = settings.supabase_issuer
    if not issuer:
        raise AuthNotConfigured("SUPABASE_URL is not set")
    try:
        # The JWKS lookup may do network I/O, so keep it off the event loop.
        key = await asyncio.to_thread(get_signing_key, token)
        claims = jwt.decode(
            token,
            key,
            algorithms=ALLOWED_ALGORITHMS,
            audience=AUDIENCE,
            issuer=issuer,
            options={"require": ["exp", "sub", "aud", "iss"]},
        )
    except AuthNotConfigured:
        raise
    except jwt.ExpiredSignatureError as exc:
        raise Unauthorized("Token has expired", code="token_expired") from exc
    except (jwt.PyJWTError, ValueError) as exc:
        raise Unauthorized("Invalid token", code="invalid_token") from exc

    email = claims.get("email")
    try:
        user_id = uuid.UUID(str(claims["sub"]))
    except ValueError as exc:
        raise Unauthorized("Invalid token subject", code="invalid_token") from exc
    if not email:
        raise Unauthorized("Token has no email", code="invalid_token")
    return AuthUser(id=user_id, email=str(email).lower())
