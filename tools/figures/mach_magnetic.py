"""Piezas de figura para la parte de magnetismo de *Máquinas eléctricas*: núcleos y el electroimán.

`UCore` describe un núcleo en U con las patas hacia abajo y una armadura (otra U o una barra I)
separada por un entrehierro; `draw_core` lo dibuja visto de frente, `coil` le pone una bobina en
una pata (en corte: las espiras salen a los dos lados de la pata), `flux_path` dibuja el camino
del flujo y `gap_mark` acota el entrehierro; `turn_lines` raya las espiras de cualquier bobina
dibujada de frente (también las de `mach_transformer` y `mach_induction`). `Electromagnet` es el
modelo del electroimán de los capítulos 3 y 5 (dos U 25/20/13 de N27 y una bobina de 1000
espiras), con y sin la corrección del flujo que se abre en el entrehierro; un test lo compara con
los números de los capítulos.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, Point, TextStyle

CORE: Tone = Tone(BLUE_BG, BLUE)
COIL: Tone = Tone(YEL_BG, YEL)
MU0 = 4e-7 * math.pi
MARK_R = 3.5          # radio de los símbolos de corriente que entra y sale del papel
CROSS_ARM = 0.7       # semibrazo de la cruz de «entra», en radios del símbolo
DOT_R = 1.2           # radio del punto de «sale»
MARK_PITCH = 3 * MARK_R   # paso mínimo entre símbolos a lo largo de la bobina
COIL_LABEL_GAP = 8.0      # px entre la bobina y su rótulo
FLUX_ARROW = (10.0, 6.0)  # px que la flecha del flujo empieza antes y acaba después del centro
GAP_TICK = 5.0        # semilongitud de las rayas de la cota del entrehierro
GAP_LEADER = 12.0     # longitud de las líneas que llevan a las rayas de la cota
GAP_OFFSET = 14.0     # px entre la pata y la cota del entrehierro
GAP_TEXT = 8.0        # px entre la cota y su texto
FORCE_WIDTH = 2.5     # grosor de la flecha de fuerza
FORCE_LABEL_GAP = 10.0

type Side = Literal["left", "right"]


@dataclass(frozen=True)
class UCore:
    """U con las patas hacia abajo: (x, y) es su esquina de arriba a la izquierda, en píxeles.

    `window` es la profundidad del hueco entre las patas; la armadura, a `gap` píxeles de las
    puntas, es otra U igual boca arriba (`"u"`), una barra del grosor del yugo (`"i"`) o nada.
    """

    x: float
    y: float
    width: float
    height: float
    leg: float
    window: float
    gap: float = 0.0
    armature: Literal["u", "i", "none"] = "u"

    @property
    def yoke(self) -> float:
        return self.height - self.window

    @property
    def tips(self) -> float:
        """Altura de las puntas de las patas de la U de arriba."""
        return self.y + self.height

    @property
    def armature_top(self) -> float:
        return self.tips + self.gap

    @property
    def bottom(self) -> float:
        extra = {"u": self.height, "i": self.yoke, "none": 0.0}[self.armature]
        return self.armature_top + extra

    def leg_x(self, side: Side) -> float:
        """Borde izquierdo de la pata pedida."""
        return self.x if side == "left" else self.x + self.width - self.leg


def _u_path(x: float, y: float, w: float, h: float, leg: float, window: float, down: bool) -> str:
    if down:   # patas hacia abajo
        pts = [(x, y), (x + w, y), (x + w, y + h), (x + w - leg, y + h),
               (x + w - leg, y + h - window), (x + leg, y + h - window), (x + leg, y + h),
               (x, y + h)]
    else:      # boca arriba
        pts = [(x, y + h), (x + w, y + h), (x + w, y), (x + w - leg, y),
               (x + w - leg, y + window), (x + leg, y + window), (x + leg, y), (x, y)]
    return "M " + " L ".join(f"{px:.2f} {py:.2f}" for px, py in pts) + " Z"


def draw_core(c: Canvas, core: UCore) -> None:
    """La U de arriba y su armadura, con el color de los núcleos."""
    c.path(_u_path(core.x, core.y, core.width, core.height, core.leg, core.window, down=True),
           fill=CORE.fill, stroke=CORE.stroke)
    if core.armature == "u":
        c.path(_u_path(core.x, core.armature_top, core.width, core.height, core.leg,
                       core.window, down=False), fill=CORE.fill, stroke=CORE.stroke)
    elif core.armature == "i":
        c.rect(core.x, core.armature_top, core.width, core.yoke, tone=CORE, radius=0)


def _current_mark(c: Canvas, x: float, y: float, into: bool) -> None:
    c.circle(x, y, MARK_R, fill=COIL.fill, stroke=INK)
    if into:   # cruz: la corriente entra en el papel
        d = MARK_R * CROSS_ARM
        c.line([(x - d, y - d), (x + d, y + d)], width=THIN)
        c.line([(x - d, y + d), (x + d, y - d)], width=THIN)
    else:      # punto: sale
        c.circle(x, y, DOT_R, fill=INK)


def coil(
    c: Canvas, core: UCore, side: Side, *, top: float, length: float, thickness: float,
    label: str = "", label_side: Side | None = None,
) -> None:
    """Bobina sobre una pata, en corte: dos bloques de espiras con la corriente entrando y saliendo.

    `top` y `length` son la posición y la longitud de la bobina a lo largo de la pata, medidas
    desde la parte de arriba de la U. La corriente entra en el papel por el lado de fuera.
    """
    x = core.leg_x(side)
    y = core.y + top
    outer = x - thickness if side == "left" else x + core.leg
    inner = x + core.leg if side == "left" else x - thickness
    for bx, into in ((outer, True), (inner, False)):
        c.rect(bx, y, thickness, length, tone=COIL, radius=2)
        rows = max(1, int(length // MARK_PITCH))
        for k in range(rows):
            _current_mark(c, bx + thickness / 2, y + (k + 0.5) * length / rows, into)
    if label:
        where = label_side or side
        gap = COIL_LABEL_GAP
        lx = x - thickness - gap if where == "left" else x + core.leg + thickness + gap
        anchor = "end" if where == "left" else "start"
        c.text(lx, y + length / 2, label, TextStyle(anchor=anchor, color=INK))


def flux_path(c: Canvas, core: UCore, *, color: str = BLUE) -> None:
    """Camino medio del flujo: por el centro de las patas, el yugo y la armadura, con flechas."""
    left = core.x + core.leg / 2
    right = core.x + core.width - core.leg / 2
    top = core.y + core.yoke / 2
    bottom = core.tips + core.gap / 2 if core.armature == "none" else core.bottom - core.yoke / 2
    c.line([(left, top), (right, top), (right, bottom), (left, bottom), (left, top)],
           color=color, dashed=True)
    mid_y = (top + bottom) / 2
    before, after = FLUX_ARROW
    c.arrow([(right, mid_y - before), (right, mid_y + after)], color=color)
    c.arrow([(left, mid_y + before), (left, mid_y - after)], color=color)


def gap_mark(c: Canvas, core: UCore, side: Side, text: str) -> None:
    """Cota del entrehierro junto a una pata, con el texto por fuera."""
    x = core.x - GAP_OFFSET if side == "left" else core.x + core.width + GAP_OFFSET
    y0, y1 = core.tips, core.armature_top
    for y in (y0, y1):
        c.line([(x - GAP_TICK, y), (x + GAP_TICK, y)], color=MUTE, width=THIN)
    c.line([(x, y0 - GAP_LEADER), (x, y0)], color=MUTE, width=THIN)
    c.line([(x, y1), (x, y1 + GAP_LEADER)], color=MUTE, width=THIN)
    anchor = "end" if side == "left" else "start"
    dx = -GAP_TEXT if side == "left" else GAP_TEXT
    c.text(x + dx, (y0 + y1) / 2, text, TextStyle(anchor=anchor, size=SMALL_SIZE, color=MUTE))


def force_arrow(c: Canvas, start: Point, end: Point, label: str) -> None:
    """Flecha de fuerza, gruesa, con el rótulo a la derecha de la punta."""
    c.arrow([start, end], color=INK, width=FORCE_WIDTH)
    c.text(end[0] + FORCE_LABEL_GAP, end[1], label, TextStyle(anchor="start", color=INK))


def turn_lines(
    c: Canvas, at: Callable[[float, float], Point], span: tuple[float, float], half_width: float,
    turns: int, color: str,
) -> None:
    """Rayas de las espiras de una bobina: divide el tramo `span` = (inicio, longitud) en `turns`
    partes iguales y traza una raya de través en cada división interior.

    `at(a_lo_largo, de_través)` pasa las coordenadas de la bobina a píxeles, así que sirve para
    una bobina vertical o para una girada en cualquier dirección.
    """
    start, length = span
    for k in range(1, turns):
        along = start + length * k / turns
        c.line([at(along, -half_width), at(along, half_width)], color=color, width=THIN)


@dataclass(frozen=True)
class Electromagnet:
    """El electroimán de los capítulos 3 y 5; las longitudes en metros.

    El hierro es una reluctancia fija 1/AL (el AL de la hoja del juego sin entrehierro); cada
    entrehierro es g/(mu0·área), con el área de la cara del polo o, con `fringing`, la cara
    agrandada g por cada lado, la corrección aproximada habitual para el flujo que se abre.
    """

    turns: int = 1000
    a: float = 8.3e-3          # ancho de la pata
    b: float = 105e-6 / 8.3e-3  # fondo efectivo: los 105 mm² de la hoja entre los 8,3 mm
    al: float = 2500e-9        # H por espira al cuadrado, juego sin entrehierro
    current: float = 0.2064    # A: 12 V sobre los 58,1 Ω de la bobina

    def gap_reluctance(self, g: float, *, fringing: bool = False) -> float:
        area = (self.a + g) * (self.b + g) if fringing else self.a * self.b
        return 2 * g / (MU0 * area)          # dos entrehierros en serie, uno por pata

    def inductance(self, g: float, *, fringing: bool = False) -> float:
        return self.turns**2 / (1 / self.al + self.gap_reluctance(g, fringing=fringing))

    def force(self, g: float, *, fringing: bool = False) -> float:
        """Fuerza de atracción en N (positiva), ½·I²·|dL/dg| con la corriente constante."""
        h = g * 1e-4
        dl = self.inductance(g + h, fringing=fringing) - self.inductance(g - h, fringing=fringing)
        return -0.5 * self.current**2 * dl / (2 * h)


__all__ = [
    "COIL", "CORE", "MU0", "Electromagnet", "Side", "UCore",
    "coil", "draw_core", "flux_path", "force_arrow", "gap_mark", "turn_lines",
]
