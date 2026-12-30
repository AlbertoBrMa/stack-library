# Análisis de componentes principales

En el armario de un convertidor hay cinco sensores que se registran cada minuto: la temperatura del disipador, la del aire, la corriente de salida, la tensión de la batería y la velocidad del ventilador. Al cabo de cinco horas tienes una tabla de 300 filas y 5 columnas. Pero mirándola un rato se nota que las columnas no son independientes: cuando sube la corriente, sube la temperatura del disipador, acelera el ventilador y baja un poco la batería. ¿Cuántos números hacen falta **de verdad** para describir cada fila? ¿Y qué medida no encaja con las demás cuando algo se estropea?

El **análisis de componentes principales** (PCA, del inglés *principal component analysis*) responde a las dos preguntas. Busca las direcciones en las que los datos varían más, ordenadas de mayor a menor, y dice cuánta variación recoge cada una. Es la SVD del capítulo 20 aplicada a una tabla de datos centrada, y es la herramienta de partida para reducir dimensiones, visualizar datos de muchas columnas, quitar ruido y vigilar procesos. Vas a verla primero con dos sensores, en el plano; después con los cinco, con la SVD; y al final, cuándo engaña.

## Dos sensores: centrar y la matriz de covarianza

Empieza por dos columnas, la temperatura del disipador y la corriente. Los datos son sintéticos, generados con `random.Random(2026)`: dos causas ocultas, la **carga** del convertidor y la **temperatura ambiente**, mueven los cinco sensores, cada uno con su ruido, y cada valor se redondea a la resolución del sensor (centésimas, y rpm enteras para el ventilador).

```python
import math
import random


def datos_armario(n=300):
    """T disipador (°C), T ambiente (°C), corriente (A), batería (V) y ventilador (rpm)."""
    rng = random.Random(2026)
    filas = []
    for _ in range(n):
        carga, ambiente = rng.gauss(0, 1), rng.gauss(0, 1)
        filas.append([
            round(45 + 8 * carga + 3 * ambiente + rng.gauss(0, 0.5), 2),
            round(25 + 3 * ambiente + rng.gauss(0, 0.3), 2),
            round(5 + 1.5 * carga + rng.gauss(0, 0.05), 2),
            round(12.6 - 0.15 * carga + rng.gauss(0, 0.02), 2),
            float(round(2000 + 400 * carga + 150 * ambiente + rng.gauss(0, 30))),
        ])
    return filas


X = datos_armario()
n = len(X)
print(X[0])  # => [53.35, 27.37, 6.33, 12.48, 2436.0]
```

El primer paso del PCA es **centrar**: restar a cada columna su media. Lo que interesa es cómo se mueven los datos alrededor de su punto típico, no dónde está ese punto. Después, la **varianza** de cada columna (la media de los cuadrados de las desviaciones, dividiendo por n − 1 como en estadística) y la **covarianza** entre las dos, la media del producto de sus desviaciones:

cov(x, y) = Σ (xₖ − x̄)·(yₖ − ȳ)/(n − 1)

Si cuando x está por encima de su media y también lo suele estar, los productos son casi todos positivos y la covarianza también. Las varianzas y covarianzas se ordenan en la **matriz de covarianza**, que con los datos centrados en las filas de una matriz Xc de n × p se escribe de una vez:

C = Xcᵀ·Xc/(n − 1)

Es simétrica, de p × p, y semidefinida positiva (capítulo 17): **u**ᵀC**u** = ‖Xc·**u**‖²/(n − 1) ≥ 0.

```python
def centrar(filas):
    medias = [sum(f[j] for f in filas) / len(filas) for j in range(len(filas[0]))]
    return [[f[j] - medias[j] for j in range(len(f))] for f in filas], medias


def covarianza(xc):
    p = len(xc[0])
    return [[sum(f[a] * f[b] for f in xc) / (len(xc) - 1) for b in range(p)] for a in range(p)]


dos = [[f[0], f[2]] for f in X]                 # T disipador y corriente
xc, medias = centrar(dos)
C = covarianza(xc)
print([round(m, 2) for m in medias], [[round(x, 3) for x in fila] for fila in C])  # => [44.59, 4.91] [[70.507, 11.503], [11.503, 2.199]]
r = C[0][1] / math.sqrt(C[0][0] * C[1][1])
print(round(r, 3))  # => 0.924
```

