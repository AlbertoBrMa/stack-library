"""Esquema de la placa con ATmega328P (capítulo 16), separado de build.py por longitud.

Todo se une por etiquetas de red y símbolos de alimentación, sin cables largos: así el esquema se
lee por bloques (USB, conversor, reset, microcontrolador, conectores).
"""


from pathlib import Path

from kicad.schematic import Schematic

NAME = "atmega-board"
G = 1.27  # rejilla del esquema

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
L0805 = "Inductor_SMD:L_0805_2012Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
SOD123 = "Diode_SMD:D_SOD-123"
XTAL = "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"
USB_C = "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12"
ISP = "Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical"
HEADER = "Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical"
JUMPER = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
TQFP = "Package_QFP:TQFP-32_7x7mm_P0.8mm"
SOIC = "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"

# Patillas del ATmega328P-AU (TQFP-32) que salen por etiqueta, con el nombre de su red.
MCU_NETS = {
    "12": "PB0", "13": "PB1", "14": "PB2", "15": "MOSI", "16": "MISO", "17": "SCK",
    "7": "XTAL1", "8": "XTAL2", "23": "PC0", "24": "PC1", "25": "PC2", "26": "PC3",
    "27": "PC4", "28": "PC5", "29": "RESET", "30": "RXD", "31": "TXD", "32": "PD2",
    "1": "PD3", "2": "PD4", "9": "PD5", "10": "PD6", "11": "PD7",
}
MCU_LEFT = {"20": "AREF", "19": "ADC6", "22": "ADC7"}
J3_PINS = ["+5V", "PD2", "PD3", "PD4", "PD5", "PD6", "PD7", "PB0", "PB1", "PB2", "GND"]
J4_PINS = ["+5V", "PC5", "PC4", "PC3", "PC2", "PC1", "PC0", "ADC7", "ADC6", "GND"]

# Componentes de dos patillas en vertical: (símbolo, ref, valor, huella, arriba, abajo, x, y).
# «+5V» y «GND» son símbolos de alimentación; lo demás, etiquetas de red.
TWO_PIN = [
    ("Device:R", "R1", "5k1", R0603, "CC1", "GND", 40, 20),
    ("Device:R", "R2", "5k1", R0603, "CC2", "GND", 46, 20),
    ("Device:C", "C1", "10u", C0805, "+5V", "GND", 52, 20),
    ("Device:C", "C2", "100n", C0603, "+5V", "GND", 40, 90),
    ("Device:C", "C3", "100n", C0603, "V3", "GND", 46, 90),
    ("Device:C", "C4", "100n", C0603, "DTR", "DTR_C", 64, 90),
    ("Device:R", "R3", "10k", R0603, "+5V", "RESET", 84, 90),
    ("Device:C", "C5", "15p", C0603, "XTAL1", "GND", 196, 20),
    ("Device:C", "C6", "15p", C0603, "XTAL2", "GND", 202, 20),
    ("Device:C", "C7", "100n", C0603, "+5V", "GND", 196, 40),
    ("Device:C", "C8", "100n", C0603, "+5V", "GND", 202, 40),
    ("Device:L", "L1", "10u", L0805, "+5V", "AVCC", 196, 60),
    ("Device:C", "C9", "100n", C0603, "AVCC", "GND", 202, 60),
    ("Device:R", "R4", "10", R0603, "AVCC", "AVCC_RC", 208, 60),
    ("Device:C", "C10", "1u", C0603, "AVCC_RC", "GND", 214, 60),
    ("Device:C", "C11", "100n", C0603, "AREF", "GND", 220, 60),
    ("Device:R", "R5", "1k", R0603, "SCK", "LED_A", 196, 82),
]


def end(sch: Schematic, net: str, point: tuple[float, float], *, top: bool) -> None:
    """Une `point` a la red: símbolo de alimentación o etiqueta."""
    if net == "+5V":
        sch.power("power:+5V", point, rotation=0 if top else 180)
    elif net == "GND":
        sch.power("power:GND", point, rotation=180 if top else 0)
    else:
        sch.label(net, point)


def usb(sch: Schematic) -> None:
    j1 = sch.symbol("Connector:USB_C_Receptacle_USB2.0_16P", "J1", "USB-C",
                    (16 * G, 30 * G), footprint=USB_C)
    vbus, flag = j1.pin("A4"), (j1.pin("A4")[0] + 4 * G, j1.pin("A4")[1])
    sch.wire(vbus, flag)
    sch.power("power:+5V", flag)
    sch.power("power:PWR_FLAG", vbus)
    for pin, net in (("A5", "CC1"), ("B5", "CC2"), ("A6", "USB_DP"), ("B6", "USB_DP"),
                     ("A7", "USB_DM"), ("B7", "USB_DM")):
        sch.label(net, j1.pin(pin))
    for pin in ("A8", "B8"):
        sch.no_connect(j1.pin(pin))
    gnd = j1.pin("A1")
    sch.power("power:GND", gnd)
    sch.power("power:PWR_FLAG", gnd, rotation=180)
    sch.power("power:GND", j1.pin("SH"))
    sch.text("Malla del conector a masa", (8 * G, 54 * G))


