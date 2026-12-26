"""Reglas de diseño de una placa: anchos, separaciones y taladros que comprueba el DRC.

Los valores por defecto son prudentes para un fabricante de prototipos barato (pistas y
separaciones de 0,25 mm, taladro mínimo de 0,3 mm); cada diseño puede pasar los suyos.
"""

from dataclasses import dataclass
from typing import Any

import pcbnew


@dataclass(frozen=True)
class Rules:
    """Reglas de la placa, en milímetros."""

    track_width: float = 0.5
    min_track_width: float = 0.25
    clearance: float = 0.25
    via_diameter: float = 0.8
    via_drill: float = 0.4
    min_drill: float = 0.3
    min_annular: float = 0.15
    hole_clearance: float = 0.25
    edge_clearance: float = 0.5
    edge_width: float = 0.1
    copper_layers: int = 2
    thickness: float = 1.6
    text_thickness_ratio: float = 0.15


def mm(value: float) -> int:
    return int(pcbnew.FromMM(value))


def apply_rules(board: Any, rules: Rules) -> None:  # noqa: ANN401 - pcbnew.BOARD no tiene tipos
    board.SetCopperLayerCount(rules.copper_layers)
    settings = board.GetDesignSettings()
    settings.SetBoardThickness(mm(rules.thickness))
    settings.m_TrackMinWidth = mm(rules.min_track_width)
    settings.m_MinClearance = mm(rules.clearance)
    settings.m_MinThroughDrill = mm(rules.min_drill)
    settings.m_ViasMinSize = mm(rules.min_drill + 2 * rules.min_annular)
    settings.m_ViasMinAnnularWidth = mm(rules.min_annular)
    settings.m_HoleClearance = mm(rules.hole_clearance)
    settings.m_CopperEdgeClearance = mm(rules.edge_clearance)
    default = settings.m_NetSettings.GetDefaultNetclass()
    default.SetClearance(mm(rules.clearance))
    default.SetTrackWidth(mm(rules.track_width))
    default.SetViaDiameter(mm(rules.via_diameter))
    default.SetViaDrill(mm(rules.via_drill))
