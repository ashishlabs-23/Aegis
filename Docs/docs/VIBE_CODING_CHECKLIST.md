# Vibe Coding Checklist — PauseFirst

This checklist operationalises the user's six preparation steps for this project. Follow the order; keep documents short, specific and consistent with the existing repository.

## 1. Product Requirement Document (PRD)

- [ ] Read `docs/PRD.md` and the original challenge brief.
- [ ] Confirm the chosen stage is **the hook**.
- [ ] Confirm the primary users and their immediate needs.
- [ ] Separate P0 requirements from nice-to-have features.
- [ ] Confirm non-goals: no live call interception, no unsupported deepfake detection, no identity verification claims.
- [ ] Ask the event organiser whether open-source starter reuse is allowed under “No pre-built projects”.

Video: [How to Generate Production-Ready PRDs with AI (Then Build the App)](https://www.youtube.com/watch?v=aLMhV2P7eVg)

## 2. Design Document

- [ ] Read `docs/DESIGN_DOCUMENT.md`.
- [ ] Keep the experience mobile-first and calm.
- [ ] Prioritise the first protective action and exact evidence over dashboards/visual effects.
- [ ] Check readability, accessibility and touch targets.
- [ ] Reuse the existing frontend structure; do not replace it merely to use a fashionable framework.

Video: [3 More Ways To ACTUALLY Build Beautiful Websites with Cursor IDE](https://www.youtube.com/watch?v=U1_nzjWUpL4)

## 3. Tech Rules (Tech Stack Definition)

- [ ] Read `docs/TECH_RULES.md`.
- [ ] Confirm the actual current Python version, API entry point, route structure, environment variable names and frontend entry point from source.
- [ ] Retain FastAPI, SQLite, vanilla JavaScript, pytest and the existing AI provider unless a proven blocker requires a change.
- [ ] Keep API keys server-side.
- [ ] Preserve a deterministic no-LLM fallback.
- [ ] Do not add a dependency or service without explaining why and asking approval.

Video: [Ultimate Guide to Choosing a Tech Stack](https://www.youtube.com/watch?v=R5BwFCyV9Mk)

## 4. Todo Markdown File

- [ ] Read `todo.md`.
- [ ] Complete the P0 gate/baseline tasks before feature changes.
- [ ] Work in small feature-specific steps.
- [ ] After each task, run focused tests and then relevant regression tests.
- [ ] Mark a task complete only when its acceptance criteria are satisfied.
- [ ] Update the todo list when scope changes; do not silently add scope.

## 5. Initialize Git

- [ ] Fork the original repository only if event rules permit it.
- [ ] Preserve the original MIT `LICENSE` and upstream attribution.
- [ ] Clone your fork; keep the original repository as `upstream`.
- [ ] Create a feature branch before changes.
- [ ] Commit a known-good baseline before modifying features.
- [ ] Use small, descriptive commits.

Video: [Git and GitHub — 0 Experience to Professional in 1 Tutorial (Part 1)](https://www.youtube.com/watch?v=hrTQipWp6co&t=6s)

## 6. GitHub Integration and CodeRabbit

- [ ] Create/push the fork and verify repository visibility.
- [ ] Add `.coderabbit.yaml` from this pack to the repository root (merge with an existing config if present).
- [ ] Install/enable CodeRabbit for the repository using its official website and GitHub permission flow.
- [ ] Open a pull request for each feature branch and review CodeRabbit findings.
- [ ] Fix confirmed correctness/security issues; do not blindly accept every suggestion.
- [ ] Run tests locally after applying review feedback.

CodeRabbit: https://www.coderabbit.ai

Video: [Getting started with CodeRabbit: From Setup through Your First PR](https://www.youtube.com/watch?v=0tuf3tAkRFo)

## Final pre-submit gate

- [ ] Public repository URL is correct and contains attribution/licence.
- [ ] Deployed application URL has been opened in a private/incognito browser and smoke-tested.
- [ ] No API keys, `.env` files, database files or user data are committed.
- [ ] README explains capabilities and limitations honestly.
- [ ] Demo shows one high-risk case, one benign/ambiguous case and the no-LLM fallback.
- [ ] LinkedIn post is ready if required by the event.
