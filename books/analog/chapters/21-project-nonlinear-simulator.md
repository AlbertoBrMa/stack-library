# Proyecto: un simulador no lineal

En el capítulo 11 de *Circuitos* escribiste un simulador de continua: monta la matriz del análisis nodal modificado (MNA) y la resuelve con eliminación gaussiana. Sabe de resistencias y fuentes, que son **lineales**. Un diodo o un transistor no lo son, y un sistema con exponenciales no se despeja con una eliminación gaussiana. En este proyecto le vas a enseñar diodos y transistores bipolares, y al terminar entenderás qué hace ngspice cuando escribe `op`, por qué a veces no consigue un punto de trabajo y qué significan las opciones `reltol`, `abstol` y `vntol`.

La idea es la del simulador de transitorios del capítulo 17 de *Circuitos*: cada elemento difícil se sustituye por un **modelo compañero** (una conductancia y una fuente de corriente) y el circuito vuelve a ser lineal. Pero aquí el modelo compañero solo vale cerca de una tensión, así que hay que **iterar**: resolver, mover el punto, volver a resolver. Es el método de **Newton-Raphson**. Repasa la ecuación de Shockley (capítulo 2), Ebers-Moll (capítulo 5) y el punto de trabajo del amplificador de referencia (capítulo 8).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución, también plegada, trae al principio, compactas, las piezas del capítulo 11 de *Circuitos* que hacen falta. Solo necesitas la biblioteca estándar.

## Qué vas a construir

```py
amp = """amplificador de referencia en continua (modelo reducido)
.model QR NPN(IS=10f BF=250 BR=1)
V1 alim 0 9
R1 alim b 56k
R2 b 0 10k
RC alim c 4.7k
RE e 0 1k
Q1 c b e QR
"""
r = simular(amp)
print(r.tensiones["c"], r.tensiones["e"])   # ≈ 5.74853 0.69457  (como ngspice)
print(r.corrientes["V1"], r.iteraciones)    # ≈ -0.000828585 16

rect = "rectificador\n.model DR D(IS=1.2n N=1.75)\nV1 in 0 0\nD1 in out DR\nRL out 0 1k"
for r in barrido(rect, "V1", [-1, 0, 1, 2]):
    print(round(r.tensiones["out"], 4))     # -0.0, 0.0, 0.422, 1.3687
```

- `diodo(v, IS, N=1) -> (i, g)`: la corriente de Shockley `IS·(e^(v/(N·VT)) − 1)` y su derivada `g`, con `VT = kT/q` a 27 °C, la temperatura por defecto de SPICE (0,025865 V).
- `limitar(v_nueva, v_vieja, IS, N=1)`: la limitación del paso de una unión (etapa 3).
- `leer_netlist(texto)`: la netlist del capítulo 11 con `D1 ánodo cátodo MODELO`, `Q1 colector base emisor MODELO` y líneas `.model NOMBRE D(IS=… N=…)` o `.model NOMBRE NPN(IS=… BF=… BR=…)`, en cualquier orden. Cada elemento tiene `nombre`, `tipo`, `nodos` (tupla) y `modelo` (parámetros en mayúsculas). Un modelo que falta es un `ValueError`.
- `simular(texto, inicial=None, max_iter=100, limite=True)`: el punto de trabajo, con `tensiones`, `corrientes` (de las fuentes de tensión, convenio de SPICE) e `iteraciones`. `inicial` da tensiones de nodo para empezar (por defecto, 0 V); `limite=False` quita la etapa 3; sin converger en `max_iter`, `ValueError` con «no converge».
- `barrido(texto, fuente, valores, encadenar=True)`: el `.dc` de SPICE; con `encadenar`, cada punto empieza desde la solución del anterior.

## Las pruebas

Llama a `comprobar(diodo, limitar, leer_netlist, simular, barrido)` al terminar cada etapa. Los valores salen de ngspice 47 con **los mismos modelos** en los dos lados, que son reducidos: el diodo es el D1N4148 del libro (capítulo 2) sin resistencia serie ni capacidades, y el transistor, un Ebers-Moll con solo `IS`, `BF` y `BR`, los tres primeros parámetros del Q2N3904 del libro (capítulo 5), sin efecto Early ni `IKF`. Con el modelo completo, el punto de trabajo sería algo distinto (el del capítulo 8); para comparar dos simuladores, lo que importa es que resuelvan **las mismas ecuaciones**.

