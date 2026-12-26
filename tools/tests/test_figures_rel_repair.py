import pytest
from figures.plot_axes import ticks
from figures.rel_repair import (
    Loop,
    Span,
    Step,
    TextTooWideError,
    procedure,
    procedure_height,
    range_bars,
    range_bars_height,
    step_height,
)

STEPS = [
    Step("Recepción", ["síntoma del cliente"], note=["fotos", "número de serie"]),
    Step("Medidas", ["sin alimentar", "con fuente limitada"]),
    Step("Prueba"),
]


def test_step_height_grows_with_the_lines() -> None:
    assert step_height(STEPS[1]) > step_height(STEPS[0]) > step_height(STEPS[2])


def test_procedure_draws_every_step_note_and_loop() -> None:
    svg = procedure(STEPS, [Loop(2, 1, "falla")])
    for text in ("Recepción", "síntoma del cliente", "número de serie", "Prueba", "falla"):
        assert text in svg
    assert 'rotate(-90' in svg


def test_procedure_height_matches_the_viewbox() -> None:
    svg = procedure(STEPS)
    assert f'viewBox="0 0 680 {procedure_height(STEPS):g}"' in svg


def test_procedure_rejects_text_that_does_not_fit() -> None:
    with pytest.raises(TextTooWideError):
        procedure([Step("x" * 60)])


def test_range_bars_draws_rows_and_marks() -> None:
    spans = [Span("Baja tensión, alterna", 50, 1000, note="2014/35/UE"), Span("Otra", 1, 5)]
    svg = range_bars(spans, (1, 2000), ticks([1, 10, 100, 1000]), "tensión", x_log=True,
                     marks=[(60, "60 V")])
    for text in ("Baja tensión, alterna", "2014/35/UE", "60 V", "tensión"):
        assert text in svg
    assert f'viewBox="0 0 680 {range_bars_height(2):g}"' in svg


def test_range_bars_rejects_long_labels() -> None:
    with pytest.raises(TextTooWideError):
        range_bars([Span("y" * 80, 1, 2)], (0, 3), ticks([0, 3]), "x")
