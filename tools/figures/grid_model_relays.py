"""Curvas de tiempo inverso y ajustes de los relés del alimentador (capítulos 17 a 19).

Las constantes de las curvas son las de la IEC 60255-151 (tabla de curvas de tiempo dependiente
de tipo A, B y C): t = TMS · k / ((I/Is)^alpha - 1). Los ajustes de R0, R1 y R2 son los del
alimentador de referencia del capítulo 17; las figuras sacan de aquí curvas y rótulos.
"""

import math
from typing import Final, NamedTuple

from figures.plot_axes import decimal


class IecCurve(NamedTuple):
    """Constantes k (s) y alpha de una curva de tiempo inverso de la IEC 60255-151."""

    k: float
    alpha: float


CURVES: Final = {
    "NI": IecCurve(0.14, 0.02),          # normal inversa (tipo A)
    "VI": IecCurve(13.5, 1.0),           # muy inversa (tipo B)
    "EI": IecCurve(80.0, 2.0),           # extremadamente inversa (tipo C)
}


class CurveError(ValueError):
    def __init__(self, curve: str) -> None:
        super().__init__(f"curva desconocida: {curve!r} (usa NI, VI o EI)")


def iec_time(multiple: float, tms: float, curve: str = "NI") -> float:
    """Tiempo de disparo (s) a `multiple` veces la corriente de arranque; inf si no arranca."""
    if curve not in CURVES:
        raise CurveError(curve)
    k, alpha = CURVES[curve]
    if multiple <= 1:
        return math.inf
    return float(tms * k / (math.pow(multiple, alpha) - 1))


class Relay(NamedTuple):
    """Ajuste de un relé de sobrecorriente: arranque y TMS de su 51 y, si lo tiene, su 50."""

    name: str
    pickup_ka: float
    tms: float
    instantaneous_ka: float | None = None
    curve: str = "NI"

    def inverse_time(self, current_ka: float) -> float:
        """Tiempo de disparo (s) del 51 solo, con `current_ka` kA de falta."""
        return iec_time(current_ka / self.pickup_ka, self.tms, self.curve)

    def time(self, current_ka: float) -> float:
        """Tiempo de disparo (s) del relé, con el 50 si lo tiene y la corriente lo alcanza."""
        if self.instantaneous_ka is not None and current_ka >= self.instantaneous_ka:
            return INSTANTANEOUS_S
        return self.inverse_time(current_ka)

    @property
    def settings(self) -> str:
        """Ajustes del 51 como en el texto: «360 A, TMS 0,14»."""
        return f"{self.pickup_ka * 1000:.0f} A, TMS {decimal(self.tms)}"

    @property
    def label(self) -> str:
        """Rótulo «R1: 360 A, TMS 0,14»."""
        return f"{self.name}: {self.settings}"

    @property
    def curve_label(self) -> str:
        """Rótulo «curva de R1: NI, 360 A, TMS 0,14»."""
        return f"curva de {self.name}: {self.curve}, {self.settings}"

    def instantaneous_label(self, prefix: str = "50") -> str:
        """Rótulo «50: 3,94 kA» del instantáneo, con otro prefijo si se da (vacío si no tiene)."""
        if self.instantaneous_ka is None:
            return ""
        return f"{prefix}: {decimal(self.instantaneous_ka, 2)} kA"


INSTANTANEOUS_S: Final = 0.05            # tiempo de disparo del 50, con su interruptor
R0: Final = Relay("R0", 1.400, 0.11)
R1_INSTANTANEOUS_KA: Final = 3.940
R1: Final = Relay("R1", 0.360, 0.14, instantaneous_ka=R1_INSTANTANEOUS_KA)
R2: Final = Relay("R2", 0.200, 0.05)
FEEDER_RELAYS: Final = (R2, R1, R0)

__all__ = [
    "CURVES", "FEEDER_RELAYS", "INSTANTANEOUS_S", "R0", "R1", "R1_INSTANTANEOUS_KA", "R2",
    "CurveError", "IecCurve", "Relay", "iec_time"
]
