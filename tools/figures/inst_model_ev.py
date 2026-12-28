"""Modelos del capítulo 23 de *Instalaciones eléctricas*: control piloto y gestión dinámica.

Los mismos números que los bloques del capítulo: el divisor del piloto (nota de aplicación de
Typhoon HIL, 2,7 kΩ y 1,3 kΩ con 1 kΩ en la estación), el ciclo de trabajo (Imax = 0,6·D) y una
noche de enero con el perfil sintético de la vivienda y un coche de 30 kWh.
"""

from dataclasses import dataclass
from typing import Final

from figures.inst_model_common import U_PHASE

R_STATION: Final = 1000.0
R_CONNECTED: Final = 2700.0
R_CHARGE: Final = 1300.0
CP_VOLTS: Final = 12.0
CP_PERIOD_MS: Final = 1.0          # 1 kHz
CP_STATE_MS: Final = 2.0           # lo que dura cada estado en `cp_wave`
AMPS_PER_PERCENT: Final = 0.6      # IEC 61851-1: Imax = 0,6 A por cada % de ciclo (10 a 85 %)
NIGHT_START_H: Final = 18.0
NIGHT_HOURS: Final = 14


def cp_level(state: str) -> float:
    """Semiciclo positivo del piloto en el estado A, B o C."""
    if state == "A":
        return CP_VOLTS
    r = R_CONNECTED if state == "B" else R_CONNECTED * R_CHARGE / (R_CONNECTED + R_CHARGE)
    return CP_VOLTS * r / (R_STATION + r)


def duty_for(current: float) -> float:
    return current / AMPS_PER_PERCENT


def cp_wave(states: tuple[str, ...], duty: float) -> list[tuple[float, float]]:
    """[(t en ms, V)]: 2 ms de cada estado; en A, continua; en B y C, onda de 1 kHz."""
    points: list[tuple[float, float]] = []
    on = CP_PERIOD_MS * duty / 100
    for n, state in enumerate(states):
        start = CP_STATE_MS * n
        high = cp_level(state)
        if state == "A":
            points += [(start, high), (start + CP_STATE_MS, high)]
            continue
        for k in range(round(CP_STATE_MS / CP_PERIOD_MS)):
            t = start + k * CP_PERIOD_MS
            points += [(t, high), (t + on, high), (t + on, -CP_VOLTS),
                       (t + CP_PERIOD_MS, -CP_VOLTS)]
    return points


# (desde, hasta, kW) de cada consumo de la noche; las horas pasan de 24 (6:00 = 30)
BASE_KW: Final = 0.35
LOADS: Final = (
    (18.0, 23.0, 2.6),     # bomba de calor
    (30.0, 32.0, 2.6),     # bomba de calor de la mañana
    (20.0, 20.75, 3.0),    # horno
    (20.75, 21.5, 2.0),    # placa de inducción
    (22.0, 23.5, 1.9),     # lavavajillas
)


def house_january(h: float) -> float:
    """Consumo de la vivienda en kW una noche de enero; h de 18 a 32 (= 8:00)."""
    return BASE_KW + sum(kw for start, end, kw in LOADS if start <= h < end)


@dataclass(frozen=True)
class Night:
    """Minuto a minuto: hora, corriente de la casa y del coche (A)."""

    hours: tuple[float, ...]
    house: tuple[float, ...]
    car: tuple[float, ...]

    @property
    def peak(self) -> float:
        return max(h + c for h, c in zip(self.house, self.car, strict=True))

    @property
    def end(self) -> float:
        return max(t for t, c in zip(self.hours, self.car, strict=True) if c > 0)


def night(limit: float | None = None, arrival: float = 19.0, energy: float = 30.0,
          i_max: float = 32.0, i_min: float = 6.0, margin: float = 1.0) -> Night:
    hours, house, car = [], [], []
    delivered = 0.0
    for minute in range(NIGHT_HOURS * 60):
        h = NIGHT_START_H + minute / 60
        i_house = house_january(h) * 1000 / U_PHASE
        i_car = 0.0
        if h >= arrival and delivered < energy:
            i_car = i_max if limit is None else min(i_max, limit - margin - i_house)
            if i_car < i_min:
                i_car = 0.0
        delivered += i_car * U_PHASE / 1000 / 60
        hours.append(h)
        house.append(i_house)
        car.append(i_car)
    return Night(tuple(hours), tuple(house), tuple(car))


__all__ = ["AMPS_PER_PERCENT", "Night", "cp_level", "cp_wave", "duty_for", "house_january", "night"]
