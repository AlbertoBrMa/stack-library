# Proyecto final: un dipolo por el método de los momentos

El capítulo 27 calculó el diagrama y la resistencia del dipolo de media onda **suponiendo** que la corriente era senoidal, y se encontró con un límite: la parte reactiva de la impedancia y el acortamiento que hace resonar una antena real dependen de cómo es de verdad la corriente, y eso solo lo deciden las ecuaciones de Maxwell en la superficie del hilo. En este proyecto vas a dejar de suponer. Vas a trocear el dipolo en segmentos, escribir la condición que tiene que cumplir el campo sobre el conductor y convertirla en un sistema de ecuaciones lineales cuya solución es la corriente: el **método de los momentos**, que Roger Harrington sistematizó en 1968 (*Field Computation by Moment Methods*) y que está en el corazón de los programas de antenas de hilo, como el NEC (*Numerical Electromagnetics Code*) y sus herederos.

Con la corriente calcularás la impedancia de entrada, la longitud a la que el dipolo resuena, el diagrama de radiación y su directividad, y comprobarás que la potencia que entra por los bornes es la que sale radiada. Y verás de dónde sale la diferencia entre tu resultado y los 73 + j42,5 Ω de los libros. Repasa antes el potencial vector retardado y el dipolo elemental del capítulo 26, el dipolo de media onda del capítulo 27, las integrales numéricas del capítulo 2 y la potencia compleja del capítulo 24 de *Circuitos*. La parte de mesa, al final, es opcional.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`cmath`, `math`, `random` para las pruebas). Todas las distancias van en longitudes de onda (λ = 1, k = 2π), así que la impedancia sale en ohmios sin más constante que η0.

## Qué vas a construir

Seis funciones públicas. El uso final:

```py
zin, corrientes = impedancia_dipolo(0.5, 0.001, 40)   # L = λ/2, radio λ/1000, 40 segmentos
print(zin)                                            # ≈ 85,7 + j45,6 Ω
p = potencia_radiada(corrientes, 0.5)                 # con corrientes en A y r = 1 λ
print(2 * p / abs(corrientes[20]) ** 2)               # ≈ 85,7 Ω: la parte real de zin
```

- `gauss_legendre(n) -> (nodos, pesos)`: los n nodos y pesos de la cuadratura de Gauss-Legendre en [−1, 1]; `ValueError` si n < 1.
- `resolver(a, b) -> x`: resuelve a·x = b con números complejos por eliminación gaussiana con pivoteo parcial, sin modificar a ni b; `ValueError` si el sistema es singular.
- `integrales_segmento(z, z1, z2, radio, k) -> (I0, I1)`: las integrales del núcleo G = e^(−jkR)/(4πR) sobre el segmento [z1, z2] del eje, vistas desde el punto z de la superficie del hilo, I0 = ∫G dz′ e I1 = ∫u·G dz′, con u = (z′ − z1)/(z2 − z1).
- `impedancia_dipolo(largo, radio, n) -> (zin, corrientes)`: la impedancia de entrada de un dipolo de esa longitud y ese radio (en λ), alimentado en el centro con 1 V, troceado en n segmentos iguales (n par), y la lista de las n + 1 corrientes en los nodos, con ceros en las puntas. `ValueError` si n es impar o el radio no es positivo y menor que un segmento.
- `campo_lejano(corrientes, largo, theta) -> float`: el módulo de Eθ·r en el campo lejano en la dirección θ.
- `potencia_radiada(corrientes, largo) -> float`: la potencia total radiada, integrando el campo lejano sobre la esfera.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(gauss_legendre, resolver, integrales_segmento, impedancia_dipolo, campo_lejano, potencia_radiada)` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella.

```python
import cmath
import math
import random


