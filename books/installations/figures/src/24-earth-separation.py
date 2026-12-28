"""Capítulo 24: potencial del terreno junto a la tierra de protección durante una falta en MT."""

from figures.inst_model_earth import RHO_SOIL, hemisphere_radius
from figures.inst_model_substation import (
    JOIN_LIMIT,
    TT_LIMIT,
    earth_fault_current,
    electrode_resistance,
    ground_potential,
    separation,
)
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

X_MAX = 40.0
V_MAX = 6000.0
TABLE_DISTANCE = 21.6          # m, tabla 3 del MT 2.11.01 de i-DE (100-200 Ω·m, hasta 500 A)
STEPS = 300


def draw() -> str:
    c = Canvas(660, 400)
    ax = Plot(80, 40, 500, 280, (0.0, X_MAX), (0.0, V_MAX))
    ax.frame(c, ticks(range(0, 41, 5), unit=" m"), ticks(range(0, 6001, 1000)),
             "distancia al centro del electrodo", "potencial del terreno (V)")
    r_e = electrode_resistance()
    current = earth_fault_current(r_e)
    u_e = current * r_e
    r0 = hemisphere_radius(RHO_SOIL, r_e)
    xs = [r0 + (X_MAX - r0) * k / STEPS for k in range(STEPS + 1)]
    ax.curve(c, [(0.0, u_e), (r0, u_e)], color=INK, width=2.5)
    ax.function(c, lambda x: ground_potential(current, x), xs, color=INK)
    ax.label(c, 0.4, u_e + 250, f"UE = {decimal(round(u_e / 1000, 2), 2)} kV "
             f"({decimal(round(current))} A por {decimal(round(r_e, 1), 1)} Ω)")
    limits = ((TT_LIMIT, YEL, f"{TT_LIMIT:.0f} V: masas de un local TT (ITC-BT-18)"),
              (JOIN_LIMIT, BLUE, f"{JOIN_LIMIT:.0f} V: tierra del neutro (i-DE)"))
    for limit, color, text in limits:
        d = separation(current, limit)
        c.line([ax.px(0, limit), ax.px(X_MAX, limit)], color=color, width=THIN, dashed=True)
        c.line([ax.px(d, 0), ax.px(d, limit)], color=color, width=THIN)
        c.circle(*ax.px(d, limit), 3, fill=color)
        left = limit == TT_LIMIT
        ax.note(c, d - 0.4 if left else d + 0.4, 300, f"{decimal(round(d, 1), 1)} m",
                color=color, anchor="end" if left else "start")
        ax.label(c, 22.5, limit + (260 if limit == TT_LIMIT else -280), text, color)
    c.line([ax.px(TABLE_DISTANCE, 0), ax.px(TABLE_DISTANCE, 3000)], color=MUTE, width=THIN,
           dashed=True)
    ax.note(c, TABLE_DISTANCE + 0.4, 3150, f"{decimal(TABLE_DISTANCE)} m: tabla del proyecto tipo",
            color=MUTE)
    return c.render()
