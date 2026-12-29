# Proyecto: un simulador FDTD

Las fórmulas de la parte V resuelven casos limpios: una onda plana que choca de frente con un dieléctrico infinito (capítulo 22), una guía rectangular perfecta (capítulo 24). En cuanto el problema tiene una forma de verdad, un conector con su cuerpo de plástico, una ranura en una caja apantallada o una antena junto a una placa, ya no hay fórmula. Lo que hacen entonces los simuladores de onda completa es resolver las ecuaciones de Maxwell **a la fuerza bruta**: trocean el espacio en celdas, el tiempo en pasos, y avanzan los campos paso a paso con las derivadas convertidas en restas. El método más directo para hacerlo es el de las **diferencias finitas en el dominio del tiempo** (FDTD, *finite-difference time-domain*), que publicó Kane Yee en 1966 en *IEEE Transactions on Antennas and Propagation* (vol. 14, n.º 3, págs. 302–307) y que sigue siendo, con añadidos, el corazón de muchos simuladores electromagnéticos.

Vas a escribir un simulador FDTD completo en Python puro: primero en una dimensión, donde verás nacer un pulso, rebotar en un conductor perfecto y partirse en un dieléctrico con los coeficientes Γ y τ del capítulo 22; después en dos, donde verás ondas cilíndricas, una pantalla con una rendija que se comporta como una guía en corte y una guía de placas paralelas con su frecuencia de corte del capítulo 24. Repasa antes las diferencias finitas del capítulo 3, las ecuaciones de Maxwell en forma diferencial del capítulo 18 y la onda plana del capítulo 20 (c = 1/√(μ0ε0), η0 = √(μ0/ε0) ≈ 376,73 Ω).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`). Las rejillas son pequeñas a propósito: las pruebas enteras tardan unos 7 s en CPython 3.14 en mi máquina.

## Qué vas a construir

Cuatro funciones públicas. El uso final:

```py
g = pulso(160, 40)                                      # gaussiana centrada en el paso 160
eps = [1.0] * 500 + [4.0] * 500                         # vacío y, desde la celda 500, εr = 4
(antes,), ez = fdtd_1d(eps, 2000, lambda n: [(250, g(n))], sondas=(375,))
print(coeficientes(1.0, 4.0))                           # (−0,334, 0,667): Γ = −1/3 y τ = 2/3

fuente = lambda n: [((50, 50), g(n))]                   # un hilo de corriente en el centro
(sonda,), ez = fdtd_2d(101, 101, 200, fuente, sondas=((70, 50),))
```

- `pulso(t0, ancho) -> función`: devuelve la función n ↦ e^(−((n − t0)/ancho)²), una gaussiana en pasos de tiempo, que vale 1 en el paso t0.
- `fdtd_1d(eps_r, pasos, fuente, sondas=(), courant=0.5, bordes="mur") -> (registros, ez)`: simula una onda con **E** = Ez **ẑ** y **H** = Hy **ŷ** que viaja por el eje x en una rejilla de `len(eps_r)` celdas, cada una con su permitividad relativa. `fuente(n)` devuelve, en cada paso n, una lista de parejas `(celda, valor)` que se **suman** a Ez. Devuelve una lista por sonda con el Ez de esa celda en cada paso, y el Ez final. `bordes` es `"mur"` (frontera absorbente) o `"pec"` (conductor perfecto); con otro valor o con `courant` > 1, `ValueError`.
- `coeficientes(eps1, eps2, ancho=40) -> (Γ, τ)`: mide con dos simulaciones los coeficientes de reflexión y de transmisión de la superficie entre dos medios, para una onda que llega desde el medio 1.
- `fdtd_2d(nx, ny, pasos, fuente, conductor=(), sondas=(), courant=0.5) -> (registros, ez)`: la versión en el plano xy con Ez, Hx y Hy (el modo TMz), frontera absorbente en los cuatro lados y conductor perfecto en las celdas `(i, j)` de `conductor`. `fuente(n)` devuelve parejas `((i, j), valor)`. Con `courant` > 1/√2, `ValueError`.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(pulso, fdtd_1d, coeficientes, fdtd_2d)` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella.

