"""Capítulo 1: el efecto de carga (un Thévenin cargado por la entrada de la etapa siguiente)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        source = elm.SourceV().up().label("Vs")
        elm.Dot().label("s", loc="left")
        rs = elm.Resistor().right().label("Rs")
        out = elm.Dot(open=True).label("a", loc="top")
        elm.Line().right(d.unit * 1.4)
        rin = elm.Resistor().down().label("Rin", loc="bottom")
        ret = elm.Line().left(d.unit * 1.4)
        elm.Dot(open=True)
        elm.Line().left().tox(source.start)
        gnd = elm.Ground().theta(0).at(source.start)
        elm.Label().at(ret.center).label("0 V", loc="bottom", color=schem.GRAY)
        for parts, name in (([source, rs, out, gnd], "etapa 1 (Thévenin)"), ([rin], "etapa 2")):
            stage = elm.EncircleBox(parts, padx=0.35, pady=0.45).linestyle("--").color(schem.GRAY)
            stage.label(name, loc="top", color=schem.GRAY)
    return schem.to_svg(d)
