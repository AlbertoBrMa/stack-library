from fractions import Fraction

import pytest
from figures.la_sys import augmented, labelled_matrix, pattern, short, short_rows
from figures.la_sys_model import (
    bridge_conductances,
    bridge_matrix,
    bridge_rhs,
    bridge_solution,
    bridge_transient,
    condition_inf,
    elimination_steps,
    hilbert,
    lu,
)
from figures.la_sys_sparse import OrderError, fill_edges, grid_edges, minimum_degree
from figures.style import ACCENT
from figures.svg import Canvas
from grid_svg import elements, texts


def test_short_rounds_and_drops_trailing_zeros() -> None:
    assert short(Fraction(126, 11)) == "11,4545"
    assert short(1.58) == "1,58"
    assert short(-0.25) == "\N{MINUS SIGN}0,25"
    assert short(90) == "90"
    assert short(-0.00001) == "0"
    assert short(100, 0) == "100"


def test_short_rows_formats_every_entry() -> None:
    assert short_rows([[Fraction(1, 3), 2.0]], 2) == [["0,33", "2"]]


def test_bridge_conductances_are_the_matrix_in_floats() -> None:
    g = bridge_conductances()
    assert g == [[float(x) for x in row] for row in bridge_matrix()]
    assert sum(g[i][i] for i in range(3)) == pytest.approx(14.7892, abs=1e-4)


def test_bridge_solution_matches_the_chapter() -> None:
    assert bridge_solution() == [Fraction(972, 115), Fraction(627, 115), Fraction(3)]
    g = bridge_matrix()
    assert all(g[i][j] == g[j][i] for i in range(3) for j in range(3))
    assert bridge_rhs() == [Fraction(90), Fraction(0), Fraction(0)]


def test_elimination_steps_keep_the_multipliers_of_chapter_5() -> None:
    steps = elimination_steps(bridge_matrix(), bridge_rhs())
    assert len(steps) == 3 and steps[0].multipliers == ()
    assert steps[1].multipliers == (Fraction(-11, 126), Fraction(-5, 126))
    assert steps[2].multipliers == (Fraction(-143, 895),)
    assert steps[2].augmented[2][2:] == [Fraction(288, 179), Fraction(864, 179)]


def test_lu_rebuilds_the_matrix() -> None:
    g = bridge_matrix()
    lower, upper = lu(g)
    product = [[sum(lower[i][k] * upper[k][j] for k in range(3)) for j in range(3)]
               for i in range(3)]
    assert product == g
    assert all(lower[k][k] == 1 for k in range(3)) and upper[2][0] == upper[2][1] == 0


def test_transient_settles_on_the_dc_solution() -> None:
    trace = bridge_transient(200)
    t_end, v_end = trace[-1]
    assert t_end == pytest.approx(10.0)
    assert v_end == pytest.approx([float(v) for v in bridge_solution()], abs=1e-4)
    assert trace[0][1] == [0.0, 0.0, 0.0] and trace[1][1][0] == pytest.approx(7.8958, abs=1e-4)


def test_hilbert_condition_number() -> None:
    assert condition_inf(hilbert(2)) == 27
    assert float(condition_inf(hilbert(10))) == pytest.approx(3.535e13, rel=1e-3)


def test_grid_fill_natural_against_minimum_degree() -> None:
    edges = grid_edges(6)
    assert len(edges) == 60
    natural = fill_edges(36, edges, list(range(36)))
    best = fill_edges(36, edges, minimum_degree(36, edges))
    assert (len(natural), len(best)) == (125, 71)
    assert not natural & {(min(a, b), max(a, b)) for a, b in edges}


def test_star_center_last_means_no_fill() -> None:
    star = [(0, k) for k in range(1, 6)]
    assert len(fill_edges(6, star, list(range(6)))) == 10
    assert fill_edges(6, star, minimum_degree(6, star)) == set()
    with pytest.raises(OrderError):
        fill_edges(6, star, [0, 1, 2])


def test_augmented_adds_the_separator() -> None:
    c = Canvas(300, 100)
    augmented(c, 0, 0, [["1", "2", "3"], ["4", "5", "6"]])
    assert texts(c) == ["1", "2", "3", "4", "5", "6"]
    lines = elements(c, "polyline")
    assert len(lines) == 3 and lines[-1].get("stroke-dasharray") is not None


def test_labelled_matrix_writes_row_and_column_names() -> None:
    c = Canvas(300, 100)
    labelled_matrix(c, 40, 30, [["+g", "-g"], ["-g", "+g"]], ["i", "j"], marks={(0, 0): ACCENT})
    assert texts(c).count("i") == 2 and texts(c).count("j") == 2
    assert len(elements(c, "rect")) == 1


def test_pattern_can_skip_the_zeros() -> None:
    tones = [[ACCENT, None], [None, ACCENT]]
    with_zeros, without = Canvas(100, 100), Canvas(100, 100)
    pattern(with_zeros, 0, 0, tones, cell=10)
    box = pattern(without, 0, 0, tones, cell=10, zeros=False)
    assert len(elements(with_zeros, "rect")) == 4 and len(elements(without, "rect")) == 2
    assert (box.width, box.height) == (20, 20)
