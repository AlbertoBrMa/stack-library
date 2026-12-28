"""Piezas de las figuras de la parte de inducción de *Máquinas eléctricas* (capítulos 11 a 16).

- `InductionMotor`: el circuito equivalente por fase de un motor de inducción (el motor de
  referencia del libro por defecto), con par, corrientes y potencias para un deslizamiento;
  `at_frequency` da el mismo motor alimentado a otra tensión y frecuencia (los accionamientos).
- `Arrow` y `vector_diagram`: diagramas de vectores espaciales y fasores con el origen en un
  punto, los ejes de las tres fases y el círculo que recorre el vector giratorio.
- `radial_coil`: una bobina con núcleo vista desde arriba, con el eje en una dirección radial.
- `slip_ticks`: marcas de un eje de velocidad en rpm con su deslizamiento debajo.
"""

import cmath
import math
from collections.abc import Sequence
from dataclasses import dataclass, replace

from figures.arrows import Anchor, Look, axis_arrow
from figures.geometry import direction, polar, rotated
from figures.mach_magnetic import turn_lines
from figures.plot_axes import Tick, decimal
from figures.style import BG, BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, Point, TextStyle

PHASE_NAMES = ("a", "b", "c")
PHASE_STEP = 120.0     # grados entre los ejes de dos fases consecutivas
RATED_LINE_VOLTAGE = 400.0
LABEL_SIDE = 0.9       # |cos| a partir del cual el rótulo va al lado y no encima o debajo
CORE_OVERHANG = 6.0    # px que el núcleo asoma por cada extremo de la bobina
CORE_WIDTH_DIVISOR = 5  # el núcleo mide de ancho la quinta parte que la bobina
COIL_TURNS = 6         # divisiones de la bobina: cinco rayas de espiras
COIL_LABEL_GAP = 14.0  # px entre el extremo de la bobina y su rótulo
SLIP_DIGITS = 2        # decimales del deslizamiento en las marcas (sin ceros de sobra)


class SlipError(ValueError):
    def __init__(self, slip: float) -> None:
        super().__init__(f"el deslizamiento no puede ser cero: {slip}")


@dataclass(frozen=True)
class InductionMotor:
    """Circuito equivalente por fase, referido al estátor (ohmios a la frecuencia `f`)."""

    r1: float = 1.4
    r2: float = 1.1
    x1: float = 2.2
    x2: float = 2.2
    xm: float = 75.0
    v_phase: float = RATED_LINE_VOLTAGE / math.sqrt(3)
    f: float = 50.0
    p: int = 2

    def at_frequency(self, f: float, v_phase: float) -> "InductionMotor":
        """El mismo motor alimentado a `v_phase` y `f`: las reactancias son proporcionales a f."""
        k = f / self.f
        return replace(self, x1=self.x1 * k, x2=self.x2 * k, xm=self.xm * k, v_phase=v_phase, f=f)

    @property
    def w_sync(self) -> float:
        """Velocidad de sincronismo mecánica, en rad/s."""
        return 2 * math.pi * self.f / self.p

    @property
    def n_sync(self) -> float:
        """Velocidad de sincronismo, en rpm."""
        return 60 * self.f / self.p

    def _z2(self, s: float) -> complex:
        if s == 0:
            raise SlipError(s)
        return complex(self.r2 / s, self.x2)

    def impedance(self, s: float) -> complex:
        z2 = self._z2(s)
        zm = complex(0, self.xm)
        return complex(self.r1, self.x1) + z2 * zm / (z2 + zm)

    def currents(self, s: float) -> tuple[complex, complex]:
        """Fasores de la corriente del estátor y de la del rotor (referida) con deslizamiento s."""
        i1 = self.v_phase / self.impedance(s)
        zm = complex(0, self.xm)
        return i1, i1 * zm / (self._z2(s) + zm)

    def air_gap_power(self, s: float) -> float:
        _, i2 = self.currents(s)
        return 3 * abs(i2) ** 2 * self.r2 / s

    def torque(self, s: float) -> float:
        """Par electromagnético en N·m (negativo con s < 0: generador)."""
        return self.air_gap_power(s) / self.w_sync

    def power_factor(self, s: float) -> float:
        return math.cos(cmath.phase(self.impedance(s)))

    def speed_rpm(self, s: float) -> float:
        return self.n_sync * (1 - s)

    def slip_at_rpm(self, rpm: float) -> float:
        return 1 - rpm / self.n_sync


