"""Capítulo 24: característica de una fuente con límite de corriente y dos cargas."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

V_SET, I_LIM = 5.0, 100.0            # V y mA
# Carga, rótulo y dónde va el rótulo (mA, V; ancla).
LOADS = ((200.0, "placa sana, 200 Ω", (29.0, 4.55, "start")),
         (0.1, "cortocircuito, 0,1 Ω", (96.0, 0.35, "end")))
I_MAX_BOARD = 51.0


def draw() -> str:
    c = Canvas(640, 360)
    plot = Plot(70, 40, 520, 250, (0.0, 120.0), (0.0, 6.0))
    x_ticks = ticks(range(0, 121, 20))
    y_ticks = ticks(range(7))
    plot.frame(c, x_ticks, y_ticks, "corriente (mA)", "tensión en la placa (V)",
               y_label_at=(0, -14))
    plot.curve(c, [(0, V_SET), (I_LIM, V_SET), (I_LIM, 0)], color=BLUE)
    c.text(plot.x(70), plot.y(5.35), "tensión constante (CV)", TextStyle(size=SMALL_SIZE,
                                                                        color=BLUE))
    c.text(plot.x(I_LIM) + 8, plot.y(2.6), "corriente", TextStyle(anchor="start",
                                                                   size=SMALL_SIZE, color=BLUE))
    c.text(plot.x(I_LIM) + 8, plot.y(2.2), "constante (CC)", TextStyle(
        anchor="start", size=SMALL_SIZE, color=BLUE))
    for r, name, (lx, ly, anchor) in LOADS:
        end_i = min(120.0, 6.0 / r * 1e3)
        plot.curve(c, [(0, 0), (end_i, end_i * r / 1e3)], color=INK, dashed=True)
        i_op = min(V_SET / r * 1e3, I_LIM)
        c.circle(*plot.px(i_op, i_op * r / 1e3), 5, fill=YEL)
        c.text(plot.x(lx), plot.y(ly), name, TextStyle(anchor=anchor, size=SMALL_SIZE, color=INK))
    c.line([plot.px(I_MAX_BOARD, 0), plot.px(I_MAX_BOARD, 3.4)], color=MUTE, dashed=True)
    c.text(plot.x(I_MAX_BOARD) + 6, plot.y(3.6), "51 mA: máximo estimado", TextStyle(
        anchor="start", size=SMALL_SIZE, color=MUTE))
    return c.render()
