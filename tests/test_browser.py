"""Checks in a real browser: layout at phone, tablet and desktop widths, the menu, languages, and what loads."""
from __future__ import annotations

import datetime
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGES = ["index.html", "progress.html", "ko/index.html", "ko/progress.html"]
WIDTHS = [320, 375, 412, 768, 1024, 1180, 1181, 1440, 1920]
LOG = json.loads((ROOT / "progress.json").read_text(encoding="utf-8"))
LIVE = json.loads((Path(__file__).with_name("fixtures") / "portwright-live.json").read_text(encoding="utf-8"))

# Everything wider than the window, or wider than a box that hides its overflow, unless it sits in a box that scrolls.
OVERFLOW = """() => {
  const vw = document.documentElement.clientWidth, bad = [];
  if (document.documentElement.scrollWidth > vw + 1) bad.push('the page scrolls sideways: ' + document.documentElement.scrollWidth + ' > ' + vw);
  const decorative = (e) => !e.textContent.trim() || getComputedStyle(e).position === 'absolute' && !e.textContent.trim();
  for (const e of document.querySelectorAll('body *')) {
    if (e.closest('svg') || decorative(e)) continue;
    const r = e.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    let clip = null, scrolls = false;
    for (let p = e.parentElement; p && p !== document.documentElement; p = p.parentElement) {
      const o = getComputedStyle(p).overflowX;
      if (o === 'auto' || o === 'scroll') { scrolls = true; break; }
      if (o === 'hidden' || o === 'clip') { clip = p; break; }
    }
    if (scrolls) continue;
    const limit = clip ? Math.min(clip.getBoundingClientRect().right, vw) : vw;
    if (r.right > limit + 1.5 || r.left < -1.5)
      bad.push(e.tagName.toLowerCase() + '.' + String(e.className).slice(0, 30) + ' right=' + Math.round(r.right) + ' limit=' + Math.round(limit) + ' "' + e.textContent.trim().slice(0, 30) + '"');
  }
  return bad.slice(0, 8);
}"""


@pytest.mark.parametrize("rel", PAGES)
@pytest.mark.parametrize("width", WIDTHS)
def test_nothing_is_cut_off_or_scrolls_sideways(open_page, rel, width):
    page = open_page(rel, width=width, height=900, locale="ko-KR" if rel.startswith("ko/") else "en-US")
    assert page.evaluate(OVERFLOW) == []
    page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
    assert page.evaluate(OVERFLOW) == [], "with every FAQ answer and the run table open"
    assert page.problems == []


@pytest.mark.parametrize("rel", PAGES)
def test_only_this_site_is_contacted_and_fonts_load(open_page, origin, rel):
    korean = rel.startswith("ko/")
    page = open_page(rel, locale="ko-KR" if korean else "en-US")
    outside = [u for u in page.requests_made if not u.startswith(origin + "/") and not u.startswith("data:")]
    assert outside == [], "the privacy note says nothing loads from other servers"
    assert page.evaluate("document.cookie") == ""
    assert page.evaluate("document.fonts.check('16px Manrope') && document.fonts.check('500 13px \"IBM Plex Mono\"')")
    families = page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/\"/g, ''))")
    assert "Manrope" in families
    assert ("Portwright Hangul" in families) == korean, families
    assert page.problems == []


@pytest.mark.parametrize("rel", PAGES)
def test_desktop_header_shows_every_section_link_on_one_line(open_page, rel):
    page = open_page(rel, width=1181, locale="ko-KR" if rel.startswith("ko/") else "en-US")
    assert not page.locator(".menu-btn").is_visible()
    boxes = page.evaluate("[...document.querySelectorAll('.nav > a:not(.nav-cta), .lang, .top-cta, .brand')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom, r.width] })")
    assert all(b[4] > 0 for b in boxes)
    ordered = sorted(boxes)
    for a, b in zip(ordered, ordered[1:]):
        assert a[1] <= b[0] + 0.5, "header items overlap"
    assert max(b[3] for b in boxes) - min(b[2] for b in boxes) < 64, "header items wrap onto a second line"


