import math
import xml.etree.ElementTree as ET

import pytest
from figures.plot_axes import Plot
from figures.rel_stats import (
    NoFailuresError,
    NonPositiveTimeError,
    ProbabilityError,
    WeibullPaper,
    bars,
    censored_sample,
    johnson_ranks,
    percent_label,
    rank_regression,
    steps,
    weibull_cdf,
    weibull_hazard,
    weibull_mle,
    weibull_y,
)
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros


def floats(points: str) -> list[tuple[float, float]]:
    pairs = [p.split(",") for p in points.split()]
    return [(float(x), float(y)) for x, y in pairs]


def test_weibull_y_is_zero_at_632_percent_and_rejects_edges() -> None:
    assert weibull_y(1 - math.exp(-1)) == pytest.approx(0)
    for bad in (0.0, 1.0, -0.1):
        with pytest.raises(ProbabilityError):
            weibull_y(bad)


def test_cdf_and_hazard_follow_their_formulas() -> None:
    assert weibull_cdf(1000, 2, 1000) == pytest.approx(1 - math.exp(-1))
    assert weibull_hazard(500, 1, 1000) == pytest.approx(1e-3)
    assert weibull_hazard(500, 2, 1000) == pytest.approx(1e-3)


def test_percent_label_uses_comma() -> None:
    assert percent_label(63.2) == "63,2 %"
    assert percent_label(1) == "1 %"


def test_weibull_line_has_slope_beta_on_the_paper() -> None:
    paper = WeibullPaper(50, 20, 400, 300, (10, 1e5), (0.01, 0.99))
    c = Canvas(500, 400)
    paper.line(c, 2.0, 1000)
    (x0, y0), (x1, y1) = floats(next(parse(c.render()).iter(f"{SVG}polyline")).get("points", ""))
    plot = paper.plot
    # Pendiente en unidades de datos: Δy / Δln t
    dy = (y0 - y1) / plot.height * (plot.y_range[1] - plot.y_range[0])
    dlnt = (x1 - x0) / plot.width * math.log(plot.x_range[1] / plot.x_range[0])
    assert dy / dlnt == pytest.approx(2.0, rel=0.02)


def test_frame_labels_only_percents_inside_range() -> None:
    paper = WeibullPaper(50, 20, 400, 300, (10, 1e4), (0.05, 0.95))
    c = Canvas(500, 400)
    paper.frame(c, [(100, "100 h")], "tiempo")
    labels = [t.text for t in parse(c.render()).iter(f"{SVG}text")]
    assert "63,2 %" in labels
    assert "1 %" not in labels
    assert "99 %" not in labels


def test_point_and_hollow_marks() -> None:
    paper = WeibullPaper(50, 20, 400, 300, (10, 1e4), (0.01, 0.99))
    c = Canvas(500, 400)
    paper.point(c, 100, 0.5)
    paper.hollow(c, 200, 0.5)
    circles = list(parse(c.render()).iter(f"{SVG}circle"))
    assert len(circles) == 2
    assert circles[1].get("fill") == "none"


def test_bars_draw_one_rect_per_bin_from_the_floor() -> None:
    plot = Plot(0, 0, 90, 100, (0, 3), (0, 10))
    c = Canvas(100, 100)
    bars(c, plot, [0, 1, 2, 3], [5, 10, 2])
    rects = list(parse(c.render()).iter(f"{SVG}rect"))
    assert len(rects) == 3
    first = rects[0]
    assert (first.get("x"), first.get("y"), first.get("width"), first.get("height")) == (
        "0", "50", "30", "50")


def test_bars_skip_empty_bins_clip_at_the_top_and_leave_the_gap() -> None:
    plot = Plot(0, 0, 100, 100, (0, 2), (0, 10))
    c = Canvas(100, 100)
    bars(c, plot, [0, 1, 2], [0, 15], gap=2)
    rects = list(parse(c.render()).iter(f"{SVG}rect"))
    assert len(rects) == 1
    assert (rects[0].get("x"), rects[0].get("y"), rects[0].get("width")) == ("51", "0", "48")


def test_steps_jump_at_each_time() -> None:
    plot = Plot(0, 0, 100, 100, (0, 10), (0, 1))
    c = Canvas(100, 100)
    steps(c, plot, [2, 5], [0.5, 0.25], end=10)
    pts = floats(next(parse(c.render()).iter(f"{SVG}polyline")).get("points", ""))
    assert pts[0] == (0, 0)
    assert pts[1] == (20, 0)
    assert pts[2] == (20, 50)
    assert pts[-1] == (100, 75)


def test_censored_sample_cuts_at_stop_and_is_reproducible() -> None:
    units = censored_sample(50, 2.0, 5000, 3000, seed=7)
    assert units == censored_sample(50, 2.0, 5000, 3000, seed=7)
    assert sum(failed for _, failed in units) == 19
    assert all(t == 3000 for t, failed in units if not failed)


def test_johnson_ranks_match_the_hand_example_and_bernard_without_censoring() -> None:
    mixed = [(10.0, True), (15.0, False), (20.0, True), (25.0, False), (30.0, True)]
    expected = [(o - 0.3) / 5.4 for o in (1, 2.25, 4.125)]
    assert [f for _, f in johnson_ranks(mixed)] == pytest.approx(expected)
    full = [(float(t), True) for t in (1, 2, 3)]
    assert [f for _, f in johnson_ranks(full)] == pytest.approx([0.7 / 3.4, 0.5, 2.7 / 3.4])


def test_johnson_ranks_put_a_failure_before_a_censored_unit_at_the_same_time() -> None:
    tied = [(10.0, False), (10.0, True), (20.0, True)]
    assert [f for _, f in johnson_ranks(tied)] == pytest.approx([0.7 / 3.4, (2.5 - 0.3) / 3.4])


def test_mle_rejects_samples_without_failures_or_with_non_positive_times() -> None:
    with pytest.raises(NoFailuresError):
        weibull_mle([(10.0, False)])
    with pytest.raises(NonPositiveTimeError):
        weibull_mle([(0.0, True), (5.0, True)])


def test_mle_recovers_the_parameters_of_a_large_sample() -> None:
    beta, eta = weibull_mle(censored_sample(3000, 2.5, 800, 1000, seed=3))
    assert beta == pytest.approx(2.5, rel=0.05)
    assert eta == pytest.approx(800, rel=0.05)


def test_rank_regression_recovers_an_exact_line() -> None:
    points = [(50 * (-math.log(1 - f)) ** (1 / 3), f) for f in (0.1, 0.5, 0.9)]
    beta, eta = rank_regression(points)
    assert beta == pytest.approx(3)
    assert eta == pytest.approx(50)
