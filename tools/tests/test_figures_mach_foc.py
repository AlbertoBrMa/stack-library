import math
import xml.etree.ElementTree as ET

import pytest
from figures.mach_foc import Pmsm, PmsmState, adder, axis, pmsm_step, space_vector
from figures.sig_control import SUMMER_RADIUS
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros


def run(m: Pmsm, vq: float, steps: int, dt: float) -> PmsmState:
    s = PmsmState()
    for _ in range(steps):
        s = pmsm_step(m, s, 0.0, vq, 0.0, dt)
    return s


def test_adder_draws_circle_plus_and_two_signs() -> None:
    c = Canvas(100, 100)
    adder(c, (50, 50), ("+", "-"))
    root = parse(c.render())
    circle = next(root.iter(f"{SVG}circle"))
    assert (circle.get("cx"), circle.get("r")) == ("50", str(SUMMER_RADIUS))
    assert [t.text for t in root.iter(f"{SVG}text")] == ["+", "+", "-"]


def test_axis_and_vector_are_labelled_arrows() -> None:
    c = Canvas(200, 200)
    axis(c, (100, 100), 50, 90, "q", color="blue")
    space_vector(c, (100, 100), (150, 100), "is", anchor="end")
    root = parse(c.render())
    q, vec = root.iter(f"{SVG}text")
    assert (q.text, q.get("x"), q.get("y")) == ("q", "100", "36")
    assert (vec.text, vec.get("x"), vec.get("y"), vec.get("text-anchor")) == (
        "is", "158", "90", "end")
    assert len(list(root.iter(f"{SVG}polygon"))) == 2
    assert "stroke-dasharray" in next(root.iter(f"{SVG}polyline")).attrib


def test_reference_motor_constants() -> None:
    assert Pmsm().kt == pytest.approx(0.04725)


def test_step_returns_a_new_state_and_leaves_the_old_one() -> None:
    s = PmsmState()
    after = pmsm_step(Pmsm(), s, 0.0, 2.0, 0.0, 1e-6)
    assert s == PmsmState()
    assert after.iq > 0


def test_locked_rotor_current_settles_at_v_over_r() -> None:
    s = run(Pmsm(j=1e9), 2.0, 20000, 1e-6)
    assert s.iq == pytest.approx(0.4, rel=1e-4)
    assert s.w == pytest.approx(0.0, abs=1e-6)


def test_no_load_speed_balances_back_emf() -> None:
    m = Pmsm()
    s = run(m, 6.0, 400000, 5e-6)
    we = m.pairs * s.w
    assert m.rs * s.iq + we * m.ls * s.id + we * m.lam == pytest.approx(6.0, rel=1e-6)
    assert math.isclose(m.kt * s.iq, m.b * s.w, rel_tol=1e-2)
