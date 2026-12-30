# Cadenas de Markov

Una flota de equipos en campo tiene fuentes de alimentación que se van estropeando. Cada semana, una fuente sana puede seguir sana, empezar a degradarse (el rizado sube, un condensador se seca) o fallar de golpe; una degradada puede aguantar otra semana o fallar. ¿Qué fracción de la flota estará averiada dentro de un año? ¿Cuánto dura de media una fuente nueva? Si las averiadas se reparan, ¿qué disponibilidad tendrá la flota a largo plazo, y cuánto mejora si las revisiones detectan las degradadas antes de que fallen? Son preguntas de *Fiabilidad y reparación*, y se contestan con una matriz.

Un sistema que salta entre unos pocos estados con probabilidades fijas es una **cadena de Markov**, y su matriz de transición es una matriz **estocástica**: sus columnas son repartos de probabilidad. La distribución tras k pasos es una potencia de la matriz (capítulo 16); el reparto a largo plazo es un autovector de autovalor 1 (capítulo 15); y las condiciones para que exista, sea único y se alcance desde cualquier punto de partida son el contenido del teorema de **Perron-Frobenius**. En este capítulo vas a ver todo eso con el modelo de las fuentes y con un paseante que salta de página en página por una red de enlaces: la red con la que el capítulo 19 calculará PageRank.

## Un modelo con tres estados

Cada fuente está, cada semana, en uno de tres estados: **sana** (S), **degradada** (D) o **averiada** (A). De los registros de la flota salen estas probabilidades semanales:

- Una fuente sana sigue sana con probabilidad 0,97, pasa a degradada con 0,02 y falla de golpe con 0,01.
- Una degradada sigue degradada con 0,90 y falla con 0,10. No se arregla sola.
- Una averiada se queda averiada (de momento, nadie la repara).

![Diagrama de estados con tres círculos: S (sana) a la izquierda, D (degradada) en el centro y A (averiada) a la derecha. Flechas: de S a D con probabilidad 0,02; de D a A con 0,1; de S a A con 0,01, por un arco que pasa por encima de D. Cada estado tiene un bucle sobre sí mismo: S con 0,97, D con 0,9 y A con 1 sin reparación. Una flecha discontinua amarilla vuelve de A a S por debajo, rotulada «reparación 0,5», que es la que se añade en la sección del estado estacionario; con ella, el bucle de A pasa a 0,5.](figures/18-reliability-chain.svg "Las transiciones semanales de una fuente de alimentación; la reparación (discontinua) se añade más adelante")

La suposición fuerte del modelo es la **propiedad de Markov**: la probabilidad de lo que pasa la semana que viene depende solo del estado de esta semana, no de cómo se llegó a él. Una fuente degradada desde hace diez semanas tiene la misma probabilidad de fallar que una que acaba de degradarse. Es la versión discreta de la tasa de fallos constante del capítulo 1 de *Fiabilidad y reparación*, con las mismas limitaciones: no ve el desgaste. Si hiciera falta memoria, se añadirían estados (degradada de 1 a 4 semanas, de 5 a 8…) y el modelo seguiría siendo una cadena de Markov, más grande.

Llama **p**ₖ al vector de probabilidades de la semana k, (P(S), P(D), P(A)). La probabilidad de estar sana la semana k + 1 es la de estar sana ahora por 0,97, más la de estar degradada por 0 (no hay vuelta), más la de estar averiada por 0. Con las tres a la vez:

```text
| P(S)ₖ₊₁ |   | 0,97  0     0 |   | P(S)ₖ |
| P(D)ₖ₊₁ | = | 0,02  0,90  0 | · | P(D)ₖ |
| P(A)ₖ₊₁ |   | 0,01  0,10  1 |   | P(A)ₖ |
```

**p**ₖ₊₁ = P·**p**ₖ. El elemento pᵢⱼ de P es la probabilidad de ir **al** estado i **desde** el estado j, así que cada columna es el reparto de lo que le pasa a una fuente que está en el estado j, y suma 1. Los libros de probabilidad suelen usar la convención traspuesta (vectores fila, **p**ₖ₊₁ = **p**ₖ·P, filas que suman 1); es la misma información, y aquí se usa la de columnas para que encaje con **x**ₖ₊₁ = A·**x**ₖ del capítulo 16. En el código, como siempre, los índices empiezan en 0: S es el 0, D el 1 y A el 2.

