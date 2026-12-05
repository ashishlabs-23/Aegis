"""Aegis web server: paste a message or call description, get a scam intervention (EN + Tamil)."""
from __future__ import annotations

import json
import os
import secrets
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StrictStr

from . import db, firestore_store, gmail, llm, prescreen, session

try:
    from .prompts import VERDICT_SYSTEM
except ImportError:  # prompts.py owned by another worker
    VERDICT_SYSTEM = (
        "You are ScamLens, a scam-detection assistant. Analyze the message and "
        "reply with ONLY a JSON object: {\"verdict\": \"SAFE\"|\"SUSPICIOUS\"|\"SCAM\", "
        "\"confidence\": 0-100, "
        "\"red_flags\": [{\"phrase\": \"exact suspicious phrase\", \"category\": \"short string\", \"why\": \"one-line reason\"}], "
        "\"trick_en\": \"2-3 sentence plain-English explanation of the trick\", "
        "\"trick_ta\": \"the same explanation in simple Tamil (2-3 sentences)\", "
        "\"checklist\": [\"safety tips as short strings\"]}. "
        "Be careful and evidence-based: label SCAM only when clear scam signals "
        "exist (payment demands, OTP/bank detail requests, phishing links, "
        "impersonation, urgency + secrecy).")

BASE = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("SCAMLENS_DATA", BASE / "data"))
DB = DATA / "scamlens.db"
WEB = BASE / "web"

app = FastAPI(title="Aegis")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://aegis-hustle.web.app",
        "https://aegis-hustle.firebaseapp.com",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

_OAUTH_STATES: dict[str, tuple[str, float]] = {}

def _serve_ui() -> bool:
    return os.environ.get("AEGIS_SERVE_UI", "1") == "1"


if WEB.exists() and _serve_ui():
    app.mount("/static", StaticFiles(directory=WEB), name="static")


@app.get("/style.css")
def stylesheet():
    if not _serve_ui():
        raise HTTPException(404, "Frontend is hosted separately.")
    return FileResponse(WEB / "style.css")


@app.get("/app.js")
def script():
    if not _serve_ui():
        raise HTTPException(404, "Frontend is hosted separately.")
    return FileResponse(WEB / "app.js")

MAX_TEXT = 8000
VALID_VERDICTS = {"SAFE", "SUSPICIOUS", "SCAM"}


class ScanRequest(BaseModel):
    text: StrictStr


# ------------------------------------------------------------------ pages
@app.get("/")
def home():
    index = WEB / "index.html"
    if _serve_ui() and index.exists():
        return FileResponse(index)
    return JSONResponse({
        "service": "Aegis API",
        "status": "ok",
        "frontend": "https://aegis-hustle.web.app",
        "endpoints": ["/api/status", "/api/scan", "/api/scans", "/api/card/{id}"],
    })


# ------------------------------------------------------------------ helpers
def _parse_model_json(raw: str) -> dict:
    """Extract and validate the verdict JSON from model output."""
    start = raw.find("{")
    end = raw.rfind("}") + 1
    if start < 0 or end <= start:
        raise ValueError("no JSON object in model output")
    obj = json.loads(raw[start:end])

    verdict = str(obj.get("verdict", "")).strip().upper()
    if verdict not in VALID_VERDICTS:
        raise ValueError(f"bad verdict: {verdict!r}")
    try:
        confidence = float(obj.get("confidence", 0))
    except (TypeError, ValueError):
        raise ValueError("bad confidence")
    confidence = max(0.0, min(100.0, confidence))

    flags = []
    raw_flags = obj.get("red_flags") or []
    if isinstance(raw_flags, list):
        for f in raw_flags:
            if not isinstance(f, dict):
                continue
            phrase = str(f.get("phrase", "")).strip()
            if not phrase:
                continue
            flags.append({"phrase": phrase[:200],
                          "category": str(f.get("category", ""))[:60],
                          "why": str(f.get("why", ""))[:300]})

    checklist = [str(c)[:300] for c in (obj.get("checklist") or [])
                 if str(c).strip()][:10]
    return {"verdict": verdict, "confidence": round(confidence, 1),
            "red_flags": flags,
            "trick_en": str(obj.get("trick_en", "")).strip()[:2000],
            "trick_ta": str(obj.get("trick_ta", "")).strip()[:2000],
            "checklist": checklist}


_JSON_FMT = {"type": "json_object"}


