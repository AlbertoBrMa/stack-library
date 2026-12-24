"""Capítulo 2: el viaje de una llamada al sistema, del `syscall` del programa al `sysret`."""

from collections.abc import Sequence

from figures.style import ACCENT, BLUE, MUTE, PLAIN, SMALL_SIZE
from figures.svg import Canvas, TextStyle

USER_X = 10
USER_W = 180
KERNEL_X = 250
KERNEL_W = 340
TOP = 34
ROW = 24

STEPS_BEFORE = [
    "cambia a la pila del kernel del hilo",
    "guarda todos los registros (pt_regs)",
    "comprueba el número (¿existe?)",
]
INNER = ["comprueba fd, permisos, puntero", "copia los datos desde tu memoria"]
STEPS_AFTER = ["pone el resultado en rax", "restaura registros, sysret"]


def rows(canvas: Canvas, x: float, y: float, lines: Sequence[str]) -> float:
    """Escribe una línea por fila a partir de `y` (centro de la primera); devuelve la siguiente."""
    for line in lines:
        canvas.text(x, y, line, TextStyle(anchor="start"))
        y += ROW
    return y


def kernel_box(canvas: Canvas) -> tuple[float, float]:
    """La caja del kernel; devuelve la altura de la fila del `syscall` y la del `sysret`."""
    height = ROW * (len(STEPS_BEFORE) + len(STEPS_AFTER) + 4.5) + 22
    canvas.rect(KERNEL_X, TOP, KERNEL_W, height, tone=ACCENT)
    left = KERNEL_X + 14
    first = TOP + ROW
    bold_code = TextStyle(anchor="start", mono=True, weight="700")
    canvas.text(left, first, "entry_SYSCALL_64:", bold_code)
    y = rows(canvas, left + 12, first + ROW, STEPS_BEFORE)
    inner_top = y - ROW / 2 + 2
    canvas.rect(left + 6, inner_top, KERNEL_W - 40, 3 * ROW + 8, tone=PLAIN)
    canvas.text(left + 18, y + 4, "llama a la función ksys_write(…)", TextStyle(anchor="start"))
    rows(canvas, left + 30, y + 4 + ROW, INNER)
    y = rows(canvas, left + 12, y + 3 * ROW + 16, STEPS_AFTER)
    return first, y - ROW


def draw() -> str:
    canvas = Canvas(KERNEL_X + KERNEL_W + 10, 360)
    heading = TextStyle(anchor="start", weight="700", color=MUTE, size=SMALL_SIZE)
    canvas.text(USER_X, TOP - 18, "PROGRAMA (ANILLO 3)", heading)
    canvas.text(KERNEL_X, TOP - 18, "KERNEL (ANILLO 0)", heading)
    _, sysret_y = kernel_box(canvas)
    canvas.rect(USER_X, TOP, USER_W, 3 * ROW + 12, tone=PLAIN)
    code = TextStyle(anchor="start", mono=True)
    canvas.text(USER_X + 14, TOP + ROW - 4, "rax=1 rdi=1", code)
    canvas.text(USER_X + 14, TOP + 2 * ROW - 4, "rsi=buf rdx=5", code)
    bold_code = TextStyle(anchor="start", mono=True, weight="700")
    canvas.text(USER_X + 14, TOP + 3 * ROW - 4, "syscall", bold_code)
    call_y = TOP + 3 * ROW - 4
    canvas.arrow([(USER_X + USER_W, call_y), (KERNEL_X, call_y)], color=BLUE)
    back_top = sysret_y - 30
    canvas.rect(USER_X, back_top, USER_W, 60, tone=PLAIN)
    rows(canvas, USER_X + 14, back_top + 18, ["sigue en la", "instrucción siguiente"])
    canvas.arrow([(KERNEL_X, sysret_y), (USER_X + USER_W, sysret_y)], color=BLUE)
    label = TextStyle(color=BLUE, weight="600", size=SMALL_SIZE, mono=True)
    middle = (USER_X + USER_W + KERNEL_X) / 2
    canvas.text(middle, sysret_y - 14, "sysret", label)
    canvas.height = sysret_y + 30 + 10
    return canvas.render()
