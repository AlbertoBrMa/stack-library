"""Capítulo 4: trifásica de juguete: tres PWM del ATmega filtradas, carga en estrella y neutro."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

ROW = 3.4
NODE_X, NEUTRAL_X, WIRE_X, STAR_X = 4.0, 7.0, 8.0, 12.0


def draw() -> str:
    with schem.drawing() as d:
        phases = (("PB1 (OC1A)", "a", "100 kΩ"), ("PB2 (OC1B)", "b", "100 kΩ"),
                  ("PB3 (OC2A)", "c", "Rc"))
        for k, (pin, name, rl) in enumerate(phases):
            y = -ROW * k
            up = y + 1.2
            elm.Dot(open=True).at((0, y)).label(pin, loc="left")
            elm.Resistor().endpoints((0, y), (NODE_X, y)).label("1 kΩ")
            elm.Dot().at((NODE_X, y)).label(name, loc="bottom", ofst=(0.35, 0))
            cap = elm.Capacitor().down().at((NODE_X, y)).length(1.4)
            cap.label("1 \N{MICRO SIGN}F", loc="bottom")
            elm.Ground().theta(0)
            elm.Line().endpoints((NODE_X, y), (NODE_X, up))
            elm.Resistor().endpoints((NODE_X, up), (NEUTRAL_X, up)).label("100 kΩ")
            elm.Dot().at((NEUTRAL_X, up))
            elm.Line().endpoints((NODE_X, y), (WIRE_X, y))
            elm.Resistor().endpoints((WIRE_X, y), (STAR_X, y)).label(rl, loc="bottom")
            elm.Dot().at((STAR_X, y))
        elm.Line().endpoints((NEUTRAL_X, 1.2), (NEUTRAL_X, 1.2 - 2 * ROW))
        elm.Line().endpoints((STAR_X, 0), (STAR_X, -2 * ROW))
        elm.Line().endpoints((NEUTRAL_X, 1.2), (NEUTRAL_X, 2.4))
        elm.Dot(open=True).at((NEUTRAL_X, 2.4)).label("N\N{PRIME} (neutro artificial)", loc="right")
        elm.Line().endpoints((STAR_X, 0), (STAR_X, 2.4 - 1.2))
        elm.Dot(open=True).at((STAR_X, 1.2)).label("S (estrella de la carga)", loc="right")
    return schem.to_svg(d)