```python
def mat_vec(a, v):
    return [sum(aij * vj for aij, vj in zip(fila, v)) for fila in a]


P = [[0.97, 0.0, 0.0],
     [0.02, 0.90, 0.0],
     [0.01, 0.10, 1.0]]
p = [1.0, 0.0, 0.0]
for semana in range(1, 105):
    p = mat_vec(P, p)
    if semana in (1, 4, 13, 26, 52, 104):
        print(semana, [round(x, 4) for x in p])
```

```text
1 [0.97, 0.02, 0.01]
4 [0.8853, 0.0655, 0.0492]
13 [0.673, 0.1197, 0.2073]
26 [0.453, 0.111, 0.4361]
52 [0.2052, 0.0574, 0.7374]
104 [0.0421, 0.012, 0.9459]
```

Una fuente nueva tiene un 74 % de probabilidad de haber fallado en un año, y un 95 % en dos. Leído sobre la flota: de mil fuentes instaladas a la vez, unas 737 estarán averiadas a las 52 semanas. Fíjate en que la fila de abajo de la tabla de números de cada semana siempre suma 1 con las otras dos: la probabilidad ni se crea ni se pierde.

## Matrices estocásticas

**Definición.** Una matriz cuadrada es **estocástica** (por columnas) si todos sus elementos son mayores o iguales que cero y cada columna suma 1.

Tres propiedades que valen para cualquier matriz estocástica y que se demuestran en pocas líneas:

1. **Conserva la suma.** Si **1** es el vector de unos, que las columnas sumen 1 se escribe **1**ᵀP = **1**ᵀ. Entonces **1**ᵀ(P**p**) = **1**ᵀ**p**: si las componentes de **p** suman 1, las de P**p** también. Y como los elementos son no negativos, P**p** tiene componentes no negativas si **p** las tiene. Un reparto de probabilidad va a otro reparto de probabilidad.
2. **λ = 1 siempre es autovalor.** **1**ᵀP = **1**ᵀ dice que **1** es autovector de Pᵀ con autovalor 1. Una matriz y su traspuesta tienen el mismo polinomio característico (det(Pᵀ − λI) = det((P − λI)ᵀ) = det(P − λI), capítulo 7), así que 1 también es autovalor de P. El autovector de P para λ = 1 no es **1**, sino otro, que hay que calcular: será el estado estacionario.
3. **Ningún autovalor tiene módulo mayor que 1.** Usa la norma 1, ‖**x**‖₁ = Σ|xᵢ|. Para cualquier **x**, ‖P**x**‖₁ = Σᵢ|Σⱼ pᵢⱼxⱼ| ≤ Σᵢ Σⱼ pᵢⱼ|xⱼ| = Σⱼ|xⱼ|·(Σᵢ pᵢⱼ) = ‖**x**‖₁. Si P**v** = λ**v**, entonces |λ|·‖**v**‖₁ = ‖P**v**‖₁ ≤ ‖**v**‖₁, y |λ| ≤ 1. ∎

Así que el radio espectral de una matriz estocástica es exactamente 1: ni crece ni se apaga en conjunto, como corresponde a algo que reparte una cantidad fija. Lo interesante es qué pasa con los demás autovalores.

## Estados absorbentes: cuánto tarda en fallar

El estado A del modelo es **absorbente**: una vez dentro, no se sale (su columna es la de la identidad). La pregunta natural es cuánto tarda, de media, en caer en él. Separa los estados de paso (S y D) del absorbente. El bloque de P que lleva de estados de paso a estados de paso es

```text
Q = | 0,97  0    |
    | 0,02  0,90 |
```

La probabilidad de estar en el estado de paso i en la semana k, habiendo salido de j, es el elemento (i, j) de Qᵏ, así que el número esperado de semanas que se pasan en i antes de ser absorbido es la suma de todas esas probabilidades: el elemento (i, j) de

N = I + Q + Q² + Q³ + … = (I − Q)⁻¹

