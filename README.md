# Portwright by Team PJ

Security backports for vendor BSP kernels.

Portwright by Team PJ finds the CVE fixes a SoC vendor's Linux kernel is missing, ports each one to that kernel, checks that it applies and builds under the board's configuration, and writes the patches, a report for every CVE and a VEX file (OpenVEX and CycloneDX).

- **Site:** https://team-pj-lab.github.io/portwright-site/
- **Sample output of one real scan:** [`sample/rpi-6.12/`](sample/rpi-6.12/)
- **Evaluation numbers, updated from the repository:** https://team-pj-lab.github.io/live/
- **Built by Team PJ:** https://team-pj-lab.github.io/

It is not related to other projects or companies named Portwright. Portwright is pre-release. To get a free gap report for your kernel, write to pj.southkorea@gmail.com with your SoC, BSP branch or tag, defconfig and architecture.

## This repository

The product site. Static, no build step.

- `index.html`: the whole site (inline CSS and JS, English and Korean)
- `sample/rpi-6.12/`: the output of one real scan, linked from the "A real run" section
- `og.png`: the image shown when the site is shared
- Deploy: GitHub Pages, branch `main`, folder `/`

The "Results" section (both tables) and the one-line result under the hero buttons read `https://team-pj-lab.github.io/live/data/portwright.json` when the page loads, so their numbers are never typed in here. Everything else on the page comes from the files in `sample/rpi-6.12/` or from the Portwright repository's results (the QEMU boot check is in `bench/results/board/rpi-6.12/`); change the page when those change.
