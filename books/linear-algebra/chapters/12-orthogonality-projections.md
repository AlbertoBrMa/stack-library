# Ortogonalidad y proyecciones

Mides una corriente trifásica y quieres saber cuánto tiene de 50 Hz, cuánto de 150 Hz y cuánto de 250 Hz. Tienes un vector de búsqueda semántica (capítulo 2) y quieres quitarle la componente que solo dice «este texto es largo». Tienes veinte medidas que deberían estar en una recta y no lo están, y quieres la recta más cercana. Las tres preguntas son la misma: dado un vector y un subespacio, **¿cuál es el punto del subespacio más cercano al vector?** La respuesta es la **proyección ortogonal**, la sombra del vector cuando la luz cae perpendicular al subespacio, y el ingrediente que la hace fácil es la perpendicularidad.

Este capítulo empieza por lo que ya dejó entrever el 11, que los cuatro subespacios de una matriz son perpendiculares dos a dos, y lo usa para proyectar sobre una recta y sobre un subespacio cualquiera. Después verás por qué las **bases ortonormales** son las más cómodas que existen (las coordenadas salen sin resolver ningún sistema y el redondeo no crece) y cómo fabricar una a partir de cualquier base con el método de **Gram-Schmidt**. Ahí aparece el resultado numérico más instructivo del capítulo: dos versiones del mismo algoritmo, idénticas con números exactos, de las que una pierde la ortogonalidad por completo en coma flotante y la otra no. El capítulo 13 usa todo esto para los mínimos cuadrados, y el 14 construye la herramienta que de verdad se usa, la QR de Householder.

## Vectores y subespacios ortogonales

Dos vectores son **ortogonales** (perpendiculares) si su producto escalar es cero: **u**·**v** = 0, que con la fórmula del ángulo del capítulo 2 es cos θ = 0. El teorema de Pitágoras dice entonces que ‖**u** + **v**‖² = ‖**u**‖² + ‖**v**‖², porque ‖**u** + **v**‖² = **u**·**u** + 2·**u**·**v** + **v**·**v** y el término del medio se anula.

**Teorema.** Unos vectores no nulos y ortogonales dos a dos son linealmente independientes.

*Demostración.* Si c₁**v**₁ + … + cₖ**v**ₖ = **0**, multiplica escalarmente los dos lados por **v**ᵢ. Todos los productos **v**ⱼ·**v**ᵢ con j ≠ i son cero, así que queda cᵢ·(**v**ᵢ·**v**ᵢ) = 0, y como **v**ᵢ no es nulo, ‖**v**ᵢ‖² > 0 y cᵢ = 0. Eso para cada i. ∎

La demostración tiene un regalo dentro: si **x** = c₁**v**₁ + … + cₖ**v**ₖ con los **v** ortogonales, el mismo truco da cada coordenada por separado, cᵢ = (**x**·**v**ᵢ)/(**v**ᵢ·**v**ᵢ), sin resolver ningún sistema. Es lo que viste sin explicación en el capítulo 10 con Clarke y con la base de senoides.

Dos subespacios V y W son **ortogonales** si todo vector de V es ortogonal a todo vector de W. El conjunto de **todos** los vectores ortogonales a V es su **complemento ortogonal**, V^⊥ (se lee «V perpendicular»); también es un subespacio (si **x** e **y** son ortogonales a todo V, también lo son **x** + **y** y c·**x**). En R³, el complemento de una recta por el origen es el plano perpendicular a ella, y viceversa.

**Teorema.** El espacio nulo de A es el complemento ortogonal de su espacio fila: N(A) = C(Aᵀ)^⊥. Y el espacio nulo por la izquierda es el complemento del espacio columna: N(Aᵀ) = C(A)^⊥.

*Demostración.* A·**x** = **0** dice, fila a fila, que **x** es ortogonal a cada fila de A, y entonces a toda combinación de filas: **x** está en N(A) si y solo si es ortogonal a todo el espacio fila. La segunda es la primera aplicada a Aᵀ. ∎

