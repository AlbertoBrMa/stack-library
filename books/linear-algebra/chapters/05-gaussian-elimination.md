# Eliminación gaussiana

En el capítulo 1 resolviste el puente de referencia con una función que te limitabas a llamar, y en el capítulo 9 de *Circuitos* viste por encima cómo trabaja: restar filas hasta dejar la matriz triangular y despejar de abajo arriba. Funciona, pero deja abiertas las preguntas que importan cuando el sistema no tiene tres incógnitas sino tres mil: por qué esas restas no cambian la solución, qué pasa si un número de la diagonal sale cero o casi cero, y cuántas operaciones hacen falta.

En este capítulo vas a contestarlas con el mismo puente. Lo resolverás a mano, paso a paso y con fracciones exactas; verás las tres operaciones de fila y por qué conservan la solución; definirás la forma escalonada y la sustitución hacia atrás; escribirás el algoritmo en coma flotante; verás un sistema de dos ecuaciones en el que, sin cambiar filas, se pierde todo, y contarás las operaciones hasta llegar a la cifra que gobierna todo el álgebra lineal numérica: unas 2n³/3.

## El puente, otra vez

El circuito es el del capítulo 9 de *Circuitos*: una pila de 9 V con 100 Ω de resistencia interna alimenta el nodo t; R1 = 1 kΩ va de t a a, R2 = 2,2 kΩ de a a masa, R3 = 2,2 kΩ de t a b, R4 = 1 kΩ de b a masa y R5 = 4,7 kΩ cruza de a a b. La ley de las corrientes en cada nodo, con la pila convertida en una conductancia de 1/100 S hacia masa más una corriente de 90 mA que entra en t, da tres ecuaciones lineales en Vt, Va y Vb. Si escribes las conductancias en milisiemens (mS) y las corrientes en miliamperios (mA), las tensiones salen en voltios y los números son manejables:

```text
 11,4545·Vt − 1,0000·Va − 0,4545·Vb = 90
 −1,0000·Vt + 1,6673·Va − 0,2128·Vb =  0
 −0,4545·Vt − 0,2128·Va + 1,6673·Vb =  0
```

En forma matricial es G·**v** = **i**, con G la matriz de conductancias, **v** = (Vt, Va, Vb) y **i** = (90, 0, 0). Cada coeficiente sale del patrón del capítulo 9 de *Circuitos*: en la diagonal, la suma de las conductancias que tocan el nodo (11,4545 = 10 + 1 + 1/2,2); fuera, menos la que une los dos nodos.

Con fracciones exactas (`Fraction`) no hay redondeo y puedes ver cada paso tal cual. Las conductancias en mS son 1000/R:

```python
from fractions import Fraction


def ms(ohmios):
    return Fraction(1000, ohmios)


G = [[ms(100) + ms(1000) + ms(2200), -ms(1000), -ms(2200)],
     [-ms(1000), ms(1000) + ms(2200) + ms(4700), -ms(4700)],
     [-ms(2200), -ms(4700), ms(2200) + ms(1000) + ms(4700)]]
i = [Fraction(90), Fraction(0), Fraction(0)]
print(G[0][0], float(G[0][0]))  # => 126/11 11.454545454545455
print(G[0][1] == G[1][0], G[1][2] == G[2][1])  # => True True
```

La matriz es simétrica (gᵢⱼ = gⱼᵢ): la conductancia que une a con b aparece igual en la ecuación de a y en la de b. Esa simetría la aprovechará la factorización de Cholesky en el capítulo 6.

### Paso 1: quitar Vt de las ecuaciones 2 y 3

La idea es la de siempre: usar una ecuación para eliminar una incógnita de las demás. La ecuación 1 tiene 11,4545·Vt; la 2 tiene −1·Vt. Si a la ecuación 2 le restas la 1 multiplicada por m₂₁ = −1/11,4545 = −0,0873, el término en Vt desaparece. Ese número es el **multiplicador**, y el coeficiente por el que se divide, 11,4545, el **pivote**. Lo mismo con la ecuación 3 y m₃₁ = −0,4545/11,4545 = −0,0397.

Para no escribir las incógnitas una y otra vez, se trabaja con la **matriz ampliada** [G | **i**]: la matriz con el lado derecho pegado como última columna, para que cada resta lo arrastre también.