la **matriz fundamental**. La serie converge porque el radio espectral de Q es menor que 1 (sus autovalores son 0,97 y 0,90: la diagonal, porque es triangular), y su suma es (I − Q)⁻¹ por la misma cuenta que la de una serie geométrica: (I − Q)·(I + Q + … + Qᵏ) = I − Qᵏ⁺¹ → I. El tiempo medio hasta la absorción saliendo de j es la suma de la columna j de N.

Como enseñó el capítulo 7, no hace falta la inversa entera. Llama tⱼ al tiempo medio hasta fallar desde j. Desde j se pasa una semana y luego se va a cada estado de paso i con probabilidad qᵢⱼ: tⱼ = 1 + Σᵢ qᵢⱼ·tᵢ, es decir, **t** = **1** + Qᵀ**t**, o (I − Qᵀ)·**t** = **1**: un sistema lineal. Con fracciones y la eliminación del capítulo 5:

```python
from fractions import Fraction


def resolver(a, b):
    n = len(a)
    m = [fila[:] + [bi] for fila, bi in zip(a, b)]
    for k in range(n):
        p = next(i for i in range(k, n) if m[i][k] != 0)
        m[k], m[p] = m[p], m[k]
        for i in range(k + 1, n):
            factor = m[i][k] / m[k][k]
            for j in range(k, n + 1):
                m[i][j] -= factor * m[k][j]
    x = [0] * n
    for i in reversed(range(n)):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def tiempo_hasta_absorcion(q):
    n = len(q)
    a = [[(1 if i == j else 0) - q[j][i] for j in range(n)] for i in range(n)]
    return resolver(a, [1] * n)


F = Fraction
Q = [[F(97, 100), F(0)], [F(2, 100), F(9, 10)]]
print([str(t) for t in tiempo_hasta_absorcion(Q)])  # => ['40', '10']
```

Una fuente nueva dura de media **40 semanas**, y una que ya está degradada, 10 (1/0,10: cada semana tiene un 10 % de fallar). El 40 se puede reconstruir a mano: de sana se sale con probabilidad 0,03 por semana (33,3 semanas de media); dos de cada tres veces se sale hacia degradada (0,02 de 0,03), donde se pasan otras 10 semanas, y una de cada tres se falla directamente. La media es 33,3 + (2/3)·10 = 40. Compara con la tabla de antes: con una vida media de 40 semanas, a las 52 ha fallado el 74 %. No es contradictorio, es la misma lección que el MTBF del capítulo 1 de *Fiabilidad y reparación*: la media de un tiempo de vida con cola larga dice poco de cuándo falla la mayoría.

## El estado estacionario

Ahora las fuentes averiadas se reparan: cada semana, una averiada tiene una probabilidad de 0,5 de volver al servicio como nueva (dos semanas de media de reparación, contando el envío). La tercera columna cambia:

```text
R = | 0,97  0     0,5 |
    | 0,02  0,90  0   |
    | 0,01  0,10  0,5 |
```

Ya no hay estados absorbentes, y la pregunta pasa a ser a qué reparto tiende la flota. Si **p**ₖ converge a algún **π**, tiene que cumplir **π** = R·**π**: el reparto que no cambia al aplicar la matriz, la **distribución estacionaria**. Es un autovector de R para λ = 1, normalizado para que sus componentes sumen 1. Se calcula resolviendo (R − I)·**π** = **0**, un sistema singular (λ = 1 es autovalor), al que le sobra una ecuación: las tres filas de R − I suman cero, porque cada columna de R suma 1. Se sustituye una de ellas por la condición Σπᵢ = 1:

```python
def estacionaria(p):
    n = len(p)
    a = [[p[i][j] - (1 if i == j else 0) for j in range(n)] for i in range(n)]
    a[-1] = [1] * n
    return resolver(a, [0] * (n - 1) + [1])


R = [[F(97, 100), F(0), F(1, 2)],
     [F(2, 100), F(9, 10), F(0)],
     [F(1, 100), F(1, 10), F(1, 2)]]
pi = estacionaria(R)
print([str(x) for x in pi], str(pi[0] + pi[1]))  # => ['50/63', '10/63', '1/21'] 20/21
print(mat_vec(R, pi) == pi)  # => True
```

