# PauseFirst — Project Foundation Pack

Prepared: 5 December 2026

This package contains the product and engineering documents to guide a focused improvement of the existing open-source ScamLens repository.

## Recommended starting repository

- Repository: https://github.com/MOHAMEDPARVEZMAHAROOF/scamlens
- License shown by GitHub: MIT (retain the original `LICENSE` and required notices)
- Current README-described stack: FastAPI, SQLite, vanilla JavaScript, pytest, NVIDIA Nemotron 3 Super through an OpenAI-compatible API
- README-described capabilities: message/call-transcript scanning, English/Hinglish/Tamil-transliteration indicators, deterministic pre-screening, LLM explanation, rules fallback, scan history and shareable text cards

The repository's README explicitly states that it has not been evaluated on a labelled dataset and makes no accuracy claims. Do not describe it as production-validated or claim a detection accuracy percentage.

## Important event-rule gate

The supplied PromptWars brief says **“No pre-built projects.”** An MIT licence permits reuse under its terms, but that does not automatically mean the hackathon permits submitting a pre-existing project. Before using its source code in the event submission, confirm with the organisers that an open-source starter/fork is allowed. If it is not allowed or you cannot confirm, use ScamLens only as a study reference and follow the event rules for implementation. Do not hide or misrepresent the source repository.

## How to use this pack

1. Review `docs/NAME_OPTIONS.md`, `docs/PRD.md`, `docs/DESIGN_DOCUMENT.md` and `docs/TECH_RULES.md` before changing code.
2. Read `docs/DECISION_LOG.md` and `docs/ATTRIBUTION.md`.
3. Place `todo.md` and `AGENTS.md` at the repository root.
4. Merge `.gitignore.additions` into the repository's existing `.gitignore`; do not replace existing ignore rules blindly.
5. Copy `.coderabbit.yaml` to the repository root after checking whether a configuration already exists.
6. Follow `docs/GIT_AND_CODERABBIT.md` to fork, preserve upstream attribution, create branches and add CodeRabbit.
7. Use `START_HERE_PROMPT.md` to start the coding agent. It must inspect the real source before editing and run the tests after each meaningful change.

This is a documentation/configuration pack, **not the application source code**. It has not been merged into GitHub and has not been tested against a local checkout of ScamLens. The environment used to prepare it could not clone GitHub, so repository-level implementation details beyond the published README still need local verification.
