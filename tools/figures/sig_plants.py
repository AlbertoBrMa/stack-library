"""La planta térmica de referencia de *Señales y control* y su PID, para las figuras.

Una sola planta (disipador y sensor, dos primeros órdenes; el NTC y el ADC del firmware) y un
solo PID con las opciones de los capítulos 20 a 27 (peso b, integral inicial, derivada filtrada
sobre la medida, anti-windup y saturación del actuador). `thermal_run` reproduce los lazos de la
parte IV (medida exacta, paso fino); `thermal_loop`, los de la parte V (medida con el ADC y el
PID muestreado con su periodo).
"""

import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Literal

T_AMB = 25.0
RTH = 5.0   # K/W, disipador al aire
CTH = 60.0   # J/K, masa térmica del disipador
TAU_S = 15.0   # s, constante de tiempo del sensor
P_HEATER = 12.0**2 / 10.0   # W, 12 V sobre la resistencia de 10 Ω
DUTY_LIMIT = 0.7   # el firmware no pasa del 70 % de ciclo de trabajo
P_LIMIT = DUTY_LIMIT * P_HEATER
DT = 0.05   # s, paso de integración de `Thermal.advance`

NTC_R25 = 10e3   # Ω a 25 °C
NTC_BETA = 3977.0   # K
T25_KELVIN = 298.15
KELVIN = 273.15
DIVIDER_R = 10e3   # Ω, la otra resistencia del divisor
ADC_STEPS = 1024
ADC_MAX = ADC_STEPS - 1

type Series = list[tuple[float, float]]
type Controller = Callable[[float, dict[str, float]], float]
type Sample = tuple[float, float, float, float]
type AntiWindup = Literal["ninguno", "pinza", "retrocalculo"]


def ntc_code(celsius: float) -> int:
    """Código del ADC de 10 bits con el NTC a esa temperatura."""
    r = NTC_R25 * math.exp(NTC_BETA * (1 / (celsius + KELVIN) - 1 / T25_KELVIN))
    return min(max(int(ADC_STEPS * DIVIDER_R / (DIVIDER_R + r)), 0), ADC_MAX)


def ntc_celsius(code: int) -> float:
    """La temperatura que calcula el firmware a partir del código del ADC."""
    # Con el código 0 el NTC parece abierto (resistencia infinita): se lee como el código 1, la
    # temperatura más baja que el divisor puede dar, en lugar de dividir por cero.
    r = DIVIDER_R * (float(ADC_STEPS) / max(code, 1) - 1)
    return 1 / (math.log(r / NTC_R25) / NTC_BETA + 1 / T25_KELVIN) - KELVIN


@dataclass
class Thermal:
    """Disipador (td) y sensor (ts) en °C; `extra` es una potencia que no da el calefactor."""

    td: float = T_AMB
    ts: float = T_AMB
    extra: float = 0.0
    ambient: float = T_AMB
    rth: float = RTH
    c: float = CTH
    tau_s: float = TAU_S

    def step(self, power: float, dt: float) -> None:
        """Un paso de Euler: primero el disipador y luego el sensor, que lo sigue."""
        total = power + self.extra
        self.td += dt * (total - (self.td - self.ambient) / self.rth) / self.c
        self.ts += dt * (self.td - self.ts) / self.tau_s

    def advance(self, power: float, seconds: float, dt: float = DT) -> None:
        for _ in range(round(seconds / dt)):
            self.step(power, dt)

    def adc(self) -> int:
        return ntc_code(self.ts)

    def measured(self) -> float:
        return ntc_celsius(self.adc())


