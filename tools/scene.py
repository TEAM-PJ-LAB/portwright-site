"""The drawing on the product page: an isometric view of a fix moving from Linux stable to a vendor kernel.

build.py calls svg() and puts the result between <!-- build:scene --> and <!-- /build:scene -->. The same
function writes the timeline that site.js plays as the reader scrolls, so every position is computed here, once.

World: x runs down-right, y down-left, z up. One unit is one CSS pixel at scale 1.
"""
from __future__ import annotations

import json

C, S = 0.8660254, 0.5
ISO = "matrix(0.866 0.5 -0.866 0.5 0 0)"   # the ground plane, as seen in the drawing


def P(x: float, y: float, z: float = 0) -> tuple[float, float]:
    return round(C * (x - y), 1), round(S * (x + y) - z, 1)


def pts(*points: tuple[float, float]) -> str:
    return " ".join(f"{x},{y}" for x, y in points)


# ---------- layout ----------
SW, SH, T = 300, 440, 22           # a slab: the top face and its thickness
U0, V0 = (0, 0), (370, -370)       # Linux stable, the vendor tree
SX, SY, SHW, SHH, SZ = 50, 50, 200, 340, 80   # the file sheet floating above each slab
ROW0, ROWH, BAR = 18, 14, 8


def ry(i: int) -> int:
    return ROW0 + ROWH * i


# rows of a file: (row, indent, length, kind). kind: "" code, "h" function header, "v" vendor's own line
U_ROWS = [(0, 0, 96, "h"), (1, 12, 140, ""), (2, 12, 84, ""), (3, 12, 120, ""), (4, 0, 12, ""),
          (6, 0, 104, "h"), (7, 12, 132, ""), (8, 12, 92, ""), (12, 12, 110, ""), (13, 12, 76, ""), (14, 0, 12, ""),
          (16, 0, 88, "h"), (17, 12, 128, ""), (18, 12, 70, ""), (19, 12, 112, ""), (20, 12, 54, ""), (21, 0, 12, "")]
V_ROWS = [(0, 0, 96, "h"), (1, 12, 140, ""), (2, 12, 150, "v"), (3, 12, 96, "v"), (4, 12, 124, "v"), (5, 12, 84, ""),
          (6, 12, 120, ""), (7, 0, 12, ""),
          (9, 0, 104, "h"), (10, 12, 132, ""), (11, 12, 92, ""), (15, 12, 110, ""), (16, 12, 76, ""), (17, 0, 12, ""),
          (19, 0, 88, "h"), (20, 12, 128, ""), (21, 12, 70, "")]
FIX = [(0, 150), (12, 118), (12, 58)]          # the three lines of the fix: (indent inside the hunk, length)
FIX_ROW_U, WRONG_ROW_V, RIGHT_ROW_V = 9, 4, 12
HX = SX + 14 + 12                              # x of the hunk on a sheet


def hunk_at(origin: tuple[int, int], row: int) -> tuple[int, int]:
    return origin[0] + HX, origin[1] + SY + ry(row)


H_U, H_WRONG, H_RIGHT = hunk_at(U0, FIX_ROW_U), hunk_at(V0, WRONG_ROW_V), hunk_at(V0, RIGHT_ROW_V)
HZ = SZ + 1
SHEET_U = (U0[0] + SX + SHW / 2, U0[1] + SY + SHH / 2)
SHEET_V = (V0[0] + SX + SHW / 2, V0[1] + SY + SHH / 2)
DOCS = [(400, 215, "patches/*.mbox"), (540, 215, "report.md"), (680, 215, "vex.openvex.json")]
DOC_W, DOC_H = 110, 150
PLATES = [("g1", "L1 apply", 104), ("g2", "L2 build", 132), ("g3", "match", 160)]


# ---------- pieces ----------

def at(x: float, y: float, z: float, inner: str, **attrs: str) -> str:
    """inner, drawn on a horizontal plane at height z, with (x, y) as its origin."""
    px, py = P(x, y, z)
    extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<g transform="translate({px} {py})"{extra}><g transform="{ISO}">{inner}</g></g>'


