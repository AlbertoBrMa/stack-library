# Estabilidad transitoria con varias máquinas

En el capítulo 20 la red era un nudo infinito y todo cabía en una curva potencia-ángulo. Una red de verdad tiene muchas máquinas, ninguna infinita, y cuando una falta golpea a una de ellas todas se mueven a la vez: unas aceleran más que otras, la potencia se redistribuye por la red y lo que importa ya no es el ángulo de cada máquina respecto a una referencia fija, sino los ángulos de unas respecto a otras. Ya no hay áreas que dibujar; lo que queda es el método del capítulo 20 con más ecuaciones: un flujo de cargas para el punto de partida, una red reducida a los nudos internos de los generadores y una integración numérica.

Este capítulo lo hace con el caso de prueba más usado del mundo para estabilidad transitoria: la **red de nueve nudos y tres máquinas del WSCC** (el antiguo consejo de coordinación de la red del oeste de Estados Unidos), que Anderson y Fouad publicaron en *Power System Control and Stability* y que aparece como `case9` en MATPOWER y en pandapower. Su ventaja es que los resultados intermedios están publicados: vas a poder comprobar cada paso contra ellos, y en uno vas a encontrar una diferencia que merece la pena entender. Al terminar sabrás construir el modelo clásico multimáquina, reducir la red con la eliminación de Kron, simular una falta despejada abriendo una línea y buscar su tiempo crítico. El capítulo 24 lo convierte en un simulador completo.

## La red de nueve nudos

La red tiene tres generadores, cada uno con su transformador elevador, una malla de seis líneas y tres cargas. Es pequeña, pero no trivial: cada generador ve a los otros a través de caminos distintos y las cargas están repartidas.

![Esquema unifilar de la red de nueve nudos del WSCC. Arriba, la barra 7 a la izquierda, la barra 8 en el centro, más alta, y la barra 9 a la derecha. El generador G2, de 192 MVA, cuelga de la barra 2, que se une a la barra 7 por el transformador T2; el generador G3, de 128 MVA, cuelga de la barra 3, unida a la barra 9 por T3. Las líneas 7-8 y 8-9 unen las barras de arriba, y la carga C, de 100 MW y 35 Mvar, sale de la barra 8. Hacia abajo, la línea 5-7 baja de la barra 7 a la barra 5, que tiene la carga A, de 125 MW y 50 Mvar, y la línea 6-9 baja de la barra 9 a la barra 6, con la carga B, de 90 MW y 30 Mvar. Las líneas 4-5 y 4-6 unen las barras 5 y 6 con la barra 4, abajo en el centro, de la que cuelga el transformador T1, la barra 1 y el generador G1, de 247,5 MVA. Un rayo marca la falta trifásica en la línea 5-7, junto al nudo 7, y los interruptores de los dos extremos de esa línea son los que la despejan.](figures/21-nine-bus-oneline.svg "La red de nueve nudos del WSCC, con la numeración de Anderson y Fouad y la falta del caso de estudio")

Los datos, en por unidad sobre 100 MVA (Anderson y Fouad trabajan a 60 Hz, porque es una red americana, y este capítulo también; lo que cambia con 50 Hz es solo `ωs`):

| Elemento | R | X | B total |
|---|---|---|---|
| Transformadores 1-4, 2-7, 3-9 | 0 | 0,0576; 0,0625; 0,0586 | 0 |
| Línea 4-5 | 0,0100 | 0,0850 | 0,176 |
| Línea 4-6 | 0,0170 | 0,0920 | 0,158 |
| Línea 5-7 | 0,0320 | 0,1610 | 0,306 |
| Línea 6-9 | 0,0390 | 0,1700 | 0,358 |
| Línea 7-8 | 0,0085 | 0,0720 | 0,149 |
| Línea 8-9 | 0,0119 | 0,1008 | 0,209 |

| Generador | Potencia nominal | Consigna del flujo | `H` (s, base 100 MVA) | `X'd` (p.u., base 100 MVA) |
|---|---|---|---|---|
| G1 | 247,5 MVA | nudo de referencia, 1,04 p.u. | 23,64 | 0,0608 |
| G2 | 192 MVA | PV: 163 MW, 1,025 p.u. | 6,40 | 0,1198 |
| G3 | 128 MVA | PV: 85 MW, 1,025 p.u. | 3,01 | 0,1813 |

Las cargas son A en el nudo 5 (125 MW + 50 Mvar), B en el 6 (90 + 30) y C en el 8 (100 + 35). Los datos dinámicos (`H` y `X'd`, ya en base de 100 MVA: recuerda el cambio de base del capítulo 20) son los del modelo clásico de Anderson y Fouad, que reproduce, con todas sus condiciones iniciales y matrices, el documento público de Wang, Liu y Sun «Power System Differential-Algebraic Equations» (arXiv:1512.05185, 2015). Contra esas tablas se comprueba todo lo que sigue.

### Dos numeraciones para la misma red

