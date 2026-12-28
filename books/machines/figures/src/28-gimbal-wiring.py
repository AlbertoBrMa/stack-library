"""Capítulo 28: el montaje del gimbal, con el ATmega328P, el DRV8313 y el AS5600."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, INK, MUTED, PLAIN, WARM


def draw() -> str:
    d = BlockDiagram(700, 400)
    pc = d.box(20, 40, 130, 60, "PC", ["USB-serie, 9600 bit/s"], tone=MUTED)
    mcu = d.box(230, 30, 180, 150, "ATmega328P", ["16 MHz, 5 V", "lazo a 2 kHz (Timer0)",
                                                  "PWM 31,4 kHz", "(Timer1 y Timer2)"],
                tone=ACCENT)
    d.arrow(pc.right(0.5), mcu.left(0.2), both=True)
    d.label(190, 50, "PD0, PD1", mono=True)
    drv = d.box(500, 30, 180, 150, "DRV8313", ["tres semipuentes", "VM = 12 V",
                                              "EN, nSLEEP, nRESET", "nFAULT → INT0"], tone=WARM)
    d.arrow(mcu.right(0.25), drv.left(0.25))
    d.label(455, 52, "PB1, PB2, PB3", mono=True)
    d.arrow(mcu.right(0.55), drv.left(0.55))
    d.label(455, 97, "PD3 a PD7", mono=True)
    d.arrow(drv.left(0.85), mcu.right(0.85))
    d.label(455, 142, "PD2", mono=True)
    motor = d.box(500, 260, 180, 110, "Motor 2804", ["12N14P, p = 7", "Rs 5 Ω, Ls 1,5 mH",
                                                    "imán diametral en el eje"], tone=PLAIN)
    d.arrow(drv.bottom(0.5), motor.top(0.5))
    d.label(600, 220, "fases a, b, c", anchor="start")
    sensor = d.box(230, 270, 180, 90, "AS5600", ["12 bits, dirección 0x36", "SF = 11: 0,286 ms"],
                   tone=ACCENT)
    d.arrow(mcu.bottom(0.5), sensor.top(0.5), both=True)
    d.label(328, 225, "I2C 400 kHz: PC4 (SDA), PC5 (SCL)", anchor="start", mono=True)
    d.arrow(motor.left(0.5), sensor.right(0.5), dashed=True)
    d.label(455, 297, "campo del imán", color=INK)
    d.box(20, 270, 130, 90, "Fuente", ["12 V, límite", "de 0,3 A"], tone=MUTED)
    d.arrow((85, 360), (85, 388), (692, 388), (692, 70), (680, 70))
    d.label(440, 378, "VM, 12 V", mono=True)
    return d.svg()
