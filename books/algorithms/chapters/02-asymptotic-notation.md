# La notación asintótica

En el capítulo 1 contaste comparaciones y viste que filtrar con una lista hacía un millón con mil elementos y cuatro millones con dos mil. Para comparar algoritmos no necesitas el número exacto, sino **cómo crece**: si al duplicar los datos el trabajo se duplica, se cuadruplica o apenas cambia. Esa forma de crecer es lo que resume la notación O (y sus hermanas Ω y Θ), el idioma en el que se habla de algoritmos en los libros, en la documentación de Python y en las entrevistas de trabajo.

En este capítulo vas a aprender ese idioma con precisión: qué se cuenta exactamente (las convenciones que sigue el resto del libro), las matemáticas que hacen falta (logaritmos, sumatorios e inducción, explicados desde cero), qué significan O, Ω y Θ y qué no significan, la diferencia entre el mejor, el peor y el caso medio, y cómo leer el coste de un fragmento de código mirándolo.

## Qué se cuenta: el modelo de coste

Para contar operaciones hay que decidir qué es una operación. El modelo que usan este libro y casi todos los de algoritmos supone una máquina en la que cuestan **una unidad** cada una de estas **operaciones elementales**:

- asignar un valor a una variable;
- sumar, restar, multiplicar, dividir o comparar dos números que caben en una palabra de la máquina (64 bits);
- leer o escribir una posición de un array dado su índice;
- seguir un puntero, llamar a una función y volver de ella.

Es el **modelo RAM** (*random-access machine*, no confundir con la memoria): cualquier posición de memoria se lee en el mismo tiempo. No es verdad del todo, y el capítulo 3 mide cuánto se aparta (la caché), pero es una aproximación que acierta en lo importante: cómo escala el coste.

Tres avisos para Python, porque ahí el modelo engaña:

- `x in lista`, `lista.index(x)`, `sorted(xs)`, `a + b` con listas o un *slice* `xs[1:]` **no** son operaciones elementales: recorren o copian datos. Hay que contarlos por lo que hacen por dentro (capítulo 1).
- Los enteros de Python no tienen tamaño fijo. Sumar dos números de un millón de cifras no cuesta 1: cuesta en proporción a sus cifras. Mientras los números quepan en 64 bits (y los de este libro casi siempre caben), los tratamos como elementales.
- Comparar dos cadenas cuesta, en el peor caso, en proporción a su longitud (se comparan carácter a carácter hasta la primera diferencia).

Y dos **convenciones** que se mantienen en todo el libro:

1. **No se cuenta todo, sino la operación representativa**: la que está en el bucle más interno y cuyo número domina al resto. Al buscar y ordenar, las comparaciones entre elementos; en una tabla hash, los sondeos (las casillas que se miran); en un árbol en disco, las lecturas de bloque; en un grafo, los vértices y aristas visitados. Cada capítulo dice qué cuenta, y los ejemplos lo instrumentan con un contador.
2. **`n` es el tamaño de la entrada**: el número de elementos de la lista, de vértices del grafo, de caracteres de la cadena. Cuando hay varios tamaños independientes se usan varias letras (`n` y `m`), y no se mezclan.

## Quedarse con lo que crece

Supón que cuentas las operaciones de un programa y te sale `f(n) = 3n² + 10n + 50`. ¿Qué parte importa?

```python
def f(n):
    return 3 * n**2 + 10 * n + 50

print([f"{3 * n**2 / f(n):.1%}" for n in (10, 100, 1_000, 1_000_000)])  # => ['66.7%', '96.6%', '99.7%', '100.0%']
```

Con diez elementos, el término `n²` ya es dos tercios del total; con mil, el 99,7 %. Los términos de menor grado (`10n`, `50`) dejan de importar en cuanto `n` crece un poco, y la constante 3 no cambia la **forma** del crecimiento: duplicar `n` cuadruplica el coste, valga lo que valga esa constante. La notación asintótica formaliza ese «quedarse con lo que crece, sin constantes». Antes, tres herramientas matemáticas que aparecen en todo el libro.

## Logaritmos desde cero

