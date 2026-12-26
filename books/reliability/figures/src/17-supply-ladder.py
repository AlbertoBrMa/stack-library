"""Capítulo 17: la escalera de diagnóstico de una fuente de alimentación."""

from figures.rel_families import Rung, diagnosis_ladder

RUNGS = [
    Rung("¿Llega tensión a la entrada?", ["multímetro en el conector, con carga"],
         "La avería está antes", ["adaptador, cable o fusible"], yes="no", next="sí"),
    Rung("¿La salida en vacío es correcta?", ["multímetro, sin la carga"],
         "Regulador, diodo o MOSFET", ["o un corto: fuente con límite"], yes="no",
         next="sí"),
    Rung("¿Cae con la carga real?", ["multímetro, con el aparato conectado"],
         "Límite de corriente o térmico", ["o una entrada que se hunde"], yes="sí"),
    Rung("¿Rizado u oscilación?", ["osciloscopio en alterna, 20 MHz"],
         "ESR del condensador de salida", ["o un lazo sin margen"], yes="sí"),
    Rung("¿Se corta y vuelve?", ["osciloscopio en continua, 10 ms/div"],
         "Milisegundos: hipo", ["segundos: protección térmica"], yes="sí"),
]


def draw() -> str:
    return diagnosis_ladder(
        "El aparato falla y se sospecha de la alimentación",
        ["mide en este orden: de lo más barato a lo más fino"],
        RUNGS,
        "Fuente sana: mira la carga",
        ["vuelve al método del capítulo 12"],
    )
