# Qué es la probabilidad

Una línea de montaje saca placas, y el 2 % sale con algún defecto. Esa frase parece clara hasta que intentas usarla. ¿Quiere decir que de cada cien placas exactamente dos están mal? No: un lote de cien puede no tener ninguna y otro tener cinco. ¿Quiere decir algo sobre *esta* placa, la que tienes en la mano? Sí, pero no lo mismo que sobre la línea entera. Y cuando la prueba en línea marca una placa como mala, ¿cuánto te debes creer a la prueba? (Esa pregunta, que casi todo el mundo contesta mal, es el capítulo 3.)

La probabilidad es el lenguaje que convierte frases como «el 2 % sale mal» en cuentas que se pueden comprobar. En este capítulo vas a ver de dónde sale ese número (las dos lecturas que se le dan, frecuencia y grado de creencia), cómo se formaliza con **experimentos**, **sucesos** y los **axiomas de Kolmogórov**, y cómo se comprueba casi todo **simulando** con `random`. Verás también que una simulación da cifras con error, cuánto error y cómo hacerla reproducible con una **semilla**, y dos problemas en los que la intuición falla de forma casi universal. Al final está el mapa del libro.

## Dos lecturas de un mismo número

Hay dos maneras de entender «la probabilidad de que una placa salga defectuosa es 0,02», y las dos se usan a diario.

La **lectura frecuentista** dice que, si repites el experimento muchas veces en las mismas condiciones, la proporción de veces que ocurre el suceso se acerca a 0,02. Es una afirmación sobre la línea de montaje, no sobre una placa: tiene sentido para cosas que se repiten (placas, paquetes de red, tiradas de un dado) y se puede comprobar contando.

La **lectura bayesiana** (o subjetiva) dice que 0,02 es el grado de creencia razonable, dada la información que tienes, de que esta placa concreta esté mal. Sirve también para cosas que no se repiten: la probabilidad de que el fallo de un servidor que viste ayer venga del disco y no de la memoria, o de que el valor de una resistencia de un lote nuevo esté dentro de tolerancia antes de haber medido ninguna. Cuando llega información nueva (una medida, el resultado de una prueba), la creencia se actualiza con una regla precisa, la de Bayes (capítulo 3).

Las dos lecturas no compiten en las cuentas: obedecen exactamente las mismas reglas, que son las de este capítulo. Discrepan en qué preguntas se pueden hacer. Un frecuentista no habla de «la probabilidad de que la tasa de defectos sea mayor que el 3 %», porque la tasa es un número fijo, desconocido pero no aleatorio; un bayesiano sí, y es la base de la estadística bayesiana (capítulo 16). La parte III del libro trabaja con las dos y explica cuándo dan respuestas distintas.

## Simular para ver

Antes de definir nada, mira cómo se comporta el azar. El módulo `random` de la biblioteca estándar genera números que se comportan como si fueran aleatorios (el capítulo 6 explica cómo, y qué quiere decir «se comportan como»). En este libro nunca se usa el generador global (`random.random()` a secas), sino uno propio con una **semilla** fija, `random.Random(2026)`: así los resultados son los mismos cada vez que ejecutas el código y coinciden con los del texto.

Tira un dado sesenta veces y cuenta:

```python
import math
import random
from collections import Counter
from fractions import Fraction

rng = random.Random(2026)
tiradas = [rng.randint(1, 6) for _ in range(60)]
cuenta = Counter(tiradas)
print([cuenta[cara] for cara in range(1, 7)])  # => [10, 4, 12, 10, 13, 11]
```

Si el dado es justo, cada cara debería salir «más o menos» diez veces. El 2 sale cuatro veces y el 5, trece. ¿Está trucado el dado? No: con sesenta tiradas, desviaciones así son normales, y decidir cuándo una desviación deja de serlo es el problema de los contrastes de hipótesis (capítulo 14). Lo que sí pasa es que la **frecuencia relativa**, la proporción de tiradas en que sale una cara, se estabiliza al tirar más:

```python
def frecuencia_de_seis(n, semilla=2026):
    rng = random.Random(semilla)
    seises = sum(rng.randint(1, 6) == 6 for _ in range(n))
    return seises / n


for n in (60, 600, 6000, 60000):
    print(n, round(frecuencia_de_seis(n), 4))
```

