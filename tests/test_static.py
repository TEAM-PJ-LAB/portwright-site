"""Checks that need no browser: the files agree with each other and with the data they quote."""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://team-pj-lab.github.io/portwright-site/"
PAGES = ["index.html", "progress.html", "ko/index.html", "ko/progress.html"]
ALL_HTML = PAGES + ["404.html"]
LOG = json.loads((ROOT / "progress.json").read_text(encoding="utf-8"))
KO = json.loads((ROOT / "i18n" / "ko.json").read_text(encoding="utf-8"))
# the company site (team-pj-lab.github.io) draws the same progress.json and knows exactly these tags
COMPANY_SITE_TAGS = {"test", "key", "lost", "prelim", "build", "doc", "next"}


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


class Doc(HTMLParser):
    """Just enough structure: every start tag with its attributes, ids, and the text inside a few tags."""

    def __init__(self, text: str):
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict]] = []
        self.ids: list[str] = []
        self.text_of: dict[str, list[str]] = {}
        self._stack: list[str] = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append((tag, a))
        if "id" in a:
            self.ids.append(a["id"])
        if tag not in ("meta", "link", "br", "img", "input", "hr"):
            self._stack.append(tag)
            if tag in ("h1", "h2", "title", "summary", "button", "a"):
                self.text_of.setdefault(tag, []).append("")

    def handle_endtag(self, tag):
        if tag in self._stack:
            while self._stack and self._stack.pop() != tag:
                pass

    def handle_data(self, data):
        for tag in ("h1", "h2", "title", "summary", "button", "a"):
            if tag in self._stack and self.text_of.get(tag):
                self.text_of[tag][-1] += data


DOCS = {rel: Doc(read(rel)) for rel in ALL_HTML}


# ---------- build ----------

def test_generated_files_are_up_to_date():
    done = subprocess.run([sys.executable, "tools/build.py", "--check"], cwd=ROOT, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


@pytest.mark.parametrize("rel", ALL_HTML)
def test_pages_ask_for_the_current_stylesheet_and_script(rel):
    """A deploy changes the pages and their assets together; the ?v= stamp keeps a cached old asset from being reused."""
    import hashlib
    text = read(rel)
    for name, attr in (("style.css", "href"), ("site.js", "src")):
        want = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:10]
        found = re.findall(rf'{attr}="[^"]*{re.escape(name)}\?v=([0-9a-f]+)"', text)
        plain = re.findall(rf'{attr}="[^"]*{re.escape(name)}"', text)
        assert not plain, f"{rel}: {name} is linked without a version"
        if name == "style.css" or rel != "404.html":
            assert found == [want], f"{rel}: {name}?v={found}, the file is {want}. Run tools/build.py"


@pytest.mark.parametrize("rel", ["ko/index.html", "ko/progress.html"])
def test_korean_pages_hold_the_korean_text(rel):
    text = read(rel)
    assert '<html lang="ko"' in text
    keys = re.findall(r'data-i18n="([^"]+)"', text)
    assert keys
    for key in keys:
        assert KO[key] in text, f"{rel}: the text for {key} is not the one in i18n/ko.json"


def test_every_korean_string_is_used_and_filled():
    used = set()
    for rel in ("index.html", "progress.html"):
        text = read(rel)
        used |= set(re.findall(r'data-i18n="([^"]+)"', text))
        for spec in re.findall(r'data-i18n-attrs="([^"]+)"', text):
            used |= {pair.split("=")[1] for pair in spec.split(";")}
    assert used == set(KO) - {"@head"}
    assert all(isinstance(v, str) and v.strip() for k, v in KO.items() if k != "@head")
    for page, head in KO["@head"].items():
        assert set(head) == {"title", "description", "og_title", "og_description"}, page


# ---------- links ----------

def targets(rel: str):
    for tag, a in DOCS[rel].tags:
        for name in ("href", "src"):
            if name in a:
                yield tag, name, a[name]


@pytest.mark.parametrize("rel", ALL_HTML)
def test_local_links_resolve(rel):
    here = (ROOT / rel).parent
    for tag, name, url in targets(rel):
        if url.startswith(("http://", "https://", "mailto:", "data:")):
            continue
        if url.startswith("/portwright-site/"):
            path, _, frag = url[len("/portwright-site/"):].partition("#")
            base = ROOT
        else:
            path, _, frag = url.partition("#")
            base = here
        path = path.split("?", 1)[0]
        file = (base / path).resolve() if path else (ROOT / rel).resolve()
        if file.is_dir():
            file = file / "index.html"
        assert file.exists(), f"{rel}: {name}={url!r} points at a missing file"
        assert ROOT.resolve() in file.parents or file == ROOT.resolve(), f"{rel}: {url!r} leaves the site"
        if frag and file.suffix == ".html":
            assert frag in Doc(file.read_text(encoding="utf-8")).ids, f"{rel}: no id={frag!r} in {file.name} (from {url!r})"


