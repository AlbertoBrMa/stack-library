import pytest
from figures.plot_axes import Plot
from figures.prob_plot import (
    EmptySampleError,
    density,
    density_heights,
    density_histogram,
    ecdf,
    indexed,
    normal_cdf,
    normal_pdf,
    pmf,
    rng,
    scatter,
    vline,
)
from figures.svg import Canvas
from grid_svg import elements, number, points

PLOT = Plot(0, 0, 100, 100, (0.0, 10.0), (0.0, 1.0))


def test_rng_is_reproducible() -> None:
    assert rng().random() == rng().random()
    assert rng().random() != rng(1).random()


def test_density_has_unit_area() -> None:
    heights = density([1, 3, 4], 0.5)
    assert sum(h * 0.5 for h in heights) == pytest.approx(1.0)


def test_density_needs_values() -> None:
    with pytest.raises(EmptySampleError):
        density([0, 0], 1.0)


def test_normal_pdf_and_cdf_known_values() -> None:
    assert normal_pdf(0.0) == pytest.approx(0.398942280, abs=1e-9)
    assert normal_cdf(0.0) == 0.5
    assert normal_cdf(1.96) == pytest.approx(0.975, abs=1e-4)
    assert normal_cdf(3.0, mu=1.0, sigma=2.0) == pytest.approx(normal_cdf(1.0), abs=1e-12)


def test_ecdf_sorts_and_climbs_to_one() -> None:
    xs, ys = ecdf([3.0, 1.0, 2.0, 4.0])
    assert xs == [1.0, 2.0, 3.0, 4.0]
    assert ys == [0.25, 0.5, 0.75, 1.0]


def test_ecdf_needs_values() -> None:
    with pytest.raises(EmptySampleError):
        ecdf([])


def test_scatter_draws_the_inside_points_in_one_path() -> None:
    c = Canvas(100, 100)
    scatter(c, PLOT, [(1.0, 0.5), (11.0, 0.5), (5.0, -1.0), (5.0, 1.0)], radius=1.5)
    (path,) = elements(c, "path")
    assert path.get("d") == "M10 50h0M50 0h0"
    assert path.get("stroke-linecap") == "round"
    assert number(path, "stroke-width") == 3.0
    assert not elements(c, "circle")


def test_scatter_without_inside_points_draws_nothing() -> None:
    c = Canvas(100, 100)
    scatter(c, PLOT, [(11.0, 0.5)])
    assert c.parts == []


def test_indexed_rounds_the_values_and_scales_the_index() -> None:
    assert indexed([0.1 + 0.2, 1.0], step=0.5) == [(0.0, 0.3), (0.5, 1.0)]
    assert indexed([5.0, 6.0, 7.0], range(1, 3)) == [(1.0, 6.0), (2.0, 7.0)]


def test_density_heights_ignore_or_count_the_values_outside() -> None:
    values = [1.0, 1.5, 3.0, 20.0]
    edges, inside = density_heights(values, (0.0, 4.0), 4)
    assert edges == [0.0, 1.0, 2.0, 3.0, 4.0]
    assert sum(inside) == pytest.approx(1.0)
    _, counted = density_heights(values, (0.0, 4.0), 4, count_outside=True)
    assert counted == pytest.approx([0.0, 0.5, 0.0, 0.25])


def test_density_histogram_uses_the_plot_range_and_scale() -> None:
    plot = Plot(0, 0, 100, 100, (0.0, 4.0), (0.0, 1.0))
    plain, scaled = Canvas(100, 100), Canvas(100, 100)
    heights = density_histogram(plot, plain, [0.5, 0.5, 1.5, 3.5], 4)
    assert density_histogram(plot, scaled, [0.5, 0.5, 1.5, 3.5], 4, scale=2.0) == pytest.approx(
        [2 * h for h in heights])
    assert len(elements(plain, "rect")) == 3


def test_vline_spans_the_plot_height() -> None:
    c = Canvas(100, 100)
    vline(PLOT, c, 5.0, dashed=True)
    (line,) = elements(c, "polyline")
    assert sorted(points(line)) == [(50.0, 0.0), (50.0, 100.0)]
    assert line.get("stroke-dasharray") is not None


def test_pmf_draws_one_bar_per_positive_value() -> None:
    c = Canvas(100, 100)
    pmf(c, PLOT, [(1, 0.2), (2, 0.0), (3, 0.5)])
    assert len(elements(c, "polygon")) == 2