Como las dimensiones suman n (capítulo 11), el espacio fila y el espacio nulo se reparten Rⁿ: todo vector **x** se escribe, de una sola forma, como **x** = **x**_fila + **x**_nulo, una parte en cada uno. Y A·**x** = A·**x**_fila, porque A·**x**_nulo = **0**: la matriz solo «ve» la parte de **x** que está en el espacio fila. Esta pareja de teoremas es la que faltaba en el capítulo 11 para cerrar dos cosas: que las condiciones de compatibilidad **y**ᵀ·**b** = 0 **bastan** para que A·**x** = **b** tenga solución (si **b** es ortogonal a todo N(Aᵀ), está en su complemento, que es C(A)), y que las tensiones de rama que suman cero en todas las mallas vienen de unos potenciales.

## Proyectar sobre una recta

Empieza por lo más sencillo: el punto de la recta generada por **a** más cercano a **b**. Ese punto es un múltiplo de **a**, **p** = x̂·**a**, y lo que sobra, el **error** **e** = **b** − **p**, tiene que ser perpendicular a la recta. Si no lo fuera, moviéndote un poco a lo largo de la recta te acercarías a **b**. La condición **a**·(**b** − x̂·**a**) = 0 da

x̂ = (**a**·**b**)/(**a**·**a**)     y     **p** = ((**a**·**b**)/(**a**·**a**))·**a**

Es la proyección que el capítulo 2 obtuvo con el coseno del ángulo. Con **a** = (3, 1) y **b** = (1, 2), **a**·**b** = 5 y **a**·**a** = 10, así que **p** = (1,5; 0,5) y **e** = (−0,5; 1,5), que es perpendicular a **a**: 3·(−0,5) + 1·1,5 = 0.

![Plano con los ejes x e y. El vector a = (3, 1), en azul, y la recta que genera, en gris, que pasa por el origen. El vector b = (1, 2), en negro. Su proyección p = (1,5; 0,5), en amarillo, está sobre la recta. El error e = b − p, en trazo discontinuo, va de la punta de p a la punta de b y forma un ángulo recto con la recta, marcado con un pequeño cuadrado.](figures/12-projection-line.svg "La proyección de b sobre la recta de a: el error e es perpendicular a la recta")

¿Por qué el punto más cercano es el del error perpendicular? Por Pitágoras: si **q** es otro punto de la recta, **b** − **q** = (**b** − **p**) + (**p** − **q**), con el primer sumando perpendicular a la recta y el segundo sobre ella, así que ‖**b** − **q**‖² = ‖**e**‖² + ‖**p** − **q**‖², que es mayor que ‖**e**‖² salvo si **q** = **p**.

La proyección es lineal en **b**, así que es una matriz. Escribiendo **a**·**b** como **a**ᵀ·**b** (una fila por una columna):

**p** = **a**·(**a**ᵀ**b**)/(**a**ᵀ**a**) = P·**b**,   con   P = (**a**·**a**ᵀ)/(**a**ᵀ**a**)

**a**·**a**ᵀ es una columna por una fila: una matriz de n × n, el **producto exterior** del capítulo 4. P tiene rango 1 (todas sus columnas son múltiplos de **a**) y dos propiedades que caracterizan a las proyecciones ortogonales: **P² = P** (proyectar dos veces es proyectar una: la sombra de la sombra es ella misma) y **Pᵀ = P** (es simétrica).

```python
from fractions import Fraction


def escalar(u, v):
    return sum(a * b for a, b in zip(u, v))


def producto(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
            for i in range(len(a))]


def traspuesta(a):
    return [list(col) for col in zip(*a)]


def proyector_recta(a):
    aa = escalar(a, a)
    return [[Fraction(ai * aj, aa) for aj in a] for ai in a]


P = proyector_recta([3, 1])
print([[str(x) for x in fila] for fila in P])  # => [['9/10', '3/10'], ['3/10', '1/10']]
print(producto(P, P) == P, traspuesta(P) == P)  # => True True
print([str(x[0]) for x in producto(P, [[1], [2]])])  # => ['3/2', '1/2']
```

La matriz I − P también es una proyección: la que lleva **b** al error **e**, sobre el complemento ortogonal de la recta. (I − P)² = I − 2P + P² = I − P.

## Proyectar sobre un subespacio

Ahora el subespacio tiene una base de n vectores, **a**₁, …, **a**ₙ, en Rᵐ, puestos como columnas de una matriz A de m × n. El subespacio es C(A), y su punto más cercano a **b** es **p** = A·**x̂** para algún vector de pesos **x̂**. El error **e** = **b** − A·**x̂** tiene que ser perpendicular a todo C(A), es decir, a cada columna de A: **a**ᵢᵀ·(**b** − A·**x̂**) = 0 para cada i. Las n condiciones juntas son Aᵀ·(**b** − A·**x̂**) = **0**, o