Una potencia de 2 es multiplicar 2 por sí mismo: 2³ = 2 · 2 · 2 = 8, 2¹⁰ = 1024. El **logaritmo en base 2** es la operación inversa: `log₂ n` es el exponente al que hay que elevar 2 para obtener `n`. Como 2¹⁰ = 1024, `log₂ 1024 = 10`.

La forma útil de pensarlo en algoritmos: **`log₂ n` es cuántas veces puedes partir `n` por la mitad hasta llegar a 1**. Una lista de 16 elementos se parte en 8, 4, 2 y 1: cuatro mitades, y `log₂ 16 = 4`. Esa es la razón por la que aparecen logaritmos en todas partes: cada vez que un algoritmo descarta la mitad de los datos en cada paso (la búsqueda binaria, capítulo 9) o los parte en dos mitades (mergesort, capítulo 11), el número de pasos o de niveles es un logaritmo.

![Cuatro filas de casillas, una debajo de otra, que representan partir una lista por la mitad. La primera fila tiene 16 casillas; la segunda, 8; la tercera, 4; la cuarta, 2, y la última, 1. En cada fila, la mitad que se conserva está destacada en azul. A la derecha de cada fila, el número de partidas hechas hasta entonces: 0, 1, 2, 3 y 4. El rótulo final dice que 16 se parte cuatro veces y que log₂ 16 = 4.](figures/02-halving.svg "log₂ n cuenta cuántas veces se puede partir n por la mitad")

```python
import math

def mitades(n):
    veces = 0
    while n > 1:
        n //= 2
        veces += 1
    return veces

print(mitades(16), mitades(1_000), mitades(1_000_000))  # => 4 9 19
print(math.log2(16), round(math.log2(1_000_000), 2))  # => 4.0 19.93
print((1_000_000).bit_length())  # => 20
```

Cuando `n` no es potencia de 2, el logaritmo no es entero (`log₂ 10⁶ ≈ 19,93`) y las mitades enteras dan su parte entera, ⌊log₂ n⌋ (los corchetes ⌊ ⌋ significan «redondeado hacia abajo»). `int.bit_length()` da cuántos bits hacen falta para escribir el número en binario (capítulo 2 de *Cómo funciona un ordenador*), que es ⌊log₂ n⌋ + 1. Lo que hay que retener: **el logaritmo crece muy despacio**. De mil a un millón de elementos (mil veces más), `log₂ n` pasa de 10 a 20.

Tres propiedades que se usan en el libro, todas consecuencia de cómo se multiplican las potencias:

- `log₂(a · b) = log₂ a + log₂ b` (multiplicar suma exponentes: 2³ · 2⁴ = 2⁷).
- `log₂(nᵏ) = k · log₂ n`. Por eso `log₂(n²) = 2 log₂ n`: elevar al cuadrado solo duplica el logaritmo.
- **Cambio de base**: `log_b n = log₂ n / log₂ b`. El logaritmo en otra base es el de base 2 dividido entre una **constante**. Por eso, en la notación O, la base da igual: `log₁₀ n` y `log₂ n` se diferencian en el factor fijo `log₂ 10 ≈ 3,32`.

```python
n = 1_000_000
print(round(math.log10(n), 4), round(math.log2(n) / math.log2(10), 4))  # => 6.0 6.0
print(round(math.log2(n**2) / math.log2(n), 4))  # => 2.0
```

**Convención del libro**: `log n`, sin base, es **logaritmo en base 2**. Cuando haga falta otra base, se escribe (`log₁₀`, o `ln` para el logaritmo natural, de base e ≈ 2,718, que sale en las probabilidades).

## Sumatorios: sumar lo que hace cada vuelta

Cuando un bucle hace un trabajo distinto en cada vuelta, el total es una suma. Se escribe con la letra griega sigma: `Σ_{i=1}^{n} i` significa «la suma de `i` para `i` desde 1 hasta `n`», es decir, 1 + 2 + … + n. Dos sumas aparecen constantemente.

**La suma aritmética**, 1 + 2 + … + n. Se atribuye a Gauss de niño el truco de sumarla dos veces, una al derecho y otra al revés, emparejando términos:

```text
  1   +   2   + … + (n-1) +   n
  n   + (n-1) + … +   2   +   1
-----------------------------------
(n+1) + (n+1) + … + (n+1) + (n+1)     ← n parejas
```