```python
def comprobar(diodo, limitar, leer_netlist, simular, barrido):
    import math

    def cerca(a, b, rel=1e-4, abs_=1e-12):
        return abs(a - b) <= max(rel * abs(b), abs_)

    def falla(funcion, *args, contiene="", **kw):
        try:
            funcion(*args, **kw)
        except ValueError as e:
            return contiene.lower() in str(e).lower()
        return False

    vt = 0.0258646                                 # kT/q a 27 °C
    DIODO = "d\n.model DR D(IS=1.2n N=1.75)\nV1 in 0 {}\nR1 in d 1k\nD1 d 0 DR\n"

    # Etapa 1: el diodo, su modelo compañero y la netlist
    i, g = diodo(0.6, 1.2e-9, 1.75)
    assert cerca(i, 1.2e-9 * (math.exp(0.6 / (1.75 * vt)) - 1), rel=1e-3)
    assert cerca(g, (i + 1.2e-9) / (1.75 * vt), rel=1e-3)
    assert diodo(0.0, 1e-14)[0] == 0.0 and cerca(diodo(-1.0, 1e-14)[0], -1e-14)
    els = leer_netlist("t\n.model QR NPN(IS=10f BF=250 BR=1)\n.model dr d(is=1.2n n=1.75)\n"
                       "D1 A 0 DR\nq1 c b e qr\nR1 a b 1k\n.end")
    assert [(e.nombre, e.tipo, e.nodos) for e in els] == [
        ("D1", "D", ("a", "0")), ("Q1", "Q", ("c", "b", "e")), ("R1", "R", ("a", "b"))]
    assert cerca(els[0].modelo["IS"], 1.2e-9) and els[0].modelo["N"] == 1.75
    assert els[1].modelo["BF"] == 250 and cerca(els[1].modelo["IS"], 1e-14)
    assert falla(leer_netlist, "t\nD1 a 0 XX", contiene="modelo")

    # Etapa 2: Newton-Raphson (valores de ngspice)
    r = simular(DIODO.format(0.5))
    assert cerca(r.tensiones["d"], 0.465151) and cerca(r.corrientes["V1"], -34.849e-6)
    assert r.tensiones["0"] == 0 and r.tensiones["in"] == 0.5

    # Etapa 3: limitar el paso
    nvt = 1.75 * vt
    assert cerca(limitar(5.0, 0.0, 1.2e-9, 1.75), nvt * math.log(5 / nvt), rel=1e-3)
    assert cerca(limitar(0.9, 0.7, 1.2e-9, 1.75), 0.7 + nvt * math.log(1 + 0.2 / nvt), rel=1e-3)
    assert limitar(0.3, 0.0, 1.2e-9, 1.75) == 0.3 and limitar(0.75, 0.74, 1.2e-9, 1.75) == 0.75
    for fuente, vd in ((5, 0.6832851), (40, 0.7831643)):
        r = simular(DIODO.format(fuente))
        assert cerca(r.tensiones["d"], vd) and r.iteraciones <= 15

    # Etapa 4: el criterio de convergencia
    r = simular(DIODO.format(5))
    assert cerca(r.corrientes["V1"], -4.31671e-3)
    assert falla(simular, DIODO.format(5), max_iter=3, contiene="no converge")
    sin_limite = simular(DIODO.format(1), limite=False)
    assert sin_limite.iteraciones > simular(DIODO.format(1)).iteraciones

    # Etapa 5: el bipolar con Ebers-Moll (el amplificador de referencia, en continua)
    r = simular("t\n.model QR NPN(IS=10f BF=250 BR=1)\nV1 alim 0 9\nR1 alim b 56k\n"
                "R2 b 0 10k\nRC alim c 4.7k\nRE e 0 1k\nQ1 c b e QR")
    for nodo, v in (("b", 1.340157), ("c", 5.74853), ("e", 0.6945692)):
        assert cerca(r.tensiones[nodo], v)
    assert cerca(r.corrientes["V1"], -0.828585e-3)
    r = simular("t\n.model QR NPN(IS=10f BF=250 BR=1)\nV1 alim 0 9\nRB alim b 10k\n"
                "RC alim c 1k\nQ1 c b 0 QR")                       # saturado
    assert 0 < r.tensiones["c"] < 0.2

    # Etapa 6: barrido de continua (el rectificador de ngspice)
    texto = "t\n.model DR D(IS=1.2n N=1.75)\nV1 in 0 0\nD1 in out DR\nRL out 0 1k"
    puntos = [x / 2 for x in range(-10, 11)]
    rs = barrido(texto, "V1", puntos)
    sal = dict(zip(puntos, (r.tensiones["out"] for r in rs)))
    for vin, vout in ((0.5, 0.03484873), (1, 0.4219554), (2, 1.368665), (5, 4.316709)):
        assert cerca(sal[vin], vout)
    assert cerca(sal[-5], -1.205e-6, rel=0.01)
    frio = barrido(texto, "V1", puntos, encadenar=False)
    assert sum(r.iteraciones for r in rs) < sum(r.iteraciones for r in frio)
    return "todas las pruebas superadas"
```

