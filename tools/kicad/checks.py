"""ERC, DRC y salidas de fabricación de un proyecto de KiCad, con informes legibles.

Cada comprobación devuelve una lista de `Finding`: los que tienen `fails=True` hacen fallar el
diseño; los demás (avisos de ERC admitidos) solo se listan.
"""

import json
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from kicad import cli

DRC_SECTIONS = {
    "violations": "DRC",
    "unconnected_items": "SIN CONECTAR",
    "schematic_parity": "PARIDAD",
}
FAB_LAYERS = ("F.Cu", "B.Cu", "Edge.Cuts")
MAX_ITEMS = 3


@dataclass(frozen=True)
class Finding:
    check: str
    severity: str
    kind: str
    text: str
    fails: bool = True

    def line(self) -> str:
        mark = "" if self.fails else " (admitido)"
        return f"{self.check:<12} {self.severity:<8} {self.kind}: {self.text}{mark}"


def describe(violation: dict[str, Any]) -> str:
    """Descripción y elementos de una infracción, con su posición en milímetros."""
    parts = []
    for item in violation.get("items", [])[:MAX_ITEMS]:
        pos = item.get("pos") or {}
        where = f" @ ({pos['x']:g}, {pos['y']:g})" if "x" in pos and "y" in pos else ""
        parts.append(f"{item.get('description', '?')}{where}")
    items = " | ".join(parts)
    return f"{violation.get('description', '')}" + (f" — {items}" if items else "")


def to_finding(check: str, violation: dict[str, Any], admitted: dict[str, str]) -> Finding:
    severity = str(violation.get("severity", "error"))
    kind = str(violation.get("type", "?"))
    fails = not (severity == "warning" and kind in admitted)
    return Finding(check, severity, kind, describe(violation), fails)


def erc_findings(report: dict[str, Any], admitted: dict[str, str]) -> list[Finding]:
    """Los avisos cuyo tipo está en `admitted` se listan sin hacer fallar; los errores, siempre."""
    # Un informe sin las claves esperadas (otra versión de kicad-cli) no puede pasar por limpio.
    sheets = report.get("sheets")
    if not isinstance(sheets, list) or any("violations" not in sheet for sheet in sheets):
        return [unreadable("ERC", "sheets[].violations")]
    return [
        to_finding("ERC", violation, admitted)
        for sheet in sheets
        for violation in sheet["violations"]
    ]


def drc_findings(report: dict[str, Any]) -> list[Finding]:
    """En la placa no se admite nada: ni infracciones, ni conexiones que falten, ni diferencias."""
    missing = [section for section in DRC_SECTIONS if not isinstance(report.get(section), list)]
    if missing:
        return [unreadable("DRC", ", ".join(missing))]
    return [
        to_finding(label, violation, {})
        for section, label in DRC_SECTIONS.items()
        for violation in report[section]
    ]


def unreadable(check: str, keys: str) -> Finding:
    return Finding(check, "error", "informe_ilegible",
                   f"el informe JSON de kicad-cli no trae {keys}: ¿ha cambiado su formato?")


def run_json(*args: str) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="kicad-report-") as tmp:
        target = Path(tmp) / "report.json"
        cli.run(*args[:2], "--format", "json", "--severity-all", "-o", str(target), *args[2:])
        data: dict[str, Any] = json.loads(target.read_text(encoding="utf-8"))
        return data


def erc(schematic: Path, admitted: dict[str, str]) -> list[Finding]:
    return erc_findings(run_json("sch", "erc", str(schematic)), admitted)


def drc(board: Path) -> list[Finding]:
    return drc_findings(run_json("pcb", "drc", "--schematic-parity", str(board)))


def fabrication(board: Path, out: Path) -> list[Finding]:
    """Exporta los Gerber y los taladros; falla si `kicad-cli` da error o falta alguna capa."""
    out.mkdir(parents=True, exist_ok=True)
    try:
        cli.run("pcb", "export", "gerbers", "-o", str(out), str(board))
        cli.run("pcb", "export", "drill", "-o", f"{out}/", str(board))
    except cli.CliError as error:
        return [Finding("FABRICACIÓN", "error", "kicad-cli", str(error))]
    findings = []
    names = [p.name for p in out.iterdir()]
    for layer in FAB_LAYERS:
        stem = f"{board.stem}-{layer.replace('.', '_')}."
        if not any(name.startswith(stem) for name in names):
            findings.append(Finding("FABRICACIÓN", "error", "gerber", f"falta la capa {layer}"))
    if not any(name.endswith(".drl") for name in names):
        findings.append(Finding("FABRICACIÓN", "error", "taladros", "no hay fichero .drl"))
    return findings


def first_difference(old: str, new: str) -> str:
    for number, (a, b) in enumerate(zip(old.splitlines(), new.splitlines(), strict=False), 1):
        if a != b:
            return f"línea {number}: versionado {a.lstrip()[:60]!r}, generado {b.lstrip()[:60]!r}"
    return "una de las dos versiones es más larga"


def compare(generated: dict[str, str], design: Path) -> list[Finding]:
    """Qué ficheros versionados no coinciden con los recién generados."""
    findings = []
    for name, text in sorted(generated.items()):
        target = design / name
        if not target.exists():
            findings.append(
                Finding("VERSIONADO", "error", "falta", f"{name} (regenera sin --check)"))
            continue
        current = target.read_text(encoding="utf-8")
        if current != text:
            findings.append(Finding("VERSIONADO", "error", "difiere",
                                    f"{name}, {first_difference(current, text)}"))
    return findings
