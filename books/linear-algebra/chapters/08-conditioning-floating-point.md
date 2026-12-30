# Condicionamiento y coma flotante

En el capítulo 7 resolviste el sistema de Hilbert de 10 × 10 con la LU y la solución salió con un error de 6·10⁻⁴, aunque cumplía las ecuaciones hasta el último bit. ¿Era culpa del algoritmo o del sistema? En el capítulo 5, sin pivotar, un sistema de 2 × 2 inocente dio un resultado sin ninguna cifra buena. ¿Era el mismo tipo de fallo? No lo es, y distinguir los dos es la idea más útil de todo el álgebra lineal numérica: hay **problemas mal condicionados**, en los que cualquier algoritmo pierde cifras porque los datos no determinan bien la respuesta, y **algoritmos inestables**, que pierden cifras que el problema sí determinaba.

En este capítulo vas a medir las dos cosas. Verás qué es la norma de una matriz, el **número de condición** κ(A) y el teorema que lo convierte en una cota del error; la matriz de Hilbert, el ejemplo clásico de problema mal condicionado; un puente con una resistencia enorme frente a otra mínima, para distinguir una matriz mal escalada de una de verdad mal condicionada; el error hacia delante y hacia atrás, y el **refinamiento iterativo**, que recupera cifras con muy poco trabajo extra. Lo que ya sabes de la coma flotante (el épsilon de la máquina, ε ≈ 2,2·10⁻¹⁶, y el redondeo de cada operación) está en el capítulo 3 de *Cómo funciona un ordenador*; aquí se usa sin repetirlo.

## Rectas casi paralelas

Empieza con la imagen. Un sistema de 2 × 2 son dos rectas, y su solución, el punto de corte. Si las rectas se cortan casi en ángulo recto, mover un poco una de ellas (cambiar un poco **b**) mueve poco el punto. Si son casi paralelas, el mismo movimiento lo desplaza muchísimo:

![Dos planos con ejes x e y, uno al lado del otro. A la izquierda, las rectas x + y = 2 y x − y = 0 se cortan en ángulo recto en (1, 1); al desplazar la segunda a x − y = 0,05, discontinua, el corte pasa a (1,025, 0,975), casi en el mismo sitio. A la derecha, las rectas x + y = 2 y x + 1,05·y = 2,05 son casi paralelas y se cortan en (1, 1); al desplazar la segunda a x + 1,05·y = 2,1, discontinua, el corte salta a (0, 2). El mismo cambio de 0,05 en el lado derecho mueve la solución 0,025 en un caso y 1 en el otro.](figures/08-ill-conditioned-lines.svg "Rectas casi paralelas: un cambio pequeño en los datos mueve mucho la solución")

```python
def resolver_2x2(A, b):
    (a, c), (d, e) = A
    det = a * e - c * d
    return [(b[0] * e - c * b[1]) / det, (a * b[1] - d * b[0]) / det]


bien = [[1, 1], [1, -1]]
mal = [[1, 1], [1, 1.05]]
print(resolver_2x2(bien, [2, 0]), resolver_2x2(bien, [2, 0.05]))  # => [1.0, 1.0] [1.025, 0.975]
print([round(v, 10) for v in resolver_2x2(mal, [2, 2.05])])  # => [1.0, 1.0]
print([round(v, 10) for v in resolver_2x2(mal, [2, 2.1])])  # => [0.0, 2.0]
```

(La fórmula de 2 × 2 es la de Cramer, que para este tamaño es perfectamente razonable.) En el segundo sistema, un cambio del 2,4 % en un dato (de 2,05 a 2,1) cambia la solución un 100 %. Ningún algoritmo puede arreglar eso: si 2,05 venía de una medida con un 2 % de error, la solución simplemente no está determinada. Lo que hace falta es un número que diga, para cualquier matriz, cuánto se amplifican los cambios. Para definirlo hay que medir el tamaño de vectores y matrices.

## Normas de vectores y de matrices

Una **norma** de vector asigna a cada **v** un tamaño ‖**v**‖ ≥ 0 que es cero solo para **v** = **0**, escala con los números (‖c·**v**‖ = |c|·‖**v**‖) y cumple la desigualdad triangular (‖**u** + **v**‖ ≤ ‖**u**‖ + ‖**v**‖). La euclídea del capítulo 2 es una; para el análisis de errores son más cómodas otras dos:

- **‖v‖₁** = |v₁| + … + |vₙ|, la suma de los valores absolutos.
- **‖v‖∞** = max |vᵢ|, el mayor valor absoluto. Es la que usarás aquí: «el error en el peor componente».

