"""Playwright UI shell & Home + Slices 2-5 verification suite for Aegis.

Covers SPEC.md §6 and SPEC_SLICES_3_TO_5.md §5 across (360x780), (390x844),
(768x1024), and (1280x800):
  - Home Page (M4): #tab-home default landing view, R2 project overview
    sections (what Aegis is, India scam context, local rules + optional AI,
    limitations & honesty rules, MIT license & ScamLens attribution),
    English-only static copy, safety & honesty invariants (no deepfake claims,
    no "safe" guarantee wording, neutral slate low-risk card, zero URL
    fetching), and clean navigation to Check, History, and Urgent help.
  - Slice 2 Shell: zero horizontal overflow, zero header overlap, >= 44px touch
    targets, #status-badge visible at all 4 widths, aria-current="page" &
    #brand-home, keyboard Tab order + :focus-visible + skip-link non-occlusion.
  - Slice 3 Trust & How-it-works: #trust-strip 2x2 on 360px (with #scanner-hub
    visible above the fold) and 4 columns on 1280px, #how-heading 3 steps,
    and .how-limitation deepfake/identity limitation.
  - Slice 4 Scanner & Result Hierarchy: #secrets-cue, .demo-chip >= 44px,
    .lang-toggle aria-pressed + non-color active state, verbatim contract
    strings (.privacy-note, .result-limit), guided result ordering
    (verdict -> .result-next-actions -> .urgent-branch -> .result-evidence),
    Yes/No aria-expanded, Tamil toggle, URL defanging (hxxps://), and neutral
    slate SAFE result.
  - Slice 5 Urgent Help & History: standalone Urgent help, #urgent-back-scan
    focus/non-occlusion, valid <button class="h-open"> cards (no block
    children), defanged excerpts, single-click .h-del, two-step #clear-history-btn
    + #cancel-clear-btn abort, and History error/retry recovery.
"""
from __future__ import annotations

import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parents[1]
VIEWPORTS = [(360, 780), (390, 844), (768, 1024), (1280, 800)]


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_for_server(url: str, proc: subprocess.Popen[str], timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    last_err: Exception | None = None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            out, err = proc.communicate()
            raise RuntimeError(
                f"uvicorn exited early with code {proc.returncode}\nSTDOUT:\n{out}\nSTDERR:\n{err}"
            )
        try:
            with opener.open(f"{url}/api/status", timeout=1.0) as resp:
                if resp.status == 200:
                    return
        except Exception as exc:
            last_err = exc
        time.sleep(0.15)
    raise RuntimeError(f"uvicorn did not become ready at {url}: {last_err}")


@pytest.fixture(scope="module")
def live_server(tmp_path_factory: pytest.TempPathFactory):
    data_dir = tmp_path_factory.mktemp("aegis_ui_data")
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"

    env = os.environ.copy()
    env["AEGIS_SERVE_UI"] = "1"
    env["SCAMLENS_DATA"] = str(data_dir)
    for var in ("NVIDIA_API_KEY", "AEGIS_USE_FIRESTORE", "GOOGLE_APPLICATION_CREDENTIALS"):
        env.pop(var, None)

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "scamlens.app:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=str(PROJECT_ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        _wait_for_server(base_url, proc)
        yield base_url
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=["--no-proxy-server"])
        try:
            yield b
        finally:
            b.close()


@pytest.fixture()
def page(browser, live_server: str):
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = context.new_page()
    pg.goto(live_server, wait_until="domcontentloaded")
    pg.wait_for_function(
        """() => {
            const b = document.getElementById('status-badge');
            return b && /rules mode|AI online|offline/i.test(b.textContent || '');
        }""",
        timeout=5000,
    )
    try:
        yield pg
    finally:
        context.close()