Antes de tocar pandapower, una trampa. `pandapower.networks.case9()` es la misma red, pero viene de MATPOWER, que **numera los nudos de otra forma**: allí las cargas están en los nudos 5, 7 y 9, y no existe ninguna línea 5-7. La correspondencia (nudo de Anderson y Fouad → nudo de MATPOWER) se obtiene comparando las líneas una a una:

```python
import cmath
import math
import warnings

warnings.filterwarnings("ignore")
import pandapower as pp
import pandapower.networks as pn

LINEAS = [  # (i, j, R, X, B total), numeración de Anderson y Fouad
    (4, 5, 0.010, 0.085, 0.176), (4, 6, 0.017, 0.092, 0.158), (5, 7, 0.032, 0.161, 0.306),
    (6, 9, 0.039, 0.170, 0.358), (7, 8, 0.0085, 0.072, 0.149), (8, 9, 0.0119, 0.1008, 0.209),
]
TRAFOS = [(1, 4, 0.0576), (2, 7, 0.0625), (3, 9, 0.0586)]
CARGAS = {5: 1.25 + 0.50j, 6: 0.90 + 0.30j, 8: 1.00 + 0.35j}
H = [23.64, 6.40, 3.01]
XD = [0.0608, 0.1198, 0.1813]
F0 = 60.0
WS = 2 * math.pi * F0
A_MATPOWER = {1: 1, 2: 2, 3: 3, 4: 4, 5: 9, 6: 5, 7: 8, 8: 7, 9: 6}

net = pn.case9()
zb = 345.0**2 / net.sn_mva
ok = True
for i, j, r, x, b in LINEAS:
    a, c = A_MATPOWER[i] - 1, A_MATPOWER[j] - 1
    fila = net.line[((net.line.from_bus == a) & (net.line.to_bus == c))
                    | ((net.line.from_bus == c) & (net.line.to_bus == a))].iloc[0]
    b_pp = 2 * math.pi * net.f_hz * fila.c_nf_per_km * 1e-9 * zb
    ok &= (abs(fila.r_ohm_per_km / zb - r) < 1e-6 and abs(fila.x_ohm_per_km / zb - x) < 1e-6
           and abs(b_pp - b) < 1e-3)
print(ok, net.f_hz, sorted(net.load.bus + 1))  # => True 60 [5, 7, 9]
```

Las seis líneas coinciden (en `case9` todo está a 345 kV con un kilómetro de largo, y los transformadores son líneas sin resistencia). Pero la «falta en el nudo 7 despejada abriendo la línea 5-7» del caso de Anderson y Fouad es, en la numeración de MATPOWER, la falta en el nudo 8 despejada abriendo la línea 8-9. Quien copie el enunciado del libro sobre `case9` sin traducirlo simulará otro caso, y la avería del capítulo va de eso. En el texto se usa siempre la numeración de Anderson y Fouad.

## Del flujo de cargas al modelo clásico

El punto de partida es un flujo de cargas. El capítulo 12 programó uno completo; aquí se usa pandapower, con las consignas de tensión de Anderson y Fouad (`case9` trae todas a 1,0 p.u.), y se lleva el resultado a la numeración del libro. Además se construye la matriz de admitancias a mano (capítulo 4) y se comprueba contra la que pandapower usa por dentro, que es la prueba de que las dos numeraciones y los datos casan:

```python
def ybus(lineas, n=9):
    Y = [[0j] * n for _ in range(n)]
    def rama(i, j, z, b=0.0):
        y, i, j = 1 / z, i - 1, j - 1
        Y[i][i] += y + 1j * b / 2
        Y[j][j] += y + 1j * b / 2
        Y[i][j] -= y
        Y[j][i] -= y
    for i, j, r, x, b in lineas:
        rama(i, j, complex(r, x), b)
    for i, j, x in TRAFOS:
        rama(i, j, complex(0, x))
    return Y

net.ext_grid.vm_pu = 1.04
net.gen.vm_pu = 1.025
pp.runpp(net, numba=False)
Y = ybus(LINEAS)
Y_pp = net._ppc["internal"]["Ybus"].toarray()
dif = max(abs(Y[a - 1][c - 1] - Y_pp[A_MATPOWER[a] - 1, A_MATPOWER[c] - 1])
          for a in range(1, 10) for c in range(1, 10))
V = [cmath.rect(net.res_bus.vm_pu.iloc[A_MATPOWER[k] - 1],
                math.radians(net.res_bus.va_degree.iloc[A_MATPOWER[k] - 1])) for k in range(1, 10)]
print(dif < 1e-9, [round(abs(v), 4) for v in V[3:]])  # => True [1.0258, 0.9956, 1.0127, 1.0258, 1.0159, 1.0324]
```

Las matrices coinciden hasta el redondeo de la máquina, y las tensiones de los nudos 4 a 9 son las del caso publicado. Con ellas, la potencia que inyecta cada generador sale de la propia Ybus, `S = V·conj(Y·V)`, y de ahí el modelo clásico de cada máquina, como en el capítulo 20:

- `Pm` es la potencia activa que entrega antes de la falta, constante durante el transitorio.
- `E' = V + j·X'd·I`, con la corriente que sale del generador; su módulo se congela y su ángulo es el ángulo inicial del rotor.
- Las cargas pasan a **admitancias constantes**, `y = conj(S)/|V|²`, con la tensión del flujo de cargas. Es la hipótesis clásica: no es como se comportan las cargas reales (capítulo 23), pero permite reducir la red.

```python
S = [V[i] * sum(Y[i][j] * V[j] for j in range(9)).conjugate() for i in range(9)]
E = [V[g] + 1j * XD[g] * (S[g] / V[g]).conjugate() for g in range(3)]
PM = [S[g].real for g in range(3)]
for g in range(3):
    print(f"G{g + 1}", round(abs(E[g]), 4), round(math.degrees(cmath.phase(E[g])), 2), round(PM[g], 4))
```

```text
G1 1.0566 2.27 0.7164
G2 1.0502 19.73 1.63
G3 1.017 13.17 0.85
```

Las tablas publicadas dan `E'` = 1,0566, 1,0502 y 1,0170 y `Pm` = 0,7164, 1,63 y 0,85: coinciden en las cuatro cifras. G1, el nudo de referencia, solo entrega 71,6 MW: lo que falta para cuadrar el balance.

```python
print([round(abs(E[g]), 4) for g in range(3)] == [1.0566, 1.0502, 1.017], round(PM[0], 4))  # => True 0.7164
```

## La reducción de Kron

Durante el transitorio solo interesan tres tensiones: las `E'` de los generadores, que son las que mueven los rotores. Los otros nueve nudos (los de la red y los bornes de los generadores) no inyectan corriente: las cargas ya son admitancias metidas en la diagonal de la Ybus. Eso permite eliminarlos y quedarse con una matriz de 3 × 3 que relaciona directamente las corrientes de los generadores con sus `E'`.

La idea es la eliminación de Gauss del capítulo 4 aplicada a las ecuaciones `I = Y·V` con corriente nula en un nudo `k`: de su fila se despeja `Vk` y se sustituye en las demás. Cada elemento que queda se corrige así:

```text
Y'ij = Yij − Yik · Ykj / Ykk
```

y se repite con cada nudo que sobra. Es la **reducción de Kron** (en el capítulo 20 ya la usaste para pasar una estrella a un triángulo: es el mismo cálculo con un nudo). Primero se amplía la Ybus con tres nudos internos, 10, 11 y 12, unidos a los bornes 1, 2 y 3 por las `X'd`, y se suman las admitancias de las cargas:

```python
def ampliada(Y):
    Ya = [[0j] * 12 for _ in range(12)]
    for i in range(9):
        for j in range(9):
            Ya[i][j] = Y[i][j]
    for k, s in CARGAS.items():
        Ya[k - 1][k - 1] += s.conjugate() / abs(V[k - 1]) ** 2
    for g in range(3):
        y, a = 1 / (1j * XD[g]), 9 + g
        Ya[a][a] += y
        Ya[g][g] += y
        Ya[a][g] -= y
        Ya[g][a] -= y
    return Ya

def kron(Y, quedan):
    """Elimina de Y los nudos que no están en `quedan` (índices desde 0), uno a uno."""
    A = [fila[:] for fila in Y]
    for k in [i for i in range(len(Y)) if i not in quedan]:
        for i in range(len(A)):
            if i != k and A[i][k] != 0:
                f = A[i][k] / A[k][k]
                for j in range(len(A)):
                    A[i][j] -= f * A[k][j]
        for i in range(len(A)):
            A[i][k] = A[k][i] = 0
    return [[A[i][j] for j in quedan] for i in quedan]

def ver(M):
    return [f"{z.real:.4f}{z.imag:+.4f}j" for z in (M[0][0], M[0][1], M[0][2], M[1][1], M[1][2], M[2][2])]

Ya = ampliada(Y)
Y_pre = kron(Ya, [9, 10, 11])
print(ver(Y_pre))
```

```text
['0.8455-2.9883j', '0.2871+1.5129j', '0.2096+1.2256j', '0.4200-2.7239j', '0.2133+1.0879j', '0.2770-2.3681j']
```

Es la matriz reducida antes de la falta que publican Wang, Liu y Sun a partir de Anderson y Fouad, con sus cuatro decimales: `Y11` = 0,8455 − j2,9883, `Y12` = 0,2871 + j1,5129, `Y13` = 0,2096 + j1,2256, `Y22` = 0,4200 − j2,7239, `Y23` = 0,2133 + j1,0879. Es simétrica (la red no tiene transformadores desfasadores), y tiene parte real: las cargas son resistivas en buena parte, y cada máquina «ve» parte de su potencia perderse en ellas.

