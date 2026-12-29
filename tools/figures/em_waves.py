"""Piezas de dibujo de la parte de ondas de *Electromagnetismo y ondas* (capítulos 20 a 24)."""

import math
from typing import Final

from figures.plot_axes import Tick, decimal

PREFIXES: Final = [(1e9, "GHz"), (1e6, "MHz"), (1e3, "kHz"), (1.0, "Hz")]


def frequency_label(f: float) -> str:
    """Frecuencia con su prefijo: 10 Hz, 100 kHz, 1 GHz (coma decimal si hace falta)."""
    for scale, unit in PREFIXES:
        if f >= scale:
            return f"{decimal(f / scale)} {unit}"
    return f"{decimal(f)} Hz"


def frequency_ticks(lo: float, hi: float, every: int = 1) -> list[Tick]:
    """Marcas en las potencias de diez entre lo y hi (una de cada `every`), con prefijo."""
    first, last = math.ceil(math.log10(lo) - 1e-9), math.floor(math.log10(hi) + 1e-9)
    return [(10.0**e, frequency_label(10.0**e)) for e in range(first, last + 1, every)]


__all__ = ["frequency_label", "frequency_ticks"]
