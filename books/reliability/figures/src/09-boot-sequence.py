"""Capítulo 9: el arranque defensivo, del reset al bucle normal o al modo seguro."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTED, PLAIN, WARM

COL_X = 20
COL_W = 380
BOX_H = 52
STEP = 74
SAFE_X = 460
SAFE_W = 170

STEPS = [
    ("Reset (cualquier causa)", ["el hardware deja todos los pines en entrada"], MUTED),
    (".init3", ["copiar y borrar MCUSR, apagar el watchdog, pintar la pila"], PLAIN),
    ("Pines seguros", ["PORT a 0 antes que DDR; potencia apagada"], PLAIN),
    ("Autotest", ["March C- de la RAM y CRC de la flash"], PLAIN),
    ("Configuración", ["copia A o B con CRC bien; si no, por defecto"], PLAIN),
    ("Contador de resets", ["¿tres resets por watchdog seguidos?"], PLAIN),
    ("Bucle normal", ["sensores en rango, pila con margen, watchdog"], ACCENT),
]
TO_SAFE = {3: "falla", 5: "sí", 6: "fallo"}


def draw() -> str:
    d = BlockDiagram(650, 20 + STEP * len(STEPS))
    boxes = []
    for k, (title, lines, tone) in enumerate(STEPS):
        boxes.append(d.box(COL_X, 12 + k * STEP, COL_W, BOX_H, title, lines, tone=tone))
        if k:
            d.arrow(boxes[k - 1].bottom(), boxes[k].top())
    top, bottom = boxes[3].center[1], boxes[6].center[1]
    safe = d.box(SAFE_X, (top + bottom) / 2 - 60, SAFE_W, 120, "Modo seguro",
                 ["salidas de potencia a 0", "aviso por la UART", "no reintenta solo",
                  "watchdog alimentado"], tone=WARM)
    bus_x = SAFE_X - 24
    for k, label in TO_SAFE.items():
        start = boxes[k].right()
        d.line(start, (bus_x, start[1]))
        d.label((start[0] + bus_x) / 2, start[1] - 10, label)
    d.line((bus_x, top), (bus_x, bottom))
    d.arrow((bus_x, safe.center[1]), safe.left())
    return d.svg()