def comprobar(gauss_legendre, resolver, integrales_segmento, impedancia_dipolo, campo_lejano,
              potencia_radiada):
    def falla(funcion, *args):
        try:
            funcion(*args)
        except ValueError:
            return True
        return False

    # Etapa 1: la cuadratura de Gauss-Legendre
    nodos, pesos = gauss_legendre(1)
    assert abs(nodos[0]) < 1e-15 and abs(pesos[0] - 2) < 1e-15
    nodos, pesos = gauss_legendre(2)
    assert sorted(round(x, 12) for x in nodos) == [round(-1 / math.sqrt(3), 12), round(1 / math.sqrt(3), 12)]
    nodos, pesos = gauss_legendre(8)
    for grado in range(16):                       # exacta hasta el grado 2n − 1 = 15
        exacta = 0 if grado % 2 else 2 / (grado + 1)
        assert abs(sum(w * x**grado for x, w in zip(nodos, pesos)) - exacta) < 1e-13, grado
    assert abs(sum(w * math.cos(x) for x, w in zip(nodos, pesos)) - 2 * math.sin(1)) < 1e-14
    assert falla(gauss_legendre, 0)

    # Etapa 2: un sistema de ecuaciones complejo
    a = [[2, 1j], [1j, 2]]
    x = resolver(a, [1, 0])
    assert abs(x[0] - 0.4) < 1e-15 and abs(x[1] + 0.2j) < 1e-15
    assert a == [[2, 1j], [1j, 2]], "resolver no debe cambiar sus argumentos"
    assert resolver([[0, 1], [1, 0]], [3, 4]) == [4, 3], "hace falta pivotar"
    random.seed(28)
    m = [[complex(random.uniform(-1, 1), random.uniform(-1, 1)) for _ in range(12)] for _ in range(12)]
    b = [complex(random.uniform(-1, 1), random.uniform(-1, 1)) for _ in range(12)]
    x = resolver(m, b)
    assert max(abs(sum(f[c] * x[c] for c in range(12)) - bi) for f, bi in zip(m, b)) < 1e-12
    assert falla(resolver, [[1, 2], [2, 4]], [1, 1])

    # Etapa 3: el núcleo sobre un segmento
    i0, i1 = integrales_segmento(0.0, -0.01, 0.01, 0.001, 0.0)    # k = 0: solo la parte analítica
    assert abs(i0 - 2 * math.asinh(10) / (4 * math.pi)) < 1e-15 and abs(i1 - i0 / 2) < 1e-15
    k = 2 * math.pi
    i0, i1 = integrales_segmento(0.3, 0.0, 0.0125, 0.001, k)
    n = 4000
    g = [cmath.exp(-1j * k * math.hypot(0.3 - z, 0.001)) / (4 * math.pi * math.hypot(0.3 - z, 0.001))
         for z in ((j + 0.5) * 0.0125 / n for j in range(n))]
    assert abs(i0 - sum(g) * 0.0125 / n) < 1e-9
    assert abs(i1 - sum(gj * (j + 0.5) / n for j, gj in enumerate(g)) * 0.0125 / n) < 1e-9
    i0, i1 = integrales_segmento(0.00625, 0.0, 0.0125, 0.001, k)
    assert abs(i1 - i0 / 2) < 1e-12, "en el centro del segmento, u·G pesa la mitad"

    # Etapa 4: la impedancia del dipolo
    zin, corrientes = impedancia_dipolo(0.5, 0.001, 40)
    assert 84 < zin.real < 88 and 43 < zin.imag < 48, zin
    assert len(corrientes) == 41 and corrientes[0] == corrientes[-1] == 0
    assert all(abs(corrientes[j] - corrientes[40 - j]) < 1e-12 for j in range(41))
    assert abs(1 / corrientes[20] - zin) < 1e-12
    fino, _ = impedancia_dipolo(0.5, 1e-9, 40)
    assert abs(fino - (73.1 + 42.5j)) < 3, f"un hilo infinitamente fino: {fino}"
    assert impedancia_dipolo(0.47, 0.001, 40)[0].imag < 0 < impedancia_dipolo(0.48, 0.001, 40)[0].imag
    corto, _ = impedancia_dipolo(0.1, 0.001, 20)
    assert corto.imag < -500 and 1 < corto.real < 2.5, corto
    assert falla(impedancia_dipolo, 0.5, 0.001, 41) and falla(impedancia_dipolo, 0.5, 0.02, 40)

    # Etapa 5: el diagrama y la energía
    assert campo_lejano(corrientes, 0.5, 0.0) == 0.0
    assert abs(campo_lejano(corrientes, 0.5, 1.0) - campo_lejano(corrientes, 0.5, math.pi - 1.0)) < 1e-9
    p = potencia_radiada(corrientes, 0.5)
    assert abs(2 * p / abs(corrientes[20]) ** 2 / zin.real - 1) < 0.005, "la energía se conserva"
    u_max = max(campo_lejano(corrientes, 0.5, (j + 0.5) * math.pi / 360) ** 2 for j in range(360))
    d = 4 * math.pi * u_max / (2 * math.sqrt(1.25663706127e-6 / 8.8541878188e-12) * p)
    assert 1.62 < d < 1.68, d
    forma = campo_lejano(corrientes, 0.5, math.pi / 3) / campo_lejano(corrientes, 0.5, math.pi / 2)
    teoria = math.cos(math.pi / 2 * math.cos(math.pi / 3)) / math.sin(math.pi / 3)
    assert abs(forma / teoria - 1) < 0.01
    return "todas las pruebas superadas"
