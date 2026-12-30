"""Tests de `figures.ode_num_bdf`: el integrador BDF del capítulo 19."""

import math

import pytest
from figures.ode_num_bdf import bdf, poly_exp, rectifier, van_der_pol


def test_poly_exp_matches_math_exp() -> None:
    for k in range(-300, 300):
        x = k / 3.7
        assert poly_exp(x) == pytest.approx(math.exp(x), rel=1e-13)


def test_van_der_pol_is_the_stiff_reference() -> None:
    assert van_der_pol(0.0, [2.0, 1.0]) == [1.0, -3002.0]


def test_decay_is_accurate() -> None:
    run = bdf(lambda _t, y: [-y[0]], (0.0, 2.0), [1.0], rtol=1e-6, atol=1e-9)
    assert run.ts[-1] == pytest.approx(2.0)
    assert run.ys[-1][0] == pytest.approx(math.exp(-2.0), rel=1e-3)


def test_van_der_pol_period() -> None:
    run = bdf(van_der_pol, (0.0, 3000.0), [2.0, 0.0], rtol=1e-6, atol=1e-6)
    crossings = [t0 + (t1 - t0) * a[0] / (a[0] - b[0])
                 for t0, t1, a, b in zip(run.ts, run.ts[1:], run.ys, run.ys[1:], strict=False)
                 if a[0] > 0 >= b[0]]
    assert len(crossings) == 2
    assert crossings[1] - crossings[0] == pytest.approx(1614.0, rel=0.01)


def test_rectifier_matches_ngspice() -> None:
    run = bdf(rectifier, (0.0, 0.2), [0.0], rtol=1e-6, atol=1e-8, h_max=1e-3)
    tail = [y[0] for t, y in zip(run.ts, run.ys, strict=True) if t >= 0.18]
    assert max(tail) == pytest.approx(11.954, abs=0.01)
    assert max(tail) - min(tail) == pytest.approx(0.955, abs=0.01)
