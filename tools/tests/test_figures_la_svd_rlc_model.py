import math

from figures.la_svd_rlc_model import (
    C_FARAD,
    R_CRITICAL,
    R_OVER,
    R_UNDER,
    eigenvalues,
    eigenvector_slope,
    expm,
    natural_frequency,
    trajectory,
)


def test_eigenvalues_of_the_three_dampings() -> None:
    over = eigenvalues(R_OVER)
    assert round(over[0].real, 1) == -1010.2 and round(over[1].real, 1) == -98989.8
    assert eigenvalues(R_CRITICAL)[0] == eigenvalues(R_CRITICAL)[1] == -10_000
    under = eigenvalues(R_UNDER)
    assert round(under[0].imag, 1) == 9949.9 and under[0].real == -1000


def test_expm_of_a_diagonal_and_a_rotation() -> None:
    e = expm([[1.0, 0.0], [0.0, -2.0]])
    assert math.isclose(e[0][0], math.e, rel_tol=1e-14)
    assert math.isclose(e[1][1], math.exp(-2), rel_tol=1e-14)
    r = expm([[0.0, -math.pi / 2], [math.pi / 2, 0.0]])
    assert abs(r[0][0]) < 1e-14 and math.isclose(r[1][0], 1.0, rel_tol=1e-14)


def test_trajectory_starts_and_decays() -> None:
    points = trajectory(R_UNDER, (0.0, 1.0), [(1e-5, 2000)])
    assert points[0] == (0.0, 1.0) and len(points) == 2001
    assert max(abs(v) for _, v in points[-10:]) < 1e-6


def test_helpers() -> None:
    assert eigenvector_slope(-1000.0) == -1000.0 * C_FARAD
    assert round(natural_frequency()) == 10_000
