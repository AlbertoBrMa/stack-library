# Espacios vectoriales

Tienes tres sensores de corriente en las tres fases de un motor y un registrador que guarda las tres lecturas en cada instante. ¿Cuánta información hay de verdad en esas tres columnas? Si el motor está en estrella sin neutro, i_a + i_b + i_c = 0 en todo momento, así que la tercera columna es siempre menos la suma de las otras dos: con dos sensores bastaba (capítulo 23 de *Máquinas eléctricas y accionamientos*). Pero en unos datos con cuarenta columnas nadie te avisa de cuáles sobran, ni en un sistema A·**x** = **b** de si **b** se puede conseguir con las columnas de A. Las dos preguntas son la misma: **qué vectores se pueden fabricar combinando unos dados, y cuántos de esos vectores hacen falta de verdad**.

Este capítulo da nombre y método a esas preguntas: el **espacio generado**, la **independencia lineal**, la **base**, la **dimensión** y las **coordenadas** en una base que no es la de siempre. Con ellas verás que Clarke es un cambio de base, que derivar un polinomio es multiplicar por una matriz y que el espectro de una señal muestreada son sus coordenadas en una base de senoides. Cada definición llega después de un ejemplo con números.

## Combinaciones lineales y espacio generado

Empieza con dos vectores de R³, **v**₁ = (1, 2, 0) y **v**₂ = (0, 1, 1). Una **combinación lineal** de ellos es cualquier vector de la forma c₁·**v**₁ + c₂·**v**₂, con c₁ y c₂ números reales (capítulo 2). ¿Se puede conseguir **b** = (2, 5, 1)? Escribe la pregunta componente a componente:

```text
c₁·1 + c₂·0 = 2
c₁·2 + c₂·1 = 5
c₁·0 + c₂·1 = 1
```

La primera ecuación da c₁ = 2, la tercera c₂ = 1, y la segunda se cumple: 2·2 + 1 = 5. Sí: **b** = 2·**v**₁ + **v**₂. Con **b**′ = (1, 0, 0), la primera da c₁ = 1, la tercera c₂ = 0, y la segunda pide 2 = 0: no hay forma. Son tres ecuaciones con dos incógnitas, y casi nunca se pueden cumplir las tres.

Con los vectores como **columnas** de una matriz A de 3 × 2, la pregunta es el sistema A·**c** = **b**: A·**c** es la combinación de las columnas de A con los pesos de **c**, la lectura «por columnas» del producto del capítulo 4. Así que

> A·**x** = **b** tiene solución si y solo si **b** es una combinación lineal de las columnas de A.

Al conjunto de **todas** las combinaciones lineales de unos vectores se le llama su **espacio generado** (en inglés, *span*), y se escribe gen(**v**₁, **v**₂). En el ejemplo, gen(**v**₁, **v**₂) es un plano de R³ que pasa por el origen. Su vector normal es el producto vectorial del capítulo 2, **v**₁ × **v**₂ = (2, −1, 1), así que el plano es el de ecuación 2x − y + z = 0. **b** = (2, 5, 1) la cumple (4 − 5 + 1 = 0) y **b**′ = (1, 0, 0) no (2 ≠ 0):

```python
def producto_vectorial(u, v):
    return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])


def escalar(u, v):
    return sum(a * b for a, b in zip(u, v))


v1, v2 = (1, 2, 0), (0, 1, 1)
normal = producto_vectorial(v1, v2)
print(normal)  # => (2, -1, 1)
print(escalar(normal, (2, 5, 1)), escalar(normal, (1, 0, 0)))  # => 0 2
```

En el plano todo se ve. El espacio generado por un solo vector no nulo es la recta que pasa por el origen en su dirección. El de dos vectores que no estén en la misma recta es el plano entero, y las combinaciones con c₁ y c₂ enteros forman una **rejilla inclinada** que lo cubre: es la imagen de la rejilla de siempre por la matriz que tiene esos dos vectores por columnas (capítulo 3).

![Plano con los ejes x e y y, encima, una rejilla inclinada gris formada por las rectas de las combinaciones c₁·b₁ + c₂·b₂ con c₁ o c₂ enteros. El vector b₁ = (2, 1), en azul, y el vector b₂ = (−1, 1), en amarillo, salen del origen. El punto v = (3, 3), en negro, está en un nudo de la rejilla: se llega a él con dos pasos de b₁ y uno de b₂, dibujados como flechas discontinuas encadenadas. El punto (3, 3) tiene coordenadas (3, 3) en la base de los ejes y (2, 1) en la base b₁, b₂.](figures/10-coordinate-grid.svg "Dos vectores no alineados generan el plano: cada punto es una combinación de ellos")

## Subespacios

