# Sucesiones y series

Un filtro digital de los más sencillos, la media exponencial del capítulo 13 de *Señales y control*, calcula cada salida mezclando la entrada nueva con la salida anterior: y[n] = 0,1·x[n] + 0,9·y[n − 1]. Si le das un único golpe (una muestra de valor 1 y después ceros), la salida no se apaga nunca del todo: vale 0,1, luego 0,09, luego 0,081… un eco que se va haciendo pequeño pero que no llega a cero en ningún número finito de pasos. ¿Cuánto suma ese eco entero? Si suma 1, el filtro deja pasar la continua sin cambiarla; si suma otra cosa, la amplifica o la atenúa. La pregunta es una **suma de infinitos términos**, y no es evidente que tenga respuesta: sumar infinitos números positivos podría dar infinito.

Este capítulo responde cuándo una suma infinita da un número, cómo se calcula y cuánto te equivocas al cortarla. Vas a ver las **sucesiones** (listas infinitas de números) y su límite, las **series** (sus sumas), la **geométrica**, que aparece en filtros, en hipotecas y en el coste de un array dinámico, la **armónica**, que diverge aunque sus términos se hagan diminutos, los criterios para decidir si una serie converge y, al final, por qué el orden en que sumas en coma flotante cambia el resultado y cómo lo arregla la suma de Kahan. Es la base del capítulo 18, donde funciones como e^x o sin x se escriben como series.

## Sucesiones: listas que no se acaban

Una **sucesión** es una lista infinita de números en orden: a₁, a₂, a₃… Se suele dar con una fórmula para el término n-ésimo, aₙ. Para un programador es una función de los enteros positivos en los reales, o un generador que no termina nunca. Tres ejemplos que ya han salido en el libro:

- aₙ = 1/n: 1; 0,5; 0,333…; 0,25… Se acerca a 0.
- aₙ = (1 + 1/n)ⁿ: el interés compuesto del capítulo 3, que se acerca al número e.
- Las aproximaciones de √2 del método de Newton del capítulo 8: cada una sale de la anterior con aₙ₊₁ = (aₙ + 2/aₙ)/2. Es una sucesión **definida por recurrencia**, como el filtro.

```python
import math

for n in (1, 10, 100, 1000, 10**6):
    print(n, (1 + 1 / n) ** n)

print(round((1 + 1 / 10**6) ** 10**6, 5))  # => 2.71828

a = 1.0
for _ in range(5):
    a = (a + 2 / a) / 2
print(a, math.sqrt(2))  # => 1.414213562373095 1.4142135623730951
print(abs(a - math.sqrt(2)) == math.ulp(math.sqrt(2)))  # => True
```

```text
1 2.0
10 2.5937424601000023
100 2.7048138294215285
1000 2.7169239322355936
1000000 2.7182804690957534
```

La primera se acerca a e = 2,718281828… muy despacio: con un millón de pasos solo acierta cinco cifras. La de Newton, en cinco pasos, acierta todas las cifras de √2 salvo la última: se queda a una ulp, la distancia entre un *double* y el siguiente (capítulo 3 de *Cómo funciona un ordenador*), y ahí se estanca. El capítulo 20 explica cómo se gana ese último bit. Las dos tienen límite, pero la **velocidad** a la que se acercan es muy distinta, y eso será lo importante cuando una sucesión sea un algoritmo.

## Qué significa que una sucesión tenga límite

Decir que aₙ «se acerca» a L necesita precisión, por la misma razón que la necesitaba el límite de una función en el capítulo 4. La definición es el mismo juego de desafío y respuesta:

**Definición.** La sucesión aₙ tiene **límite** L (se escribe lim aₙ = L, con n → ∞) si para cada tolerancia ε > 0, por pequeña que sea, existe un N tal que |aₙ − L| < ε para **todos** los n ≥ N. Se dice que la sucesión **converge** a L. Si no tiene límite, **diverge**.

Tu adversario elige ε; tú tienes que encontrar a partir de qué término la sucesión ya no se sale de la franja L ± ε, nunca más. Con aₙ = 1/n y L = 0: si te piden ε = 0,001, a partir de N = 1001 todos los términos son menores que 0,001. En general vale cualquier N > 1/ε, y como eso existe para cada ε, el límite es 0. Programado:

```python
def primer_n(a, limite, eps, hasta=10**7):
    """Primer n a partir del cual |a(n) - limite| < eps (comprobado solo hasta `hasta`)."""
    ultimo_fuera = 0
    for n in range(1, hasta):
        if abs(a(n) - limite) >= eps:
            ultimo_fuera = n
    return ultimo_fuera + 1


print(primer_n(lambda n: 1 / n, 0, 1e-3, hasta=10**5))  # => 1001
print(primer_n(lambda n: (-1) ** n / n**2, 0, 1e-4, hasta=10**4))  # => 101
```

