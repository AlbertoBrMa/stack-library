# Probabilidad condicionada y Bayes

La línea de montaje del capítulo 1 saca un 2 % de placas defectuosas, y al final de la línea hay una prueba en circuito (ICT, *in-circuit test*): una cama de pinchos que mide cada componente y marca la placa como buena o mala. La prueba es buena: detecta el 95 % de las placas defectuosas y solo da por mala un 3 % de las buenas. Una placa sale marcada como mala. ¿Qué probabilidad hay de que de verdad esté defectuosa?

Si has pensado en un 95 %, o en un 97 %, estás en buena compañía: es lo que contesta casi todo el mundo, y está muy lejos. La respuesta es un 39 %. Esta pregunta (qué te dice una prueba sobre lo que no ves) es la de un diagnóstico médico, la de una alarma de monitorización, la de un filtro de spam y la de una prueba pericial en un juicio, y la regla que la responde es la de **Bayes**. Para llegar a ella hacen falta la **probabilidad condicionada**, la **independencia** (y saber reconocer cuándo es falsa) y la **probabilidad total**. Al final usarás todo para encadenar dos pruebas y para construir un filtro de spam de juguete.

## La probabilidad condicionada

Tiras dos dados y alguien te dice que la suma es mayor que 8, sin decirte cuánto. ¿Qué probabilidad hay ahora de que haya salido algún seis? Saber que la suma pasa de 8 descarta muchos resultados: de los 36 de Ω quedan solo 10, los de (3, 6), (4, 5), (4, 6), (5, 4), (5, 5), (5, 6), (6, 3), (6, 4), (6, 5) y (6, 6). Siguen siendo igual de probables entre sí, así que el nuevo espacio muestral son esos 10, y 7 de ellos tienen un seis:

```python
import math
import random
from collections import Counter
from fractions import Fraction

OMEGA = {(a, b) for a in range(1, 7) for b in range(1, 7)}
mayor_8 = {w for w in OMEGA if sum(w) > 8}
algun_seis = {w for w in OMEGA if 6 in w}


def prob(suceso):
    return Fraction(len(suceso), len(OMEGA))


print(len(mayor_8), len(algun_seis & mayor_8))  # => 10 7
print(prob(algun_seis), prob(algun_seis & mayor_8) / prob(mayor_8))  # => 11/36 7/10
```

La información ha subido la probabilidad de un seis de 11/36 ≈ 0,31 a 7/10. La cuenta de la última línea es la definición general: la **probabilidad de A condicionada a B** (o «de A dado B») es

P(A | B) = P(A ∩ B)/P(B),     si P(B) > 0

Saber que ha ocurrido B reduce el espacio muestral a B; dentro de él, A solo puede ocurrir como A ∩ B; y dividir entre P(B) reescala para que el nuevo espacio tenga probabilidad 1. P(· | B) cumple los tres axiomas del capítulo 1 (compruébalo), así que valen todas las reglas: P(Aᶜ | B) = 1 − P(A | B), la de la unión, etc.

En una simulación, condicionar es **filtrar**: te quedas con las repeticiones en que ocurrió B y cuentas en qué fracción de ellas ocurrió A. Es lo que hace el capítulo 1 con el Monty Hall «ignorante», que descarta las partidas en que el presentador descubre el coche:

```python
rng = random.Random(2026)
tiradas = [(rng.randint(1, 6), rng.randint(1, 6)) for _ in range(60_000)]
filtradas = [w for w in tiradas if sum(w) > 8]
estimada = sum(6 in w for w in filtradas) / len(filtradas)
print(len(filtradas), round(estimada, 3), abs(estimada - 0.7) < 0.01)  # => 16584 0.703 True
```

Fíjate en que el filtro tira a la basura más de dos tercios de las tiradas: condicionar sobre un suceso raro hace la simulación cara, porque el error depende de cuántas repeticiones **sobreviven** al filtro. Si B tiene probabilidad 10⁻⁴, de un millón de repeticiones te quedan cien.

### La regla del producto

Despejando de la definición sale la forma en que más se usa: **P(A ∩ B) = P(B)·P(A | B) = P(A)·P(B | A)**. Para que ocurran los dos, tiene que ocurrir uno, y después el otro sabiendo que ocurrió el primero. Se encadena: P(A ∩ B ∩ C) = P(A)·P(B | A)·P(C | A ∩ B). Así se calcula, por ejemplo, la probabilidad de sacar dos ases seguidos de una baraja: el primero es as con probabilidad 4/52 y, sabiendo que lo fue, el segundo lo es con probabilidad 3/51 (quedan 3 ases en 51 cartas). El producto, 12/2652 = 1/221, es el que el capítulo 2 obtuvo contando combinaciones.

