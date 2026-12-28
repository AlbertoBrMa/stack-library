"""Capítulo 27: precios marginales nodales con L12 al límite (flujo óptimo en continua)."""

from figures.grid_flow import NETWORK_HEIGHT, NETWORK_WIDTH, reference_network
from figures.svg import Canvas

PRICES = {"N1": "49,82 €/MWh\nG1: 245,5 MW", "N2": "51,06 €/MWh", "N3": "50,45 €/MWh\nG3: 204,5 MW",
          "N4": "50,67 €/MWh", "N5": "50,60 €/MWh"}


def draw() -> str:
    c = Canvas(NETWORK_WIDTH, NETWORK_HEIGHT)
    reference_network(
        c,
        {"L12": "190,5 MW\nal límite"},
        PRICES,
        flows={"L12": 1},
        accent=frozenset({"L12", "N2"}),
    )
    return c.render()
