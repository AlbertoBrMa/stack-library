"""Datos y modelos de las protecciones de *Instalaciones eléctricas y protecciones* (15 a 19).

Única fuente de los números de las figuras de esos capítulos:

- los puntos de ensayo de la UNE-EN 60898-1 (1,13 In, 1,45 In, 2,55 In) y los márgenes del disparo
  magnético de las curvas B, C y D, tal como los publica el fabricante en la guía de Siemens
  «Miniature Circuit Breakers» (2016) y la Guía Técnica de la ITC-BT-22;
- un disparador térmico de primer orden (el bimetal como un cuerpo que se calienta con I²) cuyos
  parámetros se eligen para cumplir esos puntos: es el modelo del libro, no el de un aparato;
- los límites de I²t de la clase de limitación 3 (anexo ZA de la EN 60898-1, reproducidos en la
  guía de BEAMA «Guide to low voltage circuit-breaker standards»);
- las puertas tiempo-corriente de los fusibles gG de la IEC 60269 (reproducidas en la especificación
  GSCL004 de Enel, 2016) y una curva de fusión del libro que pasa por ellas;
- el automático limitador de juguete del capítulo 15 (arco con tensión creciente);
- los impulsos 8/20 y 10/350 y el varistor de ejemplo del capítulo 18 (el neutro cortado de ese
  capítulo está en `inst_model_neutral`).

El cortocircuito del automático de juguete sale de la tensión nominal (230 V), no de la de la
IEC 60909: es un modelo para ver la forma de la corriente, no un cálculo de Ik.
"""

import math
from dataclasses import dataclass
from typing import Final

from figures.inst_model_common import F_HZ, U_PHASE

NON_TRIP: Final = 1.13                # múltiplo de In que no debe disparar en 1 h (In ≤ 63 A)
TRIP: Final = 1.45                    # múltiplo de In que debe disparar en menos de 1 h
CHECK: Final = 2.55                   # múltiplo de In: entre 1 s y 60 s (In ≤ 32 A)
CHECK_WINDOW_S: Final = (1.0, 60.0)
CONVENTIONAL_S: Final = 3600.0
MAGNETIC: Final = {"B": (3.0, 5.0), "C": (5.0, 10.0), "D": (10.0, 20.0)}
MAGNETIC_S: Final = 0.1               # por debajo del umbral bajo, aguanta al menos 0,1 s
FLOOR_S: Final = 0.005                # suelo de las gráficas: el disparo magnético «instantáneo»


class CurveError(ValueError):
    def __init__(self, curve: str) -> None:
        super().__init__(f"curva desconocida: {curve!r} (usa B, C o D)")


@dataclass(frozen=True)
class ThermalRelease:
    """Bimetal como cuerpo de primer orden: dispara cuando su calentamiento llega al de k·In.

    Arrancando en frío con m·In, el calentamiento sigue m²·(1 - e^(-t/τ)), así que el tiempo de
    disparo es τ·ln(m² / (m² - k²)); por debajo de k no dispara nunca.
    """

    k: float
    tau: float

    def time(self, multiple: float) -> float:
        if multiple <= self.k:
            return math.inf
        m2 = multiple * multiple
        return self.tau * math.log(m2 / (m2 - self.k * self.k))


FAST: Final = ThermalRelease(1.15, 60.0)      # borde rápido de la banda
SLOW: Final = ThermalRelease(1.40, 140.0)     # borde lento de la banda
NOMINAL: Final = ThermalRelease(1.30, 100.0)  # curva central, para las cuentas


def breaker_time(multiple: float, curve: str, edge: str = "nominal") -> float:
    """Tiempo de disparo (s) de un automático B, C o D a `multiple` veces In.

    `edge` elige el borde de la banda: «fast» (térmico rápido y magnético en el umbral bajo),
    «slow» (térmico lento y magnético en el alto) o «nominal» (centro de los dos).
    """
    if curve not in MAGNETIC:
        raise CurveError(curve)
    low, high = MAGNETIC[curve]
    release, threshold = {"fast": (FAST, low), "slow": (SLOW, high)}.get(
        edge, (NOMINAL, math.sqrt(low * high)))
    if multiple >= threshold:
        return FLOOR_S
    return min(release.time(multiple), CONVENTIONAL_S * 10)