Y no confundas P(A | B) con P(B | A). En los dados, P(algún seis | suma > 8) = 7/10, pero P(suma > 8 | algún seis) = 7/11: de las 11 parejas con un seis, 7 suman más de 8. Aquí se parecen; en el problema de las placas, como verás, se parecen tan poco como 0,95 y 0,39.

## Independencia

Dos sucesos son **independientes** si saber que ha ocurrido uno no cambia la probabilidad del otro: P(A | B) = P(A). Con la regla del producto, eso equivale a

P(A ∩ B) = P(A)·P(B)

que es la definición que se usa, porque es simétrica y vale aunque P(B) = 0. En los dos dados, «el primero es par» y «el segundo es un 6» son independientes (lo que sale en un dado no afecta al otro), y también, menos evidente, «la suma es 7» y «el primero es un 3»:

```python
primero_par = {w for w in OMEGA if w[0] % 2 == 0}
segundo_seis = {w for w in OMEGA if w[1] == 6}
suma_7 = {w for w in OMEGA if sum(w) == 7}
primero_3 = {w for w in OMEGA if w[0] == 3}


def independientes(a, b):
    return prob(a & b) == prob(a) * prob(b)


print(independientes(primero_par, segundo_seis), independientes(suma_7, primero_3))  # => True True
print(independientes(mayor_8, algun_seis), independientes(suma_7, {w for w in OMEGA if w[0] == w[1]}))  # => False False
```

«Suma 7» y «primero 3» son independientes porque, salga lo que salga el primer dado, hay exactamente un valor del segundo que completa el 7: saber el primero no ayuda. Con la suma 8 no pasa (si el primero es un 1, el 8 es imposible).

La última comprobación tiene trampa: «suma 7» y «dobles» son **incompatibles** (no pueden ocurrir a la vez), y por eso son **dependientes**. Saber que salió un doble te dice que la suma no es 7: P(suma 7 | dobles) = 0 ≠ 1/6. Incompatible e independiente son casi lo contrario, y confundirlos es un error frecuente. Dos sucesos incompatibles con probabilidad positiva nunca son independientes.

### Independencia de varios sucesos

Para tres o más sucesos no basta con que sean independientes dos a dos. Lanza dos monedas y define A = «la primera es cara», B = «la segunda es cara» y C = «las dos coinciden». Cada pareja es independiente, pero los tres juntos no: si sabes A y B, sabes C.

```python
from itertools import product

MONEDAS = set(product("CX", repeat=2))
A = {w for w in MONEDAS if w[0] == "C"}
B = {w for w in MONEDAS if w[1] == "C"}
C = {w for w in MONEDAS if w[0] == w[1]}


def p2(s):
    return Fraction(len(s), len(MONEDAS))


print(all(p2(x & y) == p2(x) * p2(y) for x, y in ((A, B), (A, C), (B, C))))  # => True
print(p2(A & B & C), p2(A) * p2(B) * p2(C))  # => 1/4 1/8
```

Por eso la definición de independencia **mutua** de n sucesos exige que la probabilidad de la intersección sea el producto para **todos** los subconjuntos de esos sucesos, no solo para las parejas. Cuando un libro (o este) dice «n placas independientes», quiere decir independencia mutua, y es lo que justifica el 0,98⁵⁰ del capítulo 1.

### La falsa independencia

La independencia es una **hipótesis sobre el mundo**, no una propiedad de las cuentas, y es la hipótesis que más se usa sin comprobar. En una línea de montaje real, los defectos no caen como monedas: si un día la pasta de soldar está mal o el horno de refusión se desajusta, salen muchas placas malas juntas. Simula una línea con **días malos**: un 10 % de los días la tasa de defectos es del 11 %, y el resto, del 1 %. La tasa media sigue siendo del 2 % (0,1·0,11 + 0,9·0,01 = 0,02), pero dos placas del mismo día ya no son independientes:

```python
def dos_placas_mismo_dia(rng):
    p = 0.11 if rng.random() < 0.1 else 0.01
    return rng.random() < p, rng.random() < p


rng = random.Random(2026)
N = 50_000
pares = [dos_placas_mismo_dia(rng) for _ in range(N)]
p_una = sum(a for a, _ in pares) / N
p_las_dos = sum(a and b for a, b in pares) / N
print(round(p_una, 4), p_las_dos, round(0.02**2, 4))  # => 0.0204 0.00148 0.0004
print(round(0.1 * 0.11**2 + 0.9 * 0.01**2, 4))  # => 0.0013
```

