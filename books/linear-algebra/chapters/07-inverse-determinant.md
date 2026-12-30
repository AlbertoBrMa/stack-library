# La inversa y el determinante

En los libros de texto, la solución de A·**x** = **b** se escribe **x** = A⁻¹·**b**, y la pregunta de si un sistema tiene solución única se contesta con «si det(A) ≠ 0». Las dos fórmulas son correctas y las dos son malas guías para calcular: casi ningún programa serio calcula una inversa para resolver un sistema, y nadie decide si una matriz es casi singular mirando su determinante. Aun así, la inversa y el determinante son dos de los conceptos más útiles del álgebra lineal, porque dicen cosas que la eliminación no dice a simple vista: qué tensión aparece en un nodo cuando inyectas corriente en otro, o cuánto estira o aplasta una transformación el espacio.

En este capítulo vas a ver cuándo existe la inversa y cómo se calcula (Gauss-Jordan), qué significa en el puente de referencia, por qué cuesta más y da peores resultados que la LU (con las operaciones contadas y el error medido), qué es el determinante como área y volumen con signo, sus propiedades, cómo se calcula de verdad y por qué la regla de Cramer y el desarrollo por cofactores, que funcionan de maravilla con 2 × 2, son inservibles con 20 × 20.

## Cuándo existe la inversa

**Definición**: una matriz cuadrada A es **invertible** si existe una matriz B con A·B = I y B·A = I. Esa B, si existe, es única (si B y B′ lo cumplen, B = B·I = B·(A·B′) = (B·A)·B′ = B′) y se escribe A⁻¹.

La definición pide las dos igualdades, pero para matrices cuadradas basta con una: si A·B = I, también B·A = I. La razón pasa por la eliminación. A·B = I dice que el sistema A·**x** = **b** tiene solución para todo **b** (la solución es B·**b**), y eso solo ocurre si la eliminación encuentra n pivotes; con n pivotes, A se reduce a la identidad por operaciones de fila, cada una de las cuales es multiplicar por una matriz elemental invertible (capítulo 6), así que Eₖ·…·E₁·A = I, y E = Eₖ·…·E₁ cumple E·A = I. Entonces B = (E·A)·B = E·(A·B) = E, y B·A = I. (El capítulo 11 lo cuenta con el lenguaje del rango; aquí basta la idea.)

**Teorema**: para una matriz cuadrada A de n × n, son equivalentes:

1. A es invertible.
2. A·**x** = **b** tiene solución única para todo **b**.
3. A·**x** = **0** solo tiene la solución **x** = **0**.
4. La eliminación con pivoteo encuentra n pivotes no nulos.

Es una lista de cosas que ya has visto por separado: el nodo flotante del capítulo 5 fallaba en las cuatro a la vez (hay un **x** ≠ **0**, subir los dos nodos lo mismo, con G·**x** = **0**, y la eliminación se queda sin pivote). Las matrices no cuadradas no tienen inversa en este sentido: una de 3 × 2 puede tener una «inversa por la izquierda», pero ninguna B con A·B = I de 3 × 3 (lo verás con los mínimos cuadrados en el capítulo 13 y la pseudoinversa en el 20).

## Gauss-Jordan

Calcular A⁻¹ es resolver n sistemas a la vez: la columna j de A⁻¹ es la solución de A·**x** = **e**ⱼ, donde **e**ⱼ es la columna j de la identidad. El método de **Gauss-Jordan** los resuelve juntos: escribe la matriz ampliada [A | I] y hace operaciones de fila hasta que la mitad izquierda sea I. Lo que queda a la derecha es A⁻¹, porque las mismas operaciones, aplicadas a A, dan E·A = I, y aplicadas a I, dan E·I = E = A⁻¹.

La diferencia con la eliminación del capítulo 5 es que Gauss-Jordan hace ceros **por encima** del pivote también, y divide cada fila por su pivote para dejar unos en la diagonal. No hay sustitución hacia atrás: al final, cada fila ya dice cuánto vale una incógnita.