El plano 2x − y + z = 0 tiene dos propiedades que no tiene un plano cualquiera. Si sumas dos vectores suyos, el resultado sigue en el plano (2(x + x′) − (y + y′) + (z + z′) = 0 + 0); y si multiplicas uno por un número, también. Un plano que no pase por el origen, como 2x − y + z = 1, no las tiene: (1, 1, 0) y (0, 0, 1) están en él, y su suma (1, 1, 1) da 2 − 1 + 1 = 2.

**Definición.** Un **subespacio** de Rⁿ es un conjunto S de vectores de Rⁿ que:

1. contiene al vector **0**;
2. es cerrado para la suma: si **u** y **v** están en S, **u** + **v** también;
3. es cerrado para el producto por un número: si **u** está en S y c es real, c·**u** también.

Las condiciones 2 y 3 juntas dicen que **toda combinación lineal de vectores de S se queda en S**. La 1 sale de la 3 con c = 0 si S no está vacío; se escribe aparte porque es la forma más rápida de descartar candidatos: un conjunto que no contiene el origen no es un subespacio.

Los subespacios de R² son tres tipos: {**0**}, las rectas que pasan por el origen y el propio R². Los de R³, cuatro: {**0**}, rectas y planos por el origen, y R³. Dos contraejemplos que conviene tener a mano:

- El **primer cuadrante** (x ≥ 0, y ≥ 0) es cerrado para la suma pero no para el producto: (1, 1) está y −1·(1, 1) no.
- La **unión de los dos ejes** es cerrada para el producto pero no para la suma: (1, 0) + (0, 1) = (1, 1) no está en ningún eje.

**Teorema.** El espacio generado por cualquier lista de vectores es un subespacio.

*Demostración.* Contiene a **0** (todos los pesos a cero). La suma de dos combinaciones, (c₁**v**₁ + … + cₖ**v**ₖ) + (d₁**v**₁ + … + dₖ**v**ₖ) = (c₁ + d₁)**v**₁ + … + (cₖ + dₖ)**v**ₖ, es otra combinación. Y a·(c₁**v**₁ + … + cₖ**v**ₖ) = (a·c₁)**v**₁ + … + (a·cₖ)**v**ₖ, también. ∎

Lo contrario también es cierto en Rⁿ: todo subespacio es el generado por unos pocos vectores suyos, una lista finita que describe infinitos vectores.

La otra forma habitual de describir un subespacio es como las soluciones de un sistema **homogéneo** A·**x** = **0** (el plano de antes, con A = [2 −1 1]): si A·**x** = **0** y A·**y** = **0**, también A·(**x** + **y**) = **0** y A·(c·**x**) = **0**. Las soluciones de A·**x** = **b** con **b** ≠ **0** no lo son (no contienen al **0**); el capítulo 11 explica qué forma tienen.

## Independencia lineal

Mira ahora tres vectores de R³: **u**₁ = (1, 2, 3), **u**₂ = (4, 5, 6) y **u**₃ = (7, 8, 9). Parecen tres direcciones distintas, pero **u**₃ = 2·**u**₂ − **u**₁: el tercero no añade nada que no se pudiera hacer con los dos primeros, y gen(**u**₁, **u**₂, **u**₃) es solo un plano. Esa redundancia es lo que mide la independencia.

**Definición.** Los vectores **v**₁, …, **v**ₖ son **linealmente independientes** si la única combinación que da el vector cero es la trivial:

c₁**v**₁ + … + cₖ**v**ₖ = **0**   solo con   c₁ = … = cₖ = 0

Si hay una combinación con algún peso distinto de cero que dé **0**, son **linealmente dependientes**. Con **u**₁, **u**₂, **u**₃, la relación 1·**u**₁ − 2·**u**₂ + 1·**u**₃ = **0** lo demuestra.

Las dos formas de decirlo son equivalentes: si c₃ ≠ 0 en una relación, despejas **u**₃ = −(c₁/c₃)·**u**₁ − (c₂/c₃)·**u**₂ y uno de los vectores es combinación de los otros. «Dependientes» significa «alguno sobra».

¿Cómo se comprueba sin adivinar la relación? Con la eliminación del capítulo 5. Pon los vectores como **columnas** de una matriz y escalónala: las columnas con pivote son independientes entre sí, y cada columna sin pivote es una combinación de las columnas con pivote que tiene a su izquierda. Funciona porque las operaciones de fila no cambian qué combinaciones de columnas dan cero (si A·**c** = **0**, también E·A·**c** = **0** para una operación de fila E, y al revés, porque E es invertible): la forma escalonada tiene las mismas relaciones entre columnas que la original, pero a simple vista.

El código de este capítulo usa `Fraction`, para que un cero sea un cero y no 10⁻¹⁷ (el capítulo 8 cuenta por qué eso importa).

