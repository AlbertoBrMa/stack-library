"""Diagramas de radiación polares de *Electromagnetismo y ondas* (capítulos 27 y 28).

El ángulo θ se mide desde el eje de la antena, que se dibuja en vertical, como en el libro: θ = 0
arriba y θ = 90° en horizontal. Los diagramas de un hilo no dependen de φ, así que cada curva se
dibuja dos veces, a la derecha y en espejo a la izquierda del eje.
"""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final

from figures.style import INK, MUTE, SMALL_SIZE, STROKE, THIN
from figures.svg import Canvas, Point, TextStyle

RINGS: Final = (0.25, 0.5, 0.75, 1.0)
SPOKE_STEP_DEG: Final = 30
SAMPLES: Final = 361
LABEL_GAP: Final = 14

type Pattern = Callable[[float], float]


@dataclass(frozen=True)
class PolarFrame:
    """Círculo de radio `radius` píxeles centrado en (cx, cy): el valor 1 llega al borde."""

    cx: float
    cy: float
    radius: float

    def px(self, theta: float, value: float, *, mirror: bool = False) -> Point:
        side = -1 if mirror else 1
        r = self.radius * value
        return self.cx + side * r * math.sin(theta), self.cy - r * math.cos(theta)

    def frame(self, c: Canvas, *, axis_label: str = "eje del hilo") -> None:
        """Anillos de 0,25 en 0,25, radios cada 30° y el eje de la antena."""
        for ring in RINGS:
            points = [self.px(2 * math.pi * k / (SAMPLES - 1), ring) for k in range(SAMPLES)]
            c.line(points, color=MUTE, width=THIN, dashed=ring < 1)
        for degrees in range(0, 180, SPOKE_STEP_DEG):
            a = math.radians(degrees)
            c.line([self.px(a, 1), self.px(a + math.pi, 1)], color=MUTE, width=THIN, dashed=True)
        style = TextStyle(size=SMALL_SIZE, color=MUTE)
        c.text(self.cx, self.cy - self.radius - LABEL_GAP, f"θ = 0 ({axis_label})", style)
        c.text(self.cx + self.radius + LABEL_GAP, self.cy, "90°",
               TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))

    def curve(
        self, c: Canvas, pattern: Pattern, *, color: str = INK, dashed: bool = False,
        width: float = STROKE,
    ) -> None:
        """Curva r = pattern(θ) (normalizada a 1), a los dos lados del eje."""
        thetas = [math.pi * k / (SAMPLES - 1) for k in range(SAMPLES)]
        for mirror in (False, True):
            points = [self.px(t, pattern(t), mirror=mirror) for t in thetas]
            c.line(points, color=color, dashed=dashed, width=width)


def normalized(values: Sequence[float]) -> list[float]:
    """Valores divididos entre el mayor (que pasa a valer 1)."""
    top = max(values)
    return [v / top for v in values]


__all__ = ["Pattern", "PolarFrame", "normalized"]