@pytest.mark.parametrize("rel", PAGES)
@pytest.mark.parametrize("width", [320, 375, 768, 1180])
def test_menu_on_narrow_screens(open_page, rel, width):
    page = open_page(rel, width=width, locale="ko-KR" if rel.startswith("ko/") else "en-US")
    button, nav = page.locator(".menu-btn"), page.locator("#nav")
    assert button.is_visible() and not nav.is_visible()
    box = button.bounding_box()
    assert box["width"] >= 40 and box["height"] >= 40
    button.click()
    assert nav.is_visible() and button.get_attribute("aria-expanded") == "true"
    links = nav.locator("a:visible")
    assert links.count() == nav.locator("a").count() - (1 if width > 640 else 0) >= 4
    request = [page.locator(".top-cta").is_visible(), nav.locator(".nav-cta").is_visible()]
    assert request == [width > 640, width <= 640], "one request button: in the header when it fits, in the menu when not"
    assert all(links.nth(i).bounding_box()["height"] >= 40 for i in range(links.count()))
    page.keyboard.press("Escape")
    assert not nav.is_visible() and button.get_attribute("aria-expanded") == "false"
    button.click()
    target = nav.locator("a[href^='#']").first
    href = target.get_attribute("href")
    target.click()
    assert not nav.is_visible(), "choosing a section closes the menu"
    page.wait_for_function("id => Math.abs(document.querySelector(id).getBoundingClientRect().top) < 140", arg=href)
    assert page.problems == []


def test_language_links_and_stored_choice(open_page, base):
    page = open_page("index.html")
    assert page.locator(".lang a[aria-current='true']").inner_text() == "EN"
    page.locator(".lang a[data-lang='ko']").click()
    page.wait_for_url(base + "ko/")
    assert page.evaluate("document.documentElement.lang") == "ko"
    assert page.evaluate("localStorage.getItem('pw-lang')") == "ko"
    assert page.locator(".lang a[aria-current='true']").inner_text() == "KO"
    page.goto(base, wait_until="networkidle")           # the choice is remembered
    assert page.url == base + "ko/"
    page.goto(base + "progress.html#runs", wait_until="networkidle")
    assert page.url == base + "ko/progress.html#runs"
    page.locator(".lang a[data-lang='en']").click()
    page.wait_for_url(base + "progress.html")
    assert page.evaluate("localStorage.getItem('pw-lang')") == "en"
    page.goto(base + "ko/", wait_until="networkidle")
    assert page.url == base, "a reader who chose English is sent back to the English page"


def test_first_visit_follows_the_browser_language(open_page, base):
    assert open_page("index.html", locale="ko-KR").url == base + "ko/"
    assert open_page("progress.html", locale="ko-KR").url == base + "ko/progress.html"
    assert open_page("index.html", locale="de-DE").url == base + "index.html"
    assert open_page("ko/index.html", locale="de-DE").url == base, "a German browser on the Korean page gets English"
    page = open_page("index.html?lang=en", locale="ko-KR")
    assert page.url == base + "index.html" and page.evaluate("document.documentElement.lang") == "en"
    page = open_page("ko/?lang=ko", locale="en-US")
    assert page.url == base + "ko/" and page.evaluate("localStorage.getItem('pw-lang')") == "ko"


def test_language_follows_the_company_site_until_the_reader_chooses_here(base, browser):
    """Both sites are on one host. The company site stores the language it showed as pj-lang."""
    ctx = browser.new_context(locale="en-US")
    ctx.add_init_script("try { if (!sessionStorage.getItem('seeded')) { localStorage.setItem('pj-lang', 'ko'); sessionStorage.setItem('seeded', '1') } } catch (e) {}")
    page = ctx.new_page()
    page.goto(base + "#cra", wait_until="networkidle")
    assert page.url == base + "ko/#cra", "an English browser that read the company site in Korean gets Korean here"
    page.locator(".lang a[data-lang='en']").click()
    page.wait_for_url(base)
    assert page.evaluate("[localStorage.getItem('pw-lang'), localStorage.getItem('pj-lang')]") == ["en", "ko"]
    page.goto(base + "progress.html", wait_until="networkidle")
    assert page.url == base + "progress.html", "the choice made here wins"
    ctx.close()


def test_a_broken_stored_value_cannot_cause_a_redirect_loop(open_page, base, browser):
    ctx = browser.new_context(locale="en-US")
    ctx.add_init_script("try { localStorage.setItem('pw-lang', 'fr') } catch (e) {}")
    page = ctx.new_page()
    page.goto(base, wait_until="networkidle")
    assert page.url == base
    page.goto(base + "ko/", wait_until="networkidle")
    assert page.url == base
    ctx.close()