Las netlists de referencia en ngspice:

```spice
Referencias para las pruebas: diodo con resistencia y amplificador en continua
.model DR D(IS=1.2n N=1.75)
.model QR NPN(IS=10f BF=250 BR=1)
V1 in 0 0.5
R1 in d 1k
D1 d 0 DR
V2 alim 0 9
R2 alim b 56k
R3 b 0 10k
RC alim c 4.7k
RE e 0 1k
Q1 c b e QR
.control
op
print v(d)  $ => 0,465151 V ±0,01 %
print i(V1)  $ => -34,849 uA ±0,01 %
print v(b)  $ => 1,340157 V ±0,01 %
print v(c)  $ => 5,74853 V ±0,01 %
print v(e)  $ => 0,6945692 V ±0,01 %
print i(V2)  $ => -0,828585 mA ±0,01 %
alter V1 dc=5
op
print v(d)  $ => 0,6832851 V ±0,01 %
print i(V1)  $ => -4,31671 mA ±0,01 %
alter V1 dc=40
op
print v(d)  $ => 0,7831643 V ±0,01 %
.endc
.end
```

```spice
Rectificador en continua: barrido de la entrada
.model DR D(IS=1.2n N=1.75)
V1 in 0 0
D1 in out DR
RL out 0 1k
.control
dc V1 -5 5 0.5
meas dc vm5 find v(out) at=-5
meas dc v05 find v(out) at=0.5
meas dc v1 find v(out) at=1
meas dc v2 find v(out) at=2
meas dc v5 find v(out) at=5
print vm5  $ => -1,205 uV ±0,5 %
print v05  $ => 34,84873 mV ±0,01 %
print v1  $ => 0,4219554 V ±0,01 %
print v2  $ => 1,368665 V ±0,01 %
print v5  $ => 4,316709 V ±0,01 %
.endc
.end
```

## Newton-Raphson con una sola incógnita

Un diodo con 1 kΩ desde 1 V. En su nodo, lo que llega por la resistencia se va por el diodo: `f(v) = (1 − v)/R − IS·(e^(v/(N·VT)) − 1) = 0`, que no se puede despejar. Newton sustituye la curva por su **tangente** en el punto actual y salta a donde la tangente corta el cero, `v ← v − f(v)/f'(v)`, hasta que no se mueve:

```python
import math
VT = 0.0258649
IS, N, R, VS = 1.2e-9, 1.75, 1e3, 1.0

def f(v):            # KCL en el nodo del diodo: lo que llega por R menos lo que se va por D
    return (VS - v) / R - IS * (math.exp(v / (N * VT)) - 1)

def df(v):
    return -1 / R - IS / (N * VT) * math.exp(v / (N * VT))

v, pasos = 0.0, []
for _ in range(16):
    v = v - f(v) / df(v)
    pasos.append(round(v, 4))
print(pasos[:6])  # => [1.0, 0.9547, 0.9094, 0.8642, 0.819, 0.7738]
print(pasos[10:16])  # => [0.5856, 0.5786, 0.578, 0.578, 0.578, 0.578]
print(round(v, 6), f"{f(v):.1e}")  # => 0.578032 -4.9e-19
```

La primera tangente, en 0 V, casi no ve el diodo (conduce 26 nS) y salta a 1 V. Desde ahí, en la exponencial, cada paso baja solo **N·VT ≈ 45 mV**. Cerca de la solución la convergencia se vuelve **cuadrática** (las cifras correctas se duplican en cada paso) y en tres iteraciones queda a 10⁻¹⁹ A del cero. El paso lineal funciona muy bien cerca y muy mal lejos.

Con muchos nodos, `f` es un vector (una KCL por nodo) y `f'`, una matriz, el **jacobiano**, que no hace falta escribir: si cada diodo se sustituye por su tangente, una conductancia `g = di/dv` en paralelo con una fuente `i − g·v` evaluadas en la tensión actual, el sistema del MNA **es** el paso de Newton.

## Etapa 1: el diodo y su modelo compañero

