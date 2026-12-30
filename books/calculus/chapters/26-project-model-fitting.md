# Proyecto: ajustar un modelo a medidas con ruido

Has montado el RC de referencia, lo has conectado a la fuente de 5 V y has registrado la tensión del condensador con un osciloscopio: 41 muestras, una cada 0,1 s, durante 4 s. La curva se parece a la carga del capítulo 1, pero los puntos bailan unos 50 mV arriba y abajo por el ruido, y el condensador de 100 µF tiene una tolerancia del ±20 %. ¿Cuál es su constante de tiempo de verdad? ¿Y la tensión final, que tampoco es exactamente 5 V si la fuente o la sonda tienen su error? Y, sobre todo, ¿con qué precisión puedes dar esos dos números a partir de esas medidas?

Es un problema de **ajuste**: encontrar los parámetros V y τ del modelo v(t) = V·(1 − e^(−t/τ)) que mejor explican las medidas. «Mejor» se concreta como en el capítulo 22: el que hace mínima la media de los cuadrados de los **residuos**, las diferencias entre lo medido y lo que predice el modelo. Ese capítulo resolvió el caso de una recta con las ecuaciones normales, que allí eran lineales. Aquí el modelo **no es lineal** en τ, y no hay fórmula: hay que buscar el mínimo paso a paso. Vas a programar todo el proceso, que es el mismo que hay detrás de cualquier herramienta de ajuste de curvas y, a otra escala, del entrenamiento de un modelo de aprendizaje automático: generar medidas sintéticas con ruido conocido (para poder comprobar el resultado), calcular el coste y su gradiente con la diferenciación automática del capítulo 9, bajar con el **descenso de gradiente** del capítulo 22, bajar mucho más deprisa con el método de **Gauss-Newton**, y estimar la **incertidumbre** de los parámetros ajustados con la propagación de errores del capítulo 21.

Repasa antes el proyecto del capítulo 9 (las clases `Var` y `gradiente`), el descenso de gradiente y el número de condición del capítulo 22, la aproximación lineal del capítulo 8 y la propagación de errores del capítulo 21.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`, `random`) y el código del capítulo 9 que tienes más abajo.

## Qué vas a construir

Siete funciones. El uso final, con las medidas del enunciado (el condensador real resulta tener 110 µF, así que τ = 1,1 s, y el ruido tiene una desviación típica de 50 mV):

```py
medidas = medidas_sinteticas(5.0, 1.1, 0.05)            # 41 puntos (t, v), semilla 2026
inicio = estimacion_inicial(medidas)                    # (4.817, 1.1): a ojo, desde los datos
v_final, tau, iteraciones = gauss_newton(medidas, inicio)
print(round(v_final, 3), round(tau, 3), iteraciones)    # 5.0 1.106 6
s_v, s_tau, correlacion, s_ruido = incertidumbre(medidas, v_final, tau)
print(round(s_v, 3), round(s_tau, 3))                   # 0.023 0.015: τ = 1,106 ± 0,015 s
```

- `medidas_sinteticas(v_final, tau, sigma, n=41, dt=0.1, semilla=2026) -> list[tuple[float, float]]`: n puntos (t, v) con t = k·dt para k = 0, 1, …, n − 1 y v = V·(1 − e^(−t/τ)) más un ruido gaussiano de media 0 y desviación típica `sigma`. El ruido sale de un generador propio, `random.Random(semilla)`, con una llamada a `gauss(0.0, sigma)` por punto y en ese orden: así las medidas son siempre las mismas, en cualquier ordenador.
- `modelo(t, v_final, tau)`: V·(1 − e^(−t/τ)). Tiene que funcionar con números normales y con objetos `Var` en `v_final` y `tau`, para poder derivarlo.
- `coste(v_final, tau, medidas) -> float` (o `Var`): la media de los cuadrados de los residuos, (1/n)·Σ (vₖ − modelo(tₖ))², el error cuadrático medio.
- `estimacion_inicial(medidas) -> (v_final, tau)`: un punto de partida razonable sacado de los datos sin ajustar nada: la tensión final es la media de las cinco últimas medidas, y τ es el primer instante en que la tensión llega al 63,2 % de ese valor, 1 − e^(−1) (la regla de *Circuitos*: en t = τ, la carga va por el 63 %).
- `descenso_gradiente(medidas, inicio, paso, iteraciones) -> list[tuple[float, float]]`: el descenso de gradiente sobre el coste, con el paso fijo dado; devuelve todos los puntos (V, τ) visitados, empezando por `inicio` (iteraciones + 1 puntos).
- `gauss_newton(medidas, inicio, tol=1e-10, max_iter=50) -> (v_final, tau, iteraciones)`: el método de Gauss-Newton. Para cuando los dos parámetros cambian, en una iteración, menos de `tol` veces su valor, o tras `max_iter` iteraciones. Si las medidas no permiten distinguir los dos parámetros (la matriz del sistema es singular), lanza `ValueError`.
- `incertidumbre(medidas, v_final, tau) -> (s_v, s_tau, correlacion, s_ruido)`: las desviaciones típicas estimadas de los dos parámetros ajustados, el coeficiente de correlación entre ellos y el ruido estimado a partir de los residuos.

![Dos gráficas, una encima de otra, con el tiempo de 0 a 4 s en horizontal. Arriba, la tensión de 0 a 6 V: las 41 medidas son puntos negros que siguen una curva de carga que sube deprisa al principio y se acerca a 5 V, desviándose de ella unas centésimas de voltio arriba y abajo; sobre ellos, la curva azul del ajuste, con V = 5,000 V y τ = 1,106 s, y debajo de ella, casi tapada, la curva verdadera en gris discontinuo, con V = 5 V y τ = 1,1 s. Abajo, los residuos (medida menos ajuste) de −0,2 a 0,2 V: un palito vertical por medida, repartidos sin ningún patrón por encima y por debajo de cero, casi todos dentro de ±0,1 V; el mayor, de unos −0,18 V, en t = 2,7 s.](figures/26-fit-residuals.svg "Las medidas sintéticas, el ajuste por mínimos cuadrados y sus residuos, que no deben tener ningún patrón")

Los residuos de un buen ajuste parecen ruido: sin tendencia, sin curvatura, sin rachas largas del mismo signo. Si el modelo estuviera mal (por ejemplo, si el condensador tuviera una fuga y la curva no llegara a una asíntota), los residuos tendrían forma, y esa forma diría qué le falta al modelo.

El código del capítulo 9 que necesitas, reducido al modo inverso (la clase `Var` sin cambios; `exp` solo para `Var` y números; sin `Dual`, `log` ni el resto de funciones):

```python
import math
import random


