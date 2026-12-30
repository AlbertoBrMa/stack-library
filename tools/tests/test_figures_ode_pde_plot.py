import pytest
from figures.ode_pde_model import LENGTH
from figures.ode_pde_plot import MM, flank_point, profile, spaced_mm


def test_profile_spans_the_fin_in_millimetres() -> None:
    points = profile(lambda x: 2 * x, steps=4)
    assert [p[0] for p in points] == pytest.approx([0.0, 25.0, 50.0, 75.0, 100.0])
    assert points[-1][1] == pytest.approx(2 * LENGTH)
    assert spaced_mm(2)[-1] == pytest.approx(LENGTH)
    assert pytest.approx(1e-3) == MM


def test_flank_point_finds_the_falling_side() -> None:
    hill = [(0.0, 0.0), (1.0, 5.0), (2.0, 10.0), (3.0, 7.0), (4.0, 2.0)]
    assert flank_point(hill, 0.8) == (3.0, 7.0)
    assert flank_point(hill, 0.1) == (4.0, 2.0)
    assert flank_point([(0.0, 1.0), (1.0, 2.0)], 0.5) == (1.0, 2.0)
