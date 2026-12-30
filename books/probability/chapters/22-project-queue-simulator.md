# Proyecto: un simulador de colas por eventos

El capítulo 20 resolvió la M/M/1 y la M/M/c con lápiz: llegadas de Poisson, servicio exponencial, una cola sin límite y estado estacionario. Las preguntas que te hacen en el trabajo casi nunca cumplen las cuatro cosas. ¿Qué pasa si el servicio no es exponencial, sino casi fijo, o casi siempre rápido y de vez en cuando lentísimo? ¿Y si el servidor rechaza peticiones a partir de cierto número, como Uvicorn con `--limit-concurrency` (capítulo 2 de *FastAPI por dentro*)? ¿Y durante un pico de cinco segundos en el que llega más de lo que se puede atender? ¿Importa cómo reparte el balanceador? Para casi ninguna de esas preguntas hay fórmula, y la herramienta que las contesta todas es un **simulador de eventos discretos**.

Vas a construir uno con `heapq`: un reloj que salta de evento en evento (llega una petición, termina un servicio), uno o varios servidores, cola FIFO común o una por servidor con cuatro formas de repartir, cola con límite y llegadas con tasa variable. Le añadirás las estadísticas (tiempo en el sistema, número medio por el área bajo N(t), ocupación) y un **intervalo de confianza por lotes**, porque los clientes de una cola no son independientes y el intervalo de toda la vida da cifras falsamente precisas. Lo validarás contra la teoría del capítulo 20 y la fórmula de Pollaczek-Khinchine, y después lo usarás donde la teoría no llega. Repasa el capítulo 20 (proceso de Poisson, adelgazamiento, M/M/1, M/M/c, ley de Little), el 13 (intervalos de confianza y la t de Student) y el 17 (autocorrelación).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`heapq`, `collections.deque`, `random`, `math`, `bisect`).

## Qué vas a construir

Un simulador de eventos discretos guarda una **lista de eventos futuros** ordenada por instante. El bucle principal saca el más próximo, adelanta el reloj hasta él y lo procesa; procesarlo puede crear eventos nuevos (una llegada programa la siguiente llegada y, si hay un servidor libre, el final de su servicio). Entre dos eventos no pasa nada que haya que calcular: el estado (cuántos hay dentro, qué servidores están ocupados) es constante, y por eso las integrales en el tiempo son sumas de rectángulos. Las piezas que vas a escribir:

- Generadores de **llegadas**, funciones `llegada(azar, t)` que devuelven el instante de la siguiente: `poisson(tasa)`, `poisson_variable(tasa, tasa_max)` (con una función `tasa(t)`) y `de_lista(instantes)`, para las pruebas a mano.
- Generadores de **servicio**, funciones `servicio(azar)` que devuelven una duración: `exponencial(media)`, `fijo(valor)` y `lognormal(media, cv)`.
- `simular(llegada, servicio, servidores=1, clientes=100_000, capacidad=None, reparto="comun", semilla=2026)`, que devuelve un resultado con los instantes de `llegadas`, `inicios` y `salidas` de cada petición atendida, en orden de llegada, el número de `rechazadas`, el `area` bajo N(t), el tiempo-servidor `ocupado`, la `duracion` total y los métodos `en_sistema()` y `en_cola()`. `capacidad` es el máximo de peticiones dentro (en cola más en servicio); `reparto` es `"comun"` (una sola cola) o, con una cola por servidor, `"azar"`, `"turnos"` o `"mas_corta"`.
- `intervalo_lotes(valores, lotes=20, descartar=0.1, confianza=0.95)`, que devuelve la media y el semiancho del intervalo de confianza.

```py
r = simular(poisson(80), exponencial(0.010))
media, semiancho = intervalo_lotes(r.en_sistema())
print(media, semiancho)                      # unos 0,050 ± 0,004 s: la M/M/1 de referencia
print(r.area / r.duracion)                   # el número medio dentro, unos 4
r = simular(poisson(160), exponencial(0.010), servidores=2, reparto="azar")
r = simular(poisson(80), lognormal(0.010, 2.0), capacidad=10)
print(r.rechazadas)
```

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(simular, intervalo_lotes, poisson, poisson_variable, de_lista, exponencial, fijo)` cuando creas que tienes una etapa terminada. Van en orden: la etapa 1 solo necesita `simular`, `de_lista` y algún generador de servicio, y las siguientes fallarán hasta que tengas lo suyo.

```python
import bisect
import math