```python
from fractions import Fraction


def escalonada(filas):
    """Forma escalonada por filas, con fracciones exactas, y las columnas que tienen pivote."""
    m = [[Fraction(x) for x in fila] for fila in filas]
    pivotes, fila = [], 0
    for col in range(len(m[0])):
        candidata = next((i for i in range(fila, len(m)) if m[i][col] != 0), None)
        if candidata is None:
            continue
        m[fila], m[candidata] = m[candidata], m[fila]
        for i in range(fila + 1, len(m)):
            factor = m[i][col] / m[fila][col]
            m[i] = [a - factor * b for a, b in zip(m[i], m[fila])]
        pivotes.append(col)
        fila += 1
        if fila == len(m):
            break
    return m, pivotes


def columnas(*vectores):
    """Matriz (lista de filas) que tiene los vectores dados por columnas."""
    return [list(fila) for fila in zip(*vectores)]


u1, u2, u3 = (1, 2, 3), (4, 5, 6), (7, 8, 9)
forma, pivotes = escalonada(columnas(u1, u2, u3))
for fila in forma:
    print([str(x) for x in fila])
print(pivotes)  # => [0, 1]
```

```text
['1', '4', '7']
['0', '-3', '-6']
['0', '0', '0']
```

Pivotes en las columnas 1 y 2 (0 y 1 en Python): **u**₁ y **u**₂ son independientes y **u**₃ es combinación de ellos. Los pesos se leen en la forma escalonada: la columna 3, (7, −6, 0), es c₁·(1, 0, 0) + c₂·(4, −3, 0) con c₂ = 2 (de −3·c₂ = −6) y c₁ = 7 − 4·2 = −1. La misma relación vale para las columnas originales: −**u**₁ + 2·**u**₂ = **u**₃.

Tres consecuencias que se usan a todas horas:

- **Más de n vectores en Rⁿ siempre son dependientes.** La matriz tiene n filas y, como mucho, un pivote por fila: con más columnas que filas, alguna se queda sin pivote. Cuatro vectores de R³ siempre tienen una relación.
- **Dos vectores son dependientes si y solo si uno es múltiplo del otro**: están en la misma recta.

Un aviso: la independencia es de todo o nada con números exactos, pero en coma flotante casi nada sale exactamente cero. Tres vectores «casi» en un plano son independientes y, a la vez, una pésima base: la matriz mal condicionada del capítulo 8. La sección «Con el ordenador» lo mide.

## Base y dimensión

Un plano por el origen de R³ se puede generar con dos vectores, con tres (añadiendo uno que sobre) o con cien. La descripción más económica usa los mínimos posibles, y eso es una base.

**Definición.** Una **base** de un subespacio S es una lista de vectores de S que:

1. genera S (todo vector de S es combinación de ellos), y
2. es linealmente independiente (ninguno sobra).

La base **canónica** de Rⁿ es la de las columnas de la identidad: **e**₁ = (1, 0, …, 0), …, **e**ₙ = (0, …, 0, 1). Pero no es la única: (2, 1) y (−1, 1), los vectores de la figura anterior, también son una base de R².

**Teorema.** Todas las bases de un mismo subespacio tienen el mismo número de vectores.

La demostración completa es un poco larga y no la vamos a escribir; la idea es esta. Si S tiene una base de k vectores y tomas k + 1 vectores cualesquiera de S, cada uno se escribe con k coordenadas en esa base, y k + 1 vectores de k coordenadas son dependientes (es la primera consecuencia de la sección anterior, aplicada en Rᵏ). Así que ninguna lista independiente de S puede tener más de k vectores, y dos bases, que son las dos independientes, tienen que tener el mismo tamaño.

Ese número común es la **dimensión** de S, dim S. Rⁿ tiene dimensión n, una recta por el origen 1, un plano 2, y {**0**} dimensión 0 (su base es la lista vacía). Es el «número de grados de libertad»: las tres fases del principio ocupan un subespacio de dimensión 2.

Para matrices cuadradas, todo encaja en un solo teorema, que reúne lo que has visto en la parte II:

**Teorema.** Para n vectores de Rⁿ puestos por columnas en una matriz A de n × n, son equivalentes:

- los vectores son independientes;
- generan Rⁿ (son una base);
- A tiene n pivotes;
- A es invertible (capítulo 7) y det(A) ≠ 0;
- A·**x** = **b** tiene una solución, y solo una, para cada **b**.

Con n pivotes no queda ninguna columna sin pivote (independientes) ni ninguna fila de ceros, así que la sustitución hacia atrás llega al final con cualquier lado derecho (generan); con menos, fallan las dos cosas a la vez. Por eso, en Rⁿ, **n vectores independientes ya son una base**.

