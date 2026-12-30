# Proyecto: tu propia biblioteca matemática

Cada vez que llamas a `math.exp` o a `math.sin`, Python le pasa el trabajo a la **libm** del sistema, la biblioteca matemática de C (en Linux, la de glibc). Allí no hay magia: hay las ideas de los capítulos 17 a 19 aplicadas con mucho cuidado. Una serie de Taylor, que solo converge deprisa cerca de su centro (capítulo 18); una **reducción de argumento**, que lleva cualquier x a ese intervalo pequeño usando las propiedades de la función (e^(a+b) = e^a·e^b, la periodicidad del seno); unas constantes guardadas con más precisión de la que cabe en un *double*; y una medida del error en **ulp**, la distancia entre un *double* y el siguiente.

En este proyecto vas a escribir `raiz`, `exponencial`, `logaritmo`, `seno` y `coseno` solo con sumas, productos, divisiones y las funciones de `math` que separan un *double* en mantisa y exponente, y vas a medir su error contra `math` en ulp. La meta es la de una libm de verdad: **como mucho 1 ulp** de diferencia, es decir, que tu resultado sea el *double* correcto o su vecino. Repasa antes el método de Newton (capítulo 8), los polinomios de Taylor y su resto (capítulo 18), la cancelación (capítulo 4) y la representación de los *doubles* (capítulo 3 de *Cómo funciona un ordenador*).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar: de `math`, únicamente `frexp`, `ldexp`, `ulp`, `factorial` e `inf` (y las funciones de `math` que vas a imitar, para comparar); de `fractions`, `Fraction`.

## Qué vas a construir

Seis funciones públicas. El uso final:

```py
print(raiz(2.0))               # 1.414213562373095: math.sqrt(2.0) da 1.4142135623730951
print(exponencial(1.0))        # 2.7182818284590455: math.e es 2.718281828459045
print(logaritmo(10.0))         # 2.302585092994046
print(seno(math.pi))           # 1.2246467991473532e-16, y no 0
print(seno(1e22))              # -0.8522008497671888
print(error_ulp(raiz(2.0), math.sqrt(2.0)))  # 1.0: el double vecino
```

- `error_ulp(x, ref) -> float`: la distancia entre x y el valor de referencia ref, medida en ulp de ref: |x − ref|/ulp(ref).
- `raiz(x) -> float`: la raíz cuadrada, por el método de Newton. `raiz(0.0)` es 0,0 y `raiz(math.inf)` es infinito; con x < 0 lanza `ValueError`.
- `exponencial(x) -> float`: e^x. Si el resultado no cabe en un *double* (x > 709,78), lanza `OverflowError`, como `math.exp`; si es tan pequeño que se redondea a cero (x < −745,2), devuelve 0,0.
- `logaritmo(x) -> float`: el logaritmo natural. Con x ≤ 0 lanza `ValueError`; `logaritmo(math.inf)` es infinito.
- `seno(x) -> float` y `coseno(x) -> float`: para cualquier x finito, también enormes como 10²².

Todas, salvo `error_ulp`, deben quedarse a 1 ulp o menos de `math` en los argumentos normales (no en los subnormales, los números diminutos cerca de 10⁻³⁰⁸ que el capítulo 3 de *Cómo funciona un ordenador* explica).

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(error_ulp, raiz, exponencial, logaritmo, seno, coseno)` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella.

```python
import math
import random