Dos veces la suma son `n` parejas que valen `n + 1` cada una, así que la suma es `n(n + 1)/2`. Es la que sale de un bucle anidado en el que el interno da `i` vueltas: crece como `n²/2`.

**La suma geométrica**, 1 + 2 + 4 + … + 2ᵏ, donde cada término dobla al anterior. Vale `2ᵏ⁺¹ - 1`: si la escribes en binario, es un número con `k + 1` unos (`1111₂ = 15 = 2⁴ - 1`). La consecuencia, que usarás en los arrays dinámicos (capítulo 5) y en el teorema maestro (capítulo 4): **en una serie que se dobla, el último término pesa tanto como todos los anteriores juntos** (más uno).

```python
n = 1_000
print(sum(range(1, n + 1)), n * (n + 1) // 2)  # => 500500 500500
k = 10
print(sum(2**i for i in range(k + 1)), 2 ** (k + 1) - 1)  # => 2047 2047
print(sum(2**i for i in range(k)) < 2**k)  # => True
```

## Inducción: demostrar para todos los `n`

Comprobar una fórmula con `n = 1000` no demuestra que valga para todo `n`. Un ejemplo célebre, de Euler: `n² + n + 41` da un número primo para `n = 0, 1, 2…`, durante cuarenta casos seguidos.

```python
def es_primo(m):
    return m > 1 and all(m % d for d in range(2, math.isqrt(m) + 1))

print(all(es_primo(n * n + n + 41) for n in range(40)))  # => True
print(40 * 40 + 40 + 41, 41 * 41)  # => 1681 1681
```

Con `n = 40` sale 1681 = 41²: no es primo. Cuarenta comprobaciones no demostraban nada. Para afirmar algo de **todos** los `n` hace falta una demostración, y la herramienta para los enunciados sobre números naturales es la **inducción**. Funciona como una fila de fichas de dominó:

1. **Caso base**: demuestras que el enunciado vale para el primer valor (normalmente `n = 1` o `n = 0`). La primera ficha cae.
2. **Paso inductivo**: demuestras que, **si** vale para un `n` cualquiera, **entonces** vale para `n + 1`. Cada ficha que cae tira a la siguiente.

Con las dos cosas, vale para todos: el caso base da el 1, el paso da el 2 a partir del 1, el 3 a partir del 2, y así sin fin.

Demostración de que `1 + 2 + … + n = n(n + 1)/2`:

- **Caso base**, `n = 1`: la suma es 1 y la fórmula da 1 · 2 / 2 = 1.
- **Paso**: supón que vale para `n` (esa suposición se llama **hipótesis de inducción**). Entonces la suma hasta `n + 1` es la suma hasta `n` más `n + 1`, que por la hipótesis es `n(n + 1)/2 + (n + 1) = (n + 1)(n/2 + 1) = (n + 1)(n + 2)/2`. Es la fórmula con `n + 1` en lugar de `n`.

La suma geométrica sale igual: si `1 + 2 + … + 2ᵏ = 2ᵏ⁺¹ - 1`, añadir `2ᵏ⁺¹` da `2 · 2ᵏ⁺¹ - 1 = 2ᵏ⁺² - 1`.

Hay una variante, la **inducción fuerte**, en la que el paso supone que el enunciado vale para **todos** los valores menores que `n`, no solo para `n - 1`. Es la que encaja con los algoritmos recursivos que parten el problema en mitades: el capítulo 4 la usa para demostrar que una función recursiva es correcta.

## O, Ω y Θ

Ya tienes lo necesario para las definiciones. Sean `f(n)` y `g(n)` dos funciones que dan, para cada tamaño, un número de operaciones.

- **`f(n) = O(g(n))`** («`f` es O de `g`») si existen una constante `c > 0` y un tamaño `n₀` a partir del cual `f(n) ≤ c · g(n)`. Es una **cota superior**: a partir de cierto tamaño, `f` no crece más deprisa que `g` (salvo por un factor fijo).
- **`f(n) = Ω(g(n))`** (omega) si existen `c > 0` y `n₀` a partir del cual `f(n) ≥ c · g(n)`. Es una **cota inferior**: `f` crece al menos como `g`.
- **`f(n) = Θ(g(n))`** (theta) si las dos cosas a la vez: existen `c₁`, `c₂` y `n₀` tales que `c₁ · g(n) ≤ f(n) ≤ c₂ · g(n)` a partir de `n₀`. `f` crece **exactamente** como `g`, salvo constantes.