@dataclass(frozen=True)
class Arrow:
    """Un vector: módulo en las unidades del diagrama y ángulo en grados (antihorario, desde x)."""

    length: float
    angle: float
    label: str = ""
    color: str = INK
    dashed: bool = False


def tip(center: Point, scale: float, arrow: Arrow) -> Point:
    """Punta del vector en píxeles."""
    return polar(center, scale * arrow.length, arrow.angle)


def _locus(c: Canvas, center: Point, r: float) -> None:
    c.path(f"M {center[0] - r:.2f} {center[1]:.2f} a {r:.2f} {r:.2f} 0 1 0 {2 * r:.2f} 0"
           f" a {r:.2f} {r:.2f} 0 1 0 {-2 * r:.2f} 0", stroke=MUTE, width=THIN)


def vector_diagram(
    c: Canvas,
    center: Point,
    scale: float,
    arrows: Sequence[Arrow],
    *,
    phase_axes: float = 0.0,
    locus: float = 0.0,
    label_gap: float = 14.0,
) -> None:
    """Vectores desde `center`. `phase_axes` > 0 dibuja los ejes a, b y c con ese módulo y
    `locus` > 0, el círculo de ese radio (en unidades del diagrama) que recorre la punta."""
    if locus > 0:
        _locus(c, center, locus * scale)
    if phase_axes > 0:
        axis_look = Look(color=MUTE, width=THIN, dashed=True, size=SMALL_SIZE)
        for k, name in enumerate(PHASE_NAMES):
            axis_arrow(c, center, scale * phase_axes, PHASE_STEP * k, f"eje {name}", axis_look,
                       gap=label_gap, head=False)
    for arrow in arrows:
        look = Look(color=arrow.color, dashed=arrow.dashed, size=SMALL_SIZE)
        axis_arrow(c, center, scale * arrow.length, arrow.angle, arrow.label or None, look,
                   gap=label_gap)


def _label_anchor(ux: float) -> Anchor:
    return "start" if ux > LABEL_SIDE else "end" if ux < -LABEL_SIDE else "middle"


def radial_coil(
    c: Canvas, center: Point, angle: float, r_in: float, length: float, width: float,
    label: str = "",
) -> Point:
    """Bobina con núcleo, de eje radial a `angle` grados: un rectángulo girado entre los radios
    `r_in` y `r_in + length` (píxeles), con el núcleo asomando hacia el centro. Devuelve el punto
    del extremo exterior, para colgar de él cables o rótulos."""

    def at(r: float, w: float) -> Point:
        return rotated(center, angle, r, w)

    r_out = r_in + length
    core_w = width / CORE_WIDTH_DIVISOR
    lo, hi = r_in - CORE_OVERHANG, r_out + CORE_OVERHANG
    c.polygon([at(lo, -core_w), at(hi, -core_w), at(hi, core_w), at(lo, core_w)],
              fill=BG, stroke=MUTE)
    half = width / 2
    c.polygon([at(r_in, -half), at(r_out, -half), at(r_out, half), at(r_in, half)],
              fill=BLUE_BG, stroke=BLUE)
    turn_lines(c, at, (r_in, length), half, COIL_TURNS, BLUE)
    if label:
        ux, uy = direction(angle)
        text_at = at(r_out + COIL_LABEL_GAP, 0)
        anchor = _label_anchor(ux)
        dy = 0.0 if anchor != "middle" else math.copysign(SMALL_SIZE, uy)
        c.text(text_at[0], text_at[1] + dy, label, TextStyle(size=SMALL_SIZE, anchor=anchor))
    return at(hi, 0)


def slip_ticks(n_sync: float, speeds: Sequence[float]) -> list[Tick]:
    """Marcas de velocidad en rpm con su deslizamiento, redondeado a `SLIP_DIGITS` decimales y
    escrito sin ceros de sobra (0,5 y no 0,50; 0 en el sincronismo)."""
    return [(n, f"{decimal(n, 0)} (s = {decimal(round(1 - n / n_sync, SLIP_DIGITS))})")
            for n in speeds]


__all__ = [
    "PHASE_NAMES", "Arrow", "InductionMotor", "SlipError", "radial_coil", "slip_ticks", "tip",
    "vector_diagram",
]
