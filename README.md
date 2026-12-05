# Aegis — Scam & Pressure Intervention Assistant

**Pause. Check what is happening. Take the next safe step.**

Aegis is an AI-assisted scam-interruption assistant for people in India (English and தமிழ்). It helps someone on a pressured call or looking at a suspicious message pause, inspect verbatim evidence of manipulation tactics, and take a safer next step before transferring money or sharing sensitive details.

- **Live Frontend (Firebase Hosting):** https://aegis-hustle.web.app
- **Source Repository:** https://github.com/ashishlabs-23/Aegis

## What Aegis does

- **Multi-channel check hub** — tailored entry paths for suspicious calls, SMS/WhatsApp messages, links/URLs, UPI/payment requests, and job/prize offers, all routed through one unified screening pipeline (`POST /api/scan`).
- **Behavioral Hook & Persuasion Detection** — identifies Cialdini-style manipulation triggers (*Manufactured Urgency*, *Authority Impersonation*, *Isolation & Secrecy*, *Payment / Credential / Remote-Access Demand*, *Too-Good-To-Be-True Lure*) with compound-hook scoring.
- **Adversarial text normalization** — strips zero-width characters, normalizes Unicode/Cyrillic homoglyphs, and detects spaced/dotted obfuscations (`O.T.P`, `U P I`, `k-y-c`) while quoting exact verbatim phrases from the original input.
- **Offline lexical URL & brand-impersonation analysis** — inspects links without ever fetching or visiting them; flags off-domain brand spoofing (`sbi`, `hdfc`, `icici`, `paytm`, `phonepe`, `rbi`, `uidai`, etc.), Damerau-Levenshtein typosquatting, Punycode (`xn--`), `@` userinfo spoofing, raw IP literals, high-risk TLDs, and URL shorteners.
- **Calm intervention & urgent help** — replaces false "safe" guarantees with *"No clear warning signs found — not proof this is genuine or safe"*, provides ordered next steps, and includes an interactive **"Already sent money?"** branch surfacing **1930** and **https://cybercrime.gov.in/**.
- **Privacy & offline resilience** — redacts OTP/card/Aadhaar-like digit runs before external LLM calls, supports opt-in browser scam-alert notifications, and falls back to the deterministic rules engine whenever no `NVIDIA_API_KEY` is configured.

## Tech stack

- **Backend:** FastAPI (`scamlens/app.py`), SQLite (`scamlens/db.py`) with optional Firestore REST persistence (`scamlens/firestore_store.py`)
- **Frontend:** Vanilla HTML/CSS/JS (`web/`)
- **LLM (optional):** NVIDIA Nemotron 3 Super (`nvidia/nemotron-3-super-120b-a12b`) via OpenAI-compatible chat-completions API (`NVIDIA_API_KEY` env var)
- **Tests:** `pytest` (84 offline tests)

## Local quickstart

```bash
pip install -r requirements.txt
uvicorn scamlens.app:app --host 127.0.0.1 --port 8000
# open http://127.0.0.1:8000
```

Run tests:

```bash
python -m pytest tests/ -q
```

## Deployment

- **Render (Full-Stack Free Tier):** Connect this GitHub repository on Render as a **Blueprint** — [render.yaml](render.yaml) configures `pip install -r requirements.txt`, `uvicorn scamlens.app:app --host 0.0.0.0 --port $PORT`, and `/api/status` health checks.
- **Firebase Hosting:** [firebase.json](firebase.json) deploys `web/` to `https://aegis-hustle.web.app` (with a client-side rules fallback when Cloud Functions are not enabled).

## Limitations & honesty notes

- **Advisory only:** Aegis is an automated screening aid, not legal, financial, or identity-verification proof. It can miss scams or flag benign text.
- **No deepfake detection claim:** Text analysis cannot detect deepfake voices or videos or verify a caller's real identity.
- **No accuracy claims:** Detection rates have not been evaluated on a labelled benchmark dataset.
- **Fictional demo fixtures:** Sample scenarios in `sample_inputs/` and the UI's fictional example chips are self-authored synthetic patterns, not real incidents.

## Attribution & License

This project is an adaptation of the MIT-licensed [ScamLens](https://github.com/MOHAMEDPARVEZMAHAROOF/scamlens) repository by **Mohamed Parvez Maharoof**. The original MIT license and copyright notices are retained in [LICENSE](LICENSE). Aegis adds the intervention-first UI, behavioral hook engine, adversarial normalization, offline lexical URL analyzer, privacy redaction, Firestore adapter, and deployment configurations.
