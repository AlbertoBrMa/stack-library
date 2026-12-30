# Paso adaptativo

La biblioteca del capítulo 5 integra con paso fijo: le das h y da tantos pasos iguales como hagan falta. Para usarla tienes que contestar antes una pregunta que no sabes contestar: ¿qué paso? Si es demasiado grande, el resultado está mal y nada te avisa; si es demasiado pequeño, gastas evaluaciones de f en precisión que nadie pidió. Y muchas soluciones no tienen un paso bueno: un cometa pasa meses alejándose despacio y unas horas rodeando el Sol; un circuito pasa milisegundos quieto y nanosegundos conmutando.

La solución de todos los integradores serios (el `ode45` de MATLAB, el `solve_ivp` de scipy, ngspice) es dejar que el método **elija el paso** mientras avanza: estima el error que acaba de cometer, sin conocer la solución, y agranda o encoge h para mantenerlo en la tolerancia que le pides. Vas a construir uno: el error estimado con **dos métodos encajados**, las tablas de **Fehlberg 4(5)** y **Dormand-Prince 5(4)** comprobadas con fracciones, el **control del paso**, las **tolerancias absoluta y relativa**, la **salida densa** y el control **PI**. Al final sabrás qué promete una tolerancia y cuánto ahorras frente al paso fijo.

## El problema: una órbita que cambia de ritmo

Una órbita de Kepler muy excéntrica es el ejemplo de manual. Un cuerpo atraído por otro mucho más pesado, en unidades con GM = 1 y semieje mayor 1, cumple **r**″ = −**r**/|**r**|³. Con el estado (x, y, vx, vy) es un sistema de cuatro ecuaciones de primer orden, la reducción del capítulo 6. Si sale del **perihelio** (el punto más cercano, a 1 − e del centro) con la velocidad justa, recorre una elipse de excentricidad e y vuelve al mismo punto en un periodo de 2π. Con e = 0,9, que es la órbita de un cometa, la velocidad en el perihelio es diecinueve veces la del **afelio**:

```python
import math
from fractions import Fraction

E = 0.9                                         # excentricidad de la órbita
PERIODO = 2 * math.pi                           # con GM = 1 y semieje mayor 1


def kepler(t, y):
    x, yy, vx, vy = y
    r = math.sqrt(x * x + yy * yy)
    r3 = r * r * r
    return (vx, vy, -x / r3, -yy / r3)


Y0 = (1 - E, 0.0, 0.0, math.sqrt((1 + E) / (1 - E)))      # en el perihelio
v_afelio = math.sqrt((1 - E) / (1 + E))
print(round(Y0[3], 4), round(v_afelio, 4), round(Y0[3] / v_afelio, 2))  # => 4.3589 0.2294 19.0
```

Tras un periodo el cuerpo tiene que estar otra vez en (0,1; 0): la distancia a ese punto es el error. RK4 de paso fijo, como el del capítulo 5, necesita muchos pasos para acertar:

```python
def rk4(f, t, y, h, pasos):
    for _ in range(pasos):
        k1 = f(t, y)
        k2 = f(t + h / 2, tuple(a + h / 2 * b for a, b in zip(y, k1)))
        k3 = f(t + h / 2, tuple(a + h / 2 * b for a, b in zip(y, k2)))
        k4 = f(t + h, tuple(a + h * b for a, b in zip(y, k3)))
        y = tuple(a + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
                  for a, b1, b2, b3, b4 in zip(y, k1, k2, k3, k4))
        t += h
    return y


def error_orbita(y):
    return math.hypot(y[0] - Y0[0], y[1] - Y0[1])


for pasos in (1000, 2000, 4000, 8000):
    y = rk4(kepler, 0.0, Y0, PERIODO / pasos, pasos)
    print(pasos, 4 * pasos, f"{error_orbita(y):.1e}")
```

```text
1000 4000 1.8e-02
2000 8000 8.7e-04
4000 16000 4.7e-05
8000 32000 2.7e-06
```

El orden 4 se ve (al doblar los pasos, el error se divide entre unos 18), pero para tres micras de error en una órbita de tamaño 2 hacen falta 32.000 evaluaciones de f. ¿Dónde se van? Mide el **error local** de cada paso, el que comete un solo paso partiendo de un punto exacto, con la comparación entre un paso de h y dos de h/2 (la extrapolación de Richardson del capítulo 5: para un método de orden 4, la diferencia multiplicada por 16/15 estima el error del paso grande):

```python
def error_local(f, t, y, h):
    grande = rk4(f, t, y, h, 1)
    dos_medios = rk4(f, t, y, h / 2, 2)
    return max(abs(a - b) for a, b in zip(grande, dos_medios)) * 16 / 15


pasos, h = 2000, PERIODO / 2000
y, errores = Y0, []
for k in range(pasos):
    errores.append(error_local(kepler, k * h, y, h))
    y = rk4(kepler, k * h, y, h, 1)
peor = max(errores)
print(f"{peor:.1e}", errores[pasos // 2] < 1e-15)  # => 1.1e-06 True
print(sum(e > peor / 100 for e in errores) / pasos)  # => 0.02
```

Cerca del perihelio, un paso se equivoca en una micra; en el afelio, el error del paso es del orden del redondeo de la coma flotante (capítulo 3 de *Cómo funciona un ordenador*). Solo el 2 % de los pasos comete un error mayor que la centésima parte del peor: el 98 % restante trabaja con una precisión que no hace falta. Lo razonable es un paso pequeño en el perihelio y grande en el afelio, y para elegirlo sobre la marcha hace falta saber cuánto se equivoca cada paso **sin conocer la solución**.