def grid() -> str:
    lines = []
    for i, v in enumerate(range(-880, 1541, 55)):
        cls = ' class="major"' if i % 4 == 0 else ""
        lines.append(f'<line{cls} x1="{v}" y1="-1100" x2="{v}" y2="1300"/>')
        lines.append(f'<line{cls} x1="-880" y1="{v - 220}" x2="1540" y2="{v - 220}"/>')
    return f'<g class="grid" transform="{ISO}">{"".join(lines)}</g>'


def slab(origin: tuple[int, int], label: str, vendor: bool) -> str:
    x, y = origin
    left = pts(P(x, y + SH, T), P(x + SW, y + SH, T), P(x + SW, y + SH, 0), P(x, y + SH, 0))
    right = pts(P(x + SW, y, T), P(x + SW, y + SH, T), P(x + SW, y + SH, 0), P(x + SW, y, 0))
    top = [f'<rect class="top" width="{SW}" height="{SH}"/>']
    # the rest of the tree: other files, drawn as short strokes
    for r in range(11):
        yy = 34 + r * 37
        for c, (x0, w) in enumerate(((16, 22), (262, 22))):
            top.append(f'<line class="file" x1="{x0}" y1="{yy}" x2="{x0 + w - (r * 7 + c * 5) % 12}" y2="{yy}"/>')
    if vendor:
        for bx, by, bw, bh in ((14, 402, 120, 26), (150, 402, 78, 26), (262, 300, 26, 84)):
            top.append(f'<rect class="vend" x="{bx}" y="{by}" width="{bw}" height="{bh}"/>')
    top.append(f'<text class="slab-t" transform="translate({SW + 44} {SH / 2}) rotate(-90)" text-anchor="middle">{label}</text>')
    shadow = f'<rect class="shade" x="{SX + 10}" y="{SY + 10}" width="{SHW}" height="{SHH}"/>'
    return (f'<polygon class="side l" points="{left}"/><polygon class="side r" points="{right}"/>'
            + at(x, y, T, "".join(top) + shadow))


def leaders(origin: tuple[int, int]) -> str:
    x, y = origin
    out = []
    for cx, cy in ((SX, SY + SHH), (SX + SHW, SY + SHH), (SX + SHW, SY)):
        (x1, y1), (x2, y2) = P(x + cx, y + cy, SZ), P(x + cx, y + cy, T)
        out.append(f'<line class="lead" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')
    return "".join(out)


def bar(x: float, y: float, w: float, cls: str = "") -> str:
    c = f' class="{cls}"' if cls else ""
    return f'<rect{c} x="{x}" y="{y}" width="{w}" height="{BAR}" rx="2"/>'


def sheet(origin: tuple[int, int], rows: list, names: dict[int, str], extra: str = "") -> str:
    inner = [f'<rect class="paper" width="{SHW}" height="{SHH}"/>']
    for row, indent, length, kind in rows:
        inner.append(bar(14 + indent, ry(row), length, {"h": "hd", "v": "vl"}.get(kind, "")))
    for row, name in names.items():
        inner.append(f'<text class="fn" x="-10" y="{ry(row) + 8}" text-anchor="end">{name}</text>')
    return at(origin[0] + SX, origin[1] + SY, SZ, "".join(inner) + extra, **{"class": "sheet-g"})


def hunk_shape() -> str:
    bars = "".join(bar(indent, i * ROWH, length) for i, (indent, length) in enumerate(FIX))
    return f'<rect class="plate" x="-8" y="-7" width="174" height="50" rx="3"/>{bars}'


def plate(pid: str, label: str, dashed: bool = False) -> str:
    """A check, drawn as a frame the size of the file that comes down over it. Its name stands upright beside it."""
    inner = f'<rect class="frame" width="{SHW}" height="{SHH}"/><line class="sweep" x1="0" y1="0" x2="{SHW}" y2="0"/>'
    lx, ly = P(SHW, 0)
    name = (f'<g transform="translate({lx + 16} {ly - 12})"><g class="tick"><circle r="10" cx="10" cy="10"/>'
            f'<path d="M5 10.5l3.6 3.6 6.6-7.6"/></g><text class="tab" x="28" y="15.5">{label}</text></g>')
    cls = "plate-g dashed" if dashed else "plate-g"
    return f'<g id="{pid}" class="{cls}" opacity="0"><g transform="{ISO}">{inner}</g>{name}</g>'