AᵀA·**x̂** = Aᵀ**b**

Son las **ecuaciones normales**, las mismas a las que *Cálculo* llegó en el capítulo 22 igualando a cero el gradiente del error cuadrático. Aquí salen sin derivar nada, solo con la perpendicularidad, y dicen algo más: que el error está en N(Aᵀ), el complemento de C(A). La proyección y su matriz son

**p** = A·(AᵀA)⁻¹·Aᵀ·**b**     y     P = A·(AᵀA)⁻¹·Aᵀ

Con una sola columna, AᵀA es el número **a**ᵀ**a** y se recupera la fórmula de la recta.

**Teorema.** AᵀA es invertible si y solo si las columnas de A son independientes.

*Demostración.* Si AᵀA·**x** = **0**, multiplica por **x**ᵀ: **x**ᵀAᵀA·**x** = (A**x**)ᵀ(A**x**) = ‖A**x**‖² = 0, así que A·**x** = **0**. Con columnas independientes, eso obliga a **x** = **0**: AᵀA, que es cuadrada de n × n, tiene espacio nulo {**0**} y es invertible. Al revés, si las columnas son dependientes hay un **x** ≠ **0** con A·**x** = **0**, y entonces AᵀA·**x** = **0**. ∎

Pruébalo con el plano del capítulo 10, generado por (1, 2, 0) y (0, 1, 1), y **b** = (1, 0, 0), que no está en él. Como el plano tiene ecuación 2x − y + z = 0, hay un camino alternativo para comprobar: quitar a **b** su componente sobre la normal **n** = (2, −1, 1), que es justo el error.

```python
def resolver(a, b):
    """A·x = b con eliminación y fracciones (A cuadrada e invertible); capítulo 5."""
    n = len(a)
    m = [[Fraction(x) for x in fila] + [Fraction(bi)] for fila, bi in zip(a, b)]
    for col in range(n):
        piv = next(i for i in range(col, n) if m[i][col] != 0)
        m[col], m[piv] = m[piv], m[col]
        for i in range(col + 1, n):
            f = m[i][col] / m[col][col]
            m[i] = [x - f * y for x, y in zip(m[i], m[col])]
    x = [Fraction(0)] * n
    for i in reversed(range(n)):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


A = [[1, 0], [2, 1], [0, 1]]
b = [1, 0, 0]
ata = producto(traspuesta(A), A)
atb = [escalar(col, b) for col in traspuesta(A)]
x_hat = resolver(ata, atb)
p = [escalar(fila, x_hat) for fila in A]
print([str(v) for v in x_hat], [str(v) for v in p])  # => ['1/3', '-1/3'] ['1/3', '1/3', '-1/3']

n = [2, -1, 1]
por_normal = [bi - Fraction(escalar(b, n), escalar(n, n)) * ni for bi, ni in zip(b, n)]
print(por_normal == p)  # => True
```

**p** = (1/3, 1/3, −1/3), igual por los dos caminos, y **x̂** = (1/3, −1/3) son sus coordenadas en la base del plano: (1/3)·(1, 2, 0) − (1/3)·(0, 1, 1) = (1/3, 1/3, −1/3).

![Dibujo en perspectiva de un plano de R³ que pasa por el origen, sombreado en azul claro y rotulado C(A), con dos vectores azules a₁ y a₂ sobre él que lo generan. Un vector b, en negro, sale del origen y apunta por encima del plano. Su proyección p, en amarillo, está en el plano, justo debajo de b. El error e = b − p, en trazo discontinuo, baja en vertical de la punta de b a la punta de p y forma un ángulo recto con el plano, marcado con un pequeño cuadrado.](figures/12-projection-plane.svg "La proyección sobre un plano: p es el punto del plano más cercano a b, y el error es perpendicular a todo el plano")

La matriz P = A(AᵀA)⁻¹Aᵀ también cumple P² = P y Pᵀ = P (compruébalo con el álgebra: P² = A(AᵀA)⁻¹AᵀA(AᵀA)⁻¹Aᵀ = A(AᵀA)⁻¹Aᵀ). Y su espacio columna es C(A): la sombra siempre cae en el subespacio. Pero para calcular no se usa: AᵀA cuesta del orden de m·n² operaciones, P es una matriz de m × m que puede ser enorme (con m = 10.000 medidas, cien millones de números), y el capítulo 13 enseñará que formar AᵀA tiene además un problema serio de redondeo.