Escribe `diodo` y amplía `leer_netlist` con `.model`, `D` y `Q`. En SPICE el modelo suele ir después del elemento: lee todas las líneas y resuelve los modelos al final. El modelo compañero de un diodo entre `a` y `k`, linealizado en `vd`, es una conductancia `g` entre `a` y `k` y una fuente de corriente `i − g·vd` de `a` a `k`. Guarda en cada elemento sus **uniones** `(ánodo, cátodo, IS, N)`: el diodo tiene una y el bipolar, dos (etapa 5), y así la etapa 3 se escribe una vez.

![Esquema del modelo compañero. A la izquierda, un diodo entre los nodos a (ánodo, arriba) y k (cátodo, abajo); a la derecha, su aproximación entre los mismos nodos a y k: una conductancia g en paralelo con una fuente de corriente i − g·vd que va de a hacia k.](figures/21-diode-companion.svg "El diodo linealizado en vd: una conductancia g y una fuente de corriente i − g·vd")

<details class="ej" markdown="1">
<summary>Pista: ¿de dónde sale la fuente <code>i − g·vd</code>?</summary>

La tangente es `i(v) ≈ i(vd) + g·(v − vd) = g·v + (i(vd) − g·vd)`: una conductancia más un término constante, que es una fuente de corriente. En directa ese término es negativo (la tangente corta el eje de corriente por debajo de cero): la fuente «va al revés», y es normal. Si estampas bien, resolver con `v = vd` devuelve exactamente `i(vd)` por el diodo.
</details>

## Etapa 2: el bucle de Newton-Raphson

`simular` es ahora un bucle: parte de unas tensiones (0 V o `inicial`), estampa cada elemento (los no lineales con su modelo compañero en las tensiones actuales), resuelve y repite con la solución. De momento, para cuando nada cambie más de 1 µV. Con un diodo desde 0,5 V converge en pocas iteraciones; prueba con 5 V.

<details class="ej" markdown="1">
<summary>Pista: con 5 V da «matriz singular» o <code>OverflowError</code></summary>

Es lo esperado. La primera iteración pone casi 5 V en el diodo y en la segunda `e^(5/0,045) ≈ 10⁴⁸`: una conductancia de 10⁴⁰ S junto a los 10⁻³ S de la resistencia, y la eliminación gaussiana declara singular una matriz tan desequilibrada. Con 40 V, `math.exp` lanza `OverflowError`. Con 1 o 2 V converge bajando 45 mV por iteración: 14 y 34 iteraciones.
</details>

## Etapa 3: limitar el paso de la unión

El remedio de SPICE (la función `pnjlim` de su código) es no fiarse de la recta cuando propone un salto grande en una unión que ya conduce y avanzar **sobre la exponencial**. Con `nvt = N·VT` y la **tensión crítica** `vcrit = nvt·ln(nvt/(√2·IS))`, donde la exponencial se dispara:

```text
si v_nueva > vcrit y |v_nueva − v_vieja| > 2·nvt:
    si v_vieja > 0:
        arg = 1 + (v_nueva − v_vieja)/nvt
        v_nueva = v_vieja + nvt·ln(arg)   si arg > 0;   si no, vcrit
    si no:
        v_nueva = nvt·ln(v_nueva/nvt)
```

Se da el paso de tensión que, **en la exponencial**, produce el aumento de corriente que pedía la recta: un salto de 5 V se queda en 0,21 V. Para el diodo de las pruebas, `vcrit` es 0,77 V. Cada unión guarda la tensión de su última linealización (`v_vieja`); la nueva sale de las tensiones de nodo, se limita, y el modelo compañero se evalúa en la **limitada**. Las tensiones de nodo no se tocan.

<details class="ej" markdown="1">
<summary>Pista: ¿y si amortiguo todo el paso?</summary>

Es la otra familia de remedios: avanzar una fracción del paso de Newton, `x ← x + α·Δx`. Funciona con cualquier no linealidad, pero un `α` fijo frena también los pasos buenos: con α = 0,5, el diodo de una incógnita desde 5 V tarda 98 iteraciones. SPICE limita dentro de cada dispositivo porque cada modelo sabe dónde está su peligro y no frena a los nodos que van bien.
</details>

## Etapa 4: cuándo parar

«1 µV» no sirve igual para 9 V que para 10 µV, ni para corrientes. SPICE usa, para cada incógnita, `|x_nuevo − x_viejo| ≤ reltol·max(|x_nuevo|, |x_viejo|) + tol`, con `reltol = 10⁻³` y `tol = vntol = 1 µV` en tensiones o `abstol = 1 pA` en corrientes: las `.options` del mismo nombre en ngspice. Además, no des por buena una iteración en la que se haya **limitado** alguna unión (su tangente no estaba donde el sistema pedía), y al llegar a `max_iter`, `ValueError`.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué un 10⁻³ da resultados a 10⁻⁶ de ngspice?</summary>