```python
M = [fila + [b] for fila, b in zip(G, i)]


def restar_fila(M, destino, origen, m):
    """Fila destino ← fila destino − m · fila origen."""
    M[destino] = [x - m * y for x, y in zip(M[destino], M[origen])]


m21, m31 = M[1][0] / M[0][0], M[2][0] / M[0][0]
restar_fila(M, 1, 0, m21)
restar_fila(M, 2, 0, m31)
print(m21, m31)  # => -11/126 -5/126
print(M[1][0], M[2][0])  # => 0 0
print([round(float(x), 4) for x in M[1]])  # => [0.0, 1.58, -0.2524, 7.8571]
```

### Paso 2: quitar Va de la ecuación 3

Ahora las ecuaciones 2 y 3 forman un sistema de dos incógnitas (Va y Vb), y se repite lo mismo: el pivote es el nuevo g₂₂ = 1,5800 y el multiplicador, m₃₂ = −0,2524/1,5800 = −0,1598.

```python
m32 = M[2][1] / M[1][1]
restar_fila(M, 2, 1, m32)
print(m32, M[2])  # => -143/895 [Fraction(0, 1), Fraction(0, 1), Fraction(288, 179), Fraction(864, 179)]
```

La matriz ha quedado **triangular superior**: ceros por debajo de la diagonal. La figura recoge los tres estados de la matriz ampliada.

![Tres matrices ampliadas del puente, de tres filas y cuatro columnas, una debajo de otra. La primera es la original: fila 1, 11,4545, −1, −0,4545 y 90; fila 2, −1, 1,6673, −0,2128 y 0; fila 3, −0,4545, −0,2128, 1,6673 y 0, con el pivote 11,4545 resaltado en azul. La segunda, tras el paso 1: la fila 1 no cambia, la fila 2 queda 0, 1,58, −0,2524 y 7,8571, y la fila 3, 0, −0,2524, 1,6493 y 3,5714; los dos ceros nuevos de la columna 1 van en amarillo y el pivote 1,58 en azul. La tercera, tras el paso 2: la fila 3 queda 0, 0, 1,6089 y 4,8268, con el cero nuevo en amarillo. Junto a cada paso, los multiplicadores: m₂₁ = −0,0873 y m₃₁ = −0,0397 en el primero y m₃₂ = −0,1598 en el segundo.](figures/05-bridge-elimination.svg "La eliminación del puente: cada paso hace ceros debajo de un pivote")

### Paso 3: despejar de abajo arriba

La última ecuación ya solo tiene Vb: 1,6089·Vb = 4,8268, y en fracciones, (288/179)·Vb = 864/179, así que Vb = 3 V exactos. Con Vb conocida, la ecuación 2 solo tiene Va; con las dos, la 1 da Vt. Es la **sustitución hacia atrás**:

```python
vb = M[2][3] / M[2][2]
va = (M[1][3] - M[1][2] * vb) / M[1][1]
vt = (M[0][3] - M[0][1] * va - M[0][2] * vb) / M[0][0]
print(vt, va, vb)  # => 972/115 627/115 3
print(round(float(vt), 4), round(float(va), 4))  # => 8.4522 5.4522
print(all(sum(g * v for g, v in zip(fila, (vt, va, vb))) == b for fila, b in zip(G, i)))  # => True
```

Vt = 972/115 = 8,4522 V, Va = 627/115 = 5,4522 V y Vb = 3 V, las del capítulo 9 de *Circuitos*. La última línea sustituye en las ecuaciones originales y comprueba que se cumplen **exactamente**: con fracciones no hay que fiarse de nada, se puede verificar.

## Operaciones de fila y por qué conservan la solución

Lo que has hecho son restas de ecuaciones. ¿Por qué el sistema nuevo tiene la misma solución que el viejo? Es la pregunta que justifica el método, y la respuesta es corta.

Hay tres **operaciones elementales de fila**:

1. **Intercambiar** dos filas.
2. **Multiplicar** una fila por un número distinto de cero.
3. **Sumar** a una fila un múltiplo de otra.

**Teorema**: cada una convierte el sistema en otro con exactamente las mismas soluciones.

**Demostración**. Si **v** cumple todas las ecuaciones del sistema viejo, cumple también cualquier combinación de ellas: si la ecuación 1 dice «izquierda₁ = derecha₁» y la 2, «izquierda₂ = derecha₂», entonces izquierda₂ − m·izquierda₁ = derecha₂ − m·derecha₁. Así que toda solución del viejo lo es del nuevo. Para el recíproco basta ver que cada operación se deshace con otra del mismo tipo: un intercambio, repitiéndolo; multiplicar por c ≠ 0, multiplicando por 1/c; restar m veces la fila 1, sumándolas otra vez. El sistema viejo sale del nuevo por operaciones de fila, así que por el mismo argumento toda solución del nuevo lo es del viejo. ∎