@dataclass
class Pid:
    """PID de posición: derivada filtrada de la medida, peso b en la consigna, anti-windup.

    La salida se satura a [u_min, u_max]; `step` admite una prealimentación que se suma antes
    de saturar. Con `ti` infinito es un P (o un PD).
    """

    kp: float
    ti: float = math.inf
    td: float = 0.0
    ts: float = 1.0
    u_min: float = 0.0
    u_max: float = P_LIMIT
    n: float = 10.0
    b: float = 1.0
    i0: float = 0.0
    antiwindup: AntiWindup = "pinza"
    tt: float = 60.0
    i: float = field(init=False)
    d: float = field(init=False, default=0.0)
    y_prev: float | None = field(init=False, default=None)

    def __post_init__(self) -> None:
        self.i = self.i0

    def step(self, r: float, y: float, ff: float = 0.0) -> float:
        if self.td > 0 and self.y_prev is not None:
            tf = self.td / self.n
            self.d = tf / (tf + self.ts) * self.d - self.kp * self.td / (tf + self.ts) * (
                y - self.y_prev
            )
        self.y_prev = y
        v = self.kp * (self.b * r - y) + self.i + self.d + ff
        u = min(max(v, self.u_min), self.u_max)
        self.i += self._integral_step(r - y, v, u)
        return u

    def _integral_step(self, e: float, v: float, u: float) -> float:
        di = self.kp * self.ts / self.ti * e
        if self.antiwindup == "pinza" and v != u and (v > u) == (di > 0):
            return 0.0
        if self.antiwindup == "retrocalculo":
            di += self.ts / self.tt * (u - v)
        return di

    def controller(self, ref: Callable[[float], float]) -> Controller:
        """Una copia nueva (sin estado) como controlador de `thermal_run`, con su paso."""
        fresh: list[Pid] = []

        def control(y: float, mem: dict[str, float]) -> float:
            if not fresh:
                fresh.append(replace(self, ts=mem["dt"]))
            return fresh[0].step(ref(mem["t"]), y)

        return control


def thermal_run(
    control: Controller,
    plant: Thermal | None = None,
    *,
    t_end: float = 3000.0,
    dt: float = 0.1,
    change: tuple[float, float] | None = None,
    t0: float | None = None,
    p_max: float = P_LIMIT,
) -> list[Sample]:
    """Muestras (t, T del disipador, T medida, P), con la medida exacta del sensor.

    `change` = (instante, nueva Rth): a partir de ese instante, el disipador cambia.

    El controlador recibe la medida y una memoria propia, donde encuentra también el instante
    ("t") y el paso ("dt"); `t0` es la temperatura de partida, en régimen (si no, el ambiente).
    """
    q = replace(plant) if plant else Thermal()
    q.td = q.ts = q.ambient if t0 is None else t0
    memory: dict[str, float] = {"dt": dt}
    out: list[Sample] = []
    for n in range(round(t_end / dt)):
        memory["t"] = n * dt
        if change is not None and n * dt >= change[0]:
            q.rth = change[1]
        p = min(max(control(q.ts, memory), 0.0), p_max)
        q.step(p, dt)
        out.append(((n + 1) * dt, q.td, q.ts, p))
    return out


def thermal_loop(
    pid: Pid,
    setpoint: Callable[[float], float],
    seconds: float,
    plant: Thermal | None = None,
    disturb: Callable[[float, Thermal], None] | None = None,
) -> tuple[Series, Series, Series]:
    """Cierra el lazo cada `pid.ts` s; devuelve (t, sensor), (t, disipador) y (t, potencia)."""
    q = plant or Thermal()
    sensor, sink, power = [(0.0, q.ts)], [(0.0, q.td)], []
    t = 0.0
    while t < seconds - 1e-9:   # el margen evita un periodo de más por el error de redondeo
        if disturb is not None:
            disturb(t, q)
        u = pid.step(setpoint(t), q.measured())
        power += [(t, u), (t + pid.ts, u)]
        q.advance(u, pid.ts)
        t += pid.ts
        sensor.append((t, q.ts))
        sink.append((t, q.td))
    return sensor, sink, power


__all__ = [
    "ADC_MAX",
    "ADC_STEPS",
    "CTH",
    "P_HEATER",
    "P_LIMIT",
    "RTH",
    "TAU_S",
    "T_AMB",
    "AntiWindup",
    "Controller",
    "Pid",
    "Sample",
    "Series",
    "Thermal",
    "ntc_celsius",
    "ntc_code",
    "thermal_loop",
    "thermal_run",
]
