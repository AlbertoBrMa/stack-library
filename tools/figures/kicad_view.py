"""Vista de una placa de KiCad para las figuras, leída del `.kicad_pcb` versionado.

No usa KiCad: lee el fichero con `kicad.sexpr` y dibuja el contorno, las zonas rellenas, las
pistas, las vías, los pads con sus taladros y la serigrafía, con los colores de la página (el cobre
de la cara superior en amarillo, el de la inferior en azul claro). No dibuja los arcos de las
pistas, los pads de forma libre (`custom`, se dibujan como su rectángulo) ni el texto girado (la
serigrafía sale siempre horizontal, para que se lea).

    def draw() -> str:
        return kicad_view.board_figure(DISEÑO / "led-demo.kicad_pcb")
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from kicad import sexpr

from figures.style import BG, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG
from figures.svg import Canvas, Point, TextStyle, num, points_attr

COPPER = {"F.Cu": YEL, "B.Cu": BLUE_BG}
SILK = ("F.SilkS",)
EDGE = "Edge.Cuts"
DRAWINGS = ("fp_line", "fp_rect", "fp_circle", "fp_arc", "fp_poly")
BOARD_DRAWINGS = ("gr_line", "gr_rect", "gr_circle", "gr_arc", "gr_poly")
FULL_TURN = 2 * math.pi


@dataclass(frozen=True)
class View:
    """Qué se dibuja: capas de cobre de abajo arriba, escala (px por mm) y margen (px)."""

    layers: tuple[str, ...] = ("B.Cu", "F.Cu")
    colors: dict[str, str] = field(default_factory=lambda: dict(COPPER))
    silk: bool = True
    scale: float = 12.0
    margin: float = 12.0


@dataclass(frozen=True)
class Frame:
    """Paso de milímetros de la placa a píxeles de la figura."""

    left: float
    top: float
    scale: float
    margin: float

    def p(self, x: float, y: float) -> Point:
        return (self.margin + (x - self.left) * self.scale,
                self.margin + (y - self.top) * self.scale)

    def d(self, length: float) -> float:
        return length * self.scale


@dataclass(frozen=True)
class Placement:
    """Posición y giro de una huella: lleva un punto de la huella a la placa."""

    x: float = 0.0
    y: float = 0.0
    angle: float = 0.0

    def apply(self, px: float, py: float) -> Point:
        a = math.radians(self.angle)
        return (self.x + px * math.cos(a) + py * math.sin(a),
                self.y - px * math.sin(a) + py * math.cos(a))


def load(path: Path) -> list[sexpr.Node]:
    return sexpr.parse(path.read_text(encoding="utf-8"))


def xy(node: Sequence[sexpr.Node] | None) -> Point:
    values = sexpr.floats(list(node)) if node is not None else []
    return (values[0], values[1]) if len(values) >= 2 else (0.0, 0.0)  # noqa: PLR2004


def on_layer(node: sexpr.Node, layers: Sequence[str]) -> bool:
    found = sexpr.first(node, "layer") or sexpr.first(node, "layers")
    names = [sexpr.unq(n) for n in (found or [])[1:] if isinstance(n, str)]
    return any(n in layers or (n.startswith("*.") and any(lay.endswith(n[1:]) for lay in layers))
               for n in names)


def outline_box(board: list[sexpr.Node]) -> tuple[float, float, float, float]:
    """Rectángulo (x0, y0, x1, y1) que ocupa el contorno de la placa, en mm."""
    pts = [xy(found) for kind in BOARD_DRAWINGS
           for item in sexpr.children(board, kind) if on_layer(item, (EDGE,))
           for key in ("start", "end", "mid") if (found := sexpr.first(item, key)) is not None]
    if not pts:
        msg = "la placa no tiene contorno (Edge.Cuts)"
        raise ValueError(msg)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def arc_path(f: Frame, start: Point, mid: Point, end: Point) -> str:
    (ax, ay), (bx, by), (cx, cy) = start, mid, end
    det = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(det) < 1e-12:  # noqa: PLR2004 - tres puntos en línea: un segmento
        return f"M {points_attr([f.p(*start)])} L {points_attr([f.p(*end)])}"
    sq = [ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy]
    ux = (sq[0] * (by - cy) + sq[1] * (cy - ay) + sq[2] * (ay - by)) / det
    uy = (sq[0] * (cx - bx) + sq[1] * (ax - cx) + sq[2] * (bx - ax)) / det
    radius = math.hypot(ax - ux, ay - uy)
    sweep = 1 if (bx - ax) * (cy - by) - (by - ay) * (cx - bx) > 0 else 0
    span = (math.atan2(cy - uy, cx - ux) - math.atan2(ay - uy, ax - ux)) % FULL_TURN
    large = int((span if sweep else FULL_TURN - span) > math.pi)
    r = num(f.d(radius))
    return (f"M {points_attr([f.p(*start)])} A {r} {r} 0 {large} {sweep} "
            f"{points_attr([f.p(*end)])}")


def drawing(c: Canvas, f: Frame, item: list[sexpr.Node], at: Placement, color: str) -> None:
    """Una línea, rectángulo, círculo, arco o polígono de serigrafía o del contorno."""
    kind = (sexpr.head(item) or "")[3:]
    width = THIN
    start = at.apply(*xy(sexpr.first(item, "start") or sexpr.first(item, "center")))
    end = at.apply(*xy(sexpr.first(item, "end")))
    if kind == "line":
        c.line([f.p(*start), f.p(*end)], color=color, width=width)
    elif kind == "rect":
        corners = [start, (end[0], start[1]), end, (start[0], end[1]), start]
        c.line([f.p(*q) for q in corners], color=color, width=width)
    elif kind == "circle":
        c.parts.append(f'<circle cx="{num(f.p(*start)[0])}" cy="{num(f.p(*start)[1])}" '
                       f'r="{num(f.d(math.dist(start, end)))}" fill="none" stroke="{color}" '
                       f'stroke-width="{num(width)}"/>')
    elif kind == "arc":
        mid = at.apply(*xy(sexpr.first(item, "mid")))
        c.path(arc_path(f, start, mid, end), stroke=color, width=width)
    elif kind == "poly":
        pts = [f.p(*at.apply(*xy(p))) for p in sexpr.walk(sexpr.first(item, "pts") or [], "xy")]
        c.line([*pts, pts[0]], color=color, width=width)


def pad(c: Canvas, f: Frame, item: list[sexpr.Node], at: Placement, color: str) -> None:
    x, y, angle = sexpr.at_of(item)
    cx, cy = f.p(*at.apply(x, y))
    w, h = (f.d(v) for v in xy(sexpr.first(item, "size")))
    shape = sexpr.atom(item, 3) if len(item) > 3 else "rect"  # noqa: PLR2004
    ratio = float(sexpr.value(item, "roundrect_rratio") or 0)
    radius = {"circle": w / 2, "oval": min(w, h) / 2, "roundrect": min(w, h) * ratio}
    c.parts.append(
        f'<rect x="{num(cx - w / 2)}" y="{num(cy - h / 2)}" width="{num(w)}" height="{num(h)}"'
        f' rx="{num(radius.get(shape, 0))}" fill="{color}"'
        f' transform="rotate({num(-angle)} {num(cx)} {num(cy)})"/>'
    )


def holes(c: Canvas, f: Frame, board: list[sexpr.Node]) -> None:
    for fp in sexpr.children(board, "footprint"):
        at = Placement(*sexpr.at_of(fp))
        for item in sexpr.children(fp, "pad"):
            drill = sexpr.first(item, "drill")
            if drill is None:
                continue
            # `(drill 0.8)` es redondo; `(drill oval 0.6 1.7)`, un taladro alargado (ranura).
            size = sexpr.floats([d for d in drill if d != "oval"])
            if not size:
                continue
            x, y, angle = sexpr.at_of(item)
            cx, cy = f.p(*at.apply(x, y))
            w, h = f.d(size[0]), f.d(size[-1])
            c.parts.append(
                f'<rect x="{num(cx - w / 2)}" y="{num(cy - h / 2)}" width="{num(w)}"'
                f' height="{num(h)}" rx="{num(min(w, h) / 2)}" fill="{BG}"'
                f' transform="rotate({num(-angle)} {num(cx)} {num(cy)})"/>'
            )
    for via in sexpr.children(board, "via"):
        c.circle(*f.p(*xy(sexpr.first(via, "at"))), f.d(float(sexpr.value(via, "drill") or 0)) / 2,
                 fill=BG)


def copper(c: Canvas, f: Frame, board: list[sexpr.Node], layer: str, color: str) -> None:
    for zone in sexpr.children(board, "zone"):
        for poly in sexpr.children(zone, "filled_polygon"):
            if on_layer(poly, (layer,)):
                pts = [f.p(*xy(p)) for p in sexpr.walk(sexpr.first(poly, "pts") or [], "xy")]
                c.polygon(pts, fill=color)
    for track in sexpr.children(board, "segment"):
        if on_layer(track, (layer,)):
            width = f.d(float(sexpr.value(track, "width") or 0))
            ends = [f.p(*xy(sexpr.first(track, k))) for k in ("start", "end")]
            c.line(ends, color=color, width=width)
    for via in sexpr.children(board, "via"):
        size = f.d(float(sexpr.value(via, "size") or 0))
        c.circle(*f.p(*xy(sexpr.first(via, "at"))), size / 2, fill=color)
    for fp in sexpr.children(board, "footprint"):
        at = Placement(*sexpr.at_of(fp))
        for item in sexpr.children(fp, "pad"):
            if on_layer(item, (layer,)):
                pad(c, f, item, at, color)


def silkscreen(c: Canvas, f: Frame, board: list[sexpr.Node]) -> None:
    style = TextStyle(size=SMALL_SIZE, color=MUTE)
    for fp in sexpr.children(board, "footprint"):
        at = Placement(*sexpr.at_of(fp))
        for kind in DRAWINGS:
            for item in sexpr.children(fp, kind):
                if on_layer(item, SILK):
                    drawing(c, f, item, at, MUTE)
        for prop in sexpr.children(fp, "property"):
            if on_layer(prop, SILK) and sexpr.first(prop, "hide") is None:
                c.text(*f.p(*at.apply(*sexpr.at_of(prop)[:2])), sexpr.atom(prop, 2), style)
    for text in sexpr.children(board, "gr_text"):
        if on_layer(text, SILK):
            c.text(*f.p(*sexpr.at_of(text)[:2]), sexpr.atom(text), style)


def draw(c: Canvas, board: list[sexpr.Node], f: Frame, view: View) -> None:
    """Dibuja la placa en el lienzo: cobre por capas, taladros, serigrafía y contorno."""
    for layer in view.layers:
        copper(c, f, board, layer, view.colors.get(layer, YEL_BG))
    holes(c, f, board)
    if view.silk:
        silkscreen(c, f, board)
    for kind in BOARD_DRAWINGS:
        for item in sexpr.children(board, kind):
            if on_layer(item, (EDGE,)):
                drawing(c, f, item, Placement(), INK)


def board_figure(path: Path, view: View | None = None) -> str:
    """SVG de la placa entera, del tamaño de su contorno más el margen."""
    v = view or View()
    board = load(path)
    x0, y0, x1, y1 = outline_box(board)
    f = Frame(x0, y0, v.scale, v.margin)
    c = Canvas(f.d(x1 - x0) + 2 * v.margin, f.d(y1 - y0) + 2 * v.margin)
    draw(c, board, f, v)
    return c.render()

