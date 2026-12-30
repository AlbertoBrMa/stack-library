import pytest
from figures.la_matrix import (
    CELL_H,
    RaggedMatrixError,
    column_marks,
    entries,
    entry,
    matrix,
    operator,
    pair_text,
    row_marks,
)
from figures.style import ACCENT
from figures.svg import Canvas
from grid_svg import elements, texts


def test_entry_uses_comma_and_typographic_minus() -> None:
    assert entry(-0.5) == "\N{MINUS SIGN}0,5"
    assert entry(-0.0) == "0"
    assert entry(2.0 / 3.0, 3) == "0,667"


def test_entries_and_pairs() -> None:
    assert entries([[1.0, -2.5], [0.0, 3.0]]) == [["1", "\N{MINUS SIGN}2,5"], ["0", "3"]]
    assert pair_text((2.0, -1.0)) == "(2, \N{MINUS SIGN}1)"
    assert pair_text((1.5, 0.5)) == "(1,5; 0,5)"
    assert pair_text((2.9999999, -1.0000001), 0) == "(3, \N{MINUS SIGN}1)"


def test_matrix_writes_every_entry_in_row_order() -> None:
    c = Canvas(300, 100)
    box = matrix(c, 10, 10, [["1", "2"], ["3", "4"]])
    assert texts(c) == ["1", "2", "3", "4"]
    assert box.height == pytest.approx(2 * CELL_H) and box.x == 10


def test_ragged_rows_are_rejected() -> None:
    with pytest.raises(RaggedMatrixError):
        matrix(Canvas(100, 100), 0, 0, [["1", "2"], ["3"]])


def test_marks_paint_only_the_marked_cells() -> None:
    c = Canvas(300, 100)
    matrix(c, 0, 0, [["1", "2"], ["3", "4"]], marks=row_marks(1, 2, ACCENT))
    assert len(elements(c, "rect")) == 2
    assert column_marks(0, 3, ACCENT).keys() == {(0, 0), (1, 0), (2, 0)}


def test_operator_goes_after_the_box() -> None:
    c = Canvas(300, 100)
    box = matrix(c, 0, 0, [["1"]])
    nxt = operator(c, box, "=")
    assert texts(c)[-1] == "=" and nxt > box.right
