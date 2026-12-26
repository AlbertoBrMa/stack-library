import math

import pytest
from figures.plot_axes import Plot
from figures.sig_realworld import (
    COUNTS,
    Cascade,
    Motor,
    Trace,
    decimate,
    traces,
    trapezoid,
)
from figures.svg import Canvas


def test_motor_reaches_its_no_load_speed() -> None:
    m = Motor()
    m.advance(12.0, 0.15)
    assert 515 < m.w < 525
    assert m.counts() == math.floor(m.theta * COUNTS / (2 * math.pi))


def test_cascade_follows_a_speed_step_within_the_current_limit() -> None:
    c = Cascade(Motor())
    for _ in range(200):
        c.millisecond(100.0)
    assert abs(c.motor.w - 100.0) < 3
    assert abs(c.motor.i) < 0.5


def test_trapezoid_ends_at_the_distance_and_triangle_when_short() -> None:
    at = trapezoid(10.0, 2.0, 4.0)
    assert at(100.0) == (10.0, 0.0)
    assert at(0.25) == (0.125, 1.0)
    short = trapezoid(1.0, 10.0, 1.0)
    assert abs(short(1.0)[1] - 1.0) < 1e-9


def test_cascade_bandwidths_set_the_pi_gains() -> None:
    slow, fast = Cascade(Motor(), speed_bandwidth_hz=10.0), Cascade(Motor())
    assert fast.speed_pi.kp == pytest.approx(3 * slow.speed_pi.kp)
    assert fast.current_pi.u_min == -fast.current_pi.u_max


def test_decimate_keeps_the_last_point() -> None:
    points = [(float(k), 0.0) for k in range(10)]
    kept = decimate(points, 4)
    assert kept[0] == (0.0, 0.0)
    assert kept[-1] == (9.0, 0.0)
    assert len(kept) == 4


def test_traces_draw_curves_and_labels() -> None:
    c = Canvas(200, 100)
    plot = Plot(20, 10, 160, 70, (0, 1), (0, 1))
    traces(c, plot, [Trace([(0, 0), (1, 1)], "red", "subida", (0.1, 0.9))])
    svg = c.render()
    assert "subida" in svg
    assert "<path" in svg or "<polyline" in svg
