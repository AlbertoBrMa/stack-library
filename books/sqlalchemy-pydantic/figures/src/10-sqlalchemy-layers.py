"""Capítulo 10: las dos mitades de SQLAlchemy (ORM encima de Core) y el driver DBAPI debajo."""

from collections.abc import Sequence

from figures.blocks import BlockDiagram, Box
from figures.style import ACCENT, BLUE, FONT_SIZE, PAD, PLAIN, WARM, Tone

X = 10
WIDTH = 560
LINE = 22


def layer(d: BlockDiagram, y: float, name: str, lines: Sequence[str], tone: Tone) -> Box:
    """Grupo con su nombre arriba y una línea de contenido por fila."""
    height = 2 * PAD + FONT_SIZE + 12 + LINE * len(lines)
    box = d.group(X, y, WIDTH - 2 * X, height, name, tone=tone)
    for row, line in enumerate(lines):
        d.label(X + PAD, y + PAD + FONT_SIZE + 14 + LINE * row + LINE / 2, line,
                anchor="start", color=tone.text, size=FONT_SIZE)
    return box


def link(d: BlockDiagram, upper: Box, lower_y: float, label: str) -> None:
    start = upper.bottom()
    d.arrow(start, (start[0], lower_y), color=BLUE)
    d.label(start[0] + 10, (start[1] + lower_y) / 2, label, anchor="start", color=BLUE,
            mono=label.startswith("cursor"))


def draw() -> str:
    d = BlockDiagram(WIDTH, 470)
    orm = layer(d, 10, "ORM", [
        "Session (unidad de trabajo, mapa de identidad) · mapper",
        "DeclarativeBase / Mapped / relationship · carga de relaciones",
    ], ACCENT)
    core_y = orm.y + orm.h + 46
    link(d, orm, core_y, "genera sentencias Core y las ejecuta")
    core = layer(d, core_y, "Core", [
        "Lenguaje de expresiones SQL: select(), insert(), text(), tstring()",
        "Metadatos y tipos: MetaData, Table, Column, TypeEngine",
        "Engine · Connection · Pool · Result",
        "Dialecto: compilador SQL, tipos, aislamiento, errores",
    ], PLAIN)
    driver_y = core.y + core.h + 46
    link(d, core, driver_y, "cursor.execute(sql, parámetros)")
    driver = d.box(WIDTH / 2 - 150, driver_y, 300, 48, "Driver DBAPI",
                   ["sqlite3, psycopg…"], tone=WARM)
    d.canvas.height = driver.y + driver.h + 10
    return d.svg()
