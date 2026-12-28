"""Capítulo 5: el banco del proyecto: electroimán sujeto arriba, armadura sobre la báscula."""

from figures.mach_magnetic import UCore, coil, draw_core, flux_path, force_arrow, gap_mark
from figures.style import MUTE, MUTED, PLAIN, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle


def draw() -> str:
    c = Canvas(640, 520)
    small = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    label = TextStyle(anchor="start")
    # Soporte que sujeta el electroimán.
    c.rect(150, 20, 220, 26, tone=MUTED, radius=3)
    c.text(380, 33, "pinza o soporte rígido, no magnético", small)
    core = UCore(160, 46, 200, 160, 66, 88, gap=20)
    draw_core(c, core)
    coil(c, core, "left", top=80, length=70, thickness=18, label="1000 espiras",
         label_side="left")
    flux_path(c, core)
    gap_mark(c, core, "right", "g en cada pata")
    c.text(380, 120, "U fija con la bobina", label)
    c.text(380, 140, "U 25/20/13 de ferrita N27", small)
    c.text(380, 300, "armadura: la otra U", label)
    c.text(380, 320, "pegada al taco con cinta", small)
    # Taco de madera y báscula.
    block_top = core.bottom
    c.rect(140, block_top, 240, 50, tone=WARM, radius=3)
    c.text(260, block_top + 25, "taco de madera con lastre", TextStyle(size=SMALL_SIZE))
    c.rect(110, block_top + 50, 300, 34, tone=PLAIN, radius=6)
    c.text(260, block_top + 67, "báscula de cocina", TextStyle(size=SMALL_SIZE))
    force_arrow(c, (260, core.armature_top + 70), (260, core.armature_top + 30), "F")
    c.text(20, 505, "la báscula marca F/g menos: la fuerza tira de la armadura hacia arriba",
           small)
    return c.render()