## Coordenadas en otra base

Si **b**₁, …, **b**ₙ es una base de Rⁿ, cada vector **x** se escribe de **una sola forma** como combinación de ellos: si hubiera dos, **x** = Σcᵢ**b**ᵢ = Σdᵢ**b**ᵢ, restándolas Σ(cᵢ − dᵢ)**b**ᵢ = **0**, y la independencia obliga a cᵢ = dᵢ. Esos pesos únicos son las **coordenadas** de **x** en la base, y se escriben [**x**]_B.

Con la base de la figura, **b**₁ = (2, 1) y **b**₂ = (−1, 1), el punto **x** = (3, 3) tiene coordenadas (2, 1), porque 2·(2, 1) + 1·(−1, 1) = (3, 3). Los números (3, 3) no son «el vector»: son sus coordenadas en la base canónica. El mismo punto tiene otros números en otra base.

Calcularlas es resolver un sistema. Si P es la matriz que tiene la base por columnas, **x** = P·[**x**]_B, y por tanto

[**x**]_B = P⁻¹·**x**

(P es invertible porque sus columnas son una base). En la práctica no se calcula P⁻¹: se resuelve P·**c** = **x** con la eliminación, como en el capítulo 7.

```python
def resolver(a, b):
    """Solución única de A·x = b con fracciones exactas (A cuadrada e invertible)."""
    forma, pivotes = escalonada([fila + [bi] for fila, bi in zip(a, b)])
    n = len(a)
    if pivotes != list(range(n)):
        raise ValueError("la matriz no es invertible")
    x = [Fraction(0)] * n
    for i in reversed(range(n)):
        resto = forma[i][n] - sum(forma[i][j] * x[j] for j in range(i + 1, n))
        x[i] = resto / forma[i][i]
    return x


P = columnas((2, 1), (-1, 1))
print([str(c) for c in resolver(P, [3, 3])])  # => ['2', '1']
print([str(c) for c in resolver(P, [1, 0])])  # => ['1/3', '-1/3']
```

El vector **e**₁ = (1, 0) tiene coordenadas (1/3, −1/3) en esa base.

### Una transformación vista en la base adecuada

Hay transformaciones que en la base canónica parecen enrevesadas y en otra son sencillísimas. Toma la **reflexión** respecto de la recta y = x/2 (el capítulo 3 construyó las de los ejes): no es evidente qué matriz tiene. Pero en una base adaptada a la recta, con **b**₁ = (2, 1) a lo largo de ella y **b**₂ = (−1, 2) perpendicular, la reflexión deja **b**₁ como está y le da la vuelta a **b**₂: en coordenadas de esa base, es

```text
D = | 1   0 |
    | 0  −1 |
```

Para aplicarla a un vector dado en la base canónica, lo pasas a la base nueva (P⁻¹), aplicas D y vuelves (P):

A = P·D·P⁻¹

```python
def producto(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
            for i in range(len(a))]


def inversa(a):
    n = len(a)
    cols = [resolver(a, [int(i == j) for i in range(n)]) for j in range(n)]
    return columnas(*cols)


P = columnas((2, 1), (-1, 2))
D = [[1, 0], [0, -1]]
A = producto(producto(P, D), inversa(P))
print([[str(x) for x in fila] for fila in A])  # => [['3/5', '4/5'], ['4/5', '-3/5']]
print([str(fila[0]) for fila in producto(A, [[2], [1]])])  # => ['2', '1']
print([str(fila[0]) for fila in producto(A, [[-1], [2]])])  # => ['1', '-2']
```

La matriz es (1/5)·[[3, 4], [4, −3]], la de una reflexión con cos 2θ = 3/5 y sin 2θ = 4/5, y tan θ = 1/2 es la pendiente de la recta. Las dos últimas líneas comprueban lo que se pedía: **b**₁ no cambia y **b**₂ cambia de signo.

![Dos planos, uno encima de otro. Arriba, con el título «base canónica: A = (1/5)·[[3, 4], [4, −3]]», la rejilla cuadrada gris, la recta y = x/2 en negro, el vector b₁ = (2, 1) en azul sobre la recta y el vector b₂ = (−1, 2) en amarillo, perpendicular a ella; la reflexión respecto de la recta lleva el punto (1, 3), negro, al punto (3, −1), hueco, simétrico al otro lado de la recta y unido a él por un segmento discontinuo perpendicular a la recta. Abajo, con el título «base b₁, b₂: D = [[1, 0], [0, −1]]», el mismo dibujo en la base b₁, b₂, con los ejes c₁ y c₂: la rejilla gris es la de las coordenadas c₁, c₂, que se dibuja cuadrada; b₁ y b₂ son ahora los vectores (1, 0) y (0, 1), la recta es el eje c₁ y la reflexión cambia (1, 1) por (1, −1): solo da la vuelta a la segunda coordenada.](figures/10-reflection-basis.svg "La misma reflexión en dos bases: en la adaptada a la recta, su matriz es diagonal")

