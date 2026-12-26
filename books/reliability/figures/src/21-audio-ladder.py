"""Capítulo 21: la escalera de diagnóstico de un aparato de audio."""

from figures.rel_families import Rung, diagnosis_ladder

RUNGS = [
    Rung("¿Falla un solo canal?", ["el otro canal es la referencia"],
         "Compara punto a punto", ["busca en lo que no comparten"], yes="sí"),
    Rung("¿Cambia al girar un mando?", ["volumen, tono, balance"],
         "Potenciómetro", ["sucio, gastado o con continua"], yes="sí"),
    Rung("¿Cambia al mover un cable?", ["doblando junto al conector"],
         "Un contacto", ["conector o cable: capítulo 22"], yes="sí"),
    Rung("¿Zumba a 50 o a 100 Hz?", ["osciloscopio o el oído"],
         "50 Hz: lazo de masa", ["100 Hz: rizado de la fuente"], yes="sí"),
    Rung("¿Faltan graves o hay recorte?", ["generador a 50 Hz y a 1 kHz"],
         "Acoplo seco o punto medio", ["condensador o polarización"], yes="sí"),
]


def draw() -> str:
    return diagnosis_ladder(
        "Suena mal, con ruido o no suena",
        ["escucha primero: el síntoma ya descarta media placa"],
        RUNGS,
        "Respuesta etapa a etapa",
        ["generador a la entrada, osciloscopio"],
    )