A largo plazo, el 79,4 % de la flota está sana, el 15,9 % degradada y el 4,76 % averiada: la **disponibilidad** es 20/21 = 95,24 %. Y coincide exactamente con la fórmula del capítulo 1 de *Fiabilidad y reparación*, A = MTBF/(MTBF + MTTR) = 40/(40 + 2). No es casualidad: cada fuente alterna periodos de funcionamiento, de 40 semanas de media, con reparaciones de 2, y a largo plazo la fracción del tiempo que funciona es 40/42. La cadena de Markov da ese número sin razonar sobre ciclos, y da además el reparto entre sana y degradada, que la fórmula no ve.

Que **p**ₖ converge a **π** desde cualquier reparto inicial se ve en la figura, y la velocidad la marca, como en el método de la potencia, el segundo autovalor en módulo. Los autovalores de R son 1, 0,8753 y 0,4947 (los puedes sacar con el algoritmo QR del capítulo 17, o con el polinomio característico de 3×3), así que la distancia a **π** se multiplica por 0,875 cada semana. Se puede medir sin calcular autovalores:

```python
R_f = [[float(x) for x in fila] for fila in R]
pi_f = [float(x) for x in pi]


def distancia(u, v):
    return sum(abs(a - b) for a, b in zip(u, v))


p = [1.0, 0.0, 0.0]
distancias = []
for semana in range(60):
    p = mat_vec(R_f, p)
    distancias.append(distancia(p, pi_f))
print(round(distancias[59] / distancias[58], 4))  # => 0.8753
print([round(x, 4) for x in p])  # => [0.7937, 0.1587, 0.0476]
```

![Gráfica de las probabilidades de los tres estados frente a las semanas, de 0 a 104, saliendo de una fuente nueva. Con reparación, en trazo continuo: la de sana, en azul, baja de 1 a 0,79; la de degradada, en amarillo, sube de 0 a 0,154 en la semana 26 y se queda en 0,159; la de averiada, en negro, sube a 0,048. Tres líneas grises discontinuas marcan los valores estacionarios 50/63, 10/63 y 1/21. Sin reparación, en negro discontinuo, la probabilidad de averiada sube sin parar: 0,74 en la semana 52 y 0,95 en la 104.](figures/18-reliability-weeks.svg "Con reparación, el reparto converge al estacionario en unas 50 semanas; sin ella, todas las fuentes acaban averiadas")

## Perron-Frobenius y sus hipótesis

¿Tiene toda cadena un único reparto estacionario, al que se llega desde cualquier sitio? No, y los contraejemplos enseñan qué hace falta.

- **Una cadena que se parte en dos.** Si los estados se dividen en dos grupos que no se comunican, cada grupo tiene su propio estacionario y cualquier mezcla de los dos también lo es: el autovalor 1 es doble y el estado final depende de dónde se empezó. Es lo que pasa con la matriz identidad (nadie se mueve) o con dos flotas que no comparten taller.
- **Una cadena periódica.** Con dos estados que se intercambian siempre, P = [[0, 1], [1, 0]], el reparto (½, ½) es estacionario, pero si se empieza en (1, 0), **p**ₖ salta entre (1, 0) y (0, 1) para siempre. Los autovalores son 1 y −1, ambos de módulo 1, y el método de la potencia no converge (capítulo 15).
- **Un estado absorbente.** La cadena sin reparación tiene un único estacionario, (0, 0, 1), pero no es positivo: los estados S y D desaparecen.

**Definiciones.** Una cadena (o su matriz) es **irreducible** si desde cada estado se puede llegar a cualquier otro en algún número de pasos. Es **aperiódica** si, además, existe una potencia Pᵐ con todos los elementos estrictamente positivos (se dice entonces que la matriz es **primitiva**). Una condición suficiente práctica: si es irreducible y algún estado tiene probabilidad positiva de quedarse donde está (pᵢᵢ > 0), es aperiódica.

**Teorema (Perron-Frobenius, para matrices estocásticas; se da sin demostración).** Si P es irreducible, tiene un único reparto estacionario **π**, y todas sus componentes son estrictamente positivas. Si además es aperiódica, todos los demás autovalores tienen módulo estrictamente menor que 1, y **p**ₖ → **π** desde cualquier reparto inicial, con un error que baja como |λ₂|ᵏ.

