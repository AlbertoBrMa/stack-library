# Proyecto: una biblioteca de campos vectoriales

Los capítulos 2 y 3 han ido escribiendo, sobre la marcha, funciones de una o dos líneas: sumar vectores, el producto vectorial, una integral de línea, el flujo a través de un cubo, la divergencia en un punto. Cada una servía para un ejemplo. En este proyecto vas a ordenarlas en una **biblioteca** pequeña y coherente, con unas convenciones fijas y unas pruebas que digan si funciona: el álgebra de vectores, los cuatro operadores diferenciales (gradiente, divergencia, rotacional y laplaciano), las integrales de línea, de superficie y de volumen sobre **cualquier** curva, superficie o región que sepas describir con una fórmula, y un catálogo de geometrías (esfera, bola, circunferencia, disco) con las que comprobarás los teoremas de Gauss y de Stokes.

Repasa antes el capítulo 2 (vectores, coordenadas, elementos de línea, superficie y volumen, integrales) y el 3 (operadores y teoremas). Lo que construyas aquí es el «cálculo vectorial con números» que el resto del libro da por sabido: cada capítulo vuelve a definir en sus ejemplos lo poco que necesita (los bloques de cada capítulo se ejecutan aparte), pero la forma de pensar es la de esta biblioteca. Cuando en el capítulo 12 integres el campo de una espira o en el 17 la inductancia mutua de dos bobinas, estarás haciendo una integral de línea parametrizada como las de la etapa 3.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas `math` de la biblioteca estándar.

## Qué vas a construir

Un módulo con veinte funciones públicas. Un punto y un vector son tuplas de tres números; un **campo escalar** es una función que recibe un punto y devuelve un número, y un **campo vectorial**, una que recibe un punto y devuelve una tupla. Las curvas, superficies y regiones se describen con **parametrizaciones**: funciones de uno, dos o tres parámetros, cada uno entre 0 y 1, que devuelven un punto. El uso final:

```py
coulomb = lambda q: escala(1 / modulo(q) ** 3, q)          # r̂/r², el campo de una carga
print(flujo(coulomb, esfera(0.5)) / (4 * math.pi))          # ≈ 1
print(divergencia(coulomb, (0.3, 0.1, -0.2)))               # ≈ 0
giro = lambda q: (-q[1], q[0], 0.0)
print(integral_linea(giro, circunferencia(1.0)))            # ≈ 2π
print(flujo(lambda q: rotacional(giro, q), disco(1.0)))     # ≈ 2π: Stokes
print(integral_volumen(lambda q: 1.0, bola(2.0)))           # ≈ 33,51, el volumen
```

- **Etapa 1, álgebra**: `suma(a, b)`, `resta(a, b)`, `escala(k, a)`, `punto(a, b)` (producto escalar), `cruz(a, b)` (vectorial), `modulo(a)` y `unitario(a)`, que lanza `ValueError` con el vector nulo. Las que devuelven un vector, siempre una tupla.
- **Etapa 2, operadores**: `gradiente(f, p, h=1e-5)`, `divergencia(F, p, h=1e-5)`, `rotacional(F, p, h=1e-5)` y `laplaciano(f, p, h=1e-4)`, con diferencias centradas de paso h.
- **Etapa 3, curvas**: `integral_linea(F, camino, n=1000)` y `longitud(camino, n=1000)`, con el camino como una función `camino(t)` para t de 0 a 1, troceado en n tramos.
- **Etapa 4, superficies**: `flujo(F, superficie, n=100)` y `area(superficie, n=100)`, con la superficie como `superficie(u, v)`, troceada en n × n celdas. La orientación la da el orden de los parámetros: la normal es la de ∂**r**/∂u × ∂**r**/∂v.
- **Etapa 5, volúmenes**: `integral_volumen(f, region, n=30)`, con la región como `region(u, v, w)` y n³ celdas. El resultado no depende de la orientación de la parametrización.
- **Etapa 6, catálogo**: `esfera(radio, centro=(0, 0, 0))` (normal hacia fuera), `bola(radio, centro)`, `circunferencia(radio, centro)` (en un plano z constante, en sentido antihorario visto desde +z) y `disco(radio, centro)` (con normal +**ẑ**, coherente con la circunferencia por la regla de la mano derecha). Cada una devuelve una parametrización.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(globals())` cuando creas que tienes una etapa terminada: las pruebas buscan cada función por su nombre y se paran en la primera que falte o falle, diciéndote cuál. Van en orden de etapas. Las tolerancias son relativas (con un mínimo absoluto igual a la tolerancia) y están elegidas para los valores por defecto de h y n: si usas otros, puede que tengas que ajustarlas, y entender por qué es parte del proyecto.

```python
import math