@pytest.mark.parametrize("rel", ALL_HTML)
def test_nothing_is_loaded_from_another_server(rel):
    """The privacy note says so. Links to other sites are fine; resources are not."""
    for tag, a in DOCS[rel].tags:
        if tag in ("script", "img", "iframe", "video", "audio", "source", "embed", "object"):
            assert not a.get("src", "").startswith(("http", "//")), f"{rel}: <{tag}> loads {a.get('src')}"
        if tag == "link" and a.get("rel") in ("stylesheet", "preload", "preconnect", "dns-prefetch", "modulepreload", "icon"):
            assert not a.get("href", "").startswith(("http", "//")), f"{rel}: <link rel={a.get('rel')}> loads {a.get('href')}"
    assert not re.search(r"url\(\s*['\"]?(https?:)?//", read("style.css"))
    assert not re.search(r"@import", read("style.css"))


def test_stylesheet_files_exist():
    for url in re.findall(r"url\(([^)]+)\)", read("style.css")):
        url = url.strip("'\"")
        if url.startswith("#"):          # a pattern inside the drawing on the product page
            assert f'id="{url[1:]}"' in read("index.html"), url
        else:
            assert (ROOT / url).exists(), url


def test_no_http_links_and_known_mail_address():
    for rel in ALL_HTML:
        for _, _, url in targets(rel):
            assert not url.startswith("http://"), f"{rel}: {url}"
            if url.startswith("mailto:"):
                assert url.startswith("mailto:pj.southkorea@gmail.com"), f"{rel}: {url}"


# ---------- page structure ----------

@pytest.mark.parametrize("rel", ALL_HTML)
def test_page_basics(rel):
    doc, text = DOCS[rel], read(rel)
    assert len(doc.ids) == len(set(doc.ids)), f"{rel}: duplicate ids"
    assert len(doc.text_of.get("h1", [])) == 1, f"{rel}: exactly one h1"
    assert len(doc.text_of["title"][0]) <= 70
    for tag, a in doc.tags:
        if tag == "a":
            assert a.get("href"), f"{rel}: <a> without href"
        if tag == "button":
            assert a.get("type") == "button", f"{rel}: <button> needs type=button"
        assert not any(k.startswith("on") for k in a), f"{rel}: inline event handler on <{tag}>"
        if "style" in a:
            assert re.fullmatch(r"(--[a-z]+:[\d.]+%?|width:[\d.]+%)", a["style"]), f"{rel}: inline style {a['style']!r}"
    assert "fonts.googleapis.com" not in text and "fonts.gstatic.com" not in text
    assert re.search(r'<meta name="viewport" content="width=device-width, initial-scale=1', text)


@pytest.mark.parametrize("rel", ALL_HTML)
def test_no_stray_escapes_or_template_leftovers(rel):
    """Text a reader would see as a typo: a backslash before a quote, an unfilled {placeholder}, a doubled entity."""
    text = re.sub(r"<script\b.*?</script>", "", read(rel), flags=re.S)
    assert "\\'" not in text and '\\"' not in text, f"{rel}: backslash before a quote"
    assert "&amp;amp;" not in text and "&amp;lt;" not in text and "&amp;gt;" not in text, f"{rel}: doubled entity"
    visible = re.sub(r"<[^>]+>", "", text)
    assert not re.search(r"\bundefined\b|\bNaN\b|\[object ", visible), rel
    assert not re.search(r"\{[a-z_]+\}", re.sub(r'data-tpl="[^"]*"', "", text)), f"{rel}: unfilled placeholder"