Cada placa sale defectuosa con probabilidad 0,02, como antes. Pero la probabilidad de que dos placas del mismo día salgan las dos defectuosas es 0,0013 (calculada condicionando al tipo de día) y no 0,0004: más de tres veces lo que da multiplicar. Saber que una placa salió mala te dice algo del día, y eso cambia la probabilidad de la siguiente. Cualquier cálculo que multiplique probabilidades (lotes limpios, redundancias, el árbol de fallos de un sistema de seguridad) hereda el error. El capítulo 10 de *Fiabilidad y reparación* lo cuantifica en los árboles de fallos con el **factor β** de causa común: con solo un 10 % de causa común, dos protecciones redundantes son once veces peores de lo que prometía la independencia.

Un caso real, y terrible, de falsa independencia es el de Sally Clark, condenada en el Reino Unido en 1999 por la muerte de sus dos bebés. Un pediatra declaró que la probabilidad de dos muertes súbitas del lactante en una familia como la suya era de 1 entre 73 millones, que obtuvo elevando al cuadrado la de una (1 entre 8543), como si las dos muertes fueran independientes. No lo son: factores genéticos y ambientales comunes hacen la segunda mucho más probable si ha habido una primera. La Royal Statistical Society criticó públicamente la cifra en 2001 y la condena se anuló en apelación en 2003. El caso tenía además el segundo error de este capítulo, que verás en la sección de la falacia del fiscal.

## La probabilidad total

Para calcular la probabilidad de que una placa salga marcada como mala (llámalo M), lo natural es separar los dos casos: o la placa es defectuosa (D) o es buena (Dᶜ). Los dos casos son incompatibles y cubren todo Ω, así que M es la unión disjunta de M ∩ D y M ∩ Dᶜ, y por el tercer axioma y la regla del producto,

P(M) = P(D)·P(M | D) + P(Dᶜ)·P(M | Dᶜ)

En general, si B₁, …, B_k forman una **partición** de Ω (incompatibles dos a dos y su unión es Ω), la **ley de la probabilidad total** dice que P(A) = Σ P(B_i)·P(A | B_i): la probabilidad de A es la media de sus probabilidades condicionadas, ponderada por la probabilidad de cada caso. Ya la has usado sin nombrarla en la línea con días malos (la tasa media 0,1·0,11 + 0,9·0,01). Con las placas:

```python
P_D = Fraction(2, 100)          # placa defectuosa
SENSIBILIDAD = Fraction(95, 100)  # P(M | D): detecta las defectuosas
FALSA_ALARMA = Fraction(3, 100)   # P(M | buena): marca como mala una buena

p_mala = P_D * SENSIBILIDAD + (1 - P_D) * FALSA_ALARMA
print(p_mala, float(p_mala))  # => 121/2500 0.0484
```

La prueba marca como malas un 4,84 % de las placas, más del doble del 2 % que de verdad lo son. La cuenta tiene forma de árbol: primero se ramifica por el estado real de la placa y luego por el resultado de la prueba, y cada camino multiplica las probabilidades de sus ramas.

![Árbol de probabilidades que se lee de izquierda a derecha. De la raíz, «placa», salen dos ramas: «defectuosa» con probabilidad 0,02 y «buena» con 0,98. De «defectuosa» salen «marcada mala» con 0,95 y «marcada buena» con 0,05; de «buena» salen «marcada mala» con 0,03 y «marcada buena» con 0,97. Al final de cada uno de los cuatro caminos está su probabilidad, producto de sus ramas: defectuosa y marcada mala 0,019; defectuosa y marcada buena 0,001; buena y marcada mala 0,0294; buena y marcada buena 0,9506. Los dos caminos que acaban en «marcada mala» están destacados: suman 0,0484, y de ellos solo 0,019 corresponden a placas defectuosas.](figures/03-prob-test-tree.svg "El árbol de la prueba de placas: cada camino multiplica sus ramas; las placas marcadas como malas vienen de dos caminos")

## La regla de Bayes

Ahora la pregunta del principio: P(D | M), la probabilidad de que una placa marcada como mala sea defectuosa. La prueba te da P(M | D), que es otra cosa. La regla del producto escrita de las dos maneras, P(D)·P(M | D) = P(M)·P(D | M), da la vuelta a la condición:

P(D | M) = P(D)·P(M | D)/P(M)

Es la **regla de Bayes** (Thomas Bayes la usó en un ensayo publicado en 1763, tras su muerte; Laplace la formuló en general poco después). El denominador sale de la probabilidad total. Con los números de las placas:

```python
p_defectuosa_si_mala = P_D * SENSIBILIDAD / p_mala
print(p_defectuosa_si_mala, round(float(p_defectuosa_si_mala), 4))  # => 95/242 0.3926
p_defectuosa_si_buena = P_D * (1 - SENSIBILIDAD) / (1 - p_mala)
print(round(float(p_defectuosa_si_buena), 5))  # => 0.00105
```