La fórmula A = P·D·P⁻¹ es la idea central de la parte IV: los **autovectores** de una matriz son la base en la que actúa como una matriz diagonal, y el capítulo 16 la convierte en un método para calcular potencias de matrices y predecir sistemas que evolucionan en el tiempo.

### Clarke como cambio de base

La transformada de Clarke del capítulo 23 de *Máquinas eléctricas y accionamientos* (y del capítulo 3 de este libro) es un cambio de base en R³. Su inversa, con la componente homopolar, escribe las tres fases como

(x_a, x_b, x_c) = x_α·(1, −1/2, −1/2) + x_β·(0, √3/2, −√3/2) + x₀·(1, 1, 1)

Las columnas de la inversa de Clarke son tres vectores de R³ independientes, una base, y (x_α, x_β, x₀) son las coordenadas de las tres corrientes en ella. Si las corrientes suman cero, x₀ = 0 y el vector vive en el plano de los dos primeros: el «con dos sensores basta» del principio dice que las corrientes de una estrella sin neutro están en un subespacio de dimensión 2, y Clarke elige una base de ese plano.

```python
import math

alfa = (1.0, -0.5, -0.5)
beta = (0.0, math.sqrt(3) / 2, -math.sqrt(3) / 2)
cero = (1.0, 1.0, 1.0)
ia, ib, ic = (2 * math.cos(math.radians(30) - 2 * math.pi * k / 3) for k in range(3))
coord = [float(c) for c in resolver(columnas(alfa, beta, cero), [ia, ib, ic])]
print([round(c, 4) + 0.0 for c in coord])  # => [1.7321, 1.0, 0.0]
print(round(escalar(alfa, beta), 12) + 0.0, escalar(alfa, cero), escalar(beta, cero))  # => 0.0 0.0 0.0
```

Las coordenadas son las del ejemplo de *Máquinas eléctricas y accionamientos*: 1,7321, 1 y 0. La última línea enseña que los tres vectores son **perpendiculares** entre sí: el capítulo 12 explica por qué una base así es más cómoda (las coordenadas salen con productos escalares) y por qué el convenio de potencia invariante, con √(2/3), la hace además de longitud uno.

## Otros espacios vectoriales

Nada de lo anterior dependía de que los vectores fueran flechas o listas de números. Solo se ha usado que se pueden **sumar** y **multiplicar por un número**, con las reglas de siempre (la suma es conmutativa y asociativa, hay un cero, cada uno tiene opuesto, el producto se reparte sobre la suma…). Cualquier conjunto con esas dos operaciones y esas reglas es un **espacio vectorial**, y todo lo de este capítulo vale en él. Esa es la definición abstracta; los dos ejemplos que siguen son los que importan aquí.

### Polinomios

Los polinomios de grado como mucho 2, p(x) = a + b·x + c·x², se suman y se multiplican por números sin salirse de ese grado: forman un espacio vectorial, P₂. Los polinomios 1, x y x² son una base (a + b·x + c·x² es el polinomio cero solo con a = b = c = 0), así que **dim P₂ = 3** y las coordenadas de p son (a, b, c). Un polinomio es, a efectos de cálculo, un vector de R³, y las operaciones lineales sobre polinomios son matrices.

La derivada es lineal: (p + q)′ = p′ + q′ y (c·p)′ = c·p′ (capítulo 6 de *Cálculo*). Su matriz se construye como en el capítulo 3, poniendo por columnas las imágenes de la base: 1′ = 0, x′ = 1, (x²)′ = 2x.

```text
      | 0  1  0 |
Der = | 0  0  2 |
      | 0  0  0 |
```

Con p(x) = 3 − 2x + 5x², coordenadas (3, −2, 5):

```python
DER = [[0, 1, 0], [0, 0, 2], [0, 0, 0]]
p = [[3], [-2], [5]]
print([fila[0] for fila in producto(DER, p)])  # => [-2, 10, 0]
```

(−2, 10, 0) son las coordenadas de −2 + 10x, la derivada. La última fila de ceros dice que Der no es invertible: dos polinomios que se diferencian en una constante tienen la misma derivada, y por eso la primitiva lleva un «+ C» (capítulo 11 de *Cálculo*).

Hay otras bases de P₂ que resultan más útiles según la pregunta. Una muy práctica son los tres polinomios de **Lagrange** en los nodos 0, 1 y 2: el que vale 1 en un nodo y 0 en los otros dos. En esa base, las coordenadas de p son sus valores en los nodos, (p(0), p(1), p(2)). El cambio de base desde (a, b, c) es la matriz de **Vandermonde**, que evalúa en los nodos:

```python
VANDERMONDE = [[1, 0, 0], [1, 1, 1], [1, 2, 4]]
valores = [fila[0] for fila in producto(VANDERMONDE, p)]
print(valores)  # => [3, 6, 19]
print([str(c) for c in resolver(VANDERMONDE, valores)])  # => ['3', '-2', '5']
```

Ir de valores a coeficientes es resolver el sistema de Vandermonde, y eso es **interpolar**: encontrar el polinomio que pasa por unos puntos dados. El capítulo 13 tomará más puntos que coeficientes y el sistema dejará de tener solución exacta; ahí empiezan los mínimos cuadrados.

### Señales muestreadas

Una señal de N muestras es una lista de N números: un vector de Rᴺ. Sumar dos señales (mezclarlas) y multiplicarlas por un número (amplificarlas) son las operaciones de un espacio vectorial, y la base canónica es la de los **impulsos**: la señal que vale 1 en una muestra y 0 en las demás. En esa base, las coordenadas de la señal son sus muestras, sin más.

Pero hay otra base, mucho más informativa: las **senoides**. Con N = 4, la constante, el coseno y el seno de un ciclo cada 4 muestras, y la alternancia más rápida que se puede representar:

```text
f₀ = (1,  1,  1,  1)    constante
c₁ = (1,  0, −1,  0)    coseno de un ciclo
s₁ = (0,  1,  0, −1)    seno de un ciclo
f₂ = (1, −1,  1, −1)    la frecuencia de Nyquist
```

Son cuatro vectores independientes de R⁴, así que son una base, y las coordenadas de una señal en ella dicen **cuánto tiene de cada frecuencia**: su espectro.

```python
FOURIER = columnas((1, 1, 1, 1), (1, 0, -1, 0), (0, 1, 0, -1), (1, -1, 1, -1))
senal = [4, 2, 0, 0]
print([str(c) for c in resolver(FOURIER, senal)])  # => ['3/2', '2', '1', '1/2']
```

La señal (4, 2, 0, 0) es 3/2 de continua, 2 de coseno, 1 de seno y 1/2 de la frecuencia más alta. Esto es la **transformada discreta de Fourier** escrita como un cambio de base (capítulos 5 y 6 de *Señales y control*). Resolver el sistema cuesta del orden de N³ operaciones (capítulo 5); la FFT lo hace en N·log N aprovechando la estructura de esta base, cuyos vectores, como los de Clarke, son perpendiculares dos a dos (capítulo 12).

Las funciones continuas también forman un espacio vectorial, pero ninguna lista finita lo genera: tiene **dimensión infinita**, y las series de Fourier y de Taylor (capítulo 18 de *Cálculo*) son coordenadas en bases infinitas. Este libro se queda en dimensión finita.

## Con el ordenador

Un registrador guarda las corrientes de las tres fases de un motor, i_a, i_b e i_c, en ocho instantes. Quieres saber cuántos sensores necesitas de verdad sin mirar el esquema, solo con los datos: es el **rango** de la matriz de datos (8 filas, 3 columnas), el número de columnas independientes, que el capítulo 11 estudia a fondo. Con fracciones exactas y corrientes que suman cero exactamente, la respuesta sería 2. Con las corrientes en coma flotante, primero:

```python
def rango_exacto(filas):
    return len(escalonada(filas)[1])


def fases(instante):
    angulo = 2 * math.pi * 50 * instante
    return [10 * math.cos(angulo - 2 * math.pi * k / 3) for k in range(3)]


datos = [fases(k / 8000) for k in range(8)]
print(rango_exacto(datos))  # => 3
print(max(abs(sum(fila)) for fila in datos) < 1e-14)  # => True
```

¡Rango 3! Las tres corrientes suman cero salvo por menos de 10⁻¹⁴ A, el redondeo de los cosenos, y `Fraction` convierte cada `float` en su valor binario exacto: con esos números exactos, la tercera columna **no** es exactamente menos la suma de las otras dos. La aritmética exacta es la herramienta equivocada para datos que ya traen error. Lo que hace falta es eliminar en coma flotante y llamar «cero» a lo que es pequeño comparado con el tamaño de los datos:

```python
def rango_numerico(filas, tolerancia):
    """Rango con pivoteo parcial: una columna sin pivote mayor que tolerancia·escala no cuenta."""
    m = [list(map(float, fila)) for fila in filas]
    escala = max(abs(x) for fila in m for x in fila)
    rango = 0
    for col in range(len(m[0])):
        mejor = max(range(rango, len(m)), key=lambda i: abs(m[i][col]), default=None)
        if mejor is None or abs(m[mejor][col]) <= tolerancia * escala:
            continue
        m[rango], m[mejor] = m[mejor], m[rango]
        for i in range(rango + 1, len(m)):
            factor = m[i][col] / m[rango][col]
            m[i] = [a - factor * b for a, b in zip(m[i], m[rango])]
        rango += 1
    return rango


print(rango_numerico(datos, 1e-12))  # => 2
```

Con una tolerancia de 10⁻¹² relativa al mayor dato (unas mil veces el épsilon de la máquina, capítulo 3 de *Cómo funciona un ordenador*), el rango es 2. Ahora, el caso real: cada sensor tiene un ruido de 20 mA, y la tercera columna ya no es la suma de las otras dos ni de lejos en el sentido de 10⁻¹².

```python
import random

azar = random.Random(2026)
medidas = [[x + azar.gauss(0, 0.02) for x in fila] for fila in datos]
print([rango_numerico(medidas, tol) for tol in (1e-12, 1e-3, 1e-2)])  # => [3, 3, 2]
```

Con ruido, el rango depende de la tolerancia: con 10⁻³ (10 mA sobre 10 A) sigue saliendo 3, y con 10⁻² (100 mA), 2. La respuesta correcta («2 sensores, más ruido») solo sale si la tolerancia queda por encima del ruido y por debajo de la señal, y eso exige saber cuánto ruido hay. El capítulo 20 lo resuelve con la SVD: en lugar de un sí o un no por columna, dice **cuánto** de cada dirección hay en los datos (aquí, dos direcciones grandes y una del tamaño del ruido), y el 21 lo convierte en el análisis de componentes principales. Es la pregunta que te harás al limpiar un conjunto de datos con columnas redundantes antes de entrenar un modelo.

## Resumen

- Una **combinación lineal** de vectores es una suma de múltiplos de ellos. A·**x** = **b** tiene solución si y solo si **b** es combinación de las columnas de A.
- El **espacio generado** gen(**v**₁, …, **v**ₖ) es el conjunto de todas sus combinaciones, y siempre es un **subespacio**: contiene al **0** y es cerrado para la suma y el producto por números. Las soluciones de A·**x** = **0** también lo son; las de A·**x** = **b** con **b** ≠ **0**, no.
- Unos vectores son **independientes** si la única combinación que da **0** es la de pesos cero. Se comprueba escalonando la matriz que los tiene por columnas: las columnas sin pivote son combinación de las de su izquierda. Más de n vectores de Rⁿ siempre son dependientes.
- Una **base** genera y es independiente; todas las bases de un subespacio tienen el mismo número de vectores, la **dimensión**. En Rⁿ, n vectores independientes son una base, y eso equivale a que la matriz sea invertible.
- Las **coordenadas** en una base P son la solución de P·**c** = **x**. Una transformación con matriz D en la base P tiene matriz A = P·D·P⁻¹ en la canónica: la reflexión respecto de una recta es diagonal en la base adaptada a ella.
- Clarke es un cambio de base en R³; los polinomios de grado ≤ 2 son un espacio de dimensión 3 donde derivar es multiplicar por una matriz y la matriz de Vandermonde pasa de coeficientes a valores; la DFT son las coordenadas de una señal en una base de senoides.
- Con datos en coma flotante, la independencia exacta no sirve: el rango numérico depende de una tolerancia que tiene que separar la señal del ruido. La SVD (capítulo 20) es la forma buena de hacerlo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuáles de estos conjuntos son subespacios de R³? (a) Los vectores con x + y + z = 0. (b) Los vectores con x·y = 0. (c) Los vectores con z = 2x y y = 0. (d) Los vectores con x + y + z = 1. Para los que lo sean, da una base y la dimensión.</summary>

**(a)** Sí: es el conjunto de soluciones de un sistema homogéneo, [1 1 1]·**x** = 0, y esos siempre son subespacios. Despejando x = −y − z, todo vector del conjunto es (−y − z, y, z) = y·(−1, 1, 0) + z·(−1, 0, 1): una base es (−1, 1, 0), (−1, 0, 1), que son independientes (ninguno es múltiplo del otro). Dimensión 2: un plano. Es el plano de las corrientes trifásicas sin neutro de la última sección.

**(b)** No. Contiene a **0** y es cerrado para el producto (si x·y = 0, también (cx)·(cy) = c²·x·y = 0), pero no para la suma: (1, 0, 0) y (0, 1, 0) cumplen x·y = 0 y su suma (1, 1, 0) no. Es la unión de dos planos, como la de los dos ejes del texto.

**(c)** Sí: son las soluciones de dos ecuaciones homogéneas, z − 2x = 0 e y = 0. Todo vector es (x, 0, 2x) = x·(1, 0, 2): una recta, de base (1, 0, 2) y dimensión 1.

