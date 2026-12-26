import math
from pathlib import Path

import pytest
from figures.rel_diag import (
    Mark,
    Window,
    capacitor_signature,
    decision,
    diode,
    legend_height,
    marked_board,
    open_circuit,
    parallel,
    resistor,
    solve_dut,
    static_signature,
)
from figures.svg import Canvas

ROOT = Path(__file__).resolve().parents[2]
BUCK = ROOT / "books" / "pcb" / "designs" / "buck" / "buck.kicad_pcb"


def test_resistor_signature_is_a_straight_line_through_the_origin() -> None:
    points = static_signature(resistor(1000), v_peak=10, r_series=1000, steps=40)
    for v, i in points:
        assert i == pytest.approx(v / 1000, abs=1e-9)
    assert max(v for v, _ in points) == pytest.approx(5.0, rel=1e-6)


def test_open_circuit_takes_the_whole_source_and_no_current() -> None:
    points = static_signature(open_circuit(), v_peak=10, r_series=1000, steps=8)
    assert max(v for v, _ in points) == pytest.approx(10.0, rel=1e-6)
    assert all(abs(i) < 1e-9 for _, i in points)


def test_diode_clamps_forward_and_blocks_reverse() -> None:
    d = diode(1.2e-9, 1.75)
    v_forward = solve_dut(d, 10, 1000)
    assert 0.5 < v_forward < 0.9
    assert solve_dut(d, -10, 1000) == pytest.approx(-10, abs=1e-3)


def test_zener_breaks_down_near_its_voltage() -> None:
    z = diode(1e-9, 1.8, bv=5.1, i_bv=5e-3, n_bv=1.5)
    assert -5.4 < solve_dut(z, -10, 1000) < -4.8


def test_parallel_adds_currents() -> None:
    both = parallel(resistor(100), resistor(100))
    assert both(1.0) == pytest.approx(0.02)


def test_capacitor_signature_is_an_ellipse_with_quarter_period_lag() -> None:
    c, f, r = 1e-6, 1000.0, 1000.0
    points = capacitor_signature(c, f, v_peak=10, r_series=r, steps=400)
    z = 1 / (2 * math.pi * f * c)
    i_peak = 10 / math.hypot(r, z)
    assert max(i for _, i in points) == pytest.approx(i_peak, rel=1e-3)
    assert max(v for v, _ in points) == pytest.approx(i_peak * z, rel=1e-3)
    v0, i0 = points[0]
    assert i0 == pytest.approx(10 * (z / math.hypot(r, z)) * (z / math.hypot(r, z)) / z, rel=1e-6)
    assert v0 < 0


def test_decision_returns_the_four_vertices() -> None:
    c = Canvas(200, 100)
    top, right, bottom, left = decision(c, 100, 50, 120, 60, ["¿5 V?"])
    assert top == (100, 20)
    assert right == (160, 50)
    assert bottom == (100, 80)
    assert left == (40, 50)
    assert "<polygon" in c.render()


def test_marked_board_draws_marks_and_legend() -> None:
    marks = [Mark("1", 123.6, 114.6, "D1"), Mark("2", 138.4, 123.2, "C4")]
    svg = marked_board(BUCK, Window(100, 100, 155, 140, scale=8), marks)
    assert svg.count(">1<") >= 2
    assert "C4" in svg
    assert legend_height(marks) == pytest.approx(48)
    assert legend_height([]) == 0.0
