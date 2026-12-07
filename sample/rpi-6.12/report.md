# Portwright scan: cust-rpi612 @ 2569533d6c33

Engine 0.37.0; stable series 6.12; 26 task(s) run, 12 of them ported (`--max-tasks` 12; the rest were decided before porting); LLM spend $0.192.
`verified` = builds (L1 + L2) and contains upstream's changes; `review` = builds but adapted, a human must read it (`patches/review/`). Nothing here was boot- or runtime-tested.

| CVE | Verdict | Reason |
|---|---|---|
| CVE-2026-100080 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-100081 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-100082 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-89556 | incomplete | 2 hunk(s) not ported: kernel/module/main.c#1, kernel/module/main.c#3 |
| CVE-2026-89866 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-92499 | verified | L1+L2; contains upstream's changes |
| CVE-2026-98176 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-98177 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-98180 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-98228 | unverified | L2: arch/mips/Kconfig (not a .c or .h file) is not compiled under the vendor defconfig |
| CVE-2026-98408 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-98439 | verified | L1+L2; contains upstream's changes |
| CVE-2026-98449 | verified | L1+L2; contains upstream's changes |
| CVE-2026-98466 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-98674 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-98682 | verified | L1+L2; contains upstream's changes |
| CVE-2026-98683 | verified | L1+L2; contains upstream's changes |
| CVE-2026-98684 | verified | L1+L2; contains upstream's changes |
| CVE-2026-98685 | verified | L1+L2; contains upstream's changes |
| CVE-2026-98714 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-98715 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-98786 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-98853 | verified | L1+L2; contains upstream's changes |
| CVE-2026-98863 | not_affected | no touched file is compiled under the vendor defconfig |
| CVE-2026-98920 | verified | L1+L2; contains upstream's changes |
| CVE-2026-98978 | verified | L1+L2; contains upstream's changes |
| CVE-2026-98989 | not run | over --max-tasks 12 |
| CVE-2026-98996 | not run | over --max-tasks 12 |
| CVE-2026-99021 | not run | over --max-tasks 12 |
| CVE-2026-99026 | not run | over --max-tasks 12 |
| CVE-2026-99076 | not run | over --max-tasks 12 |
| CVE-2026-99086 | not run | over --max-tasks 12 |
| CVE-2026-99087 | not run | over --max-tasks 12 |
| CVE-2026-99109 | not run | over --max-tasks 12 |
| CVE-2026-99122 | not run | over --max-tasks 12 |
| CVE-2026-99146 | not run | over --max-tasks 12 |
| CVE-2026-99172 | not run | over --max-tasks 12 |
| CVE-2026-99270 | not run | over --max-tasks 12 |
| CVE-2026-99271 | not run | over --max-tasks 12 |
| CVE-2026-99273 | not run | over --max-tasks 12 |
| CVE-2026-99274 | not run | over --max-tasks 12 |
| CVE-2026-99281 | not run | over --max-tasks 12 |
| CVE-2026-99282 | not run | over --max-tasks 12 |
| CVE-2026-99283 | not run | over --max-tasks 12 |
| CVE-2026-99284 | not run | over --max-tasks 12 |
| CVE-2026-99286 | not run | over --max-tasks 12 |
| CVE-2026-99287 | not run | over --max-tasks 12 |
| CVE-2026-99288 | not run | over --max-tasks 12 |
| CVE-2026-99290 | not run | over --max-tasks 12 |
| CVE-2026-99292 | not run | over --max-tasks 12 |
| CVE-2026-99295 | not run | over --max-tasks 12 |
| CVE-2026-99296 | not run | over --max-tasks 12 |
| CVE-2026-99297 | not run | over --max-tasks 12 |
| CVE-2026-99298 | not run | over --max-tasks 12 |
| CVE-2026-99299 | not run | over --max-tasks 12 |
| CVE-2026-99300 | not run | over --max-tasks 12 |
| CVE-2026-99301 | not run | over --max-tasks 12 |
| CVE-2026-99302 | not run | over --max-tasks 12 |
| CVE-2026-99303 | not run | over --max-tasks 12 |
| CVE-2026-99304 | not run | over --max-tasks 12 |
| CVE-2026-99305 | not run | over --max-tasks 12 |
| CVE-2026-99306 | not run | over --max-tasks 12 |
| CVE-2026-99307 | not run | over --max-tasks 12 |
| CVE-2026-99309 | not run | over --max-tasks 12 |
| CVE-2026-99310 | not run | over --max-tasks 12 |
| CVE-2026-99311 | not run | over --max-tasks 12 |

### Applying all verified patches together
`patches/*.mbox` in CVE order, one after another, on the scanned commit (no build).
All 10 apply in order.
- CVE-2026-98685 was ported again on top of CVE-2026-98682 (it conflicted with them on the vendor commit); apply it after them

### Patches that are not verified (`patches/not-verified/`)
Kept for an engineer to finish; do not apply them as they are.
- CVE-2026-89556: incomplete: 2 hunk(s) not ported: kernel/module/main.c#1, kernel/module/main.c#3
- CVE-2026-98228: unverified: L2: arch/mips/Kconfig (not a .c or .h file) is not compiled under the vendor defconfig