def comprobar(lib):
    def f(nombre):
        assert nombre in lib, f"falta la función {nombre}"
        return lib[nombre]

    def cerca(a, b, tol=1e-6):
        if isinstance(b, (tuple, list)):
            return isinstance(a, tuple) and len(a) == len(b) and all(cerca(x, y, tol) for x, y in zip(a, b))
        return abs(a - b) <= tol * max(1.0, abs(b))

    def falla(funcion, *args):
        try:
            funcion(*args)
        except ValueError:
            return True
        return False

    # Etapa 1: álgebra
    suma, resta, escala, punto = f("suma"), f("resta"), f("escala"), f("punto")
    cruz, modulo, unitario = f("cruz"), f("modulo"), f("unitario")
    assert suma((1, 2, 3), (4, 5, 6)) == (5, 7, 9) and resta((1, 2, 3), (4, 5, 6)) == (-3, -3, -3)
    assert escala(2, (1, -2, 0.5)) == (2, -4, 1.0) and punto((1, 2, 3), (4, -5, 6)) == 12
    assert cruz((1, 0, 0), (0, 1, 0)) == (0, 0, 1) and cruz((0, 1, 0), (1, 0, 0)) == (0, 0, -1)
    a, b = (1.0, 2.0, -1.0), (0.5, -3.0, 2.0)
    assert cerca(punto(cruz(a, b), a), 0) and cerca(punto(cruz(a, b), b), 0)
    assert cerca(modulo(cruz(a, b)) ** 2, modulo(a) ** 2 * modulo(b) ** 2 - punto(a, b) ** 2)
    assert modulo((3, 4, 12)) == 13 and cerca(unitario((0.0, 3.0, 4.0)), (0, 0.6, 0.8))
    assert falla(unitario, (0.0, 0.0, 0.0))

    # Etapa 2: operadores
    gradiente, divergencia, rotacional = f("gradiente"), f("divergencia"), f("rotacional")
    laplaciano = f("laplaciano")
    p = (0.3, -0.4, 0.7)
    assert cerca(gradiente(lambda q: q[0] ** 2 * q[1] + math.sin(q[2]), p), (-0.24, 0.09, math.cos(0.7)))
    giro = lambda q: (-q[1], q[0], 0.0)
    assert cerca(divergencia(lambda q: q, p), 3) and cerca(divergencia(giro, p), 0)
    assert cerca(rotacional(giro, p), (0, 0, 2)) and cerca(rotacional(lambda q: (q[1], 0.0, 0.0), p), (0, 0, -1))
    campo = lambda q: (q[0] * q[1] * q[1], q[1] * q[2], q[2] * q[2] * q[0])
    assert cerca(divergencia(campo, p), 0.16 + 0.7 + 2 * 0.7 * 0.3)
    assert cerca(rotacional(campo, p), (0.4, -0.49, 0.24))
    inverso = lambda q: 1 / modulo(q)
    coulomb = lambda q: escala(1 / modulo(q) ** 3, q)
    assert cerca(laplaciano(lambda q: q[0] ** 2 + 3 * q[1] ** 2, p), 8, 1e-5)
    assert cerca(laplaciano(inverso, p), 0, 1e-5) and cerca(divergencia(coulomb, p), 0, 1e-6)
    assert cerca(gradiente(inverso, p), escala(-1, coulomb(p)))
    rot_grad = rotacional(lambda q: gradiente(inverso, q, 1e-3), p, 1e-3)
    div_rot = divergencia(lambda q: rotacional(campo, q, 1e-3), p, 1e-3)
    assert cerca(rot_grad, (0, 0, 0)) and cerca(div_rot, 0)

    # Etapa 3: curvas
    integral_linea, longitud = f("integral_linea"), f("longitud")
    diagonal = lambda t: (t, t, 0.0)
    rodeo = lambda t: (min(2 * t, 1.0), max(2 * t - 1, 0.0), 0.0)
    assert cerca(integral_linea(lambda q: (q[1], q[0], 0.0), diagonal), 1)
    assert cerca(integral_linea(giro, diagonal), 0) and cerca(integral_linea(giro, rodeo), 1)
    vuelta = lambda t: (math.cos(2 * math.pi * t), math.sin(2 * math.pi * t), 0.0)
    assert cerca(integral_linea(giro, vuelta, 4000), 2 * math.pi, 1e-5)
    assert cerca(longitud(vuelta, 4000), 2 * math.pi, 1e-5) and cerca(longitud(diagonal, 1), math.sqrt(2))
    curva = lambda t: (math.cos(3 * t), t * t, math.sin(t) + 0.5)
    potencial = lambda q: q[0] * q[1] + math.exp(q[2])
    integral = integral_linea(lambda q: gradiente(potencial, q), curva)
    assert cerca(integral, potencial(curva(1.0)) - potencial(curva(0.0)), 1e-5)

    # Etapa 4: superficies
    flujo, area = f("flujo"), f("area")
    plano = lambda u, v: (2 * u, 3 * v, 1.0)
    assert cerca(area(plano), 6) and cerca(flujo(lambda q: (0.0, 0.0, 5.0), plano), 30)
    assert cerca(flujo(lambda q: (0.0, 0.0, 5.0), lambda u, v: plano(v, u)), -30)
    r = 0.7
    globo = lambda u, v: (r * math.sin(math.pi * u) * math.cos(2 * math.pi * v),
                          r * math.sin(math.pi * u) * math.sin(2 * math.pi * v), r * math.cos(math.pi * u))
    assert cerca(area(globo), 4 * math.pi * r * r, 1e-4) and cerca(flujo(coulomb, globo), 4 * math.pi, 1e-4)
    tubo = lambda u, v: (0.2 * math.cos(2 * math.pi * u), 0.2 * math.sin(2 * math.pi * u), 3 * v)
    cable = lambda q: (q[0] / (q[0] ** 2 + q[1] ** 2), q[1] / (q[0] ** 2 + q[1] ** 2), 0.0)   # ρ̂/ρ
    assert cerca(flujo(cable, tubo), 2 * math.pi * 3, 1e-4)

    # Etapa 5: volúmenes
    integral_volumen = f("integral_volumen")
    ladrillo = lambda u, v, w: (2 * u, 3 * v, w - 1)
    assert cerca(integral_volumen(lambda q: 1.0, ladrillo), 6)
    assert cerca(integral_volumen(lambda q: 1.0, lambda u, v, w: ladrillo(v, u, w)), 6)
    assert cerca(integral_volumen(lambda q: q[0] * q[1], ladrillo), 2 * 4.5)
    nube = lambda u, v, w: (r * u * math.sin(math.pi * v) * math.cos(2 * math.pi * w),
                            r * u * math.sin(math.pi * v) * math.sin(2 * math.pi * w), r * u * math.cos(math.pi * v))
    assert cerca(integral_volumen(lambda q: 1.0, nube), 4 / 3 * math.pi * r ** 3, 1e-3)
    assert cerca(integral_volumen(lambda q: 1 - modulo(q) / r, nube), math.pi * r ** 3 / 3, 1e-3)

    # Etapa 6: catálogo y teoremas
    esfera, bola, circunferencia, disco = f("esfera"), f("bola"), f("circunferencia"), f("disco")
    c = (0.2, -0.1, 0.3)
    assert cerca(esfera(1.0, c)(0.0, 0.3), (0.2, -0.1, 1.3)) and cerca(circunferencia(2.0, c)(0.25), (0.2, 1.9, 0.3))
    assert cerca(flujo(lambda q: resta(q, c), esfera(0.5, c)), 4 * math.pi * 0.5 ** 3, 1e-4)
    assert cerca(integral_volumen(lambda q: 1.0, bola(2.0, c)), 4 / 3 * math.pi * 8, 1e-3)
    assert cerca(flujo(lambda q: (0.0, 0.0, 1.0), disco(2.0, c)), 4 * math.pi, 1e-4)
    F = lambda q: (q[0] ** 2 * q[1], q[1] * q[2] ** 2, math.sin(q[0]) + q[2])
    gauss = integral_volumen(lambda q: divergencia(F, q), bola(1.0, c))
    assert cerca(flujo(F, esfera(1.0, c)), gauss, 1e-3)
    G = lambda q: (-q[1] * q[0] ** 2 + q[2], q[0] * q[1] ** 2, q[0] * q[1] * q[2])
    stokes = flujo(lambda q: rotacional(G, q), disco(1.0, c))
    assert cerca(integral_linea(G, circunferencia(1.0, c)), stokes, 1e-4)
    hilo = lambda q: (-q[1] / (q[0] ** 2 + q[1] ** 2), q[0] / (q[0] ** 2 + q[1] ** 2), 0.0)          # φ̂/ρ
    assert cerca(integral_linea(hilo, circunferencia(0.5)), 2 * math.pi, 1e-5)
    assert abs(flujo(lambda q: rotacional(hilo, q), disco(0.5))) < 1e-6
    return "todas las pruebas superadas"
