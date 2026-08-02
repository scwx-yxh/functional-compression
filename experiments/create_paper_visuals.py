"""Generate academic-style paper figures without external plotting dependencies."""

from __future__ import annotations

import json
import math
from pathlib import Path
from textwrap import wrap
from typing import Sequence

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / "figures"
RESULTS_PATH = ROOT / "experiments" / "comprehensive_experiment_results.json"

INK = "#202631"
MUTED = "#5E6878"
GRID = "#D8DEE8"
AXIS = "#242A33"
WHITE = "#FFFFFF"
LIGHT = "#F7F9FC"
PANEL = "#FBFCFE"

BLUE = "#2F5597"
TEAL = "#007C89"
ORANGE = "#C55A11"
GREEN = "#38761D"
PURPLE = "#674EA7"
RED = "#A61C3C"
GRAY = "#6B7280"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Prefer a serif face so the bitmap figures harmonize with LaTeX text."""
    candidates = [
        "C:/Windows/Fonts/timesbd.ttf" if bold else "C:/Windows/Fonts/times.ttf",
        "C:/Windows/Fonts/georgiab.ttf" if bold else "C:/Windows/Fonts/georgia.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
    ]
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


# Times lacks several math glyphs (membership, blackboard bold, big operators);
# fall back to Cambria, a serif face that ships with Windows and harmonizes well.
_TIMES_CHARS: set[int] | None = None


def _times_chars() -> set[int]:
    global _TIMES_CHARS
    if _TIMES_CHARS is None:
        try:
            from fontTools.ttLib import TTFont as _TTFont

            _TIMES_CHARS = set(_TTFont("C:/Windows/Fonts/times.ttf").getBestCmap())
        except Exception:
            _TIMES_CHARS = set()
    return _TIMES_CHARS


def glyph_font(text: str, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Return a serif font that can actually render every glyph in ``text``."""
    chars = _times_chars()
    if chars and all(ord(ch) in chars for ch in text):
        return font(size, bold)
    fallback = "C:/Windows/Fonts/cambriab.ttf" if bold else "C:/Windows/Fonts/cambria.ttc"
    path = Path(fallback)
    if path.exists():
        return ImageFont.truetype(str(path), size=size)
    return font(size, bold)


def text_size(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.ImageFont) -> tuple[int, int]:
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def draw_centered(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    fnt: ImageFont.ImageFont,
    fill: str = INK,
) -> None:
    w, h = text_size(draw, text, fnt)
    draw.text((xy[0] - w / 2, xy[1] - h / 2), text, font=fnt, fill=fill)


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    fnt: ImageFont.ImageFont,
    fill: str,
    width_chars: int,
    line_spacing: int = 5,
) -> int:
    y = xy[1]
    for line in wrap(text, width=width_chars):
        draw.text((xy[0], y), line, font=fnt, fill=fill)
        _, h = text_size(draw, line, fnt)
        y += h + line_spacing
    return y


def draw_math(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    tokens: Sequence[tuple],
    base_size: int,
    color: str = INK,
    bold: bool = False,
) -> float:
    """Render a left-aligned math expression from simple tokens.

    Tokens are either ``("t", text, kind)`` with ``kind`` in
    ``{"n", "sub", "sup"}`` for normal/subscript/superscript runs, or
    ``("op", symbol, upper, lower)`` for a large operator with stacked limits.
    Returns the x coordinate just past the rendered expression.
    """
    small_size = max(11, int(base_size * 0.6))
    big_size = int(base_size * 1.55)
    cx = x
    for token in tokens:
        if token[0] == "t":
            _, text, kind = token
            if kind == "sub":
                fnt, dy = glyph_font(text, small_size, bold), int(base_size * 0.45)
            elif kind == "sup":
                fnt, dy = glyph_font(text, small_size, bold), -int(base_size * 0.10)
            else:
                fnt, dy = glyph_font(text, base_size, bold), 0
            draw.text((cx, y + dy), text, font=fnt, fill=color)
            cx += draw.textlength(text, font=fnt)
        else:
            _, symbol, upper, lower = token
            big = glyph_font(symbol, big_size, True)
            small = glyph_font((upper or "") + (lower or ""), small_size, bold)
            draw.text((cx, y - int(base_size * 0.32)), symbol, font=big, fill=color)
            w = draw.textlength(symbol, font=big)
            lim_x = cx + 3
            if upper:
                draw.text((lim_x, y - int(base_size * 0.42)), upper, font=small, fill=color)
            if lower:
                draw.text((lim_x, y + int(base_size * 0.92)), lower, font=small, fill=color)
            lim_w = max(
                draw.textlength(upper or "", font=small),
                draw.textlength(lower or "", font=small),
            )
            cx += max(w, lim_x - cx + lim_w) + 8
    return cx