def comprobar(error_ulp, raiz, exponencial, logaritmo, seno, coseno):
    def peor(f, ref, xs):
        return max(error_ulp(f(x), ref(x)) for x in xs)

    def falla(funcion, argumento, error):
        try:
            funcion(argumento)
        except error:
            return True
        return False

    azar = random.Random(2026)
    magnitudes = [azar.uniform(1, 2) * 10.0 ** azar.uniform(-300, 300) for _ in range(2000)]
    cerca_de_1 = [1 + azar.uniform(-0.3, 0.3) for _ in range(2000)]

    # Etapa 1: medir en ulp
    assert error_ulp(1.0, 1.0) == 0 and error_ulp(-3.5, -3.5) == 0
    assert error_ulp(1.0 + 2**-52, 1.0) == 1
    assert error_ulp(2.0 - 2**-52, 2.0) == 0.5          # debajo de 2 los doubles están el doble de juntos
    dos_mas = math.nextafter(math.nextafter(1e300, math.inf), math.inf)
    assert error_ulp(dos_mas, 1e300) == 2 and error_ulp(-dos_mas, -1e300) == 2

    # Etapa 2: la raíz cuadrada
    assert raiz(4.0) == 2.0 and raiz(1.0) == 1.0 and raiz(0.0) == 0.0
    assert raiz(math.inf) == math.inf and falla(raiz, -1.0, ValueError)
    assert peor(raiz, math.sqrt, magnitudes) <= 1
    assert peor(raiz, math.sqrt, [2.0, 3.0, 0.5, 1e-300, 1e300, 5e-310]) <= 1

    # Etapa 3: la exponencial
    assert exponencial(0.0) == 1.0 and error_ulp(exponencial(1.0), math.e) <= 1
    assert peor(exponencial, math.exp, [azar.uniform(-700, 700) for _ in range(2000)]) <= 2
    assert peor(exponencial, math.exp, [azar.uniform(-1, 1) for _ in range(2000)]) <= 2
    assert peor(exponencial, math.exp, [1e-10, -1e-10, 0.5, 709.0, -708.0]) <= 2
    assert falla(exponencial, 710.0, OverflowError) and exponencial(-800.0) == 0.0

    # Etapa 4: el logaritmo
    assert logaritmo(1.0) == 0.0 and logaritmo(math.inf) == math.inf
    assert falla(logaritmo, 0.0, ValueError) and falla(logaritmo, -2.0, ValueError)
    assert peor(logaritmo, math.log, magnitudes) <= 2
    assert peor(logaritmo, math.log, cerca_de_1) <= 2
    assert peor(logaritmo, math.log, [1 + 1e-10, 1 - 1e-12, 2.0, 0.5, 10.0]) <= 2

    # Etapa 5: seno y coseno
    angulos = [azar.uniform(-100, 100) for _ in range(2000)]
    assert seno(0.0) == 0.0 and coseno(0.0) == 1.0 and seno(1e-300) == 1e-300
    assert peor(seno, math.sin, angulos) <= 2 and peor(coseno, math.cos, angulos) <= 2
    especiales = [math.pi, math.pi / 2, 3 * math.pi, 100 * math.pi, 1e6]
    assert peor(seno, math.sin, especiales) <= 2 and peor(coseno, math.cos, especiales) <= 2
    enormes = [1e22, 2.0**60, 1e300, azar.uniform(1e9, 1e10)]
    assert peor(seno, math.sin, enormes) <= 2 and peor(coseno, math.cos, enormes) <= 2
    return "todas las pruebas superadas"
```

Las pruebas admiten 2 ulp en las funciones que `math` saca de la libm, aunque la meta sea 1, por una razón: la referencia tampoco es perfecta. `math.sqrt` es exacta (la raíz cuadrada viene redondeada correctamente por la norma IEEE 754, como la suma), pero `math.exp`, `math.log`, `math.sin` y `math.cos` dependen de la libm de cada sistema, que garantiza menos de 1 ulp de error pero no siempre el *double* más cercano. Si tu resultado y el de la libm están cada uno a menos de 1 ulp del valor exacto, los dos son uno de los dos *doubles* que lo rodean, así que se diferencian en 1 ulp como mucho; el margen de 2 es para no depender de la versión de la libm. Las pruebas de valores especiales (π, 10²²) son las que distinguen una implementación cuidadosa de una ingenua: lo verás en la etapa 5.

## Las constantes

Las reducciones de argumento necesitan ln 2 y π/2 con **más precisión de la que cabe en un *double***. No vale escribir `math.log(2)` o `math.pi / 2`: esos *doubles* tienen un error de hasta media ulp, y en la etapa 5 verás que ese error, multiplicado por un k grande, se come todas las cifras del resultado. Este bloque, que no tienes que escribir tú, las calcula con 1200 bits usando las series del capítulo 18 en **coma fija**: enteros de Python (que no tienen tamaño máximo) que representan el número multiplicado por 2¹²⁰⁰. ¿Por qué tantos? Porque el seno de un *double* enorme, como 10³⁰⁰ ≈ 2⁹⁹⁷, necesita restarle k·π/2 con k ≈ 2⁹⁹⁷, y para que el resto r conserve sus 53 bits hacen falta los bits de π hasta mucho más allá de 2⁻⁹⁹⁷. Para π, la fórmula de Machin; para ln 2, la serie de ln((1 + y)/(1 − y)) con y = ⅓, que es 2·atanh(⅓).

```python
import math
from fractions import Fraction

BITS = 1200
UNO = 1 << BITS                         # el 1 en coma fija: los números van multiplicados por 2^1200


