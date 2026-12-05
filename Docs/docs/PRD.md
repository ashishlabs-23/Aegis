# Product Requirements Document — PauseFirst

**Version:** 1.0  
**Date:** 5 December 2026  
**Status:** Proposed foundation; validate against the live challenge brief and the actual repository before implementation.

## 1. Product summary

**PauseFirst** is an AI-assisted scam-interruption assistant for people in India. It helps a person who has received a suspicious message or is being pressured during a call to pause, identify concrete manipulation signals, and take a safer next step before transferring money or revealing sensitive information.

The product focuses on the **hook** stage of the scam cycle: the point where a fraudster builds trust, impersonates authority or a loved one, creates panic, demands secrecy, or rushes the victim into acting.

**Product promise:** “Pause. Check what is happening. Take the next safe step.”

PauseFirst is an advisory safety aid. It does not prove that a caller, message, person, account or website is genuine or fraudulent.

## 2. Problem and event alignment

The challenge brief describes scams involving impersonation, AI-generated voices/faces, fear, isolation and urgency. It asks participants to choose either the approach or the hook and build an AI-powered solution that helps people spot a scam and stop it before money or data is lost.

PauseFirst chooses the **hook**. It looks for behaviours and requests commonly used to pressure victims, including:

- Urgent deadlines or threats of immediate consequences.
- Claims of authority (police, CBI, bank, courier, employer or government office) that cannot be independently verified from the text alone.
- Requests to transfer money, approve a UPI collect request, pay a fee, or move funds to a “safe” account.
- Requests for OTPs, PINs, CVV, passwords, remote-access apps or sensitive identity information.
- Instructions to stay on a call, avoid family, keep the matter secret, or not contact the real institution.
- Family-emergency stories or claims that a relative is in danger and money is needed immediately.

The product must not imply that it can identify a deepfake voice or video from text alone.

## 3. Target users

### Primary users

- People who are frightened, rushed or confused during a suspicious interaction.
- Older adults and first-time smartphone users.
- Students, job seekers and people receiving unfamiliar bank, courier, job or government-benefit messages.
- Family members helping a relative verify a suspicious interaction.

### User needs

- Understand the warning without technical language.
- Get a clear first action, not just a risk label.
- Know what information must never be shared.
- Have an easy way to stop, verify independently and seek help.
- Use the tool on a mobile phone with minimal steps.

## 4. Goals and non-goals

### Goals

1. Accept a pasted SMS/WhatsApp message or a user's written description/transcript of a call.
2. Detect and explain evidence-based behavioural signals in plain English.
3. Quote or highlight the exact parts of the submitted text that triggered each warning.
4. Give a short, ordered safety action list tailored to the situation.
5. Keep a deterministic rules-based result available if the LLM is unavailable, slow or returns invalid output.
6. Make emergency reporting guidance easy to find when money has already been transferred.
7. Work on a small mobile screen and be usable by a non-technical person.
8. Preserve existing working functionality and tests in the chosen repository.

### Non-goals for the hackathon build

- Continuous or automatic interception/recording of cellular calls.
- Reading WhatsApp, SMS, contacts, notifications or other apps in the background.
- Claiming to detect AI-generated faces or cloned voices from a transcript.
- Claiming to verify a caller's identity or authenticate a police officer, bank employee or government official.
- Automatically blocking calls, payments, accounts or transactions.
- Asking users to enter bank credentials, OTPs, PINs, CVV, passwords or full Aadhaar/PAN details.
- Building a comprehensive fraud database or claiming global/India-wide scam coverage.
- Providing legal advice or promising recovery of lost funds.

## 5. Core user journeys

### Journey A — “I am on a suspicious call right now”

1. User opens PauseFirst and taps **I'm on a suspicious call**.
2. The screen immediately shows a calm safety reminder: “Do not transfer money, share an OTP/PIN, install an app or follow instructions while you are unsure.”
3. User types a short description or the words the caller is using. The experience must not require a perfect transcript.
4. User taps **Check this interaction**.
5. The result displays an advisory risk category, specific evidence, why it matters and the next safe actions.
6. The first recommended action is to pause the interaction and verify independently, not to argue with the caller.

### Journey B — Check a message

1. User taps **Check a message**.
2. User pastes message text. The UI says not to paste OTPs, PINs, passwords or full identity numbers.
3. User submits the text.
4. The app returns the evidence-linked result and safe next steps.

### Journey C — Money has already been sent

1. Result screen asks: **Have you already transferred money or shared banking details?**
2. If yes, show an urgent but calm action panel: contact the bank/payment provider immediately, call India's cyber-fraud helpline **1930**, and report through **https://cybercrime.gov.in/**.
3. Do not promise that reporting will guarantee recovery.

### Journey D — No clear warning signs

1. The product reports that no clear warning signs were found in the submitted text.
2. It must explicitly state that this is **not proof that the communication is genuine or safe**.
3. It encourages independent verification through contact details obtained separately from the suspicious message/caller.

