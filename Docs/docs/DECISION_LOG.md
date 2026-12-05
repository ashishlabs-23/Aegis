# PauseFirst — Decision Log

Record decisions here when evidence changes. Do not silently change a decision in code.

| ID | Decision | Rationale | Status |
|---|---|---|---|
| D-001 | Working product name: PauseFirst | Clear action-oriented name; tells a worried user to pause before acting. | Provisional; check naming/trademark/domain availability before public launch. |
| D-002 | Choose the “hook” stage | The supplied brief explicitly permits choosing the approach or hook; this product focuses on urgency, impersonation, secrecy and payment pressure. | Proposed |
| D-003 | Use `MOHAMEDPARVEZMAHAROOF/scamlens` as the proposed technical base/reference | Public GitHub page shows an MIT licence and README-described FastAPI, SQLite, vanilla JS, deterministic pre-screener, LLM explanation, rules fallback and tests. | Pending organiser approval and local code audit |
| D-004 | Keep the current stack | Avoid wasting time on framework/provider rewrites; retain the existing FastAPI + SQLite + vanilla JS + NVIDIA integration until a concrete blocker is proven. | Proposed |
| D-005 | Do not claim deepfake detection from text | A transcript can reveal behavioural pressure but cannot establish whether the underlying voice/video is synthetic. | Accepted design constraint |
| D-006 | Never show “safe” as a guarantee | No warning indicators do not establish authenticity or legitimacy. | Accepted design constraint |
| D-007 | Always keep a no-LLM fallback | The app must still provide useful safety guidance when the AI provider is unavailable. | Verify existing implementation and tests locally |
| D-008 | Require event-rule clarification | The brief says “No pre-built projects”; MIT permission alone does not establish event permission. | Must resolve before source reuse/submission |

## Open questions

- Has the organiser explicitly approved reuse/forking of a pre-existing open-source starter?
- Does the existing local repository run on the participant's machine without code changes?
- What are the exact environment-variable names and ASGI entry point in the source?
- Does the current database store complete submitted text? What is the retention behaviour?
- Which languages will be included in the demo, and who has reviewed translations/transliterations?
- What hosting provider can deploy the existing app with the least change?

## Change protocol

For each new decision: add an ID, record the evidence and trade-off, mark whether it is proposed or accepted, and update `PRD.md`, `DESIGN_DOCUMENT.md`, `TECH_RULES.md` or `todo.md` if the decision changes requirements.