![Gráfica de tres curvas frente a n, de 0 a 40, con un eje vertical de operaciones de 0 a 6 000. En el centro, en tinta, f(n) = 3n² + 10n + 50. Por encima, en azul y discontinua, la cota 4n²; por debajo, en amarillo y discontinua, la cota 3n². Para n pequeño, f queda por encima de 4n²; las dos curvas se cruzan cerca de n = 14, marcado con una línea vertical «n₀ = 14». A partir de ahí, f queda siempre entre 3n² y 4n²: es Θ(n²).](figures/02-big-theta.svg "Θ(n²): a partir de n₀, f queda encerrada entre dos múltiplos de n²")

Con el ejemplo de antes, `f(n) = 3n² + 10n + 50` es Θ(n²). La cota inferior es fácil: `f(n) ≥ 3n²` para todo `n ≥ 1`, porque los otros términos son positivos (`c₁ = 3`). Para la superior, prueba `c₂ = 4`: hace falta `3n² + 10n + 50 ≤ 4n²`, es decir, `10n + 50 ≤ n²`, que se cumple a partir de `n = 14` (con 13: 180 > 169; con 14: 190 ≤ 196). El ordenador no lo demuestra, pero sí lo comprueba en un rango, que es la mejor forma de no equivocarse con las cuentas:

```python
print(all(3 * n**2 <= f(n) <= 4 * n**2 for n in range(14, 100_000)))  # => True
print([n for n in range(1, 20) if f(n) > 4 * n**2])  # => [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]
```

(La demostración para todo `n ≥ 14` es otra inducción, o un argumento directo: si `n ≥ 14`, `n² ≥ 14n = 10n + 4n ≥ 10n + 56 > 10n + 50`.)

De las definiciones salen las reglas que usarás a diario:

- **Las constantes multiplicativas desaparecen**: `5n` es Θ(n); `n/2` también.
- **En una suma, manda el término que más crece**: `n² + n log n + 1000` es Θ(n²).
- **Los productos se multiplican**: un bucle de `n` vueltas que en cada una hace un trabajo Θ(m) cuesta Θ(n · m).
- **La base del logaritmo no importa** (por el cambio de base), y por eso se escribe `O(log n)` sin base.
- **Un polinomio es Θ de su término de mayor grado**: `aₖnᵏ + … + a₀`, con `aₖ > 0`, es Θ(nᵏ).

Y los malentendidos más frecuentes:

- **O es solo una cota superior.** Que la búsqueda binaria sea O(n) es cierto (nunca hace más de `n` comparaciones) pero inútil: es O(log n), y de hecho Θ(log n). En la práctica, mucha gente escribe O cuando quiere decir Θ. En este libro, O se usa para «como mucho» y Θ cuando el crecimiento es exactamente ese.
- **La O no dice nada de tamaños pequeños.** Las definiciones hablan de «a partir de `n₀`». Un algoritmo Θ(n²) con constante 1 puede ganar a uno Θ(n log n) con constante 50 para todos los tamaños que vayas a ver: el capítulo 3 lo mide.
- **O(1) no significa rápido**, sino que no depende de `n`. Una petición HTTP que siempre tarda 200 ms es O(1).

## Mejor, peor y caso medio

Para una misma `n`, un algoritmo puede hacer trabajos muy distintos según **qué** datos reciba. La búsqueda lineal (recorrer la lista hasta encontrar el valor) lo muestra bien:

```python
def busqueda_lineal(xs, x):
    comparaciones = 0
    for i, valor in enumerate(xs):
        comparaciones += 1
        if valor == x:
            return i, comparaciones
    return -1, comparaciones

xs = list(range(10))
print(busqueda_lineal(xs, 0), busqueda_lineal(xs, 9), busqueda_lineal(xs, 42))  # => (0, 1) (9, 10) (-1, 10)
```