## Estimar el error con dos métodos encajados

La extrapolación de Richardson ya lo estima, pero cara: 4 evaluaciones del paso grande más 8 de los dos medios, menos 1 que comparten, 11 por paso. Hay una idea mejor. Si tienes dos métodos de órdenes distintos, p y p + 1, sus resultados tras un paso desde el mismo punto son

y_p = y(t + h) + C·h^(p+1) + …        y_(p+1) = y(t + h) + C′·h^(p+2) + …

y su diferencia, y_(p+1) − y_p ≈ −C·h^(p+1), es el error local del de orden p, salvo términos más pequeños. No sabes la solución, pero sabes cuánto se equivoca el método peor. El truco de Fehlberg fue construir los dos métodos con **las mismas etapas**: las mismas evaluaciones k₁…k_s de f, combinadas con dos juegos de pesos distintos, **b** y **b̂**. La estimación del error sale casi gratis:

```text
y_n+1 = y_n + h·(b1·k1 + b2·k2 + … + bs·ks)          (el que se usa)
ŷ_n+1 = y_n + h·(b̂1·k1 + b̂2·k2 + … + b̂s·ks)          (el que solo sirve para comparar)
error ≈ y_n+1 − ŷ_n+1 = h·Σ (bi − b̂i)·ki
```

Es lo que se llama una **pareja encajada** (*embedded*), y se nombra por sus dos órdenes: Fehlberg 4(5) avanza con el de orden 4 y compara con el de orden 5; Dormand-Prince 5(4), al revés. Avanzar con el bueno (**extrapolación local**) parece hacer trampa, porque la estimación mide el error del otro; en la práctica el error real es más pequeño que el estimado, y la estimación queda del lado prudente.

## Las tablas: Fehlberg 4(5) y Dormand-Prince 5(4)

Erwin Fehlberg publicó su pareja en un informe técnico de la NASA de 1969 (*Low-order classical Runge-Kutta formulas with stepsize control and their application to some heat transfer problems*, TR R-315). Tiene seis etapas: seis evaluaciones por paso. En la tabla de Butcher del capítulo 5, la columna de la izquierda son los instantes c_i, el triángulo son los a_ij y las dos filas de abajo, los pesos:

```text
  0    |
  1/4  | 1/4
  3/8  | 3/32        9/32
 12/13 | 1932/2197  −7200/2197   7296/2197
  1    | 439/216    −8           3680/513     −845/4104
  1/2  | −8/27       2          −3544/2565    1859/4104   −11/40
-------+---------------------------------------------------------------
 b     | 25/216      0           1408/2565    2197/4104   −1/5     0      (orden 4)
 b̂     | 16/135      0           6656/12825   28561/56430 −9/50    2/55   (orden 5)
```

John Dormand y Peter Prince publicaron la suya en 1980 (*A family of embedded Runge-Kutta formulae*, Journal of Computational and Applied Mathematics, 6, 19–26). Es la que usan `ode45` de MATLAB y el `RK45` de scipy (los coeficientes de abajo coinciden con los de `scipy.integrate`):

```text
  0    |
  1/5  | 1/5
  3/10 | 3/40         9/40
  4/5  | 44/45       −56/15        32/9
  8/9  | 19372/6561  −25360/2187   64448/6561   −212/729
  1    | 9017/3168   −355/33       46732/5247    49/176     −5103/18656
  1    | 35/384       0            500/1113      125/192    −2187/6784    11/84
-------+------------------------------------------------------------------------------
 b     | 35/384       0            500/1113      125/192    −2187/6784    11/84     0     (orden 5)
 b̂     | 5179/57600   0            7571/16695    393/640    −92097/339200 187/2100  1/40  (orden 4)
```

Tiene siete etapas, pero la última fila de a es igual que **b**: la séptima etapa evalúa f en el punto al que acabas de llegar, que es justo la primera etapa del paso siguiente. Es la propiedad **FSAL** (*first same as last*), y deja el coste en seis evaluaciones por paso aceptado. Dormand y Prince eligieron los coeficientes para que el error del método de orden 5, el que se usa, fuera lo más pequeño posible; Fehlberg había optimizado el de orden 4.

Un solo signo mal copiado rompe el orden sin que el método deje de dar números razonables. Un método tiene orden p si su serie de Taylor coincide con la de la solución hasta h^p, y eso se traduce en ecuaciones polinómicas en los coeficientes, las **condiciones de orden** (Butcher las ordenó con árboles: una por cada árbol con raíz de hasta p nodos, 1, 1, 2, 4 y 9 nuevas para los órdenes 1 a 5). Con `Fraction` se comprueban exactamente:

```python
def tabla(c, a, b):
    """c, a (filas de longitud creciente) y b como fracciones, con a completada con ceros."""
    s = len(b)
    a = [fila + [0] * (s - len(fila)) for fila in a[:s]]
    return [Fraction(x) for x in c[:s]], [[Fraction(x) for x in fila] for fila in a], [Fraction(x) for x in b]


def condiciones(c, a, b):
    """(orden, valor, valor exigido) de las 17 condiciones hasta el orden 5."""
    def por(u, v):
        return [x * y for x, y in zip(u, v)]

    def a_por(v):
        return [sum(x * y for x, y in zip(fila, v)) for fila in a]

    def bt(v):
        return sum(x * y for x, y in zip(b, v))

    c2, ac = por(c, c), a_por(c)
    c3, ac2, aac = por(c2, c), a_por(c2), a_por(ac)
    return [
        (1, sum(b), 1), (2, bt(c), Fraction(1, 2)),
        (3, bt(c2), Fraction(1, 3)), (3, bt(ac), Fraction(1, 6)),
        (4, bt(c3), Fraction(1, 4)), (4, bt(por(c, ac)), Fraction(1, 8)),
        (4, bt(ac2), Fraction(1, 12)), (4, bt(aac), Fraction(1, 24)),
        (5, bt(por(c3, c)), Fraction(1, 5)), (5, bt(por(c2, ac)), Fraction(1, 10)),
        (5, bt(por(c, ac2)), Fraction(1, 15)), (5, bt(por(c, aac)), Fraction(1, 30)),
        (5, bt(por(ac, ac)), Fraction(1, 20)), (5, bt(a_por(c3)), Fraction(1, 20)),
        (5, bt(a_por(por(c, ac))), Fraction(1, 40)), (5, bt(a_por(ac2)), Fraction(1, 60)),
        (5, bt(a_por(aac)), Fraction(1, 120)),
    ]


def orden(c, a, b):
    """El mayor p tal que se cumplen todas las condiciones hasta p (como mucho 5)."""
    c, a, b = tabla(c, a, b)
    assert all(sum(fila) == ci for fila, ci in zip(a, c)), "cada c_i es la suma de su fila"
    cumplidas = [k for k in range(1, 6)
                 if all(v == w for p, v, w in condiciones(c, a, b) if p == k)]
    p = 0
    while p + 1 in cumplidas:
        p += 1
    return p


Fr = Fraction
FEHLBERG = {
    "c": [0, Fr(1, 4), Fr(3, 8), Fr(12, 13), 1, Fr(1, 2)],
    "a": [[], [Fr(1, 4)], [Fr(3, 32), Fr(9, 32)],
          [Fr(1932, 2197), Fr(-7200, 2197), Fr(7296, 2197)],
          [Fr(439, 216), -8, Fr(3680, 513), Fr(-845, 4104)],
          [Fr(-8, 27), 2, Fr(-3544, 2565), Fr(1859, 4104), Fr(-11, 40)]],
    "b": [Fr(25, 216), 0, Fr(1408, 2565), Fr(2197, 4104), Fr(-1, 5), 0],
    "b_otro": [Fr(16, 135), 0, Fr(6656, 12825), Fr(28561, 56430), Fr(-9, 50), Fr(2, 55)],
    "q": 4, "fsal": False,
}
DORMAND_PRINCE = {
    "c": [0, Fr(1, 5), Fr(3, 10), Fr(4, 5), Fr(8, 9), 1, 1],
    "a": [[], [Fr(1, 5)], [Fr(3, 40), Fr(9, 40)], [Fr(44, 45), Fr(-56, 15), Fr(32, 9)],
          [Fr(19372, 6561), Fr(-25360, 2187), Fr(64448, 6561), Fr(-212, 729)],
          [Fr(9017, 3168), Fr(-355, 33), Fr(46732, 5247), Fr(49, 176), Fr(-5103, 18656)],
          [Fr(35, 384), 0, Fr(500, 1113), Fr(125, 192), Fr(-2187, 6784), Fr(11, 84)]],
    "b": [Fr(35, 384), 0, Fr(500, 1113), Fr(125, 192), Fr(-2187, 6784), Fr(11, 84), 0],
    "b_otro": [Fr(5179, 57600), 0, Fr(7571, 16695), Fr(393, 640), Fr(-92097, 339200),
               Fr(187, 2100), Fr(1, 40)],
    "q": 4, "fsal": True,
}
for nombre, m in (("Fehlberg", FEHLBERG), ("Dormand-Prince", DORMAND_PRINCE)):
    print(nombre, orden(m["c"], m["a"], m["b"]), orden(m["c"], m["a"], m["b_otro"]))
```

```text
Fehlberg 4 5
Dormand-Prince 5 4
```

En cada pareja, un juego de pesos cumple las 17 condiciones y el otro solo las 8 primeras. La `q` del diccionario es el orden menor, el del método cuyo error se estima: la usará el control del paso. Un error de copia que rompa la suma de una fila lo detecta el `assert`; uno que no la rompa, las condiciones (ejercicio 2).

## El control del paso

Con la estimación del error, el algoritmo es un bucle de prueba y error:

1. Da un paso de prueba con h y calcula la estimación **e** del error (un vector, una componente por variable).
2. Reduce **e** a un número con la escala que pide el usuario: `err` ≤ 1 significa «dentro de la tolerancia».
3. Si `err` ≤ 1, acepta el paso. Si no, recházalo y repítelo desde el mismo punto con un h más pequeño.
4. En los dos casos, elige el h siguiente con la fórmula de abajo.

La fórmula sale de la forma del error. Si err ≈ C·h^(q+1) con C casi constante de un paso al siguiente, el paso que daría err = 1 es h_nuevo = h·(1/err)^(1/(q+1)). En la práctica se le añaden tres cosas: un **factor de seguridad**, 0,9, para no rozar el rechazo; un **límite** al crecimiento (×5) y a la reducción (×0,2), porque C no es constante; y la regla de **no crecer justo después de un rechazo**.