De las placas que la prueba marca como malas, solo un 39 % son defectuosas: **la mayoría de las alarmas son falsas**. A cambio, una placa que pasa la prueba es defectuosa con probabilidad 0,00105, veinte veces menos que antes de probarla: la prueba es muy buena descartando y mediocre confirmando.

El porqué se ve mejor con **frecuencias naturales** que con fórmulas. De cada 10.000 placas, 200 son defectuosas y 9800 buenas. La prueba marca como malas 190 de las 200 defectuosas (el 95 %) y 294 de las 9800 buenas (el 3 %). En total, 484 placas marcadas, de las que 190 son defectuosas: 190/484 = 0,39. El 3 % de falsas alarmas parece pequeño, pero se aplica sobre una población cincuenta veces mayor que la de las defectuosas. Lo que manda es la **proporción de partida**, la probabilidad P(D) antes de la prueba, que se llama **probabilidad a priori** (o prevalencia, en medicina); P(D | M) es la **probabilidad a posteriori**. Olvidarse de la proporción de partida es un error tan común que tiene nombre: la **falacia de la tasa base**.

La simulación lo confirma sin ninguna fórmula: genera placas, pásales la prueba y filtra las marcadas como malas.

```python
def placa_y_prueba(rng):
    defectuosa = rng.random() < 0.02
    marcada = rng.random() < (0.95 if defectuosa else 0.03)
    return defectuosa, marcada


rng = random.Random(2026)
placas = [placa_y_prueba(rng) for _ in range(100_000)]
marcadas = [d for d, m in placas if m]
print(len(marcadas), sum(marcadas), round(sum(marcadas) / len(marcadas), 4))  # => 4848 1922 0.3965
```

Con cien mil placas sobreviven al filtro 4848, de las que 1922 son defectuosas: 0,3965, a menos de un error típico (√(0,39·0,61/4848) ≈ 0,007) del 0,3926 exacto.

![Gráfica de la probabilidad de que una placa marcada como mala sea defectuosa, en el eje vertical de 0 a 1, frente a la proporción de placas defectuosas de la línea, en el eje horizontal logarítmico de 0,1 % a 50 %. La curva, para la prueba de referencia (sensibilidad 95 %, falsas alarmas 3 %), es casi nula a la izquierda (3 % con un 0,1 % de defectuosas), pasa por 0,39 con un 2 %, marcado con un punto, y por 0,5 hacia el 3,1 %, y sube hasta 0,97 con un 50 %. Una segunda curva, para una prueba diez veces más precisa con las buenas (0,3 % de falsas alarmas), va siempre por encima: con un 2 % de defectuosas da 0,87.](figures/03-prob-posterior-prior.svg "La misma prueba dice cosas distintas según la proporción de placas defectuosas: con pocas defectuosas, casi todas las alarmas son falsas")

La regla de Bayes vale igual con más de dos casos. Si B₁, …, B_k es una partición, P(B_i | A) = P(B_i)·P(A | B_i)/Σ_j P(B_j)·P(A | B_j). Cada caso se pondera por su probabilidad a priori y por lo bien que explica lo observado (su **verosimilitud**, P(A | B_i)), y se normaliza para que todo sume 1. El capítulo 16 la convierte en un método de estadística completo.

## La falacia del fiscal

Hay una forma especialmente dañina de confundir P(A | B) con P(B | A). Un fiscal presenta una prueba de ADN: el perfil de la escena del crimen coincide con el del acusado, y la probabilidad de que coincida con el de una persona inocente cualquiera es de 1 entre un millón. «Por tanto», concluye, «la probabilidad de que el acusado sea inocente es de 1 entre un millón». Es la **falacia del fiscal**: ha dado P(coincidencia | inocente) como si fuera P(inocente | coincidencia).

La respuesta correcta depende, otra vez, de la proporción de partida. Si el crimen ocurrió en una ciudad de 3 millones de habitantes y no hay ninguna otra prueba contra el acusado (lo encontraron buscando en una base de datos), entre los 3 millones de inocentes cabe esperar unas 3 coincidencias por azar. El culpable coincide seguro. Así que hay unas 4 personas con el perfil, y el acusado es una de ellas:

```python
poblacion = 3_000_000
p_coincide_inocente = Fraction(1, 1_000_000)
prior_culpable = Fraction(1, poblacion)
p_coincide = prior_culpable * 1 + (1 - prior_culpable) * p_coincide_inocente
print(round(float(prior_culpable / p_coincide), 3))  # => 0.25
```

Un 25 % de culpabilidad, no un 99,9999 %. La prueba es valiosa (ha multiplicado la probabilidad por casi un millón), pero no basta sola. Con otras pruebas que reduzcan los sospechosos a, digamos, 100 personas antes del análisis, la misma coincidencia da una probabilidad de culpabilidad del 99,99 % (ejercicio 1). En el caso Clark, el 1 entre 73 millones se presentó como si fuera la probabilidad de inocencia, sin compararlo con la de la otra explicación, también pequeñísima: que una madre mate a sus dos hijos.