**(d)** No: (0, 0, 0) no cumple x + y + z = 1. Es el plano de (a) desplazado, la forma que tienen las soluciones de A·**x** = **b** (capítulo 11).
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba con `escalonada` si (1, 0, 1, 0), (0, 1, 0, 1), (1, 1, 0, 0) y (0, 0, 1, 1) son una base de R⁴. Si no lo son, encuentra la relación entre ellos y di qué dimensión tiene el subespacio que generan.</summary>

```python
forma, pivotes = escalonada(columnas((1, 0, 1, 0), (0, 1, 0, 1), (1, 1, 0, 0), (0, 0, 1, 1)))
print(pivotes)  # => [0, 1, 2]
print([str(x) for x in forma[2]], [str(x) for x in forma[3]])  # => ['0', '0', '-1', '1'] ['0', '0', '0', '0']
```

Tres pivotes, en las columnas 1, 2 y 3: los tres primeros vectores son independientes y el cuarto es combinación de ellos. No son una base de R⁴ (cuatro vectores en R⁴ lo serían solo con cuatro pivotes), y generan un subespacio de dimensión 3.

Para la relación, busca c₁, c₂, c₃ con c₁·(1, 0, 1, 0) + c₂·(0, 1, 0, 1) + c₃·(1, 1, 0, 0) = (0, 0, 1, 1). Las tres primeras filas de la forma escalonada, leídas como ecuaciones para c₁, c₂, c₃ con la cuarta columna como lado derecho, son c₁ + c₃ = 0, c₂ + c₃ = 0 y −c₃ = 1. De abajo arriba: c₃ = −1 y c₁ = c₂ = 1. Compruébalo: (1, 0, 1, 0) + (0, 1, 0, 1) − (1, 1, 0, 0) = (0, 0, 1, 1).

Hay otra forma de verlo: los cuatro vectores cumplen la ecuación x₁ − x₂ − x₃ + x₄ = 0 (1 − 0 − 1 + 0, 0 − 1 − 0 + 1, 1 − 1 − 0 + 0 y 0 − 0 − 1 + 1 dan cero). Es una sola ecuación homogénea en R⁴, y su conjunto de soluciones tiene dimensión 4 − 1 = 3, que es justo la del subespacio generado: los dos son el mismo. El capítulo 11 convierte esta coincidencia en un teorema.
</details>

<details class="ej" markdown="1">
<summary>3. Un filtro digital de media móvil de dos muestras, y[n] = (x[n] + x[n − 1])/2, se aplica a señales periódicas de 4 muestras (x[−1] es x[3]). Escribe su matriz en la base de los impulsos y aplícala a los cuatro vectores de la base de senoides del texto. ¿Qué observas, y qué dice eso de las frecuencias que deja pasar?</summary>

En la base de los impulsos, la columna j es la salida cuando la entrada es el impulso en la muestra j: vale 1/2 en la muestra j y 1/2 en la siguiente (con la vuelta de 3 a 0).

```python
M = [[Fraction(1, 2) * (i == j or i == (j + 1) % 4) for j in range(4)] for i in range(4)]
for nombre, f in (("f0", (1, 1, 1, 1)), ("c1", (1, 0, -1, 0)), ("s1", (0, 1, 0, -1)), ("f2", (1, -1, 1, -1))):
    salida = [fila[0] for fila in producto(M, [[x] for x in f])]
    print(nombre, [str(x) for x in salida])
```

```text
f0 ['1', '1', '1', '1']
c1 ['1/2', '1/2', '-1/2', '-1/2']
s1 ['-1/2', '1/2', '1/2', '-1/2']
f2 ['0', '0', '0', '0']
```

La continua pasa intacta (f₀ → f₀), la frecuencia de Nyquist desaparece (f₂ → **0**) y la frecuencia intermedia sale mezclada: c₁ → (c₁ + s₁)/2 y s₁ → (s₁ − c₁)/2. Esa mezcla de coseno y seno es una senoide de la misma frecuencia, desplazada en el tiempo (media muestra) y con amplitud √2/2 ≈ 0,707: es un **paso bajo**. En coordenadas de la base de senoides, la matriz del filtro es casi diagonal: cada frecuencia se queda en su sitio (o en su pareja coseno-seno), solo cambia de amplitud y de fase.

No es casualidad: todo filtro lineal e invariante en el tiempo trata así las senoides (capítulo 3 de *Señales y control*). Con exponenciales complejas en lugar de la pareja coseno-seno, la matriz se vuelve diagonal del todo y su diagonal es la respuesta en frecuencia: son los autovectores de una matriz circulante (capítulos 15 y 16).
</details>