def comprobar(simular, intervalo_lotes, poisson, poisson_variable, de_lista, exponencial, fijo):
    def servicios(lista):
        pendientes = iter(lista)
        return lambda azar: next(pendientes)

    llegan, tardan = [0.5, 1.0, 1.25, 4.0], [1.0, 0.5, 0.25, 0.5]

    # Etapa 1: una traza que se puede seguir a mano
    r = simular(de_lista(llegan), servicios(tardan), clientes=4)
    assert r.llegadas == llegan, "las llegadas, en su orden"
    assert r.inicios == [0.5, 1.5, 2.0, 4.0] and r.salidas == [1.5, 2.0, 2.25, 4.5], "un servidor FIFO"
    r = simular(de_lista(llegan), servicios(tardan), servidores=2, clientes=4)
    assert r.inicios == [0.5, 1.0, 1.5, 4.0] and r.salidas == [1.5, 1.5, 1.75, 4.5], "dos servidores"
    r = simular(de_lista(llegan), servicios([1.0, 0.5]), capacidad=1, clientes=4)
    assert r.rechazadas == 2 and r.llegadas == [0.5, 4.0], "capacidad: las que no caben se pierden"

    # Etapa 2: área, ocupación y ley de Little
    r = simular(de_lista(llegan), servicios(tardan), clientes=4)
    assert r.area == 3.5 and r.duracion == 4.5 and r.ocupado == 2.25
    r = simular(poisson(80), exponencial(0.010))
    w = r.en_sistema()
    assert len(w) == 100_000 and all(x >= y >= 0 for x, y in zip(w, r.en_cola()))
    assert abs(r.area / r.duracion - len(w) / r.duracion * sum(w) / len(w)) < 1e-9, "Little en la traza"
    assert abs(r.ocupado / r.duracion - 0.8) < 0.01, "ocupación de la M/M/1 de referencia"

    # Etapa 3: intervalo por lotes
    m, h = intervalo_lotes(list(range(1000)), lotes=10, descartar=0)
    assert m == 499.5 and abs(h - 216.585) < 1e-3, "media de los lotes y t de Student con 9 grados"
    m, h = intervalo_lotes(w)
    assert abs(m - 0.050) < h and 0.001 < h < 0.01, "la M/M/1 de referencia: W = 50 ms"

    # Etapa 4: contra la teoría del capítulo 20 y Pollaczek-Khinchine
    m, h = intervalo_lotes(simular(poisson(160), exponencial(0.010), servidores=2).en_sistema())
    assert abs(m - 0.0278) < h, "M/M/2: W = 27,8 ms"
    m, h = intervalo_lotes(simular(poisson(80), fijo(0.010)).en_sistema())
    assert abs(m - 0.030) < h, "M/D/1: W = 30 ms"

    # Etapa 5: capacidad y tasa variable
    r = simular(poisson(80), exponencial(0.010), capacidad=10)
    assert abs(r.rechazadas / 100_000 - 0.2 * 0.8**10 / (1 - 0.8**11)) < 0.003, "M/M/1/10"
    tasa = lambda t: 240.0 if 20 <= t < 25 else 160.0
    r = simular(poisson_variable(tasa, 240.0), exponencial(0.010), servidores=2, clientes=7000)
    assert abs(sum(20 <= a < 25 for a in r.llegadas) - 1200) < 140, "240 por segundo en el pico"
    assert abs(sum(10 <= a < 20 for a in r.llegadas) - 1600) < 160, "160 por segundo fuera de él"
    salidas = sorted(r.salidas)
    dentro = lambda t: bisect.bisect(r.llegadas, t) - bisect.bisect(salidas, t)
    assert dentro(25.0) > 150 and dentro(35.0) < 20, "la cola crece en el pico y se vacía después"

    # Etapa 6: el reparto
    medias = []
    for reparto in ("comun", "mas_corta", "turnos", "azar"):
        r = simular(poisson(160), exponencial(0.010), servidores=2, reparto=reparto)
        medias.append(sum(r.en_sistema()) / len(r.llegadas))
    assert medias == sorted(medias), "común < la más corta < por turnos < al azar"
    assert abs(medias[3] - 0.050) < 0.006, "al azar, cada servidor es una M/M/1 con λ = 80"
    return "todas las pruebas superadas"
