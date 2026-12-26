"""Hacer la placa (`.kicad_pcb`) de un esquema con el módulo `pcbnew` de KiCad.

    pcb = Board(carpeta, "led-demo")        # lee la netlist del esquema ya escrito
    pcb.place("R1", (110, 100))
    pcb.connect(("J1", "1"), ("R1", "1"))   # pista entre dos pads de la misma red
    pcb.zone("GND", "B.Cu")                 # plano de masa en toda la placa
    pcb.save()

Las huellas salen de la biblioteca que dice el campo `Footprint` de cada símbolo y las redes, de
la netlist; así la placa coincide con el esquema por construcción. Coordenadas en milímetros, con Y
hacia abajo, como en el editor de placas. Para que el fichero sea determinista se siembra el
generador de UUID de KiCad (`KIID.SeedGenerator`) con el nombre del proyecto.
"""

import itertools
import zlib
from collections.abc import Sequence
from pathlib import Path

import pcbnew

from kicad import cli, footprints, paths
from kicad.footprints import BoardError, PcbObject
from kicad.project import fix_project
from kicad.rules import Rules, apply_rules, mm

type Point = tuple[float, float]
type PadRef = tuple[str, str]

EDGE_LAYER = "Edge.Cuts"
FILE_EXTENSIONS = (".kicad_pcb", ".kicad_pro")
LOCAL_SETTINGS = ".kicad_prl"


def vec(point: Point) -> PcbObject:
    return pcbnew.VECTOR2I(mm(point[0]), mm(point[1]))


def to_point(vector: PcbObject) -> Point:
    return (float(pcbnew.ToMM(vector.x)), float(pcbnew.ToMM(vector.y)))