```

## Etapa 1: la cuadratura de Gauss-Legendre

Todo el método son integrales: del núcleo sobre un segmento, de una función base contra otra, del campo lejano sobre la esfera. La regla del punto medio del capítulo 2 necesitaría cientos de puntos por segmento; **Gauss-Legendre** con 8 puntos integra exactamente cualquier polinomio de grado hasta 15, y las funciones suaves de este proyecto, con errores que no se ven en las cifras que importan.

La idea: en vez de repartir los puntos a distancias iguales, se eligen las **n raíces del polinomio de Legendre** Pn(x), y cada una lleva su peso wi = 2/((1 − xi²)·Pn′(xi)²). Los polinomios se calculan con la recurrencia de Bonnet, k·Pk = (2k − 1)·x·Pk−1 − (k − 1)·Pk−2, partiendo de P0 = 1 y P1 = x, y las raíces, con el método de Newton desde una buena aproximación inicial, xi ≈ cos(π(i − 1/4)/(n + 1/2)). Para integrar en un intervalo [a, b] cualquiera, se cambia de variable: z = a + (x + 1)(b − a)/2, y cada peso se multiplica por (b − a)/2.

Escribe `gauss_legendre(n)`, que devuelva las listas de nodos y pesos y lance `ValueError` si n < 1.

<details class="ej" markdown="1">
<summary>Pista: la derivada sale de la misma recurrencia</summary>

Cuando el bucle termina tienes Pn(x) y Pn−1(x), y con ellos la derivada sin otra recurrencia: Pn′(x) = n·(x·Pn(x) − Pn−1(x))/(x² − 1). Newton converge en cuatro o cinco pasos desde la aproximación del coseno; para cuando el paso baje de 1e-15. Calcula el peso con la derivada de la **última** iteración, la del punto ya convergido.
</details>

## Etapa 2: resolver un sistema complejo

El método acaba en un sistema Z·I = V de unas decenas de ecuaciones con coeficientes complejos. Lo resuelves tú con **eliminación gaussiana** (capítulo 9 de *Circuitos*): para cada columna, se elige como pivote la fila con el coeficiente de mayor módulo (**pivoteo parcial**), se intercambia con la actual y se anulan los coeficientes de debajo restando múltiplos de ella; después se despejan las incógnitas de abajo arriba (**sustitución regresiva**).

El pivoteo no es un adorno. Sin él, un cero en la diagonal (la segunda prueba, [[0, 1], [1, 0]]) hace dividir por cero, y un coeficiente muy pequeño hace dividir por casi cero y amplifica los errores de redondeo. La matriz del dipolo no lo necesitaría, pero otros problemas sí.

Escribe `resolver(a, b)`: trabaja sobre una copia (la matriz ampliada [a | b]), no toques los argumentos y lanza `ValueError` si el mejor pivote de una columna es nulo.

<details class="ej" markdown="1">
<summary>Pista: la copia y la comprobación de singularidad</summary>

`[list(fila) + [valor] for fila, valor in zip(a, b)]` construye la matriz ampliada y, de paso, copia cada fila: así el `assert` que comprueba que `a` no ha cambiado pasa. Para la singularidad basta con mirar el pivote elegido: si el mayor módulo de la columna, desde la diagonal hacia abajo, es (prácticamente) cero, ninguna fila sirve. En [[1, 2], [2, 4]] la segunda fila es el doble de la primera y, tras eliminar, el pivote de la segunda columna queda exactamente en 0.
</details>

## Etapa 3: el núcleo sobre un segmento

Aquí empieza la física. El dipolo es un hilo de radio a a lo largo del eje z, desde −L/2 hasta L/2, cortado en el centro por los bornes. La corriente I(z′) circula por la superficie, pero en un hilo fino se aproxima por una corriente en el **eje**, y la condición de contorno se impone en la **superficie**: la distancia entre el punto donde se mira el campo (z, en la superficie) y el punto fuente (z′, en el eje) es R = √((z − z′)² + a²). Es el **núcleo reducido** del hilo fino, y su gran ventaja es que R nunca vale cero.

El potencial vector retardado del capítulo 26 se escribe entonces como una integral de la corriente por el **núcleo** G = e^(−jkR)/(4πR):

A_z(z) = μ0 ∫ I(z′)·G(z − z′) dz′

El método va a necesitar dos integrales de G sobre cada segmento [z1, z2]: la del núcleo solo, I0 = ∫G dz′, y la del núcleo multiplicado por la coordenada local u = (z′ − z1)/(z2 − z1), que va de 0 a 1 por el segmento, I1 = ∫u·G dz′. Con ellas se integra cualquier corriente que varíe linealmente dentro del segmento.

El problema: cuando z cae dentro del segmento, G tiene un pico de altura 1/(4πa), mucho más estrecho que el segmento, y Gauss con 8 puntos lo pisa mal. La solución es **separar la singularidad**: e^(−jkR)/R = 1/R + (e^(−jkR) − 1)/R. El primer término tiene primitiva exacta, ∫dz′/R = asinh((z′ − z)/a), y el segundo es suave (cuando R → 0 tiende a −jk), así que Gauss lo integra sin problema. Para I1, la parte analítica sale de escribir z′ − z1 = (z′ − z) + (z − z1): la primitiva de (z′ − z)/R es R.

Escribe `integrales_segmento(z, z1, z2, radio, k)` con esa separación y 8 nodos de Gauss en la parte suave.

<details class="ej" markdown="1">
<summary>Pista: las dos partes analíticas</summary>

Con A = asinh((z2 − z)/a) − asinh((z1 − z)/a):

- ∫dz′/R = A.
- ∫u·dz′/R = (R2 − R1 + (z − z1)·A)/(z2 − z1), donde R1 y R2 son las distancias a los extremos, `math.hypot(z1 - z, a)` y `math.hypot(z2 - z, a)`.

La primera prueba usa k = 0: entonces la parte suave vale exactamente cero y las integrales son solo las analíticas, lo que comprueba esas fórmulas por separado. La segunda compara con una suma de 4000 puntos lejos de la singularidad, donde la fuerza bruta sí funciona. La tercera es una simetría: en el centro del segmento, u y 1 − u pesan igual, así que I1 = I0/2.
</details>

## Etapa 4: la impedancia del dipolo

Ahora el método propiamente dicho. El campo eléctrico que crea la corriente del hilo sale de los potenciales del capítulo 26 (en el gauge de Lorenz):

E_z = −jω·A_z − ∂Φ/∂z,  con  Φ(z) = (1/ε0) ∫ q(z′)·G dz′  y  q = −(1/jω)·dI/dz′

La segunda relación es la conservación de la carga: donde la corriente cambia a lo largo del hilo, se acumula carga. La **condición de contorno** es la de los capítulos 8 y 22: en la superficie de un conductor perfecto, el campo eléctrico tangencial total es cero. El campo total es el que crea la corriente más el que aplica el generador, y el generador se modela como un **hueco de anchura nula** (*delta-gap*) en z = 0: un campo E_inc = V·δ(z), cuya integral a través del hueco es la tensión V de los bornes. Así que, en toda la superficie, E_z(z) + V·δ(z) = 0. Es la **ecuación de Pocklington**, escrita en la forma de potenciales mixtos.

Esa ecuación tiene que cumplirse en infinitos puntos con una incógnita, I(z′), que tiene infinitos grados de libertad. El método de los momentos lo reduce a un problema finito en dos pasos:

1. **Se desarrolla la corriente en funciones base**: I(z′) = Σ In·Tn(z′), donde Tn es un **triángulo** de altura 1 en el nodo n que baja a cero en los nodos vecinos. Con n segmentos hay n − 1 nodos interiores, y la corriente queda lineal a trozos, nula en las puntas (en el extremo de un hilo la corriente no tiene adónde ir).
2. **Se prueba la ecuación con las mismas funciones** (método de **Galerkin**): en vez de exigirla punto a punto, se multiplica por cada triángulo Tm y se integra a lo largo del hilo. Es el «momento» que da nombre al método.

![Esquema de un dipolo troceado en ocho segmentos iguales de longitud Δ, de −L/2 a L/2, con el generador en el centro, dibujado como un círculo con una onda. Encima, siete triángulos de altura 1, uno por nodo interior, cada uno apoyado en los dos segmentos vecinos; el del nodo 2 está resaltado en amarillo y el del nodo central, el 4, en azul. Más arriba, la corriente como suma de los triángulos multiplicados por sus coeficientes: una línea quebrada con un punto en cada nodo, nula en las puntas y máxima en el centro.](figures/28-triangles.svg "Funciones base triangulares: la corriente queda lineal a trozos y nula en las puntas")

Al integrar por partes el término del potencial escalar, la derivada pasa de Φ al triángulo de prueba, y la ecuación m queda Σ Zmn·In = Vm, con

Zmn = jkη0 ∫∫ Tm(z)·Tn(z′)·G dz′ dz + (η0/jk) ∫∫ Tm′(z)·Tn′(z′)·G dz′ dz

(donde se ha usado ωμ0 = kη0 y 1/(ωε0) = η0/k). El primer término es el **inductivo**, el del potencial vector; el segundo, el **capacitivo**, el de las cargas, con las pendientes de los triángulos, que son ±1/Δ. Y el lado derecho es fácil: Vm = ∫Tm·V·δ(z) dz = V·Tm(0), que vale V para el nodo central y 0 para todos los demás. Con V = 1, la impedancia de entrada es la inversa de la corriente en el nodo central: Zin = 1/I_centro.

Cada triángulo ocupa dos segmentos, así que Zmn suma cuatro parejas de medios triángulos. Lo eficiente es calcular una vez, para cada pareja de segmentos (p, q), las integrales dobles de las cuatro combinaciones de «subida» (u) y «bajada» (1 − u) y la de G sola, y montar luego la matriz sumando. La integral exterior, en z, va con Gauss sobre el segmento p; la interior, en z′, es `integrales_segmento` sobre q, que te da justo lo que hace falta: ∫(1 − u)·G = I0 − I1 e ∫u·G = I1.

Escribe `impedancia_dipolo(largo, radio, n)`. Con n = 40, la matriz es de 39 × 39 y el cálculo tarda una fracción de segundo.

<details class="ej" markdown="1">
<summary>Pista: cómo describir un triángulo</summary>

El triángulo del nodo m es la «subida» del segmento m − 1 (vale u, de 0 a 1, con pendiente +1/Δ) y la «bajada» del segmento m (vale 1 − u, pendiente −1/Δ). Si guardas cada triángulo como dos tuplas (segmento, cuál de las dos mitades, pendiente), Zmn es un doble bucle de dos por dos sobre esas tuplas: el término inductivo toma de la tabla la integral de la mitad de m contra la mitad de n, y el capacitivo, el producto de las dos pendientes por la integral de G sola.
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué no Hallén con pulsos</summary>

La formulación más sencilla de los libros es la de **Hallén**, con la corriente en **pulsos** (constante en cada segmento) y la ecuación impuesta en el centro de cada uno. Funciona para la resistencia, pero la reactancia no converge: en mis pruebas pasa de 63 Ω con 41 segmentos a 50 Ω con 201, y en cuanto el segmento se hace más corto que el radio, oscila. Fikioris y Wu demostraron (*IEEE Transactions on Antennas and Propagation*, vol. 49, 2001, pp. 383–392) que la ecuación de Hallén con núcleo reducido y generador ideal **no tiene solución**, y que las soluciones numéricas empeoran al afinar la malla. La formulación de Galerkin también usa el núcleo reducido, pero las integrales dobles suavizan el problema y la impedancia converge, despacio.
</details>

<details class="ej" markdown="1">
<summary>Pista: los resultados que esperan las pruebas</summary>

Con L = λ/2, a = λ/1000 y 40 segmentos debe salir algo como 85,7 + j45,6 Ω, más que los 73,1 + j42,5 Ω del capítulo 27: el radio finito y el hueco de anchura nula cambian la corriente y, con ella, la impedancia. Con un hilo de 1e-9 λ, casi una línea, se acerca a la teoría (75,2 + j42,5 Ω). Al acortar de 0,48 λ a 0,47 λ la reactancia cambia de signo: ahí está la resonancia, algo por debajo de media onda. Y un dipolo de 0,1 λ tiene una reactancia capacitiva enorme, de unos −1000 Ω.
</details>

## Etapa 5: el diagrama y la energía

Con la corriente ya calculada, el campo lejano es la suma del de cada trocito como un dipolo elemental del capítulo 26, con su fase de retardo, que en el campo lejano es la diferencia de camino z′·cos θ:

Eθ·r = (jη0k·sin θ/4π)·e^(−jkr) ∫ I(z′)·e^(jkz′·cos θ) dz′

Escribe `campo_lejano(corrientes, largo, theta)`, que integre la corriente lineal a trozos con Gauss en cada segmento y devuelva el módulo, y `potencia_radiada(corrientes, largo)`, que sume la densidad de potencia |Eθ·r|²/(2η0) sobre la esfera: P = ∫ U(θ)·2π·sin θ dθ, con unos cientos de franjas en θ.

La prueba importante es la última de energía. La potencia que entra por los bornes es P = ½·Re(V·I*) = ½·|I|²·Re(Zin), con V = 1, y la que sale es la que calculas integrando el campo lejano. Son dos cálculos distintos, en los bornes y en el infinito, y el método no impone que coincidan: si coinciden, la corriente es coherente con Maxwell. Después, la directividad: D = 4π·U_max/P, que para media onda tiene que salir cerca del 1,641 del capítulo 27.

<details class="ej" markdown="1">
<summary>Pista: la potencia y la directividad</summary>

`potencia_radiada` es una suma de punto medio en θ: con n = 180 franjas, θ = (m + 0,5)·π/n, y cada franja aporta U(θ)·2π·sin θ·(π/n). Para la directividad, la prueba busca U_max en 360 direcciones y usa η0 = √(μ0/ε0) con las constantes del CODATA 2022; usa tú las mismas en todo el código, o la comparación de energía saldrá desplazada en la tercera cifra.
</details>

## En la mesa (opcional)

Esta parte es opcional y necesita un **NanoVNA** (un analizador de redes vectorial de bolsillo, de los que cuestan unas decenas de euros) que llegue al menos a 600 MHz, como el NanoVNA-H. Vas a medir la impedancia de un dipolo de verdad y compararla con tu programa.

Primero, lo que emite. Un analizador de redes es un generador: mide inyectando una señal y viendo qué vuelve. Durante el barrido, el dipolo radia esa señal. El fabricante no publica una potencia de salida oficial; las medidas publicadas por aficionados dan del orden de −10 dBm (0,1 mW) por debajo de 300 MHz, y por encima el NanoVNA trabaja con armónicos de su oscilador, según la documentación del proyecto, así que la señal es aún más débil. Es una potencia ínfima, unas 250 veces por debajo de los 25 mW de un emisor de 868 MHz de uso libre (capítulo 27), pero sigue siendo una emisión: haz barridos cortos, no dejes el aparato barriendo sin parar con la antena puesta y no conectes nunca un amplificador.

El montaje: dos varillas de hilo de cobre rígido de 1 mm de diámetro y 15 cm cada una, en línea, separadas 2 o 3 mm en el centro y soldadas al vivo y a la malla de un conector SMA. Entre el conector y el analizador, un cable coaxial corto con tres o cuatro ferritas de abrazadera (de las que se cierran sobre el cable) junto a la antena: sin ellas, por la cara exterior de la malla vuelve corriente (el dipolo es simétrico y el coaxial no) y el cable radia como parte de la antena, con lo que mides «dipolo más cable». Calibra el NanoVNA (abierto, corto y carga) en el extremo del cable, barre de 400 a 550 MHz y aleja la antena medio metro de cualquier metal y de tu mano.

La solución calcula lo que debería salir con este mismo programa (30 cm, radio de 0,5 mm, 40 segmentos):

| f (MHz) | Z calculada (Ω) | ROE respecto a 50 Ω |
|---|---|---|
| 430 | 51,6 − j91,3 | 5,03 |
| 450 | 59,5 − j51,9 | 2,54 |
| 470 | 68,6 − j12,8 | 1,47 |
| 476,5 (resonancia) | 71,9 | 1,44 |
| 490 | 79,2 + j26,5 | 1,85 |
| 510 | 91,5 + j66,1 | 3,00 |

Son valores calculados, no medidos. Lo razonable es encontrar la resonancia (la reactancia que pasa por cero) entre 460 y 480 MHz y una resistencia de 65 a 80 Ω en ella: el hueco del centro, el conector y las varillas que no quedan perfectamente rectas desplazan la medida unos pocos por ciento. La frecuencia a la que media onda en el vacío mide exactamente 30 cm es 499,7 MHz; que tu dipolo resuene unos 23 MHz por debajo es el **acortamiento** que el programa predice.

## Avería

Supón que montas el dipolo y la resonancia sale a unos 450 MHz, con menos de 40 Ω, y además la curva cambia cuando mueves el cable coaxial con la mano o lo acercas a la mesa. Quitas el cable, conectas el dipolo con un adaptador directamente al analizador y la resonancia sube cerca de los 476 MHz calculados, con unos 70 Ω, y deja de moverse.

<details class="ej" markdown="1">
<summary>¿Qué está pasando?</summary>

El cable forma parte de la antena. El coaxial lleva la corriente de vuelta por la cara **interior** de la malla, pero en el punto de alimentación la varilla conectada a la malla también reparte corriente hacia la cara **exterior**, y esa corriente circula por fuera del cable como si fuera una tercera rama del dipolo. La antena es entonces más larga y asimétrica, por eso resuena más abajo y con otra resistencia, y como la parte exterior del cable cambia cuando lo mueves, la medida cambia con él.

El remedio es el que se saltó: las ferritas junto a la antena (que presentan una impedancia alta a la corriente de la cara exterior sin tocar la de dentro) o un **balun** 1:1. Es el mismo mecanismo de la corriente en modo común que hace radiar un cable de una placa (capítulo 26 y capítulo 17 de *Diseño de placas*).
</details>

## Para ir más allá

- **Hallén con pulsos**: programa la formulación de la segunda pista de la etapa 4 y comprueba tú cómo se comporta su reactancia al afinar la malla.
- **Hueco de anchura finita**: sustituye la delta por un campo uniforme V/g repartido en un hueco de anchura g, con Vm = (V/g)·∫ Tm sobre el hueco. La parte capacitiva espuria de la alimentación baja y la impedancia deja de crecer al afinar la malla.
- **Una antena Yagi**: varios hilos paralelos (un dipolo alimentado, un reflector algo más largo detrás y un director más corto delante). El núcleo entre hilos distintos usa la distancia real entre ellos en vez del radio, y la matriz crece en bloques. Calcula el diagrama y comprueba que la directividad hacia el director supera con claridad los 2,15 dBi del dipolo solo.
- **Antenas largas**: barre la longitud hasta 1,5 λ y compara la resistencia y la directividad con la tabla del capítulo 27.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>


```python
import cmath
import math

