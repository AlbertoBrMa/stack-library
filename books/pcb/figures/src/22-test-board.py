"""Capítulo 22: la placa de prueba del DRC de juguete, con un error de cada tipo señalado."""

from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

S = 24.0            # px por mm
OX, OY = 20.0, 34.0  # origen de la placa en la figura
W, H = 25.0, 15.0
COLOR = {"F.Cu": YEL, "B.Cu": BLUE}

# Los mismos datos que PLACA en el capítulo: (red, capa, ancho, puntos).
TRACKS: list[tuple[str, str, float, list[tuple[float, float]]]] = [
    ("VCC", "F.Cu", 0.5, [(1.2, 4), (8, 4)]),
    ("SIG", "F.Cu", 0.5, [(15.62, 4), (20, 4)]),
    ("SIG", "F.Cu", 0.2, [(20, 4), (20, 6)]),
    ("VCC", "F.Cu", 0.5, [(8, 4), (8, 12), (21.65, 12), (21.65, 10)]),
    ("GND", "F.Cu", 0.5, [(1.2, 6.54), (5, 9)]),
    ("GND", "B.Cu", 0.5, [(5, 9), (18.5, 9), (18.5, 10)]),
    ("GND", "F.Cu", 0.5, [(18.5, 10), (20, 10)]),
    ("SIG", "B.Cu", 0.5, [(15.62, 4), (15.62, 9.5)]),
]
# (referencia, x, y, ancho, alto, redondo, taladro)
PADS: list[tuple[str, float, float, float, float, bool, float]] = [
    ("J1-1", 1.2, 4, 1.7, 1.7, False, 1.0),
    ("J1-2", 1.2, 6.54, 1.7, 1.7, True, 1.0),
    ("R1-1", 8, 4, 1.6, 1.6, True, 0.8),
    ("R1-2", 15.62, 4, 1.6, 1.6, True, 0.8),
    ("U1-1", 20, 6, 0.6, 1.5, False, 0.0),
    ("U1-2", 20.8, 6, 0.6, 1.5, False, 0.0),
    ("C1-1", 20, 10, 0.8, 0.95, False, 0.0),
    ("C1-2", 21.65, 10, 0.8, 0.95, False, 0.0),
]
VIAS = [(5, 9, 0.8, 0.4), (18.5, 10, 0.5, 0.25)]
# (número, x, y en mm del error; x, y de la etiqueta; texto)
ERRORS = [
    (1, 0.2, 5.27, 3.4, 1.4, "borde: 0,35 mm"),
    (2, 20.0, 5.0, 22.3, 2.6, "pista de 0,2 mm"),
    (3, 20.4, 6.0, 23.6, 6.0, "0,2 mm entre pads"),
    (4, 18.5, 10.0, 16.0, 11.0, "vía: anillo y taladro"),
    (5, 15.62, 9.0, 12.8, 7.6, "cortocircuito en B.Cu"),
    (6, 20.8, 6.75, 23.6, 8.2, "U1-2 sin conectar"),
]
LABEL = TextStyle(size=SMALL_SIZE, color=INK)
NOTE = TextStyle(size=SMALL_SIZE, color=INK, anchor="start")


def p(x: float, y: float) -> tuple[float, float]:
    return (OX + x * S, OY + y * S)


def draw() -> str:
    c = Canvas(OX * 2 + W * S, OY + H * S + 44)
    c.rect(OX, OY, W * S, H * S, tone=Tone(BG, INK), radius=0, width=THIN)
    for layer in ("B.Cu", "F.Cu"):
        for _net, lay, width, pts in TRACKS:
            if lay == layer:
                c.line([p(*q) for q in pts], color=COLOR[lay], width=width * S)
    for _ref, x, y, w, h, rnd, drill in PADS:
        if rnd:
            c.circle(*p(x, y), w / 2 * S, fill=YEL)
        else:
            c.rect(OX + (x - w / 2) * S, OY + (y - h / 2) * S, w * S, h * S,
                   tone=Tone(YEL, YEL), radius=1, width=0)
        if drill:
            c.circle(*p(x, y), drill / 2 * S, fill=BG)
    for x, y, d, t in VIAS:
        c.circle(*p(x, y), d / 2 * S, fill=MUTE)
        c.circle(*p(x, y), t / 2 * S, fill=BG)
    names = {"J1-1": (1.2, 2.4), "J1-2": (1.2, 8.2), "U1-2": (22.0, 4.6), "R1-1": (8, 2.6),
             "R1-2": (15.62, 2.6), "U1-1": (19.0, 7.4), "C1-1": (20, 8.9), "C1-2": (22.6, 10.9)}
    for ref, (x, y) in names.items():
        c.text(*p(x, y), ref, LABEL)
    for n, x, y, lx, ly, text in ERRORS:
        c.circle(*p(x, y), 9, fill="none", stroke=INK)
        c.line([p(x, y), p(lx, ly)], color=MUTE, width=THIN)
        c.circle(*p(lx, ly), 9, fill=INK)
        c.text(*p(lx, ly), str(n), TextStyle(size=SMALL_SIZE, color=BG, weight="600"))
        c.text(OX + 4 + (n - 1) % 3 * 200, OY + H * S + 16 + (n - 1) // 3 * 18,
               f"{n}: {text}", NOTE)
    c.text(OX, OY - 16, "cara superior (F.Cu)", TextStyle(size=SMALL_SIZE, color=YEL,
                                                          anchor="start"))
    c.text(OX + 170, OY - 16, "cara inferior (B.Cu)", TextStyle(size=SMALL_SIZE, color=BLUE,
                                                                anchor="start"))
    c.text(OX + 340, OY - 16, "vías en gris", TextStyle(size=SMALL_SIZE, color=MUTE,
                                                       anchor="start"))
    return c.render()
