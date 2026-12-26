"""Huellas de la biblioteca, preparadas como las deja «Actualizar PCB desde el esquema».

Cada huella lleva la referencia, el valor y los campos de su símbolo, y el camino (`path`) al UUID
del símbolo: así el DRC con `--schematic-parity` sabe qué símbolo le corresponde.
"""

from pathlib import Path
from typing import Any

import pcbnew

from kicad import cli

# pcbnew no trae tipos: sus objetos (FOOTPRINT, PAD…) se manejan como Any.
type PcbObject = Any

ROOT_SHEET = "/"


class BoardError(ValueError):
    """Un error en el diseño de la placa: referencia, pad, red o huella que no existe."""


def load(libraries: dict[str, Path], component: cli.Component, sheetfile: str) -> PcbObject:
    library, _, name = component.footprint.partition(":")
    if library not in libraries:
        msg = f"{component.reference}: huella sin biblioteca conocida: {component.footprint!r}"
        raise BoardError(msg)
    footprint = pcbnew.FootprintLoad(str(libraries[library]), name)
    if footprint is None:
        msg = f"{component.reference}: no existe la huella {component.footprint!r}"
        raise BoardError(msg)
    footprint.SetFPID(pcbnew.LIB_ID(library, name))
    footprint.SetReference(component.reference)
    footprint.SetValue(component.value)
    footprint.SetPath(pcbnew.KIID_PATH(f"/{component.uuid}"))
    footprint.SetSheetname(ROOT_SHEET)
    footprint.SetSheetfile(sheetfile)
    for field_name, text in component.fields:
        set_field(footprint, field_name, text)
    return footprint


def set_field(footprint: PcbObject, name: str, text: str) -> None:
    """Copia un campo del símbolo a la huella, oculto (sin él, el DRC los ve distintos)."""
    if footprint.HasField(name):
        footprint.GetField(name).SetText(text)
        return
    field = pcbnew.PCB_FIELD(footprint, pcbnew.FIELD_T_USER, name)
    field.SetText(text)
    field.SetVisible(False)
    field.SetLayer(pcbnew.F_Fab)
    footprint.Add(field)


def pads_numbered(footprint: PcbObject, reference: str, number: str) -> list[PcbObject]:
    pads = [p for p in footprint.Pads() if str(p.GetNumber()) == number]
    if not pads:
        msg = f"la huella de {reference} no tiene el pad {number}"
        raise BoardError(msg)
    return pads