```python
from fractions import Fraction


def gauss_jordan(A):
    """Inversa por Gauss-Jordan con pivoteo parcial sobre [A | I]; cuenta las operaciones."""
    n = len(A)
    M = [list(fila) + [type(fila[0])(int(i == j)) for j in range(n)] for i, fila in enumerate(A)]
    ops = 0
    for k in range(n):
        p = max(range(k, n), key=lambda r: abs(M[r][k]))
        if M[p][k] == 0:
            raise ValueError("matriz singular")
        M[k], M[p] = M[p], M[k]
        pivote = M[k][k]
        M[k] = [x / pivote for x in M[k]]
        ops += 2 * n
        for r in range(n):
            if r != k:
                m = M[r][k]
                M[r] = [x - m * y for x, y in zip(M[r], M[k])]
                ops += 2 * 2 * n
    return [fila[n:] for fila in M], ops


def ms(ohmios):
    return Fraction(1000, ohmios)


G = [[ms(100) + ms(1000) + ms(2200), -ms(1000), -ms(2200)],
     [-ms(1000), ms(1000) + ms(2200) + ms(4700), -ms(4700)],
     [-ms(2200), -ms(4700), ms(2200) + ms(1000) + ms(4700)]]
R, _ = gauss_jordan(G)
for fila in R:
    print([round(float(x), 4) for x in fila])
print([round(float(R[i][0] * 90), 4) for i in range(3)])  # => [8.4522, 5.4522, 3.0]
```

```text
[0.0939, 0.0606, 0.0333]
[0.0606, 0.6488, 0.0993]
[0.0333, 0.0993, 0.6215]
```

(Contar 2n operaciones por fila completa, aunque la mitad sean con ceros, es lo que hace este código; una versión más fina se salta los ceros de la mitad derecha.)

G está en milisiemens, así que G⁻¹ sale en kiloohmios, y tiene un significado físico preciso: **la entrada (i, j) de G⁻¹ es la tensión que aparece en el nodo i cuando se inyecta 1 mA en el nodo j**, con la pila apagada (cortocircuitada a través de su resistencia interna). Es la **matriz de resistencias** del circuito, la Zbus del capítulo 4 de *Sistemas eléctricos de potencia* en versión de continua. Se leen tres cosas:

- **La diagonal es la resistencia de Thévenin** vista desde cada nodo: desde t, 93,9 Ω (los 100 Ω de la pila en paralelo con todo lo demás); desde a, 648,8 Ω; desde b, 621,5 Ω.
- **Es simétrica**: inyectar en a y medir en b da lo mismo que inyectar en b y medir en a. Es el **teorema de reciprocidad** de las redes pasivas, y aquí sale gratis: la inversa de una matriz simétrica es simétrica (transpón A·A⁻¹ = I).
- **La primera columna por 90 mA es la solución**: la pila inyecta 90 mA en t, y G⁻¹·**i** solo usa la primera columna. La última línea del código lo comprueba.

## Por qué casi nunca se calcula

Que **x** = A⁻¹·**b** sea una fórmula correcta no la convierte en un buen algoritmo. Hay tres razones para no seguirla, y se pueden medir las tres.

### Cuesta más

Gauss-Jordan, tal como está escrito, hace en cada uno de los n pasos 2n operaciones para normalizar la fila del pivote y 4n en cada una de las otras n − 1 filas: n·(2n + 4n·(n − 1)) = 4n³ − 2n². Una versión que no opera con los ceros conocidos de la mitad derecha baja a unas 2n³, y calcular la inversa con la LU (factorizar y resolver n veces) sale por lo mismo: 2n³/3 + n·2n², con un poco de cuidado con los ceros de los **e**ⱼ, también unas 2n³. En cualquier caso, **tres veces lo que cuesta factorizar** (2n³/3), y luego multiplicar A⁻¹·**b** cuesta 2n², lo mismo que las dos sustituciones de la LU:

```python
for n in (3, 10, 100):
    print(n, 4 * n**3 - 2 * n**2, round((4 * n**3 - 2 * n**2) / (2 * n**3 / 3), 2))
print(gauss_jordan(G)[1] == 4 * 27 - 2 * 9)  # => True
```

```text
3 90 5.0
10 3800 5.7
100 3980000 5.97
```

