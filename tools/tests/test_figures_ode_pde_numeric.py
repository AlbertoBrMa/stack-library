import math

import pytest
from figures.ode_pde_model import ALPHA, LENGTH, cooling_series
from figures.ode_pde_numeric import (
    SingularPivotError,
    eigenvalue,
    ftcs,
    semidiscrete,
    spacing,
    theta_run,
    thomas,
)


def test_eigenvalues_tend_to_the_continuous_modes() -> None:
    assert eigenvalue(1, 9) == pytest.approx(-0.0842, abs=1e-4)
    assert eigenvalue(1, 999) == pytest.approx(-ALPHA * (math.pi / LENGTH) ** 2, rel=1e-5)
    assert spacing(19) == pytest.approx(0.005)


def test_ftcs_is_stable_at_one_half_and_explodes_just_above() -> None:
    assert ftcs(19, 0.5, 138)[9] == pytest.approx(13.709, abs=1e-3)
    assert abs(ftcs(19, 0.52, 132)[9]) > 1000


def test_thomas_solves_a_known_system_and_rejects_a_zero_pivot() -> None:
    n = 8
    x_good = [float(i) for i in range(n)]
    below, diag, above = [-1.0] * n, [3.0] * n, [-1.0] * n
    rhs = [diag[i] * x_good[i] + (below[i] * x_good[i - 1] if i else 0.0)
           + (above[i] * x_good[i + 1] if i < n - 1 else 0.0) for i in range(n)]
    assert thomas(below, diag, above, rhs) == pytest.approx(x_good)
    with pytest.raises(SingularPivotError):
        thomas([0.0, 1.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0])


def test_orders_match_chapter_21() -> None:
    exact = semidiscrete(19, 2.0)[9]
    assert exact - cooling_series(LENGTH / 2, 2.0) == pytest.approx(-0.12638, abs=1e-5)
    assert theta_run(19, 0.4, 2.0, 1.0)[9] - exact == pytest.approx(-0.55744, abs=1e-5)
    assert theta_run(19, 0.4, 2.0, 0.5)[9] - exact == pytest.approx(0.011003, abs=1e-6)
