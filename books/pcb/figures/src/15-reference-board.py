"""Capítulo 15: diagrama de bloques de la placa de referencia con ATmega328P."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, PLAIN, WARM


def draw() -> str:
    d = BlockDiagram(660, 420)
    usb = d.box(10, 40, 120, 110, "USB-C", ["CC1, CC2: 5,1 kΩ", "a masa", "VBUS: 5 V"], tone=WARM)
    ch_lines = ["UD+ (5), UD\N{MINUS SIGN} (6)", "V3 (4): 100 nF", "VCC (16): 100 nF"]
    ch = d.box(190, 40, 150, 110, "CH340C", ch_lines)
    mcu_lines = [
        "TQFP-32, 5 V", "VCC 4, 6: 100 nF cada uno", "AVCC 18: filtro LC", "AREF 20: 100 nF",
    ]
    mcu = d.box(400, 150, 170, 150, "ATmega328P-AU", mcu_lines, tone=ACCENT)
    xtal = d.box(190, 250, 150, 70, "Cristal 16 MHz", ["XTAL1 (7), XTAL2 (8)", "C1 = C2 = 15 pF"])
    isp_lines = ["MISO 16, SCK 17,", "MOSI 15, RESET 29"]
    isp = d.box(440, 340, 130, 64, "ISP 2\N{MULTIPLICATION SIGN}3", isp_lines, tone=PLAIN)
    led = d.box(590, 160, 64, 64, "LED", ["PB5 (17)", "1 kΩ"], tone=PLAIN)
    rst_lines = ["10 kΩ a VCC, 1N4148", "100 nF desde DTR#"]
    rst = d.box(400, 40, 170, 70, "RESET (29)", rst_lines, tone=PLAIN)
    d.arrow(usb.right(0.3), ch.left(0.3), both=True, color=BLUE)
    d.label(160, 62, "D+/D\N{MINUS SIGN}", color=BLUE)
    d.arrow(ch.right(0.3), rst.left(0.5))
    d.label(370, 54, "DTR# (13)")
    d.arrow(ch.bottom(0.7), (ch.bottom(0.7)[0], 175), (400, 175))
    d.label(330, 190, "TXD (2) \N{RIGHTWARDS ARROW} RXD PD0 (30)")
    d.arrow((400, 215), (250, 215), (250, 150))
    d.label(330, 230, "RXD (3) \N{LEFTWARDS ARROW} TXD PD1 (31)")
    d.arrow(rst.bottom(), mcu.top())
    d.line(xtal.right(), (400, xtal.right()[1]))
    d.line(mcu.right(0.4), led.left(0.6))
    d.arrow(mcu.bottom(0.5), isp.top(0.35), both=True)
    d.line(usb.bottom(), (70, 370), (400, 370))
    d.label(230, 384, "5 V de VBUS a CH340C, ATmega, AVCC (filtrado) e ISP")
    return d.svg()
