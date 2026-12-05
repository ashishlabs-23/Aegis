# PauseFirst — Development Todo

> Work from the existing repository only if the event organisers confirm open-source starter reuse is allowed. Otherwise use it as a technical reference and follow the event's no-pre-built-project rule.
>
> Rule: one task at a time; inspect before editing; run tests; do not mark done without evidence.

## P0 — Gate and baseline (must happen first)

- [ ] **P0.1 Confirm event policy.** Ask organisers whether forking/modifying a pre-existing MIT-licensed GitHub project is permitted under “No pre-built projects”. Record the answer in `docs/DECISION_LOG.md`.
  - Acceptance: documented yes/no. If no or unresolved, do not submit copied source code.
- [x] **P0.2 Fork and attribute the chosen repository.** Preserve upstream `LICENSE`, copyright notices and existing attribution. Add upstream remote.
  - Acceptance: repo is under `ashishlabs-23/Aegis` with `upstream` pointing to `MOHAMEDPARVEZMAHAROOF/scamlens`.
- [x] **P0.3 Audit the local checkout.** Inspect `README.md`, `LICENSE`, all Python modules, `web/`, `tests/`, `requirements.txt`, `run.sh`, env config and SQLite schema.
  - Acceptance: verified entry point (`scamlens.app:app`), routes, model config, frontend files, and SQLite schema.
- [x] **P0.4 Establish baseline.** Install existing dependencies, run app locally and run the repository's documented pytest command.
  - Acceptance: fixed Linux-only `dynamic_credentials` import in `scamlens/llm.py`; baseline passed 69/69.
- [x] **P0.5 Confirm current UI and API contract.** Exercise `/api/status`, `/api/scan`, scan history and share card using only test/sample content.
  - Acceptance: verified live on `127.0.0.1:8000` and in `TestAPI`.

## P0 — Core intervention experience

- [x] **P0.6 Add a clear entry choice.** Add “I'm on a suspicious call” and “Check a message” without creating a second analysis implementation.
  - Acceptance: multi-channel hub routes all paths to `POST /api/scan`.
- [x] **P0.7 Add a calm pre-scan safety reminder.** Tell users not to share OTP/PIN/password/CVV and not to transfer money while under pressure.
  - Acceptance: visible above the fold before submission.
- [x] **P0.8 Improve evidence-linked results.** Show exact phrases/indicators and a plain-English reason for each warning.
  - Acceptance: LLM quotes verified against input text; normalization maps back to exact original spans; tested.
- [x] **P0.9 Improve intervention actions.** Show a short ordered action list: pause, don't pay/share secrets, end pressured interaction, verify independently.
  - Acceptance: ordered 1–5 action list rendered on result card.
- [x] **P0.10 Add “already sent money?” branch.** When yes, present contacting the bank/payment provider immediately, calling 1930 and cybercrime.gov.in.
  - Acceptance: interactive Yes/No branch with 1930, `cybercrime.gov.in`, and no-recovery-guarantee note.
- [x] **P0.11 Remove false reassurance.** Map the lowest-risk result to “No clear warning signs found — not proof this is genuine or safe”.
  - Acceptance: no green “safe” guarantee appears in UI or `/api/card/{id}`.

## P0 — Reliability and privacy

- [x] **P0.12 Keep fallback operational.** Verify result rendering and actions when provider key is missing, request times out or model returns invalid JSON.
  - Acceptance: rules fallback returns full structured result offline.
- [x] **P0.13 Harden model output.** Validate structure and evidence; ignore instructions embedded in user-submitted scam text.
  - Acceptance: `VERDICT_SYSTEM` hardens against prompt injection; malformed JSON falls back to rules; quotes verified verbatim.
- [x] **P0.14 Review data retention.** Inspect what the existing scan history stores; add a clear retention notice and working deletion path if data is retained.
  - Acceptance: retention notice, per-item delete, and `DELETE /api/scans` clear-all implemented.
- [x] **P0.15 Prevent URL fetching.** Ensure extracted links are displayed safely/masked and never fetched automatically.
  - Acceptance: `test_submitted_urls_are_never_fetched` passes; URLs defanged in UI.

## P0 — Tests and demo readiness

- [x] **P0.16 Add scenario tests.** Cover fake police/digital-arrest pressure, KYC/UPI demand, courier fee, fake job fee, cloned-relative emergency request, legitimate bank alert, legitimate OTP notification and ambiguous message.
  - Acceptance: covered in `tests/test_scamlens.py`.
- [x] **P0.17 Test mobile usability.** Check 360 px viewport, keyboard navigation, focus, labels, large touch targets and readable result.
  - Acceptance: verified via Playwright across `360px`, `390px`, `768px`, and `1280px` viewports in `tests/test_ui_shell.py` — zero horizontal overflow, zero header control overlap, logical keyboard Tab navigation with `:focus-visible` outlines and skip-link focus transfer, `>= 44px` touch targets, accessible labels/ARIA states, and readable results.
- [x] **P0.18 Run full regression suite.** Run all old and new tests.
  - Acceptance: 97 passed, 0 failed (`python -m pytest tests/ -q`: 87 in `tests/test_scamlens.py` + 10 Playwright UI/mobile/a11y tests in `tests/test_ui_shell.py`).
- [x] **P0.19 Update README and attribution.** Explain the new intervention flow, limitations, setup and original repository attribution.
  - Acceptance: updated `README.md` with Aegis overview, limitations, and MIT attribution.
- [ ] **P0.20 Deploy and smoke-test.** Use the actual app entry point discovered in P0.3; set secrets server-side.
  - Acceptance: public URL works, fallback works, API is reachable, mobile flow works, emergency links work.

## P1 — Only after all P0 tasks are complete

- [x] **P1.1 Add 3–5 labelled fictional demo scenarios.** Clearly label them as examples, not real incidents.
- [ ] **P1.2 Add optional shareable family summary.** Do not include raw secrets; require the user to choose to share.
- [ ] **P1.3 Improve Hinglish/Tamil-transliteration coverage.** Use hand-reviewed examples; do not claim language quality without native review.
- [ ] **P1.4 Add basic evaluation report.** Report dataset size, source, label process, class distribution and known limitations; do not overstate synthetic-data results.

## Explicitly out of scope for this build

- [ ] Real-time mobile call monitoring or automatic call blocking.
- [ ] Android notification/accessibility permissions.
- [ ] Deepfake voice/video classifier training or unsupported authenticity scores.
- [ ] Bank/UPI integrations or automatic transaction blocking.
- [ ] A new React/Next.js frontend or a rewrite of the backend.
- [ ] New paid services or dependencies without a demonstrated need.
