"""Capítulo 25: el orden de las verificaciones previas de la GUÍA-BT-ANEXO 4."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTED, PLAIN, WARM

W, BOX_H, GAP = 560.0, 44.0, 12.0
X0 = 40.0
NO_VOLTAGE = (
    ("continuidad de los conductores de protección", "ohmímetro, ≈ 200 mA"),
    ("resistencia de tierra", "telurómetro, puente de medida abierto"),
    ("resistencia de aislamiento", "megóhmetro, 500 V de continua"),
    ("rigidez dieléctrica, si procede", "2U + 1000 V, 1 minuto"),
)
LIVE = (
    ("corrientes de fuga", "pinza sobre fase y neutro"),
    ("impedancia de bucle o tensión de contacto", "medidor de bucle"),
    ("disparo de los diferenciales", "0,5 · IΔn, IΔn, 2 · IΔn y 5 · IΔn"),
    ("secuencia de fases", "solo en trifásica"),
)


def _column(d: BlockDiagram, y: float, steps: tuple[tuple[str, str], ...]) -> float:
    for title, detail in steps:
        box = d.box(X0 + 20, y, W - 40, BOX_H, title, [detail], tone=PLAIN)
        y = box.y + BOX_H + GAP
        if (title, detail) != steps[-1]:
            d.arrow(box.bottom(), (box.bottom()[0], y))
    return y


def draw() -> str:
    d = BlockDiagram(640, 810)
    exam = d.box(X0, 20, W, BOX_H, "verificación por examen", ["sin medir, sin tensión"],
                 tone=ACCENT)
    top = exam.y + BOX_H + 24
    d.arrow(exam.bottom(), (exam.bottom()[0], top))
    group_h = 40 + 4 * BOX_H + 3 * GAP + 16
    d.group(X0, top, W, group_h, "ensayos sin tensión", tone=MUTED)
    _column(d, top + 40, NO_VOLTAGE)
    live_top = top + group_h + 24
    d.arrow((X0 + W / 2, top + group_h), (X0 + W / 2, live_top))
    d.group(X0, live_top, W, group_h, "ensayos con tensión", tone=WARM)
    _column(d, live_top + 40, LIVE)
    end_y = live_top + group_h + 24
    d.arrow((X0 + W / 2, live_top + group_h), (X0 + W / 2, end_y))
    cert = d.box(X0, end_y, W, BOX_H, "certificado de instalación",
                 ["empresa instaladora (todas las instalaciones)"], tone=ACCENT)
    oca_y = end_y + BOX_H + 24
    d.arrow(cert.bottom(), (cert.bottom()[0], oca_y), dashed=True)
    d.box(X0, oca_y, W, BOX_H, "inspección inicial de un organismo de control",
          ["solo las de la ITC-BT-05, apartado 4.1"], tone=MUTED)
    return d.svg()