Por la convergencia cuadrática: si el último paso es de 10⁻³, el error ya es del orden de su cuadrado. Lo que queda (microvoltios en el colector) son detalles de ngspice: usa sus propias constantes físicas y pone una conductancia `gmin` de 10⁻¹² S en paralelo con cada unión. Se ve en el punto de −5 V del rectificador: −1,205 µV frente a los −1,200 µV de `IS·RL`; la diferencia son esos 10⁻¹² S con 5 V encima.
</details>

## Etapa 5: el transistor bipolar

El Ebers-Moll de transporte (capítulo 5) son **dos diodos y una fuente controlada**: un diodo base-emisor con `IS/BF`, uno base-colector con `IS/BR` y una fuente `i_t = IS·(e^(vbe/VT) − e^(vbc/VT))` de colector a emisor. Son las ecuaciones del capítulo 5 con `VAF` infinita. Los diodos se estampan como en la etapa 1 (`N = 1`). La fuente depende de dos tensiones, así que su tangente tiene dos pendientes, `gf = IS/VT·e^(vbe/VT)` y `gr = IS/VT·e^(vbc/VT)`:

```text
i_t ≈ gf·(V(b) − V(e)) − gr·(V(b) − V(c)) + (i_t0 − gf·vbe0 + gr·vbc0)
```

Dos **transconductancias** (las fuentes `G` de SPICE) y una fuente constante. Una transconductancia `g` de la tensión entre `cp` y `cm` que mete corriente de `p` a `q` suma `g` en `[p][cp]` y `[q][cm]` y resta `g` en `[p][cm]` y `[q][cp]`. No es simétrica: un transistor no es una red pasiva.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo compruebo los signos?</summary>

Con un caso saturado (base a 9 V por 10 kΩ, colector a 9 V por 1 kΩ, emisor a masa): `V(c)` tiene que quedar entre 0 y 0,2 V, como el interruptor del capítulo 26 de *Circuitos*. Si sale por encima de 9 V o negativa, hay un signo cambiado. Que el amplificador tarde 16 iteraciones es normal: desde 0 V, las uniones suben despacio por sus exponenciales. ngspice coloca cada unión en su `vcrit` en la primera iteración, ya cerca de conducir.
</details>

## Etapa 6: el barrido de continua

Un `.dc` resuelve el mismo circuito con una fuente que cambia un poco cada vez: la solución de un punto es una estimación excelente para el siguiente (**continuación**). Haz que `barrido` cambie el valor de la fuente sin releer la netlist y empiece cada punto con las tensiones del anterior; las uniones también tienen que arrancar desde ellas. En el rectificador de las pruebas, de −5 a 5 V en pasos de 0,5 V, encadenar cuesta 57 iteraciones y empezar de cero cada punto, 101.

<details class="ej" markdown="1">
<summary>Pista: los puntos de 0,5 y 1 V son los más caros</summary>

Ahí el diodo empieza a conducir: la solución anterior está en la zona plana de la exponencial y la tangente vuelve a proponer un salto que hay que limitar. Si un punto no converge, ngspice reduce el paso del barrido; y para el `op` de circuitos difíciles sube las fuentes desde cero (*source stepping*), lo que viste en la salida de ngspice del capítulo 11 de *Circuitos*.
</details>

## Para ir más allá

- **El MOSFET** (capítulo 6): `M1 d g s MODELO` con la ley cuadrática; su tangente tiene `gm` y `gds`, y SPICE lo limita con otra función (`fetlim`).
- **Efecto Early y resistencia serie**: multiplica `i_t` por `(1 + vce/VAF)`; un diodo con `RS` necesita un nodo interno, que SPICE añade solo.
- **Transitorios**: junta este proyecto con el del capítulo 17 de *Circuitos* (Newton en cada paso de tiempo) y simula el rectificador con condensador del capítulo 3.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import math
import re
from dataclasses import dataclass, field

VT = 1.380649e-23 * 300.15 / 1.602176634e-19      # kT/q a 27 °C, la temperatura de SPICE
PREFIJOS = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3,
            "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}
NUMERO = re.compile(r"([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)(meg|[tgkmunpf])?[a-z]*", re.I)
MODELO = re.compile(r"\.model\s+(\S+)\s+(d|npn)\s*\((.*)\)", re.I)
CAMPOS = {"R": 4, "V": 4, "I": 4, "D": 4, "Q": 5}


