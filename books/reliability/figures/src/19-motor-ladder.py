"""Capítulo 19: la escalera de diagnóstico de un motor de continua con escobillas."""

from figures.rel_families import Rung, diagnosis_ladder

RUNGS = [
    Rung("¿Le llega la tensión prevista?", ["en bornes, con el motor conectado"],
         "Driver o alimentación", ["puente H y fusible"], yes="no", next="sí"),
    Rung("¿Corriente en vacío alta?", ["motor suelto, a su tensión nominal"],
         "Rozamiento alto", ["casquillos o rodamientos secos"]),
    Rung("¿La resistencia salta al girar?", ["óhmetro, sin alimentar"],
         "Rotor o escobillas", ["bobina abierta o en corto"]),
    Rung("¿Da poca tensión como generador?", ["a una velocidad conocida"],
         "Imanes debilitados", ["menos k: más rpm, más corriente"]),
    Rung("¿Mucha corriente solo con carga?", ["y el motor suelto está bien"],
         "Carga o reductora duras", ["guías, engranajes, suciedad"]),
]


def draw() -> str:
    return diagnosis_ladder(
        "No tiene fuerza, hace ruido o se para",
        ["primero lo que le llega; después el motor suelto; por último, la carga"],
        RUNGS,
        "Motor sano: revisa el control",
        ["y su medida de corriente"],
    )
