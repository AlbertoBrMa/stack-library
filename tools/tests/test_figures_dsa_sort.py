"""Tests de las trazas de casillas de la parte de buscar y ordenar."""

from figures.dsa import CELL_H
from figures.dsa_sort import (
    INDICES_ABOVE,
    INDICES_BELOW,
    POINTERS_ABOVE,
    Step,
    array_steps,
    span,
    steps_height,
)
from figures.svg import Canvas


def test_height_of_plain_rows() -> None:
    steps = [Step("a", ["1", "2"]), Step("b", ["2", "1"])]
    assert steps_height(steps, gap=10) == 2 * CELL_H + 10


def test_height_counts_pointers_and_indices() -> None:
    steps = [Step("a", ["1"], pointers={0: "i"}, indices=True), Step("b", ["1"], indices=True)]
    expected = POINTERS_ABOVE + CELL_H + INDICES_BELOW + 12 + INDICES_ABOVE + CELL_H
    assert steps_height(steps) == expected


def test_empty_trace_has_no_height() -> None:
    assert steps_height([]) == 0


def test_array_steps_returns_its_height_and_draws_labels() -> None:
    canvas = Canvas(400, 200)
    steps = [Step("paso 1", ["3", "1"], note="nota"), Step("paso 2", ["1", "3"], pointers={0: "j"})]
    height = array_steps(canvas, 0, 0, steps)
    assert height == steps_height(steps)
    svg = canvas.render()
    assert ">paso 1<" in svg
    assert ">nota<" in svg
    assert ">j<" in svg
    assert svg.count("<rect") == 4


def test_span_draws_bracket_and_label() -> None:
    canvas = Canvas(200, 60)
    span(canvas, 10, 90, 30, "run 1")
    svg = canvas.render()
    assert "<polyline" in svg
    assert ">run 1<" in svg