def valor(texto):
    m = NUMERO.fullmatch(texto.strip())
    if m is None:
        raise ValueError(f"valor ilegible: {texto!r}")
    return float(m.group(1)) * PREFIJOS.get((m.group(2) or "").lower(), 1.0)


def resolver(A, b, eps=1e-14):
    """Eliminación gaussiana con pivoteo parcial (capítulo 11 de Circuitos)."""
    n = len(A)
    M = [list(fila) + [bi] for fila, bi in zip(A, b)]
    escala = max((abs(x) for fila in A for x in fila), default=1.0) or 1.0
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(M[i][k]))
        if abs(M[p][k]) <= eps * escala:
            raise ValueError("matriz singular")
        M[k], M[p] = M[p], M[k]
        for i in range(k + 1, n):
            f = M[i][k] / M[k][k]
            for j in range(k, n + 1):
                M[i][j] -= f * M[k][j]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))) / M[i][i]
    return x


def diodo(v, IS, N=1.0):
    """Corriente y conductancia (la pendiente) del diodo de Shockley en v."""
    e = math.exp(v / (N * VT))
    return IS * (e - 1), IS * e / (N * VT)


def limitar(v_nueva, v_vieja, IS, N=1.0):
    """La limitación de paso de SPICE (pnjlim): avanza en la exponencial, no en la recta."""
    nvt = N * VT
    vcrit = nvt * math.log(nvt / (math.sqrt(2) * IS))
    if v_nueva > vcrit and abs(v_nueva - v_vieja) > 2 * nvt:
        if v_vieja > 0:
            arg = 1 + (v_nueva - v_vieja) / nvt
            return v_vieja + nvt * math.log(arg) if arg > 0 else vcrit
        return nvt * math.log(v_nueva / nvt)
    return v_nueva


@dataclass
class Elemento:
    nombre: str
    tipo: str
    nodos: tuple
    valor: float = 0.0
    modelo: dict = field(default_factory=dict)

    def uniones(self):
        """Las uniones PN: (ánodo, cátodo, IS, N)."""
        m = self.modelo
        if self.tipo == "D":
            return [(*self.nodos, m.get("IS", 1e-14), m.get("N", 1.0))]
        if self.tipo == "Q":
            c, b, e = self.nodos
            IS = m.get("IS", 1e-16)
            return [(b, e, IS / m.get("BF", 100.0), 1.0), (b, c, IS / m.get("BR", 1.0), 1.0)]
        return []


def nodo(nombre):
    nombre = nombre.lower()
    return "0" if nombre in ("0", "gnd") else nombre


def leer_netlist(texto):
    modelos, lineas = {}, []
    for num, linea in enumerate(texto.splitlines()[1:], start=2):
        linea = linea.split(";")[0].strip()
        if not linea or linea.startswith("*"):
            continue
        if linea.lower() == ".end":
            break
        if m := MODELO.match(linea):
            pares = (p.split("=") for p in m.group(3).split())
            modelos[m.group(1).lower()] = {k.upper(): valor(v) for k, v in pares}
        else:
            lineas.append((num, linea.split()))
    elementos = []
    for num, partes in lineas:
        tipo = partes[0][0].upper()
        if CAMPOS.get(tipo) != len(partes):
            raise ValueError(f"línea {num}: no entiendo {' '.join(partes)!r}")
        nodos = tuple(nodo(p) for p in partes[1:-1])
        if tipo in "DQ":
            if partes[-1].lower() not in modelos:
                raise ValueError(f"línea {num}: falta el modelo {partes[-1]}")
            e = Elemento(partes[0].upper(), tipo, nodos, modelo=modelos[partes[-1].lower()])
        else:
            e = Elemento(partes[0].upper(), tipo, nodos, valor(partes[-1]))
        elementos.append(e)
    return elementos


class Sistema:
    """La matriz del MNA de una iteración, con las funciones de estampado."""

    def __init__(self, indice, n):
        self.indice, self.A, self.b = indice, [[0.0] * n for _ in range(n)], [0.0] * n

    def sumar(self, fila, col, g):
        if fila is not None and col is not None:
            self.A[fila][col] += g

    def conductancia(self, p, q, g):
        a, c = self.indice.get(p), self.indice.get(q)
        for f, k, s in ((a, a, g), (c, c, g), (a, c, -g), (c, a, -g)):
            self.sumar(f, k, s)

    def corriente(self, p, q, i):                  # i amperios de p a q por dentro
        if p in self.indice:
            self.b[self.indice[p]] -= i
        if q in self.indice:
            self.b[self.indice[q]] += i

    def transconductancia(self, p, q, cp, cm, g):  # g·(V(cp) - V(cm)) de p a q
        a, c, s, t = (self.indice.get(n) for n in (p, q, cp, cm))
        for f, k, x in ((a, s, g), (a, t, -g), (c, s, -g), (c, t, g)):
            self.sumar(f, k, x)


