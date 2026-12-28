"""Piezas de las figuras de la máquina síncrona y de reluctancia (Máquinas eléctricas, 17 a 20).

`salient_section` dibuja el corte de una máquina de polos salientes en el estátor y en el rotor
(la reluctancia conmutada 6/4 u 8/6), con el rotor girado el ángulo que se pida. Los diagramas
fasoriales del alternador están en `figures.phasor`.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from figures.style import BG, BLUE, BLUE_BG, INK, MUTE, YEL_BG
from figures.svg import Canvas, Point, TextStyle

# Radios del corte, en fracciones del radio exterior del estátor.
YOKE_INNER = 0.78              # cara interior de la corona del estátor
STATOR_POLE = (0.47, 0.79)     # de la cara del polo a su raíz, que se mete en la corona
AIR_GAP = 0.40                 # circunferencia del rotor, entre los polos del estátor y del rotor
ROTOR_POLE = (0.30, 0.455)     # del pie del polo del rotor a su cara
SHAFT = 0.08
PHASE_LABEL = 0.89             # rótulos de las fases, sobre la corona
FIRST_POLE_DEG = 90.0          # el primer polo del estátor (fase 0) apunta hacia arriba
STATOR_POLE_WIDTH = 30.0       # grados que abarca cada polo
ROTOR_POLE_WIDTH = 32.0


def _ring_poles(
    c: Canvas, center: Point, radii: tuple[float, float], count: int, width_deg: float,
    offset_deg: float, fills: Sequence[str],
) -> list[float]:
    """Polos trapezoidales entre los radios (r_in, r_out); devuelve el ángulo de cada uno."""
    cx, cy = center
    r_in, r_out = radii
    angles = []
    for k in range(count):
        mid = offset_deg + 360 * k / count
        angles.append(mid)
        half = math.radians(width_deg / 2)
        t = math.radians(mid)
        corners = [
            (cx + r * math.cos(t + s * half), cy - r * math.sin(t + s * half))
            for r, s in ((r_in, -1), (r_out, -1), (r_out, 1), (r_in, 1))
        ]
        c.polygon(corners, fill=fills[k % len(fills)], stroke=INK)
    return angles


@dataclass(frozen=True)
class Section:
    """Geometría de un corte de doble saliencia: polos del estátor y del rotor y sus anchos."""

    stator_poles: int
    rotor_poles: int
    stator_width: float = STATOR_POLE_WIDTH
    rotor_width: float = ROTOR_POLE_WIDTH


def _scaled(radius: float, fractions: tuple[float, float]) -> tuple[float, float]:
    return radius * fractions[0], radius * fractions[1]


def salient_section(
    c: Canvas, center: Point, radius: float, section: Section, rotor_deg: float,
    phase_labels: Sequence[str],
) -> None:
    """Corte de una máquina de reluctancia conmutada; la fase 0 sale resaltada en azul."""
    cx, cy = center
    c.circle(cx, cy, radius, fill=BG, stroke=INK)
    c.circle(cx, cy, radius * YOKE_INNER, fill=BG, stroke=INK)
    phases = len(phase_labels)
    fills = [BLUE_BG] + [YEL_BG if k % 2 else BG for k in range(1, phases)]
    stator = _ring_poles(
        c, center, _scaled(radius, STATOR_POLE), section.stator_poles, section.stator_width,
        FIRST_POLE_DEG, fills,
    )
    c.circle(cx, cy, radius * AIR_GAP, fill=BG, stroke=INK)
    _ring_poles(
        c, center, _scaled(radius, ROTOR_POLE), section.rotor_poles, section.rotor_width,
        FIRST_POLE_DEG + rotor_deg, [BG],
    )
    c.circle(cx, cy, radius * SHAFT, fill=MUTE)
    for k, angle in enumerate(stator):
        t = math.radians(angle)
        r = radius * PHASE_LABEL
        name = phase_labels[k % phases]
        color = BLUE if k % phases == 0 else INK
        c.text(cx + r * math.cos(t), cy - r * math.sin(t), name, TextStyle(color=color))


__all__ = ["Section", "salient_section"]