```text
60 0.1833
600 0.17
6000 0.1607
60000 0.1636
```

Las frecuencias se acercan a 1/6 ≈ 0,1667, cada vez con menos vaivén. Con las placas pasa lo mismo. Cada placa es defectuosa con probabilidad 0,02, independientemente de las demás (una hipótesis: el capítulo 3 define independencia y explica por qué en una línea real puede fallar), y la proporción de defectuosas entre las n primeras va así:

```python
P_DEFECTUOSA = 0.02


def proporcion_defectuosas(n, semilla=2026):
    rng = random.Random(semilla)
    return sum(rng.random() < P_DEFECTUOSA for _ in range(n)) / n


print([proporcion_defectuosas(n) for n in (10, 100, 1000, 10000)])  # => [0.0, 0.0, 0.019, 0.0191]
print(proporcion_defectuosas(100_000))  # => 0.02062
```

La comparación `rng.random() < 0.02` es el truco básico de toda simulación: `random()` da un número uniforme en [0, 1), y la probabilidad de que caiga por debajo de 0,02 es 0,02. Las cien primeras placas salen todas buenas, lo cual no tiene nada de raro (es probable que pase: el ejercicio 2 lo calcula), y a partir de unos miles la proporción ronda el 2 %.

![Gráfica de la proporción de placas defectuosas entre las n primeras, con n en escala logarítmica de 10 a 100.000 en el eje horizontal y la proporción de 0 a 0,14 en el vertical. Tres curvas, una por semilla (2026, 2027 y 2028), empiezan dando saltos grandes: la de 2026 vale 0 hasta pasadas las cien placas, y las de 2027 y 2028 empiezan en 0,10 y llegan a 0,125 con pocas decenas de placas. Las tres se van juntando alrededor de una recta horizontal discontinua en 0,02, la probabilidad de la línea, y a partir de unas 10.000 placas están a menos de 0,002 de ella.](figures/01-prob-running-frequency.svg "La frecuencia relativa de placas defectuosas con tres semillas: cuanto más larga la serie, más cerca de 0,02")

Que la frecuencia se acerque a la probabilidad no es una definición sino un teorema, la **ley de los grandes números** (capítulo 10), que se demuestra a partir de las reglas de este capítulo. Tampoco dice que la frecuencia acabe valiendo exactamente 0,02, ni que se acerque de forma monótona: la curva sube y baja. Dice que la probabilidad de alejarse más de cualquier margen fijado tiende a cero.

## Experimentos, resultados y sucesos

Para razonar sin simular hace falta vocabulario. Un **experimento aleatorio** es cualquier proceso cuyo resultado no puedes predecir pero cuyos resultados posibles conoces: tirar dos dados, fabricar una placa, esperar el siguiente paquete. El conjunto de todos los resultados posibles es el **espacio muestral**, Ω. Un **suceso** es un conjunto de resultados, un subconjunto de Ω: «la suma de los dos dados es 7» es el conjunto de las seis parejas que suman 7.

Con dos dados, Ω tiene 36 parejas ordenadas (primer dado, segundo dado). En Python, los sucesos son conjuntos y las operaciones entre sucesos son las de los conjuntos:

```python
OMEGA = {(a, b) for a in range(1, 7) for b in range(1, 7)}
suma_7 = {w for w in OMEGA if w[0] + w[1] == 7}
algun_seis = {w for w in OMEGA if 6 in w}
dobles = {w for w in OMEGA if w[0] == w[1]}
print(len(OMEGA), len(suma_7), len(algun_seis), len(dobles))  # => 36 6 11 6
print(len(suma_7 | algun_seis), len(suma_7 & algun_seis), len(OMEGA - algun_seis))  # => 15 2 25
print(suma_7 & dobles == set())  # => True
```

La **unión** A ∪ B («ocurre A o B, o los dos») es `|`; la **intersección** A ∩ B («ocurren los dos») es `&`; el **complementario** Aᶜ («no ocurre A») es `OMEGA - A`. Dos sucesos son **incompatibles** (o disjuntos) si no pueden ocurrir a la vez: su intersección es el conjunto vacío ∅, como «suma 7» y «dobles» (un doble suma un número par).

