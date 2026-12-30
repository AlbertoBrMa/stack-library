import pytest
from figures.prob_limit_plot import uniform_sum_pdf


@pytest.mark.parametrize("n", [1, 2, 3, 5])
def test_uniform_sum_pdf_has_unit_area(n: int) -> None:
    steps = 2000
    width = n / steps
    area = sum(uniform_sum_pdf((k + 0.5) * width, n) for k in range(steps)) * width
    assert area == pytest.approx(1.0, abs=1e-4)


def test_uniform_sum_pdf_known_values() -> None:
    assert uniform_sum_pdf(1.0, 2) == pytest.approx(1.0)
    assert uniform_sum_pdf(1.5, 3) == pytest.approx(0.75)
    assert uniform_sum_pdf(-0.1, 2) == 0.0
    assert uniform_sum_pdf(2.1, 2) == 0.0
