import math

import pytest
from figures.em_model_constants import MU0
from figures.em_model_induction import (
    WPT_COIL,
    Coil,
    bridge_frequency,
    coupling,
    link,
    loop_mutual,
    loop_self,
    mutual,
    self_inductance,
)


def neumann_loops(r1: float, r2: float, d: float, steps: int = 400) -> float:
    """Fórmula de Neumann sumada a mano entre dos espiras coaxiales."""
    total = 0.0
    dphi = 2 * math.pi / steps
    for k in range(steps):
        phi = k * dphi
        dist = math.sqrt(r1 * r1 + r2 * r2 - 2 * r1 * r2 * math.cos(phi) + d * d)
        total += math.cos(phi) / dist
    return MU0 / (4 * math.pi) * r1 * r2 * total * dphi * 2 * math.pi


def test_loop_mutual_matches_neumann_sum() -> None:
    assert loop_mutual(0.05, 0.03, 0.02) == pytest.approx(neumann_loops(0.05, 0.03, 0.02),
                                                          rel=1e-6)


def test_loop_mutual_far_away_tends_to_dipole() -> None:
    r, d = 0.01, 1.0
    dipole = MU0 * math.pi * r**4 / (2 * d**3)
    assert loop_mutual(r, r, d) == pytest.approx(dipole, rel=1e-3)


def test_loop_self_inductance_formula() -> None:
    assert loop_self(0.05, 0.5e-3) == pytest.approx(MU0 * 0.05 * (math.log(800) - 2))


def test_reference_coil_geometry() -> None:
    assert WPT_COIL.length == pytest.approx(17.1e-3)
    assert WPT_COIL.positions(1.0)[:2] == pytest.approx([1.0, 1.0009])


def test_reference_coil_inductance_is_43_7_microhenries() -> None:
    assert self_inductance(WPT_COIL) == pytest.approx(43.7e-6, rel=2e-3)


def test_single_turn_coil_is_one_loop() -> None:
    one = Coil(1, 0.03, 1e-3, 0.2e-3)
    assert self_inductance(one) == pytest.approx(loop_self(0.03, 0.2e-3))
    assert mutual(one, 0.01) == pytest.approx(loop_mutual(0.03, 0.03, 0.01))


@pytest.mark.parametrize(
    ("gap_mm", "k"), [(5, 0.362), (10, 0.284), (20, 0.186), (40, 0.090), (80, 0.029)],
)
def test_coupling_table_of_chapter_17(gap_mm: int, k: float) -> None:
    assert coupling(WPT_COIL, gap_mm * 1e-3) == pytest.approx(k, abs=1e-3)


def test_coupling_falls_with_distance() -> None:
    ks = [coupling(WPT_COIL, g * 1e-3) for g in (5, 20, 60)]
    assert ks == sorted(ks, reverse=True)


def test_bridge_frequency_from_timer1() -> None:
    assert bridge_frequency() == pytest.approx(145454.5, abs=0.1)
    assert bridge_frequency(48) == pytest.approx(163265.3, abs=0.1)


def test_link_at_20_mm_matches_chapter_19() -> None:
    result = link(0.186, bridge_frequency(), self_inductance(WPT_COIL))
    assert result.i1 == pytest.approx(0.407, abs=2e-3)
    assert result.p_load == pytest.approx(0.426, abs=2e-3)
    assert result.eff_link == pytest.approx(0.906, abs=2e-3)
    assert 0 < result.eff_total < result.eff_link < 1


def test_link_without_coupling_delivers_nothing() -> None:
    result = link(0.0, bridge_frequency(), self_inductance(WPT_COIL))
    assert result.i2 == 0
    assert result.p_load == 0