Fíjate en que los resultados son parejas **ordenadas**: (1, 6) y (6, 1) son distintos. Si contaras «un 1 y un 6» como un solo resultado, tendrías 21 resultados en vez de 36, y ya no serían igual de probables (el doble (6, 6) solo sale de una forma; «un 1 y un 6», de dos). Elegir bien el espacio muestral es la mitad del trabajo, y el error de contar mal el orden es tan frecuente que el capítulo 2 le dedica una sección.

## Los axiomas de Kolmogórov

Una **probabilidad** es una regla que asigna a cada suceso A un número P(A) y que cumple tres condiciones. Son los **axiomas** que Andréi Kolmogórov publicó en 1933 (*Grundbegriffe der Wahrscheinlichkeitsrechnung*) y que siguen siendo la base de toda la teoría:

1. P(A) ≥ 0 para todo suceso A.
2. P(Ω) = 1: algo tiene que ocurrir.
3. Si A₁, A₂, … son incompatibles dos a dos, P(A₁ ∪ A₂ ∪ …) = P(A₁) + P(A₂) + …: la probabilidad de la unión de sucesos disjuntos es la suma de sus probabilidades. (El axioma pide esto también para una cantidad infinita numerable de sucesos; hará falta en el capítulo 4, con la geométrica y la Poisson, que tienen infinitos valores posibles.)

Eso es todo. No dicen qué número tiene cada suceso, solo cómo tienen que encajar los números entre sí. Las dos lecturas de la sección anterior cumplen los tres axiomas: las frecuencias relativas son no negativas, la de Ω es 1 y las de sucesos disjuntos se suman; y las creencias que no los cumplen permiten construir apuestas en las que pierdes siempre (el argumento del «libro holandés» de Ramsey y De Finetti, que no se demuestra aquí).

De los axiomas salen todas las reglas que usarás. Tres demostraciones cortas:

- **Complementario**: A y Aᶜ son disjuntos y su unión es Ω, así que P(A) + P(Aᶜ) = P(Ω) = 1, y **P(Aᶜ) = 1 − P(A)**. En particular, P(∅) = 1 − P(Ω) = 0.
- **Monotonía**: si A ⊂ B, B es la unión disjunta de A y B − A, así que P(B) = P(A) + P(B − A) ≥ P(A). Como todo suceso está dentro de Ω, P(A) ≤ 1.
- **Unión de dos sucesos cualesquiera** (inclusión-exclusión): A ∪ B es la unión disjunta de A y B − A, y B es la unión disjunta de A ∩ B y B − A. Restando, **P(A ∪ B) = P(A) + P(B) − P(A ∩ B)**. Sumar P(A) y P(B) cuenta dos veces la intersección, y hay que quitarla una vez.

Cuando Ω es finito y todos los resultados son igual de probables (dos dados justos, una baraja bien mezclada), los axiomas obligan a que cada resultado valga 1/|Ω| y a que P(A) = |A|/|Ω|: casos favorables entre casos posibles, la **regla de Laplace**. Con `Fraction` las cuentas salen exactas:

```python
def prob(suceso):
    return Fraction(len(suceso), len(OMEGA))


print(prob(suma_7), prob(algun_seis), prob(dobles))  # => 1/6 11/36 1/6
print(prob(OMEGA - algun_seis) == 1 - prob(algun_seis))  # => True
union = prob(suma_7 | algun_seis)
print(union, union == prob(suma_7) + prob(algun_seis) - prob(suma_7 & algun_seis))  # => 5/12 True
```

La regla de Laplace es un caso particular, no la definición. La suma de dos dados tiene once valores (de 2 a 12) que no son igual de probables: P(suma = 7) = 6/36 y P(suma = 2) = 1/36. Si aplicaras Laplace a los once valores, saldría 1/11 para cada uno, y la simulación te desmentiría enseguida:

```python
P_SUMA = {s: prob({w for w in OMEGA if sum(w) == s}) for s in range(2, 13)}
print(sum(P_SUMA.values()), P_SUMA[2], P_SUMA[7])  # => 1 1/36 1/6
rng = random.Random(2026)
N = 36_000
sumas = Counter(rng.randint(1, 6) + rng.randint(1, 6) for _ in range(N))
print(sumas[2], sumas[7], round(N / 11))  # => 996 6036 3273
```

Con 36.000 tiradas, la suma 7 sale 6036 veces (6000 esperadas) y la suma 2, 996 (1000 esperadas); ninguna se acerca a las 3273 de «once valores igual de probables». Una placa tampoco es igual de probable buena que mala: su espacio muestral tiene dos resultados, con probabilidades 0,98 y 0,02, y los axiomas no tienen nada que objetar.

![Diagrama de barras de la suma de dos dados, con los valores de 2 a 12 en el eje horizontal y la probabilidad de 0 a 0,18 en el vertical. Las barras azules son las frecuencias relativas de 36.000 tiradas simuladas con la semilla 2026 y los puntos negros, las probabilidades exactas: 1/36 para 2 y 12, 2/36 para 3 y 11, y así subiendo de 1/36 en 1/36 hasta 6/36 para 7, el máximo, en forma de triángulo. Cada barra llega casi exactamente a su punto. Una línea horizontal amarilla discontinua en 1/11 ≈ 0,091 marca lo que daría tomar los once valores como igual de probables, que no coincide con ninguna barra salvo de paso, entre 4 y 5 y entre 9 y 10.](figures/01-prob-two-dice.svg "La suma de dos dados: frecuencias simuladas (barras) y probabilidades exactas (puntos); los once valores no son igual de probables")

## Cuánto se equivoca una simulación

La proporción de defectuosas con cien mil placas salió 0,02062, no 0,02. Si no conocieras la probabilidad y la estimaras simulando (es lo que harás cuando el problema sea demasiado difícil de calcular), ¿cuánto te podrías fiar de la tercera cifra? Repite la estimación muchas veces, con secuencias distintas, y mira cuánto varía:

```python
def dispersion(valores):
    m = sum(valores) / len(valores)
    return math.sqrt(sum((v - m) ** 2 for v in valores) / (len(valores) - 1))


rng = random.Random(2026)
for N in (100, 1000, 10000):
    estimaciones = [sum(rng.random() < P_DEFECTUOSA for _ in range(N)) / N for _ in range(200)]
    teorica = math.sqrt(P_DEFECTUOSA * (1 - P_DEFECTUOSA) / N)
    print(N, round(dispersion(estimaciones), 4), round(teorica, 4))
```

```text
100 0.0151 0.014
1000 0.0039 0.0044
10000 0.0014 0.0014
```

`dispersion` es la desviación típica de las doscientas estimaciones (el capítulo 7 la define y el 12 explica el n − 1). La segunda columna es la fórmula √(p·(1 − p)/N), que demostrarás en el capítulo 9; de momento basta ver que la simulación la confirma, con sus propias fluctuaciones (doscientas repeticiones tampoco son infinitas). La lección práctica:

- El error típico de una probabilidad estimada con N simulaciones es del orden de **√(p·(1 − p)/N)**. Baja como **1/√N**: para dividir el error entre diez hacen falta cien veces más simulaciones.
- Para un suceso raro, lo que importa es el error **relativo**, √((1 − p)/(p·N)) ≈ 1/√(p·N): hace falta que el suceso ocurra muchas veces. Con p = 0,02 y N = 10.000, el suceso ocurre unas 200 veces y el error relativo es del 7 %. Para probabilidades de 10⁻⁵ el método directo es inviable, y el capítulo 11 enseña a esquivarlo.
- Una cifra simulada sin su error no dice nada. En el libro, cada una va con su error o con una comparación que lo respete: `abs(estimado - 0.02) < 0.003`, nunca la igualdad.

## Semillas y reproducibilidad

Un generador pseudoaleatorio es un algoritmo determinista: parte de un estado inicial, la **semilla**, y cada número sale del anterior con una cuenta fija. Con la misma semilla, la secuencia es la misma bit a bit:

