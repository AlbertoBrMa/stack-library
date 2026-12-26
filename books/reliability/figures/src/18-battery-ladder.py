"""Capítulo 18: la escalera de diagnóstico de un aparato de batería."""

from figures.rel_families import Rung, diagnosis_ladder

RUNGS = [
    Rung("¿Hinchada, caliente o dañada?", ["mirar y tocar, sin cargarla"],
         "Bornes tapados y a reciclar", ["no se carga ni se prueba"]),
    Rung("¿0 V en los bornes del pack?", ["la protección ha cortado"],
         "Mide cada celda", ["¿la recupera la precarga?"]),
    Rung("¿Cae mucho con un escalón?", ["a cuatro hilos, en la celda"],
         "Resistencia alta", ["celda vieja o contacto malo"]),
    Rung("¿Celdas en serie desiguales?", ["conector de balanceo, con carga"],
         "Celda débil", ["o un paralelo desconectado"]),
    Rung("¿El cargador corta o no acaba?", ["corriente y tensión en la celda"],
         "Consumo o resistencia", ["entre cargador y celda"]),
]


def draw() -> str:
    return diagnosis_ladder(
        "Dura poco, no carga o parece muerta",
        ["primero lo peligroso o engañoso; después, las medidas"],
        RUNGS,
        "Batería sana: mira el consumo",
        ["del aparato, con un amperímetro"],
    )
