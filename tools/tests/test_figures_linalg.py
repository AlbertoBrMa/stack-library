import pytest
from figures.linalg import (
    SingularMatrixError,
    dot,
    mat_mat,
    mat_vec,
    norm,
    solve,
    transpose,
    unit,
)


def test_solve_pivots_and_keeps_inputs() -> None:
    a: list[list[complex]] = [[0j, 1 + 0j], [1 + 0j, 0j]]
    assert solve(a, [3 + 0j, 4 + 0j]) == [4, 3]
    assert a == [[0j, 1 + 0j], [1 + 0j, 0j]]


def test_solve_works_with_real_and_complex_systems() -> None:
    assert solve([[0.0, 2.0], [1.0, 1.0]], [4.0, 3.0]) == pytest.approx([1.0, 2.0])
    x = solve([[2 + 0j, 0j], [1 + 0j, 1 + 0j]], [2 + 0j, 3 + 1j])
    assert x == pytest.approx([1 + 0j, 2 + 1j])


def test_solve_rejects_singular_matrices() -> None:
    with pytest.raises(SingularMatrixError):
        solve([[1 + 0j, 2 + 0j], [2 + 0j, 4 + 0j]], [1 + 0j, 1 + 0j])
    with pytest.raises(SingularMatrixError):
        solve([[1.0, 2.0], [2.0, 4.0]], [1.0, 1.0])


def test_vector_operations() -> None:
    assert dot([1.0, 2.0, 3.0], [4.0, 5.0, 6.0]) == 32.0
    assert norm([3.0, 4.0]) == 5.0 and unit([3.0, 4.0]) == [0.6, 0.8]
    with pytest.raises(ValueError, match="zip"):
        dot([1.0], [1.0, 2.0])


def test_matrix_products_and_transpose() -> None:
    a = [[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]]
    assert mat_vec(a, [1.0, -1.0]) == [-1.0, -1.0, -1.0]
    assert transpose(a) == [[1.0, 3.0, 5.0], [2.0, 4.0, 6.0]]
    assert mat_mat(transpose(a), a) == [[35.0, 44.0], [44.0, 56.0]]