```

## Etapa 1: el reloj y la lista de eventos

Un evento es una tupla `(instante, orden, tipo, servidor, cliente)` en un montículo de `heapq`: `heappop` siempre devuelve el de menor instante. El campo `orden` es un contador que crece con cada evento creado y desempata dos eventos del mismo instante: sin él, Python compararía los campos siguientes y el resultado dependería de detalles que no quieres que importen; con él, los empates se resuelven por orden de creación y la simulación es reproducible. En la prueba de dos servidores, las dos peticiones que terminan a la vez en t = 1,5 salen en el orden en que empezaron, y la tercera ocupa el servidor 0.

Al empezar, programa la primera llegada. Al procesar una **llegada**: programa la siguiente (si no se ha llegado al número de clientes), mira si cabe (capacidad), apunta su instante de llegada y, si hay un servidor libre, empieza su servicio (programa su salida); si no, a la cola. Al procesar una **salida**: el servidor queda libre y, si su cola tiene a alguien, empieza el siguiente. Guarda los clientes por un índice (su posición en las listas de llegadas, inicios y salidas) y mete en las colas índices, no tiempos.

![Traza de las doce primeras peticiones, numeradas de 0 a 11, de una cola con dos servidores, 160 llegadas por segundo y servicio exponencial de 10 ms, de 0 a 85 ms. Arriba, una fila de llegadas con una marca por petición: 0 en 0,8 ms, 1 en 5,2, 2 en 17,4, 3 en 19,0, 4 en 24,1, 5 en 29,1, 6 en 38,2, 7 en 43,7, 8 en 49,7, 9 en 60,3, 10 en 70,8 y 11 en 77,9. Debajo, una fila «en cola» con tres segmentos amarillos: la 4 espera de 24,1 a 26,6 ms, la 5 de 29,1 a 34,3 y la 6 de 38,2 a 39,7. Después, dos filas de barras azules, una por servidor, con el servicio de cada petición: el servidor 0 atiende la 0, la 2 (de 17,4 a 26,6), la 4, la 6, la 7, la 8, la 9 y la 11; el servidor 1, la 1, la 3 (de 19,0 a 34,3), la 5 y la 10. Abajo, la escalera azul de N(t), el número de peticiones dentro, de 0 a 4, que sube en cada llegada y baja en cada salida, y llega a 3 entre los 24 y los 40 ms, cuando hay alguien en cola.](figures/22-prob-event-trace.svg "El reloj salta de evento en evento: llegadas, inicios y salidas de una M/M/2, con la escalera N(t)")

<details class="ej" markdown="1">
<summary>Pista: por qué una lista de eventos y no un bucle con un paso de tiempo fijo</summary>

Con un paso fijo (avanzar 0,1 ms, mirar qué ha pasado) cometes un error de hasta un paso en cada instante y gastas casi todo el tiempo en pasos en los que no pasa nada: a 80 peticiones por segundo, en uno de cada 125 pasos de 0,1 ms llega algo. Con la lista de eventos, el reloj salta directamente al siguiente instante en el que el estado cambia, los instantes son exactos (la prueba compara con `==`) y el coste es proporcional al número de eventos, con un log n por cada operación del montículo.
</details>

<details class="ej" markdown="1">
<summary>Pista: el generador de llegadas recibe el instante actual</summary>

`llegada(azar, t)` devuelve el instante absoluto de la siguiente llegada, no el hueco. Para `poisson(tasa)` es t más un hueco exponencial; para `de_lista`, el siguiente elemento de la lista, sin mirar t. Con esa firma caben las llegadas con tasa variable de la etapa 5, que necesitan saber en qué instante están.
</details>

## Etapa 2: medir: el área, la ocupación y Little

Entre dos eventos, N(t) es constante, así que ∫N(t) dt es una suma: al sacar cada evento, antes de procesarlo, suma `dentro · (t − anterior)` al área y `trabajando · (t − anterior)` al tiempo ocupado. El número medio en el sistema es el área entre la duración, y la ocupación por servidor, el tiempo ocupado entre la duración y el número de servidores.

La prueba de la ley de Little es más fuerte que la del capítulo 20: si la simulación empieza y termina vacía, el área bajo N(t) es **exactamente** la suma de los tiempos de todos los clientes (cada uno aporta una franja de altura 1 mientras está dentro), así que L = λ̂·W̄ se cumple con λ̂ medida como clientes entre duración, con un error de redondeo. Si no se cumple, tu simulador pierde o duplica clientes.

<details class="ej" markdown="1">
<summary>Pista: por qué la ocupación de la M/M/1 da 0,8 con tanta precisión</summary>

La ocupación es la suma de los tiempos de servicio dividida entre la duración: una media de 100.000 servicios exponenciales independientes, con un error relativo de 1/√100.000 ≈ 0,3 %, más el de la duración. Los tiempos de espera, en cambio, están muy correlacionados entre sí, y su media es mucho más ruidosa: es el problema de la etapa siguiente.
</details>

## Etapa 3: el intervalo de confianza por lotes

El intervalo del capítulo 13, x̄ ± t·s/√n, supone **muestras independientes**. Los tiempos de espera de clientes consecutivos no lo son: si el anterior esperó 300 ms porque había una cola de treinta, el siguiente encuentra casi la misma cola. La autocorrelación (capítulo 17) es positiva y dura cientos de clientes, y con ella la varianza de la media es mucho mayor que s²/n. El intervalo ingenuo sale demasiado estrecho.

El remedio clásico es el de las **medias por lotes**: descarta el principio (la cola empieza vacía, y los primeros clientes esperan menos que en el estado estacionario: el **calentamiento**), parte el resto en un número pequeño de lotes consecutivos y largos (20 está bien), calcula la media de cada lote y trata esas 20 medias como una muestra independiente. Si los lotes son mucho más largos que el tiempo durante el que se «recuerda» una ráfaga, sus medias son casi independientes y casi normales (por el teorema central del límite del capítulo 10), y el intervalo con la t de Student de lotes − 1 grados de libertad es razonable.

<details class="ej" markdown="1">
<summary>Pista: el cuantil de la t sin tabla</summary>

Con 19 grados de libertad, el cuantil del 97,5 % es 2,093, y con 9, 2,262 (la prueba de la etapa lo comprueba). Si no quieres copiar una tabla, intégralo: la densidad de la t con ν grados de libertad es Γ((ν + 1)/2)/(√(ν·π)·Γ(ν/2))·(1 + x²/ν)^(−(ν + 1)/2) (`math.gamma` da Γ), su integral de 0 a x se hace con Simpson (capítulo 13 de *Cálculo*) y se le suma 0,5 por la simetría, y el cuantil sale por bisección. Guarda el resultado en una caché (`functools.lru_cache`): si no, cada intervalo repite el cálculo entero.
</details>

<details class="ej" markdown="1">
<summary>Pista: cuántos lotes</summary>

Pocos lotes dan un cuantil de la t grande y un intervalo ancho; muchos lotes los hacen cortos, sus medias quedan correlacionadas y el intervalo vuelve a ser optimista. Entre 10 y 30 es lo habitual. Lo que de verdad importa es que cada lote sea largo frente a la memoria de la cola, que crece como 1/(1 − ρ)²: a ρ = 0,95, hacen falta lotes muchas veces más largos que a ρ = 0,8 para el mismo resultado.
</details>

## Etapa 4: varios servidores y servicios que no son exponenciales

Con una cola común, una llegada busca el primer servidor libre; una salida deja libre su servidor y le da el primero de la cola. Valídalo con la M/M/2 del capítulo 20: 160 peticiones por segundo y dos servidores de 10 ms, W = 27,8 ms.

Para el servicio, la teoría que hay es la de la **M/G/1** (llegadas de Poisson, servicio con cualquier distribución, un servidor): la fórmula de Pollaczek-Khinchine da la espera media en cola,

Wq = ρ·(1 + c²)/(2·μ·(1 − ρ))

donde c es el coeficiente de variación del servicio, su desviación típica entre su media. Con servicio exponencial, c = 1 y sale la M/M/1 (40 ms); con servicio fijo (M/D/1), c = 0 y la espera es la mitad, 20 ms, con W = 30 ms. La espera depende de la media y de la **varianza** del servicio, nada más: dos servicios con la misma media y distinta variabilidad dan colas muy distintas.

<details class="ej" markdown="1">
<summary>Pista: una lognormal con la media y la variabilidad que quieras</summary>

Si ln S ~ N(m, s²), la media de S es e^(m + s²/2) y su coeficiente de variación es √(e^(s²) − 1) (capítulo 5). Despejando: s² = ln(1 + c²) y m = ln(media) − s²/2. `azar.lognormvariate(m, s)` hace el resto. Con c = 2, la mayoría de los servicios son más cortos que la media y unos pocos son diez o veinte veces más largos: la forma típica de los tiempos de respuesta de un servicio real, con su cola larga.
</details>

## Etapa 5: colas con límite y picos de carga

Con `capacidad`, una llegada que encuentra el sistema lleno se rechaza y no entra en las estadísticas de tiempos (sí en `rechazadas`). Para la M/M/1/K, el proceso de nacimiento y muerte del capítulo 20 cortado en K da p(n) = (1 − ρ)·ρⁿ/(1 − ρ^(K+1)), y por PASTA la fracción de rechazadas es la probabilidad de encontrarlo lleno, p(K): con K = 10, un 2,35 %.

Para un pico de carga, las llegadas tienen una tasa que depende del tiempo, λ(t). La forma más sencilla de generarlas es el adelgazamiento del capítulo 20 al revés: genera un proceso de Poisson con la tasa máxima λ_max y quédate con cada llegada con probabilidad λ(t)/λ_max. Las que quedan forman un proceso de Poisson de tasa variable λ(t). La prueba usa dos servidores (200 por segundo de capacidad) con 160 peticiones por segundo y un pico de 240 durante cinco segundos: **más de lo que se puede atender**. Ninguna fórmula de estado estacionario sirve aquí.

<details class="ej" markdown="1">
<summary>Pista: qué esperar del pico, con una cuenta de servilleta</summary>

Durante el pico entran 240 por segundo y salen como mucho 200: la cola crece unas 40 por segundo, unas 200 en cinco segundos. Después entran 160 y salen 200: se vacía a 40 por segundo, en otros cinco. Es el **modelo de fluidos**, que trata las peticiones como un líquido y olvida el azar; es una buena primera estimación cuando la carga pasa de la capacidad, y el simulador le añade lo que el azar pone encima.
</details>

## Etapa 6: el balanceador

Con una cola por servidor, cada llegada se asigna a una cola en el momento de llegar, y allí se queda. Las cuatro formas de repartir de la prueba:

- **`"comun"`**: una sola cola; el primero de la fila va al primer servidor que quede libre. No es un balanceador, sino lo mejor que se puede hacer: ningún servidor está parado mientras alguien espera.
- **`"azar"`**: cada petición a un servidor al azar. Por el adelgazamiento, cada servidor recibe un proceso de Poisson de tasa λ/c independiente y es una M/M/1 por su cuenta: con λ = 160 y dos servidores, W = 50 ms.
- **`"turnos"`** (*round robin*): uno a cada servidor por turno. Cada servidor recibe una de cada c llegadas, con huecos que son sumas de c exponenciales: más regulares que Poisson, y por eso con menos espera que al azar.
- **`"mas_corta"`**: a la cola con menos peticiones (contando la que está en servicio), y en caso de empate, la de menor número.

<details class="ej" markdown="1">
<summary>Pista: por qué la cola más corta no es tan buena como la común</summary>

La cola más corta mira cuántas peticiones hay, no cuánto trabajo les queda. Una petición puede ponerse detrás de una sola petición que va a durar 80 ms mientras el otro servidor, con dos peticiones cortas, termina antes. Con servicios muy variables esa diferencia crece, y por turnos, que no mira nada, sale todavía peor: el capítulo lo mide al final.
</details>

## Para ir más allá

- **Prioridades.** Dos clases de peticiones, una prioritaria (por ejemplo, las comprobaciones de salud del balanceador): sustituye la cola FIFO por un montículo con la clase como primera clave. Mide cuánto empeoran las no prioritarias.
- **Tiempos de espera y reintentos.** Un cliente que abandona si espera más de 200 ms y reintenta al cabo de un tiempo aleatorio. Con carga alta, los reintentos aumentan la carga y pueden convertir un pico en una caída que no se recupera sola. Simula cuánto pico hace falta para que el sistema no vuelva.
- **CoDel.** En lugar de una capacidad fija, descarta peticiones cuando el tiempo mínimo en cola durante una ventana supera un objetivo, la idea de `fq_codel` contra el *bufferbloat* (capítulo 15 de *Redes*). Compara el p99 y los rechazos con una capacidad fija durante el pico.
- **Servidores distintos.** Un servidor el doble de lento que el resto, con «la más corta» y con «por turnos». ¿Cuál lo nota más?

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
import bisect
import functools
import heapq
import math
import random
from collections import deque
from dataclasses import dataclass, field

LLEGADA, SALIDA = 0, 1


def poisson(tasa):
    return lambda azar, t: t + azar.expovariate(tasa)


def poisson_variable(tasa, tasa_max):
    """Llegadas de Poisson con tasa tasa(t) ≤ tasa_max, por adelgazamiento."""
    def siguiente(azar, t):
        while True:
            t += azar.expovariate(tasa_max)
            if azar.random() * tasa_max < tasa(t):
                return t
    return siguiente


def de_lista(instantes):
    pendientes = iter(instantes)
    return lambda azar, t: next(pendientes)


def exponencial(media):
    return lambda azar: azar.expovariate(1 / media)


def fijo(valor):
    return lambda azar: valor


def lognormal(media, cv):
    """Servicio lognormal con esa media y ese coeficiente de variación."""
    s2 = math.log(1 + cv * cv)
    m = math.log(media) - s2 / 2
    return lambda azar: azar.lognormvariate(m, math.sqrt(s2))


@dataclass
class Resultado:
    llegadas: list = field(default_factory=list)
    inicios: list = field(default_factory=list)
    salidas: list = field(default_factory=list)
    rechazadas: int = 0
    area: float = 0.0
    ocupado: float = 0.0
    duracion: float = 0.0

    def en_sistema(self):
        return [s - a for a, s in zip(self.llegadas, self.salidas)]

    def en_cola(self):
        return [i - a for a, i in zip(self.llegadas, self.inicios)]


def elegir_cola(reparto, colas, libre, azar, n):
    if reparto == "comun":
        return 0
    if reparto == "azar":
        return azar.randrange(len(colas))
    if reparto == "turnos":
        return n % len(colas)
    if reparto == "mas_corta":
        return min(range(len(colas)), key=lambda s: len(colas[s]) + (not libre[s]))
    raise ValueError(f"reparto desconocido: {reparto}")


def servidor_libre(reparto, libre, q):
    if reparto != "comun":
        return q if libre[q] else None
    return next((s for s, esta in enumerate(libre) if esta), None)


def simular(llegada, servicio, servidores=1, clientes=100_000, capacidad=None,
            reparto="comun", semilla=2026):
    azar = random.Random(semilla)
    r = Resultado()
    colas = [deque() for _ in range(1 if reparto == "comun" else servidores)]
    libre = [True] * servidores
    eventos = [(llegada(azar, 0.0), 0, LLEGADA, -1, -1)]
    orden = generadas = dentro = trabajando = 0
    anterior = 0.0

    def empezar(s, k, t):
        nonlocal orden, trabajando
        libre[s], r.inicios[k] = False, t
        trabajando, orden = trabajando + 1, orden + 1
        heapq.heappush(eventos, (t + servicio(azar), orden, SALIDA, s, k))

    while eventos:
        t, _, tipo, s, k = heapq.heappop(eventos)
        r.area += dentro * (t - anterior)
        r.ocupado += trabajando * (t - anterior)
        anterior = t
        if tipo == SALIDA:
            dentro, trabajando, libre[s], r.salidas[k] = dentro - 1, trabajando - 1, True, t
            cola = colas[s if reparto != "comun" else 0]
            if cola:
                empezar(s, cola.popleft(), t)
            continue
        generadas += 1
        if generadas < clientes:
            orden += 1
            heapq.heappush(eventos, (llegada(azar, t), orden, LLEGADA, -1, -1))
        if capacidad is not None and dentro >= capacidad:
            r.rechazadas += 1
            continue
        dentro += 1
        k = len(r.llegadas)
        r.llegadas.append(t)
        r.inicios.append(None)
        r.salidas.append(None)
        q = elegir_cola(reparto, colas, libre, azar, generadas)
        s = servidor_libre(reparto, libre, q)
        if s is None:
            colas[q].append(k)
        else:
            empezar(s, k, t)
    r.duracion = anterior
    return r


def densidad_t(x, gl):
    c = math.gamma((gl + 1) / 2) / (math.sqrt(gl * math.pi) * math.gamma(gl / 2))
    return c * (1 + x * x / gl) ** (-(gl + 1) / 2)


@functools.lru_cache
def cuantil_t(p, gl, pasos=2000):
    """x con P(T ≤ x) = p (p > 0,5) para la t de Student: Simpson y bisección."""
    def acumulada(x):
        h = x / pasos
        suma = densidad_t(0, gl) + densidad_t(x, gl)
        suma += sum((4 if i % 2 else 2) * densidad_t(i * h, gl) for i in range(1, pasos))
        return 0.5 + suma * h / 3
    lo, hi = 0.0, 50.0
    for _ in range(60):
        medio = (lo + hi) / 2
        lo, hi = (medio, hi) if acumulada(medio) < p else (lo, medio)
    return (lo + hi) / 2


def intervalo_lotes(valores, lotes=20, descartar=0.1, confianza=0.95):
    """Media y semiancho del intervalo de confianza por lotes, sin el calentamiento."""
    datos = valores[int(descartar * len(valores)):]
    n = len(datos) // lotes
    medias = [sum(datos[i * n:(i + 1) * n]) / n for i in range(lotes)]
    m = sum(medias) / lotes
    s = math.sqrt(sum((x - m) ** 2 for x in medias) / (lotes - 1))
    return m, cuantil_t((1 + confianza) / 2, lotes - 1) * s / math.sqrt(lotes)


print(comprobar(simular, intervalo_lotes, poisson, poisson_variable, de_lista, exponencial, fijo))  # => todas las pruebas superadas
```

