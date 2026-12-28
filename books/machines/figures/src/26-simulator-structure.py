"""Capítulo 26: la estructura del simulador del accionamiento."""

from figures.blocks import BlockDiagram
from figures.mach_foc import adder
from figures.style import ACCENT, INK, MUTED, PLAIN, WARM

US = "\N{MICRO SIGN}s"
TIMES = "\N{MULTIPLICATION SIGN}"


def draw() -> str:
    d = BlockDiagram(680, 430)
    c = d.canvas
    d.group(10, 10, 660, 190, "Accionamiento (el firmware)", tone=MUTED)
    d.label(20, 70, "w_ref", anchor="start", color=INK, mono=True)
    d.arrow((28, 90), (66, 90))
    adder(c, (80, 90), ("+", "\N{MINUS SIGN}"))
    vel = d.box(110, 66, 100, 48, "PI velocidad", ["cada 1 ms, ±1 A"], tone=ACCENT)
    d.arrow((94, 90), vel.left())
    cur = d.box(250, 56, 130, 68, "PI de corriente", [f"d y q, cada 100 {US}", "+ desacoplo"],
                tone=ACCENT)
    d.arrow(vel.right(), cur.left())
    d.label(230, 80, "iq_ref", mono=True)
    park = d.box(410, 66, 90, 48, "Park⁻¹", tone=PLAIN)
    d.arrow(cur.right(), park.left())
    d.label(395, 50, "vd, vq", mono=True)
    meas = d.box(250, 140, 130, 44, "Clarke y Park", tone=PLAIN)
    d.arrow(meas.top(), cur.bottom())
    inv = d.box(530, 56, 120, 68, "Inversor", ["promediado, 12 V", "hexágono"], tone=WARM)
    d.arrow(park.right(), inv.left())
    d.group(10, 240, 660, 170, "Pmsm (el motor)", tone=MUTED)
    proj = d.box(530, 290, 120, 50, "Clarke y Park", ["ángulo real"], tone=PLAIN)
    d.arrow(inv.bottom(), proj.top())
    d.label(600, 220, "va, vb, vc", mono=True, anchor="start")
    rk = f"Runge-Kutta, 10 {TIMES} 10 {US}"
    model = d.box(250, 280, 230, 70, "modelo dq", [rk, "id, iq, w, θ"], tone=ACCENT)
    d.arrow(proj.left(), model.right(0.43))
    d.label(505, 302, "vd, vq", mono=True)
    out = d.box(40, 290, 160, 50, "corrientes()", ["ia, ib, ic, p·θ, w"], tone=PLAIN, mono=True)
    d.arrow(model.left(0.43), out.right())
    d.line(out.top(0.3), (88, 226), (230, 226), (230, 162))
    d.arrow((230, 162), meas.left())
    d.line((88, 226), (80, 226))
    d.arrow((80, 226), (80, 104))
    d.label(240, 214, "lo que miden los sensores", anchor="start")
    return d.svg()