Ojo con lo que hace ese programa: comprueba un número finito de términos. Eso **no demuestra** que la sucesión se quede dentro de la franja para siempre; para eso hace falta el razonamiento (si n > 1/ε, entonces 1/n < ε). El ordenador sirve para explorar y para cazar errores; la garantía la da la cuenta.

Tres formas de no tener límite:

- **Crecer sin freno**, como aₙ = n² o 2ⁿ. Se escribe lim aₙ = ∞, pero no es un límite en el sentido de la definición: ∞ no es un número. Se dice que diverge a infinito.
- **Oscilar**, como aₙ = (−1)ⁿ, que salta entre −1 y 1. Ninguna franja estrecha atrapa a los dos valores.
- **Vagar sin patrón**, como aₙ = sin n, que pasea por todo el intervalo [−1, 1].

Un resultado que se usa a menudo sin nombrarlo: **toda sucesión creciente y acotada converge**. Si cada término es mayor o igual que el anterior y ninguno pasa de cierto valor M, la sucesión tiene límite (y es ≤ M). Es un teorema que depende de cómo están construidos los números reales (de que no tienen «agujeros», al contrario que las fracciones: la sucesión de Newton para √2 es creciente desde su segundo término y acotada, pero su límite no es una fracción). No lo demuestro aquí: es la propiedad que distingue a los reales y se toma como punto de partida. Lo vas a usar en cuanto llegue la primera serie de términos positivos.

## Series: sumar infinitos términos

Una **serie** es la suma de los términos de una sucesión: a₁ + a₂ + a₃ + … Se escribe Σ aₙ, con n de 1 a ∞. No se puede sumar infinitas cosas de una vez, así que la definición pasa por sumas que sí se pueden hacer, las **sumas parciales**:

Sₙ = a₁ + a₂ + … + aₙ

**Definición.** La serie Σ aₙ **converge** y su suma vale S si la sucesión de sumas parciales Sₙ tiene límite S. Si Sₙ no tiene límite, la serie **diverge**.

Es decir, una serie es una sucesión disfrazada: la de sus sumas parciales. El ejemplo clásico es la paradoja de Zenón: para cruzar una habitación recorres la mitad, luego la mitad de lo que queda, luego la mitad de lo que queda… ½ + ¼ + ⅛ + …

```python
s = 0.0
for n in range(1, 11):
    s += 1 / 2**n
    print(n, s, 1 - s)
print(s == 1 - 1 / 2**10)  # => True
```

```text
1 0.5 0.5
2 0.75 0.25
3 0.875 0.125
4 0.9375 0.0625
5 0.96875 0.03125
6 0.984375 0.015625
7 0.9921875 0.0078125
8 0.99609375 0.00390625
9 0.998046875 0.001953125
10 0.9990234375 0.0009765625
```

Lo que falta para llegar a 1 es exactamente el último término sumado: Sₙ = 1 − 1/2ⁿ, que tiende a 1. La serie converge y suma 1: infinitos pasos, distancia finita.

Una condición necesaria sale enseguida: **si Σ aₙ converge, entonces aₙ → 0**. La razón: aₙ = Sₙ − Sₙ₋₁, y si las dos sumas parciales se acercan al mismo S, su diferencia se acerca a 0. Por tanto, una serie cuyos términos no tienden a 0 diverge seguro: 1 − 1 + 1 − 1 + … diverge (sus sumas parciales oscilan entre 1 y 0). Pero la condición **no es suficiente**: que los términos tiendan a 0 no garantiza nada, y la serie armónica de unas secciones más abajo es el contraejemplo.

## La serie geométrica

En la serie de Zenón cada término es el anterior multiplicado por ½. Una serie en la que cada término es el anterior por un número fijo r, la **razón**, es una **serie geométrica**:

1 + r + r² + r³ + … = Σ rⁿ, con n desde 0

Su suma parcial tiene fórmula cerrada, y la deducción es corta. Llama S a la suma hasta rᴺ, multiplícala por r y resta:

- S = 1 + r + r² + … + rᴺ
- r·S = r + r² + … + rᴺ + rᴺ⁺¹
- S − r·S = 1 − rᴺ⁺¹

Todos los términos de en medio se cancelan. Si r ≠ 1, despejando:

S_N = (1 − rᴺ⁺¹)/(1 − r)

Ahora el límite depende solo de rᴺ⁺¹. Si |r| < 1, rᴺ⁺¹ → 0 y la serie converge a **1/(1 − r)**. Si |r| ≥ 1, rᴺ⁺¹ no tiende a 0 (crece, o vale siempre ±1) y la serie diverge, porque sus términos no tienden a 0. Es el resultado más usado del capítulo:

**Teorema.** Σ rⁿ (n desde 0) converge si y solo si |r| < 1, y entonces vale 1/(1 − r).

![Gráfica de las sumas parciales de dos series geométricas frente al número de términos N, de 0 a 20. En azul, la de razón 0,5, que sube desde 1 y se acerca por debajo a su suma, 2, marcada con una línea discontinua. En amarillo, la de razón −0,8, que salta alternativamente por encima y por debajo de su suma, 1/1,8 ≈ 0,556, también con su línea discontinua, con saltos cada vez más pequeños.](figures/17-geometric-partial-sums.svg "Sumas parciales de dos series geométricas: con razón positiva se acercan por un lado; con razón negativa, alternando")

Vuelve al filtro de la introducción. Un golpe de valor 1 produce la salida 0,1·0,9ⁿ, así que la suma de todo el eco es 0,1·Σ 0,9ⁿ = 0,1/(1 − 0,9) = 1. Por eso la media exponencial tiene **ganancia 1 en continua**: si la entrada vale 3 V para siempre, la salida termina en 3 V. Y la fórmula de la suma parcial dice cuánto tarda: tras N + 1 muestras de una entrada constante, la salida ha llegado a la fracción 1 − 0,9ᴺ⁺¹ del valor final.

```python
import math

alfa = 0.1
eco = [alfa * (1 - alfa) ** n for n in range(200)]
print(abs(sum(eco) - 1) < 1e-9)  # => True

y = 0.0
for n in range(44):
    y = alfa * 1.0 + (1 - alfa) * y
print(round(y, 4), round(1 - 0.9**44, 4))  # => 0.9903 0.9903
print(math.ceil(math.log(0.01) / math.log(0.9)))  # => 44
```

Tras 44 muestras, el filtro ha llegado al 99 % de un escalón. La última línea despeja N de 0,9ᴺ = 0,01 con el logaritmo del capítulo 3: es la forma de calcular cuántas muestras tarda un filtro de este tipo en asentarse, sin simular nada.

El mismo cálculo resuelve una cuenta que hacen los bancos: la **cuota de una hipoteca**. Pides P euros a un interés mensual i y pagas una cuota C al final de cada mes durante n meses. El banco te deja el dinero si el valor de hoy de todas las cuotas iguala a P: una cuota que pagas dentro de k meses vale hoy C/(1 + i)ᵏ, porque eso es lo que tendrías que guardar hoy para que, con intereses, llegase a C. La suma de esos valores es una geométrica de razón 1/(1 + i), y con la fórmula de la suma parcial sale la cuota:

C = P·i/(1 − (1 + i)⁻ⁿ)

```python
P, i, n = 150_000, 0.03 / 12, 25 * 12      # 150.000 euros al 3 % anual, 25 años
C = P * i / (1 - (1 + i) ** -n)
print(round(C, 2))  # => 711.32

saldo = P
for _ in range(n):
    saldo = saldo * (1 + i) - C             # intereses del mes y pago de la cuota
print(abs(saldo) < 1e-6)  # => True
```

La simulación mes a mes deja la deuda en cero (salvo unas millonésimas de euro de redondeo): la fórmula y la simulación coinciden. Y una tercera aparición, en *Estructuras de datos y algoritmos* (capítulo 5): un array dinámico que duplica su capacidad al llenarse copia 1 + 2 + 4 + … + N/2 elementos para llegar a N, una geométrica de razón 2 que suma N − 1. Por eso el coste amortizado de añadir un elemento es constante.

## La serie armónica diverge

La **serie armónica** es 1 + ½ + ⅓ + ¼ + … = Σ 1/n. Sus términos tienden a 0, así que pasa la condición necesaria. ¿Converge? Las sumas parciales Hₙ crecen, pero cada vez más despacio:

```python
import math

h, n = 0.0, 0
for tope in (10, 100, 1000, 10**4, 10**5, 10**6):
    while n < tope:
        n += 1
        h += 1 / n
    print(tope, round(h, 6), round(h - math.log(tope), 6))
```

```text
10 2.928968 0.626383
100 5.187378 0.582207
1000 7.485471 0.577716
10000 9.787606 0.577266
100000 12.090146 0.577221
1000000 14.392727 0.577216
```

Un millón de términos suman solo 14,4. Parece que se frena, pero la tercera columna cuenta otra historia: Hₙ − ln n se estabiliza en 0,5772… (la **constante de Euler-Mascheroni**, γ), así que Hₙ crece como ln n, y el logaritmo **no tiene techo**: sigue creciendo, muy despacio, sin límite. Para que la suma pase de 100 harían falta unos e^(100 − 0,577) ≈ 10⁴³ términos. La serie **diverge**, aunque ningún ordenador lo vería sumando.