def new_canvas(width: int, height: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (width, height), WHITE)
    return img, ImageDraw.Draw(img)


def save(img: Image.Image, name: str) -> None:
    FIG_DIR.mkdir(exist_ok=True)
    img.save(FIG_DIR / name, quality=96, dpi=(300, 300))


def arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], color: str = AXIS) -> None:
    draw.line([start, end], fill=color, width=3)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    size = 13
    left = (
        end[0] - size * math.cos(angle - math.pi / 7),
        end[1] - size * math.sin(angle - math.pi / 7),
    )
    right = (
        end[0] - size * math.cos(angle + math.pi / 7),
        end[1] - size * math.sin(angle + math.pi / 7),
    )
    draw.polygon([end, left, right], fill=color)


def draw_section_title(draw: ImageDraw.ImageDraw, title: str, subtitle: str | None = None) -> None:
    draw.text((80, 54), title, font=font(38, True), fill=INK)
    if subtitle:
        draw.text((82, 108), subtitle, font=font(24), fill=MUTED)


def make_target_model() -> None:
    """Clean schematic of the whiteboard target model (replaces the photo)."""
    img, draw = new_canvas(2200, 1340)
    draw_section_title(
        draw,
        "Finite-field functional compression model",
        "Distributed sources, per-source graph coloring, and receiver-side inference of f",
    )

    # --- Sources panel -----------------------------------------------------
    src = (80, 200, 880, 560)
    draw.rectangle(src, fill=PANEL, outline="#B9C2D0", width=2)
    draw.rectangle((src[0], src[1], src[2], src[1] + 46), fill=LIGHT, outline="#B9C2D0", width=0)
    draw.text((src[0] + 24, src[1] + 10), "Distributed sources", font=font(27, True), fill=INK)

    node_y = src[1] + 150
    node_r = 42
    labels = [("X", "1"), ("X", "2"), None, ("X", "M")]
    spacing = (src[2] - src[0] - 120) / (len(labels) - 1)
    for k, lab in enumerate(labels):
        nx = src[0] + 60 + k * spacing
        if lab is None:
            for dx in (-26, 0, 26):
                draw.ellipse((nx + dx - 5, node_y - 5, nx + dx + 5, node_y + 5), fill=MUTED)
            continue
        draw.ellipse((nx - node_r, node_y - node_r, nx + node_r, node_y + node_r), fill=WHITE, outline=BLUE, width=5)
        draw_math(draw, nx - 20, node_y - 18, [("t", lab[0], "n"), ("t", lab[1], "sub")], 30, INK, True)

    draw_math(
        draw, src[0] + 40, node_y + 88,
        [("t", "each ", "n"), ("t", "X", "n"), ("t", "i", "sub"), ("t", " ∈ \U0001D53D", "n"), ("t", "q", "sub")],
        26, INK,
    )
    draw.text((src[0] + 40, node_y + 138), "— i.i.d. uniform", font=font(24), fill=MUTED)
    draw.text((src[0] + 40, node_y + 178), "— mutually independent", font=font(24), fill=MUTED)

    # --- Receiver panel ----------------------------------------------------
    rcv = (1320, 200, 2120, 560)
    draw.rectangle(rcv, fill=PANEL, outline="#B9C2D0", width=2)
    draw.rectangle((rcv[0], rcv[1], rcv[2], rcv[1] + 46), fill=LIGHT, outline="#B9C2D0", width=0)
    draw.text((rcv[0] + 24, rcv[1] + 10), "Receiver", font=font(27, True), fill=INK)
    draw.text((rcv[0] + 40, rcv[1] + 110), "computes the desired function", font=font(24), fill=MUTED)
    draw_math(
        draw, rcv[0] + 40, rcv[1] + 165,
        [
            ("t", "f(", "n"), ("t", "X", "n"), ("t", "1", "sub"), ("t", ", ", "n"),
            ("t", "X", "n"), ("t", "2", "sub"), ("t", ", …, ", "n"),
            ("t", "X", "n"), ("t", "M", "sub"), ("t", ")", "n"),
        ],
        32, GREEN, True,
    )
    draw.text((rcv[0] + 40, rcv[1] + 235), "without reconstructing the", font=font(24), fill=MUTED)
    draw.text((rcv[0] + 40, rcv[1] + 270), "individual sources", font=font(24), fill=MUTED)

    # --- Channel arrow -----------------------------------------------------
    arrow(draw, (src[2] + 20, 380), (rcv[0] - 20, 380), GRAY)
    draw_centered(draw, ((src[2] + rcv[0]) / 2, 345), "transmit colors", font(23, True), BLUE)
    draw_centered(draw, ((src[2] + rcv[0]) / 2, 418), "over the network", font(21), MUTED)

    # --- Function families panel ------------------------------------------
    fam = (80, 610, 2120, 880)
    draw.rectangle(fam, fill=WHITE, outline="#AEB9C8", width=2)
    draw.text((fam[0] + 24, fam[1] + 14), "Target function families", font=font(27, True), fill=INK)
    draw_math(
        draw, fam[0] + 430, fam[1] + 20,
        [("t", "α", "n"), ("t", "j", "sub"), ("t", ", β", "n"), ("t", "i", "sub"),
         ("t", " ∈ \U0001D53D", "n"), ("t", "q", "sub"), ("t", ",   arithmetic mod q", "n")],
        24, MUTED,
    )
    lx, ly = fam[0] + 40, fam[1] + 88
    draw.text((lx, ly), "Linear", font=font(24, True), fill=BLUE)
    draw_math(
        draw, lx + 230, ly,
        [("t", "f(x) = ", "n"), ("op", "Σ", "M", "i=1"), ("t", "α", "n"), ("t", "i", "sub"),
         ("t", " x", "n"), ("t", "i", "sub")],
        25,
    )
    ly += 62
    draw.text((lx, ly), "Product", font=font(24, True), fill=TEAL)
    draw_math(
        draw, lx + 230, ly,
        [("t", "f(x) = ", "n"), ("op", "Π", "M", "i=1"), ("t", "β", "n"), ("t", "i", "sub"),
         ("t", " x", "n"), ("t", "i", "sub")],
        25,
    )
    ly += 62
    draw.text((lx, ly), "Polynomial", font=font(24, True), fill=ORANGE)
    draw_math(
        draw, lx + 230, ly,
        [
            ("t", "f(x) = ", "n"), ("op", "Σ", "Jmax", "j=1"), ("t", "α", "n"), ("t", "j", "sub"),
            ("op", "Π", "", "i∈Sj"), ("t", "β", "n"), ("t", "j,i", "sub"),
            ("t", " x", "n"), ("t", "i", "sub"), ("t", "pj,i", "sup"),
        ],
        25,
    )

    # --- Pipeline / goal list ---------------------------------------------
    goal = (80, 920, 2120, 1270)
    draw.rectangle(goal, fill=PANEL, outline="#B9C2D0", width=2)
    draw.rectangle((goal[0], goal[1], goal[2], goal[1] + 46), fill=LIGHT, outline="#B9C2D0", width=0)
    draw.text((goal[0] + 24, goal[1] + 10), "Goal: coloring pipeline", font=font(27, True), fill=INK)

    steps = [
        [("t", "Build a characteristic graph ", "n"), ("t", "G", "n"), ("t", "(", "n"),
         ("t", "X", "n"), ("t", "i", "sub"), ("t", ") for each source i = 1, …, M", "n")],
        [("t", "Color each graph, producing color variables ", "n"),
         ("t", "C", "n"), ("t", "(", "n"), ("t", "G", "n"), ("t", "(", "n"),
         ("t", "X", "n"), ("t", "i", "sub"), ("t", "))", "n")],
        [("t", "Send the colors over the network", "n")],
        [("t", "Receiver collects the colors from all sources", "n")],
        [("t", "Infer the function value f from the decoded colors", "n")],
    ]
    sy = goal[1] + 78
    num_font = font(24, True)
    for i, step in enumerate(steps):
        cy = sy + i * 52
        draw.ellipse((goal[0] + 40, cy - 4, goal[0] + 78, cy + 34), fill=WHITE, outline=BLUE, width=4)
        draw_centered(draw, (goal[0] + 59, cy + 15), str(i + 1), num_font, BLUE)
        draw_math(draw, goal[0] + 110, cy, step, 25, INK)

    save(img, "target_model.png")