La temperatura del disipador varía con una desviación típica de √70,5 ≈ 8,4 °C; la corriente, de √2,2 ≈ 1,5 A. La covarianza es positiva, y dividida por las dos desviaciones típicas da el **coeficiente de correlación**, que va de −1 a 1: aquí 0,924, una relación lineal fuerte pero no perfecta (la temperatura ambiente también mueve el disipador). La figura muestra la nube de puntos, arriba en sus unidades y abajo estandarizada (la última sección explica por qué importa la diferencia).

![Dos diagramas de dispersión de los mismos 300 puntos azules, uno encima de otro. Arriba, en sus unidades y con la misma escala en los dos ejes: la temperatura del disipador centrada, de menos 26 a 26 grados, en horizontal, y la corriente centrada, de menos 6,5 a 6,5 amperios, en vertical. La nube es una franja estrecha casi horizontal, algo inclinada hacia arriba a la derecha; la primera dirección principal, una flecha amarilla larga, va casi a lo largo del eje de la temperatura, y la segunda, una flecha negra diminuta, es perpendicular. Abajo, los datos estandarizados, de menos 3,5 a 3,5 en los dos ejes: la nube es una elipse inclinada 45 grados; la flecha amarilla sigue su eje mayor, en la diagonal, y la negra, corta, el eje menor, perpendicular. Cada flecha mide dos desviaciones típicas de los datos en su dirección.](figures/21-pca-cloud.svg "Dos sensores centrados y sus direcciones principales: en sus unidades, la temperatura lo domina todo; estandarizados, la nube se ve entera")

## La dirección de máxima varianza

Proyecta cada punto centrado sobre una dirección unitaria **u**: es el producto escalar **x**ₖ·**u** (capítulo 12). La varianza de esas proyecciones es

var(**u**) = Σ (**x**ₖ·**u**)²/(n − 1) = ‖Xc·**u**‖²/(n − 1) = **u**ᵀ·C·**u**

la forma cuadrática del capítulo 17. ¿Qué dirección la hace máxima? Por el teorema espectral, C = Q·Λ·Qᵀ con autovectores ortonormales **q**ᵢ y autovalores λ₁ ≥ λ₂ ≥ … ≥ 0. Escribe **u** en esa base, **u** = Σ cᵢ·**q**ᵢ, con Σ cᵢ² = 1 porque es unitario:

**u**ᵀ·C·**u** = λ₁·c₁² + λ₂·c₂² + … + λₚ·cₚ² ≤ λ₁·(c₁² + … + cₚ²) = λ₁

con igualdad cuando **u** = **q**₁. **La dirección de máxima varianza es el autovector del mayor autovalor de C, y esa varianza máxima es λ₁.** Entre las direcciones perpendiculares a **q**₁ (c₁ = 0), la de máxima varianza es **q**₂, con varianza λ₂, y así sucesivamente. Esas direcciones son las **componentes principales**, y las coordenadas de cada punto en esa base, sus **puntuaciones** (*scores*).

Con la matriz de 2 × 2, los autovalores salen de la fórmula de la traza y el determinante (capítulo 15):

```python
def autos_2x2(c):
    """Autovalores (de mayor a menor) y autovector principal de una simétrica de 2×2."""
    media, dif = (c[0][0] + c[1][1]) / 2, (c[0][0] - c[1][1]) / 2
    radio = math.hypot(dif, c[0][1])
    l1, l2 = media + radio, media - radio
    q1 = [c[0][1], l1 - c[0][0]]
    return l1, l2, [x / math.hypot(*q1) for x in q1]


l1, l2, q1 = autos_2x2(C)
print(round(l1, 3), round(l2, 4), [round(x, 4) for x in q1])  # => 72.392 0.3144 [0.9868, 0.1617]
print(round(l1 / (l1 + l2), 4))  # => 0.9957
```

La primera componente apunta casi a lo largo del eje de la temperatura, (0,987; 0,162), y recoge el 99,57 % de la varianza total. Mucho, pero no por buenas razones, como verás en la última sección: la temperatura se mide en grados, que varían ocho veces más que la corriente en amperios, y la varianza mezcla las unidades.

## PCA con la SVD

Con cinco sensores, C es de 5 × 5 y ya no hay fórmula. Se podría calcular C y diagonalizarla con el algoritmo QR del capítulo 17, pero hay un camino mejor. Escribe la SVD de la matriz centrada, Xc = U·Σ·Vᵀ (capítulo 20). Entonces