```python
import math


def comprobar(pulso, fdtd_1d, coeficientes, fdtd_2d):
    def falla(funcion, *args, **kwargs):
        try:
            funcion(*args, **kwargs)
        except ValueError:
            return True
        return False

    def pico(serie):
        return max(range(len(serie)), key=lambda n: abs(serie[n]))

    # Etapa 1: el pulso y la rejilla de Yee en 1D
    g = pulso(40, 10)
    assert g(40) == 1.0 and abs(g(50) - math.exp(-1)) < 1e-15 and g(0) < 1e-6
    vacio = [1.0] * 301
    fuente = lambda n: [(100, g(n))]
    (a, b), ez = fdtd_1d(vacio, 120, fuente, sondas=(150, 50), courant=1.0, bordes="pec")
    assert pico(a) == 90 and pico(b) == 90, "con S = 1 el pulso avanza una celda por paso"
    assert abs(a[90] - b[90]) < 1e-12, "la fuente lanza dos pulsos iguales"
    (a,), _ = fdtd_1d(vacio, 240, fuente, sondas=(150,), courant=0.5, bordes="pec")
    assert pico(a) == 140, "con S = 0,5, media celda por paso"
    (a,), _ = fdtd_1d(vacio, 900, fuente, sondas=(250,), courant=1.0, bordes="pec")
    ida, vuelta = max(a[:300]), min(a[300:])
    assert abs(vuelta / ida + 1) < 1e-9, "un conductor perfecto refleja con Γ = −1"
    assert falla(fdtd_1d, vacio, 10, fuente, courant=1.01)
    assert falla(fdtd_1d, vacio, 10, fuente, bordes="espejo")

    # Etapa 2: la frontera absorbente
    for s in (1.0, 0.5):
        _, ez = fdtd_1d(vacio, int(700 / s), fuente, courant=s)
        assert max(abs(v) for v in ez) < (1e-6 if s == 1.0 else 1e-4)

    # Etapa 3: el dieléctrico y los coeficientes del capítulo 22
    for e1, e2 in ((1.0, 4.0), (1.0, 2.25), (4.0, 1.0)):
        n1, n2 = math.sqrt(e1), math.sqrt(e2)
        gamma, tau = coeficientes(e1, e2)
        assert abs(gamma - (n1 - n2) / (n1 + n2)) < 0.005, (e1, e2, gamma)
        assert abs(tau - 2 * n1 / (n1 + n2)) < 0.01, (e1, e2, tau)
    _, tau_estrecho = coeficientes(1.0, 4.0, ancho=10)
    assert tau_estrecho < 0.64, "un pulso de pocas celdas sufre la dispersión numérica"

    # Etapa 4: la rejilla de Yee en 2D
    n, c = 101, 50
    fuente = lambda k: [((c, c), pulso(30, 10)(k))]
    (p20, p40, diag), _ = fdtd_2d(n, n, 200, fuente, sondas=((c + 20, c), (c + 40, c), (c + 14, c + 14)))
    assert pico(p40) - pico(p20) == 40, "20 celdas a media celda por paso"
    assert abs(max(p40) / max(p20) - math.sqrt(0.5)) < 0.02, "onda cilíndrica: 1/√r"
    assert abs(max(diag) / max(p20) - 1) < 0.05, "casi igual en diagonal"
    _, ez = fdtd_2d(n, n, 400, fuente)
    assert max(abs(v) for fila in ez for v in fila) < 0.02 * max(p20)
    assert falla(fdtd_2d, 10, 10, 5, fuente, courant=0.75)

    # Etapa 5: conductores: pantalla, rendija y guía
    pared = [(45 + i, j) for i in range(10) for j in range(81)]
    seno = lambda k: [((20, 40), (0.5 - 0.5 * math.cos(math.pi * min(1, k / 100)))
                       * math.sin(2 * math.pi * k / 40))]
    def detras(rendija):
        abierta = {(i, j) for i, j in pared if abs(j - 40) <= rendija // 2}
        (s,), _ = fdtd_2d(100, 81, 400, seno, conductor=[p for p in pared if p not in abierta],
                          sondas=((75, 40),))
        return max(abs(v) for v in s[-100:])
    assert detras(-1) < 1e-15, "una pared entera de conductor perfecto no deja pasar nada"
    estrecha, ancha = detras(3), detras(19)
    assert estrecha < 0.1 * ancha, "por debajo de λ/2 la rendija es una guía en corte"
    W = 20                                    # placas a 20 celdas: λc = 2W = 40 celdas
    placas = [(i, 0) for i in range(160)] + [(i, W) for i in range(160)]
    def guia(fraccion):                       # frecuencia en múltiplos de la de corte
        periodo = 2 * (2 * W) / fraccion      # con S = 0,5, λc = 40 celdas son 80 pasos
        def fuente(k):
            rampa = 0.5 - 0.5 * math.cos(math.pi * min(1, k / 200))
            v = rampa * math.sin(2 * math.pi * k / periodo)
            return [((10, j), 0.1 * v * math.sin(math.pi * j / W)) for j in range(1, W)]
        sondas = [(20, W // 2), (40, W // 2)]
        regs, ez = fdtd_2d(160, W + 1, 700, fuente, conductor=placas, sondas=sondas)
        cerca, lejos = (max(abs(v) for v in r[-150:]) for r in regs)
        return lejos / cerca, [ez[i][W // 2] for i in range(20, 150)]
    atenuacion, _ = guia(0.5)
    assert atenuacion < 0.15, "por debajo del corte el modo se atenúa"
    paso, fila = guia(1.5)
    assert paso > 0.95, "por encima del corte se propaga"
    subidas = [i for i in range(len(fila) - 1) if fila[i] <= 0 < fila[i + 1]]
    lambda_g = (subidas[-1] - subidas[0]) / (len(subidas) - 1)
    teoria = (2 * W / 1.5) / math.sqrt(1 - (1 / 1.5) ** 2)
    assert abs(lambda_g / teoria - 1) < 0.03, (lambda_g, teoria)
    return "todas las pruebas superadas"
```

