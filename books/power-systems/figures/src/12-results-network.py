"""Capítulo 12: los resultados del proyecto sobre el unifilar de la red de referencia."""

from figures.grid_flow import NETWORK_HEIGHT, NETWORK_WIDTH, reference_network
from figures.svg import Canvas

FLOWS = {"L12": (214.2, 59.7), "L13": (93.0, 24.8), "L24": (10.4, 4.8), "L34": (151.1, 43.2),
         "L35": (90.7, 26.2), "L45": (10.1, 2.9)}
VOLTAGES = {"N1": "1,023 p.u.", "N2": "0,970 p.u.", "N3": "1,001 p.u.", "N4": "0,974 p.u.",
            "N5": "0,973 p.u."}


def text(mw: float, load: float) -> str:
    return f"{abs(mw):.1f} MW\n{load:.1f} %".replace(".", ",")


def draw() -> str:
    c = Canvas(NETWORK_WIDTH, NETWORK_HEIGHT)
    reference_network(
        c,
        {name: text(mw, load) for name, (mw, load) in FLOWS.items()},
        VOLTAGES,
        flows={name: 1 if mw > 0 else -1 for name, (mw, _) in FLOWS.items()},
        accent=frozenset({"N2", "L12"}),
    )
    return c.render()