C = Xcᵀ·Xc/(n − 1) = V·Σᵀ·Uᵀ·U·Σ·Vᵀ/(n − 1) = V·(Σ²/(n − 1))·Vᵀ

que es la diagonalización de C. Por lo tanto:

- Las **direcciones principales** son los vectores singulares derechos **v**ᵢ.
- Las **varianzas** de las componentes son λᵢ = σᵢ²/(n − 1).
- Las **puntuaciones**, Xc·V, son U·Σ: las columnas de U escaladas por los σ.

Hacerlo con la SVD evita formar C, y con ello elevar al cuadrado el número de condición (κ(C) = κ(Xc)², capítulo 13): las componentes pequeñas, las que miden el ruido o una relación casi exacta entre sensores, se conservan con todas sus cifras. Así lo hacen las bibliotecas (`sklearn.decomposition.PCA` calcula una SVD de los datos centrados). Con el Jacobi de un lado del capítulo 20, que aquí es barato porque solo hay 5 columnas:

```python
def svd_jacobi(a, tol=1e-12, max_barridos=30):
    """SVD reducida por Jacobi de un lado (capítulo 20): columnas de U y V, y los σ."""
    m, n = len(a), len(a[0])
    cols = [[float(a[i][j]) for i in range(m)] for j in range(n)]
    v = [[float(i == j) for i in range(n)] for j in range(n)]
    for _ in range(max_barridos):
        giros = 0
        for p in range(n - 1):
            for q in range(p + 1, n):
                x, y = cols[p], cols[q]
                alfa, beta = sum(t * t for t in x), sum(t * t for t in y)
                gamma = sum(s * t for s, t in zip(x, y))
                if abs(gamma) <= tol * math.sqrt(alfa * beta):
                    continue
                zeta = (beta - alfa) / (2 * gamma)
                t = math.copysign(1.0, zeta) / (abs(zeta) + math.sqrt(1 + zeta * zeta))
                c = 1 / math.sqrt(1 + t * t)
                s = c * t
                for mat in (cols, v):
                    xp, xq = mat[p], mat[q]
                    mat[p] = [c * e - s * f for e, f in zip(xp, xq)]
                    mat[q] = [s * e + c * f for e, f in zip(xp, xq)]
                giros += 1
        if giros == 0:
            break
    sigma = [math.sqrt(sum(t * t for t in col)) for col in cols]
    orden = sorted(range(n), key=lambda j: -sigma[j])
    return ([[x / sigma[j] for x in cols[j]] for j in orden], [sigma[j] for j in orden],
            [v[j] for j in orden])


def pca(filas, estandarizar=False):
    xc, medias = centrar(filas)
    escala = [1.0] * len(medias)
    if estandarizar:
        escala = [math.sqrt(sum(f[j] ** 2 for f in xc) / (len(xc) - 1)) for j in range(len(medias))]
        xc = [[f[j] / escala[j] for j in range(len(f))] for f in xc]
    u, s, v = svd_jacobi(xc)
    return medias, escala, v, [x * x / (len(xc) - 1) for x in s]


_, _, v2, var2 = pca(dos)
print([round(x, 4) for x in var2], [round(x, 4) for x in v2[0]])  # => [72.3924, 0.3144] [0.9868, 0.1617]
```

Las mismas varianzas y la misma dirección que con la fórmula de 2 × 2 (con el signo que haya tocado: una dirección y su opuesta son la misma componente).

## Cuánta varianza explica cada componente

Ahora los cinco sensores. La **varianza explicada** por la componente i es λᵢ/(λ₁ + … + λₚ), y la suma de las varianzas de las componentes es la suma de las varianzas de las columnas (la traza de C no cambia al cambiar de base ortonormal). Si las primeras componentes explican casi todo, los datos viven cerca de un subespacio de poca dimensión.

```python
_, _, v5, var5 = pca(X)
total = sum(var5)
print([round(100 * x / total, 3) for x in var5])  # => [99.994, 0.005, 0.0, 0.0, 0.0]
print([round(x, 3) + 0.0 for x in v5[0]])  # => [0.02, 0.003, 0.003, 0.0, 1.0]
```