def _verdict_for(text: str) -> dict:
    hits = prescreen.prescreen(text)
    hooks = prescreen.extract_hooks(hits)
    hit_lines = [f"- {h['kind']}/{h['category']}: {h['match']}" for h in hits]
    safe_text = prescreen.redact_secrets(text)
    user_msg = (
        "Analyze this message for scam indicators:\n\n"
        f"{safe_text}\n\n"
        "Deterministic pre-screen hits:\n"
        + ("\n".join(hit_lines) if hit_lines else "(none)"))
    try:
        raw = llm.complete(
            [{"role": "system", "content": VERDICT_SYSTEM},
             {"role": "user", "content": user_msg}],
            temperature=0.2, max_tokens=8192, timeout=300.0,
            response_format=_JSON_FMT)
        try:
            result = _parse_model_json(raw)
        except ValueError:
            # reasoning leak: nudge once for JSON-only output
            raw = llm.complete(
                [{"role": "system", "content": VERDICT_SYSTEM},
                 {"role": "user", "content": user_msg + "\n\nReply with ONLY the JSON object, no other text."}],
                temperature=0.1, max_tokens=8192, timeout=300.0,
                response_format=_JSON_FMT)
            result = _parse_model_json(raw)
        result["mode"] = "llm"
        result["hooks_detected"] = hooks
        # P0.8 / P0.13: keep only verbatim quotes that actually appear in input text
        text_lower = text.lower()
        result["red_flags"] = [
            f for f in result["red_flags"]
            if f.get("phrase") and f["phrase"].lower() in text_lower
        ]
        if not result["checklist"]:
            result["checklist"] = list(prescreen.CHECKLIST)
        # Tamil explanation is a deterministic template (the LLM cannot
        # reliably generate Tamil-script prose); English is AI-generated.
        result["trick_ta"] = prescreen.template_ta(
            result["verdict"], bool(result["red_flags"]))
        return result
    except Exception:  # LLM down / bad output -> deterministic fallback
        return prescreen.rules_verdict(text, hits)


def _get_or_create_owner(request: Request, response: Response) -> str:
    raw = request.cookies.get(session.COOKIE_NAME)
    sid = session.verify_session_cookie(raw)
    if sid:
        return sid
    sid = session.new_session_id()
    is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(
        key=session.COOKIE_NAME,
        value=session.sign_session_id(sid),
        httponly=True,
        samesite="none" if is_https else "lax",
        secure=is_https,
        max_age=60 * 60 * 24 * 7,
    )
    return sid


def _require_owner_or_new(request: Request) -> str:
    raw = request.cookies.get(session.COOKIE_NAME)
    sid = session.verify_session_cookie(raw)
    return sid or ""


def _gmail_connected(owner_id: str) -> bool:
    if not owner_id:
        return False
    conn = db.connect(DB)
    try:
        row = conn.execute(
            "SELECT encrypted_access_token, encrypted_refresh_token FROM gmail_tokens WHERE owner_id=?",
            (owner_id,),
        ).fetchone()
    finally:
        conn.close()
    return bool(row and (row["encrypted_access_token"] or row["encrypted_refresh_token"]))


def _gmail_access_token(owner_id: str) -> str:
    conn = db.connect(DB)
    try:
        row = conn.execute(
            "SELECT encrypted_access_token, encrypted_refresh_token, expires_at FROM gmail_tokens WHERE owner_id=?",
            (owner_id,),
        ).fetchone()
    finally:
        conn.close()
    if not row:
        raise HTTPException(401, "Gmail is not connected.")
    access = session.decrypt_token(row["encrypted_access_token"])
    refresh = session.decrypt_token(row["encrypted_refresh_token"])
    if access and float(row["expires_at"] or 0) > time.time() + 30:
        return access
    if not refresh:
        if access:
            return access
        raise HTTPException(401, "Gmail session expired. Please reconnect.")
    refreshed = gmail.refresh_access_token(refresh)
    new_access = str(refreshed.get("access_token", ""))
    if not new_access:
        raise HTTPException(401, "Could not refresh Gmail token.")
    exp = time.time() + float(refreshed.get("expires_in", 3600))
    conn = db.connect(DB)
    try:
        conn.execute(
            "UPDATE gmail_tokens SET encrypted_access_token=?, expires_at=?, updated_at=? WHERE owner_id=?",
            (session.encrypt_token(new_access), exp, db.now(), owner_id),
        )
        conn.commit()
    finally:
        conn.close()
    return new_access


