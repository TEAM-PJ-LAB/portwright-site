# Portwright by TeamPJ

Security backports for vendor BSP kernels.

Portwright by TeamPJ finds the CVE fixes a SoC vendor's Linux kernel is missing, ports each one to that kernel, checks that it applies and builds under the board's configuration, and writes the patches, a report for every CVE and a VEX file (OpenVEX and CycloneDX).

- **Site:** https://team-pj-lab.github.io/portwright-site/
- **Sample output of one real scan:** [`sample/rpi-6.12/`](sample/rpi-6.12/)
- **Tests by date since 8 November 2026:** https://team-pj-lab.github.io/portwright-site/progress.html
- **Public test data:** https://team-pj-lab.github.io/portwright-data
- **Built by TeamPJ:** https://team-pj-lab.github.io/

It is not related to other projects or companies named Portwright. Portwright is pre-release. To get a free assessment of your kernel, write to pj.southkorea@gmail.com with your SoC, BSP branch or tag, defconfig and architecture.

## This repository

The product site. Static files served by GitHub Pages (branch `main`, folder `/`). Nothing is loaded from another server: fonts are in `fonts/`, and the site sets no cookies.

| Path | What it is |
|---|---|
| `index.html`, `progress.html` | The English pages. Written by hand. These are the source. |
| `i18n/ko.json` | The Korean text, one entry for every `data-i18n` key in the English pages. |
| `ko/index.html`, `ko/progress.html` | The Korean pages. **Generated**; do not edit. |
| `progress.json` | The entries of the test log. The company site reads this file too. |
| `style.css`, `site.js` | Styles and behaviour for all pages. `site.js` also plays the drawing on the product page as the reader scrolls. |
| `404.html` | The page GitHub Pages shows for a wrong address. |
| `fonts/` | IBM Plex Sans, IBM Plex Sans Condensed, IBM Plex Mono and a Korean subset of IBM Plex Sans KR (SIL Open Font License; licence alongside). |
| `sample/rpi-6.12/` | The output of one real scan, linked from the "Sample scan" section. |
| `sitemap.xml` | **Generated.** |
| `tools/build.py` | Writes the generated files. Python 3, no packages needed. |
| `tools/scene.py` | The drawing at the top of the product page (an SVG) and the timeline of its five scenes. `build.py` puts both into the page. |
| `tools/fonts.py` | Rebuilds `fonts/`. Needed only when Korean text uses a syllable the subset lacks; the tests say so. |
| `tests/` | Checks of the files and of the pages in a browser. |

### After any change

```
python3 tools/build.py          # Korean pages, the log on each page, the drawing, sitemap
python3 -m pytest tests -q      # needs: pip install pytest playwright fonttools brotli, and Chrome
```

`build.py` stops with a message if a `data-i18n` key has no Korean text or a Korean entry is no longer used. Commit the generated files together with the change. The same two commands run on every push (`.github/workflows/test.yml`).

To change wording: edit the English in `index.html` or `progress.html` and the Korean under the same key in `i18n/ko.json`, then build.

The numbers in "Results" and the hero are fixed to the product brief dated 24 December 2026. Change them only together with the brief.

### Adding a test to the log

Add one entry at the top of `entries` in `progress.json` (below any `next` entry), set `updated`, and build. Never edit or remove an old result; a test checks the entries published up to 24 December 2026 against a copy.

- `date`: Korean date. `e`: engine version. `t` and `r`: title and result, each `["English", "Korean"]`.
- `tag`: `test`, `key`, `lost` (lost or no clear win), `prelim` (not final), `build`, `doc`, `next`.
- `n` and `b`: number of fixes, and `["tool", correct, wrong]` for each tool.

When a new version of the documents is written, add a `doc` entry. The chart and the run table on `progress.html` load from `https://team-pj-lab.github.io/live/data/portwright.json`, which holds the complete runs on the numbered test sets; if that file cannot be read, the two sections are hidden and the log still shows.

### The drawing on the product page

The first screen stays in place while the reader scrolls through five scenes: the fix upstream, the wrong landing in the vendor tree, the port, the three checks, the files that come out. It is an illustration of the mechanism and is labelled as one; the real output is in the "Sample scan" section. To change a shape, a position or the timing, edit `tools/scene.py` and build. With scripts off, or when the reader's system asks for reduced motion, the page shows the opening view and the five captions as ordinary text.

### Languages

English is at `/`, Korean at `/ko/`. A first visit follows the language the company site last showed (`pj-lang`, same host) or else the browser's language; the EN and KO links store the reader's choice in the browser (`pw-lang`) and that choice wins from then on. `?lang=en` or `?lang=ko` on any page does the same.