# Clase 3 de limitación: I²t máximo (A²s) por poder de corte (A), para In ≤ 16, ≤ 32, 40 y ≤ 63 A.
CLASS3_RATINGS: Final = (16, 32, 40, 63)
CLASS3: Final = {
    "B": {3000: (15000, 18000, 21600, 28000), 4500: (25000, 32000, 38400, 48000),
          6000: (35000, 45000, 54000, 65000), 10000: (70000, 90000, 108000, 135000)},
    "C": {3000: (17000, 20000, 24000, 30000), 4500: (28000, 37000, 45000, 55000),
          6000: (40000, 52000, 63000, 75000), 10000: (80000, 100000, 120000, 145000)},
}


def class3_limit(curve: str, rating: int, icn: int) -> int:
    """I²t máximo (A²s) que deja pasar un automático de clase 3 a su poder de corte `icn`."""
    group = next(k for k, top in enumerate(CLASS3_RATINGS) if rating <= top)
    return CLASS3[curve][icn][group]


# Puertas de los fusibles gG: Imin(10 s), Imax(5 s), Imin(0,1 s), Imax(0,1 s), en A.
GG_GATES: Final = {
    25: (52, 110, 150, 260), 40: (95, 190, 260, 450), 50: (125, 250, 350, 610),
    63: (160, 320, 450, 820), 80: (215, 425, 610, 1100), 100: (290, 580, 820, 1450),
    125: (355, 715, 1100, 1910), 160: (460, 950, 1450, 2590), 250: (750, 1650, 2590, 4500),
}
GG_NON_FUSING: Final = 1.25           # Inf/In
GG_FUSING: Final = 1.6                # If/In (In ≥ 16 A)
GG_ASYMPTOTE: Final = 1.4             # el modelo no funde por debajo de 1,4 In (entre Inf e If)
GG_GATE_TIMES: Final = (10.0, 5.0, 0.1)   # s de las puertas de GG_GATES
GG_EXPONENT_SPAN: Final = (0.5, 10.0)     # intervalo donde se busca el exponente n
GG_FIT_STEPS: Final = 80
# I²t mínimo de prearco para la selectividad con automáticos aguas abajo (A²s), GSCL004, tabla 15.
GG_PREARC_SELECTIVITY: Final = {25: 810, 40: 2500, 50: 4000, 63: 6300, 80: 10000, 100: 16000,
                                125: 24000, 160: 42500}


@dataclass(frozen=True)
class GgFuse:
    """Curva de fusión del libro, t = A / ((I/Ia)^n - 1), ajustada a dos puntos de las puertas."""

    rating: int
    a: float
    n: float

    @property
    def asymptote(self) -> float:
        return GG_ASYMPTOTE * self.rating

    def time(self, current: float) -> float:
        x = current / self.asymptote
        return math.inf if x <= 1 else self.a / (x**self.n - 1)


def gg_fuse(rating: int) -> GgFuse:
    """Ajusta la curva por el centro (geométrico) de la puerta de 5 a 10 s y la de 0,1 s."""
    i10, i5, i01_lo, i01_hi = GG_GATES[rating]
    t10, t5, t01 = GG_GATE_TIMES
    ia = GG_ASYMPTOTE * rating
    i1, t1 = math.sqrt(i10 * i5), math.sqrt(t10 * t5)
    i2, t2 = math.sqrt(i01_lo * i01_hi), t01
    x1, x2 = i1 / ia, i2 / ia
    lo, hi = GG_EXPONENT_SPAN
    for _ in range(GG_FIT_STEPS):      # (x2^n - 1)/(x1^n - 1) crece con n: bisección
        n = (lo + hi) / 2
        lo, hi = (n, hi) if (x2**n - 1) / (x1**n - 1) < t1 / t2 else (lo, n)
    return GgFuse(rating, t1 * (x1**n - 1), n)


@dataclass(frozen=True)
class ArcBreaker:
    """Automático limitador de juguete: los contactos se separan a `t_open` y el arco sube a
    `u_arc` en `ramp`; mientras haya arco, se opone a la corriente con u_arc·tanh(i/1 A)."""

    t_open: float = 1.0e-3
    ramp: float = 1.0e-3
    u_arc: float = 500.0

    def voltage(self, t: float, i: float) -> float:
        return self.u_arc * self._rise(t) * math.tanh(i)

    def slope(self, t: float, i: float) -> float:
        """d(voltage)/di en V/A: lo usa el paso semiimplícito de `fault_current`."""
        return self.u_arc * self._rise(t) * (1.0 - math.tanh(i) ** 2)

    def _rise(self, t: float) -> float:
        return min(1.0, max(0.0, (t - self.t_open) / self.ramp))


