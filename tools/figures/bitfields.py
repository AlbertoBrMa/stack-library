"""Campos de bits: registros, formatos de instrucción y cabeceras de protocolos."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from figures.style import FONT_SIZE, MUTE, PLAIN, SMALL_SIZE, THIN, Tone
from figures.svg import Canvas, TextStyle

type Numbering = Literal["msb", "offset"]

MARGIN = 8
RULER = 22
NOTE_ROW = 56
PLAIN_ROW = 40
TICK = 5
OFFSET_COLUMN = 40
# Con bits más estrechos que esto, los números de la regla van en letra más pequeña.
NARROW_BIT = 16
TINY_SIZE = 10


@dataclass(frozen=True)
class Field:
    name: str
    bits: int
    note: str = ""
    tone: Tone = PLAIN
    variable: bool = False


@dataclass(frozen=True)
class Placed:
    field: Field
    row: int
    start: int
    rows: int


def place(fields: Sequence[Field], row_bits: int) -> list[Placed]:
    """Reparte los campos en filas; un campo de varias filas tiene que ocuparlas enteras."""
    placed: list[Placed] = []
    position = 0
    for item in fields:
        row, start = divmod(position, row_bits)
        whole_rows = item.bits % row_bits == 0 and start == 0
        if not whole_rows and start + item.bits > row_bits:
            msg = f"el campo «{item.name}» cruza el final de la fila de {row_bits} bits"
            raise ValueError(msg)
        rows = item.bits // row_bits if whole_rows else 1
        placed.append(Placed(item, row, start, rows))
        position += item.bits
    if position % row_bits:
        msg = f"los campos suman {position} bits, que no es un múltiplo de {row_bits}"
        raise ValueError(msg)
    return placed


@dataclass(frozen=True)
class Grid:
    left: float
    top: float
    bit: float
    row: float
    row_bits: int

    def x(self, bit: int) -> float:
        return self.left + bit * self.bit

    def y(self, row: int) -> float:
        return self.top + row * self.row


def draw_field(canvas: Canvas, grid: Grid, item: Placed, *, mono: bool) -> None:
    x, y = grid.x(item.start), grid.y(item.row)
    width = (item.field.bits if item.rows == 1 else grid.row_bits) * grid.bit
    height = item.rows * grid.row
    canvas.rect(x, y, width, height, tone=item.field.tone, radius=0, dashed=item.field.variable)
    name_y = y + height / 2 - (SMALL_SIZE / 2 + 2 if item.field.note else 0)
    name_style = TextStyle(mono=mono, color=item.field.tone.text)
    canvas.text(x + width / 2, name_y, item.field.name, name_style)
    if item.field.note:
        note_y = name_y + FONT_SIZE / 2 + SMALL_SIZE / 2 + 4
        canvas.text(x + width / 2, note_y, item.field.note, TextStyle(size=SMALL_SIZE, color=MUTE))
    for bit in range(1, item.field.bits if item.rows == 1 else 0):
        tick_x = grid.x(item.start + bit)
        canvas.line([(tick_x, y), (tick_x, y + TICK)], color=MUTE, width=THIN)


def ruler_labels(placed: Sequence[Placed], numbering: Numbering, row_bits: int) -> dict[int, str]:
    """Posición (en bits desde la izquierda) y texto de cada número de la regla superior."""
    if numbering == "offset":
        return {bit: str(bit) for bit in range(row_bits)}
    labels: dict[int, str] = {}
    for item in placed:
        if item.row == 0:
            labels[item.start] = str(row_bits - 1 - item.start)
            last = item.start + item.field.bits - 1
            labels[last] = str(row_bits - 1 - last)
    return labels


def bitfield(
    fields: Sequence[Field], *, row_bits: int = 16, bit_width: float = 34,
    numbering: Numbering = "msb", mono: bool = True, byte_offsets: bool = False,
) -> str:
    """Campos de bits en filas. `msb`: bits numerados como en un registro (el más alto a la
    izquierda, números en los bordes de cada campo); `offset`: 0, 1, 2… como en los RFC."""
    placed = place(fields, row_bits)
    rows = max(p.row + p.rows for p in placed)
    row_height = NOTE_ROW if any(f.note for f in fields) else PLAIN_ROW
    left = MARGIN + (OFFSET_COLUMN if byte_offsets else 0)
    grid = Grid(left, MARGIN + RULER, bit_width, row_height, row_bits)
    canvas = Canvas(left + row_bits * bit_width + MARGIN, grid.y(rows) + MARGIN)
    ruler_size = SMALL_SIZE if bit_width >= NARROW_BIT else TINY_SIZE
    ruler = TextStyle(size=ruler_size, color=MUTE, mono=True)
    for bit, text in ruler_labels(placed, numbering, row_bits).items():
        canvas.text(grid.x(bit) + bit_width / 2, MARGIN + RULER / 2, text, ruler)
    for item in placed:
        draw_field(canvas, grid, item, mono=mono)
    if byte_offsets:
        offset_style = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True, anchor="end")
        for row in range(rows):
            offset = str(row * row_bits // 8)
            canvas.text(left - MARGIN, grid.y(row) + row_height / 2, offset, offset_style)
    return canvas.render()