La demostración es del siglo XIV (se atribuye a Nicole Oresme) y cabe en una línea. Agrupa los términos en bloques que acaban en potencias de dos:

1 + ½ + (⅓ + ¼) + (⅕ + ⅙ + ⅐ + ⅛) + …

Cada paréntesis suma al menos ½: ⅓ + ¼ ≥ ¼ + ¼ = ½; los cuatro siguientes son todos ≥ ⅛, así que suman al menos 4·⅛ = ½; y así cada bloque. Con k bloques, la suma pasa de 1 + k/2, que crece sin límite. Así que H₂ᵏ ≥ 1 + k/2: la armónica diverge.

El crecimiento logarítmico se ve también con la integral. En el intervalo [n, n + 1], la curva 1/x está por debajo de 1/n, así que el rectángulo de altura 1/n y anchura 1 tiene más área que la curva. Sumando:

Hₙ ≥ ∫ de 1 a n + 1 de dx/x = ln(n + 1)

![Gráfica de la curva y = 1/x entre x = 1 y x = 8, dibujada en negro. Sobre ella, siete rectángulos azules de anchura 1: el primero, entre 1 y 2, de altura 1; el segundo, entre 2 y 3, de altura 1/2; y así hasta el séptimo, entre 7 y 8, de altura 1/7. Cada rectángulo sobresale por encima de la curva, así que la suma de sus áreas, la suma parcial H₇ ≈ 2,59, es mayor que el área bajo la curva entre 1 y 8, ln 8 ≈ 2,08.](figures/17-harmonic-integral.svg "Cada término 1/n es un rectángulo que tapa la curva 1/x: la suma armónica supera a la integral, que crece como ln n")

Es el **criterio de la integral**: si f es positiva y decreciente, Σ f(n) y ∫ f(x) dx de 1 a ∞ convergen o divergen a la vez, porque las sumas quedan encerradas entre dos integrales que se diferencian, como mucho, en el primer término. Con él, el capítulo 15 te da gratis las series **p**:

**Σ 1/nᵖ converge si p > 1 y diverge si p ≤ 1**, igual que ∫ dx/xᵖ de 1 a ∞.

La frontera es finísima: Σ 1/n diverge, pero Σ 1/n^1,01 converge (despacísimo). Y Σ 1/n² converge a π²/6 ≈ 1,6449, un resultado de Euler del siglo XVIII que aquí solo compruebo con números (la demostración necesita las series de Fourier del capítulo 4 de *Señales y control* o una idea ingeniosa de Euler con el seno que no cabe en este capítulo).

La armónica aparece en algoritmos más de lo que parece. El coste medio de quicksort con pivote aleatorio, el número esperado de compras para completar una colección de n cromos (n·Hₙ) o el de veces que cambia el máximo al recorrer una lista desordenada (Hₙ) salen de sumas armónicas: por eso tantos costes llevan un ln n.

## Criterios de convergencia

Casi nunca hay fórmula para las sumas parciales, como sí la había en la geométrica. Los **criterios** deciden si una serie converge sin calcular su suma, comparándola con otra que ya conoces. Los tres más útiles:

**Comparación.** Si 0 ≤ aₙ ≤ bₙ para todo n y Σ bₙ converge, Σ aₙ también converge. Si Σ aₙ diverge, Σ bₙ también. La razón: las sumas parciales de Σ aₙ son crecientes (los términos son positivos) y están acotadas por la suma de Σ bₙ, y una sucesión creciente y acotada converge. Por ejemplo, Σ 1/(n² + 1) converge porque 1/(n² + 1) < 1/n²; y Σ 1/√n diverge porque 1/√n ≥ 1/n.

