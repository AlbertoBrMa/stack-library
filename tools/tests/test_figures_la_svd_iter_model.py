import pytest
from figures.la_svd_iter_model import (
    TOLERANCE,
    box,
    cg_history,
    fill_pattern,
    laplace_pattern,
    relaxation_history,
)


def test_pattern_and_fill_of_the_chapter() -> None:
    rows = laplace_pattern(40)
    assert sum(len(r) for r in rows) == 7840
    assert sum(len(r) for r in fill_pattern(rows)) == 126478
    assert laplace_pattern(2) == [{0, 1, 2}, {0, 1, 3}, {0, 2, 3}, {1, 2, 3}]


def test_box_applies_the_five_point_stencil() -> None:
    apply, b, m = box(4)
    assert m == 3 and b == [0.0, 0.0, 1.0] * 3
    assert apply([1.0] * 9)[4] == 0.0 and apply([1.0] * 9)[0] == 2.0


def test_iteration_counts_of_the_chapter() -> None:
    assert len(relaxation_history(16, in_place=False)) - 1 == 571
    assert len(relaxation_history(16, in_place=True)) - 1 == 290
    x, history = cg_history(16)
    assert len(history) - 1 == 37 and history[-1] < TOLERANCE
    assert x[7 * 15 + 7] == pytest.approx(0.25, abs=1e-5)