# ------------------------------------------------------------------ API
@app.get("/api/status")
def status(request: Request, response: Response):
    owner_id = _get_or_create_owner(request, response)
    llm_ok = llm.configured()
    store = "sqlite"
    store_error = None
    if firestore_store.enabled():
        try:
            scans = firestore_store.count_scans(owner_id=owner_id)
            store = "firestore"
        except Exception as exc:
            store_error = type(exc).__name__
            scans = None
    else:
        scans = None
    if scans is None:
        conn = db.connect(DB)
        try:
            scans = conn.execute(
                "SELECT COUNT(*) FROM scans WHERE owner_id=?", (owner_id,)
            ).fetchone()[0]
        finally:
            conn.close()
    resp = {
        "scans": scans,
        "llm": llm_ok,
        "llm_configured": llm_ok,
        "mode_default": "llm_with_rules_fallback" if llm_ok else "rules_only",
        "backend": llm.backend_label(),
        "store": store,
        "gmail_configured": gmail.configured(),
        "gmail_connected": _gmail_connected(owner_id),
    }
    if store_error:
        resp["store_error"] = store_error
    return resp


@app.post("/api/scan")
def scan(body: ScanRequest, request: Request, response: Response):
    owner_id = _get_or_create_owner(request, response)
    text = body.text.strip()
    if not text:
        raise HTTPException(400, "Empty text.")
    if len(text) > MAX_TEXT:
        raise HTTPException(
            413,
            f"Input exceeds maximum length of {MAX_TEXT} characters (got {len(text)}).",
        )
    result = _verdict_for(text)
    if firestore_store.enabled():
        try:
            scan_id = firestore_store.save_scan(text, result, owner_id=owner_id, source="manual")
            return {"id": scan_id, **result}
        except Exception:
            raise HTTPException(503, "Cloud storage unavailable; scan not saved.")
    conn = db.connect(DB)
    try:
        cur = conn.execute(
            "INSERT INTO scans (owner_id, text, verdict, confidence, red_flags, trick_en,"
            " trick_ta, checklist, mode, source, created_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (owner_id, text, result["verdict"], result["confidence"],
             json.dumps(result["red_flags"], ensure_ascii=False),
             result["trick_en"], result["trick_ta"],
             json.dumps(result["checklist"], ensure_ascii=False),
             result["mode"], "manual", db.now()))
        conn.commit()
        scan_id = cur.lastrowid
    finally:
        conn.close()
    return {"id": scan_id, **result}


@app.get("/api/scans")
def scans(request: Request, response: Response):
    owner_id = _get_or_create_owner(request, response)
    if firestore_store.enabled():
        try:
            return firestore_store.list_scans(limit=50, owner_id=owner_id)
        except Exception:
            raise HTTPException(503, "Cloud storage unavailable.")
    conn = db.connect(DB)
    try:
        rows = conn.execute(
            "SELECT id, verdict, confidence, text, source, created_at FROM scans"
            " WHERE owner_id=? ORDER BY created_at DESC LIMIT 50",
            (owner_id,),
        ).fetchall()
    finally:
        conn.close()
    return [{"id": r["id"], "verdict": r["verdict"],
             "confidence": r["confidence"],
             "excerpt": r["text"][:120],
             "source": r["source"],
             "created_at": r["created_at"]}
            for r in rows]


@app.get("/api/scans/{scan_id}")
def get_scan(scan_id: str, request: Request, response: Response):
    owner_id = _get_or_create_owner(request, response)
    if firestore_store.enabled():
        try:
            doc = firestore_store.get_scan(scan_id, owner_id=owner_id)
        except Exception:
            raise HTTPException(503, "Cloud storage unavailable.")
        if not doc:
            raise HTTPException(404, "Scan not found.")
        return doc
    try:
        sid = int(scan_id)
    except ValueError:
        raise HTTPException(404, "Scan not found.")
    conn = db.connect(DB)
    try:
        row = conn.execute(
            "SELECT * FROM scans WHERE id=? AND owner_id=?", (sid, owner_id)
        ).fetchone()
    finally:
        conn.close()
    if not row:
        raise HTTPException(404, "Scan not found.")
    return {"id": row["id"], "text": row["text"], "verdict": row["verdict"],
            "confidence": row["confidence"],
            "red_flags": json.loads(row["red_flags"]),
            "trick_en": row["trick_en"], "trick_ta": row["trick_ta"],
            "checklist": json.loads(row["checklist"]),
            "mode": row["mode"], "source": row["source"],
            "created_at": row["created_at"]}