def test_hero_numbers_and_bars(open_page):
    page = open_page("index.html")
    page.wait_for_function("[...document.querySelectorAll('.rows [data-count]')].every(n => n.textContent === n.dataset.count)", timeout=5000)
    widths = page.evaluate("[...document.querySelectorAll('.stack i')].map(i => i.getBoundingClientRect().width)")
    assert widths[3] > widths[1] > widths[0] > widths[2] > 0, "66 = 10 + 14 + 2 + 40, drawn to scale"
    page.wait_for_timeout(1200)
    fills = page.evaluate("[...document.querySelectorAll('.bar')].map(b => [b.querySelector('.fil').getBoundingClientRect().width / b.querySelector('.trk').getBoundingClientRect().width, parseFloat(b.querySelector('.fil').style.getPropertyValue('--w'))])")
    assert len(fills) == 12
    for share, declared in fills:
        assert abs(share * 100 - declared) < 1, (share, declared)


def test_days_until_the_cra_applies_in_full(open_page):
    page = open_page("index.html")
    label = page.locator("[data-until]").inner_text()
    left = (datetime.date(2027, 12, 11) - datetime.date.today()).days
    if left > 1:
        days = int(re.fullmatch(r"in ([\d,]+) days", label).group(1).replace(",", ""))
        assert abs(days - left) <= 1
    else:
        assert label in ("in effect", "in 1 days")
    ko = open_page("ko/index.html", locale="ko-KR").locator("[data-until]").inner_text()
    assert re.fullmatch(r"[\d,]+일 남음|적용 중", ko)


def test_faq_opens_and_copy_button_answers(open_page):
    page = open_page("index.html", permissions=["clipboard-read", "clipboard-write"])
    first = page.locator("details.qa").first
    assert not first.locator(".a").is_visible()
    first.locator("summary").click()
    assert first.locator(".a").is_visible()
    page.locator("#copy").click()
    page.wait_for_function("document.querySelector('#copy').textContent === 'Copied'", timeout=3000)
    assert page.evaluate("navigator.clipboard.readText()") == "pj.southkorea@gmail.com"
    mail = page.locator("a.btn.go[href^='mailto:']").get_attribute("href")
    assert "subject=Portwright%20free%20assessment" in mail and "defconfig" in mail


@pytest.mark.parametrize("rel,lang", [("progress.html", "en-US"), ("ko/progress.html", "ko-KR")])
@pytest.mark.parametrize("width", [375, 1440])
def test_log_page_order_chart_and_table(open_page, rel, lang, width):
    page = open_page(rel, width=width, locale=lang)
    titles = page.locator("#tl > li h3").all_inner_texts()
    assert len(titles) == len(LOG["entries"])
    page.locator("[data-o='1']").click()
    assert page.locator("#tl > li h3").all_inner_texts() == titles[::-1]
    assert page.locator("#tl > li time").first.get_attribute("datetime") == "2026-11-08"
    page.locator("[data-o='0']").click()
    assert page.locator("#tl > li h3").all_inner_texts() == titles
    svg = page.locator("#plot svg")
    assert svg.locator("polyline").count() == 2 and svg.locator("circle").count() == 51
    box, frame = svg.bounding_box(), page.locator("#plot").bounding_box()
    assert box["width"] <= frame["width"] and box["x"] >= frame["x"]
    size = page.evaluate("[...document.querySelectorAll('#plot text')].map(t => t.getBoundingClientRect().height)")
    assert min(size) >= 11, "chart labels stay readable on a phone"
    rows = [b for b in LIVE["blocks"] if b["type"] == "table"][-1]["rows"]
    assert str(len(rows)) in page.locator("#runs-p").inner_text() and LIVE["through"] in page.locator("#runs-p").inner_text()
    page.locator("details.more summary").click()
    assert page.locator("#rt tbody tr").count() == len(rows)
    assert page.problems == []


def test_log_page_without_the_live_file(open_page, origin, browser):
    ctx = browser.new_context()
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/live/data/portwright.json", lambda route: route.fulfill(status=404, body="missing"))
    page.goto(origin + "/portwright-site/progress.html", wait_until="networkidle")
    assert not page.locator("#curve").is_visible() and not page.locator("#runs").is_visible()
    assert page.locator("#tl > li").count() == len(LOG["entries"]), "the log itself does not depend on that file"
    assert errors == []
    ctx.close()