@dataclass(frozen=True)
class Fault:
    """Cortocircuito con `ik` A eficaces presuntos, X/R dado, que empieza en el pico de tensión."""

    ik: float = 6000.0
    x_over_r: float = 1.0

    @property
    def rl(self) -> tuple[float, float]:
        z = U_PHASE / self.ik
        r = z / math.hypot(1.0, self.x_over_r)
        return r, r * self.x_over_r / (2 * math.pi * F_HZ)


def fault_current(fault: Fault, breaker: ArcBreaker | None, *, end: float = 0.01,
                  step: float = 1e-6) -> list[tuple[float, float]]:
    """(t, i) del cortocircuito, con el automático o sin él (corriente presunta)."""
    r, ind = fault.rl
    w, amplitude = 2 * math.pi * F_HZ, U_PHASE * math.sqrt(2)
    i, out = 0.0, [(0.0, 0.0)]
    # El arco es rígido cerca de i = 0 (u_arc/L·step >> 2): con Euler explícito la corriente
    # oscilaría de forma caótica y el dibujo dependería de la libm. Se linealiza el arco y se
    # trata de forma implícita, que es estable con cualquier paso.
    for k in range(1, round(end / step) + 1):
        t = k * step
        arc, g = (breaker.voltage(t, i), breaker.slope(t, i)) if breaker else (0.0, 0.0)
        i += step * (amplitude * math.cos(w * t) - r * i - arc) / (ind + step * g)
        out.append((t, i))
    return out


def let_through(wave: list[tuple[float, float]]) -> float:
    """I²t (A²s) de una forma de onda muestreada a paso constante."""
    step = wave[1][0] - wave[0][0]
    return sum(i * i for _, i in wave) * step


# Capítulo 18: impulsos de ensayo y varistor de ejemplo.
TAU_8_20: Final = 3.9e-6                 # i = Ip·(t/3τ)³·e^(3 - t/τ) da 8,0/19,9 us
TAIL_10_350: Final = 470e-6              # doble exponencial del 10/350
FRONT_10_350: Final = 4.06e-6
VARISTOR_U: Final = 430.0                # V con 1 mA
VARISTOR_ALPHA: Final = 25.0
VARISTOR_R: Final = 0.1                  # ohmios en serie (granos)


def surge_8_20(t: float, peak: float) -> float:
    return 0.0 if t <= 0 else peak * (t / (3 * TAU_8_20)) ** 3 * math.exp(3 - t / TAU_8_20)


def surge_10_350(t: float, peak: float) -> float:
    if t <= 0:
        return 0.0
    t_peak = (math.log(TAIL_10_350 / FRONT_10_350) * TAIL_10_350 * FRONT_10_350
              / (TAIL_10_350 - FRONT_10_350))
    shape = math.exp(-t / TAIL_10_350) - math.exp(-t / FRONT_10_350)
    top = math.exp(-t_peak / TAIL_10_350) - math.exp(-t_peak / FRONT_10_350)
    return peak * shape / top


def varistor_voltage(current: float) -> float:
    """Tensión (V) del varistor de ejemplo con `current` A (ley de potencias más R en serie)."""
    return float(VARISTOR_U * (current / 1e-3) ** (1 / VARISTOR_ALPHA)) + VARISTOR_R * current


__all__ = [
    "CHECK", "CHECK_WINDOW_S", "CLASS3", "CLASS3_RATINGS", "CONVENTIONAL_S", "FAST", "FLOOR_S",
    "FRONT_10_350", "GG_ASYMPTOTE", "GG_FUSING", "GG_GATES", "GG_GATE_TIMES", "GG_NON_FUSING",
    "GG_PREARC_SELECTIVITY", "MAGNETIC", "MAGNETIC_S", "NOMINAL", "NON_TRIP", "SLOW",
    "TAIL_10_350", "TAU_8_20", "TRIP", "VARISTOR_ALPHA", "VARISTOR_R", "VARISTOR_U",
    "ArcBreaker", "CurveError", "Fault", "GgFuse", "ThermalRelease", "breaker_time",
    "class3_limit", "fault_current", "gg_fuse", "let_through", "surge_8_20",
    "surge_10_350", "varistor_voltage",
]
