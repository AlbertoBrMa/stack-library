"""Directivas de los bloques ```avr: qué se compila y cómo se cablea el banco de pruebas."""

import re
import shlex
from dataclasses import dataclass, field

DIRECTIVE = re.compile(r"^//\s*(?:([a-zñ0-9_-]+):\s*(.*)|(solo-compilar))\s*$")
NUMBER = r"(\d+(?:[.,]\d+)?)"
QUANTITY = re.compile(rf"^{NUMBER}\s*([a-zA-Z\u00b5\u03bc]*)$")
TIME_UNITS = {"s": 1.0, "ms": 1e-3, "us": 1e-6, "\u00b5s": 1e-6, "\u03bcs": 1e-6, "ns": 1e-9}
FREQ_UNITS = {"hz": 1.0, "khz": 1e3, "mhz": 1e6}
VOLT_UNITS = {"v": 1000.0, "mv": 1.0}
PIN = re.compile(r"^P([B-D])([0-7])$")
SETTING = re.compile(r"^(\w+)=(\S+)$")
ADC_CHANNEL = re.compile(r"^ADC([0-7])$")
INPUT_VALUE = "valor de entrada"
ADC_CHANNEL_NAME = "canal del ADC"
SPI_SETUP = "montaje SPI"
UART_TEXT = "texto de UART (solo ASCII, sin \\x00)"


@dataclass
class Block:
    index: int
    code: str
    file: str | None = None
    flags: list[str] = field(default_factory=list)
    extra: list[str] = field(default_factory=list)
    compile_only: bool = False
    frequency: int = 16_000_000
    simulate: str | None = None
    bench: list[str] = field(default_factory=list)


class DirectiveError(ValueError):
    def __init__(self, what: str, text: str) -> None:
        super().__init__(f"{what} no válido: {text!r}")


def quantity(text: str, units: dict[str, float], what: str) -> float:
    match = QUANTITY.match(text.strip())
    if match is None or match.group(2).lower() not in units:
        raise DirectiveError(what, text)
    return float(match.group(1).replace(",", ".")) * units[match.group(2).lower()]


def millivolts(text: str) -> str:
    return str(round(quantity(text, VOLT_UNITS, "valor de tensión")))


def pin(text: str) -> str:
    match = PIN.match(text.strip())
    if match is None:
        raise DirectiveError("pin", text)
    return match.group(1) + match.group(2)


def cycles(frequency: int, text: str) -> int:
    value = text.strip()
    if value.endswith("ciclos"):
        return int(value.removesuffix("ciclos"))
    return round(quantity(value, TIME_UNITS, "tiempo") * frequency)


def inputs(frequency: int, value: str) -> list[str]:
    options = []
    for item in value.split(";"):
        level, _, when = item.partition("@")
        name, _, state = level.partition("=")
        if state.strip() not in {"0", "1"}:
            raise DirectiveError(INPUT_VALUE, item)
        start = cycles(frequency, when) if when.strip() else 0
        options += ["-e", f"{pin(name)}={state.strip()}@{start}"]
    return options


def adc(frequency: int, value: str) -> list[str]:
    options = []
    for item in value.split(";"):
        level, _, when = item.partition("@")
        name, _, voltage = level.partition("=")
        match = ADC_CHANNEL.match(name.strip())
        if match is None:
            raise DirectiveError(ADC_CHANNEL_NAME, item)
        start = cycles(frequency, when) if when.strip() else 0
        options += ["-a", f"{match.group(1)}={millivolts(voltage)}@{start}"]
    return options


def spi(value: str) -> list[str]:
    words = value.split()
    if words == ["eco"]:
        return ["-x", "eco"]
    settings = {m.group(1): m.group(2) for w in words[1:] if (m := SETTING.match(w))}
    port = settings.get("salida", "")
    if words[:1] != ["74hc595"] or "latch" not in settings or not re.fullmatch(r"P[B-D]", port):
        raise DirectiveError(SPI_SETUP, value)
    return ["-x", f"595:{pin(settings['latch'])}:{port[1]}"]


def uart_text(value: str) -> str:
    """Traduce los escapes (\\n, \\r...); el banco recibe el texto por argv, sin bytes nulos."""
    if not value.isascii():
        raise DirectiveError(UART_TEXT, value)
    text = value.encode("ascii").decode("unicode_escape")
    if "\0" in text or not text.isascii():
        raise DirectiveError(UART_TEXT, value)
    return text


def bench_option(frequency: int, name: str, value: str) -> list[str]:
    if name == "avcc":
        return ["-v", millivolts(value)]
    if name == "adc":
        return adc(frequency, value)
    if name == "entrada":
        return inputs(frequency, value)
    if name == "puente":
        source, _, target = value.partition("->")
        return ["-p", f"{pin(source)}:{pin(target)}"]
    if name == "uart-entrada":
        return ["-u", uart_text(value)]
    if name == "i2c-eeprom":
        return ["-i", str(int(value, 0))]
    if name == "spi":
        return spi(value)
    raise DirectiveError("directiva", name)


def parse_block(index: int, code: str) -> Block:
    block = Block(index, code)
    pending: list[tuple[str, str]] = []
    for line in code.splitlines():
        match = DIRECTIVE.match(line.strip())
        if match is None:
            break
        name, value = match.group(1) or match.group(3), (match.group(2) or "").strip()
        if name == "archivo":
            block.file = value
        elif name == "cc":
            block.flags += shlex.split(value)
        elif name == "con":
            block.extra += value.split()
        elif name == "solo-compilar":
            block.compile_only = True
        elif name == "f_cpu":
            block.frequency = round(quantity(value, FREQ_UNITS, "valor de frecuencia"))
        elif name == "simular":
            block.simulate = value
        else:
            pending.append((name, value))
    # Los tiempos se pasan a ciclos con la frecuencia, que puede venir en cualquier línea.
    for name, value in pending:
        block.bench += bench_option(block.frequency, name, value)
    return block