La idea de la demostración del caso primitivo es la del método de la potencia: si una potencia de P tiene todos los elementos positivos, aplicarla mezcla un poco cualquier par de repartos, y la distancia entre dos repartos se reduce en un factor fijo cada m pasos; eso obliga a que todos converjan al mismo. El teorema general es de Oskar Perron (1907), para matrices de elementos estrictamente positivos, y de Georg Frobenius (1912), que lo extendió a las no negativas irreducibles, y es la base de muchos modelos económicos y demográficos, además de los de este capítulo. La cadena con reparación es irreducible (S → D → A → S) y aperiódica (los tres estados tienen probabilidad de quedarse), así que el teorema garantiza lo que se midió: un único **π** positivo y convergencia con |λ₂| = 0,875.

```python
def potencia_matriz(p, k):
    n = len(p)
    r = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for _ in range(k):
        r = [[sum(r[i][m] * p[m][j] for m in range(n)) for j in range(n)] for i in range(n)]
    return r


print(all(x > 0 for fila in potencia_matriz(R_f, 2) for x in fila))  # => True
intercambio = [[0.0, 1.0], [1.0, 0.0]]
print([mat_vec(potencia_matriz(intercambio, k), [1.0, 0.0]) for k in (10, 11)])  # => [[1.0, 0.0], [0.0, 1.0]]
```

R² ya tiene todos los elementos positivos (en dos semanas se puede ir de cualquier estado a cualquier otro), así que R es primitiva. La de intercambio, no: sus potencias alternan entre la identidad y ella misma.

## Tráfico web: el paseante aleatorio

Ahora un modelo de otra naturaleza. Una web pequeña tiene siete páginas, A a G, con los enlaces de la figura. Un **paseante aleatorio** empieza en una página cualquiera y, en cada paso, sigue uno de los enlaces de la página en la que está, elegido al azar con la misma probabilidad. ¿Qué fracción del tiempo pasa en cada página? Las páginas en las que pasa más tiempo son las que reciben enlaces de páginas en las que también se pasa mucho tiempo: es la idea de PageRank, que el capítulo 19 programa en serio. Esta red es la que usará.

![Grafo dirigido de siete páginas. A, B, C y D forman un bloque a la izquierda: A enlaza a B y a C; B enlaza a C y a D; C enlaza a A; D enlaza a C, a E y a G. A la derecha, E y F, rellenos de azul claro, se enlazan solo entre sí, de E a F y de F a E, por dos flechas curvas. Abajo, G, relleno de amarillo claro, recibe un enlace de D y no tiene ninguno de salida. En total hay diez enlaces.](figures/18-link-network.svg "La red de enlaces de referencia: G no enlaza a nadie (página colgante) y E y F forman una trampa de la que no se sale")

La matriz de transición M tiene, en la columna de cada página, 1/(número de enlaces salientes) en las filas de las páginas a las que enlaza: la columna de A tiene ½ en B y en C; la de D, ⅓ en C, E y G. Hay dos problemas a la vista:

- **G es una página colgante**: no enlaza a nadie, y su columna es toda de ceros. M no es estocástica, y la probabilidad que llega a G se pierde.
- **E y F forman una trampa**: el paseante que entra no sale nunca, y dentro alterna de E a F y de F a E, una cadena **periódica**.

```python
paginas = "ABCDEFG"
enlaces = {"A": "BC", "B": "CD", "C": "A", "D": "CEG", "E": "F", "F": "E", "G": ""}
n = len(paginas)
indice = {pag: i for i, pag in enumerate(paginas)}
M = [[0.0] * n for _ in range(n)]
for origen, destinos in enlaces.items():
    for destino in destinos:
        M[indice[destino]][indice[origen]] = 1 / len(destinos)

p = [1 / n] * n
for paso in range(60):
    p = mat_vec(M, p)
print(round(sum(p), 4), [round(x, 3) for x in p])  # => 0.5749 [0.002, 0.001, 0.002, 0.001, 0.266, 0.302, 0.0]
```