!!! nota "Por qué Kron y no la inversa"
    Podrías invertir la Ybus ampliada y quedarte con el bloque de 3 × 3 de la Zbus. Daría lo mismo, pero en una red de miles de nudos la inversa es una matriz llena y la Ybus es dispersa (capítulo 4). Los programas de verdad no reducen la red: resuelven `Y·V = I` con la factorización LU dispersa en cada paso de integración, que es la misma eliminación hecha de otra forma.

## Las tres redes: antes, durante y después

El caso de estudio de Anderson y Fouad es una **falta trifásica en el nudo 7, al final de la línea 5-7, despejada en cinco ciclos (0,0833 s a 60 Hz) abriendo la línea 5-7**. Como en el capítulo 20, son tres redes distintas, y cada una da su matriz reducida:

- **Durante la falta**, el nudo 7 está a tensión cero. En las ecuaciones, eso es quitar su fila y su columna antes de reducir: ya no es una incógnita.
- **Después del despeje**, la línea 5-7 ya no está: se construye la Ybus sin ella y se reduce.

```python
sin_7 = [i for i in range(12) if i != 6]
Y_fal = kron([[Ya[i][j] for j in sin_7] for i in sin_7], [8, 9, 10])
sin_57 = [l for l in LINEAS if l[:2] != (5, 7)]
Y_pos = kron(ampliada(ybus(sin_57)), [9, 10, 11])
print(ver(Y_fal))
print(ver(Y_pos))
```

```text
['0.6568-3.8160j', '0.0000+0.0000j', '0.0701+0.6306j', '0.0000-5.4855j', '0.0000+0.0000j', '0.1740-2.7959j']
['1.1386-2.2966j', '0.1290+0.7063j', '0.1824+1.0637j', '0.3744-2.0151j', '0.1921+1.2067j', '0.2691-2.3516j']
```

La matriz durante la falta coincide con la publicada (0,657 − j3,816; 0,070 + j0,631; −j5,486; 0,174 − j2,796). Se lee bien: G2 queda aislado de los demás (`Y12 = Y23 = 0`), porque su barra de alta, el nudo 7, está a tierra. Durante la falta, G2 solo «ve» un cortocircuito detrás de su `X'd` y su transformador, que no consume potencia activa: G2 entrega casi nada y acelera con toda su `Pm`.

La matriz posterior **no** coincide. La publicada es 1,181 − j2,229, 0,138 + j0,726, 0,191 + j1,079, 0,389 − j1,953, 0,199 + j1,229 y 0,273 − j2,342. Las diferencias son de un 2 % a un 5 %, demasiado para ser redondeo. Antes de dudar de los datos, merece la pena preguntarse qué otra red daría esa matriz. Quitar cualquier otra línea da diferencias mucho mayores, así que la topología es la buena. Lo que distingue la línea de una π (capítulo 6) es que tiene dos partes, la serie y las capacidades de los extremos. Prueba a quitar solo la serie:

```python
publicada = [1.181 - 2.229j, 0.138 + 0.726j, 0.191 + 1.079j, 0.389 - 1.953j, 0.199 + 1.229j, 0.273 - 2.342j]

def posterior(con_capacidad):
    Yp = ampliada(ybus(sin_57))
    if con_capacidad:
        Yp[4][4] += 0.306j / 2                 # B/2 de la línea 5-7, en el nudo 5
        Yp[6][6] += 0.306j / 2                 # y en el nudo 7
    return kron(Yp, [9, 10, 11])

def distancia(M):
    v = (M[0][0], M[0][1], M[0][2], M[1][1], M[1][2], M[2][2])
    return max(abs(a - b) for a, b in zip(v, publicada))

print(round(distancia(posterior(False)), 3), round(distancia(posterior(True)), 4))  # => 0.08 0.0006
```

Con las capacidades de la línea 5-7 todavía conectadas a sus dos nudos, la matriz coincide con la publicada al redondeo. La matriz de referencia del caso se calculó quitando la impedancia serie de la línea pero no sus capacidades en derivación. Físicamente, cuando los interruptores de los dos extremos abren, la línea entera se va, capacidades incluidas, así que la matriz correcta es la que sale del código sin el arreglo. Pero la diferencia es pequeña (0,153 p.u. de capacidad en cada extremo, el equivalente a unos 15 Mvar) y el caso de referencia se ha reproducido así en muchos trabajos, de modo que conviene saber las dos cosas: si quieres comparar tus curvas con las de la literatura, usa la publicada; si quieres el comportamiento físico, la tuya. El capítulo usa la física y dice cuánto cambian los resultados.

## El sistema de ecuaciones e integrarlo

Con las tres matrices, la potencia eléctrica de cada máquina es la de un nudo con tensión `E'i∠δi` en una red de tres nudos:

```text
Pe_i = Σj Ei·Ej·(Gij·cos(δi − δj) + Bij·sen(δi − δj))
```

(el término `j = i` da `Ei²·Gii`, la potencia que se pierde en las cargas y la red vistas desde esa máquina). Cada máquina tiene su ecuación de oscilación y todas están acopladas por `Pe`:

```text
dδi/dt = Δωi
dΔωi/dt = (ωs / 2Hi) · (Pm_i − Pe_i)
```

Son seis ecuaciones diferenciales. El integrador es el RK4 del capítulo 20, escrito para vectores:

```python
EM = [abs(e) for e in E]
D0 = [cmath.phase(e) for e in E]

def potencia(Yr, d):
    return [sum(EM[i] * EM[j] * (Yr[i][j].real * math.cos(d[i] - d[j])
                                 + Yr[i][j].imag * math.sin(d[i] - d[j])) for j in range(3))
            for i in range(3)]

def simular(tc, y_pos=Y_pos, t_fin=2.0, dt=1e-3):
    """Lista de (t, [δ1, δ2, δ3]) en radianes; la falta empieza en t = 0 y se despeja en tc."""
    def f(t, d, w):
        pe = potencia(Y_fal if t < tc else y_pos, d)
        return w, [WS / (2 * H[i]) * (PM[i] - pe[i]) for i in range(3)]
    def mas(a, b, h):
        return [x + h * y for x, y in zip(a, b)]
    t, d, w = 0.0, D0[:], [0.0] * 3
    tray = [(t, d)]
    for _ in range(round(t_fin / dt)):
        k1 = f(t, d, w)
        k2 = f(t + dt / 2, mas(d, k1[0], dt / 2), mas(w, k1[1], dt / 2))
        k3 = f(t + dt / 2, mas(d, k2[0], dt / 2), mas(w, k2[1], dt / 2))
        k4 = f(t + dt, mas(d, k3[0], dt), mas(w, k3[1], dt))
        d = [x + dt / 6 * (a + 2 * b + 2 * c + e) for x, a, b, c, e in zip(d, k1[0], k2[0], k3[0], k4[0])]
        w = [x + dt / 6 * (a + 2 * b + 2 * c + e) for x, a, b, c, e in zip(w, k1[1], k2[1], k3[1], k4[1])]
        t += dt
        tray.append((t, d))
    return tray

print([round(p, 4) for p in potencia(Y_pre, D0)])  # => [0.7164, 1.63, 0.85]
```

La última línea es la comprobación previa a cualquier simulación: con la red previa, cada `Pe` tiene que ser su `Pm`. Si no, el sistema no empieza en equilibrio y los rotores se mueven sin falta, un error que se confunde con una inestabilidad.

Ahora, el caso de estudio: cinco ciclos de falta.

```python
tray = simular(5 / 60)

def relativos(tray, i, j=0):
    return [(t, math.degrees(d[i] - d[j])) for t, d in tray]

d21, d31 = relativos(tray, 1), relativos(tray, 2)
print(round(max(a for _, a in d21), 1), round(max(a for _, a in d31), 1))  # => 85.6 60.6
```

![Gráfica de los ángulos relativos frente al tiempo, de 0 a 2 segundos, para la falta en el nudo 7 despejada en cinco ciclos. El ángulo de G2 respecto a G1 parte de unos 17 grados, sube hasta 85,6 grados hacia los 0,4 segundos, baja hasta unos 4 grados hacia 1,1 segundos y vuelve a subir. El ángulo de G3 respecto a G1 parte de unos 11 grados, sube hasta 60,6 grados algo después y también oscila. Las dos curvas oscilan juntas, sin amortiguarse, con un periodo de algo más de un segundo.](figures/21-nine-bus-angles.svg "Ángulos de G2 y G3 respecto a G1 tras la falta en el nudo 7 despejada en cinco ciclos")

G2 se separa de G1 hasta 85,6° y vuelve; G3 lo sigue, con menos amplitud, hasta 60,6°. El sistema es estable con cinco ciclos de despeje. Con la matriz posterior publicada (capacidades de la línea 5-7 dentro), los picos bajan algo:

```python
tray_pub = simular(5 / 60, y_pos=posterior(True))
print(round(max(a for _, a in relativos(tray_pub, 1)), 1), round(max(a for _, a in relativos(tray_pub, 2)), 1))  # => 81.8 57.8
```

Unos 4° menos en la primera oscilación: las capacidades que no se quitaron sostienen algo la tensión y dejan pasar un poco más de potencia de frenado.

## Ángulos relativos y centro de inercia

La gráfica muestra ángulos relativos, no absolutos, y no es por estética. Mira qué hacen los ángulos absolutos:

```python
print([round(math.degrees(d), 1) for d in tray[-1][1]])  # => [356.2, 365.4, 362.4]
```

A los dos segundos, los tres rotores han avanzado más de 350° respecto a la referencia, todos a la vez. Eso no es una pérdida de sincronismo: es que la referencia (una tensión que gira a 60 Hz exactos) ya no representa a la red. Durante la falta las máquinas entregan menos de su `Pm` y la red, en conjunto, acelera; sin reguladores de velocidad que lo corrijan (el modelo clásico no los tiene), la frecuencia del conjunto se queda algo por encima de 60 Hz y todos los ángulos absolutos crecen sin fin. Para la estabilidad, lo que cuenta es si los rotores se separan **entre sí**: por eso se mira `δ2 − δ1` y `δ3 − δ1`.

