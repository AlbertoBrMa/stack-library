"""Capítulo 22: el nadir de frecuencia con distinta inercia y con respuesta rápida."""

from figures.grid_stability import Trace, traces
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

F0, S = 50.0, 40_000.0
FFR_THRESHOLD = -0.010   # Hz
TG, TCH, TRH, FHP = 0.2, 0.3, 7.0, 0.3   # turbina de vapor con recalentamiento


def area(h: float, ffr: float = 0.0, t_end: float = 30.0, dt: float = 0.01) -> list[
    tuple[float, float]
]:
    """Δf (mHz) tras perder 1000 MW en el área de ejemplo del capítulo (R = 5 %, D = 1)."""
    dp, p_ffr = 1000.0 / S, ffr / S

    def f(x: list[float]) -> list[float]:
        df, pv, pch, prh, pf = x
        pm = FHP * pch + (1 - FHP) * prh
        target = p_ffr if df * F0 < FFR_THRESHOLD else 0.0
        return [(pm + pf - dp - df) / (2 * h), (-df / 0.05 - pv) / TG, (pv - pch) / TCH,
                (pch - prh) / TRH, (target - pf) / 0.5]

    x, t, out = [0.0] * 5, 0.0, [(0.0, 0.0)]
    for _ in range(round(t_end / dt)):
        k1 = f(x)
        k2 = f([a + dt / 2 * b for a, b in zip(x, k1, strict=True)])
        k3 = f([a + dt / 2 * b for a, b in zip(x, k2, strict=True)])
        k4 = f([a + dt * b for a, b in zip(x, k3, strict=True)])
        x = [a + dt / 6 * (p + 2 * q + 2 * u + v)
             for a, p, q, u, v in zip(x, k1, k2, k3, k4, strict=True)]
        t += dt
        out.append((t, x[0] * F0 * 1000))
    return out


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 40, 520, 290, (0, 30), (-300, 0))
    y_ticks = [(v, f"{v}".replace("-", "\N{MINUS SIGN}")) for v in range(-300, 1, 50)]
    ax.frame(c, ticks([0, 5, 10, 15, 20, 25, 30], unit="s"), y_ticks, "tiempo",
             "desviación de frecuencia (mHz)")
    traces(c, ax, [
        Trace(area(4.0), INK, label="H = 4 s", label_at=(2.4, -160)),
        Trace(area(2.0), BLUE, label="H = 2 s", label_at=(1.5, -206)),
        Trace(area(1.0), YEL, label="H = 1 s", label_at=(1.1, -273)),
        Trace(area(2.0, ffr=400), MUTE, dashed=True,
              label="H = 2 s con 400 MW de respuesta rápida", label_at=(8.0, -20)),
    ])
    ax.note(c, 29, -75, "valor final sin respuesta rápida: \N{MINUS SIGN}59,5 mHz",
            color=MUTE, anchor="end")
    return c.render()
