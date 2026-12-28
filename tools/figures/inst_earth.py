"""Piezas de figura de la parte III de *Instalaciones eléctricas y protecciones* (capítulos 10-14).

`earthing_scheme` dibuja un esquema de conexión a tierra completo (TT, TN-S, TN-C-S o IT): el
secundario del transformador, los conductores, un receptor con su masa en defecto y las tomas de
tierra, con el bucle de la corriente de defecto resaltado. `electrode` es una toma de tierra con su
resistencia, y `soil` el terreno común a todas.
"""

from dataclasses import dataclass
from typing import Final, Literal

from figures.grid_oneline import CENTERED, LABEL, LABEL_GAP, MUTED_CENTERED, fault_mark, ground
from figures.inst_symbols import bond, junction
from figures.style import BLUE, MUTE, PLAIN, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, Point, TextStyle

type Scheme = Literal["TT", "TN-S", "TN-C-S", "IT"]

SOURCE_BOX: Final = (30.0, 40.0, 90.0, 150.0)   # x, y, ancho, alto del transformador
WIRE_END: Final = 600.0
WIRE_Y: Final = {"L1": 60.0, "L2": 80.0, "L3": 100.0, "N": 125.0, "PE": 150.0}
LOAD_BOX: Final = (450.0, 185.0, 130.0, 75.0)   # la masa del receptor
SOIL_Y: Final = 330.0
RES_W: Final = 12.0
RES_H: Final = 30.0
PATH_WIDTH: Final = 3.0
SPLIT_X: Final = 330.0                          # dónde el PEN se separa en N y PE (TN-C-S)
CAP_X: Final = 300.0                            # capacidades a tierra del IT
CAP_STEP: Final = 34.0
NOTE: Final = MUTED_CENTERED
RIGHT_NOTE: Final = TextStyle(size=SMALL_SIZE, anchor="end", color=MUTE)
WARM_BOX: Final = Tone(YEL_BG, YEL)


@dataclass(frozen=True)
class Labels:
    neutral_earth: str = "RB"
    load_earth: str = "RA"
    impedance: str = "Z"


def resistor(c: Canvas, x: float, top: float, label: str) -> float:
    """Resistencia vertical (rectángulo) que empieza en (x, top); devuelve su extremo de abajo."""
    c.rect(x - RES_W / 2, top, RES_W, RES_H, radius=1)
    if label:
        c.text(x + RES_W / 2 + LABEL_GAP / 2, top + RES_H / 2, label, LABEL)
    return top + RES_H


def electrode(c: Canvas, x: float, top: float, label: str) -> None:
    """Toma de tierra: un tramo, la resistencia de tierra y el símbolo de tierra en el terreno."""
    c.line([(x, top), (x, SOIL_Y - RES_H - 20)])
    bottom = resistor(c, x, SOIL_Y - RES_H - 20, label)
    c.line([(x, bottom), (x, SOIL_Y)])
    ground(c, x, SOIL_Y)


def soil(c: Canvas, x1: float, x2: float, text: str = "terreno") -> None:
    bond(c, [(x1, SOIL_Y + 14), (x2, SOIL_Y + 14)])
    c.text((x1 + x2) / 2, SOIL_Y + 28, text, NOTE)


def _wires(c: Canvas, scheme: Scheme) -> None:
    x, y, w, h = SOURCE_BOX
    c.rect(x, y, w, h, tone=PLAIN)
    c.text(x + w / 2, y + h / 2 - 8, "secundario", CENTERED)
    c.text(x + w / 2, y + h / 2 + 8, "del trafo", CENTERED)
    names = ["L1", "L2", "L3"]
    names += ["PEN"] if scheme == "TN-C-S" else ["N"]
    for name in names:
        wy = WIRE_Y["N" if name == "PEN" else name]
        end = SPLIT_X if name == "PEN" else WIRE_END
        c.line([(x + w, wy), (end, wy)])
        c.text(x + w + 6, wy - 8, name, LABEL)
    if scheme == "TN-C-S":
        c.line([(SPLIT_X, WIRE_Y["N"]), (WIRE_END, WIRE_Y["N"])])
        c.line([(SPLIT_X, WIRE_Y["N"]), (SPLIT_X, WIRE_Y["PE"]), (WIRE_END, WIRE_Y["PE"])])
        junction(c, SPLIT_X, WIRE_Y["N"])
        c.text(SPLIT_X + 6, WIRE_Y["N"] - 8, "N", LABEL)
        c.text(SPLIT_X + 6, WIRE_Y["PE"] - 8, "PE", LABEL)
    if scheme == "TN-S":
        c.line([(x + w, WIRE_Y["PE"]), (WIRE_END, WIRE_Y["PE"])])
        c.text(x + w + 6, WIRE_Y["PE"] - 8, "PE", LABEL)


