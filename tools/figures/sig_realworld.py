"""El motor de la parte V de *Señales y control* y sus lazos, para dibujar sus respuestas.

Son las mismas cuentas que los bloques ```c de los capítulos 25 a 28 (el motor de referencia
promediado, la cascada de velocidad y corriente y el perfil trapezoidal), en Python y sin
dependencias, para que las figuras salgan de una simulación y no de una curva dibujada a mano;
la planta térmica y el PID están en `sig_plants`. `traces` coloca varias curvas con su rótulo
sobre un `Plot`.
"""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from figures.plot_axes import Plot
from figures.sig_plants import Pid, Series
from figures.svg import Canvas

# El motor de referencia (Potencia, capítulo 9), promediado: sin el rizado del PWM.
R_M, L_M, K_M, J_M = 4.33, 2.34e-3, 0.0218, 1.6e-6
TF_M, D_M = 2.5e-3, 1.4e-6
GEAR, EFF = 187.7, 0.72
COUNTS = 2000   # encoder de 500 líneas, contado por cuatro


@dataclass
class Motor:
    """Corriente (A), velocidad (rad/s) y ángulo (rad) del eje del motor."""

    i: float = 0.0
    w: float = 0.0
    theta: float = 0.0

    def advance(self, volts: float, seconds: float, load: float = 0.0, dt: float = 5e-6) -> None:
        """`load` es el par en el eje de salida de la reductora (N·m)."""
        for _ in range(round(seconds / dt)):
            friction = TF_M * math.tanh(self.w / 2) + D_M * self.w + load / (GEAR * EFF)
            self.i += (volts - R_M * self.i - K_M * self.w) / L_M * dt
            self.w += (K_M * self.i - friction) / J_M * dt
            self.theta += self.w * dt

    def counts(self) -> int:
        return math.floor(self.theta * COUNTS / (2 * math.pi))


V_SUPPLY = 12.0   # V, la fuente del puente H
I_LIMIT = 0.421   # A: el par máximo de la reductora, como `I_LIM` del capítulo 25
SPEED_PERIOD = 1e-3   # s, el lazo de velocidad
CURRENT_PERIOD = 1e-4   # s, el lazo de corriente
CURRENT_STEPS = round(SPEED_PERIOD / CURRENT_PERIOD)
SPEED_TI_FACTOR = 4.0   # Ti = 4/ωc: el cero del PI, dos octavas por debajo del cruce


@dataclass
class Cascade:
    """Velocidad (cada 1 ms) dentro de la que va la corriente (cada 0,1 ms), como `lazos.h`.

    Los dos PI se sintonizan por su ancho de banda: el de corriente cancela el polo eléctrico
    (Ti = L/R) y el de velocidad pone el cruce en `speed_bandwidth_hz`.
    """

    motor: Motor
    current_bandwidth_hz: float = 500.0
    speed_bandwidth_hz: float = 30.0
    limit: float = I_LIMIT
    last: int = 0
    speed_pi: Pid = field(init=False)
    current_pi: Pid = field(init=False)

    def __post_init__(self) -> None:
        wcw = 2 * math.pi * self.speed_bandwidth_hz
        self.speed_pi = Pid(J_M * wcw / K_M, SPEED_TI_FACTOR / wcw, ts=SPEED_PERIOD,
                            u_min=-self.limit, u_max=self.limit)
        wci = 2 * math.pi * self.current_bandwidth_hz
        self.current_pi = Pid(L_M * wci, L_M / R_M, ts=CURRENT_PERIOD,
                              u_min=-V_SUPPLY, u_max=V_SUPPLY)

    def millisecond(self, w_ref: float, i_ff: float = 0.0) -> float:
        """Un milisegundo de lazo; devuelve la velocidad medida por diferencias del encoder."""
        count = self.motor.counts()
        w_meas = (count - self.last) * 2 * math.pi / COUNTS / SPEED_PERIOD
        self.last = count
        i_ref = self.speed_pi.step(w_ref, w_meas, i_ff)
        for _ in range(CURRENT_STEPS):
            v = self.current_pi.step(i_ref, self.motor.i, K_M * w_meas)
            self.motor.advance(v, CURRENT_PERIOD)
        return w_meas


def trapezoid(distance: float, vmax: float, amax: float) -> Callable[[float], tuple[float, float]]:
    """Perfil trapezoidal (o triangular si no llega a vmax): t -> (posición, velocidad)."""
    ta = vmax / amax
    if amax * ta * ta > distance:
        ta = math.sqrt(distance / amax)
        vmax = amax * ta
    tc = (distance - amax * ta * ta) / vmax
    total = 2 * ta + tc

    def at(t: float) -> tuple[float, float]:
        if t <= 0:
            return 0.0, 0.0
        if t < ta:
            return 0.5 * amax * t * t, amax * t
        if t < ta + tc:
            return 0.5 * amax * ta * ta + vmax * (t - ta), vmax
        if t < total:
            rest = total - t
            return distance - 0.5 * amax * rest * rest, amax * rest
        return distance, 0.0

    return at


@dataclass(frozen=True)
class Trace:
    """Una curva con su color, su rótulo y dónde va el rótulo (en unidades de los datos)."""

    points: Sequence[tuple[float, float]]
    color: str
    label: str = ""
    at: tuple[float, float] = (0.0, 0.0)
    dashed: bool = False


def traces(c: Canvas, plot: Plot, items: Sequence[Trace]) -> None:
    """Dibuja las curvas y después sus rótulos, para que ninguna curva tape un rótulo."""
    for item in items:
        plot.curve(c, item.points, color=item.color, dashed=item.dashed)
    for item in items:
        if item.label:
            plot.label(c, item.at[0], item.at[1], item.label, item.color)


def decimate(points: Series, every: int) -> Series:
    """Uno de cada `every` puntos, y siempre el último: curvas más ligeras con el mismo trazo."""
    kept = points[::every]
    if points and kept[-1] != points[-1]:
        kept.append(points[-1])
    return kept


__all__ = [
    "COUNTS",
    "D_M",
    "GEAR",
    "J_M",
    "K_M",
    "TF_M",
    "Cascade",
    "Motor",
    "Series",
    "Trace",
    "decimate",
    "traces",
    "trapezoid",
]
