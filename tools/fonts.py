#!/usr/bin/env python3
"""Fetch the site's typefaces and write the files in fonts/.

    python3 tools/fonts.py            # needs npm (registry access) and: pip install fonttools brotli

The site serves its own fonts so that a visit loads nothing from a third party.

- IBM Plex Sans 400/500/600, IBM Plex Sans Condensed 600/700 and IBM Plex Mono 400/500: the latin files of the
  fontsource packages, unchanged.
- Korean: IBM Plex Sans KR 400 and 700, cut down to the Hangul listed in fonts/hangul.txt. Because that is a
  modified version of a font with a reserved name, the cut-down files are renamed "Portwright Hangul".

fonts/hangul.txt only grows: every Hangul syllable found in the site's pages and data is added to it. Run this
script again when tests/test_static.py::test_fonts_cover_the_text reports a missing syllable.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "fonts"
PACKAGES = {
    "sans": "@fontsource/ibm-plex-sans@6.0.1",
    "cond": "@fontsource/ibm-plex-sans-condensed@6.0.1",
    "mono": "@fontsource/ibm-plex-mono@6.0.1",
    "kr": "@fontsource/ibm-plex-sans-kr@6.0.0",
}
COPIES = {
    "sans": {f"ibm-plex-sans-latin-{w}-normal.woff2": f"ibm-plex-sans-latin-{w}.woff2" for w in (400, 500, 600)},
    "cond": {f"ibm-plex-sans-condensed-latin-{w}-normal.woff2": f"ibm-plex-sans-condensed-latin-{w}.woff2" for w in (600, 700)},
    "mono": {"ibm-plex-mono-latin-400-normal.woff2": "ibm-plex-mono-latin-400.woff2",
             "ibm-plex-mono-latin-500-normal.woff2": "ibm-plex-mono-latin-500.woff2"},
}
HANGUL_WEIGHTS = {400: "Regular", 700: "Bold"}
HANGUL_NAME = "Portwright Hangul"
TEXT_FILES = ("*.html", "ko/*.html", "i18n/*.json", "progress.json", "site.js")


def site_hangul() -> set[str]:
    found: set[str] = set()
    for pattern in TEXT_FILES:
        for f in ROOT.glob(pattern):
            found |= set(re.findall(r"[\uac00-\ud7a3]", f.read_text(encoding="utf-8")))
    return found


def fetch(spec: str, into: Path) -> Path:
    name = subprocess.run(["npm", "pack", "--silent", spec], cwd=into, check=True, capture_output=True,
                          text=True).stdout.strip().splitlines()[-1]
    dest = into / name.removesuffix(".tgz")
    with tarfile.open(into / name) as tar:
        tar.extractall(dest, filter="data")
    return dest / "package"


def rename(font: TTFont, style: str) -> None:
    full = f"{HANGUL_NAME} {style}"
    values = {1: HANGUL_NAME, 2: style, 3: f"{full}; subset of IBM Plex Sans KR", 4: full,
              6: full.replace(" ", ""), 16: HANGUL_NAME, 17: style}
    table = font["name"]
    for record in list(table.names):
        if record.nameID in values:
            record.string = values[record.nameID]
        elif record.nameID not in (0, 5, 7, 8, 9, 11, 12, 13, 14):
            table.names.remove(record)


def main() -> int:
    OUT.mkdir(exist_ok=True)
    listed = OUT / "hangul.txt"
    hangul = set(listed.read_text(encoding="utf-8").strip()) if listed.exists() else set()
    hangul |= site_hangul()
    listed.write_text("".join(sorted(hangul)) + "\n", encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        pkg = {key: fetch(spec, work) for key, spec in PACKAGES.items()}
        for key, files in COPIES.items():
            for src, dst in files.items():
                shutil.copyfile(pkg[key] / "files" / src, OUT / dst)
        shutil.copyfile(pkg["mono"] / "LICENSE", OUT / "OFL-IBM-Plex.txt")
        jamo = set(range(0x3131, 0x318F))
        for weight, style in HANGUL_WEIGHTS.items():
            font = TTFont(pkg["kr"] / "files" / f"ibm-plex-sans-kr-korean-{weight}-normal.woff2")
            options = subset.Options()
            options.flavor = "woff2"
            options.layout_features = ["*"]
            options.name_IDs = ["*"]
            options.notdef_outline = True
            cutter = subset.Subsetter(options)
            cutter.populate(unicodes=sorted({ord(c) for c in hangul} | jamo))
            cutter.subset(font)
            rename(font, style)
            font.save(OUT / f"pw-hangul-{weight}.woff2")
    for f in sorted(OUT.glob("*.woff2")):
        print(f"{f.name:34s} {f.stat().st_size:>8,d} bytes")
    print(f"hangul.txt: {len(hangul)} syllables")
    return 0


if __name__ == "__main__":
    sys.exit(main())
