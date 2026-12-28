"""Piezas de las figuras de control vectorial: sumadores, vectores y el PMSM de referencia.

- `adder`: sumador de un diagrama de bloques (el de `sig_control`, con «+» en el centro y los
  signos de sus dos entradas junto a ellas).
- `space_vector` y `axis`: vectores con nombre y ejes girados en un plano (y hacia arriba).
- `Pmsm` y `pmsm_step`: el modelo dq del PMSM de referencia del libro *Máquinas eléctricas*
  (gimbal 2804, p = 7, 5 Ω, 1,5 mH, 0,0045 V·s), integrado con Euler, para las simulaciones de
  las figuras de los capítulos 26 y 28.
"""

from dataclasses import dataclass

from figures.arrows import Anchor, Look, axis_arrow, labelled_arrow
from figures.sig_control import SUMMER_RADIUS, summer_body
from figures.style import INK, SMALL_SIZE
from figures.svg import Canvas, Point, TextStyle

# Signos del sumador: el primero, desde la esquina de arriba a la izquierda del cuadrado que
# envuelve el círculo; el segundo, desde la de abajo a la derecha (en píxeles).
FIRST_SIGN_NUDGE: Point = (-6, 2)
SECOND_SIGN_NUDGE: Point = (-2, 8)
VECTOR_WIDTH = 2.0     # los vectores espaciales, más gruesos que los ejes
AXIS_GAP = 14.0        # px entre la punta de un eje y su nombre
# Con la transformada de Park que conserva la amplitud (la del libro), la potencia es 3/2 de
# la calculada en ejes dq, y el par, 3/2·p·λm·iq.
PARK_POWER_FACTOR = 1.5


def adder(c: Canvas, center: Point, signs: tuple[str, str]) -> None:
    """Sumador: el primer signo va arriba a la izquierda (entrada por la izquierda), el segundo
    abajo a la derecha (entrada por abajo)."""
    x, y = center
    r = SUMMER_RADIUS
    summer_body(c, center, "+")
    style = TextStyle(size=SMALL_SIZE, weight="700")
    c.text(x - r + FIRST_SIGN_NUDGE[0], y - r + FIRST_SIGN_NUDGE[1], signs[0], style)
    c.text(x + r + SECOND_SIGN_NUDGE[0], y + r + SECOND_SIGN_NUDGE[1], signs[1], style)


def axis(c: Canvas, origin: Point, length: float, angle_deg: float, name: str, *,
         color: str) -> None:
    """Eje girado, discontinuo y con punta, con su nombre un poco más allá del extremo."""
    axis_arrow(c, origin, length, angle_deg, name, Look(color=color, dashed=True, italic=True),
               gap=AXIS_GAP)


def space_vector(c: Canvas, origin: Point, tip: Point, name: str, *, color: str = INK,
                 offset: Point = (8, -10), anchor: Anchor = "start") -> None:
    """Vector con punta y su nombre junto al extremo (desplazado `offset` píxeles)."""
    at = tip[0] + offset[0], tip[1] + offset[1]
    labelled_arrow(c, origin, tip, name, at, Look(color=color, width=VECTOR_WIDTH, anchor=anchor))


@dataclass(frozen=True)
class Pmsm:
    """Parámetros del PMSM de referencia (por fase, en estrella; λm de pico)."""

    rs: float = 5.0
    ls: float = 1.5e-3
    lam: float = 0.0045
    pairs: int = 7
    j: float = 3e-6
    b: float = 1e-5

    @property
    def kt(self) -> float:
        """Constante de par, N·m/A: 3/2·p·λm."""
        return PARK_POWER_FACTOR * self.pairs * self.lam


@dataclass(frozen=True, slots=True)
class PmsmState:
    id: float = 0.0
    iq: float = 0.0
    w: float = 0.0      # velocidad mecánica, rad/s
    theta: float = 0.0  # ángulo mecánico, rad


def pmsm_step(
    m: Pmsm, s: PmsmState, vd: float, vq: float, load: float, dt: float
) -> PmsmState:
    """Un paso de Euler del modelo dq (Ld = Lq) con par de carga `load` en N·m; devuelve el estado
    nuevo y deja `s` como estaba."""
    we = m.pairs * s.w
    did = (vd - m.rs * s.id + we * m.ls * s.iq) / m.ls
    diq = (vq - m.rs * s.iq - we * m.ls * s.id - we * m.lam) / m.ls
    dw = (m.kt * s.iq - m.b * s.w - load) / m.j
    return PmsmState(s.id + did * dt, s.iq + diq * dt, s.w + dw * dt, s.theta + s.w * dt)


__all__ = ["Pmsm", "PmsmState", "adder", "axis", "pmsm_step", "space_vector"]