Algunas pruebas merecen una explicación. En la etapa 1, con S = 1 (el número de Courant, que verás enseguida) el pulso avanza exactamente una celda por paso: sale de la celda 100 con su máximo en el paso 40 y llega a la 150, y a la 50, en el paso 90, con la misma amplitud a los dos lados. Con S = 0,5, media celda por paso: llega en el 140. El conductor perfecto del extremo devuelve el pulso invertido y entero (Γ = −1). En la etapa 2, la frontera absorbente tiene que dejar la rejilla vacía cuando el pulso se ha ido: con S = 1 es exacta (lo que queda, unas 10⁻⁸, sale de que la gaussiana no empieza en cero exacto), con S = 0,5 deja algo menos de una diezmilésima. En la etapa 3, los coeficientes medidos tienen que coincidir con los del capítulo 22 a la tercera cifra; la última prueba comprueba lo contrario: con un pulso demasiado estrecho para la rejilla, τ sale mal. Las etapas 4 y 5 se explican en su sitio.

## Etapa 1: Maxwell en una rejilla de Yee

Empieza por el caso más sencillo que tiene todo lo esencial: un campo eléctrico que solo tiene componente z, Ez, y uno magnético que solo tiene componente y, Hy, y que solo dependen de x y del tiempo. Es la onda plana del capítulo 20 viajando por el eje x. De las dos leyes del rotacional del capítulo 18, ∇×**E** = −μ0 ∂**H**/∂t y ∇×**H** = ε ∂**E**/∂t (sin corrientes), solo sobrevive una componente de cada una, porque todas las derivadas respecto a y y a z son cero:

- la componente y de ∇×**E** es ∂Ex/∂z − ∂Ez/∂x = −∂Ez/∂x, así que ∂Hy/∂t = (1/μ0)·∂Ez/∂x;
- la componente z de ∇×**H** es ∂Hy/∂x − ∂Hx/∂y = ∂Hy/∂x, así que ∂Ez/∂t = (1/ε)·∂Hy/∂x.

Dos ecuaciones que se alimentan la una a la otra: la variación de Ez en el espacio hace cambiar Hy en el tiempo, y la de Hy hace cambiar Ez. Para que el ordenador las resuelva hay que convertir cada derivada en una resta, como en el capítulo 3. La idea de Yee es hacerlo con **diferencias centradas** en el espacio y en el tiempo a la vez, y para eso coloca los dos campos en sitios distintos: Ez en los nodos x = kΔx y Hy en los puntos intermedios x = (k + ½)Δx; Ez en los instantes nΔt y Hy en los intermedios (n + ½)Δt. Así, cada derivada que aparece en una ecuación cae justo en el centro de los dos valores del otro campo que la calculan, y el error de cada resta es del orden de Δx² en lugar de Δx (capítulo 3).

![Esquema de la rejilla de Yee en una dimensión, con el espacio en horizontal y el tiempo hacia arriba. En la fila de abajo, el instante n, hay círculos azules para Ez en los nodos k − 1, k y k + 1. En la fila del medio, el instante n + ½, hay cuadrados amarillos para Hy en los puntos k − ½ y k + ½, a medio camino entre los nodos. En la fila de arriba, el instante n + 1, otra vez Ez en los nodos. Unas flechas indican que cada Hy se calcula con los dos Ez vecinos del instante n, y cada Ez del instante n + 1, con su valor anterior y los dos Hy vecinos: un salto de rana.](figures/25-yee-grid.svg "La rejilla de Yee en 1D: Ez y Hy alternados medio paso en el espacio y medio paso en el tiempo")

Con las derivadas centradas, las dos ecuaciones se convierten en dos reglas para avanzar un paso, la una detrás de la otra (es el esquema del **salto de rana**, *leapfrog*):

Hy[k]^(n+½) = Hy[k]^(n−½) + (Δt/(μ0Δx))·(Ez[k+1]^n − Ez[k]^n)

Ez[k]^(n+1) = Ez[k]^n + (Δt/(εΔx))·(Hy[k]^(n+½) − Hy[k−1]^(n+½))

donde Hy[k] es el campo en (k + ½)Δx. Las constantes se simplifican si en lugar de Hy guardas **H̃ = η0·Hy**, que tiene las mismas unidades que E (V/m) y el mismo orden de magnitud: como η0/μ0 = c y 1/(ε0η0) = c, las dos reglas quedan

- H̃[k] += S·(Ez[k+1] − Ez[k])
- Ez[k] += (S/εr[k])·(H̃[k] − H̃[k−1])

con **S = cΔt/Δx**, el **número de Courant**: cuántas celdas recorre la luz en un paso. Toda la física del problema queda en S y en el εr de cada celda; las unidades reales solo aparecen al traducir. Si eliges Δx = 1 mm y S = 0,5, cada paso son Δt = 0,5·Δx/c ≈ 1,67 ps, y un pulso que dure 40 pasos tiene un espectro que llega hasta unos pocos gigahercios.

Hay un límite que no es físico sino del método: si S > 1, la luz recorrería más de una celda en un paso y el esquema no puede seguirla. Lo que pasa entonces no es un error pequeño, sino que cualquier ruido de redondeo crece exponencialmente. Pruébalo con el esquema desnudo:

```python
def maximo_tras(s, pasos=200, n=100):
    ez, hy = [0.0] * n, [0.0] * (n - 1)
    ez[n // 2] = 1.0
    for _ in range(pasos):
        for k in range(n - 1):
            hy[k] += s * (ez[k + 1] - ez[k])
        for k in range(1, n - 1):
            ez[k] += s * (hy[k] - hy[k - 1])
    return max(abs(v) for v in ez)


print(maximo_tras(1.0) <= 1.0, maximo_tras(1.01) > 1e20)  # => True True
```