- **Mejor caso**: el valor está el primero. Una comparación: Θ(1).
- **Peor caso**: está el último o no está. `n` comparaciones: Θ(n).
- **Caso medio**: depende de qué entradas sean probables, y hay que decirlo. Si el valor está y cualquier posición es igual de probable, la media de comparaciones es la **esperanza**: cada resultado posible por su probabilidad, sumado.

La esperanza merece un ejemplo, porque sale en muchos capítulos (las tablas hash, quicksort, los filtros de Bloom). Si el valor está en la posición `i` (contando desde 0), cuesta `i + 1` comparaciones, y cada posición tiene probabilidad `1/n`. La esperanza es `Σ (i + 1) · 1/n = (1 + 2 + … + n)/n = (n + 1)/2`, por la suma aritmética. Con 10 elementos, 5,5:

```python
from fractions import Fraction

n = 10
esperanza = sum(Fraction(busqueda_lineal(xs, x)[1], n) for x in xs)
print(esperanza, (n + 1) / 2)  # => 11/2 5.5
```

Es la mitad del peor caso, pero sigue siendo Θ(n): la media no cambia la forma del crecimiento, solo la constante. (`Fraction` hace las cuentas con fracciones exactas, sin errores de redondeo: 11/2 es 5,5.)

No confundas el **caso** con la **cota**: «peor caso» dice qué entrada miras; O, Ω y Θ dicen cómo describes lo que cuesta. Se combinan: «la búsqueda lineal es Θ(n) en el peor caso y Θ(1) en el mejor». Cuando alguien dice sin más «es O(n)», casi siempre habla del peor caso, que es lo que garantiza que nada saldrá peor.

Un segundo ejemplo, con un algoritmo de ordenación. La ordenación por inserción (capítulo 10) recorre la lista y va metiendo cada elemento en su sitio entre los anteriores, desplazando a la derecha los que son mayores. Cuenta los desplazamientos:

```python
from itertools import permutations

def desplazamientos_insercion(xs):
    a, movidos = list(xs), 0
    for i in range(1, len(a)):
        x, j = a[i], i - 1
        while j >= 0 and a[j] > x:
            a[j + 1] = a[j]
            j -= 1
            movidos += 1
        a[j + 1] = x
    assert a == sorted(xs)
    return movidos

n = 6
print(desplazamientos_insercion(range(n)), desplazamientos_insercion(range(n, 0, -1)))  # => 0 15
todas = [desplazamientos_insercion(p) for p in permutations(range(n))]
print(len(todas), Fraction(sum(todas), len(todas)))  # => 720 15/2
```

Ordenada, ningún desplazamiento (mejor caso, Θ(n) contando el recorrido). Al revés, `n(n - 1)/2 = 15` (peor caso, Θ(n²)). Y la media sobre las 720 ordenaciones posibles de seis elementos, todas igual de probables, es exactamente 7,5: la mitad del peor caso, `n(n - 1)/4`. Otra vez, el caso medio es cuadrático. Una pista de por qué la ordenación por inserción es útil de todos modos: con datos **casi** ordenados se acerca al mejor caso. Timsort, el algoritmo de `list.sort` en CPython, la usa para los tramos cortos (capítulo 11).

El libro usa además otras dos formas de medir que no son ni mejor ni peor caso: el **coste amortizado** (el coste medio por operación en una secuencia larga, garantizado aunque alguna operación suelta sea cara; capítulo 5) y el **coste esperado de un algoritmo aleatorio**, donde la media es sobre las decisiones al azar del propio algoritmo y no sobre los datos (quicksort con pivote aleatorio, capítulo 11).

## Leer el coste de un fragmento

Con la práctica, el coste se lee mirando el código. Las reglas, cada una con su comprobación:

**Secuencia: se suman** (y manda el mayor). **Bucle: se multiplica** el número de vueltas por lo que cuesta cada una. Dos bucles anidados de `n` y `m` vueltas, `n · m`:

```python
def anidados(n, m):
    pasos = 0
    for i in range(n):
        for j in range(m):
            pasos += 1
    return pasos

print(anidados(100, 30))  # => 3000
```

