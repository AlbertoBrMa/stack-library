"""Capítulo 8: la red de referencia con el tipo de cada nudo."""

from figures.grid_oneline import GEN_RADIUS, bus, feeder, generator, load, transformer
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

NOTE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
TOP, GEN_BUS, NET_BUS, LOAD_BUS = 24.0, 90.0, 170.0, 320.0


def plant(c: Canvas, x: float, name: str, trafo: str, kind: str, data: str) -> None:
    """Generador encima de su barra de 20 kV y transformador hasta la de 220 kV."""
    generator(c, x, TOP, f"{name} · {kind}")
    c.text(x + GEN_RADIUS + 8, TOP + 2 * GEN_RADIUS + 4, data, NOTE)
    c.line([(x, TOP + 2 * GEN_RADIUS), (x, GEN_BUS)])
    bus(c, x - 30, x + 30, GEN_BUS)
    end = transformer(c, x, GEN_BUS, trafo)
    c.line([end, (x, NET_BUS)])


def draw() -> str:
    c = Canvas(680, 400)
    plant(c, 160, "G1", "T1", "referencia", "1,05 p.u., 0°")
    plant(c, 410, "G3", "T3", "PV", "150 MW, 1,04 p.u.")
    bus(c, 60, 190, NET_BUS, "N1 · PQ", accent=True)
    bus(c, 320, 450, NET_BUS, "N3 · PQ", accent=True)
    bus(c, 60, 190, LOAD_BUS, "N2 · PQ", accent=True)
    bus(c, 320, 450, LOAD_BUS, "N4 · PQ", accent=True)
    bus(c, 530, 650, LOAD_BUS, "N5 · PQ", accent=True)
    feeder(c, (115, NET_BUS), (115, LOAD_BUS), "L12")
    feeder(c, (190, NET_BUS), (320, NET_BUS))
    c.text(255, NET_BUS - 10, "L13", TextStyle(size=SMALL_SIZE))
    feeder(c, (190, LOAD_BUS), (320, LOAD_BUS))
    c.text(255, LOAD_BUS - 10, "L24", TextStyle(size=SMALL_SIZE))
    feeder(c, (375, NET_BUS), (375, LOAD_BUS), "L34")
    feeder(c, (445, NET_BUS), (595, LOAD_BUS), "L35")
    feeder(c, (450, LOAD_BUS), (530, LOAD_BUS))
    c.text(490, LOAD_BUS - 10, "L45", TextStyle(size=SMALL_SIZE))
    for x, name, data in ((150, "C2", "200 MW, 80 Mvar"), (400, "C4", "150 MW, 50 Mvar"),
                          (620, "C5", "100 MW, 40 Mvar")):
        load(c, x, LOAD_BUS, name)
        c.text(x, LOAD_BUS + 50, data, TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    return c.render()