Para una matriz, la pregunta natural es cuánto puede estirar un vector: la **norma inducida** es

‖A‖ = max ‖A·**x**‖ / ‖**x**‖, sobre todos los **x** ≠ **0**

el mayor factor de amplificación. De la definición sale directamente la desigualdad que se usará todo el rato: ‖A·**x**‖ ≤ ‖A‖·‖**x**‖. Y también ‖A·B‖ ≤ ‖A‖·‖B‖ (aplicar B estira como mucho ‖B‖ y luego A como mucho ‖A‖).

Para las normas 1 e ∞ hay fórmulas cerradas:

- **‖A‖∞ = la mayor suma de valores absolutos de una fila.** Si ‖**x**‖∞ = 1, cada componente de A·**x** es una fila por **x**, que como mucho vale la suma de los |aᵢⱼ| de esa fila; y el máximo se alcanza con **x** formado por ±1 con los signos de la fila más grande.
- **‖A‖₁ = la mayor suma de valores absolutos de una columna**, por el mismo argumento con columnas.
- **‖A‖₂**, la inducida por la norma euclídea, es el mayor valor singular de A, que verás en el capítulo 20. No tiene una fórmula tan sencilla.

```python
from fractions import Fraction


def norma_inf(A):
    return max(sum(abs(x) for x in fila) for fila in A)


def norma_1(A):
    return max(sum(abs(fila[j]) for fila in A) for j in range(len(A[0])))


def ms(ohmios):
    return Fraction(1000) / Fraction(ohmios)


def puente(rs=100, r5=4700):
    """G del puente en mS y corrientes en mA, con Rs y R5 a elegir."""
    gs, g1, g2, g3, g4, g5 = (ms(r) for r in (rs, 1000, 2200, 2200, 1000, r5))
    G = [[gs + g1 + g3, -g1, -g3], [-g1, g1 + g2 + g5, -g5], [-g3, -g5, g3 + g4 + g5]]
    return G, [9 * gs, Fraction(0), Fraction(0)]


G, i = puente()
print(round(float(norma_inf(G)), 4), norma_inf(G) == norma_1(G))  # => 12.9091 True
```

En el puente, la fila más pesada es la de t: 11,4545 + 1 + 0,4545 = 12,9091 mS. Como G es simétrica, la norma 1 coincide.

## El número de condición

**Definición**: el **número de condición** de una matriz invertible es

**κ(A) = ‖A‖·‖A⁻¹‖**

con la norma que se elija (se escribe κ∞, κ₁ o κ₂ si importa cuál). Siempre es κ(A) ≥ 1, porque 1 = ‖I‖ = ‖A·A⁻¹‖ ≤ ‖A‖·‖A⁻¹‖.

**Teorema** (perturbación del lado derecho): si A·**x** = **b** y A·(**x** + Δ**x**) = **b** + Δ**b**, entonces

‖Δ**x**‖/‖**x**‖ ≤ κ(A)·‖Δ**b**‖/‖**b**‖

**Demostración**. Restando las dos ecuaciones, A·Δ**x** = Δ**b**, así que Δ**x** = A⁻¹·Δ**b** y ‖Δ**x**‖ ≤ ‖A⁻¹‖·‖Δ**b**‖. Por otro lado, ‖**b**‖ = ‖A·**x**‖ ≤ ‖A‖·‖**x**‖, es decir, 1/‖**x**‖ ≤ ‖A‖/‖**b**‖. Multiplicando las dos desigualdades sale la cota. ∎

Hay un resultado parecido para cambios en la propia matriz: si (A + ΔA)·(**x** + Δ**x**) = **b**, entonces ‖Δ**x**‖/‖**x** + Δ**x**‖ ≤ κ(A)·‖ΔA‖/‖A‖. (La demostración es igual: A·Δ**x** = −ΔA·(**x** + Δ**x**), y se despeja.) En los dos casos, κ(A) es el **factor por el que se amplifica el error relativo** de los datos. Y la cota es alcanzable: para cada A hay un **b** y un Δ**b** que la cumplen con igualdad.

La regla práctica que sale de ahí: en coma flotante, los datos llevan un error relativo de al menos ε ≈ 10⁻¹⁶ (el de guardarlos), así que **se pierden unas log₁₀ κ(A) cifras decimales** de las 16 que tiene un `float`. Con κ = 10⁴ quedan unas 12 cifras; con κ = 10¹⁶, ninguna garantizada.