Esta implementación de Gauss-Jordan hace casi seis veces el trabajo de la LU; la mejor posible, tres. Si solo quieres resolver sistemas, no hay ninguna situación en la que compense: incluso con muchos lados derechos, la LU guardada (capítulo 6) da cada solución por 2n², como la inversa, sin haber pagado el triple al principio.

### Es peor numéricamente

La segunda razón es más sutil y más importante. Toma un sistema difícil, el de la **matriz de Hilbert** de 10 × 10 (hᵢⱼ = 1/(i + j − 1)), que el capítulo 8 estudia a fondo; basta saber que es una matriz famosa por lo mal que se lleva con la coma flotante. Fabrica un **b** para que la solución exacta sea **x** = (1, 1, …, 1), resuelve con la LU y con la inversa, y mide dos cosas: el **error** (cuánto se aparta x̂ de la solución) y el **residuo** **b** − A·x̂ (cuánto falla x̂ al sustituirla en las ecuaciones), este calculado exactamente con fracciones.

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


def por_vector(A, x):
    resultado = []
    for fila in A:
        s = 0.0
        for a, v in zip(fila, x):
            s += a * v
        resultado.append(s)
    return resultado


n = 10
H = [[Fraction(1, i + j + 1) for j in range(n)] for i in range(n)]
b_exacto = [sum(fila) for fila in H]                  # A·(1, …, 1)
Hf = [[float(h) for h in fila] for fila in H]
bf = [float(v) for v in b_exacto]

F, perm = lu_pivoteo(Hf)
x_lu = resolver_lu(F, perm, bf)
columnas = [resolver_lu(F, perm, [float(i == j) for i in range(n)]) for j in range(n)]
H_inv = [[columnas[j][i] for j in range(n)] for i in range(n)]
x_inv = por_vector(H_inv, bf)


def error(x):
    return max(abs(v - 1) for v in x)


def residuo(x):
    return float(max(abs(bi - sum(h * Fraction(v) for h, v in zip(fila, x)))
                     for fila, bi in zip(H, b_exacto)))


print(f"LU:      error {error(x_lu):.0e}, residuo {residuo(x_lu):.0e}")  # => LU:      error 6e-04, residuo 3e-16
print(f"inversa: error {error(x_inv):.0e}, residuo {residuo(x_inv):.0e}")  # => inversa: error 1e-02, residuo 9e-05
```

Las dos soluciones tienen error (la matriz de Hilbert es así, y el capítulo 8 explica por qué ninguna solución en `float` puede ser mucho mejor), pero son errores de naturaleza distinta:

- La de la LU tiene un residuo de 3·10⁻¹⁶: **cumple las ecuaciones** hasta el último bit. Es la solución exacta de un sistema que se diferencia del tuyo en el redondeo de sus datos. Más no se puede pedir.
- La de la inversa tiene un residuo de 9·10⁻⁵, **3·10¹¹ veces mayor**, y un error unas 25 veces mayor. Al calcular A⁻¹ se comete un error relativo pequeño en cada entrada, pero al multiplicar por **b** esos errores se combinan sin la estructura que los cancelaría, y el resultado ya no es la solución de ningún sistema cercano.

El capítulo 8 pone nombre a esta diferencia (error hacia delante y hacia atrás) y dice cuándo importa. La moraleja práctica: **resolver es más preciso que invertir y multiplicar**, además de más barato.

### Destruye la dispersión

La tercera razón la viste en el capítulo 5: la matriz del DAC R-2R es tridiagonal, 22 números distintos de cero de 64 en el caso de 8 bits. Su inversa:

```python
def dac_r2r(bits=8, r=10.0):
    """Matriz nodal del DAC R-2R en mS, con R en kΩ (sin las fuentes, que van al lado derecho)."""
    g, g2 = 1 / r, 1 / (2 * r)
    A = [[0.0] * bits for _ in range(bits)]
    for k in range(bits):
        A[k][k] += g2 + (g2 if k == 0 else 0.0)
        if k + 1 < bits:
            A[k][k] += g
            A[k + 1][k + 1] += g
            A[k][k + 1] -= g
            A[k + 1][k] -= g
    return A