def converter(sch: Schematic) -> None:
    u2 = sch.symbol("Interface_USB:CH340C", "U2", "CH340C", (40 * G, 66 * G), footprint=SOIC)
    sch.power("power:+5V", u2.pin("16"))
    sch.label("V3", u2.pin("4"))
    sch.power("power:GND", u2.pin("1"))
    for pin, net in (("5", "USB_DP"), ("6", "USB_DM"), ("2", "RXD"), ("3", "TXD"),
                     ("13", "DTR")):
        sch.label(net, u2.pin(pin))
    for pin in ("7", "8", "9", "10", "11", "12", "14", "15"):
        sch.no_connect(u2.pin(pin))


def reset(sch: Schematic) -> None:
    jp1 = sch.symbol("Jumper:SolderJumper_2_Bridged", "JP1", "debugWIRE", (74 * G, 100 * G),
                     footprint=JUMPER)
    sch.label("DTR_C", jp1.pin("1"))
    sch.label("RESET", jp1.pin("2"))
    d1 = sch.symbol("Diode:1N4148W", "D1", "1N4148W", (92 * G, 84 * G), footprint=SOD123)
    sch.power("power:+5V", d1.pin("K"))
    sch.label("RESET", d1.pin("A"))
    sch.text("Corta JP1 para usar debugWIRE", (64 * G, 106 * G))


def mcu(sch: Schematic) -> None:
    u1 = sch.symbol("MCU_Microchip_ATmega:ATmega328P-A", "U1", "ATmega328P-AU",
                    (140 * G, 60 * G), footprint=TQFP)
    sch.power("power:+5V", u1.pin("4"))
    sch.power("power:GND", u1.pin("3"))
    avcc = u1.pin("18")
    sch.label("AVCC", avcc)
    for pin, net in MCU_NETS.items():
        sch.label(net, u1.pin(pin))
    for pin, net in MCU_LEFT.items():
        sch.label(net, u1.pin(pin), angle=180)
    y1 = sch.symbol("Device:Crystal_GND24", "Y1", "16MHz 12pF", (180 * G, 14 * G),
                    footprint=XTAL)
    sch.label("XTAL2", y1.pin("1"))
    sch.label("XTAL1", y1.pin("3"))
    sch.power("power:GND", y1.pin("2"))
    # La salida del filtro de AVCC solo tiene pines pasivos: quien la alimenta es L1.
    flag = (226 * G, 56 * G)
    sch.label("AVCC", flag)
    sch.power("power:PWR_FLAG", flag)
    sch.text("AVCC: filtro LC de la hoja de datos, amortiguado con R4-C10", (190 * G, 72 * G))


def connectors(sch: Schematic) -> None:
    j2 = sch.symbol("Connector:AVR-ISP-6", "J2", "ISP", (110 * G, 112 * G), footprint=ISP)
    sch.power("power:+5V", j2.pin("2"))
    sch.power("power:GND", j2.pin("6"))
    for pin, net in (("1", "MISO"), ("3", "SCK"), ("4", "MOSI"), ("5", "RESET")):
        sch.label(net, j2.pin(pin))
    d2 = sch.symbol("Device:LED", "D2", "rojo", (196 * G, 92 * G), rotation=90,
                    footprint=LED0603)
    sch.label("LED_A", d2.pin("A"))
    sch.power("power:GND", d2.pin("K"))
    for ref, nets, x in (("J3", J3_PINS, 176), ("J4", J4_PINS, 206)):
        header = sch.symbol(f"Connector_Generic:Conn_01x{len(nets):02d}", ref, ref,
                            (x * G, 112 * G), footprint=HEADER.format(n=len(nets)))
        for number, net in enumerate(nets, start=1):
            point = header.pin(str(number))
            if net in {"+5V", "GND"}:
                stub = (point[0] - 4 * G, point[1])
                sch.wire(point, stub)
                sch.power(f"power:{net}", stub, rotation=90 if net == "+5V" else 270)
            else:
                sch.label(net, point, angle=180)


def schematic(out: Path) -> None:
    sch = Schematic(NAME, title="Placa con ATmega328P")
    usb(sch)
    converter(sch)
    reset(sch)
    mcu(sch)
    connectors(sch)
    for lib_id, ref, value, footprint, top, bottom, x, y in TWO_PIN:
        part = sch.symbol(lib_id, ref, value, (x * G, y * G), footprint=footprint)
        end(sch, top, part.pin("1"), top=True)
        end(sch, bottom, part.pin("2"), top=False)
    sch.write(out)
