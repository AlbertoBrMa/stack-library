"""Capítulo 24: el procedimiento para elegir el sustituto de un componente."""

from figures.rel_repair import Loop, Step, procedure
from figures.style import ACCENT, WARM


def draw() -> str:
    steps = [
        Step("1. Qué hace aquí", ["función y punto de trabajo real"],
             note=["tensiones, corrientes, frecuencia", "y temperatura del sitio"]),
        Step("2. Hoja del original", ["parámetros que importan", "con sus condiciones de prueba"]),
        Step("3. Máximos absolutos", ["del candidato contra el peor caso", "con derating"],
             note=["una criba: si no pasa,", "no se mira nada más"], tone=WARM),
        Step("4. Rendimiento garantizado", ["mínimos y máximos, no típicos"]),
        Step("5. Lo que hace de más", ["menos ESR, menos umbral,", "flancos más rápidos"],
             note=["el «mejor» que rompe", "el circuito"]),
        Step("6. Lo mecánico", ["huella, altura, disipador"]),
        Step("7. Prueba e informe", ["carga máxima y mínima, escalón,", "frío y calor"],
             note=["qué se puso y por qué"], tone=ACCENT),
    ]
    loops = [Loop(2, 1, "otro candidato"), Loop(6, 3, "falla la prueba")]
    return procedure(steps, loops, box_w=260)
