"""Capítulo 24: la aplicación típica del cargador lineal TP4056."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        chip = (
            elm.Ic(
                pins=[
                    elm.IcPin(name="VCC", pin="4", side="left"),
                    elm.IcPin(name="GND", pin="3", side="left"),
                    elm.IcPin(name="PROG", pin="2", side="left"),
                    elm.IcPin(name="TEMP", pin="1", side="left"),
                    elm.IcPin(name="BAT", pin="5", side="right"),
                    elm.IcPin(name="STDBY", pin="6", side="right", invert=True),
                    elm.IcPin(name="CHRG", pin="7", side="right", invert=True),
                    elm.IcPin(name="CE", pin="8", side="right"),
                ],
                size=(3.2, 5.0),
                pinspacing=1.5,
                edgepadW=0.5,
                leadlen=0.8,
                plblsize=SMALL,
            )
            .at((0, 0))
            .label("TP4056", loc="top", ofst=0.3)
        )
        top = chip.CE[1] + 2.4
        ground = chip.VCC[1] - 2.6
        # Lado izquierdo: entrada, C1, TEMP y GND a masa, RPROG.
        x_in = chip.VCC[0] - 5.2
        elm.Line().left().at(chip.VCC).tox(x_in)
        elm.Dot(open=True).label("+5 V", loc="left")
        for pin in (chip.TEMP, chip.GND):
            elm.Line().left().at(pin).tox(pin[0] - 0.9)
            elm.Ground().theta(0)
        elm.Resistor().left().at(chip.PROG).length(2.4).label(
            "RPROG  1,2 kΩ", loc="top", fontsize=SMALL
        )
        elm.Ground().theta(0)
        x_c1 = chip.VCC[0] - 4.4
        elm.Dot().at((x_c1, chip.VCC[1]))
        elm.Capacitor().down().at((x_c1, chip.VCC[1])).toy(ground).label(
            "C1", loc="bottom", fontsize=SMALL
        )
        elm.Ground().theta(0)
        x_rail = chip.VCC[0] - 3.6
        elm.Dot().at((x_rail, chip.VCC[1]))
        elm.Line().up().at((x_rail, chip.VCC[1])).toy(top)
        elm.Line().right().tox(chip.CE[0] + 6.8)
        # Lado derecho: CE a VCC, los dos LED y la celda.
        elm.Line().right().at(chip.CE).tox(chip.CE[0] + 0.8)
        elm.Line().up().toy(top)
        elm.Dot()
        for pin, color, x_col in ((chip.CHRG, "rojo", 5.8), (chip.STDBY, "verde", 6.8)):
            elm.Line().right(0.6).at(pin)
            elm.LED().right().reverse().label(color, loc="bottom", fontsize=SMALL)
            elm.Resistor().right().tox(chip.BAT[0] + x_col - 1.0).label(
                "1 kΩ", loc="bottom", fontsize=SMALL
            )
            elm.Line().right().tox(chip.BAT[0] + x_col)
            elm.Line().up().toy(top)
            if pin == chip.CHRG:
                elm.Dot()
        x_bat = chip.BAT[0] + 2.4
        elm.Line().right().at(chip.BAT).tox(x_bat + 2.0)
        elm.Dot().at((x_bat, chip.BAT[1]))
        elm.Capacitor().down().at((x_bat, chip.BAT[1])).toy(ground).label(
            "C2", loc="bottom", fontsize=SMALL
        )
        elm.Ground().theta(0)
        elm.Battery().down().at((x_bat + 2.0, chip.BAT[1])).toy(ground).label(
            "celda", loc="bottom", fontsize=SMALL
        ).reverse()
        elm.Ground().theta(0)
    return schem.to_svg(d)