A = dac_r2r()
A_inv, _ = gauss_jordan(A)
no_nulos = lambda M: sum(1 for fila in M for x in fila if abs(x) > 1e-12)
print(no_nulos(A), no_nulos(A_inv))  # => 22 64
```

La inversa es **llena**: inyectar corriente en cualquier nodo de la escalera sube la tensión de todos los demás, así que todas las entradas de la matriz de resistencias son positivas. Con una red eléctrica de 10.000 nudos, la Ybus tiene unos 50.000 números y su inversa 10⁸ (el capítulo 4 de *Sistemas eléctricos de potencia* echa las cuentas de memoria), mientras que una LU dispersa bien ordenada tiene unos pocos más que la propia matriz (capítulo 9). Calcular la inversa de una matriz dispersa grande no es lento: es imposible.

¿Cuándo sí se calcula una inversa? Cuando sus entradas son lo que te interesa: la matriz de resistencias de un circuito pequeño, la matriz de covarianza de los parámetros de un ajuste (capítulo 13) o la inversa de una matriz de 2 × 2 o 3 × 3 de un cambio de coordenadas. Incluso entonces, se calcula con la LU, columna a columna, y a menudo solo las columnas o la diagonal que hacen falta.

## El determinante como área con signo

El determinante de una matriz de 2 × 2 es

det [[a, b], [c, d]] = a·d − b·c

y tiene una interpretación que vale más que la fórmula. Las columnas de A, (a, c) y (b, d), son las imágenes de los vectores **e**₁ = (1, 0) y **e**₂ = (0, 1) (capítulo 3). El cuadrado unidad, de lados **e**₁ y **e**₂, se transforma en el paralelogramo de lados (a, c) y (b, d), y **el área de ese paralelogramo es |a·d − b·c|**. Como la transformación es lineal, cualquier figura se estira en la misma proporción (se puede rellenar con cuadraditos, y cada uno se convierte en un paralelogramo del mismo área), así que **det(A) es el factor por el que A multiplica las áreas**.

![Dos planos con ejes x e y, uno al lado del otro. A la izquierda, la matriz A = [[2, 1], [0,5, 1,5]]: el cuadrado unidad, discontinuo, se transforma en un paralelogramo azul de vértices (0, 0), (2, 0,5), (3, 2) y (1, 1,5), con las flechas A·e₁ = (2, 0,5) y A·e₂ = (1, 1,5); su área es det(A) = 2·1,5 − 1·0,5 = 2,5. A la derecha, la matriz B = [[1, 2], [1, 0,5]], cuyas columnas están en el orden contrario de giro: el paralelogramo de lados B·e₁ = (1, 1) y B·e₂ = (2, 0,5), en amarillo, tiene área 1,5 y det(B) = 0,5 − 2 = −1,5: la figura queda volteada, como en un espejo.](figures/07-det-area.svg "El determinante es el área del paralelogramo de las columnas; el signo dice si la figura se voltea")

¿Y el signo? Es la **orientación**. Si para ir de la primera columna a la segunda giras en el sentido contrario a las agujas del reloj (como de **e**₁ a **e**₂), el determinante es positivo; si giras en el sentido de las agujas, negativo: la transformación ha volteado el plano, como un espejo. Una reflexión tiene determinante −1; un giro, +1 (no cambia ni el área ni la orientación); una proyección sobre una recta, 0 (aplasta el plano en una recta, de área nula), y por eso no se puede deshacer.

En tres dimensiones pasa lo mismo con volúmenes: |det(A)| es el volumen del paralelepípedo de las tres columnas, y el signo dice si conservan la orientación de la regla de la mano derecha. Es el **producto mixto** del capítulo 2: det [**u** **v** **w**] = **u**·(**v** × **w**).

```python
def det2(A):
    return A[0][0] * A[1][1] - A[0][1] * A[1][0]


def cruz(u, v):
    return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]


