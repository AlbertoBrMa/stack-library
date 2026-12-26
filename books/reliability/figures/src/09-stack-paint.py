"""Capítulo 9: la pila pintada con 0xC5 y su marea máxima en la SRAM del ATmega328P."""

from figures.memmap import Region, memory_map
from figures.style import ACCENT, MUTED, PLAIN, WARM

# Como en la hoja de datos, la dirección baja arriba: la pila crece hacia arriba en el dibujo.


def draw() -> str:
    return memory_map(
        [
            Region(".data y .bss", "0x0100", detail="variables globales", tone=PLAIN),
            Region(
                "0xC5 0xC5 0xC5…", "__heap_start", height=78, detail="pintado y nunca tocado",
                note="margen que queda: 1165 bytes", tone=MUTED,
            ),
            Region(
                "pisado alguna vez", "marea máxima", height=58, detail="pintura borrada",
                note="lo más hondo que llegó la pila", tone=WARM, gap=True,
            ),
            Region(
                "pila en uso", "SP", height=50, detail="crece hacia 0x0100",
                note="direcciones de retorno, locales", tone=ACCENT,
            ),
        ],
        end="0x08FF",
    )