def estampar(sis, e, juntas):
    """Estampa un elemento; en los no lineales, linealizado en las tensiones 'juntas'."""
    if e.tipo == "R":
        sis.conductancia(*e.nodos, 1 / e.valor)
    elif e.tipo == "I":
        sis.corriente(*e.nodos, e.valor)
    for (an, ca, IS, N), vd in zip(e.uniones(), juntas):
        i, g = diodo(vd, IS, N)                    # el modelo compañero:
        sis.conductancia(an, ca, g)                # una conductancia g
        sis.corriente(an, ca, i - g * vd)          # y una fuente i - g·vd
    if e.tipo == "Q":                              # la fuente de transporte, de C a E
        c, b, em = e.nodos
        vbe, vbc = juntas
        i_f, gf = diodo(vbe, e.modelo.get("IS", 1e-16))
        i_r, gr = diodo(vbc, e.modelo.get("IS", 1e-16))
        sis.transconductancia(c, em, b, em, gf)
        sis.transconductancia(c, em, b, c, -gr)
        sis.corriente(c, em, (i_f - i_r) - gf * vbe + gr * vbc)


@dataclass
class Resultado:
    tensiones: dict
    corrientes: dict
    iteraciones: int


def resolver_circuito(elementos, inicial=None, max_iter=100, limite=True,
                      reltol=1e-3, vntol=1e-6, abstol=1e-12):
    nodos = sorted({n for e in elementos for n in e.nodos} - {"0"})
    indice = {n: i for i, n in enumerate(nodos)}
    fuentes = [e for e in elementos if e.tipo == "V"]
    n = len(nodos) + len(fuentes)
    v = {"0": 0.0} | {nd: (inicial or {}).get(nd, 0.0) for nd in nodos}
    x = [v[nd] for nd in nodos] + [0.0] * len(fuentes)
    juntas = {e.nombre: [v[a] - v[k] for a, k, *_ in e.uniones()] for e in elementos}
    tol = [vntol] * len(nodos) + [abstol] * len(fuentes)
    for iteracion in range(1, max_iter + 1):
        sis, limitado = Sistema(indice, n), False
        for e in elementos:
            if limite:
                nuevas = [limitar(v[a] - v[k], vieja, IS, N)
                          for (a, k, IS, N), vieja in zip(e.uniones(), juntas[e.nombre])]
            else:
                nuevas = [v[a] - v[k] for a, k, *_ in e.uniones()]
            limitado |= any(vl != v[a] - v[k]
                            for vl, (a, k, *_) in zip(nuevas, e.uniones()))
            juntas[e.nombre] = nuevas
            estampar(sis, e, nuevas)
        for k, e in enumerate(fuentes):
            fila = len(nodos) + k
            a, c = indice.get(e.nodos[0]), indice.get(e.nodos[1])
            for f, col, s in ((a, fila, 1), (fila, a, 1), (c, fila, -1), (fila, c, -1)):
                sis.sumar(f, col, s)
            sis.b[fila] = e.valor
        nuevo = resolver(sis.A, sis.b)
        quieto = all(abs(xn - xv) <= reltol * max(abs(xn), abs(xv)) + t
                     for xn, xv, t in zip(nuevo, x, tol))
        x = nuevo
        v = {"0": 0.0} | {nd: x[i] for nd, i in indice.items()}
        if quieto and not limitado and iteracion > 1:
            corrientes = {e.nombre: x[len(nodos) + k] for k, e in enumerate(fuentes)}
            return Resultado(v, corrientes, iteracion)
    raise ValueError(f"no converge en {max_iter} iteraciones")


def simular(texto, inicial=None, max_iter=100, limite=True):
    return resolver_circuito(leer_netlist(texto), inicial, max_iter, limite)


def barrido(texto, fuente, valores, encadenar=True):
    elementos = leer_netlist(texto)
    (barrida,) = [e for e in elementos if e.nombre == fuente.upper()]
    resultados, previo = [], None
    for x in valores:
        barrida.valor = x
        r = resolver_circuito(elementos, previo if encadenar else None)
        resultados.append(r)
        previo = r.tensiones
    return resultados