@pytest.mark.parametrize("rel", PAGES)
def test_head_for_search_and_sharing(rel):
    text = read(rel)
    path = rel.replace("index.html", "")
    en_path = path.removeprefix("ko/")
    canonical = re.search(r'<link rel="canonical" href="([^"]+)"', text).group(1)
    assert canonical == SITE + path
    alternates = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', text))
    assert alternates == {"en": SITE + en_path, "ko": SITE + "ko/" + en_path, "x-default": SITE + en_path}
    assert re.search(r'<meta property="og:url" content="([^"]+)"', text).group(1) == canonical
    lang = "ko" if rel.startswith("ko/") else "en"
    assert f'<html lang="{lang}"' in text
    assert re.search(r'<meta property="og:locale" content="([^"]+)"', text).group(1) == {"en": "en_US", "ko": "ko_KR"}[lang]
    description = html.unescape(re.search(r'<meta name="description" content="([^"]+)"', text).group(1))
    assert 50 <= len(description) <= (230 if lang == "en" else 160)
    assert (ROOT / "og.png").exists() and 'property="og:image" content="' + SITE + 'og.png"' in text
    if lang == "ko":
        assert re.search(r"[\uac00-\ud7a3]", DOCS[rel].text_of["title"][0]) and re.search(r"[\uac00-\ud7a3]", description)


def test_sitemap_lists_the_four_pages():
    xml = read("sitemap.xml")
    locs = re.findall(r"<loc>([^<]+)</loc>", xml)
    assert sorted(locs) == sorted(SITE + rel.replace("index.html", "") for rel in PAGES)
    assert set(re.findall(r"<lastmod>([^<]+)</lastmod>", xml)) == {LOG["updated"]}


@pytest.mark.parametrize("rel", PAGES)
def test_structured_data_parses(rel):
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', read(rel), re.S)
    for block in blocks:
        json.loads(block)
    if rel.endswith("index.html"):
        kinds = {node["@type"] for block in blocks for node in json.loads(block).get("@graph", [])}
        assert {"WebSite", "SoftwareApplication"} <= kinds
        # the page no longer has a question-and-answer section, so it must not claim one to search engines
        assert not any('"FAQPage"' in block for block in blocks) and "<details class=\"qa\"" not in read(rel)


def test_the_drawing_and_its_timeline_agree():
    """Every element the timeline moves exists in the drawing, in both languages, and the timeline is well formed."""
    for rel in ("index.html", "ko/index.html"):
        text = read(rel)
        scene = re.search(r'<svg id="scene".*?</svg>', text, re.S).group(0)
        data = json.loads(re.search(r'<script type="application/json" id="scene-data">(.*?)</script>', text, re.S).group(1))
        assert data["scenes"] == 5 and len(DOCS[rel].text_of["h2"]) >= 5
        ids = set(re.findall(r'\bid="([^"]+)"', scene))
        for track in data["tracks"]:
            target = track["s"].split()[0]
            assert target.startswith("#") and target[1:] in ids, f"{rel}: the timeline moves {track['s']}, which is not drawn"
            if track["k"] == "cls":
                assert 0 <= track["a"] < track["b"]
            else:
                times = [f[0] for f in track["f"]]
                assert times == sorted(times) and 0 <= times[0] and times[-1] <= data["scenes"], track["s"]
                assert len({len(f) for f in track["f"]}) == 1
        assert "<text" in scene and 'aria-label="' in scene
    assert re.search(r'aria-label="[^"]*[\uac00-\ud7a3]', read("ko/index.html")), "the Korean page describes the drawing in Korean"


# ---------- the test log ----------

def test_log_file_keeps_its_shape():
    assert set(LOG) == {"updated", "entries"}
    dates = []
    for e in LOG["entries"]:
        assert set(e) <= {"date", "tag", "e", "t", "r", "n", "b", "l"}, e
        assert e["tag"] in COMPANY_SITE_TAGS
        assert re.fullmatch(r"2026-\d\d-\d\d|20\d\d-\d\d-\d\d", e["date"])
        for field in ("t", "r"):
            assert len(e[field]) == 2 and all(isinstance(x, str) and x.strip() for x in e[field])
            assert not re.search(r"[\uac00-\ud7a3]", e[field][0]), "the first text is English"
        assert re.search(r"[\uac00-\ud7a3]", e["r"][1]), "the second result text is Korean (a title can be the same in both)"
        if "b" in e:
            assert isinstance(e["n"], int) and e["n"] > 0
            for name, ok, bad in e["b"]:
                assert isinstance(name, str) and 0 <= ok and 0 <= bad and ok + bad <= e["n"], e
        if e["tag"] != "next":
            dates.append(e["date"])
    assert dates == sorted(dates, reverse=True), "entries are newest first"
    assert dates[-1] == "2026-11-08", "the log starts on day one"
    assert LOG["updated"] >= dates[0]