La escala: con una tolerancia **relativa** rtol y otra **absoluta** atol, cada componente se divide entre atol + rtol·máx(|y_i|, |y_i nuevo|), y `err` es la media cuadrática de esas cocientes. Así, rtol = 10⁻⁶ pide seis cifras en las variables grandes, y atol dice por debajo de qué tamaño una variable te da igual (la siguiente sección explica por qué hace falta).

```python
def preparar(m):
    """Las fracciones de la tabla, pasadas a float una vez (para no calcular con Fraction)."""
    return {"c": [float(x) for x in m["c"]], "a": [[float(x) for x in f] for f in m["a"]],
            "b": [float(x) for x in m["b"]],
            "d": [float(x - y) for x, y in zip(m["b"], m["b_otro"])],
            "q": m["q"], "fsal": m["fsal"]}


def paso_encajado(f, t, y, h, m, k1):
    """Un paso de la pareja m desde (t, y), con k1 = f(t, y) ya calculado."""
    ks = [k1]
    for ci, fila in zip(m["c"][1:], m["a"][1:]):
        yi = tuple(yj + h * sum(a * k[j] for a, k in zip(fila, ks)) for j, yj in enumerate(y))
        ks.append(f(t + ci * h, yi))
    nuevo = tuple(yj + h * sum(b * k[j] for b, k in zip(m["b"], ks)) for j, yj in enumerate(y))
    error = tuple(h * sum(d * k[j] for d, k in zip(m["d"], ks)) for j in range(len(y)))
    return nuevo, error, ks


def norma_error(error, y, nuevo, rtol, atol):
    escalados = [e / (atol + rtol * max(abs(a), abs(b))) for e, a, b in zip(error, y, nuevo)]
    return math.sqrt(sum(x * x for x in escalados) / len(escalados))


SEGURIDAD, CRECE_MAX, MENGUA_MAX = 0.9, 5.0, 0.2


def integrar(f, t0, y0, t_fin, m, rtol, atol, h=0.01):
    """Integra con paso adaptativo. Devuelve los puntos aceptados, evaluaciones y rechazos."""
    t, y, k1 = t0, y0, f(t0, y0)
    puntos, evaluaciones, rechazos = [(t, y)], 1, 0
    while t < t_fin:
        h = min(h, t_fin - t)
        nuevo, error, ks = paso_encajado(f, t, y, h, m, k1)
        evaluaciones += len(m["c"]) - 1
        err = norma_error(error, y, nuevo, rtol, atol)
        factor = SEGURIDAD * err ** (-1 / (m["q"] + 1)) if err > 0 else CRECE_MAX
        if err <= 1:
            t, y = t + h, nuevo
            puntos.append((t, y))
            if m["fsal"]:
                k1 = ks[-1]
            else:
                k1 = f(t, y)
                evaluaciones += 1
            h *= min(CRECE_MAX, max(MENGUA_MAX, factor))
        else:
            rechazos += 1
            h *= max(MENGUA_MAX, factor)
    return puntos, evaluaciones, rechazos


RKF45, DP54 = preparar(FEHLBERG), preparar(DORMAND_PRINCE)
for nombre, m in (("RKF45", RKF45), ("DP54", DP54)):
    for tol in (1e-6, 1e-8, 1e-10):
        puntos, evaluaciones, rechazos = integrar(kepler, 0.0, Y0, PERIODO, m, tol, tol)
        print(nombre, tol, len(puntos) - 1, evaluaciones, rechazos,
              f"{error_orbita(puntos[-1][1]):.1e}")
```

```text
RKF45 1e-06 52 423 22 5.8e-03
RKF45 1e-08 122 833 20 1.1e-04
RKF45 1e-10 302 1823 2 2.8e-06
DP54 1e-06 48 415 21 1.5e-03
DP54 1e-08 113 835 26 1.1e-05
DP54 1e-10 278 1681 2 6.5e-08
```

Con tolerancia 10⁻¹⁰, Dormand-Prince da la vuelta en 278 pasos y 1681 evaluaciones, con un error de 6,5·10⁻⁸: cuarenta veces menos error que RK4 con 32.000 evaluaciones, y diecinueve veces menos trabajo. Fehlberg, con el mismo coste, se equivoca cuarenta veces más, porque avanza con el de orden 4. Los rechazos (20 a 26 con tolerancias moderadas) tiran seis evaluaciones cada uno; el control PI los reduce.

![Órbita elíptica muy alargada en el plano x-y, de x = −1,9 a x = 0,1 y de y = −0,44 a 0,44, con el centro de atracción marcado en el origen, cerca del extremo derecho. Sobre la curva, en azul, los 48 puntos aceptados por Dormand-Prince con tolerancia 10⁻⁶ en una vuelta: muy juntos alrededor del perihelio, a la derecha, donde el cuerpo pasa deprisa, y muy separados en el afelio, a la izquierda. Debajo, una segunda gráfica con el paso h en escala logarítmica, de 10⁻³ a 1, frente al tiempo de 0 a 2π: el paso es de unas centésimas al principio y al final de la vuelta (perihelio) y crece hasta cerca de 0,6 en la mitad (afelio); unas aspas amarillas marcan los 21 pasos rechazados: el primero, en t = 0 (el paso inicial de 0,01 era demasiado largo), y los demás seguidos, uno casi en cada paso, desde t ≈ 4 hasta el final, cuando el cuerpo vuelve a acercarse al perihelio y el paso tiene que encogerse.](figures/15-ode-kepler-steps.svg "El paso de Dormand-Prince sigue a la órbita: corto en el perihelio, largo en el afelio")