La condición «distinto de cero» de la operación 2 es la que hace falta para deshacerla: multiplicar una fila por 0 la borra, y con ella la información de esa ecuación. Dos sistemas que se obtienen uno de otro por operaciones de fila se llaman **equivalentes**.

Las operaciones tienen una lectura geométrica en un sistema de dos ecuaciones, el del capítulo 9 de *Circuitos*: 2x + y = 5 y x + 3y = 10. Cada ecuación es una recta del plano y la solución es el punto donde se cortan, (1, 3). Restar a la segunda ½ de la primera da 2,5·y = 7,5: otra recta, horizontal, que **pasa por el mismo punto**. Toda combinación de las dos ecuaciones es una recta del haz que gira alrededor de la solución; la eliminación elige, de todas, la que no depende de x.

![Plano xy con dos rectas que se cortan en el punto (1, 3), marcado: la recta 2x + y = 5, que baja con pendiente −2, y la recta x + 3y = 10, que baja con pendiente −1/3. Una tercera recta, discontinua y resaltada, es la horizontal y = 3, la que resulta de restar a la segunda ecuación la mitad de la primera: 2,5·y = 7,5. Las tres pasan por (1, 3).](figures/05-row-operation-lines.svg "Restar ecuaciones gira la recta alrededor de la solución: la eliminación la deja horizontal")

## Forma escalonada y sustitución hacia atrás

La eliminación lleva la matriz a **forma escalonada**:

- en cada fila, el primer número distinto de cero (el **pivote** de la fila) está más a la derecha que el de la fila de arriba;
- las filas de ceros, si las hay, están al final.

En un sistema cuadrado con n pivotes, uno por columna, la forma escalonada es una matriz **triangular superior** U con la diagonal sin ceros, y el sistema U·**x** = **c** se resuelve de abajo arriba. La fila k dice uₖₖ·xₖ + uₖ,ₖ₊₁·xₖ₊₁ + … + uₖₙ·xₙ = cₖ, y cuando llegas a ella ya conoces de xₖ₊₁ a xₙ:

xₖ = (cₖ − uₖ,ₖ₊₁·xₖ₊₁ − … − uₖₙ·xₙ) / uₖₖ

```python
def sustitucion_atras(U, c):
    """Resuelve U·x = c con U triangular superior y diagonal sin ceros."""
    n = len(U)
    x = [0.0] * n
    for k in reversed(range(n)):
        resto = sum(U[k][j] * x[j] for j in range(k + 1, n))
        x[k] = (c[k] - resto) / U[k][k]
    return x


U = [[2.0, 1.0], [0.0, 2.5]]
print(sustitucion_atras(U, [5.0, 7.5]))  # => [1.0, 3.0]
```

Si en alguna columna no hay pivote posible (todos los candidatos son cero), la matriz es **singular** y el sistema tiene o ninguna solución o infinitas. Es lo que pasa en un circuito con un nodo flotante: dos nodos unidos entre sí por 1 kΩ y por nada más. Las ecuaciones son g·V₁ − g·V₂ = I₁ y −g·V₁ + g·V₂ = I₂, y al sumar la primera a la segunda la fila 2 se queda en ceros:

```python
g = Fraction(1)
F = [[g, -g, Fraction(0)], [-g, g, Fraction(0)]]     # ampliada con I1 = I2 = 0
restar_fila(F, 1, 0, F[1][0] / F[0][0])
print(F[1])  # => [Fraction(0, 1), Fraction(0, 1), Fraction(0, 1)]
F[1][2] = Fraction(1)                                 # si I2 valiera 1 mA en vez de 0…
print(F[1])  # => [Fraction(0, 1), Fraction(0, 1), Fraction(1, 1)]
```

Con lado derecho cero, la fila dice 0 = 0: no aporta nada, y V₂ puede valer lo que quieras (infinitas soluciones: subir los dos nodos a la vez no cambia ninguna corriente). Si entrara corriente neta en el grupo, diría 0 = 1: ninguna solución, porque esa corriente no tiene por dónde salir. El capítulo 11 estudia este caso en general (rango, espacio nulo y las tres posibilidades); aquí basta con que la eliminación lo **detecta**: se queda sin pivote.

