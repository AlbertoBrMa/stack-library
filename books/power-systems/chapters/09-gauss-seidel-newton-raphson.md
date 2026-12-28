# Gauss-Seidel y Newton-Raphson

El capítulo 8 dejó el flujo de cargas planteado: en cada nudo PQ conoces la potencia activa y la reactiva y buscas la tensión y su ángulo; en cada nudo PV conoces la activa y el módulo de la tensión y buscas el ángulo; el nudo de referencia fija la tensión y absorbe lo que sobre o falte. Las ecuaciones que lo atan todo no son lineales, porque la potencia es el producto de tensiones por corrientes y las corrientes dependen a su vez de las tensiones. Un sistema así no se despeja: se resuelve por aproximaciones sucesivas, empezando por un valor razonable y corrigiéndolo hasta que las potencias calculadas coincidan con las pedidas.

En este capítulo vas a programar los dos métodos clásicos. **Gauss-Seidel** es el más intuitivo: despeja la tensión de cada nudo y repite. **Newton-Raphson** linealiza el problema alrededor del punto actual con el **jacobiano** y converge en cuatro o cinco iteraciones, sea cual sea el tamaño de la red; es el que usan hoy pandapower y las herramientas comerciales. Construirás el jacobiano en coordenadas polares, medirás su convergencia cuadrática, verás qué pasa cuando un generador se queda sin reactiva y pasa de nudo PV a PQ, y contrastarás cada número con pandapower. Necesitas la matriz de admitancias (capítulo 4), el sistema por unidad (capítulo 3) y el planteamiento del capítulo 8.

## La red de referencia, lista para iterar

Los dos métodos trabajan sobre la matriz de admitancias nodales `Y` y sobre los datos de cada nudo, todo en p.u. de 100 MVA. Las líneas entran con su modelo en π (capítulo 6): la impedancia serie entre los dos nudos y la mitad de la susceptancia capacitiva en cada extremo. Los transformadores, con su impedancia de cortocircuito pasada a la base común (capítulo 3) y relación 1:1 porque la red usa sus tensiones nominales como bases:

```python
import math

BASE = 100.0                                               # MVA
NUDOS = ["N1", "N2", "N3", "N4", "N5", "G1", "G3"]
LINEAS = [("N1", "N2", 60), ("N1", "N3", 80), ("N2", "N4", 50),
          ("N3", "N4", 40), ("N3", "N5", 70), ("N4", "N5", 30)]   # km
TRAFOS = [("G1", "N1", 500), ("G3", "N3", 250)]                    # MVA


def ramas():
    """(nombre, nudo i, nudo k, impedancia serie, susceptancia total) en p.u."""
    zb = 220**2 / BASE                                     # 484 Ω
    lista = []
    for i, k, km in LINEAS:
        z = complex(0.06, 0.40) * km / zb
        b = 2 * math.pi * 50 * 9.0e-9 * km * zb
        lista.append((f"L{i[1]}{k[1]}", i, k, z, b))
    for i, k, s in TRAFOS:
        zk, rk = 0.12 * BASE / s, 0.003 * BASE / s         # vk y vkr en la base común
        lista.append((f"T{i[1]}", i, k, complex(rk, math.sqrt(zk**2 - rk**2)), 0.0))
    return lista


def ybus():
    n, pos = len(NUDOS), {nombre: i for i, nombre in enumerate(NUDOS)}
    Y = [[0j] * n for _ in range(n)]
    for _, a, b, z, bc in ramas():
        i, k = pos[a], pos[b]
        Y[i][i] += 1 / z + 0.5j * bc
        Y[k][k] += 1 / z + 0.5j * bc
        Y[i][k] -= 1 / z
        Y[k][i] -= 1 / z
    return Y


TIPO = {"G1": "slack", "G3": "PV"}                         # los demás, PQ
P_ESP = {"N2": -2.0, "N4": -1.5, "N5": -1.0, "G3": 1.5}    # inyección: generar +, consumir −
Q_ESP = {"N2": -0.8, "N4": -0.5, "N5": -0.4}
V_ESP = {"G1": 1.05, "G3": 1.04}

Y = ybus()
print(round(Y[1][1].real, 3), round(Y[1][1].imag, 3))  # => 6.509 -43.315
```

El convenio de signos es el del capítulo 8: `P_ESP` y `Q_ESP` son la potencia **inyectada** en el nudo, positiva si entra a la red. Una carga de 200 MW y 80 Mvar es una inyección de −2,0 y −0,8 p.u. Los nudos de 220 kV sin carga ni generación (N1, N3) son nudos PQ con inyección cero, y G1 no tiene potencia pedida: es el nudo de referencia.

Las ecuaciones que hay que cumplir son las del capítulo 8. Con `Yik = Gik + jBik` y `θik = θi − θk`:

- `Pi = Σk Vi·Vk·(Gik·cos θik + Bik·sin θik)`
- `Qi = Σk Vi·Vk·(Gik·sin θik − Bik·cos θik)`

Cualquier método acaba evaluándolas muchas veces, así que van en una función. La suma recorre solo los vecinos de `i` (los `Yik` distintos de cero): en una red real cada nudo tiene tres o cuatro vecinos aunque haya miles de nudos.