</details>

Detalles que merece la pena mirar:

- **El desempate, en una sola línea.** El contador `orden` hace que dos ejecuciones con la misma semilla den exactamente lo mismo, y que la traza de dos servidores de la etapa 1 sea la que esperas. Sin él, `heapq` compararía el tipo de evento y luego el servidor, y un cambio inocente en ese orden cambiaría todos los resultados.
- **El área se acumula antes de procesar el evento**, con el estado que había desde el evento anterior. Hacerlo después contaría cada intervalo con el estado nuevo, y la ley de Little dejaría de cumplirse exactamente: es la prueba que lo detecta.
- **Una sola función para las cuatro políticas.** `elegir_cola` y `servidor_libre` son lo único que cambia entre una cola común y cuatro balanceadores; el resto del simulador no sabe cuál está usando.

**Por qué el intervalo por lotes.** Cuarenta simulaciones independientes de 20.000 peticiones de la M/M/1 de referencia: ¿cuántos intervalos contienen los 50 ms de la teoría con el intervalo ingenuo (todos los tiempos como si fueran independientes, descartando también el 10 % inicial) y con el de lotes?

```python
def intervalo_ingenuo(valores, descartar=0.1):
    datos = valores[int(descartar * len(valores)):]
    media = sum(datos) / len(datos)
    s = math.sqrt(sum((x - media) ** 2 for x in datos) / (len(datos) - 1))
    return media, 1.96 * s / math.sqrt(len(datos))


cubre = {"ingenuo": 0, "lotes": 0}
for semilla in range(2026, 2066):
    w = simular(poisson(80), exponencial(0.010), clientes=20_000, semilla=semilla).en_sistema()
    for nombre, intervalo in (("ingenuo", intervalo_ingenuo), ("lotes", intervalo_lotes)):
        m, h = intervalo(w)
        cubre[nombre] += abs(m - 0.050) <= h
print(cubre)  # => {'ingenuo': 8, 'lotes': 39}
w = simular(poisson(80), exponencial(0.010)).en_sistema()
print([round(x * 1000, 2) for x in intervalo_ingenuo(w) + intervalo_lotes(w)])  # => [50.03, 0.33, 50.03, 3.86]
```