## El algoritmo en coma flotante

Con fracciones todo es exacto, pero cada operación es lenta y los numeradores crecen. Con matrices de verdad se usa `float`, y entonces cada operación redondea (capítulo 3 de *Cómo funciona un ordenador*). El algoritmo es el mismo, escrito sobre una copia para no estropear los datos:

```python
def eliminar(A, b):
    """Eliminación hacia delante sin intercambiar filas; devuelve U y c."""
    n = len(A)
    M = [list(map(float, fila)) + [float(bi)] for fila, bi in zip(A, b)]
    for k in range(n - 1):
        if M[k][k] == 0:
            raise ZeroDivisionError(f"pivote nulo en la columna {k}")
        for r in range(k + 1, n):
            m = M[r][k] / M[k][k]
            for j in range(k, n + 1):
                M[r][j] -= m * M[k][j]
    return [fila[:n] for fila in M], [fila[n] for fila in M]


def gauss_sin_pivoteo(A, b):
    return sustitucion_atras(*eliminar(A, b))


v = gauss_sin_pivoteo(G, i)
print([round(x, 10) for x in v])  # => [8.452173913, 5.452173913, 3.0]
print(max(abs(x - float(e)) for x, e in zip(v, (vt, va, vb))) < 1e-14)  # => True
```

El error frente a la solución exacta es del orden de 10⁻¹⁵ V: unas pocas unidades del último bit. En este sistema no hay nada que temer. En el siguiente, sí.

## Un pivote pequeño lo estropea todo

Toma el sistema

```text
 10⁻²⁰·x + y = 1
       x + y = 2
```

Su solución exacta es x = 1/(1 − 10⁻²⁰) e y = (1 − 2·10⁻²⁰)/(1 − 10⁻²⁰): las dos valen 1 con más de 19 cifras, así que el `float` más cercano a cada una es 1,0. Es un sistema perfectamente razonable: las dos rectas se cortan casi en ángulo recto. Pero la eliminación sin intercambios usa como pivote el 10⁻²⁰:

```python
A = [[1e-20, 1.0], [1.0, 1.0]]
b = [1.0, 2.0]
print(gauss_sin_pivoteo(A, b))  # => [0.0, 1.0]
```

x sale 0 en lugar de 1. **Toda** la información se ha perdido. Sigue el rastro:

1. El multiplicador es m = 1/10⁻²⁰ = 10²⁰.
2. La fila 2 pasa a ser (1 − 10²⁰)·y = 2 − 10²⁰. En coma flotante, 1 − 10²⁰ redondea a −10²⁰ y 2 − 10²⁰ también: el 1 y el 2 están muy por debajo del último bit de 10²⁰, que es del orden de 10⁴. Las dos cifras que **distinguían** la ecuación 2 se han borrado.
3. y = 1, que por suerte es correcta. Pero entonces la fila 1 dice 10⁻²⁰·x = 1 − y = 0, y x = 0.

El problema no es el sistema, sino el algoritmo: un multiplicador enorme amplifica la ecuación del pivote hasta que tapa a las demás. El remedio es tan sencillo como obvio una vez visto: en la columna k, **elige como pivote el candidato de mayor valor absoluto** e intercambia su fila con la fila k. Es el **pivoteo parcial**. Así todos los multiplicadores cumplen |m| ≤ 1 y ninguna fila se multiplica por nada mayor que 1 antes de restarse:

```python
def gauss(A, b):
    """Eliminación con pivoteo parcial y sustitución hacia atrás."""
    n = len(A)
    M = [list(map(float, fila)) + [float(bi)] for fila, bi in zip(A, b)]
    for k in range(n - 1):
        p = max(range(k, n), key=lambda r: abs(M[r][k]))
        if M[p][k] == 0:
            raise ValueError("matriz singular")
        M[k], M[p] = M[p], M[k]
        for r in range(k + 1, n):
            m = M[r][k] / M[k][k]
            for j in range(k, n + 1):
                M[r][j] -= m * M[k][j]
    if M[n - 1][n - 1] == 0:
        raise ValueError("matriz singular")
    return sustitucion_atras([f[:n] for f in M], [f[n] for f in M])


print(gauss(A, b))  # => [1.0, 1.0]
print([round(x, 10) for x in gauss(G, i)])  # => [8.452173913, 5.452173913, 3.0]
```

