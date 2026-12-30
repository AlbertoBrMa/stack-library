import math

import pytest
from figures.ode_osc_model import (
    RING_RATE,
    RING_THRESHOLD_UM,
    RING_WINDOW,
    RLC_W0,
    cap_glued_parameters,
    cap_parameters,
    delayed_decay,
    forced_from_rest,
    free_state,
    impulse,
    line_fit,
    parameters,
    peaks,
    response,
    ring_down,
    rlc_labels,
    rlc_zetas,
    roots,
    step,
    zv_shaper,
)


def test_reference_rlc_has_the_three_dampings() -> None:
    assert math.isclose(RLC_W0, 1e4)
    assert rlc_zetas() == pytest.approx([0.1, 1.0, 5.0])
    assert parameters(1e-2, 20.0, 1e6) == pytest.approx((1e4, 0.1))


def test_roots_solve_the_characteristic_equation() -> None:
    for zeta in (0.1, 5.0):
        for r in roots(zeta, 1e4):
            assert abs(r * r + 2 * zeta * 1e4 * r + 1e8) < 1e-6 * 1e8


def test_free_state_keeps_initial_conditions() -> None:
    for zeta in (0.1, 1.0, 5.0):
        assert free_state(zeta, 2.0, 1.5, -0.5, 0.0) == pytest.approx((1.5, -0.5))


def test_critical_case_is_the_limit_of_the_others() -> None:
    near = free_state(1.0 + 1e-6, 3.0, 1.0, 0.0, 0.7)
    exact = free_state(1.0, 3.0, 1.0, 0.0, 0.7)
    assert near == pytest.approx(exact, abs=1e-5)


def test_step_settles_and_impulse_is_its_derivative() -> None:
    assert step(0.1, 1.0, 0.0) == pytest.approx(0.0)
    assert step(0.1, 1.0, 200.0) == pytest.approx(1.0, abs=1e-6)
    t, h = 1.3, 1e-3
    slope = (step(0.3, 2.0, t + h) - step(0.3, 2.0, t - h)) / (2 * h)
    assert impulse(0.3, 2.0, t) == pytest.approx(slope, rel=1e-4)


def test_response_peaks_at_q_on_resonance() -> None:
    assert abs(response(0.1, 1.0)) == pytest.approx(5.0)
    assert response(0.1, 0.0) == pytest.approx(1.0)
    peak = math.sqrt(1 - 2 * 0.1**2)
    assert abs(response(0.1, peak)) > abs(response(0.1, peak * 1.01))


def test_forced_from_rest_starts_at_rest_and_reaches_steady_state() -> None:
    assert forced_from_rest(0.1, 1.0, 1.0, 0.0) == pytest.approx(0.0, abs=1e-12)
    t = 200.0
    assert forced_from_rest(0.1, 1.0, 1.0, t) == pytest.approx(-5 * math.cos(t), abs=1e-6)


def test_zv_shaper_cancels_the_residual_vibration() -> None:
    a1, a2, t2 = zv_shaper(0.1, 1.0)
    assert a1 + a2 == pytest.approx(1.0)
    t = 50.0
    shaped = a1 * step(0.1, 1.0, t) + a2 * step(0.1, 1.0, t - t2)
    assert shaped == pytest.approx(1.0, abs=1e-8)


def test_delayed_decay_stability_limit_is_half_pi() -> None:
    stable = delayed_decay(1.4, 1.0, 1e-3, 60.0)
    unstable = delayed_decay(1.7, 1.0, 1e-3, 60.0)
    assert stable[0] == 1.0
    assert abs(stable[-1]) < 1e-1
    assert max(abs(y) for y in unstable[-2000:]) > 1.0


def test_capacitor_and_glue_numbers() -> None:
    w0, zeta = cap_parameters()
    assert w0 / (2 * math.pi) == pytest.approx(151, abs=0.5)
    assert zeta == pytest.approx(0.02, abs=5e-4)
    assert cap_glued_parameters() == pytest.approx((2 * w0, 0.1))


def test_ring_down_recovers_damping_from_its_peaks() -> None:
    x = ring_down()
    idx = peaks(x, RING_THRESHOLD_UM, RING_WINDOW)
    assert len(idx) == 20
    slope, _ = line_fit([n / RING_RATE for n in idx], [math.log(x[n]) for n in idx])
    w0, zeta = cap_parameters()
    assert round(-slope / w0, 3) == 0.019  # el capítulo 6: 0,019 frente a 0,020
    assert zeta == pytest.approx(0.02, abs=5e-4)


def test_line_fit_is_exact_on_a_line() -> None:
    assert line_fit([0.0, 1.0, 2.0], [1.0, 3.0, 5.0]) == pytest.approx((2.0, 1.0))


def test_rlc_labels_come_from_the_reference() -> None:
    assert rlc_labels() == ["R = 20 Ω (ζ = 0,1)", "R = 200 Ω (ζ = 1)", "R = 1000 Ω (ζ = 5)"]