```python
def potencias(Y, V, th):
    """Potencias inyectadas que salen de las tensiones V (módulos) y th (ángulos, rad)."""
    n = len(V)
    P, Q = [0.0] * n, [0.0] * n
    for i in range(n):
        for k in range(n):
            if Y[i][k] == 0:
                continue
            g, b, a = Y[i][k].real, Y[i][k].imag, th[i] - th[k]
            P[i] += V[i] * V[k] * (g * math.cos(a) + b * math.sin(a))
            Q[i] += V[i] * V[k] * (g * math.sin(a) - b * math.cos(a))
    return P, Q


P0, Q0 = potencias(Y, [V_ESP.get(k, 1.0) for k in NUDOS], [0.0] * 7)
print(round(P0[1], 6), round(Q0[1], 4))  # => 0.0 -0.0753
```

Ese es el **arranque plano**: todas las tensiones a 1 p.u. (o a su consigna) y todos los ángulos a cero. Con él, N2 no consume nada (la potencia activa necesita diferencias de ángulo) y solo «genera» los 7,5 Mvar de la mitad de las capacidades de sus dos líneas. Le faltan 200 MW y 80 Mvar: ese hueco es el **desajuste** (*mismatch*), y los dos métodos lo van cerrando.

## Gauss-Seidel: despejar y repetir

La ecuación de un nudo en forma compleja es `Si* = Vi*·Σk Yik·Vk`. Si separas el término propio, `Yii·Vi`, puedes despejar la tensión del nudo:

`Vi = (1/Yii)·[(Pi − jQi)/Vi* − Σk≠i Yik·Vk]`

La igualdad tiene `Vi` a los dos lados, así que no es una solución, pero sí una receta: mete a la derecha la tensión que tienes y saldrá a la izquierda una mejor. Hacerlo en todos los nudos a la vez con las tensiones de la vuelta anterior es el método de **Jacobi**; usar en cada nudo las tensiones que ya has actualizado en esta misma vuelta es **Gauss-Seidel**, y converge más deprisa por el mismo precio.

Los nudos PV necesitan dos retoques. No conoces su `Qi`, así que antes de despejar la calculas con las tensiones actuales (es la reactiva que el generador tendría que dar para sostener la tensión de ahora). Y después de despejar, conservas el ángulo nuevo pero devuelves el módulo a su consigna:

```python
def gauss_seidel(Y, acel=1.0, p_esp=P_ESP, q_esp=Q_ESP, tol=1e-8, max_iter=2000):
    n = len(NUDOS)
    V = [complex(V_ESP.get(k, 1.0)) for k in NUDOS]       # arranque plano
    traza = []
    for it in range(max_iter):
        S = [V[i] * sum(Y[i][k] * V[k] for k in range(n)).conjugate() for i in range(n)]
        desajuste = 0.0
        for i, k in enumerate(NUDOS):
            if TIPO.get(k) != "slack":
                desajuste = max(desajuste, abs(p_esp.get(k, 0.0) - S[i].real))
            if k not in TIPO:
                desajuste = max(desajuste, abs(q_esp.get(k, 0.0) - S[i].imag))
        traza.append(desajuste)
        if desajuste < tol:
            return V, it, traza
        for i, k in enumerate(NUDOS):
            if TIPO.get(k) == "slack":
                continue
            resto = sum(Y[i][j] * V[j] for j in range(n) if j != i)
            if TIPO.get(k) == "PV":
                q = -(V[i].conjugate() * (resto + Y[i][i] * V[i])).imag
            else:
                q = q_esp.get(k, 0.0)
            nuevo = ((p_esp.get(k, 0.0) - 1j * q) / V[i].conjugate() - resto) / Y[i][i]
            if TIPO.get(k) == "PV":
                V[i] = V_ESP[k] * nuevo / abs(nuevo)         # el módulo, a su consigna
            else:
                V[i] += acel * (nuevo - V[i])                 # con acel = 1, V[i] = nuevo
    raise RuntimeError("Gauss-Seidel no converge")


V_gs, it_gs, traza_gs = gauss_seidel(Y)
print(it_gs, round(abs(V_gs[1]), 4))  # => 168 0.9696
```

Funciona: N2 queda a 0,9696 p.u., el valor de pandapower del capítulo 8. Pero hacen falta **168 iteraciones** para que el desajuste baje de 10⁻⁸ p.u. (1 W). Cada iteración es barata, pero la información viaja despacio: un cambio en G1 tarda varias vueltas en notarse en N5, y cada vuelta solo corrige una fracción del error. Esa fracción empeora con muchos nudos y con impedancias muy distintas entre sí (un transformador de 0,024 p.u. junto a una línea de 0,05).

El remedio clásico es la **sobrerrelajación**: si cada paso se queda corto, alárgalo. Con un factor de aceleración entre 1 y 2, el nudo no va a `nuevo`, sino un poco más allá en la misma dirección:

```python
print([gauss_seidel(Y, acel)[1] for acel in (1.2, 1.4, 1.6, 1.8)])  # => [115, 75, 42, 98]
```

Con 1,6 bastan 42 iteraciones; con 1,8, el paso se pasa de largo. El mejor factor depende de la red y de la carga, y no hay forma barata de saberlo antes. Gauss-Seidel necesita muy poca memoria y fue el método de los primeros programas de flujo de cargas, en los años cincuenta, pero sus iteraciones crecen con el tamaño de la red y en una de 10.000 nudos se cuentan por miles.

## Newton-Raphson en una variable

Empieza por una ecuación. Quieres el ángulo `δ` con el que un generador de 1,05 p.u. entrega 2 p.u. a un nudo de 1 p.u. a través de una reactancia de 0,3 p.u. (el vano del capítulo 2): `f(δ) = 3,5·sin δ − 2 = 0`. Si estás en un punto `δ0`, la recta tangente a la curva ahí es la mejor aproximación lineal de `f`, y su corte con cero es tu siguiente punto:

`δ1 = δ0 − f(δ0)/f'(δ0)`

```python
def newton_1d(f, df, x, pasos):
    for _ in range(pasos):
        x -= f(x) / df(x)
        yield x


solucion = math.asin(2 / 3.5)
for d in newton_1d(lambda d: 3.5 * math.sin(d) - 2, lambda d: 3.5 * math.cos(d), 0.0, 4):
    print(f"{d:.12f}  error {abs(d - solucion):.1e}")
```

```text
0.571428571429  error 3.7e-02
0.607801530044  error 4.4e-04
0.608245510312  error 6.9e-08
0.608245578910  error 1.6e-15
```

El error pasa de 4·10⁻² a 4·10⁻⁴, luego a 7·10⁻⁸ y luego a 2·10⁻¹⁵, el límite de la coma flotante: en cada paso, el número de cifras correctas **se duplica**. Es la **convergencia cuadrática**: cerca de la solución, el error nuevo es proporcional al cuadrado del anterior, `e(k+1) ≈ C·e(k)²`. El porqué está en Taylor: `f(x + Δ) = f(x) + f'(x)·Δ + ½·f''(x)·Δ² + …`. Newton anula exactamente los dos primeros términos, así que lo que queda es del orden de `Δ²`.

![Gráfica de f(δ) = 3,5·sen δ − 2 entre 0 y 1,2 rad, una curva que sube desde −2 y corta el cero en δ = 0,608 rad. Desde el punto de arranque δ0 = 0, donde f vale −2, sale la recta tangente, de pendiente 3,5, que corta el eje horizontal en δ1 = 0,571. Desde el punto de la curva en δ1, donde f vale −0,107, sale una segunda tangente que corta el eje casi encima de la raíz, en δ2 = 0,6078. Las dos tangentes van en trazo discontinuo y los puntos δ0, δ1 y δ2 están marcados sobre el eje.](figures/09-newton-tangent.svg "Cada paso sustituye la curva por su tangente y salta al cero de la recta")

El precio es que necesitas la derivada, y que la convergencia cuadrática solo está garantizada **cerca** de la solución: si arrancas lejos, la tangente puede mandarte a cualquier parte.

## En varias variables: el jacobiano

El flujo de cargas tiene once incógnitas, no una. La idea es la misma: aproximar cada ecuación por su plano tangente. Si `x` es el vector de incógnitas y `f(x)` el de desajustes, Taylor en varias variables dice:

`f(x + Δx) ≈ f(x) + J(x)·Δx`

donde `J` es el **jacobiano**, la matriz de derivadas parciales: la fila `i`, columna `k` es `∂fi/∂xk`, cuánto cambia la ecuación `i` cuando mueves solo la incógnita `k`. Pedir que el desajuste se anule en el punto nuevo da un sistema **lineal**:

`J·Δx = −f(x)`

Cada iteración de Newton-Raphson es, por tanto, resolver un sistema lineal: el trabajo del capítulo 4. Aquí basta la eliminación de Gauss con pivotaje parcial (en cada columna se usa como pivote el elemento de mayor módulo, para no dividir por números pequeños):

```python
def resolver(A, b):
    """Resuelve A·x = b por eliminación de Gauss con pivotaje parcial."""
    n = len(b)
    M = [fila[:] + [b[i]] for i, fila in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        for r in range(c + 1, n):
            factor = M[r][c] / M[c][c]
            if factor:
                for k in range(c, n + 1):
                    M[r][k] -= factor * M[c][k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (M[r][n] - sum(M[r][k] * x[k] for k in range(r + 1, n))) / M[r][r]
    return x

```

El `if factor:` salta las filas que no hay que tocar: la versión más modesta de las técnicas de matrices dispersas del capítulo 4.

## El jacobiano del flujo de cargas en coordenadas polares

En coordenadas polares, las incógnitas son los ángulos de todos los nudos salvo el de referencia (seis: N1 a N5 y G3) y los módulos de los nudos PQ (cinco: N1 a N5). Las ecuaciones, una de potencia activa por cada ángulo desconocido y una de reactiva por cada módulo desconocido. El nudo PV no tiene ecuación de reactiva porque su `Q` no está fijada: sale del resultado, como la `P` y la `Q` del nudo de referencia.

El jacobiano se parte en cuatro bloques, que se suelen llamar H, N, M y L:

| | ∂/∂θ | ∂/∂V |
|---|---|---|
| ΔP | H = ∂P/∂θ | N = ∂P/∂V |
| ΔQ | M = ∂Q/∂θ | L = ∂Q/∂V |

Derivar las ecuaciones de potencia es mecánico. Fuera de la diagonal (`i ≠ k`) cada término depende solo de un par de nudos:

- `∂Pi/∂θk = Vi·Vk·(Gik·sin θik − Bik·cos θik)`
- `∂Pi/∂Vk = Vi·(Gik·cos θik + Bik·sin θik)`
- `∂Qi/∂θk = −Vi·Vk·(Gik·cos θik + Bik·sin θik)`
- `∂Qi/∂Vk = Vi·(Gik·sin θik − Bik·cos θik)`

En la diagonal, el ángulo y el módulo del propio nudo aparecen en todos los términos de su suma, y las derivadas se escriben con las potencias ya calculadas, que es lo que las hace baratas:

- `∂Pi/∂θi = −Qi − Bii·Vi²` y `∂Pi/∂Vi = Pi/Vi + Gii·Vi`
- `∂Qi/∂θi = Pi − Gii·Vi²` y `∂Qi/∂Vi = Qi/Vi − Bii·Vi`

```python
def jacobiano(Y, V, th, P, Q, ang, mod):
    """Jacobiano en polares: filas ΔP de `ang` y ΔQ de `mod`; columnas θ de `ang` y V de `mod`."""
    def terminos(i, k):
        g, b, a = Y[i][k].real, Y[i][k].imag, th[i] - th[k]
        return g * math.cos(a) + b * math.sin(a), g * math.sin(a) - b * math.cos(a)

    def fila(i, activa):
        out = []
        for k in ang:
            c, s = terminos(i, k)
            if i == k:
                out.append(-Q[i] - Y[i][i].imag * V[i] ** 2 if activa else P[i] - Y[i][i].real * V[i] ** 2)
            else:
                out.append(V[i] * V[k] * s if activa else -V[i] * V[k] * c)
        for k in mod:
            c, s = terminos(i, k)
            if i == k:
                out.append(P[i] / V[i] + Y[i][i].real * V[i] if activa else Q[i] / V[i] - Y[i][i].imag * V[i])
            else:
                out.append(V[i] * c if activa else V[i] * s)
        return out

    return [fila(i, True) for i in ang] + [fila(i, False) for i in mod]
```

Un jacobiano con un signo mal no siempre impide converger: lo hace más despacio, y el error pasa desapercibido. Se caza comparándolo con derivadas numéricas: mover cada incógnita un poco y ver cuánto cambian las potencias.

```python
ANG = [i for i, k in enumerate(NUDOS) if TIPO.get(k) != "slack"]
MOD = [i for i, k in enumerate(NUDOS) if k not in TIPO]
V1 = [1.02, 0.97, 1.0, 0.97, 0.97, 1.05, 1.04]                 # un punto cualquiera
th1 = [-0.07, -0.17, -0.13, -0.17, -0.18, 0.0, -0.06]
P1, Q1 = potencias(Y, V1, th1)
J = jacobiano(Y, V1, th1, P1, Q1, ANG, MOD)

h, peor = 1e-7, 0.0
for col, (i, es_angulo) in enumerate([(i, True) for i in ANG] + [(i, False) for i in MOD]):
    V2, th2 = V1[:], th1[:]
    if es_angulo:
        th2[i] += h
    else:
        V2[i] += h
    P2, Q2 = potencias(Y, V2, th2)
    numerica = [(P2[r] - P1[r]) / h for r in ANG] + [(Q2[r] - Q1[r]) / h for r in MOD]
    peor = max(peor, max(abs(a - b[col]) for a, b in zip(numerica, J)))
print(len(J), len(J[0]), peor < 1e-5)  # => 11 11 True
```

Coincide con las derivadas numéricas. Y `∂Pi/∂θk` solo es distinta de cero si los nudos `i` y `k` están unidos por una rama: el jacobiano tiene la estructura dispersa de la matriz de admitancias, repetida en cuatro bloques.

![Mapa de la estructura del jacobiano de la red de referencia: una cuadrícula de 11 por 11 casillas dividida en cuatro bloques. Las seis primeras filas son las ecuaciones de potencia activa de N1, N2, N3, N4, N5 y G3, y las cinco últimas, las de reactiva de N1 a N5. Las seis primeras columnas son los ángulos de N1 a N5 y G3, y las cinco últimas, los módulos de N1 a N5. Los bloques se rotulan H (activa frente a ángulos), N (activa frente a módulos), M (reactiva frente a ángulos) y L (reactiva frente a módulos). Las casillas distintas de cero están rellenas: la diagonal de cada bloque y las parejas de nudos unidos por una línea o un transformador (N1 con N2 y N3; N2 con N4; N3 con N4, N5 y G3; N4 con N5). De las 121 casillas, 73 son distintas de cero; en una red de diez mil nudos, la proporción de ceros pasa del 99,9 %.](figures/09-jacobian-pattern.svg "Cada casilla rellena es una pareja de nudos unidos por una rama, o el propio nudo")

## El algoritmo completo

Con las tres piezas, Newton-Raphson ocupa una docena de líneas: calcula las potencias, forma el vector de desajustes, para si es lo bastante pequeño, y si no resuelve `J·Δx = Δf` y suma la corrección. El signo: como el desajuste es `especificada − calculada`, el sistema queda `J·Δx = desajuste` sin el menos.

```python
def newton_raphson(Y, tipo=TIPO, p_esp=P_ESP, q_esp=Q_ESP, v_esp=V_ESP,
                   v0=1.0, tol=1e-8, max_iter=20):
    n = len(NUDOS)
    V, th = [v_esp.get(k, v0) for k in NUDOS], [0.0] * n
    ang = [i for i, k in enumerate(NUDOS) if tipo.get(k) != "slack"]
    mod = [i for i, k in enumerate(NUDOS) if k not in tipo]
    traza = []
    for it in range(max_iter):
        P, Q = potencias(Y, V, th)
        f = ([p_esp.get(NUDOS[i], 0.0) - P[i] for i in ang]
             + [q_esp.get(NUDOS[i], 0.0) - Q[i] for i in mod])
        traza.append(max(abs(x) for x in f))
        if traza[-1] < tol:
            return V, th, it, traza
        dx = resolver(jacobiano(Y, V, th, P, Q, ang, mod), f)
        for j, i in enumerate(ang):
            th[i] += dx[j]
        for j, i in enumerate(mod):
            V[i] += dx[len(ang) + j]
    raise RuntimeError(f"Newton-Raphson no converge en {max_iter} iteraciones")


V, th, it, traza_nr = newton_raphson(Y)
print(it)  # => 4
for k, v, t in zip(NUDOS, V, th):
    print(f"{k}  {v:.4f} p.u.  {math.degrees(t):8.3f}°")
```