Con S = 1,01, un 1 % por encima del límite, tras 200 pasos el campo vale más de 10²⁰: el esquema ha explotado. Es la **condición de Courant-Friedrichs-Lewy** (CFL) y en una dimensión es S ≤ 1. Por eso `fdtd_1d` tiene que rechazar `courant` > 1 con un `ValueError`.

Falta decidir qué pasa en los extremos, donde a Ez[0] le falta el vecino de la izquierda. Lo más sencillo es no actualizar Ez[0] ni Ez[n−1] y dejarlos a cero: es un **conductor eléctrico perfecto** (PEC), porque obliga a que el campo eléctrico tangencial sea nulo en la pared, la condición de contorno del capítulo 22. Para la fuente, suma el valor de `fuente(n)` a Ez en su celda después de actualizarla: es una **fuente blanda**, que no impone el campo (una fuente dura, `ez[c] = valor`, sería una pared que refleja todo lo que le llega) y que equivale a una pequeña corriente en esa celda.

<details class="ej" markdown="1">
<summary>Pista: el pulso no sale con la amplitud que le sumo</summary>

Es correcto. La fuente blanda lanza dos pulsos, uno hacia cada lado, y lo que le sumas en cada paso se acumula mientras el pulso pasa: con un pulso lento frente al paso, cada uno sale con la amplitud sumada dividida entre 2S. Con S = 1, la mitad; con S = 0,5, la misma. Por eso las pruebas comparan lo que llega a la derecha con lo que llega a la izquierda, y por eso la etapa 3 mide la onda incidente en lugar de suponerla.
</details>

<details class="ej" markdown="1">
<summary>Pista: con S = 1 mi pulso llega un paso antes o un paso después</summary>

Revisa el orden. En cada paso, primero se actualiza **todo** Hy con el Ez viejo, después todo Ez con el Hy nuevo, después se suma la fuente y se aplican los bordes, y por último se apuntan las sondas. Si sumas la fuente antes de actualizar Ez, o apuntas las sondas antes de la actualización, todo se desplaza un paso. Y en las dos actualizaciones, que el bucle vaya de un extremo al otro no importa, porque cada una solo lee el otro campo.
</details>

## Etapa 2: una frontera que no refleje

Con paredes de conductor perfecto, la rejilla es una caja de espejos: lo que sale vuelve. Para simular el espacio abierto hace falta una **frontera absorbente**, que deje salir las ondas sin reflejarlas. La más sencilla es la de **Mur** (Gerrit Mur la publicó en 1981 en *IEEE Transactions on Electromagnetic Compatibility*). En el borde izquierdo solo hay ondas que se van hacia la izquierda, y una onda que solo viaja hacia la izquierda cumple una ecuación más sencilla que la de onda, la de **una sola dirección**: ∂E/∂t = c·∂E/∂x. Discretizándola en el punto medio entre los nodos 0 y 1 y entre los instantes n y n + 1 sale

Ez[0]^(n+1) = Ez[1]^n + ((S − 1)/(S + 1))·(Ez[1]^(n+1) − Ez[0]^n)

y lo mismo en el borde derecho con los nodos n−1 y n−2. Con S = 1 el coeficiente es cero y la frontera dice algo evidente: lo que había en la celda 1 hace un paso es lo que llega ahora a la 0, porque la onda avanza una celda por paso. Es exacta. Con S < 1, el pulso de la rejilla no viaja a c exactamente (lo verás en la etapa 3) y la frontera refleja un poco: en las pruebas, menos de 10⁻⁴ de la amplitud.

Si el borde está dentro de un dieléctrico, la onda va a c/√εr y el número de Courant que ve la frontera es S/√εr: usa ese en el coeficiente.

<details class="ej" markdown="1">
<summary>Pista: la frontera de Mur me refleja casi todo</summary>

La fórmula usa Ez[0] y Ez[1] **del paso anterior** (los ^n) y Ez[1] del nuevo. Cuando llegas a aplicarla, ya has machacado Ez[1] con su valor nuevo, así que guarda los dos viejos antes de actualizar Ez. Si usas el Ez[1] nuevo en el primer término, la frontera ya no es la discretización de la ecuación de una dirección y deja de absorber.
</details>

## Etapa 3: un dieléctrico y los coeficientes del capítulo 22

Para poner un dieléctrico basta con que cada celda tenga su εr: en la actualización de Ez, el coeficiente es S/εr[k]. Con media rejilla en vacío y media con εr = 4, un pulso que llega desde la izquierda se parte en la superficie en uno reflejado y uno transmitido, y el capítulo 22 dice cuánto se lleva cada uno: con índices de refracción n = √εr,

Γ = (n1 − n2)/(n1 + n2),  τ = 1 + Γ = 2n1/(n1 + n2)

Para el vacío y εr = 4, n2 = 2: Γ = −1/3 (vuelve invertido y con un tercio de la amplitud) y τ = 2/3.

