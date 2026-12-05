"""Read-only Gmail OAuth and single-message extraction for Aegis.

Scope: https://www.googleapis.com/auth/gmail.readonly
Never modifies, deletes, forwards, replies to, or labels emails.
"""
from __future__ import annotations

import base64
import email.utils
import html
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from . import prescreen

GMAIL_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
REVOKE_ENDPOINT = "https://oauth2.googleapis.com/revoke"
GMAIL_API = "https://gmail.googleapis.com/gmail/v1/users/me"


def client_id() -> str:
    return os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "").strip()


def client_secret() -> str:
    return os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()


def redirect_uri() -> str:
    return os.environ.get(
        "GMAIL_REDIRECT_URI",
        "http://127.0.0.1:8000/api/gmail/callback",
    ).strip()


def configured() -> bool:
    return bool(client_id() and client_secret())


def build_auth_url(state: str, redir: str | None = None) -> str:
    params = {
        "client_id": client_id(),
        "redirect_uri": redir or redirect_uri(),
        "response_type": "code",
        "scope": GMAIL_SCOPE,
        "access_type": "offline",
        "include_granted_scopes": "true",
        "prompt": "consent",
        "state": state,
    }
    return f"{AUTH_ENDPOINT}?{urllib.parse.urlencode(params)}"


def _post_form(url: str, data: dict[str, str]) -> dict[str, Any]:
    encoded = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=encoded,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_json(url: str, access_token: str) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {access_token}"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def exchange_code(code: str, redir: str | None = None) -> dict[str, Any]:
    return _post_form(
        TOKEN_ENDPOINT,
        {
            "code": code,
            "client_id": client_id(),
            "client_secret": client_secret(),
            "redirect_uri": redir or redirect_uri(),
            "grant_type": "authorization_code",
        },
    )


def refresh_access_token(refresh_token: str) -> dict[str, Any]:
    return _post_form(
        TOKEN_ENDPOINT,
        {
            "refresh_token": refresh_token,
            "client_id": client_id(),
            "client_secret": client_secret(),
            "grant_type": "refresh_token",
        },
    )


def revoke_token(token: str) -> None:
    if not token:
        return
    try:
        _post_form(REVOKE_ENDPOINT, {"token": token})
    except Exception:
        pass


def _header_map(headers: list[dict[str, str]]) -> dict[str, str]:
    out: dict[str, str] = {}
    for h in headers or []:
        name = str(h.get("name", "")).strip().lower()
        if name and name not in out:
            out[name] = str(h.get("value", "")).strip()
    return out


def list_messages(access_token: str, max_results: int = 12) -> list[dict[str, str]]:
    """Fetch metadata only (id, subject, from, date, snippet) for user selection."""
    listing = _get_json(f"{GMAIL_API}/messages?maxResults={int(max_results)}", access_token)
    items: list[dict[str, str]] = []
    for m in listing.get("messages", [])[:max_results]:
        mid = str(m.get("id", "")).strip()
        if not mid:
            continue
        meta = _get_json(
            f"{GMAIL_API}/messages/{urllib.parse.quote(mid)}?format=metadata"
            "&metadataHeaders=Subject&metadataHeaders=From&metadataHeaders=Date",
            access_token,
        )
        hdrs = _header_map(meta.get("payload", {}).get("headers", []))
        items.append({
            "id": mid,
            "subject": (hdrs.get("subject") or "(no subject)")[:160],
            "from": (hdrs.get("from") or "(unknown sender)")[:160],
            "date": (hdrs.get("date") or "")[:64],
            "snippet": html.unescape(str(meta.get("snippet", "")))[:180],
        })
    return items


def _decode_b64(data: str) -> str:
    if not data:
        return ""
    padded = data + "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8", errors="replace")


def _extract_body(payload: dict[str, Any]) -> str:
    mime = str(payload.get("mimeType", "")).lower()
    body_data = payload.get("body", {}).get("data", "")
    if mime == "text/plain" and body_data:
        return _decode_b64(body_data)
    parts = payload.get("parts") or []
    for part in parts:
        txt = _extract_body(part)
        if txt:
            return txt
    if mime == "text/html" and body_data:
        raw_html = _decode_b64(body_data)
        stripped = re.sub(r"<[^>]+>", " ", raw_html)
        return re.sub(r"\s+", " ", html.unescape(stripped)).strip()
    if body_data:
        return _decode_b64(body_data)
    return ""


def _extract_header_cues(from_raw: str, reply_to: str) -> list[dict[str, str]]:
    """Detect advisory sender/reply-to mismatches without claiming identity proof."""
    cues: list[dict[str, str]] = []
    disp_name, from_addr = email.utils.parseaddr(from_raw)
    from_domain = from_addr.split("@", 1)[1].lower() if "@" in from_addr else ""
    disp_lower = disp_name.lower()

    if disp_name and from_domain:
        for brand in ("sbi", "hdfc", "icici", "axis", "paytm", "phonepe", "rbi", "uidai", "amazon", "flipkart", "fedex"):
            if brand in disp_lower and brand not in from_domain:
                cues.append({
                    "phrase": from_raw[:120],
                    "category": "sender mismatch",
                    "why": f"Display name mentions '{brand}', but the actual sender domain is '{from_domain}'. Verify independently.",
                })
                break

    _, reply_addr = email.utils.parseaddr(reply_to)
    reply_domain = reply_addr.split("@", 1)[1].lower() if "@" in reply_addr else ""
    if reply_addr and from_addr and reply_domain and from_domain and reply_domain != from_domain:
        cues.append({
            "phrase": reply_to[:120],
            "category": "reply-to mismatch",
            "why": f"Replies go to '{reply_domain}' instead of the sender domain '{from_domain}'.",
        })
    return cues


def fetch_message(access_token: str, message_id: str) -> dict[str, Any]:
    msg = _get_json(
        f"{GMAIL_API}/messages/{urllib.parse.quote(message_id)}?format=full",
        access_token,
    )
    payload = msg.get("payload", {})
    hdrs = _header_map(payload.get("headers", []))
    from_raw = hdrs.get("from", "")
    reply_to = hdrs.get("reply-to", "")
    subject = hdrs.get("subject", "")
    body_text = _extract_body(payload)
    header_cues = _extract_header_cues(from_raw, reply_to)
    return {
        "id": message_id,
        "subject": subject,
        "from": from_raw,
        "reply_to": reply_to,
        "body_text": body_text,
        "header_cues": header_cues,
    }


def build_scan_payload(parsed_msg: dict[str, Any], max_chars: int = 7500) -> str:
    """Create a redacted, bounded scan text from a single Gmail message."""
    lines = []
    if parsed_msg.get("subject"):
        lines.append(f"Subject: {parsed_msg['subject']}")
    if parsed_msg.get("from"):
        lines.append(f"From: {parsed_msg['from']}")
    if parsed_msg.get("reply_to"):
        lines.append(f"Reply-To: {parsed_msg['reply_to']}")
    body = parsed_msg.get("body_text") or ""
    if body:
        lines.append("")
        lines.append(body)
    combined = "\n".join(lines).strip()
    redacted = prescreen.redact_secrets(combined)
    return redacted[:max_chars]