def test_no_earlier_result_was_removed_or_rewritten():
    """The 29 entries published up to 24 December 2026, keyed by (date, tag, English title). Add entries; never edit these."""
    frozen = json.loads((Path(__file__).with_name("fixtures") / "log-through-2026-12-24.json").read_text(encoding="utf-8"))
    now = {(e["date"], e["tag"], e["t"][0]): e for e in LOG["entries"]}
    for old in frozen:
        key = (old["date"], old["tag"], old["t"][0])
        assert key in now, f"missing from progress.json: {key}"
        assert now[key] == old, f"changed in progress.json: {key}"


@pytest.mark.parametrize("rel,count", [("index.html", 3), ("ko/index.html", 3), ("progress.html", None), ("ko/progress.html", None)])
def test_pages_show_the_log(rel, count):
    text = read(rel)
    block = re.search(r"<!-- build:log[^>]*-->(.*?)<!-- /build:log -->", text, re.S).group(1)
    entries = LOG["entries"][:count] if count else LOG["entries"]
    assert block.count("<li class=") == len(entries)
    i = 1 if rel.startswith("ko/") else 0
    for e in entries:
        assert html.escape(e["t"][i], quote=False) in block and html.escape(e["r"][i], quote=False) in block


# ---------- numbers ----------

def bars(text: str):
    """Each measured bar on the product page: (who, [(kind, width %), ...], the numbers printed beside it)."""
    out = []
    for who, track, value in re.findall(r'<div class="dim[^"]*"><span class="who"[^>]*>(.*?)</span><span class="trk">(.*?)</span>'
                                        r'<span class="val">(.*?)</span></div>', text):
        segments = [(kind, float(w)) for kind, w in re.findall(r'<i class="(ok|bad)" style="--w:([\d.]+)%"></i>', track)]
        printed = re.findall(r"<(?:b|small)[^>]*>([^<]+)</(?:b|small)>", value)
        out.append((html.unescape(re.sub(r"<[^>]+>", "", who)), segments, printed))
    return out


def test_result_bars_match_their_numbers():
    got = bars(read("index.html"))
    want = [("Portwright", [("ok", 244 / 297), ("bad", 0 / 297)], ["244", "0"]),
            ("AI coding agent", [("ok", 196 / 297), ("bad", 79 / 297)], ["196", "79"]),
            ("Portwright", [("ok", 44.6 / 95)], ["44.6 min"]),
            ("AI coding agent", [("ok", 95 / 95)], ["95 min"]),
            ("Portwright", [("ok", 242 / 600), ("bad", 19 / 600)], ["242", "19", "7.3%"]),
            ("git am -3", [("ok", 188 / 600), ("bad", 98 / 600)], ["188", "98", "34.3%"]),
            ("TSBPort", [("ok", 130 / 600), ("bad", 342 / 600)], ["130", "342", "72.5%"])]
    assert len(got) == len(want)
    for (who, segments, printed), (w_who, w_segments, w_printed) in zip(got, want):
        assert (who, printed) == (w_who, w_printed)
        assert [k for k, _ in segments] == [k for k, _ in w_segments]
        for (kind, width), (_, share) in zip(segments, w_segments):
            assert abs(width - share * 100) < 0.06, f"{who} {kind}: bar is {width}%, should be {share * 100:.1f}%"
    assert [round(19 / 261 * 100, 1), round(98 / 286 * 100, 1), round(342 / 472 * 100, 1)] == [7.3, 34.3, 72.5]
    ko = bars(read("ko/index.html"))
    assert [(seg, printed) for _, seg, printed in ko] == [(seg, printed) for _, seg, printed in got][:2] + \
        [(got[2][1], ["44.6분"]), (got[3][1], ["95분"])] + [(seg, printed) for _, seg, printed in got][4:]


def test_results_agree_with_the_log():
    by_title = {e["t"][0]: e for e in LOG["entries"]}
    nxp = by_title["A whole release on an NXP kernel: all 297 fixes of Linux 6.6.163"]
    assert nxp["n"] == 297 and nxp["b"] == [["Portwright", 244, 0], ["AI coding agent", 196, 79]]
    public = by_title["Public evaluation on 600 external tasks, no AI model"]
    assert public["n"] == 600 and public["b"] == [["Portwright", 242, 19], ["git am -3", 188, 98], ["TSBPort", 130, 342]]
    text = re.sub(r"<[^>]+>", "", read("index.html"))
    for needle in ("244/297", "44.6 min", "19 of 261", "10 real errors (3.8%)", "40.3%", "all 339 fixes"):
        assert needle in text, needle
    assert round(242 / 600 * 100, 1) == 40.3 and round(10 / 261 * 100, 1) == 3.8


