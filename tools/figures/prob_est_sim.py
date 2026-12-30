"""El simulador de colas por eventos del capítulo 22 de *Probabilidad*, para sus figuras.

Es el de la solución del capítulo, con una sola cola común (lo único que dibujan las
figuras), y consume los números aleatorios en el mismo orden, así que con la misma semilla da
las mismas peticiones que el capítulo: la siguiente llegada se genera al procesar cada
llegada, antes de mirar la capacidad, y cada servicio al empezar.
"""

import heapq
import random
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final

from figures.prob_plot import SEED

type Arrival = Callable[[random.Random, float], float]
type Service = Callable[[random.Random], float]

ARRIVAL: Final = 0
DEPARTURE: Final = 1


def poisson(rate: float) -> Arrival:
    return lambda rng, t: t + rng.expovariate(rate)


def varying_poisson(rate: Callable[[float], float], peak: float) -> Arrival:
    """Llegadas de Poisson con tasa rate(t) <= peak, por adelgazamiento."""
    def following(rng: random.Random, t: float) -> float:
        while True:
            t += rng.expovariate(peak)
            if rng.random() * peak < rate(t):
                return t
    return following


def exponential(mean: float) -> Service:
    return lambda rng: rng.expovariate(1 / mean)


@dataclass
class Run:
    """Llegada, inicio, salida y servidor de cada petición atendida, en orden de llegada."""

    arrived: list[float] = field(default_factory=list)
    started: list[float] = field(default_factory=list)
    departed: list[float] = field(default_factory=list)
    server: list[int] = field(default_factory=list)
    rejected: int = 0

    def sojourn(self) -> list[float]:
        return [d - a for a, d in zip(self.arrived, self.departed, strict=True)]


@dataclass
class _State:
    service: Service
    rng: random.Random
    free: list[bool]
    run: Run = field(default_factory=Run)
    events: list[tuple[float, int, int, int, int]] = field(default_factory=list)
    waiting: deque[int] = field(default_factory=deque)
    order: int = 0
    inside: int = 0

    def push(self, t: float, kind: int, server: int, customer: int) -> None:
        self.order += 1
        heapq.heappush(self.events, (t, self.order, kind, server, customer))

    def start(self, server: int, customer: int, t: float) -> None:
        self.free[server] = False
        self.run.started[customer] = t
        self.run.server[customer] = server
        self.push(t + self.service(self.rng), DEPARTURE, server, customer)

    def admit(self, t: float) -> None:
        self.inside += 1
        customer = len(self.run.arrived)
        self.run.arrived.append(t)
        self.run.started.append(t)
        self.run.departed.append(t)
        self.run.server.append(-1)
        server = next((s for s, free in enumerate(self.free) if free), None)
        if server is None:
            self.waiting.append(customer)
        else:
            self.start(server, customer, t)

    def depart(self, server: int, customer: int, t: float) -> None:
        self.inside -= 1
        self.free[server] = True
        self.run.departed[customer] = t
        if self.waiting:
            self.start(server, self.waiting.popleft(), t)


def simulate(
    arrival: Arrival, service: Service, *, servers: int = 1, customers: int = 100_000,
    capacity: int | None = None, seed: int = SEED,
) -> Run:
    """Una cola FIFO común con `servers` servidores; las llegadas que no caben se rechazan."""
    rng = random.Random(seed)  # noqa: S311 - simulación reproducible, no criptografía
    state = _State(service, rng, [True] * servers)
    state.events.append((arrival(rng, 0.0), 0, ARRIVAL, -1, -1))
    generated = 0
    while state.events:
        t, _, kind, server, customer = heapq.heappop(state.events)
        if kind == DEPARTURE:
            state.depart(server, customer, t)
            continue
        generated += 1
        if generated < customers:
            state.push(arrival(rng, t), ARRIVAL, -1, -1)
        if capacity is not None and state.inside >= capacity:
            state.run.rejected += 1
        else:
            state.admit(t)
    return state.run


def batch_means(values: list[float], batches: int, discard: float) -> list[float]:
    """Medias de `batches` lotes consecutivos tras descartar la fracción inicial `discard`."""
    data = values[int(discard * len(values)):]
    size = len(data) // batches
    return [sum(data[k * size:(k + 1) * size]) / size for k in range(batches)]
