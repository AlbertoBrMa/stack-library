import itertools

import pytest
from figures.em_model_laplace_net import (
    BEND_ARM,
    BEND_WIDTH,
    STRIP_H,
    STRIP_W,
    Network,
    bend,
    flux,
    graded,
    in_bend,
    microstrip,
    mirrored,
    solve,
)

PLATE_W, PLATE_H = 4, 2


def test_graded_grid_is_fine_at_the_point_and_grows_outwards() -> None:
    xs = graded(0.0, 10.0, 2.0, 0.1, 1.2)
    assert xs[0] == 0.0 and xs[-1] == 10.0 and 2.0 in xs
    steps = [b - a for a, b in itertools.pairwise(xs)]
    k = xs.index(2.0)
    assert steps[k] == pytest.approx(0.1) and steps[k - 1] == pytest.approx(0.1)
    assert steps[-2] > steps[k + 1]
    assert all(s > 0 for s in steps)


def test_branch_capacitance_mixes_the_two_media_by_area() -> None:
    coords = (0.0, 1.0, 2.0)
    net = Network(coords, coords, lambda x, y: 4.0 if y < 1 else 1.0)
    assert net.cx(0, 1) == pytest.approx((4.0 + 1.0) / 2)       # medio tramo de cada uno
    assert net.cx(0, 0) == pytest.approx(4.0 / 2)               # borde: solo media celda
    assert net.cy(1, 0) == pytest.approx(4.0)


def test_nodes_outside_the_material_have_no_neighbours() -> None:
    coords = (0.0, 1.0, 2.0, 3.0)
    net = Network(coords, coords, lambda x, y: 1.0 if x < 1 else 0.0)
    assert net.neighbours(3, 1) == []
    assert {node for node, _ in net.neighbours(1, 1)} == {(0, 1), (1, 0), (1, 2)}


def test_parallel_plates_give_width_over_height() -> None:
    xs = tuple(float(k) for k in range(PLATE_W + 1))
    ys = tuple(float(k) for k in range(PLATE_H + 1))
    net = Network(xs, ys, lambda x, y: 1.0)
    top = [(i, PLATE_H) for i in range(PLATE_W + 1)]
    fixed = {n: 1.0 for n in top} | {(i, 0): 0.0 for i in range(PLATE_W + 1)}
    sol = solve(net, fixed, 1.5, tol=1e-12)
    assert sol.at(1.5, 1.0) == pytest.approx(0.5)               # bordes libres: campo uniforme
    assert flux(net, sol, top) == pytest.approx(PLATE_W / PLATE_H)


def test_fixed_sweeps_ignore_the_tolerance() -> None:
    xs = tuple(float(k) for k in range(PLATE_W + 1))
    ys = tuple(float(k) for k in range(PLATE_H + 1))
    net = Network(xs, ys, lambda x, y: 1.0)
    columns = range(PLATE_W + 1)
    fixed = {(i, PLATE_H): 1.0 for i in columns} | {(i, 0): 0.0 for i in columns}
    untouched = solve(net, fixed, 1.5, tol=1e9, sweeps=0)
    assert untouched.at(1.0, 1.0) == 0.0 and untouched.at(1.0, 2.0) == 1.0
    long_run = solve(net, fixed, 1.5, tol=1e9, sweeps=200)
    converged = solve(net, fixed, 1.5, tol=1e-14)
    for got, expected in zip(long_run.v, converged.v, strict=True):
        assert got == pytest.approx(expected, abs=1e-12)


def test_mirrored_solution_is_symmetric() -> None:
    sol = microstrip(STRIP_H / 4, 1.5, 6 * STRIP_H)
    full = mirrored(sol)
    assert full.xs[0] == -full.xs[-1]
    assert full.at(-STRIP_W / 3, STRIP_H / 2) == pytest.approx(full.at(STRIP_W / 3, STRIP_H / 2))


def test_microstrip_has_the_strip_at_one_volt_and_the_walls_at_zero() -> None:
    sol = microstrip(STRIP_H / 4, 1.5, 6 * STRIP_H)
    assert sol.at(0.0, STRIP_H) == pytest.approx(1.0)
    assert sol.at(STRIP_W, 0.0) == pytest.approx(0.0)
    under = [sol.at(0.0, STRIP_H * k / 4) for k in range(5)]
    assert under == sorted(under)                               # sube del plano a la pista
    assert all(0.0 <= v <= 1.0 for row in sol.v for v in row)


def test_bend_copper_is_an_l() -> None:
    copper = in_bend(BEND_WIDTH, BEND_ARM)
    assert copper(0, 0) and copper(BEND_ARM - 1, BEND_ARM - 1)
    assert not copper(0, BEND_WIDTH) and not copper(BEND_ARM, 0)


def test_bend_resistance_matches_the_corner_of_the_chapter() -> None:
    sol, squares = bend()
    straight = 2 * (BEND_ARM - BEND_WIDTH) / BEND_WIDTH       # cuadrados de los dos brazos
    assert squares - straight == pytest.approx(0.54, abs=0.01)  # la esquina, n = 10 (cap. 11)
    assert sol.at(0.0, BEND_WIDTH / 2) == pytest.approx(1.0)