@pytest.mark.parametrize("rel", PAGES)
def test_pages_work_without_javascript(open_page, rel):
    page = open_page(rel, width=375, js=False, locale="ko-KR" if rel.startswith("ko/") else "en-US")
    assert page.locator("#nav a").first.is_visible(), "section links stay reachable"
    assert page.locator("#tl > li").count() >= 6
    if rel.endswith("index.html"):
        assert page.locator(".rows [data-count]").first.inner_text() == "66"
        assert page.evaluate("document.querySelector('.bar .fil').getBoundingClientRect().width") > 20
        page.locator("details.qa summary").first.click()
        assert page.locator("details.qa .a").first.is_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")


def test_missing_page(open_page, origin, browser):
    ctx = browser.new_context(viewport={"width": 375, "height": 800})
    page = ctx.new_page()
    response = page.goto(origin + "/portwright-site/no/such/page.html", wait_until="networkidle")
    assert response.status == 404
    assert page.locator("h1").inner_text() == "This page does not exist."
    assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(10, 15, 21)", "the stylesheet loaded"
    page.locator("a.btn.go").click()
    page.wait_for_url(origin + "/portwright-site/")
    ctx.close()


@pytest.mark.parametrize("rel", PAGES)
def test_keyboard_and_names(open_page, rel):
    page = open_page(rel, locale="ko-KR" if rel.startswith("ko/") else "en-US")
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.className") == "skip-link"
    assert page.evaluate("document.activeElement.getBoundingClientRect().top") >= 0, "the skip link shows when focused"
    unnamed = page.evaluate("[...document.querySelectorAll('a, button, summary')].filter(e => !(e.textContent.trim() || e.getAttribute('aria-label'))).map(e => e.outerHTML.slice(0, 80))")
    assert unnamed == []
    small = page.evaluate("[...document.querySelectorAll('a, button, summary')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.height < 24 && getComputedStyle(e).display !== 'inline') }).map(e => e.outerHTML.slice(0, 60))")
    assert small == [], "targets are at least 24 px tall"
    levels = page.evaluate("[...document.querySelectorAll('main h1, main h2, main h3')].map(h => +h.tagName[1])")
    assert levels[0] == 1 and all(b - a <= 1 for a, b in zip(levels, levels[1:])), "headings do not skip a level"


@pytest.mark.parametrize("rel", PAGES)
def test_text_contrast(open_page, rel):
    """WCAG 2.2 AA (1.4.3): 4.5:1 for text, 3:1 for large text (24 px and up, or 18.66 px and up in bold)."""
    page = open_page(rel, locale="ko-KR" if rel.startswith("ko/") else "en-US")
    low = page.evaluate("""() => {
      const lum = (c) => { const [r, g, b] = c.map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4) }); return .2126 * r + .7152 * g + .0722 * b };
      const rgb = (s) => (s.match(/[\\d.]+/g) || []).map(Number);
      const out = new Set();
      for (const e of document.querySelectorAll('main *, footer *, header *')) {
        if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
        const cs = getComputedStyle(e); if (cs.visibility === 'hidden' || cs.display === 'none' || !e.getClientRects().length) continue;
        const fg = rgb(cs.color); if (fg.length > 3 && fg[3] < 1) continue;
        let bg = [10, 15, 21];
        for (let p = e; p; p = p.parentElement) { const b = rgb(getComputedStyle(p).backgroundColor); if (b.length && (b.length === 3 || b[3] === 1)) { bg = b; break; } }
        if (getComputedStyle(e).backgroundClip === 'text' || cs.webkitBackgroundClip === 'text') continue;
        const a = lum(fg), b = lum(bg), ratio = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
        const px = parseFloat(cs.fontSize), large = px >= 24 || (px >= 18.66 && +cs.fontWeight >= 700);
        if (ratio < (large ? 3 : 4.5)) out.add(e.tagName.toLowerCase() + '.' + String(e.className).slice(0, 24) + ' ' + ratio.toFixed(2) + ' "' + e.textContent.trim().slice(0, 24) + '"');
      }
      return [...out].slice(0, 10);
    }""")
    assert low == []
