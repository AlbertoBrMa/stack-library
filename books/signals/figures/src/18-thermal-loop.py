"""Capítulo 18: el lazo de realimentación de la planta térmica de referencia."""

from figures.sig_control import LoopLabels, Stage, feedback_loop
from figures.style import ACCENT, MUTED, WARM


def draw() -> str:
    return feedback_loop(
        Stage("Controlador", ["el ATmega"], ACCENT),
        Stage("Planta térmica", ["resistencia y disipador", "Rth 5 K/W, C 60 J/K"], WARM),
        Stage("Sensor", ["NTC y ADC, \N{GREEK SMALL LETTER TAU}s = 15 s"], MUTED),
        labels=LoopLabels(
            ref="consigna",
            error="e",
            command="P",
            output="T",
            disturbance="ambiente, corriente de aire",
            measured="T medida",
        ),
    )
