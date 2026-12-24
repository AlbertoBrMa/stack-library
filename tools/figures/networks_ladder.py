"""Diagramas de escalera para protocolos de red: participantes, mensajes en filas, estados al
lado de cada línea de vida y separadores («a partir de aquí, todo cifrado»).

A diferencia de `sequence`, cada fila puede llevar notas junto a los participantes de los
extremos (los estados de TCP, las llamadas al sistema) y los mensajes pueden ir en los dos
sentidos o destacados.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from figures.style import (
    ACCENT,
    BG,
    BLUE,
    FONT_SIZE,
    INK,
    MUTE,
    PAD,
    SMALL_SIZE,
    Tone,
    text_width,
)
from figures.svg import Canvas, TextStyle

ROW = 34
DETAIL_ROW = 16
HEAD_HEIGHT = 36
HEAD_DETAIL_HEIGHT = 50
NOTE_GAP = 10
LABEL_LIFT = 10
DETAIL_DROP = 12
BACK_PAD = 3


@dataclass(frozen=True)
class Actor:
    name: str
    detail: str = ""


@dataclass(frozen=True)
class Note:
    text: str
    mono: bool = True


@dataclass(frozen=True)
class Arrow:
    """Mensaje de `source` a `target`, con su nombre encima y, opcionalmente, un detalle debajo
    (varias líneas separadas por saltos de línea)."""

    source: str
    target: str
    label: str
    detail: str = ""
    both: bool = False
    dashed: bool = False
    highlight: bool = False
    mono: bool = True
    small: bool = False


@dataclass(frozen=True)
class Step:
    """Una fila: un mensaje, notas junto a las líneas de vida, o un separador."""

    arrow: Arrow | None = None
    notes: Mapping[str, str | Note] = field(default_factory=dict)
    divider: str = ""

    @property
    def height(self) -> float:
        lines = self.arrow.detail.count("\n") + 1 if self.arrow and self.arrow.detail else 0
        return ROW + DETAIL_ROW * lines


def as_note(value: str | Note) -> Note:
    return value if isinstance(value, Note) else Note(value)


def note_width(note: Note) -> float:
    return text_width(note.text, SMALL_SIZE, mono=note.mono)


@dataclass(frozen=True)
class Layout:
    xs: dict[str, float]
    width: float
    head_height: float


def layout(
    actors: Sequence[Actor], steps: Sequence[Step], spacing: float, head_width: float,
) -> Layout:
    names = [a.name for a in actors]
    for step in steps:
        used = list(step.notes)
        if step.arrow:
            used += [step.arrow.source, step.arrow.target]
        for name in used:
            if name not in names:
                msg = f"«{name}» no es ningún participante ({', '.join(names)})"
                raise ValueError(msg)
    first, last = names[0], names[-1]
    left_notes = [note_width(as_note(s.notes[first])) for s in steps if first in s.notes]
    right_notes = [note_width(as_note(s.notes[last])) for s in steps if last in s.notes]
    left = max([head_width / 2, *(w + NOTE_GAP for w in left_notes)]) + PAD
    right = max([head_width / 2, *(w + NOTE_GAP for w in right_notes)]) + PAD
    xs = {name: left + i * spacing for i, name in enumerate(names)}
    head = HEAD_DETAIL_HEIGHT if any(a.detail for a in actors) else HEAD_HEIGHT
    return Layout(xs, left + spacing * (len(names) - 1) + right, head)


def ladder(
    actors: Sequence[Actor | str], steps: Sequence[Step], *,
    spacing: float = 260, head_width: float = 120,
) -> str:
    cast = [a if isinstance(a, Actor) else Actor(a) for a in actors]
    plan = layout(cast, steps, spacing, head_width)
    top = PAD + plan.head_height
    height = top + PAD / 2 + sum(s.height for s in steps) + PAD
    canvas = Canvas(plan.width, height)
    for actor in cast:
        draw_head(canvas, actor, plan.xs[actor.name], head_width, plan.head_height)
        canvas.line([(plan.xs[actor.name], top), (plan.xs[actor.name], height - PAD)],
                    color=MUTE, dashed=True)
    y = top + PAD / 2
    for step in steps:
        draw_step(canvas, plan, cast, step, y)
        y += step.height
    return canvas.render()


def draw_head(canvas: Canvas, actor: Actor, x: float, width: float, height: float) -> None:
    canvas.rect(x - width / 2, PAD, width, height, tone=ACCENT)
    if not actor.detail:
        canvas.text(x, PAD + height / 2, actor.name, TextStyle(weight="600"))
        return
    canvas.text(x, PAD + height / 2 - 8, actor.name, TextStyle(weight="600"))
    detail = TextStyle(size=SMALL_SIZE, color=MUTE)
    canvas.text(x, PAD + height / 2 + 10, actor.detail, detail)


def draw_step(
    canvas: Canvas, plan: Layout, actors: Sequence[Actor], step: Step, y: float,
) -> None:
    line_y = y + ROW * 0.62
    if step.divider:
        draw_divider(canvas, plan, actors, step.divider, line_y - 4)
    if step.arrow:
        draw_arrow(canvas, plan.xs[step.arrow.source], plan.xs[step.arrow.target], line_y,
                   step.arrow)
    first = actors[0].name
    for name, value in step.notes.items():
        note = as_note(value)
        on_left = name == first
        x = plan.xs[name] + (-NOTE_GAP if on_left else NOTE_GAP)
        style = TextStyle(size=SMALL_SIZE, anchor="end" if on_left else "start",
                          mono=note.mono, color=INK if note.mono else MUTE)
        canvas.text(x, line_y, note.text, style)


def draw_divider(
    canvas: Canvas, plan: Layout, actors: Sequence[Actor], text: str, y: float,
) -> None:
    x1, x2 = plan.xs[actors[0].name], plan.xs[actors[-1].name]
    canvas.line([(x1, y), (x2, y)], color=MUTE, dashed=True)
    w = text_width(text, SMALL_SIZE) + 2 * 6
    middle = (x1 + x2) / 2
    canvas.rect(middle - w / 2, y - 9, w, 18, tone=Tone(BG, BG), radius=3, width=0)
    canvas.text(middle, y, text, TextStyle(size=SMALL_SIZE, color=MUTE, italic=True))


def draw_arrow(canvas: Canvas, x1: float, x2: float, y: float, arrow: Arrow) -> None:
    color = BLUE if arrow.highlight else (MUTE if arrow.dashed else INK)
    canvas.arrow([(x1, y), (x2, y)], color=color, start=arrow.both, dashed=arrow.dashed)
    middle = (x1 + x2) / 2
    label = TextStyle(mono=arrow.mono, color=BLUE if arrow.highlight else INK,
                      size=SMALL_SIZE if arrow.small else FONT_SIZE)
    backed_text(canvas, middle, y - LABEL_LIFT, arrow.label, label)
    if arrow.detail:
        detail = TextStyle(size=SMALL_SIZE, color=MUTE)
        for i, line in enumerate(arrow.detail.split("\n")):
            backed_text(canvas, middle, y + DETAIL_DROP + i * DETAIL_ROW, line, detail)


def backed_text(canvas: Canvas, x: float, y: float, text: str, style: TextStyle) -> None:
    """Texto sobre un recuadro del color del fondo, para que no lo crucen las líneas de vida."""
    if not text:
        return
    w = text_width(text, style.size, mono=style.mono) + 2 * BACK_PAD
    canvas.rect(x - w / 2, y - style.size / 2 - 1, w, style.size + 2, tone=Tone(BG, BG),
                radius=2, width=0)
    canvas.text(x, y, text, style)