Con las filas cambiadas, el pivote es el 1 de la segunda ecuación, el multiplicador vale 10⁻²⁰ y la resta deja la fila de abajo prácticamente intacta. En el puente no hace falta cambiar nada (11,4545 ya es el mayor de su columna, y lo mismo pasa en cada paso), y es lo habitual en las matrices de los circuitos de resistencias: su diagonal **domina** (cada gᵢᵢ es mayor o igual que la suma de los demás valores absolutos de su fila), y con esa propiedad la eliminación sin intercambios es segura. Con una fuente de tensión en el análisis nodal modificado (capítulo 9) aparecen ceros en la diagonal y el pivoteo deja de ser opcional.

!!! nota "Lo que el pivoteo parcial no garantiza"
    El pivoteo parcial limita los multiplicadores, pero los números de la matriz pueden crecer de paso en paso. Con la matriz que tiene unos en la diagonal, −1 debajo y unos en la última columna, cada paso duplica la última columna: con n = 10, el último pivote vale 2⁹ = 512, y con n = 60, 2⁵⁹. Es un ejemplo construido a propósito (lo publicó Wilkinson en los años sesenta) y en las matrices que salen de problemas reales ese crecimiento casi nunca aparece, por razones que se entienden solo en parte. Lo verás medido como **factor de crecimiento** en el ejercicio 2, y el capítulo 8 explica qué tiene que ver con el error.

Otra limitación: el pivoteo parcial compara números de filas distintas, así que depende de las unidades. Si multiplicas la ecuación 1 del ejemplo por 10²⁰ (escribirla en otras unidades), su coeficiente de x pasa a ser 1 y el de y 10²⁰; el pivoteo ya no ve motivo para cambiar filas y el desastre vuelve. Por eso conviene que las ecuaciones estén en escalas parecidas (el **equilibrado**, en el capítulo 8).

## Cuánto cuesta

Contar operaciones de coma flotante (sumas, restas, multiplicaciones y divisiones; *flops*, en la jerga) es la forma estándar de comparar algoritmos de álgebra lineal, como se contaban comparaciones en el capítulo 2 de *Estructuras de datos y algoritmos*. Mira lo que hace el paso k de la eliminación sobre una matriz de n × n (contando desde 1): quedan n − k filas por debajo del pivote, y en cada una hay 1 división para el multiplicador y n − k multiplicaciones y n − k restas sobre las columnas que quedan a la derecha del pivote. Con m = n − k:

operaciones del paso k = m·(1 + 2m) = m + 2m²

Sumando de m = 1 a m = n − 1, con las fórmulas de las sumas de enteros y de cuadrados:

Σ (m + 2m²) = (n − 1)·n/2 + 2·(n − 1)·n·(2n − 1)/6 = 2n³/3 − n²/2 − n/6

El término que manda es **2n³/3**. La cuenta tiene una imagen: en el paso k se actualiza un bloque de (n − k) × (n − k) números, cada vez más pequeño, y la suma de los cuadrados de esos lados es una pirámide de volumen n³/3; dos operaciones por número dan 2n³/3.

![Tres matrices de seis por seis una al lado de otra, con una casilla por número, para los pasos 1, 2 y 3 de la eliminación, y una leyenda debajo. En el paso 1, el pivote de la esquina va en azul oscuro, el resto de su fila (que se usa pero no cambia) en amarillo, la columna de debajo del pivote, que pasa a ser cero, en gris oscuro, y el bloque de cinco por cinco de abajo a la derecha, que se actualiza con dos operaciones por casilla, en azul claro. En el paso 2 el pivote es la casilla (2, 2): la primera fila ya está terminada (en blanco), los ceros de la primera columna van como huecos discontinuos y el bloque que se actualiza es de cuatro por cuatro. En el paso 3 hay dos filas terminadas, dos columnas de ceros y el bloque es de tres por tres](figures/05-elimination-work.svg "El trabajo de cada paso es el bloque que queda abajo a la derecha: cada vez más pequeño")

Al lado derecho **b** le toca, en cada paso, una multiplicación y una resta por fila: n·(n − 1) operaciones en total. La sustitución hacia atrás hace en la fila k una división y n − k multiplicaciones y restas: n² en total. Las dos son de orden n², despreciables frente a n³ cuando n crece. La cuenta se puede comprobar instrumentando el algoritmo:

```python
def gauss_contando(A, b):
    """Como gauss, pero devuelve también cuántas operaciones aritméticas ha hecho."""
    n = len(A)
    M = [list(map(float, fila)) + [float(bi)] for fila, bi in zip(A, b)]
    ops = 0
    for k in range(n - 1):
        p = max(range(k, n), key=lambda r: abs(M[r][k]))
        M[k], M[p] = M[p], M[k]
        for r in range(k + 1, n):
            m = M[r][k] / M[k][k]
            ops += 1
            for j in range(k + 1, n + 1):
                M[r][j] -= m * M[k][j]
                ops += 2
            M[r][k] = 0.0
    x = [0.0] * n
    for k in reversed(range(n)):
        s = M[k][n]
        for j in range(k + 1, n):
            s -= M[k][j] * x[j]
            ops += 2
        x[k] = s / M[k][k]
        ops += 1
    return x, ops


def formula(n):
    return (4 * n**3 - 3 * n**2 - n) // 6 + n * (n - 1) + n**2


for n in (3, 10, 30):
    A = [[1.0 / (1 + abs(r - c)) + (n if r == c else 0) for c in range(n)] for r in range(n)]
    _, ops = gauss_contando(A, [1.0] * n)
    print(n, ops, round(ops / (2 * n**3 / 3), 3))
print(gauss_contando(G, i)[1], 13 + 6 + 9)  # => 28 28


def prueba(n):
    return [[1.0 + (r == c) * n for c in range(n)] for r in range(n)], [1.0] * n


print(all(gauss_contando(*prueba(n))[1] == formula(n) for n in range(1, 40)))  # => True
```

```text
3 28 1.556
10 805 1.208
30 19315 1.073
```

El puente cuesta 13 operaciones de eliminación, 6 del lado derecho y 9 de la sustitución, y la fórmula acierta para todos los tamaños de 1 a 39 (2n³/3 − n²/2 − n/6 es siempre un entero, aunque no lo parezca: es (4n³ − 3n² − n)/6). El cociente con 2n³/3 tiende a 1 a medida que n crece: con 30 incógnitas, los términos de orden n² aún pesan un 7 %; con 1000, menos de un 0,3 %.

Lo que significa en la práctica: **doblar n multiplica el trabajo por 8**. Un sistema de 1000 incógnitas cuesta unos 6,7·10⁸ operaciones, que un portátil hace en una fracción de segundo con una biblioteca optimizada (capítulo 24); uno de 100.000, un millón de veces más (100³): unos 6,7·10¹⁴, que ya son minutos u horas, y 80 GB solo para guardar la matriz. Por eso los sistemas grandes de verdad (una red eléctrica, un modelo de elementos finitos) se resuelven aprovechando que casi todos sus números son cero (capítulo 9 y capítulo 24). El pivoteo, por su parte, añade unas n²/2 comparaciones: no cuenta para el orden.

## Con el ordenador

Un **convertidor digital-analógico R-2R** (DAC) convierte un número binario en una tensión con solo dos valores de resistencia: una escalera de resistencias R en serie, de la que cuelga una 2R por cada bit, conectada a Vref si el bit es 1 o a masa si es 0, y una 2R más que termina el extremo del bit menos significativo. La promesa es que la tensión del extremo del bit más significativo vale Vref·código/2ⁿ. Compruébalo resolviendo el circuito de 8 bits con análisis nodal y la eliminación de este capítulo.

Los nodos de la escalera son n₀ (el del bit 0) a n₇ (el del bit 7, la salida). Cada 2R que va a un bit es una fuente de tensión con resistencia en serie: la misma transformación de fuente que la pila del puente, una conductancia 1/(2R) hacia masa más una corriente (tensión del bit)/(2R) que entra en el nodo.

```python
def dac_r2r(codigo, bits=8, r=10e3, vref=5.0):
    """Matriz nodal y corrientes del DAC R-2R; el nodo k es el del bit k."""
    g, g2 = 1 / r, 1 / (2 * r)
    A = [[0.0] * bits for _ in range(bits)]
    b = [0.0] * bits
    for k in range(bits):
        bit = (codigo >> k) & 1
        A[k][k] += g2
        b[k] += bit * vref * g2
        if k == 0:
            A[k][k] += g2                         # la 2R de terminación, a masa
        if k + 1 < bits:                          # la R hasta el nodo siguiente
            A[k][k] += g
            A[k + 1][k + 1] += g
            A[k][k + 1] -= g
            A[k + 1][k] -= g
    return A, b


errores = []
for codigo in range(256):
    salida = gauss(*dac_r2r(codigo))[-1]
    errores.append(abs(salida - 5.0 * codigo / 256))
print(max(errores) < 1e-13)  # => True
print(round(gauss(*dac_r2r(0b10110001))[-1], 6))  # => 3.457031
```