La primera componente recoge el 99,994 % de la varianza y es, casi exactamente, el eje del ventilador. ¿Los datos son unidimensionales? No: la velocidad del ventilador se mide en rpm, con una desviación típica de 420 rpm, y su varianza, 176.000 rpm², aplasta a la de la batería, 0,02 V². El PCA de la matriz de covarianza depende de las **unidades**: si midieras la batería en microvoltios, la batería sería la primera componente.

La solución habitual es **estandarizar**: dividir cada columna centrada por su desviación típica, para que todas tengan varianza 1. Entonces C se convierte en la **matriz de correlaciones**, que no tiene unidades:

```python
_, escala, v5, var5 = pca(X, estandarizar=True)
total = sum(var5)
print([round(x, 3) for x in escala])  # => [8.397, 3.185, 1.483, 0.15, 419.764]
print([round(100 * x / total, 2) for x in var5])  # => [77.48, 22.1, 0.29, 0.08, 0.05]
print([round(x, 3) for x in v5[0]], [round(x, 3) for x in v5[1]])  # => [0.502, 0.11, 0.492, -0.49, 0.503] [0.131, 0.928, -0.234, 0.229, 0.118]
```

Ahora sí sale lo que hay detrás de los datos. Dos componentes explican el 99,6 % de la varianza, y las tres restantes, el ruido. La primera pesa casi por igual el disipador, la corriente, el ventilador y la batería (esta con signo contrario: baja cuando sube la carga): es la **carga**. La segunda pesa sobre todo la temperatura ambiente, con un poco del disipador y del ventilador: es el **ambiente**. El PCA ha encontrado las dos causas ocultas sin que nadie se las diga, aunque no sabe darles nombre ni garantiza que cada componente sea exactamente una causa: solo encuentra el plano que generan, y dentro de él, las direcciones de máxima varianza.

![Diagrama de barras con las cinco componentes principales en horizontal y el porcentaje de varianza explicada en vertical, de 0 a 100. Para cada componente hay dos barras: en gris, el PCA con la matriz de covarianza, en las unidades de cada sensor; en azul, con los datos estandarizados. Con la covarianza, la primera barra llega al 99,99 por ciento y las demás no se ven. Estandarizados, la primera llega al 77,5 por ciento, la segunda al 22,1 por ciento y las tres últimas no pasan del 0,3 por ciento.](figures/21-explained-variance.svg "La varianza explicada por cada componente: en las unidades de los sensores y estandarizada")

¿Cuántas componentes quedarse? No hay regla universal. Las habituales son quedarse con las que acumulan un porcentaje fijado (el 90 o el 95 %), buscar el «codo» donde la varianza explicada se aplana (aquí, entre la segunda y la tercera), o, si conoces el ruido de los sensores, quedarse con las componentes cuya varianza está claramente por encima de él.

## Cuándo engaña el PCA

El PCA es una herramienta lineal y de segundo orden: solo mira medias, varianzas y covarianzas, y solo encuentra subespacios planos. Hay tres situaciones típicas en que su respuesta es correcta pero engañosa.

**Escalas distintas.** Ya lo has visto: con la covarianza, la componente principal es la variable de mayor varianza numérica, que depende de las unidades. Estandarizar lo arregla, pero también tiene su riesgo: una columna que es casi constante (un sensor que no se mueve) se divide por una desviación típica minúscula y su ruido queda amplificado hasta pesar tanto como las demás. Estandarizar o no es una decisión sobre qué significa «variar mucho» en tu problema.

**No linealidad.** Un sensor de ángulo magnético da dos señales, cos θ y sin θ, y gira entre 0° y 120°. Los datos dependen de un solo número, θ, pero están en un arco de circunferencia, no en una recta:

```python
arco = [[round(math.cos(math.radians(3 * k)), 4), round(math.sin(math.radians(3 * k)), 4)]
        for k in range(41)]
_, _, va, vara = pca(arco)
print([round(100 * x / sum(vara), 1) for x in vara])  # => [92.4, 7.6]
```

La primera componente explica el 92,4 % y queda un 7,6 % en la segunda. Con datos sin ruido ninguno, esa segunda componente no es ruido: es la curvatura del arco. El PCA responde bien a la pregunta que hace (no hay ninguna recta que pase cerca de todos los puntos), pero la estructura de verdad, una curva de una dimensión, se le escapa, y quedarse con una componente perdería justo la información que distingue los ángulos del centro del arco de los de los extremos. Para eso existen métodos no lineales (PCA con núcleos, autocodificadores, Isomap) o, mucho mejor cuando se puede, un modelo físico: aquí, θ = atan2(sin, cos).