El intervalo ingenuo, que promete un 95 %, cubre el valor verdadero en **8 de 40** simulaciones; el de lotes, en 39. Con las 100.000 peticiones de la etapa 3, el ingenuo da 50,03 ± 0,33 ms y el de lotes 50,03 ± 3,86 ms: casi doce veces más ancho, y el único honesto. Es el error más común al publicar resultados de simulación, y también al comparar dos versiones de un servicio con una prueba de carga: los tiempos de respuesta de un mismo minuto no son independientes.

![Dos gráficas, una encima de otra, de la simulación de 100.000 peticiones de la M/M/1 de referencia, con el número de la petición en horizontal, de 0 a 100.000. Arriba, el tiempo en el sistema de una de cada 50 peticiones, de 0 a 500 ms: una línea gris que pasa casi siempre por debajo de 100 ms, con picos de 200 a 400 ms repartidos por toda la serie; una franja sombreada marca el 10 % inicial, el calentamiento que se descarta. Abajo, de 30 a 80 ms, veinte segmentos horizontales azules, uno por lote de 4500 peticiones, con las medias de cada lote, que van de unos 39 a 70 ms; una recta discontinua amarilla en los 50 ms de la teoría; alrededor de la media, una banda azul clara de ±3,86 ms, el intervalo por lotes, y una banda amarilla tan estrecha que parece una línea, el intervalo ingenuo de ±0,33 ms. Las medias de los lotes se salen de la banda ingenua casi todas](figures/22-prob-batch-means.svg "Los tiempos de espera vienen en rachas: las medias por lotes varían mucho más de lo que diría el intervalo ingenuo")

