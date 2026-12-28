# Proyecto: un simulador de estabilidad transitoria

En el capítulo 21 simulaste la red de 9 nudos del WSCC con el código escrito para ese caso: las líneas en una lista, la falta en el nudo 7 metida a mano, las matrices reducidas calculadas una por una. Este proyecto convierte eso en un programa: lee una red descrita en un fichero de texto, saca el modelo clásico de cada máquina del flujo de cargas, construye las tres matrices reducidas de cualquier falta trifásica despejada abriendo cualquier línea, integra con Runge-Kutta partiendo el paso justo en el despeje y busca el tiempo crítico por bisección. Son unas 120 líneas de Python con la biblioteca estándar, y las pruebas las contrastan con pandapower y con los valores publicados del caso.

Es la estructura de cualquier programa de estabilidad transitoria. Los comerciales cambian el modelo clásico por modelos de máquina de seis u ocho estados, con reguladores, estabilizadores y cargas dinámicas, y resuelven la red en cada paso en lugar de reducirla; pero el recorrido (datos, condiciones iniciales, eventos, integración, criterio de estabilidad) es el mismo. Repasa la ecuación de oscilación y RK4 (capítulo 20), el modelo multimáquina y la reducción de Kron (capítulo 21) y la matriz de admitancias (capítulo 4).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA. Las pruebas van por etapas: si una falla, no sigas; imprime tu número y el esperado y busca la diferencia en un solo elemento (una rama de la matriz, un generador). Las pistas plegadas explican el porqué, no dan el código. No copies los bloques del capítulo 21: escribirlos para cualquier red y cualquier falta es justo lo que enseña el proyecto.

## Qué vas a construir

Seis funciones: `leer` convierte el texto de la red en un diccionario; `admitancias` construye la Ybus con las líneas que se le digan fuera de servicio; `maquinas` saca `E'` y `Pm` de cada generador a partir de las tensiones de un flujo de cargas; `reducir` da la matriz reducida a los nudos internos, con o sin falta; `simular` integra la ecuación de oscilación de todas las máquinas; y `tiempo_critico` busca el despeje más lento que el sistema aguanta. Así se usa:

```py
red = leer(open("wscc9.red").read())
v = tensiones_iniciales()                 # flujo de cargas (pandapower o tu capítulo 12)
tray = simular(red, v, falta=7, fuera=[(5, 7)], tc=5 / 60)
for t, d in tray[::200]:
    print(f"{t:.1f} s  δ2−δ1 = {math.degrees(d[1] - d[0]):6.1f}°")
print(tiempo_critico(red, v, falta=7, fuera=[(5, 7)]))   # ≈ 0,161 s
```