![Puntos azules que forman un arco de circunferencia de radio 1 centrado en el origen, desde el ángulo 0 hasta 120 grados. Sobre la nube, el centro de los datos, un punto negro dentro del arco, y dos flechas que salen de él: la primera dirección principal, en amarillo, casi paralela a la cuerda que une los extremos del arco, y la segunda, en negro, perpendicular y más corta. La recta discontinua de la primera componente corta el arco en dos puntos y deja fuera su parte central.](figures/21-pca-arc.svg "Datos en un arco: una sola dimensión de verdad, pero el PCA necesita dos")

**Puntos atípicos.** La varianza eleva las desviaciones al cuadrado, así que un solo punto muy alejado (una lectura errónea de 10.000 rpm) puede girar la primera componente hacia él. Antes de un PCA, mira los datos y limpia las lecturas imposibles; hay versiones robustas del método para cuando no se puede.

## Con el ordenador: detectar una avería por el residuo

El PCA de los datos estandarizados dice que, en funcionamiento normal, las medidas viven cerca de un plano de dimensión 2. Eso da un detector de averías muy usado en la monitorización de procesos: proyecta cada medida nueva sobre ese plano y mide lo que queda fuera, el **residuo**. Su cuadrado se llama SPE (*squared prediction error*) o estadístico Q. Si el residuo es mucho mayor que los de los datos de referencia, la medida no se explica con la carga y el ambiente: algo ha cambiado en la relación entre los sensores.

```python
medias, escala, v5, var5 = pca(X, estandarizar=True)
plano = v5[:2]


def spe(medida):
    z = [(medida[j] - medias[j]) / escala[j] for j in range(5)]
    proyeccion = [0.0] * 5
    for q in plano:
        coord = sum(zj * qj for zj, qj in zip(z, q))
        proyeccion = [p + coord * qj for p, qj in zip(proyeccion, q)]
    return sum((zj - pj) ** 2 for zj, pj in zip(z, proyeccion))


umbral = max(spe(f) for f in X)
normal = [53.0, 25.0, 6.5, 12.45, 2400.0]          # carga alta: todo cuadra
fallo = [53.0, 25.0, 6.5, 12.25, 2400.0]           # la batería cae 0,2 V de más
print(round(umbral, 3), round(spe(normal), 5), round(spe(fallo), 3))  # => 0.144 4e-05 1.257
print(min(f[3] for f in X), max(f[3] for f in X))  # => 12.18 13.05
```

Una medida con carga alta pero coherente (la he construido con el modelo, sin ruido) cae prácticamente en el plano; la misma medida con la batería 0,2 V más baja de lo que explica la carga tiene un residuo casi nueve veces mayor que el mayor de los 300 datos de referencia. Ningún sensor ha salido de su rango normal (en los datos de referencia la batería ha ido de 12,18 a 13,05 V), así que una alarma por umbrales en cada sensor no lo habría visto. Lo que ha cambiado es la **relación** entre ellos, y eso es lo que mide el residuo: puede ser una celda que empieza a degradarse (capítulo 23 de *Electrónica de potencia*) o un sensor que se ha descalibrado. Elegir el umbral como el máximo de los datos de referencia es lo más sencillo; en la práctica se usa un percentil o una distribución teórica del estadístico, y se vigila también la distancia **dentro** del plano (el estadístico T² de Hotelling), que detecta cargas o ambientes fuera de lo habitual.

## Resumen

- El PCA busca las direcciones en las que unos datos varían más. Primero se **centran** (y, si las columnas tienen unidades distintas, se **estandarizan**).
- La varianza de los datos proyectados sobre una dirección unitaria **u** es **u**ᵀ·C·**u**, con C = Xcᵀ·Xc/(n − 1) la matriz de covarianza. Su máximo es el mayor autovalor de C y se alcanza en su autovector: las componentes principales son los autovectores de C, ordenados por sus autovalores, que son las varianzas de cada componente.
- Con la SVD de los datos centrados, Xc = U·Σ·Vᵀ: las direcciones son las columnas de V, las varianzas σᵢ²/(n − 1) y las puntuaciones U·Σ. Evita formar C y elevar al cuadrado el condicionamiento.
- La **varianza explicada** λᵢ/Σλ dice cuántas componentes hacen falta. Con la covarianza depende de las unidades; con los datos estandarizados (matriz de correlaciones), no.
- El PCA solo ve relaciones lineales: datos en una curva necesitan más componentes de las que tienen dimensiones, y los puntos atípicos lo desvían.
- El **residuo** fuera del subespacio principal detecta medidas cuyas relaciones entre sensores no son las habituales, aunque cada sensor esté en su rango.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Si cambias las temperaturas de °C a °F en la tabla de los cinco sensores, ¿cambia el resultado del PCA estandarizado? ¿Y el del PCA con la covarianza?</summary>

