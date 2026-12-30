"""Capítulo 13: Lotka-Volterra en el tiempo y en el plano de fases, con la espiral de Euler."""

from typing import Final

from figures.calc_func import title
from figures.calc_labels import legend
from figures.ode_model_ref import LV_A, LV_B, LV_C, LV_D, LV_START, lotka_volterra
from figures.ode_phase import orbit, orbits
from figures.ode_plot import Point, equilibrium, rk4, steady, trajectory
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

TIME: Final = Plot(70, 50, 540, 170, (0.0, 20.0), (0.0, 45.0))
PHASE: Final = Plot(70, 310, 540, 270, (0.0, 50.0), (0.0, 25.0))
STEP: Final = 0.005
TIME_STEPS: Final = 4000
ORBIT_STEPS: Final = 1200            # 6 unidades: algo más de un periodo de 5,48
ORBIT_STARTS: Final = ((17.0, 10.0), (14.0, 10.0), LV_START)
EULER_STEP: Final = 0.02
EULER_STEPS: Final = 1100            # 22 unidades: cuatro vueltas
ARROW_AT: Final = 0.1


def _euler() -> list[Point]:
    x, y = LV_START
    out = [(x, y)]
    for _ in range(EULER_STEPS):
        dx, dy = lotka_volterra(0.0, (x, y))
        x, y = steady(x + EULER_STEP * dx), steady(y + EULER_STEP * dy)
        out.append((x, y))
    return out


def draw() -> str:
    c = Canvas(660, 640)
    points = rk4(lotka_volterra, 0.0, LV_START, STEP, TIME_STEPS)
    title(c, 20, 16, "Poblaciones frente al tiempo")
    TIME.frame(c, ticks((0, 5, 10, 15, 20)), ticks((0, 10, 20, 30, 40)), "t", "población")
    TIME.curve(c, [(t, y[0]) for t, y in points], color=BLUE)
    TIME.curve(c, [(t, y[1]) for t, y in points], color=YEL)
    legend(c, 470, 70, [("presas x", BLUE), ("depredadores y", YEL)], backdrop=True)
    title(c, 20, 276, "Plano de fases")
    PHASE.frame(c, ticks((0, 10, 20, 30, 40, 50)), ticks((0, 5, 10, 15, 20, 25)),
                "presas x", "depredadores y")
    trajectory(c, PHASE, _euler(), color=YEL, dashed=True)
    orbits(c, PHASE, [orbit(lotka_volterra, s, STEP, ORBIT_STEPS) for s in ORBIT_STARTS],
           arrow_at=ARROW_AT)
    equilibrium(c, PHASE, (LV_C / LV_D, LV_A / LV_B), stable=True)
    legend(c, 420, 330, [("órbitas de RK4", BLUE), ("Euler, h = 0,02", YEL)], backdrop=True)
    return c.render()
