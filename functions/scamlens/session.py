"""Signed session cookies and authenticated token encryption for Aegis."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
from cryptography.fernet import Fernet, InvalidToken

COOKIE_NAME = "aegis_sid"
_EPHEMERAL_SECRET = secrets.token_hex(32)


def _session_secret() -> bytes:
    val = os.environ.get("AEGIS_SESSION_SECRET", "").strip() or _EPHEMERAL_SECRET
    return val.encode("utf-8")


def _fernet() -> Fernet:
    raw = os.environ.get("AEGIS_TOKEN_KEY", "").strip()
    if raw:
        try:
            return Fernet(raw.encode("utf-8"))
        except Exception:
            pass
    digest = hashlib.sha256(_session_secret()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def sign_session_id(sid: str) -> str:
    sig = hmac.new(_session_secret(), sid.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{sid}.{sig}"


def verify_session_cookie(cookie_val: str | None) -> str | None:
    if not cookie_val or "." not in cookie_val:
        return None
    sid, sig = cookie_val.rsplit(".", 1)
    if not sid or not sig:
        return None
    expected = hmac.new(_session_secret(), sid.encode("utf-8"), hashlib.sha256).hexdigest()
    if hmac.compare_digest(sig, expected):
        return sid
    return None


def new_session_id() -> str:
    return secrets.token_urlsafe(24)


def encrypt_token(plain: str) -> str:
    if not plain:
        return ""
    return _fernet().encrypt(plain.encode("utf-8")).decode("utf-8")


def decrypt_token(cipher: str) -> str:
    if not cipher:
        return ""
    try:
        return _fernet().decrypt(cipher.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return ""