def make_pipeline() -> None:
    img, draw = new_canvas(2400, 1050)
    draw_section_title(
        draw,
        "Functional compression architecture",
        "Finite-field sources, characteristic graph colorings, and distributed binning",
    )

    boxes = [
        ("Source model", "Joint distribution P(X) and target function f"),
        ("Characteristic graphs", "Edges indicate symbols that must remain distinguishable"),
        ("Entropy coloring", "Non-confusable symbols are assigned common colors"),
        ("Color consistency", "Every supported joint color class must determine f"),
        ("Slepian-Wolf binning", "Block colors are mapped to distributed bin indices"),
        ("Function decoder", "The receiver reconstructs f from decoded color blocks"),
    ]

    left, top = 90, 290
    box_w, box_h, gap = 330, 175, 52
    stage_font = font(25, True)
    body_font = font(21)
    num_font = font(22, True)

    for i, (heading, body) in enumerate(boxes):
        x = left + i * (box_w + gap)
        y = top
        draw.rectangle((x, y, x + box_w, y + box_h), fill=PANEL, outline="#B9C2D0", width=2)
        draw.rectangle((x, y, x + box_w, y + 40), fill=LIGHT, outline="#B9C2D0", width=0)
        draw.text((x + 18, y + 8), f"({i + 1})", font=num_font, fill=BLUE)
        draw.text((x + 70, y + 8), heading, font=stage_font, fill=INK)
        draw_wrapped(draw, (x + 18, y + 65), body, body_font, MUTED, 30)
        if i < len(boxes) - 1:
            arrow(draw, (x + box_w + 12, y + box_h // 2), (x + box_w + gap - 14, y + box_h // 2), GRAY)

    condition = (
        "Decodability condition: if two supported source tuples have the same color tuple, "
        "then they must have the same function value."
    )
    formula = "c(x) = c(x')  =>  f(x) = f(x')"
    panel = (260, 670, 2140, 845)
    draw.rectangle(panel, fill=WHITE, outline="#AEB9C8", width=2)
    draw.text((300, 700), "Color-consistency criterion", font=font(29, True), fill=INK)
    draw.text((300, 750), condition, font=font(23), fill=MUTED)
    draw_centered(draw, ((panel[0] + panel[2]) / 2, 815), formula, font(30, True), BLUE)

    save(img, "pipeline_workflow.png")


def make_characteristic_graph() -> None:
    img, draw = new_canvas(1600, 1080)
    draw_section_title(
        draw,
        "Characteristic graph and color classes",
        "Example: square-residue function over GF(5)",
    )

    cx, cy, radius = 560, 520, 285
    values = [0, 1, 2, 3, 4]
    positions: dict[int, tuple[float, float]] = {}
    for k, value in enumerate(values):
        angle = -math.pi / 2 + 2 * math.pi * k / len(values)
        positions[value] = (cx + radius * math.cos(angle), cy + radius * math.sin(angle))

    classes = {
        0: ("{0}", BLUE),
        1: ("{1,4}", TEAL),
        4: ("{1,4}", TEAL),
        2: ("{2,3}", ORANGE),
        3: ("{2,3}", ORANGE),
    }

    for i, a in enumerate(values):
        for b in values[i + 1 :]:
            if (a * a) % 5 != (b * b) % 5:
                draw.line([positions[a], positions[b]], fill="#BFC8D6", width=4)

    for value in values:
        x, y = positions[value]
        _, color = classes[value]
        draw.ellipse((x - 50, y - 50, x + 50, y + 50), fill=WHITE, outline=color, width=6)
        draw_centered(draw, (x, y), str(value), font(34, True), INK)

    legend_box = (1035, 300, 1480, 730)
    draw.rectangle(legend_box, fill=WHITE, outline="#AEB9C8", width=2)
    draw.text((1075, 335), "Minimum coloring", font=font(31, True), fill=INK)
    legend = [("{0}", BLUE, "residue 0"), ("{1,4}", TEAL, "residue 1"), ("{2,3}", ORANGE, "residue 4")]
    y = 420
    for cls, color, desc in legend:
        draw.rectangle((1080, y, 1128, y + 34), fill=WHITE, outline=color, width=5)
        draw.text((1160, y - 2), cls, font=font(26, True), fill=INK)
        draw.text((1160, y + 32), desc, font=font(20), fill=MUTED)
        y += 105

    draw.text(
        (140, 910),
        "Edges connect symbols that can produce different function values under a common context.",
        font=font(24),
        fill=MUTED,
    )
    draw.text(
        (140, 952),
        "Symbols within the same independent set may therefore be represented by one color.",
        font=font(24),
        fill=MUTED,
    )
    save(img, "characteristic_graph_square.png")


def make_compression_plot(functional: Sequence[dict]) -> None:
    rows = [row for row in functional if row["status"] == "valid"]
    families = {
        "dense": BLUE,
        "sparse": GREEN,
        "symmetry": TEAL,
        "nonuniform": PURPLE,
        "polynomial": ORANGE,
    }

    width, height = 2100, 1350
    img, draw = new_canvas(width, height)
    draw_section_title(draw, "Compression ratio across function classes", "Ratio H(C) / H(X); smaller values indicate greater functional savings")

    left, right = 585, 1920
    top, bar_h, gap = 210, 44, 43
    axis_y = top + len(rows) * (bar_h + gap) + 25
    baseline = "#EDF1F7"

    draw.line((left, top - 28, left, axis_y), fill=AXIS, width=3)
    draw.line((left, axis_y, right, axis_y), fill=AXIS, width=3)
    for tick in [0, 0.25, 0.5, 0.75, 1.0]:
        x = left + int((right - left) * tick)
        draw.line((x, top - 28, x, axis_y), fill=GRID, width=1)
        draw_centered(draw, (x, axis_y + 34), f"{tick:.2f}", font(19), MUTED)

    for i, row in enumerate(rows):
        y = top + i * (bar_h + gap)
        draw.text((82, y + 4), row["name"], font=font(23), fill=INK)
        draw.rectangle((left, y, right, y + bar_h), fill=baseline, outline=baseline)
        x1 = left + int((right - left) * row["ratio"])
        color = families.get(row["family"], GRAY)
        draw.rectangle((left, y, x1, y + bar_h), fill=color, outline=color)
        label = f"{row['ratio']:.3f}"
        tx = min(x1 + 16, right - 85)
        draw.text((tx, y + 6), label, font=font(22, True), fill=INK)

    draw_centered(draw, ((left + right) / 2, axis_y + 74), "compression ratio", font(23), MUTED)

    legend_y = height - 95
    legend_x = 80
    for idx, (family, color) in enumerate(families.items()):
        x = legend_x + idx * 315
        draw.rectangle((x, legend_y, x + 40, legend_y + 22), fill=color, outline=color)
        draw.text((x + 56, legend_y - 5), family, font=font(21), fill=INK)

    save(img, "compression_ratio_sweep.png")


def plot_axes(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    x_label: str,
    y_label: str,
    x_ticks: Sequence[float],
    y_ticks: Sequence[float],
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
) -> None:
    x0, y0, x1, y1 = box
    draw.line((x0, y1, x1, y1), fill=AXIS, width=3)
    draw.line((x0, y0, x0, y1), fill=AXIS, width=3)
    for tick in x_ticks:
        x = x0 + int((tick - x_min) / (x_max - x_min) * (x1 - x0))
        draw.line((x, y0, x, y1 + 7), fill=GRID, width=1)
        draw_centered(draw, (x, y1 + 32), f"{tick:g}", font(18), MUTED)
    for tick in y_ticks:
        y = y1 - int((tick - y_min) / (y_max - y_min) * (y1 - y0))
        draw.line((x0 - 8, y, x1, y), fill=GRID, width=1)
        draw.text((x0 - 70, y - 11), f"{tick:g}", font=font(18), fill=MUTED)
    draw_centered(draw, ((x0 + x1) / 2, y1 + 72), x_label, font(23), MUTED)
    draw.text((x0 - 90, y0 - 48), y_label, font=font(22), fill=MUTED)


def make_graph_power_plot(graph_rows: Sequence[dict]) -> None:
    img, draw = new_canvas(1800, 1080)
    draw_section_title(
        draw,
        "Growth of explicit graph powers",
        "The number of vertices and edges grows exponentially with blocklength n",
    )

    box = (185, 245, 1615, 835)
    plot_axes(draw, box, "blocklength n", "log10(count)", [1, 2, 3], [0, 1, 2, 3, 4], 1, 3, 0, 4)
    x0, y0, x1, y1 = box

    def x_pos(n: int) -> int:
        return x0 + int((n - 1) / 2 * (x1 - x0))

    def y_pos(value: int) -> int:
        return y1 - int(math.log10(value) / 4 * (y1 - y0))

    series = [
        ("parity vertices", "parity classes over four symbols", "vertices", BLUE),
        ("parity edges", "parity classes over four symbols", "edges", TEAL),
        ("square vertices", "square residues over five symbols", "vertices", ORANGE),
        ("square edges", "square residues over five symbols", "edges", PURPLE),
    ]

    for label, case, key, color in series:
        pts = [(x_pos(r["n"]), y_pos(r[key])) for r in graph_rows if r["case"] == case]
        draw.line(pts, fill=color, width=4)
        for px, py in pts:
            draw.ellipse((px - 8, py - 8, px + 8, py + 8), fill=WHITE, outline=color, width=4)

    legend_x, legend_y = 220, 930
    for idx, (label, _, _, color) in enumerate(series):
        x = legend_x + (idx % 2) * 620
        y = legend_y + (idx // 2) * 48
        draw.line((x, y + 11, x + 70, y + 11), fill=color, width=4)
        draw.ellipse((x + 31, y + 3, x + 47, y + 19), fill=WHITE, outline=color, width=3)
        draw.text((x + 92, y - 2), label, font=font(22), fill=INK)

    save(img, "graph_power_growth.png")


def make_slepian_wolf_plot(sw_rows: Sequence[dict]) -> None:
    img, draw = new_canvas(1800, 1080)
    draw_section_title(
        draw,
        "Finite-block Slepian-Wolf binning",
        "Exact maximum-likelihood decoding error for correlated binary sources, n = 4",
    )

    box = (210, 240, 1580, 835)
    x_min, x_max = 0.9, 2.05
    y_min, y_max = 0.0, 0.85
    plot_axes(
        draw,
        box,
        "sum rate R1 + R2",
        "error probability",
        [1.0, 1.25, 1.5, 1.75, 2.0],
        [0, 0.2, 0.4, 0.6, 0.8],
        x_min,
        x_max,
        y_min,
        y_max,
    )
    x0, y0, x1, y1 = box

    def xy(row: dict) -> tuple[int, int]:
        x = x0 + int((row["sum_rate"] - x_min) / (x_max - x_min) * (x1 - x0))
        y = y1 - int((row["error_rate"] - y_min) / (y_max - y_min) * (y1 - y0))
        return x, y

    asym = [r for r in sw_rows if r["bin_counts"].endswith("/16")]
    sym = [r for r in sw_rows if r["r1"] == r["r2"]]
    for rows, color in [(asym, TEAL), (sym, ORANGE)]:
        pts = [xy(r) for r in rows]
        draw.line(pts, fill=color, width=4)

    for row in sw_rows:
        px, py = xy(row)
        color = ORANGE if row["r1"] == row["r2"] else TEAL
        draw.ellipse((px - 9, py - 9, px + 9, py + 9), fill=WHITE, outline=color, width=4)
        draw.text((px + 14, py - 27), row["bin_counts"], font=font(17), fill=INK)

    h = sw_rows[0]["joint_entropy"]
    hx = x0 + int((h - x_min) / (x_max - x_min) * (x1 - x0))
    draw.line((hx, y0, hx, y1), fill=RED, width=3)
    draw.text((hx + 14, y0 + 16), "H(X1, X2)", font=font(21, True), fill=RED)

    legend_x, legend_y = 1035, 935
    legend = [("asymmetric bin allocation", TEAL), ("symmetric bin allocation", ORANGE)]
    for i, (label, color) in enumerate(legend):
        y = legend_y + i * 48
        draw.line((legend_x, y + 11, legend_x + 80, y + 11), fill=color, width=4)
        draw.ellipse((legend_x + 34, y + 3, legend_x + 50, y + 19), fill=WHITE, outline=color, width=3)
        draw.text((legend_x + 100, y - 3), label, font=font(22), fill=INK)

    save(img, "slepian_wolf_error.png")


def main() -> None:
    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    make_target_model()
    make_pipeline()
    make_characteristic_graph()
    make_compression_plot(results["functional"])
    make_graph_power_plot(results["graph_power"])
    make_slepian_wolf_plot(results["slepian_wolf"])
    print(f"Wrote figures to {FIG_DIR}")


if __name__ == "__main__":
    main()
