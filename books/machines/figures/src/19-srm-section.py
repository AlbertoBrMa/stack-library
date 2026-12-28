"""Capítulo 19: corte de un motor de reluctancia conmutada 6/4 con la fase A alineada."""

from figures.mach_sync import Section, salient_section
from figures.style import MUTE
from figures.svg import Canvas, TextStyle


def draw() -> str:
    c = Canvas(360, 360)
    salient_section(c, (180, 172), 150, Section(6, 4), 0, ["A", "B", "C"])
    c.text(180, 345, "estátor: 6 polos (3 fases); rotor: 4 polos",
           TextStyle(size=12, color=MUTE))
    return c.render()
