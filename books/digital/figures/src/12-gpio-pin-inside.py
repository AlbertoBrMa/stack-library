"""Capítulo 12: la lógica de un pin Pxn del ATmega328P, simplificada de la figura 14-2."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BG, INK, MUTE, PLAIN, Tone
from figures.svg import Point

OUT_Y = 140
IN_Y = 270
TAP_X = 470
PAD_X = 590
PULL_X = 400
DRIVER = (196, 250)  # x de la base y de la punta del excitador
SCHMITT = (432, 384)  # x de la base y de la punta del Schmitt (apunta a la izquierda)
HALF = 20


def triangle(d: BlockDiagram, base: float, tip: float, y: float) -> None:
    points: list[Point] = [(base, y - HALF), (tip, y), (base, y + HALF)]
    d.canvas.polygon(points, fill=BG, stroke=INK)


def hysteresis(d: BlockDiagram, x: float, y: float) -> None:
    """El símbolo de la histéresis, pequeño, dentro del triángulo del Schmitt."""
    w, h = 8, 6
    d.line((x - w, y + h), (x + 3, y + h), (x + 3, y - h), (x + w, y - h))
    d.line((x + w, y - h), (x - 3, y - h), (x - 3, y + h), (x - w, y + h))


def resistor(d: BlockDiagram, x: float, top: float, bottom: float) -> None:
    step = (bottom - top) / 6
    points = [(x, top)]
    for i in range(1, 6):
        points.append((x + (6 if i % 2 else -6), top + i * step))
    points.append((x, bottom))
    d.line(*points)


def output_side(d: BlockDiagram) -> None:
    ddr = d.box(20, 42, 96, 36, "DDxn", tone=ACCENT, mono=True)
    port = d.box(20, OUT_Y - 18, 96, 36, "PORTxn", tone=ACCENT, mono=True)
    d.arrow(port.right(), (DRIVER[0], OUT_Y))
    triangle(d, DRIVER[0], DRIVER[1], OUT_Y)
    middle = (DRIVER[0] + DRIVER[1]) / 2
    d.arrow(ddr.right(), (middle, ddr.right()[1]), (middle, OUT_Y - HALF / 2 - 1))
    d.label(124, 46, "1 = salida, 0 = alta impedancia", anchor="start")
    d.label(middle, OUT_Y + 34, "excitador", color=INK)
    d.label(middle, OUT_Y + 50, "triestado")
    d.line((DRIVER[1], OUT_Y), (PAD_X, OUT_Y))
    d.canvas.rect(PAD_X, OUT_Y - 8, 16, 16, tone=Tone(INK, INK), radius=2)
    d.label(PAD_X + 8, OUT_Y - 22, "patilla Pxn", color=INK, size=14, anchor="end")


def pull_up(d: BlockDiagram) -> None:
    d.canvas.circle(PULL_X, OUT_Y, 3.5, fill=INK)
    d.line((PULL_X, OUT_Y), (PULL_X, 112))
    resistor(d, PULL_X, 112, 72)
    d.line((PULL_X, 72), (PULL_X, 40))
    d.line((PULL_X - 12, 40), (PULL_X + 12, 40))
    d.label(PULL_X, 28, "VCC", color=INK, size=14)
    d.label(PULL_X + 14, 84, "R_pu de 20 a 50 kΩ", color=INK, anchor="start")
    d.label(PULL_X + 14, 100, "si DDxn = 0, PORTxn = 1", anchor="start")
    d.label(PULL_X + 14, 115, "y PUD = 0", anchor="start")


def input_side(d: BlockDiagram) -> None:
    d.canvas.circle(TAP_X, OUT_Y, 3.5, fill=INK)
    d.line((TAP_X, OUT_Y), (TAP_X, IN_Y), (SCHMITT[0], IN_Y))
    triangle(d, SCHMITT[0], SCHMITT[1], IN_Y)
    hysteresis(d, (SCHMITT[0] * 2 + SCHMITT[1]) / 3, IN_Y)
    d.label((SCHMITT[0] + SCHMITT[1]) / 2, IN_Y - 32, "Schmitt", color=INK)
    sleep_x = (SCHMITT[0] + SCHMITT[1]) / 2
    d.arrow((sleep_x, IN_Y + 44), (sleep_x, IN_Y + HALF / 2 + 1))
    d.label(sleep_x, IN_Y + 54, "SLEEP")
    latch = d.box(262, IN_Y - 18, 92, 36, "cerrojo", tone=PLAIN)
    flop = d.box(150, IN_Y - 18, 92, 36, "biestable", tone=PLAIN)
    d.canvas.rect(140, IN_Y - 30, 224, 60, tone=Tone("none", MUTE), dashed=True, width=1)
    d.label(252, IN_Y + 44, "sincronizador")
    pin = d.box(20, IN_Y - 18, 96, 36, "PINxn", tone=ACCENT, mono=True)
    d.arrow((SCHMITT[1], IN_Y), latch.right())
    d.arrow(latch.left(), flop.right())
    d.arrow(flop.left(), pin.right())


def protection(d: BlockDiagram) -> None:
    x = 540
    d.canvas.circle(x, OUT_Y, 3.5, fill=INK)
    d.line((x, OUT_Y), (x, 176))
    d.box(492, 176, 116, 50, "Diodos", ["a VCC y a masa"], tone=PLAIN)


def draw() -> str:
    d = BlockDiagram(624, 340)
    output_side(d)
    pull_up(d)
    input_side(d)
    protection(d)
    return d.svg()