Tras 60 pasos, se ha perdido el 43 % de la probabilidad por G, y lo que queda está casi todo en E y F. Lo primero se arregla con una convención: el paseante que llega a una página sin enlaces salta a cualquier página al azar, es decir, la columna de G pasa a ser 1/7 en todas las filas. La matriz queda estocástica, pero la trampa sigue ahí:

```python
M_c = [fila[:] for fila in M]
for i in range(n):
    M_c[i][indice["G"]] = 1 / n
p = [1 / n] * n
for paso in range(1, 62):
    p = mat_vec(M_c, p)
    if paso in (60, 61):
        print(paso, round(sum(p), 4), [round(x, 3) for x in p])
```

```text
60 1.0 [0.012, 0.007, 0.011, 0.004, 0.467, 0.498, 0.001]
61 1.0 [0.011, 0.006, 0.011, 0.003, 0.5, 0.467, 0.001]
```

La probabilidad ya no se pierde, pero se acumula en la trampa y oscila: en el paso 60, F tiene 0,498 y E 0,467; en el 61, E tiene 0,5 y F 0,467. La cadena no es irreducible (de E no se llega a A) y la trampa es periódica: M_c tiene los autovalores 1 y −1, y no hay convergencia.

La solución de PageRank es el **teletransporte**: en cada paso, con probabilidad α el paseante sigue un enlace y con probabilidad 1 − α salta a una página cualquiera al azar. La matriz es

G = α·M_c + (1 − α)/n · **1**·**1**ᵀ

con α = 0,85, el **factor de amortiguamiento** de referencia. Todos los elementos de G son positivos (al menos (1 − α)/n = 0,0214), así que es primitiva y Perron-Frobenius garantiza un único **π** positivo y la convergencia. Hay más: los demás autovalores de G son α veces los de M_c (salvo el 1), así que |λ₂| ≤ α, y la convergencia es al menos como 0,85ᵏ, sea cual sea la red. Es un resultado conocido (lo demostraron Taher Haveliwala y Sepandar Kamvar en 2003) que aquí se comprueba midiendo:

```python
alfa = 0.85
G = [[alfa * M_c[i][j] + (1 - alfa) / n for j in range(n)] for i in range(n)]
p = [1 / n] * n
distancias = []
for paso in range(200):
    nuevo = mat_vec(G, p)
    distancias.append(distancia(nuevo, p))
    p = nuevo
print(round(distancias[100] / distancias[99], 3))  # => 0.85
print(dict(zip(paginas, (round(x, 4) for x in p))))  # => {'A': 0.1561, 'B': 0.0934, 'C': 0.1519, 'D': 0.0667, 'E': 0.2481, 'F': 0.2379, 'G': 0.0459}
```

El cociente entre pasos sucesivos se asienta en 0,85: aquí |λ₂| es exactamente α, porque M_c tiene el autovalor −1 de la trampa. El resultado: E y F siguen siendo las páginas con más visitas (24,8 % y 23,8 %), porque la trampa retiene al paseante hasta que se teletransporta; entre las demás, A y C reciben más que B y D porque forman el ciclo A → C → A y se enlazan mutuamente. G, que solo recibe un tercio de los enlaces de D, se queda con el 4,6 %. El capítulo 19 lo convierte en un programa que trabaja con matrices dispersas, decide cuándo parar y lo compara con la solución exacta.

## Con el ordenador: ¿merece la pena revisar las fuentes?

Volviendo a la flota: una revisión semanal (mirar el rizado con el osciloscopio, la temperatura de los condensadores) detecta una fuente degradada con probabilidad m y la cambia por una nueva antes de que falle. En la matriz, la columna de D pasa a tener m en la fila de S y 0,90 − m en la de D. ¿Cuánto mejoran la vida media y la disponibilidad con m = 0,1, 0,3 y 0,5? Basta con repetir los dos cálculos de antes:

```python
for m in (F(0), F(1, 10), F(3, 10), F(1, 2)):
    con_revision = [[F(97, 100), m, F(1, 2)],
                    [F(2, 100), F(9, 10) - m, F(0)],
                    [F(1, 100), F(1, 10), F(1, 2)]]
    q = [fila[:2] for fila in con_revision[:2]]
    vida = tiempo_hasta_absorcion(q)[0]
    pi = estacionaria(con_revision)
    print(str(m), str(vida), f"{float(pi[0] + pi[1]):.2%}", round(float(pi[2]) * 52, 2))
```

