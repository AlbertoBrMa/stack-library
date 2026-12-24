"""Capítulo 23: la red de juguete con namespaces, veth y un bridge en el anfitrión."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, PLAIN, WARM

PORT_W, PORT_H = 116, 28
NS_Y, NS_H, PORT_Y, BRIDGE_Y = 10, 100, 196, 268
CABLE = 3


def draw() -> str:
    d = BlockDiagram(630, 330)
    d.group(6, 150, 618, 174, "anfitrión", tone=ACCENT)
    for i, n in enumerate((2, 3)):
        x = 16 + i * 160
        d.group(x, NS_Y, 148, NS_H, f"c{n}", tone=PLAIN)
        eth = d.box(x + 16, 40, PORT_W, 48, "eth0", [f"172.30.0.{n}/24"], tone=PLAIN, mono=True)
        port = d.box(x + 16, PORT_Y, PORT_W, PORT_H, f"veth-c{n}", tone=PLAIN, mono=True)
        d.line(eth.bottom(), (eth.bottom()[0], NS_Y + NS_H))
        d.line((eth.bottom()[0], NS_Y + NS_H), port.top(), color=BLUE, width=CABLE)
        d.label(eth.bottom()[0] + 8, 130, "veth", anchor="start", color=BLUE)
        d.line(port.bottom(), (port.bottom()[0], BRIDGE_Y))
    bridge = d.box(32, BRIDGE_Y, 276, 34, "br0 (bridge)", tone=PLAIN, mono=True)
    d.label(bridge.right()[0] + 8, bridge.center[1], "172.30.0.1/24", anchor="start", mono=True)
    d.group(452, NS_Y, 156, NS_H, "internet", tone=WARM)
    peer = d.box(472, 40, PORT_W, 48, "198.51.100.1", tone=PLAIN, mono=True)
    up = d.box(472, PORT_Y, PORT_W, PORT_H, "up0", tone=PLAIN, mono=True)
    d.label(up.center[0], PORT_Y + PORT_H + 14, "198.51.100.2", mono=True)
    d.line(peer.bottom(), (peer.bottom()[0], NS_Y + NS_H))
    d.line((peer.bottom()[0], NS_Y + NS_H), up.top(), color=BLUE, width=CABLE)
    d.label(peer.bottom()[0] + 8, 130, "veth", anchor="start", color=BLUE)
    return d.svg()
