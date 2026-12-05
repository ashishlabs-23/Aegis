/* Aegis frontend — vanilla JS (text-safe DOM rendering) */
"use strict";
const $ = (id) => document.getElementById(id);

const API_BASE = /^(aegis-hustle\.web\.app|aegis-hustle\.firebaseapp\.com)$/i.test(
  window.location.hostname
)
  ? "https://aegis-scam-assistant.onrender.com"
  : "";

let lang = "en";
let entryMode = "call";
let homeMode = "call";
let currentScan = null;
let alertsEnabled = false;

const HOME_PLACEHOLDERS = {
  call: "Describe what the caller is asking, or paste a suspicious message\u2026",
  message: "Paste the suspicious SMS or WhatsApp message (without OTPs or PINs)\u2026",
  link: "Paste the suspicious link or URL text to inspect as text\u2026",
  upi: "Describe the UPI collect request, fee, or OTP prompt\u2026",
  offer: "Paste the job, loan, task, or prize offer text\u2026",
};

const ENTRY_COPY = {
  call: {
    label: "What is the caller asking you to do?",
    helper: "Describe what the caller is asking \u2014 no full transcript needed.",
    placeholder: "Example: Caller says they are from CBI / bank KYC, claims my account will be blocked in 10 minutes, and tells me not to tell anyone\u2026",
  },
  message: {
    label: "Paste the suspicious SMS or WhatsApp message",
    helper: "Remove personal details like your name or account number first.",
    placeholder: "Paste the SMS, WhatsApp message, or email text here\u2026",
  },
  link: {
    label: "Paste the message containing the link or URL",
    helper: "Links are inspected as text only and never opened or fetched.",
    placeholder: "Paste the message or link text (e.g. bit.ly/... or lookalike domain)\u2026",
  },
  upi: {
    label: "Describe the UPI, fee, or OTP request",
    helper: "Never enter your real OTP, PIN, or CVV \u2014 describe the request instead.",
    placeholder: "Example: Buyer sent a UPI collect request saying I need to enter my PIN to receive a refund\u2026",
  },
  offer: {
    label: "Paste the job, loan, or prize offer",
    helper: "Watch for upfront registration fees or guaranteed daily income claims.",
    placeholder: "Paste the work-from-home, lottery, or instant loan message\u2026",
  },
};

/* Clearly fictional, synthetic demo scenarios (P1.1) */
const DEMO_SCENARIOS = {
  arrest: {
    mode: "call",
    text: "[Fictional example] Caller claims to be a CBI officer saying my Aadhaar is linked to a parcel case. Says I am under digital arrest, must stay on the line, do not tell family, and transfer Rs 45,000 via UPI immediately.",
  },
  kyc: {
    mode: "message",
    text: "[Fictional example] URGENT: Your bank KYC has expired today. Your account will be blocked within 24 hours. Update immediately at https://bit.ly/demo-kyc-check or call +91 90000 00001.",
  },
  upi: {
    mode: "upi",
    text: "[Fictional example] Buyer says they sent Rs 5,000 by mistake and sent a UPI collect request to verify@exampleupi. Asking me to approve the request and enter UPI PIN for refund.",
  },
  job: {
    mode: "offer",
    text: "[Fictional example] Part-time job work from home: earn Rs 3,000 daily liking videos! Pay a small registration fee of Rs 499 at https://tinyurl.com/demo-job-offer to unlock tasks.",
  },
  benign: {
    mode: "message",
    text: "[Fictional example] Your A/c XX1234 is credited with Rs. 2,500.00 on 05-Dec-26 via NEFT. Available balance: Rs. 18,400.00.",
  },
};

const VERDICT_META = {
  SCAM: {
    cls: "v-scam",
    pill: "High risk",
    headline: "High risk \u2014 do not act on this request.",
    immediate: "Pause. Do not transfer money, share an OTP/PIN, or install any app.",
  },
  SUSPICIOUS: {
    cls: "v-suspicious",
    pill: "Caution",
    headline: "Pause and verify independently.",
    immediate: "Stop and check through an official app or trusted person before acting.",
  },
  SAFE: {
    cls: "v-safe",
    pill: "No clear warning",
    headline: "No clear warning signs found \u2014 not proof this is genuine or safe.",
    immediate: "Automated checks can miss scams. Never share OTPs, PINs, or passwords.",
  },
};

/* ---------- toast ---------- */
let toastTimer = null;
function toast(msg, isErr) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.toggle("err", !!isErr);
  t.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.add("hidden"), 4000);
}

/* ---------- reduced-motion scroll helper ---------- */
function scrollBehavior() {
  return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ? "auto"
    : "smooth";
}