```python
def inversa_exacta(A):
    """Gauss-Jordan con fracciones (capítulo 7)."""
    n = len(A)
    M = [[Fraction(x) for x in fila] + [Fraction(int(i == j)) for j in range(n)]
         for i, fila in enumerate(A)]
    for k in range(n):
        p = next(r for r in range(k, n) if M[r][k] != 0)
        M[k], M[p] = M[p], M[k]
        M[k] = [x / M[k][k] for x in M[k]]
        for r in range(n):
            if r != k and M[r][k] != 0:
                M[r] = [x - M[r][k] * y for x, y in zip(M[r], M[k])]
    return [fila[n:] for fila in M]


def kappa(A):
    return float(norma_inf(A) * norma_inf(inversa_exacta(A)))


print(round(kappa(G), 2))  # => 10.44
print(kappa([[1, 1], [1, Fraction(105, 100)]]))  # => 84.05
print(kappa([[Fraction(1, 10**20), 1], [1, 1]]))  # => 4.0
```

El puente tiene κ∞ = 10,4: pierde como mucho una cifra. El sistema de las rectas casi paralelas, 84: el 2,4 % de cambio en **b** podría haber dado hasta un 200 % de cambio en la solución (dio un 100 %). Y el sistema del pivote diminuto del capítulo 5 tiene κ∞ = 4: es un problema **excelente**. Si la eliminación sin pivotar dio x = 0 en lugar de 1, la culpa fue entera del algoritmo.

## La matriz de Hilbert

La **matriz de Hilbert** tiene hᵢⱼ = 1/(i + j − 1), contando desde 1:

```text
 | 1    1/2  1/3  1/4 |
 | 1/2  1/3  1/4  1/5 |
 | 1/3  1/4  1/5  1/6 |
 | 1/4  1/5  1/6  1/7 |
```

Parece inofensiva (simétrica, definida positiva, números entre 0 y 1), pero aparece al ajustar un polinomio por mínimos cuadrados en el intervalo [0, 1] con la base 1, x, x², … (sus entradas son las integrales de xⁱ⁺ʲ⁻²), y es el ejemplo clásico de matriz mal condicionada: sus columnas son casi paralelas, porque x⁸ y x⁹ son casi la misma función en [0, 1]. Con fracciones se puede calcular su número de condición exacto, y con la LU del capítulo 6 en coma flotante, el error que se comete de verdad al resolver un sistema cuya solución exacta es (1, 1, …, 1):

```python
def lu_pivoteo(A):
    n = len(A)
    F = [list(map(float, fila)) for fila in A]
    perm = list(range(n))
    for k in range(n - 1):
        p = max(range(k, n), key=lambda r: abs(F[r][k]))
        F[k], F[p] = F[p], F[k]
        perm[k], perm[p] = perm[p], perm[k]
        for r in range(k + 1, n):
            F[r][k] /= F[k][k]
            for j in range(k + 1, n):
                F[r][j] -= F[r][k] * F[k][j]
    return F, perm


def resolver_lu(F, perm, b):
    n = len(F)
    y = [float(b[perm[k]]) for k in range(n)]
    for k in range(n):
        for j in range(k):
            y[k] -= F[k][j] * y[j]
    for k in reversed(range(n)):
        for j in range(k + 1, n):
            y[k] -= F[k][j] * y[j]
        y[k] /= F[k][k]
    return y


def hilbert(n):
    return [[Fraction(1, i + j + 1) for j in range(n)] for i in range(n)]


resultados = {}
for n in range(2, 15):
    H = hilbert(n)
    b = [sum(fila) for fila in H]
    F, perm = lu_pivoteo(H)
    x = resolver_lu(F, perm, b)
    resultados[n] = (kappa(H), max(abs(v - 1) for v in x))
    print(n, f"{resultados[n][0]:.1e}", f"{resultados[n][1]:.0e}")
print(f"{resultados[10][0]:.2e} {resultados[10][1]:.0e}")  # => 3.54e+13 6e-04
```

```text
2 2.7e+01 7e-16
3 7.5e+02 1e-14
4 2.8e+04 1e-13
5 9.4e+05 6e-13
6 2.9e+07 5e-11
7 9.9e+08 1e-09
8 3.4e+10 3e-07
9 1.1e+12 9e-07
10 3.5e+13 6e-04
11 1.2e+15 2e-03
12 4.1e+16 6e-03
13 1.3e+18 2e+00
14 4.5e+19 7e+00
```

