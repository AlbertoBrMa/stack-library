import pytest
from figures.grid_lines import SERIES_W, SHUNT_H, PiLabels, pi_section, series, shunt
from figures.grid_oneline import GROUND_WIDTHS, TERMINAL_RADIUS
from figures.svg import Canvas
from grid_svg import elements, number, points, texts


def test_pi_section_draws_both_shunts_and_returns_terminals() -> None:
    c = Canvas(400, 200)
    a, b = pi_section(c, 20, 380, 50, 80, PiLabels("Z", "Y/2", "Y/2", "Vs", "Vr"))
    assert (a, b) == ((20, 50), (380, 50))
    assert len(elements(c, "rect")) == 3
    assert [(number(e, "cx"), number(e, "cy")) for e in elements(c, "circle")] == [a, b]
    found = texts(c)
    assert {"Z", "Vs", "Vr"} <= set(found)
    assert found.count("Y/2") == 2


def test_pi_section_wires_start_at_the_edge_of_each_terminal() -> None:
    c = Canvas(400, 200)
    pi_section(c, 20, 380, 50, 80, PiLabels("Z"), shunt_inset=30)
    wires = [points(e) for e in elements(c, "polyline")]
    assert wires[0] == [(20 + TERMINAL_RADIUS, 50), (50, 50)]
    assert wires[1] == [(350, 50), (380 - TERMINAL_RADIUS, 50)]
    box = elements(c, "rect")[0]
    assert number(box, "x") + SERIES_W / 2 == pytest.approx(200)


def test_pi_section_skips_shunt_branches_without_label() -> None:
    c = Canvas(400, 200)
    pi_section(c, 20, 380, 50, 80, PiLabels("Z", right_shunt="B"))
    assert len(elements(c, "rect")) == 2
    assert [e.get("text-anchor") for e in elements(c, "text")][-1] == "end"


def test_shunt_hangs_from_its_point_to_the_ground() -> None:
    c = Canvas(200, 200)
    shunt(c, 100, 20, 150, "Y", label_left=True)
    lead_in, lead_out, *bars = [points(e) for e in elements(c, "polyline")]
    assert lead_in[0] == (100, 20)
    assert lead_out[-1] == (100, 150)
    assert len(bars) == len(GROUND_WIDTHS)
    assert bars[0][0][1] == 150
    box = elements(c, "rect")[0]
    assert number(box, "y") + SHUNT_H / 2 == pytest.approx(85)
    assert elements(c, "text")[0].get("text-anchor") == "end"


def test_series_joins_both_ends_through_its_box() -> None:
    c = Canvas(200, 100)
    series(c, 10, 190, 50, "jX")
    left, right = (points(e) for e in elements(c, "polyline"))
    assert left[0] == (10, 50) and right[-1] == (190, 50)
    assert right[0][0] - left[-1][0] == SERIES_W
    assert texts(c) == ["jX"]
