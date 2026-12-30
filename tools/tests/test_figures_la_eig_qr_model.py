import pytest
from figures.la_eig_qr_model import off_diagonal, qr_mgs, qr_off_diagonal, qr_slow_ratio
from figures.la_sys_model import bridge_conductances
from figures.linalg import mat_mat, transpose


def test_qr_rebuilds_the_bridge_with_orthonormal_columns() -> None:
    g = bridge_conductances()
    q, r = qr_mgs(g)
    for row, original in zip(mat_mat(q, r), g, strict=True):
        assert row == pytest.approx(original, abs=1e-12)
    for i, row in enumerate(mat_mat(transpose(q), q)):
        assert row == pytest.approx([float(i == j) for j in range(3)], abs=1e-12)
    assert all(r[i][j] == 0.0 for i in range(3) for j in range(i))


def test_off_diagonal_looks_below_the_diagonal() -> None:
    a = [[1.0, 9.0, 9.0], [-4.0, 1.0, 9.0], [2.0, -3.0, 1.0]]
    assert off_diagonal(a, shift=False) == 4.0
    assert off_diagonal(a, shift=True) == 3.0


def test_bridge_qr_converges_faster_with_the_shift() -> None:
    g = bridge_conductances()
    assert qr_off_diagonal(g, 5, shift=True)[-1] < 1e-20
    plain = qr_off_diagonal(g, 60, shift=False)
    assert plain[-1] < 1e-8
    assert plain[40] / plain[39] == pytest.approx(qr_slow_ratio(), rel=1e-3)
    assert 0 < qr_slow_ratio() < 1