def _neutral_point(c: Canvas, scheme: Scheme, labels: Labels) -> float:
    """Puesta a tierra del neutro junto al transformador; devuelve la x de su toma."""
    x = SOURCE_BOX[0] + SOURCE_BOX[2] + 30
    junction(c, x, WIRE_Y["N"])
    if scheme == "TN-S":
        c.line([(x, WIRE_Y["N"]), (x, WIRE_Y["PE"])])
        junction(c, x, WIRE_Y["PE"])
    top = WIRE_Y["PE"] if scheme == "TN-S" else WIRE_Y["N"]
    if scheme == "IT":
        c.line([(x, top), (x, top + 20)])
        c.rect(x - RES_W, top + 20, 2 * RES_W, RES_H, tone=WARM_BOX, radius=1)
        c.text(x, top + 20 + RES_H / 2, labels.impedance, CENTERED)
        top += 20 + RES_H
    electrode(c, x, top, labels.neutral_earth)
    return x


def _load(c: Canvas, scheme: Scheme, labels: Labels) -> Point:
    """Receptor monofásico (L1 y N) con su masa; devuelve el punto del defecto en la masa."""
    lx, ly, lw, lh = LOAD_BOX
    c.rect(lx, ly, lw, lh, tone=PLAIN)
    c.text(lx + lw / 2, ly + lh - 14, "masa", MUTED_CENTERED)
    phase_x, neutral_x = lx + 40, lx + 80
    c.line([(phase_x, WIRE_Y["L1"]), (phase_x, ly + 12)])
    junction(c, phase_x, WIRE_Y["L1"])
    c.line([(neutral_x, WIRE_Y["N"]), (neutral_x, ly + 12)])
    junction(c, neutral_x, WIRE_Y["N"])
    c.rect(phase_x - 10, ly + 12, neutral_x - phase_x + 20, 18, radius=2)
    c.text((phase_x + neutral_x) / 2, ly + 21, "carga", CENTERED)
    pe_x = lx + lw - 15
    if scheme in ("TN-S", "TN-C-S"):
        c.line([(pe_x, WIRE_Y["PE"]), (pe_x, ly)])
        junction(c, pe_x, WIRE_Y["PE"])
    else:
        electrode(c, lx + lw / 2, ly + lh, labels.load_earth)
    return (lx, ly + 36)


def _fault_path(c: Canvas, scheme: Scheme, neutral_x: float, fault: Point) -> None:
    lx, ly, lw, lh = LOAD_BOX
    phase_x = lx + 40
    inner = ly + lh - 6
    start = [(neutral_x, WIRE_Y["L1"]), (phase_x - 6, WIRE_Y["L1"]), (phase_x - 6, fault[1]),
             (lx + 8, fault[1]), (lx + 8, inner)]
    if scheme in ("TN-S", "TN-C-S"):
        pe_x = lx + lw - 15
        back_y = WIRE_Y["PE"] + 6
        if scheme == "TN-C-S":
            back = [(SPLIT_X + 6, back_y), (SPLIT_X + 6, WIRE_Y["N"] + 6),
                    (neutral_x, WIRE_Y["N"] + 6)]
        else:
            back = [(neutral_x + 6, back_y), (neutral_x + 6, WIRE_Y["N"] + 6)]
        path = [*start, (pe_x + 6, inner), (pe_x + 6, back_y), *back]
    else:
        ra_x = lx + lw / 2 - 14
        rb_x = neutral_x - 14
        path = [*start, (ra_x, inner), (ra_x, SOIL_Y + 6), (rb_x, SOIL_Y + 6),
                (rb_x, WIRE_Y["N"] + 6)]
    c.arrow(path, color=BLUE, width=PATH_WIDTH)
    _fault(c, fault)


