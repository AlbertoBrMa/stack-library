from figures.la_eig import self_loop
from figures.svg import Canvas
from grid_svg import elements, texts


def test_self_loop_draws_curve_arrow_and_label() -> None:
    c = Canvas(100.0, 100.0)
    self_loop(c, (50.0, 70.0), 12.0, "0,9")
    assert len(elements(c, "path")) == 1 and len(elements(c, "polygon")) == 1
    assert texts(c) == ["0,9"]
