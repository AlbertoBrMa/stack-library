"""La vivienda de referencia de *Instalaciones eléctricas y protecciones*: cuadro y circuitos.

Única fuente de sus datos para las figuras: los diez circuitos de la ITC-BT-25 (tabla 1) con sus
automáticos, secciones mínimas y longitudes (capítulos 4 y 7), los diferenciales, la derivación
individual (RZ1-K 2x16 mm², 20 m) y la caja de protección y medida. Las caídas de tensión se
calculan con la In de cada automático y cos φ = 1.

El capítulo 4 dibuja el cuadro con las secciones mínimas de la ITC-BT-25; el 7 sube el C7 a 4 mm²
porque con 2,5 mm² y 30 m solo cumpliría la caída compensando, y por seis milésimas. Desde el
capítulo 7, todas las cuentas usan `DESIGNED_CIRCUITS`, con el C7 ya cambiado.

La instalación final del capítulo 27 (con fotovoltaica y recarga) sube el IGA a 63 A, los
fusibles de la caja a 100 A y reparte los circuitos en cinco diferenciales.
"""

from dataclasses import dataclass, replace
from typing import Final

from figures.inst_model_cables import GAMMA_90, RESISTIVITY, drop_mono_pct
from figures.inst_model_common import U_PHASE


@dataclass(frozen=True)
class Circuit:
    """Circuito de la vivienda (ITC-BT-25, tabla 1)."""

    name: str
    use: str
    breaker: int        # A
    section: float      # mm²
    length: float       # m


HOUSE_CIRCUITS: Final = (
    Circuit("C1", "iluminación", 10, 1.5, 22.0),
    Circuit("C2", "tomas", 16, 2.5, 24.0),
    Circuit("C3", "cocina y horno", 25, 6.0, 12.0),
    Circuit("C4", "lavadora y lavavajillas", 20, 4.0, 16.0),
    Circuit("C5", "baños y cocina", 16, 2.5, 18.0),
    Circuit("C6", "iluminación 2", 10, 1.5, 28.0),
    Circuit("C7", "tomas 2", 16, 2.5, 30.0),
    Circuit("C8", "bomba de calor", 25, 6.0, 24.0),
    Circuit("C9", "aire acondicionado", 25, 6.0, 30.0),
    Circuit("C10", "secadora", 16, 2.5, 12.0),
)
UPGRADES: Final = {"C7": 4.0}       # mm², la sección que elige el capítulo 7
DESIGNED_CIRCUITS: Final = {
    c.name: replace(c, section=UPGRADES.get(c.name, c.section)) for c in HOUSE_CIRCUITS
}
CIRCUITS_PER_RCD: Final = 5
HOUSE_IGA: Final = 40                # A
HOUSE_POWER: Final = HOUSE_IGA * U_PHASE   # W, potencia contratada
RCD_SENSITIVITY_MA: Final = 30
CPM_FUSE: Final = 63                 # A, fusibles de la caja de protección y medida (NRZ103)
DI_SECTION: Final = 16.0             # mm²
DI_LENGTH: Final = 20.0              # m
DI_CURRENT: Final = float(HOUSE_IGA)

FINAL_IGA: Final = 63                # A (capítulo 27)
FINAL_CPM_FUSE: Final = 100          # A
FINAL_RCD_GROUPS: Final = (("C1", "C3"), ("C4", "C6"), ("C8", "C10"), ("C2", "C7"), ("C5", "C9"))


def rcd_groups() -> list[tuple[Circuit, ...]]:
    """Los circuitos de cada diferencial del cuadro básico, en orden."""
    return [HOUSE_CIRCUITS[k:k + CIRCUITS_PER_RCD]
            for k in range(0, len(HOUSE_CIRCUITS), CIRCUITS_PER_RCD)]


def circuit_drop(name: str) -> float:
    """Caída (%) de un circuito de la vivienda con la In de su automático, a 70 °C."""
    circuit = DESIGNED_CIRCUITS[name]
    return drop_mono_pct(circuit.breaker, circuit.length, circuit.section, RESISTIVITY["Cu"][1])


def di_drop() -> float:
    """Caída (%) de la derivación individual por el método simplificado (XLPE, 90 °C)."""
    return drop_mono_pct(DI_CURRENT, DI_LENGTH, DI_SECTION, 1 / GAMMA_90)


__all__ = [
    "CIRCUITS_PER_RCD", "CPM_FUSE", "DESIGNED_CIRCUITS", "DI_CURRENT", "DI_LENGTH", "DI_SECTION",
    "FINAL_CPM_FUSE", "FINAL_IGA", "FINAL_RCD_GROUPS", "HOUSE_CIRCUITS", "HOUSE_IGA",
    "HOUSE_POWER", "RCD_SENSITIVITY_MA", "UPGRADES", "Circuit", "circuit_drop", "di_drop",
    "rcd_groups",
]
