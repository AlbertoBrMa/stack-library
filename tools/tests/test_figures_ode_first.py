import pytest
from figures.ode_first import NoEquilibriumError, phase_line, stability
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements

PLOT = Plot(0, 0, 200, 40, (-0.5, 1.5), (0.0, 1.0))


def logistic(y: float) -> float:
    return y * (1 - y)


def test_stability_reads_the_sign_of_f() -> None:
    assert stability(logistic, 1.0)
    assert not stability(logistic, 0.0)
    assert not stability(lambda y: y * y, 0.0)


def test_stability_rejects_a_flat_point() -> None:
    with pytest.raises(NoEquilibriumError):
        stability(lambda _y: 0.0, 0.3)


def test_phase_line_has_one_arrow_per_segment_and_two_points() -> None:
    c = Canvas(200, 40)
    phase_line(c, PLOT, logistic, (0.0, 1.0), 0.5)
    assert len(elements(c, "polygon")) == 3
    circles = elements(c, "circle")
    assert len(circles) == 2
    assert circles[0].get("fill") != circles[1].get("fill")
