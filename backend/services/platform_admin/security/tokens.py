from __future__ import annotations

import hashlib
import os
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

import jwt
from dotenv import load_dotenv

_ALGORITHM = "HS256"
_ISSUER = "vinnuos-platform-admin"
_KEY_LOCK = Lock()


class TokenConfigurationError(RuntimeError):
    pass


def _signing_key() -> str:
    load_dotenv()
    key = os.getenv("JWT_SECRET_KEY", "").strip()
    if len(key) >= 32:
        return key

    # A blank or placeholder-length local setting falls back to the persistent key.
    key_path = Path(__file__).resolve().parents[3] / ".jwt_signing_key"
    with _KEY_LOCK:
        if key_path.exists():
            key = key_path.read_text(encoding="ascii").strip()
        else:
            candidate = secrets.token_urlsafe(48)
            try:
                with key_path.open("x", encoding="ascii") as key_file:
                    key_file.write(candidate)
                    key_file.flush()
                    os.fsync(key_file.fileno())
                key = candidate
            except FileExistsError:
                # Another worker may have created the file concurrently.
                for _ in range(40):
                    key = key_path.read_text(encoding="ascii").strip()
                    if key:
                        break
                    time.sleep(0.025)

    if len(key) < 32:
        for _ in range(40):
            if key_path.exists():
                key = key_path.read_text(encoding="ascii").strip()
                if key:
                    break
            time.sleep(0.025)
    if len(key) < 32:
        raise TokenConfigurationError(
            "The persisted JWT signing key is missing or invalid"
        )
    os.environ["JWT_SECRET_KEY"] = key
    return key


def create_access_token(
    *, user_id: str, session_id: str, expires_at: datetime
) -> str:
    issued_at = datetime.now(timezone.utc)
    claims = {
        "iss": _ISSUER,
        "sub": user_id,
        "sid": session_id,
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    return jwt.encode(claims, _signing_key(), algorithm=_ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    try:
        claims = jwt.decode(
            token,
            _signing_key(),
            algorithms=[_ALGORITHM],
            issuer=_ISSUER,
            options={"require": ["iss", "sub", "sid", "iat", "exp"]},
        )
    except TokenConfigurationError:
        raise
    except jwt.InvalidTokenError:
        return None
    if not isinstance(claims.get("sub"), str) or not isinstance(claims.get("sid"), str):
        return None
    return claims


def hash_access_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
