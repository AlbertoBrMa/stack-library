"""Capítulo 7: perfil de tensión de la CPM al final del C6 y del C7 de la vivienda."""

from figures.inst_model_cables import DROP_LIMIT
from figures.inst_model_common import U_PHASE
from figures.inst_model_house import DESIGNED_CIRCUITS, DI_LENGTH, DI_SECTION, circuit_drop, di_drop
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 400, 260, (0.0, 50.0), (94.0, 100.5))
    ax.frame(c, ticks(range(0, 51, 10), unit=" m"), ticks(range(94, 101), unit=" %"),
             "distancia desde la caja de protección y medida",
             f"tensión (% de {decimal(U_PHASE)} V)")
    at_board = 100 - di_drop()
    ax.curve(c, [(0, 100), (DI_LENGTH, at_board)], color=INK)
    c.circle(*ax.px(DI_LENGTH, at_board), 3, fill=INK)
    ax.label(c, 2, 100.3, f"derivación {decimal(DI_SECTION)} mm²", INK)
    ax.label(c, 17, 99.4, "cuadro", INK)
    for name, color in (("C7", BLUE), ("C6", YEL)):
        circuit = DESIGNED_CIRCUITS[name]
        length = circuit.length
        end = at_board - circuit_drop(name)
        ax.curve(c, [(DI_LENGTH, at_board), (DI_LENGTH + length, end)], color=color)
        c.circle(*ax.px(DI_LENGTH + length, end), 3.5, fill=color)
        ax.note(c, DI_LENGTH + length + 0.8, end,
                f"{name} ({decimal(circuit.section)} mm²): {decimal(round(end, 1), 1)} %",
                color=color)
    di_limit, total = DROP_LIMIT["DI"], DROP_LIMIT["DI"] + DROP_LIMIT["circuito"]
    for value, text in ((100 - di_limit, f"límite de la derivación: {decimal(di_limit)} %"),
                        (100 - total, f"límite total: {decimal(total)} %")):
        c.line([ax.px(0, value), ax.px(50, value)], color=MUTE, width=THIN, dashed=True)
        ax.note(c, 0.5, value - 0.18, text, color=MUTE)
    circuit_limit = at_board - DROP_LIMIT["circuito"]
    c.line([ax.px(DI_LENGTH, circuit_limit), ax.px(50, circuit_limit)], color=MUTE, width=THIN,
           dashed=True)
    ax.note(c, DI_LENGTH + 0.5, circuit_limit + 0.18,
            f"{decimal(DROP_LIMIT['circuito'])} % desde el cuadro", color=MUTE)
    return c.render()
