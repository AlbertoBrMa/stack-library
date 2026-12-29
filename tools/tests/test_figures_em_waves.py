import pytest
from figures.em_waves import frequency_label, frequency_ticks


@pytest.mark.parametrize(
    ("f", "text"),
    [(10.0, "10 Hz"), (1e5, "100 kHz"), (2.5e6, "2,5 MHz"), (1e9, "1 GHz"), (0.5, "0,5 Hz")],
)
def test_frequency_label_uses_si_prefixes_and_decimal_comma(f: float, text: str) -> None:
    assert frequency_label(f) == text


def test_frequency_ticks_cover_the_decades_inside_the_range() -> None:
    assert [t for _, t in frequency_ticks(1e6, 1e9)] == ["1 MHz", "10 MHz", "100 MHz", "1 GHz"]
    assert [f for f, _ in frequency_ticks(3.0, 2e3)] == [10.0, 100.0, 1000.0]
    assert [t for _, t in frequency_ticks(10.0, 1e9, every=2)] == [
        "10 Hz", "1 kHz", "100 kHz", "10 MHz", "1 GHz",
    ]
