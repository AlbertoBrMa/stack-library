"""Capítulo 2: las modificaciones del REBT según el texto consolidado del BOE (línea de tiempo)."""

from figures.grid_oneline import NOTE
from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

X_LINE, X_YEAR, X_TEXT, ROW, TOP = 96.0, 80.0, 116.0, 40.0, 26.0
EVENTS = (
    ("2002", "Real Decreto 842/2002: texto original", "en vigor en 2003"),
    ("2004", "Sentencia del Tribunal Supremo", "anula un inciso de la ITC-BT-03"),
    ("2010", "Real Decreto 560/2010: declaración responsable",
     "artículos 18 a 22, ITC-BT-03 y 04"),
    ("2014", "Real Decreto 1053/2014: nueva ITC-BT-52",
     "cambia las ITC-BT-02, 04, 05, 10, 16 y 25"),
    ("2019", "Real Decreto 244/2019 (autoconsumo)", "ITC-BT-40"),
    ("2020", "Resolución que actualiza la ITC-BT-02",
     "y Real Decreto 542/2020 (artículo 14, ITC-BT-04 y 52)"),
    ("2021", "Real Decreto 298/2021", "ITC-BT-03"),
    ("2022", "Real Decreto 450/2022", "ITC-BT-52"),
    ("2023", "Real Decreto 145/2023", "artículo 25"),
    ("2025", "Resolución de 20 de marzo (ITC-BT-02)",
     "y Real Decreto 770/2025 (apéndice I.1 de la ITC-BT-03)"),
)
PENDING = ("en trámite", "proyecto de reforma TRIS 2025/0417/ES",
           "notificado en julio de 2025; sin publicar a 28/12/2026")


def draw() -> str:
    rows = len(EVENTS) + 1
    c = Canvas(560, TOP + ROW * (rows - 1) + 30)
    bottom = TOP + ROW * (len(EVENTS) - 1)
    c.line([(X_LINE, TOP), (X_LINE, bottom)], color=INK)
    c.line([(X_LINE, bottom), (X_LINE, bottom + ROW)], color=MUTE, dashed=True)
    year = TextStyle(size=SMALL_SIZE, anchor="end", weight="600")
    title = TextStyle(size=SMALL_SIZE, anchor="start", color=INK)
    detail = NOTE
    for k, (when, what, note) in enumerate((*EVENTS, PENDING)):
        y = TOP + k * ROW
        pending = k == len(EVENTS)
        if pending:
            c.circle(X_LINE, y, 5, fill=BG, stroke=MUTE)
        else:
            c.circle(X_LINE, y, 5, fill=BLUE)
        c.line([(X_LINE + 6, y), (X_TEXT - 6, y)], color=MUTE, width=THIN)
        c.text(X_YEAR, y, when, TextStyle(size=SMALL_SIZE, anchor="end", weight="600",
                                          color=MUTE) if pending else year)
        c.text(X_TEXT, y - 8, what, detail if pending else title)
        c.text(X_TEXT, y + 8, note, detail)
    return c.render()