@app.delete("/api/scans")
def clear_scans(request: Request, response: Response):
    owner_id = _get_or_create_owner(request, response)
    if firestore_store.enabled():
        try:
            firestore_store.clear_scans(owner_id=owner_id)
            return {"ok": True}
        except Exception:
            raise HTTPException(503, "Cloud storage unavailable.")
    conn = db.connect(DB)
    try:
        conn.execute("DELETE FROM scans WHERE owner_id=?", (owner_id,))
        conn.commit()
    finally:
        conn.close()
    return {"ok": True}


@app.delete("/api/scans/{scan_id}")
def delete_scan(scan_id: str, request: Request, response: Response):
    owner_id = _get_or_create_owner(request, response)
    if firestore_store.enabled():
        try:
            deleted = firestore_store.delete_scan(scan_id, owner_id=owner_id)
        except Exception:
            raise HTTPException(503, "Cloud storage unavailable.")
        if not deleted:
            raise HTTPException(404, "Scan not found.")
        return {"ok": True}
    try:
        sid = int(scan_id)
    except ValueError:
        raise HTTPException(404, "Scan not found.")
    conn = db.connect(DB)
    try:
        cur = conn.execute("DELETE FROM scans WHERE id=? AND owner_id=?", (sid, owner_id))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(404, "Scan not found.")
    finally:
        conn.close()
    return {"ok": True}


@app.get("/api/card/{scan_id}")
def card(scan_id: str, request: Request, response: Response):
    owner_id = _get_or_create_owner(request, response)
    row = None
    if firestore_store.enabled():
        try:
            row = firestore_store.get_scan(scan_id, owner_id=owner_id)
        except Exception:
            row = None
    if row is None:
        try:
            sid = int(scan_id)
        except ValueError:
            raise HTTPException(404, "Scan not found.")
        conn = db.connect(DB)
        try:
            db_row = conn.execute(
                "SELECT verdict, confidence, red_flags, created_at FROM scans"
                " WHERE id=? AND owner_id=?", (sid, owner_id)).fetchone()
        finally:
            conn.close()
        if not db_row:
            raise HTTPException(404, "Scan not found.")
        flags = json.loads(db_row["red_flags"])
        verdict = db_row["verdict"]
    else:
        flags = row.get("red_flags", [])
        verdict = row["verdict"]
    verdict_labels = {
        "SCAM": "HIGH RISK — Do not act on this request",
        "SUSPICIOUS": "PAUSE — Verify independently before acting",
        "SAFE": "No clear warning signs found (not a safety guarantee)",
    }
    label = verdict_labels.get(verdict, verdict)
    lines = [
        f"Aegis advisory ({verdict}): {label}",
    ]
    if flags:
        lines.append("Warning signs found:")
        for f in flags[:8]:
            lines.append(f"  - \"{f['phrase']}\" [{f['category']}]")
    lines.append("")
    lines.append("Advisory: This is an automated screening, not legal or "
                 "financial advice. Verify suspicious messages through official "
                 "channels before acting. Never share OTPs, PINs, or bank details. "
                 "If money was sent, call 1930 or report at cybercrime.gov.in.")
    return PlainTextResponse("\n".join(lines))


# ------------------------------------------------------------------ Gmail (Phase 1: read-only, user-selected)
@app.get("/api/gmail/connect")
def gmail_connect(request: Request, response: Response):
    if not gmail.configured():
        raise HTTPException(503, "Gmail OAuth is not configured on this server.")
    owner_id = _get_or_create_owner(request, response)
    state = secrets.token_urlsafe(24)
    _OAUTH_STATES[state] = (owner_id, time.time() + 600)
    return {"auth_url": gmail.build_auth_url(state)}


