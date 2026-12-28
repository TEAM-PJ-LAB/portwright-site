#!/usr/bin/env python3
"""Rebuild the generated parts of the site. Standard library only.

    python3 tools/build.py            # rewrite what is out of date
    python3 tools/build.py --check    # change nothing; exit 1 if something is out of date

Hand-written sources:
    index.html, progress.html   the English pages
    i18n/ko.json                the Korean text for every data-i18n key, and the Korean <head> text
    progress.json               the test log (also read by the company site)

Generated, never edited by hand (404.html only has its ?v= stamps refreshed):
    in index.html and progress.html: the blocks between <!-- build:NAME --> and <!-- /build:NAME -->
        (log: the test log; scene: the drawing on the product page, from tools/scene.py)
    ko/index.html, ko/progress.html, sitemap.xml
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene  # noqa: E402  (tools/scene.py: the drawing on the product page)

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://team-pj-lab.github.io/portwright-site/"
# source page -> its Korean copy, and how each points at the other (relative, as the browser resolves it)
PAGES = {
    "index.html": {"ko": "ko/index.html", "to_ko": "ko/", "to_en": "../", "self_en": "./", "self_ko": "./", "path": ""},
    "progress.html": {"ko": "ko/progress.html", "to_ko": "ko/progress.html", "to_en": "../progress.html",
                      "self_en": "progress.html", "self_ko": "progress.html", "path": "progress.html"},
}
# relative URLs that live at the site root; a page in ko/ reaches them through ../
ROOT_ASSETS = ("style.css", "site.js", "fonts/", "sample/", "progress.json")
TAGS = {
    "en": {"test": "Test", "key": "Key result", "lost": "Lost or no clear win", "prelim": "Preliminary",
           "build": "Build", "doc": "Documents", "next": "Next"},
    "ko": {"test": "시험", "key": "핵심 결과", "lost": "뒤지거나 우위 없음", "prelim": "잠정", "build": "개발",
           "doc": "문서", "next": "예정"},
}
KO_NAMES = (("AI coding agent", "AI 코딩 에이전트"), ("(no model)", "(모델 없음)"))
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class BuildError(Exception):
    pass


def esc(text: str) -> str:
    return html.escape(text, quote=False)


# ---------- the test log ----------

def log_items(entries: list[dict], lang: str) -> str:
    i = 0 if lang == "en" else 1
    out = []
    for e in entries:
        tag = e["tag"]
        if tag not in TAGS["en"]:
            raise BuildError(f"progress.json: unknown tag {tag!r}")
        upcoming = tag == "next"
        when = ("Next" if lang == "en" else "예정") if upcoming else e["date"].replace("-", ". ")
        small = ""
        if upcoming:
            small += f"<small>{'planned' if lang == 'en' else '등록'} {e['date'][5:].replace('-', '. ')}</small>"
        if e.get("e"):
            small += f"<small>{'engine' if lang == 'en' else '엔진'} {esc(e['e'])}</small>"
        body = f"<h3>{esc(e['t'][i])}<span class=\"tag\">{TAGS[lang][tag]}</span></h3>"
        if e.get("b"):
            rows = []
            for name, ok, bad in e["b"]:
                if ok + bad > e["n"]:
                    raise BuildError(f"progress.json: {e['date']} {name}: {ok}+{bad} is more than n={e['n']}")
                shown = name
                if lang == "ko":
                    for a, b in KO_NAMES:
                        shown = shown.replace(a, b)
                value = f"{ok} right, {bad} wrong" if lang == "en" else f"정상 {ok}, 오류 {bad}"
                rows.append(
                    f"<div{' class=\"me\"' if name.startswith('Portwright') else ''}><span>{esc(shown)}</span>"
                    f"<span class=\"trk\"><i style=\"width:{ok / e['n'] * 100:.2f}%\"></i>"
                    f"<i class=\"w\" style=\"width:{bad / e['n'] * 100:.2f}%\"></i></span>"
                    f"<span class=\"v\">{value}</span></div>")
            body += f"<div class=\"duel\">{''.join(rows)}</div>"
        body += f"<p>{esc(e['r'][i])}</p>"
        if e.get("l"):
            href = "./#" + e["l"].split("#", 1)[1] if e["l"].startswith("index.html#") else e["l"]
            body += f"<p><a href=\"{esc(href)}\">{'See the output' if lang == 'en' else '출력 예시 보기'}</a></p>"
        out.append(f"<li class=\"{tag}\"><time datetime=\"{e['date']}\">{when}{small}</time>"
                   f"<span class=\"dot\"></span><div class=\"body\">{body}</div></li>")
    return "\n".join(out)


# ---------- small HTML helpers (the pages are well formed; no parser is needed) ----------

def element_span(doc: str, open_start: int) -> tuple[int, int, int, int]:
    """For the tag opening at open_start: (inner start, inner end, element end, attrs end)."""
    m = re.compile(r"<([a-zA-Z][\w-]*)\b[^>]*>").match(doc, open_start)
    if not m:
        raise BuildError(f"no tag at {open_start}")
    name, depth, pos = m.group(1), 1, m.end()
    if name in VOID:
        raise BuildError(f"<{name}> cannot hold text")
    walker = re.compile(rf"<(/?){name}\b[^>]*>")
    while depth:
        n = walker.search(doc, pos)
        if not n:
            raise BuildError(f"<{name}> opened at {open_start} is never closed")
        depth += -1 if n.group(1) else 1
        pos = n.end()
    return m.end(), n.start(), n.end(), m.end() - 1


def block(doc: str, name: str, body: str, required: bool = True) -> str:
    pattern = re.compile(rf"(<!-- build:{name}( [^>]*?)? -->).*?(<!-- /build:{name} -->)", re.S)
    if not pattern.search(doc):
        if required:
            raise BuildError(f"marker build:{name} not found")
        return doc
    return pattern.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", doc)


def block_arg(doc: str, name: str) -> str | None:
    m = re.search(rf"<!-- build:{name}(?: ([^>]*?))? -->", doc)
    return None if not m else (m.group(1) or "")


def plain(markup: str) -> str:
    text = re.sub(r"<sup>.*?</sup>", "", markup, flags=re.S)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def faq_pairs(doc: str) -> list[tuple[str, str]]:
    pairs = []
    for m in re.finditer(r"<details class=\"qa\"[^>]*>", doc):
        _, inner_end, _, _ = element_span(doc, m.start())
        inner = doc[m.end():inner_end]
        q = re.search(r"<summary\b[^>]*>(.*?)</summary>", inner, re.S)
        a = re.search(r"<div class=\"a\"[^>]*>", inner)
        if not q or not a:
            raise BuildError("a FAQ entry needs <summary> and <div class=\"a\">")
        a_start, a_end, _, _ = element_span(inner, a.start())
        pairs.append((plain(q.group(1)), plain(inner[a_start:a_end])))
    return pairs


def faq_ld(doc: str, lang: str) -> str:
    pairs = faq_pairs(doc)
    data = {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": lang,
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                           for q, a in pairs]}
    return "<script type=\"application/ld+json\">" + json.dumps(data, ensure_ascii=False) + "</script>"


# ---------- every page: name the stylesheet and the script by their content ----------

def stamp(doc: str) -> str:
    """Browsers keep style.css and site.js for a while. A page that asks for style.css?v=<its content> can never be
    shown with a copy from before the change."""
    for name in ("style.css", "site.js"):
        version = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:10]
        doc, n = re.subn(rf"((?:href|src)=\"(?:\.\./|/portwright-site/)?{re.escape(name)})(?:\?v=[0-9a-f]+)?\"",
                         lambda m: f"{m.group(1)}?v={version}\"", doc)
        if name == "style.css" and n != 1:
            raise BuildError("a page must link style.css exactly once")
    return doc


# ---------- English page: refresh the generated blocks ----------

def refresh(doc: str, log: dict, lang: str) -> str:
    doc = stamp(doc)
    arg = block_arg(doc, "log")
    if arg is not None:
        count = int(arg) if arg.strip() else len(log["entries"])
        doc = block(doc, "log", log_items(log["entries"][:count], lang))
    if block_arg(doc, "scene") is not None:
        doc = block(doc, "scene", scene.svg(lang))
    if block_arg(doc, "faq-ld") is not None:
        doc = block(doc, "faq-ld", faq_ld(doc, lang))
    if block_arg(doc, "log-meta") is not None:
        dated = [e for e in log["entries"] if e["tag"] not in ("next", "doc")]
        doc = block(doc, "log-meta", f"<span data-log-count=\"{len(log['entries'])}\" data-log-latest=\"{dated[0]['date']}\" "
                                     f"data-log-updated=\"{log['updated']}\"></span>")
    return doc


# ---------- Korean page ----------

def translate(doc: str, ko: dict, used: set[str], page: str) -> str:
    # text nodes: replace from the last match to the first so earlier offsets stay valid
    marks = list(re.finditer(r"<[a-zA-Z][\w-]*\b[^>]*?\sdata-i18n=\"([^\"]+)\"[^>]*>", doc))
    for m in reversed(marks):
        key = m.group(1)
        if key not in ko:
            raise BuildError(f"{page}: no Korean text for data-i18n=\"{key}\"")
        used.add(key)
        inner_start, inner_end, _, _ = element_span(doc, m.start())
        if "data-i18n=" in doc[inner_start:inner_end]:
            raise BuildError(f"{page}: data-i18n=\"{key}\" contains another data-i18n element")
        doc = doc[:inner_start] + ko[key] + doc[inner_end:]

    def attrs(m: re.Match) -> str:
        tag = m.group(0)
        for pair in m.group(1).split(";"):
            name, key = pair.split("=")
            if key not in ko:
                raise BuildError(f"{page}: no Korean text for attribute key \"{key}\"")
            used.add(key)
            tag, n = re.subn(rf"\s{re.escape(name)}=\"[^\"]*\"", f" {name}=\"{html.escape(ko[key])}\"", tag, count=1)
            if not n:
                raise BuildError(f"{page}: attribute {name} not found for key \"{key}\"")
        return tag

    return re.sub(r"<[a-zA-Z][\w-]*\b[^>]*?\sdata-i18n-attrs=\"([^\"]+)\"[^>]*>", attrs, doc)


def set_attr(doc: str, pattern: str, value: str, what: str) -> str:
    doc, n = re.subn(pattern, lambda m: m.group(1) + html.escape(value) + m.group(2), doc, count=1)
    if n != 1:
        raise BuildError(f"could not set {what}")
    return doc


def korean(doc: str, name: str, ko: dict, used: set[str], log: dict) -> str:
    cfg, head = PAGES[name], ko["@head"][name]
    used.add("@head")
    doc = translate(doc, ko, used, name)
    doc = refresh(doc, log, "ko")
    doc = set_attr(doc, r"(<html lang=\")en(\")", "ko", "html lang")
    doc = set_attr(doc, r"(<html[^>]*\sdata-alt=\")[^\"]*(\")", cfg["to_en"], "data-alt")
    doc = set_attr(doc, r"(<title>).*?(</title>)", head["title"], "title")
    doc = set_attr(doc, r"(<meta name=\"description\" content=\")[^\"]*(\")", head["description"], "description")
    doc = set_attr(doc, r"(<meta property=\"og:title\" content=\")[^\"]*(\")", head["og_title"], "og:title")
    doc = set_attr(doc, r"(<meta property=\"og:description\" content=\")[^\"]*(\")", head["og_description"], "og:description")
    doc = set_attr(doc, r"(<meta property=\"og:locale\" content=\")[^\"]*(\")", "ko_KR", "og:locale")
    doc = set_attr(doc, r"(<meta property=\"og:locale:alternate\" content=\")[^\"]*(\")", "en_US", "og:locale:alternate")
    url = SITE + "ko/" + cfg["path"]
    doc = set_attr(doc, r"(<meta property=\"og:url\" content=\")[^\"]*(\")", url, "og:url")
    doc = set_attr(doc, r"(<link rel=\"canonical\" href=\")[^\"]*(\")", url, "canonical")
    # language switch
    doc = set_attr(doc, r"(<a [^>]*?data-lang=\"en\"[^>]*?href=\")[^\"]*(\")", cfg["to_en"] + "?lang=en", "EN link")
    doc = set_attr(doc, r"(<a [^>]*?data-lang=\"ko\"[^>]*?href=\")[^\"]*(\")", cfg["self_ko"], "KO link")
    doc, n1 = re.subn(r"(<a [^>]*?data-lang=\"en\"[^>]*?) aria-current=\"true\"", r"\1", doc)
    doc, n2 = re.subn(r"(<a [^>]*?data-lang=\"ko\")", '\\1 aria-current="true"', doc)
    if (n1, n2) != (1, 1):
        raise BuildError(f"{name}: language switch markup changed")
    # root assets
    for asset in ROOT_ASSETS:
        doc = re.sub(rf"((?:href|src)=\")({re.escape(asset)})", r"\1../\2", doc)
    doc = doc.replace("<!-- build:preload-ko -->",
                      "<link rel=\"preload\" href=\"../fonts/pw-hangul-400.woff2\" as=\"font\" type=\"font/woff2\" crossorigin>\n"
                      "<link rel=\"preload\" href=\"../fonts/pw-hangul-700.woff2\" as=\"font\" type=\"font/woff2\" crossorigin>")
    return "<!-- Generated by tools/build.py from " + name + " and i18n/ko.json. Do not edit. -->\n" + doc


def sitemap(log: dict) -> str:
    day = log["updated"]
    urls = []
    for cfg in PAGES.values():
        en, ko = SITE + cfg["path"], SITE + "ko/" + cfg["path"]
        for loc in (en, ko):
            urls.append(f"  <url><loc>{loc}</loc><lastmod>{day}</lastmod>"
                        f"<xhtml:link rel=\"alternate\" hreflang=\"en\" href=\"{en}\"/>"
                        f"<xhtml:link rel=\"alternate\" hreflang=\"ko\" href=\"{ko}\"/>"
                        f"<xhtml:link rel=\"alternate\" hreflang=\"x-default\" href=\"{en}\"/></url>")
    return ("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
            "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\" xmlns:xhtml=\"http://www.w3.org/1999/xhtml\">\n"
            + "\n".join(urls) + "\n</urlset>\n")


def outputs() -> dict[str, str]:
    log = json.loads((ROOT / "progress.json").read_text(encoding="utf-8"))
    ko = json.loads((ROOT / "i18n" / "ko.json").read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    used: set[str] = set()
    for name, cfg in PAGES.items():
        source = (ROOT / name).read_text(encoding="utf-8")
        english = refresh(source, log, "en")
        out[name] = english
        out[cfg["ko"]] = korean(english, name, ko, used, log)
    unused = sorted(set(ko) - used)
    if unused:
        raise BuildError("i18n/ko.json has keys no page uses: " + ", ".join(unused))
    out["404.html"] = stamp((ROOT / "404.html").read_text(encoding="utf-8"))
    out["sitemap.xml"] = sitemap(log)
    return out


def main(argv: list[str]) -> int:
    check = "--check" in argv
    try:
        out = outputs()
    except BuildError as err:
        print(f"build: {err}", file=sys.stderr)
        return 2
    stale = []
    for rel, text in out.items():
        path = ROOT / rel
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            stale.append(rel)
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
    if check and stale:
        print("build: out of date: " + ", ".join(stale) + ". Run: python3 tools/build.py", file=sys.stderr)
        return 1
    print("build: " + (("wrote " + ", ".join(stale)) if stale else "everything is up to date"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