```python
a, b = random.Random(2026), random.Random(2026)
print([a.random() for _ in range(3)] == [b.random() for _ in range(3)])  # => True
print(random.Random(2026).random() == random.Random(2027).random())  # => False
print(round(random.Random(2026).random(), 6))  # => 0.11912
```

El generador de `random` es el **Mersenne Twister** (MT19937), y CPython garantiza que una semilla entera da la misma secuencia de `random()` entre versiones (la documentación del módulo lo promete para `random()`; otros métodos se han cambiado alguna vez, con aviso). Las reglas que sigue este libro, y que te conviene seguir en tus tests:

- **Un generador propio por simulación**, `rng = random.Random(semilla)`, pasado como argumento a las funciones que lo necesiten. El generador global lo comparte todo el programa: cualquier biblioteca que lo use cambia tu secuencia.
- **Si necesitas secuencias independientes** (dos semillas para comparar, varias réplicas), semillas distintas y explícitas: 2026, 2027, 2028. Es lo que hace la figura de la frecuencia relativa.
- **Nada que dependa del proceso**: el `hash()` de una cadena y el orden de un `set` de cadenas cambian cada vez que arranca Python (aleatorización del hash, capítulo 7 de *Estructuras de datos y algoritmos*). Una simulación que recorre un `set` de nombres no es reproducible aunque tenga semilla.
- **Las cifras con muchos decimales dependen de la plataforma** si pasan por `math.exp` o `math.log`, cuyo último bit puede cambiar entre bibliotecas matemáticas. Compara con un margen.
- **Para seguridad, nada de esto**: Mersenne Twister es predecible: 624 salidas seguidas de 32 bits bastan para reconstruir su estado y adivinar todas las siguientes. Contraseñas, *tokens* y claves salen del módulo `secrets`, que usa el generador criptográfico del sistema operativo (capítulo 6).

Una semilla fija en un test hace que un fallo se pueda reproducir; pero si el test solo pasa con *esa* semilla, no prueba nada. Ejecútalo de vez en cuando con otras.

## Dónde falla la intuición

La probabilidad tiene fama de traicionera, y con razón: hay problemas sencillos de enunciar en los que casi todo el mundo, incluidos muchos matemáticos, da una respuesta equivocada con total seguridad. Simular es la forma más barata de salir de dudas.

### Monty Hall

En un concurso hay tres puertas; detrás de una hay un coche y detrás de las otras dos, nada. Eliges una puerta. El presentador, que sabe dónde está el coche, abre siempre otra puerta que no lo tiene, y te ofrece cambiar a la que queda cerrada. ¿Te conviene cambiar?

La respuesta habitual es que da igual: quedan dos puertas, la mitad para cada una. Simúlalo, programando las reglas tal cual (el presentador nunca abre la tuya ni la del coche; si puede elegir entre dos, elige al azar):

```python
def monty_hall(cambiar, rng):
    coche, eleccion = rng.randrange(3), rng.randrange(3)
    abre = rng.choice([p for p in range(3) if p not in (coche, eleccion)])
    if cambiar:
        eleccion = next(p for p in range(3) if p not in (eleccion, abre))
    return eleccion == coche


rng = random.Random(2026)
N = 30_000
quedarse = sum(monty_hall(False, rng) for _ in range(N)) / N
cambiando = sum(monty_hall(True, rng) for _ in range(N)) / N
print(round(quedarse, 3), round(cambiando, 3))  # => 0.333 0.67
print(abs(quedarse - 1 / 3) < 0.01, abs(cambiando - 2 / 3) < 0.01)  # => True True
```

Cambiar gana dos de cada tres veces. El razonamiento, una vez visto, es corto: tu primera elección acierta con probabilidad 1/3, y lo que haga después el presentador no cambia eso, porque siempre puede abrir una puerta vacía. Si acertaste (1/3), cambiar pierde; si fallaste (2/3), el coche está en una de las otras dos, el presentador abre la vacía y cambiar gana. Lo que rompe la intuición es que la puerta que abre el presentador **no es aleatoria**: depende de dónde está el coche, y esa dependencia transporta información. Si el presentador abriera una puerta al azar y diera la casualidad de que no está el coche, entonces sí daría igual (ejercicio 3). El capítulo 3 lo rehace con la regla de Bayes.

