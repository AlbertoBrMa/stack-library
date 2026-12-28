"""Piezas de las figuras de los accionamientos (capítulos 21 a 24 de *Máquinas eléctricas*).

- `torque` y `torque_curve`: el motor de inducción de referencia del libro (`InductionMotor`, de
  `figures.mach_induction`) alimentado a tensión y frecuencia variables.
- `vector`, `axes_pair` y `hexagon`: vectores espaciales, ejes fijos o giratorios y el hexágono de
  los seis vectores activos del inversor, sobre un `svg.Canvas` con el ángulo matemático (0° a la
  derecha, positivo en sentido antihorario).
- `svpwm_duties`: ciclos de trabajo de las tres fases con la inyección de secuencia cero min-max.
"""

import math
from collections.abc import Sequence

from figures.arrows import Look, axis_arrow
from figures.geometry import polar
from figures.mach_induction import InductionMotor
from figures.style import INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, Point

REFERENCE = InductionMotor()
CURVE_STEPS = 200        # puntos de una curva par-velocidad
VECTOR_GAP = 14.0        # px entre la punta de un vector y su rótulo
AXIS_BACK = 0.35         # los ejes asoman por detrás del centro esta fracción de su longitud
AXIS_GAP = 12.0          # px entre la punta de un eje y su nombre
ACTIVE_VECTORS = 6       # vectores activos del inversor, a 60° uno de otro
HEXAGON_GAP = 30.0       # px entre la punta de un vector activo y su rótulo


def torque(
    v_phase: float, f: float, slip: float, m: InductionMotor = REFERENCE
) -> float:
    """Par electromagnético (N·m) con la tensión de fase eficaz v_phase a la frecuencia f.

    Lanza `SlipError` (de `figures.mach_induction`) con el deslizamiento cero.
    """
    return m.at_frequency(f, v_phase).torque(slip)


def torque_curve(
    v_phase: float, f: float, m: InductionMotor = REFERENCE, steps: int = CURVE_STEPS
) -> list[tuple[float, float]]:
    """Puntos (rpm, N·m) desde parado hasta casi la velocidad de sincronismo."""
    motor = m.at_frequency(f, v_phase)
    slips = [1 - k / steps for k in range(steps)]
    return [(motor.speed_rpm(slip), motor.torque(slip)) for slip in slips]


def vector(
    c: Canvas,
    origin: Point,
    length: float,
    angle_deg: float,
    *,
    color: str = INK,
    label: str = "",
    label_gap: float = VECTOR_GAP,
    dashed: bool = False,
) -> Point:
    """Flecha desde `origin` y su rótulo un poco más allá de la punta; devuelve la punta."""
    look = Look(color=color, dashed=dashed, size=SMALL_SIZE)
    return axis_arrow(c, origin, length, angle_deg, label or None, look, gap=label_gap)


def axes_pair(
    c: Canvas,
    center: Point,
    length: float,
    angle_deg: float,
    names: tuple[str, str],
    *,
    color: str = MUTE,
    dashed: bool = False,
) -> None:
    """Dos ejes perpendiculares que se cruzan en `center`; el primero forma `angle_deg`."""
    look = Look(color=color, width=THIN, dashed=dashed, size=SMALL_SIZE, italic=True)
    for k, name in enumerate(names):
        axis_arrow(c, center, length, angle_deg + 90 * k, name, look,
                   back=length * AXIS_BACK, gap=AXIS_GAP)


def hexagon(
    c: Canvas, center: Point, radius: float, labels: Sequence[str], *, color: str = INK
) -> list[Point]:
    """Los seis vectores activos (0°, 60°…) con sus rótulos y el hexágono que une sus puntas."""
    step = 360 / ACTIVE_VECTORS
    tips = [polar(center, radius, step * k) for k in range(ACTIVE_VECTORS)]
    c.line([*tips, tips[0]], color=MUTE, width=THIN)
    look = Look(color=color, size=SMALL_SIZE)
    for k, text in enumerate(labels):
        axis_arrow(c, center, radius, step * k, text, look, gap=HEXAGON_GAP)
    return tips


def svpwm_duties(m: float, theta: float) -> tuple[float, float, float]:
    """Ciclos de trabajo (0 a 1) con referencia m·cos(θ - k·120°) más la secuencia cero min-max.

    m es el índice de modulación respecto a Vdc/2; por encima de 2/√3 se recortan a 0 y 1.
    """
    refs = [m * math.cos(theta - 2 * math.pi * k / 3) for k in range(3)]
    zero = -(max(refs) + min(refs)) / 2
    a, b, c = (min(1.0, max(0.0, 0.5 + 0.5 * (r + zero))) for r in refs)
    return a, b, c


__all__ = [
    "REFERENCE",
    "axes_pair",
    "hexagon",
    "svpwm_duties",
    "torque",
    "torque_curve",
    "vector",
]
