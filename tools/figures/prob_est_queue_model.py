"""Las colas de los capítulos 20 y 22 de *Probabilidad y procesos aleatorios*.

Única fuente de los números de sus figuras: el servidor de referencia (llegadas de Poisson
con λ = 80 por segundo y servicio exponencial de 10 ms de media), las llegadas de Poisson y la
M/M/1 simulada con la recursión de Lindley, igual que en el capítulo 20. Lo que pasa por la
libm (`expovariate` usa el logaritmo) se redondea con `ode_plot.steady` antes de dibujarse.

La M/M/1 de aquí (`mm1`, la recursión de Lindley del capítulo 20) y el simulador por eventos de
`prob_est_sim` (el del capítulo 22) dan la misma cola pero no la misma muestra: Lindley sortea la
llegada y el servicio de cada petición seguidos, y el simulador sortea la llegada siguiente al
procesar cada llegada y el servicio al empezar a atender. Con la misma semilla consumen los números
en otro orden, y cada figura tiene que repetir el de su capítulo, así que se quedan los dos; lo que
comparten, el generador de llegadas de Poisson, está solo en `prob_est_sim.poisson`.
"""

import random
from typing import Final

from figures.ode_plot import steady
from figures.prob_est_sim import poisson

LAMBDA: Final = 80.0                 # peticiones por segundo
MU: Final = 100.0                    # servicios por segundo: 10 ms de media
MEAN_SERVICE: Final = 1 / MU         # s
LOAD_SEED: Final = 2027              # el generador de la curva de carga del capítulo 20
LOADS: Final = (0.5, 0.8, 0.9, 0.95)
LOAD_RUNS: Final = 5
LOAD_CUSTOMERS: Final = 50_000


def arrivals(rate: float, duration: float, rng: random.Random) -> list[float]:
    """Instantes de un proceso de Poisson de tasa `rate` en [0, duration], sumando huecos."""
    following = poisson(rate)
    t = 0.0
    times: list[float] = []
    while True:
        t = following(rng, t)
        if t > duration:
            return [steady(x) for x in times]
        times.append(t)


def mm1(
    lam: float, mu: float, customers: int, rng: random.Random,
) -> tuple[list[float], list[float]]:
    """Llegadas y salidas de una M/M/1 FIFO que empieza vacía: D_k = max(A_k, D_(k-1)) + S_k."""
    arrival = poisson(lam)
    arrived: list[float] = []
    departed: list[float] = []
    t = out = 0.0
    for _ in range(customers):
        t = arrival(rng, t)
        out = max(t, out) + rng.expovariate(mu)
        arrived.append(t)
        departed.append(out)
    return arrived, departed


def mean_sojourn(arrived: list[float], departed: list[float]) -> float:
    return sum(d - a for a, d in zip(arrived, departed, strict=True)) / len(arrived)


def sojourn_theory(rho: float, mu: float = MU) -> float:
    """Tiempo medio en el sistema de la M/M/1: el servicio medio dividido entre 1 - rho."""
    return 1 / (mu * (1 - rho))


def load_runs() -> list[tuple[float, list[float]]]:
    """Las cinco medias simuladas de cada ocupación de la curva de carga, en segundos."""
    rng = random.Random(LOAD_SEED)  # noqa: S311 - simulación reproducible, no criptografía
    runs = []
    for rho in LOADS:
        means = [mean_sojourn(*mm1(rho * MU, MU, LOAD_CUSTOMERS, rng)) for _ in range(LOAD_RUNS)]
        runs.append((rho, [steady(m) for m in means]))
    return runs
