"""Capítulo 22: la escalera de diagnóstico de un falso contacto."""

from figures.rel_families import Rung, diagnosis_ladder

RUNGS = [
    Rung("¿Cambia al doblar o presionar?", ["multímetro en MIN/MAX mientras mueves"],
         "Localiza el punto", ["golpecitos y tramos sujetos"], yes="sí"),
    Rung("¿Cae tensión con la carga real?", ["milivoltios a cada lado del contacto"],
         "Resistencia de contacto", ["compárala con la hoja"], yes="sí"),
    Rung("¿Se calienta algún contacto?", ["tras unos minutos de carga"],
         "Contacto dañado", ["cambia las dos mitades"], yes="sí"),
    Rung("¿Falla con frío, calor o golpes?", ["aire frío o caliente y lupa"],
         "Soldadura agrietada", ["o un contacto que se dilata"], yes="sí"),
]


def draw() -> str:
    return diagnosis_ladder(
        "Falla a ratos o al moverlo",
        ["búscalo en las condiciones en que falla"],
        RUNGS,
        "No es un contacto",
        ["vuelve al método del capítulo 12"],
    )