```

Algunas pruebas merecen una explicación. En la etapa 1, la penúltima línea es la **identidad de Lagrange**, |**a** × **b**|² = a²·b² − (**a**·**b**)², que es sen²α + cos²α = 1 disfrazada: comprueba a la vez que el producto vectorial tiene el módulo correcto. En la etapa 2, las dos últimas son las identidades del capítulo 3 (un gradiente no gira, un rotacional no tiene fuentes) con los operadores anidados. En la etapa 3, el campo del rodeo y la diagonal son los f1 y f2 del capítulo 2, y la última prueba es el **teorema del gradiente**: la integral de línea de ∇V a lo largo de cualquier curva es V al final menos V al principio. En la etapa 4, el flujo de **ρ̂**/ρ a través de la pared de un tubo de 3 m es 2π·3, sea cual sea su radio: la versión cilíndrica del flujo de Coulomb. Y en la etapa 6, la última prueba es el caso del capítulo 3 que parece contradecir a Stokes: la circulación del campo de un hilo alrededor del hilo es 2π, pero el flujo de su rotacional a través del disco es cero, porque el rotacional está concentrado en el eje, donde ningún punto de la rejilla cae.

## Etapa 1: álgebra de vectores

Las funciones de una línea del capítulo 2, con dos cuidados. El primero: devuelve siempre **tuplas**, no generadores ni listas, para que los resultados se puedan comparar con `==`, sumar otra vez y usar como claves. El segundo: `unitario` tiene que rechazar el vector nulo con un `ValueError` que diga por qué, en lugar de dejar escapar un `ZeroDivisionError` desde dentro: el vector nulo no tiene dirección, y quien llama tiene que saber que ha pedido algo sin sentido.

<details class="ej" markdown="1">
<summary>Pista: el producto vectorial sin memorizar la fórmula</summary>

Cada componente del resultado usa las **otras dos** componentes de los vectores, en orden cíclico: la x usa y y z; la y usa z y x; la z usa x e y. Y siempre «la primera del ciclo de **a** por la segunda de **b**, menos al revés». Si te queda el patrón, (a1·b2 − a2·b1) en la z, el resto sale girando los índices 0 → 1 → 2 → 0. Comprueba con **x̂** × **ŷ** = **ẑ**: si te sale −**ẑ**, has cambiado el orden en todas.
</details>

## Etapa 2: los operadores

Los cuatro con diferencias centradas, como en el capítulo 3, pero ahora con campos que reciben un punto. Te conviene una función auxiliar que calcule la **derivada parcial de un campo vectorial** a lo largo de un eje: la diferencia centrada de las dos tuplas, componente a componente. Con ella, la divergencia es la suma de «la componente i de la derivada a lo largo del eje i», y el rotacional sale de las tres derivadas parciales con el patrón cíclico del producto vectorial.

El laplaciano necesita un h mayor que los demás (10⁻⁴ en lugar de 10⁻⁵), porque es una segunda derivada: divide entre h² y el redondeo pesa mucho más.

<details class="ej" markdown="1">
<summary>Pista: el rotacional sale con signos cambiados</summary>

Escríbelo como si fuera **∇** × **F** con ∇ = (∂x, ∂y, ∂z): la componente x es ∂Fz/∂y − ∂Fy/∂z (la «y de nabla» por la z de **F**, menos la «z de nabla» por la y de **F**), igual que la x de **a** × **b** es a_y·b_z − a_z·b_y. Si llamas `dx`, `dy`, `dz` a las derivadas del campo a lo largo de cada eje, la componente x es `dy[2] - dz[1]`. Prueba con (−y, x, 0), que tiene que dar (0, 0, 2), y con (y, 0, 0), que da (0, 0, −1).
</details>

<details class="ej" markdown="1">
<summary>Pista: las identidades no dan exactamente cero</summary>

Las pruebas anidan operadores con h = 10⁻³ en los dos niveles. Con diferencias centradas, el rotacional discreto de un gradiente discreto es cero **exactamente** en aritmética exacta (las diferencias en x y en y conmutan, como las derivadas), así que lo que queda es solo redondeo: del orden de 10⁻¹⁶ dividido entre h² en el peor caso, 10⁻¹⁰. Si te sale mucho más, revisa que el operador de fuera derive la función que construye el de dentro, y no otra.
</details>

## Etapa 3: curvas

Un camino es una función de t, de 0 a 1. Trocéalo en n tramos con los puntos `camino(k / n)`; en cada tramo, el trocito d**l** es la flecha de un punto al siguiente y el campo se evalúa en el **punto medio** de esa flecha. Es la regla del capítulo 2. La longitud es la misma suma con |d**l**| en lugar de **F**·d**l**.

Fíjate en una ventaja de esta forma de trocear: no necesitas la derivada del camino. Y para un camino recto da el resultado exacto con un solo tramo si el campo es lineal: por eso la prueba de la longitud de la diagonal usa n = 1.

<details class="ej" markdown="1">
<summary>Pista: el camino del rodeo tiene una esquina</summary>

La función `rodeo` va de (0, 0) a (1, 0) en la primera mitad de t y de (1, 0) a (1, 1) en la segunda. Con n par, la esquina cae justo en un punto de la rejilla de t y cada tramo es recto. Con n impar, un tramo cortaría la esquina en diagonal y el resultado tendría un pequeño error: es la misma razón por la que, en una integral numérica, conviene que los cortes de la función coincidan con los bordes de los trocitos.
</details>

## Etapa 4: superficies y flujo

Una superficie es una función de dos parámetros, `superficie(u, v)`. Si mueves u un poco, el punto se desplaza a lo largo del vector ∂**r**/∂u·du; si mueves v, a lo largo de ∂**r**/∂v·dv. La celda que forman es (casi) un paralelogramo de lados esos dos vectores, y el capítulo 2 te dio su área y su orientación de una vez: su **producto vectorial**,

d**S** = (∂**r**/∂u × ∂**r**/∂v)·du·dv

Es un vector perpendicular a la superficie, de módulo el área de la celda. Con él, el flujo es la suma de **F**·d**S** en el centro de cada celda, y el área, la suma de los módulos. Calcula las dos derivadas de la parametrización con diferencias centradas en el espacio de los parámetros (con un h pequeño, como 10⁻⁶: los parámetros van de 0 a 1).

Esta receta contiene todos los elementos de superficie del capítulo 2. Con la esfera parametrizada como θ = π·u, φ = 2π·v, el producto vectorial sale r²·sen θ·**r̂**·π·2π·du·dv: el r²·sen θ·dθ·dφ de allí, ahora calculado y no memorizado.

<details class="ej" markdown="1">
<summary>Pista: el flujo de la esfera me sale −4π</summary>

La normal que da ∂**r**/∂u × ∂**r**/∂v depende del **orden** de los parámetros: cambiar u por v le da la vuelta. Con θ como primer parámetro y φ como segundo, **θ̂** × **φ̂** = **r̂**, hacia fuera. Si tu esfera usa φ primero, la normal apunta hacia dentro. No es un error de `flujo`, que hace lo que debe: es un error de la parametrización. Por eso la especificación dice que la orientación la da el orden de los parámetros, y la prueba del plano al revés lo comprueba.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué derivadas y no diferencias entre esquinas?</summary>

Podrías calcular los lados de la celda como la diferencia entre los puntos de sus bordes, **r**(u + du/2, v) − **r**(u − du/2, v). Para un plano da lo mismo, pero en una superficie curva la cuerda es más corta que el arco: en la esfera, con 50 × 50 celdas, el área sale un 6,6·10⁻⁴ corta con cuerdas y un 1,6·10⁻⁴ larga con derivadas, cuatro veces menos. Las dos convergen al refinar, pero la derivada en el centro se queda solo con el error de la regla del punto medio.
</details>

## Etapa 5: volúmenes

La misma idea con tres parámetros. Las tres derivadas ∂**r**/∂u, ∂**r**/∂v y ∂**r**/∂w son las aristas de un paralelepípedo pequeño, y su volumen es el **producto mixto**, ∂**r**/∂u · (∂**r**/∂v × ∂**r**/∂w): el área de la base (el producto vectorial) por la altura (la proyección de la tercera arista sobre la normal de la base, el producto escalar). Su valor absoluto, por du·dv·dw, es el elemento de volumen. Con la bola en esféricas, sale r²·sen θ·dr·dθ·dφ por los factores de escala de los parámetros.

El valor absoluto hace que el resultado no dependa del orden de los parámetros: un volumen no tiene orientación.

<details class="ej" markdown="1">
<summary>Pista: la integral de volumen tarda mucho</summary>

Con n = 30 hay 27.000 celdas, y en cada una evalúas la región siete veces (el centro y dos por cada derivada) y la función una vez; si la función es una divergencia, seis veces más. Son unos cientos de miles de llamadas: un segundo o dos en Python. Si tarda mucho más, revisa que no estés recalculando cosas fuera del bucle interior que no dependen de él, o que no estés construyendo listas enormes. Y no subas n para «asegurar»: con n = 30, el error en la bola ya es de 2·10⁻⁴.
</details>

## Etapa 6: el catálogo y los teoremas

Cuatro funciones que **devuelven funciones**: `esfera(radio, centro)` devuelve la parametrización de una esfera concreta, que luego se pasa a `flujo`. Escríbelas con las coordenadas esféricas y cilíndricas del capítulo 2, cuidando dos cosas: que la normal de la esfera apunte hacia fuera (el orden θ, φ) y que el disco y la circunferencia estén **orientados a juego** (si la circunferencia gira en sentido antihorario visto desde +z, la normal del disco tiene que ser +**ẑ**, por la regla de la mano derecha; si no, Stokes saldrá con el signo cambiado).

Con ellas, las pruebas comprueban los dos teoremas del capítulo 3 con campos sin ninguna simetría: el flujo a través de la esfera es la integral de la divergencia en la bola, y la circulación alrededor de la circunferencia es el flujo del rotacional por el disco. Y terminan con la excepción que confirma la regla: el campo del hilo.

<details class="ej" markdown="1">
<summary>Pista: el disco y la circunferencia, con la misma función</summary>

Un disco de radio R es una familia de circunferencias de radio R·u, para u de 0 a 1: `disco(radio, centro)` puede devolver `lambda u, v: circunferencia(radio * u, centro)(v)`. Así los dos comparten el sentido de giro y la orientación sale bien por construcción: ∂**r**/∂u apunta hacia fuera (**ρ̂**), ∂**r**/∂v en el sentido de giro (**φ̂**), y **ρ̂** × **φ̂** = **ẑ**. Reutilizar en vez de repetir no es solo cuestión de estilo: evita que dos funciones que tienen que coincidir dejen de hacerlo.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el flujo del rotacional del hilo da cero y no 2π?</summary>

Porque el rotacional de **φ̂**/ρ es cero en todos los puntos menos en el eje (capítulo 3), y la rejilla de puntos medios del disco nunca cae en el eje: el más cercano está a R/(2n) de él. Toda la circulación «vive» en un punto que la suma no ve. Con un hilo de verdad, de radio a y corriente repartida, el rotacional sería uniforme dentro del hilo y la suma lo vería si la rejilla tiene puntos dentro. Es la misma situación que la carga puntual con la divergencia: los teoremas valen para campos sin singularidades, y una singularidad lleva su «fuente» concentrada. Las leyes de Gauss y de Ampère del libro lo resuelven sumando las cargas y las corrientes por separado.
</details>

## Para ir más allá

- **Simpson en lugar del punto medio**: la regla de Simpson ajusta una parábola en cada par de trocitos y su error baja como 1/n⁴ en lugar de 1/n². Añade un parámetro `regla="medio"` o `"simpson"` a `integral_linea` y compara cuántos trocitos necesitas para el mismo error en la circunferencia.
- **Coordenadas curvas con nombre**: escribe `a_cilindricas`, `a_esfericas` y sus inversas, y funciones que conviertan un campo dado en componentes (Fρ, Fφ, Fz) a cartesianas en cada punto. Comprueba que el campo **φ̂**/ρ escrito así coincide con el de las pruebas.
- **Paso h adaptativo**: el mejor h depende de la escala del problema (capítulo 2). Una versión que estime el error comparando el resultado con h y con h/2 (la **extrapolación de Richardson**) y lo combine para cancelar el término en h² te da cuatro cifras más casi gratis.
- **Superficies cerradas a trozos**: un cubo son seis caras planas. Escribe `caja(minimo, maximo)` que devuelva la lista de sus seis parametrizaciones con la normal hacia fuera, y `flujo_cerrado(F, caras)` que las sume. Comprueba el flujo de Coulomb del capítulo 2.
- **Un campo de verdad**: con `integral_linea` y el producto vectorial, el campo magnético de una espira es una integral de línea (Biot-Savart, capítulo 12). Escribe `biot_savart(camino, corriente, p)` y compara el campo en el centro de una espira de radio R con μ0·I/(2R).

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
def suma(a, b):
    return tuple(x + y for x, y in zip(a, b))


def resta(a, b):
    return tuple(x - y for x, y in zip(a, b))


def escala(k, a):
    return tuple(k * x for x in a)


def punto(a, b):
    return sum(x * y for x, y in zip(a, b))


def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def modulo(a):
    return math.sqrt(punto(a, a))


def unitario(a):
    m = modulo(a)
    if m == 0:
        raise ValueError("el vector nulo no tiene dirección")
    return escala(1 / m, a)


def _desplazado(p, eje, d):
    q = list(p)
    q[eje] += d
    return tuple(q)


def _parcial(f, p, eje, h):
    """Diferencia centrada de f (escalar o vectorial) a lo largo de un eje."""
    a, b = f(_desplazado(p, eje, h)), f(_desplazado(p, eje, -h))
    if isinstance(a, tuple):
        return escala(1 / (2 * h), resta(a, b))
    return (a - b) / (2 * h)


def gradiente(f, p, h=1e-5):
    return tuple(_parcial(f, p, eje, h) for eje in range(3))


def divergencia(F, p, h=1e-5):
    return sum(_parcial(F, p, eje, h)[eje] for eje in range(3))


def rotacional(F, p, h=1e-5):
    dx, dy, dz = (_parcial(F, p, eje, h) for eje in range(3))
    return (dy[2] - dz[1], dz[0] - dx[2], dx[1] - dy[0])


def laplaciano(f, p, h=1e-4):
    vecinos = sum(f(_desplazado(p, eje, s * h)) for eje in range(3) for s in (1, -1))
    return (vecinos - 6 * f(p)) / h ** 2


def integral_linea(F, camino, n=1000):
    total, a = 0.0, camino(0.0)
    for k in range(1, n + 1):
        b = camino(k / n)
        total += punto(F(escala(0.5, suma(a, b))), resta(b, a))
        a = b
    return total


def longitud(camino, n=1000):
    puntos = [camino(k / n) for k in range(n + 1)]
    return sum(modulo(resta(b, a)) for a, b in zip(puntos, puntos[1:]))


def _tangente(r, args, k, h=1e-6):
    """Derivada de la parametrización r respecto de su argumento k (diferencia centrada)."""
    mas, menos = list(args), list(args)
    mas[k] += h
    menos[k] -= h
    return escala(1 / (2 * h), resta(r(*mas), r(*menos)))


def _centros(n, dimensiones):
    """Centros de las celdas de una rejilla de n por lado en [0, 1]^dimensiones."""
    valores = [(k + 0.5) / n for k in range(n)]
    celdas = [()]
    for _ in range(dimensiones):
        celdas = [c + (v,) for c in celdas for v in valores]
    return celdas


def _elementos_superficie(superficie, n):
    """Centro y elemento de superficie vectorial r_u × r_v·du·dv de cada celda."""
    for uv in _centros(n, 2):
        ds = cruz(_tangente(superficie, uv, 0), _tangente(superficie, uv, 1))
        yield superficie(*uv), escala(1 / n ** 2, ds)


def flujo(F, superficie, n=100):
    return sum(punto(F(c), ds) for c, ds in _elementos_superficie(superficie, n))


def area(superficie, n=100):
    return sum(modulo(ds) for _, ds in _elementos_superficie(superficie, n))


def integral_volumen(f, region, n=30):
    total = 0.0
    for uvw in _centros(n, 3):
        ru, rv, rw = (_tangente(region, uvw, k) for k in range(3))
        total += f(region(*uvw)) * abs(punto(ru, cruz(rv, rw)))
    return total / n ** 3


def _esfericas(r, theta, phi, centro):
    return suma(centro, (r * math.sin(theta) * math.cos(phi),
                         r * math.sin(theta) * math.sin(phi),
                         r * math.cos(theta)))


def esfera(radio, centro=(0.0, 0.0, 0.0)):
    return lambda u, v: _esfericas(radio, math.pi * u, 2 * math.pi * v, centro)


def bola(radio, centro=(0.0, 0.0, 0.0)):
    return lambda u, v, w: _esfericas(radio * u, math.pi * v, 2 * math.pi * w, centro)


def circunferencia(radio, centro=(0.0, 0.0, 0.0)):
    def camino(t):
        return suma(centro, (radio * math.cos(2 * math.pi * t), radio * math.sin(2 * math.pi * t), 0.0))
    return camino


def disco(radio, centro=(0.0, 0.0, 0.0)):
    return lambda u, v: circunferencia(radio * u, centro)(v)


print(comprobar(globals()))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **`_parcial` sirve para escalares y vectores.** Con ella, `gradiente` deriva un campo escalar en los tres ejes, y `divergencia` y `rotacional` se escriben en una línea cada una a partir de las tres derivadas del campo vectorial. Es la idea de ∇ como «vector de derivadas»: los tres operadores son la misma derivada combinada de tres maneras (por un escalar, con un producto escalar, con un producto vectorial).
- **`_centros` genera la rejilla de cualquier dimensión.** Las superficies y los volúmenes recorren las mismas celdas centradas, y la única diferencia es qué se hace en cada una: un producto vectorial (dos aristas) o un producto mixto (tres). Los elementos de superficie y de volumen del capítulo 2 no aparecen escritos en ningún sitio: salen de la parametrización.
- **Las superficies devuelven generadores; los volúmenes, una suma directa.** `_elementos_superficie` es un generador porque lo usan dos funciones (`flujo` y `area`) que hacen cosas distintas con cada celda. La lista de centros de `_centros` con n = 30 en tres dimensiones son 27.000 tuplas, unos pocos megas: aceptable aquí, pero con n = 200 serían 8 millones, y entonces convendría generarlos sobre la marcha (con `itertools.product`).
- **Los teoremas se comprueban con campos sin simetría.** Con un campo radial, el flujo y la integral de la divergencia coincidirían por la simetría aunque hubiera un error de orientación que se cancelara. El campo F de la etapa 6 no tiene ninguna simetría y el centro de la esfera no está en el origen: si algo está mal orientado o mal escalado, no cuadra.
- **El paso de `_tangente` es fijo, 10⁻⁶,** porque los parámetros van de 0 a 1 y las parametrizaciones del catálogo son suaves. Con una parametrización de escala muy distinta (una espira de 10 km, o un parámetro que recorra mil vueltas) habría que escalarlo, por lo que explica el capítulo 2 sobre el mejor h.
</details>