El paso inicial, h = 0,01, se elige sin pensar: si es grande, se rechaza y se reduce; si es pequeño, crece ×5 por paso. Las bibliotecas lo estiman con la escala de **y** y de f en el punto de partida, pero cualquier valor razonable se corrige en unos pocos pasos.

## Tolerancias absoluta y relativa

¿Por qué no basta una tolerancia relativa? Toma la descarga del RC de referencia (τ = 1 s) desde 5 V: la tensión va a cero. Con rtol = 10⁻⁶ y atol = 0, el integrador pide seis cifras correctas de un número que se hace cada vez más pequeño: a los 40 s, la tensión es 2·10⁻¹⁷ V y el integrador sigue resolviendo su sexta cifra.

```python
def descarga(t, y):
    return (-y[0],)


for atol in (0.0, 1e-9):
    for t_fin in (10.0, 20.0, 40.0):
        puntos, evaluaciones, _ = integrar(descarga, 0.0, (5.0,), t_fin, DP54, 1e-6, atol)
        print(atol, t_fin, evaluaciones)
```

```text
0.0 10.0 271
0.0 20.0 535
0.0 40.0 1051
1e-09 10.0 265
1e-09 20.0 361
1e-09 40.0 409
```

Sin tolerancia absoluta, el coste crece con el tiempo simulado aunque ya no pase nada; con atol = 1 nV, cuando la tensión baja de unos milivoltios el error permitido se queda en el nanovoltio y el paso crece sin límite. La regla práctica: **rtol** dice cuántas cifras quieres (10⁻³ son tres, lo que usa SPICE con `reltol`), y **atol** es el tamaño, en las unidades de cada variable, por debajo del cual el valor te da igual. SPICE usa `vntol` = 1 µV para las tensiones y `abstol` = 1 pA para las corrientes (capítulo 21 de *Electrónica analógica*): una sola atol para un estado que mezcla voltios y miliamperios está mal elegida para alguna de las dos variables. scipy acepta una atol por componente; si no, cambia de unidades (ejercicio 3).

## Lo que la tolerancia no promete

La tolerancia controla el error **local**, el de cada paso. El error al final, el **global**, es la acumulación de todos ellos, y además cada error se propaga: un cuerpo que sale del perihelio algo más rápido llega tarde al afelio, y no recupera el retraso. La tabla de antes lo enseña: con tolerancia 10⁻⁸, Dormand-Prince termina la vuelta con un error de 1,1·10⁻⁵, mil veces la tolerancia. Al menos el error es casi **proporcional** a la tolerancia (de 10⁻⁶ a 10⁻⁸ baja 140 veces, y de 10⁻⁸ a 10⁻¹⁰, 170), que es lo que permite la comprobación práctica: repite la simulación con la tolerancia dividida entre 10 o 100 y mira cuántas cifras cambian, como el h frente a h/2 del capítulo 17 de *Circuitos*. En el caos (capítulo 18), la proporción se rompe del todo.

![Gráfica logarítmica en los dos ejes: en horizontal, las evaluaciones de f, de 10² a 10⁵; en vertical, el error tras una vuelta de la órbita de Kepler con e = 0,9, de 10⁻¹⁰ a 1. Tres líneas con puntos. RK4 de paso fijo, en gris, baja de 1,8·10⁻² con 4000 evaluaciones a 1,6·10⁻⁷ con 64.000, con pendiente −4. Fehlberg 4(5), en amarillo, y Dormand-Prince 5(4), en azul, con tolerancias de 10⁻⁴ a 10⁻¹¹, quedan muy a la izquierda: la tolerancia baja de izquierda a derecha, y con unas 1700 evaluaciones Fehlberg llega a 3·10⁻⁶ y Dormand-Prince a 6·10⁻⁸, con la línea azul siempre por debajo de la amarilla.](figures/15-ode-work-precision.svg "Error frente a evaluaciones: el paso adaptativo ahorra un orden de magnitud o más")

## Control PI: menos rechazos

La fórmula del paso mira solo el último error y se pasa de largo: cuando el error crece porque el cuerpo se acerca al perihelio, cada paso se elige para el error de ahora y el siguiente ya se queda corto. Visto como un lazo de control (h es la acción, el error la medida y 1 la consigna), la fórmula es un control **integral** sobre el logaritmo del paso, y el remedio clásico es añadir un término **proporcional**, que mira cómo ha cambiado el error. Lo propuso Gustafsson a finales de los años 80, con la teoría de los capítulos 20 y 24 de *Señales y control*:

h_nuevo = h · 0,9 · err_n^(−α) · err_(n−1)^(β)

Con β = 0 es la fórmula de antes con α = 1/(q + 1). El término en err_(n−1) frena el cambio cuando el error ya venía creciendo. Los valores de α y β son una elección; en mis pruebas, α = 0,7/5 y β = 0,4/5 funcionan bien con Dormand-Prince:

```python
def integrar_pi(f, t0, y0, t_fin, m, rtol, atol, h=0.01, alfa=0.14, beta=0.08):
    t, y, k1 = t0, y0, f(t0, y0)
    puntos, evaluaciones, rechazos, err_previo = [(t, y)], 1, 0, 1.0
    while t < t_fin:
        h = min(h, t_fin - t)
        nuevo, error, ks = paso_encajado(f, t, y, h, m, k1)
        evaluaciones += len(m["c"]) - 1
        err = max(norma_error(error, y, nuevo, rtol, atol), 1e-10)
        if err <= 1:
            t, y, k1 = t + h, nuevo, ks[-1]          # Dormand-Prince: FSAL
            puntos.append((t, y))
            h *= min(CRECE_MAX, max(MENGUA_MAX, SEGURIDAD * err ** -alfa * err_previo ** beta))
            err_previo = err
        else:
            rechazos += 1
            h *= max(MENGUA_MAX, SEGURIDAD * err ** (-1 / (m["q"] + 1)))
    return puntos, evaluaciones, rechazos


for metodo in (integrar, integrar_pi):
    puntos, evaluaciones, rechazos = metodo(kepler, 0.0, Y0, 10 * PERIODO, DP54, 1e-8, 1e-8)
    print(metodo.__name__, len(puntos) - 1, evaluaciones, rechazos)
```

```text
integrar 1126 8227 245
integrar_pi 1384 8497 32
```

En diez vueltas, el control PI rechaza 32 pasos en lugar de 245 con casi el mismo número de evaluaciones: da más pasos, algo más cortos, y casi todos buenos. El coste es parecido, pero el paso es más suave.

## Salida densa: valores entre los pasos

Un integrador adaptativo devuelve la solución en los instantes que él eligió, no en los que tú quieres. Si necesitas la posición del cometa cada día, o el instante exacto en que una tensión cruza un umbral (la detección de eventos del capítulo 5), hay que **interpolar** entre pasos. La interpolación lineal tiene un error de orden h², muy por encima del de un método de orden 5. La mejora barata es la **interpolación de Hermite** cúbica: en cada extremo del paso conoces el valor **y** y la pendiente f(t, **y**), que con FSAL ya está calculada, y hay un único polinomio de grado 3 que encaja con los cuatro datos. Su error es de orden h⁴.

Pruébalo con un evento cuyo instante se conoce exactamente: el primer cruce de x = 0. En una órbita de Kepler, el ángulo auxiliar E del punto cumple cos E = e cuando x = 0, y el tiempo sale de la **ecuación de Kepler**, t = E − e·sen E (con nuestras unidades):

```python
def hermite(ta, ya, fa, tb, yb, fb, t):
    h, s = tb - ta, (t - ta) / (tb - ta)
    h00, h10 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s
    h01, h11 = -2 * s**3 + 3 * s**2, s**3 - s**2
    return tuple(h00 * a + h10 * h * da + h01 * b + h11 * h * db
                 for a, da, b, db in zip(ya, fa, yb, fb))


def primer_cruce(puntos, f, interpolar):
    """Instante en que la componente 0 cambia de signo por primera vez (bisección)."""
    for (ta, ya), (tb, yb) in zip(puntos, puntos[1:]):
        if (ya[0] > 0) != (yb[0] > 0):
            fa, fb = f(ta, ya), f(tb, yb)
            lo, hi = ta, tb
            for _ in range(60):
                medio = (lo + hi) / 2
                if (interpolar(ta, ya, fa, tb, yb, fb, medio)[0] > 0) == (ya[0] > 0):
                    lo = medio
                else:
                    hi = medio
            return lo, tb - ta


def lineal(ta, ya, fa, tb, yb, fb, t):
    s = (t - ta) / (tb - ta)
    return tuple(a + s * (b - a) for a, b in zip(ya, yb))


anomalia = math.acos(E)
t_exacto = anomalia - E * math.sin(anomalia)
puntos, _, _ = integrar(kepler, 0.0, Y0, PERIODO, DP54, 1e-8, 1e-8)
for interpolar in (lineal, hermite):
    t_cruce, h = primer_cruce(puntos, kepler, interpolar)
    print(interpolar.__name__, f"{abs(t_cruce - t_exacto):.0e}", round(h, 4))
```

```text
lineal 1e-07 0.0056
hermite 2e-10 0.0056
```

Con la recta, el instante del cruce se equivoca en 10⁻⁷; con Hermite, en 2·10⁻¹⁰, del orden del error de la propia integración, y sin evaluar f ni una vez más. Las bibliotecas van un paso más allá: Dormand-Prince tiene una interpolación de orden 4 propia, construida con las mismas siete etapas k_i del paso, sin evaluaciones nuevas. La idea es la misma: el paso ya ha hecho el trabajo de saber cómo es la solución por dentro, y la salida densa lo aprovecha.

## Con el ordenador: un RC con onda cuadrada

Las fuentes de un circuito real tienen escalones: un reloj, una señal PWM, un pulsador. Alimenta el RC de referencia con una onda cuadrada de 0 y 5 V y periodo 2 s (1 s arriba, 1 s abajo) y simula 10 s. Cada flanco es una discontinuidad de f, y en el paso que la contiene ninguna serie de Taylor vale: el método no tiene orden. El integrador lo detecta como un error enorme, rechaza, reduce el paso y vuelve a intentarlo, hasta que el paso que contiene el flanco es tan corto que su error, ahora de orden h y no h⁵, entra en la tolerancia. Funciona, pero cuesta. La alternativa es la que usa SPICE con sus *breakpoints* (capítulo 17 de *Circuitos*): si sabes dónde están los flancos, **para justo en cada uno** y vuelve a empezar con la fuente nueva.