def atan_inversa(n):
    """arctan(1/n) en coma fija, con la serie 1/n - 1/(3n³) + 1/(5n⁵) - …"""
    total, potencia, k = 0, UNO // n, 0
    while potencia:
        termino = potencia // (2 * k + 1)
        total += -termino if k % 2 else termino
        potencia //= n * n
        k += 1
    return total


def atanh_inversa(n):
    """atanh(1/n) en coma fija: la misma serie, con todos los signos positivos."""
    total, potencia, k = 0, UNO // n, 0
    while potencia:
        total += potencia // (2 * k + 1)
        potencia //= n * n
        k += 1
    return total


PI_FIJO = 16 * atan_inversa(5) - 4 * atan_inversa(239)
LN2_FIJO = 2 * atanh_inversa(3)


def trozos(fijo, bits, cuantos):
    """Parte un número en coma fija en `cuantos` doubles: los primeros, con solo `bits` bits."""
    partes = []
    for _ in range(cuantos - 1):
        sobran = fijo.bit_length() - bits
        alto = (fijo >> sobran) << sobran
        partes.append(alto / UNO)
        fijo -= alto
    partes.append(fijo / UNO)
    return partes


LN2_HI, LN2_LO = trozos(LN2_FIJO, 32, 2)
PIO2_1, PIO2_2, PIO2_3 = trozos(PI_FIJO // 2, 33, 3)
PIO2_FRACCION = Fraction(PI_FIJO, 2 * UNO)

print(abs(PI_FIJO / UNO - math.pi) < 1e-15, LN2_HI + LN2_LO == math.log(2))  # => True True
print(LN2_HI, LN2_LO)  # => 0.6931471803691238 1.9082149292705877e-10
print(PIO2_1, PIO2_2, PIO2_3)  # => 1.5707963267341256 6.077100506303966e-11 2.0222662487959506e-21
```

Cada serie suma términos hasta que la división entera los deja en cero; el error de cada división truncada es de una unidad de 2⁻¹²⁰⁰, y unos cientos de ellas no se notan. Lo interesante es `trozos`. LN2_HI tiene solo 32 bits significativos (sus últimos 21 bits de mantisa son ceros), y LN2_LO guarda lo que falta: juntos, LN2_HI + LN2_LO representan ln 2 con unos 85 bits. La ventaja de un LN2_HI «corto» es que **k·LN2_HI es exacto** para cualquier entero k de hasta 21 bits: el producto de un número de 32 bits por uno de 21 cabe en los 53 de la mantisa. Con π/2 se hace lo mismo en tres trozos de 33, 33 y 53 bits. `PIO2_FRACCION` es π/2 con los 1200 bits como fracción exacta, para la etapa 5.

## Etapa 1: medir en ulp

Para saber si una función está bien hace falta medir su error, y el error relativo (|x − ref|/|ref|) no es la mejor medida: entre 1 y 2 los *doubles* están separados 2⁻⁵², y entre 0,5 y 1, 2⁻⁵³, así que el mismo error relativo puede ser una ulp o dos según dónde caiga. La medida natural es la **ulp**: cuántos *doubles* hay entre tu resultado y el correcto. `math.ulp(ref)` da la distancia entre ref y el siguiente *double* hacia arriba (en valor absoluto), así que `error_ulp` es una división.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué error_ulp(2 − 2⁻⁵², 2) vale 0,5 y no 1?</summary>

Porque 2 − 2⁻⁵² es el *double* inmediatamente anterior a 2, pero está en el intervalo [1, 2), donde la separación es 2⁻⁵². La ulp de 2, en cambio, es la separación en [2, 4): 2⁻⁵¹. Dividir 2⁻⁵² entre 2⁻⁵¹ da 0,5. Es una convención (medir siempre en la ulp de la referencia) que hace que, justo debajo de una potencia de dos, un *double* de distancia cuente como media ulp. No pasa nada: lo importante es que «≤ 1» siga queriendo decir «el correcto o un vecino».
</details>

## Etapa 2: la raíz cuadrada

El método de Newton del capítulo 8 calcula √m con la iteración y ← (y + m/y)/2, que dobla las cifras correctas en cada paso. Lo difícil no es la iteración, sino **de dónde empezar**: con m = 10³⁰⁰ y la semilla y = 1, el primer paso da 5·10²⁹⁹ y hacen falta cientos de iteraciones para bajar. La solución es la primera reducción de argumento del proyecto. `math.frexp(x)` separa un *double* en mantisa y exponente, x = m·2ᵉ con m en [0,5, 1), sin redondear nada (es leer los bits). Si e es par, √x = √m·2^(e/2); si es impar, pasa un factor 2 a la mantisa para que lo sea. Así solo necesitas √m con m en [0,5, 2), y `math.ldexp(y, n)`, que calcula y·2ⁿ también sin redondear, monta el resultado.

En ese intervalo, la recta tangente de √m en m = 1 (capítulo 8), y ≈ (1 + m)/2, es una semilla con un error de menos del 7 %. Con convergencia cuadrática, 7 % → 0,2 % → 3·10⁻⁶ → 10⁻¹¹ → 10⁻²²: cuatro o cinco pasos bastan.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué hace falta que el exponente sea par?</summary>

Porque √(2ᵉ) = 2^(e/2) solo es una potencia de dos entera si e es par. Con e impar, escribe x = (2m)·2^(e−1): ahora el exponente e − 1 es par y la mantisa 2m está en [1, 2). Por eso el intervalo de la mantisa reducida es [0,5, 2) y no [0,5, 1). Cuidado con los negativos: en Python, `-3 % 2` vale 1 y `-3 // 2` vale −2, que es lo que quieres (−3 − 1 = −4, y −4 // 2 = −2).
</details>

<details class="ej" markdown="1">
<summary>Pista: la prueba con 5·10⁻³¹⁰ falla</summary>

5·10⁻³¹⁰ es un número **subnormal**: está por debajo del menor *double* normal (2,2·10⁻³⁰⁸) y tiene menos bits de mantisa. `math.frexp` lo maneja bien (devuelve una mantisa normal y un exponente muy negativo, −1027), así que tu reducción debería funcionar. Si falla, probablemente estés calculando el exponente de otra forma (con logaritmos, por ejemplo) o empezando Newton desde una semilla fija en lugar de reducir.
</details>

## Etapa 3: la exponencial

La serie de e^x converge para todo x, pero ya viste en el capítulo 18 que lejos de 0 pierde cifras. La reducción de argumento usa e^(a+b) = e^a·e^b y que multiplicar por una potencia de dos es exacto. Escribe

x = k·ln 2 + r,  con k entero y |r| ≤ ln 2/2 ≈ 0,347

Entonces e^x = 2ᵏ·e^r: e^r sale de la serie con r pequeño, y el 2ᵏ es un `ldexp`. Para elegir k, redondea x/ln 2 al entero más cercano. Para calcular r, resta k·ln 2 en dos trozos, primero k·LN2_HI (exacto) y luego k·LN2_LO: r = (x − k·LN2_HI) − k·LN2_LO.

¿Cuántos términos? El resto de Lagrange del capítulo 18: con |r| ≤ 0,347, el error relativo del polinomio de grado n es menor que 0,347ⁿ⁺¹/(n + 1)! (más o menos, porque e^r está entre 0,7 y 1,4). Calcula el n que lo deja muy por debajo de 2⁻⁵³ ≈ 1,1·10⁻¹⁶, y evalúa el polinomio con el **esquema de Horner**: 1 + r·(1 + r/2·(1 + r/3·(…))), o con los coeficientes 1/k! precalculados, de dentro afuera. Horner hace n productos y n sumas, y acumula menos redondeo que calcular cada potencia por separado.

![Gráfica en escala logarítmica de la cota del error del polinomio de Taylor de e^r en el intervalo |r| ≤ ln 2/2, √2·0,347ⁿ⁺¹/(n + 1)!, frente al grado n, de 1 a 16. Los puntos azules bajan desde unos 0,08 con n = 1 hasta unos 6·10⁻²³ con n = 16, cada vez más deprisa. Una línea amarilla horizontal marca 2⁻⁵³ ≈ 1,1·10⁻¹⁶, media ulp de 1: el punto de grado 12 queda justo por encima (2,4·10⁻¹⁶) y el de grado 13, marcado con un círculo amarillo, ya está por debajo, en unos 6·10⁻¹⁸.](figures/20-exp-degree.svg "Cota del resto de Lagrange para e^r tras la reducción: el grado 13 es el primero que baja con margen de media ulp")

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no basta con r = x − k·math.log(2)?</summary>

Porque `math.log(2)` tiene un error de unas 10⁻¹⁷ (media ulp de 0,69), y k·`math.log(2)` lo multiplica por k. Con x = 700, k = 1010, y el error en r es de unas 5·10⁻¹⁴: cientos de ulp del resultado, porque e^x tiene el mismo error **relativo** que r tiene **absoluto**. Con LN2_HI exacto en el producto y LN2_LO llevando los 53 bits siguientes, el error de r baja a una fracción de ulp. Es el truco de Cody y Waite, que publicaron en 1980 en un libro sobre cómo escribir bibliotecas matemáticas.
</details>

<details class="ej" markdown="1">
<summary>Pista: los límites de 709,78 y −745,2</summary>

El mayor *double* es (2 − 2⁻⁵²)·2¹⁰²³ ≈ 1,8·10³⁰⁸, y ln(1,8·10³⁰⁸) ≈ 709,78: por encima, e^x no cabe y `math.exp` lanza `OverflowError`. Por debajo, el menor *double* positivo es 2⁻¹⁰⁷⁴ ≈ 4,9·10⁻³²⁴ (un subnormal), y e^x se redondea a 0 cuando es menor que la mitad, lo que pasa hacia x ≈ −745,13. Entre −708 y −745 el resultado es subnormal y `ldexp` lo redondea a menos bits: ahí las pruebas no te exigen nada, pero merece la pena que devuelvas un número pequeño y no un error.
</details>

## Etapa 4: el logaritmo

Ahora la propiedad es ln(m·2ᵉ) = ln m + e·ln 2. Con `frexp` tienes m en [0,5, 1) y e; mejor aún, si m < √½, pasa un factor 2 a la mantisa (como en la raíz), y m queda en [0,707, 1,414), centrado en 1. Así, cuando x está cerca de 1, e = 0 y no se suma nada grande a un ln m diminuto: no hay cancelación.

Para ln m, la serie de ln(1 + f) del capítulo 18 con f = m − 1 converge (|f| ≤ 0,414), pero despacio. Usa la que converge deprisa, la del mismo capítulo:

ln m = ln((1 + s)/(1 − s)) = 2·(s + s³/3 + s⁵/5 + …),  con s = (m − 1)/(m + 1) = f/(2 + f)

Con m en [0,707, 1,414], |s| ≤ 0,172, y cada término es unas 34 veces menor que el anterior. Al final, suma e·ln 2 en dos trozos: e·LN2_HI + (e·LN2_LO + ln m).

<details class="ej" markdown="1">
<summary>Pista: sale bien casi siempre, pero hay puntos con 2 o 3 ulp de error</summary>

Si calculas ln m como 2·s·(1 + s²/3 + s⁴/5 + …), el error está dominado por el redondeo de s = f/(2 + f), que se arrastra entero al resultado. El arreglo es dejar que el término principal sea f, que es **exacto** (m − 1 no redondea: m está entre 0,7 y 1,4, y la resta de dos números tan próximos es exacta, el lema de Sterbenz), y calcular con s solo una corrección pequeña. Como 2s = f − s·f (compruébalo: s·(2 + f) = f), queda

ln m = f − s·(f − R),  con R = 2·(s²/3 + s⁴/5 + …) = s²·(2/3 + 2s²/5 + …)

El redondeo de s ahora solo afecta a s·(f − R), que es del orden de f²/2: unas cuantas veces menor que el resultado. Es el mismo principio que la suma de Kahan del capítulo 17: que lo grande sea exacto y el error caiga en lo pequeño.
</details>

## Etapa 5: seno y coseno

La reducción del seno usa la periodicidad: x = k·(π/2) + r con |r| ≤ π/4, y según el **cuadrante** k mod 4, el seno de x es sin r, cos r, −sin r o −cos r:

![Circunferencia de radio 1 en el plano, dividida en cuatro sectores de 90° centrados en los semiejes, con los bordes en las diagonales a 45°, 135°, 225° y 315°. El sector de la derecha, centrado en el ángulo 0, lleva el rótulo k mod 4 = 0: sin x = sin r, cos x = cos r. El de arriba, centrado en 90°, k mod 4 = 1: sin x = cos r, cos x = −sin r. El de la izquierda, centrado en 180°, k mod 4 = 2: sin x = −sin r, cos x = −cos r. El de abajo, centrado en 270°, k mod 4 = 3: sin x = −cos r, cos x = sin r. El sector de la derecha está sombreado en azul, con el rótulo |r| ≤ π/4. Un ángulo de ejemplo x, en amarillo, en el sector de arriba, muestra r como lo que se aparta de 90°.](figures/20-sin-quadrants.svg "Reducción del seno y el coseno: k elige el sector y r es lo que se aparta del centro, como mucho π/4")

Con |r| ≤ π/4 ≈ 0,785, las series de sin r y cos r del capítulo 18 necesitan más términos que la exponencial (r es mayor): calcula cuántos con la cota del resto. Evalúalas como en la etapa 4, con el término principal exacto: sin r = r + r·z·(−1/3! + z/5! − …) y cos r = 1 − (z/2 − z²·(1/4! − z/6! + …)), con z = r².

La parte delicada es r. Para x = `math.pi`, el seno correcto es sin(`math.pi`) ≈ 1,2246·10⁻¹⁶ (`math.pi` no es π, sino un *double* que se queda 1,2246·10⁻¹⁶ por debajo). Si restas 2·(`math.pi`/2), obtienes exactamente 0, y un error del cien por cien. Con los tres trozos de π/2 de la sección de las constantes, r = ((x − k·PIO2_1) − k·PIO2_2) − k·PIO2_3 da ese 1,2246·10⁻¹⁶ con todas sus cifras. Como PIO2_1 y PIO2_2 tienen 33 bits, los productos son exactos mientras k quepa en 20 bits, es decir, para |x| < 2¹⁹ más o menos.

Para |x| más grandes, haz la reducción **exacta** con `Fraction`: `Fraction(x)` es el valor exacto del *double* (todo *double* es una fracción con un denominador potencia de dos), y con `PIO2_FRACCION` el resto r = x − k·π/2 sale con los 1200 bits de π, sin redondear nada hasta el `float(...)` final. Es lento, pero exacto hasta valores enormes: es la idea del método de Payne y Hanek que usan las libm de verdad.

<details class="ej" markdown="1">
<summary>Pista: ¿cuántos términos de la serie necesito?</summary>

Para sin r con |r| ≤ π/4, si te quedas hasta el término de grado 2n + 1, el resto está acotado por (π/4)^(2n+3)/(2n + 3)!, y lo que importa es el error **relativo** a sin r, que es como mucho del orden de r: divide la cota entre r. Calcúlalo en un bucle y elige el primer grado que deje el error relativo por debajo de 10⁻¹⁷, con margen para el redondeo. Con el coseno, igual con las potencias pares (y cos r ≥ 0,707, así que el error relativo es parecido al absoluto).
</details>

<details class="ej" markdown="1">
<summary>Pista: el seno de 10²² sale mal aunque uso los tres trozos</summary>

Con x = 10²², k ≈ 6,4·10²¹, un número de 73 bits: k·PIO2_1 ya no es exacto (33 + 73 bits no caben en 53) y los trozos no bastan. Por eso hace falta el camino exacto con `Fraction` a partir de cierto tamaño. Comprueba también que calculas k bien: `round(x / (PIO2_1 + PIO2_2))` con x = 10²² da un k que puede estar mal en unas unidades, pero no importa para el cuadrante si luego calculas r con exactitud y k con la misma `Fraction`. Lo más sencillo es calcular k como `round(Fraction(x) / PIO2_FRACCION)` en ese camino.
</details>

<details class="ej" markdown="1">
<summary>Pista: el cuadrante sale mal con x negativos</summary>

`round` redondea al par en los empates y devuelve un entero negativo para x negativos; y en Python, `k % 4` está siempre entre 0 y 3, también con k negativo (−1 % 4 = 3), que es justo lo que quieres: x = −π/2 tiene k = −1 y cae en el cuadrante 3, donde sin x = −cos r = −1. En C o en JavaScript, `%` con negativos da negativos y habría que corregirlo.
</details>

## Para ir más allá

- **La raíz correctamente redondeada.** Newton deja la raíz a 1 ulp, pero `math.sqrt` siempre da el *double* más cercano. Con `math.fma(a, b, c)` (desde Python 3.13), que calcula a·b + c con un solo redondeo, el residuo m − y² se calcula exacto; un último paso y + residuo/(2y) corrige el último bit. Mide cuántas veces coincide tu raíz con `math.sqrt` antes y después.
- **Polinomios mejores que Taylor.** Taylor es muy bueno en el centro y peor en los bordes del intervalo. Un polinomio **minimax** (el que minimiza el error máximo en el intervalo, calculado con el algoritmo de Remez) consigue la misma precisión con menos términos. Ajusta uno de grado 5 para e^r en [−0,347, 0,347] con mínimos cuadrados sobre muchos puntos y compara su error máximo con el de Taylor del mismo grado.
- **Tablas.** Las libm modernas reducen más: x = k·ln2/2⁷ + r, con una tabla de 128 valores de 2^(j/128). El polinomio para r, ahora diminuto, es de grado 4 o 5. Pruébalo y cuenta operaciones.
- **atan y asin.** arctan x para |x| > 1 se reduce con arctan x = π/2 − arctan(1/x), y para x cerca de 1, con la fórmula de la tangente de una resta. arcsin x = arctan(x/√(1 − x²)). Con tus `raiz` y los trozos de π/2, escribe `arcotangente` y mide su error contra `math.atan`.
- **Dónde falla cada una.** Busca, con muchos puntos aleatorios, el x donde tu función tiene más error, y explica por qué es ahí. Suele ser un borde del intervalo de reducción o un punto donde el resultado es casi cero.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
def error_ulp(x, ref):
    return abs(x - ref) / math.ulp(ref)


def raiz(x):
    if x < 0:
        raise ValueError("raíz cuadrada de un número negativo")
    if x == 0 or x == math.inf:
        return x
    m, e = math.frexp(x)                # x = m·2^e, con m en [0,5, 1)
    if e % 2:
        m, e = 2 * m, e - 1             # exponente par; m en [0,5, 2)
    y = (1 + m) / 2                     # la tangente de √m en m = 1
    for _ in range(5):
        y = (y + m / y) / 2
    return math.ldexp(y, e // 2)


def horner(coeficientes, x):
    total = 0.0
    for c in reversed(coeficientes):
        total = total * x + c
    return total


EXP_MAX, EXP_MIN = 709.782712893384, -745.2
EXP_COEFS = [1 / math.factorial(k) for k in range(14)]


def exponencial(x):
    if x > EXP_MAX:
        raise OverflowError("e^x no cabe en un double")
    if x < EXP_MIN:
        return 0.0
    k = round(x / (LN2_HI + LN2_LO))
    r = (x - k * LN2_HI) - k * LN2_LO   # |r| <= ln2/2; k·LN2_HI es exacto
    return math.ldexp(horner(EXP_COEFS, r), k)


RAIZ_MEDIO = raiz(0.5)
LOG_COEFS = [2 / (2 * k + 1) for k in range(1, 12)]


def logaritmo(x):
    if x <= 0:
        raise ValueError("el logaritmo solo existe para números positivos")
    if x == math.inf:
        return x
    m, e = math.frexp(x)
    if m < RAIZ_MEDIO:
        m, e = 2 * m, e - 1             # m en [0,707, 1,414)
    f = m - 1                           # exacto
    s = f / (2 + f)
    z = s * s
    resto = z * horner(LOG_COEFS, z)
    ln_m = f - s * (f - resto)
    return e * LN2_HI + (e * LN2_LO + ln_m)


SIN_COEFS = [(-1) ** k / math.factorial(2 * k + 1) for k in range(1, 9)]
COS_COEFS = [(-1) ** k / math.factorial(2 * k) for k in range(2, 10)]
CODY_WAITE_MAX = 2.0**19


def reducir(x):
    """k y r con x = k·π/2 + r y |r| <= π/4 (un poco más, por el redondeo de k)."""
    if abs(x) < CODY_WAITE_MAX:
        k = round(x / (PIO2_1 + PIO2_2))
        return k, ((x - k * PIO2_1) - k * PIO2_2) - k * PIO2_3
    exacto = Fraction(x)
    k = round(exacto / PIO2_FRACCION)
    return k, float(exacto - k * PIO2_FRACCION)


def sin_reducido(r):
    z = r * r
    return r + r * z * horner(SIN_COEFS, z)


def cos_reducido(r):
    z = r * r
    return 1 - (z / 2 - z * z * horner(COS_COEFS, z))


def seno(x):
    k, r = reducir(x)
    return (sin_reducido(r), cos_reducido(r), -sin_reducido(r), -cos_reducido(r))[k % 4]


def coseno(x):
    k, r = reducir(x)
    return (cos_reducido(r), -sin_reducido(r), -cos_reducido(r), sin_reducido(r))[k % 4]


print(comprobar(error_ulp, raiz, exponencial, logaritmo, seno, coseno))  # => todas las pruebas superadas
```

Y el ejemplo de «Qué vas a construir», con una medida del error en más puntos:

```python
print(raiz(2.0), exponencial(1.0))  # => 1.414213562373095 2.7182818284590455
print(error_ulp(raiz(2.0), math.sqrt(2.0)), error_ulp(exponencial(1.0), math.e))  # => 1.0 1.0
print(seno(math.pi), seno(1e22))  # => 1.2246467991473532e-16 -0.8522008497671888
print(round(logaritmo(10.0), 14))  # => 2.30258509299405

azar = random.Random(1)
puntos = {
    "raiz": (raiz, math.sqrt, [azar.uniform(1, 2) * 10.0 ** azar.uniform(-300, 300) for _ in range(5000)]),
    "exponencial": (exponencial, math.exp, [azar.uniform(-700, 700) for _ in range(5000)]),
    "logaritmo": (logaritmo, math.log, [azar.uniform(0.5, 2) for _ in range(5000)]),
    "seno": (seno, math.sin, [azar.uniform(-100, 100) for _ in range(5000)]),
    "coseno": (coseno, math.cos, [azar.uniform(-100, 100) for _ in range(5000)]),
}
peores = {nombre: max(error_ulp(f(x), ref(x)) for x in xs) for nombre, (f, ref, xs) in puntos.items()}
print(all(error <= 2 for error in peores.values()))  # => True
exactas = sum(raiz(x) == math.sqrt(x) for x in puntos["raiz"][2]) / 5000
print(0.6 < exactas < 0.9)  # => True
```

`raiz(2.0)` y `exponencial(1.0)` caen justo en el *double* vecino del correcto: 1 ulp, dentro de la meta (la primera propuesta de «Para ir más allá» arregla la raíz). En mis pruebas, con la libm de glibc 2.44, las cinco funciones se quedan a 1 ulp o menos de `math` en todos los puntos (el bloque admite 2, la misma cota que las pruebas, porque `math` es la libm de cada máquina y otra versión puede redondear distinto algún caso), y la raíz coincide exactamente con `math.sqrt` en tres de cada cuatro casos (en el resto, se queda en el *double* vecino).

Detalles que merece la pena mirar:

- **Reducir, aproximar, reconstruir.** Las cuatro funciones siguen el mismo esquema: una propiedad exacta de la función (√(m·2ᵉ) = √m·2^(e/2), e^(k·ln2 + r) = 2ᵏ·e^r, ln(m·2ᵉ) = ln m + e·ln 2, sin(x + π/2) = cos x) lleva el argumento a un intervalo pequeño, un polinomio lo resuelve allí, y la propiedad, al revés, reconstruye el resultado. Es la estructura de todas las libm. La parte analítica (el polinomio) es la más fácil; casi todo el cuidado está en que la reducción y la reconstrucción no pierdan bits.
- **`frexp` y `ldexp` son exactos.** No calculan nada: leen y escriben el exponente del *double*. Por eso la reducción por potencias de dos no añade error, y por eso las libm reducen siempre en base 2 aunque la función sea en base e.
- **El trozo alto exacto.** Cody-Waite parte la constante para que el producto grande, k·C_alto, sea exacto, y la resta x − k·C_alto también (son dos números casi iguales). Todo el error queda en el producto pequeño, k·C_bajo, que pesa mucho menos. Es la misma idea que en el logaritmo (el término f exacto) y que en la suma de Kahan: hacer exacto lo grande.
- **El valor de sin(`math.pi`).** Devolver 0 parece más «correcto», pero no lo es: `math.pi` es un número concreto, 3,141592653589793115997…, y su seno es 1,2246·10⁻¹⁶. Una libm que devolviera 0 se equivocaría al cien por cien. Por eso `math.sin(math.pi)` no da 0, y por eso la identidad de Euler del capítulo 19 dejaba una parte imaginaria de 1,22·10⁻¹⁶.
- **`Fraction` como Payne-Hanek de juguete.** La reducción exacta multiplica k por una π/2 de 1200 bits. Las libm reales hacen lo mismo con una tabla de bits de 2/π y aritmética entera, guardando solo los bits que importan para el x concreto. Con `Fraction` se ve la idea sin la ingeniería: cuesta unos microsegundos por llamada, y por eso solo se usa por encima de 2¹⁹.
- **Por qué 1 ulp y no 0,5.** Dar siempre el *double* más cercano (redondeo correcto) es mucho más difícil: hay valores de x para los que e^x está tan cerca del punto medio entre dos *doubles* que hacen falta más de cien bits de precisión para decidir. Las libm de uso general aceptan un error de menos de 1 ulp. Desde 2022, el proyecto CORE-MATH ha publicado versiones correctamente redondeadas de muchas funciones, y la norma IEEE 754, desde su revisión de 2008, las recomienda.
</details>