Una referencia más elegante que una máquina cualquiera es el **centro de inercia** (COI): el ángulo medio de todas las máquinas ponderado por su `H`,

```text
δCOI = Σ Hi·δi / Σ Hi
```

que se mueve como se movería un rotor equivalente de toda la red. Restando ese ángulo, la deriva común desaparece:

```python
def respecto_coi(d):
    coi = sum(h * x for h, x in zip(H, d)) / sum(H)
    return [round(math.degrees(x - coi), 1) for x in d]

print(respecto_coi(D0), respecto_coi(tray[-1][1]))  # => [-4.4, 13.1, 6.5] [-2.4, 6.9, 3.9]
```

Respecto al COI, los ángulos se quedan en unas decenas de grados como mucho: la deriva común ha desaparecido. Como G1 tiene casi el 72 % de la inercia, el COI está cerca de G1 y los ángulos respecto al COI se parecen a los relativos a G1. En redes grandes se usa el COI porque no depende de qué máquina se elija como referencia, y porque la velocidad del COI es la **frecuencia del sistema** del capítulo 22.

## El tiempo crítico con varias máquinas

En una máquina contra el nudo infinito, «inestable» era que el ángulo pasara de 180°. Con varias máquinas, el criterio práctico es que la mayor diferencia entre dos ángulos pase de 180° en el tiempo simulado: alguna máquina, o un grupo, se ha separado del resto. Con ese criterio, la bisección del capítulo 20 encuentra el tiempo crítico:

```python
def estable(tc, y_pos=Y_pos, t_fin=3.0):
    for _, d in simular(tc, y_pos, t_fin, dt=2e-3):
        if max(abs(d[i] - d[j]) for i in range(3) for j in range(3)) > math.pi:
            return False
    return True

def tiempo_critico(y_pos=Y_pos, lo=0.0, hi=0.5, pasos=12):
    for _ in range(pasos):
        medio = (lo + hi) / 2
        if estable(medio, y_pos):
            lo = medio
        else:
            hi = medio
    return lo

tcc, tcc_pub = tiempo_critico(), tiempo_critico(posterior(True))
print(round(tcc * 1000), round(tcc_pub * 1000), round(tcc * F0, 1))  # => 161 167 9.7
```

Con la red física después del despeje, el tiempo crítico es de 161 ms, casi diez ciclos; con la matriz publicada, que trae tres decimales, 167 ms (el capítulo 24, con la red que la reproduce sin redondear, da 168,0 ms). Los cinco ciclos del caso (83 ms) dejan, por tanto, un margen de casi el doble. Que la diferencia entre las dos matrices sea de 6 ms (un 4 %) dice algo útil: los detalles del modelo de la red mueven el tiempo crítico unos milisegundos, y por eso los estudios reales piden márgenes y no se ajustan las protecciones justo en el límite.

¿Quién se va cuando se pasa del tiempo crítico? Basta mirar las diferencias de ángulo en un caso inestable:

```python
mal = simular(0.170, t_fin=1.5)
for t, d in mal:
    if max(abs(d[i] - d[j]) for i in range(3) for j in range(3)) > math.pi:
        print(round(t, 2), [round(math.degrees(d[i] - d[0])) for i in (1, 2)])  # => 0.77 [180, 178]
        break
```

A los 0,77 s, G2 y G3 están los dos a 180° de G1, y a partir de ahí siguen juntos. No es G2 solo el que pierde el sincronismo: G2, que es el que más acelera durante la falta (su potencia eléctrica cae a cero, como en el capítulo 20 con la falta junto a la barra A), arrastra a G3, que está unido a él por las líneas 7-8 y 8-9, y los dos se separan como un grupo de G1. Es lo habitual en redes grandes: no se va una máquina sola, sino un grupo, y la red se parte en dos islas, cada una con su frecuencia. Es lo que pasó en la península ibérica el 28 de abril de 2025 cuando perdió el sincronismo con el resto de Europa (capítulo 22).

![Gráfica del ángulo de G2 respecto a G1 frente al tiempo, de 0 a 1,5 segundos, con despejes justo por debajo y justo por encima del tiempo crítico. Con 160 milisegundos, el ángulo sube hasta unos 138 grados, se queda casi parado entre 0,5 y 0,9 segundos y vuelve, cruzando el cero hacia 1,3 segundos. Con 170 milisegundos, sube igual al principio, pero no se detiene: pasa de 180 grados hacia 0,77 segundos y de 360 grados antes de 1,1 segundos. Las dos curvas son casi iguales durante el primer medio segundo y solo se separan cerca del máximo.](figures/21-critical-swing.svg "El ángulo de G2 respecto a G1 con despejes de 160 ms y 170 ms, a los dos lados del tiempo crítico")

## Con el ordenador

