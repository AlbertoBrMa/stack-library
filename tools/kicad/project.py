"""El fichero de proyecto (`.kicad_pro`), que es JSON.

El esquema escribe uno mínimo; al guardar la placa, pcbnew lo reescribe completo con las reglas de
diseño. pcbnew no conoce el esquema, así que después se le pone a la hoja raíz su UUID.
"""

import json
from pathlib import Path

from kicad import sexpr

PROJECT_VERSION = 3


def write_project(out: Path, name: str) -> None:
    project = out / f"{name}.kicad_pro"
    meta = {"meta": {"filename": project.name, "version": PROJECT_VERSION}}
    project.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def fix_project(out: Path, name: str) -> None:
    project = out / f"{name}.kicad_pro"
    settings = json.loads(project.read_text(encoding="utf-8"))
    sheet = sexpr.parse((out / f"{name}.kicad_sch").read_text(encoding="utf-8"))
    root = sexpr.value(sheet, "uuid")
    for entry in settings.get("schematic", {}).get("top_level_sheets", []):
        entry["uuid"] = root
    project.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
