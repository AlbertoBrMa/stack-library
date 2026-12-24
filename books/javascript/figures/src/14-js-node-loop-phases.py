"""Capítulo 14: las fases de cada vuelta del bucle de eventos de Node (libuv)."""

from figures.style import ACCENT, BLUE, MUTE, PLAIN, SMALL_SIZE
from figures.svg import Canvas, TextStyle

LOOP_X = 22
BOX_X = 48
BOX_W = 170
ROW = 42
TOP = 12
NOTE_X = BOX_X + BOX_W + 14

PHASES = [
    ("timers", "setTimeout, setInterval vencidos"),
    ("pending callbacks", "algunos callbacks de E/S aplazados"),
    ("idle, prepare", "uso interno"),
    ("poll", "esperar E/S y ejecutar sus callbacks"),
    ("check", "setImmediate"),
    ("close callbacks", 'socket.on("close"), etc.'),
]
# La segunda línea de la nota de «pending callbacks».
PENDING_DETAIL = "(errores de TCP…)"


def draw() -> str:
    bottom = TOP + ROW * len(PHASES)
    canvas = Canvas(NOTE_X + 260, bottom + 34)
    note = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    # «poll», la fase destacada, se dibuja la última para que su borde azul no quede tapado.
    order = sorted(enumerate(PHASES), key=lambda item: item[1][0] == "poll")
    for index, (phase, detail) in order:
        y = TOP + index * ROW
        tone = ACCENT if phase == "poll" else PLAIN
        canvas.rect(BOX_X, y, BOX_W, ROW, tone=tone, radius=0)
        canvas.text(BOX_X + 14, y + ROW / 2, phase, TextStyle(anchor="start", mono=True))
        if phase == "pending callbacks":
            canvas.text(NOTE_X, y + ROW / 2 - 8, detail, note)
            canvas.text(NOTE_X, y + ROW / 2 + 8, PENDING_DETAIL, note)
        else:
            canvas.text(NOTE_X, y + ROW / 2, detail, note)
    centre = BOX_X + BOX_W / 2
    turn = bottom + 20
    canvas.arrow(
        [(centre, bottom), (centre, turn), (LOOP_X, turn), (LOOP_X, TOP + ROW / 2),
         (BOX_X - 2, TOP + ROW / 2)],
        color=BLUE,
    )
    label = TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE, weight="600")
    canvas.text(centre + 10, turn, "siguiente vuelta", label)
    return canvas.render()