El caso del nudo 7 es solo uno. Calcula el tiempo crítico de las faltas en cada nudo de alta tensión, despejadas abriendo una de las líneas que llegan a él, con la red posterior física (sin las capacidades de la línea abierta). Antes de calcular, apuesta: ¿qué falta será la más peligrosa? ¿Y la más benigna?

<details class="ej" markdown="1">
<summary>Resultado esperado</summary>

Basta con generalizar las dos matrices de la falta y repetir la bisección:

```python
def matrices(nudo, linea):
    quedan = [i for i in range(12) if i != nudo - 1]
    y_fal = kron([[Ya[i][j] for j in quedan] for i in quedan], [8, 9, 10])
    y_pos = kron(ampliada(ybus([l for l in LINEAS if l[:2] != linea])), [9, 10, 11])
    return y_fal, y_pos

casos = [(7, (5, 7)), (7, (7, 8)), (9, (6, 9)), (9, (8, 9)), (5, (4, 5)), (4, (4, 5)), (6, (4, 6))]
resultado = {}
guardada = Y_fal
for nudo, linea in casos:
    Y_fal, y_pos = matrices(nudo, linea)
    resultado[(nudo, linea)] = round(tiempo_critico(y_pos, hi=1.0) * 1000)
Y_fal = guardada
print(resultado)
```

```text
{(7, (5, 7)): 161, (7, (7, 8)): 181, (9, (6, 9)): 214, (9, (8, 9)): 234, (5, (4, 5)): 383, (4, (4, 5)): 308, (6, (4, 6)): 447}
```

La falta más peligrosa es la del nudo 7, la barra de alta de G2: G2 es la máquina más cargada respecto a su inercia (163 MW con `H` = 6,4 s en base de 100 MVA) y durante la falta no puede entregar nada. Le sigue el nudo 9, la barra de G3. Las faltas en los nudos de carga (5 y 6) dejan mucho más margen, porque ningún generador se queda del todo sin salida, y la del nudo 4, junto a G1, también deja bastante: G1 es la máquina de más inercia y la que menos carga lleva.

La falta peligrosa es la que está junto a la máquina con más potencia por unidad de inercia, no junto a la más grande. Y para una misma falta, la línea que se abre importa (161 frente a 181 ms en el nudo 7), porque cambia la red que queda para frenar. Este barrido, con miles de casos, es lo que hace el operador para fijar los tiempos máximos de despeje.
</details>

## Avería

Un compañero ha preparado un estudio del caso de Anderson y Fouad partiendo de `pandapower.networks.case9()` (con las consignas de tensión ya corregidas a 1,04 y 1,025) y su programa de estabilidad. El informe dice que la falta en el nudo 7 despejada abriendo la línea 5-7 tiene un tiempo crítico de 259 ms, y añade que «no se encontró la línea 5-7, así que se abrió la línea más cercana al nudo 7, la 7-8». Los datos de las máquinas, las condiciones iniciales y el integrador están bien: has comprobado que su `Pm` y sus `E'` coinciden con las publicadas.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El estudio ha simulado otro caso por la numeración. El nudo 7 de MATPOWER es el nudo 8 de Anderson y Fouad (el de la carga C), y la línea 7-8 de MATPOWER une ese nudo con el 8 de MATPOWER, que es el 7 de Anderson y Fouad: es la misma línea 7-8 en las dos numeraciones, con los extremos cambiados de nombre. El informe ha simulado, por tanto, la falta en el nudo 8 de Anderson y Fouad despejada abriendo la línea 7-8:

```python
Y_fal, y_pos = matrices(8, (7, 8))
print(round(tiempo_critico(y_pos, hi=1.0) * 1000))  # => 259
Y_fal = guardada
```

Los 259 ms del informe son exactamente ese caso. La pista estaba en la frase «no se encontró la línea 5-7»: en la numeración de MATPOWER no existe, porque las líneas son 4-5, 5-6, 6-7, 7-8, 8-9 y 9-4. Para el caso de Anderson y Fouad, en `case9` hay que poner la falta en el nudo 8 y abrir la línea 8-9 (la 5-7 de Anderson y Fouad, que une el nudo 9 de MATPOWER, el 5 de Anderson y Fouad, con el 8 de MATPOWER, el 7 de Anderson y Fouad). Con eso salen los 161 ms.

Es un error frecuente en código generado por IA: un mismo caso de prueba circula con numeraciones distintas. Lo que lo evita es traducir las líneas una a una por sus impedancias, como al principio del capítulo, y no fiarse de los números de los nudos.
</details>

## Resumen

