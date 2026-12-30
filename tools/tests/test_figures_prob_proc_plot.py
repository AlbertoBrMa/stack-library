import itertools

import pytest
from figures.plot_axes import Plot
from figures.prob_proc_plot import bands, collinear_free, log_log, side_histogram, thinned
from figures.svg import Canvas
from grid_svg import elements, points

PLOT = Plot(0, 0, 100, 100, (0.0, 1.0), (-2.0, 2.0))


def test_collinear_free_drops_the_middle_of_straight_runs() -> None:
    walk = [(0.0, 0.0), (1.0, 1.0), (2.0, 2.0), (3.0, 1.0), (4.0, 0.0), (5.0, 0.0)]
    assert collinear_free(walk) == [(0.0, 0.0), (2.0, 2.0), (4.0, 0.0), (5.0, 0.0)]


def test_collinear_free_keeps_a_turn_back_and_short_lines() -> None:
    back = [(0.0, 0.0), (2.0, 0.0), (1.0, 0.0)]
    assert collinear_free(back) == back
    assert collinear_free(back[:1]) == back[:1]
    assert collinear_free([]) == []


def test_log_log_takes_exponents() -> None:
    flat = [v for p in log_log([(10.0, 0.01), (1000.0, 1.0)]) for v in p]
    assert flat == pytest.approx([1.0, -2.0, 3.0, 0.0])


def test_thinned_keeps_the_ends_and_spaces_the_rest() -> None:
    curve = [(x / 10, float(x)) for x in range(11)]
    kept = thinned(curve, 0.25)
    assert kept[0] == curve[0]
    assert kept[-1] == curve[-1]
    xs = [p[0] for p in kept[:-1]]
    assert all(b - a >= 0.25 - 1e-12 for a, b in itertools.pairwise(xs))


@pytest.mark.parametrize("curve", [[], [(0.0, 1.0)]])
def test_thinned_handles_short_curves(curve: list[tuple[float, float]]) -> None:
    assert thinned(curve, 1.0) == curve


def test_side_histogram_draws_one_bar_per_filled_bin() -> None:
    c = Canvas(100, 100)
    side_histogram(PLOT, c, [-1.5, -1.4, 0.1, 0.2, 0.3], 4)
    bars = elements(c, "rect")
    assert len(bars) == 2  # dos clases con valores
    assert all(float(b.get("x", "nan")) == 0.0 for b in bars)


def test_bands_fill_two_symmetric_polygons() -> None:
    c = Canvas(100, 100)
    bands(c, PLOT, 1.0, 2.0)
    outer, inner = elements(c, "polygon")
    assert sorted(y for _, y in points(inner)) == pytest.approx([25.0, 25.0, 75.0, 75.0])
    assert sorted(y for _, y in points(outer)) == pytest.approx([0.0, 0.0, 100.0, 100.0])
    assert outer.get("opacity") is not None or outer.get("fill-opacity") is not None
