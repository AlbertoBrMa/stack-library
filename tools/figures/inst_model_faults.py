"""Cortocircuitos de la vivienda y del local de referencia (*Instalaciones*, capítulos 8, 16 y 19).

Bucle fase-neutro hasta la caja de protección y medida: el de la red de BT de `inst_model_supply`
(NRZ002 de e-distribución, red de *Sistemas eléctricos de potencia*), igual que en el capítulo 3.
A partir de ahí, cobre: resistencias máximas a 20 °C de las fichas (clase 5), con el alfa de los
cortocircuitos (`ALPHA_CU_SHORT`), y 0,1 Ω/km de reactancia por conductor, la estimación de la
GUÍA-BT-ANEXO 2. Máximo con c = 1,10 y 20 °C; mínimo con c = 0,95 y los conductores calientes
(90 °C la derivación de XLPE, 70 °C los circuitos de PVC o Z1).
"""

from typing import Final

from figures.inst_model_cables import ALPHA_CU_SHORT, MAX_TEMP, WIRES
from figures.inst_model_common import C_MAX, U0_SC, U_PHASE, ik_phase_neutral
from figures.inst_model_house import DESIGNED_CIRCUITS, DI_LENGTH, DI_SECTION
from figures.inst_model_supply import (
    FEEDER_LENGTH,
    SERVICE_LENGTH,
    SOURCE_LOOP,
    T_COLD,
    T_HOT,
    loop,
    z1_to_cpm,
)

X_KM: Final = 0.1                     # Ω/km por conductor
HOT: Final = {"DI": MAX_TEMP["XLPE"], "circuito": MAX_TEMP["PVC"]}
Z_CPM: Final = {"max": SOURCE_LOOP["max"] + loop(FEEDER_LENGTH, SERVICE_LENGTH, T_COLD),
                "min": SOURCE_LOOP["min"] + loop(FEEDER_LENGTH, SERVICE_LENGTH, T_HOT)}
SHOP_DI: Final = (25.0, 20.0)         # mm² y m, derivación individual del local (capítulo 19)

# Longitud máxima protegida, método de la Guía de la ITC-BT-22 (capítulo 16): la tensión en el
# origen cae al 80 % durante la falta y el cobre caliente conduce 56/1,5 m/(Ω·mm²).
ORIGIN_VOLTAGE: Final = 0.8
GAMMA_CU_HOT: Final = 56 / 1.5


def _copper_r(section: float, metres: float, theta: float) -> float:
    return WIRES[section].r20_ohm_km / 1000 * metres * (1 + ALPHA_CU_SHORT * (theta - 20))


def copper(section: float, metres: float, theta: float) -> complex:
    """Un conductor de cobre de `metres` metros a theta °C, en Ω."""
    return complex(_copper_r(section, metres, theta), X_KM / 1000 * metres)


def copper_loop(section: float, metres: float, theta: float) -> complex:
    """Fase + neutro de un tramo de cobre a theta °C, en Ω."""
    return complex(2 * _copper_r(section, metres, theta), 2 * X_KM / 1000 * metres)


def board_loop(case: str) -> complex:
    theta = T_COLD if case == "max" else HOT["DI"]
    return Z_CPM[case] + copper_loop(DI_SECTION, DI_LENGTH, theta)


def circuit_end(name: str, case: str, theta: float = HOT["circuito"]) -> float:
    """Icc fase-neutro al final de un circuito de la vivienda (A)."""
    circuit = DESIGNED_CIRCUITS[name]
    wire = copper_loop(circuit.section, circuit.length, T_COLD if case == "max" else theta)
    return ik_phase_neutral(board_loop(case) + wire, case)


def shop_board_ik3() -> float:
    """Cortocircuito trifásico máximo (A) en el cuadro general del local de referencia."""
    return C_MAX * U0_SC / abs(z1_to_cpm() + copper(*SHOP_DI, T_COLD))


def shop_board_ik1() -> float:
    """Cortocircuito fase-neutro máximo (A) en el cuadro general del local de referencia."""
    return ik_phase_neutral(Z_CPM["max"] + copper_loop(*SHOP_DI, T_COLD), "max")


def max_length(section: float, i_magnetic: float, m: float = 1.0) -> float:
    """Longitud máxima (m) protegida contra cortocircuitos con el umbral `i_magnetic` (A)."""
    return ORIGIN_VOLTAGE * U_PHASE * section * GAMMA_CU_HOT / (i_magnetic * (1 + m))


__all__ = ["GAMMA_CU_HOT", "HOT", "ORIGIN_VOLTAGE", "SHOP_DI", "X_KM", "Z_CPM", "board_loop",
           "circuit_end", "copper", "copper_loop", "max_length", "shop_board_ik1",
           "shop_board_ik3"]
