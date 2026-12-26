"""Escalera de diagnóstico: un síntoma arriba y, debajo, preguntas que se responden con una medida.

Cada peldaño es una pregunta (columna izquierda); si la respuesta es «sí», una flecha lleva a la
conclusión de su derecha; si es «no», se baja al peldaño siguiente. Al final queda lo que hay que
mirar si ninguna pregunta ha dado positivo. La usan los capítulos de fallos típicos por familias
de *Fiabilidad y reparación*.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from figures import fit
from figures.blocks import BlockDiagram, Box
from figures.fit import PAD_X, TextTooWideError
from figures.style import ACCENT, MUTE, MUTED, PLAIN, SMALL_SIZE, WARM

GAP_Y = 30          # espacio vertical entre peldaños (ahí va la flecha del «no»)
GAP_X = 56          # espacio entre la pregunta y su conclusión (ahí va la flecha del «sí»)
MARGIN = 10
PAD_Y = 14


@dataclass(frozen=True)
class Rung:
    """Una pregunta con su medida y la conclusión si la respuesta es «sí»."""

    question: str
    detail: Sequence[str]
    verdict: str
    verdict_detail: Sequence[str] = ()
    yes: str = "sí"
    next: str = "no"


def box_height(lines: int) -> float:
    """Alto de una caja de la escalera con un título y `lines` líneas de detalle."""
    return fit.box_height(lines, PAD_Y)


def _check_fits(title: str, lines: Sequence[str], width: float) -> None:
    room = width - 2 * PAD_X
    fit.check_fits([title], room)
    fit.check_fits(lines, room, SMALL_SIZE)


def _rung_height(rung: Rung) -> float:
    return box_height(max(len(rung.detail), len(rung.verdict_detail)))


def ladder_height(rungs: Sequence[Rung], symptom_lines: int, fallback_lines: int) -> float:
    total = MARGIN + box_height(symptom_lines) + GAP_Y
    total += sum(_rung_height(r) + GAP_Y for r in rungs)
    return total + box_height(fallback_lines) + MARGIN


def diagnosis_ladder(
    symptom: str,
    symptom_detail: Sequence[str],
    rungs: Sequence[Rung],
    fallback: str,
    fallback_detail: Sequence[str] = (),
    *,
    width: float = 680,
    question_width: float = 330,
) -> str:
    """SVG de la escalera completa; lanza `TextTooWideError` si un texto no cabe en su caja."""
    verdict_width = width - 2 * MARGIN - question_width - GAP_X
    height = ladder_height(rungs, len(symptom_detail), len(fallback_detail))
    d = BlockDiagram(width, height)
    _check_fits(symptom, symptom_detail, width - 2 * MARGIN)
    top = d.box(MARGIN, MARGIN, width - 2 * MARGIN, box_height(len(symptom_detail)),
                symptom, symptom_detail, tone=ACCENT)
    above: Box = top
    y = top.y + top.h + GAP_Y
    x_question = MARGIN
    for index, rung in enumerate(rungs):
        _check_fits(rung.question, rung.detail, question_width)
        _check_fits(rung.verdict, rung.verdict_detail, verdict_width)
        h = _rung_height(rung)
        q = d.box(x_question, y, question_width, h, rung.question, rung.detail, tone=PLAIN)
        v = d.box(q.x + q.w + GAP_X, y, verdict_width, h, rung.verdict, rung.verdict_detail,
                  tone=WARM)
        d.arrow((q.center[0], above.y + above.h), q.top())
        if index:
            d.label(q.center[0] + 8, y - GAP_Y / 2, rungs[index - 1].next, anchor="start",
                    color=MUTE)
        d.arrow(q.right(), v.left())
        d.label(q.x + q.w + GAP_X / 2, q.center[1] - 10, rung.yes, color=MUTE)
        above = q
        y += h + GAP_Y
    _check_fits(fallback, fallback_detail, question_width)
    last = d.box(x_question, y, question_width, box_height(len(fallback_detail)),
                 fallback, fallback_detail, tone=MUTED)
    d.arrow((last.center[0], above.y + above.h), last.top())
    d.label(last.center[0] + 8, y - GAP_Y / 2, rungs[-1].next if rungs else "", anchor="start",
            color=MUTE)
    return d.svg()


__all__ = [
    "Rung",
    "TextTooWideError",
    "box_height",
    "diagnosis_ladder",
    "ladder_height",
]