**La variabilidad del servicio.** La M/G/1 de referencia con cuatro servicios de la misma media, 10 ms, y coeficientes de variación de 0 (fijo), 0,5, 1 y 2, frente a Pollaczek-Khinchine:

```python
for cv in (0.0, 0.5, 1.0, 2.0):
    servicio = fijo(0.010) if cv == 0 else lognormal(0.010, cv)
    m, h = intervalo_lotes(simular(poisson(80), servicio).en_cola())
    print(cv, round(m * 1000, 1), round(h * 1000, 1), round(0.8 * (1 + cv * cv) / (2 * 100 * 0.2) * 1000, 1))
m, h = intervalo_lotes(simular(poisson(80), lognormal(0.010, 2.0), clientes=400_000).en_cola())
print(round(m * 1000, 1), round(h * 1000, 1))  # => 99.6 11.5
```

```text
0.0 20.5 1.3 20.0
0.5 24.2 0.8 25.0
1.0 39.4 2.9 40.0
2.0 83.0 10.9 100.0
```

Con la misma ocupación y el mismo servicio medio, la espera en cola va de 20 a 100 ms solo por la variabilidad del servicio: reducir la cola larga de los tiempos de respuesta (una consulta lenta, una caché que falla) baja la espera de **todas** las peticiones. Y la fila de c = 2 trae un aviso: con 100.000 peticiones, el intervalo (83,0 ± 10,9 ms) no contiene el valor exacto. Con un servicio de cola larga, las rachas son tan largas que 100.000 peticiones no bastan para que los lotes sean independientes; con 400.000, 99,6 ± 11,5 ms. Un intervalo por lotes también puede mentir si los lotes son cortos, y la única defensa es alargar la simulación y ver si el resultado se mueve.