- El modelo clásico multimáquina: cada generador es una `E'` constante detrás de su `X'd`, con `Pm` constante; las cargas, admitancias constantes con la tensión previa. Todo sale de un flujo de cargas.
- La reducción de Kron elimina los nudos sin inyección (`Y'ij = Yij − Yik·Ykj/Ykk`) y deja una matriz del tamaño del número de máquinas. Hay una por cada topología: antes, durante y después de la falta. Una falta trifásica franca en un nudo es quitar ese nudo antes de reducir.
- Los resultados intermedios de la red de nueve nudos (Ybus, `E'`, `Pm`, matrices antes y durante la falta) coinciden con los publicados. La matriz posterior publicada se reproduce dejando las capacidades de la línea 5-7 conectadas; físicamente se van con la línea. El tiempo crítico pasa de 167 ms (publicada) a 161 ms (física).
- `case9` de pandapower y MATPOWER numera los nudos de otra forma que Anderson y Fouad: la falta en el nudo 7 con la línea 5-7 abierta es, allí, la falta en el nudo 8 con la línea 8-9 abierta.
- La estabilidad se juzga por los ángulos relativos o respecto al centro de inercia: los absolutos derivan porque el modelo clásico no tiene regulación de velocidad.
- El caso de estudio, cinco ciclos de despeje, es estable con margen; cuando se pasa del tiempo crítico, G2 (la máquina del nudo de la falta) arrastra a G3 y los dos se separan de G1. Las faltas más peligrosas son las de las barras de las máquinas con más potencia por unidad de inercia.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En la matriz reducida durante la falta, Y12 e Y23 son exactamente cero y Y22 es imaginaria pura. Explica por qué con el esquema de la red, y calcula Y22 a mano a partir de los datos de G2.</summary>

Con el nudo 7 a tensión cero, lo único que une el nudo interno de G2 con el resto es su `X'd` y su transformador, en serie, terminados en el nudo 7, que está a tierra. Ninguna corriente de G2 llega a los otros generadores (de ahí los ceros) y la única admitancia que G2 ve es la de esas dos reactancias a tierra, sin resistencia (de ahí la parte real nula):

```python
y22 = 1 / (1j * (XD[1] + 0.0625))
print(round(y22.imag, 4), round(Y_fal[1][1].imag, 4))  # => -5.4855 -5.4855
```

La consecuencia física: durante la falta, `Pe2 = E2²·G22 = 0`. G2 no entrega potencia activa y acelera con sus 1,63 p.u. de turbina enteros, que es lo que lo hace la máquina crítica de este caso.
</details>

<details class="ej" markdown="1">
<summary>2. La reducción de Kron supone cargas de impedancia constante. Si las cargas fueran de potencia constante, ¿se podría reducir la red igual? ¿Qué harías en un programa de estabilidad?</summary>

No. Una carga de potencia constante inyecta una corriente `I = conj(S/V)` que depende de la tensión del nudo, así que ese nudo ya no tiene corriente nula ni una admitancia fija que meter en la diagonal: no se puede eliminar con una fórmula lineal. La reducción de Kron solo vale para la parte lineal de la red.

En un programa de estabilidad real no se reduce la red. En cada paso de integración se resuelven a la vez las ecuaciones diferenciales de las máquinas y las ecuaciones algebraicas de la red (`Y·V = I`, con las corrientes de las cargas en función de sus tensiones), con unas pocas iteraciones de Newton en cada paso: es la formulación de ecuaciones diferenciales-algebraicas (DAE) que da título al documento de Wang, Liu y Sun. Las cargas de impedancia constante son, además, optimistas: consumen menos cuando la tensión baja. El capítulo 23 muestra qué pasa cuando las cargas recuperan su potencia.
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente de IA te entrega un script de estabilidad para esta red que da un tiempo crítico de 320 ms para la falta del nudo 7 y te asegura que «está validado porque los ángulos iniciales coinciden con los publicados». Al revisar el código, ves que usa `WS = 2 * math.pi * 50`. ¿Puede ser ese el problema? ¿Cuánto cambiaría el tiempo crítico?</summary>

Puede, pero no explicaría 320 ms. El factor `ωs` multiplica la aceleración de todas las máquinas, así que cambiar 60 Hz por 50 Hz es como multiplicar todas las inercias por 60/50 = 1,2: el tiempo crítico crece en √1,2 ≈ 1,095, unos 15 ms:

```python
WS = 2 * math.pi * 50
tcc_50 = tiempo_critico()
WS = 2 * math.pi * F0
print(round(tcc_50 * 1000), round(tcc * 1000 * math.sqrt(1.2)))  # => 177 176
```

177 ms, no 320. El error de la frecuencia es real (los datos de `H` de esta red son para 60 Hz: con 50 Hz se está diciendo que los rotores guardan otra energía cinética), pero hay algo más. La validación tampoco vale: que los ángulos iniciales coincidan solo comprueba el flujo de cargas y el cálculo de `E'`, no las matrices de la falta ni el integrador. Las comprobaciones que faltan son las del capítulo: que las matrices durante y después de la falta coincidan con las publicadas (o que se entienda por qué no), que con la red previa la potencia eléctrica sea igual a `Pm` y que el caso publicado de cinco ciclos dé una oscilación estable con picos razonables. Un error de 2× suele ser una `H` en otra base (capítulo 20) o una falta distinta de la del enunciado (la avería).
</details>