MU0 = 1.25663706127e-6
EPS0 = 8.8541878188e-12
ETA0 = math.sqrt(MU0 / EPS0)
K = 2 * math.pi                     # distancias en longitudes de onda


def gauss_legendre(n):
    if n < 1:
        raise ValueError("hace falta al menos un nodo")
    nodos, pesos = [], []
    for i in range(1, n + 1):
        x = math.cos(math.pi * (i - 0.25) / (n + 0.5))
        for _ in range(100):
            p_ant, p = 1.0, x
            for grado in range(2, n + 1):
                p_ant, p = p, ((2 * grado - 1) * x * p - (grado - 1) * p_ant) / grado
            derivada = n * (x * p - p_ant) / (x * x - 1)
            paso = p / derivada
            x -= paso
            if abs(paso) < 1e-15:
                break
        nodos.append(x)
        pesos.append(2 / ((1 - x * x) * derivada * derivada))
    return nodos, pesos


def resolver(a, b):
    n = len(b)
    m = [list(fila) + [valor] for fila, valor in zip(a, b)]
    for col in range(n):
        piv = max(range(col, n), key=lambda f: abs(m[f][col]))
        if abs(m[piv][col]) < 1e-300:
            raise ValueError("el sistema es singular")
        m[col], m[piv] = m[piv], m[col]
        for f in range(col + 1, n):
            factor = m[f][col] / m[col][col]
            for c in range(col, n + 1):
                m[f][c] -= factor * m[col][c]
    x = [0j] * n
    for f in range(n - 1, -1, -1):
        x[f] = (m[f][n] - sum(m[f][c] * x[c] for c in range(f + 1, n))) / m[f][f]
    return x