def _fault(c: Canvas, fault: Point) -> None:
    fault_mark(c, fault[0] + 4, fault[1])
    c.text(fault[0] - 6, fault[1] - 6, "defecto", TextStyle(size=SMALL_SIZE, anchor="end",
                                                             color=BLUE))


def _capacitances(c: Canvas, *, path: bool) -> None:
    """Capacidades de las fases a tierra (IT) y, con `path`, la vuelta del primer defecto."""
    plate, gap = 14.0, 6.0
    for k, name in enumerate(("L1", "L2", "L3")):
        x = CAP_X + k * CAP_STEP
        top = SOIL_Y - 70
        c.line([(x, WIRE_Y[name]), (x, top)], color=MUTE, width=THIN)
        c.circle(x, WIRE_Y[name], 2.5, fill=MUTE)
        c.line([(x - plate / 2, top), (x + plate / 2, top)], color=MUTE)
        c.line([(x - plate / 2, top + gap), (x + plate / 2, top + gap)], color=MUTE)
        c.line([(x, top + gap), (x, SOIL_Y)], color=MUTE, width=THIN)
    c.text(CAP_X - 12, SOIL_Y - 67, "capacidades", RIGHT_NOTE)
    c.text(CAP_X - 12, SOIL_Y - 51, "a tierra", RIGHT_NOTE)
    if path:
        lx, ly, lw, lh = LOAD_BOX
        ra_x = lx + lw / 2 - 14
        x2 = CAP_X + CAP_STEP + 8
        phase_x = lx + 34
        c.arrow([(phase_x, WIRE_Y["L1"] + 6), (phase_x, ly + 36), (lx + 8, ly + 36),
                 (lx + 8, ly + lh - 6), (ra_x, ly + lh - 6), (ra_x, SOIL_Y + 6),
                 (x2, SOIL_Y + 6), (x2, WIRE_Y["L2"] + 6)], color=BLUE, width=PATH_WIDTH,
                dashed=True)


def earthing_scheme(
    c: Canvas, scheme: Scheme, *, labels: Labels | None = None, path: bool = True,
) -> None:
    """Esquema completo con el bucle de defecto (si `path`); IT no dibuja bucle: no lo hay."""
    names = labels or Labels()
    _wires(c, scheme)
    neutral_x = _neutral_point(c, scheme, names)
    fault = _load(c, scheme, names)
    soil(c, SOURCE_BOX[0], WIRE_END)
    if scheme == "IT":
        _capacitances(c, path=path)
        _fault(c, fault)
    elif path:
        _fault_path(c, scheme, neutral_x, fault)
    else:
        _fault(c, fault)


def zone(c: Canvas, box: tuple[float, float, float, float], label: str, tone: Tone) -> None:
    """Volumen o zona de un local especial (baño, piscina): recuadro discontinuo con su número."""
    x, y, w, h = box
    c.rect(x, y, w, h, tone=tone, radius=0, dashed=True, width=THIN)
    c.text(x + w / 2, y + h / 2, label, TextStyle(weight="bold", color=tone.stroke))


def span(c: Canvas, x0: float, x1: float, y: float, text: str) -> None:
    """Cota horizontal con flechas en los dos extremos y el texto encima."""
    c.arrow([(x0, y), (x1, y)], color=MUTE, width=THIN, start=True)
    c.text((x0 + x1) / 2, y - 10, text, NOTE)


def rise(c: Canvas, x: float, y0: float, y1: float, text: str) -> None:
    """Cota vertical (de y0 a y1) con el texto a la izquierda."""
    c.arrow([(x, y0), (x, y1)], color=MUTE, width=THIN, start=True)
    c.text(x - 6, (y0 + y1) / 2, text, RIGHT_NOTE)


__all__ = ["LOAD_BOX", "SOIL_Y", "WIRE_Y", "Labels", "Scheme", "earthing_scheme", "electrode",
           "resistor", "rise", "soil", "span", "zone"]
