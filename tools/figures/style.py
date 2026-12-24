"""Estilo común de las figuras: colores como variables CSS de la página, letra y grosores.

Los colores llevan un valor de reserva (el del modo claro) para que el SVG suelto también se vea;
dentro de la web mandan las variables, que cambian solas en modo oscuro.
"""

from dataclasses import dataclass
from typing import Final


def css_var(name: str, fallback: str) -> str:
    return f"var(--{name}, {fallback})"


INK: Final = css_var("ink", "#1c1f24")
BG: Final = css_var("bg", "#faf8f4")
MUTE: Final = css_var("mute", "#5b626c")
BLUE: Final = css_var("blue", "#2b5b84")
BLUE_BG: Final = css_var("blue-bg", "#e8f0f7")
YEL: Final = css_var("yel", "#b8890b")
YEL_BG: Final = css_var("yel-bg", "#fcf5dc")

SANS_FALLBACK: Final = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
MONO: Final = "var(--font-mono, ui-monospace, 'SF Mono', Menlo, Consolas, monospace)"

FONT_SIZE: Final = 14
SMALL_SIZE: Final = 12
STROKE: Final = 1.5
THIN: Final = 1.0
RADIUS: Final = 6
PAD: Final = 12
ARROW_LENGTH: Final = 9
ARROW_HALF_WIDTH: Final = 4.5

# Ancho medio de un carácter en múltiplos del tamaño de letra: sirve para comprobar que un texto
# cabe en su caja (una estimación prudente, no una medida).
SANS_CHAR_WIDTH: Final = 0.58
MONO_CHAR_WIDTH: Final = 0.62


@dataclass(frozen=True)
class Tone:
    """Relleno, borde y color del texto de una caja."""

    fill: str
    stroke: str
    text: str = INK


PLAIN: Final = Tone(BG, INK)
ACCENT: Final = Tone(BLUE_BG, BLUE)
WARM: Final = Tone(YEL_BG, YEL)
MUTED: Final = Tone(BG, MUTE, MUTE)
SOLID: Final = Tone(BLUE, BLUE, BG)


def text_width(text: str, size: float = FONT_SIZE, *, mono: bool = False) -> float:
    per_char = MONO_CHAR_WIDTH if mono else SANS_CHAR_WIDTH
    return len(text) * size * per_char