El número de condición crece por un factor de unos 33 con cada fila (asintóticamente, como e^(3,5·n)) y el error lo sigue de cerca: siempre está por debajo de κ·ε, a veces bastante por debajo, pero nunca lejos. Con n = 12, κ ya supera 1/ε ≈ 4,5·10¹⁵ y la cota no garantiza nada (aunque aún salen dos cifras), y con n = 13 la solución no tiene ni una cifra buena: x sale con errores mayores que 1 y alguna componente negativa (−1,2), aunque todos los datos son positivos y la solución exacta es un vector de unos.

![Gráfica con el eje vertical logarítmico, de 10⁻¹⁶ a 10²⁰, frente al tamaño n de la matriz de Hilbert, de 2 a 14. La curva del número de condición κ∞, en amarillo, sube casi en línea recta desde 27 en n = 2 hasta 4,5·10¹⁹ en n = 14. La curva del error de la solución calculada con la LU, en azul, sube desde 7·10⁻¹⁶ hasta 7 en n = 14, siempre por debajo de la recta κ∞·ε, en gris discontinuo. Una línea horizontal marca el error relativo 1 (ninguna cifra correcta): el error la cruza entre n = 12 y n = 13.](figures/08-hilbert-condition.svg "El error de la solución sigue al número de condición: se pierden unas log₁₀ κ cifras")

## Error hacia delante y hacia atrás

La solución calculada x̂ de Hilbert con n = 10 tiene un error de 6·10⁻⁴: es el **error hacia delante**, lo lejos que está x̂ de la solución verdadera. Pero en el capítulo 7 viste que su residuo **r** = **b** − A·x̂ era de 3·10⁻¹⁶. Eso permite otra lectura: x̂ es la solución **exacta** de un sistema muy parecido, (A + ΔA)·x̂ = **b**, con un ΔA pequeñísimo. El tamaño relativo del menor ΔA (y Δ**b**) que lo consigue es el **error hacia atrás**, y tiene una fórmula (de Rigal y Gaches):

η = ‖**r**‖ / (‖A‖·‖x̂‖ + ‖**b**‖)

```python
def error_atras(A, b, x):
    r = [bi - sum(a * Fraction(v) for a, v in zip(fila, x)) for fila, bi in zip(A, b)]
    return float(max(abs(v) for v in r)) / (float(norma_inf(A)) * max(map(abs, x))
                                            + float(max(map(abs, b))))


for n in (4, 10, 14):
    H = hilbert(n)
    b = [sum(fila) for fila in H]
    x = resolver_lu(*lu_pivoteo(H), b)
    print(n, error_atras(H, b, x) < 1e-16)
```

```text
4 True
10 True
14 True
```

Incluso con n = 14, donde la solución no tiene ninguna cifra buena, el error hacia atrás está por debajo de 10⁻¹⁶: la LU ha encontrado la solución exacta de un sistema que se diferencia del de Hilbert menos de lo que se diferencian Hilbert y su versión redondeada a `float`. No se le puede pedir más a un algoritmo. Las dos medidas se relacionan por el teorema de antes:

**error hacia delante ≲ κ(A) · error hacia atrás**

Un algoritmo con error hacia atrás pequeño (del orden de ε) se llama **estable hacia atrás**, y con él el error de la solución lo decide el condicionamiento del problema, no el algoritmo.

**Teorema** (Wilkinson, 1961; se enuncia sin demostración): la eliminación gaussiana con pivoteo parcial, en coma flotante, produce un x̂ que es la solución exacta de (A + ΔA)·x̂ = **b** con ‖ΔA‖∞ ≤ c·n³·ρ·ε·‖A‖∞, donde c es una constante pequeña y ρ el **factor de crecimiento** del ejercicio 2 del capítulo 5 (el mayor número que aparece durante la eliminación entre el mayor de A). La cota en n es muy pesimista; en la práctica, el error hacia atrás es del orden de n·ε o menos, como acabas de ver. El factor que puede estropearlo es ρ: con la matriz de Wilkinson, que alcanza ρ = 2ⁿ⁻¹, la eliminación con pivoteo parcial **no** es estable para n grande, y por eso se dice que es estable «en la práctica», no siempre.

## Estabilidad frente a condicionamiento

Con las dos ideas se pueden clasificar los fracasos de los capítulos anteriores:

| Caso | κ∞ | Algoritmo | Error | Diagnóstico |
|---|---|---|---|---|
| Pivote 10⁻²⁰ sin intercambios (cap. 5) | 4 | sin pivoteo | 100 % | problema bueno, algoritmo **inestable** |
| El mismo, con pivoteo parcial | 4 | con pivoteo | 0 | problema bueno, algoritmo estable |
| Hilbert 10 × 10 con la LU | 3,5·10¹³ | con pivoteo | 6·10⁻⁴ | problema **mal condicionado**, algoritmo estable |
| Hilbert 10 × 10 con la inversa (cap. 7) | 3,5·10¹³ | inversa por **b** | 10⁻² | mal condicionado y algoritmo menos estable |

