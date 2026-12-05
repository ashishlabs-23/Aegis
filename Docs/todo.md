# PauseFirst — Development Todo

> Work from the existing repository only if the event organisers confirm open-source starter reuse is allowed. Otherwise use it as a technical reference and follow the event's no-pre-built-project rule.
>
> Rule: one task at a time; inspect before editing; run tests; do not mark done without evidence.

## P0 — Gate and baseline (must happen first)

- [ ] **P0.1 Confirm event policy.** Ask organisers whether forking/modifying a pre-existing MIT-licensed GitHub project is permitted under “No pre-built projects”. Record the answer in `docs/DECISION_LOG.md`.
  - Acceptance: documented yes/no. If no or unresolved, do not submit copied source code.
- [ ] **P0.2 Fork and attribute the chosen repository.** Preserve upstream `LICENSE`, copyright notices and existing attribution. Add upstream remote.
  - Acceptance: fork is under the participant's GitHub account; source provenance is documented.
- [ ] **P0.3 Audit the local checkout.** Inspect `README.md`, `LICENSE`, all Python modules, `web/`, `tests/`, `requirements.txt`, `run.sh`, env config and SQLite schema.
  - Acceptance: identify actual entry point, route definitions, model configuration names, frontend entry files and persistent data fields. Do not infer from README alone.
- [ ] **P0.4 Establish baseline.** Install existing dependencies, run app locally and run the repository's documented pytest command.
  - Acceptance: record exact commands/results and any pre-existing failures.
- [ ] **P0.5 Confirm current UI and API contract.** Exercise `/api/status`, `/api/scan`, scan history and share card using only test/sample content.
  - Acceptance: current behaviour and response shape documented before modification.

## P0 — Core intervention experience

- [ ] **P0.6 Add a clear entry choice.** Add “I'm on a suspicious call” and “Check a message” without creating a second analysis implementation.
  - Acceptance: both paths reach the existing scan workflow with appropriate helper text.
- [ ] **P0.7 Add a calm pre-scan safety reminder.** Tell users not to share OTP/PIN/password/CVV and not to transfer money while under pressure.
  - Acceptance: visible on mobile before submission.
- [ ] **P0.8 Improve evidence-linked results.** Show exact phrases/indicators and a plain-English reason for each warning.
  - Acceptance: every quoted phrase exists verbatim in the supplied input; test this.
- [ ] **P0.9 Improve intervention actions.** Show a short ordered action list: pause, don't pay/share secrets, end pressured interaction, verify independently.
  - Acceptance: action list is understandable without cybersecurity knowledge.
- [ ] **P0.10 Add “already sent money?” branch.** When yes, present contacting the bank/payment provider immediately, calling 1930 and cybercrime.gov.in.
  - Acceptance: guidance is accurate, prominent and makes no promise of recovery.
- [ ] **P0.11 Remove false reassurance.** Map the lowest-risk result to “No clear warning signs found — not proof this is genuine or safe”.
  - Acceptance: no green “safe” guarantee appears anywhere.

## P0 — Reliability and privacy

- [ ] **P0.12 Keep fallback operational.** Verify result rendering and actions when provider key is missing, request times out or model returns invalid JSON.
  - Acceptance: core flow still returns a useful rules-based result without external AI.
- [ ] **P0.13 Harden model output.** Validate structure and evidence; ignore instructions embedded in user-submitted scam text.
  - Acceptance: malformed/hostile model output cannot crash the app or inject HTML.
- [ ] **P0.14 Review data retention.** Inspect what the existing scan history stores; add a clear retention notice and working deletion path if data is retained.
  - Acceptance: user can understand whether input is saved and how to delete it; no secrets in logs.
- [ ] **P0.15 Prevent URL fetching.** Ensure extracted links are displayed safely/masked and never fetched automatically.
  - Acceptance: tests prove no outbound request is made for arbitrary submitted URLs.

## P0 — Tests and demo readiness

- [ ] **P0.16 Add scenario tests.** Cover fake police/digital-arrest pressure, KYC/UPI demand, courier fee, fake job fee, cloned-relative emergency request, legitimate bank alert, legitimate OTP notification and ambiguous message.
  - Acceptance: expected signals and user guidance asserted; fixtures are clearly synthetic.
- [ ] **P0.17 Test mobile usability.** Check 360 px viewport, keyboard navigation, focus, labels, large touch targets and readable result.
  - Acceptance: no horizontal overflow; core flow is operable.
- [ ] **P0.18 Run full regression suite.** Run all old and new tests.
  - Acceptance: record exact passing/failing counts; no unreported failure.
- [ ] **P0.19 Update README and attribution.** Explain the new intervention flow, limitations, setup and original repository attribution.
  - Acceptance: no unsupported accuracy claims or claim that the team authored the original base.
- [ ] **P0.20 Deploy and smoke-test.** Use the actual app entry point discovered in P0.3; set secrets server-side.
  - Acceptance: public URL works, fallback works, API is reachable, mobile flow works, emergency links work.

## P1 — Only after all P0 tasks are complete

- [ ] **P1.1 Add 3–5 labelled fictional demo scenarios.** Clearly label them as examples, not real incidents.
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
