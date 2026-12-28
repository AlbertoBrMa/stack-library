"""Capítulo 19: lo que hace el firmware del relé con cada muestra."""

import itertools

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTED, PLAIN, WARM

W, H, GAP = 132.0, 52.0, 23.0
X0 = 28.0
ROW_A, ROW_B, ROW_C = 62.0, 160.0, 300.0


def col(k: int) -> float:
    return X0 + k * (W + GAP)


def draw() -> str:
    d = BlockDiagram(640, 380)
    d.group(12, 14, 616, 246, "interrupción del Timer1: cada 1 ms (16 000 ciclos)", tone=MUTED)
    a = [
        d.box(col(0), ROW_A, W, H, "muestra x", ["ADC o tabla del seno"]),
        d.box(col(1), ROW_A, W, H, "ventana", ["circular, 20 muestras"]),
        d.box(col(2), ROW_A, W, H, "DFT de un ciclo", ["re, im: Q15 → Q4"], tone=ACCENT),
        d.box(col(3), ROW_A, W, H, "raíz entera", ["I eficaz en Q4"], tone=ACCENT),
    ]
    b = [
        d.box(col(0), ROW_B, W, H, "disparo", ["PB0 a 1; evento"], tone=WARM),
        d.box(col(1), ROW_B, W, H, "integrador", ["dispara a TMS·100·2²⁰"]),
        d.box(col(2), ROW_B, W, H, "M = I/Is en Q8", ["tabla e interpolación"]),
        d.box(col(3), ROW_B, W, H, "¿I ≥ I50?", ["instantáneo (50)"]),
    ]
    for left, right in itertools.pairwise(a):
        d.arrow(left.right(), right.left())
    d.arrow(a[3].bottom(), b[3].top())
    for right, left in zip(b[:0:-1], b[-2::-1], strict=True):
        d.arrow(right.left(), left.right())
    d.label(b[3].x - GAP / 2, ROW_B - 8, "no")
    d.label(b[1].x - GAP / 2, ROW_B - 8, "51")
    low = ROW_B + H + 22
    d.arrow(b[3].bottom(), (b[3].bottom()[0], low), (b[0].bottom()[0], low), b[0].bottom())
    d.label((b[0].bottom()[0] + b[3].bottom()[0]) / 2, low - 9, "sí: disparo instantáneo")
    main = d.box(col(0), ROW_C, 2 * W + GAP, H, "bucle principal",
                 ["recoge evento y muestra (volatile)"], tone=PLAIN)
    uart = d.box(col(2), ROW_C, 2 * W + GAP, H, "UART, 9600 baudios",
                 ["«3031 A: arranque 3 ms, 51 a 458 ms»"], tone=PLAIN)
    d.arrow(b[0].bottom(0.3), (b[0].bottom(0.3)[0], ROW_C), dashed=True)
    d.arrow(main.right(), uart.left())
    return d.svg()