```text
N1  1.0225 p.u.    -3.904°
N2  0.9696 p.u.    -9.677°
N3  1.0011 p.u.    -7.228°
N4  0.9736 p.u.    -9.978°
N5  0.9728 p.u.   -10.126°
G1  1.0500 p.u.     0.000°
G3  1.0400 p.u.    -3.320°
```

Cuatro iteraciones frente a 168. Las tensiones son las de pandapower del capítulo 8 hasta la última cifra que se imprime. Lo que no estaba fijado sale ahora de las ecuaciones: la potencia del nudo de referencia y la reactiva del nudo PV.

```python
P, Q = potencias(Y, V, th)
print(round(P[5] * BASE, 2), round(Q[5] * BASE, 2), round(Q[6] * BASE, 2))  # => 307.78 122.88 85.57
print(round(sum(P) * BASE, 2))  # => 7.78
```

G1 genera 307,78 MW y 122,88 Mvar; G3, sus 150 MW y 85,57 Mvar. La suma de todas las inyecciones activas son las pérdidas: 7,78 MW, un 1,7 % del consumo. Las paga el nudo de referencia, el único cuya potencia no estaba fijada (el capítulo 27 vuelve a esto).

## La convergencia cuadrática, medida

La traza de Newton-Raphson enseña el desajuste máximo en cada iteración:

```python
for e in traza_nr:
    print(f"{e:.1e}")
cocientes = [traza_nr[k + 1] / traza_nr[k] ** 2 for k in range(3)]
print(all(0.02 < c < 0.1 for c in cocientes))  # => True
```

```text
2.2e+00
3.1e-01
3.0e-03
5.4e-07
5.8e-14
```

De 0,31 a 0,003, de ahí a 5·10⁻⁷ y luego a 6·10⁻¹⁴, que ya es el ruido de la aritmética de coma flotante. El cociente `e(k+1)/e(k)²` se mantiene entre 0,03 y 0,07: eso es la convergencia cuadrática, medida. Gauss-Seidel, en cambio, reduce el error en un **factor constante** por iteración, que es la convergencia lineal: una recta en escala logarítmica.

```python
factor = (traza_gs[150] / traza_gs[100]) ** (1 / 50)
print(round(factor, 3))  # => 0.895
```

Cada vuelta de Gauss-Seidel deja el 89,5 % del error de la anterior. Para ganar seis cifras hacen falta `log(10⁻⁶)/log(0,895) ≈ 125` vueltas; a Newton le bastan dos.

![Gráfica del desajuste máximo, en p.u. y en escala logarítmica de 10 a 10⁻¹⁴, frente al número de iteración, de 0 a 170. Gauss-Seidel sin aceleración baja en una recta inclinada y llega a 10⁻⁸ en la iteración 168; con factor de aceleración 1,6, la recta es más empinada y llega en la 42. Newton-Raphson cae casi en vertical: 2,2, 0,31, 0,003, 5·10⁻⁷ y 6·10⁻¹⁴ en las iteraciones 0 a 4. Una línea discontinua marca la tolerancia de 10⁻⁸ p.u.](figures/09-convergence.svg "Lineal frente a cuadrática: una recta en escala logarítmica frente a una caída en picado")

Las iteraciones no cuestan lo mismo: la de Newton construye el jacobiano y resuelve un sistema lineal. En una red de decenas de miles de nudos lo deciden las matrices dispersas: bien ordenado, el jacobiano disperso se factoriza (LU, capítulo 4) en un tiempo casi proporcional al número de nudos, y las iteraciones de Newton no crecen con la red. Esa combinación, publicada por Tinney y Hart en 1967, convirtió a Newton-Raphson en el estándar de la industria.

Dos consecuencias para cuando revises un estudio o un script (el segundo ejercicio añade una tercera: el arranque importa):

- **La tolerancia va en potencia.** 10⁻⁸ p.u. en una base de 100 MVA es 1 W. pandapower usa por defecto `tolerance_mva=1e-8`, en MVA. Un script que para con un desajuste de 10⁻³ p.u. deja errores de 100 kW por nudo, que en un estudio de pérdidas no son despreciables.
- **Si Newton tarda más de seis u ocho iteraciones, algo pasa.** O el punto de funcionamiento está cerca del límite de carga de la red (el jacobiano se acerca a ser singular, capítulo 11), o los datos tienen un error, o el jacobiano está mal. Un Newton correcto sobre una red sana converge en 3 a 6 iteraciones.

## Límites de reactiva: de PV a PQ

Un nudo PV sostiene su tensión porque su generador entrega la reactiva que haga falta, pero la curva de capacidad (capítulo 7) la limita. Para G3 tomo como límite la reactiva de su punto nominal, `S·sin φ` con cos φ = 0,85: 131,7 Mvar (conservador: con 150 MW, por debajo de sus 212,5 MW nominales, la curva real deja algo más). En el caso base da 85,6 Mvar. Sube todas las cargas un 40 % (G1, el nudo de referencia, cubre la activa que falta):

