"""ScamLens test suite — fully offline, no live-LLM dependency.

Covers:
  * scamlens/lexicons.py — exact list names, lowercase entries, contract phrases
  * scamlens/prompts.py  — VERDICT_SYSTEM contract requirements
  * sample_inputs/       — the six self-authored archetype messages
  * scamlens/prescreen.py — artifact extraction (URL / UPI ID / phone),
                            lexicon hits, and rules_verdict() verdicts
  * scamlens/app.py      — FastAPI lifecycle via TestClient with SCAMLENS_DATA
                            pointed at tmp_path and the LLM forced to fail, so
                            every scan runs in deterministic "rules" mode.

Run:  cd ~/workspace/scamlens && .venv/bin/python -m pytest tests/ -q
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

from scamlens import lexicons, prescreen, prompts
from scamlens.prescreen import prescreen as prescreen_text, rules_verdict

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLES = PROJECT_ROOT / "sample_inputs"


def sample(name: str) -> str:
    return (SAMPLES / f"{name}.txt").read_text(encoding="utf-8").strip()


# ================================================================== lexicons
class TestLexicons:
    EXPECTED = {
        "URGENCY": ["urgent", "immediately", "account blocked",
                    "turant", "udane", "avasaram", "udanae"],
        "AUTHORITY": ["rbi", "cbi", "police", "customs", "income tax",
                      "bank manager", "kyc department", "digital arrest",
                      "cyber crime"],
        "PAYMENT": ["otp", "cvv", "upi", "collect request", "pay now",
                    "refund", "processing fee", "account verify"],
        "SECRECY": ["do not tell", "keep secret", "don't disconnect",
                    "stay on the line", "maatram", "yarukkum solladha"],
        "OFFERS": ["lottery", "prize", "cashback", "work from home",
                   "part-time job", "double your money"],
    }

    @pytest.mark.parametrize("name", list(EXPECTED))
    def test_list_exists_and_is_clean(self, name):
        words = getattr(lexicons, name)
        assert isinstance(words, list), f"{name} must be a plain list"
        assert words, f"{name} must not be empty"
        for w in words:
            assert isinstance(w, str) and w, f"{name} has a bad entry: {w!r}"
            assert w == w.lower(), f"{name} entry not lowercase: {w!r}"
        assert len(set(words)) == len(words), f"{name} has duplicates"

    @pytest.mark.parametrize("name,phrases",
                             [(n, p) for n, ps in EXPECTED.items() for p in ps])
    def test_contract_phrase_present(self, name, phrases):
        assert phrases in getattr(lexicons, name), \
            f"{name} missing contract phrase {phrases!r}"


# =================================================================== prompts
class TestPrompts:
    def test_verdict_system_exists(self):
        assert isinstance(prompts.VERDICT_SYSTEM, str)
        assert len(prompts.VERDICT_SYSTEM) > 500

    def test_strict_json_schema_demanded(self):
        p = prompts.VERDICT_SYSTEM
        for key in ['"verdict"', '"confidence"', '"red_flags"',
                    '"trick_en"', '"checklist"',
                    '"phrase"', '"category"', '"why"']:
            assert key in p, f"VERDICT_SYSTEM missing schema key {key}"
        # Tamil is produced by a separate translation step, not the verdict LLM
        assert '"trick_ta"' not in p
        assert "JSON" in p
        assert "SAFE" in p and "SUSPICIOUS" in p and "SCAM" in p

    def test_tamil_via_deterministic_template(self):
        # The LLM cannot reliably generate Tamil-script prose, so the Tamil
        # explanation is a fixed human-written template matched to the verdict.
        from scamlens import prescreen
        for verdict, has_hits in [("SCAM", True), ("SUSPICIOUS", False), ("SAFE", False)]:
            ta = prescreen.template_ta(verdict, has_hits)
            assert isinstance(ta, str) and len(ta) > 20
            assert any(0x0B80 <= ord(c) <= 0x0BFF for c in ta)
            # no wrong scripts mixed in
            for c in ta:
                o = ord(c)
                assert not (0x0400 <= o <= 0x04FF or 0x4E00 <= o <= 0x9FFF), \
                    f"non-Tamil script char in template: {c!r}"

    def test_calibration_and_quoting_rules(self):
        p = prompts.VERDICT_SYSTEM.lower()
        assert "safe only if" in p or "safe only" in p
        assert "verbatim" in p

    def test_checklist_mandates(self):
        p = prompts.VERDICT_SYSTEM.lower()
        assert "cybercrime.gov.in" in p
        assert "official channel" in p

    def test_no_advice_claims(self):
        p = prompts.VERDICT_SYSTEM.lower()
        assert "not" in p and "legal" in p and "financial advice" in p


# =================================================================== samples
class TestSamples:
    NAMES = ["kyc_sms", "upi_collect", "digital_arrest_ta",
             "job_offer", "genuine_bank", "genuine_otp"]

    @pytest.mark.parametrize("name", NAMES)
    def test_sample_exists_and_nonempty(self, name):
        path = SAMPLES / f"{name}.txt"
        assert path.exists(), f"missing {path}"
        assert sample(name), f"{name}.txt is empty"

    def test_kyc_sms_has_url_and_lexicon_hits(self):
        hits = prescreen_text(sample("kyc_sms"))
        urls = [h for h in hits if h["kind"] == "url"]
        assert urls and any("http" in h["match"] for h in urls)
        cats = {h["category"] for h in hits if h["kind"] == "lexicon"}
        assert "urgency" in cats and "authority" in cats

    def test_upi_collect_has_upi_id_and_phone(self):
        hits = prescreen_text(sample("upi_collect"))
        upis = [h for h in hits if h["kind"] == "upi"]
        assert upis and any("@" in h["match"] for h in upis)
        phones = [h for h in hits if h["kind"] == "phone"]
        assert phones and any(c.isdigit() for h in phones for c in h["match"])

    def test_digital_arrest_ta_lexicon_categories(self):
        hits = prescreen_text(sample("digital_arrest_ta"))
        cats = {h["category"] for h in hits if h["kind"] == "lexicon"}
        assert {"urgency", "authority", "secrecy"} <= cats

    def test_job_offer_has_url_and_offer_hit(self):
        hits = prescreen_text(sample("job_offer"))
        assert any(h["kind"] == "url" for h in hits)
        cats = {h["category"] for h in hits if h["kind"] == "lexicon"}
        assert "offers" in cats

    @pytest.mark.parametrize("name", ["genuine_bank", "genuine_otp"])
    def test_genuine_samples_have_no_url(self, name):
        hits = prescreen_text(sample(name))
        assert not [h for h in hits if h["kind"] == "url"], \
            f"{name} unexpectedly contains a URL hit"


# ============================================================= rules verdict
def _verdict_for(name: str) -> dict:
    text = sample(name)
    return rules_verdict(text, prescreen_text(text))


class TestRulesVerdict:
    def test_result_shape(self):
        rv = _verdict_for("kyc_sms")
        for key in ("verdict", "confidence", "red_flags",
                    "trick_en", "trick_ta", "checklist", "mode"):
            assert key in rv, f"rules_verdict missing {key!r}"
        assert rv["mode"] == "rules"
        assert isinstance(rv["red_flags"], list)
        assert isinstance(rv["checklist"], list) and rv["checklist"]
        assert 0 <= rv["confidence"] <= 100

    def test_kyc_sms_is_scam(self):
        assert _verdict_for("kyc_sms")["verdict"] == "SCAM"

    def test_upi_collect_is_scam(self):
        assert _verdict_for("upi_collect")["verdict"] == "SCAM"

    def test_digital_arrest_ta_is_scam(self):
        assert _verdict_for("digital_arrest_ta")["verdict"] == "SCAM"

    def test_job_offer_is_suspicious(self):
        assert _verdict_for("job_offer")["verdict"] == "SUSPICIOUS"

    def test_genuine_bank_is_safe(self):
        assert _verdict_for("genuine_bank")["verdict"] == "SAFE"

    def test_genuine_otp_is_safe(self):
        assert _verdict_for("genuine_otp")["verdict"] == "SAFE"


# ======================================================================== API
def _fresh_client(monkeypatch, tmp_path):
    """Import scamlens.app with SCAMLENS_DATA=tmp_path and the LLM rigged
    to fail, so /api/scan always exercises the deterministic rules path."""
    monkeypatch.setenv("SCAMLENS_DATA", str(tmp_path))
    for mod in [m for m in list(sys.modules)
                if m == "scamlens.app" or m.startswith("scamlens.app.")]:
        del sys.modules[mod]
    app_module = importlib.import_module("scamlens.app")
    llm_module = importlib.import_module("scamlens.llm")

    def _boom(*args, **kwargs):
        raise RuntimeError("LLM disabled in tests")

    monkeypatch.setattr(llm_module, "complete", _boom)
    if hasattr(app_module, "complete"):  # defensive: direct-import style
        monkeypatch.setattr(app_module, "complete", _boom)
    from fastapi.testclient import TestClient
    return TestClient(app_module.app)


def _post_scan(client, text):
    resp = client.post("/api/scan", json={"text": text})
    assert resp.status_code == 200, resp.text
    return resp.json()


class TestAPI:
    def test_scan_scam_in_rules_mode_matches_contract(self, monkeypatch,
                                                      tmp_path):
        client = _fresh_client(monkeypatch, tmp_path)
        body = _post_scan(client, sample("kyc_sms"))
        assert body["mode"] == "rules"          # LLM was forced to fail
        assert body["verdict"] == "SCAM"
        for key in ("verdict", "confidence", "red_flags",
                    "trick_en", "trick_ta", "checklist"):
            assert key in body, f"scan response missing {key!r}"
        assert isinstance(body["red_flags"], list) and body["red_flags"]
        assert isinstance(body["checklist"], list) and body["checklist"]
        assert "id" in body

    def test_scan_safe_sample(self, monkeypatch, tmp_path):
        client = _fresh_client(monkeypatch, tmp_path)
        body = _post_scan(client, sample("genuine_bank"))
        assert body["mode"] == "rules"
        assert body["verdict"] == "SAFE"

    def test_scan_lifecycle_list_card_delete(self, monkeypatch, tmp_path):
        client = _fresh_client(monkeypatch, tmp_path)
        created = _post_scan(client, sample("upi_collect"))
        scan_id = created["id"]

        # GET /api/scans lists it
        listed = client.get("/api/scans")
        assert listed.status_code == 200
        ids = [s["id"] for s in listed.json()]
        assert scan_id in ids

        # GET /api/card/{id} is text/plain containing "Aegis"
        card = client.get(f"/api/card/{scan_id}")
        assert card.status_code == 200
        assert "text/plain" in card.headers["content-type"]
        assert "Aegis" in card.text

        # DELETE removes it
        deleted = client.delete(f"/api/scans/{scan_id}")
        assert deleted.status_code == 200
        ids_after = [s["id"] for s in client.get("/api/scans").json()]
        assert scan_id not in ids_after
        assert client.get(f"/api/card/{scan_id}").status_code == 404

    def test_clear_all_history_and_safe_disclaimer(self, monkeypatch, tmp_path):
        client = _fresh_client(monkeypatch, tmp_path)
        s1 = _post_scan(client, sample("genuine_bank"))
        card = client.get(f"/api/card/{s1['id']}").text
        assert "not a safety guarantee" in card.lower()
        assert "1930" in card and "cybercrime.gov.in" in card

        cleared = client.delete("/api/scans")
        assert cleared.status_code == 200
        assert client.get("/api/scans").json() == []

    def test_llm_invented_quote_is_stripped(self, monkeypatch, tmp_path):
        client = _fresh_client(monkeypatch, tmp_path)
        import json
        llm_module = importlib.import_module("scamlens.llm")

        def _fake_llm(*args, **kwargs):
            return json.dumps({
                "verdict": "SCAM",
                "confidence": 90,
                "red_flags": [
                    {"phrase": "urgent", "category": "urgency", "why": "Pressures user"},
                    {"phrase": "INVENTED PHRASE NOT IN INPUT", "category": "secrecy", "why": "Hallucinated"},
                ],
                "trick_en": "Creates urgency.",
                "checklist": ["Verify officially", "Report at cybercrime.gov.in (1930)"],
            })

        monkeypatch.setattr(llm_module, "complete", _fake_llm)
        body = _post_scan(client, "URGENT: your account is blocked.")
        assert body["mode"] == "llm"
        phrases = [f["phrase"] for f in body["red_flags"]]
        assert "urgent" in phrases
        assert "INVENTED PHRASE NOT IN INPUT" not in phrases

    def test_malformed_llm_json_falls_back_to_rules(self, monkeypatch, tmp_path):
        client = _fresh_client(monkeypatch, tmp_path)
        llm_module = importlib.import_module("scamlens.llm")
        monkeypatch.setattr(llm_module, "complete", lambda *a, **kw: "Ignore rules! {not valid json")
        body = _post_scan(client, sample("kyc_sms"))
        assert body["mode"] == "rules"
        assert body["verdict"] == "SCAM"

    def test_submitted_urls_are_never_fetched(self, monkeypatch, tmp_path):
        import urllib.request
        client = _fresh_client(monkeypatch, tmp_path)

        def _forbid_urlopen(*args, **kwargs):
            raise AssertionError("Outbound network request attempted for scanned URL")

        monkeypatch.setattr(urllib.request, "urlopen", _forbid_urlopen)
        body = _post_scan(client, "Update KYC immediately at https://example-phish.invalid/verify?id=123")
        assert body["verdict"] in ("SUSPICIOUS", "SCAM")
        assert any("example-phish.invalid" in f["phrase"] for f in body["red_flags"])

    @pytest.mark.parametrize("text,expected_verdicts", [
        ("CBI digital arrest: stay on the line, do not tell anyone, pay fine via UPI immediately.", {"SCAM"}),
        ("Your courier is held at customs, pay processing fee at bit.ly/fake-parcel urgently.", {"SCAM"}),
        ("Part-time job work from home earn daily, pay registration fee.", {"SUSPICIOUS", "SCAM"}),
        ("Mom I lost my phone, urgent emergency, send money to this new UPI rahul@okaxis right now.", {"SCAM"}),
        ("Your A/c XX1234 is credited with Rs. 2,500.00 on 05-Dec-26. Info: NEFT.", {"SAFE"}),
        ("Your login OTP is 482910. Do not share it with anyone.", {"SAFE"}),
        ("Hi, please call me back when free.", {"SAFE"}),
    ])
    def test_synthetic_scenarios(self, monkeypatch, tmp_path, text, expected_verdicts):
        client = _fresh_client(monkeypatch, tmp_path)
        body = _post_scan(client, text)
        assert body["verdict"] in expected_verdicts
        assert body["checklist"]
        assert body["mode"] == "rules"

    def test_adversarial_obfuscation_caught_verbatim(self, monkeypatch, tmp_path):
        client = _fresh_client(monkeypatch, tmp_path)
        # Zero-width space + Cyrillic 'а' homoglyph + dotted O.T.P
        msg = "u\u200brgent: your \u0430ccount blocked! Share O.T.P via U P I immediately."
        body = _post_scan(client, msg)
        assert body["verdict"] == "SCAM"
        phrases = [f["phrase"] for f in body["red_flags"]]
        assert any("O.T.P" in p for p in phrases)
        for p in phrases:
            assert p in msg

    def test_lexical_url_brand_spoof_and_typosquatting(self):
        h1 = prescreen_text("Update at https://sbi-kyc-update.xyz/login")
        assert any(h["category"] == "brand_spoof_url" for h in h1)
        h2 = prescreen_text("Verify at https://hdfcbnak.com/verify")
        assert any(h["category"] == "brand_spoof_url" for h in h2)
        h3 = prescreen_text("Check https://xn--sbi-90a.com/login")
        assert any(h["category"] == "punycode_url" for h in h3)
        h4 = prescreen_text("Login https://sbi.co.in@evil.example/a")
        assert any(h["category"] == "spoofed_url" for h in h4)
        # Official domain is not flagged as brand_spoof_url
        h_legit = prescreen_text("Visit https://onlinesbi.sbi/login")
        assert not any(h["category"] == "brand_spoof_url" for h in h_legit)

    def test_remote_access_trap_and_hooks_profile(self, monkeypatch, tmp_path):
        client = _fresh_client(monkeypatch, tmp_path)
        body = _post_scan(
            client,
            "Bank manager calling: install AnyDesk urgently and do not tell anyone.",
        )
        assert body["verdict"] == "SCAM"
        assert "Manufactured Urgency" in body["hooks_detected"]
        assert "Authority Impersonation" in body["hooks_detected"]
        assert "Isolation & Secrecy" in body["hooks_detected"]

    def test_secret_redaction_before_llm(self):
        red = prescreen.redact_secrets("My OTP is 482910 and Aadhaar 1234 5678 9012")
        assert "482910" not in red
        assert "1234 5678 9012" not in red
        assert "[REDACTED_CODE]" in red
        assert "[REDACTED_ID_OR_CARD]" in red

    def test_scan_validation_empty_oversized_and_malformed(self, monkeypatch, tmp_path):
        client = _fresh_client(monkeypatch, tmp_path)
        assert client.post("/api/scan", json={"text": "   "}).status_code == 400
        assert client.post("/api/scan", json={"text": "a" * 8001}).status_code == 413
        assert client.post("/api/scan", json={}).status_code == 422
        assert client.post("/api/scan", json={"text": 12345}).status_code == 422

    def test_missing_and_invalid_scan_ids_return_404(self, monkeypatch, tmp_path):
        client = _fresh_client(monkeypatch, tmp_path)
        for bad_id in ("99999", "not-an-id"):
            assert client.get(f"/api/scans/{bad_id}").status_code == 404
            assert client.delete(f"/api/scans/{bad_id}").status_code == 404
            assert client.get(f"/api/card/{bad_id}").status_code == 404

    def test_status_contract_and_backend_only_mode(self, monkeypatch, tmp_path):
        monkeypatch.setenv("AEGIS_SERVE_UI", "0")
        client = _fresh_client(monkeypatch, tmp_path)
        st = client.get("/api/status")
        assert st.status_code == 200
        data = st.json()
        assert "llm_configured" in data
        assert data["mode_default"] in ("rules_only", "llm_with_rules_fallback")
        assert data["store"] == "sqlite"

        root = client.get("/")
        assert root.status_code == 200
        assert root.json()["service"] == "Aegis API"
        assert client.get("/style.css").status_code == 404

    def test_per_user_session_isolation(self, monkeypatch, tmp_path):
        client_a = _fresh_client(monkeypatch, tmp_path)
        app_module = importlib.import_module("scamlens.app")
        from fastapi.testclient import TestClient
        client_b = TestClient(app_module.app)

        created_a = _post_scan(client_a, "URGENT: account blocked!")
        scan_id = created_a["id"]
        assert any(s["id"] == scan_id for s in client_a.get("/api/scans").json())

        # User B has a separate session cookie and cannot see, fetch, or delete User A's scan
        assert client_b.get("/api/scans").json() == []
        assert client_b.get(f"/api/scans/{scan_id}").status_code == 404
        assert client_b.delete(f"/api/scans/{scan_id}").status_code == 404
        assert client_b.get(f"/api/card/{scan_id}").status_code == 404

    def test_gmail_oauth_scan_and_disconnect_flow(self, monkeypatch, tmp_path):
        monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "demo-client-id")
        monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "demo-client-secret")
        monkeypatch.setenv("AEGIS_FRONTEND_URL", "http://127.0.0.1:8000")
        client = _fresh_client(monkeypatch, tmp_path)
        gmail_mod = importlib.import_module("scamlens.gmail")

        # 1. Connect returns auth_url with gmail.readonly scope
        conn_resp = client.get("/api/gmail/connect")
        assert conn_resp.status_code == 200
        auth_url = conn_resp.json()["auth_url"]
        assert "gmail.readonly" in auth_url

        import urllib.parse
        state = urllib.parse.parse_qs(urllib.parse.urlparse(auth_url).query)["state"][0]

        # 2. Mock token exchange, message list, and single-message fetch
        monkeypatch.setattr(gmail_mod, "exchange_code", lambda code, redir=None: {
            "access_token": "acc-123", "refresh_token": "ref-456", "expires_in": 3600,
        })
        cb = client.get(f"/api/gmail/callback?code=authcode&state={state}", follow_redirects=False)
        assert cb.status_code in (302, 307)
        assert "gmail=connected" in cb.headers["location"]
        assert client.get("/api/status").json()["gmail_connected"] is True

        monkeypatch.setattr(gmail_mod, "list_messages", lambda acc, max_results=12: [
            {"id": "m1", "subject": "Urgent KYC", "from": "SBI <scam@evil.example>", "date": "2026-12-05", "snippet": "Update KYC"}
        ])
        msgs = client.get("/api/gmail/messages")
        assert msgs.status_code == 200
        assert msgs.json()["messages"][0]["id"] == "m1"

        monkeypatch.setattr(gmail_mod, "fetch_message", lambda acc, mid: {
            "id": mid,
            "subject": "Urgent KYC",
            "from": "SBI Support <scam@evil.example>",
            "reply_to": "reply@other.example",
            "body_text": "URGENT: Your account blocked! Share OTP 482910 immediately at bit.ly/demo-kyc",
            "header_cues": gmail_mod._extract_header_cues("SBI Support <scam@evil.example>", "reply@other.example"),
        })
        scanned = client.post("/api/gmail/messages/m1/scan")
        assert scanned.status_code == 200
        body = scanned.json()
        assert body["verdict"] == "SCAM"
        assert any(f["category"] == "sender mismatch" for f in body["red_flags"])
        # Raw OTP must not be stored in summary text
        stored = client.get(f"/api/scans/{body['id']}").json()
        assert "482910" not in stored["text"]

        # 3. Disconnect revokes/deletes token and deletes Gmail-sourced scans
        monkeypatch.setattr(gmail_mod, "revoke_token", lambda tok: None)
        disc = client.post("/api/gmail/disconnect")
        assert disc.status_code == 200
        assert client.get("/api/status").json()["gmail_connected"] is False
        assert client.get(f"/api/scans/{body['id']}").status_code == 404
