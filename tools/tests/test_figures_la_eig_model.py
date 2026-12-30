import pytest
from figures.calc_multi_model import PLATE_POINT, temperature_hessian
from figures.la_eig_model import (
    DIGITS,
    QUADRATIC,
    QUADRATIC_PAIRS,
    REFERENCE,
    REFERENCE_PAIRS,
    ladder_eigenvalues,
    ladder_matrix,
    ladder_start,
    ladder_top_mode,
    matrix2,
    plate_hessian,
    power_errors,
    symmetric_pairs,
)
from figures.linalg import mat_vec, unit

ROUNDING = 10.0 ** -DIGITS


def test_reference_pairs_are_eigenpairs() -> None:
    for pairs, m in ((REFERENCE_PAIRS, REFERENCE), (QUADRATIC_PAIRS, QUADRATIC)):
        for lam, v in pairs:
            assert mat_vec(matrix2(m), list(v)) == [lam * x for x in v]


def test_ladder_eigenvalues_and_top_mode() -> None:
    k = ladder_matrix()
    eigen = ladder_eigenvalues()
    assert eigen == sorted(eigen) and eigen[-1] == pytest.approx(3.918986, abs=1e-6)
    assert all(round(x, DIGITS) == x for x in eigen)
    v = ladder_top_mode()
    assert mat_vec(k, v) == pytest.approx([eigen[-1] * x for x in v], abs=10 * ROUNDING)
    assert ladder_start() == ladder_start() and len(ladder_start()) == 10


def test_power_errors_fall_with_the_ratio_of_eigenvalues() -> None:
    (_, v), (second, _) = REFERENCE_PAIRS
    errors = power_errors(matrix2(REFERENCE), [1.0, 0.0], unit(list(v)), 30)
    assert len(errors) == 31 and errors[-1] < 1e-10
    assert errors[20] / errors[19] == pytest.approx(second / 5.0, rel=1e-6)


def test_plate_hessian_is_the_rounded_calculus_hessian() -> None:
    h = plate_hessian(*PLATE_POINT)
    exact = temperature_hessian(*PLATE_POINT)
    for row, exact_row in zip(h, exact, strict=True):
        assert row == pytest.approx(exact_row, abs=ROUNDING)
        assert all(round(x, DIGITS) == x for x in row)
    assert h[0][1] == h[1][0] == pytest.approx(-8.392, abs=1e-3)
    assert h[0][0] == pytest.approx(-3.263, abs=1e-3)
    assert h[1][1] == pytest.approx(-14.918, abs=1e-3)


def test_symmetric_pairs_of_the_plate() -> None:
    (big, v), (small, _) = symmetric_pairs(plate_hessian(*PLATE_POINT))
    assert big == pytest.approx(1.126, abs=1e-3) and small == pytest.approx(-19.307, abs=1e-3)
    assert abs(v[0]) == pytest.approx(0.886, abs=1e-3)
    assert round(v[0], DIGITS) == v[0]
    assert symmetric_pairs(((2.0, 0.0), (0.0, 1.0))) == [(2.0, (1.0, 0.0)), (1.0, (0.0, 1.0))]