![Tres instantáneas del campo Ez a lo largo de una rejilla de 1000 celdas, una encima de otra, con el número de Courant S = 0,5. La mitad derecha, a partir de la celda 500, es un dieléctrico con εr = 4, sombreado; la fuente está en la celda 250. Arriba, en el paso 500, la fuente ha lanzado dos pulsos gaussianos de amplitud 1, uno hacia cada lado, cerca de las celdas 80 y 420. En medio, en el paso 660, el de la izquierda sale por el borde sin reflejarse y el de la derecha cruza la superficie. Abajo, en el paso 1200, hay dos pulsos: uno reflejado, cerca de la celda 230, que vuelve hacia la izquierda invertido y con amplitud −1/3, y uno transmitido dentro del dieléctrico, cerca de la 635, con amplitud 2/3 y la mitad de ancho, porque allí la onda va a la mitad de velocidad.](figures/25-pulse-dielectric.svg "Un pulso que llega a un dieléctrico de εr = 4 se parte en uno reflejado (Γ = −1/3) y uno transmitido (τ = 2/3)")

Para **medir** Γ en la simulación hay un truco que evita tener que separar a ojo lo que va y lo que vuelve: haz dos simulaciones idénticas, una con el dieléctrico y otra con todo el espacio del medio 1. En una sonda situada antes de la superficie, la diferencia entre las dos es exactamente la onda reflejada, y la sonda de la simulación sin dieléctrico da la incidente. Γ es el cociente de los picos (con su signo) y τ, el pico de una sonda dentro del medio 2 entre el de la incidente.

La última prueba de la etapa enseña la limitación más importante del método: la **dispersión numérica**. En la rejilla, las ondas de longitud de onda corta no viajan a la velocidad correcta, porque la resta Ez[k+1] − Ez[k] es una mala aproximación de la derivada cuando la onda cambia mucho de una celda a la siguiente. Un pulso estrecho contiene esas longitudes de onda cortas y se deforma por el camino: se ensancha, le salen oscilaciones detrás y su pico baja. Dentro del dieléctrico es peor, porque allí la longitud de onda es √εr veces más corta y el número de Courant efectivo, S/√εr, más pequeño. La regla práctica de los simuladores es al menos 10 a 20 celdas por longitud de onda **en el medio más denso**, para la frecuencia más alta que importe. Con `ancho=40` pasos, el pulso ocupa unas 20 celdas en el vacío y 10 dentro del dieléctrico, y τ sale bien a la tercera cifra; con `ancho=10`, dentro del dieléctrico se queda en dos o tres celdas y τ sale un 25 % bajo.

<details class="ej" markdown="1">
<summary>Pista: ¿dónde pongo las sondas y cuántos pasos simulo?</summary>

La sonda de antes de la superficie tiene que estar lo bastante lejos de la fuente para que el pulso incidente ya la haya cruzado entero cuando llegue el reflejado, y lo bastante lejos de la superficie para lo mismo. Con la fuente a un cuarto de la rejilla y la superficie en la mitad, a tres octavos queda bien. La de dentro, a un cuarto de rejilla más allá de la superficie. Para los pasos: con S = 0,5 el pulso tarda dos pasos por celda en el vacío y 2·√εr dentro; que dé tiempo a que el transmitido cruce su sonda. La fuente blanda en mitad del medio 1 también lanza un pulso hacia la izquierda: la frontera de Mur se lo come.
</details>

<details class="ej" markdown="1">
<summary>Pista: τ me sale bien, pero Γ sale con el signo cambiado</summary>

Usa el pico **con signo**: `max(serie, key=abs)` devuelve el valor de mayor módulo, con su signo. Si tomas `max(serie)`, de un pulso invertido te quedas con el ruido positivo. Y comprueba que restas en el orden correcto: la reflejada es la simulación con dieléctrico menos la de referencia.
</details>

## Etapa 4: dos dimensiones

En el plano xy, con todo uniforme en z, las ecuaciones de Maxwell se separan en dos familias independientes. La que vas a simular tiene **E** = Ez **ẑ** y **H** en el plano (Hx, Hy): se llama **TMz** (magnético transversal a z). Con el mismo razonamiento de la etapa 1, salen tres ecuaciones:

- ∂Hx/∂t = −(1/μ0)·∂Ez/∂y
- ∂Hy/∂t = (1/μ0)·∂Ez/∂x
- ∂Ez/∂t = (1/ε)·(∂Hy/∂x − ∂Hx/∂y)

La tercera es la componente z del rotacional de **H**: lo que hace crecer Ez es que el campo magnético dé vueltas a su alrededor. En la rejilla de Yee en 2D, Ez[i][j] está en el nodo (i, j), Hx[i][j] entre (i, j) y (i, j+1), y Hy[i][j] entre (i, j) y (i+1, j). Las reglas, con H̃ = η0·H:

- H̃x[i][j] −= S·(Ez[i][j+1] − Ez[i][j])
- H̃y[i][j] += S·(Ez[i+1][j] − Ez[i][j])
- Ez[i][j] += (S/εr)·((H̃y[i][j] − H̃y[i−1][j]) − (H̃x[i][j] − H̃x[i][j−1]))

La condición de estabilidad se endurece: S ≤ 1/√2 en dos dimensiones (1/√3 en tres), porque la onda que cruza la celda en diagonal es la que más deprisa pasa de un nodo al siguiente. Con S = 0,5 vas sobrado.

Una fuente blanda en un solo nodo es, en 2D, un **hilo** infinito en z con una corriente: la onda que sale es cilíndrica. Su energía se reparte por una circunferencia de longitud 2πr, así que la potencia por unidad de longitud baja como 1/r y el campo como 1/√r. En 3D, con una esfera, sería 1/r (capítulo 26).