**Bucle interno que depende del externo**: hay que sumar. Si el interno da `i` vueltas, el total es `0 + 1 + … + (n - 1) = n(n - 1)/2`: sigue siendo Θ(n²). Es el patrón de «comparar cada par una vez»:

```python
def pares(n):
    pasos = 0
    for i in range(n):
        for j in range(i):
            pasos += 1
    return pasos

print(pares(100), 100 * 99 // 2)  # => 4950 4950
```

**Bucle que divide o multiplica su variable**: da Θ(log n) vueltas, porque es partir por la mitad hasta llegar a 1 (o doblar hasta llegar a `n`):

```python
def doblando(n):
    pasos, i = 0, 1
    while i < n:
        i *= 2
        pasos += 1
    return pasos

print(doblando(1_000), doblando(1_000_000), math.ceil(math.log2(1_000_000)))  # => 10 20 20
```

**Un bucle de `n` vueltas con uno logarítmico dentro**: Θ(n log n), el coste de las buenas ordenaciones:

```python
def lineal_por_log(n):
    return sum(doblando(n) for _ in range(n))

print(lineal_por_log(1_024))  # => 10240
```

**Bucle interno que no se reinicia**: cuidado, aquí la regla de multiplicar engaña. Este fragmento tiene dos bucles anidados y es Θ(n), porque `j` solo avanza y en total no puede dar más de `n` vueltas sumando las de todas las `i`:

```python
def dos_punteros(xs, ys):
    """Cuántos elementos de xs están en ys; las dos listas, ordenadas."""
    pasos = comunes = j = 0
    for x in xs:
        while j < len(ys) and ys[j] < x:
            j += 1
            pasos += 1
        if j < len(ys) and ys[j] == x:
            comunes += 1
    return comunes, pasos

print(dos_punteros(list(range(0, 2_000, 2)), list(range(0, 2_000, 3))))  # => (334, 666)
```

Es la técnica de los **dos punteros**, que reaparece al fusionar listas ordenadas (mergesort, capítulo 11) y en el diff (capítulo 26). La lección: cuando un bucle no se reinicia, cuenta el **total** de vueltas, no las vueltas por vuelta.

**Llamadas a funciones**: cuestan lo que cuesta su cuerpo con esos datos. Una llamada a `sorted` dentro de un bucle de `n` vueltas es `n · Θ(n log n)`; un `x in lista`, `n · Θ(n)`. La documentación de Python no publica una tabla oficial de costes, pero la wiki del proyecto mantiene una (*TimeComplexity*) con los de CPython, y el capítulo 8 de *Python por dentro* explica de dónde salen los de `list`, `dict` y `set`.

## La escalera de los órdenes de crecimiento

Los órdenes que aparecen en el libro, de menor a mayor, con lo que valen para varios tamaños:

```python
filas = {                                   # el logaritmo decimal de cada coste
    "1": lambda n: 0,
    "log n": lambda n: math.log10(math.log2(n)),
    "n": lambda n: math.log10(n),
    "n log n": lambda n: math.log10(n * math.log2(n)),
    "n²": lambda n: 2 * math.log10(n),
    "2ⁿ": lambda n: n * math.log10(2),
}

def aproximado(exponente):
    return f"{10**exponente:.3g}" if exponente < 15 else f"10^{exponente:.0f}"

for nombre, g in filas.items():
    print(f"{nombre:>8}", *(f"{aproximado(g(n)):>9}" for n in (10, 100, 1_000, 10**6)))
```

```text
       1         1         1         1         1
   log n      3.32      6.64      9.97      19.9
       n        10       100     1e+03     1e+06
 n log n      33.2       664  9.97e+03  1.99e+07
      n²       100     1e+04     1e+06     1e+12
      2ⁿ  1.02e+03     10^30    10^301 10^301030
```

(Las cuentas se hacen con logaritmos decimales porque `2**(10**6)` es un entero de 301 030 cifras: no cabe en un número de coma flotante. `10^30` quiere decir un 1 seguido de 30 ceros.)

