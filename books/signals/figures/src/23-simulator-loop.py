"""Capítulo 23: las piezas del simulador de lazos."""

from figures.sig_control import LoopLabels, Stage, feedback_loop
from figures.style import ACCENT, MUTED, WARM


def draw() -> str:
    return feedback_loop(
        Stage("PID", ["paso(r, y, dt) → u", "saturación u_min, u_max"], ACCENT),
        Stage("Serie", ["FuncionTransferencia", "y Retardo"], WARM),
        Stage("Medida", ["y del paso anterior", "(una muestra de retardo)"], MUTED),
        labels=LoopLabels(
            ref="r(t)",
            error="e",
            command="u",
            output="y",
            disturbance="d(t), en la entrada",
            measured="medida",
        ),
        disturbance=False,
    )