/* ---------- tabs ---------- */
document.querySelectorAll("nav button").forEach((b) => {
  b.addEventListener("click", () => {
    resetClearConfirm();
    document.querySelectorAll("nav button").forEach((x) => {
      x.classList.remove("active");
      x.removeAttribute("aria-current");
    });
    document.querySelectorAll(".tab").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
    b.setAttribute("aria-current", "page");
    const panel = $("tab-" + b.dataset.tab);
    if (panel) panel.classList.add("active");
    if (b.dataset.tab === "history") loadHistory();
  });
});

function showTab(name) {
  const btn = document.querySelector(`nav button[data-tab="${name}"]`);
  if (btn) btn.click();
}

if ($("brand-home")) {
  $("brand-home").addEventListener("click", (e) => {
    e.preventDefault();
    const homeTab = $("tab-home");
    if (homeTab && !homeTab.classList.contains("active")) {
      showTab("home");
    }
    window.scrollTo({top: 0, behavior: scrollBehavior()});
  });
}

if ($("urgent-back-scan")) {
  $("urgent-back-scan").addEventListener("click", () => {
    showTab("scan");
    const hub = $("scanner-hub");
    if (hub) hub.scrollIntoView({behavior: scrollBehavior(), block: "center"});
    const input = $("scan-input");
    if (input) input.focus({preventScroll: true});
  });
}

/* ---------- home quick-launch & navigation ---------- */
document.querySelectorAll(".home-mode-btn[data-home-mode]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const mode = btn.dataset.homeMode;
    homeMode = ENTRY_COPY[mode] ? mode : "call";
    document.querySelectorAll(".home-mode-btn").forEach((b) => {
      const active = b.dataset.homeMode === homeMode;
      b.classList.toggle("active", active);
      b.setAttribute("aria-pressed", active ? "true" : "false");
    });
    const quickInput = $("home-quick-input");
    if (quickInput && HOME_PLACEHOLDERS[homeMode]) {
      quickInput.placeholder = HOME_PLACEHOLDERS[homeMode];
    }
  });
});

if ($("home-quick-input")) {
  $("home-quick-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      const goBtn = $("home-quick-go");
      if (goBtn) goBtn.click();
    }
  });
}

if ($("home-quick-go")) {
  $("home-quick-go").addEventListener("click", () => {
    showTab("scan");
    selectMode(homeMode, false);
    const quickInput = $("home-quick-input");
    const draft = quickInput ? quickInput.value.trim() : "";
    const scanInput = $("scan-input");
    if (draft && scanInput) {
      scanInput.value = draft;
      const charCount = $("char-count");
      if (charCount) charCount.textContent = draft.length + " / 8000";
    }
    const hub = $("scanner-hub");
    if (hub) hub.scrollIntoView({behavior: scrollBehavior(), block: "center"});
    if (scanInput) scanInput.focus({preventScroll: true});
  });
}

document.querySelectorAll("[data-home-jump-mode]").forEach((card) => {
  card.addEventListener("click", () => {
    showTab("scan");
    selectMode(card.dataset.homeJumpMode, true);
    const hub = $("scanner-hub");
    if (hub) hub.scrollIntoView({behavior: scrollBehavior(), block: "center"});
    const scanInput = $("scan-input");
    if (scanInput) scanInput.focus({preventScroll: true});
  });
});

document.querySelectorAll("[data-home-tab], [data-footer-tab]").forEach((el) => {
  el.addEventListener("click", () => {
    const targetTab = el.dataset.homeTab || el.dataset.footerTab;
    if (!targetTab) return;
    showTab(targetTab);
    window.scrollTo({top: 0, behavior: scrollBehavior()});
  });
});

function apiFetch(path, opts) {
  return fetch(API_BASE + path, Object.assign({credentials: "include"}, opts || {}));
}

/* ---------- channel mode switching ---------- */
function selectMode(mode, shouldFocus) {
  const isGmail = mode === "gmail";
  entryMode = isGmail ? "gmail" : (ENTRY_COPY[mode] ? mode : "call");
  document.querySelectorAll(".channel-tab").forEach((tab) => {
    const active = tab.dataset.mode === entryMode;
    tab.classList.toggle("active", active);
    tab.setAttribute("aria-selected", active ? "true" : "false");
  });
  const textPane = $("text-scan-pane");
  const gmailPane = $("gmail-panel");
  if (textPane) textPane.classList.toggle("hidden", isGmail);
  if (gmailPane) gmailPane.classList.toggle("hidden", !isGmail);
  if (isGmail) {
    refreshGmailUi();
    return;
  }
  const copy = ENTRY_COPY[entryMode];
  $("scan-label").textContent = copy.label;
  $("scan-helper").textContent = copy.helper;
  $("scan-input").placeholder = copy.placeholder;
  if (shouldFocus) $("scan-input").focus();
}

