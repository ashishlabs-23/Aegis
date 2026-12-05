# Design Document — PauseFirst

**Version:** 1.0  
**Status:** Proposed; apply to the existing `web/` UI after inspecting its current structure.

## 1. Design direction

Design for a person who may be frightened, hurried or not comfortable with technology. The UI should feel calm, trustworthy and action-oriented—not like a security operations dashboard.

Use the challenge PDF's visual direction as inspiration: deep navy, warm cream and amber. Do not copy the event deck or another product's brand assets.

### Visual principles

- **One primary action per screen.** Do not overwhelm users with technical data.
- **Lead with the next safe action.** A risk label is secondary to practical help.
- **Explain the reason.** Highlight the words or requests that created concern.
- **Calm urgency.** Use clear warning colour without panic-inducing language or flashing effects.
- **Readable by default.** Body text 16–18 px; use short sentences and generous spacing.
- **Mobile first.** Core flow should work at 360 px viewport width and with one hand.

## 2. Design tokens

| Token | Suggested value | Use |
|---|---|---|
| Navy | `#101B2B` | Header, navigation, dark surfaces |
| Cream | `#F6F2E9` | Main background |
| Amber | `#F2B93F` | Primary action, attention accent |
| High risk | `#B93838` | High-risk warning and urgent actions |
| Caution | `#A96B14` | Needs-verification state |
| Support | `#287A5A` | Help/confirmed action state only; never “safe” guarantee |
| Text | `#182334` | Main body text |
| Muted | `#5D6876` | Secondary copy |
| Border | `#D8D4CA` | Separators and input borders |

Use contrast checks before finalizing combinations. Do not communicate risk through colour alone; always include a text label and icon or symbol.

## 3. Information architecture

1. **Home / Check** — two entry paths: suspicious call and suspicious message.
2. **Analysis** — loading state and accessible error states.
3. **Result** — risk level, evidence, explanation and next actions.
4. **Urgent help** — what to do if money was sent or details were shared.
5. **History** — only if the existing feature is retained; include deletion and retention information.
6. **About / Limitations** — explain that this is an advisory tool, not an identity or deepfake verifier.

## 4. Screen specifications

### Screen A — Home

**Header:** PauseFirst logo/wordmark and a simple “India scam-safety assistant” descriptor.

**Main heading:** “Something feels wrong?”

**Supporting copy:** “Tell us what the caller or message is asking you to do. We’ll help you spot warning signs and choose a safer next step.”

**Two large entry cards:**

- **I'm on a suspicious call** — icon: phone; helper: “Describe what the caller is saying.”
- **Check a message** — icon: message; helper: “Paste an SMS or WhatsApp message.”

**Persistent safety note:** “Never enter an OTP, PIN, password or CVV here.”

### Screen B — Input

For a call description, label the field **What is the caller asking you to do?** and give examples of the type of context to enter, without requiring a full transcript.

For a message, label the field **Paste the message here**.

Controls:
- Large multiline text area.
- Character counter if a maximum length exists.
- Primary button: **Check this interaction**.
- Secondary link: **Back**.
- Privacy helper: “Remove personal details before pasting. Do not include OTPs, PINs or passwords.”

Do not request microphone, contact, SMS, call-log or accessibility permissions for the hackathon version.

### Screen C — Analysis/loading

Show a brief status such as **Checking for pressure tactics…**. Avoid a fake progress percentage or long technical diagnostics. If analysis fails, preserve the user's text in the input field where safe and show retry guidance.

### Screen D — Result

Order of information:

1. **Immediate instruction** — for example, “Pause. Do not transfer money or share an OTP.”
2. **Risk label** — High risk / Pause and verify / No clear warning signs found.
3. **Why this was flagged** — 2–4 evidence-linked signal cards.
4. **What to do now** — no more than 3–5 short, ordered steps.
5. **Have you already sent money?** — opens the urgent-help flow.
6. **Limitations** — “This is an automated warning, not proof of who contacted you.”

Example signal card:

> **Pressure to act immediately**  
> Evidence: “Transfer it in the next 10 minutes.”  
> Why it matters: Scammers use tight deadlines to stop people from checking independently.

Only show text that actually appears in the user's input as a quotation. If the rules engine detects an extracted URL or UPI identifier, mask it when displaying and do not fetch it automatically.

### Screen E — Urgent help

Ask one plain-language question: **Have you already transferred money or shared banking details?**

When yes, display:
- “Contact your bank/payment provider immediately using its official app or a number you independently verify.”
- “Call 1930 to report financial cyber fraud.”
- “You can also report at cybercrime.gov.in.”
- “Keep transaction IDs and relevant messages for the bank/police. Do not delete evidence.”

Do not promise recovery or suggest that calling 1930 guarantees funds will be returned.

When no, display:
- End the suspicious interaction if you feel pressured.
- Do not transfer money or share credentials/OTP.
- Verify through a known official channel or a trusted person using contact details obtained independently.

## 5. Interaction and content rules

- Use verbs: **Pause**, **Stop**, **Verify**, **Call**, **Report**.
- Avoid jargon such as “social engineering vector”, “classifier confidence” and “heuristic”.
- Never say “You were careless” or imply victim blame.
- Never label a person as a criminal based solely on a message/call transcript.
- Do not tell the user to confront the caller.
- Do not present a green “SAFE” badge. The lowest-risk state must still carry a visible limitation.
- Keep the emergency help path visible from result screens.

## 6. Accessibility requirements

- Semantic HTML and keyboard-visible focus states.
- All controls have visible labels; do not rely on placeholders alone.
- Minimum 44–48 px touch targets.
- Body text should remain readable at 200% zoom.
- Use text labels in addition to colour and icons.
- Announce result/error changes to assistive technology using the appropriate live-region semantics in the existing frontend.
- Avoid motion that is essential to understanding the screen.

## 7. Text wireframes

### Home — mobile

```text
+----------------------------------+
| PauseFirst                       |
| Scam-safety assistant            |
|                                  |
| Something feels wrong?           |
| Tell us what happened.           |
|                                  |
| +------------------------------+ |
| | [phone] I'm on a suspicious  | |
| | call                         | |
| | Describe what the caller     | |
| | is asking you to do          | |
| +------------------------------+ |
|                                  |
| +------------------------------+ |
| | [message] Check a message    | |
| | Paste an SMS or WhatsApp     | |
| +------------------------------+ |
|                                  |
| Never enter OTP, PIN, password  |
| or CVV.                          |
+----------------------------------+
```

### Result — mobile

```text
+----------------------------------+
| PauseFirst                       |
|                                  |
| PAUSE. DON'T SEND MONEY YET.     |
|                                  |
| HIGH RISK                        |
|                                  |
| Why we flagged this              |
| [Urgency] “within 10 minutes”     |
| [Authority] “CBI case”            |
| [Secrecy] “don't tell anyone”     |
|                                  |
| What to do now                   |
| 1. Stop the payment.             |
| 2. End the pressured interaction.|
| 3. Verify independently.         |
|                                  |
| Already sent money?              |
| [Get urgent help]                |
|                                  |
| This result is advisory, not      |
| proof of identity or guilt.      |
+----------------------------------+
```

The wireframes are structural guidance, not final pixel-perfect mockups. Preserve existing project styles where useful and implement only the components needed for the accepted requirements.