La pregunta que hay que hacerse ante un resultado malo es cuál de las dos cosas pasa, porque los remedios son opuestos. Un algoritmo inestable se cambia por otro (pivotar, factorizar en vez de invertir, Householder en vez de Gram-Schmidt en el capítulo 14). Un problema mal condicionado no se arregla con ningún algoritmo: hay que cambiar el **problema** (otra base de polinomios en lugar de 1, x, x², …, menos parámetros, más datos, otra formulación del circuito), aceptar menos cifras o trabajar con más precisión.

## Un puente con resistencias extremas

Para el circuito, el número de condición tiene una trampa: depende de las unidades. Cambia la pila del puente por una casi ideal, con Rs = 1 mΩ en lugar de 100 Ω:

```python
def kappa_escalada(A):
    """κ∞ de D·A·D con D = diag(1/√aᵢᵢ): todas las ecuaciones y todas las incógnitas en escala 1."""
    d = [1 / float(A[k][k]) ** 0.5 for k in range(len(A))]
    B = [[Fraction(float(A[i][j]) * d[i] * d[j]) for j in range(len(A))] for i in range(len(A))]
    return kappa(B)


G1, i1 = puente(rs=Fraction(1, 1000))
print(f"{kappa(G1):.1e} {kappa_escalada(G1):.2f}")  # => 6.9e+05 1.29
```

κ∞ salta de 10 a 690.000, pero no porque el circuito sea delicado: la fila de t tiene una conductancia de 10⁶ mS y las otras de 1 o 2. Si se mide cada tensión y cada corriente en su escala natural (que es lo que hace multiplicar por D a los dos lados, el **equilibrado** del que hablaba el capítulo 5), el número de condición vuelve a 1,29. La matriz está **mal escalada**, no mal condicionada, y la eliminación con pivoteo lo resuelve sin perder nada:

```python
def resolver_float(G, i):
    return resolver_lu(*lu_pivoteo(G), i)


def error_relativo(G, i):
    exacta = [sum(f * b for f, b in zip(fila, i)) for fila in inversa_exacta(G)]
    calculada = resolver_float(G, i)
    return max(abs(c - float(e)) / abs(float(e)) for c, e in zip(calculada, exacta))


print(error_relativo(G1, i1) < 1e-15)  # => True
```

Ahora el caso contrario: deja la pila como estaba y cambia R5 por un casi cortocircuito de 1 mΩ entre a y b.

```python
G2, i2 = puente(r5=Fraction(1, 1000))
print(f"{kappa(G2):.1e} {kappa_escalada(G2):.1e}")  # => 1.6e+06 1.5e+06
print(f"{error_relativo(G2, i2):.0e}")  # => 5e-11
```

Esta vez el equilibrado no ayuda: κ sigue en 1,5·10⁶, y la solución pierde unas 5 cifras (error relativo de 5·10⁻¹¹ frente a los 10⁻¹⁶ de antes). El motivo es físico. Con a y b unidos por 1 mΩ, Va y Vb son casi iguales, y la corriente por R5, la que decide cómo se reparte todo, es la diferencia de dos números casi iguales multiplicada por una conductancia enorme. Las filas de a y b de la matriz son casi opuestas en las columnas de a y b (±10⁶ y algo más), y su suma es pequeña: la matriz está cerca de una singular, la que tendría el circuito con a y b fundidos en un solo nodo. Eso no se arregla cambiando de unidades.

```python
Gi = inversa_exacta(G2)
va, vb = (sum(f * b for f, b in zip(Gi[k], i2)) for k in (1, 2))
corriente_exacta = (va - vb) * ms(Fraction(1, 1000))
x = resolver_float(G2, i2)
corriente = (x[1] - x[2]) * float(ms(Fraction(1, 1000)))
print(round(float(corriente_exacta), 6))  # => 2.288134
print(f"{abs(corriente - float(corriente_exacta)) / float(corriente_exacta):.0e}")  # => 2e-10
```

La corriente por el cortocircuito, 2,288 mA, sale con un error relativo de 2·10⁻¹⁰. Para un simulador es un aviso conocido: los cortocircuitos modelados como resistencias diminutas estropean el condicionamiento, y por eso en SPICE un cable ideal (o un amperímetro) se modela como una fuente de tensión de 0 V (que con el MNA del capítulo 9 añade una incógnita, la corriente, en lugar de una conductancia enorme).