La frontera de Mur se aplica igual en los cuatro bordes, cada uno con su vecino hacia dentro. Pero ahora las ondas no llegan de frente, y la ecuación de una dirección solo es exacta para la incidencia normal. Para una onda que llega con un ángulo θ respecto a la normal, la frontera de primer orden refleja una fracción (cos θ − 1)/(cos θ + 1):

```python
import math

for grados in (0, 30, 45, 60, 80):
    c = math.cos(math.radians(grados))
    print(grados, round((c - 1) / (c + 1), 3))
print(round((math.cos(math.radians(45)) - 1) / (math.cos(math.radians(45)) + 1), 3))  # => -0.172
```

```text
0 0.0
30 -0.072
45 -0.172
60 -0.333
80 -0.704
```

En las esquinas, a 45°, refleja un 17 %. Es mucho para un simulador serio (que usan las capas absorbentes de «Para ir más allá»), pero basta para el proyecto: la prueba pide que, cuando la onda se ha ido, quede menos del 2 % del pico.

<details class="ej" markdown="1">
<summary>Pista: mi simulación 2D tarda minutos</summary>

Python puro con tres bucles anidados por paso es lento: 10.000 nodos, tres campos y 200 pasos son seis millones de actualizaciones. Lo que más ayuda es trabajar por filas: guarda cada campo como una lista de filas y calcula cada fila nueva con una lista por comprensión sobre `zip` de las filas vecinas, por ejemplo `hy[i] = [h + s * (b - a) for h, a, b in zip(hy[i], ez[i], ez[i + 1])]`. `zip(e, e[1:])` da las parejas de vecinos en j. Así, las pruebas de 2D tardan unos pocos segundos.
</details>

## Etapa 5: conductores: una pantalla, una rendija y una guía

Un conductor perfecto dentro de la rejilla es lo mismo que en los bordes de la etapa 1: en sus nodos, Ez = 0 después de cada paso. Con eso puedes construir cualquier forma metálica, celda a celda.

**Una pantalla.** Una pared de conductor de lado a lado de la rejilla no deja pasar nada: es exactamente cero, porque en la rejilla de Yee cada lado de una pared de nodos con Ez = 0 solo ve sus propios campos. Es la jaula de Faraday del capítulo 6, aquí para ondas.

**Una rendija.** Abre en la pared un hueco de anchura a. Con la polarización TMz, el campo eléctrico es paralelo a los bordes de la rendija y tiene que anularse en ellos: el hueco es un trozo de **guía de placas paralelas**, la del capítulo 24, y su primer modo con ese campo tiene corte en a = λ/2. Si el hueco es más estrecho, la onda entra en él como un modo evanescente y se atenúa exponencialmente con el grosor de la pared. Es el porqué de dos reglas de apantallamiento: una abertura de una caja mucho más pequeña que λ/2 deja pasar poco (capítulo 21), y una rejilla de ventilación en panal atenúa más cuanto más largos son sus agujeros, porque cada agujero es una guía por debajo del corte (capítulo 24). Ojo: en 3D, una ranura larga y estrecha es peligrosa justamente cuando su **longitud** se acerca a λ/2, con el campo de través; esta simulación 2D solo ve el ancho.

![Dos mapas del campo Ez en una rejilla de 100 por 81 celdas, uno encima de otro, en el paso 400. Cada mapa tiene isolíneas de un solo nivel, el 40 % del pico que llega detrás de la rendija ancha: azules continuas rodean las crestas positivas y amarillas discontinuas, las negativas. En los dos, una fuente senoidal de 20 celdas de longitud de onda, un punto negro, está a la izquierda, y una pared de conductor perfecto de 10 celdas, en gris, cruza la rejilla en el centro; delante de ella, las ondas y sus reflexiones forman un mosaico de crestas. Arriba, la rendija mide 20 celdas, una longitud de onda, y detrás sale una fila de crestas que se abren en arco. Abajo, la rendija mide 4 celdas, un quinto de longitud de onda, y a la derecha de la pared no hay ninguna isolínea, porque el campo que pasa es miles de veces más débil.](figures/25-slit-field.svg "Una rendija de una longitud de onda deja pasar la onda; una de λ/5 se comporta como una guía en corte")

**Una guía.** Dos filas de conductor, en j = 0 y j = W, forman una guía de placas paralelas. Una fuente repartida en una columna con la forma del modo, sen(πj/W), excita su primer modo, que tiene la frecuencia de corte del capítulo 24, fc = c/(2W) (la longitud de onda de corte es λc = 2W). Por encima de fc el modo se propaga con una longitud de onda guiada más larga que la del espacio libre,

λg = λ/√(1 − (fc/f)²)

y por debajo se atenúa como e^(−αx), con α = (2π/λc)·√(1 − (f/fc)²). Las pruebas lo comprueban con W = 20 celdas: a 1,5·fc, la longitud de onda guiada medida entre cruces por cero tiene que estar a menos de un 3 % de la fórmula; a 0,5·fc, a 20 celdas de la sonda cercana tiene que quedar menos del 15 % del campo (la fórmula da e^(−αx) ≈ 0,066).

<details class="ej" markdown="1">
<summary>Pista: por debajo del corte me sigue llegando campo lejos de la fuente</summary>

