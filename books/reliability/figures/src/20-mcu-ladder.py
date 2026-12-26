"""Capítulo 20: la escalera de diagnóstico de una placa con ATmega328P."""

from figures.rel_families import Rung, diagnosis_ladder

RUNGS = [
    Rung("¿VCC y AVCC bien en el chip?", ["multímetro en las patillas del chip"],
         "Alimentación", ["capítulo 17"], yes="no", next="sí"),
    Rung("¿El ISP lee la firma 1E 95 0F?", ["con SCK lento: -B en avrdude"],
         "Reloj, reset o fuses", ["reloj externo, RSTDISBL, DWEN"], yes="no", next="sí"),
    Rung("¿La flash verifica?", ["avrdude -U flash:v contra el HEX"],
         "Flash corrupta", ["o bootloader borrado: regrabar"], yes="no", next="sí"),
    Rung("¿MCUSR registra resets?", ["la causa de cada arranque, guardada"],
         "WDRF, BORF o EXTRF", ["watchdog, brown-out o patilla"], yes="sí"),
    Rung("¿Arranques con MCUSR a 0?", ["y periféricos ya configurados"],
         "Salto a la dirección 0", ["ISR que falta o pila corrupta"], yes="sí"),
]


def draw() -> str:
    return diagnosis_ladder(
        "La placa no hace nada o se reinicia",
        ["primero los instrumentos, luego lo que cuenta el chip"],
        RUNGS,
        "Hardware sano: es el programa",
        ["su lógica, no su arranque"],
    )
