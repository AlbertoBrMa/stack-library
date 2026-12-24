"""Capítulo 9: el mapa de la memoria de datos del ATmega328P (figura 8-3 de la hoja de datos)."""

from figures.memmap import Region, memory_map
from figures.style import ACCENT, WARM

# Como en la hoja de datos, la dirección 0 arriba; a la izquierda, la primera de cada región.


def draw() -> str:
    return memory_map(
        [
            Region("Registros de la CPU", "0x0000", detail="32: R0..R31", tone=ACCENT),
            Region("E/S", "0x0020", detail="64 registros", note="PORTB, SREG, SPL…", tone=WARM),
            Region(
                "E/S extendida", "0x0060", detail="160 registros", note="UDR0, TCCR1B…", tone=WARM,
            ),
            Region("SRAM", "0x0100", height=72, detail="2048 bytes", note="variables y pila"),
        ],
        end="0x08FF",
    )
