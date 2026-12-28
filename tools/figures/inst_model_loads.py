"""Datos y modelos de los receptores de *Instalaciones eléctricas* (capítulos 20 y 21).

Única fuente de los números de las figuras de esos capítulos:

- el motor de referencia (`mach_induction.InductionMotor`) con el ventilador del capítulo 14 de
  *Máquinas*, su corriente de placa y la trayectoria corriente-tiempo de su arranque directo;
- un relé térmico de clase 10 ilustrativo, con el modelo térmico de primer orden de la
  IEC 60255-149 ajustado para disparar en 7 s con 7,2 veces su ajuste;
- la corriente de un grupo de 50 bombillas LED sin PFC (puente de diodos y condensador), el
  equivalente agrupado de la netlist del capítulo 21, integrado con Euler: da 9,50 A eficaces y
  34,1 A de pico por fase, frente a 9,45 y 33,8 A de ngspice;
- los triángulos de potencias del local a mediodía, sin batería y con 10 kvar.
"""

import math
from dataclasses import dataclass
from typing import Final

from figures.inst_model_common import F_HZ, U_PHASE
from figures.mach_induction import InductionMotor

MOTOR: Final = InductionMotor()
# La corriente de placa no sale del circuito equivalente: la de *Máquinas* (capítulo 27) suma las
# pérdidas en el hierro, que el modelo no tiene. El arranque, en cambio, es el del modelo.
I_NAMEPLATE: Final = 7.46        # A, placa del motor de referencia
I_START: Final = abs(MOTOR.currents(1.0)[0])   # A, arranque directo (46,3 A)
GUARD_MAGNETIC: Final = 138.0    # A, magnético del guardamotor de 6-10 A del capítulo 20
FAN_TORQUE: Final = 26.0         # N·m del ventilador a 1450 rpm (capítulo 14 de Máquinas)
FAN_RPM: Final = 1450.0
INERTIA: Final = 0.212           # kg·m², rotor más ventilador
START_STEP: Final = 1e-3         # s, paso de la integración del arranque
START_END: Final = 1.5           # s simulados
NO_TRIP: Final = 1.05            # múltiplo del ajuste que el relé aguanta siempre
CLASS10_MULTIPLE: Final = 7.2
CLASS10_TIME: Final = 7.0        # s, dentro de la banda de 4 a 10 s de la clase 10

LED_PEAK_V: Final = U_PHASE * math.sqrt(2)
LED_FREQ: Final = F_HZ
LED_LAMPS: Final = 50
LED_LAMP_R: Final = 2.0                     # Ω en serie dentro de cada bombilla
LED_SOURCE_R: Final = 0.1                   # Ω de la red hasta el cuadro
LED_NEUTRAL_R: Final = 0.1                  # Ω del neutro
LED_R: Final = LED_LAMP_R / LED_LAMPS + LED_SOURCE_R + LED_NEUTRAL_R
LED_C: Final = LED_LAMPS * 47e-6            # F, condensadores en paralelo
LED_LOAD: Final = 4.7e3 / LED_LAMPS         # Ω, cargas en paralelo
LED_DIODES_V: Final = 1.8                   # V, dos diodos del puente conduciendo
LED_STEP: Final = 5e-6                      # s
LED_SETTLE: Final = 0.5                     # s antes del ciclo que se devuelve
LED_START_V: Final = 300.0                  # V iniciales del condensador

NOON_P: Final = 36.0             # kW del local a mediodía (capítulo 21)
NOON_Q: Final = 16.5             # kvar inductivos
BANK_Q: Final = 10.0             # kvar de la batería entera


def fan_torque(w: float) -> float:
    """Par del ventilador, cuadrático con la velocidad (rad/s)."""
    return FAN_TORQUE * (w / (FAN_RPM * math.pi / 30)) ** 2


def start_trajectory() -> list[tuple[float, float]]:
    """(corriente eficaz en A, tiempo en s) del arranque directo con el ventilador."""
    w, t, points = 0.0, 0.0, []
    while t < START_END:
        s = max(1 - w / MOTOR.w_sync, 1e-4)
        points.append((abs(MOTOR.currents(s)[0]), t))
        w += (MOTOR.torque(s) - fan_torque(w)) / INERTIA * START_STEP
        t += START_STEP
    return points


@dataclass(frozen=True)
class ThermalRelay:
    """Relé térmico de modelo exponencial: t = τ·ln(k² / (k² - 1,05²)), k en veces el ajuste."""

    setting: float = I_NAMEPLATE

    @property
    def tau(self) -> float:
        k2 = CLASS10_MULTIPLE**2
        return CLASS10_TIME / math.log(k2 / (k2 - NO_TRIP**2))

    def trip_time(self, current: float) -> float:
        k2 = (current / self.setting) ** 2
        if k2 <= NO_TRIP**2:
            return math.inf
        return self.tau * math.log(k2 / (k2 - NO_TRIP**2))


def led_cycle() -> list[tuple[float, float]]:
    """Un ciclo en régimen de la corriente de fase de un grupo LED: (tiempo en ms, corriente en A).

    El tiempo empieza en un paso por cero ascendente de la tensión de la fase.
    """
    per = round(1 / LED_FREQ / LED_STEP)
    vc = LED_START_V
    cycle: list[tuple[float, float]] = []
    for k in range(round(LED_SETTLE / LED_STEP) + per):
        v = LED_PEAK_V * math.sin(2 * math.pi * LED_FREQ * k * LED_STEP)
        i = max(0.0, (abs(v) - vc - LED_DIODES_V) / LED_R)
        vc += LED_STEP * (i - vc / LED_LOAD) / LED_C
        if k >= round(LED_SETTLE / LED_STEP):
            cycle.append((len(cycle) * LED_STEP * 1e3, math.copysign(i, v)))
    return cycle


def shifted(cycle: list[tuple[float, float]], fraction: float) -> list[tuple[float, float]]:
    """El mismo ciclo retrasado `fraction` de periodo (1/3 para la fase b, 2/3 para la c)."""
    n = len(cycle)
    lag = round(fraction * n)
    return [(t, cycle[(k - lag) % n][1]) for k, (t, _) in enumerate(cycle)]


def rms(values: list[float]) -> float:
    return math.sqrt(sum(v * v for v in values) / len(values))


__all__ = [
    "BANK_Q", "FAN_TORQUE", "GUARD_MAGNETIC", "INERTIA", "I_NAMEPLATE", "I_START", "MOTOR",
    "NOON_P", "NOON_Q", "NO_TRIP", "ThermalRelay", "fan_torque", "led_cycle", "rms", "shifted",
    "start_trajectory",
]
