"""Capítulo 4: un esquema jerárquico (hoja raíz con cuatro hojas hijas unidas por sus pines)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, MUTE, MUTED, PLAIN, WARM


def draw() -> str:
    d = BlockDiagram(640, 350)
    d.group(10, 10, 620, 330, "Hoja raíz: placa con ATmega328P", tone=MUTED)
    power = d.box(
        25,
        70,
        165,
        110,
        "Alimentación",
        ["power.kicad_sch", "USB-C, 5 V,", "desacoplo general"],
        tone=WARM,
    )
    mcu = d.box(
        240,
        70,
        165,
        110,
        "Microcontrolador",
        ["mcu.kicad_sch", "ATmega328P, cristal,", "reset, ISP"],
        tone=ACCENT,
    )
    usb = d.box(475, 70, 140, 110, "USB-serie", ["usb_serial", ".kicad_sch", "CH340C"], tone=PLAIN)
    sensor = d.box(240, 240, 165, 76, "Sensor", ["sensor.kicad_sch", "NTC y su filtro"], tone=PLAIN)
    d.arrow(power.right(0.5), mcu.left(0.5), color=BLUE)
    d.label(215, 112, "VBUS", color=BLUE, mono=True)
    d.arrow(mcu.right(0.3), usb.left(0.3), both=True, color=BLUE)
    d.label(440, 82, "TXD/RXD", color=BLUE, mono=True)
    d.arrow(usb.left(0.75), mcu.right(0.75), color=BLUE)
    d.label(440, 141, "DTR", color=BLUE, mono=True)
    d.arrow(sensor.top(), mcu.bottom(), color=BLUE)
    d.label(370, 210, "NTC_OUT", color=BLUE, mono=True)
    d.label(115, 236, "Las flechas azules son pines", color=MUTE)
    d.label(115, 254, "de hoja, con una etiqueta", color=MUTE)
    d.label(115, 272, "jerárquica dentro de cada hija.", color=MUTE)
    d.label(115, 300, "+5V y GND no necesitan cable:", color=MUTE)
    d.label(115, 318, "sus símbolos son globales.", color=MUTE)
    return d.svg()
