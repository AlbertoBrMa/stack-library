import ast
import re
from pathlib import Path

import pytest
from figures.rel_cell import OCV, SOC, Cell, ocv

ROOT = Path(__file__).resolve().parents[2]
POWER_BATTERIES = ROOT / "books" / "power" / "chapters" / "23-batteries.md"
PYTHON_BLOCK = re.compile(r"^```python\n(.*?)^```", re.DOTALL | re.MULTILINE)


def chapter_tables() -> dict[str, object]:
    """Valores literales de SOC y OCV en el primer bloque del capítulo que los define."""
    text = POWER_BATTERIES.read_text(encoding="utf-8")
    for block in PYTHON_BLOCK.findall(text):
        tree = ast.parse(block)
        values = {
            node.targets[0].id: ast.literal_eval(node.value)
            for node in tree.body
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in {"SOC", "OCV"}
        }
        if values.keys() == {"SOC", "OCV"}:
            return values
    pytest.fail(f"{POWER_BATTERIES} ya no define SOC y OCV en un bloque de Python")


def test_tables_match_the_power_book_chapter() -> None:
    tables = chapter_tables()
    assert list(SOC) == tables["SOC"]
    assert {k: list(v) for k, v in OCV.items()} == tables["OCV"]


def test_ocv_interpolates_and_clamps() -> None:
    assert ocv("liion", 0.5) == pytest.approx(3.74)
    assert ocv("liion", 0.25) == pytest.approx((3.55 + 3.62) / 2)
    assert ocv("nimh", 1.5) == pytest.approx(1.42)
    assert ocv("lfp", -0.2) == pytest.approx(2.50)


def test_cell_drops_by_r0_at_the_first_step() -> None:
    cell = Cell("liion", 3.35, r0=0.05, r1=0.02, c1=1500, soc=0.5)
    assert cell.step(1.0, 1e-6) == pytest.approx(3.74 - 0.05, abs=1e-4)


def test_cell_soc_falls_by_the_charge_drawn() -> None:
    cell = Cell("nimh", 2.0, r0=0.025, r1=0.02, c1=1500)
    cell.step(2.0, 360)
    assert cell.soc == pytest.approx(0.9)
