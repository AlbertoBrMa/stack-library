"""Datos y cálculos de la parte I de *Instalaciones eléctricas y protecciones* (capítulos 1 a 4).

Única fuente de los números de la red de BT de referencia en las figuras: del centro de
transformación a la caja de protección y medida de la vivienda, con los cables de aluminio de la
especificación NRZ002 de e-distribución (edición 2.ª, octubre de 2020, tablas 6 y 7), y los
coeficientes de simultaneidad de la ITC-BT-10. La vivienda está en `inst_model_house`.
"""

from dataclasses import dataclass
from typing import Final, NamedTuple

from figures.inst_model_cables import MAX_TEMP, resistance
from figures.inst_model_common import ik_phase_neutral

T_COLD: Final = 20.0                 # °C, conductores para el máximo
T_HOT: Final = MAX_TEMP["XLPE"]      # °C, conductores XZ1 para el mínimo (capítulo 3)
CT_KVA: Final = 630                  # transformador del centro de la calle
MV_KV: Final = 20.0                  # kV, primario
LV_NO_LOAD_KV: Final = 0.42          # kV, secundario en vacío
CT_FUSE: Final = 250                 # A, gG de la salida de BT del centro


@dataclass(frozen=True)
class Cable:
    """Conductor de aluminio XZ1 0,6/1 kV: resistencia a 20 °C y reactancia, en Ω/km."""

    section: int
    r20: float
    x: float

    def r(self, temperature: float) -> float:
        return resistance(self.r20, temperature, "Al")


AL: Final = {
    50: Cable(50, 0.641, 0.095),
    95: Cable(95, 0.320, 0.089),
    150: Cable(150, 0.206, 0.087),
    240: Cable(240, 0.125, 0.085),
}

# Impedancias directa y homopolar de la fuente en barras de BT del CT, de pandapower con la red
# del contrato (red_ct), en los casos máximo y mínimo de la red de 132 kV; el bucle fase-neutro
# de la fuente es (2·Z1 + Z0)/3.
SOURCE_Z1: Final = {"max": complex(0.003809, 0.012660), "min": complex(0.003975, 0.012467)}
SOURCE_Z0: Final = {"max": complex(0.002860, 0.011075), "min": complex(0.002800, 0.010844)}
SOURCE_LOOP: Final = {case: (2 * SOURCE_Z1[case] + SOURCE_Z0[case]) / 3 for case in SOURCE_Z1}

FEEDER_PHASE: Final = 240            # mm², fases de la línea subterránea de BT
FEEDER_NEUTRAL: Final = 150          # mm², neutro
FEEDER_LENGTH: Final = 150.0         # m, del CT a la caja de seccionamiento
SERVICE_SECTION: Final = 50          # mm², acometida monofásica (fase y neutro)
SERVICE_LENGTH: Final = 8.0          # m, de la caja de seccionamiento a la CPM
FUSE_REACH: Final = 277.0            # m, protegidos por gG 250 A con 630 kVA (NRZ002, t. 17)


class Stretch(NamedTuple):
    """Tramo de la red de BT con los cables de su fase y de su neutro."""

    name: str
    metres: float
    phase: Cable
    neutral: Cable

    def loop(self, metres: float, temperature: float) -> complex:
        """Fase más neutro de `metres` metros de este tramo a `temperature` °C, en Ω."""
        r = self.phase.r(temperature) + self.neutral.r(temperature)
        return complex(r, self.phase.x + self.neutral.x) * metres / 1000


NETWORK: Final = (
    Stretch("línea de la calle", FEEDER_LENGTH, AL[FEEDER_PHASE], AL[FEEDER_NEUTRAL]),
    Stretch("acometida", SERVICE_LENGTH, AL[SERVICE_SECTION], AL[SERVICE_SECTION]),
)


def loop(feeder_m: float, service_m: float, temperature: float) -> complex:
    """Impedancia del bucle fase-neutro de la red, sin la fuente, en Ω."""
    feeder, service = NETWORK
    return feeder.loop(feeder_m, temperature) + service.loop(service_m, temperature)


def z1_to_cpm() -> complex:
    """Impedancia directa máxima (Ω) de la fuente a la CPM, con una fase de cada tramo a 20 °C."""
    phases = sum((complex(s.phase.r20, s.phase.x) * s.metres / 1000 for s in NETWORK), 0j)
    return SOURCE_Z1["max"] + phases


def ik1(feeder_m: float, service_m: float, case: str) -> float:
    """Corriente de cortocircuito fase-neutro, en A, en el caso «max» o «min»."""
    temperature = T_HOT if case == "min" else T_COLD
    return ik_phase_neutral(SOURCE_LOOP[case] + loop(feeder_m, service_m, temperature), case)


# ITC-BT-10, tabla 1: coeficiente de simultaneidad de n viviendas (n ≤ 21) y la recta de n > 21.
SIMULTANEITY: Final = (1, 2, 3, 3.8, 4.6, 5.4, 6.2, 7, 7.8, 8.5, 9.2, 9.9, 10.6, 11.3, 11.9,
                       12.5, 13.1, 13.7, 14.3, 14.8, 15.3)
SIMULTANEITY_SLOPE: Final = 0.5      # por cada vivienda más allá de 21


def simultaneity(n: int) -> float:
    """Coeficiente de simultaneidad de la ITC-BT-10 para n viviendas."""
    if n <= len(SIMULTANEITY):
        return float(SIMULTANEITY[n - 1])
    return SIMULTANEITY[-1] + (n - len(SIMULTANEITY)) * SIMULTANEITY_SLOPE


__all__ = [
    "AL", "CT_FUSE", "CT_KVA", "FEEDER_LENGTH", "FEEDER_NEUTRAL", "FEEDER_PHASE", "FUSE_REACH",
    "LV_NO_LOAD_KV", "MV_KV", "NETWORK", "SERVICE_LENGTH", "SERVICE_SECTION", "SIMULTANEITY",
    "SOURCE_LOOP", "SOURCE_Z0", "SOURCE_Z1", "T_COLD", "T_HOT", "Cable", "Stretch", "ik1", "loop",
    "simultaneity", "z1_to_cpm",
]
