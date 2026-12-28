"""Ayudantes comunes de los tests de las figuras de *Sistemas eléctricos de potencia*."""

import xml.etree.ElementTree as ET
from typing import Final

from figures.svg import Canvas

SVG: Final = "{http://www.w3.org/2000/svg}"


def parse(c: Canvas) -> ET.Element:
    return ET.fromstring(c.render())  # noqa: S314 - SVG generado por nosotros


def elements(c: Canvas, tag: str) -> list[ET.Element]:
    """Elementos `tag` («polyline», «circle», «rect»…) del SVG, en orden."""
    return list(parse(c).iter(f"{SVG}{tag}"))


def texts(c: Canvas) -> list[str]:
    return [t.text or "" for t in elements(c, "text")]


def points(element: ET.Element) -> list[tuple[float, float]]:
    """Puntos del atributo `points` de una polilínea o un polígono."""
    pairs = (p.split(",") for p in (element.get("points") or "").split())
    return [(float(x), float(y)) for x, y in pairs]


def number(element: ET.Element, attribute: str) -> float:
    return float(element.get(attribute, "nan"))
