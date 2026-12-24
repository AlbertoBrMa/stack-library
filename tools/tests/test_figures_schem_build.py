from pathlib import Path

import pytest
import schemdraw.elements as elm
from figures import build, schem
from figures.style import INK


def test_polish_maps_colours_rounds_numbers_and_keeps_text() -> None:
    raw = (
        '<svg xmlns="http://www.w3.org/2000/svg" height="10.123456pt" width="20pt" '
        'viewBox="-1.5 -2.25 20.123456 10.123456"><path d="M 0.123456,1" '
        'style="stroke:black;fill:none;stroke-dasharray:-;" /><text fill="black" '
        'font-family="sans"><tspan>1.23456 V</tspan></text></svg>'
    )
    svg = schem.polish(raw)
    assert f"stroke:{INK}" in svg
    assert f'fill="{INK}"' in svg
    assert "dasharray" not in svg
    assert 'font-family="sans"' not in svg
    assert 'd="M 0.12,1"' in svg
    assert 'width="20.12" height="10.12"' in svg
    assert "1.23456 V" in svg


def test_drawing_to_svg_uses_page_colours() -> None:
    with schem.drawing() as d:
        elm.Resistor().label("R1")  # type: ignore[no-untyped-call]  # schemdraw no lo tipa
    svg = schem.to_svg(d)
    assert svg.startswith("<svg") and "R1" in svg
    assert "black" not in svg


def write_source(directory: Path, name: str, body: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    source = directory / f"{name}.py"
    source.write_text(body, encoding="utf-8")
    return source


GOOD = 'def draw() -> str:\n    return \'<svg viewBox="0 0 1 1"></svg>\\n\'\n'


def test_build_writes_svgs_and_check_reports_stale_ones(tmp_path: Path) -> None:
    source = write_source(tmp_path / "libro" / "figures" / "src", "01-a", GOOD)
    assert build.build([source], check=True) == [tmp_path / "libro" / "figures" / "01-a.svg"]
    build.build([source], check=False)
    assert build.build([source], check=True) == []
    assert build.find_sources(tmp_path) == [source]


@pytest.mark.parametrize(
    ("body", "problem"),
    [
        ("x = 1\n", "draw"),
        ("def draw() -> str:\n    return 'hola'\n", "viewBox"),
        ("def draw() -> str:\n    raise RuntimeError('roto')\n", "ha fallado"),
    ],
)
def test_build_explains_broken_sources(tmp_path: Path, body: str, problem: str) -> None:
    source = write_source(tmp_path / "libro" / "figures" / "src", "01-a", body)
    with pytest.raises(build.FigureError, match=problem):
        build.render(source)


def test_names_must_be_unique_across_books(tmp_path: Path) -> None:
    a = write_source(tmp_path / "a" / "figures" / "src", "01-x", GOOD)
    b = write_source(tmp_path / "b" / "figures" / "src", "01-x", GOOD)
    with pytest.raises(build.FigureError, match="renómbrala"):
        build.check_unique_names([a, b])


def test_published_figures_match_their_sources() -> None:
    assert build.main(["--check"]) == 0
