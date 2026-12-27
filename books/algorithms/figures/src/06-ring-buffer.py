"""Capítulo 6: la cola circular tras dar la vuelta, en anillo y como el array que la guarda."""

from figures.queues import ring_buffer


def draw() -> str:
    return ring_buffer(
        8,
        {6: "3", 7: "4", 0: "5", 1: "6"},
        head=6,
        tail=2,
        head_label="inicio",
        tail_label="fin",
        array_name="datos[8]",
        stacked=True,
    )