```text
0 40 95.24% 2.48
1/10 55 96.49% 1.82
3/10 70 97.22% 1.44
1/2 155/2 97.48% 1.31
```

(Al cambiar m cambia Q, así que la vida media sin reparación también cambia: ahora mide el tiempo hasta el primer fallo, con las revisiones incluidas.) Detectar un 30 % de las degradadas cada semana alarga la vida media de 40 a 70 semanas y baja el tiempo averiado de cada fuente de 2,5 a 1,4 semanas al año. Más allá de ahí la mejora se aplana: con m = 0,5, 77,5 semanas, porque la mitad de los fallos (0,01 de 0,03) vienen directamente de sana y ninguna revisión los ve. Ese es el tipo de cuenta que justifica, o no, el coste de las revisiones de un plan de mantenimiento, y es la que formaliza la norma IEC 61165, dedicada a aplicar las técnicas de Markov al análisis de fiabilidad.

## Resumen

- Una **cadena de Markov** salta entre estados con probabilidades que solo dependen del estado actual. Con la matriz de transición P (pᵢⱼ: de j a i), la distribución evoluciona como **p**ₖ₊₁ = P·**p**ₖ, y **p**ₖ = Pᵏ·**p**₀.
- Una matriz **estocástica** (elementos ≥ 0, columnas que suman 1) conserva los repartos de probabilidad, tiene siempre el autovalor 1 y ningún autovalor de módulo mayor que 1.
- Con estados **absorbentes**, la matriz fundamental N = (I − Q)⁻¹ da las visitas esperadas, y el tiempo medio hasta la absorción sale de resolver (I − Qᵀ)**t** = **1**.
- La **distribución estacionaria** **π** = P**π**, con Σπᵢ = 1, es el autovector de λ = 1. Se calcula con un sistema lineal (sustituyendo una ecuación por la de la suma) o con el método de la potencia, que converge con un factor |λ₂| por paso.
- **Perron-Frobenius**: si la cadena es irreducible, **π** es único y positivo; si además es aperiódica (alguna potencia de P es toda positiva), se llega a él desde cualquier reparto inicial. Las cadenas reducibles, periódicas o con estados absorbentes son los contraejemplos.
- En una red de enlaces, las páginas **colgantes** hacen perder probabilidad y las **trampas** la acumulan y la hacen oscilar. El **teletransporte** con factor α hace la matriz positiva y garantiza |λ₂| ≤ α.
- La disponibilidad de un equipo reparable sale del estacionario y coincide con MTBF/(MTBF + MTTR).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuáles de estas cadenas tienen un único estacionario al que se llega desde cualquier reparto inicial? (a) Tres estados en ciclo, 1 → 2 → 3 → 1, con probabilidad 1. (b) El mismo ciclo, pero en cada estado hay un 10 % de probabilidad de quedarse. (c) Dos estados, con P = [[0,5; 0], [0,5; 1]].</summary>

(a) Es irreducible (el ciclo recorre todos los estados) pero **periódica**, de periodo 3: un reparto concentrado en el estado 1 da la vuelta para siempre. El estacionario (⅓, ⅓, ⅓) es único, pero no se llega a él desde (1, 0, 0). Los autovalores son las tres raíces cúbicas de la unidad, todas de módulo 1 (es una matriz circulante, capítulo 16).

(b) Irreducible y con pᵢᵢ = 0,1 > 0: **aperiódica**. Único estacionario, (⅓, ⅓, ⅓) por simetría, y convergencia desde cualquier sitio. Es circulante, y sus autovalores son 0,1 + 0,9·w con w las raíces cúbicas de la unidad: 1 y dos complejos de módulo √(0,1² − 0,1·0,9 + 0,9²) = √0,73 = 0,854, que es la velocidad.

(c) El estado 2 es **absorbente** y la cadena no es irreducible: único estacionario, (0, 1), al que se llega desde cualquier sitio, pero no es positivo. Perron-Frobenius no se aplica, aunque el resultado es «bueno»: las hipótesis del teorema son suficientes, no necesarias.