## Bases ortonormales

Todo lo anterior se simplifica si las columnas son **ortonormales**: ortogonales dos a dos y de longitud 1. Una matriz Q de m × n con columnas ortonormales cumple

QᵀQ = I

porque el elemento (i, j) de QᵀQ es **q**ᵢ·**q**ⱼ, que vale 1 si i = j y 0 si no. Con esa matriz, las ecuaciones normales se vuelven triviales, QᵀQ·**x̂** = Qᵀ**b**, es decir, **x̂** = Qᵀ**b**: cada coordenada es un producto escalar, **q**ᵢ·**b**. Y la proyección es P = QQᵀ, sin ninguna inversa.

Si Q es **cuadrada**, se llama **matriz ortogonal** (el nombre es histórico; «ortonormal» sería más preciso), y QᵀQ = I dice que **Q⁻¹ = Qᵀ**: invertirla cuesta lo que trasponerla. Además, conserva longitudes y ángulos:

‖Q**x**‖² = (Q**x**)ᵀ(Q**x**) = **x**ᵀQᵀQ**x** = **x**ᵀ**x** = ‖**x**‖²

y con la misma cuenta (Q**x**)·(Q**y**) = **x**·**y**. Los giros y las reflexiones del capítulo 3 son matrices ortogonales, y con dos dimensiones no hay más. La consecuencia numérica es la que importa en este libro: una matriz ortogonal tiene número de condición κ(Q) = 1 (capítulo 8), así que multiplicar por ella **no amplifica** los errores de redondeo. Es la razón de que los algoritmos buenos (la QR del capítulo 14, la SVD del 20, el algoritmo QR de autovalores del 17) estén hechos de matrices ortogonales.

La transformada de Clarke con el convenio de **potencia invariante** (capítulo 23 de *Máquinas eléctricas y accionamientos*) es una matriz ortogonal: la base del capítulo 10 normalizada, con el factor √(2/3) delante y la fila homopolar dividida por √2. Que conserve longitudes es lo que hace que la potencia se calcule igual en fases que en ejes, sin el 3/2:

```python
import math

S3 = math.sqrt(3)
K = [[math.sqrt(2 / 3) * x for x in fila]
     for fila in ([1, -1 / 2, -1 / 2], [0, S3 / 2, -S3 / 2], [1 / math.sqrt(2)] * 3)]
kkt = producto(K, traspuesta(K))
print(all(abs(kkt[i][j] - (i == j)) < 1e-15 for i in range(3) for j in range(3)))  # => True

fases = lambda amp, th: [amp * math.cos(th - 2 * math.pi * k / 3) for k in range(3)]
v, i = fases(10.0, 0.6 + math.radians(30)), fases(2.0, math.radians(30))
v_ab, i_ab = [escalar(f, v) for f in K], [escalar(f, i) for f in K]
print(round(escalar(v, i), 4), round(escalar(v_ab, i_ab), 4))  # => 24.7601 24.7601
```

La potencia en ejes es el producto escalar de los vectores transformados, y sale igual porque Q conserva productos escalares. Con el convenio de amplitud invariante (el 2/3), la matriz no es ortogonal y hace falta el 3/2 que *Máquinas eléctricas y accionamientos* explica.

## Gram-Schmidt

Si las bases ortonormales son tan cómodas, ¿cómo se consigue una a partir de una base cualquiera **a**₁, …, **a**ₙ? La idea de Gram-Schmidt es ir uno a uno: a cada vector le quitas sus componentes sobre los **q** que ya tienes (sus proyecciones sobre ellos), y lo que queda, que es perpendicular a todos, lo normalizas.

1. **q**₁ = **a**₁/‖**a**₁‖.
2. **v**₂ = **a**₂ − (**q**₁·**a**₂)·**q**₁, y **q**₂ = **v**₂/‖**v**₂‖.
3. **v**₃ = **a**₃ − (**q**₁·**a**₃)·**q**₁ − (**q**₂·**a**₃)·**q**₂, y **q**₃ = **v**₃/‖**v**₃‖.

Y así sucesivamente. Cada **v**ⱼ es **a**ⱼ menos su proyección sobre gen(**q**₁, …, **q**ⱼ₋₁), así que es perpendicular a ese subespacio; y no es cero porque los **a** son independientes (si lo fuera, **a**ⱼ sería combinación de los anteriores).