Las 256 salidas coinciden con 5·código/256 V hasta la decimotercera cifra: la escalera hace lo que promete (y si quieres verlo con lápiz, Thévenin desde cada nodo hacia la izquierda da siempre R, que es la clave de su diseño). El código 10110001 (177) da 3,457031 V, que es 5·177/256.

Mira ahora la matriz: cada nodo solo toca a sus dos vecinos, así que es **tridiagonal**: solo la diagonal y las dos líneas pegadas a ella son distintas de cero. La eliminación de este capítulo no lo sabe y recorre las 8 columnas de cada fila, restando ceros multiplicados por números. Si se salta lo que es cero:

```python
A, b = dac_r2r(177, bits=64)
_, ops_densa = gauss_contando(A, b)


def tridiagonal_contando(A, b):
    """Eliminación que solo toca la diagonal y sus vecinas (sin pivoteo: la diagonal domina)."""
    n = len(A)
    d = [A[k][k] for k in range(n)]
    c = [A[k][k + 1] for k in range(n - 1)]
    a = [A[k + 1][k] for k in range(n - 1)]
    y, ops = list(b), 0
    for k in range(1, n):
        m = a[k - 1] / d[k - 1]
        d[k] -= m * c[k - 1]
        y[k] -= m * y[k - 1]
        ops += 5
    x = [0.0] * n
    x[-1] = y[-1] / d[-1]
    for k in range(n - 2, -1, -1):
        x[k] = (y[k] - c[k] * x[k + 1]) / d[k]
        ops += 3
    return x, ops + 1


x_tri, ops_tri = tridiagonal_contando(A, b)
print(ops_densa, ops_tri, formula(64))  # => 180832 505 180832
print(abs(x_tri[-1] - gauss(A, b)[-1]) < 1e-12)  # => True
```

Con 64 nodos, 180.832 operaciones frente a 505: la versión que aprovecha la estructura cuesta 8n − 7 en vez de 2n³/3, y la ventaja crece como n². Es el **algoritmo de Thomas**, y es el primer ejemplo de una idea que vuelve en el capítulo 9 y en el 24: lo que cuesta resolver un sistema depende menos de su tamaño que de dónde están sus ceros.

## Resumen

- Un sistema lineal se escribe A·**x** = **b**. La **eliminación gaussiana** lo resuelve en dos fases: **eliminación hacia delante** (restar a cada fila múltiplos de la del pivote hasta dejar ceros debajo de la diagonal) y **sustitución hacia atrás** (despejar de la última incógnita a la primera).
- Las tres **operaciones de fila** (intercambiar, multiplicar por un número no nulo, sumar un múltiplo de otra fila) conservan las soluciones porque son reversibles. Geométricamente, combinar dos ecuaciones gira la recta alrededor de la solución.
- **Forma escalonada**: el pivote de cada fila a la derecha del de la de arriba. Con n pivotes, U es triangular con la diagonal sin ceros y la solución es única; si falta un pivote, la matriz es **singular** (un nodo flotante) y hay ninguna o infinitas soluciones.
- El puente de referencia: Vt = 972/115 = 8,4522 V, Va = 627/115 = 5,4522 V, Vb = 3 V exactos.
- En coma flotante, un pivote pequeño frente al resto produce multiplicadores enormes que borran la información de las demás ecuaciones (el sistema con 10⁻²⁰ da x = 0 en lugar de 1). El **pivoteo parcial** elige el candidato de mayor valor absoluto y deja |m| ≤ 1. No hace falta con diagonal dominante (los circuitos de resistencias), sí con ceros en la diagonal (fuentes de tensión).
- Coste: 2n³/3 − n²/2 − n/6 operaciones la eliminación, n(n − 1) el lado derecho y n² la sustitución; manda **2n³/3**: doblar n multiplica el trabajo por 8.
- Una matriz tridiagonal se resuelve en unas 8n operaciones saltándose los ceros (algoritmo de Thomas): la estructura importa más que el tamaño.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el paso 1 de la eliminación del puente, ¿por qué el multiplicador m₂₁ es negativo y qué significa que la fila 2 nueva tenga un 7,8571 a la derecha, si antes tenía un 0?</summary>

