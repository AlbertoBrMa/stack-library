"""Capítulo 2: las secciones de una hoja de datos (las de la del LM2940) y qué responde cada una."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN

SECTIONS = (
    ("Características y descripción", "qué hace (márketing: léelo con cuidado)", False),
    ("Patillas y funciones", "qué va a cada patilla", False),
    ("Máximos absolutos y ESD", "qué lo rompe", True),
    ("Condiciones recomendadas", "dónde funciona", True),
    ("Información térmica", "cuánto se calienta", True),
    ("Características eléctricas", "qué garantiza, y en qué condiciones", True),
    ("Curvas típicas", "cómo es un chip normal (sin garantía)", False),
    ("Aplicación, alimentación, layout", "cómo lo usaría el fabricante", False),
    ("Encapsulado, huella, pedidos", "cotas, huella de ejemplo, referencias", False),
)
X, W, H, GAP, TOP = 20, 250, 32, 8, 44


def draw() -> str:
    d = BlockDiagram(640, TOP + len(SECTIONS) * (H + GAP) + 6)
    d.label(X + W / 2, 18, "Sección de la hoja", weight="600", size=14)
    d.label(X + W + 40, 18, "Pregunta que responde", anchor="start", weight="600", size=14)
    for k, (section, question, contract) in enumerate(SECTIONS):
        y = TOP + k * (H + GAP)
        box = d.box(X, y, W, H, section, tone=ACCENT if contract else PLAIN)
        d.arrow(box.right(), (X + W + 32, y + H / 2))
        d.label(X + W + 40, y + H / 2, question, anchor="start")
    return d.svg()