**Donde no hay fórmula.** Con varios servidores y servicio no exponencial (la M/G/c) no hay fórmula exacta. Una aproximación muy usada, la de Allen y Cunneen, multiplica la espera de la M/M/c por (1 + c²)/2 en el caso de llegadas de Poisson. El simulador dice cuánto se equivoca, con c = 2 en el servicio:

```python
def mmc_espera(lam, mu, c, estados=2000):
    p = [1.0]
    for n in range(1, estados):
        p.append(p[-1] * lam / (min(n, c) * mu))
    total = sum(p)
    return sum((n - c) * x / total for n, x in enumerate(p) if n > c) / lam


for servidores, lam in ((2, 160), (5, 400)):
    r = simular(poisson(lam), lognormal(0.010, 2.0), servidores=servidores, clientes=400_000)
    m, h = intervalo_lotes(r.en_cola())
    print(servidores, round(m * 1000, 1), round(h * 1000, 1), round(mmc_espera(lam, 100, servidores) * 2.5 * 1000, 1))
```

```text
2 41.6 4.5 44.4
5 12.6 2.2 13.9
```

La aproximación queda dentro del intervalo en los dos casos, un poco por encima. Para un primer dimensionado basta; para una decisión cara, simula.

**El reparto, con servicios variables.** El capítulo 20 dejó dicho que una cola compartida es mejor que colas separadas; esto es lo que cuesta cada balanceador. El servicio de referencia, ahora con 400 peticiones por segundo, y la pregunta de cuántos workers hacen falta para un percentil 99 del tiempo total por debajo de 100 ms. Supón que cada worker atiende una petición cada vez, como un servicio limitado por la CPU, en el que el bucle de eventos no ayuda (capítulo 4 de *FastAPI por dentro*), y que el balanceador delante de ellos reparte de una de las tres formas. El coeficiente de variación del servicio es una hipótesis: mídelo en tu servicio y cámbialo.