```python
P_ALTA = {k: (v if k == "G3" else 1.4 * v) for k, v in P_ESP.items()}
Q_ALTA = {k: 1.4 * v for k, v in Q_ESP.items()}
V, th, it, _ = newton_raphson(Y, p_esp=P_ALTA, q_esp=Q_ALTA)
P, Q = potencias(Y, V, th)
print(round(Q[6] * BASE, 1), round(V[1], 4))  # => 161.5 0.9147
```

Para sostener 1,04 p.u., G3 tendría que dar 161,5 Mvar, 30 más de los que puede. El resultado no es un punto de funcionamiento posible. La forma estándar de tratarlo:

1. Resuelve con todos los generadores como nudos PV.
2. Si un generador pasa de su límite, conviértelo en nudo PQ con la reactiva clavada en el límite: su tensión pasa a ser una incógnita más.
3. Vuelve a resolver, y repite hasta que ningún generador PV se salga.

Las implementaciones completas añaden un paso 4: si un nudo que pasó a PQ acaba con la tensión **por encima** de su consigna, el regulador de tensión del generador volvería a mandar y el nudo vuelve a PV. Aquí no hace falta, porque al clavar la reactiva la tensión de G3 solo puede bajar.

```python
def con_limites(Y, q_max, p_esp, q_esp):
    tipo, q_esp = dict(TIPO), dict(q_esp)
    while True:
        V, th, it, _ = newton_raphson(Y, tipo, p_esp, q_esp)
        P, Q = potencias(Y, V, th)
        pasados = [k for k in q_max if tipo.get(k) == "PV" and Q[NUDOS.index(k)] > q_max[k]]
        if not pasados:
            return V, th, tipo
        for k in pasados:
            del tipo[k]                          # deja de ser PV...
            q_esp[k] = q_max[k]                  # ...y da toda la reactiva que puede


Q_MAX_G3 = 2.5 * math.sin(math.acos(0.85))       # 131,7 Mvar en p.u.
V, th, tipo = con_limites(Y, {"G3": Q_MAX_G3}, P_ALTA, Q_ALTA)
P, Q = potencias(Y, V, th)
print(tipo)  # => {'G1': 'slack'}
print(round(V[6], 4), round(V[1], 4), round(Q[5] * BASE, 1))  # => 1.0056 0.8981 276.5
```

G3 pasa a nudo PQ, su tensión cae de 1,04 a 1,006 p.u. y N2 baja de 0,915 a 0,898. La reactiva que G3 no puede dar la pone G1 (276,5 Mvar), desde más lejos y con más caída por el camino: el principio de la cadena que lleva al colapso de tensión (capítulo 23).

Un estudio que olvida los límites de los generadores es optimista justo cuando la red va más cargada. (G1 también pasa de los 263 Mvar de su punto nominal, pero en el modelo es el nudo de referencia y no tiene límite: representa a todo lo que hay detrás.)

## Contraste con pandapower

pandapower resuelve el flujo de cargas con el Newton-Raphson de PYPOWER (la traducción a Python de MATPOWER), con el jacobiano disperso en el formato de SciPy. Con la red de referencia del capítulo 1:

```python
import warnings
warnings.filterwarnings("ignore")
import pandapower as pp


def red_referencia():
    net = pp.create_empty_network(sn_mva=100, f_hz=50)
    n = [pp.create_bus(net, 220, name=f"N{i}") for i in range(1, 6)]
    g1 = pp.create_bus(net, 20, name="G1")
    g3 = pp.create_bus(net, 20, name="G3")
    linea = dict(r_ohm_per_km=0.06, x_ohm_per_km=0.40, c_nf_per_km=9.0, max_i_ka=1.0,
                 r0_ohm_per_km=0.18, x0_ohm_per_km=1.20, c0_nf_per_km=5.0)
    for i, j, km in [(1, 2, 60), (1, 3, 80), (2, 4, 50), (3, 4, 40), (3, 5, 70), (4, 5, 30)]:
        pp.create_line_from_parameters(net, n[i - 1], n[j - 1], km, **linea, name=f"L{i}{j}")
    for lado_bt, lado_at, s in [(g1, n[0], 500), (g3, n[2], 250)]:
        pp.create_transformer_from_parameters(
            net, lado_at, lado_bt, sn_mva=s, vn_hv_kv=220, vn_lv_kv=20, vk_percent=12, vkr_percent=0.3,
            pfe_kw=0, i0_percent=0, shift_degree=0, vector_group="YNd", vk0_percent=12, vkr0_percent=0.3,
            mag0_percent=100, mag0_rx=0, si0_hv_partial=0.9)
    pp.create_gen(net, g1, p_mw=0, vm_pu=1.05, slack=True, sn_mva=500, vn_kv=20, xdss_pu=0.20,
                  rdss_ohm=0.011, cos_phi=0.85, name="G1")
    pp.create_gen(net, g3, p_mw=150, vm_pu=1.04, sn_mva=250, vn_kv=20, xdss_pu=0.20,
                  rdss_ohm=0.022, cos_phi=0.85, name="G3")
    for k, p, q in [(2, 200, 80), (4, 150, 50), (5, 100, 40)]:
        pp.create_load(net, n[k - 1], p_mw=p, q_mvar=q, name=f"C{k}")
    return net


net = red_referencia()
pp.runpp(net, numba=False, init="flat")
V, th, it, _ = newton_raphson(Y)
print(net._ppc["iterations"])  # => 4
print(max(abs(a - b) for a, b in zip(V, net.res_bus.vm_pu)) < 1e-9)  # => True
print(max(abs(math.degrees(a) - b) for a, b in zip(th, net.res_bus.va_degree)) < 1e-7)  # => True
```