document.querySelectorAll(".channel-tab").forEach((tab) => {
  tab.addEventListener("click", () => selectMode(tab.dataset.mode, true));
});

/* ---------- triage cards on landing page ---------- */
document.querySelectorAll(".triage-card[data-jump-mode]").forEach((card) => {
  card.addEventListener("click", () => {
    selectMode(card.dataset.jumpMode, true);
    $("scanner-hub").scrollIntoView({behavior: scrollBehavior(), block: "center"});
  });
});

$("jump-urgent-card").addEventListener("click", () => {
  showTab("urgent");
  window.scrollTo({top: 0, behavior: scrollBehavior()});
});

/* ---------- fictional demo chips ---------- */
document.querySelectorAll(".demo-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    const demo = DEMO_SCENARIOS[chip.dataset.demo];
    if (!demo) return;
    selectMode(demo.mode, false);
    $("scan-input").value = demo.text;
    $("char-count").textContent = demo.text.length + " / 8000";
    $("scan-btn").click();
  });
});

/* ---------- character counter ---------- */
$("scan-input").addEventListener("input", () => {
  const len = $("scan-input").value.length;
  $("char-count").textContent = len + " / 8000";
});

/* ---------- opt-in scam alert notifications ---------- */
function syncNotifyBtn() {
  const btn = $("notify-btn");
  if (!btn) return;
  const supported = typeof Notification !== "undefined";
  if (!supported) {
    btn.classList.add("hidden");
    return;
  }
  const on = alertsEnabled && Notification.permission === "granted";
  btn.classList.toggle("active", on);
  btn.setAttribute("aria-pressed", on ? "true" : "false");
  btn.textContent = on ? "Alerts: on" : "Alerts: off";
}

if ($("notify-btn")) {
  $("notify-btn").addEventListener("click", async () => {
    if (typeof Notification === "undefined") {
      toast("Browser notifications are not supported here.", true);
      return;
    }
    if (Notification.permission === "granted") {
      alertsEnabled = !alertsEnabled;
      syncNotifyBtn();
      toast(alertsEnabled ? "High-risk scam alerts enabled." : "Alerts paused.");
      return;
    }
    const perm = await Notification.requestPermission();
    alertsEnabled = perm === "granted";
    syncNotifyBtn();
    toast(alertsEnabled ? "High-risk scam alerts enabled." : "Notification permission not granted.", !alertsEnabled);
  });
  syncNotifyBtn();
}

function maybeNotifyScam(scan) {
  if (!alertsEnabled || typeof Notification === "undefined" || Notification.permission !== "granted") return;
  if (scan.verdict !== "SCAM") return;
  try {
    new Notification("Aegis High-Risk Alert", {
      body: "Pause. Do not transfer money, share an OTP/PIN, or stay on a pressured call.",
    });
  } catch (e) {
    /* ignore browser restriction */
  }
}

/* ---------- status ---------- */
async function refreshStatus() {
  const badge = $("status-badge");
  try {
    const s = await (await apiFetch("/api/status")).json();
    const storeTag = s.store ? " \u00b7 " + s.store : "";
    if (badge) {
      badge.textContent = (s.llm ? "\u25cf AI online" : "\u25cb rules mode") + storeTag;
      badge.dataset.state = s.llm ? "online" : "rules";
      badge.title = (s.llm ? "AI analysis enabled" : "Offline rules-based analysis active") + " (" + s.backend + ")";
    }
    window.__aegisGmailState = {configured: !!s.gmail_configured, connected: !!s.gmail_connected};
    refreshGmailUi();
    $("history-count").textContent = s.scans ? s.scans + " check" + (s.scans > 1 ? "s" : "") + " stored" : "No stored checks";
    const clearBtn = $("clear-history-btn");
    if (clearBtn) clearBtn.classList.toggle("hidden", !s.scans);
    if (!s.scans) resetClearConfirm();
  } catch (e) {
    if (badge) {
      badge.textContent = "\u25cb offline";
      badge.dataset.state = "offline";
    }
  }
}
refreshStatus();
setInterval(refreshStatus, 30000);

/* ---------- language toggle ---------- */
document.querySelectorAll(".lang-toggle button").forEach((b) => {
  b.addEventListener("click", () => {
    document.querySelectorAll(".lang-toggle button").forEach((x) => {
      x.classList.remove("active");
      x.setAttribute("aria-pressed", "false");
    });
    b.classList.add("active");
    b.setAttribute("aria-pressed", "true");
    lang = b.dataset.lang;
    if (currentScan) renderTrick(currentScan);
  });
});