La versión de ingeniería de la falacia es igual de común: «la prueba solo se equivoca con un 3 % de las buenas, así que si marca una placa, es mala con un 97 % de seguridad». Lo has visto: el 97 % es P(no marcada | buena), y lo que interesa, P(defectuosa | marcada), es el 39 %. Lo mismo pasa con una alarma de monitorización que «casi nunca salta en falso»: si las incidencias reales son raras, casi todas las alarmas que veas serán falsas, y el equipo de guardia aprenderá a ignorarlas.

## Monty Hall, con Bayes

El capítulo 1 dejó el Monty Hall razonado con palabras. Con Bayes son cuatro líneas. Eliges la puerta 0 y el presentador abre la 2. Las tres hipótesis son «el coche está en la puerta i», con probabilidad a priori 1/3 cada una. La verosimilitud de lo observado («abre la 2») bajo cada hipótesis sale de las reglas del concurso: si el coche está en la 0, el presentador elige al azar entre la 1 y la 2 (probabilidad 1/2 de abrir la 2); si está en la 1, está obligado a abrir la 2 (probabilidad 1); si está en la 2, nunca la abre (probabilidad 0).

```python
priori = [Fraction(1, 3)] * 3
verosimilitud = [Fraction(1, 2), Fraction(1), Fraction(0)]
conjunta = [p * v for p, v in zip(priori, verosimilitud)]
posteriori = [c / sum(conjunta) for c in conjunta]
print(posteriori)  # => [Fraction(1, 3), Fraction(2, 3), Fraction(0, 1)]
```

La puerta 1 tiene probabilidad 2/3. Con el presentador ignorante del ejercicio 3 del capítulo 1, la verosimilitud de «abre la 2 y no está el coche» es 1/2 para las hipótesis 0 y 1, y la posteriori queda en 1/2 y 1/2. La regla de Bayes hace explícito lo que la intuición se salta: lo que cuenta no es solo lo que has visto, sino **la probabilidad de verlo bajo cada explicación**.

## Dos pruebas seguidas

Una placa marcada como mala por la ICT tiene un 39 % de ser defectuosa: demasiado poco para tirarla y demasiado para enviarla. Lo razonable es repetir la prueba. Si la segunda vez también sale mala, ¿cuánto vale ahora la probabilidad?

La regla de Bayes se aplica en cadena: la posteriori después de la primera prueba es la priori de la segunda. La condición que permite hacerlo así de fácil es que las dos pruebas sean **condicionalmente independientes dado el estado de la placa**: sabiendo si la placa es defectuosa, el resultado de una prueba no dice nada del de la otra. Con esa hipótesis,

```python
def actualizar(priori, sensibilidad, falsa_alarma):
    """Probabilidad de defectuosa tras una prueba que la marca como mala."""
    return priori * sensibilidad / (priori * sensibilidad + (1 - priori) * falsa_alarma)


una = actualizar(P_D, SENSIBILIDAD, FALSA_ALARMA)
dos = actualizar(una, SENSIBILIDAD, FALSA_ALARMA)
print(round(float(una), 4), round(float(dos), 4))  # => 0.3926 0.9534
```

Dos marcas seguidas dan un 95 %. Cada prueba multiplica las **razones de probabilidades** (*odds*, P/(1 − P)) por el mismo factor, la razón de verosimilitudes P(M | D)/P(M | buena) = 0,95/0,03 ≈ 31,7: de 2/98 a 0,65 y de ahí a 20,5. Esa forma multiplicativa es la más cómoda para encadenar pruebas, y con logaritmos se convierte en una suma (es lo que hace el filtro de spam de la sección siguiente).

Pero la hipótesis de independencia condicional es delicada. Repetir **la misma prueba** sobre la misma placa casi nunca la cumple: si la ICT marca una placa buena porque un pincho no hace buen contacto con un punto de prueba oxidado, lo más probable es que vuelva a fallar en el mismo punto. Una falsa alarma que se repite con probabilidad 0,5 en lugar de 0,03 cambia el resultado por completo:

```python
def dos_marcas(priori, sens, falsa, repite_falsa):
    """P(defectuosa | dos marcas) si una falsa alarma se repite con probabilidad repite_falsa."""
    defectuosa_y_dos = priori * sens * sens
    buena_y_dos = (1 - priori) * falsa * repite_falsa
    return defectuosa_y_dos / (defectuosa_y_dos + buena_y_dos)


print(round(float(dos_marcas(P_D, SENSIBILIDAD, FALSA_ALARMA, FALSA_ALARMA)), 4))  # => 0.9534
print(round(float(dos_marcas(P_D, SENSIBILIDAD, FALSA_ALARMA, Fraction(1, 2))), 4))  # => 0.5511
```