Despejando **a**ⱼ de cada paso aparece una factorización. **a**ⱼ = (**q**₁·**a**ⱼ)**q**₁ + … + (**q**ⱼ₋₁·**a**ⱼ)**q**ⱼ₋₁ + ‖**v**ⱼ‖·**q**ⱼ: cada **a**ⱼ es combinación de los **q** hasta el j-ésimo. En forma de matriz,

A = Q·R

con Q de columnas ortonormales y R **triangular superior**, con rᵢⱼ = **q**ᵢ·**a**ⱼ por encima de la diagonal y rⱼⱼ = ‖**v**ⱼ‖ > 0 en ella. Es la **factorización QR**, el equivalente ortogonal de la LU del capítulo 6.

```python
def norma(v):
    return math.sqrt(escalar(v, v))


def gram_schmidt(columnas, modificado=False):
    """Q (lista de columnas ortonormales) y R (triangular superior) con A = Q·R."""
    n = len(columnas)
    q, r = [], [[0.0] * n for _ in range(n)]
    for j, a in enumerate(columnas):
        v = list(a)
        for i, qi in enumerate(q):
            r[i][j] = escalar(qi, v if modificado else a)
            v = [vk - r[i][j] * qk for vk, qk in zip(v, qi)]
        r[j][j] = norma(v)
        q.append([vk / r[j][j] for vk in v])
    return q, r


Q, R = gram_schmidt([[1.0, 1.0, 0.0], [1.0, 0.0, 1.0], [0.0, 1.0, 1.0]])
print([[round(x, 4) + 0.0 for x in qi] for qi in Q])
print([[round(x, 4) + 0.0 for x in fila] for fila in R])
```

```text
[[0.7071, 0.7071, 0.0], [0.4082, -0.4082, 0.8165], [-0.5774, 0.5774, 0.5774]]
[[1.4142, 0.7071, 0.7071], [0.0, 1.2247, 0.4082], [0.0, 0.0, 1.1547]]
```

Los números son √2/2, 1/√6, 2/√6, 1/√3 y compañía: **q**₁ es (1, 1, 0) normalizado, **q**₂ es (1, −1, 2)/√6 y **q**₃ es (−1, 1, 1)/√3. R tiene ceros debajo de la diagonal, como debía.

El coste se cuenta como en el capítulo 5. Para la columna j hay j − 1 productos escalares de m términos y j − 1 restas de vectores de m componentes, unas 4m·(j − 1) operaciones; sumando de j = 1 a n, unas **2m·n²**. Con A cuadrada, 2n³, el triple que la LU (2n³/3): la ortogonalidad no sale gratis.

## Clásico frente a modificado

La función tiene un parámetro `modificado`, y la diferencia está en una sola línea: el coeficiente rᵢⱼ se calcula con el vector original **a**ⱼ (Gram-Schmidt **clásico**, la fórmula de la sección anterior) o con el **v** que ya lleva restadas las proyecciones anteriores (Gram-Schmidt **modificado**). Con números exactos dan lo mismo, porque **q**ᵢ·**v** = **q**ᵢ·**a**ⱼ cuando lo que se ha restado de **a**ⱼ es perpendicular a **q**ᵢ. En coma flotante, no.

El ejemplo clásico es la matriz de Läuchli: tres columnas casi iguales, (1, ε, 0, 0), (1, 0, ε, 0) y (1, 0, 0, ε), con ε = 10⁻⁸. Su número de condición es del orden de 10⁸, alto pero no absurdo. Lo que rompe al clásico es que ε² = 10⁻¹⁶ queda por debajo del épsilon de la máquina (capítulo 3 de *Cómo funciona un ordenador*), así que 1 + ε² se redondea a 1:

```python
def perdida(q):
    """Lo lejos que está QᵀQ de la identidad: el mayor elemento de QᵀQ − I, en valor absoluto."""
    return max(abs(escalar(qi, qj) - (i == j)) for i, qi in enumerate(q) for j, qj in enumerate(q))


eps = 1e-8
lauchli = [[1.0, eps, 0.0, 0.0], [1.0, 0.0, eps, 0.0], [1.0, 0.0, 0.0, eps]]
q_cl, _ = gram_schmidt(lauchli)
q_mod, _ = gram_schmidt(lauchli, modificado=True)
print(round(escalar(q_cl[1], q_cl[2]), 6))  # => 0.5
print(abs(escalar(q_mod[1], q_mod[2])) < 1e-15)  # => True
```

