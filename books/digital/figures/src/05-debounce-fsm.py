"""Capítulo 5: la máquina de estados del antirrebote por software (cinco lecturas seguidas)."""

from figures.digital_fsm import State, Transition, state_diagram
from figures.style import ACCENT, WARM

LEFT, RIGHT = 100, 460
TOP, BOTTOM = 60, 250
RX = 80


def draw() -> str:
    states = [
        State("SUELTO", LEFT, TOP, rx=RX, tone=ACCENT),
        State("QUIZA_PULSADO", RIGHT, TOP, rx=RX, tone=WARM),
        State("PULSADO", RIGHT, BOTTOM, rx=RX, tone=ACCENT),
        State("QUIZA_SUELTO", LEFT, BOTTOM, rx=RX, tone=WARM),
    ]
    transitions = [
        Transition("SUELTO", "QUIZA_PULSADO", "lee pulsado: cuenta = 1", bend=40, label_dy=-14),
        Transition("QUIZA_PULSADO", "SUELTO", "lee suelto: era un rebote", bend=40, label_dy=14),
        Transition(
            "QUIZA_PULSADO", "PULSADO", "5 lecturas pulsado:\navisa (pulsación)", label_dx=-74,
        ),
        Transition("PULSADO", "QUIZA_SUELTO", "lee suelto: cuenta = 1", bend=40, label_dy=14),
        Transition("QUIZA_SUELTO", "PULSADO", "lee pulsado: era un rebote", bend=40, label_dy=-14),
        Transition("QUIZA_SUELTO", "SUELTO", "5 lecturas\nsuelto", label_dx=48),
    ]
    return state_diagram(
        560, 316, states, transitions, initial="SUELTO", initial_from=(LEFT - 40, TOP - 44 + 4),
    )
