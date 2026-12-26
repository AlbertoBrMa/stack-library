"""Capítulo 26: el método de reparación del proyecto final, en siete pasos."""

from figures.rel_repair import Loop, Step, procedure
from figures.style import ACCENT, WARM


def draw() -> str:
    steps = [
        Step("1. Recepción", ["identificación, síntoma literal,", "preguntas, reproducirlo"],
             note=["con el medidor USB en línea"]),
        Step("2. Inspección", ["la celda primero; luego conector,", "lengüetas, interruptor, LED"],
             note=["celda hinchada o dañada:", "se recicla, no se carga"], tone=WARM),
        Step("3. Medidas", ["sin alimentación primero,", "cada una con su valor esperado"]),
        Step("4. Hipótesis", ["lista con su estado y la medida", "que confirma o descarta"]),
        Step("5. Reparación", ["la causa, no el síntoma;", "sustitución con criterio"]),
        Step("6. Prueba", ["carga completa, autonomía,", "temperatura, síntoma original"]),
        Step("7. Informe", ["medidas, hipótesis, causa,", "piezas y prueba final"],
             note=["para el usuario y para", "quien lo vuelva a abrir"], tone=ACCENT),
    ]
    loops = [Loop(3, 2, "hace falta otra medida"), Loop(5, 3, "el síntoma sigue")]
    return procedure(steps, loops, box_w=260)