El clásico devuelve **q**₂ y **q**₃ con producto escalar 0,5: forman 60°, no 90°. La cuenta a mano lo explica. **q**₁ sale (1, ε, 0, 0), y **q**₂ = (0, −1, 1, 0)/√2, bien. Para **q**₃, el clásico calcula **q**₂·**a**₃ con el **a**₃ original, que es exactamente 0 (los dos vectores no comparten ninguna componente no nula), así que no resta nada en la dirección de **q**₂, y **v**₃ = (0, −ε, 0, ε) sale paralelo a (0, −1, 0, 1), que forma 60° con **q**₂. El modificado calcula **q**₂·**v**, con el **v** al que ya se le restó **q**₁, que es ε/√2 y no cero, y corrige esa dirección. El error del primer paso, que con números exactos no existiría, el modificado lo ve y lo quita; el clásico, no.

Con una familia de matrices cada vez peor condicionadas se mide la tendencia. La matriz de **Hilbert**, con elementos 1/(i + j − 1), es el ejemplo de siempre (capítulo 8): su número de condición crece como 10^(1,5·n) más o menos.

```python
def hilbert(n):
    return [[1 / (i + j + 1) for i in range(n)] for j in range(n)]


for n in (4, 6, 8, 10):
    clasico = perdida(gram_schmidt(hilbert(n))[0])
    modif = perdida(gram_schmidt(hilbert(n), modificado=True)[0])
    print(n, f"{clasico:.0e}", f"{modif:.0e}")
```

```text
4 4e-11 3e-13
6 5e-08 2e-10
8 1e+00 4e-07
10 1e+00 8e-05
```

Con números de condición de unos 1,6·10⁴, 1,5·10⁷, 1,5·10¹⁰ y 1,6·10¹³ (en norma 2), la pérdida de ortogonalidad del modificado crece como κ·ε (10⁻¹⁶ por κ, con un factor pequeño delante), y la del clásico, más deprisa: hacia κ²·ε. Con n = 8, el clásico ya ha perdido la ortogonalidad por completo (un 1 en QᵀQ − I significa que dos columnas de Q son prácticamente la misma), mientras que el modificado aún da columnas perpendiculares hasta la séptima cifra. Es la primera vez en el libro que dos algoritmos **matemáticamente idénticos** se comportan de forma distinta: la estabilidad (capítulo 8) es una propiedad del algoritmo, no del problema.

¿Y el modificado basta? No del todo: su pérdida sigue creciendo con κ, y con n = 12 ya es de 0,1. Hay dos remedios. Uno es **reortogonalizar**: pasar Gram-Schmidt dos veces por cada vector (se suele resumir en que «dos veces es suficiente»), que deja la pérdida al nivel de ε a cambio de duplicar el coste. El otro es cambiar de método: las reflexiones de **Householder** del capítulo 14 construyen Q como un producto de matrices ortogonales exactas y la dejan ortogonal hasta el redondeo, sea cual sea κ. Es lo que usa LAPACK (capítulo 24).

## Con el ordenador

Un analizador de red registra una corriente durante un periodo exacto de 50 Hz, con 32 muestras, y quieres sus armónicos y su **distorsión armónica total** (THD). Las señales muestreadas son vectores de R³² (capítulo 10), y las senoides de un número entero de ciclos por ventana, cos(kθₙ) y sin(kθₙ) con θₙ = 2πn/32, son **ortogonales** entre sí: es la misma propiedad de la base de cuatro senoides del capítulo 10, que se demuestra sumando progresiones geométricas de exponenciales complejas (el capítulo 4 de *Señales y control* lo hace con señales continuas y fórmulas trigonométricas). Además, cada una tiene ‖**v**‖² = 16, la mitad del número de muestras. Así que cada armónico es una proyección, y su amplitud es un producto escalar dividido por 16:

```python
N = 32
theta = [2 * math.pi * n / N for n in range(N)]
corriente = [10 * math.cos(t) + 2 * math.cos(3 * t + 0.5) + 0.5 * math.sin(5 * t) for t in theta]


def armonico(x, k):
    """Amplitud y fase del armónico k: coordenadas de x sobre cos(kθ) y sin(kθ)."""
    c = escalar(x, [math.cos(k * t) for t in theta]) / (N / 2)
    s = escalar(x, [math.sin(k * t) for t in theta]) / (N / 2)
    return math.hypot(c, s), math.atan2(-s, c)


amplitudes = {k: armonico(corriente, k)[0] for k in range(1, 8)}
print({k: round(a, 6) + 0.0 for k, a in amplitudes.items()})
print(round(armonico(corriente, 3)[1], 6))  # => 0.5
thd = math.sqrt(sum(a * a for k, a in amplitudes.items() if k > 1)) / amplitudes[1]
print(round(100 * thd, 2))  # => 20.62
```

```text
{1: 10.0, 2: 0.0, 3: 2.0, 4: 0.0, 5: 0.5, 6: 0.0, 7: 0.0}
```

Salen las amplitudes exactas con que se generó la señal (10 A de fundamental, 2 A de tercer armónico con su fase de 0,5 rad, 0,5 A de quinto) y una THD del 20,62 %, √(2² + 0,5²)/10. Cada armónico ha costado dos productos escalares de 32 términos, sin resolver ningún sistema: con la base ortogonal, las 32 coordenadas cuestan N² = 1024 multiplicaciones, frente a las ≈ 2N³/3 ≈ 22.000 de resolver el sistema con eliminación. Y la FFT baja a N·log₂ N, unas 160 (capítulo 6 de *Señales y control*).

La ortogonalidad exige que la ventana tenga un número **entero** de periodos. Si la red está a 50,2 Hz y la ventana sigue siendo de 20 ms, las senoides de la señal ya no son ortogonales a las de la base, cada armónico se «derrama» sobre los vecinos y la THD medida sale con error (es la fuga espectral del capítulo 5 de *Señales y control*). Por eso los analizadores de red sincronizan la ventana con la frecuencia que miden. (Los armónicos y sus límites, desde el lado de la red, están en el capítulo 26 de *Sistemas eléctricos de potencia*.)

## Resumen

- Dos vectores son **ortogonales** si su producto escalar es cero; unos vectores no nulos ortogonales dos a dos son independientes, y sus coordenadas salen con productos escalares: cᵢ = (**x**·**v**ᵢ)/(**v**ᵢ·**v**ᵢ).
- El **complemento ortogonal** V^⊥ es todo lo perpendicular a V. N(A) = C(Aᵀ)^⊥ y N(Aᵀ) = C(A)^⊥: los cuatro subespacios del capítulo 11 se reparten Rⁿ y Rᵐ en parejas perpendiculares.
- La **proyección** de **b** sobre C(A) es el punto más cercano a **b**; el error es perpendicular al subespacio y eso da las **ecuaciones normales** AᵀA·**x̂** = Aᵀ**b**. AᵀA es invertible si y solo si las columnas de A son independientes. La matriz de proyección P = A(AᵀA)⁻¹Aᵀ cumple P² = P y Pᵀ = P.
- Con columnas **ortonormales**, QᵀQ = I, **x̂** = Qᵀ**b** y P = QQᵀ. Una matriz **ortogonal** (cuadrada) cumple Q⁻¹ = Qᵀ, conserva longitudes y ángulos y tiene κ = 1: no amplifica el redondeo. Clarke con potencia invariante es una de ellas.
- **Gram-Schmidt** fabrica una base ortonormal restando proyecciones, y da la factorización **A = QR** con R triangular superior. Cuesta unas 2mn² operaciones.
- El **clásico** y el **modificado** son iguales en aritmética exacta; en coma flotante, el clásico pierde la ortogonalidad hacia κ²·ε y el modificado como κ·ε. Para ortogonalidad al nivel de ε hace falta reortogonalizar o usar Householder (capítulo 14).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. P es la matriz de proyección sobre un subespacio de dimensión k de Rⁿ. ¿Cuál es su rango? ¿Qué vectores cumplen P·x = x, y cuáles P·x = 0? ¿Puede una proyección ortogonal ser invertible?</summary>

El espacio columna de P es el subespacio sobre el que proyecta (todo P·**x** cae en él, y todo vector del subespacio es la proyección de sí mismo), así que el rango es **k**.

P·**x** = **x** para los vectores del propio subespacio: ya están en él, su sombra son ellos mismos. P·**x** = **0** para los vectores del complemento ortogonal: son perpendiculares a todo el subespacio y su sombra es el origen. Las dimensiones cuadran con el capítulo 11: el espacio nulo de P tiene dimensión n − k, y es el complemento.

