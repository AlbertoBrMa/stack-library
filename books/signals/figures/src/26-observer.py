"""Capítulo 26: el observador de Luenberger, el modelo que corre al lado de la planta."""

from figures.blocks import BlockDiagram
from figures.sig_control import summer, summer_point
from figures.style import ACCENT, MUTED, WARM

HAT = "\N{COMBINING CIRCUMFLEX ACCENT}"
INV = "\N{SUPERSCRIPT MINUS}\N{SUPERSCRIPT ONE}"


def draw() -> str:
    d = BlockDiagram(680, 400)
    plant = d.box(200, 30, 180, 60, "Planta real", ["disipador y NTC"], tone=WARM)
    d.label(72, 48, "u: potencia", anchor="start", mono=True)
    d.arrow((60, 60), plant.left())
    d.arrow(plant.right(), (664, 60))
    d.label(620, 48, "y: NTC", mono=True)
    d.group(10, 120, 660, 268, "Modelo en el firmware", tone=MUTED)
    bd = d.box(100, 230, 70, 44, "Bd")
    d.arrow((60, 60), (60, 252), bd.left())
    summer(d, 240, 252, {"left": "+", "top": "+", "bottom": "+"})
    d.arrow(bd.right(), summer_point(240, 252, "left"))
    delay = d.box(290, 230, 80, 44, "z" + INV, ["una muestra"])
    d.arrow(summer_point(240, 252, "right"), delay.left())
    c = d.box(470, 230, 60, 44, "C")
    d.arrow(delay.right(), c.left())
    d.label(420, 240, "x" + HAT, mono=True)
    ad = d.box(280, 300, 80, 40, "Ad")
    d.arrow((410, 252), (410, 320), ad.right())
    d.arrow(ad.left(), (240, 320), summer_point(240, 252, "bottom"))
    summer(d, 600, 180, {"top": "+", "bottom": "-"})
    d.arrow((600, 60), summer_point(600, 180, "top"))
    d.arrow(c.right(), (600, 252), summer_point(600, 180, "bottom"))
    d.label(560, 266, "y" + HAT, mono=True)
    gain = d.box(450, 160, 70, 40, "L", tone=ACCENT)
    d.arrow(summer_point(600, 180, "left"), gain.right())
    d.arrow(gain.left(), (240, 180), summer_point(240, 252, "top"))
    d.label(560, 150, "innovación", anchor="end")
    d.arrow((440, 252), (440, 366), (664, 366))
    d.label(560, 354, "x" + HAT + ": disipador estimado")
    return d.svg()
