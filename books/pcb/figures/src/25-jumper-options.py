"""Capítulo 25: cuatro formas de dejar un tramo de pista que se puede abrir."""

from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

W, PANEL_H = 640, 150
TRACK = 6.0
PART = Tone(BG, INK)
COPPER = Tone(YEL, YEL)
TITLE = TextStyle(anchor="start", weight="600")
NOTE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
SMALL = TextStyle(size=SMALL_SIZE)


def tracks(c: Canvas, y: float, left: float, right: float) -> None:
    c.line([(40, y), (left, y)], color=YEL, width=TRACK)
    c.line([(right, y), (300, y)], color=YEL, width=TRACK)


def panel(c: Canvas, top: float, title: str, notes: tuple[str, ...]) -> float:
    c.text(20, top + 18, title, TITLE)
    for i, note in enumerate(notes):
        c.text(330, top + 52 + 20 * i, note, NOTE)
    return top + 80


def zero_ohm(c: Canvas, top: float) -> None:
    y = panel(c, top, "Resistencia de 0 Ω (0603 u 0805)",
              ("se monta con la máquina, como las demás", "abrir: desoldarla; < 50 mΩ cerrada",
               "admite 1 o 2 A según el tamaño"))
    tracks(c, y, 140, 200)
    c.rect(132, y - 14, 20, 28, tone=COPPER, radius=2)
    c.rect(188, y - 14, 20, 28, tone=COPPER, radius=2)
    c.rect(146, y - 9, 48, 18, tone=PART, radius=2)
    c.text(170, y, "0", SMALL)


def solder_jumper(c: Canvas, top: float) -> None:
    y = panel(c, top, "Puente de soldadura (dos medias almohadillas)",
              ("sin componente: se cierra con una gota de estaño",
               "o viene cerrado con una pista fina que se corta",
               "pensado para cambiarlo una vez, no cada día"))
    tracks(c, y, 140, 200)
    c.rect(132, y - 14, 34, 28, tone=COPPER, radius=6)
    c.rect(174, y - 14, 34, 28, tone=COPPER, radius=6)
    c.text(170, y + 30, "abierto", TextStyle(size=SMALL_SIZE, color=MUTE))


def header(c: Canvas, top: float) -> None:
    y = panel(c, top, "Tira de dos pines con puente (JP1 de la báscula)",
              ("se abre y se cierra con los dedos", "cerrado: inyecta una señal de prueba",
               "o, abierto, deja meter un amperímetro"))
    tracks(c, y, 138, 202)
    for x in (150, 190):
        c.circle(x, y, 13, fill=YEL)
        c.circle(x, y, 4, fill=BG)
    c.rect(136, y - 20, 68, 40, tone=Tone("none", BLUE), radius=4, width=THIN * 2)
    c.text(170, y - 30, "puente extraíble", TextStyle(size=SMALL_SIZE, color=BLUE))


def ammeter(c: Canvas, top: float) -> None:
    y = panel(c, top, "Medir corriente: abrir el tramo y meter el amperímetro",
              ("el amperímetro tiene su propia caída de tensión",
               "la placa funciona con menos tensión mientras mides",
               "vuelve a cerrar el tramo antes de calibrar"))
    tracks(c, y, 140, 200)
    for x in (150, 190):
        c.circle(x, y, 13, fill=YEL)
    c.line([(150, y), (150, y - 34), (154, y - 34)], color=BLUE, width=THIN * 2)
    c.line([(190, y), (190, y - 34), (186, y - 34)], color=BLUE, width=THIN * 2)
    c.circle(170, y - 34, 16, fill=BG, stroke=BLUE)
    c.text(170, y - 34, "A", TextStyle(size=SMALL_SIZE, weight="600", color=BLUE))


def draw() -> str:
    c = Canvas(W, 4 * PANEL_H)
    for i, fn in enumerate((zero_ohm, solder_jumper, header, ammeter)):
        top = i * PANEL_H
        if i:
            c.line([(20, top), (W - 20, top)], color=MUTE, width=THIN, dashed=True)
        fn(c, top)
    return c.render()
