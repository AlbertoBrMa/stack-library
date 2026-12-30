"""Datos de la parte II de *Probabilidad y procesos aleatorios* (capítulos 7 a 11).

Única fuente de los números que comparten las figuras y los capítulos: si cambia un dato en un
capítulo, se cambia aquí y se regeneran las figuras. Cada sorteo repite, en el mismo orden, las
llamadas al generador del bloque del capítulo que lo usa, para que la figura dibuje la misma
muestra que el texto describe.

- Capítulo 8: el ruido correlacionado de los dos sensores (`sensor_noise`, con Cholesky) y los
  armarios con la temperatura ambiente como causa común (`cabinet`).
- Capítulos 9 y 11: el divisor de referencia, 10 kΩ y 10 kΩ al 1 % desde 5,000 V (`divider`,
  `divider_errors` con tolerancias uniformes o normales con los límites en ±3sigma).
- Capítulo 9: la cadena de tres servicios con latencias lognormales (`SERVICES`, `chain_totals`).
"""

import math
import random
from collections.abc import Callable
from typing import Final, NamedTuple

SENSOR_SIGMAS: Final = (0.3, 0.4)     # °C
SENSOR_RHO: Final = 0.6

AMBIENT_RANGE: Final = (15.0, 40.0)   # °C
FAN_BASE: Final = 2000.0              # rpm a 25 °C de ambiente
FAN_SLOPE: Final = 80.0               # rpm por °C de ambiente
FAN_NOISE: Final = 150.0              # rpm
REFERENCE_AMBIENT: Final = 25.0       # °C
COMPONENT_RISE: Final = 35.0          # °C sobre el ambiente con el ventilador a FAN_BASE
COOLING: Final = 0.01                 # °C que baja el componente por cada rpm de más
COMPONENT_NOISE: Final = 1.0          # °C


def sensor_noise(azar: random.Random) -> tuple[float, float]:
    """Errores (E₁, E₂) de los sensores: x = L·z con L la factorización de Cholesky de Σ."""
    s1, s2 = SENSOR_SIGMAS
    z1, z2 = azar.gauss(0, 1), azar.gauss(0, 1)
    return s1 * z1, s2 * (SENSOR_RHO * z1 + math.sqrt(1 - SENSOR_RHO**2) * z2)


def sensor_cholesky() -> tuple[tuple[float, float], tuple[float, float]]:
    s1, s2 = SENSOR_SIGMAS
    return (s1, 0.0), (SENSOR_RHO * s2, s2 * math.sqrt(1 - SENSOR_RHO**2))


VIN: Final = 5.0                      # V
R_NOMINAL: Final = 10e3               # Ω
TOLERANCE: Final = 0.01               # 1 %
V_NOMINAL: Final = VIN / 2
UNIFORM_SIGMA: Final = TOLERANCE / math.sqrt(3)
NORMAL_SIGMA: Final = TOLERANCE / 3   # hipótesis: los límites en ±3sigma

type Draw = Callable[[random.Random], float]
TOLERANCE_DRAWS: Final[dict[str, Draw]] = {
    "uniforme": lambda azar: azar.uniform(-TOLERANCE, TOLERANCE),
    "normal": lambda azar: azar.gauss(0, NORMAL_SIGMA),
}

SERVICES: Final = ((20.0, 0.5), (30.0, 0.4), (10.0, 0.8))   # mediana (ms) y dispersión logarítmica


def divider(r1: float, r2: float, vin: float = VIN) -> float:
    return vin * r2 / (r1 + r2)


def divider_errors(kind: str, n: int, seed: int) -> list[float]:
    """Error de salida (V) de n divisores: `montecarlo_divisor` del capítulo 9."""
    azar = random.Random(seed)  # noqa: S311 - sorteo reproducible de la figura
    draw = TOLERANCE_DRAWS[kind]
    return [divider(R_NOMINAL * (1 + draw(azar)), R_NOMINAL * (1 + draw(azar))) - V_NOMINAL
            for _ in range(n)]


def chain_totals(n: int, seed: int) -> list[float]:
    """Latencia total (ms) de n peticiones que pasan por los tres servicios, en orden."""
    azar = random.Random(seed)  # noqa: S311 - sorteo reproducible de la figura
    return [sum(azar.lognormvariate(math.log(m), s) for m, s in SERVICES) for _ in range(n)]


class Cabinet(NamedTuple):
    ambient: float
    rpm: float
    component: float


def cabinet(azar: random.Random) -> Cabinet:
    """Un armario: el ventilador acelera con el calor y enfría el componente."""
    ambient = azar.uniform(*AMBIENT_RANGE)
    rpm = FAN_BASE + FAN_SLOPE * (ambient - REFERENCE_AMBIENT) + azar.gauss(0, FAN_NOISE)
    component = (ambient + COMPONENT_RISE - COOLING * (rpm - FAN_BASE)
                 + azar.gauss(0, COMPONENT_NOISE))
    return Cabinet(ambient, rpm, component)


__all__ = [
    "NORMAL_SIGMA", "R_NOMINAL", "SENSOR_RHO", "SENSOR_SIGMAS", "SERVICES", "TOLERANCE",
    "UNIFORM_SIGMA", "VIN", "V_NOMINAL", "Cabinet", "cabinet", "chain_totals", "divider",
    "divider_errors", "sensor_cholesky", "sensor_noise",
]