@app.get("/api/gmail/callback")
def gmail_callback(code: str = "", state: str = "", error: str = ""):
    frontend_url = os.environ.get("AEGIS_FRONTEND_URL", "https://aegis-hustle.web.app").rstrip("/")
    if error:
        return RedirectResponse(f"{frontend_url}/?tab=scan&gmail_error={error}")
    entry = _OAUTH_STATES.pop(state, None)
    if not entry or entry[1] < time.time() or not code:
        raise HTTPException(400, "Invalid or expired OAuth state.")
    owner_id = entry[0]
    tokens = gmail.exchange_code(code)
    access = str(tokens.get("access_token", ""))
    refresh = str(tokens.get("refresh_token", ""))
    exp = time.time() + float(tokens.get("expires_in", 3600))
    conn = db.connect(DB)
    try:
        conn.execute(
            "INSERT INTO gmail_tokens (owner_id, encrypted_refresh_token, encrypted_access_token, expires_at, updated_at)"
            " VALUES (?,?,?,?,?)"
            " ON CONFLICT(owner_id) DO UPDATE SET"
            " encrypted_refresh_token=CASE WHEN excluded.encrypted_refresh_token!='' THEN excluded.encrypted_refresh_token ELSE gmail_tokens.encrypted_refresh_token END,"
            " encrypted_access_token=excluded.encrypted_access_token,"
            " expires_at=excluded.expires_at, updated_at=excluded.updated_at",
            (owner_id, session.encrypt_token(refresh), session.encrypt_token(access), exp, db.now()),
        )
        conn.commit()
    finally:
        conn.close()
    return RedirectResponse(f"{frontend_url}/?tab=scan&gmail=connected")


@app.get("/api/gmail/messages")
def gmail_messages(request: Request, response: Response):
    owner_id = _get_or_create_owner(request, response)
    access = _gmail_access_token(owner_id)
    try:
        return {"messages": gmail.list_messages(access, max_results=12)}
    except Exception:
        raise HTTPException(502, "Could not fetch Gmail message list.")


@app.post("/api/gmail/messages/{message_id}/scan")
def gmail_scan_message(message_id: str, request: Request, response: Response):
    owner_id = _get_or_create_owner(request, response)
    access = _gmail_access_token(owner_id)
    try:
        parsed = gmail.fetch_message(access, message_id)
    except Exception:
        raise HTTPException(502, "Could not fetch selected Gmail message.")
    redacted_text = gmail.build_scan_payload(parsed, max_chars=MAX_TEXT)
    if not redacted_text:
        raise HTTPException(400, "Selected email has no readable text.")
    result = _verdict_for(redacted_text)
    # Merge Gmail-specific header cues without replacing existing flags
    cues = parsed.get("header_cues") or []
    if cues:
        result["red_flags"] = cues + list(result.get("red_flags") or [])
        if result["verdict"] == "SAFE":
            result["verdict"] = "SUSPICIOUS"
    # Store only a short redacted summary (no raw email body stored permanently)
    summary_text = f"[Gmail] Subject: {parsed.get('subject', '')[:100]} | From: {parsed.get('from', '')[:80]}"
    if firestore_store.enabled():
        try:
            scan_id = firestore_store.save_scan(summary_text, result, owner_id=owner_id, source="gmail")
            return {"id": scan_id, **result}
        except Exception:
            raise HTTPException(503, "Cloud storage unavailable; scan not saved.")
    conn = db.connect(DB)
    try:
        cur = conn.execute(
            "INSERT INTO scans (owner_id, text, verdict, confidence, red_flags, trick_en,"
            " trick_ta, checklist, mode, source, created_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (owner_id, summary_text, result["verdict"], result["confidence"],
             json.dumps(result["red_flags"], ensure_ascii=False),
             result["trick_en"], result["trick_ta"],
             json.dumps(result["checklist"], ensure_ascii=False),
             result["mode"], "gmail", db.now()))
        conn.commit()
        scan_id = cur.lastrowid
    finally:
        conn.close()
    return {"id": scan_id, **result}


@app.post("/api/gmail/disconnect")
def gmail_disconnect(request: Request, response: Response):
    owner_id = _get_or_create_owner(request, response)
    conn = db.connect(DB)
    try:
        row = conn.execute(
            "SELECT encrypted_access_token, encrypted_refresh_token FROM gmail_tokens WHERE owner_id=?",
            (owner_id,),
        ).fetchone()
        if row:
            gmail.revoke_token(session.decrypt_token(row["encrypted_refresh_token"]) or session.decrypt_token(row["encrypted_access_token"]))
        conn.execute("DELETE FROM gmail_tokens WHERE owner_id=?", (owner_id,))
        conn.execute("DELETE FROM scans WHERE owner_id=? AND source='gmail'", (owner_id,))
        conn.commit()
    finally:
        conn.close()
    if firestore_store.enabled():
        try:
            firestore_store.clear_scans(owner_id=owner_id, source="gmail")
        except Exception:
            pass
    return {"ok": True, "disconnected": True}
