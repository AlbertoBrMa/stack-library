"""Capítulo 23: los ganchos de netfilter en el recorrido de un paquete IPv4."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, INK, PLAIN, WARM

LX, RX, W, H, ROW = 40, 270, 150, 40, 64


def y(row: int) -> float:
    return 34 + row * ROW


def draw() -> str:
    d = BlockDiagram(RX + W + 30, y(3) + H + 56)
    d.label(LX + W / 2, 12, "entra", color=INK, size=14)
    pre = d.box(LX, y(0), W, H, "PREROUTING", tone=ACCENT, mono=True)
    ask = d.box(LX, y(1), W, H, "¿es para mí?", tone=WARM)
    fwd = d.box(LX, y(2), W, H, "FORWARD", tone=ACCENT, mono=True)
    post = d.box(LX, y(3), W, H, "POSTROUTING", tone=ACCENT, mono=True)
    inp = d.box(RX, y(1), W, H, "INPUT", tone=ACCENT, mono=True)
    proc = d.box(RX, y(2), W, H, "proceso local", tone=PLAIN)
    out = d.box(RX, y(3), W, H, "OUTPUT", tone=ACCENT, mono=True)
    d.arrow((LX + W / 2, 22), pre.top())
    d.arrow(pre.bottom(), ask.top())
    d.arrow(ask.right(), inp.left())
    d.label((ask.right()[0] + inp.left()[0]) / 2, ask.right()[1] - 10, "sí")
    d.arrow(ask.bottom(), fwd.top())
    d.label(ask.bottom()[0] + 10, (ask.bottom()[1] + fwd.top()[1]) / 2, "no", anchor="start")
    d.arrow(fwd.bottom(), post.top())
    d.arrow(inp.bottom(), proc.top())
    d.arrow(proc.bottom(), out.top())
    d.arrow(out.left(), post.right())
    d.arrow(post.bottom(), (post.bottom()[0], post.bottom()[1] + 30))
    d.label(post.bottom()[0], post.bottom()[1] + 40, "sale", color=INK, size=14)
    return d.svg()