print(det2([[2, 1], [0.5, 1.5]]), det2([[1, 2], [1, 0.5]]))  # => 2.5 -1.5
u, v, w = [1, 0, 0], [1, 2, 0], [1, 1, 3]
print(sum(a * b for a, b in zip(u, cruz(v, w))))  # => 6
```

El paralelepípedo de (1, 0, 0), (1, 2, 0) y (1, 1, 3) tiene una base de área 2 en el plano xy (el paralelogramo de los dos primeros) y altura 3: volumen 6.

## Propiedades

Para n × n, el determinante se define de forma que conserve esa idea de volumen con signo. Sin entrar en la definición general (una suma de n! productos que verás en la sección de los cofactores), estas son las propiedades que se usan, con las que se puede calcular cualquier determinante:

1. **det(I) = 1.** El cubo unidad tiene volumen 1.
2. **Intercambiar dos filas cambia el signo.** Cambia la orientación.
3. **Multiplicar una fila por c multiplica el determinante por c.** Estirar una dirección estira el volumen.
4. **Sumar a una fila un múltiplo de otra no lo cambia.** Es una cizalla: desliza el paralelepípedo sin cambiar su base ni su altura.
5. **det(A·B) = det(A)·det(B).** Aplicar B y luego A multiplica los volúmenes por un factor y luego por el otro.
6. **det(Aᵀ) = det(A).** Por eso todo lo que se dice de filas vale para columnas.
7. **Una matriz triangular tiene por determinante el producto de su diagonal.**
8. **A es invertible si y solo si det(A) ≠ 0**, y entonces det(A⁻¹) = 1/det(A) (por la 5, con A·A⁻¹ = I).

Las propiedades 2, 3 y 4 dicen qué le hace cada operación de fila al determinante, y por eso se pueden comprobar con fracciones sobre el puente:

```python
def det_cofactores(A):
    """Desarrollo por la primera fila: la definición recursiva (solo para matrices pequeñas)."""
    if len(A) == 1:
        return A[0][0]
    total = 0
    for j in range(len(A)):
        menor = [fila[:j] + fila[j + 1:] for fila in A[1:]]
        total += (-1) ** j * A[0][j] * det_cofactores(menor)
    return total


d = det_cofactores(G)
intercambiada = [G[1], G[0], G[2]]
escalada = [[3 * x for x in G[0]], G[1], G[2]]
cizalla = [G[0], [x + 5 * y for x, y in zip(G[1], G[0])], G[2]]
print(det_cofactores(intercambiada) == -d, det_cofactores(escalada) == 3 * d)  # => True True
print(det_cofactores(cizalla) == d, det_cofactores([list(c) for c in zip(*G)]) == d)  # => True True
print(d, round(float(d), 4))  # => 165600/5687 29.119
```

## Cómo se calcula de verdad

Las propiedades dan el algoritmo. La eliminación con pivoteo solo usa operaciones de tipo 4 (que no cambian el determinante) e intercambios (que cambian el signo), y termina en una matriz triangular U. Así que, con P·A = L·U:

**det(A) = (−1)^(número de intercambios) · u₁₁·u₂₂·…·uₙₙ**

el producto de los pivotes, con el signo de la permutación. Cuesta lo que la factorización, 2n³/3, y la has calculado ya si has resuelto un sistema.

```python
def det_lu(A):
    n = len(A)
    F, perm = lu_pivoteo(A)
    intercambios, visto = 0, [False] * n
    for inicio in range(n):                    # cada ciclo de longitud L son L − 1 intercambios
        largo, k = 0, inicio
        while not visto[k]:
            visto[k] = True
            k = perm[k]
            largo += 1
        intercambios += max(largo - 1, 0)
    producto = 1.0
    for k in range(n):
        producto *= F[k][k]
    return (-1) ** intercambios * producto


Gf = [[float(x) for x in fila] for fila in G]
print(abs(det_lu(Gf) - float(d)) < 1e-12)  # => True
print(round(det_lu(Gf), 3))  # => 29.119
```

En el puente, det(G) = 11,4545·1,58·1,6089 = 29,119 mS³ (exactamente 165600/5687): el producto de los pivotes que viste en la figura de la LU del capítulo 6. (La cuenta del número de intercambios recorre los ciclos de la permutación; en el puente no hay ninguno.)

!!! nota "El determinante no mide lo cerca que está una matriz de ser singular"
    det(A) = 0 dice que A es singular, pero un determinante pequeño **no** dice que A esté cerca de serlo. La matriz 0,1·I de 100 × 100 tiene determinante 10⁻¹⁰⁰ y es tan buena como la identidad: resolver con ella es dividir entre 0,1. Y la matriz [[1, 10¹⁰], [0, 1]] tiene determinante 1 y está a una distancia de 10⁻¹⁰ de una matriz singular. Lo que mide la cercanía a la singularidad es el **número de condición** del capítulo 8. El determinante tiene además problemas prácticos: con n grande desborda o se va a cero (det(2·I) con n = 1100 es 2¹¹⁰⁰, que no cabe en un `float`), y por eso las bibliotecas devuelven su logaritmo, la suma de los log|uₖₖ|.

## Cramer y los cofactores no escalan

La **regla de Cramer** da cada incógnita como un cociente de determinantes: xⱼ = det(Aⱼ)/det(A), donde Aⱼ es A con la columna j cambiada por **b**. Para 2 × 2 es la forma más rápida de escribir la solución a mano:

```python
def cramer(A, b):
    n = len(A)
    d = det_cofactores(A)
    return [det_cofactores([fila[:j] + [bi] + fila[j + 1:] for fila, bi in zip(A, b)]) / d
            for j in range(n)]