NODOS, PESOS = gauss_legendre(8)


def integrales_segmento(z, z1, z2, radio, k=K):
    """∫G dz' y ∫u·G dz' sobre [z1, z2], con u = (z' − z1)/(z2 − z1) y G = e^(−jkR)/(4πR)."""
    d = z2 - z1
    analitica0 = math.asinh((z2 - z) / radio) - math.asinh((z1 - z) / radio)
    analitica1 = (math.hypot(z2 - z, radio) - math.hypot(z1 - z, radio) + (z - z1) * analitica0) / d
    suave0 = suave1 = 0j
    for x, w in zip(NODOS, PESOS):
        u = (x + 1) / 2
        r = math.hypot(z - (z1 + u * d), radio)
        g = (cmath.exp(-1j * k * r) - 1) / r * w * d / 2
        suave0 += g
        suave1 += g * u
    return (analitica0 + suave0) / (4 * math.pi), (analitica1 + suave1) / (4 * math.pi)


def _parejas(bordes, radio):
    """Para cada pareja de segmentos (p, q): ∫∫ de cada mitad de triángulo por G, y ∫∫ G."""
    n, d = len(bordes) - 1, bordes[1] - bordes[0]
    tabla = {}
    for p in range(n):
        for q in range(n):
            mitades = [[0j, 0j], [0j, 0j]]
            plano = 0j
            for x, w in zip(NODOS, PESOS):
                u = (x + 1) / 2
                i0, i1 = integrales_segmento(bordes[p] + u * d, bordes[q], bordes[q + 1], radio)
                peso = w * d / 2
                for s, fuera in enumerate((1 - u, u)):
                    for t, dentro in enumerate((i0 - i1, i1)):
                        mitades[s][t] += fuera * dentro * peso
                plano += i0 * peso
            tabla[p, q] = mitades, plano
    return tabla


