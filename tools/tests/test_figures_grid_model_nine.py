import cmath
import math

import pytest
from figures.grid_model import OMEGA_WSCC
from figures.grid_model_nine import (
    NINE_E,
    NINE_LINES,
    NINE_LOADS,
    NINE_PM,
    kron,
    nine_bus_matrices,
    nine_bus_power,
    nine_bus_stable,
    nine_bus_swing,
)

CRITICAL_MS = 161.1     # tiempo crítico del capítulo 21 (falta en 7, abre la línea 5-7)


def test_nine_bus_prefault_matrix_matches_the_published_one() -> None:
    faulted, post = nine_bus_matrices(7, (5, 7))
    assert faulted[1][1] == pytest.approx(-5.4855j, abs=1e-3)
    assert faulted[0][1] == 0
    assert post[0][0] == pytest.approx(1.1386 - 2.2966j, abs=2e-3)


def test_nine_bus_power_equals_mechanical_power_before_the_fault() -> None:
    _, pre = nine_bus_matrices(7, (0, 0))      # sin abrir ninguna línea: la red previa
    angles = [cmath.phase(e) for e in NINE_E]
    assert nine_bus_power(pre, angles) == pytest.approx(list(NINE_PM), abs=1e-3)


def test_nine_bus_swing_reproduces_the_chapter_peak() -> None:
    swing = nine_bus_swing(5 / 60, t_end=1.0)
    peak = max(math.degrees(d[1] - d[0]) for _, d in swing)
    assert peak == pytest.approx(85.6, abs=0.2)
    assert swing[0][0] == 0


def test_nine_bus_swing_split_step_lands_on_the_clearing_time_and_ignores_dt() -> None:
    fine = nine_bus_swing(5 / 60, t_end=1.0, split=True)
    coarse = nine_bus_swing(5 / 60, t_end=1.0, dt=0.01, split=True)
    times = [t for t, _ in coarse]
    assert any(abs(t - 5 / 60) < 1e-12 for t in times)
    assert abs(times[-1] - 1.0) < 1e-9

    def peak(swing: list[tuple[float, list[float]]]) -> float:
        return max(math.degrees(d[1] - d[0]) for _, d in swing)

    assert abs(peak(fine) - peak(coarse)) < 0.02
    unsplit = nine_bus_swing(5 / 60, t_end=1.0, dt=0.01)
    assert abs(peak(unsplit) - peak(fine)) > 0.5


def test_nine_bus_is_stable_just_below_the_critical_time_and_unstable_just_above() -> None:
    assert nine_bus_stable((CRITICAL_MS - 2) / 1000)
    assert not nine_bus_stable((CRITICAL_MS + 2) / 1000)


def test_kron_of_a_star_gives_the_delta_branch() -> None:
    # Estrella de tres reactancias j1 con el centro (nudo 2) eliminado: rama de 1/(j2) entre 0 y 1.
    y = 1 / 1j
    star = [[y, 0, -y], [0, y, -y], [-y, -y, 3 * y]]
    reduced = kron(star, [0, 1])
    assert reduced[0][1] == pytest.approx(-y / 3)


def test_nine_bus_data_names_and_frequency() -> None:
    assert [ln.name for ln in NINE_LINES] == ["4-5", "4-6", "5-7", "6-9", "7-8", "8-9"]
    assert sorted(ld.name for ld in NINE_LOADS.values()) == ["A", "B", "C"]
    assert pytest.approx(376.99, abs=0.01) == OMEGA_WSCC
