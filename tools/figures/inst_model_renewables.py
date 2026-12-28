"""Modelos de cálculo de los capítulos 22 y 23 de *Instalaciones eléctricas y protecciones*.

Son la única fuente de los números que dibujan las figuras de autoconsumo y recarga: los perfiles
sintéticos de un día de julio (consumo de la vivienda y producción de 5 kWp), el balance por
cuartos de hora, el lazo antivertido muestreado cada 50 ms y la gestión dinámica de la recarga.
Repiten las funciones de los capítulos, y un test comprueba que dan las mismas cifras.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

STEP_H: Final = 0.25                       # h: cuartos de hora
INSTANTS: Final = tuple(k * STEP_H + STEP_H / 2 for k in range(round(24 / STEP_H)))
BASE_KW: Final = 0.35                      # consumo de fondo de la vivienda
PV_KWP: Final = 5.0
PV_PERFORMANCE: Final = 0.8                # pico en alterna / kWp
SUN_RISE, SUN_SET = 6.5, 21.5              # h, hora oficial de julio
PV_SHAPE: Final = 1.5
SAMPLE_S: Final = 0.05                     # periodo de medida del antivertido (anexo I ITC-BT-40)

type Profile = Callable[[float], float]


def bell(h: float, centre: float, width: float) -> float:
    return math.exp(-(((h - centre) / width) ** 2.0))


def july_load(h: float) -> float:
    """kW que consume la vivienda en julio (perfil sintético del capítulo 22)."""
    return BASE_KW + 0.9 * bell(h, 8, 1) + 1.3 * bell(h, 16, 2.5) + 2.0 * bell(h, 21.5, 1.5)


def july_pv(h: float, kwp: float = PV_KWP) -> float:
    """kW en alterna de la instalación un día despejado de julio."""
    if not SUN_RISE < h < SUN_SET:
        return 0.0
    phase = math.pi * (h - SUN_RISE) / (SUN_SET - SUN_RISE)
    return PV_PERFORMANCE * kwp * math.pow(math.sin(phase), PV_SHAPE)


@dataclass(frozen=True)
class Balance:
    """Energías de un día, en kWh."""

    self_consumed: float
    exported: float
    imported: float


def balance(load: Profile, pv: Profile) -> Balance:
    auto = export = grid = 0.0
    for h in INSTANTS:
        c, g = load(h), pv(h)
        auto += min(c, g) * STEP_H
        export += max(g - c, 0.0) * STEP_H
        grid += max(c - g, 0.0) * STEP_H
    return Balance(auto, export, grid)


@dataclass(frozen=True)
class ExportLoop:
    """Lazo antivertido: ganancia por muestra y constante de tiempo del inversor (s)."""

    gain: float = 0.4
    tau: float = 0.3
    before_kw: float = 3.0
    after_kw: float = 0.4
    step_s: float = 1.0
    available_kw: float = 4.5
    target_kw: float = 0.1


def export_trace(loop: ExportLoop, end_s: float = 6.0) -> list[tuple[float, float]]:
    """[(t, potencia de red en kW)], positiva si se importa."""
    p_inv = setpoint = loop.before_kw - loop.target_kw
    measured = loop.before_kw - p_inv
    trace = []
    for n in range(round(end_s / SAMPLE_S)):
        t = n * SAMPLE_S
        load = loop.before_kw if t < loop.step_s else loop.after_kw
        setpoint += loop.gain * (measured - loop.target_kw)
        setpoint = min(max(setpoint, 0.0), loop.available_kw)
        p_inv += (setpoint - p_inv) * SAMPLE_S / loop.tau
        trace.append((round(t + SAMPLE_S, 2), load - p_inv))
        measured = load - p_inv
    return trace


def export_time(trace: list[tuple[float, float]], step_s: float = 1.0) -> float:
    """Segundos desde el escalón hasta la última muestra que vierte."""
    return round(max(t for t, p in trace if p < 0) - step_s, 2)


__all__ = [
    "INSTANTS", "STEP_H", "Balance", "ExportLoop", "Profile", "balance", "bell",
    "export_time", "export_trace", "july_load", "july_pv",
]
