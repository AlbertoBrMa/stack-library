import pytest
from figures.la_space_model import (
    A_IEC,
    B_IEC,
    LINE_T,
    LINE_Y,
    R0,
    iec_resistance,
    poly_fit,
    pt100_measurements,
    pt100_temps,
    residuals,
)


def test_iec_curve_gives_the_standard_value_at_100_degrees() -> None:
    assert iec_resistance(100.0) == pytest.approx(138.5055)


def test_measurements_match_chapter_13() -> None:
    temps, meas = pt100_temps(), pt100_measurements()
    assert len(temps) == len(meas) == 21 and temps[-1] == 200.0
    assert [round(meas[k], 4) for k in (0, 10, 20)] == [100.0433, 138.4951, 175.8261]


def test_quadratic_fit_matches_chapter_13() -> None:
    c0, c1, c2 = poly_fit(pt100_temps(), pt100_measurements(), 2)
    assert round(c0, 4) == 100.0093
    assert round(c1 / c0 * 1e3, 6) == 3.901774
    assert round(c2 / c0 * 1e7, 4) == -5.4469
    assert abs(c1 / c0 - A_IEC) < 1e-5 and abs(c2 / c0 - B_IEC) < 1e-7 and abs(c0 - R0) < 0.05


def test_line_residuals_have_the_shape_of_chapter_13() -> None:
    res = residuals(pt100_temps(), pt100_measurements(), 1)
    assert [round(res[k], 3) for k in (0, 5, 10, 15, 20)] == [-0.311, 0.098, 0.209, 0.142, -0.392]


def test_quadratic_residuals_are_noise_and_sum_zero() -> None:
    res = residuals(pt100_temps(), pt100_measurements(), 2)
    assert max(map(abs, res)) < 0.1
    assert abs(sum(res)) < 1e-9


def test_small_line_fit_is_0_9_plus_1_4_t() -> None:
    assert poly_fit(LINE_T, LINE_Y, 1) == pytest.approx([0.9, 1.4])
