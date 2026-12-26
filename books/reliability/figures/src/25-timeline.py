"""Capítulo 25: fechas de aplicación de la normativa del capítulo, de 2016 a 2027."""

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL, YEL_BG
from figures.svg import Canvas, TextStyle

EVENTOS = [
    ("20-04-2016", "baja tensión 2014/35/UE y CEM 2014/30/UE", False),
    ("13-06-2016", "equipos radioeléctricos 2014/53/UE", False),
    ("22-07-2019", "RoHS: cuatro ftalatos (Directiva Delegada 2015/863)", False),
    ("18-02-2024", "reglamento de baterías 2023/1542: aplicación general", False),
    ("13-12-2024", "seguridad general de los productos 2023/988", False),
    ("28-12-2024", "USB tipo C en móviles y otros equipos pequeños (2022/2380)", False),
    ("20-06-2025", "móviles y tabletas: piezas 7 años y baterías de 800 ciclos (2023/1670)", True),
    ("28-04-2026", "USB tipo C en ordenadores portátiles", False),
    ("31-07-2026", "derecho a reparar, Directiva 2024/1799", True),
    ("18-02-2027", "baterías portátiles sustituibles por el usuario (art. 11 de 2023/1542)", True),
    ("31-07-2027", "plataforma europea de reparación (interfaz de la Comisión)", True),
]
ROW = 30.0


def draw() -> str:
    top = 40.0
    c = Canvas(680, top + ROW * len(EVENTOS) + 20)
    c.text(30, 18, "Fecha", TextStyle(anchor="start", weight="600"))
    c.text(170, 18, "Qué empieza a aplicarse", TextStyle(anchor="start", weight="600"))
    line_x = 130.0
    c.line([(line_x, top), (line_x, top + ROW * (len(EVENTOS) - 1) + 10)], color=MUTE)
    for k, (fecha, texto, reparar) in enumerate(EVENTOS):
        y = top + ROW * k + 5
        fill, stroke = (YEL_BG, YEL) if reparar else (BLUE_BG, BLUE)
        c.circle(line_x, y, 6, fill=fill, stroke=stroke)
        c.text(30, y, fecha, TextStyle(anchor="start", size=SMALL_SIZE, mono=True))
        c.text(150, y, texto, TextStyle(anchor="start", size=SMALL_SIZE, color=INK))
    leyenda = top + ROW * len(EVENTOS)
    c.circle(160, leyenda, 6, fill=BLUE_BG, stroke=BLUE)
    c.text(172, leyenda, "marcado CE, sustancias, seguridad",
           TextStyle(anchor="start", size=SMALL_SIZE))
    c.circle(420, leyenda, 6, fill=YEL_BG, stroke=YEL)
    c.text(432, leyenda, "reparación y piezas", TextStyle(anchor="start", size=SMALL_SIZE))
    return c.render()