Mismas iteraciones desde el arranque plano y las mismas tensiones hasta la novena cifra. Los `bus` de pandapower se numeran en el orden en que se crean, aquí el de `NUDOS`; con una red leída de un fichero no tiene por qué ser así, y comparar por posición sin comprobarlo es un error clásico. Sin `init="flat"`, pandapower arranca de los ángulos de un flujo en continua (según su documentación, `init="auto"` elige `"dc"` por encima de 70 kV); el capítulo 10 explica ese flujo.

pandapower también tiene Gauss-Seidel, y cuenta las mismas iteraciones que el nuestro:

```python
net = red_referencia()
pp.runpp(net, numba=False, algorithm="gs", init="flat")
print(net._ppc["iterations"], round(net.res_bus.vm_pu[1], 4))  # => 168 0.9696
```

Y los límites de reactiva se activan con `enforce_q_lims=True`, que según su documentación hace lo mismo que `con_limites`: si un generador se sale, repite el flujo con él como nudo PQ.

```python
net = red_referencia()
net.load["scaling"] = 1.4
net.gen["max_q_mvar"] = [1000.0, Q_MAX_G3 * BASE]          # G1 es la referencia: sin límite
net.gen["min_q_mvar"] = [-200.0, -100.0]
pp.runpp(net, numba=False, enforce_q_lims=True)
V, th, tipo = con_limites(Y, {"G3": Q_MAX_G3}, P_ALTA, Q_ALTA)
print(round(net.res_gen.q_mvar[1], 1), round(net.res_gen.vm_pu[1], 4))  # => 131.7 1.0056
print(max(abs(a - b) for a, b in zip(V, net.res_bus.vm_pu)) < 1e-9)  # => True
```

## Con el ordenador

Carga la red cada vez más (todas las cargas por el mismo factor, G3 fijo en 150 MW, sin límites de reactiva) y cuenta las iteraciones de los dos métodos. Antes de ejecutarlo, apuesta cuál nota más la carga.

```python
def escalado(s):
    p = {k: (v if k == "G3" else s * v) for k, v in P_ESP.items()}
    return p, {k: s * v for k, v in Q_ESP.items()}


iter_nr, iter_gs = [], []
for s in (0.5, 1.0, 1.4, 1.8, 2.0):
    p, q = escalado(s)
    iter_nr.append(newton_raphson(Y, p_esp=p, q_esp=q)[2])
    iter_gs.append(gauss_seidel(Y, p_esp=p, q_esp=q, max_iter=5000)[1])
print(iter_nr)  # => [4, 4, 4, 5, 6]
print(iter_gs)  # => [148, 168, 186, 230, 300]
```

Newton-Raphson apenas lo nota; Gauss-Seidel pasa de 148 a 300. Con un factor de 2,2 no converge ninguno, porque **no hay solución**: la red no puede llevar 990 MW a esos nudos (el capítulo 11 dibuja la «nariz» de la curva PV que lo explica). Cerca de ese límite el jacobiano se vuelve casi singular, y el paso de 4 a 6 iteraciones ya es el aviso.

| Factor de carga | 0,5 | 1,0 | 1,4 | 1,8 | 2,0 | 2,2 |
|---|---|---|---|---|---|---|
| Newton-Raphson | 4 | 4 | 4 | 5 | 6 | no converge |
| Gauss-Seidel | 148 | 168 | 186 | 230 | 300 | no converge |
| Tensión de N2 (p.u.) | 1,019 | 0,970 | 0,915 | 0,833 | 0,768 | — |

## Avería

Un compañero te pasa los resultados de un script de flujo de cargas para la red de referencia, generado con ayuda de una IA, y te pide que los revises antes de meterlos en un informe. Converge en cuatro iteraciones y da estas tensiones: N1 1,068; N2 1,088; N3 1,074; N4 1,087; N5 1,088 p.u. G1 genera 306,8 MW y **absorbe** 76,0 Mvar; G3 absorbe 73,2 Mvar. Las potencias activas de las cargas y la potencia del nudo de referencia parecen correctas. ¿Qué está mal?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Las tensiones de los nudos de carga están **por encima** de las de los generadores, y los generadores absorben reactiva. En una red que alimenta cargas inductivas, la reactiva viaja de los generadores a las cargas y la tensión baja por el camino; aquí pasa lo contrario: las cargas se comportan como si **generasen** reactiva. La activa sale bien, así que el problema está solo en la reactiva de las cargas.

Es el signo. El script metió las cargas como `Q_ESP = {"N2": 0.8, "N4": 0.5, "N5": 0.4}`: 80, 50 y 40 Mvar **inyectados**, como tres condensadores. Con ese dato, nuestro `newton_raphson` reproduce el informe (N2 a 1,0883 p.u., G1 a −76,0 Mvar). Hay dos convenios: las cargas se dan en **convenio de consumidor** (positivo lo que consumen; así las pide `create_load` de pandapower) y las ecuaciones nodales usan el de **generador** (positivo lo que se inyecta). El script convirtió la activa y olvidó la reactiva. El balance de reactiva lo habría cazado: si las dos máquinas absorben reactiva y las cargas son inductivas, no cuadra.
</details>

## Resumen

