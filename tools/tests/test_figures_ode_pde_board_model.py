import math

import pytest
from figures.ode_pde_board_model import (
    CELL,
    H_FACE,
    K_CU,
    K_FR4,
    LUMPED_C,
    LUMPED_R,
    ONE_TAU,
    R_JB,
    T_CU,
    T_FR4,
    apply,
    build,
    conjugate_gradient,
    crossing,
    lumped,
    source,
    steady_state,
    tab_mean,
    theta_ja,
    transient,
)

SMALL = 9


def test_build_links_cells_with_the_harmonic_mean() -> None:
    board = build(SMALL, 3, (1, 1))
    copper, fr4 = K_CU * T_CU + K_FR4 * T_FR4, K_FR4 * T_FR4
    assert board.tab == [SMALL * SMALL // 2]
    assert board.east[3 * SMALL + 3] == pytest.approx(copper)
    assert board.east[3 * SMALL + 5] == pytest.approx(2 * copper * fr4 / (copper + fr4))
    assert board.east[SMALL - 1] == 0.0
    assert board.south[-1] == 0.0
    assert sum(board.air) == pytest.approx(2 * H_FACE * (SMALL * CELL) ** 2)


def test_apply_conserves_heat_and_is_symmetric() -> None:
    board = build(SMALL, 3, (1, 1))
    zeros = [0.0] * SMALL**2
    uniform = apply(board, [1.0] * SMALL**2, zeros)
    assert uniform == pytest.approx(board.air)
    x = [float(k % 7) for k in range(SMALL**2)]
    y = [float(k % 5) for k in range(SMALL**2)]
    ax, ay = apply(board, x, zeros), apply(board, y, zeros)
    assert sum(ax) == pytest.approx(sum(a * t for a, t in zip(board.air, x, strict=True)))
    assert sum(a * b for a, b in zip(x, ay, strict=True)) == pytest.approx(
        sum(a * b for a, b in zip(y, ax, strict=True)))


def test_conjugate_gradient_and_steady_balance_the_power() -> None:
    board = build(SMALL, 3, (1, 1))
    zeros = [0.0] * SMALL**2
    temps, iterations = conjugate_gradient(board, [2 * a for a in board.air], zeros, zeros)
    assert temps == pytest.approx([2.0] * SMALL**2)
    assert iterations < SMALL**2
    hot = steady_state(board, 0.5)
    assert sum(a * t for a, t in zip(board.air, hot, strict=True)) == pytest.approx(0.5)
    assert max(hot) == pytest.approx(tab_mean(board, hot))
    assert sum(source(board, 0.5)) == pytest.approx(0.5)


def test_theta_ja_matches_the_chapter() -> None:
    assert round(theta_ja(build()), 1) == pytest.approx(66.2)


def test_transient_on_one_cell_is_implicit_euler() -> None:
    board = build(1, 1, (1, 1))
    curve = transient(board, 3.0, power=1.0)
    c, g = board.capacity[0], board.air[0]
    rise, dt, t = 0.0, 1.0, 0.0
    for when, value in curve[1:]:
        rise = (c / dt * rise + 1.0) / (c / dt + g)
        t += dt
        assert when == pytest.approx(t)
        assert value == pytest.approx(R_JB + rise)
        dt *= 1.1


def test_lumped_and_crossing() -> None:
    assert lumped(0.0) == 0.0
    tau = LUMPED_R * LUMPED_C
    curve = [(k * tau / 1000, math.expm1(-k / 1000) * -1) for k in range(3001)]
    assert crossing(curve, ONE_TAU) == pytest.approx(tau, rel=1e-4)
    assert crossing(curve, 2.0) == math.inf
