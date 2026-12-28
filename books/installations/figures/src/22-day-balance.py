"""Capítulo 22: el balance de un día de julio en la vivienda con 5 kWp."""

from figures.inst_model_renewables import balance, july_load, july_pv
from figures.inst_renewables import fill_between
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, BLUE_BG, INK, YEL, YEL_BG, Tone
from figures.svg import Canvas

HOURS = [k / 20 for k in range(24 * 20 + 1)]


def _zero(_: float) -> float:
    return 0.0


def draw() -> str:
    c = Canvas(640, 330)
    ax = Plot(60, 34, 550, 230, (0, 24), (0, 4.5))
    day = balance(july_load, july_pv)
    fill_between(c, ax, HOURS, _zero, lambda h: min(july_load(h), july_pv(h)),
                 Tone(BLUE_BG, BLUE))
    fill_between(c, ax, HOURS, july_load, july_pv, Tone(YEL_BG, YEL))
    ax.frame(c, ticks(range(0, 25, 3), unit="h"), ticks([0, 1, 2, 3, 4], unit="kW"),
             "hora del día (hora oficial de julio)", "potencia")
    ax.function(c, july_pv, HOURS, color=BLUE)
    ax.function(c, july_load, HOURS, color=INK)
    ax.label(c, 9.6, 3.6, "producción de 5 kWp", BLUE)
    ax.label(c, 19.6, 2.75, "consumo", INK)
    ax.note(c, 13.2, 0.22, f"autoconsumo, {decimal(round(day.self_consumed, 1))} kWh",
            color=BLUE, anchor="middle")
    ax.note(c, 13.6, 2.7, f"excedentes, {decimal(round(day.exported, 1))} kWh",
            color=YEL, anchor="middle")
    ax.note(c, 2.6, 0.75, f"de la red, {decimal(round(day.imported, 1))} kWh", anchor="middle")
    return c.render()