![Diagrama de bloques del simulador. En la fila de en medio, de izquierda a derecha: leer (del texto al diccionario de la red en p.u.), admitancias (la Ybus de 9 por 9, con líneas fuera) y maquinas (E' y Pm de cada generador). Encima de maquinas, un flujo de cargas aparte (pandapower o el proyecto del capítulo 12) le pasa las tensiones V, que también llegan, por una flecha a la derecha, a reducir. En la fila de abajo, de derecha a izquierda: reducir (tres matrices de 3 por 3: antes, durante y después de la falta), simular (RK4 con el paso partido en el despeje) y tiempo_critico (una bisección sobre «¿estable?»).](figures/24-simulator-structure.svg "Las seis funciones del simulador y lo que pasa de una a otra")

## Las pruebas

El fichero de la red tiene una línea por elemento, con los datos de Anderson y Fouad en p.u. de 100 MVA (capítulo 21). Las pruebas comparan tu Ybus con la de pandapower (con la traducción de la numeración de MATPOWER del capítulo 21), y tus `E'`, `Pm` y matrices reducidas con los valores publicados del caso, tomados de Anderson y Fouad a través de Wang, Liu y Sun (*Power System Differential-Algebraic Equations*, arXiv:1512.05185, 2015). `tensiones_iniciales` resuelve el flujo de cargas con pandapower y devuelve las nueve tensiones complejas en la numeración del libro.

```python
import cmath
import math
import warnings
warnings.filterwarnings("ignore")
import pandapower as pp
import pandapower.networks as pn

RED = """
# Red de 9 nudos del WSCC (Anderson y Fouad): p.u. en base de 100 MVA, 60 Hz
frecuencia 60
# linea  de  a  R  X  B (total)
linea 4 5 0.010 0.085 0.176
linea 4 6 0.017 0.092 0.158
linea 5 7 0.032 0.161 0.306
linea 6 9 0.039 0.170 0.358
linea 7 8 0.0085 0.072 0.149
linea 8 9 0.0119 0.1008 0.209
# trafo  de  a  X
trafo 1 4 0.0576
trafo 2 7 0.0625
trafo 3 9 0.0586
# generador  nudo  H (s)  X'd
generador 1 23.64 0.0608
generador 2 6.40 0.1198
generador 3 3.01 0.1813
# carga  nudo  P  Q
carga 5 1.25 0.50
carga 6 0.90 0.30
carga 8 1.00 0.35
"""
A_MATPOWER = {1: 1, 2: 2, 3: 3, 4: 4, 5: 9, 6: 5, 7: 8, 8: 7, 9: 6}
E_PUB = [(1.0566, 2.27), (1.0502, 19.73), (1.0170, 13.17)]     # |E'| y ángulo (°)
PM_PUB = [0.7164, 1.63, 0.85]
Y_PRE = [[0.8455 - 2.9883j, 0.2871 + 1.5129j, 0.2096 + 1.2256j],
         [0.2871 + 1.5129j, 0.4200 - 2.7239j, 0.2133 + 1.0879j],
         [0.2096 + 1.2256j, 0.2133 + 1.0879j, 0.2770 - 2.3681j]]
Y_FALTA = [[0.657 - 3.816j, 0, 0.070 + 0.631j], [0, -5.486j, 0],
           [0.070 + 0.631j, 0, 0.174 - 2.796j]]
Y_POST = [[1.181 - 2.229j, 0.138 + 0.726j, 0.191 + 1.079j],
          [0.138 + 0.726j, 0.389 - 1.953j, 0.199 + 1.229j],
          [0.191 + 1.079j, 0.199 + 1.229j, 0.273 - 2.342j]]


def tensiones_iniciales():
    net = pn.case9()
    net.ext_grid.vm_pu = 1.04                 # consignas de Anderson y Fouad
    net.gen.vm_pu = 1.025
    pp.runpp(net, numba=False)
    res = net.res_bus
    return [cmath.rect(res.vm_pu.iloc[A_MATPOWER[k] - 1],
                       math.radians(res.va_degree.iloc[A_MATPOWER[k] - 1])) for k in range(1, 10)]


def comprobar(leer, admitancias, maquinas, reducir, simular, tiempo_critico):
    def distancia(a, b):
        return max(abs(a[i][j] - b[i][j]) for i in range(len(a)) for j in range(len(a)))

    red, v = leer(RED), tensiones_iniciales()
    # Etapa 1: los datos
    assert red["f"] == 60 and red["n"] == 9 and len(red["gen"]) == 3
    assert red["cargas"][5] == 1.25 + 0.5j
    # Etapa 2: la Ybus, igual que la de pandapower
    net = pn.case9()
    pp.runpp(net, numba=False)
    y_pp = net._ppc["internal"]["Ybus"].toarray()
    y = admitancias(red)
    assert max(abs(y[a - 1][c - 1] - y_pp[A_MATPOWER[a] - 1, A_MATPOWER[c] - 1])
               for a in range(1, 10) for c in range(1, 10)) < 1e-9
    assert abs(admitancias(red, fuera=[(5, 7)])[4][6]) == 0
    # Etapa 3: el modelo clásico de cada máquina
    e, pm = maquinas(red, v)
    for (modulo, angulo), ei, pm_i, pm_pub in zip(E_PUB, e, pm, PM_PUB):
        assert abs(abs(ei) - modulo) < 1e-4 and abs(math.degrees(cmath.phase(ei)) - angulo) < 0.01
        assert abs(pm_i - pm_pub) < 1e-4
    # Etapa 4: las matrices reducidas
    assert distancia(reducir(red, v), Y_PRE) < 2e-4
    assert distancia(reducir(red, v, falta=7), Y_FALTA) < 1e-3
    assert distancia(reducir(red, v, fuera=[(5, 7)]), Y_POST) > 0.05
    con_capacidad = leer(RED + "derivacion 5 0.153\nderivacion 7 0.153\n")
    assert distancia(reducir(con_capacidad, v, fuera=[(5, 7)]), Y_POST) < 1e-3
    # Etapa 5: la simulación, con el paso partido en el despeje
    tray = simular(red, v, 7, [(5, 7)], 5 / 60)
    assert abs(tray[-1][0] - 2.0) < 1e-9 and len(tray[0][1]) == 3
    pico = max(math.degrees(d[1] - d[0]) for _, d in tray)
    assert 85.6 < pico < 85.7
    grueso = simular(red, v, 7, [(5, 7)], 5 / 60, dt=0.01)
    assert abs(max(math.degrees(d[1] - d[0]) for _, d in grueso) - pico) < 0.02
    # Etapa 6: el tiempo crítico
    assert 0.160 < tiempo_critico(red, v, 7, [(5, 7)]) < 0.162
    assert 0.167 < tiempo_critico(con_capacidad, v, 7, [(5, 7)]) < 0.169
    return "todas las pruebas superadas"
```

## Etapa 1: leer la red

Escribe `leer`. Devuelve un diccionario con la frecuencia (`f`), el número de nudos (`n`, el mayor que aparezca), las líneas (`lineas`: nudos, impedancia serie compleja y susceptancia total), los transformadores (`trafos`), las derivaciones (`derivaciones`: nudo y susceptancia, que el fichero de la red no trae pero las pruebas añaden), los generadores en orden (`gen`: nudo, `H` y `X'd`) y las cargas (`cargas`: un diccionario de nudo a potencia compleja). Lo que sigue a `#` es un comentario; una palabra clave desconocida es un error, no algo que se ignora.

<details class="ej" markdown="1">
<summary>Pista: por qué no ignorar lo que no se entiende</summary>

Un lector que se salta las líneas que no reconoce es cómodo hasta el día en que alguien escribe `lina 6 9 …` y la red pierde una línea sin que nadie se entere. La simulación saldrá distinta, pero razonable, y nadie sospechará del fichero. Lanzar una excepción con la línea entera en el mensaje cuesta una línea de código y ahorra una tarde. Por la misma razón, `n` sale de los nudos que aparecen en las ramas y no de contar líneas `nudo`: así no puede haber un nudo con ramas que no exista.
</details>

## Etapa 2: la matriz de admitancias

Escribe `admitancias(red, fuera=())`. Es la del capítulo 4 con el modelo en π de las líneas: cada rama suma `1/z` a las dos diagonales y lo resta fuera de ellas, y cada línea suma además `jB/2` a cada uno de sus nudos. Los transformadores de esta red no tienen tomas. `fuera` es una lista de pares de nudos: las líneas que están abiertas, se den en el orden que se den.

<details class="ej" markdown="1">
<summary>Pista: abrir una línea es quitarla entera</summary>

Abrir una línea con sus interruptores la desconecta por los dos extremos: desaparecen su impedancia serie **y** sus dos medias susceptancias. Si solo quitas la serie, la línea abierta seguiría inyectando reactiva en sus nudos como un condensador. La etapa 4 vuelve sobre esto, porque la matriz posterior publicada del caso hace justo eso.
</details>

## Etapa 3: el modelo clásico de cada máquina

Escribe `maquinas(red, v)`, que devuelve dos listas: las `E'` complejas y las `Pm`. La corriente que inyecta el generador de un nudo es la fila de ese nudo de la Ybus por las tensiones, `I = Σ Ykj·Vj`; de ahí `Pm = Re(V·conj(I))` y `E' = V + j·X'd·I`. Las pruebas exigen las cuatro cifras publicadas.

<details class="ej" markdown="1">
<summary>Pista: por qué sale bien sin saber nada de las cargas</summary>

En los nudos de generación de esta red no hay carga, así que toda la corriente que sale del nudo hacia la red es la del generador. Si hubiera una carga en el mismo nudo, habría que sumarle su corriente: la Ybus solo ve lo que entra en la red, no quién lo pone. El ángulo de `E'` es el ángulo inicial del rotor; el de G1 no es cero aunque su nudo sea la referencia del flujo de cargas, porque `E'` está detrás de `X'd` y G1 entrega potencia.
</details>

## Etapa 4: las tres matrices reducidas

Escribe `reducir(red, v, falta=None, fuera=())`. Amplía la Ybus con un nudo interno por generador, unido a su nudo por `X'd`; suma a la diagonal la admitancia de cada carga, `conj(S)/|V|²` con la tensión de `v`; si hay falta trifásica franca en un nudo, quita ese nudo (su tensión es cero, y con ella su fila y su columna); y elimina por Kron todos los nudos que no sean internos.

<details class="ej" markdown="1">
<summary>Pista: dos matrices posteriores</summary>

Con la línea 5-7 abierta entera, tu matriz posterior se separa de la publicada hasta 0,08 en algunos elementos. No es un error tuyo: la matriz publicada se reproduce, a menos de una milésima, si se dejan las dos medias susceptancias de la línea (0,153 p.u. en cada extremo) conectadas a sus nudos. Las pruebas lo comprueban añadiendo esas dos derivaciones al fichero. Físicamente, la línea abierta no inyecta nada; el capítulo 21 midió qué supone la diferencia en el tiempo crítico. Al contrastar con una referencia publicada, ver que no coincide y averiguar por qué es tan valioso como que coincida.

Para quitar el nudo en falta, no hace falta un caso especial en Kron: construye la matriz sin su fila y su columna y reduce lo que queda. La alternativa, una admitancia enorme a tierra, funciona pero deja la matriz mal condicionada.
</details>

## Etapa 5: integrar con eventos

Escribe `simular(red, v, falta, fuera, tc, t_fin=2.0, dt=1e-3)`, que devuelve una lista de `(t, [δ1, δ2, δ3])` en radianes, desde `t = 0` (la falta) hasta `t_fin`. Cada máquina sigue su ecuación de oscilación con la potencia eléctrica de la matriz que toque: la de falta antes de `tc` y la posterior después. Integra con RK4 y, si un paso contiene `tc`, pártelo: un paso hasta `tc` con la matriz de falta y los siguientes con la posterior.

<details class="ej" markdown="1">
<summary>Pista: por qué partir el paso</summary>

RK4 evalúa las derivadas cuatro veces en cada paso, al principio, en medio y al final. Si la potencia eléctrica salta de una matriz a otra dentro del paso, unas evaluaciones ven una red y otras la otra, y el método pierde su orden: el error ya no baja con `dt⁴` sino que depende de dónde cae `tc` dentro del paso. Con `tc` = 5/60 s y pasos de 10 ms, el despeje cae a un tercio del noveno paso. Las pruebas simulan con `dt` = 10 ms y exigen el mismo pico que con 1 ms; sin partir el paso, la diferencia es de más de medio grado.
</details>

## Etapa 6: el tiempo crítico

Escribe `tiempo_critico(red, v, falta, fuera, lo=0.0, hi=0.5, pasos=12)`. Un caso es estable si en 3 s de simulación ninguna diferencia de ángulos entre máquinas supera 180°. Con doce bisecciones entre 0 y 0,5 s, el error es de 0,12 ms.

<details class="ej" markdown="1">
<summary>Pista: el criterio de estabilidad</summary>

Mirar solo los ángulos respecto a G1 no basta en general: en otra falta, G2 y G3 podrían separarse entre ellas mientras G1 queda en medio. Compara todos los pares. Los 180° son el criterio práctico más común en el modelo clásico: pasada esa diferencia, el par de sincronización cambia de signo y la máquina ya no vuelve. Lo que sí importa es el horizonte: el capítulo 20 vio que un caso al borde tarda en decidirse.
</details>

![Gráfica de la bisección del tiempo crítico: en el eje horizontal, la iteración, de 1 a 12; en el vertical, el tiempo de despeje probado, de 100 a 260 milisegundos. Los puntos amarillos son casos inestables y los azules, estables, unidos por una línea: 250 ms inestable, 125 estable, 187,5 inestable, 156,3 estable, 171,9 inestable, 164,1 inestable, 160,2 estable, 162,1 inestable, 161,1 estable, y 161,6, 161,4 y 161,3 inestables. Una línea discontinua marca el tiempo crítico, 161,1 ms, hacia el que convergen los puntos.](figures/24-cct-bisection.svg "Cada iteración de la bisección parte el intervalo por la mitad: doce bastan para 0,12 ms")

## Para ir más allá

- **Otras faltas**: recorre todas las combinaciones de falta en un extremo de una línea y apertura de esa línea, como en el capítulo 21, y ordénalas por tiempo crítico. Mide cuánto tarda y piensa qué parte del cálculo se repite entre casos (pista: la matriz previa y la ampliada).
- **Reenganche**: añade un tercer evento, el cierre de la línea abierta a los 500 ms, con la falta ya extinguida. Necesitas una lista de eventos en lugar de un solo `tc`.
- **Amortiguamiento**: añade un término `D·Δω` por máquina (capítulo 20) y mide cuánto cambia el tiempo crítico con `D` = 2.
- **Sin reducir la red**: en lugar de Kron, resuelve en cada evaluación las tensiones de todos los nudos con las `E'` como fuentes (`Y·V = I`, con LU). Es lo que hacen los programas de verdad, porque permite cargas que dependen de la tensión (capítulo 23) y no solo admitancias.
- **Comparar con un programa abierto**: si usas un simulador dinámico de código abierto que traiga el caso de 9 nudos, compara tus curvas con las suyas y explica cada diferencia (modelo de máquina, de carga, tratamiento de los eventos).

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
def leer(texto):
    red = {"f": 60.0, "lineas": [], "trafos": [], "derivaciones": [], "gen": [], "cargas": {}}
    for linea in texto.splitlines():
        campos = linea.split("#")[0].split()
        if not campos:
            continue
        clave, datos = campos[0], [float(c) for c in campos[1:]]
        if clave == "frecuencia":
            red["f"] = datos[0]
        elif clave == "linea":
            i, j, r, x, b = datos
            red["lineas"].append((int(i), int(j), complex(r, x), b))
        elif clave == "trafo":
            red["trafos"].append((int(datos[0]), int(datos[1]), complex(0, datos[2])))
        elif clave == "derivacion":
            red["derivaciones"].append((int(datos[0]), datos[1]))
        elif clave == "generador":
            red["gen"].append((int(datos[0]), datos[1], datos[2]))
        elif clave == "carga":
            red["cargas"][int(datos[0])] = complex(datos[1], datos[2])
        else:
            raise ValueError(f"línea desconocida: {linea!r}")
    red["n"] = max(max(i, j) for i, j, *_ in red["lineas"] + red["trafos"])
    return red


def admitancias(red, fuera=()):
    y = [[0j] * red["n"] for _ in range(red["n"])]

    def rama(i, j, z, b=0.0):
        a, i, j = 1 / z, i - 1, j - 1
        y[i][i] += a + 0.5j * b
        y[j][j] += a + 0.5j * b
        y[i][j] -= a
        y[j][i] -= a

    for i, j, z, b in red["lineas"]:
        if (i, j) not in fuera and (j, i) not in fuera:
            rama(i, j, z, b)
    for i, j, z in red["trafos"]:
        rama(i, j, z)
    for k, b in red["derivaciones"]:
        y[k - 1][k - 1] += 1j * b
    return y


def maquinas(red, v):
    y = admitancias(red)
    e, pm = [], []
    for nudo, _, xd in red["gen"]:
        k = nudo - 1
        corriente = sum(y[k][j] * v[j] for j in range(red["n"]))
        e.append(v[k] + 1j * xd * corriente)
        pm.append((v[k] * corriente.conjugate()).real)
    return e, pm


def kron(y, quedan):
    a = [fila[:] for fila in y]
    for k in range(len(a)):
        if k in quedan:
            continue
        for i in range(len(a)):
            if i != k and a[i][k] != 0:
                f = a[i][k] / a[k][k]
                a[i] = [aij - f * akj for aij, akj in zip(a[i], a[k])]
    return [[a[i][j] for j in quedan] for i in quedan]


def reducir(red, v, falta=None, fuera=()):
    n, ng = red["n"], len(red["gen"])
    y = [fila + [0j] * ng for fila in admitancias(red, fuera)] + [[0j] * (n + ng) for _ in range(ng)]
    for g, (nudo, _, xd) in enumerate(red["gen"]):
        a, k, m = 1 / (1j * xd), nudo - 1, n + g
        y[k][k] += a
        y[m][m] += a
        y[k][m] -= a
        y[m][k] -= a
    for nudo, s in red["cargas"].items():
        y[nudo - 1][nudo - 1] += s.conjugate() / abs(v[nudo - 1]) ** 2
    if falta is not None:                       # falta franca: el nudo se va con su fila y columna
        q = falta - 1
        y = [[y[i][j] for j in range(n + ng) if j != q] for i in range(n + ng) if i != q]
        n -= 1
    return kron(y, list(range(n, n + ng)))


def simular(red, v, falta, fuera, tc, t_fin=2.0, dt=1e-3):
    e, pm = maquinas(red, v)
    em, ng = [abs(x) for x in e], len(e)
    ws = 2 * math.pi * red["f"]
    h = [g[1] for g in red["gen"]]
    matriz = {False: reducir(red, v, falta), True: reducir(red, v, fuera=fuera)}

    def f(despejada, s):
        y, d = matriz[despejada], s[:ng]
        pe = [sum(em[i] * em[j] * (y[i][j].real * math.cos(d[i] - d[j])
                                   + y[i][j].imag * math.sin(d[i] - d[j])) for j in range(ng))
              for i in range(ng)]
        return s[ng:] + [ws / (2 * h[i]) * (pm[i] - pe[i]) for i in range(ng)]

    def rk4(despejada, s, paso):
        k1 = f(despejada, s)
        k2 = f(despejada, [a + paso / 2 * b for a, b in zip(s, k1)])
        k3 = f(despejada, [a + paso / 2 * b for a, b in zip(s, k2)])
        k4 = f(despejada, [a + paso * b for a, b in zip(s, k3)])
        return [a + paso / 6 * (p + 2 * q + 2 * r + u) for a, p, q, r, u in zip(s, k1, k2, k3, k4)]

    t, s = 0.0, [cmath.phase(x) for x in e] + [0.0] * ng
    tray = [(t, s[:ng])]
    while t < t_fin - 1e-12:
        paso = min(dt, t_fin - t)
        if t < tc < t + paso - 1e-12:           # el despeje cae dentro del paso: se parte
            paso = tc - t
        s = rk4(t >= tc - 1e-12, s, paso)
        t += paso
        tray.append((t, s[:ng]))
    return tray


def estable(red, v, falta, fuera, tc):
    tray = simular(red, v, falta, fuera, tc, t_fin=3.0)
    return all(abs(d[i] - d[j]) < math.pi for _, d in tray for i in range(len(d)) for j in range(i))


def tiempo_critico(red, v, falta, fuera, lo=0.0, hi=0.5, pasos=12):
    for _ in range(pasos):
        medio = (lo + hi) / 2
        if estable(red, v, falta, fuera, medio):
            lo = medio
        else:
            hi = medio
    return lo


print(comprobar(leer, admitancias, maquinas, reducir, simular, tiempo_critico))  # => todas las pruebas superadas
```

Los dos tiempos críticos, con la red física y con la matriz publicada, y lo que pasa con el paso de 10 ms si no se parte:

```python
red, v = leer(RED), tensiones_iniciales()
con_capacidad = leer(RED + "derivacion 5 0.153\nderivacion 7 0.153\n")
tcc = tiempo_critico(red, v, 7, [(5, 7)])
tcc_pub = tiempo_critico(con_capacidad, v, 7, [(5, 7)])
print(round(tcc * 1000, 1), round(tcc_pub * 1000, 1))  # => 161.1 168.0
```

Y la trayectoria del caso de estudio, con el pico de `δ2 − δ1` y el instante en que se alcanza; el sistema es estable con los cinco ciclos de despeje del caso, con un margen de casi el doble hasta el tiempo crítico:

```python
tray = simular(red, v, 7, [(5, 7)], 5 / 60)
t_pico, d_pico = max(tray, key=lambda p: p[1][1] - p[1][0])
print(round(t_pico, 3), round(math.degrees(d_pico[1] - d_pico[0]), 2), estable(red, v, 7, [(5, 7)], 5 / 60))
```

```text
0.446 85.66 True
```

G2 llega a 85,66° por delante de G1 a los 446 ms, cuando la falta lleva más de un tercio de segundo despejada: la primera oscilación es la que decide, y para entonces el rotor ya está frenando con la red posterior.

![Diagrama de los pasos de RK4 alrededor del despeje, sobre un eje de 60 a 115 milisegundos, con el despeje en 83,3 ms marcado por una línea vertical discontinua. Cada paso es un tramo con sus extremos y tres puntos encima, las evaluaciones de RK4 al principio, en medio y al final, en amarillo si usan la matriz de falta y en azul si usan la posterior. Fila de arriba, sin partir: pasos de 10 ms; el de 80 a 90 ms tiene la primera evaluación amarilla y las otras azules, con el rótulo «un paso, dos redes». Fila de abajo, partiendo el paso: un paso corto de 80 a 83,3 ms con las tres evaluaciones amarillas y, desde ahí, pasos de 10 ms (83,3; 93,3; 103,3; 113,3) con todas azules, con el rótulo «cada paso, una red».](figures/24-event-step.svg "Partir el paso en el evento: cada paso de RK4 ve una sola red")

Detalles que merece la pena mirar:

- **El paso partido desplaza toda la rejilla de tiempos.** Después del despeje, los pasos van de 83,3 en 83,3 + 10k ms, no a múltiplos de 10 ms. Para comparar dos simulaciones con `dt` distintos hay que comparar magnitudes (el pico, el tiempo crítico) o interpolar, no muestras con el mismo índice. Sin partir el paso, la simulación de 10 ms da un pico de 85,0° en lugar de 85,65°, y el error cambia de signo y de tamaño según dónde caiga el despeje dentro del paso.
- **El pico del capítulo 21 era 85,6°, y aquí 85,66°.** El código de aquel capítulo elegía la matriz según el instante de cada evaluación de RK4, así que el paso de 83 a 84 ms mezclaba las dos redes. Con pasos de 1 ms la diferencia es pequeña, pero es exactamente el error que esta etapa elimina.
- **Las dos matrices posteriores dan 161,1 y 168,0 ms.** Con las capacidades de la línea abierta dentro, la red posterior tiene más reactiva y sostiene mejor las tensiones, y el sistema aguanta 7 ms más. El capítulo 21 dio 167 ms con la matriz publicada redondeada a tres decimales; aquí, con la red que la reproduce, 168. Un error de modelo así es invisible si solo se comprueba que el programa «converge y da números razonables».
- **`reducir` calcula la matriz de falta sin tocar la línea**, y la posterior sin la falta: la falta se despeja abriendo la línea, y después ya no hay cortocircuito. Si el estudio fuera de un reenganche sobre falta permanente, haría falta una tercera matriz con la falta y la línea cerrada otra vez.
- **Las pruebas toleran lo que hay que tolerar.** `E'` y `Pm` se comparan con cuatro cifras porque así se publicaron; la matriz previa, con 2·10⁻⁴, porque sus cuatro decimales están redondeados; la de falta y la posterior, con una milésima, porque solo se publicaron con tres. Una tolerancia más estrecha que la precisión de la referencia haría fallar un programa correcto, y una mucho más ancha dejaría pasar el error de la etapa 4.
- **Lo que no hace**: no comprueba que la red esté conectada (un nudo aislado tras abrir una línea da un `ZeroDivisionError` en Kron), trabaja con matrices densas y repite la reducción en cada llamada a `simular`, lo que en la bisección supone 24 reducciones idénticas. Para 9 nudos da igual; para una red real, guardar las matrices de cada contingencia es la primera optimización.
</details>
