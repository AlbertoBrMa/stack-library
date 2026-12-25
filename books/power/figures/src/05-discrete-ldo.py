"""Capítulo 5: un LDO discreto (IRF9540N en serie, LM358 como amplificador de error y TL431)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

TOP = 5.0
X_FET = 4.0
X_REF = 1.8
Y_OP = 2.4
SMALL = 12
MU = "\N{MICRO SIGN}"


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceV().up().at((0, 0)).toy(TOP).label("Vent", loc="top")
        elm.Line().right().tox(X_FET)
        q = elm.PFet().theta(90).reverse().anchor("source").at((X_FET, TOP))
        elm.Label().at((q.center[0], TOP + 0.45)).label("M1  IRF9540N", fontsize=SMALL)
        elm.Line().right(1.4).at(q.drain)
        sal = elm.Dot().label("sal", loc="top")
        # Amplificador de error apuntando a la izquierda: su salida sube a la puerta.
        op = elm.Opamp(leads=True).left().anchor("out").at((q.gate[0], Y_OP))
        elm.Label().at((op.center[0] + 0.3, Y_OP)).label("LM358", fontsize=SMALL)
        elm.Line().up().at(op.out).toy(q.gate[1])
        # Divisor: el + del amplificador (in2, arriba al apuntar a la izquierda) va a fb.
        x_div = op.in2[0] + 1.2
        elm.Line().right().at(sal.center).tox(x_div)
        top_div = elm.Dot()
        elm.Resistor().down().toy(op.in2[1]).label("R1\n10 kΩ", loc="bottom")
        fb = elm.Dot()
        elm.Label().at((fb.center[0] - 0.35, fb.center[1] + 0.3)).label("fb", fontsize=SMALL)
        elm.Resistor().down().toy(0).label("R2\n10 kΩ", loc="bottom")
        elm.Line().left().at(fb.center).tox(op.in2[0])
        # Condensador de salida con su ESR y la carga.
        elm.Line().right(1.8).at(top_div.center)
        elm.Capacitor(polar=True).down().length(2.6).label(f"Cout\n22 {MU}F", loc="bottom")
        elm.Resistor().down().toy(0).label("ESR", loc="bottom", fontsize=SMALL)
        elm.Line().right(1.8).at((top_div.center[0] + 1.8, TOP))
        load = elm.Resistor().down().toy(0).label("carga\n10 Ω", loc="bottom")
        elm.Line().left().at(load.end).tox(0)
        # Referencia: TL431 de 2,5 V alimentado desde Vent con 1 kΩ; llega al - por debajo.
        elm.Resistor().down().at((X_REF, TOP)).toy(2.2).label("1 kΩ", loc="top", fontsize=SMALL)
        ref = elm.Dot().label("ref", loc="left")
        elm.Zener().down().toy(0).reverse().label("TL431\n2,5 V", loc="top")
        elm.Dot()
        elm.Dot().at((X_REF, TOP))
        elm.Line().right(0.4).at(op.in1)
        elm.Line().down().toy(0.9)
        elm.Line().left().tox(X_REF + 0.9)
        elm.Line().up().toy(ref.center[1])
        elm.Line().left().tox(X_REF)
        elm.Ground().theta(0).at((0.9, 0))
    return schem.to_svg(d)
