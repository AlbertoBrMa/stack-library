"""Esquemas eléctricos, puertas lógicas y cronogramas con schemdraw, con el estilo de la web.

Dentro de la figura se pinta con nombres de color de schemdraw (`INK`, `BLUE`…, que valen
"black", "blue"…); `to_svg` los cambia por las variables CSS de la página.
"""

import re
from typing import Final

import schemdraw

from figures.style import BG, BLUE, BLUE_BG, FONT_SIZE, MUTE, SANS_FALLBACK, STROKE, YEL, YEL_BG
from figures.style import INK as INK_VAR
from figures.svg import num

INK: Final = "black"
PAPER: Final = "white"
BLUE_LINE: Final = "blue"
GRAY: Final = "gray"
ORANGE: Final = "orange"
BLUE_FILL: Final = "lightblue"
YELLOW_FILL: Final = "lightyellow"

COLORS: Final = {
    INK: INK_VAR,
    PAPER: BG,
    BLUE_LINE: BLUE,
    GRAY: MUTE,
    ORANGE: YEL,
    BLUE_FILL: BLUE_BG,
    YELLOW_FILL: YEL_BG,
}

COLOR_IN_STYLE = re.compile(r"(stroke|fill):(" + "|".join(COLORS) + r")(?=;)")
COLOR_ATTR = re.compile(r'(stroke|fill)="(' + "|".join(COLORS) + r')"')
ATTRIBUTE = re.compile(r'(\s[\w:-]+)="([^"]*)"')
LONG_NUMBER = re.compile(r"-?\d*\.\d{3,}(?:e[-+]?\d+)?|-?\d+(?:\.\d+)?e[-+]?\d+")
ROOT = re.compile(r"<svg\b[^>]*>")
VIEWBOX = re.compile(r'viewBox="([^"]+)"')
MARGIN: Final = 0.3
# Un salto de línea por elemento, para que los cambios se lean en un diff; nunca dentro de <text>,
# donde sería un espacio más.
BREAK_BEFORE = re.compile(
    r">(<(?:path|circle|ellipse|polygon|polyline|rect|line|text|g|/g|/svg)\b)",
)


def drawing() -> schemdraw.Drawing:
    """Dibujo nuevo con el estilo de los libros (úsalo con `with ... as d:`)."""
    schemdraw.use("svg")
    schemdraw.config(
        fontsize=FONT_SIZE, lw=STROKE, color=INK, bgcolor=None, font="sans-serif", margin=MARGIN,
    )
    return schemdraw.Drawing(show=False)


def round_numbers(attribute: re.Match[str]) -> str:
    value = LONG_NUMBER.sub(lambda m: num(float(m.group())), attribute.group(2))
    return f'{attribute.group(1)}="{value}"'


def fix_root(svg: str) -> str:
    """Tamaño en píxeles igual al viewBox, sin `pt`, y la letra de la página."""
    root = ROOT.search(svg)
    viewbox = VIEWBOX.search(svg)
    if root is None or viewbox is None:
        msg = "schemdraw no ha devuelto un <svg> con viewBox"
        raise ValueError(msg)
    _, _, w, h = viewbox.group(1).split()
    new_root = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox.group(1)}"'
        f' width="{w}" height="{h}" font-family="{SANS_FALLBACK}" font-size="{FONT_SIZE}">'
    )
    return svg[: root.start()] + new_root + svg[root.end() :]


def polish(raw: str) -> str:
    """Convierte el SVG de schemdraw al estilo de la web (colores, letra, números cortos)."""
    svg = raw.replace("stroke-dasharray:-;", "")
    svg = re.sub(r'\sfont-family="[^"]*"', "", svg)
    svg = COLOR_IN_STYLE.sub(lambda m: f"{m.group(1)}:{COLORS[m.group(2)]}", svg)
    svg = COLOR_ATTR.sub(lambda m: f'{m.group(1)}="{COLORS[m.group(2)]}"', svg)
    svg = ATTRIBUTE.sub(round_numbers, svg)
    svg = fix_root(svg)
    return BREAK_BEFORE.sub(">\n\\1", svg).rstrip() + "\n"


def to_svg(d: schemdraw.Drawing) -> str:
    return polish(d.get_imagedata("svg").decode("utf-8"))