```python
ciclo = [[0.1, 0.0, 0.9], [0.9, 0.1, 0.0], [0.0, 0.9, 0.1]]
p = [1.0, 0.0, 0.0]
for _ in range(100):
    p = mat_vec(ciclo, p)
print([round(x, 6) for x in p], round(abs(0.1 + 0.9 * complex(-0.5, 3 ** 0.5 / 2)), 4))  # => [0.333333, 0.333333, 0.333333] 0.8544
```
</details>

<details class="ej" markdown="1">
<summary>2. En la cadena sin reparación, calcula con la matriz fundamental cuántas semanas pasa de media una fuente nueva en el estado degradado antes de fallar, y qué probabilidad tiene de fallar pasando por degradada (y no directamente desde sana).</summary>

La matriz fundamental es N = (I − Q)⁻¹. Con fracciones, I − Q = [[3/100, 0], [−2/100, 1/10]], triangular, y su inversa sale a mano: N = [[100/3, 0], [20/3, 10]]. El elemento (D, S), 20/3 ≈ 6,67, es el número esperado de semanas en D saliendo de S; el (S, S), 100/3 ≈ 33,3, las semanas en S. Suman 40, la vida media.

La probabilidad de fallar desde D es 0,10 por cada semana que se pasa en D, así que la probabilidad de que el fallo venga de D es 0,10 por las semanas esperadas en D: 0,10·20/3 = 2/3. Y desde S directamente, 0,01·100/3 = 1/3. Suman 1, como tiene que ser (alguna vez falla).

```python
N = [[F(100, 3), F(0)], [F(20, 3), F(10)]]
identidad_menos_q = [[1 - Q[0][0], -Q[0][1]], [-Q[1][0], 1 - Q[1][1]]]
producto = [[sum(identidad_menos_q[i][k] * N[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
print(producto == [[1, 0], [0, 1]], str(F(1, 10) * N[1][0]), str(F(1, 100) * N[0][0]))  # => True 2/3 1/3
```

Dos de cada tres fallos pasan antes por la degradación: son los que una revisión puede evitar, y por eso en la última sección las revisiones mejoran tanto.
</details>

<details class="ej" markdown="1">
<summary>3. En la red de enlaces, la página D quiere subir en el ranking y pide a C que la enlace (C pasaría a enlazar a A y a D). Calcula el nuevo reparto con α = 0,85. ¿Quién gana y quién pierde? ¿Por qué lo que más crece no es D?</summary>

Basta con cambiar los enlaces de C y repetir el cálculo:

```python
def reparto(enlaces, alfa=0.85, pasos=300):
    m = [[0.0] * n for _ in range(n)]
    for origen, destinos in enlaces.items():
        for destino in destinos or paginas:
            m[indice[destino]][indice[origen]] = 1 / len(destinos or paginas)
    g = [[alfa * m[i][j] + (1 - alfa) / n for j in range(n)] for i in range(n)]
    p = [1 / n] * n
    for _ in range(pasos):
        p = mat_vec(g, p)
    return dict(zip(paginas, (round(x, 4) for x in p)))


print(reparto(enlaces))  # => {'A': 0.1561, 'B': 0.0934, 'C': 0.1519, 'D': 0.0667, 'E': 0.2481, 'F': 0.2379, 'G': 0.0459}
print(reparto(enlaces | {"C": "AD"}))  # => {'A': 0.0786, 'B': 0.0619, 'C': 0.118, 'D': 0.105, 'E': 0.2972, 'F': 0.2811, 'G': 0.0582}
```

(La función trata las páginas sin enlaces como si enlazasen a todas, la misma convención de antes.) D gana un 57 %, de 0,067 a 0,105, y pasa del sexto puesto al cuarto. Pero lo que más crece en términos absolutos son E y F, que ganan entre las dos 0,059, y G, que pasa de 0,046 a 0,058: D reparte lo que recibe entre C, E y G, así que dos tercios de lo que se le da a D acaban en la trampa y en la página colgante. Quien paga es A, que se queda en la mitad (de 0,156 a 0,079): C era su único apoyo y ahora le da solo la mitad, y con A pierde también B, que solo recibía de A. El efecto de un enlace depende de toda la red, no solo del enlace añadido, y no se puede prever sin resolver el sistema entero.
</details>
