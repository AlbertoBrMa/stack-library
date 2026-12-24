"""Mapas de memoria: regiones apiladas con su dirección de inicio a la izquierda."""

from collections.abc import Sequence
from dataclasses import dataclass

from figures.style import FONT_SIZE, MUTE, PAD, PLAIN, SMALL_SIZE, Tone
from figures.svg import Canvas, TextStyle

ADDRESS_COLUMN = 110
NOTE_COLUMN = 190
REGION_WIDTH = 220


@dataclass(frozen=True)
class Region:
    """Una región; `start` es la dirección de su borde superior (las direcciones altas, arriba)."""

    label: str
    start: str
    height: float = 44
    detail: str = ""
    note: str = ""
    tone: Tone = PLAIN
    gap: bool = False


def memory_map(regions: Sequence[Region], *, end: str = "", title: str = "") -> str:
    """Regiones de arriba abajo; `end` es la dirección del borde inferior de la última."""
    has_notes = any(r.note for r in regions)
    top = PAD + (FONT_SIZE + PAD if title else 0)
    total = sum(r.height for r in regions)
    width = ADDRESS_COLUMN + REGION_WIDTH + (NOTE_COLUMN if has_notes else PAD)
    canvas = Canvas(width, top + total + PAD + SMALL_SIZE)
    if title:
        title_x = ADDRESS_COLUMN + REGION_WIDTH / 2
        canvas.text(title_x, PAD + FONT_SIZE / 2, title, TextStyle(weight="700"))
    address = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True, anchor="end")
    y: float = top
    for region in regions:
        draw_region(canvas, region, y)
        canvas.text(ADDRESS_COLUMN - 10, y, region.start, address)
        y += region.height
    if end:
        canvas.text(ADDRESS_COLUMN - 10, y, end, address)
    return canvas.render()


def draw_region(canvas: Canvas, region: Region, y: float) -> None:
    x = ADDRESS_COLUMN
    canvas.rect(x, y, REGION_WIDTH, region.height, tone=region.tone, radius=0, dashed=region.gap)
    mid = y + region.height / 2
    if region.detail:
        canvas.text(x + REGION_WIDTH / 2, mid - 8, region.label, TextStyle(color=region.tone.text))
        detail = TextStyle(size=SMALL_SIZE, color=MUTE)
        canvas.text(x + REGION_WIDTH / 2, mid + 9, region.detail, detail)
    else:
        canvas.text(x + REGION_WIDTH / 2, mid, region.label, TextStyle(color=region.tone.text))
    if region.note:
        note = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
        canvas.text(x + REGION_WIDTH + PAD, mid, region.note, note)
