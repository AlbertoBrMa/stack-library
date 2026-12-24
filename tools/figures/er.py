"""Diagramas de bases de datos: tablas con sus columnas y relaciones entre ellas (estilo ER)."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from figures.style import ACCENT, BG, BLUE, INK, MUTE, PAD, SMALL_SIZE, STROKE, WARM, Tone
from figures.svg import Canvas, Point, TextStyle, num

type Side = Literal["left", "right"]

HEADER = 34
ROW = 26
BADGE_WIDTH = 24
CROW = 12
BAR_GAP = 6
LOOP = 30


@dataclass(frozen=True)
class Column:
    name: str
    type: str = ""
    pk: bool = False
    fk: bool = False


@dataclass(frozen=True)
class Table:
    name: str
    columns: Sequence[Column]
    x: float
    y: float
    width: float = 200

    @property
    def height(self) -> float:
        return HEADER + ROW * len(self.columns)

    def row_y(self, column: str) -> float:
        names = [c.name for c in self.columns]
        if column not in names:
            msg = f"la tabla «{self.name}» no tiene la columna «{column}»"
            raise ValueError(msg)
        return self.y + HEADER + ROW * names.index(column) + ROW / 2

    def anchor(self, column: str, side: Side) -> Point:
        return (self.x if side == "left" else self.x + self.width, self.row_y(column))


@dataclass(frozen=True)
class Relation:
    """De la columna con la clave foránea (lado «muchos») a la columna referenciada (lado «uno»)."""

    many: Table
    many_column: str
    one: Table
    one_column: str
    one_to_one: bool = False


def draw_badge(canvas: Canvas, x: float, y: float, text: str, tone: Tone) -> None:
    canvas.rect(x, y - 8, BADGE_WIDTH, 16, tone=tone, radius=3, width=1)
    canvas.text(x + BADGE_WIDTH / 2, y, text, TextStyle(size=9, weight="700", color=tone.stroke))


def draw_table(canvas: Canvas, table: Table) -> None:
    x, y, w = table.x, table.y, table.width
    canvas.rect(x, y, w, table.height, tone=Tone(BG, INK), radius=6)
    r = 6
    header = (
        f"M{num(x)} {num(y + HEADER)} V{num(y + r)} Q{num(x)} {num(y)} {num(x + r)} {num(y)}"
        f" H{num(x + w - r)} Q{num(x + w)} {num(y)} {num(x + w)} {num(y + r)} V{num(y + HEADER)} Z"
    )
    canvas.path(header, fill=ACCENT.fill, stroke=INK)
    canvas.text(x + w / 2, y + HEADER / 2, table.name, TextStyle(weight="700", mono=True))
    slots = max(int(c.pk) + int(c.fk) for c in table.columns)
    name_x = x + 8 + slots * (BADGE_WIDTH + 3) + (4 if slots else 0)
    for index, column in enumerate(table.columns):
        row_mid = y + HEADER + ROW * index + ROW / 2
        if index:
            canvas.line([(x, row_mid - ROW / 2), (x + w, row_mid - ROW / 2)], color=MUTE, width=0.5)
        badges = [("PK", ACCENT)] * column.pk + [("FK", WARM)] * column.fk
        for slot, (label, tone) in enumerate(badges):
            draw_badge(canvas, x + 8 + slot * (BADGE_WIDTH + 3), row_mid, label, tone)
        canvas.text(name_x, row_mid, column.name, TextStyle(anchor="start", mono=True))
        type_style = TextStyle(size=SMALL_SIZE, anchor="end", color=MUTE, mono=True)
        canvas.text(x + w - PAD, row_mid, column.type, type_style)


def sides(relation: Relation) -> tuple[Side, Side]:
    """Bordes por los que sale y entra la línea: los que se miran entre sí."""
    if relation.many.x + relation.many.width <= relation.one.x:
        return "right", "left"
    if relation.one.x + relation.one.width <= relation.many.x:
        return "left", "right"
    return "right", "right"


def end_marks(canvas: Canvas, point: Point, side: Side, *, many: bool) -> None:
    """Pata de gallo (muchos) o doble raya (uno) en el extremo de una relación."""
    x, y = point
    out = 1 if side == "right" else -1
    if many:
        tip_x = x + out * CROW
        canvas.line([(x, y - 7), (tip_x, y), (x, y + 7)], color=BLUE)
        canvas.line([(tip_x + out * 4, y - 7), (tip_x + out * 4, y + 7)], color=BLUE)
        return
    for gap in (BAR_GAP, BAR_GAP + 5):
        canvas.line([(x + out * gap, y - 7), (x + out * gap, y + 7)], color=BLUE)


def draw_relation(canvas: Canvas, relation: Relation) -> None:
    many_side, one_side = sides(relation)
    start = relation.many.anchor(relation.many_column, many_side)
    end = relation.one.anchor(relation.one_column, one_side)
    same_side = many_side == one_side
    elbow = max(start[0], end[0]) + LOOP if same_side else (start[0] + end[0]) / 2
    canvas.line([start, (elbow, start[1]), (elbow, end[1]), end], color=BLUE, width=STROKE)
    end_marks(canvas, start, many_side, many=not relation.one_to_one)
    end_marks(canvas, end, one_side, many=False)


def er_diagram(
    tables: Sequence[Table], relations: Sequence[Relation], *, width: float, height: float,
) -> str:
    canvas = Canvas(width, height)
    for relation in relations:
        draw_relation(canvas, relation)
    for table in tables:
        draw_table(canvas, table)
    return canvas.render()
