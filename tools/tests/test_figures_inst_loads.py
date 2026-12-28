import math

from figures.inst_loads import (
    CAP_GAP,
    CT_RADIUS,
    DRIVE_SIDE,
    MOTOR_RADIUS,
    REACTOR_RADIUS,
    RELAY_H,
    capacitor,
    contactor,
    current_transformer,
    drive,
    motor,
    reactor,
    thermal_relay,
)
from figures.inst_symbols import CONTACT_HEIGHT, LEAD
from figures.svg import Canvas
from grid_svg import elements, number, texts


def test_motor_hangs_its_circle_below_the_lead_with_m_and_3_phase_marks() -> None:
    c = Canvas(100, 100)
    motor(c, 50, 10, "M1")
    circle = elements(c, "circle")[0]
    assert number(circle, "cy") == 10 + LEAD + MOTOR_RADIUS
    assert texts(c) == ["M", "3~", "M1"]


def test_series_symbols_return_their_bottom() -> None:
    c = Canvas(300, 300)
    assert contactor(c, 20, 0) == (20, 2 * LEAD + CONTACT_HEIGHT)
    assert thermal_relay(c, 60, 0) == (60, 2 * LEAD + RELAY_H)
    assert drive(c, 100, 0) == (100, 2 * LEAD + DRIVE_SIDE)
    assert capacitor(c, 140, 0) == (140, 2 * LEAD + CAP_GAP)
    assert reactor(c, 180, 0, turns=3) == (180, 2 * LEAD + 3 * 2 * REACTOR_RADIUS)
    assert reactor(c, 260, 0, turns=5) == (260, 2 * LEAD + 5 * 2 * REACTOR_RADIUS)
    assert current_transformer(c, 220, 0) == (220, 2 * LEAD + 2 * CT_RADIUS)
    assert not elements(c, "text")


def test_labels_go_to_the_right_of_each_symbol() -> None:
    c = Canvas(200, 200)
    capacitor(c, 50, 0, "2,5 kvar")
    current_transformer(c, 50, 60, "TI")
    labels = elements(c, "text")
    assert [t.text for t in labels] == ["2,5 kvar", "TI"]
    assert all(number(t, "x") > 50 for t in labels)
    ring = elements(c, "circle")[0]
    assert math.isclose(number(ring, "r"), CT_RADIUS)
