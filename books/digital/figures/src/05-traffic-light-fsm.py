"""Capítulo 5: la máquina de estados del paso de peatones con pulsador."""

from figures.digital_fsm import State, Transition, state_diagram
from figures.style import ACCENT, PLAIN, WARM

Y = 70


def draw() -> str:
    states = [
        State("VERDE", 90, Y, detail="verde / rojo", tone=ACCENT),
        State("AMBAR", 320, Y, detail="ámbar / rojo", tone=WARM),
        State("PEATONES", 550, Y, rx=68, detail="rojo / verde", tone=PLAIN),
    ]
    transitions = [
        Transition("VERDE", "AMBAR", "petición y t ≥ 3 s", label_dy=-16),
        Transition("AMBAR", "PEATONES", "t ≥ 1 s", label_dy=-16),
        Transition("PEATONES", "VERDE", "t ≥ 2 s\n(y se borra la petición)", bend=90),
    ]
    return state_diagram(
        640, 150, states, transitions, initial="VERDE", initial_from=(22, 16),
        notes=[((440, 18), "luces: coches / peatones")],
    )