### El cumpleaños, como adelanto

En una reunión de 23 personas, ¿qué probabilidad hay de que dos cumplan años el mismo día? Casi todo el mundo dice que poca, porque piensa en que alguien cumpla años el día *de él*: 22 personas para 365 días. Pero lo que se pregunta es si *alguna* pareja coincide, y con 23 personas hay 253 parejas:

```python
def hay_coincidencia(personas, rng):
    vistos = set()
    for _ in range(personas):
        dia = rng.randrange(365)
        if dia in vistos:
            return True
        vistos.add(dia)
    return False


rng = random.Random(2026)
N = 20_000
estimada = sum(hay_coincidencia(23, rng) for _ in range(N)) / N
print(round(estimada, 3), abs(estimada - 0.507) < 0.012)  # => 0.51 True
```

Algo más de la mitad. (El 0,507 de la comparación es el valor exacto, que el capítulo 7 de *Estructuras de datos y algoritmos* calculó para las colisiones de una tabla hash y el capítulo 2 de este libro deduce contando.) El mismo efecto hace que los identificadores aleatorios choquen mucho antes de lo que parece: el capítulo 2 calcula cuántos UUID hacen falta para que eso importe.

## El mapa del libro

El libro tiene cinco partes, y cada una se apoya en la anterior:

![Diagrama de bloques con las cinco partes del libro, de arriba abajo. Parte I, Probabilidad (capítulos 1 a 6: sucesos, contar, Bayes, variables discretas y continuas, generadores). Debajo, la parte II, Varias variables y teoremas límite (7 a 11: esperanza, covarianza, sumas, teorema central del límite, Monte Carlo). De la parte II salen dos flechas: a la izquierda, a la parte III, Estadística (12 a 16: estimar, intervalos, contrastes, regresión, Bayes), y a la derecha, a la parte IV, Procesos aleatorios y ruido (17 a 22: autocorrelación, espectro, ruido, colas, paseos). De las partes III y IV salen flechas que se juntan en la parte V, Estimación (23 y 24: Wiener y Kalman).](figures/01-prob-book-map.svg "Las cinco partes del libro: la estadística y los procesos aleatorios se apoyan en las dos primeras, y la estimación en las dos ramas")

- **I. Probabilidad** (capítulos 1–6): este capítulo; contar con método (capítulo 2); la probabilidad condicionada y la regla de Bayes (capítulo 3); las variables aleatorias discretas, como el número de placas defectuosas de un lote (capítulo 4), y continuas, como la tensión de un sensor (capítulo 5); y el proyecto de programar y poner a prueba tus propios generadores de números aleatorios (capítulo 6).
- **II. Varias variables y teoremas límite** (7–11): esperanza y varianza; varias variables a la vez, covarianza y correlación; la suma de variables y la propagación de errores, con el divisor de una referencia de tensión; la ley de los grandes números y el teorema central del límite, que explican por qué la normal aparece en todas partes (y cuándo no); y el proyecto de un motor de Monte Carlo.
- **III. Estadística** (12–16): estimar parámetros a partir de datos (máxima verosimilitud), intervalos de confianza y *bootstrap*, contrastes de hipótesis (el test A/B de una web, el lote nuevo de componentes y los errores de interpretación del p-valor), la incertidumbre de una regresión (la Pt100 de *Álgebra lineal*) y la estadística bayesiana.
- **IV. Procesos aleatorios y ruido** (17–22): señales aleatorias, autocorrelación y densidad espectral, el ruido térmico y de disparo y cómo atraviesa un filtro, el proceso de Poisson y las colas (un servidor que recibe 80 peticiones por segundo), los paseos aleatorios y el movimiento browniano, y el proyecto de un simulador de colas por eventos.
- **V. Estimación** (23–24): combinar medidas con ruido de forma óptima, el filtro de Wiener y, como proyecto final, el filtro de Kalman que sigue la posición y la velocidad de un motor a partir de las cuentas de su encoder.