Mira cómo enciendes la fuente. Un seno que arranca de golpe tiene un espectro ancho, con componentes por encima de la frecuencia de corte que sí se propagan. Las pruebas encienden la fuente con una rampa suave de 200 pasos (medio coseno), que estrecha el espectro alrededor de la frecuencia del seno, y miden solo en los últimos 150 pasos. Aun así queda algo de lo que arrancó: por eso piden menos del 15 % y no el 6,6 % de la fórmula.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿en qué orden van la fuente, la frontera y el conductor?</summary>

El conductor, el último: si aplicas Mur o la fuente después de poner a cero los nodos del conductor, puedes volver a dejarles un valor (las placas de la guía tocan los bordes de la rejilla, donde actúa Mur). Y la frontera de Mur necesita los valores de Ez del paso anterior en las dos columnas y las dos filas de cada borde: guarda una copia antes de actualizar.
</details>

## Para ir más allá

- **Capas absorbentes de verdad.** La frontera de Mur de primer orden refleja un 17 % a 45°. Los simuladores reales usan una **capa perfectamente adaptada** (PML), que introdujo Jean-Pierre Bérenger en 1994: unas celdas alrededor de la rejilla con una conductividad eléctrica y una magnética elegidas para que la impedancia coincida con la del vacío a cualquier ángulo y la onda se atenúe sin reflejarse. Empieza por la versión 1D: una conductividad σ que crece poco a poco en las últimas 20 celdas, con la conductividad magnética σm = σ·μ0/ε0.
- **Pérdidas.** Añade una conductividad σ por celda: la actualización de Ez gana un factor de amortiguamiento. Comprueba la profundidad de penetración del capítulo 21 con una fuente senoidal que entra en un conductor malo.
- **Capa antirreflejo.** Pon entre el vacío y el εr = 4 una capa de εr = 2 de un cuarto de la longitud de onda (dentro de la capa) y una fuente senoidal: la reflexión casi desaparece a esa frecuencia (capítulo 22). Con un pulso, mide Γ en función de la frecuencia con la FFT del capítulo 6 de *Señales y control*.
- **El modo TEz.** La otra familia del 2D (Hz, Ex, Ey): con ella la rendija no tiene corte. Compruébalo.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import math


def pulso(t0, ancho):
    return lambda n: math.exp(-(((n - t0) / ancho) ** 2))


def _mur(s):
    return (s - 1) / (s + 1)


def fdtd_1d(eps_r, pasos, fuente, sondas=(), courant=0.5, bordes="mur"):
    if courant > 1:
        raise ValueError(f"S = {courant} > 1: el esquema de Yee en 1D es inestable")
    if bordes not in ("mur", "pec"):
        raise ValueError(f"frontera desconocida: {bordes!r}")
    n = len(eps_r)
    ez, hy = [0.0] * n, [0.0] * (n - 1)
    ce = [courant / e for e in eps_r]
    m_izq = _mur(courant / math.sqrt(eps_r[0]))
    m_der = _mur(courant / math.sqrt(eps_r[-1]))
    registros = [[] for _ in sondas]
    for paso in range(pasos):
        for k in range(n - 1):
            hy[k] += courant * (ez[k + 1] - ez[k])
        izq, der = (ez[0], ez[1]), (ez[-1], ez[-2])
        for k in range(1, n - 1):
            ez[k] += ce[k] * (hy[k] - hy[k - 1])
        for celda, valor in fuente(paso):
            ez[celda] += valor
        if bordes == "mur":
            ez[0] = izq[1] + m_izq * (ez[1] - izq[0])
            ez[-1] = der[1] + m_der * (ez[-2] - der[0])
        for registro, celda in zip(registros, sondas):
            registro.append(ez[celda])
    return registros, ez