def test_sample_scan_matches_its_files():
    text = read("index.html")
    report = read("sample/rpi-6.12/report.md")
    rows = re.findall(r"^\| (CVE-\d+-\d+) \| ([a-z_ ]+?) \|", report, re.M)
    count = {}
    for _, verdict in rows:
        count[verdict] = count.get(verdict, 0) + 1
    assert count == {"verified": 10, "not_affected": 14, "incomplete": 1, "unverified": 1, "not run": 40}
    hero = [int(n) for n in re.findall(r'data-count="(\d+)"', text)]
    assert hero == [66, 10, 14, 2, 40] and hero[0] == sum(hero[1:]) == len(rows)
    assert [int(n) for n in re.findall(r'<i class="k-[a-z]+" style="--n:(\d+)"', text)] == hero[1:]
    vex = json.loads(read("sample/rpi-6.12/vex.openvex.json"))
    status = [s["status"] for s in vex["statements"]]
    assert (status.count("fixed"), status.count("not_affected"), status.count("under_investigation")) == (10, 14, 2)
    cdx = json.loads(read("sample/rpi-6.12/vex.cdx.json"))
    assert cdx["specVersion"] == "1.6" and len(cdx["vulnerabilities"]) == 26
    assert "LLM spend $0.192" in report and "$0.19" in text
    for name in ("CVE-2026-98682.mbox", "CVE-2026-98685.mbox"):
        assert (ROOT / "sample/rpi-6.12/patches" / name).exists()


def test_cra_dates_are_the_ones_in_the_regulation():
    text = read("index.html")
    assert re.findall(r'<time datetime="(\d{4}-\d\d-\d\d)" data-i18n="tl', text) == ["2027-12-11", "2026-09-11"]
    assert 'data-until="2027-12-11"' in text
    assert re.findall(r'<(?:details|div) class="req[^"]*">.*?<span class="num">(\d)</span>', text) == list("12345678"), \
        "Annex I, Part II has eight requirements"


# ---------- fonts and privacy ----------

def test_fonts_cover_the_text():
    ttlib = pytest.importorskip("fontTools.ttLib")
    pytest.importorskip("brotli")
    listed = set(read("fonts/hangul.txt").strip())
    needed = set()
    for rel in PAGES + ["404.html", "i18n/ko.json", "progress.json", "site.js"]:
        needed |= set(re.findall(r"[\uac00-\ud7a3]", read(rel)))
    missing = "".join(sorted(needed - listed))
    assert not missing, f"not in fonts/hangul.txt (run tools/fonts.py): {missing}"
    for weight in (400, 700):
        cmap = ttlib.TTFont(ROOT / f"fonts/pw-hangul-{weight}.woff2").getBestCmap()
        lost = "".join(sorted(c for c in needed if ord(c) not in cmap))
        assert not lost, f"pw-hangul-{weight}.woff2 lacks: {lost} (run tools/fonts.py)"
    for name in ("ibm-plex-sans-latin-400", "ibm-plex-sans-condensed-latin-700", "ibm-plex-mono-latin-400"):
        assert ord("A") in ttlib.TTFont(ROOT / f"fonts/{name}.woff2").getBestCmap(), name


def test_the_privacy_note_stays_true():
    js = read("site.js")
    head_scripts = "".join(re.findall(r"<script>(.*?)</script>", read("index.html") + read("progress.html"), re.S))
    assert "document.cookie" not in js + head_scripts
    written = set(re.findall(r"localStorage\.setItem\(\"([^\"]+)\"", head_scripts)) | set(re.findall(r"localStorage\.setItem\('([^']+)'", js))
    assert written == {"pw-lang"}, written
    read_only = set(re.findall(r"localStorage\.getItem\(\"([^\"]+)\"", head_scripts)) | set(re.findall(r"localStorage\.getItem\('([^']+)'", js))
    assert read_only == {"pw-lang", "pj-lang"}, "pj-lang is the company site's own language choice, on the same host; it is read, never written"
    assert "sessionStorage" not in js + head_scripts and "indexedDB" not in js + head_scripts
    fetched = set(re.findall(r"fetch\('([^']+)'", js))
    assert fetched == {"/live/data/portwright.json"}, "only the team's own data file is fetched, from the same host"
    assert "sets no cookies" in read("index.html") and "loads nothing from other servers" in read("index.html")