```python
TAU, V_ALTO = 1.0, 5.0


def nivel(t):
    return V_ALTO if t % 2.0 < 1.0 else 0.0


def rc_cuadrada(t, y):
    return ((nivel(t) - y[0]) / TAU,)


def exacta(t_fin):
    v, t = 0.0, 0.0
    while t < t_fin:
        tramo = min(1.0, t_fin - t)
        v = nivel(t) + (v - nivel(t)) * math.exp(-tramo / TAU)
        t += tramo
    return v


puntos, evaluaciones, rechazos = integrar(rc_cuadrada, 0.0, (0.0,), 10.0, DP54, 1e-6, 1e-6)
print("de seguido", evaluaciones, rechazos, f"{abs(puntos[-1][1][0] - exacta(10.0)):.0e}")

y, evaluaciones, rechazos, h = (0.0,), 0, 0, 0.01
for k in range(10):
    u = nivel(float(k))
    tramo = integrar(lambda t, y, u=u: ((u - y[0]) / TAU,), float(k), y, k + 1.0,
                     DP54, 1e-6, 1e-6, h)
    y, evaluaciones, rechazos = tramo[0][-1][1], evaluaciones + tramo[1], rechazos + tramo[2]
    h = tramo[0][-1][0] - tramo[0][-2][0]
print("con cortes", evaluaciones, rechazos, f"{abs(y[0] - exacta(10.0)):.0e}")
```

```text
de seguido 2095 202 1e-04
con cortes 328 0 3e-07
```

Integrar de seguido cuesta 2095 evaluaciones, rechaza 202 pasos (veinte por flanco) y termina con un error de 10⁻⁴, cien veces la tolerancia: el error de los pasos que contienen un flanco no se parece al que estima la pareja. Cortando en los flancos, cada tramo es una ecuación suave: 328 evaluaciones, ningún rechazo y un error de 3·10⁻⁷. La función de cada tramo fija el nivel con el valor del principio, porque la última etapa evalúa f justo en el flanco siguiente, y `nivel(t)` vería ya la fuente nueva. Si no sabes dónde están las discontinuidades (un diodo que empieza a conducir, un interruptor que depende del estado), la detección de eventos con la salida densa sirve para encontrarlas y parar en ellas.

!!! nota "Lo mismo con scipy"
    `solve_ivp` usa por defecto `RK45`, que es Dormand-Prince con el mismo control del paso (sin PI), y ofrece `DOP853`, una pareja de órdenes 8(5,3) de los mismos autores. Con la órbita de Kepler y las tolerancias de antes:

    ```py
    from scipy.integrate import solve_ivp

    for metodo in ("RK45", "DOP853"):
        s = solve_ivp(kepler, (0, PERIODO), Y0, method=metodo, rtol=1e-8, atol=1e-8)
        print(metodo, s.nfev, len(s.t) - 1, f"{error_orbita(s.y[:, -1]):.1e}")
    ```

    ```text
    RK45 818 113 1.1e-05
    DOP853 710 42 5.5e-07
    ```

    Los 113 pasos y el error de 1,1·10⁻⁵ de `RK45` coinciden con los del integrador de este capítulo (818 evaluaciones frente a 835: difieren en cómo eligen el primer paso). El método de orden 8 da veinte veces menos error con menos evaluaciones: con tolerancias exigentes, más orden compensa.

## Resumen

- Con paso fijo, el paso tiene que ser el que exige el tramo más difícil, y casi todo el trabajo se va en tramos que no lo necesitan. En la órbita de Kepler con e = 0,9, el 98 % de los pasos de RK4 sobra.
- Una **pareja encajada** son dos métodos de órdenes q y q + 1 con las mismas etapas: su diferencia estima el error local del de orden q sin evaluaciones extra.
- **Fehlberg 4(5)** (1969) avanza con el de orden 4; **Dormand-Prince 5(4)** (1980), el de `ode45` y `RK45`, avanza con el de orden 5 (extrapolación local) y, por ser **FSAL**, cuesta 6 evaluaciones por paso. Sus tablas se comprueban con las 17 condiciones de orden y `Fraction`.
- El **control del paso**: h_nuevo = h·0,9·err^(−1/(q+1)), limitado entre ×0,2 y ×5, rechazando el paso si err > 1. El control **PI** añade err_(n−1)^β y reduce mucho los rechazos.
- **rtol** fija las cifras; **atol**, el tamaño por debajo del cual una variable no importa, en sus unidades. Sin atol, una variable que tiende a cero dispara el coste.
- La tolerancia controla el error **local**; el global puede ser mucho mayor, aunque suele ser proporcional a ella. Se comprueba repitiendo con una tolerancia menor.
- La **salida densa** (Hermite cúbica, o la interpolación propia de la pareja) da valores entre pasos y eventos con la precisión del método. En las **discontinuidades** conocidas, lo eficaz es parar en ellas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un paso de Dormand-Prince da err = 4. ¿Se acepta? ¿Con qué paso se repite? ¿Y si err = 0,01?</summary>

Con err = 4 > 1 se rechaza, y se repite con 0,9·4^(−1/5) ≈ 0,68 veces el paso. Si el error crece como h⁵, eso lo divide entre 0,68⁻⁵ ≈ 6,8: 4/6,8 ≈ 0,59, con margen bajo 1. Con err = 0,01 se acepta, y el siguiente paso es 0,9·0,01^(−1/5) ≈ 2,26 veces más largo. Con err = 10⁻¹⁰ el factor saldría 90 y el límite lo deja en 5: una estimación casi nula suele significar una zona sin curvatura, no que se pueda saltar media órbita.