```python
def p99(valores):
    return sorted(valores)[int(0.99 * len(valores))]


for cv in (1.0, 2.0):
    for reparto in ("turnos", "mas_corta", "comun"):
        fila = [round(p99(simular(poisson(400), lognormal(0.010, cv), servidores=c, reparto=reparto).en_sistema()) * 1000)
                for c in (6, 8)]
        print(cv, reparto, fila)
```

```text
1.0 turnos [106, 76]
1.0 mas_corta [60, 52]
1.0 comun [50, 49]
2.0 turnos [415, 265]
2.0 mas_corta [127, 94]
2.0 comun [90, 84]
```

Con c = 1, seis workers bastan si el balanceador conoce la cola más corta o hay una cola común, y por turnos hacen falta ocho. Con c = 2, por turnos el p99 es de 265 ms incluso con **ocho workers ocupados la mitad del tiempo**: una petición que cae detrás de una lenta espera aunque haya workers parados. La cola común da 84 ms, y su suelo es el propio percentil 99 del servicio (unos 49 ms con c = 1). Las cifras dependen de las hipótesis (llegadas de Poisson, el servicio lognormal, workers iguales); la conclusión cualitativa, que el reparto importa más cuanto más variable es el servicio, no.

**El pico.** Dos servidores, 160 peticiones por segundo y cinco segundos a 240, con la cola sin límite y con 50 de capacidad (como un `--limit-concurrency 50`):

```python
tasa_pico = lambda t: 240.0 if 20 <= t < 25 else 160.0
for capacidad in (None, 50):
    r = simular(poisson_variable(tasa_pico, 240.0), exponencial(0.010), servidores=2, clientes=7000, capacidad=capacidad)
    salidas = sorted(r.salidas)
    dentro = lambda t: bisect.bisect(r.llegadas, t) - bisect.bisect(salidas, t)
    t_vuelta = 25.0
    while dentro(t_vuelta) > 5:
        t_vuelta += 0.1
    pico = [w for a, w in zip(r.llegadas, r.en_sistema()) if 24 <= a < 25]
    print(capacidad, r.rechazadas, [dentro(t) for t in (19, 22, 25, 27, 30)], round(max(pico) * 1000), round(t_vuelta, 1))
```

```text
None 0 [2, 55, 221, 169, 45] 1213 30.9
50 171 [2, 33, 50, 0, 0] 306 26.4
```

Sin límite, la cola llega a 221 peticiones al final del pico (el modelo de fluidos decía 200), las que llegan en el último segundo del pico tardan hasta 1,2 s y el sistema no vuelve a la normalidad hasta casi seis segundos después del pico. Con capacidad 50, se rechazan 171 peticiones (las que el modelo de fluidos manda a la cola cuando ya está llena: unas 40 por segundo durante casi cuatro segundos), pero ninguna de las atendidas tarda más de 0,31 s y el sistema se recupera en 1,4 s. Es la elección que hay detrás de `--limit-concurrency`: fallar rápido a unas pocas, o hacer esperar a todas, también a las que llegan cuando el pico ya ha pasado.

![Dos gráficas, una encima de otra, del número de peticiones dentro del sistema frente al tiempo, de 15 a 35 segundos, con dos servidores y 160 peticiones por segundo salvo un pico de 240 entre los segundos 20 y 25, sombreado. Arriba, sin límite y de 0 a 250 peticiones: la curva azul oscila entre 0 y unas 20 hasta el segundo 20, sube hasta unas 220 en el segundo 25 y baja después hasta cerca de 0 hacia el segundo 31; una recta discontinua gris, el modelo de fluidos, sube de 0 a 200 entre los segundos 20 y 25 y vuelve a 0 en el 30. Abajo, con capacidad 50 y de 0 a 60 peticiones: la curva amarilla sube hasta 50 hacia el segundo 21, se queda entre unas 35 y 50, pegada al techo marcado con una línea gris, hasta el final del pico, y vuelve a valores de entre 0 y 20 hacia el segundo 26,5](figures/22-prob-peak.svg "Un pico por encima de la capacidad: sin límite, la cola crece y tarda en vaciarse; con límite, se rechaza y se recupera antes")