class Var:
    """Nodo del grafo de cálculo: guarda su valor, sus padres con la derivada local y su grad."""

    def __init__(self, valor, padres=()):
        self.valor = float(valor)
        self.padres = padres            # tuplas (Var, ∂este/∂padre)
        self.grad = 0.0

    def __repr__(self):
        return f"Var({self.valor!r}, grad={self.grad!r})"

    def __add__(self, otro):
        if isinstance(otro, Var):
            return Var(self.valor + otro.valor, ((self, 1.0), (otro, 1.0)))
        return Var(self.valor + otro, ((self, 1.0),))

    __radd__ = __add__

    def __neg__(self):
        return Var(-self.valor, ((self, -1.0),))

    def __sub__(self, otro):
        return self + (-otro)

    def __rsub__(self, otro):
        return (-self) + otro

    def __mul__(self, otro):
        if isinstance(otro, Var):
            return Var(self.valor * otro.valor, ((self, otro.valor), (otro, self.valor)))
        return Var(self.valor * otro, ((self, otro),))

    __rmul__ = __mul__

    def __truediv__(self, otro):
        if isinstance(otro, Var):
            return self * otro ** -1
        return self * (1 / otro)

    def __rtruediv__(self, otro):
        return otro * self ** -1

    def __pow__(self, n):
        return Var(self.valor ** n, ((self, n * self.valor ** (n - 1)),))

    def backward(self):
        """Pone grad = ∂self/∂nodo en todos los nodos de los que depende self."""
        orden, vistos, pila = [], set(), [(self, False)]
        while pila:                              # recorrido en profundidad sin recursión
            nodo, terminado = pila.pop()
            if terminado:
                orden.append(nodo)
            elif nodo not in vistos:
                vistos.add(nodo)
                pila.append((nodo, True))
                pila.extend((padre, False) for padre, _ in nodo.padres)
        for nodo in orden:
            nodo.grad = 0.0
        self.grad = 1.0
        for nodo in reversed(orden):             # de la salida hacia las entradas
            for padre, local in nodo.padres:
                padre.grad += local * nodo.grad


def exp(x):
    if isinstance(x, Var):
        return Var(math.exp(x.valor), ((x, math.exp(x.valor)),))
    return math.exp(x)