Con falsas alarmas que se repiten la mitad de las veces, dos marcas seguidas solo llevan la probabilidad al 55 %. Por eso la segunda prueba debe ser **distinta**: una prueba funcional, que alimenta la placa y comprueba que hace su trabajo, falla por motivos distintos que la ICT y se acerca más a la independencia condicional. Es la misma lección de la diversidad que el capítulo 10 de *Fiabilidad y reparación* saca para las protecciones redundantes.

## Un filtro de spam bayesiano ingenuo

La regla de Bayes con muchas pruebas a la vez es la base de los primeros filtros de spam eficaces. Un mensaje es spam (S) o legítimo (L), y cada palabra del mensaje es una prueba. El filtro **bayesiano ingenuo** (*naive Bayes*) hace una hipótesis drástica: que las palabras son condicionalmente independientes dada la clase. Es falsa («oferta» y «exclusiva» aparecen juntas mucho más de lo que darían sus frecuencias por separado), pero el filtro funciona sorprendentemente bien igual, porque para clasificar solo hace falta que la clase correcta quede por encima, no que las probabilidades sean exactas.

Con la hipótesis, P(palabras | S) es el producto de las P(palabra | S), que se estiman contando en mensajes ya clasificados. Dos detalles técnicos:

- Una palabra que nunca apareció en el spam de entrenamiento tendría P(palabra | S) = 0, y anularía el producto entero. El **suavizado de Laplace** suma 1 a cada recuento: P(palabra | S) = (veces en S + 1)/(palabras en S + tamaño del vocabulario).
- El producto de muchas probabilidades pequeñas se sale por abajo del rango de `float`. Se suman **logaritmos** y se vuelve a probabilidades al final, restando el máximo antes de exponenciar para no desbordar.

Un corpus de juguete, de ocho mensajes por clase:

```python
SPAM = [
    "oferta exclusiva gana dinero ahora", "gana un premio gratis ahora",
    "dinero rapido sin riesgo oferta", "premio exclusivo pulsa aqui",
    "oferta gratis solo hoy pulsa", "gana dinero desde casa gratis",
    "credito rapido sin papeles ahora", "tu premio te espera pulsa aqui",
]
LEGITIMO = [
    "reunion de proyecto el martes", "adjunto el informe de pruebas",
    "la placa nueva pasa las pruebas", "revisa el esquema antes del martes",
    "el servidor de pruebas esta caido", "te paso el informe del horno",
    "hoy no hay reunion de equipo", "el proveedor envia las placas el lunes",
]


def entrenar(mensajes):
    cuenta = Counter(p for m in mensajes for p in m.split())
    return cuenta, sum(cuenta.values())


MODELOS = {"spam": entrenar(SPAM), "legítimo": entrenar(LEGITIMO)}
VOCABULARIO = len({p for m in SPAM + LEGITIMO for p in m.split()})
PRIORI = {"spam": 0.5, "legítimo": 0.5}


def clasificar(mensaje):
    log_post = {}
    for clase, (cuenta, total) in MODELOS.items():
        log_post[clase] = math.log(PRIORI[clase]) + sum(
            math.log((cuenta[p] + 1) / (total + VOCABULARIO)) for p in mensaje.split())
    maximo = max(log_post.values())
    pesos = {c: math.exp(v - maximo) for c, v in log_post.items()}
    return {c: round(w / sum(pesos.values()), 3) for c, w in pesos.items()}


print(VOCABULARIO)  # => 52
print(clasificar("gana dinero gratis"))  # => {'spam': 0.988, 'legítimo': 0.012}
print(clasificar("informe de pruebas de la placa"))  # => {'spam': 0.001, 'legítimo': 0.999}
print(clasificar("oferta para el proyecto del martes"))  # => {'spam': 0.041, 'legítimo': 0.959}
```

El tercer mensaje mezcla una palabra de spam con varias de trabajo, y el filtro lo deja como legítimo, aunque con cuarenta veces más probabilidad de spam que el segundo. El mismo esquema, con millones de mensajes, vocabularios de cientos de miles de palabras y una priori ajustada (la mayoría del correo que llega a un servidor es spam), fue el que popularizó Paul Graham en su ensayo *A Plan for Spam* (2002).

## Con el ordenador

La línea fabrica 10.000 placas al día. La estrategia propuesta: toda placa marcada como mala por la ICT pasa una prueba funcional (sensibilidad del 90 %, falsas alarmas del 1 %), condicionalmente independiente de la ICT dado el estado de la placa; las que fallan las dos se desechan y las demás se envían. ¿Cuántas placas defectuosas se escapan al día y cuántas buenas se tiran? Calculado con la probabilidad total y comprobado simulando una semana:

```python
PLACAS_DIA = 10_000
SENS_F, FALSA_F = Fraction(90, 100), Fraction(1, 100)

escapan = P_D * (1 - SENSIBILIDAD + SENSIBILIDAD * (1 - SENS_F))
buenas_tiradas = (1 - P_D) * FALSA_ALARMA * FALSA_F
print(float(escapan * PLACAS_DIA), round(float(buenas_tiradas * PLACAS_DIA), 2))  # => 29.0 2.94


def un_dia(rng):
    escapadas = tiradas = 0
    for _ in range(PLACAS_DIA):
        d, m = placa_y_prueba(rng)
        funcional_mala = m and rng.random() < (0.90 if d else 0.01)
        escapadas += d and not funcional_mala
        tiradas += (not d) and funcional_mala
    return escapadas, tiradas


rng = random.Random(2026)
semana = [un_dia(rng) for _ in range(7)]
print(semana)  # => [(35, 11), (25, 2), (27, 5), (27, 3), (32, 4), (32, 3), (38, 3)]
print(round(sum(e for e, _ in semana) / 7, 1), round(sum(t for _, t in semana) / 7, 1))  # => 30.9 4.4
```

Unas 29 placas defectuosas se escapan cada día: las 10 que la ICT no ve (el 5 % de 200) más las 19 que la ICT marca y la prueba funcional deja pasar (el 10 % de 190). A cambio, solo se tiran unas 3 placas buenas al día, frente a las 294 que se tirarían fiándose solo de la ICT. La simulación de una semana va de 25 a 38 escapadas por día, alrededor de las 29 de la cuenta, y de 2 a 11 buenas tiradas: los recuentos de cada día son aleatorios, y el capítulo 4 te dirá qué distribución siguen. La cuenta muestra también dónde está el margen de mejora: la mayoría de las escapadas son placas que la ICT sí detectó y la funcional no. Si la placa marcada se repara en lugar de pasar una segunda prueba, se escapan 10 en lugar de 29, a cambio de trabajar sobre 484 placas al día, de las que 294 estaban bien.

## Resumen

- **P(A | B) = P(A ∩ B)/P(B)**: saber que ocurrió B reduce el espacio a B. En una simulación, condicionar es filtrar, y el error depende de cuántas repeticiones sobreviven al filtro.
- **Regla del producto**: P(A ∩ B) = P(B)·P(A | B). P(A | B) y P(B | A) son cosas distintas.
- **Independencia**: P(A ∩ B) = P(A)·P(B). Incompatibles con probabilidad positiva implica dependientes. Para varios sucesos, independencia mutua exige el producto en todos los subconjuntos, no solo en las parejas.
- La independencia es una hipótesis sobre el mundo: los días malos de una línea, las causas comunes de un árbol de fallos o las dos muertes del caso Clark la rompen, y multiplicar da cifras falsas.
- **Probabilidad total**: P(A) = Σ P(B_i)·P(A | B_i) sobre una partición. Se dibuja como un árbol.
- **Regla de Bayes**: P(B | A) = P(B)·P(A | B)/P(A). Con una prevalencia del 2 %, una prueba del 95 % de sensibilidad y 3 % de falsas alarmas da un 39 % de defectuosas entre las marcadas. Las frecuencias naturales (190 de 484) lo hacen evidente.
- La **falacia de la tasa base** olvida la priori; la **falacia del fiscal** toma P(prueba | inocente) por P(inocente | prueba).
- Pruebas encadenadas: la posteriori de una es la priori de la siguiente, si son condicionalmente independientes dado el estado. Repetir la misma prueba no suele serlo; una prueba distinta se acerca más.
- **Bayes ingenuo**: suma de logaritmos de verosimilitudes con suavizado de Laplace; funciona aunque su hipótesis de independencia sea falsa.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el ejemplo de la falacia del fiscal, otras pruebas reducen los sospechosos a 100 personas antes del análisis de ADN (con probabilidad a priori 1/100 para cada una). ¿Qué probabilidad de culpabilidad da ahora la coincidencia? ¿Y si el laboratorio se equivoca (confunde muestras, contamina) una vez de cada 10.000, de modo que un inocente coincide con probabilidad 10⁻⁴ en lugar de 10⁻⁶?</summary>

Es la misma cuenta con otra priori, y luego con otra verosimilitud para los inocentes:

```python
def p_culpable(priori, p_coincide_inocente):
    return priori / (priori + (1 - priori) * p_coincide_inocente)


print(round(float(p_culpable(Fraction(1, 100), Fraction(1, 10**6))), 6))  # => 0.999901
print(round(float(p_culpable(Fraction(1, 100), Fraction(1, 10**4))), 4))  # => 0.9902
print(round(float(p_culpable(Fraction(1, 3_000_000), Fraction(1, 10**4))), 4))  # => 0.0033
```

