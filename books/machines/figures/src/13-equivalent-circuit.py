"""Capítulo 13: circuito equivalente por fase del motor de inducción de referencia."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

TOP = 4.0
SMALL = 12
OHM = "\N{OHM SIGN}"
MINUS = "\N{MINUS SIGN}"
DOWN = "\N{DOWNWARDS ARROW}"


def draw() -> str:
    with schem.drawing() as d:
        a = elm.Dot(open=True).at((0, TOP)).label("fase", loc="left")
        elm.Resistor().right().at(a.center).label(f"R1\n1,4 {OHM}", loc="top")
        elm.Inductor2(loops=3).right().label(f"X1\n2,2 {OHM}", loc="top")
        node = elm.Dot().label("E1", loc="top")
        elm.Inductor2(loops=3).right().at(node.center).label(f"X2'\n2,2 {OHM}", loc="top")
        elm.Line().right(1.0)
        r2 = elm.Resistor().down().length(TOP / 2).label(f"R2'\n1,1 {OHM}", loc="bottom")
        r2.color(schem.ORANGE)
        mech_text = f"R2'·(1{MINUS}s)/s\npotencia mecánica"
        mech = elm.Resistor().down().toy(0).label(mech_text, loc="bottom")
        mech.color(schem.BLUE_LINE)
        elm.Line().left().tox(0)
        elm.Dot(open=True).label("neutro", loc="left")
        elm.Inductor2(loops=4).down().at(node.center).toy(0).label(f"Xm\n75 {OHM}", loc="bottom")
        elm.Label().at((0.2, TOP / 2)).label("V1 = 230,9 V", fontsize=SMALL, halign="left")
        i2_at = (r2.start[0] - 0.2, TOP - 0.7)
        elm.Label().at(i2_at).label(f"I2' {DOWN}", fontsize=SMALL, halign="right")
        im_at = (node.center[0] + 0.1, 0.6)
        elm.Label().at(im_at).label(f"Im {DOWN}", fontsize=SMALL, halign="left")
    return schem.to_svg(d)