def gradiente(f, *valores):
    """Valor de f y lista de sus derivadas parciales, en modo inverso (una pasada hacia atrás)."""
    entradas = [Var(v) for v in valores]
    salida = f(*entradas)
    salida.backward()
    return salida.valor, [x.grad for x in entradas]
```

## Las pruebas

Cópialas a tu archivo, debajo del código del capítulo 9 (usan `gradiente` y `math`), y llama a `comprobar(medidas_sinteticas, modelo, coste, estimacion_inicial, descenso_gradiente, gauss_newton, incertidumbre)` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella. Como las medidas tienen ruido, muchas pruebas no comparan con un valor exacto sino con un margen: el de lo que el ruido permite.

```python
def comprobar(medidas_sinteticas, modelo, coste, estimacion_inicial, descenso_gradiente,
              gauss_newton, incertidumbre):
    def cerca(a, b, tol):
        return abs(a - b) <= tol

    # Etapa 1: medidas sintéticas
    exactas = medidas_sinteticas(5.0, 1.0, 0.0, n=3, dt=1.0)
    assert [t for t, _ in exactas] == [0.0, 1.0, 2.0]
    assert all(cerca(v, 5 * (1 - math.exp(-t)), 1e-12) for t, v in exactas)
    medidas = medidas_sinteticas(5.0, 1.1, 0.05)
    assert len(medidas) == 41 and cerca(medidas[-1][0], 4.0, 1e-12)
    assert medidas == medidas_sinteticas(5.0, 1.1, 0.05)
    assert medidas != medidas_sinteticas(5.0, 1.1, 0.05, semilla=7)
    muchas = medidas_sinteticas(5.0, 1.1, 0.05, n=2000, dt=0.01)
    ruido = [v - 5.0 * (1 - math.exp(-t / 1.1)) for t, v in muchas]
    media = sum(ruido) / len(ruido)
    assert abs(media) < 0.005 and cerca(math.sqrt(sum((r - media) ** 2 for r in ruido) / 1999), 0.05, 0.005)

    # Etapa 2: el modelo y el coste, también con Var
    assert cerca(modelo(1.1, 5.0, 1.1), 5 * (1 - math.exp(-1)), 1e-12)
    valor, (d_v, d_tau) = gradiente(lambda a, b: modelo(0.5, a, b), 5.0, 1.1)
    assert cerca(d_v, 1 - math.exp(-0.5 / 1.1), 1e-12)
    assert cerca(d_tau, -5.0 * 0.5 / 1.1 ** 2 * math.exp(-0.5 / 1.1), 1e-12)
    assert cerca(coste(5.0, 1.0, exactas), 0.0, 1e-20)
    assert cerca(coste(5.0, 1.1, medidas), 0.0025, 0.0015)
    _, (g_v, g_tau) = gradiente(lambda a, b: coste(a, b, medidas), 4.0, 0.8)
    h = 1e-6
    assert cerca(g_v, (coste(4.0 + h, 0.8, medidas) - coste(4.0 - h, 0.8, medidas)) / (2 * h), 1e-6)
    assert cerca(g_tau, (coste(4.0, 0.8 + h, medidas) - coste(4.0, 0.8 - h, medidas)) / (2 * h), 1e-6)

    # Etapa 3: la estimación inicial
    v0, tau0 = estimacion_inicial(medidas)
    assert cerca(v0, 5.0, 0.3) and cerca(tau0, 1.1, 0.2)
    v0, tau0 = estimacion_inicial(medidas_sinteticas(3.0, 0.5, 0.0))
    assert cerca(v0, 3.0, 0.01) and cerca(tau0, 0.5, 0.1 + 1e-9)

    # Etapa 4: el descenso de gradiente
    camino = descenso_gradiente(medidas, (4.0, 0.5), 0.3, 300)
    assert len(camino) == 301 and camino[0] == (4.0, 0.5)
    costes = [coste(a, b, medidas) for a, b in camino]
    assert all(c1 <= c0 + 1e-12 for c0, c1 in zip(costes, costes[1:]))
    v_gd, tau_gd = camino[-1]

    # Etapa 5: Gauss-Newton
    v_gn, tau_gn, iteraciones = gauss_newton(medidas, estimacion_inicial(medidas))
    assert iteraciones <= 10
    assert cerca(v_gn, v_gd, 1e-4) and cerca(tau_gn, tau_gd, 1e-4)
    _, (g_v, g_tau) = gradiente(lambda a, b: coste(a, b, medidas), v_gn, tau_gn)
    assert abs(g_v) < 1e-9 and abs(g_tau) < 1e-9
    v_e, tau_e, _ = gauss_newton(exactas, (4.0, 0.7))
    assert cerca(v_e, 5.0, 1e-9) and cerca(tau_e, 1.0, 1e-9)
    try:
        gauss_newton([(0.0, 0.0), (0.0, 0.1)], (5.0, 1.0))
        assert False, "con todas las medidas en t = 0 no se puede ajustar nada"
    except ValueError:
        pass

    # Etapa 6: la incertidumbre
    s_v, s_tau, rho, s_ruido = incertidumbre(medidas, v_gn, tau_gn)
    assert cerca(s_ruido, 0.05, 0.015) and 0 < rho < 1
    assert cerca(tau_gn, 1.1, 3 * s_tau) and cerca(v_gn, 5.0, 3 * s_v)
    densas = medidas_sinteticas(5.0, 1.1, 0.05, n=161, dt=0.025)
    v_d, tau_d, _ = gauss_newton(densas, estimacion_inicial(densas))
    assert 0.35 < incertidumbre(densas, v_d, tau_d)[1] / s_tau < 0.65
    ajustes = [gauss_newton(m, estimacion_inicial(m))[1]
               for m in (medidas_sinteticas(5.0, 1.1, 0.05, semilla=s) for s in range(40))]
    media = sum(ajustes) / len(ajustes)
    dispersion = math.sqrt(sum((x - media) ** 2 for x in ajustes) / (len(ajustes) - 1))
    assert 0.6 < dispersion / s_tau < 1.6
    return "todas las pruebas superadas"