/* ---------- defang URLs for safe plain-text display (P0.15) ---------- */
function defangText(str) {
  return String(str || "").replace(/https?:\/\//gi, (m) =>
    m.toLowerCase() === "https://" ? "hxxps://" : "hxxp://"
  );
}

/* ---------- client-side fallback (only if /api/scan is 404 on static hosting) ---------- */
function clientFallbackScan(text) {
  const rules = [
    {re: /\b(urgent|urgently|immediately|account blocked|within 24 hours|last chance|final notice|turant|udane|avasaram)\b/i, cat: "pressure/urgency", hook: "Manufactured Urgency", why: "Artificial urgency stops you from verifying independently.", w: 20},
    {re: /\b(rbi|cbi|police|cyber police|customs|income tax|digital arrest|kyc department|bank manager|fedex|trai)\b/i, cat: "fake authority", hook: "Authority Impersonation", why: "Claims of authority to force compliance.", w: 25},
    {re: /\b(otp|cvv|upi|collect request|pay now|processing fee|registration fee|anydesk|teamviewer|quicksupport|install app)\b/i, cat: "money/payment demand", hook: "Payment / Credential / Remote-Access Demand", why: "Demands for payment, fees, OTPs, or remote-access apps.", w: 25},
    {re: /\b(do not tell|don't tell|keep secret|stay on the line|don't disconnect|yarukkum solladha)\b/i, cat: "secrecy pressure", hook: "Isolation & Secrecy", why: "Asking you to keep it secret blocks you from asking for help.", w: 20},
    {re: /\b(lottery|prize|work from home|part-time job|double your money|daily income)\b/i, cat: "too-good offer", hook: "Too-Good-To-Be-True Lure", why: "Offers that sound too good to be true usually are.", w: 20},
    {re: /(https?:\/\/[^\s<>"]+|bit\.ly\/[^\s<>"]+|tinyurl\.com\/[^\s<>"]+)/i, cat: "link", hook: "Deceptive / Off-Domain Link", why: "Unknown or shortened links can lead to phishing pages.", w: 25},
  ];
  const flags = [];
  const hooks = [];
  let score = 0;
  const protective = /\b(do not|don't|never)\s+share\b/i.test(text);
  rules.forEach((r) => {
    const m = text.match(r.re);
    if (!m) return;
    if (r.cat === "money/payment demand" && m[0].toLowerCase() === "otp" && protective) return;
    score += r.w;
    flags.push({phrase: m[0], category: r.cat, why: r.why});
    if (!hooks.includes(r.hook)) hooks.push(r.hook);
  });
  const verdict = score >= 60 ? "SCAM" : score >= 30 ? "SUSPICIOUS" : "SAFE";
  return {
    id: "local-" + Date.now(),
    verdict,
    confidence: Math.min(95, 40 + score),
    red_flags: flags,
    hooks_detected: hooks,
    trick_en: flags.length
      ? "Warning signs were detected in this text. Pause and verify through an official channel before acting."
      : "No clear warning signs were found in this text. This is not proof it is genuine or safe.",
    trick_ta: "",
    checklist: [
      "Pause. Never share OTPs, bank passwords, or UPI PINs with anyone.",
      "Do not click unknown links; verify through the official app or website.",
      "If money was sent, contact your bank immediately, call 1930, and report at cybercrime.gov.in.",
    ],
    mode: "client-rules",
  };
}

/* ---------- scan ---------- */
$("scan-btn").addEventListener("click", async () => {
  const text = $("scan-input").value.trim();
  if (!text) {
    toast("Please describe the call or paste a message first.", true);
    $("scan-input").focus();
    return;
  }
  const btn = $("scan-btn");
  btn.disabled = true;
  btn.textContent = "Checking for pressure tactics\u2026";
  try {
    const r = await apiFetch("/api/scan", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({text}),
    });
    let scan;
    if (r.status === 404) {
      scan = clientFallbackScan(text);
    } else {
      if (!r.ok) throw new Error(await r.text());
      scan = await r.json();
    }
    currentScan = scan;
    renderResult(scan);
    maybeNotifyScam(scan);
    refreshStatus();
  } catch (e) {
    toast("Check failed: " + (e.message || "network error"), true);
  } finally {
    btn.disabled = false;
    btn.textContent = "Check this interaction";
  }
});

function verdictClass(v) {
  return (VERDICT_META[v] || VERDICT_META.SUSPICIOUS).cls;
}

function renderResult(scan) {
  const box = $("result");
  box.textContent = "";
  box.classList.remove("hidden");

  const meta = VERDICT_META[scan.verdict] || VERDICT_META.SUSPICIOUS;

  /* 1. Verdict + Immediate Action */
  const banner = document.createElement("div");
  banner.className = "verdict-banner " + meta.cls;

  const top = document.createElement("div");
  top.className = "v-top";
  const pill = document.createElement("span");
  pill.className = "v-pill";
  pill.textContent = meta.pill;
  top.appendChild(pill);

  const headline = document.createElement("div");
  headline.className = "v-headline";
  headline.textContent = meta.headline;

  const immediate = document.createElement("p");
  immediate.className = "v-immediate";
  immediate.textContent = meta.immediate;

  banner.append(top, headline, immediate);
  box.appendChild(banner);

  const body = document.createElement("div");
  body.className = "result-body";

  /* 2. Strongest secondary section: What to do now */
  const nextActions = document.createElement("div");
  nextActions.className = "result-next-actions";
  const h3 = document.createElement("h3");
  h3.textContent = "What to do now";
  nextActions.appendChild(h3);
  const ol = document.createElement("ol");
  ol.className = "ordered-steps";
  (scan.checklist || []).slice(0, 5).forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    ol.appendChild(li);
  });
  nextActions.appendChild(ol);
  body.appendChild(nextActions);

  /* 3. Prominent decision branch: Already sent money? */
  const branch = document.createElement("div");
  branch.className = scan.verdict === "SCAM" ? "urgent-branch urgent-highlight" : "urgent-branch";
  const bq = document.createElement("p");
  bq.className = "urgent-branch-q";
  bq.textContent = "Have you already transferred money or shared banking details?";
  const btns = document.createElement("div");
  btns.className = "branch-btns";
  const yesBtn = document.createElement("button");
  yesBtn.type = "button";
  yesBtn.className = "btn-branch";
  yesBtn.setAttribute("aria-expanded", "false");
  yesBtn.textContent = "Yes \u2014 I already sent money / shared details";
  const noBtn = document.createElement("button");
  noBtn.type = "button";
  noBtn.className = "btn-branch";
  noBtn.setAttribute("aria-expanded", "false");
  noBtn.textContent = "No \u2014 not yet";
  const panel = document.createElement("div");
  panel.className = "branch-panel hidden";

  yesBtn.addEventListener("click", () => {
    yesBtn.classList.add("active-yes");
    noBtn.classList.remove("active-no");
    yesBtn.setAttribute("aria-expanded", "true");
    noBtn.setAttribute("aria-expanded", "false");
    panel.className = "branch-panel urgent";
    panel.textContent = "";
    const intro = document.createElement("strong");
    intro.textContent = "Take these steps right away:";
    const ul = document.createElement("ul");
    [
      "Contact your bank or payment provider immediately using its official app or official website number to freeze your account, card, or UPI.",
      "Call 1930 (India\u2019s national cyber-fraud helpline).",
      "Report the incident at https://cybercrime.gov.in/ with transaction IDs and screenshots.",
      "Keep all messages, call logs, and receipts \u2014 do not delete evidence.",
    ].forEach((step) => {
      const li = document.createElement("li");
      li.textContent = step;
      ul.appendChild(li);
    });
    const note = document.createElement("p");
    note.className = "recovery-note";
    note.textContent = "Note: Reporting quickly gives authorities the best chance to act, though recovery of funds cannot be guaranteed.";
    panel.append(intro, ul, note);
  });

  noBtn.addEventListener("click", () => {
    noBtn.classList.add("active-no");
    yesBtn.classList.remove("active-yes");
    noBtn.setAttribute("aria-expanded", "true");
    yesBtn.setAttribute("aria-expanded", "false");
    panel.className = "branch-panel";
    panel.textContent = "";
    const intro = document.createElement("strong");
    intro.textContent = "Good \u2014 you can stop this now:";
    const ul = document.createElement("ul");
    [
      "End the pressured call or stop replying to the message.",
      "Do not transfer money, approve any UPI collect request, or share OTPs/PINs.",
      "If you still want to check, contact the real organisation or a trusted family member using a number you look up independently.",
    ].forEach((step) => {
      const li = document.createElement("li");
      li.textContent = step;
      ul.appendChild(li);
    });
    panel.append(intro, ul);
  });

  btns.append(yesBtn, noBtn);
  branch.append(bq, btns, panel);
  body.appendChild(branch);

  /* 4. Supporting explanation & evidence */
  const evidence = document.createElement("div");
  evidence.className = "result-evidence";

  const h2 = document.createElement("h3");
  h2.textContent = "What may be happening";
  evidence.appendChild(h2);
  const trick = document.createElement("p");
  trick.className = "trick-text";
  trick.id = "trick-text";
  evidence.appendChild(trick);
  renderTrickInto(scan, trick);

  const hooks = scan.hooks_detected || [];
  if (hooks.length) {
    const hh = document.createElement("h3");
    hh.textContent = "Behavioral hooks detected";
    evidence.appendChild(hh);
    const hrow = document.createElement("div");
    hrow.className = "hooks-row";
    hooks.forEach((hk) => {
      const tag = document.createElement("span");
      tag.className = "hook-pill";
      tag.textContent = hk;
      hrow.appendChild(tag);
    });
    evidence.appendChild(hrow);
  }

  const h1 = document.createElement("h3");
  h1.textContent = "Why this was flagged";
  evidence.appendChild(h1);
  const flags = scan.red_flags || [];
  if (!flags.length) {
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = "No specific pressure phrases or suspicious links were matched in the text.";
    evidence.appendChild(p);
  } else {
    flags.forEach((f) => {
      const d = document.createElement("div");
      d.className = "flag";
      const q = document.createElement("blockquote");
      q.textContent = "\u201c" + defangText(f.phrase) + "\u201d";
      const fmeta = document.createElement("div");
      fmeta.className = "meta";
      const chip = document.createElement("span");
      chip.className = "chip";
      chip.textContent = f.category;
      const why = document.createElement("span");
      why.className = "why";
      why.textContent = f.why;
      fmeta.append(chip, why);
      d.append(q, fmeta);
      evidence.appendChild(d);
    });
  }

  body.appendChild(evidence);

  /* 5. Actions, plain-English mode note & limitations */
  const actions = document.createElement("div");
  actions.className = "result-actions";
  const copyBtn = document.createElement("button");
  copyBtn.type = "button";
  copyBtn.className = "btn-ghost";
  copyBtn.textContent = "Copy advisory card";
  copyBtn.addEventListener("click", () => copyCard(scan.id));
  const mode = document.createElement("span");
  mode.className = "mode-note";
  mode.textContent = scan.mode === "llm"
    ? "Checked with AI + safety rules (quotes verified)"
    : "Checked with offline safety rules (no AI needed)";
  actions.append(copyBtn, mode);
  body.appendChild(actions);

  const limit = document.createElement("p");
  limit.className = "result-limit";
  limit.textContent = "Advisory only: Text analysis cannot verify a caller\u2019s identity or detect deepfake voice or video.";
  body.appendChild(limit);

  box.appendChild(body);
  box.scrollIntoView({behavior: scrollBehavior(), block: "nearest"});
}

function renderTrick(scan) {
  const el = $("trick-text");
  if (el) renderTrickInto(scan, el);
}

function renderTrickInto(scan, el) {
  const raw = (lang === "ta" && scan.trick_ta) ? scan.trick_ta : scan.trick_en;
  el.textContent = defangText(raw);
  el.lang = lang === "ta" ? "ta" : "en";
}

function buildLocalAdvisoryCard(scan) {
  const verdict = (scan && scan.verdict) || "SUSPICIOUS";
  const labels = {
    SCAM: "HIGH RISK \u2014 Do not act on this request",
    SUSPICIOUS: "PAUSE \u2014 Verify independently before acting",
    SAFE: "No clear warning signs found (not a safety guarantee)",
  };
  const label = labels[verdict] || (VERDICT_META[verdict] ? VERDICT_META[verdict].headline : verdict);
  const lines = [`Aegis advisory (${verdict}): ${label}`];
  const flags = (scan && scan.red_flags) || [];
  if (flags.length) {
    lines.push("Warning signs found:");
    flags.slice(0, 8).forEach((f) => {
      lines.push(`  - "${defangText(f.phrase)}" [${f.category}]`);
    });
  }
  lines.push("");
  lines.push(
    "Advisory: This is an automated screening (not a safety guarantee), not legal or " +
    "financial advice. Verify suspicious messages through official channels before acting. " +
    "Never share OTPs, PINs, or bank details. If money was sent, call 1930 or report at cybercrime.gov.in."
  );
  return lines.join("\n");
}

async function copyCard(id) {
  try {
    let text;
    if (String(id).startsWith("local-")) {
      if (!currentScan) throw new Error("advisory card unavailable");
      text = buildLocalAdvisoryCard(currentScan);
    } else {
      const r = await apiFetch("/api/card/" + encodeURIComponent(id));
      if (!r.ok) throw new Error(await r.text());
      text = await r.text();
    }
    await navigator.clipboard.writeText(text);
    toast("Advisory card copied.");
  } catch (e) {
    toast("Couldn\u2019t copy: " + (e.message || "clipboard unavailable"), true);
  }
}

/* ---------- history ---------- */
function resetClearConfirm() {
  const btn = $("clear-history-btn");
  const cancelBtn = $("cancel-clear-btn");
  if (btn) {
    btn.dataset.confirm = "idle";
    btn.textContent = "Clear all history";
  }
  if (cancelBtn) {
    cancelBtn.classList.add("hidden");
  }
}

if ($("cancel-clear-btn")) {
  $("cancel-clear-btn").addEventListener("click", () => {
    resetClearConfirm();
  });
}

if ($("clear-history-btn")) {
  $("clear-history-btn").addEventListener("click", async () => {
    const btn = $("clear-history-btn");
    const cancelBtn = $("cancel-clear-btn");
    if (btn.dataset.confirm !== "armed") {
      btn.dataset.confirm = "armed";
      btn.textContent = "Confirm clear all?";
      if (cancelBtn) cancelBtn.classList.remove("hidden");
      return;
    }
    try {
      const r = await apiFetch("/api/scans", {method: "DELETE"});
      if (!r.ok) throw new Error(await r.text());
      resetClearConfirm();
      toast("All local check history cleared.");
      loadHistory();
      refreshStatus();
    } catch (e) {
      toast("Couldn\u2019t clear history: " + (e.message || "network error"), true);
    }
  });
}

async function loadHistory() {
  const list = $("history-list");
  list.textContent = "";
  const loading = document.createElement("div");
  loading.className = "history-state history-loading";
  loading.setAttribute("role", "status");
  loading.textContent = "Loading recent checks\u2026";
  list.appendChild(loading);

  try {
    const r = await apiFetch("/api/scans");
    if (!r.ok) throw new Error(await r.text());
    const scans = await r.json();
    list.textContent = "";
    if (!scans.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "No checks saved yet. Run a check on the Check tab.";
      list.appendChild(empty);
      return;
    }
    scans.forEach((s) => {
      const item = document.createElement("div");
      item.className = "hitem";

      const openBtn = document.createElement("button");
      openBtn.type = "button";
      openBtn.className = "h-open";

      const top = document.createElement("span");
      top.className = "h-top";
      const chip = document.createElement("span");
      chip.className = "vchip " + verdictClass(s.verdict);
      chip.textContent = (VERDICT_META[s.verdict] || VERDICT_META.SUSPICIOUS).pill;
      top.appendChild(chip);

      const excerpt = document.createElement("span");
      excerpt.className = "h-excerpt";
      excerpt.textContent = defangText(s.excerpt);

      const time = document.createElement("span");
      time.className = "h-time";
      const ts = typeof s.created_at === "number" ? s.created_at * 1000 : s.created_at;
      const d = new Date(ts);
      time.textContent = isNaN(d.getTime()) ? String(s.created_at) : d.toLocaleString();

      openBtn.append(top, excerpt, time);
      openBtn.addEventListener("click", () => openScan(s.id));

      const del = document.createElement("button");
      del.type = "button";
      del.className = "h-del";
      del.setAttribute("aria-label", "Delete this check");
      del.textContent = "Delete";
      del.addEventListener("click", async () => {
        try {
          const delResp = await apiFetch("/api/scans/" + encodeURIComponent(s.id), {method: "DELETE"});
          if (!delResp.ok) throw new Error(await delResp.text());
          loadHistory();
          refreshStatus();
        } catch (err) {
          toast("Delete failed: " + (err.message || "network error"), true);
        }
      });

      item.append(openBtn, del);
      list.appendChild(item);
    });
  } catch (e) {
    list.textContent = "";
    const errDiv = document.createElement("div");
    errDiv.className = "history-state history-error";
    errDiv.setAttribute("role", "alert");
    const msg = document.createElement("p");
    msg.textContent = "Couldn\u2019t load history \u2014 check if the server is reachable.";
    const retryBtn = document.createElement("button");
    retryBtn.type = "button";
    retryBtn.className = "btn-ghost";
    retryBtn.textContent = "Try again";
    retryBtn.addEventListener("click", () => loadHistory());
    errDiv.append(msg, retryBtn);
    list.appendChild(errDiv);
  }
}

async function openScan(id) {
  try {
    const r = await apiFetch("/api/scans/" + encodeURIComponent(id));
    if (!r.ok) throw new Error(await r.text());
    const scan = await r.json();
    currentScan = scan;
    showTab("scan");
    renderResult(scan);
  } catch (e) {
    toast("Couldn\u2019t load check: " + (e.message || "network error"), true);
  }
}

/* ---------- Gmail read-only integration (Phase 1) ---------- */
function refreshGmailUi() {
  const st = window.__aegisGmailState || {configured: false, connected: false};
  const connectBtn = $("gmail-connect-btn");
  const refreshBtn = $("gmail-refresh-btn");
  const disconnectBtn = $("gmail-disconnect-btn");
  const note = $("gmail-status-note");
  if (!connectBtn || !note) return;

  if (!st.configured && !st.connected) {
    note.textContent = "Gmail OAuth is not configured on this server yet (set GOOGLE_OAUTH_CLIENT_ID & GOOGLE_OAUTH_CLIENT_SECRET).";
  } else if (st.connected) {
    note.textContent = "Gmail connected (read-only). Pick one email below to scan a redacted copy.";
  } else {
    note.textContent = "Not connected. Click Connect Gmail to choose a single email for read-only scanning.";
  }
  connectBtn.classList.toggle("hidden", !!st.connected);
  if (refreshBtn) refreshBtn.classList.toggle("hidden", !st.connected);
  if (disconnectBtn) disconnectBtn.classList.toggle("hidden", !st.connected);
}

async function loadGmailMessages() {
  const list = $("gmail-list");
  if (!list) return;
  list.textContent = "Loading recent emails\u2026";
  try {
    const r = await apiFetch("/api/gmail/messages");
    if (!r.ok) throw new Error(await r.text());
    const data = await r.json();
    const msgs = data.messages || [];
    list.textContent = "";
    if (!msgs.length) {
      const empty = document.createElement("p");
      empty.className = "muted";
      empty.textContent = "No recent messages found.";
      list.appendChild(empty);
      return;
    }
    msgs.forEach((m) => {
      const row = document.createElement("div");
      row.className = "gmail-item";
      const meta = document.createElement("div");
      meta.className = "gmail-meta";
      const subj = document.createElement("div");
      subj.className = "gmail-subj";
      subj.textContent = m.subject || "(no subject)";
      const from = document.createElement("div");
      from.className = "gmail-from";
      from.textContent = (m.from || "") + (m.date ? " \u00b7 " + m.date : "");
      meta.append(subj, from);

      const scanBtn = document.createElement("button");
      scanBtn.type = "button";
      scanBtn.className = "gmail-scan-btn";
      scanBtn.textContent = "Scan this email";
      scanBtn.addEventListener("click", () => scanGmailMessage(m.id, scanBtn));
      row.append(meta, scanBtn);
      list.appendChild(row);
    });
  } catch (e) {
    list.textContent = "";
    toast("Couldn\u2019t load Gmail messages: " + (e.message || "error"), true);
  }
}

async function scanGmailMessage(id, btn) {
  if (btn) { btn.disabled = true; btn.textContent = "Scanning\u2026"; }
  try {
    const r = await apiFetch("/api/gmail/messages/" + encodeURIComponent(id) + "/scan", {method: "POST"});
    if (!r.ok) throw new Error(await r.text());
    const scan = await r.json();
    currentScan = scan;
    renderResult(scan);
    maybeNotifyScam(scan);
    refreshStatus();
  } catch (e) {
    toast("Email scan failed: " + (e.message || "error"), true);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = "Scan this email"; }
  }
}