</details>

<details class="ej" markdown="1">
<summary>2. Comprueba la tabla de Bogacki-Shampine 3(2), la de <code>ode23</code> de MATLAB: c = (0, 1/2, 3/4, 1), a₂₁ = 1/2, a₃₂ = 3/4, fila 4 = (2/9, 1/3, 4/9), b = (2/9, 1/3, 4/9, 0) y b̂ = (7/24, 1/4, 1/3, 1/8). Después estropea un coeficiente de Dormand-Prince y mira qué dice <code>orden</code>. Por último, compara su coste con el de Dormand-Prince en la órbita.</summary>

La fila 4 de a coincide con b: también es FSAL, con 3 evaluaciones por paso. Avanza con el de orden 3, así que q = 2.

```python
BOGACKI = {"c": [0, Fr(1, 2), Fr(3, 4), 1],
           "a": [[], [Fr(1, 2)], [0, Fr(3, 4)], [Fr(2, 9), Fr(1, 3), Fr(4, 9)]],
           "b": [Fr(2, 9), Fr(1, 3), Fr(4, 9), 0], "b_otro": [Fr(7, 24), Fr(1, 4), Fr(1, 3), Fr(1, 8)],
           "q": 2, "fsal": True}
print(orden(BOGACKI["c"], BOGACKI["a"], BOGACKI["b"]), orden(BOGACKI["c"], BOGACKI["a"], BOGACKI["b_otro"]))  # => 3 2
roto = [fila[:] for fila in DORMAND_PRINCE["a"]]
roto[3] = [Fr(44, 45), Fr(-56, 15) + Fr(1, 1000), Fr(32, 9) - Fr(1, 1000)]    # la fila sigue sumando 4/5
print(orden(DORMAND_PRINCE["c"], roto, DORMAND_PRINCE["b"]))  # => 2
BS23 = preparar(BOGACKI)
for tol in (1e-4, 1e-8):
    costes = [integrar(kepler, 0.0, Y0, PERIODO, m, tol, tol)[1] for m in (BS23, DP54)]
    print(tol, costes)
```

```text
0.0001 [337, 205]
1e-08 [4663, 835]
```

Al cambiar a₄₂ y a₄₃ en una milésima, la fila sigue sumando c₄, pero la tabla pasa de orden 5 a orden 2: cambia (A·**c**)₄ y deja de cumplirse **b**·A·**c** = 1/6, la primera condición en la que entra A·**c**. En la órbita, con tolerancia 10⁻⁴, Bogacki-Shampine cuesta un 60 % más que Dormand-Prince, y con 10⁻⁸, más de cinco veces: los métodos de orden bajo solo compensan con tolerancias poco exigentes (o cuando cada paso necesita además resolver algo caro, como en los métodos implícitos del capítulo 16).
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: simula el RLC de referencia con R = 20 Ω y un escalón de 1 V durante 2 ms, con el estado (i en amperios, v en voltios) y rtol = atol = 10⁻³. ¿Qué error comete en la corriente? Repite con la corriente en miliamperios.</summary>

La corriente oscila con un pico de unos 10 mA (1 V entre ω0·L = 100 Ω, algo menos por el amortiguamiento). Con atol = 10⁻³ en amperios, el integrador da por bueno cualquier error en la corriente por debajo de 1 mA, el 10 % de la señal; la tensión, que llega a casi 2 V, sí está controlada. En miliamperios (i_mA = 1000·i, y la ecuación de la bobina se multiplica por 1000), las dos variables tienen tamaños de orden 1. La solución exacta es la del capítulo 6.

```python
L_RLC, C_RLC, R_RLC = 10e-3, 1e-6, 20.0
alfa_rlc, w0 = R_RLC / (2 * L_RLC), 1 / math.sqrt(L_RLC * C_RLC)
wd = math.sqrt(w0**2 - alfa_rlc**2)


def corriente_exacta(t):
    return math.exp(-alfa_rlc * t) * math.sin(wd * t) / (wd * L_RLC)


def rlc_amperios(t, y):
    i, v = y
    return ((1.0 - R_RLC * i - v) / L_RLC, i / C_RLC)


def rlc_miliamperios(t, y):
    i_ma, v = y
    return (1000 * (1.0 - R_RLC * i_ma / 1000 - v) / L_RLC, i_ma / 1000 / C_RLC)


for f, escala in ((rlc_amperios, 1.0), (rlc_miliamperios, 1000.0)):
    puntos, evaluaciones, _ = integrar(f, 0.0, (0.0, 0.0), 2e-3, DP54, 1e-3, 1e-3, h=1e-6)
    peor = max(abs(y[0] / escala - corriente_exacta(t)) for t, y in puntos)
    print(f.__name__, evaluaciones, f"{peor * 1000:.3f} mA")
```

```text
rlc_amperios 127 0.091 mA
rlc_miliamperios 163 0.018 mA
```

En amperios, el error en la corriente llega a 0,09 mA, más de un 1 % de su pico de 8,6 mA, y el integrador cree que va sobrado. En miliamperios cuesta un 30 % más de evaluaciones (ahora la corriente también cuenta), pero el error baja cinco veces. Es el mismo problema que resuelve SPICE con dos tolerancias absolutas (1 µV y 1 pA) y que `solve_ivp` resuelve aceptando una `atol` distinta por componente.
</details>
