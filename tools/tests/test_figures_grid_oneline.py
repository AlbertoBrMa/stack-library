import pytest
from figures.grid_oneline import (
    BREAKER_SIDE,
    BUS_WIDTH,
    FAULT_BOLT,
    FAULT_SIZE,
    GEN_RADIUS,
    GROUND_STEP,
    GROUND_WIDTHS,
    INVERTER_SIDE,
    LOAD_LENGTH,
    TERMINAL_RADIUS,
    TRAFO_OVERLAP,
    TRAFO_RADIUS,
    LabelSide,
    breaker,
    bus,
    fault_mark,
    feeder,
    generator,
    grid,
    ground,
    inverter,
    load,
    terminal,
    transformer,
    transformer_length,
)
from figures.style import BG, BLUE, INK
from figures.svg import Canvas
from grid_svg import elements, number, points, texts


def test_bus_is_a_thick_line_with_its_label() -> None:
    c = Canvas(300, 100)
    bus(c, 10, 200, 50, "N1 220 kV", accent=True)
    line = elements(c, "polyline")[0]
    assert line.get("points") == "10,50 200,50"
    assert line.get("stroke-width") == str(int(BUS_WIDTH))
    assert line.get("stroke") == BLUE
    assert texts(c) == ["N1 220 kV"]


def test_transformer_returns_the_bottom_of_its_second_circle() -> None:
    c = Canvas(100, 100)
    bottom = transformer(c, 50, 10, "T1")
    assert bottom == (50, 10 + 2 * TRAFO_RADIUS + 2 * TRAFO_RADIUS * TRAFO_OVERLAP)
    assert bottom == (50, 10 + transformer_length())
    circles = elements(c, "circle")
    assert [number(e, "cy") for e in circles] == pytest.approx(
        [10 + TRAFO_RADIUS, bottom[1] - TRAFO_RADIUS])
    assert texts(c) == ["T1"]


def test_horizontal_transformer_spans_its_length_and_labels_above() -> None:
    c = Canvas(200, 100)
    right = transformer(c, 20, 50, "20/400", horizontal=True, radius=12)
    assert right == pytest.approx((20 + transformer_length(12), 50))
    circles = elements(c, "circle")
    assert [number(e, "r") for e in circles] == [12, 12]
    assert number(circles[0], "cx") - 12 == pytest.approx(20)
    assert number(circles[1], "cx") + 12 == pytest.approx(right[0], abs=0.01)
    label = elements(c, "text")[0]
    assert number(label, "y") < 50 - 12
    assert number(label, "x") == pytest.approx(20 + transformer_length(12) / 2, abs=0.01)


def test_generator_hangs_from_its_point_and_draws_a_sine() -> None:
    c = Canvas(100, 100)
    assert generator(c, 40, 20, "G1") == (40, 20)
    assert number(elements(c, "circle")[0], "cy") == 20 + GEN_RADIUS
    sine = points(elements(c, "polyline")[0])
    assert sine[0][1] == pytest.approx(sine[-1][1]) == pytest.approx(20 + GEN_RADIUS)


def test_breaker_is_filled_only_when_closed() -> None:
    closed, opened = Canvas(50, 50), Canvas(50, 50)
    assert breaker(closed, 20, 10) == (20, 10 + BREAKER_SIDE)
    breaker(opened, 20, 10, closed=False)
    assert elements(closed, "rect")[0].get("fill") == INK
    assert elements(opened, "rect")[0].get("fill") == BG


def test_load_grid_inverter_and_feeder_draw_their_labels() -> None:
    c = Canvas(400, 200)
    load(c, 20, 10, "C2")
    assert grid(c, 100, 50, "Red") == (100, 50)
    assert inverter(c, 200, 60, "FV") == (200, 60)
    feeder(c, (300, 10), (300, 10 + LOAD_LENGTH), "L12")
    assert texts(c) == ["C2", "Red", "FV", "L12"]


def test_inverter_marks_stay_inside_its_box() -> None:
    c = Canvas(200, 200)
    inverter(c, 100, 40)
    left, top = 100 - INVERTER_SIDE / 2, 40
    for line in elements(c, "polyline"):
        for x, y in points(line):
            assert left - 0.01 <= x <= left + INVERTER_SIDE + 0.01
            assert top - 0.01 <= y <= top + INVERTER_SIDE + 0.01


@pytest.mark.parametrize(("side", "anchor"), [("above", "middle"), ("below", "middle"),
                                              ("right", "start")])
def test_terminal_puts_its_label_on_the_chosen_side(side: LabelSide, anchor: str) -> None:
    c = Canvas(100, 100)
    assert terminal(c, 50, 50, "V1", side=side) == (50, 50)
    circle, label = elements(c, "circle")[0], elements(c, "text")[0]
    assert number(circle, "r") == TERMINAL_RADIUS
    assert circle.get("fill") == BG
    assert label.get("text-anchor") == anchor
    dy = number(label, "y") - 50
    assert {"above": dy < 0, "below": dy > 0, "right": dy == 0}[side]


def test_ground_draws_three_shrinking_bars_from_its_point() -> None:
    c = Canvas(100, 100)
    ground(c, 50, 20)
    bars = [points(e) for e in elements(c, "polyline")]
    assert [b[1][0] - b[0][0] for b in bars] == list(GROUND_WIDTHS)
    assert [b[0][1] for b in bars] == [20 + k * GROUND_STEP for k in range(3)]
    assert all(b[0][0] + b[1][0] == 100 for b in bars)


def test_fault_mark_ends_at_its_tip_and_carries_its_label() -> None:
    c = Canvas(100, 100)
    fault_mark(c, 50, 60, "falta", color=INK)
    bolt = elements(c, "polyline")[0]
    assert points(bolt)[-1] == (50, 60)
    dx, dy = FAULT_BOLT[0]
    assert points(bolt)[0] == pytest.approx((50 + FAULT_SIZE * dx, 60 + FAULT_SIZE * dy), abs=0.01)
    assert bolt.get("stroke") == INK
    assert elements(c, "polygon")[0].get("fill") == INK
    assert texts(c) == ["falta"]


def test_fault_mark_is_blue_by_default_and_without_label_draws_no_text() -> None:
    c = Canvas(100, 100)
    fault_mark(c, 10, 30)
    assert elements(c, "polyline")[0].get("stroke") == BLUE
    assert texts(c) == []