Solo puede ser invertible si su espacio nulo es {**0**}, es decir, si k = n: el subespacio es todo Rⁿ y P = I. Cualquier otra proyección pierde información (la componente perpendicular) y no se puede deshacer: dos vectores que se diferencian en algo perpendicular al subespacio tienen la misma sombra. Esto también sale de P² = P: si P tuviera inversa, multiplicando por P⁻¹ quedaría P = I.
</details>

<details class="ej" markdown="1">
<summary>2. Aplica gram_schmidt a las columnas (1, 1, 1, 1), (1, 2, 3, 4) y (1, 4, 9, 16) (los valores de 1, t y t² en t = 1, 2, 3, 4). Comprueba que QᵀQ = I y que Q·R reconstruye A. ¿Qué tienen que ver las columnas de Q con los polinomios?</summary>

```python
cols = [[1.0, 1.0, 1.0, 1.0], [1.0, 2.0, 3.0, 4.0], [1.0, 4.0, 9.0, 16.0]]
Q, R = gram_schmidt(cols)
print(perdida(Q) < 1e-15)  # => True
reconstruida = [[sum(Q[k][i] * R[k][j] for k in range(3)) for j in range(3)] for i in range(4)]
print(all(abs(reconstruida[i][j] - cols[j][i]) < 1e-14 for i in range(4) for j in range(3)))  # => True
print([round(x * 2, 6) + 0.0 for x in Q[1]], [round(x * 2, 6) + 0.0 for x in Q[2]])
```

```text
[-1.341641, -0.447214, 0.447214, 1.341641] [1.0, -1.0, -1.0, 1.0]
```

Las comprobaciones pasan: con tres columnas bien separadas, el clásico no tiene problemas. Las columnas de Q (multiplicadas por 2 en la salida para que se lean mejor) son los valores en t = 1, 2, 3, 4 de tres polinomios: una constante, uno de primer grado centrado en t = 2,5 (proporcional a t − 2,5) y uno de segundo grado simétrico respecto de 2,5 (proporcional a (t − 2,5)² − 1,25, que vale 1, −1, −1, 1). Gram-Schmidt sobre 1, t, t² ha fabricado **polinomios ortogonales** en esos cuatro puntos: cada uno es perpendicular a todos los de menor grado. Ajustar un polinomio con esta base, en lugar de con 1, t, t², da los mismos resultados con un sistema mucho mejor condicionado; el capítulo 13 lo comprobará con la Pt100.
</details>

<details class="ej" markdown="1">
<summary>3. En un buscador semántico, los vectores de los documentos tienen todos una componente grande en la misma dirección u (un «sesgo común» que comparten casi todos los textos), y eso hace que la similitud coseno entre documentos que no tienen nada que ver salga alta. Escribe una función que quite a un vector su componente sobre u y comprueba el efecto con a = (5, 1, 0), b = (5, 0, 1) y u = (1, 0, 0).</summary>

Quitar la componente sobre **u** es multiplicar por I − P, con P la proyección sobre la recta de **u**: **v** − ((**v**·**u**)/(**u**·**u**))·**u**. Lo que queda está en el complemento ortogonal de **u**.

```python
def sin_componente(v, u):
    k = escalar(v, u) / escalar(u, u)
    return [vi - k * ui for vi, ui in zip(v, u)]


def coseno(u, v):
    return escalar(u, v) / (norma(u) * norma(v))


a, b, u = [5.0, 1.0, 0.0], [5.0, 0.0, 1.0], [1.0, 0.0, 0.0]
print(round(coseno(a, b), 4))  # => 0.9615
print(round(coseno(sin_componente(a, u), sin_componente(b, u)), 4) + 0.0)  # => 0.0
```

Antes, la similitud coseno es 0,96: los dos documentos parecen casi iguales, pero solo porque comparten la componente común. Después de quitarla, la similitud es 0: lo que distingue a cada uno (la segunda y la tercera componente) no tiene nada en común. Es lo que hacen algunas técnicas de postprocesado de *embeddings* (restar la media y quitar las primeras direcciones principales, capítulo 21) y las técnicas de eliminación de sesgos que proyectan los vectores sobre el complemento de una dirección indeseada. Dos avisos: la dirección **u** hay que estimarla de los datos (y se estima mal con pocos datos), y quitarla también borra la información legítima que tuviera esa dirección.
</details>