def doc(i: int, x: int, y: int, label: str) -> str:
    rows = "".join(bar(12, 16 + r * 13, w) for r, w in enumerate((70, 84, 52, 78, 40, 66)))
    if i == 0:
        rows = "".join(bar(12, 16 + r * 13, w, "fx" if 1 <= r <= 3 else "") for r, w in enumerate((70, 84, 62, 40, 78, 52)))
    return (f'<g id="d{i + 1}" class="doc-g" opacity="0"><g transform="{ISO}">'
            f'<rect class="paper" width="{DOC_W}" height="{DOC_H}"/>{rows}</g>'
            f'<text class="note" x="-6" y="-12">{label}</text></g>')


# ---------- the drawing ----------

def drawing() -> str:
    ux, uy = U0
    vx, vy = V0
    parts = [grid()]
    # how far the vendor tree has moved away from upstream: a dimension line under both
    (ax, ay), (bx, by) = P(ux + SW, uy + SH), P(vx + SW, vy + SH)
    ay = by = max(ay, by) + T + 44
    parts.append(f'<g id="drift"><path class="dim" d="M{ax} {ay}H{bx}M{ax} {ay - 8}v16M{bx} {by - 8}v16"/>'
                 f'<text class="note" x="{round((ax + bx) / 2, 1)}" y="{ay - 10}" text-anchor="middle">drift</text></g>')
    parts.append(slab(U0, "linux-stable", False))
    parts.append(slab(V0, "vendor BSP", True))
    parts.append(leaders(U0) + leaders(V0))
    # upstream keeps its fix: the three lines stay there as an outline when the copy leaves
    ghost = "".join(bar(14 + 12 + indent, ry(FIX_ROW_U + i), length, "ghost") for i, (indent, length) in enumerate(FIX))
    parts.append(sheet(U0, U_ROWS, {6: "ring_stop()"}, ghost))
    slot = (f'<rect id="slot" class="slot" opacity="0" x="{14 + 12 - 8}" y="{ry(RIGHT_ROW_V) - 7}" width="174" height="50" rx="3"/>'
            f'<g id="marks" opacity="0"><path class="brk" d="M4 {ry(0) - 8}h-8v{ry(7) - ry(0) + 24}h8"/>'
            f'<path class="brk" d="M4 {ry(9) - 8}h-8v{ry(17) - ry(9) + 24}h8"/></g>')
    parts.append(sheet(V0, V_ROWS, {0: "ring_reset()", 9: "ring_stop()"}, slot))
    # the path the fix is about to take
    (x0, y0), (x1, y1) = P(*H_U, HZ), P(*H_RIGHT, HZ)
    x0, y0, x1, y1 = x0 + 60, y0 + 10, x1 + 60, y1 + 4
    parts.append(f'<g id="arc"><path class="arc" d="M{x0} {y0}Q{round((x0 + x1) / 2, 1)} {round(min(y0, y1) - 250, 1)} {x1} {y1}"/>'
                 f'<path class="arc-h" d="M{x1 - 13} {y1 - 16}L{x1} {y1}L{x1 + 2} {y1 - 20}"/></g>')
    sx, sy = P(*H_U, HZ)
    parts.append(f'<g id="hshade" class="hshade" transform="translate({sx} {sy})" opacity="0"><g transform="{ISO}">'
                 f'<rect x="-8" y="-7" width="174" height="50" rx="3"/></g></g>')
    parts.append(f'<g id="hunk" class="hunk" transform="translate({sx} {sy})"><g transform="{ISO}">{hunk_shape()}</g></g>')
    # callouts, upright
    cx, cy = P(H_U[0] + 150, H_U[1] + 14, HZ)
    parts.append(f'<g id="call1" opacity="0"><path class="leader" d="M{cx} {cy}l44 -70h62"/>'
                 f'<circle class="pin" cx="{cx}" cy="{cy}" r="3.5"/>'
                 f'<text class="note" x="{cx + 50}" y="{cy - 78}">CVE fix</text></g>')
    tx, ty = P(*H_WRONG, HZ)
    tx, ty = tx + 14, ty - 186
    parts.append(f'<g id="term" class="term" opacity="0" transform="translate({tx} {ty})">'
                 f'<rect width="268" height="62" rx="4"/><text x="14" y="25"><tspan class="pr">$</tspan> git apply -v fix.patch</text>'
                 f'<text x="14" y="46">Applied patch ring.c cleanly.</text></g>')
    wx, wy = P(H_WRONG[0] + 80, H_WRONG[1] + 18, HZ)
    parts.append(f'<g id="cross" class="cross" opacity="0" transform="translate({wx} {wy})">'
                 f'<circle r="17"/><path d="M-7 -7l14 14M7 -7l-14 14"/></g>')
    px, py = P(V0[0] + SX, V0[1] + SY, 0)
    plates = "".join(plate(pid, label) for pid, label, _ in PLATES) + plate("g4", "L3 boot (optional)", True)
    parts.append(f'<g transform="translate({px} {py})">{plates}</g>')
    stx, sty = P(H_RIGHT[0] + 196, H_RIGHT[1] + 6, HZ)
    parts.append(f'<g id="stamp" class="stamp" opacity="0" transform="translate({stx} {sty})"><g transform="rotate(-9)">'
                 f'<rect x="-6" y="-21" width="112" height="32" rx="4"/><text x="50" y="1" text-anchor="middle">verified</text></g></g>')
    parts.append("".join(doc(i, x, y, label) for i, (x, y, label) in enumerate(DOCS)))
    return "".join(parts)


