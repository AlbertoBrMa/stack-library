"""Capítulo 20: el búfer circular de la UART, en anillo y como el array que lo guarda."""

from figures.queues import ring_buffer


def draw() -> str:
    return ring_buffer(
        8,
        {2: "'h'", 3: "'o'", 4: "'l'", 5: "'a'"},
        head=6,
        tail=2,
        head_label="cabeza",
        tail_label="cola",
        array_name="datos[8]",
        stacked=True,
    )
