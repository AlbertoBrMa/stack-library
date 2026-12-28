import math

import pytest
from figures.inst_cables import (
    OVERSHOOT,
    Bar,
    TooManyCoresError,
    core_centres,
    insulated_core,
    limit_line,
    margin_bars,
    sheathed_cable,
)
from figures.style import YEL_BG
from figures.svg import Canvas
from grid_svg import elements, number, texts


def test_insulated_core_returns_the_outer_radius_and_draws_it_first() -> None:
    c = Canvas(100, 100)
    outer = insulated_core(c, 50, 50, 2.0, 0.8, 10.0)
    assert outer == pytest.approx(18.0)
    first = elements(c, "circle")[0]
    assert number(first, "r") == pytest.approx(18.0)


def test_core_centres_touch_each_other_around_the_centre() -> None:
    assert core_centres(10, 20, 1, 5) == [(10, 20)]
    centres = core_centres(0, 0, 3, 5)
    for (x1, y1), (x2, y2) in zip(centres, centres[1:] + centres[:1], strict=True):
        assert math.dist((x1, y1), (x2, y2)) == pytest.approx(10)
    with pytest.raises(TooManyCoresError):
        core_centres(0, 0, 6, 5)


def test_sheathed_cable_draws_the_sheath_and_one_core_per_centre() -> None:
    c = Canvas(200, 200)
    centres = sheathed_cable(c, 100, 100, 10.6, 2.0, 0.7, 2, 4.0)
    assert len(centres) == 2
    sheath = elements(c, "circle")[0]
    assert number(sheath, "r") == pytest.approx(21.2)


def test_margin_bars_mark_and_clip_the_bar_that_goes_over() -> None:
    c = Canvas(400, 100)
    bottom = margin_bars(c, 0, 10, 320, [Bar("C2", 16, 21, "76 %"), Bar("C8", 25, 10, "250 %")])
    assert bottom == 70
    fills = [r for r in elements(c, "rect") if r.get("stroke-width") == "1"]
    assert number(fills[0], "width") == pytest.approx(200 * 16 / 21, abs=0.01)
    assert number(fills[1], "width") == pytest.approx(200 * OVERSHOOT, abs=0.01)
    assert fills[1].get("fill") == YEL_BG
    assert texts(c) == ["C2", "76 %", "C8", "250 %"]


def test_limit_line_is_dashed_with_its_label_above() -> None:
    c = Canvas(100, 100)
    limit_line(c, 50, 20, 80, "3 %")
    line = elements(c, "polyline")[0]
    assert line.get("stroke-dasharray") == "5 4"
    assert number(elements(c, "text")[0], "y") == 10