![Gráfica con el eje vertical logarítmico, de 1 a 10¹², frente a n de 1 a 1 000 en el eje horizontal lineal. Seis curvas, de abajo arriba: 1, una línea horizontal; log n, que apenas sube hasta 10; n, que llega a 1 000; n log n, que llega a unos 10 000; n², que llega a un millón, y 2ⁿ, que sube casi en vertical y se sale de la gráfica antes de n = 40. Una línea horizontal discontinua marca 10⁹, unos 20 segundos de Python puro en la máquina del autor.](figures/02-growth-orders.svg "Los órdenes de crecimiento: con escala logarítmica, la distancia entre curvas son factores de diez")

Para tener una referencia de tiempo: en la máquina del autor, un bucle de Python puro que solo suma da unos 50 millones de vueltas por segundo (20 ns cada una, medido con `timeit`), y un bucle sencillo en C, del orden de mil millones. Con eso, un millón de elementos se procesa así:

- Θ(n) o Θ(n log n): de milisegundos a un segundo, incluso en Python.
- Θ(n²): 10¹² operaciones, horas en C y días en Python.
- Θ(2ⁿ): imposible ya con `n = 60`, en cualquier máquina que exista (el capítulo 28 trata de esos problemas).

Una regla de bolsillo para entrevistas y diseño: si `n` llega a millones, necesitas Θ(n log n) o menos; si llega a miles, Θ(n²) suele valer; si son unas decenas, casi cualquier cosa funciona, incluso probar todas las combinaciones.

## Resumen

- **Modelo RAM**: las operaciones elementales (asignar, aritmética de una palabra, leer una posición de un array, seguir un puntero) cuestan 1. En Python, `in`, `sorted`, *slices* y concatenaciones no son elementales.
- **Convenciones del libro**: se cuenta la operación representativa (comparaciones, sondeos, lecturas de bloque…) con un contador en el código; `n` es el tamaño de la entrada; `log n` es en **base 2**.
- `log₂ n` es cuántas veces se parte `n` por la mitad hasta llegar a 1: crece muy despacio (20 para un millón). La base del logaritmo solo cambia una constante.
- Sumas clave: `1 + 2 + … + n = n(n + 1)/2` y `1 + 2 + … + 2ᵏ = 2ᵏ⁺¹ - 1`. Comprobar casos no demuestra; la **inducción** (caso base y paso) sí.
- **O** es cota superior, **Ω** inferior y **Θ** ajustada, siempre salvo constantes y a partir de un `n₀`. Desaparecen las constantes y los términos menores; los productos se multiplican.
- **Mejor, peor y caso medio** son entradas distintas; el caso medio exige decir qué entradas son probables y se calcula con la **esperanza**. La búsqueda lineal hace `(n + 1)/2` comparaciones de media; la inserción, `n(n - 1)/4` desplazamientos.
- Leer el coste: secuencias suman, bucles multiplican, bucles que dividen dan `log n`, y un bucle que no se reinicia se cuenta por su total.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Verdadero o falso? (a) <code>n² + 1000n</code> es O(n²). (b) <code>n log n</code> es O(n). (c) <code>2ⁿ⁺¹</code> es O(2ⁿ). (d) <code>4ⁿ</code> es O(2ⁿ). (e) La búsqueda lineal es Ω(n) en el peor caso.</summary>

- (a) **Verdadero**: `n² + 1000n ≤ 2n²` para `n ≥ 1000`.
- (b) **Falso**: `n log n ≤ c · n` exigiría `log n ≤ c` para todo `n` grande, y el logaritmo crece sin límite (lento, pero sin límite).
- (c) **Verdadero**: `2ⁿ⁺¹ = 2 · 2ⁿ`, una constante por `2ⁿ`.
- (d) **Falso**: `4ⁿ = 2ⁿ · 2ⁿ`, y el cociente `4ⁿ / 2ⁿ = 2ⁿ` no está acotado por ninguna constante. En un exponente, las constantes sí importan.
- (e) **Verdadero**: en el peor caso hace exactamente `n` comparaciones, así que es Θ(n), y por tanto también Ω(n).

Se pueden comprobar numéricamente las que fallan viendo cómo crece el cociente:

```python
print([round(n * math.log2(n) / n, 1) for n in (10, 100, 1_000)])  # => [3.3, 6.6, 10.0]
print(all(4**n // 2**n == 2**n for n in (10, 100, 1_000)))  # => True
```

