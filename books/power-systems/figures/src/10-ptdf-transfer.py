"""Capítulo 10: cómo se reparte por la red un intercambio de G3 a N2 (PTDF del capítulo)."""

from figures.grid_flow import NETWORK_HEIGHT, NETWORK_WIDTH, reference_network
from figures.svg import Canvas

PTDF = {"L12": 0.359, "L13": -0.359, "L24": -0.641, "L34": 0.458, "L35": 0.183, "L45": -0.183}


def percent(value: float) -> str:
    return f"{abs(value) * 100:.1f} %".replace(".", ",")


def draw() -> str:
    c = Canvas(NETWORK_WIDTH, NETWORK_HEIGHT)
    reference_network(
        c,
        {name: percent(v) for name, v in PTDF.items()},
        {"N3": "entra el 100 %", "N2": "sale el 100 %"},
        flows={name: 1 if v > 0 else -1 for name, v in PTDF.items()},
        accent=frozenset({"N2", "N3"}),
    )
    return c.render()