## Refinamiento iterativo

Si el error hacia atrás es pequeño y el residuo se puede calcular con más precisión que la del resto de las cuentas, hay un truco barato para recuperar cifras. Con x̂ calculada:

1. Calcula el residuo **r** = **b** − A·x̂, **con más precisión** (aquí, exacto con `Fraction`).
2. Resuelve A·**d** = **r** con la LU que ya tienes (2n² operaciones).
3. Corrige: x̂ ← x̂ + **d**, y repite.

Si x̂ = **x** − **e**, entonces **r** = A·**e** y **d** es una aproximación del error **e**; la corrección lo resta. Cada vuelta la corrección se calcula con una precisión relativa de alrededor de κ·ε, así que, si κ·ε < 1, el error se multiplica por algo menor que 1 en cada vuelta hasta llegar al nivel del `float`.

```python
def refinar(A, b, vueltas, exacto=True):
    F, perm = lu_pivoteo(A)
    x = resolver_lu(F, perm, b)
    Af, bf = [[float(a) for a in fila] for fila in A], [float(v) for v in b]
    for _ in range(vueltas):
        if exacto:
            r = [float(bi - sum(a * Fraction(v) for a, v in zip(fila, x))) for fila, bi in zip(A, b)]
        else:
            r = [bi - sum(a * v for a, v in zip(fila, x)) for fila, bi in zip(Af, bf)]
        d = resolver_lu(F, perm, r)
        x = [xi + di for xi, di in zip(x, d)]
    return max(abs(v - 1) for v in x)


for n in (10, 11, 12):
    H = hilbert(n)
    b = [sum(fila) for fila in H]
    print(n, f"{refinar(H, b, 0):.0e}", f"{refinar(H, b, 5):.0e}")
print(refinar(hilbert(10), [sum(f) for f in hilbert(10)], 5) == 0.0)  # => True
print(refinar(hilbert(10), [sum(f) for f in hilbert(10)], 5, exacto=False) > 1e-5)  # => True
```

```text
10 6e-04 0e+00
11 2e-03 2e-16
12 6e-03 9e-09
```

Con n = 10 (κ·ε ≈ 0,008), cinco vueltas dan la solución exacta, (1, 1, …, 1), sin un solo error. Con n = 11 (κ·ε ≈ 0,3), también llega al último bit. Con n = 12, κ·ε ≈ 9 > 1 y el refinamiento ya no converge del todo (se queda en 10⁻⁸, aunque mejora seis órdenes de magnitud). Y la última línea muestra la condición importante: con el residuo calculado en `float`, el refinamiento **no** mejora el error hacia delante, porque el residuo mismo está dominado por el redondeo de calcularlo.

Esa es la versión clásica. La moderna invierte el papel de las precisiones: se factoriza en precisión **baja** (32 o incluso 16 bits, mucho más rápida en una GPU), y se refina con residuos en 64 bits hasta tener la solución con precisión doble. Es lo que hacen las bibliotecas de resolución en precisión mixta, y funciona por el mismo argumento: basta con que κ·ε_baja < 1.

## Con el ordenador

Una **galga extensiométrica** es una resistencia que cambia un poco al estirarse: con un factor de galga de 2, una deformación de 1000 µm/m la cambia un 0,2 %. Para medir ese 0,2 % se monta en un puente de Wheatstone con otras tres resistencias iguales (350 Ω, el valor típico), alimentado con 5 V, y se mide Va − Vb con un voltímetro de 1 MΩ de entrada. Es el puente equilibrado del capítulo 8 de *Circuitos* y el corazón de la báscula de *Electrónica analógica* (capítulos 26 a 28).

Con la alimentación ideal, los nodos desconocidos son a y b, unidos por el voltímetro:

```python
def galga(R, alimentacion=5.0, r_voltimetro=1e6):
    """Va − Vb del puente: R1 de t a a, R2 de a a masa, R3 de t a b, R4 de b a masa."""
    r1, r2, r3, r4 = R
    gv = 1 / r_voltimetro
    G = [[1 / r1 + 1 / r2 + gv, -gv], [-gv, 1 / r3 + 1 / r4 + gv]]
    va, vb = resolver_float(G, [alimentacion / r1, alimentacion / r3])
    return va - vb, G


nominal = [350.0, 350.0 * 1.002, 350.0, 350.0]       # la galga es R2
senal, G = galga(nominal)
print(round(senal * 1000, 4))  # => 2.4966
print(round(kappa([[Fraction(g) for g in fila] for fila in G]), 3))  # => 1.001
```