print(cramer(G, [Fraction(90), 0, 0]))  # => [Fraction(972, 115), Fraction(627, 115), Fraction(3, 1)]
```

Da la solución del puente, exacta. El problema es el coste. El **desarrollo por cofactores** que usa `det_cofactores` reduce un determinante de n × n a n determinantes de (n − 1) × (n − 1), con n multiplicaciones y n − 1 sumas para combinarlos. Si M(n) es el número de operaciones:

M(1) = 0, M(n) = n·M(n − 1) + 2n − 1

que crece como n!: cada nivel multiplica por n. Contando de verdad:

```python
def contar_cofactores(n):
    m = 0
    for k in range(2, n + 1):
        m = k * m + 2 * k - 1
    return m


def contar_instrumentado(A, cuenta):
    if len(A) == 1:
        return
    for j in range(len(A)):
        contar_instrumentado([fila[:j] + fila[j + 1:] for fila in A[1:]], cuenta)
    cuenta[0] += 2 * len(A) - 1


cuenta = [0]
contar_instrumentado([[1] * 7 for _ in range(7)], cuenta)
print(cuenta[0], contar_cofactores(7))  # => 13698 13698
for n in (5, 10, 15, 20, 25):
    print(n, contar_cofactores(n), (2 * n**3) // 3)
```

```text
5 324 83
10 9864099 666
15 3554627472074 2250
20 6613313319248079999 5333
25 42163840398198058854693624 10416
```

Con n = 20, 6,6·10¹⁸ operaciones: a 10⁹ por segundo, unos **210 años**. La eliminación hace lo mismo con 5333. La regla de Cramer necesita además n + 1 determinantes; con la LU para cada uno serían (n + 1)·2n³/3 ≈ 2n⁴/3 operaciones, polinómico pero n veces peor que resolver directamente. La figura compara los tres crecimientos.

![Gráfica con escala logarítmica en el eje vertical, de 1 a 10²⁸ operaciones, frente al tamaño n de la matriz, de 2 a 25. Tres curvas: el desarrollo por cofactores, en amarillo, crece como n! y pasa de 10¹⁸ en n = 20; la regla de Cramer con la LU, en gris, crece como 2n⁴/3 y se queda por debajo de 10⁶ en n = 25; la eliminación (LU), en azul, crece como 2n³/3 y llega a unas 10⁴ operaciones en n = 25. Una línea horizontal continua marca 3,16·10¹⁶ operaciones, un año de cálculo a 10⁹ operaciones por segundo: los cofactores la cruzan entre n = 18 y n = 19.](figures/07-cost-growth.svg "El desarrollo por cofactores crece como n!: con n = 20 son siglos de cálculo")

Cramer y los cofactores siguen siendo útiles como **herramientas teóricas**: dan fórmulas cerradas (la inversa de 2 × 2, A⁻¹ = (1/det A)·[[d, −b], [−c, a]]; la fórmula del producto vectorial; el jacobiano de un cambio de variables, capítulo 23 de *Cálculo*) y demuestran propiedades (que la solución depende de forma continua de los datos mientras det(A) ≠ 0). Para calcular, nunca pasan de 3 × 3.

## Con el ordenador

El determinante de 2 × 2 resuelve un problema de geometría que aparece en cualquier programa de diseño de placas, de CAD o de gráficos: el **área de un polígono** dado por sus vértices y su **orientación** (si los vértices van en el sentido de las agujas del reloj o al contrario). La **fórmula del cordón** (*shoelace*) suma los determinantes de cada par de vértices consecutivos:

área con signo = ½·Σ det [[xᵢ, xᵢ₊₁], [yᵢ, yᵢ₊₁]] = ½·Σ (xᵢ·yᵢ₊₁ − xᵢ₊₁·yᵢ)

Cada término es el área con signo del triángulo formado por el origen y un lado; los triángulos que caen fuera del polígono se cuentan una vez con cada signo y se cancelan. El resultado es positivo si el recorrido es antihorario y negativo si es horario.

```python
def area_con_signo(vertices):
    total = 0
    for (x1, y1), (x2, y2) in zip(vertices, vertices[1:] + vertices[:1]):
        total += x1 * y2 - x2 * y1
    return Fraction(total, 2)


# Contorno de una placa de 50 × 30 mm con una muesca de 10 × 8 mm en una esquina (en mm).
placa = [(0, 0), (50, 0), (50, 22), (40, 22), (40, 30), (0, 30)]
print(area_con_signo(placa), area_con_signo(placa[::-1]))  # => 1420 -1420
```

50·30 − 10·8 = 1420 mm², positiva con el contorno antihorario y negativa al recorrerlo al revés. Los programas de diseño de placas usan el signo para saber qué es contorno y qué es agujero (los agujeros van en sentido contrario y su área se resta sola).

El mismo determinante, con tres puntos, dice de qué lado de una recta cae un punto: el signo de det [[bx − ax, cx − ax], [by − ay, cy − ay]] es positivo si c está a la izquierda del segmento de a a b. Con tres pruebas así se sabe si un punto está dentro de un triángulo, que es la operación básica para rellenar triángulos en una GPU o comprobar si un taladro cae dentro de una zona de cobre:

```python
def lado(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def dentro_del_triangulo(p, a, b, c):
    s = (lado(a, b, p), lado(b, c, p), lado(c, a, p))
    return all(x >= 0 for x in s) or all(x <= 0 for x in s)


tri = ((0, 0), (40, 0), (10, 30))
print([dentro_del_triangulo(p, *tri) for p in ((10, 10), (30, 20), (40, 0))])  # => [True, False, True]
```

Con coordenadas enteras (las placas trabajan en nanómetros enteros) las cuentas son exactas y no hay casos dudosos. Con `float`, un punto casi sobre una recta puede dar el signo equivocado, y las bibliotecas de geometría robustas evalúan este determinante con aritmética adaptativa precisamente por eso: es el caso más pequeño del problema de condicionamiento del capítulo 8.

## Resumen

- A es **invertible** si existe A⁻¹ con A·A⁻¹ = A⁻¹·A = I; para matrices cuadradas basta una de las dos. Equivale a que A·**x** = **b** tenga solución única, a que A·**x** = **0** solo tenga **x** = **0** y a que la eliminación encuentre n pivotes.
- **Gauss-Jordan** reduce [A | I] a [I | A⁻¹]. La columna j de A⁻¹ resuelve A·**x** = **e**ⱼ. En un circuito, G⁻¹ es la **matriz de resistencias**: la diagonal da la resistencia de Thévenin de cada nodo, y su simetría es la reciprocidad.
- No se invierte para resolver: cuesta al menos **3 veces** más que factorizar (2n³ frente a 2n³/3), el resultado tiene un **residuo** mucho mayor (10¹¹ veces en Hilbert de 10 × 10) y la inversa de una matriz dispersa es **llena**.
- **det(A)** es el factor por el que A multiplica áreas (2D) o volúmenes (3D); su signo dice si invierte la orientación. det [[a, b], [c, d]] = a·d − b·c.
- Propiedades: intercambiar filas cambia el signo, escalar una fila escala el determinante, sumar múltiplos de filas no lo cambia, det(A·B) = det(A)·det(B), det(Aᵀ) = det(A), triangular = producto de la diagonal.
- Se calcula con la LU: **det(A) = ±u₁₁·…·uₙₙ**, en 2n³/3 operaciones. Un determinante pequeño no significa casi singular (0,1·I).
- El **desarrollo por cofactores** cuesta del orden de n! operaciones (210 años con n = 20) y la **regla de Cramer** n + 1 determinantes: útiles para fórmulas y demostraciones, no para calcular.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin hacer cuentas: ¿cuánto vale el determinante de una matriz de giro? ¿Y el de una matriz de 3 × 3 con dos filas iguales? ¿Y el de 2·A si A es de 3 × 3 y det(A) = 5?</summary>

- Un **giro** no cambia áreas ni orientación: det = 1. Con la matriz [[cos θ, −sen θ], [sen θ, cos θ]], cos²θ + sen²θ = 1.
- **Dos filas iguales**: al intercambiarlas, la matriz no cambia, pero el determinante cambia de signo (propiedad 2). Un número igual a su opuesto es 0. Geométricamente, dos columnas (o filas) iguales generan un paralelepípedo aplastado en un plano, de volumen nulo. También se ve con la eliminación: restar una fila de la otra deja una fila de ceros, sin pivote.
- **2·A** multiplica las tres filas por 2, y cada una multiplica el determinante por 2 (propiedad 3): det(2·A) = 2³·5 = 40. Es el error típico: det(c·A) = cⁿ·det(A), no c·det(A). En volumen tiene sentido: doblar las tres aristas de una caja multiplica su volumen por 8.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula con Gauss-Jordan la inversa de A = [[2, 1], [5, 3]] y comprueba que coincide con la fórmula de 2 × 2. Después, calcula la tercera columna de G⁻¹ del puente sin calcular la inversa entera.</summary>

det(A) = 2·3 − 1·5 = 1, así que la fórmula da A⁻¹ = [[3, −1], [−5, 2]]. Con Gauss-Jordan:

```python
inv, _ = gauss_jordan([[Fraction(2), Fraction(1)], [Fraction(5), Fraction(3)]])
print(inv)  # => [[Fraction(3, 1), Fraction(-1, 1)], [Fraction(-5, 1), Fraction(2, 1)]]
```

Una columna de la inversa es la solución con **e**ⱼ a la derecha: la tercera columna de G⁻¹ es G·**x** = (0, 0, 1), una resolución con la LU (2n² operaciones si ya está factorizada) en lugar de una inversión entera.

```python
F, perm = lu_pivoteo(Gf)
print([round(x, 4) for x in resolver_lu(F, perm, [0, 0, 1])])  # => [0.0333, 0.0993, 0.6215]
```

Físicamente: inyecta 1 mA en el nodo b con la pila apagada y mide. b sube 0,6215 V (la resistencia de Thévenin vista desde b es 621,5 Ω), a sube 0,0993 V a través de R5 y t, 0,0333 V, que es casi nada porque la pila, con sus 100 Ω, lo sujeta.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero quiere saber si el sistema de su simulador está «a punto de ser singular» y propone avisar cuando |det(G)| < 10⁻⁶. Su circuito tiene 40 nodos con conductancias de unos 10⁻³ S. ¿Qué pasará?</summary>

El aviso saltará siempre. El determinante es el producto de los pivotes, y en un circuito con conductancias de 10⁻³ S, los pivotes son de ese orden: el determinante será del orden de (10⁻³)⁴⁰ = 10⁻¹²⁰, muy por debajo de 10⁻⁶, aunque la matriz esté perfectamente condicionada. Si las conductancias se escribieran en mS, los pivotes serían de orden 1 y el determinante también: el mismo circuito pasaría el test. Un criterio que cambia de opinión al cambiar de unidades no mide nada del circuito.

Es más: con 400 nodos, (10⁻³)⁴⁰⁰ = 10⁻¹²⁰⁰ ni siquiera cabe en un `float`, y el determinante calculado sería exactamente 0. Lo que tiene que mirar es el número de condición (capítulo 8), que no cambia al escalar la matriz y estima cuántas cifras se pierden, o, más barato, el cociente entre el menor y el mayor pivote de la LU, que da una primera pista. Y para detectar una singularidad estructural (un nodo flotante) es mejor el análisis del grafo: comprobar que todos los nodos tienen un camino a masa (capítulo 19 de *Estructuras de datos y algoritmos*).
</details>