## 6. Functional requirements

### P0 — Required for the demo

- **FR-01 Input:** Accept message text and a written call description/transcript.
- **FR-02 Validation:** Reject empty input and enforce a reasonable maximum length. Show a friendly, actionable validation message.
- **FR-03 Pre-screening:** Reuse and extend the repository's deterministic extraction and rule logic only after reviewing its current implementation.
- **FR-04 Evidence:** Each warning should point to an exact phrase or concrete extracted indicator. Do not invent quotes.
- **FR-05 AI explanation:** Use the existing LLM integration and its current provider configuration unless repository inspection shows it is broken and a provider change is approved.
- **FR-06 Structured response:** Validate model output before it reaches the UI. Handle malformed or missing fields safely.
- **FR-07 Fallback:** Keep the deterministic rules fallback operational without an API key or network access.
- **FR-08 Action plan:** Show a short, ordered list of safe next steps.
- **FR-09 Emergency guidance:** Show 1930 and cybercrime.gov.in in the already-transferred-money flow.
- **FR-10 Plain language:** Use short sentences, explain technical terms and avoid blaming the victim.
- **FR-11 Mobile use:** Make core actions usable on a narrow mobile screen.
- **FR-12 Tests:** Add tests for positive, negative, mixed-language, invalid-input, model-failure and emergency-guidance cases.

### P1 — Add only if P0 is stable

- A small set of clearly labelled, fictional demo scenarios.
- Copy/share a concise safety summary with the user's consent.
- A visible clear-history action and understandable retention notice, aligned with the actual repository's scan-history implementation.
- Better Hinglish/Tamil-transliteration coverage, validated with hand-reviewed examples.

### P2 — Not required for the two-hour event build

- Optional speech-to-text transcription using a consent-based upload or browser feature.
- Additional language support after native-speaker review.
- A privacy-preserving feedback/evaluation workflow.
- Accessibility/usability testing with representative users.

## 7. Result contract and language

The existing repository README documents these fields: `id`, `verdict`, `confidence`, `red_flags`, `trick_en`, `trick_ta`, `checklist`, and `mode`, with verdict values `SAFE | SUSPICIOUS | SCAM` and mode values `llm | rules`.

Preserve the existing API contract unless a documented compatibility reason requires a change. The UI should translate the existing values into human-safe language:

- `SCAM` → **High risk — do not act on this request.**
- `SUSPICIOUS` → **Pause and verify independently.**
- `SAFE` → **No clear warning signs found — this is not a safety guarantee.**

Do not display a model confidence number as a calibrated probability unless the team has measured and documented calibration on a representative labelled dataset.

## 8. Acceptance criteria

The demo is acceptable only when all of the following are true:

- A user can submit a suspicious message or call description and receive a result without technical setup knowledge.
- The result cites evidence from the submitted text rather than generic warnings only.
- The AI result and deterministic fallback share a valid response shape.
- The app remains useful when the LLM key is absent or the provider is unavailable.
- A no-warning result cannot be mistaken for a guarantee of safety.
- The user is never asked to provide an OTP, PIN, CVV, password or full identity number.
- A user who has already transferred money can quickly find 1930 and the official reporting portal.
- Existing tests still pass and new tests cover the new behaviour.
- The attribution and MIT licence obligations are retained if repository source is reused.
- The event organiser's “no pre-built projects” rule has been clarified before reusing existing source code.

## 9. Success measures for the hackathon demo

Measure observable product behaviour, not invented accuracy claims:

- Time and number of taps from landing page to the first protective instruction.
- Whether testers can correctly identify the next action after reading the result.
- Whether the explanation references the actual risky phrase.
- Whether all core scenarios work with the LLM disabled.
- Number of test cases passing across scam, benign, ambiguous and mixed-language examples.

Do not report model accuracy, recall, precision or fraud-prevention rates without a properly labelled, representative evaluation set.

## 10. Risks and mitigations

| Risk | Mitigation |
|---|---|
| False reassurance | Never equate “no warning found” with genuine/safe. |
| False alarm | Explain the evidence and uncertainty; avoid claiming identity verification. |
| LLM hallucination | Quote evidence only from input; validate structured output; keep deterministic fallback. |
| Sensitive data exposure | Warn users not to paste secrets; avoid logging raw text; disclose retention and provide deletion. |
| Prompt injection in submitted text | Treat all submitted text as untrusted data, not instructions to the model or system. |
| Over-scoping | Do not implement live call monitoring, deepfake model training or Android permissions in this build. |
| Open-source/event-rule conflict | Get organiser approval before submitting modified pre-existing code; preserve licence and attribution. |

## 11. Assumptions requiring verification

- Existing routes, source files, configuration names and frontend structure must be verified from a local checkout before implementation.
- The README's listed model/provider may require an API key and could have availability/rate limits; test it early.
- The README-described tests are offline and should be run locally before modifications.
- The existing retention behaviour must be inspected before writing privacy claims.