class Board:
    def __init__(self, out: Path, name: str, rules: Rules | None = None) -> None:
        self.out, self.name = out, name
        self.rules = rules or Rules()
        pcbnew.KIID.SeedGenerator(zlib.crc32(name.encode()))
        self.netlist = cli.read_netlist(out / f"{name}.kicad_sch")
        self.pcb = pcbnew.NewBoard(str(out / f"{name}.kicad_pcb"))
        apply_rules(self.pcb, self.rules)
        self.libraries = paths.footprint_dirs(out)
        self.footprints: dict[str, PcbObject] = {}
        self.nets: dict[str, PcbObject] = {}
        self.corners: list[Point] = []
        self.sheetfile = f"{name}.kicad_sch"
        for net_name in sorted(self.netlist.nets):
            item = pcbnew.NETINFO_ITEM(self.pcb, net_name)
            self.pcb.Add(item)
            self.nets[net_name] = item

    def layer(self, name: str) -> int:
        layer = int(self.pcb.GetLayerID(name))
        if layer < 0:
            msg = f"capa desconocida: {name!r}"
            raise BoardError(msg)
        return layer

    def place(
        self, reference: str, at: Point, *, rotation: float = 0, back: bool = False,
    ) -> PcbObject:
        """Pone en la placa la huella del componente `reference` y le asigna sus redes."""
        component = self.netlist.components.get(reference)
        if component is None:
            msg = f"{reference} no está en el esquema"
            raise BoardError(msg)
        footprint = footprints.load(self.libraries, component, self.sheetfile)
        footprint.SetPosition(vec(at))
        footprint.SetOrientationDegrees(rotation)
        if back:
            footprint.Flip(vec(at), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        self.pcb.Add(footprint)
        self.footprints[reference] = footprint
        self.assign_nets(reference, footprint)
        return footprint

    def assign_nets(self, reference: str, footprint: PcbObject) -> None:
        for net_name, nodes in self.netlist.nets.items():
            for ref, number in nodes:
                if ref != reference:
                    continue
                for pad in footprints.pads_numbered(footprint, reference, number):
                    pad.SetNet(self.nets[net_name])

    def footprint(self, reference: str) -> PcbObject:
        if reference not in self.footprints:
            msg = f"{reference} no está colocado en la placa"
            raise BoardError(msg)
        return self.footprints[reference]

    def pad_object(self, ref: PadRef) -> PcbObject:
        pad = self.footprint(ref[0]).FindPadByNumber(ref[1])
        if pad is None:
            msg = f"{ref[0]} no tiene el pad {ref[1]}"
            raise BoardError(msg)
        return pad

    def pad(self, reference: str, number: str) -> Point:
        """Centro del pad en la placa."""
        return to_point(self.pad_object((reference, number)).GetPosition())

    def net_of(self, reference: str, number: str) -> str:
        return str(self.pad_object((reference, number)).GetNetname())

    def net(self, name: str) -> PcbObject:
        if name not in self.nets:
            msg = f"la red {name!r} no está en el esquema (redes: {', '.join(sorted(self.nets))})"
            raise BoardError(msg)
        return self.nets[name]

    def track(
        self, points: Sequence[Point], *, net: str, width: float | None = None,
        layer: str = "F.Cu",
    ) -> None:
        """Pista por los puntos dados, tramo a tramo."""
        for start, end in itertools.pairwise(points):
            segment = pcbnew.PCB_TRACK(self.pcb)
            segment.SetStart(vec(start))
            segment.SetEnd(vec(end))
            segment.SetWidth(mm(self.rules.track_width if width is None else width))
            segment.SetLayer(self.layer(layer))
            segment.SetNet(self.net(net))
            self.pcb.Add(segment)

    def connect(
        self, a: PadRef, b: PadRef, *, through: Sequence[Point] = (), width: float | None = None,
        layer: str = "F.Cu",
    ) -> None:
        """Pista de un pad a otro de la misma red, pasando por los puntos `through`."""
        net = self.net_of(*a)
        if self.net_of(*b) != net:
            msg = f"{a} y {b} no están en la misma red ({net} y {self.net_of(*b)})"
            raise BoardError(msg)
        self.track([self.pad(*a), *through, self.pad(*b)], net=net, width=width, layer=layer)

    def via(self, at: Point, *, net: str) -> None:
        via = pcbnew.PCB_VIA(self.pcb)
        via.SetViaType(pcbnew.VIATYPE_THROUGH)
        via.SetPosition(vec(at))
        via.SetWidth(mm(self.rules.via_diameter))
        via.SetDrill(mm(self.rules.via_drill))
        via.SetNet(self.net(net))
        self.pcb.Add(via)

    def outline(self, points: Sequence[Point]) -> None:
        """Contorno de la placa (Edge.Cuts): un polígono cerrado por los puntos dados."""
        self.corners = list(points)
        for start, end in zip(points, [*points[1:], points[0]], strict=True):
            shape = pcbnew.PCB_SHAPE(self.pcb)
            shape.SetShape(pcbnew.SHAPE_T_SEGMENT)
            shape.SetLayer(self.layer(EDGE_LAYER))
            shape.SetStart(vec(start))
            shape.SetEnd(vec(end))
            shape.SetWidth(mm(self.rules.edge_width))
            self.pcb.Add(shape)

    def outline_rect(self, x: float, y: float, width: float, height: float) -> None:
        self.outline([(x, y), (x + width, y), (x + width, y + height), (x, y + height)])

    def zone(
        self, net: str, layer: str, corners: Sequence[Point] | None = None, *,
        clearance: float | None = None, min_width: float = 0.25, priority: int = 0,
    ) -> PcbObject:
        """Zona de cobre rellena (con alivios térmicos en los pads); por defecto, toda la placa."""
        points = list(corners or self.corners)
        if not points:
            msg = "la zona necesita sus esquinas o un contorno de placa ya dibujado"
            raise BoardError(msg)
        zone = pcbnew.ZONE(self.pcb)
        zone.SetLayer(self.layer(layer))
        zone.SetNet(self.net(net))
        zone.SetLocalClearance(mm(self.rules.clearance if clearance is None else clearance))
        zone.SetMinThickness(mm(min_width))
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        zone.SetAssignedPriority(priority)
        polygon = zone.Outline()
        polygon.NewOutline()
        for x, y in points:
            polygon.Append(mm(x), mm(y))
        self.pcb.Add(zone)
        return zone

    def text(
        self, content: str, at: Point, *, layer: str = "F.Silkscreen", size: float = 1.0,
    ) -> None:
        label = pcbnew.PCB_TEXT(self.pcb)
        label.SetText(content)
        label.SetPosition(vec(at))
        label.SetLayer(self.layer(layer))
        label.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        label.SetTextThickness(mm(size * self.rules.text_thickness_ratio))
        if layer.startswith("B."):
            label.SetMirrored(True)
        self.pcb.Add(label)

    def save(self) -> None:
        """Comprueba que están todos los componentes, rellena las zonas y guarda la placa."""
        missing = sorted(set(self.netlist.components) - set(self.footprints))
        if missing:
            msg = f"faltan por colocar en la placa: {', '.join(missing)}"
            raise BoardError(msg)
        path = str(self.out / f"{self.name}.kicad_pcb")
        pcbnew.SaveBoard(path, self.pcb)
        # Una placa creada en memoria rellena las zonas sin respetar la separación al borde: se
        # rellenan sobre la placa vuelta a leer del disco, como hace el editor.
        self.pcb = pcbnew.LoadBoard(path)
        self.pcb.BuildConnectivity()
        pcbnew.ZONE_FILLER(self.pcb).Fill(self.pcb.Zones())
        pcbnew.SaveBoard(path, self.pcb)
        (self.out / f"{self.name}{LOCAL_SETTINGS}").unlink(missing_ok=True)
        fix_project(self.out, self.name)