- **Gauss-Seidel** despeja la tensión de cada nudo y repite con los valores más recientes; los nudos PV calculan su `Q` antes y devuelven el módulo a la consigna. Converge **linealmente**: 168 iteraciones en la red de referencia (42 con aceleración 1,6).
- **Newton-Raphson** resuelve `J·Δx = desajuste` en cada iteración. Converge **cuadráticamente** (las cifras correctas se duplican): 4 iteraciones, las mismas que pandapower.
- El **jacobiano en polares** tiene cuatro bloques (∂P/∂θ, ∂P/∂V, ∂Q/∂θ, ∂Q/∂V); fuera de la diagonal solo hay términos entre nudos unidos por una rama, así que es tan disperso como la matriz de admitancias. Compruébalo siempre contra derivadas numéricas.
- Que Newton tarde más de seis u ocho iteraciones es una señal: datos erróneos, un jacobiano mal programado o una red cerca de su límite de carga.
- Los **límites de reactiva** convierten un nudo PV en PQ con la reactiva en el límite; ignorarlos da resultados optimistas en los casos más cargados.
- La tolerancia es una potencia: 10⁻⁸ p.u. de 100 MVA es 1 W.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el nudo PV no tiene ecuación de reactiva en el jacobiano, ni el de referencia ninguna? ¿Qué tamaño tiene el jacobiano de una red con 1000 nudos, 150 de ellos PV y uno de referencia?</summary>

Las filas del jacobiano son las ecuaciones que hay que cumplir, y solo hay ecuación donde el dato está fijado. En un nudo PV está fijada la activa (hay ecuación de P) pero no la reactiva: el generador dará la que haga falta para sostener la tensión. Su `Q` es un resultado, que se calcula después con las tensiones ya resueltas, como hicimos con G3. Y su módulo de tensión es un dato, así que tampoco hay columna de V para él. El nudo de referencia tiene fijados el módulo y el ángulo y ninguna de sus dos potencias: no tiene ni filas ni columnas.

Con 1000 nudos: 999 ángulos desconocidos y 1000 − 150 − 1 = 849 módulos. El jacobiano es de 1848 × 1848, unos 3,4 millones de casillas; con tres vecinos por nudo de media, hay del orden de 15.000 distintas de cero: más del 99,5 % son ceros.
</details>

<details class="ej" markdown="1">
<summary>2. Arranca Newton-Raphson con todas las tensiones PQ a 0,6 p.u. y después a 0,4 p.u. (parámetro `v0`). ¿Qué pasa? ¿Por qué el arranque plano funciona tan bien?</summary>

```python
for v0 in (0.6, 0.4):
    try:
        V, th, it, _ = newton_raphson(Y, v0=v0)
        print(v0, it, round(V[1], 4))
    except RuntimeError as e:
        print(v0, e)
```

```text
0.6 7 0.9696
0.4 Newton-Raphson no converge en 20 iteraciones
```

Desde 0,6 p.u. converge a la misma solución, pero tarda 7 iteraciones en vez de 4: las primeras sirven para acercarse a la zona donde la aproximación lineal es buena, y solo entonces aparece la convergencia cuadrática. Desde 0,4 p.u. no converge: en las primeras iteraciones las correcciones son enormes, algunas tensiones se vuelven negativas (un módulo negativo es un ángulo girado 180°) y el método se pierde.

El arranque plano funciona porque una red bien operada **está** cerca del plano: tensiones entre 0,9 y 1,1 p.u. y diferencias de ángulo de unos pocos grados por línea. Por eso las herramientas profesionales ofrecen además arrancar desde la solución anterior (en pandapower, `init="results"`), que en un estudio de series temporales, hora a hora, deja cada flujo a una o dos iteraciones.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te genera un flujo de cargas «optimizado» que calcula el jacobiano solo en la primera iteración y lo reutiliza en todas las demás. Dice que converge «igual de bien» y que ahorra tiempo. Mídelo en la red de referencia. ¿Cuándo tiene sentido esa idea?</summary>

Basta con cambiar una línea de `newton_raphson` para que guarde el primer jacobiano:

```python
def newton_cuerda(Y, tol=1e-8, max_iter=200):
    V, th = [V_ESP.get(k, 1.0) for k in NUDOS], [0.0] * len(NUDOS)
    J = None
    for it in range(max_iter):
        P, Q = potencias(Y, V, th)
        f = ([P_ESP.get(NUDOS[i], 0.0) - P[i] for i in ANG]
             + [Q_ESP.get(NUDOS[i], 0.0) - Q[i] for i in MOD])
        if max(abs(x) for x in f) < tol:
            return it
        J = J or jacobiano(Y, V, th, P, Q, ANG, MOD)    # solo la primera vez
        dx = resolver(J, f)
        for j, i in enumerate(ANG):
            th[i] += dx[j]
        for j, i in enumerate(MOD):
            V[i] += dx[len(ANG) + j]


print(newton_cuerda(Y))  # => 12
```

Converge, pero en 12 iteraciones en lugar de 4, y la convergencia pasa a ser lineal: el jacobiano del arranque plano es una aproximación cada vez peor a medida que las tensiones se alejan de 1 p.u. «Igual de bien» es falso; «suficientemente bien» puede ser cierto. Es el **método de la cuerda**, y la idea tiene sentido cuando factorizar el jacobiano cuesta mucho más que evaluar las potencias, porque cada iteración extra reutiliza la factorización LU ya hecha. El desacoplado rápido del capítulo 10 lleva esa idea hasta el final, con unas matrices constantes elegidas con cuidado. La forma de evaluar la afirmación de la IA es la misma que has usado en todo el capítulo: medir las iteraciones y el desajuste, no fiarse del adjetivo.
</details>