def _parse_rgb(color_str: str) -> tuple[int, int, int]:
    m = re.search(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", color_str)
    if not m:
        raise AssertionError(f"Unexpected CSS color format: {color_str!r}")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


# ------------------------------------------------------------------ Slice 2
@pytest.mark.parametrize("width,height", VIEWPORTS)
def test_responsive_shell_overflow_overlap_targets_and_status(
    page, live_server: str, width: int, height: int
):
    page.set_viewport_size({"width": width, "height": height})
    page.goto(live_server, wait_until="domcontentloaded")
    page.wait_for_function(
        """() => {
            const b = document.getElementById('status-badge');
            return b && /rules mode|AI online/i.test(b.textContent || '');
        }""",
        timeout=5000,
    )

    badge = page.locator("#status-badge")
    assert badge.is_visible(), f"#status-badge hidden at {width}x{height}"
    badge_text = (badge.text_content() or "").strip()
    assert "rules mode" in badge_text or "AI online" in badge_text, (
        f"Unexpected #status-badge text at {width}x{height}: {badge_text!r}"
    )

    for tab in ("home", "scan", "urgent", "history"):
        page.locator(f'nav button[data-tab="{tab}"]').click()
        assert page.locator(f"#tab-{tab}").evaluate(
            "el => el.classList.contains('active')"
        ), f"#tab-{tab} did not activate at {width}x{height}"

        overflow = page.evaluate(
            """() => ({
                docScroll: document.documentElement.scrollWidth,
                bodyScroll: document.body.scrollWidth,
                inner: window.innerWidth,
            })"""
        )
        assert overflow["docScroll"] <= overflow["inner"], (
            f"Horizontal overflow on tab={tab} at {width}x{height}: "
            f"docScroll={overflow['docScroll']} > innerWidth={overflow['inner']}"
        )
        assert overflow["bodyScroll"] <= overflow["inner"], (
            f"Body horizontal overflow on tab={tab} at {width}x{height}: "
            f"bodyScroll={overflow['bodyScroll']} > innerWidth={overflow['inner']}"
        )

        controls = page.evaluate(
            """() => {
                const selectors = [
                    '#brand-home',
                    'nav button[data-tab="home"]',
                    'nav button[data-tab="scan"]',
                    'nav button[data-tab="history"]',
                    'nav button[data-tab="urgent"]',
                    '#notify-btn',
                    '#status-badge',
                ];
                const items = [];
                for (const sel of selectors) {
                    const el = document.querySelector(sel);
                    if (!el) continue;
                    const cs = getComputedStyle(el);
                    if (cs.display === 'none' || cs.visibility === 'hidden' || el.classList.contains('hidden')) {
                        continue;
                    }
                    const r = el.getBoundingClientRect();
                    items.push({
                        sel,
                        left: r.left,
                        right: r.right,
                        top: r.top,
                        bottom: r.bottom,
                        width: r.width,
                        height: r.height,
                        innerWidth: window.innerWidth,
                    });
                }
                return items;
            }"""
        )

        seen_selectors = {c["sel"] for c in controls}
        for required in (
            "#brand-home",
            'nav button[data-tab="home"]',
            'nav button[data-tab="scan"]',
            'nav button[data-tab="history"]',
            'nav button[data-tab="urgent"]',
            "#status-badge",
        ):
            assert required in seen_selectors, (
                f"Expected visible navbar element {required} missing at {width}x{height}"
            )

        for item in controls:
            assert item["width"] > 0 and item["height"] > 0, (
                f"Zero-sized element {item['sel']} at {width}x{height}"
            )
            assert item["left"] >= -0.5 and item["right"] <= item["innerWidth"] + 0.5, (
                f"{item['sel']} escapes viewport [0, {item['innerWidth']}] at {width}x{height}: "
                f"left={item['left']}, right={item['right']}"
            )
            if item["sel"] != "#status-badge":
                assert item["height"] >= 44.0, (
                    f"{item['sel']} touch target height {item['height']} < 44 at {width}x{height}"
                )

        for i, a in enumerate(controls):
            for b in controls[i + 1 :]:
                overlaps = (
                    a["left"] < b["right"] - 0.5
                    and a["right"] > b["left"] + 0.5
                    and a["top"] < b["bottom"] - 0.5
                    and a["bottom"] > b["top"] + 0.5
                )
                assert not overlaps, (
                    f"Overlap on tab={tab} at {width}x{height} between {a['sel']} {a} and {b['sel']} {b}"
                )

        if tab == "home":
            home_targets = page.evaluate(
                """() => {
                    const selectors = [
                        '#home-quick-go',
                        '.home-quick-urgent',
                        '.home-mode-btn',
                        '.home-primary-cta',
                        '.home-emergency-btn',
                        '.home-faq-item summary',
                    ];
                    const items = [];
                    for (const sel of selectors) {
                        for (const el of document.querySelectorAll(sel)) {
                            const r = el.getBoundingClientRect();
                            items.push({
                                sel,
                                text: (el.textContent || '').trim().slice(0, 40),
                                left: r.left,
                                right: r.right,
                                width: r.width,
                                height: r.height,
                                innerWidth: window.innerWidth,
                            });
                        }
                    }
                    return items;
                }"""
            )
            assert home_targets, f"Expected Home interactive targets at {width}x{height}"
            for t in home_targets:
                assert t["width"] > 0 and t["height"] >= 44.0, (
                    f"Home touch target {t['sel']} ({t['text']!r}) height {t['height']} < 44 at {width}x{height}"
                )
                assert t["left"] >= -0.5 and t["right"] <= t["innerWidth"] + 0.5, (
                    f"Home element {t['sel']} ({t['text']!r}) escapes viewport at {width}x{height}: {t}"
                )


def test_navigation_aria_current_and_brand_home(page):
    home_btn = page.locator('nav button[data-tab="home"]')
    scan_btn = page.locator('nav button[data-tab="scan"]')
    history_btn = page.locator('nav button[data-tab="history"]')
    urgent_btn = page.locator('nav button[data-tab="urgent"]')

    assert home_btn.get_attribute("aria-current") == "page"
    assert scan_btn.get_attribute("aria-current") is None
    assert history_btn.get_attribute("aria-current") is None
    assert urgent_btn.get_attribute("aria-current") is None
    assert page.locator("#tab-home").is_visible()
    assert not page.locator("#tab-scan").is_visible()

    active_styles = home_btn.evaluate(
        "el => ({ weight: parseInt(getComputedStyle(el).fontWeight, 10), shadow: getComputedStyle(el).boxShadow })"
    )
    assert active_styles["weight"] >= 700
    assert active_styles["shadow"] != "none"

    scan_btn.click()
    assert scan_btn.get_attribute("aria-current") == "page"
    assert home_btn.get_attribute("aria-current") is None
    assert history_btn.get_attribute("aria-current") is None
    assert urgent_btn.get_attribute("aria-current") is None
    assert page.locator("#tab-scan").is_visible()

    urgent_btn.click()
    assert urgent_btn.get_attribute("aria-current") == "page"
    assert home_btn.get_attribute("aria-current") is None
    assert scan_btn.get_attribute("aria-current") is None
    assert history_btn.get_attribute("aria-current") is None
    assert page.locator("#tab-urgent").is_visible()

    history_btn.click()
    assert history_btn.get_attribute("aria-current") == "page"
    assert home_btn.get_attribute("aria-current") is None
    assert scan_btn.get_attribute("aria-current") is None
    assert urgent_btn.get_attribute("aria-current") is None
    assert page.locator("#tab-history").is_visible()

    page.locator("#brand-home").click()
    assert home_btn.get_attribute("aria-current") == "page"
    assert scan_btn.get_attribute("aria-current") is None
    assert history_btn.get_attribute("aria-current") is None
    assert urgent_btn.get_attribute("aria-current") is None
    assert page.locator("#tab-home").is_visible()


@pytest.mark.parametrize("width,height", [(390, 844), (1280, 800)])
def test_keyboard_tab_order_focus_visible_and_skip_link(
    page, live_server: str, width: int, height: int
):
    page.set_viewport_size({"width": width, "height": height})
    page.goto(live_server, wait_until="domcontentloaded")
    page.wait_for_function(
        """() => {
            const b = document.getElementById('status-badge');
            return b && /rules mode|AI online/i.test(b.textContent || '');
        }""",
        timeout=5000,
    )

    notify_visible = page.locator("#notify-btn").is_visible()
    expected = [
        ("a.skip-link", "skip-link"),
        ("#brand-home", "brand-home"),
        ('nav button[data-tab="home"]', "home"),
        ('nav button[data-tab="scan"]', "scan"),
        ('nav button[data-tab="history"]', "history"),
        ('nav button[data-tab="urgent"]', "urgent"),
    ]
    if notify_visible:
        expected.append(("#notify-btn", "notify-btn"))

    for selector, label in expected:
        page.keyboard.press("Tab")
        info = page.evaluate(
            """(sel) => {
                const active = document.activeElement;
                const target = document.querySelector(sel);
                const cs = active ? getComputedStyle(active) : null;
                const r = active ? active.getBoundingClientRect() : null;
                return {
                    matches: active === target,
                    tag: active ? active.tagName : null,
                    id: active ? active.id : null,
                    cls: active ? active.className : null,
                    outlineStyle: cs ? cs.outlineStyle : null,
                    outlineWidth: cs ? parseFloat(cs.outlineWidth) : 0,
                    rect: r ? { left: r.left, top: r.top, right: r.right, bottom: r.bottom } : null,
                };
            }""",
            selector,
        )
        assert info["matches"], (
            f"Tab order mismatch at {width}x{height} for {label} ({selector}): "
            f"got tag={info['tag']} id={info['id']} cls={info['cls']}"
        )
        assert info["outlineStyle"] not in (None, "none") and info["outlineWidth"] > 0, (
            f"Missing :focus-visible outline on {selector} at {width}x{height}: "
            f"outlineStyle={info['outlineStyle']}, outlineWidth={info['outlineWidth']}"
        )
        if selector == "a.skip-link":
            assert info["rect"]["left"] >= 0 and info["rect"]["top"] >= 0, (
                f".skip-link not visibly positioned on focus at {width}x{height}: {info['rect']}"
            )

    page.goto(live_server, wait_until="domcontentloaded")
    page.keyboard.press("Tab")
    assert page.evaluate(
        "() => document.activeElement === document.querySelector('a.skip-link')"
    )
    page.evaluate("() => window.scrollTo(0, 600)")
    page.keyboard.press("Enter")
    page.wait_for_function(
        """() => {
            const topbar = document.querySelector('.topbar').getBoundingClientRect();
            const h1 = document.querySelector('main#top h1').getBoundingClientRect();
            return document.activeElement && document.activeElement.id === 'top'
                && h1.top >= topbar.bottom - 1.0;
        }""",
        timeout=3000,
    )

    skip_state = page.evaluate(
        """() => {
            const topbar = document.querySelector('.topbar').getBoundingClientRect();
            const h1 = document.querySelector('main#top h1').getBoundingClientRect();
            return {
                activeId: document.activeElement ? document.activeElement.id : null,
                topbarBottom: topbar.bottom,
                h1Top: h1.top,
            };
        }"""
    )
    assert skip_state["activeId"] == "top"
    assert skip_state["h1Top"] >= skip_state["topbarBottom"] - 1.0


# ------------------------------------------------------------------ Slice 3
def test_slice3_trust_strip_above_fold_and_how_it_works(page, live_server: str):
    # Check 360x780 & 390x844: 2x2 grid + #scanner-hub visible/partially visible above fold
    for width, height in ((360, 780), (390, 844)):
        page.set_viewport_size({"width": width, "height": height})
        page.goto(live_server, wait_until="domcontentloaded")
        page.locator('nav button[data-tab="scan"]').click()

        layout = page.evaluate(
            """() => {
                const strip = document.getElementById('trust-strip');
                const items = Array.from(document.querySelectorAll('#trust-strip .trust-item')).map(el => {
                    const r = el.getBoundingClientRect();
                    return { left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height };
                });
                const scanner = document.getElementById('scanner-hub').getBoundingClientRect();
                return {
                    stripExists: !!strip,
                    items,
                    scannerTop: scanner.top,
                    innerHeight: window.innerHeight,
                    scrollWidth: document.documentElement.scrollWidth,
                    innerWidth: window.innerWidth,
                };
            }"""
        )
        assert layout["stripExists"], "#trust-strip missing"
        assert layout["scrollWidth"] <= layout["innerWidth"], f"Overflow at {width}x{height}"
        items = layout["items"]
        assert len(items) == 4, f"Expected 4 trust items, got {len(items)}"
        # 2x2 verification: row 0 = items[0..1], row 1 = items[2..3]
        assert abs(items[0]["top"] - items[1]["top"]) < 5.0
        assert items[1]["left"] > items[0]["right"] - 1.0
        assert items[2]["top"] > items[0]["bottom"] - 1.0
        assert abs(items[2]["top"] - items[3]["top"]) < 5.0
        assert items[3]["left"] > items[2]["right"] - 1.0
        assert layout["scannerTop"] < layout["innerHeight"], (
            f"#scanner-hub pushed below fold at {width}x{height}: top={layout['scannerTop']} >= {layout['innerHeight']}"
        )

    # Check 1280x800: 4 columns on one row + How it works + .how-limitation
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(live_server, wait_until="domcontentloaded")
    page.locator('nav button[data-tab="scan"]').click()
    desktop_items = page.evaluate(
        """() => Array.from(document.querySelectorAll('#trust-strip .trust-item')).map(el => {
            const r = el.getBoundingClientRect();
            return { left: r.left, right: r.right, top: r.top, bottom: r.bottom };
        })"""
    )
    assert len(desktop_items) == 4
    tops = [i["top"] for i in desktop_items]
    assert max(tops) - min(tops) < 5.0, f"Desktop trust strip did not render in 1 row: {desktop_items}"
    for idx in range(3):
        assert desktop_items[idx + 1]["left"] > desktop_items[idx]["right"] - 1.0

    assert (page.locator("#how-heading").text_content() or "").strip() == "How Aegis works"
    assert page.locator(".steps-grid .step-card").count() == 3
    limitation_text = (page.locator(".how-limitation").text_content() or "").strip()
    assert "Text analysis cannot verify a caller\u2019s identity or detect deepfake voice or video." in limitation_text


# ------------------------------------------------------------------ Slice 4
def test_slice4_scanner_hierarchy_results_defang_tamil_and_safe(page):
    page.locator('nav button[data-tab="scan"]').click()
    assert page.locator("#tab-scan").is_visible()

    # Shared Content Contract strings on Check tab
    assert (page.locator("#brand-home .brand-sub").text_content() or "").strip() == (
        "Pause. See the pressure. Take the next safe step."
    )
    assert (page.locator("#tab-scan h1").text_content() or "").strip() == (
        "Pause. See the pressure. Take the next safe step."
    )

    safety_text = page.locator(".safety-banner").text_content() or ""
    assert "Never enter or share an OTP, PIN, password, CVV" in safety_text
    assert "Do not transfer money while under pressure." in safety_text

    privacy_text = page.locator(".privacy-note").text_content() or ""
    assert "Remove personal details before submitting." in privacy_text
    assert "Links are inspected as text and never opened by Aegis" in privacy_text

    footer_text = page.locator(".site-footer").text_content() or ""
    assert "Text analysis cannot detect deepfake voice or video." in footer_text
    assert "Try a fictional example:" in (page.locator(".demo-label").text_content() or "")

    # #secrets-cue visible
    secrets_cue = page.locator("#secrets-cue")
    assert secrets_cue.is_visible()
    assert "never enter OTPs, PINs, passwords, CVVs, or full ID numbers" in (
        secrets_cue.text_content() or ""
    )

    # .demo-chip height >= 44px on mobile and desktop
    for width, height in ((360, 780), (1280, 800)):
        page.set_viewport_size({"width": width, "height": height})
        chip_heights = page.evaluate(
            """() => Array.from(document.querySelectorAll('.demo-chip')).map(
                el => el.getBoundingClientRect().height
            )"""
        )
        assert chip_heights and all(h >= 44.0 for h in chip_heights), (
            f"Demo chip height < 44px at {width}x{height}: {chip_heights}"
        )

    # .lang-toggle aria-pressed + non-color active indicator
    en_btn = page.locator('.lang-toggle button[data-lang="en"]')
    ta_btn = page.locator('.lang-toggle button[data-lang="ta"]')
    assert en_btn.get_attribute("aria-pressed") == "true"
    assert ta_btn.get_attribute("aria-pressed") == "false"
    lang_active_style = en_btn.evaluate(
        "el => ({ weight: parseInt(getComputedStyle(el).fontWeight, 10), shadow: getComputedStyle(el).boxShadow })"
    )
    assert lang_active_style["weight"] >= 700
    assert lang_active_style["shadow"] != "none"

    # 1) data-demo="arrest" -> guided section ordering, urgent highlight, aria-expanded, Tamil, .result-limit
    page.locator('.demo-chip[data-demo="arrest"]').click()
    page.locator("#result .verdict-banner.v-scam").wait_for(state="visible", timeout=5000)

    assert page.locator("#scan-input").input_value().startswith("[Fictional example]")

    order = page.evaluate(
        """() => {
            const r = document.getElementById('result');
            const banner = r.querySelector('.verdict-banner');
            const nextActions = r.querySelector('.result-next-actions');
            const urgentBranch = r.querySelector('.urgent-branch.urgent-highlight');
            const evidence = r.querySelector('.result-evidence');
            if (!banner || !nextActions || !urgentBranch || !evidence) {
                return { ok: false, banner: !!banner, nextActions: !!nextActions, urgentBranch: !!urgentBranch, evidence: !!evidence };
            }
            const pos1 = banner.compareDocumentPosition(nextActions) & Node.DOCUMENT_POSITION_FOLLOWING;
            const pos2 = nextActions.compareDocumentPosition(urgentBranch) & Node.DOCUMENT_POSITION_FOLLOWING;
            const pos3 = urgentBranch.compareDocumentPosition(evidence) & Node.DOCUMENT_POSITION_FOLLOWING;
            return {
                ok: Boolean(pos1 && pos2 && pos3),
                nextHeading: nextActions.querySelector('h3')?.textContent?.trim(),
                evidenceText: evidence.textContent || '',
            };
        }"""
    )
    assert order["ok"], f"Result card guided ordering failed: {order}"
    assert order["nextHeading"] == "What to do now"
    assert "Why this was flagged" in order["evidenceText"]

    limit_text = (page.locator("#result .result-limit").text_content() or "").strip()
    assert "Text analysis cannot verify a caller\u2019s identity or detect deepfake voice or video." in limit_text

    # Urgent Yes/No branch aria-expanded toggles
    no_btn = page.get_by_role("button", name="No — not yet")
    yes_btn = page.get_by_role("button", name="Yes — I already sent money / shared details")
    assert no_btn.get_attribute("aria-expanded") == "false"
    assert yes_btn.get_attribute("aria-expanded") == "false"

    no_btn.click()
    assert no_btn.get_attribute("aria-expanded") == "true"
    assert yes_btn.get_attribute("aria-expanded") == "false"
    no_panel = page.locator("#result .branch-panel")
    assert no_panel.is_visible()
    assert "End the pressured call" in (no_panel.text_content() or "")

    yes_btn.click()
    assert yes_btn.get_attribute("aria-expanded") == "true"
    assert no_btn.get_attribute("aria-expanded") == "false"
    yes_panel = page.locator("#result .branch-panel.urgent")
    assert yes_panel.is_visible()
    yes_text = yes_panel.text_content() or ""
    assert "1930" in yes_text
    assert "cybercrime.gov.in" in yes_text
    assert "recovery of funds cannot be guaranteed" in yes_text.lower()

    # Tamil toggle syncs aria-pressed and switches #trick-text to Tamil
    ta_btn.click()
    assert ta_btn.get_attribute("aria-pressed") == "true"
    assert en_btn.get_attribute("aria-pressed") == "false"
    trick_ta = page.locator("#trick-text")
    assert trick_ta.get_attribute("lang") == "ta"
    ta_str = trick_ta.text_content() or ""
    assert any(0x0B80 <= ord(ch) <= 0x0BFF for ch in ta_str), f"Expected Tamil script, got: {ta_str!r}"

    en_btn.click()
    assert en_btn.get_attribute("aria-pressed") == "true"
    assert ta_btn.get_attribute("aria-pressed") == "false"
    assert page.locator("#trick-text").get_attribute("lang") == "en"

    # 2) data-demo="kyc" -> URL defanging across entire #result
    page.locator('.demo-chip[data-demo="kyc"]').click()
    page.locator("#result .verdict-banner.v-scam").wait_for(state="visible", timeout=5000)
    kyc_result_text = page.locator("#result").text_content() or ""
    assert "hxxps://bit.ly/demo-kyc-check" in kyc_result_text
    assert "https://bit.ly/demo-kyc-check" not in kyc_result_text

    # 3) data-demo="benign" -> neutral slate SAFE result (non-green)
    page.locator('.demo-chip[data-demo="benign"]').click()
    safe_banner = page.locator("#result .verdict-banner.v-safe")
    safe_banner.wait_for(state="visible", timeout=5000)
    assert (safe_banner.locator(".v-headline").text_content() or "").strip() == (
        "No clear warning signs found \u2014 not proof this is genuine or safe."
    )

    safe_colors = safe_banner.evaluate(
        """(el) => {
            const pill = el.querySelector('.v-pill');
            return {
                bannerBg: getComputedStyle(el).backgroundColor,
                bannerInk: getComputedStyle(el).color,
                pillBg: pill ? getComputedStyle(pill).backgroundColor : null,
                pillInk: pill ? getComputedStyle(pill).color : null,
            };
        }"""
    )
    for label, cstr in safe_colors.items():
        if not cstr:
            continue
        r, g, b = _parse_rgb(cstr)
        is_green_dominant = g > r + 15 and g > b + 15
        assert not is_green_dominant, (
            f"SAFE result {label} used green-dominant color {cstr}; must remain neutral slate"
        )


# ------------------------------------------------------------------ Slice 5
def test_slice5_urgent_standalone_and_history_lifecycle(page, live_server: str):
    # Reset DB history so count is deterministic
    del_resp = page.request.delete(f"{live_server}/api/scans")
    assert del_resp.ok

    # 1) Standalone Urgent help without scanning first
    page.goto(live_server, wait_until="domcontentloaded")
    page.locator('nav button[data-tab="urgent"]').click()
    urgent_tab = page.locator("#tab-urgent")
    assert urgent_tab.is_visible()
    urgent_text = urgent_tab.text_content() or ""
    assert "1930" in urgent_text
    assert "cybercrime.gov.in" in urgent_text
    assert "recovery cannot be guaranteed" in urgent_text.lower()

    portal_link = urgent_tab.locator('a[href="https://cybercrime.gov.in/"]')
    assert portal_link.count() == 1
    assert portal_link.get_attribute("target") == "_blank"
    rel_tokens = set((portal_link.get_attribute("rel") or "").split())
    assert {"noopener", "noreferrer"} <= rel_tokens

    # #urgent-back-scan returns to Check, focuses #scan-input, and leaves #scan-label unoccluded
    page.locator("#urgent-back-scan").click()
    assert page.locator('nav button[data-tab="scan"]').get_attribute("aria-current") == "page"
    page.wait_for_function(
        """() => {
            const active = document.activeElement;
            const topbar = document.querySelector('.topbar').getBoundingClientRect();
            const label = document.getElementById('scan-label').getBoundingClientRect();
            return active && active.id === 'scan-input' && label.top >= topbar.bottom - 1.0;
        }""",
        timeout=3000,
    )

    # 2) Seed 2 scans: one short URL scan (so excerpt < 120 chars contains URL) + one benign demo
    page.locator("#scan-input").fill(
        "URGENT: Account blocked today. Update bank KYC at https://bit.ly/demo-kyc-check"
    )
    page.locator("#scan-btn").click()
    page.locator("#result .verdict-banner").wait_for(state="visible", timeout=5000)

    page.locator('.demo-chip[data-demo="benign"]').click()
    page.locator("#result .verdict-banner.v-safe").wait_for(state="visible", timeout=5000)

    # 3) History tab: retention note, valid <button class="h-open">, defanged excerpt
    page.locator('nav button[data-tab="history"]').click()
    retention_text = page.locator("#tab-history .retention-note").text_content() or ""
    assert "SQLite" in retention_text
    assert "delete any item or clear all history" in retention_text

    page.locator("#history-list .hitem").nth(1).wait_for(state="visible", timeout=5000)
    assert page.locator("#history-list .hitem").count() == 2

    invalid_children = page.evaluate(
        """() => {
            const bad = [];
            for (const btn of document.querySelectorAll('#history-list button.h-open')) {
                if (btn.querySelector('div, p, h1, h2, h3, h4, h5, h6, ul, ol, section, article')) {
                    bad.push(btn.innerHTML);
                }
            }
            return bad;
        }"""
    )
    assert not invalid_children, f"Invalid block children inside button.h-open: {invalid_children}"

    excerpts = "\n".join(page.locator("#history-list .h-excerpt").all_text_contents())
    assert "hxxps://bit.ly/demo-kyc-check" in excerpts
    assert "https://bit.ly/demo-kyc-check" not in excerpts

    # Single-click .h-del deletes one item immediately (2 -> 1)
    page.locator("#history-list .h-del").first.click()
    page.wait_for_function(
        "() => document.querySelectorAll('#history-list .hitem').length === 1",
        timeout=5000,
    )

    # Two-step inline clear-all confirmation + #cancel-clear-btn abort
    clear_btn = page.locator("#clear-history-btn")
    cancel_btn = page.locator("#cancel-clear-btn")
    assert clear_btn.is_visible()
    assert clear_btn.get_attribute("data-confirm") == "idle"
    assert not cancel_btn.is_visible()

    clear_btn.click()
    assert clear_btn.get_attribute("data-confirm") == "armed"
    assert cancel_btn.is_visible()
    assert page.locator("#history-list .hitem").count() == 1

    cancel_btn.click()
    assert clear_btn.get_attribute("data-confirm") == "idle"
    assert not cancel_btn.is_visible()
    assert page.locator("#history-list .hitem").count() == 1

    # Confirm clear all (two clicks -> empty state)
    clear_btn.click()
    assert clear_btn.get_attribute("data-confirm") == "armed"
    clear_btn.click()
    page.locator("#history-list .empty").wait_for(state="visible", timeout=5000)
    assert "No checks saved yet" in (page.locator("#history-list .empty").text_content() or "")
    assert not clear_btn.is_visible()

    # 4) Offline / error retry state on History
    page.route("**/api/scans", lambda route: route.fulfill(status=500, body="Simulated error"))
    page.locator('nav button[data-tab="scan"]').click()
    page.locator('nav button[data-tab="history"]').click()
    err_box = page.locator("#history-list .history-error")
    err_box.wait_for(state="visible", timeout=5000)
    assert "Couldn\u2019t load history" in (err_box.text_content() or "")

    page.unroute("**/api/scans")
    err_box.get_by_role("button", name="Try again").click()
    page.locator("#history-list .empty").wait_for(state="visible", timeout=5000)
    assert err_box.count() == 0


# ------------------------------------------------------------------ Home Page (M4)
def test_home_default_landing_and_overview_sections(page):
    # 1) Home is default active landing view; Check, Urgent, History start inactive
    home_btn = page.locator('nav button[data-tab="home"]')
    assert home_btn.evaluate("el => el.classList.contains('active')")
    assert home_btn.get_attribute("aria-current") == "page"
    assert page.locator("#tab-home").evaluate("el => el.classList.contains('active')")
    assert page.locator("#tab-home").is_visible()

    for tab in ("scan", "urgent", "history"):
        btn = page.locator(f'nav button[data-tab="{tab}"]')
        assert not btn.evaluate("el => el.classList.contains('active')")
        assert btn.get_attribute("aria-current") is None
        assert not page.locator(f"#tab-{tab}").evaluate("el => el.classList.contains('active')")
        assert not page.locator(f"#tab-{tab}").is_visible()

    # 2) Visible Home <h1> & What Aegis is
    assert (page.locator("#tab-home h1").text_content() or "").strip() == (
        "Check First. Pause Before You Act."
    )
    home_text = page.locator("#tab-home").text_content() or ""
    assert "India Scam & Pressure Intervention Assistant" in home_text
    assert "advisory scam-interruption assistant for people in India" in home_text

    # 3) India scam context section
    ctx_heading = page.locator("#home-context-heading")
    assert ctx_heading.is_visible()
    assert page.locator(".home-context-card").count() == 6
    for needle in (
        "Digital Arrest",
        "Fake Bank KYC",
        "UPI Collect-Request",
        "Off-Domain Brand",
        "Task, Job & Instant-Loan",
        "Multilingual & Obfuscated",
    ):
        assert needle in home_text, f"Missing India scam context topic: {needle!r}"

    # 4) How local rules & optional AI work together
    arch_heading = page.locator("#home-architecture-heading")
    assert arch_heading.is_visible()
    assert page.locator(".home-step-card").count() == 3
    for needle in (
        "Local Secret Redaction",
        "Deterministic Rules & Lexical Inspection",
        "Optional AI Context + Rules Fallback",
    ):
        assert needle in home_text, f"Missing architecture step: {needle!r}"

    # 5) Limitations, honesty rules & FAQ accordion
    lim_heading = page.locator("#home-limitations-heading")
    assert lim_heading.is_visible()
    honesty_card = page.locator(".home-honesty-card")
    assert honesty_card.is_visible()
    honesty_text = honesty_card.text_content() or ""
    for needle in (
        "Advisory only:",
        "No deepfake voice or video detection:",
        "Text analysis cannot verify a caller\u2019s identity or detect deepfake voice or video.",
        "not proof this is genuine or safe.",
        "No benchmark accuracy claims:",
        "Synthetic demo scenarios:",
        "Never enter secrets:",
    ):
        assert needle in honesty_text, f"Missing honesty rule: {needle!r}"

    faq_items = page.locator(".home-faq-item")
    assert faq_items.count() == 5
    first_faq = faq_items.first
    assert first_faq.get_attribute("open") is None
    first_faq.locator("summary").click()
    assert first_faq.get_attribute("open") is not None
    first_faq.locator("summary").click()
    assert first_faq.get_attribute("open") is None

    # 6) MIT license & ScamLens attribution
    attr_heading = page.locator("#home-attribution-heading")
    assert attr_heading.is_visible()
    attr_card = page.locator(".home-attribution-card")
    assert attr_card.is_visible()
    attr_text = attr_card.text_content() or ""
    assert "MIT License" in attr_text
    assert "Mohamed Parvez Maharoof" in attr_text
    assert "ScamLens" in attr_text

    scamlens_link = attr_card.locator(
        'a[href="https://github.com/MOHAMEDPARVEZMAHAROOF/scamlens"]'
    )
    assert scamlens_link.count() == 1
    assert scamlens_link.get_attribute("target") == "_blank"
    assert {"noopener", "noreferrer"} <= set((scamlens_link.get_attribute("rel") or "").split())


def test_home_english_only_and_safety_honesty_invariants(page, live_server: str):
    home_text = page.locator("#tab-home").text_content() or ""
    footer_text = page.locator(".site-footer").text_content() or ""

    # 1) English-only static copy on #tab-home (zero Tamil Unicode script)
    tamil_chars = [ch for ch in home_text if 0x0B80 <= ord(ch) <= 0x0BFF]
    assert not tamil_chars, f"Unexpected Tamil script in #tab-home: {tamil_chars!r}"

    # 2) Explicit deepfake & identity limitations, zero affirmative deepfake claims
    assert (
        "Text analysis cannot verify a caller\u2019s identity or detect deepfake voice or video."
        in home_text
    )
    assert "Text analysis cannot detect deepfake voice or video." in footer_text
    combined_lower = f"{home_text}\n{footer_text}".lower()
    for forbidden in (
        "detects deepfake",
        "detect deepfake audio",
        "ai voice detection",
        "voice cloning detection",
        "verifies caller identity",
        "verify caller identity",
    ):
        assert forbidden not in combined_lower, f"Forbidden claim found: {forbidden!r}"

    # 3) Zero "safe" guarantee wording (while allowing "not proof this is genuine or safe")
    for guarantee_phrase in (
        "guaranteed safe",
        "100% safe",
        "stay safe",
        "confirmed safe",
        "is safe",
        "verdict: safe",
        "trusted \u2014",
    ):
        assert guarantee_phrase not in combined_lower, (
            f"Forbidden safety guarantee wording found: {guarantee_phrase!r}"
        )
    assert "not proof this is genuine or safe" in combined_lower

    # 4) Low-risk Home preview card uses neutral slate styling (never green)
    slate_card = page.locator(".home-example-slate")
    assert slate_card.is_visible()
    assert "No clear warning signs found \u2014 not proof this is genuine or safe." in (
        slate_card.text_content() or ""
    )
    slate_colors = slate_card.evaluate(
        """(el) => {
            const pill = el.querySelector('.home-pill-slate');
            return {
                cardBg: getComputedStyle(el).backgroundColor,
                cardBorder: getComputedStyle(el).borderTopColor,
                pillBg: pill ? getComputedStyle(pill).backgroundColor : null,
                pillInk: pill ? getComputedStyle(pill).color : null,
            };
        }"""
    )
    for label, cstr in slate_colors.items():
        if not cstr:
            continue
        r, g, b = _parse_rgb(cstr)
        assert not (g > r + 15 and g > b + 15), (
            f"Low-risk Home preview {label} used green-dominant color {cstr}; must be neutral slate"
        )

    # 5) Clicking #home-quick-go never fetches submitted URLs or triggers /api/scan
    requests: list[str] = []
    page.on("request", lambda req: requests.append(req.url))

    page.locator("#home-quick-input").fill("Check https://example.invalid/phish-test")
    page.locator("#home-quick-go").click()

    assert page.locator("#tab-scan").is_visible()
    assert not any("/api/scan" in url for url in requests), (
        f"#home-quick-go unexpectedly triggered /api/scan: {requests}"
    )
    assert not any("example.invalid" in url for url in requests), (
        f"Outbound URL fetch triggered: {requests}"
    )
    assert all(url.startswith(live_server) for url in requests), (
        f"Unexpected external network request: {requests}"
    )


def test_home_navigation_quick_launch_clue_cards_and_footer(page, live_server: str):
    # 1) Home quick-launch: mode selection + draft transfer via click without auto-scan
    post_scan_requests: list[str] = []
    history_requests: list[str] = []

    def _track_request(req) -> None:
        if req.url.endswith("/api/scan"):
            post_scan_requests.append(req.url)
        elif "/api/scans" in req.url:
            history_requests.append(req.url)

    page.on("request", _track_request)

    upi_home_btn = page.locator('.home-mode-btn[data-home-mode="upi"]')
    call_home_btn = page.locator('.home-mode-btn[data-home-mode="call"]')
    assert call_home_btn.get_attribute("aria-pressed") == "true"
    assert call_home_btn.evaluate("el => el.classList.contains('active')")
    assert upi_home_btn.get_attribute("aria-pressed") == "false"

    upi_home_btn.click()
    assert upi_home_btn.get_attribute("aria-pressed") == "true"
    assert upi_home_btn.evaluate("el => el.classList.contains('active')")
    assert call_home_btn.get_attribute("aria-pressed") == "false"
    assert not call_home_btn.evaluate("el => el.classList.contains('active')")

    draft = "  Someone sent a UPI collect request for Rs 5000  "
    page.locator("#home-quick-input").fill(draft)
    page.locator("#home-quick-go").click()

    assert page.locator('nav button[data-tab="scan"]').get_attribute("aria-current") == "page"
    assert page.locator("#tab-scan").is_visible()
    assert (
        page.locator('.channel-tab[data-mode="upi"]').get_attribute("aria-selected") == "true"
    )
    assert page.locator("#scan-input").input_value() == draft.strip()
    assert (page.locator("#char-count").text_content() or "").strip() == f"{len(draft.strip())} / 8000"
    assert page.evaluate("() => document.activeElement?.id === 'scan-input'")
    assert page.locator("#result").evaluate("el => el.classList.contains('hidden')")
    assert not post_scan_requests

    # 2) Return via #brand-home (scrolls to top) and test Enter key in #home-quick-input
    page.evaluate("() => window.scrollTo(0, 500)")
    page.locator("#brand-home").click()
    assert page.locator("#tab-home").is_visible()
    assert page.locator('nav button[data-tab="home"]').get_attribute("aria-current") == "page"
    page.wait_for_function("() => window.scrollY < 2", timeout=3000)

    page.locator('.home-mode-btn[data-home-mode="offer"]').click()
    page.locator("#home-quick-input").fill("  Part-time job fee Rs 999  ")
    page.locator("#home-quick-input").press("Enter")
    assert page.locator("#tab-scan").is_visible()
    assert (
        page.locator('.channel-tab[data-mode="offer"]').get_attribute("aria-selected") == "true"
    )
    assert page.locator("#scan-input").input_value() == "Part-time job fee Rs 999"
    assert page.evaluate("() => document.activeElement?.id === 'scan-input'")
    assert not post_scan_requests

    # 3) Home clue card [data-home-jump-mode="link"]
    page.locator("#brand-home").click()
    page.locator('[data-home-jump-mode="link"]').click()
    assert page.locator("#tab-scan").is_visible()
    assert (
        page.locator('.channel-tab[data-mode="link"]').get_attribute("aria-selected") == "true"
    )
    assert page.evaluate("() => document.activeElement?.id === 'scan-input'")

    # 4) Home urgent CTA [data-home-tab="urgent"] scrolls to top & activates Urgent help
    page.locator("#brand-home").click()
    page.locator('.home-clue-urgent[data-home-tab="urgent"]').scroll_into_view_if_needed()
    page.locator('.home-clue-urgent[data-home-tab="urgent"]').click()
    assert page.locator("#tab-urgent").is_visible()
    assert page.locator('nav button[data-tab="urgent"]').get_attribute("aria-current") == "page"
    page.wait_for_function("() => window.scrollY < 2", timeout=3000)

    # 5) Footer History link loads history & navigates cleanly
    history_req_before = len(history_requests)
    page.locator('[data-footer-tab="history"]').click()
    assert page.locator("#tab-history").is_visible()
    assert page.locator('nav button[data-tab="history"]').get_attribute("aria-current") == "page"
    page.wait_for_function(
        "() => Boolean(document.querySelector('#history-list .empty, #history-list .hitem'))",
        timeout=5000,
    )
    assert len(history_requests) > history_req_before
    page.wait_for_function("() => window.scrollY < 2", timeout=3000)

    # 6) Footer Check & Home links navigate cleanly
    page.locator('[data-footer-tab="scan"]').first.click()
    assert page.locator("#tab-scan").is_visible()
    assert page.locator('nav button[data-tab="scan"]').get_attribute("aria-current") == "page"

    page.locator('[data-footer-tab="home"]').click()
    assert page.locator("#tab-home").is_visible()
    assert page.locator('nav button[data-tab="home"]').get_attribute("aria-current") == "page"