def impedancia_dipolo(largo, radio, n):
    if n < 2 or n % 2:
        raise ValueError("el número de segmentos tiene que ser par")
    if not 0 < radio < largo / n:
        raise ValueError("el radio tiene que ser positivo y menor que un segmento")
    d = largo / n
    bordes = [-largo / 2 + i * d for i in range(n + 1)]
    tabla = _parejas(bordes, radio)

    def mitades(m):                 # el triángulo del nodo m: (segmento, mitad, pendiente)
        return (m - 1, 1, 1 / d), (m, 0, -1 / d)

    z = [[0j] * (n - 1) for _ in range(n - 1)]
    for m in range(1, n):
        for q_nodo in range(1, n):
            total = 0j
            for p, s, dp in mitades(m):
                for q, t, dq in mitades(q_nodo):
                    triangulos, plano = tabla[p, q]
                    total += 1j * K * ETA0 * triangulos[s][t] + ETA0 / (1j * K) * dp * dq * plano
            z[m - 1][q_nodo - 1] = total
    excitacion = [1.0 if m == n // 2 else 0.0 for m in range(1, n)]
    corrientes = [0j] + resolver(z, excitacion) + [0j]
    return 1 / corrientes[n // 2], corrientes


def campo_lejano(corrientes, largo, theta):
    """|Eθ|·r con la corriente lineal a trozos: suma exacta de cada tramo con Gauss."""
    n = len(corrientes) - 1
    d = largo / n
    suma = 0j
    for i in range(n):
        for x, w in zip(NODOS, PESOS):
            u = (x + 1) / 2
            z = -largo / 2 + (i + u) * d
            corriente = corrientes[i] * (1 - u) + corrientes[i + 1] * u
            suma += corriente * cmath.exp(1j * K * z * math.cos(theta)) * w * d / 2
    return ETA0 * K * math.sin(theta) / (4 * math.pi) * abs(suma)


def potencia_radiada(corrientes, largo, n=180):
    paso = math.pi / n
    return sum(campo_lejano(corrientes, largo, t) ** 2 / (2 * ETA0) * 2 * math.pi * math.sin(t) * paso
               for t in ((m + 0.5) * paso for m in range(n)))

pruebas = (gauss_legendre, resolver, integrales_segmento, impedancia_dipolo, campo_lejano, potencia_radiada)
print(comprobar(*pruebas))  # => todas las pruebas superadas
```

**La convergencia y el hilo fino.** Cómo cambia la impedancia al afinar la malla y al adelgazar el hilo:

```python
for n in (20, 40, 80):
    z, _ = impedancia_dipolo(0.5, 0.001, n)
    print(f"n = {n:2}: {z.real:6.2f} {z.imag:+6.2f}j")
for radio in (1e-4, 1e-6, 1e-9):
    z, _ = impedancia_dipolo(0.5, radio, 40)
    print(f"a = {radio:.0e}: {z.real:6.2f} {z.imag:+6.2f}j")
```

```text
n = 20:  84.63 +44.11j
n = 40:  85.68 +45.60j
n = 80:  86.40 +46.54j
a = 1e-04:  80.07 +44.58j
a = 1e-06:  76.76 +43.32j
a = 1e-09:  75.21 +42.48j
```

**La teoría del capítulo 27, con las mismas herramientas.** El método de la FEM inducida da, para media onda, R = (η0/4π)·Cin(2π) y X = (η0/4π)·Si(2π), con Cin(x) = ∫(1 − cos t)/t dt y Si(x) = ∫ sin t/t dt desde 0 hasta x. Con la cuadratura de la etapa 1 en 32 tramos:

```python
def integral(f, a, b, tramos=32):
    h = (b - a) / tramos
    return sum(f(a + (i + (x + 1) / 2) * h) * w * h / 2
               for i in range(tramos) for x, w in zip(NODOS, PESOS))

cin = integral(lambda t: (1 - math.cos(t)) / t, 0, 2 * math.pi)
si = integral(lambda t: math.sin(t) / t, 0, 2 * math.pi)
print(round(ETA0 / (4 * math.pi) * cin, 2), round(ETA0 / (4 * math.pi) * si, 2))  # => 73.08 42.52
```

**La resonancia**, por bisección entre 0,47 λ y 0,48 λ, donde las pruebas vieron el cambio de signo de la reactancia:

```python
bajo, alto = 0.47, 0.48
for _ in range(14):
    medio = (bajo + alto) / 2
    if impedancia_dipolo(medio, 0.001, 40)[0].imag < 0:
        bajo = medio
    else:
        alto = medio
z_res, _ = impedancia_dipolo(medio, 0.001, 40)
print(round(medio, 4), round(z_res.real, 1))  # => 0.4757 72.0
```

**El dipolo de la mesa**: 30 cm y 0,5 mm de radio, pasados a longitudes de onda en cada frecuencia, y la ROE respecto a 50 Ω (capítulos 22 y 23):

```python
C0 = 299_792_458.0


def dipolo_real(f_hz, largo_m=0.30, radio_m=0.0005, n=40):
    lam = C0 / f_hz
    return impedancia_dipolo(largo_m / lam, radio_m / lam, n)[0]


def roe(z, z0=50.0):
    gamma = abs((z - z0) / (z + z0))
    return (1 + gamma) / (1 - gamma)


for f_mhz in (430, 450, 470, 490, 510):
    z = dipolo_real(f_mhz * 1e6)
    print(f"{f_mhz} MHz: {z.real:6.2f} {z.imag:+7.2f}j  ROE {roe(z):.2f}")
bajo, alto = 470e6, 490e6                     # la resonancia, ahora por bisección en frecuencia
for _ in range(14):
    f_res = (bajo + alto) / 2
    if dipolo_real(f_res).imag < 0:
        bajo = f_res
    else:
        alto = f_res
print(round(f_res / 1e6, 1), round(dipolo_real(f_res).real, 1), round(C0 / 0.60 / 1e6, 1))  # => 476.5 71.9 499.7
```

```text
430 MHz:  51.56  -91.25j  ROE 5.03
450 MHz:  59.50  -51.88j  ROE 2.54
470 MHz:  68.64  -12.75j  ROE 1.47
490 MHz:  79.23  +26.48j  ROE 1.85
510 MHz:  91.54  +66.12j  ROE 3.00
```

### Detalles que merece la pena mirar

![Dos gráficas del módulo de la corriente a lo largo del dipolo, normalizado a su valor en el centro, frente a z en longitudes de onda. A la izquierda, el dipolo de media onda, de −0,25 a 0,25: la curva calculada por momentos, en azul, queda algo por encima de la senoidal discontinua en todo el hilo y tiene una pequeña muesca en el centro, con dos máximos de 1,01 a los lados del generador. A la derecha, el de 0,1 longitudes de onda: la senoidal es casi un triángulo, y la calculada cae de golpe de 1 a 0,76 junto al generador y luego baja casi recta hasta cero, por debajo del triángulo.](figures/28-current.svg "La corriente calculada frente a la senoidal: más llena en media onda y con un salto junto al generador en el dipolo corto")

![Gráfica de la resistencia y la reactancia de entrada de un dipolo de radio λ/1000 frente a su longitud, de 0,35 a 0,65 longitudes de onda, con el eje vertical de −300 a 400 Ω. Las curvas discontinuas son la FEM inducida con corriente senoidal y los puntos, el método de los momentos con 40 segmentos. La reactancia, en amarillo, sube casi recta de unos −230 a 380 Ω, con los puntos sobre la curva, y cruza el cero cerca de 0,475. La resistencia, en azul, sube de 30 a 180 Ω en la teoría, pero los puntos se separan hacia arriba desde media onda hasta unos 270 Ω en 0,65.](figures/28-impedance.svg "Impedancia del dipolo frente a su longitud: la reactancia coincide con la teoría; la resistencia, no tanto en los dipolos largos")


- **Por qué sale 85,7 y no 73,1 Ω.** Los 73,1 + j42,5 Ω del capítulo 27 suponen dos cosas: que la corriente es exactamente senoidal y que el hilo no tiene grosor. Ninguna es cierta en tu cálculo. Con a = λ/1000, la corriente se aparta de la senoide (primera figura de abajo) y la resistencia sube; al adelgazar el hilo hasta 1e-9 λ, la impedancia baja a 75,2 + j42,5 Ω, a dos ohmios de la teoría. Lo que queda es el **hueco de anchura nula**: un generador puntual tiene, en el modelo, una capacidad propia infinita entre las dos caras del corte, y cada vez que afinas la malla el método la «ve» un poco más. Por eso la impedancia crece cerca de un ohmio cada vez que duplicas los segmentos: es la convergencia lenta que anunció la etapa 4, y el motivo por el que los programas serios modelan el generador con un hueco finito.
- **La reactancia acierta y la resistencia se desvía.** En la segunda figura, la X calculada cae encima de la de la FEM inducida en todo el rango: la parte reactiva depende sobre todo de la energía almacenada cerca del hilo, que la senoide describe bien. La R, en cambio, crece más deprisa que la teoría al alargar el dipolo, porque la corriente calculada es más llena que la senoide (primera figura): radia más por cada amperio que entra por los bornes, y R = 2P/|I|².
- **La resonancia está más abajo.** El dipolo resuena con 0,4757 λ, un 4,9 % más corto que media onda, y con unos 72 Ω, porque los 42,5 Ω inductivos de la media onda exacta desaparecen al acortarlo. Es la regla práctica de cortar el dipolo «un 5 % más corto», que ahora sale de un cálculo y depende del radio: un hilo más grueso resuena aún más corto.
- **La energía cuadra sin forzarla.** La comprobación de la etapa 5 relaciona los bornes con el campo en el infinito. Que salga al 0,1 % no es casualidad del método de Galerkin: la impedancia que da es estacionaria, y con la corriente calculada la potencia que entra y la que se radia son la misma integral vista de dos formas. Un signo mal en el término capacitivo la rompe enseguida.
- **El dipolo corto se va de la teoría.** Con 0,1 λ, la resistencia sale 1,54 Ω frente a los 1,97 Ω de la corriente triangular del capítulo 26, y la reactancia de unos −984 Ω. La corriente calculada no es un triángulo limpio: cae bruscamente al lado del generador, otra vez por la capacidad del hueco, que en un dipolo corto pesa mucho más porque toda la antena es una capacidad pequeña.
- **La matriz es simétrica.** Galerkin da Zmn = Znm, que es la **reciprocidad**: podrías calcular solo media matriz.
- **El coste.** La eliminación cuesta del orden de n³ operaciones: con 40 segmentos no se nota, pero con miles de segmentos domina, y los programas grandes pasan a métodos iterativos.

</details>