La señal es de 2,4966 mV y la matriz es perfecta: κ∞ = 1,001, porque a y b están casi desacoplados (el voltímetro casi no carga). La resolución no pierde ninguna cifra. Y sin embargo, la medida es delicadísima. Las otras tres resistencias tienen una tolerancia del 0,1 %, y en la galga sin deformar también hay un 0,1 % de incertidumbre. ¿Qué tensión da el puente **sin** deformación, solo por esas tolerancias?

```python
import random

rng = random.Random(2026)
desvios = []
for _ in range(2000):
    R = [350.0 * (1 + rng.uniform(-1e-3, 1e-3)) for _ in range(4)]
    desvios.append(galga(R)[0])
mayores = sum(abs(d) > abs(senal) for d in desvios) / len(desvios)
print(round(mayores, 2), round(max(abs(d) for d in desvios) * 1000, 1))  # => 0.08 4.4
```

De 2000 puentes sin deformar, un 8 % da una tensión mayor que la señal de la deformación que se quiere medir, y el peor llega a 4,4 mV. El sistema lineal estaba perfectamente condicionado, pero la **pregunta** («cuánto vale Va − Vb») está muy mal condicionada: es la diferencia de dos tensiones de 2,5 V casi iguales, y un cambio relativo de 10⁻³ en una resistencia produce un cambio relativo del orden de la unidad en el resultado. El número de condición relativo de esa pregunta se puede medir directamente:

```python
delta = 1e-6
perturbado = nominal[:]
perturbado[0] *= 1 + delta
cambio = (galga(perturbado)[0] - senal) / senal
print(round(abs(cambio) / delta))  # => 500
```

Un cambio relativo de 10⁻⁶ en R1 cambia la señal en 5·10⁻⁴: un número de condición de 500 para la pregunta, que tiende a infinito cuando el puente se acerca al equilibrio. La lección: κ(A) mide la sensibilidad de **toda** la solución a cambios en **toda** la matriz; si lo que interesa es una cantidad derivada que resta números casi iguales, su condicionamiento puede ser mucho peor. En la báscula, el remedio no es numérico sino de diseño: medir el desvío sin carga y restarlo (la **tara**), que convierte el problema mal condicionado en uno de calibración.

## Resumen

- Un **problema mal condicionado** amplifica los errores de los datos con cualquier algoritmo; un **algoritmo inestable** pierde cifras que el problema determinaba. Los remedios son opuestos: cambiar el problema o cambiar el algoritmo.
- Normas: ‖**v**‖∞ = max |vᵢ|; ‖A‖∞ = la mayor suma de |aᵢⱼ| de una fila; ‖A‖₁, de una columna; ‖A‖₂, el mayor valor singular (capítulo 20). Cumplen ‖A·**x**‖ ≤ ‖A‖·‖**x**‖.
- **κ(A) = ‖A‖·‖A⁻¹‖ ≥ 1**. **Teorema**: ‖Δ**x**‖/‖**x**‖ ≤ κ(A)·‖Δ**b**‖/‖**b**‖, y lo mismo con ΔA. En coma flotante se pierden unas **log₁₀ κ** cifras.
- La **matriz de Hilbert** tiene κ∞ ≈ 3,5·10¹³ con n = 10 y pasa de 1/ε con n = 13; el error de la LU la sigue de cerca.
- **Error hacia atrás** η = ‖**r**‖/(‖A‖·‖x̂‖ + ‖**b**‖): el tamaño del menor cambio de los datos que hace exacta a x̂. La LU con pivoteo parcial es estable hacia atrás en la práctica (η ≈ 10⁻¹⁷ incluso con Hilbert de 14), salvo factores de crecimiento enormes. Error hacia delante ≲ κ·error hacia atrás.
- κ depende del **escalado**: una resistencia diminuta en serie con la pila da κ = 7·10⁵, que el equilibrado baja a 1,3; un casi cortocircuito entre dos nodos da κ = 1,5·10⁶ que no baja: está cerca de una matriz singular.
- **Refinamiento iterativo**: residuo con más precisión, corrección con la misma LU. Lleva la solución al último bit si κ·ε < 1; con el residuo en la misma precisión, no mejora el error hacia delante.
- El condicionamiento de una **pregunta** (Va − Vb en un puente casi equilibrado) puede ser mucho peor que el de la matriz.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuánto vale κ∞ de una matriz diagonal con diagonal (1, 10⁻⁸)? ¿Está mal condicionada? ¿Y la matriz 10⁻⁸·I?</summary>

