import pytest
from figures.em_induction import (
    METER_R,
    NETWORK_PLATES,
    capacitor,
    coil,
    field_marks,
    label,
    meter,
    resistor,
    wire,
)
from figures.svg import Canvas
from grid_svg import elements, number, points, texts


def test_field_marks_draw_a_grid_of_crosses_or_dots() -> None:
    c = Canvas(100, 100)
    field_marks(c, [10, 30, 50], [20, 40], into=True)
    assert len(elements(c, "circle")) == 6
    assert len(elements(c, "polyline")) == 12          # dos trazos por cruz
    c = Canvas(100, 100)
    field_marks(c, [10, 30], [20], into=False)
    assert len(elements(c, "circle")) == 4             # círculo y punto central
    assert elements(c, "polyline") == []


def test_label_uses_the_given_anchor() -> None:
    c = Canvas(100, 100)
    label(c, 50, 50, "k", anchor="start", small=True)
    (text,) = elements(c, "text")
    assert text.get("text-anchor") == "start"
    assert texts(c) == ["k"]


def test_resistor_zigzag_stays_between_its_ends() -> None:
    c = Canvas(200, 100)
    mid = resistor(c, (20, 50), (120, 50))
    assert mid == pytest.approx((70, 50))
    (line,) = elements(c, "polyline")
    xs = [x for x, _ in points(line)]
    assert points(line)[0] == (20, 50)
    assert points(line)[-1] == (120, 50)
    assert xs == sorted(xs)


def test_vertical_resistor_teeth_go_sideways() -> None:
    c = Canvas(100, 200)
    resistor(c, (50, 20), (50, 120))
    (line,) = elements(c, "polyline")
    assert {round(x) for x, _ in points(line)} == {44, 50, 56}


def test_capacitor_has_two_plates_and_two_leads() -> None:
    c = Canvas(200, 100)
    mid = capacitor(c, (0, 50), (100, 50))
    assert mid == pytest.approx((50, 50))
    lines = elements(c, "polyline")
    assert len(lines) == 4
    plates = [points(p) for p in lines[:2]]
    assert all(a[0] == pytest.approx(b[0]) for a, b in plates)


def test_network_capacitor_is_smaller_with_thin_leads() -> None:
    c = Canvas(100, 100)
    capacitor(c, (0, 50), (100, 50), plates=NETWORK_PLATES)
    plate_a, plate_b, lead_a, lead_b = elements(c, "polyline")
    for plate in (plate_a, plate_b):
        (x0, y0), (x1, y1) = points(plate)
        assert x0 == pytest.approx(x1) and abs(y1 - y0) == pytest.approx(2 * NETWORK_PLATES.half)
    assert points(plate_b)[0][0] - points(plate_a)[0][0] == pytest.approx(NETWORK_PLATES.gap)
    assert points(lead_a)[0] == (0.0, 50.0) and points(lead_b)[-1] == (100.0, 50.0)
    assert number(lead_a, "stroke-width") == NETWORK_PLATES.lead_width


def test_coil_path_ends_at_the_second_point() -> None:
    c = Canvas(200, 100)
    coil(c, (0, 50), (80, 50))
    (path,) = elements(c, "path")
    d = path.get("d") or ""
    assert d.startswith("M 0.00 50.00")
    assert d.endswith("80.00 50.00")
    assert d.count("A ") == 4


def test_meter_and_wire() -> None:
    c = Canvas(100, 100)
    meter(c, 50, 50, "V")
    wire(c, [(0, 0), (10, 0), (10, 10)])
    (circle,) = elements(c, "circle")
    assert number(circle, "r") == METER_R
    assert texts(c) == ["V"]
    assert len(points(elements(c, "polyline")[0])) == 3
