"""Diagramas de secuencia: participantes con su línea de vida y mensajes entre ellos."""

from collections.abc import Sequence
from dataclasses import dataclass

from figures.style import ACCENT, BLUE, INK, MUTE, PAD, SMALL_SIZE
from figures.svg import Canvas, TextStyle

HEAD_WIDTH = 120
HEAD_HEIGHT = 36
STEP = 46
LABEL_LIFT = 9


@dataclass(frozen=True)
class Message:
    """Mensaje de `source` a `target`; `slant` > 0 lo inclina (lo que tarda en llegar)."""

    source: str
    target: str
    label: str
    slant: float = 0
    dashed: bool = False
    note: str = ""


def sequence(actors: Sequence[str], messages: Sequence[Message], *, spacing: float = 260) -> str:
    width = 2 * PAD + HEAD_WIDTH + spacing * (len(actors) - 1)
    rows = sum(STEP + m.slant for m in messages)
    canvas = Canvas(width, PAD + HEAD_HEIGHT + rows + STEP / 2 + PAD)
    xs = {name: PAD + HEAD_WIDTH / 2 + i * spacing for i, name in enumerate(actors)}
    bottom = canvas.height - PAD
    for name, x in xs.items():
        draw_lifeline(canvas, x, PAD + HEAD_HEIGHT, bottom)
        draw_head(canvas, x, name, width=HEAD_WIDTH, height=HEAD_HEIGHT)
    y = PAD + HEAD_HEIGHT + STEP / 2 + 6
    for message in messages:
        draw_message(canvas, xs[message.source], xs[message.target], y, message)
        y += STEP + message.slant
    return canvas.render()


def draw_head(
    canvas: Canvas, x: float, name: str, *, width: float, height: float, detail: str = "",
) -> None:
    """Caja del participante, arriba, con su nombre y, si lo hay, un detalle debajo."""
    canvas.rect(x - width / 2, PAD, width, height, tone=ACCENT)
    if not detail:
        canvas.text(x, PAD + height / 2, name, TextStyle(weight="600"))
        return
    canvas.text(x, PAD + height / 2 - 8, name, TextStyle(weight="600"))
    canvas.text(x, PAD + height / 2 + 10, detail, TextStyle(size=SMALL_SIZE, color=MUTE))


def draw_lifeline(canvas: Canvas, x: float, top: float, bottom: float) -> None:
    canvas.line([(x, top), (x, bottom)], color=MUTE, dashed=True)


def draw_message(canvas: Canvas, x1: float, x2: float, y: float, message: Message) -> None:
    end_y = y + message.slant
    color = MUTE if message.dashed else BLUE
    canvas.arrow([(x1, y), (x2, end_y)], color=color, dashed=message.dashed)
    mid_x, mid_y = (x1 + x2) / 2, (y + end_y) / 2
    canvas.text(mid_x, mid_y - LABEL_LIFT, message.label, TextStyle(mono=True, color=INK))
    if message.note:
        side = "start" if x2 > x1 else "end"
        note_x = max(x1, x2) + 10 if side == "start" else min(x1, x2) - 10
        note = TextStyle(size=SMALL_SIZE, color=MUTE, anchor=side)
        canvas.text(note_x, end_y, message.note, note)