La inversa de una diagonal es la diagonal de los inversos, (1, 10⁸). ‖A‖∞ = 1 y ‖A⁻¹‖∞ = 10⁸, así que κ∞ = 10⁸. Con la definición, está mal condicionada: un cambio relativo de 10⁻¹⁰ en **b**, medido con la norma ∞, puede cambiar x₂ en un 1 % relativo a ‖**x**‖ si x₁ es grande y x₂ pequeña.

Pero es un caso de mal **escalado** puro: cada ecuación tiene una sola incógnita, xᵢ = bᵢ/aᵢᵢ, y la división tiene error relativo ε en cada componente, sin mezclar nada. Si se escala la segunda ecuación por 10⁸, κ vale 1. Es el mismo fenómeno que la pila de 1 mΩ.

10⁻⁸·I tiene κ = 10⁻⁸·10⁸ = 1, como la identidad: es una matriz perfecta, aunque su determinante (10⁻⁸ⁿ) sea diminuto. Es la otra cara de la nota del capítulo 7: el determinante no mide el condicionamiento, y κ no cambia si se multiplica toda la matriz por un número.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula κ∞ de [[1, 1], [1, 1 + δ]] en función de δ y comprueba con δ = 0,05 el valor de la sección «Rectas casi paralelas». ¿Cuántas cifras se pierden con δ = 10⁻⁶?</summary>

det = 1 + δ − 1 = δ y la inversa es (1/δ)·[[1 + δ, −1], [−1, 1]]. Su fila más pesada es la primera, (2 + δ)/δ, y la de A es la segunda, 2 + δ. Así que

κ∞ = (2 + δ)²/δ

Con δ = 0,05: 2,05²/0,05 = 84,05, como dio `kappa`. Con δ = 10⁻⁶: unos 4·10⁶, que son unas 6,6 cifras perdidas de las 16: la solución saldrá con 9 o 10 cifras buenas.

```python
d = Fraction(1, 10**6)
print(float((2 + d) ** 2 / d), kappa([[1, 1], [1, 1 + d]]) == float((2 + d) ** 2 / d))  # => 4000004.000001 True
```

Geométricamente, δ es lo que separa la pendiente de las dos rectas: cuando δ → 0 son paralelas, κ → ∞ y la matriz es singular. El número de condición crece como 1/δ, que es el inverso de la distancia a la matriz singular más cercana ([[1, 1], [1, 1]]) medida en relación con ‖A‖. Es un teorema general (de Gastinel y Kahan): 1/κ(A) es exactamente la distancia relativa de A a la matriz singular más próxima, medida con la misma norma; en la norma 2 lo verás con la SVD en el capítulo 20.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero ajusta un polinomio de grado 11 a medidas de temperatura de un sensor entre 0 y 1 (tiempo normalizado) con las ecuaciones normales en la base 1, t, t², …, y los coeficientes le salen enormes y con signos alternados, aunque la curva ajustada se ve bien. ¿Qué está pasando y qué le recomendarías?</summary>

Con muchas medidas repartidas por [0, 1], la matriz de las ecuaciones normales en la base de monomios es, salvo un factor, casi la matriz de Hilbert de 12 × 12 (sus entradas aproximan las integrales de tⁱ⁺ʲ), con κ del orden de 10¹⁶: la solución no tiene ninguna cifra garantizada. Los coeficientes enormes y alternados son la señal típica: hay combinaciones de monomios (t¹⁰ − t¹¹, por ejemplo) que valen casi cero en todo el intervalo, y añadirles un múltiplo enorme no cambia la curva. Por eso «se ve bien»: el **residuo** es pequeño (error hacia atrás bueno), pero los **coeficientes** (error hacia delante) no significan nada.

Es un problema mal condicionado, así que la solución es cambiar el problema, no el algoritmo:

- **Otra base**: polinomios ortogonales en [0, 1] (Legendre o Chebyshev desplazados), cuyas columnas no son casi paralelas; el número de condición queda en decenas.
- **No elevar al cuadrado el condicionamiento**: resolver los mínimos cuadrados con QR (capítulos 13 y 14) en lugar de con las ecuaciones normales, que tienen κ(AᵀA) = κ(A)².
- **Menos grado**: un polinomio de grado 11 para un sensor de temperatura casi seguro está ajustando el ruido. Con grado 3 o 4 el problema está bien condicionado y el modelo, probablemente, es mejor.
</details>
