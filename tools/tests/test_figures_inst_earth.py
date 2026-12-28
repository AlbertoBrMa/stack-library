from figures.inst_earth import (
    LOAD_BOX,
    SOIL_Y,
    WIRE_Y,
    Labels,
    earthing_scheme,
    electrode,
    rise,
    span,
    zone,
)
from figures.style import ACCENT, BLUE
from figures.svg import Canvas
from grid_svg import elements, number, points, texts


def _scheme(kind: str, *, path: bool = True) -> Canvas:
    c = Canvas(640, 380)
    earthing_scheme(c, kind, path=path)  # type: ignore[arg-type]
    return c


def test_electrode_reaches_the_soil_with_its_label() -> None:
    c = Canvas(100, 400)
    electrode(c, 50, 100, "RA")
    assert "RA" in texts(c)
    lowest = max(y for line in elements(c, "polyline") for _, y in points(line))
    assert lowest >= SOIL_Y


def test_tt_has_two_earths_and_tn_c_s_splits_the_pen() -> None:
    tt, tn = _scheme("TT"), _scheme("TN-C-S")
    assert {"RA", "RB"} <= set(texts(tt))
    assert "RA" not in texts(tn)
    assert {"PEN", "N", "PE"} <= set(texts(tn))


def test_fault_path_adds_a_thick_blue_line_only_when_asked() -> None:
    def thick_blue(c: Canvas) -> int:
        lines = elements(c, "polyline")
        return sum(1 for e in lines if e.get("stroke") == BLUE and number(e, "stroke-width") > 2)

    assert thick_blue(_scheme("TT")) == 1
    assert thick_blue(_scheme("TT", path=False)) == 0


def test_it_draws_the_neutral_impedance_and_the_capacitances() -> None:
    c = _scheme("IT")
    assert Labels().impedance in texts(c)
    assert "capacidades" in texts(c)


def test_load_box_sits_below_the_wires() -> None:
    assert LOAD_BOX[1] > max(WIRE_Y.values())


def test_zone_span_and_rise_draw_their_labels() -> None:
    c = Canvas(300, 300)
    zone(c, (10, 20, 100, 50), "2", ACCENT)
    span(c, 10, 110, 200, "0,6 m")
    rise(c, 5, 250, 150, "2,25 m")
    box = elements(c, "rect")[0]
    assert (number(box, "x"), number(box, "width")) == (10, 100)
    assert box.get("stroke-dasharray") is not None
    assert texts(c) == ["2", "0,6 m", "2,25 m"]