El primer cociente crece sin parar (es `log n`) y el segundo es exactamente `2ⁿ`.
</details>

<details class="ej" markdown="1">
<summary>2. Da el coste Θ de cada fragmento en función de <code>n</code> y compruébalo contando vueltas: (a) un bucle <code>for i in range(n)</code> con otro <code>for j in range(i, n, i + 1)</code> dentro; (b) <code>i = n</code> y <code>while i > 0: i //= 3</code>; (c) un bucle <code>for i in range(n)</code> con un <code>while j * j &lt; i</code> que incrementa <code>j</code> desde 0 en cada vuelta.</summary>

```python
def a(n):
    return sum(len(range(i, n, i + 1)) for i in range(n))

def b(n):
    pasos, i = 0, n
    while i > 0:
        i //= 3
        pasos += 1
    return pasos

def c(n):
    pasos = 0
    for i in range(n):
        j = 0
        while j * j < i:
            j += 1
            pasos += 1
    return pasos

print(a(1_000), round(1_000 * math.log(1_000)))  # => 7069 6908
print(b(1_000), b(1_000_000))  # => 7 13
print(c(10_000), round(2 / 3 * 10_000**1.5))  # => 671550 666667
```

- (a) El interno da unas `(n - i)/(i + 1)` vueltas, y la suma `n/1 + n/2 + n/3 + …` es `n` por la **suma armónica** `1 + 1/2 + … + 1/n`, que crece como `ln n`. Total: **Θ(n log n)**. El recuento (7 069) y `n ln n` (6 908) son del mismo orden; la diferencia es de términos menores.
- (b) Dividir entre 3 en cada vuelta da **Θ(log n)**, con base 3: `log₃ 10⁶ ≈ 12,6`, y salen 13. La base solo cambia la constante.
- (c) Para cada `i`, el `while` da unas `√i` vueltas (hasta que `j²` alcanza `i`). La suma de `√i` hasta `n` crece como `(2/3) n^{3/2}`: **Θ(n√n)**, entre `n log n` y `n²`. Aparece en algoritmos que prueban divisores hasta la raíz cuadrada.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint devuelve los usuarios con su último pedido. Recibe <code>usuarios</code> (n) y <code>pedidos</code> (m) de dos consultas, y para cada usuario hace <code>max((p for p in pedidos if p.usuario_id == u.id), key=fecha, default=None)</code>. ¿Cuál es su coste? Reescríbelo en Θ(n + m).</summary>

Para cada uno de los `n` usuarios recorre los `m` pedidos: **Θ(n · m)**. Con 10 000 usuarios y 200 000 pedidos, 2 000 millones de comprobaciones: decenas de segundos en Python.

La solución es recorrer los pedidos **una vez** y guardar el último de cada usuario en un diccionario, y luego buscar cada usuario en el diccionario:

```python
from collections import namedtuple

Pedido = namedtuple("Pedido", "usuario_id fecha")

def ultimo_pedido(usuarios, pedidos):
    ultimo = {}
    for p in pedidos:                                   # Θ(m)
        actual = ultimo.get(p.usuario_id)
        if actual is None or p.fecha > actual.fecha:
            ultimo[p.usuario_id] = p
    return {u: ultimo.get(u) for u in usuarios}         # Θ(n)

pedidos = [Pedido(1, "2026-03-01"), Pedido(2, "2026-01-15"), Pedido(1, "2026-05-20")]
print(ultimo_pedido([1, 2, 3], pedidos)[1])  # => Pedido(usuario_id=1, fecha='2026-05-20')
print(ultimo_pedido([1, 2, 3], pedidos)[3])  # => None
```

Cada operación del diccionario cuesta Θ(1) de media (capítulo 7), así que el total es **Θ(n + m)**. (Las fechas en formato ISO se comparan bien como cadenas porque el orden alfabético coincide con el cronológico.) Y la mejor solución suele estar un paso antes: pedirle a la base de datos el último pedido de cada usuario con una sola consulta (`DISTINCT ON` en PostgreSQL o una función de ventana), que lo resuelve con un índice sin traer los 200 000 pedidos a Python.
</details>
