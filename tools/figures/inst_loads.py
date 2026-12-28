"""Receptores y aparamenta de motores para los unifilares de *Instalaciones eléctricas*.

Completan `grid_oneline` e `inst_symbols` con lo que piden los capítulos 20, 21 y 24, con la
misma convención: cada símbolo se dibuja en vertical, entra por (x, y), arriba, y devuelve el
punto de salida de abajo (los receptores finales no devuelven nada). Las formas siguen la
IEC 60617 simplificada: el motor es un círculo con «M» y «3~»; el contactor, un contacto con el
semicírculo en el extremo fijo; el relé térmico, un cuadro con el trazo quebrado del bimetal; el
variador, un cuadro con dos «~» separados por la diagonal; el condensador, dos placas.
"""

from typing import Final

from figures.grid_oneline import CENTERED, LABEL_GAP, side_label, sine
from figures.inst_symbols import CONTACT_HEIGHT, CT_RADIUS, LEAD, ct_ring, open_contact
from figures.style import BG, INK, STROKE
from figures.svg import Canvas, Point, num

MOTOR_RADIUS: Final = 17.0
CONTACTOR_ARC: Final = 3.5      # radio del semicírculo del contactor
RELAY_W: Final = 26.0
RELAY_H: Final = 18.0
BIMETAL_STEPS: Final = 4        # dientes del trazo quebrado del relé térmico
DRIVE_SIDE: Final = 32.0
SINE_STEPS: Final = 12          # tramos de cada «~» del variador, más pequeño que el generador
CAP_PLATE: Final = 18.0         # ancho de las placas del condensador
CAP_GAP: Final = 6.0            # separación entre las placas
REACTOR_RADIUS: Final = 5.0     # radio de cada espira de la bobina
M_OFFSET: Final = 5.0           # px de la «M» por encima del centro del motor
PHASES_OFFSET: Final = 7.0      # px de «3~» por debajo


def motor(c: Canvas, x: float, y: float, label: str = "") -> None:
    """Motor trifásico colgado de (x, y): círculo con «M» y «3~», rótulo a la derecha."""
    c.line([(x, y), (x, y + LEAD)])
    cy = y + LEAD + MOTOR_RADIUS
    c.circle(x, cy, MOTOR_RADIUS, fill=BG, stroke=INK)
    c.text(x, cy - M_OFFSET, "M", CENTERED)
    c.text(x, cy + PHASES_OFFSET, "3~", CENTERED)
    side_label(c, x + MOTOR_RADIUS + LABEL_GAP, cy, label)


def contactor(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Contactor: contacto abierto en diagonal con el semicírculo en el extremo fijo de arriba."""
    top = y + LEAD
    c.line([(x, y), (x, top)])
    c.path(f"M {num(x - CONTACTOR_ARC)} {num(top)} a {num(CONTACTOR_ARC)} {num(CONTACTOR_ARC)}"
           f" 0 0 0 {num(2 * CONTACTOR_ARC)} 0")
    out = open_contact(c, x, top)
    side_label(c, x + LABEL_GAP, top + CONTACT_HEIGHT / 2, label)
    return out


def thermal_relay(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Relé térmico: cuadro atravesado por el conductor con el trazo quebrado del bimetal."""
    top = y + LEAD
    c.line([(x, y), (x, top)])
    c.rect(x - RELAY_W / 2, top, RELAY_W, RELAY_H, radius=1)
    step = RELAY_W * 0.6 / BIMETAL_STEPS
    left = x - RELAY_W * 0.3
    mid = top + RELAY_H / 2
    zigzag = [(left + k * step, mid + (step / 2 if k % 2 else -step / 2))
              for k in range(BIMETAL_STEPS + 1)]
    c.line(zigzag)
    c.line([(x, top + RELAY_H), (x, top + RELAY_H + LEAD)])
    side_label(c, x + RELAY_W / 2 + LABEL_GAP, mid, label)
    return (x, top + RELAY_H + LEAD)


def drive(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Variador de frecuencia: cuadro con la diagonal y un «~» en cada mitad."""
    top = y + LEAD
    left = x - DRIVE_SIDE / 2
    c.line([(x, y), (x, top)])
    c.rect(left, top, DRIVE_SIDE, DRIVE_SIDE, radius=1)
    c.line([(left, top + DRIVE_SIDE), (left + DRIVE_SIDE, top)])
    quarter = DRIVE_SIDE / 4
    sine(c, left + quarter + 1, top + quarter + 1, quarter / 2, quarter / 3, steps=SINE_STEPS)
    sine(c, left + 3 * quarter - 1, top + 3 * quarter - 1, quarter / 2, quarter / 3,
         steps=SINE_STEPS)
    c.line([(x, top + DRIVE_SIDE), (x, top + DRIVE_SIDE + LEAD)])
    side_label(c, x + DRIVE_SIDE / 2 + LABEL_GAP, top + DRIVE_SIDE / 2, label)
    return (x, top + DRIVE_SIDE + LEAD)


def capacitor(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Condensador en serie con la rama: dos placas horizontales separadas `CAP_GAP`."""
    top = y + LEAD
    c.line([(x, y), (x, top)])
    for yy in (top, top + CAP_GAP):
        c.line([(x - CAP_PLATE / 2, yy), (x + CAP_PLATE / 2, yy)], width=STROKE + 0.5)
    c.line([(x, top + CAP_GAP), (x, top + CAP_GAP + LEAD)])
    side_label(c, x + CAP_PLATE / 2 + LABEL_GAP, top + CAP_GAP / 2, label)
    return (x, top + CAP_GAP + LEAD)


def reactor(c: Canvas, x: float, y: float, label: str = "", *, turns: int = 3) -> Point:
    """Bobina en serie con la rama: `turns` semicírculos hacia la derecha."""
    r = REACTOR_RADIUS
    top = y + LEAD
    c.line([(x, y), (x, top)])
    arcs = " ".join(f"a {num(r)} {num(r)} 0 0 1 0 {num(2 * r)}" for _ in range(turns))
    c.path(f"M {num(x)} {num(top)} {arcs}")
    bottom = top + 2 * r * turns
    c.line([(x, bottom), (x, bottom + LEAD)])
    side_label(c, x + r + LABEL_GAP, (top + bottom) / 2, label)
    return (x, bottom + LEAD)


def current_transformer(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Transformador de intensidad: círculo atravesado por el conductor, rótulo a la derecha."""
    cy = y + LEAD + CT_RADIUS
    c.line([(x, y), (x, cy + CT_RADIUS + LEAD)])
    ct_ring(c, x, cy)
    side_label(c, x + CT_RADIUS + LABEL_GAP, cy, label)
    return (x, cy + CT_RADIUS + LEAD)


__all__ = [
    "CT_RADIUS", "REACTOR_RADIUS", "capacitor", "contactor", "current_transformer", "drive",
    "motor", "reactor", "thermal_relay",
]
