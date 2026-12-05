"""Lightweight Firestore REST persistence adapter for Aegis.

Activated when GOOGLE_APPLICATION_CREDENTIALS is set (or AEGIS_USE_FIRESTORE=1).
Uses google-auth + stdlib urllib so no heavy C++/gRPC SDK is required.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any

try:
    import google.auth
    from google.auth.transport.requests import Request as GoogleAuthRequest
    _HAS_GOOGLE_AUTH = True
except ImportError:
    _HAS_GOOGLE_AUTH = False

_SCOPES = ["https://www.googleapis.com/auth/datastore"]
_COLLECTION = "scans"


def enabled() -> bool:
    if not _HAS_GOOGLE_AUTH:
        return False
    if os.environ.get("AEGIS_USE_FIRESTORE", "").strip() == "1":
        return True
    return bool(os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "").strip())


def _credentials_and_project():
    creds, project = google.auth.default(scopes=_SCOPES)
    project = os.environ.get("FIREBASE_PROJECT_ID") or os.environ.get("GOOGLE_CLOUD_PROJECT") or project
    if not creds.valid:
        creds.refresh(GoogleAuthRequest())
    return creds, project


def _base_url(project: str) -> str:
    return f"https://firestore.googleapis.com/v1/projects/{project}/databases/(default)/documents"


def _request(method: str, url: str, body: dict | None = None) -> dict:
    creds, _ = _credentials_and_project()
    headers = {"Authorization": f"Bearer {creds.token}"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def _to_fields(doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "fields": {
            "owner_id": {"stringValue": str(doc.get("owner_id", ""))},
            "source": {"stringValue": str(doc.get("source", "manual"))},
            "text": {"stringValue": str(doc["text"])},
            "verdict": {"stringValue": str(doc["verdict"])},
            "confidence": {"doubleValue": float(doc["confidence"])},
            "red_flags": {"stringValue": json.dumps(doc.get("red_flags", []), ensure_ascii=False)},
            "hooks_detected": {"stringValue": json.dumps(doc.get("hooks_detected", []), ensure_ascii=False)},
            "trick_en": {"stringValue": str(doc["trick_en"])},
            "trick_ta": {"stringValue": str(doc["trick_ta"])},
            "checklist": {"stringValue": json.dumps(doc.get("checklist", []), ensure_ascii=False)},
            "mode": {"stringValue": str(doc["mode"])},
            "created_at": {"doubleValue": float(doc["created_at"])},
        }
    }


def _from_doc(raw_doc: dict[str, Any]) -> dict[str, Any]:
    name = raw_doc.get("name", "")
    doc_id = name.rsplit("/", 1)[-1]
    f = raw_doc.get("fields", {})

    def _s(k: str) -> str:
        return str(f.get(k, {}).get("stringValue", ""))

    def _d(k: str) -> float:
        v = f.get(k, {})
        if "doubleValue" in v:
            return float(v["doubleValue"])
        if "integerValue" in v:
            return float(v["integerValue"])
        return 0.0

    return {
        "id": doc_id,
        "owner_id": _s("owner_id"),
        "source": _s("source") or "manual",
        "text": _s("text"),
        "verdict": _s("verdict"),
        "confidence": _d("confidence"),
        "red_flags": json.loads(_s("red_flags") or "[]"),
        "hooks_detected": json.loads(_s("hooks_detected") or "[]"),
        "trick_en": _s("trick_en"),
        "trick_ta": _s("trick_ta"),
        "checklist": json.loads(_s("checklist") or "[]"),
        "mode": _s("mode"),
        "created_at": _d("created_at"),
    }


def save_scan(text: str, result: dict[str, Any], owner_id: str = "", source: str = "manual") -> str:
    _, project = _credentials_and_project()
    payload = _to_fields({
        "owner_id": owner_id,
        "source": source,
        "text": text,
        "verdict": result["verdict"],
        "confidence": result["confidence"],
        "red_flags": result.get("red_flags", []),
        "hooks_detected": result.get("hooks_detected", []),
        "trick_en": result["trick_en"],
        "trick_ta": result["trick_ta"],
        "checklist": result.get("checklist", []),
        "mode": result["mode"],
        "created_at": time.time(),
    })
    created = _request("POST", f"{_base_url(project)}/{_COLLECTION}", payload)
    return created["name"].rsplit("/", 1)[-1]


def list_scans(limit: int = 50, owner_id: str | None = None) -> list[dict[str, Any]]:
    _, project = _credentials_and_project()
    res = _request(
        "GET",
        f"{_base_url(project)}/{_COLLECTION}?pageSize={int(limit)}&orderBy=created_at%20desc",
    )
    docs = [_from_doc(d) for d in res.get("documents", [])]
    if owner_id is not None:
        docs = [d for d in docs if d.get("owner_id", "") == owner_id]
    return [
        {
            "id": d["id"],
            "verdict": d["verdict"],
            "confidence": d["confidence"],
            "excerpt": d["text"][:120],
            "source": d.get("source", "manual"),
            "created_at": d["created_at"],
        }
        for d in docs
    ]


def count_scans(owner_id: str | None = None) -> int:
    return len(list_scans(limit=100, owner_id=owner_id))


def get_scan(scan_id: str, owner_id: str | None = None) -> dict[str, Any] | None:
    _, project = _credentials_and_project()
    try:
        raw = _request("GET", f"{_base_url(project)}/{_COLLECTION}/{scan_id}")
        doc = _from_doc(raw)
        if owner_id is not None and doc.get("owner_id", "") != owner_id:
            return None
        return doc
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def delete_scan(scan_id: str, owner_id: str | None = None) -> bool:
    _, project = _credentials_and_project()
    if owner_id is not None and get_scan(scan_id, owner_id=owner_id) is None:
        return False
    try:
        _request("DELETE", f"{_base_url(project)}/{_COLLECTION}/{scan_id}")
        return True
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return False
        raise


def clear_scans(owner_id: str | None = None, source: str | None = None) -> None:
    for item in list_scans(limit=100, owner_id=owner_id):
        if source is not None and item.get("source") != source:
            continue
        delete_scan(str(item["id"]))
