import math

import pytest
from figures.em_model_radiation_fdtd import (
    UnstableGridError,
    gaussian,
    mur,
    run_1d,
    run_2d,
)

CELLS = 201


def test_gaussian_peaks_at_t0() -> None:
    g = gaussian(30, 10)
    assert g(30) == 1.0
    assert g(40) == pytest.approx(math.exp(-1))


def test_mur_is_exact_at_the_magic_time_step() -> None:
    assert mur(1.0) == 0.0
    assert mur(0.5) == pytest.approx(-1 / 3)


def test_pulse_moves_one_cell_per_step_with_courant_one() -> None:
    g = gaussian(40, 8)
    shots = run_1d([1.0] * CELLS, 61, lambda n: [(100, g(n))], courant=1.0, snapshots=(60,))
    field = shots[60]
    peak = max(range(CELLS), key=field.__getitem__)
    assert abs(peak - 100) == 20


def test_dielectric_reflects_one_third_inverted() -> None:
    g = gaussian(160, 40)
    eps = [1.0] * 500 + [4.0] * 500
    field = run_1d(eps, 1201, lambda n: [(250, g(n))], snapshots=(1200,))[1200]
    assert min(field[:500]) == pytest.approx(-1 / 3, abs=0.01)
    assert max(field[500:]) == pytest.approx(2 / 3, abs=0.01)


def test_unstable_courant_numbers_are_rejected() -> None:
    with pytest.raises(UnstableGridError):
        run_1d([1.0] * 10, 1, lambda n: [], courant=1.1)
    with pytest.raises(UnstableGridError):
        run_2d((5, 5), 1, lambda n: [], courant=0.8)


def test_a_full_conducting_wall_blocks_everything() -> None:
    wall = [(15, j) for j in range(21)]
    g = gaussian(15, 5)
    ez = run_2d((31, 21), 60, lambda n: [((5, 10), g(n))], conductor=wall)
    assert max(abs(v) for row in ez[16:] for v in row) == 0.0
    assert max(abs(v) for row in ez[:15] for v in row) > 0.0