Todo se programa a la vista con la biblioteca estándar de Python, y cada resultado se simula antes o después de demostrarlo. Lo que necesitas de los libros anteriores (derivadas e integrales de *Cálculo*, matrices y autovalores de *Álgebra lineal*, Runge-Kutta de *Ecuaciones diferenciales*) se recuerda cuando hace falta.

## Con el ordenador

Un cliente compra lotes de 50 placas y exige que ninguna salga defectuosa. Con un 2 % de defectuosas, independientes entre sí, ¿qué fracción de lotes cumple? La cuenta exacta usa una regla que el capítulo 3 justifica (para sucesos independientes, la probabilidad de que ocurran todos es el producto): cada placa es buena con probabilidad 0,98, y las cincuenta lo son con probabilidad 0,98⁵⁰. Simulado, con su error:

```python
LOTE = 50


def lote_limpio(rng):
    return all(rng.random() >= P_DEFECTUOSA for _ in range(LOTE))


exacta = (1 - P_DEFECTUOSA) ** LOTE
rng = random.Random(2026)
N = 20_000
simulada = sum(lote_limpio(rng) for _ in range(N)) / N
error = math.sqrt(exacta * (1 - exacta) / N)
print(round(exacta, 4), round(simulada, 4), round(error, 4))  # => 0.3642 0.3624 0.0034
print(abs(simulada - exacta) < 3 * error)  # => True
```

Solo un 36 % de los lotes sale limpio: un 2 % por placa parece poco, pero cincuenta oportunidades de fallar lo multiplican. La simulación se separa de la exacta en 0,0018, la mitad de su error típico de 0,0034. La misma cuenta, al revés, dice qué tasa de defectos haría falta para que el 95 % de los lotes saliera limpio:

```python
p_necesaria = 1 - 0.95 ** (1 / LOTE)
print(f"{p_necesaria:.5f}", round((1 - p_necesaria) ** LOTE, 6))  # => 0.00103 0.95
```

Un 0,1 % de defectuosas, veinte veces menos que ahora. Es el tipo de número que conviene tener antes de aceptar un contrato. El capítulo 4 lo generaliza con la distribución binomial (cuántas placas defectuosas trae un lote, no solo si trae alguna) y con la hipergeométrica, para cuando el cliente no prueba todo el lote sino una muestra.

## Resumen

- La probabilidad se lee como **frecuencia** a largo plazo de algo que se repite o como **grado de creencia** dada la información. Las dos obedecen las mismas reglas; discrepan en qué preguntas tienen sentido.
- Un **experimento aleatorio** tiene un **espacio muestral** Ω de resultados; un **suceso** es un subconjunto de Ω, y unión, intersección y complementario son las operaciones de conjuntos.
- Los **axiomas de Kolmogórov**: P(A) ≥ 0, P(Ω) = 1, y la probabilidad de una unión de sucesos disjuntos es la suma. De ellos salen P(Aᶜ) = 1 − P(A), P(∅) = 0, P(A) ≤ 1 y P(A ∪ B) = P(A) + P(B) − P(A ∩ B).
- Casos favorables entre casos posibles (Laplace) vale solo si los resultados son igual de probables; los once valores de la suma de dos dados no lo son.
- Una probabilidad estimada con N simulaciones tiene un error típico de unos √(p·(1 − p)/N): baja como 1/√N. Cada cifra simulada va con su error.
- Un generador con semilla fija (`random.Random(2026)`) da la misma secuencia siempre; usa uno propio por simulación, nada que dependa del proceso (`hash`, orden de un `set` de cadenas) y `secrets` para lo que deba ser impredecible.
- La intuición falla cuando hay información escondida en cómo se obtuvo un dato (Monty Hall) o cuando hay muchas más combinaciones de las que parece (el cumpleaños). Simular saca de dudas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Lanzas tres monedas. Escribe el espacio muestral, calcula con la regla de Laplace la probabilidad de «al menos dos caras» y comprueba P(A ∪ B) = P(A) + P(B) − P(A ∩ B) con A = «la primera es cara» y B = «la última es cara».</summary>

El espacio muestral son las 2³ = 8 secuencias ordenadas de cara (C) y cruz (X), todas igual de probables si las monedas son justas. Con conjuntos y `Fraction`:

```python
from itertools import product

MONEDAS = set(product("CX", repeat=3))
al_menos_dos = {w for w in MONEDAS if w.count("C") >= 2}
A = {w for w in MONEDAS if w[0] == "C"}
B = {w for w in MONEDAS if w[2] == "C"}


def p(s):
    return Fraction(len(s), len(MONEDAS))


print(len(MONEDAS), p(al_menos_dos))  # => 8 1/2
print(p(A | B), p(A) + p(B) - p(A & B))  # => 3/4 3/4
```

«Al menos dos caras» son CCC, CCX, CXC y XCC: 4 de 8. Para la unión, P(A) = P(B) = 1/2 y A ∩ B («primera y última cara») tiene dos resultados, CCC y CXC, así que P(A ∩ B) = 1/4 y P(A ∪ B) = 1/2 + 1/2 − 1/4 = 3/4. Lo comprueba también el complementario: A ∪ B no ocurre solo si la primera y la última son cruz (XCX y XXX), 2 de 8, y 1 − 1/4 = 3/4.
</details>

<details class="ej" markdown="1">
<summary>2. En la simulación de las placas, las cien primeras salieron todas buenas. ¿Es raro? Calcula la probabilidad exacta de que cien placas seguidas salgan buenas y compruébala simulando, con su error.</summary>

Con defectos independientes, la probabilidad de que las cien sean buenas es 0,98¹⁰⁰ (la regla del producto del capítulo 3, la misma que en «Con el ordenador»):

```python
exacta_100 = 0.98 ** 100
rng = random.Random(2026)
N = 20_000
simulada_100 = sum(all(rng.random() >= 0.02 for _ in range(100)) for _ in range(N)) / N
error_100 = math.sqrt(exacta_100 * (1 - exacta_100) / N)
print(round(exacta_100, 4), round(simulada_100, 4))  # => 0.1326 0.1295
print(abs(simulada_100 - exacta_100) < 3 * error_100)  # => True
```

Un 13 %: pasa más o menos una de cada siete veces. No es raro, y la lección es que cien placas sin defectos no permiten concluir que la tasa sea cero, ni siquiera que sea menor que el 2 %. Cuánto se puede concluir de una racha sin fallos es la «regla del 3» del capítulo 2 de *Fiabilidad y reparación*, que el capítulo 16 de este libro rehace con Bayes.
</details>

<details class="ej" markdown="1">
<summary>3. Cambia el Monty Hall: el presentador no sabe dónde está el coche y abre al azar una de las dos puertas que no elegiste. Si abre la del coche, la partida no cuenta. En las partidas que cuentan, ¿conviene cambiar? Simúlalo y explica la diferencia.</summary>

Basta con que la puerta que se abre no dependa del coche, y con descartar las partidas en que el presentador lo descubre:

```python
def monty_ignorante(cambiar, rng):
    coche, eleccion = rng.randrange(3), rng.randrange(3)
    abre = rng.choice([p for p in range(3) if p != eleccion])
    if abre == coche:
        return None
    if cambiar:
        eleccion = next(p for p in range(3) if p not in (eleccion, abre))
    return eleccion == coche


rng = random.Random(2026)
validas = [r for r in (monty_ignorante(True, rng) for _ in range(30_000)) if r is not None]
gana_cambiando = sum(validas) / len(validas)
print(abs(len(validas) / 30_000 - 2 / 3) < 0.01, abs(gana_cambiando - 0.5) < 0.012)  # => True True
```

Un tercio de las partidas se anula (el presentador abre la del coche) y, en las que quedan, cambiar gana la mitad de las veces: ahora sí da igual. La diferencia está en la información. En el concurso original, el presentador está obligado a evitar el coche; cuando elegiste mal (2/3 de las veces), su elección está forzada y te señala la puerta buena por eliminación. El presentador ignorante no te dice nada sobre el coche: que su puerta estuviera vacía es una casualidad que elimina, por igual, partidas en las que tu puerta era buena y en las que era mala. El mismo dato («la puerta abierta está vacía») vale distinto según el **proceso que lo produjo**, y el capítulo 3 lo convierte en cuentas con la regla de Bayes.
</details>
