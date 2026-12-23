# Portwright by TeamPJ

Security backports for vendor BSP kernels.

Portwright by TeamPJ finds the CVE fixes a SoC vendor's Linux kernel is missing, ports each one to that kernel, checks that it applies and builds under the board's configuration, and writes the patches, a report for every CVE and a VEX file (OpenVEX and CycloneDX).

- **Site:** https://team-pj-lab.github.io/portwright-site/
- **Sample output of one real scan:** [`sample/rpi-6.12/`](sample/rpi-6.12/)
- **Every test by date since 8 November 2026:** https://team-pj-lab.github.io/portwright-site/progress.html
- **Public test data:** https://team-pj-lab.github.io/portwright-data
- **Built by TeamPJ:** https://team-pj-lab.github.io/

It is not related to other projects or companies named Portwright. Portwright is pre-release. To get a free assessment of your kernel, write to pj.southkorea@gmail.com with your SoC, BSP branch or tag, defconfig and architecture.

## This repository

The product site. Static, no build step.

- `index.html`: the product page (English and Korean)
- `progress.html`: the test log
- `progress.json`: the entries of the log; `log.js` draws them on both pages
- `style.css`: styles for both pages
- `sample/rpi-6.12/`: the output of one real scan, linked from the "A real run" section
- `og.png`: the image shown when the site is shared
- Deploy: GitHub Pages, branch `main`, folder `/`

The numbers in "Results" and the hero are fixed to the product brief dated 24 December 2026. Change them only together with the brief.

### Adding a test to the log

Add one line at the top of `entries` in `progress.json` (below any `next` entry). Never edit or remove an old result.

- `date`: Korean date. `e`: engine version. `t` and `r`: title and result, each `["English", "Korean"]`.
- `tag`: `test`, `key`, `lost` (lost or no clear win), `prelim` (not final), `build`, `doc`, `next`.
- `n` and `b`: number of fixes, and `["tool", correct, wrong]` for each tool.

When a new version of the documents is written, add a `doc` entry. The chart and the run table on `progress.html` load from `https://team-pj-lab.github.io/live/data/portwright.json`.