if ($("gmail-connect-btn")) {
  $("gmail-connect-btn").addEventListener("click", async () => {
    try {
      const r = await apiFetch("/api/gmail/connect");
      if (!r.ok) throw new Error(await r.text());
      const data = await r.json();
      if (data.auth_url) window.location.href = data.auth_url;
    } catch (e) {
      toast("Gmail connect unavailable: " + (e.message || "error"), true);
    }
  });
}

if ($("gmail-refresh-btn")) {
  $("gmail-refresh-btn").addEventListener("click", loadGmailMessages);
}

if ($("gmail-disconnect-btn")) {
  $("gmail-disconnect-btn").addEventListener("click", async () => {
    try {
      const r = await apiFetch("/api/gmail/disconnect", {method: "POST"});
      if (!r.ok) throw new Error(await r.text());
      const list = $("gmail-list");
      if (list) list.textContent = "";
      toast("Gmail disconnected and Gmail data deleted.");
      refreshStatus();
    } catch (e) {
      toast("Disconnect failed: " + (e.message || "error"), true);
    }
  });
}

(function handleOAuthReturn() {
  try {
    const qs = new URLSearchParams(window.location.search);
    if (qs.get("tab") === "scan") {
      showTab("scan");
      if (qs.get("gmail") === "connected") {
        selectMode("gmail", false);
        loadGmailMessages();
      }
    }
  } catch (e) {
    /* ignore */
  }
})();
