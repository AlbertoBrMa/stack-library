"""Capítulo 12: dentro de un diferencial (toroide, secundario, relé polarizado y prueba)."""

from typing import Final

from figures.grid_oneline import NOTE as START_NOTE
from figures.style import ACCENT, BLUE, INK, MUTE, SMALL_SIZE, STROKE, WARM
from figures.svg import Canvas, TextStyle

X_L: Final = 210.0
X_N: Final = 290.0
TOP: Final = 40.0
BOTTOM: Final = 390.0
CONTACT_Y: Final = 95.0
TEST_TOP: Final = 140.0       # derivación del pulsador, aguas arriba del toroide (neutro)
CORE_Y: Final = 215.0
TEST_LOW: Final = 290.0       # derivación del pulsador, aguas abajo del toroide (fase)
TEST_X: Final = 110.0
HOP: Final = 6.0
RELAY: Final = (420.0, 190.0, 180.0, 70.0)
MECH: Final = (435.0, 70.0, 150.0, 50.0)
NOTE: Final = TextStyle(size=SMALL_SIZE, color=MUTE)
LEFT_NOTE: Final = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end")


def _terminal(c: Canvas, x: float, y: float, name: str, above: bool) -> None:
    c.circle(x, y, 4, fill=INK)
    c.text(x, y - 16 if above else y + 16, name)


def _contact(c: Canvas, x: float) -> None:
    """Contacto principal abierto dibujado como una cuchilla inclinada."""
    c.circle(x, CONTACT_Y - 12, 2.5, fill=INK)
    c.circle(x, CONTACT_Y + 12, 2.5, fill=INK)
    c.line([(x, CONTACT_Y + 12), (x - 14, CONTACT_Y - 10)])


def _conductor(c: Canvas, x: float) -> None:
    c.line([(x, TOP), (x, CONTACT_Y - 12)])
    c.line([(x, CONTACT_Y + 12), (x, BOTTOM)])


def _core(c: Canvas) -> None:
    c.rect(X_L - 45, CORE_Y - 20, X_N - X_L + 90, 40, tone=ACCENT, radius=20, width=6)
    for x in (X_L, X_N):            # los conductores pasan por dentro del anillo
        c.line([(x, CORE_Y - 26), (x, CORE_Y + 26)], width=STROKE)
    c.text(X_L - 55, CORE_Y, "toroide", LEFT_NOTE)


def _secondary(c: Canvas) -> None:
    x0 = X_N + 45
    turns = "".join(" a 6 6 0 0 1 12 0" for _ in range(4))
    c.path(f"M {x0} {CORE_Y}{turns}", stroke=BLUE)
    end = x0 + 48
    rx, ry, _, rh = RELAY
    c.line([(end, CORE_Y), (rx, CORE_Y)], color=BLUE)
    c.line([(x0, CORE_Y), (x0, CORE_Y + 30), (rx - 15, CORE_Y + 30), (rx - 15, ry + rh - 15),
            (rx, ry + rh - 15)], color=BLUE)
    c.text(x0 + 30, CORE_Y - 34, "secundario", NOTE)


def _relay_and_mechanism(c: Canvas) -> None:
    x, y, w, h = RELAY
    c.rect(x, y, w, h, tone=WARM)
    c.text(x + w / 2, y + 22, "relé polarizado")
    c.text(x + w / 2, y + 46, "imán, armadura y muelle", NOTE)
    mx, my, mw, mh = MECH
    c.rect(mx, my, mw, mh)
    c.text(mx + mw / 2, my + mh / 2, "mecanismo")
    c.line([(mx + mw / 2, y), (mx + mw / 2, my + mh)], color=MUTE, dashed=True)
    c.line([(mx, CONTACT_Y), (X_L - 14, CONTACT_Y)], color=MUTE, dashed=True)
    c.text(mx + mw / 2, my - 14, "abre los dos polos", NOTE)


def _test_circuit(c: Canvas) -> None:
    """Fase aguas abajo del toroide -> R -> T -> neutro aguas arriba: una fuga artificial."""
    c.circle(X_L, TEST_LOW, 2.5, fill=INK)
    c.circle(X_N, TEST_TOP, 2.5, fill=INK)
    c.line([(X_L, TEST_LOW), (TEST_X, TEST_LOW), (TEST_X, 270)])
    c.rect(TEST_X - 7, 235, 14, 35, radius=2)
    c.text(TEST_X - 16, 252, "R", TextStyle(anchor="end"))
    c.line([(TEST_X, 235), (TEST_X, 190)])
    c.circle(TEST_X, 190, 2.5, fill=INK)
    c.circle(TEST_X, 170, 2.5, fill=INK)
    c.line([(TEST_X - 10, 192), (TEST_X - 10, 168)])
    c.line([(TEST_X - 10, 180), (TEST_X - 22, 180)])
    c.text(TEST_X - 28, 180, "T", TextStyle(anchor="end", weight="bold"))
    hop = f"L {X_L - HOP} {TEST_TOP} a {HOP} {HOP} 0 0 1 {2 * HOP} 0"
    c.path(f"M {TEST_X} 170 L {TEST_X} {TEST_TOP} {hop} L {X_N} {TEST_TOP}")
    c.text(TEST_X, 320, "circuito de prueba:", NOTE)
    c.text(TEST_X, 336, "pasa por fuera", NOTE)
    c.text(TEST_X, 352, "del toroide", NOTE)


def draw() -> str:
    c = Canvas(620, 450)
    for x, name in ((X_L, "L"), (X_N, "N")):
        _conductor(c, x)
        _contact(c, x)
        _terminal(c, x, TOP, name, above=True)
        _terminal(c, x, BOTTOM, name, above=False)
    _core(c)
    _secondary(c)
    _relay_and_mechanism(c)
    _test_circuit(c)
    c.text((X_L + X_N) / 2, BOTTOM + 42, "a los circuitos", NOTE)
    c.text(X_N + 14, CORE_Y + 52, "flujo ∝ iL + iN = IΔ", START_NOTE)
    return c.render()