**Cociente** (de d'Alembert). Mira cómo cambia un término respecto al anterior: si |aₙ₊₁/aₙ| tiende a un número q, la serie converge si q < 1 y diverge si q > 1. La idea es que, a la larga, la serie se parece a una geométrica de razón q. Si q = 1, el criterio **no dice nada**: Σ 1/n y Σ 1/n² dan las dos q = 1, y una diverge y la otra no.

```python
def cocientes(a, ns):
    return [round(a(n + 1) / a(n), 4) for n in ns]


ns = (1, 10, 100, 1000)
print(cocientes(lambda n: n / 2**n, ns))  # => [1.0, 0.55, 0.505, 0.5005]
print(cocientes(lambda n: 1 / n, ns))  # => [0.5, 0.9091, 0.9901, 0.999]
print(cocientes(lambda n: 1 / n**2, ns))  # => [0.25, 0.8264, 0.9803, 0.998]

suma = sum(n / 2**n for n in range(1, 200))
print(abs(suma - 2) < 1e-12)  # => True
```

Σ n/2ⁿ tiene cociente tendiendo a ½: converge (suma 2, lo verás en el ejercicio 2). Las otras dos se acercan a 1 y el criterio se rinde. En el capítulo 18, este criterio dirá para qué valores de x converge la serie de una función.

**Series alternadas** (criterio de Leibniz). Si los términos alternan de signo, sus valores absolutos decrecen y tienden a 0, la serie converge. Y además da una **cota del error** gratis: la suma S está siempre entre dos sumas parciales consecutivas, así que el error de cortar en el término N es menor que el primer término que tiras, |S − Sₙ| ≤ |aₙ₊₁|. La idea, con 1 − ½ + ⅓ − ¼ + …: cada término que sumas te lleva al otro lado de S, pero cada vez da un salto más corto, así que las sumas parciales impares bajan, las pares suben, y las dos van a parar al mismo sitio.

```python
import math

s = 0.0
for n in range(1, 1001):
    s += (-1) ** (n + 1) / n
error = abs(s - math.log(2))
print(error < 1 / 1001)  # => True
print(round(error * 1001, 3))  # => 0.5
```

La serie armónica alternada suma ln 2 (el capítulo 18 dirá por qué). Con mil términos el error es menor que el término siguiente, 1/1001, como promete el criterio; de hecho es casi exactamente la mitad, porque las sumas parciales saltan alrededor de S casi simétricas. Y es **lentísima**: mil términos para tres cifras. Saberlo evita usarla para calcular ln 2.

## Convergencia absoluta y el peligro de reordenar

La armónica alternada converge, pero la serie de sus valores absolutos (la armónica) no. Se dice que converge **condicionalmente**. Si Σ |aₙ| también converge, la convergencia es **absoluta**: es el caso de Σ (−1)ⁿ/n², porque Σ 1/n² converge.

La diferencia no es un tecnicismo. En una serie absolutamente convergente puedes sumar los términos en el orden que quieras y la suma no cambia. En una condicionalmente convergente, **reordenar cambia la suma**: es el teorema de Riemann, que dice además que puedes conseguir **cualquier** número. La receta: si vas por debajo del objetivo, suma positivos (1, ⅓, ⅕…) hasta pasarte; si vas por encima, resta negativos (½, ¼…) hasta quedarte corto. Como los positivos solos suman infinito y los negativos también, nunca te quedas sin munición, y como los términos tienden a 0, las oscilaciones se encogen.

```python
def reordenada(objetivo, terminos):
    impar, par, s = 1, 2, 0.0
    for _ in range(terminos):
        if s <= objetivo:
            s += 1 / impar
            impar += 2
        else:
            s -= 1 / par
            par += 2
    return s


print(abs(reordenada(1.5, 100_000) - 1.5) < 1e-4)  # => True
print(abs(reordenada(-1.0, 100_000) + 1.0) < 1e-4)  # => True
```

Los mismos términos, 1, −½, ⅓, −¼…, en otro orden, suman 1,5 o −1. La moraleja práctica: una suma infinita no se comporta siempre como una suma finita. Con series absolutamente convergentes (todas las de potencias del capítulo 18, dentro de su radio) puedes reordenar, agrupar y multiplicar término a término; con las condicionales, cuidado.

## Sumar series en coma flotante

Hasta aquí, el error al cortar una serie era el **error de truncamiento**: lo que suman los términos que no has sumado. En el ordenador hay un segundo error, el de **redondeo**: cada suma en coma flotante se redondea al *double* más cercano (capítulo 3 de *Cómo funciona un ordenador*). Con millones de sumas, los redondeos se acumulan, y el orden importa.

Un caso extremo: suma la armónica en coma flotante de **precisión simple** (*float* de 32 bits, 24 bits de mantisa, la de muchas GPU y microcontroladores). Python no tiene ese tipo, pero el módulo `struct` permite redondear cada resultado a él:

```python
import struct


def a_float32(x):
    return struct.unpack("f", struct.pack("f", x))[0]


s, n = 0.0, 0
while True:
    n += 1
    nueva = a_float32(s + a_float32(1 / n))
    if nueva == s:
        break
    s = nueva
print(n, s)  # => 2097152 15.403682708740234
```

En simple precisión, la serie armónica **converge**: a partir del término 2.097.152 = 2²¹, el término 1/n es menor que media ulp de la suma (15,4 tiene una ulp de 2⁻²⁰ en simple precisión) y sumarlo no cambia nada. Es la absorción de `1e16 + 1` del capítulo 3 de *Cómo funciona un ordenador*. Con *doubles* pasa lo mismo, pero hacia los 10¹⁵ términos. La lección es seria: **un criterio de parada del tipo «para cuando la suma deje de cambiar» no detecta la divergencia**. Que los términos sean diminutos no dice nada, como ya enseñó la armónica.

Con una serie que sí converge, el orden cambia la precisión. Suma 1/n² con n hasta un millón de las dos formas, y compáralo con `math.fsum`, que devuelve la suma correctamente redondeada de los mismos *doubles*:

```python
import math

N = 10**6
terminos = [1 / (n * n) for n in range(1, N + 1)]
exacta = math.fsum(terminos)

adelante = 0.0
for t in terminos:
    adelante += t
atras = 0.0
for t in reversed(terminos):
    atras += t
print((adelante - exacta) / math.ulp(exacta))  # => 196.0
print((atras - exacta) / math.ulp(exacta))  # => -1.0
```

De mayor a menor, el error acumulado son 196 ulp; de menor a mayor, 1 ulp. La razón: al sumar de mayor a menor, la suma vale enseguida 1,6 y sus ulp miden 2,2·10⁻¹⁶; cada término pequeño (1/n² ≈ 10⁻¹² para n = 10⁶) se suma a un número grande y pierde sus últimas cifras al redondear. Sumando de menor a mayor, los pequeños se acumulan primero entre ellos, a su escala, y llegan juntos al final. Regla práctica: **suma primero los términos pequeños**.

Pero no siempre puedes ordenar (los términos llegan en un flujo, o son de signos variados). La **suma compensada de Kahan** (William Kahan la publicó en 1965) lleva, junto a la suma, una variable que guarda lo que se perdió en el último redondeo, y se lo devuelve al siguiente término:

```python
def suma_kahan(valores):
    s = 0.0
    c = 0.0                     # lo que se perdió al redondear, con el signo cambiado
    for x in valores:
        y = x - c               # el término, corregido con lo perdido antes
        t = s + y               # al redondear, t pierde parte de y
        c = (t - s) - y         # (t - s) es lo que de verdad entró; menos y, lo perdido
        s = t
    return s


print((suma_kahan(terminos) - exacta) / math.ulp(exacta))  # => 0.0
print(suma_kahan([1.0] + [1e-16] * 10**6), sum([1.0] + [1e-16] * 10**6))  # => 1.0000000001 1.0000000001
ingenua = 1.0
for _ in range(10**6):
    ingenua += 1e-16
print(ingenua)  # => 1.0
```

La clave es la línea de `c`. Cuando s es grande e y pequeño, t = s + y redondeado se queda solo con la parte de y que «cabe» en la escala de s. Entonces t − s se calcula **exactamente** (son dos números próximos y su resta no redondea) y es la parte de y que entró; restándole y, queda, con signo cambiado, la parte que se perdió. El término siguiente la recupera. En el último ejemplo, sumar 10⁻¹⁶ un millón de veces a 1 con la suma ingenua no cambia nada (cada 10⁻¹⁶ es menos de media ulp de 1), mientras que Kahan acumula los 10⁻¹⁰.

Fíjate en el segundo resultado de esa línea: el `sum()` de Python también acierta. Desde Python 3.12, `sum()` con *floats* usa una variante de esta idea (la de Neumaier, que funciona también cuando un término es mayor que la suma), como cuenta el capítulo 3 de *Cómo funciona un ordenador*. Un bucle con `+=`, un `reduce`, o una suma en C o en JavaScript, no la usan. `math.fsum` va más lejos y da la suma correctamente redondeada.

Queda el truncamiento. Para Σ 1/n², el criterio de la integral dice que lo que falta tras N términos está entre 1/(N + 1) y 1/N: con un millón de términos, el error de truncamiento es de 10⁻⁶, diez mil millones de veces mayor que el de redondeo. Sumar bien no sirve de nada si cortas demasiado pronto, y sumar más términos de una serie lenta es caro. La salida es **estimar la cola** y sumarla:

```python
cola_estimada = (1 / (N + 1) + 1 / N) / 2
print(abs(math.pi**2 / 6 - exacta) > 9.9e-7)  # => True
print(abs(math.pi**2 / 6 - (exacta + cola_estimada)) < 1e-12)  # => True
```

Con la media de las dos cotas como estimación de la cola, el error baja de 10⁻⁶ a menos de 10⁻¹²: seis cifras más sin sumar ni un término más. Es la misma idea de corregir el error estimado que la extrapolación de Richardson del capítulo 13.

## Con el ordenador

Un problema de *Diseño de placas* (capítulo 13) y de *Electromagnetismo y ondas* (capítulo 23): una pista de 50 Ω une un driver con una resistencia de salida de 25 Ω y una carga de 200 Ω que no está adaptada. Cuando el driver pasa de 0 a 5 V, en la línea entra una onda de 5·50/(25 + 50) = 3,33 V. Al llegar a la carga, una parte se refleja con el coeficiente Γ_L = (200 − 50)/(200 + 50) = 0,6; vuelve al driver y se refleja otra vez con Γ_S = (25 − 50)/(25 + 50) = −⅓; y así indefinidamente. En la carga se suman la onda que llega y la reflejada, de modo que cada viaje de ida y vuelta añade a la tensión de la carga lo que añadió el anterior multiplicado por Γ_S·Γ_L = −0,2. La tensión final es una serie geométrica, y debe coincidir con el divisor de continua 5·200/(25 + 200), que es lo que se ve cuando las reflexiones se apagan.

```python
fuente, rs, z0, rl = 5.0, 25.0, 50.0, 200.0
v1 = fuente * z0 / (rs + z0)
gamma_l = (rl - z0) / (rl + z0)
gamma_s = (rs - z0) / (rs + z0)
r = gamma_s * gamma_l

carga = []
paso, total = v1 * (1 + gamma_l), 0.0
for viaje in range(8):
    total += paso
    carga.append(round(total, 4))
    paso *= r
print(carga)  # => [5.3333, 4.2667, 4.48, 4.4373, 4.4459, 4.4442, 4.4445, 4.4444]

suma_serie = v1 * (1 + gamma_l) / (1 - r)
divisor = fuente * rl / (rs + rl)
print(round(suma_serie, 6), round(divisor, 6))  # => 4.444444 4.444444
print(abs(suma_serie - divisor) < 1e-12)  # => True
```

La tensión de la carga empieza en 5,33 V (un sobreimpulso del 20 % que un osciloscopio vería como *ringing* escalonado), baja a 4,27, sube a 4,48… y converge alternando, como la geométrica de razón negativa de la figura, a 4,444 V: exactamente el divisor de continua. Como |r| = 0,2, cada viaje reduce el error a la quinta parte: tras 8 viajes ya está a menos de 0,1 mV. Con |r| cerca de 1 (una fuente con poca resistencia y una carga casi abierta), las reflexiones tardarían mucho más en apagarse: es el cálculo que decide si una línea necesita terminación.

## Resumen

- Una **sucesión** converge a L si, para cada tolerancia ε, todos los términos a partir de uno quedan a menos de ε de L. Puede también divergir a infinito u oscilar. Toda sucesión creciente y acotada converge.
- Una **serie** es la sucesión de sus **sumas parciales**: converge si estas tienen límite. Si converge, sus términos tienden a 0, pero no al revés.
- **Geométrica**: Σ rⁿ = 1/(1 − r) si |r| < 1, y diverge si |r| ≥ 1. Suma parcial (1 − rᴺ⁺¹)/(1 − r). Aparece en filtros IIR (ganancia en continua, tiempo de asentamiento), en la cuota de un préstamo, en el array dinámico y en las reflexiones de una línea.
- La **armónica** Σ 1/n diverge, como ln n; Σ 1/nᵖ converge solo si p > 1 (**criterio de la integral**).
- **Criterios**: comparación con una serie conocida; cociente (converge si |aₙ₊₁/aₙ| → q < 1, no dice nada si q = 1); alternada (converge si los términos decrecen a 0, con error menor que el primer término despreciado).
- Las series **condicionalmente** convergentes cambian de suma al reordenarlas; las **absolutamente** convergentes, no.
- En coma flotante, el orden importa: suma de menor a mayor, o usa la **suma de Kahan**, `sum()` (Neumaier, desde 3.12) o `math.fsum`. «Parar cuando la suma no cambie» no detecta la divergencia, y el error de truncamiento suele ser mucho mayor que el de redondeo: estima la cola.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuánto vale 0,999…? Escríbelo como una serie geométrica y explica el resultado. ¿Por qué Σ (1,01)ⁿ diverge aunque cada término sea solo un 1 % mayor que el anterior?</summary>

0,999… = 9/10 + 9/100 + 9/1000 + … = 0,9·(1 + 0,1 + 0,01 + …), una geométrica de razón 0,1 multiplicada por 0,9. Su suma es 0,9·1/(1 − 0,1) = 0,9/0,9 = **1**. No es «casi 1»: el número que se escribe 0,999… se **define** como el límite de las sumas parciales 0,9; 0,99; 0,999…, y ese límite es exactamente 1. La sensación de que «le falta algo» viene de pensar en una suma parcial concreta, a la que sí le falta 10⁻ᴺ; pero la diferencia tiende a 0, y el límite no es ninguna suma parcial.

Σ (1,01)ⁿ diverge porque su razón es mayor que 1: los términos no tienden a 0, sino que crecen (1,01ⁿ se duplica cada 70 términos, más o menos, porque ln 2/ln 1,01 ≈ 69,7). Ni siquiera pasa la condición necesaria. La frontera entre converger y divergir no es «que los términos crezcan poco», sino |r| < 1: con r = 0,99 la serie converge (a 100) y con r = 1,01 se dispara.

```python
import math

print(round(0.9 / (1 - 0.1), 12))  # => 1.0
print(round(math.log(2) / math.log(1.01), 1))  # => 69.7
print(round(1 / (1 - 0.99), 9))  # => 100.0
```
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba con números y deduce que Σ n·xⁿ⁻¹ (n desde 1) vale 1/(1 − x)² si |x| < 1, y úsalo para sumar Σ n/2ⁿ.</summary>

La idea: la geométrica 1 + x + x² + … = 1/(1 − x) es una igualdad entre funciones de x para |x| < 1. Si derivas término a término el lado izquierdo (lo justificará el capítulo 18: dentro del radio de convergencia, una serie de potencias se puede derivar término a término), queda 1 + 2x + 3x² + … = Σ n·xⁿ⁻¹; y la derivada de 1/(1 − x) es 1/(1 − x)² (regla de la cadena del capítulo 6). Por tanto Σ n·xⁿ⁻¹ = 1/(1 − x)².

Para Σ n/2ⁿ, escribe n/2ⁿ = ½·n·(½)ⁿ⁻¹: la suma es ½·1/(1 − ½)² = ½·4 = **2**, que es lo que dio la suma numérica de la sección de criterios.

```python
for x in (0.5, -0.3, 0.9):
    serie = sum(n * x ** (n - 1) for n in range(1, 2000))
    print(abs(serie - 1 / (1 - x) ** 2) < 1e-9)
print(round(0.5 / (1 - 0.5) ** 2, 12))  # => 2.0
```

```text
True
True
True
```

Con x = 0,9 la serie converge más despacio (los términos n·0,9ⁿ⁻¹ tardan en bajar, porque n crece mientras 0,9ⁿ baja), y por eso se suman 2000 términos. Este resultado se usa, por ejemplo, para el número medio de intentos hasta el primer éxito cuando cada intento sale bien con probabilidad p: Σ n·p·(1 − p)ⁿ⁻¹ = p/p² = 1/p.
</details>

<details class="ej" markdown="1">
<summary>3. Un sensor manda una medida cada segundo y tu servicio guarda una media exponencial con α = 0,05. Tras un cambio brusco de la magnitud medida, ¿cuántas medidas tarda la media en recorrer el 95 % del salto? Si en vez de en Python lo programas en un microcontrolador con float32 y sumas cada segundo un incremento de tiempo de 1 ms a un contador de segundos, ¿qué pasa al cabo de unos días?</summary>

Con y[n] = α·x[n] + (1 − α)·y[n − 1], tras un escalón la media ha recorrido la fracción 1 − (1 − α)ᴺ del salto después de N medidas (la suma parcial de la geométrica, como en el filtro del capítulo). Despeja (0,95)ᴺ = 0,05: N = ln 0,05/ln 0,95 ≈ 58,4, así que **59 medidas**, casi un minuto. Si te parece lento, sube α; a cambio, la media filtra menos ruido.

El segundo caso es la armónica en float32 con otra cara. Un float32 tiene 24 bits de mantisa: cuando el contador pasa de 2¹⁴ = 16.384 s (unas 4,5 horas), su ulp es 2⁻⁹ ≈ 2 ms, y sumarle 1 ms ya no se representa bien: cada suma redondea a 0 o a 2 ms. A partir de 2¹⁵ s (9 horas), la ulp es de 4 ms y el incremento de 1 ms, menor que media ulp, se **absorbe**: el reloj se para. Con los mismos ayudantes del capítulo:

```python
import struct


def a_float32(x):
    return struct.unpack("f", struct.pack("f", x))[0]


t = a_float32(2.0**15)
print(a_float32(t + a_float32(0.001)) == t)  # => True
```

La solución es la de siempre: cuenta milisegundos en un **entero** (de 32 bits sin signo, da la vuelta a los 49,7 días, lo que también hay que tener en cuenta) y convierte a segundos solo para mostrarlo. O, si tienes que acumular *floats*, usa la suma de Kahan.

```python
import math

print(math.ceil(math.log(0.05) / math.log(0.95)))  # => 59
```
</details>