def coeficientes(eps1, eps2, ancho=40, celdas=1000):
    """Γ y τ de la superficie entre dos medios, medidos con dos simulaciones."""
    mitad = celdas // 2
    fuente = lambda n, g=pulso(4 * ancho, ancho): [(mitad // 2, g(n))]
    sondas = (3 * mitad // 4, mitad + mitad // 4)
    pasos = 2 * celdas * max(1, round(math.sqrt(max(eps1, eps2))))
    def correr(derecha):
        return fdtd_1d([eps1] * mitad + [derecha] * (celdas - mitad), pasos, fuente, sondas)[0]
    (ref_antes, ref_despues), (antes, despues) = correr(eps1), correr(eps2)
    incidente = max(ref_antes, key=abs)
    reflejada = max((a - b for a, b in zip(antes, ref_antes)), key=abs)
    return reflejada / incidente, max(despues, key=abs) / incidente


def fdtd_2d(nx, ny, pasos, fuente, conductor=(), sondas=(), courant=0.5):
    if courant > 1 / math.sqrt(2):
        raise ValueError(f"S = {courant} > 1/√2: el esquema de Yee en 2D es inestable")
    s, m = courant, _mur(courant)
    ez = [[0.0] * ny for _ in range(nx)]
    hx = [[0.0] * (ny - 1) for _ in range(nx)]
    hy = [[0.0] * ny for _ in range(nx - 1)]
    pec = list(conductor)
    registros = [[] for _ in sondas]
    for paso in range(pasos):
        for i in range(nx):
            e = ez[i]
            hx[i] = [h - s * (b - a) for h, a, b in zip(hx[i], e, e[1:])]
        for i in range(nx - 1):
            hy[i] = [h + s * (b - a) for h, a, b in zip(hy[i], ez[i], ez[i + 1])]
        viejo = [fila[:] for fila in ez]
        for i in range(1, nx - 1):
            rot = [(b - a) - (d - c) for a, b, c, d in zip(hy[i - 1][1:], hy[i][1:], hx[i], hx[i][1:])]
            ez[i][1:-1] = [e + s * r for e, r in zip(ez[i][1:-1], rot)]
        for (i, j), valor in fuente(paso):
            ez[i][j] += valor
        _mur_2d(ez, viejo, m)
        for i, j in pec:
            ez[i][j] = 0.0
        for registro, (i, j) in zip(registros, sondas):
            registro.append(ez[i][j])
    return registros, ez


def _mur_2d(ez, viejo, m):
    ez[0] = [v1 + m * (n1 - v0) for v0, v1, n1 in zip(viejo[0], viejo[1], ez[1])]
    ez[-1] = [v1 + m * (n1 - v0) for v0, v1, n1 in zip(viejo[-1], viejo[-2], ez[-2])]
    for fila, antes in zip(ez[1:-1], viejo[1:-1]):
        fila[0] = antes[1] + m * (fila[1] - antes[0])
        fila[-1] = antes[-2] + m * (fila[-2] - antes[-1])

print(comprobar(pulso, fdtd_1d, coeficientes, fdtd_2d))  # => todas las pruebas superadas
```

Los coeficientes medidos, frente a los del capítulo 22:

```python
for e1, e2 in ((1.0, 4.0), (1.0, 2.25), (4.0, 1.0)):
    gamma, tau = coeficientes(e1, e2)
    print(e1, e2, round(gamma, 3), round(tau, 3))
gamma, tau = coeficientes(1.0, 4.0)
print(abs(gamma + 1 / 3) < 0.002, abs(tau - 2 / 3) < 0.001)  # => True True
print(round(coeficientes(1.0, 4.0, ancho=10)[1], 2))  # => 0.5
```

```text
1.0 4.0 -0.334 0.667
1.0 2.25 -0.2 0.8
4.0 1.0 0.333 1.329
```

Del vidrio (εr = 4) al aire, Γ es positivo y τ = 1,33: el campo transmitido es **mayor** que el incidente. No se crea energía: la potencia va como E²/η, y en el aire η es el doble, así que la potencia transmitida es (4/3)²/2 = 8/9 de la incidente y la reflejada (1/3)² = 1/9; suman 1. Y la rendija, medida frente a la misma simulación sin pared:

```python
pared = [(45 + i, j) for i in range(10) for j in range(81)]
seno = lambda k: [((20, 40), (0.5 - 0.5 * math.cos(math.pi * min(1, k / 100)))
                   * math.sin(2 * math.pi * k / 40))]


def detras(conductor):
    (s,), _ = fdtd_2d(100, 81, 400, seno, conductor=conductor, sondas=((75, 40),))
    return max(abs(v) for v in s[-100:])


libre = detras([])
for hueco in (4, 8, 10):                       # distancia entre los nodos con Ez = 0
    abierta = [(i, j) for i, j in pared if abs(j - 40) >= hueco // 2]
    print(hueco, f"{detras(abierta) / libre:.2g}")
```

```text
4 0.00045
8 0.11
10 0.65
```

Con un hueco de λ/5 pasa la dosmilésima parte del campo; con 0,4λ, la décima parte; con λ/2, justo en el corte, ya pasa casi todo. (No compares las rendijas anchas con el espacio libre más allá de eso: la pared refleja la onda hacia la fuente, y lo que llega detrás depende también de esas reflexiones.)

Detalles que merece la pena mirar:

- **Todo es local.** Cada actualización solo lee los vecinos inmediatos: no hay ningún sistema de ecuaciones que resolver, a diferencia del solver de Laplace del capítulo 10 o del método de los momentos del capítulo 28. Por eso FDTD escala tan bien en tarjetas gráficas: cada celda se puede calcular a la vez que las demás. El precio es que el paso de tiempo está atado al tamaño de la celda por la condición de Courant: si una pista de 0,1 mm obliga a celdas de 0,05 mm, el paso de tiempo se divide entre el mismo factor.
- **Las unidades normalizadas.** Guardar η0·H en lugar de H deja los dos campos del mismo orden de magnitud (en una onda plana del vacío, iguales) y quita μ0 y ε0 de las cuentas. El único parámetro de la rejilla es S; Δx solo hace falta para traducir pasos a segundos y celdas a metros.
- **La fuente blanda es una corriente.** Sumar un valor a Ez equivale a meter una densidad de corriente Jz en la ley de Ampère-Maxwell, ∂Ez/∂t = (1/ε)(∇×**H**)z − Jz/ε: en 2D, un hilo con corriente.
- **La guía, sin saber de modos.** El simulador no sabe nada de modos ni de frecuencias de corte: solo aplica Maxwell celda a celda con Ez = 0 en las placas. La frecuencia de corte, la longitud de onda guiada y la atenuación evanescente **salen solas**. Es lo que hace útil a FDTD: los fenómenos que no has previsto también salen.
</details>