print(comprobar(diodo, limitar, leer_netlist, simular, barrido))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **Todo es el MNA del capítulo 11.** El bucle no sabe de diodos: cada iteración monta un sistema lineal con `Sistema` y lo resuelve con `resolver`. Lo no lineal vive en `estampar` y `uniones`, como en SPICE, donde cada modelo devuelve sus corrientes y sus derivadas y el núcleo las suma.
- **La tangente se evalúa en la tensión limitada**, guardada en `juntas`. Limitar las tensiones de nodo estropearía los nodos que no tienen que ver con el diodo.
- **Lo que falta para ser SPICE**: `gmin` en cada unión, los pasos de `gmin` y de fuentes cuando Newton no converge, el criterio también sobre las corrientes de los dispositivos y las matrices dispersas. La estructura es esta.
</details>

## Resumen

- SPICE resuelve un circuito no lineal con **Newton-Raphson**: cada elemento no lineal se sustituye por su tangente (**modelo compañero**: conductancia y fuente de corriente), se resuelve el MNA y se repite.
- Cerca de la solución converge **cuadráticamente**; lejos, en una exponencial, baja N·VT por iteración, desequilibra la matriz o desborda.
- La **limitación del paso** (`pnjlim`) avanza sobre la exponencial cuando el salto es grande.
- Se para cuando cada incógnita cambia menos de `reltol·|x| + vntol` (o `abstol`) y ninguna unión se ha limitado.
- El bipolar de Ebers-Moll son dos diodos y una fuente controlada por dos tensiones: la matriz deja de ser simétrica.
- En un barrido, empezar desde el punto anterior (**continuación**) ahorra iteraciones.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Lejos de la solución, cada paso de Newton baja casi exactamente 45 mV. ¿Por qué ese número es N·VT?</summary>

Lejos de la solución, la corriente del diodo es enorme frente a la de la resistencia: `f(v) ≈ −IS·e^(v/(N·VT))` y `f'(v) ≈ f(v)/(N·VT)`. El paso `f/f'` vale N·VT: una exponencial dividida entre su derivada es constante. Con N = 1,75 y VT = 25,9 mV, 45,3 mV, justo lo que hace caer la corriente un factor `e`. Sin limitación, bajar de 5 V a los 0,68 V de la solución costaría unas 95 iteraciones (si antes no se desequilibra la matriz).
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la transferencia de un recortador: entrada por 1 kΩ y dos diodos en antiparalelo a masa, de −3 a 3 V. ¿Entre qué valores queda la salida, y cuánto ahorra encadenar?</summary>

```python
rec = """recortador
.model DR D(IS=1.2n N=1.75)
V1 in 0 0
R1 in out 1k
D1 out 0 DR
D2 0 out DR
"""
puntos = [x / 4 for x in range(-12, 13)]
rs = barrido(rec, "V1", puntos)
salidas = [r.tensiones["out"] for r in rs]
print(round(min(salidas), 4), round(max(salidas), 4))  # => -0.6557 0.6557
encadenado = sum(r.iteraciones for r in rs)
suelto = sum(r.iteraciones for r in barrido(rec, "V1", puntos, encadenar=False))
print(encadenado, suelto)  # => 80 166
```

La salida queda en ±0,656 V con 3 V de entrada: la tensión del diodo con unos 2,3 mA, la del diodo con resistencia desde 3 V de la etapa 3 (la exponencial hace que cambie poco con la corriente). Es el recortador del capítulo 3. Encadenar gasta menos de la mitad de iteraciones; los puntos caros son los dos en los que cada diodo empieza a conducir.
</details>

<details class="ej" markdown="1">
<summary>3. A un compañero, ngspice no le calcula el punto de trabajo de un multiplicador de tensión con un zener, y le recomiendan <code>.options itl1=500</code>. ¿Qué hace esa opción y qué más probarías?</summary>

`itl1` es el `max_iter` del punto de trabajo (100 por defecto). Más iteraciones ayudan si la solución está lejos y la limitación la acerca despacio, como el amplificador desde 0 V, pero no si Newton oscila entre dos estados (realimentación positiva, dos soluciones). Además: dar una estimación inicial con `.nodeset` (tu `inicial`) en los nodos de alta tensión; revisar que ningún nodo cuelgue solo de uniones en inversa (casi flotante: su conductancia es `gmin`); y arrancar las fuentes desde cero con un transitorio, la continuación de la etapa 6. Relajar `reltol` a ciegas convergería, pero a una solución menos exacta.
</details>