```

La última prueba es la más interesante: repite el experimento 40 veces con ruidos distintos (otras semillas), ajusta τ en cada uno y comprueba que la dispersión de esos 40 valores se parece a la incertidumbre que tu función calcula **a partir de un solo experimento**. Es lo que significa una incertidumbre: cuánto cambiaría el resultado si repitieras la medida.

## Etapa 1: medidas sintéticas

Antes de ajustar medidas reales conviene ajustar medidas **inventadas**, de las que conoces la respuesta: si el ajuste no recupera V = 5 y τ = 1,1 a partir de datos generados con esos valores, el fallo está en tu código, no en el circuito. Genera los puntos con un `random.Random(semilla)` propio y no con las funciones del módulo `random` (que comparten un estado global: cualquier otra parte del programa que pida un número aleatorio cambiaría tus medidas).

<details class="ej" markdown="1">
<summary>Pista: el ruido gaussiano</summary>

`azar.gauss(0.0, sigma)` devuelve un número de una distribución normal de media 0 y desviación típica sigma: dos tercios de las veces cae entre −sigma y +sigma, y casi nunca más allá de tres sigmas. Es el modelo habitual del ruido de un instrumento (lo verás con detalle en *Probabilidad y procesos aleatorios*). Con sigma = 0 devuelve exactamente 0, y las medidas son el modelo puro: así son las de la primera prueba. Llama a `gauss` una vez por punto, en orden de k creciente, para que tus medidas sean las mismas que las de la solución.
</details>

## Etapa 2: el modelo y el coste

El modelo tiene que servir para dos cosas: calcular con números y construir el grafo de `Var` para derivar. Si lo escribes con la `exp` del código del capítulo 9 (que acepta las dos cosas) y con operaciones normales, funciona igual con un `float` que con un `Var`. El coste es la media de los cuadrados de los residuos; con `sum` sobre `Var` funciona tal cual, porque `0 + Var` usa `__radd__`.

El coste es una función de **dos** variables, V y τ, como las del capítulo 21: una superficie con forma de valle cuyo fondo es la respuesta. Su gradiente, que vas a necesitar para bajar por él, sale de `gradiente(lambda a, b: coste(a, b, medidas), V, τ)`: una pasada hacia atrás por el grafo da las dos derivadas parciales a la vez, sean cuantas sean las medidas.

<details class="ej" markdown="1">
<summary>Pista: comprobar las derivadas</summary>

La prueba compara el gradiente automático con diferencias centradas (capítulo 5). Si no coinciden, lo más probable es que el modelo tenga una operación que no pasa por `Var`: por ejemplo, `math.exp` en lugar de `exp`, que convierte el `Var` en un número y corta el grafo (en ese caso, `math.exp` falla con un `TypeError`, porque no sabe qué hacer con un `Var`). La derivada respecto de τ, a mano, es −V·(t/τ²)·e^(−t/τ): negativa, porque una τ mayor hace la carga más lenta y baja la tensión en cada instante.
</details>

## Etapa 3: la estimación inicial

Los dos métodos de las etapas siguientes bajan desde un punto de partida, y los dos lo agradecen si el punto está cerca: el descenso tarda menos, y Gauss-Newton, que se basa en una aproximación lineal (capítulo 8), puede incluso no converger si empieza demasiado lejos. Un ingeniero no empieza un ajuste a ciegas: mira la curva. La tensión final es aproximadamente lo que vale al final, y τ es el instante en que la curva va por el 63 %.

<details class="ej" markdown="1">
<summary>Pista: por qué la media de las últimas medidas</summary>

Con una sola medida, el ruido de esa medida (±50 mV) entra entero en la estimación; con la media de cinco, el ruido se reduce a un factor √5 menos. Pero promediar más tampoco es gratis: si las medidas de la cola todavía están subiendo (si la medida acaba antes de 4 o 5 τ), la media se queda por debajo de la tensión final. Para una estimación inicial basta; el ajuste corregirá ese sesgo. Busca τ con un recorrido de las medidas en orden hasta la primera que supere el 63,2 % de la tensión final estimada: la resolución es la separación entre medidas, 0,1 s, y no hace falta más.
</details>

## Etapa 4: el descenso de gradiente

Aplica el descenso de gradiente del capítulo 22: en cada iteración, calcula el gradiente del coste en el punto actual y da un paso en sentido contrario, (V, τ) ← (V, τ) − paso·∇coste. Guarda todos los puntos: los usarás para ver cómo baja el coste y para compararlo con Gauss-Newton.

<details class="ej" markdown="1">
<summary>Pista: qué paso elegir</summary>

El capítulo 22 da el límite: el paso tiene que ser menor que 2/L, donde L es la curvatura más fuerte del coste cerca del mínimo. Aquí no hace falta calcularla: prueba con 0,1, 0,3, 0,5 y 1,0 desde (4, 0,5) y mira el coste al final de 100 iteraciones. Con los pasos pequeños baja, cada vez más despacio; con el mayor, el coste no baja o se dispara. La prueba usa 0,3 durante 300 iteraciones y exige que el coste no suba nunca (con un margen de 10⁻¹², porque al final las diferencias son del orden del redondeo de la coma flotante).
</details>

## Etapa 5: Gauss-Newton

El descenso de gradiente solo usa la pendiente del coste. Gauss-Newton aprovecha la **forma** del problema: el coste es una suma de cuadrados de residuos, y cada residuo depende de los parámetros a través del modelo. La idea es la aproximación lineal del capítulo 8, en dos variables (el plano tangente del capítulo 21): cerca del punto actual (V, τ), el modelo en cada instante tₖ se parece a

modelo(tₖ, V + ΔV, τ + Δτ) ≈ modelo(tₖ, V, τ) + Jₖ₁·ΔV + Jₖ₂·Δτ

con Jₖ₁ = ∂modelo/∂V y Jₖ₂ = ∂modelo/∂τ en el instante tₖ. Con esa aproximación, cada residuo es **lineal** en (ΔV, Δτ), el coste es una función de segundo grado y su mínimo se calcula como el de la recta del capítulo 22: resolviendo un sistema de dos ecuaciones lineales, las **ecuaciones normales**,

(JᵀJ)·Δ = Jᵀr

donde J es la tabla de n filas y dos columnas con las derivadas (la **jacobiana**), r es la lista de residuos, JᵀJ es la matriz 2 × 2 con las sumas Σ Jₖ₁², Σ Jₖ₁·Jₖ₂ y Σ Jₖ₂², y Jᵀr es el par de sumas Σ Jₖ₁·rₖ y Σ Jₖ₂·rₖ. Se resuelve el sistema, se suma Δ a los parámetros y se repite, porque el modelo no era lineal de verdad y la aproximación solo vale cerca.

![Mapa de curvas de nivel del coste, con la tensión final V de 3,8 a 5,8 V en horizontal y la constante de tiempo τ de 0,4 a 1,6 s en vertical: elipses grises alargadas e inclinadas hacia arriba a la derecha, cada vez más pequeñas, alrededor del mínimo, un punto negro en (5,0 V; 1,106 s). Desde el punto de inicio (4 V; 0,5 s) salen dos caminos. En azul, el descenso de gradiente con paso 0,3: los primeros pasos van en zigzag, a (4,13; 0,72) y a (4,30; 0,69), y después avanza con pasos cada vez más cortos por el fondo del valle, con 60 puntos que se amontonan antes de llegar al mínimo. En amarillo, Gauss-Newton: un salto recto a (4,66; 0,94), otro a (4,97; 1,10), y ya está en el mínimo.](figures/26-cost-contours.svg "El coste es un valle alargado: el descenso de gradiente avanza despacio por el fondo y Gauss-Newton llega en tres pasos")

<details class="ej" markdown="1">
<summary>Pista: la jacobiana con `gradiente`</summary>

Cada fila de J es el gradiente del modelo en un instante: `gradiente(lambda a, b: modelo(t, a, b), V, tau)` devuelve el valor del modelo (para el residuo) y las dos derivadas (la fila). No guardes la tabla entera: ve acumulando las tres sumas de JᵀJ y las dos de Jᵀr. Un sistema de 2 × 2 se resuelve con la regla de Cramer: con la matriz [[a, b], [b, c]] y el término independiente (g₁, g₂), el determinante es a·c − b², ΔV = (c·g₁ − b·g₂)/det y Δτ = (a·g₂ − b·g₁)/det. Si el determinante es cero (o ridículamente pequeño frente a a·c), las dos columnas de J son proporcionales: las medidas no distinguen un cambio de V de uno de τ. Es lo que pasa con todas las medidas en t = 0, donde el modelo vale 0 para cualquier V y τ.
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué converge tan deprisa</summary>

Si las medidas no tuvieran ruido, en el mínimo los residuos serían cero y la aproximación lineal sería exacta hasta el segundo orden: Gauss-Newton se comportaría como el método de Newton del capítulo 8, con convergencia cuadrática (las cifras correctas se duplican en cada iteración). Con ruido, los residuos en el mínimo no son cero y la convergencia es algo más lenta, pero sigue siendo muchísimo más rápida que la del descenso. Imprime ΔV y Δτ en cada iteración y lo verás.
</details>

## Etapa 6: la incertidumbre

Un ajuste sin incertidumbre es medio resultado: «τ = 1,106 s» no dice si el condensador es de 110 µF o si podría ser de 105. La incertidumbre sale de la misma matriz JᵀJ, y la idea es la propagación de errores del capítulo 21. Cada medida tiene un ruido de desviación típica σ; los parámetros ajustados son funciones de las medidas (las que calcula Gauss-Newton), así que heredan ese ruido. Linealizando, como siempre, se llega a la **matriz de covarianza** de los parámetros:

Cov = σ²·(JᵀJ)⁻¹

Su diagonal son las varianzas de V y de τ (sus raíces, las desviaciones típicas), y el elemento de fuera de la diagonal, dividido entre el producto de las dos desviaciones, es el **coeficiente de correlación**, un número entre −1 y 1 que dice si los errores de los dos parámetros tienden a ir juntos. El σ del ruido no lo conoces (en un experimento real nadie te lo dice), pero lo estimas con los residuos del ajuste: s² = Σrₖ²/(n − 2). El n − 2 en lugar de n compensa que los dos parámetros se han ajustado a esos mismos datos, lo que deja los residuos algo más pequeños de lo que es el ruido de verdad.

<details class="ej" markdown="1">
<summary>Pista: la inversa de una matriz 2 × 2</summary>

La inversa de [[a, b], [b, c]] es [[c, −b], [−b, a]]/(a·c − b²). Así que la varianza de V es s²·c/det, la de τ es s²·a/det y la covarianza, −s²·b/det. Con estas medidas, b es negativo (aumentar V sube la curva; aumentar τ la baja), así que la covarianza sale positiva: si el ajuste sobrestima V, tiende a sobrestimar τ también, porque una curva que sube más alto y más despacio pasa cerca de los mismos puntos.

La prueba de las medidas «densas» (161 puntos en el mismo tiempo, cuatro veces más) comprueba que la incertidumbre baja a la mitad: con n medidas independientes, la incertidumbre baja como 1/√n. Cuadruplicar las medidas la divide entre dos; para dividirla entre diez, hacen falta cien veces más.
</details>

## Para ir más allá

- **Levenberg-Marquardt**: Gauss-Newton puede dar un paso enorme (y en la dirección mala) si empieza lejos del mínimo. Levenberg-Marquardt resuelve (JᵀJ + λ·D)·Δ = Jᵀr, con D la diagonal de JᵀJ: con λ grande es un descenso de gradiente con un paso pequeño y prudente; con λ pequeño, Gauss-Newton. Se baja λ cuando un paso reduce el coste y se sube cuando no. Es el algoritmo de casi todas las herramientas de ajuste de curvas. Pruébalo desde (4, 3): Gauss-Newton puro da un primer paso que lleva τ a −4,8 s, después se dispara a miles y acaba con la matriz singular; desde (4; 0,1), en cambio, converge en 9 iteraciones.
- **El truco del logaritmo, y por qué falla**: si conocieras V, ln(V − v) = ln V − t/τ es una recta en t, y bastaría el ajuste lineal del capítulo 22. Pruébalo con V = 5: al final de la carga, V − v es del tamaño del ruido, a veces negativo (sin logaritmo), y el logaritmo amplifica el ruido de los puntos pequeños. Los mínimos cuadrados no lineales no tienen ese problema.
- **Un parámetro más**: el disparo del osciloscopio no coincide exactamente con el instante en que se conecta la fuente. Añade un retardo t₀ al modelo, V·(1 − e^(−(t − t₀)/τ)), y ajusta tres parámetros (la matriz de las ecuaciones normales es de 3 × 3: resuélvela con eliminación de Gauss). ¿Cuánto empeora la incertidumbre de τ?
- **La planta térmica de *Señales y control***: el capítulo 19 de ese libro identifica la planta térmica de referencia (K, τ y un retardo θ) a partir de una respuesta a un escalón. Genera medidas sintéticas con su modelo y ajústalas con tu código.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
def medidas_sinteticas(v_final, tau, sigma, n=41, dt=0.1, semilla=2026):
    azar = random.Random(semilla)
    return [(k * dt, v_final * (1 - math.exp(-k * dt / tau)) + azar.gauss(0.0, sigma)) for k in range(n)]


def modelo(t, v_final, tau):
    return v_final * (1 - exp(-t / tau))


def coste(v_final, tau, medidas):
    return sum((v - modelo(t, v_final, tau)) ** 2 for t, v in medidas) / len(medidas)


def estimacion_inicial(medidas, cola=5):
    v_final = sum(v for _, v in medidas[-cola:]) / cola
    objetivo = v_final * (1 - math.exp(-1))
    tau = next(t for t, v in medidas if v >= objetivo)
    return v_final, tau


def descenso_gradiente(medidas, inicio, paso, iteraciones):
    punto = tuple(inicio)
    camino = [punto]
    for _ in range(iteraciones):
        _, g = gradiente(lambda a, b: coste(a, b, medidas), *punto)
        punto = tuple(p - paso * d for p, d in zip(punto, g))
        camino.append(punto)
    return camino


def normales(medidas, v_final, tau):
    """JᵀJ como (a, b, c), la matriz [[a, b], [b, c]], y Jᵀr como (g1, g2)."""
    a = b = c = g1 = g2 = 0.0
    for t, v in medidas:
        valor, (d1, d2) = gradiente(lambda x, y: modelo(t, x, y), v_final, tau)
        r = v - valor
        a, b, c = a + d1 * d1, b + d1 * d2, c + d2 * d2
        g1, g2 = g1 + d1 * r, g2 + d2 * r
    return (a, b, c), (g1, g2)


def resolver(m, g):
    a, b, c = m
    det = a * c - b * b
    if det <= 1e-12 * a * c:
        raise ValueError("JᵀJ es singular: las medidas no distinguen los dos parámetros")
    return (c * g[0] - b * g[1]) / det, (a * g[1] - b * g[0]) / det


def gauss_newton(medidas, inicio, tol=1e-10, max_iter=50):
    v_final, tau = inicio
    for iteracion in range(1, max_iter + 1):
        dv, dtau = resolver(*normales(medidas, v_final, tau))
        v_final, tau = v_final + dv, tau + dtau
        if abs(dv) <= tol * abs(v_final) and abs(dtau) <= tol * abs(tau):
            return v_final, tau, iteracion
    return v_final, tau, max_iter


def incertidumbre(medidas, v_final, tau):
    n = len(medidas)
    s2 = coste(v_final, tau, medidas) * n / (n - 2)
    (a, b, c), _ = normales(medidas, v_final, tau)
    det = a * c - b * b
    var_v, var_tau, cov = s2 * c / det, s2 * a / det, -s2 * b / det
    return math.sqrt(var_v), math.sqrt(var_tau), cov / math.sqrt(var_v * var_tau), math.sqrt(s2)


funciones = (medidas_sinteticas, modelo, coste, estimacion_inicial, descenso_gradiente, gauss_newton, incertidumbre)
print(comprobar(*funciones))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **El resultado, con su incertidumbre.** Con las medidas del enunciado, el ajuste da V = 5,000 ± 0,023 V y τ = 1,106 ± 0,015 s. El valor verdadero, 1,1 s, está a 0,4 desviaciones típicas: dentro de lo normal. El ruido estimado con los residuos es de 58 mV (el verdadero, 50 mV: con 41 medidas, la propia estimación del ruido tiene un error de un 10 % o más). El condensador, por tanto, mide τ/R = 110,6 ± 1,5 µF, si la resistencia es exacta.

```python
medidas = medidas_sinteticas(5.0, 1.1, 0.05)
v_final, tau, iteraciones = gauss_newton(medidas, estimacion_inicial(medidas))
s_v, s_tau, rho, s_ruido = incertidumbre(medidas, v_final, tau)
print(round(v_final, 3), round(s_v, 3), round(tau, 3), round(s_tau, 3), iteraciones)  # => 5.0 0.023 1.106 0.015 6
print(round(rho, 2), round(s_ruido * 1000))  # => 0.86 58
```

- **Correlación de 0,86.** Los errores de V y τ van muy juntos. Por eso la incertidumbre de cada uno, por separado, es mayor de lo que sería si el otro se conociera: con V fijado en 5 V, τ se determinaría con más precisión. Es una propiedad del experimento, no del método: las medidas del principio fijan sobre todo V/τ (la pendiente inicial, capítulo 5) y las del final, V; τ sale de combinar las dos. Si mides durante más tiempo, la correlación baja: con 81 medidas (8 s, más de siete constantes de tiempo) sale 0,62, y la incertidumbre de τ baja de 0,015 a 0,009 s.

- **Descenso de gradiente frente a Gauss-Newton.** El coste tiene, cerca del mínimo, curvaturas L = 3,66 y μ = 0,23 (los valores propios de su hessiana, que aquí es casi 2·JᵀJ/n): un número de condición κ ≈ 16, un valle alargado. El paso máximo del descenso es 2/L ≈ 0,55, y con el paso 0,3 de la prueba cada iteración solo reduce el error en la dirección del fondo del valle un 7 % (el factor 1 − 0,3·μ ≈ 0,93): el error de τ se divide entre mil cada cien iteraciones, y hacen falta 300 para bajar de 10⁻¹⁰. Gauss-Newton llega en 6, y cada una cuesta lo mismo que una del descenso (una pasada por las medidas con `gradiente`).

```python
(a, b, c), _ = normales(medidas, v_final, tau)
n = len(medidas)
traza, det = 2 * (a + c) / n, 4 * (a * c - b * b) / n ** 2
L, mu = (traza + math.sqrt(traza ** 2 - 4 * det)) / 2, (traza - math.sqrt(traza ** 2 - 4 * det)) / 2
print(round(L, 2), round(mu, 2), round(L / mu, 1), round(2 / L, 2))  # => 3.66 0.23 15.9 0.55
camino = descenso_gradiente(medidas, (4.0, 0.5), 0.3, 300)
print([f"{abs(camino[k][1] - tau):.1e}" for k in (10, 50, 100, 200, 300)])  # => ['1.6e-01', '7.2e-03', '1.9e-04', '1.5e-07', '1.1e-10']
print([round(coste(*descenso_gradiente(medidas, (4.0, 0.5), p, 100)[-1], medidas), 4) for p in (0.5, 0.6)])  # => [0.0032, 0.1159]
```

- **La incertidumbre se cumple.** Repetir el experimento 40 veces (la prueba de la etapa 6) da una dispersión de τ de 0,0126 s, frente a los 0,015 s estimados con un solo experimento. Es una buena concordancia: con σ = 50 mV de verdad en lugar de los 58 mV estimados, la fórmula habría dado 0,013 s. Lo importante es que la incertidumbre se calcula **sin** repetir el experimento.

```python
ajustes = [gauss_newton(m, estimacion_inicial(m))[1]
           for m in (medidas_sinteticas(5.0, 1.1, 0.05, semilla=s) for s in range(40))]
media = sum(ajustes) / len(ajustes)
print(round(media, 4), round(math.sqrt(sum((x - media) ** 2 for x in ajustes) / 39), 4))  # => 1.1012 0.0126
```

- **Lo que es igual en el aprendizaje automático.** Entrenar una red neuronal es esto mismo con millones de parámetros en lugar de dos: un modelo, un coste medio sobre los datos, el gradiente por modo inverso (lo que PyTorch llama `backward`) y un descenso con paso fijo o adaptativo. Con millones de parámetros, JᵀJ tendría billones de elementos: por eso allí se usa el descenso (con momento y otras variantes, capítulo 22) y no Gauss-Newton, que solo compensa con pocos parámetros como aquí.
</details>
