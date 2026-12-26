"""Modelo de celda de primer orden: OCV según el estado de carga, R0 y una red R1 C1.

Es el modelo del capítulo 23 de *Electrónica de potencia* (`books/power/chapters/23-batteries.md`):
la misma tabla de tensión en vacío y la misma interpolación lineal. Si allí cambia, cambia aquí
(el test `test_figures_rel_cell.py` compara las dos tablas).
"""

from dataclasses import dataclass

SECONDS_PER_HOUR = 3600
SOC = (0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1)
OCV = {
    "nimh": (1.00, 1.15, 1.20, 1.23, 1.25, 1.26, 1.27, 1.28, 1.29, 1.31, 1.34, 1.37, 1.42),
    "liion": (2.50, 3.30, 3.45, 3.55, 3.62, 3.68, 3.74, 3.82, 3.90, 3.98, 4.07, 4.12, 4.20),
    "lfp": (2.50, 3.00, 3.15, 3.22, 3.26, 3.28, 3.29, 3.30, 3.31, 3.32, 3.34, 3.37, 3.60),
}


def ocv(chemistry: str, soc: float) -> float:
    """Tensión en vacío de la química para un estado de carga (se recorta a [0, 1])."""
    table = OCV[chemistry]
    soc = min(max(soc, 0.0), 1.0)
    for k in range(len(SOC) - 1):
        if soc <= SOC[k + 1]:
            t = (soc - SOC[k]) / (SOC[k + 1] - SOC[k])
            return table[k] + t * (table[k + 1] - table[k])
    return table[-1]


@dataclass
class Cell:
    """Celda de primer orden: OCV(SoC), R0 y una red R1 C1; la corriente positiva descarga."""

    chemistry: str
    capacity_ah: float
    r0: float
    r1: float
    c1: float
    soc: float = 1.0
    v1: float = 0.0

    def step(self, current: float, dt: float) -> float:
        """Avanza `dt` segundos con `current` amperios y devuelve la tensión en bornes."""
        self.soc -= current * dt / (self.capacity_ah * SECONDS_PER_HOUR)
        self.v1 += dt * (current - self.v1 / self.r1) / self.c1
        return ocv(self.chemistry, self.soc) - current * self.r0 - self.v1


__all__ = ["OCV", "SOC", "Cell", "ocv"]