Con cien sospechosos, la coincidencia da un 99,99 %: la misma prueba que sola daba un 25 % es casi concluyente cuando la priori es razonable. Si el laboratorio se equivoca una vez de cada diez mil, la tasa de error del laboratorio, no la rareza del perfil, es lo que manda: con cien sospechosos queda en el 99,0 %, y buscando en una ciudad de tres millones cae al 0,3 %. La probabilidad de 1 entre un millón del perfil es irrelevante si hay un error humano cien veces más frecuente; las dos fuentes de coincidencia se suman, y la grande domina.
</details>

<details class="ej" markdown="1">
<summary>2. Un sistema de monitorización vigila un servicio minuto a minuto. Una incidencia real ocurre en 1 de cada 2000 minutos. La alarma salta en el 99 % de los minutos con incidencia y en el 0,5 % de los minutos sin ella. Cuando salta, ¿qué probabilidad hay de que haya una incidencia? ¿Cuántas falsas alarmas al día ve el equipo de guardia? Compruébalo simulando un mes.</summary>

Bayes y la probabilidad total, con 1440 minutos al día:

```python
p_inc, sens_a, falsa_a = Fraction(1, 2000), Fraction(99, 100), Fraction(5, 1000)
p_alarma = p_inc * sens_a + (1 - p_inc) * falsa_a
print(round(float(p_inc * sens_a / p_alarma), 4))  # => 0.0901
print(round(float((1 - p_inc) * falsa_a * 1440), 2))  # => 7.2

rng = random.Random(2026)
alarmas = reales = 0
for _ in range(30 * 1440):
    incidencia = rng.random() < 1 / 2000
    if rng.random() < (0.99 if incidencia else 0.005):
        alarmas += 1
        reales += incidencia
print(alarmas, reales, round(reales / alarmas, 3))  # => 251 23 0.092
```

Solo un 9 % de las alarmas corresponden a incidencias reales: unas 7 falsas alarmas al día y una real cada día y medio. La simulación de un mes da 23 reales de 251 (un 9,2 %; con tan pocos casos, el error es de unos ±2 puntos). Un 0,5 % de falsas alarmas parece un buen sistema, pero se aplica a casi todos los minutos. Las soluciones habituales atacan la verosimilitud: exigir que la condición se mantenga varios minutos seguidos (como encadenar pruebas, si los minutos fueran condicionalmente independientes; no lo son del todo) o combinar dos señales distintas, por ejemplo errores y latencia.
</details>

<details class="ej" markdown="1">
<summary>3. Un proveedor te envía resistencias de dos fábricas: el 70 % de la fábrica A, con un 1 % fuera de tolerancia, y el 30 % de la B, con un 5 % fuera de tolerancia. Mides una al azar y está fuera de tolerancia. ¿Qué probabilidad hay de que venga de B? Si mides otra de la misma bobina (todas las de una bobina vienen de la misma fábrica) y también está fuera, ¿y ahora?</summary>

La primera medida es Bayes con dos hipótesis; la segunda, Bayes otra vez con la posteriori como priori. Las dos resistencias de una misma bobina son condicionalmente independientes **dada la fábrica** (dentro de una fábrica, cada resistencia sale mal con su tasa), pero no independientes a secas: la primera te dice de qué fábrica es la bobina, y eso cambia la probabilidad de la segunda.

```python
priori_b = Fraction(30, 100)
fuera = {"A": Fraction(1, 100), "B": Fraction(5, 100)}


def post_b(p_b):
    return p_b * fuera["B"] / (p_b * fuera["B"] + (1 - p_b) * fuera["A"])


b1 = post_b(priori_b)
b2 = post_b(b1)
print(b1, round(float(b1), 4), round(float(b2), 4))  # => 15/22 0.6818 0.9146
p_segunda_fuera = (1 - b1) * fuera["A"] + b1 * fuera["B"]
print(round(float(p_segunda_fuera), 4), round(float((1 - priori_b) * fuera["A"] + priori_b * fuera["B"]), 4))  # => 0.0373 0.022
```

Una resistencia fuera de tolerancia sube la probabilidad de B del 30 % al 68 %, y dos, al 91 %. La última línea muestra la dependencia: antes de medir, una resistencia cualquiera está fuera con probabilidad 0,022 (probabilidad total); sabiendo que otra de la misma bobina lo estaba, la probabilidad sube a 0,0373. Es la misma estructura que los días malos de la línea: una causa común oculta (la fábrica, el día) hace dependientes sucesos que, condicionados a ella, son independientes. Reconocer esa estructura es la clave para no multiplicar donde no se debe.
</details>
