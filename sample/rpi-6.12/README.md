# Sample output: one `portwright scan`

The files here are the unedited output of one scan, shown on the site under "Sample scan".

| | |
|---|---|
| Tree | Raspberry Pi `rpi-6.12.y` at commit `2569533d6c33` (public: `raspberrypi/linux`) |
| Configuration | `bcm2711_defconfig`, arm64 |
| Engine | Portwright Engine 0.37.0, 21 November 2026 |
| Cap | `--max-tasks 12` (12 fixes may reach the port stage) |

| File | What it is |
|---|---|
| `report.md` | One row per CVE: verdict and reason, including every fix that was not run |
| `vex.openvex.json` | The same results as OpenVEX 0.2.0 |
| `vex.cdx.json` | The same results as CycloneDX 1.6 VEX |
| `patches/CVE-2026-98682.mbox` | A `verified` patch |
| `patches/CVE-2026-98685.mbox` | A `verified` patch that was ported again on top of CVE-2026-98682, because the two conflicted |

`cust-rpi612` is the name this scan was given on the command line.

The scan itself runs no boot or runtime test, and the report says so. The patches are backports of upstream Linux fixes and carry the kernel's licence, GPL-2.0.

Portwright is not affiliated with Raspberry Pi.