# ---------- the timeline: t counts scenes, 0 (the opening view) to 5 ----------

def xy(pos: tuple[float, float], z: float) -> list[float]:
    return list(P(pos[0], pos[1], z))


def timeline() -> dict:
    mid = ((H_U[0] + H_WRONG[0]) / 2, (H_U[1] + H_WRONG[1]) / 2)
    hunk = [[0, *xy(H_U, HZ)], [1.05, *xy(H_U, HZ)], [1.3, *xy(H_U, 190)], [1.52, *xy(mid, 236)],
            [1.76, *xy(H_WRONG, 190)], [1.95, *xy(H_WRONG, HZ)], [2.15, *xy(H_WRONG, HZ)], [2.4, *xy(H_WRONG, 172)],
            [2.72, *xy(H_RIGHT, 172)], [2.94, *xy(H_RIGHT, HZ)], [5, *xy(H_RIGHT, HZ)]]
    shade = [[0, *xy(H_U, HZ)], [1.3, *xy(H_U, HZ)], [1.52, *xy(mid, SZ - 40)], [1.76, *xy(H_WRONG, HZ)],
             [2.4, *xy(H_WRONG, HZ)], [2.72, *xy(H_RIGHT, HZ)], [5, *xy(H_RIGHT, HZ)]]
    ux, uy = P(*SHEET_U, SZ)
    vx, vy = P(*SHEET_V, SZ)
    tracks = [
        {"s": "#cam", "k": "cam", "f": [[0, 300, 82, 1200, 700], [1, ux + 20, uy + 10, 640, 560], [1.5, 255, 50, 900, 600],
                                        [2, vx + 20, vy - 30, 660, 600], [3, vx + 20, vy, 590, 520],
                                        [4, vx + 96, vy - 60, 820, 690], [5, vx - 150, vy + 150, 860, 680]]},
        {"s": "#hunk", "k": "tr", "f": hunk},
        {"s": "#hshade", "k": "tr", "f": shade},
        {"s": "#hshade", "k": "op", "f": [[1.05, 0], [1.3, .5], [1.76, .5], [1.95, 0], [2.15, 0], [2.4, .5], [2.72, .5], [2.94, 0]]},
        {"s": "#hunk", "k": "cls", "c": "wrong", "a": 1.93, "b": 2.3},
        {"s": "#hunk", "k": "cls", "c": "set", "a": 2.93, "b": 9},
        {"s": "#arc", "k": "op", "f": [[0, 1], [.7, 1], [1.1, 0]]},
        {"s": "#drift", "k": "op", "f": [[0, 1], [.5, 1], [.9, 0]]},
        {"s": "#call1", "k": "op", "f": [[.55, 0], [.9, 1], [1.08, 1], [1.28, 0]]},
        {"s": "#term", "k": "op", "f": [[1.8, 0], [1.97, 1], [2.25, 1], [2.42, 0]]},
        {"s": "#cross", "k": "op", "f": [[1.92, 0], [2, 1], [2.25, 1], [2.36, 0]]},
        {"s": "#marks", "k": "op", "f": [[2.2, 0], [2.45, 1], [2.85, 1], [2.97, 0]]},
        {"s": "#slot", "k": "op", "f": [[2.42, 0], [2.6, 1], [2.9, 1], [2.96, 0]]},
        {"s": "#stamp", "k": "op", "f": [[3.9, 0], [3.98, 1]]},
        {"s": "#stamp > g", "k": "sc", "f": [[3.9, 1.7], [4, 1]]},
    ]
    for i, (pid, _, rest) in enumerate(PLATES):
        a = 3.08 + i * .22
        tracks += [
            {"s": f"#{pid}", "k": "op", "f": [[a, 0], [a + .14, 1], [4.14, 1], [4.38, 0]]},
            {"s": f"#{pid}", "k": "tr", "f": [[a, 0, -(300 + i * 30)], [a + .26, 0, -rest], [4.14, 0, -rest], [4.38, 0, -(rest + 70)]]},
            {"s": f"#{pid} .sweep", "k": "tr", "f": [[a + .26, 0, 0], [a + .42, 0, SHH]]},
            {"s": f"#{pid} .sweep", "k": "op", "f": [[a + .24, 0], [a + .27, 1], [a + .41, 1], [a + .44, 0]]},
            {"s": f"#{pid} .tick", "k": "op", "f": [[a + .4, 0], [a + .46, 1]]},
        ]
    tracks += [
        {"s": "#g4", "k": "op", "f": [[3.7, 0], [3.92, .6], [4.14, .6], [4.38, 0]]},
        {"s": "#g4", "k": "tr", "f": [[3.7, 0, -430], [3.95, 0, -222], [4.14, 0, -222], [4.38, 0, -292]]},
        {"s": "#g4 .sweep", "k": "op", "f": [[0, 0]]},
        {"s": "#g4 .tick", "k": "op", "f": [[0, 0]]},
    ]
    start = P(SHEET_V[0] - DOC_W / 2, SHEET_V[1] - DOC_H / 2, 40)
    for i, (x, y, _) in enumerate(DOCS):
        a = 4.3 + i * .1
        tracks += [
            {"s": f"#d{i + 1}", "k": "tr", "f": [[a, *start], [a + .42, *P(x, y, 0)]]},
            {"s": f"#d{i + 1}", "k": "op", "f": [[a, 0], [a + .16, 1]]},
        ]
    return {"scenes": 5, "tracks": tracks}


LABEL = {
    "en": "Drawing: a security fix is lifted from Linux stable, lands in the wrong function of a vendor kernel, is moved "
          "to the right one, passes three checks and comes out as a patch, a report and a VEX file.",
    "ko": "그림: 보안 수정이 Linux stable에서 떠올라 벤더 커널의 엉뚱한 함수에 붙었다가 제자리로 옮겨지고, 검사 세 가지를 통과해 "
          "패치·보고서·VEX 파일로 나옵니다.",
}


def svg(lang: str) -> str:
    """The drawing as it stands before any script runs (the opening view), then the timeline as JSON."""
    return (f'<svg id="scene" class="scene" viewBox="-300 -268 1200 700" preserveAspectRatio="xMidYMid meet" role="img" '
            f'aria-label="{LABEL[lang]}"><defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" '
            f'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="#C9D7F4" stroke-opacity=".7" stroke-width="1.5"/>'
            f'</pattern></defs><g id="cam">{drawing()}</g></svg>\n'
            f'<script type="application/json" id="scene-data">{json.dumps(timeline(), separators=(",", ":"))}</script>')