El multiplicador es m₂₁ = g₂₁/g₁₁ = −1/11,4545. Es negativo porque g₂₁ es menos una conductancia (la de R1, que une t con a) y g₁₁ es una suma de conductancias, positiva. Restar m₂₁ veces la fila 1 es **sumar** 0,0873 veces la fila 1, y eso arrastra a la derecha 0,0873·90 = 7,857.

La lectura física: la ecuación nueva de a ya no menciona Vt. Es la ecuación de un circuito en el que se ha eliminado el nodo t, y en el que la pila, vista desde a a través de R1, aparece como una corriente de 7,857 mA que entra en a. Eliminar una incógnita es eliminar un nodo, y lo que queda es el equivalente de Norton del trozo eliminado visto desde los nodos vecinos: por eso también cambia g₂₂ (de 1,6673 a 1,58) y aparece una conexión nueva entre a y b (g₂₃ pasa de −0,2128 a −0,2524). Es la misma idea que el **relleno** del capítulo 4 de *Sistemas eléctricos de potencia*: eliminar un nodo une a todos sus vecinos entre sí.
</details>

<details class="ej" markdown="1">
<summary>2. Construye la matriz de Wilkinson de la nota (unos en la diagonal y en la última columna, −1 debajo de la diagonal) para n = 10 y n = 50, elimina con pivoteo parcial y mide el factor de crecimiento: el mayor valor absoluto de U entre el mayor de A.</summary>

```python
def wilkinson(n):
    return [[1.0 if (c == r or c == n - 1) else (-1.0 if c < r else 0.0) for c in range(n)]
            for r in range(n)]


def crecimiento(A):
    U, _ = eliminar_con_pivoteo(A)
    return max(abs(x) for f in U for x in f) / max(abs(x) for f in A for x in f)


def eliminar_con_pivoteo(A):
    n = len(A)
    M = [list(f) for f in A]
    for k in range(n - 1):
        p = max(range(k, n), key=lambda r: abs(M[r][k]))
        M[k], M[p] = M[p], M[k]
        for r in range(k + 1, n):
            m = M[r][k] / M[k][k]
            for j in range(k, n):
                M[r][j] -= m * M[k][j]
    return M, None


print(crecimiento(wilkinson(10)), crecimiento(wilkinson(50)) == 2.0**49)  # => 512.0 True
```

En cada columna todos los candidatos valen 1 o −1, así que el pivoteo no cambia filas (el primero de los empatados es el de la diagonal). Al restar la fila k a cada fila de debajo, su último elemento se suma con el de la fila k: la última columna pasa de 1 a 2, 4, 8… y acaba en 2ⁿ⁻¹. Con n = 50, 2⁴⁹ ≈ 5,6·10¹⁴: un número así en U amplifica los errores de redondeo de las restas en la misma proporción, y la solución puede perder casi todas sus cifras. Es el peor caso posible del pivoteo parcial: el factor de crecimiento nunca pasa de 2ⁿ⁻¹, y esta matriz lo alcanza.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero resuelve con eliminación gaussiana un sistema de 2000 incógnitas en 1,5 s. ¿Cuánto esperas que tarde con 8000? ¿Y si el sistema es tridiagonal y usa el algoritmo de Thomas?</summary>

La eliminación densa cuesta unas 2n³/3 operaciones. Al pasar de 2000 a 8000, n se multiplica por 4 y el trabajo por 4³ = 64: unos 96 s, si la máquina mantiene el mismo ritmo de operaciones por segundo. No siempre lo hace: la matriz de 8000 × 8000 ocupa 512 MB en `float` de 64 bits (frente a 32 MB la de 2000) y deja de caber en la caché, así que la cifra real puede ser peor con una implementación ingenua y parecida con una optimizada por bloques, que es lo que hacen las bibliotecas de verdad (capítulo 4 y capítulo 24). La predicción es una cota de orden de magnitud, no un cronómetro.

Con Thomas, el trabajo crece como 8n: multiplicar n por 4 multiplica el tiempo por 4. Pero el punto de partida es otro: 2000 incógnitas tridiagonales son unas 16.000 operaciones, microsegundos, frente a los 5,3·10⁹ de la versión densa. Si el sistema de tu compañero es tridiagonal (una escalera, una línea de transmisión discretizada, una spline cúbica), resolverlo con la eliminación densa es tirar cinco órdenes de magnitud.
</details>