El paso a Fahrenheit es F = 1,8·C + 32. La suma de 32 desaparece al centrar. El factor 1,8 multiplica la desviación de cada temperatura y su desviación típica por 1,8, así que al estandarizar se cancela: la columna estandarizada es la misma y el PCA estandarizado no cambia en nada.

Con la covarianza, sí cambia: las varianzas de las dos temperaturas se multiplican por 1,8² = 3,24 y sus covarianzas con los demás sensores por 1,8. En este caso concreto el ventilador sigue dominando (176.000 rpm² frente a 228 °F² del disipador), así que la primera componente casi no se mueve, pero las siguientes sí. Es la idea de la sección: el PCA de la covarianza responde a «qué varía más en estas unidades», y la respuesta cambia con las unidades.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la fracción de varianza que pierdes al representar los cinco sensores estandarizados con sus dos primeras puntuaciones, y comprueba que es la misma que el error relativo de Frobenius al cuadrado de la aproximación de rango 2 de la matriz estandarizada (capítulo 20).</summary>

La varianza perdida es (λ₃ + λ₄ + λ₅)/(λ₁ + … + λ₅). Como λᵢ = σᵢ²/(n − 1), el factor n − 1 se cancela y queda (σ₃² + σ₄² + σ₅²)/(σ₁² + … + σ₅²), que por Eckart-Young es ‖Z − Z₂‖_F²/‖Z‖_F²:

```python
xc, medias = centrar(X)
esc = [math.sqrt(sum(f[j] ** 2 for f in xc) / (n - 1)) for j in range(5)]
Z = [[f[j] / esc[j] for j in range(5)] for f in xc]
u, s, v = svd_jacobi(Z)
perdida = sum(x * x for x in s[2:]) / sum(x * x for x in s)
Z2 = [[sum(s[k] * u[k][i] * v[k][j] for k in range(2)) for j in range(5)] for i in range(n)]
frob2 = sum((Z[i][j] - Z2[i][j]) ** 2 for i in range(n) for j in range(5)) / sum(x * x for f in Z for x in f)
print(round(perdida, 6), round(frob2, 6))  # => 0.004229 0.004229
```

Se pierde un 0,42 % de la varianza, y es exactamente el error relativo de Frobenius al cuadrado. Reducir dimensiones con el PCA es aproximar la matriz de datos por una de rango bajo: es la misma operación que comprimir la imagen del proyecto siguiente.
</details>

<details class="ej" markdown="1">
<summary>3. Tienes un conjunto de embeddings de 768 dimensiones para 10.000 frases y quieres dibujarlos en un plano. ¿Qué harías con el PCA, qué limitaciones tendría el dibujo y cómo sabrías cuánto se puede fiar uno de él?</summary>

Centrar los 10.000 vectores (no hace falta estandarizar: todas las dimensiones de un embedding están en las mismas unidades, y estandarizar daría el mismo peso a dimensiones casi sin varianza), calcular las dos primeras componentes con una SVD reducida (la matriz es de 10.000 × 768; basta con los dos primeros vectores singulares, que se pueden sacar con el método de la potencia sobre XᵀX sin formarla, o con una SVD aleatorizada) y dibujar las dos puntuaciones de cada frase.

La varianza explicada por las dos componentes dice cuánto se puede fiar uno del dibujo. Con embeddings suele ser baja, de unos pocos por ciento, porque la información está repartida en muchas dimensiones: dos frases que salen juntas en el plano pueden estar lejos en las otras 766. Además, la similitud que se usa con embeddings es el coseno (capítulo 2), que el PCA no conserva, y las agrupaciones suelen ser no lineales. Por eso, para visualizar, se suelen usar métodos no lineales como t-SNE o UMAP, que conservan las vecindades a costa de deformar las distancias grandes, muchas veces después de reducir primero a 50 dimensiones con el PCA para quitar ruido y abaratar el cálculo.
</details>
