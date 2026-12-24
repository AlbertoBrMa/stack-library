"""Capítulo 9: el circuito de la mesa (pilas de 9 V y 3 V, cinco resistencias) y sus tres mallas."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery

HEIGHT = 4.5
SPAN = 4.2


def draw() -> str:
    with schem.drawing() as d:
        left = battery("9 V", HEIGHT)
        r1 = elm.Resistor().right().length(SPAN).label("R1").label("1 kΩ", loc="bottom")
        a = elm.Dot().label("A", loc="top")
        r3 = elm.Resistor().right().length(SPAN).label("R3").label("2,2 kΩ", loc="bottom")
        b = elm.Dot().label("B", loc="top")
        r4 = elm.Resistor().right().length(SPAN).label("R4").label("1 kΩ", loc="bottom")
        d.here = left.start
        bottoms = [elm.Line().right(SPAN) for _ in range(3)]
        right = battery("3 V", HEIGHT, loc="bottom")
        r2 = elm.Resistor().down().length(HEIGHT).at(a.center).label("R2").label(
            "1 kΩ", loc="bottom",
        )
        r5 = elm.Resistor().down().length(HEIGHT).at(b.center).label("R5").label(
            "1 kΩ", loc="bottom",
        )
        elm.Dot().at(r2.end)
        elm.Dot().at(r5.end)
        elm.Ground().theta(0).at(left.start).label("masa", loc="left")
        meshes = ((r1, r2, bottoms[0], left), (r3, r5, bottoms[1], r2), (r4, right, bottoms[2], r5))
        for k, sides in enumerate(meshes, start=1):
            elm.LoopCurrent(list(sides), pad=1.15).color(schem.BLUE_LINE).label(
                f"I{k}", fontsize=12,
            )
            middle = bottoms[k - 1].center
            elm.Label().at((middle.x, middle.y - 0.7)).label(f"malla {k}", fontsize=12)
    return schem.to_svg(d)
