# Números complejos y la fórmula de Euler

En *Circuitos* (capítulo 21) cambiaste las senoides por números complejos, los fasores, y las cuentas de alterna se volvieron sumas y productos. En *Señales y control* las señales se descomponen en exponenciales complejas e^(jωt), y los polos de un sistema viven en un plano complejo. Funciona, pero queda una pregunta que un libro de circuitos no tiene tiempo de contestar: ¿por qué una **exponencial** con un exponente imaginario da vueltas? e^x es una curva que sube; ¿qué sentido tiene elevar e a jθ, y por qué sale cos θ + j·sin θ?

Este capítulo contesta con lo que ya tienes: las series del capítulo 18. Vas a repasar los números complejos desde el principio (por qué hacen falta, sus dos formas, por qué multiplicar es girar), a **deducir** la fórmula de Euler metiendo un número imaginario en la serie de e^x, y a sacar de ella las raíces de la unidad (las de la FFT), las raíces complejas de una ecuación de segundo grado (las del RLC) y el misterio del radio de convergencia que dejó pendiente el capítulo 18. Todo con el módulo `cmath` de Python.

Una nota de notación: en matemáticas la unidad imaginaria se escribe **i**, y es lo que usa este libro. En electrónica se escribe **j**, porque i ya es la corriente, y Python también usa j (`1j`). Es la misma cosa con otro nombre.

## Por qué hacen falta

La historia habitual dice que los complejos se inventaron para resolver x² + 1 = 0. No es verdad: durante siglos, ante una ecuación sin solución, los matemáticos simplemente decían que no la tenía. Lo que obligó a tomarlos en serio fue una ecuación que **sí** tiene solución real. En el siglo XVI se encontró una fórmula para las ecuaciones de tercer grado (se publicó en el *Ars Magna* de Cardano, en 1545), y Rafael Bombelli la aplicó a x³ = 15x + 4, cuya solución x = 4 se comprueba de cabeza (64 = 60 + 4). La fórmula da:

x = ∛(2 + √−121) + ∛(2 − √−121)

En mitad de la cuenta aparece la raíz de un número negativo. Bombelli se atrevió a operar con √−1 como si fuera un número más, con la regla (√−1)² = −1, y vio que (2 + √−1)³ = 2 + 11·√−1 = 2 + √−121. Así que las dos raíces cúbicas valen 2 + √−1 y 2 − √−1, y su suma es 4: la parte imaginaria se cancela y queda la solución real. Python, que sabe operar con complejos, repite la cuenta:

```python
import cmath

raiz = cmath.sqrt(-121)
print(raiz)  # => 11j
a = (2 + raiz) ** (1 / 3)
b = (2 - raiz) ** (1 / 3)
print(round(a.real, 12), round(a.imag, 12))  # => 2.0 1.0
print(round((a + b).real, 12), abs((a + b).imag) < 1e-15)  # => 4.0 True
print((2 + 1j) ** 3)  # => (2+11j)
```

Los complejos aparecieron, pues, como un camino que pasa por fuera de los reales para llegar a un resultado real. Es lo mismo que hacen los fasores: la tensión de un circuito es real, pero el camino más corto para calcularla pasa por el plano complejo.

## Forma binómica y operaciones

Un **número complejo** es un par de números reales escrito z = a + bi, con la regla **i² = −1**. Se llama a la **parte real** (Re z) y b a la **parte imaginaria** (Im z; ojo, la parte imaginaria es b, un número real). Las operaciones son las de siempre con polinomios en i, sustituyendo i² por −1:

- Suma: (a + bi) + (c + di) = (a + c) + (b + d)i.
- Producto: (a + bi)(c + di) = ac + adi + bci + bd·i² = (ac − bd) + (ad + bc)i.
- **Conjugado**: z̄ = a − bi (cambia el signo de la parte imaginaria). Cumple z·z̄ = a² + b², un número real y positivo.
- **Módulo**: |z| = √(a² + b²) = √(z·z̄).
- División: multiplica arriba y abajo por el conjugado del denominador, que deja un denominador real: (a + bi)/(c + di) = (a + bi)(c − di)/(c² + d²).

```python
z, w = 2 + 3j, 4 - 1j
print(z + w, z * w)  # => (6+2j) (11+10j)
print(z.conjugate(), z * z.conjugate())  # => (2-3j) (13+0j)
print((1 + 2j) / (3 - 4j))  # => (-0.2+0.4j)
print(abs(3 + 4j))  # => 5.0
```

El producto (2 + 3i)(4 − i) = 8 − 2i + 12i − 3i² = 8 + 10i + 3 = 11 + 10i. Y (1 + 2i)/(3 − 4i) = (1 + 2i)(3 + 4i)/25 = (3 + 4i + 6i + 8i²)/25 = (−5 + 10i)/25 = −0,2 + 0,4i.

Con estas reglas, los complejos cumplen todas las propiedades de los reales que usas al despejar (conmutativa, asociativa, distributiva, todo número distinto de cero tiene inverso). Lo que pierden es el **orden**: no tiene sentido decir que 1 + i es mayor o menor que i. Por eso una desigualdad entre complejos solo tiene sentido entre sus módulos.

## El plano complejo y la forma polar

Un complejo es un par de números, así que se puede dibujar como un punto del plano: la parte real en el eje horizontal y la imaginaria en el vertical. Es el **plano complejo**. Visto así, sumar complejos es sumar flechas (como los vectores del capítulo 2 de *Electromagnetismo y ondas*), el conjugado es la reflexión respecto al eje real, y el módulo es la longitud de la flecha (Pitágoras).

Un punto del plano también se puede dar con su distancia al origen y su ángulo: es la **forma polar**. El ángulo, medido desde el eje real positivo en sentido antihorario y en radianes, se llama **argumento**, arg z. Las conversiones salen de la trigonometría del capítulo 3:

- De polar a binómica: a = r·cos θ, b = r·sin θ, así que z = r·(cos θ + i·sin θ).
- De binómica a polar: r = √(a² + b²) y θ = atan2(b, a).

Para el ángulo hay que usar **atan2**, no arctan(b/a): el cociente b/a no distingue 1 + i de −1 − i (los dos dan 1), y atan2 mira los signos de b y a por separado para saber en qué cuadrante está el punto. Además, el argumento no es único: θ y θ + 2π señalan el mismo punto. Se toma un **valor principal**, el que está en (−π, π], y es el que devuelven `cmath.phase` y `math.atan2`.

```python
import cmath
import math

z = 3 + 4j
r, theta = cmath.polar(z)
print(r, round(theta, 6), round(math.degrees(theta), 2))  # => 5.0 0.927295 53.13
print(round(cmath.phase(1 + 1j), 6), round(cmath.phase(-1 - 1j), 6))  # => 0.785398 -2.356194
vuelta = cmath.rect(r, theta)
print(abs(vuelta - z) < 1e-15)  # => True
```

![Plano complejo con el eje real horizontal y el eje imaginario vertical, marcados de −4 a 4. Una flecha azul va del origen al punto z = 3 + 4i. Líneas discontinuas grises bajan desde el punto a los ejes, en 3 sobre el eje real y en 4 sobre el imaginario. Un arco marca el ángulo θ ≈ 53,13° (0,927 rad) entre el eje real y la flecha, y la flecha lleva el rótulo |z| = 5. Una flecha amarilla va al conjugado, z̄ = 3 − 4i, simétrico respecto al eje real.](figures/19-complex-plane.svg "El complejo 3 + 4i en el plano: forma binómica (3, 4), forma polar (5, 53,13°) y su conjugado")

## Multiplicar es girar

La forma polar hace visible lo que el producto hace. Multiplica dos complejos en forma polar, z = r(cos α + i·sin α) y w = s(cos β + i·sin β):

z·w = r·s·[(cos α·cos β − sin α·sin β) + i·(sin α·cos β + cos α·sin β)]

Los dos paréntesis son las fórmulas del coseno y del seno de una suma del capítulo 3: cos(α + β) y sin(α + β). Así que

z·w = r·s·(cos(α + β) + i·sin(α + β))

**Al multiplicar, los módulos se multiplican y los argumentos se suman.** Multiplicar por un complejo de módulo 1 es girar sin cambiar el tamaño; multiplicar por i (módulo 1, argumento π/2) es girar 90°: i·(a + bi) = −b + ai. Dos giros de 90° son media vuelta, y por eso i·i = −1: la regla que parecía arbitraria es, en el plano, que dos cuartos de vuelta dan media.

![Plano complejo, primer cuadrante, con los dos ejes marcados de 1 a 3. Una flecha negra va del origen a z = 2 + i, con módulo √5 ≈ 2,24 y argumento 26,6°. Una flecha azul va a w = 1 + i, con módulo √2 ≈ 1,41 y argumento 45°. Una flecha amarilla va al producto z·w = 1 + 3i, con módulo √10 ≈ 3,16 (el producto de los dos módulos) y argumento 71,6° (la suma de los dos argumentos). Un arco amarillo desde el eje real hasta la flecha del producto lleva el rótulo 71,6° = 26,6° + 45°.](figures/19-multiply-rotate.svg "Multiplicar complejos: los módulos se multiplican y los ángulos se suman")

Una consecuencia inmediata, la **fórmula de De Moivre**: elevar a n es multiplicar n veces, así que (cos θ + i·sin θ)ⁿ = cos nθ + i·sin nθ. Y de regalo salen identidades trigonométricas que de otra forma hay que memorizar. Con n = 3, desarrolla el cubo como (a + b)³ y separa la parte real:

cos 3θ = cos³θ − 3·cos θ·sin²θ = 4·cos³θ − 3·cos θ

(usando sin²θ = 1 − cos²θ). Compruébalo:

```python
import math

for theta in (0.3, 1.0, 2.5):
    print(abs(math.cos(3 * theta) - (4 * math.cos(theta) ** 3 - 3 * math.cos(theta))) < 1e-14)
```

```text
True
True
True
```

## La fórmula de Euler, deducida de las series

Ya sabes que multiplicar por un complejo de módulo 1 es girar, y que los ángulos se suman al multiplicar. Una función que convierte sumas en productos, f(α + β) = f(α)·f(β), es justo lo que hace la exponencial: e^(α+β) = e^α·e^β. Eso sugiere que el giro de ángulo θ, cos θ + i·sin θ, se comporte como una exponencial de θ. *Circuitos* lo presentó con una intuición (muchos giros diminutos, como el interés compuesto). Aquí lo vas a deducir.

El capítulo 18 dejó escrita e^x como una serie que converge para todo x real:

e^x = 1 + x + x²/2! + x³/3! + x⁴/4! + …

En esa serie solo hay sumas y productos, que también tienen sentido con complejos. Así que se **define** la exponencial de un complejo z con la misma serie: e^z = Σ zᵏ/k!. Converge para todo z (el criterio del cociente funciona igual con módulos: |zᵏ⁺¹/(k + 1)!| / |zᵏ/k!| = |z|/(k + 1) → 0). Ahora sustituye z = iθ, con θ real, y usa las potencias de i, que van en ciclo: i⁰ = 1, i¹ = i, i² = −1, i³ = −i, i⁴ = 1…

e^(iθ) = 1 + iθ − θ²/2! − iθ³/3! + θ⁴/4! + iθ⁵/5! − θ⁶/6! − …

Separa los términos sin i de los que llevan i (en una serie absolutamente convergente se puede reordenar, como viste en el capítulo 17):

e^(iθ) = (1 − θ²/2! + θ⁴/4! − θ⁶/6! + …) + i·(θ − θ³/3! + θ⁵/5! − …)

El primer paréntesis es la serie del coseno y el segundo la del seno, del capítulo 18. Así que:

**e^(iθ) = cos θ + i·sin θ**  (fórmula de Euler)

No hay ningún misterio escondido: es lo que sale de sumar la serie de la exponencial con un exponente imaginario. Puedes verlo sumando la serie término a término. Con θ = π, las sumas parciales van girando en espiral alrededor de −1 hasta caer en él:

```python
import cmath
import math

suma, termino = 0j, 1 + 0j
for k in range(8):
    suma += termino
    print(k, round(suma.real, 4), round(suma.imag, 4))
    termino *= 1j * math.pi / (k + 1)
```

```text
0 1.0 0.0
1 1.0 3.1416
2 -3.9348 3.1416
3 -3.9348 -2.0261
4 0.1239 -2.0261
5 0.1239 0.524
6 -1.2114 0.524
7 -1.2114 -0.0752
```

Cada término es el anterior multiplicado por iπ/k: girado 90° y escalado por π/k. Los primeros pasos crecen (π/1, π/2 son mayores que 1) y luego, cuando k pasa de π, se encogen. El resultado es una espiral cuadrada que se cierra sobre −1:

![Plano complejo con los puntos de las sumas parciales de la serie de e^(iπ), del término 0 al 12, unidos por segmentos azules que forman una espiral de ángulos rectos. Empieza en 1, sube a 1 + 3,14i, va a la izquierda hasta −3,93 + 3,14i, baja hasta −3,93 − 2,03i, va a la derecha hasta 0,12 − 2,03i, sube hasta 0,12 + 0,52i, y sigue con segmentos cada vez más cortos hasta posarse en −1, marcado con un círculo amarillo. Un círculo gris discontinuo de radio 1 rodea el origen. Los seis primeros puntos llevan los rótulos S₀ a S₅.](figures/19-euler-spiral.svg "Las sumas parciales de la serie de e^(iπ): cada término gira 90° respecto al anterior y la espiral se cierra en −1")

```python
total, termino = 0j, 1 + 0j
for k in range(40):
    total += termino
    termino *= 1j * math.pi / (k + 1)
print(abs(total + 1) < 1e-15)  # => True
print(cmath.exp(1j * math.pi))  # => (-1+1.2246467991473532e-16j)
```

Con θ = π sale e^(iπ) = −1, la **identidad de Euler**, e^(iπ) + 1 = 0. El ordenador no da exactamente −1: da una parte imaginaria de 1,22·10⁻¹⁶, que es sin(π) calculado con el π de un *double*, que no es exactamente π (es lo que vale sin x cerca de π: π − `math.pi` ≈ 1,22·10⁻¹⁶). El capítulo 20 vuelve sobre ese número.

Hay que distinguir, como siempre, definición y teorema. Que e^z para z complejo sea la serie es una **definición**: no había otra cosa que pudiera significar. Que esa definición conserve la propiedad e^(z+w) = e^z·e^w es un **teorema** (se demuestra multiplicando las dos series término a término, un cálculo que no hago aquí). Con él, toda la forma polar se resume en una línea:

z = r·e^(iθ), y z·w = r·e^(iα)·s·e^(iβ) = r·s·e^(i(α+β))

Y se puede leer al revés: e^(i(α+β)) = e^(iα)·e^(iβ) = (cos α + i·sin α)(cos β + i·sin β); igualando las partes reales y las imaginarias de los dos lados salen cos(α + β) y sin(α + β), las fórmulas de la suma de ángulos que el capítulo 3 solo comprobó con números (el ejercicio 2 hace la resta).

## Lo que da la fórmula de Euler

Despejando de e^(iθ) y e^(−iθ) = cos θ − i·sin θ, el seno y el coseno se escriben como exponenciales:

cos θ = (e^(iθ) + e^(−iθ))/2,  sin θ = (e^(iθ) − e^(−iθ))/(2i)

Un coseno es la suma de dos giros en sentidos opuestos, cuyas partes imaginarias se cancelan. Es exactamente lo que dice el espectro de dos caras de *Señales y control* (capítulos 4 y 5): un coseno real de frecuencia f tiene una componente en +f y otra en −f, cada una con la mitad de la amplitud.

La segunda consecuencia es la que hace útiles los complejos en ingeniería. Deriva e^(iωt) respecto a t. Con la regla de la cadena del capítulo 6 (que vale igual para exponenciales complejas: se comprueba derivando la serie término a término):

d/dt e^(iωt) = iω·e^(iωt)

**Derivar una exponencial compleja es multiplicarla por iω.** En una bobina, v = L·di/dt; si la corriente es I·e^(iωt), la tensión es iωL·I·e^(iωt): la bobina se comporta como una «resistencia» de valor iωL. Es la impedancia de *Circuitos* (capítulo 22), y es la razón de que las ecuaciones diferenciales de un circuito en alterna se conviertan en ecuaciones algebraicas.

```python
w, t, h = 2 * math.pi * 50, 0.003, 1e-7
derivada = (cmath.exp(1j * w * (t + h)) - cmath.exp(1j * w * (t - h))) / (2 * h)
print(abs(derivada - 1j * w * cmath.exp(1j * w * t)) < 1e-6)  # => True
```

La derivada numérica centrada del capítulo 5, aplicada a e^(iωt) con ω = 2π·50 rad/s, coincide con iω·e^(iωt).

## Raíces de la unidad

¿Qué números complejos cumplen zⁿ = 1? En los reales solo 1 (y −1 si n es par). En los complejos, con la forma polar: si z = r·e^(iθ), entonces zⁿ = rⁿ·e^(inθ), y para que valga 1 hace falta rⁿ = 1 (así que r = 1) y nθ igual a 0 o a un número entero de vueltas: nθ = 2πk. Hay **n soluciones distintas**:

z_k = e^(2πik/n),  k = 0, 1, …, n − 1

Son las **raíces n-ésimas de la unidad**: n puntos repartidos por igual en la circunferencia de radio 1, el primero en 1. Con k = n se vuelve al principio. Su suma es 0 (por simetría, o porque son una geométrica de razón e^(2πi/n) que suma (1 − 1)/(1 − e^(2πi/n)) = 0, por la fórmula del capítulo 17).

```python
n = 8
raices = [cmath.exp(2j * math.pi * k / n) for k in range(n)]
print(all(abs(z**n - 1) < 1e-14 for z in raices))  # => True
print(abs(sum(raices)) < 1e-15)  # => True
print([(round(z.real, 3), round(z.imag, 3)) for z in raices[:3]])  # => [(1.0, 0.0), (0.707, 0.707), (0.0, 1.0)]
```

![Plano complejo con la circunferencia de radio 1 dibujada en gris. Sobre ella, ocho puntos azules separados 45°: 1, (√2/2)(1 + i), i, (√2/2)(−1 + i), −1, (√2/2)(−1 − i), −i y (√2/2)(1 − i), rotulados de z₀ a z₇ en sentido antihorario a partir de 1. Un octógono azul discontinuo une los puntos. Una flecha desde el origen hasta z₁ y un arco marcan el ángulo 2π/8 = 45°.](figures/19-roots-of-unity.svg "Las raíces octavas de la unidad: ocho puntos separados 45° en la circunferencia de radio 1")

Son los **factores de giro** de la FFT del capítulo 6 de *Señales y control*: W = e^(−2πi/N) y sus potencias, que dan la vuelta completa cada N pasos. Que W^(k+N/2) = −W^k, la propiedad que hace funcionar las mariposas, es que media vuelta en la circunferencia es cambiar de signo.

Las raíces n-ésimas de cualquier complejo salen igual. Para resolver z³ = −8, escribe −8 = 8·e^(iπ): las raíces tienen módulo ∛8 = 2 y argumentos (π + 2πk)/3, es decir, π/3, π y 5π/3. Una es real, −2, y las otras dos son 1 ± i√3. Python, con `(-8) ** (1/3)`, devuelve la primera de ellas, la de argumento π/3, que es el **valor principal**, y no −2, que es lo que esperaría alguien que solo piense en reales:

```python
principal = (-8) ** (1 / 3)
print(round(principal.real, 12), round(principal.imag, 12))  # => 1.0 1.732050807569
print(round(math.cbrt(-8), 12))  # => -2.0
```

Si quieres la raíz cúbica real, usa `math.cbrt` (desde Python 3.11).

## Raíces complejas de un polinomio

Una ecuación de segundo grado az² + bz + c = 0 con discriminante negativo no tiene raíces reales, pero en los complejos sí: la fórmula de siempre funciona, con √(b² − 4ac) = i·√(4ac − b²). Por ejemplo, z² + 2z + 5 = 0 da z = (−2 ± √−16)/2 = −1 ± 2i. Las dos raíces son conjugadas, y no por casualidad: si un polinomio tiene coeficientes reales, conjugar la ecuación entera no la cambia, así que si z es raíz, z̄ también.

Esto se generaliza en el **teorema fundamental del álgebra**: todo polinomio de grado n ≥ 1 con coeficientes complejos tiene exactamente n raíces complejas, contando las repetidas. No lo demuestro aquí (todas las demostraciones necesitan herramientas que este libro no cubre), pero es la razón de que los complejos sean el sitio natural para los polinomios: en los reales, x² + 1 no tiene raíces; en los complejos, ningún polinomio se queda sin ellas.

Y resuelve el misterio del capítulo 18. La serie de 1/(1 + x²) en 0 tiene radio 1 aunque la función sea derivable en toda la recta real. En el plano complejo, 1 + z² = 0 tiene raíces z = ±i, donde la función se hace infinita, y las dos están a distancia 1 del origen. El teorema que lo explica (de una rama de las matemáticas, el análisis complejo, que tampoco demuestro aquí) dice que **el radio de convergencia de la serie de Taylor de una función en a es la distancia de a a la singularidad compleja más cercana**. La serie no puede «saltar» por encima de un punto donde la función explota, aunque ese punto no esté en la recta real.

## El logaritmo complejo y `cmath`

Si e^(iθ) da vueltas, la exponencial compleja no es inyectiva: e^(z + 2πi) = e^z. Así que el logaritmo de un complejo tiene infinitos valores, que se diferencian en múltiplos de 2πi: ln z = ln|z| + i·(arg z + 2πk). Como con el argumento, se elige el **valor principal**, el del argumento en (−π, π]. Con él, ln(−1) = iπ, que es la identidad de Euler leída al revés.

El módulo `cmath` tiene las funciones del capítulo 3 extendidas a los complejos, con sus valores principales:

```python
print(cmath.log(-1))  # => 3.141592653589793j
print(cmath.sqrt(-4))  # => 2j
print(round(abs(1j**1j - math.exp(-math.pi / 2)), 15))  # => 0.0
```

La última es una curiosidad clásica: i^i = e^(i·ln i) = e^(i·iπ/2) = e^(−π/2) ≈ 0,2079, un número real.

Los valores principales tienen un precio. Para que el argumento esté en (−π, π], hay que cortar el plano por algún sitio, y se corta por el semieje real negativo: el argumento salta de π a −π al cruzarlo. Ese **corte de rama** se nota en el logaritmo y en la raíz cuadrada, y en coma flotante lo decide el **signo del cero** de la parte imaginaria (el −0 del capítulo 3 de *Cómo funciona un ordenador*):

```python
print(cmath.sqrt(complex(-4, 0.0)), cmath.sqrt(complex(-4, -0.0)))  # => 2j -2j
print(cmath.phase(complex(-1, 0.0)), cmath.phase(complex(-1, -0.0)))  # => 3.141592653589793 -3.141592653589793
```

Es un detalle que muerde en la práctica: un cálculo que da −4 con una parte imaginaria de −10⁻¹⁷ por redondeo devuelve −2i en lugar de 2i. Si tu programa sigue una cantidad compleja que gira (la fase de un fasor que va dando vueltas, por ejemplo), no te fíes de `cmath.phase` para contar vueltas: lleva tú la cuenta de los saltos de 2π.

## De los fasores a las exponenciales complejas

Con la fórmula de Euler, una senoide es la parte real de un punto que gira:

A·cos(ωt + φ) = Re{A·e^(i(ωt+φ))} = Re{(A·e^(iφ))·e^(iωt)}

El complejo fijo A·e^(iφ) es el **fasor** de *Circuitos* (capítulo 21): la foto del giro en t = 0, que guarda la amplitud y la fase. Como todas las tensiones y corrientes de un circuito lineal en alterna giran con el mismo e^(iωt), basta con hacer las cuentas con los fasores, y derivar se convierte en multiplicar por iω. *Circuitos* contó el cómo; este capítulo, el porqué: la exponencial compleja es una exponencial de verdad, que convierte sumas de ángulos en productos y se deriva multiplicando por su exponente.

En *Señales y control* el mismo objeto se lleva más lejos. La transformada de Laplace (capítulo 7) usa e^(st) con s = σ + iω complejo: la parte real σ hace crecer o decrecer la amplitud, e^(σt), y la imaginaria la hace girar. Un polo en s = −α + iω_d es una oscilación amortiguada. Es lo que vas a calcular ahora.

## Con el ordenador

El RLC del capítulo 16 de *Circuitos*: un condensador de C = 1 µF cargado a 1 V se conecta en t = 0 a una bobina de L = 10 mH y una resistencia de R = 20 Ω en serie. Kirchhoff da una ecuación con derivadas (las verás en el capítulo 25 y en *Ecuaciones diferenciales*): LC·v″ + RC·v′ + v = 0. Prueba soluciones de la forma v = e^(st): al derivar, cada derivada multiplica por s, y queda LC·s² + RC·s + 1 = 0, la **ecuación característica**. Con estos valores sus raíces son complejas conjugadas, s = −α ± iω_d, y la solución es una combinación A·e^(s₁t) + B·e^(s₂t), con A y B elegidos para que v(0) = 1 y v′(0) = 0 (la corriente empieza en cero). Calcúlalo con complejos y compruébalo contra una simulación paso a paso, que no sabe nada de complejos:

```python
import cmath
import math

L, C, R = 10e-3, 1e-6, 20.0
a, b, c = L * C, R * C, 1.0
disc = cmath.sqrt(b * b - 4 * a * c)
s1, s2 = (-b + disc) / (2 * a), (-b - disc) / (2 * a)
print(round(s1.real, 3), round(s1.imag, 3))  # => -1000.0 9949.874

A = s2 / (s2 - s1)                      # v(0) = A + B = 1 y v'(0) = A·s1 + B·s2 = 0
B = -s1 / (s2 - s1)


def v_complejo(t):
    return A * cmath.exp(s1 * t) + B * cmath.exp(s2 * t)


print(max(abs(v_complejo(k * 1e-5).imag) for k in range(100)) < 1e-15)  # => True

v, i, dt = 1.0, 0.0, 1e-8               # simulación: Euler semiimplícito, 10 ns por paso
simulada = {}
for paso in range(1, 100_001):
    i += (v - R * i) / L * dt           # la bobina: L·di/dt = v - R·i
    v -= i / C * dt                     # el condensador se descarga: C·dv/dt = -i
    if paso % 10_000 == 0:
        simulada[paso] = v
print(max(abs(simulada[p] - v_complejo(p * 1e-8).real) for p in simulada) < 1e-4)  # => True

periodo = 2 * math.pi / s1.imag
print(round(math.exp(s1.real * periodo), 3))  # => 0.532
```

Las raíces son s = −1000 ± 9949,87i: α = R/(2L) = 1000 s⁻¹ y ω_d = √(1/(LC) − α²) ≈ 9950 rad/s (1,58 kHz). La combinación de las dos exponenciales complejas es **real** en todo instante (la parte imaginaria no pasa de 10⁻¹⁵, el redondeo): como s₂ = s̄₁ y B = Ā, los dos términos son conjugados y sus partes imaginarias se cancelan, igual que en el coseno escrito como dos giros. La simulación, que solo suma y multiplica reales, coincide con ella en todos los puntos comparados. Y la parte real de s da el amortiguamiento: en cada periodo, la amplitud se multiplica por e^(−α·2π/ω_d) = 0,532, el «cada pico es el 53 % del anterior» de *Circuitos*.

Si escribes A = |A|·e^(iφ) y desarrollas con Euler, v(t) = 2|A|·e^(−αt)·cos(ω_d·t + φ): una senoide que se apaga con la exponencial. La parte imaginaria de la raíz es la frecuencia de la oscilación y la parte real, su ritmo de decaimiento. Es la lectura del plano s que usa *Señales y control* para todos sus sistemas.

## Resumen

- Un complejo z = a + bi se suma y se multiplica como un polinomio en i, con i² = −1. El conjugado z̄ = a − bi cumple z·z̄ = |z|². En Python y en electrónica, i se escribe j.
- Forma polar: z = r·(cos θ + i·sin θ) = r·e^(iθ), con r = |z| y θ = arg z = atan2(b, a). El argumento principal está en (−π, π].
- **Multiplicar es girar**: los módulos se multiplican y los argumentos se suman. Multiplicar por i es girar 90°. De ahí De Moivre y las identidades trigonométricas.
- **Fórmula de Euler**, e^(iθ) = cos θ + i·sin θ: sale de meter iθ en la serie de e^x y separar la parte par (coseno) de la impar (seno). e^(iπ) = −1.
- cos θ = (e^(iθ) + e^(−iθ))/2: un coseno son dos giros opuestos (el espectro de dos caras). Derivar e^(iωt) es multiplicar por iω: la impedancia.
- Las **raíces n-ésimas de la unidad**, e^(2πik/n), son n puntos equiespaciados en la circunferencia unidad (los factores de giro de la FFT). Todo polinomio de grado n tiene n raíces complejas; si sus coeficientes son reales, vienen en parejas conjugadas.
- El radio de convergencia de una serie de Taylor es la distancia a la singularidad compleja más cercana.
- `cmath` usa valores principales, con un corte de rama en el semieje real negativo que decide el signo del cero.
- Una raíz s = −α + iω de la ecuación característica es una oscilación de frecuencia ω que se apaga como e^(−αt).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Calcula (1 + i)⁸ de cabeza con la forma polar. ¿Por qué es más fácil que desarrollar el binomio?</summary>

1 + i tiene módulo √2 y argumento π/4 (está en la diagonal del primer cuadrante). Elevar a 8 es elevar el módulo a 8 y multiplicar el argumento por 8: (√2)⁸ = 2⁴ = 16, y 8·π/4 = 2π, una vuelta completa. Así que (1 + i)⁸ = 16·e^(2πi) = **16**, un número real positivo.

Desarrollar (1 + i)⁸ con el binomio de Newton son nueve términos con coeficientes 1, 8, 28, 56, 70… y potencias de i que hay que ir reduciendo. La forma polar convierte la potencia en dos operaciones con números reales. La regla general: para sumar, forma binómica; para multiplicar, dividir y elevar, forma polar.

```python
print((1 + 1j) ** 8)  # => (16+0j)
```
</details>

<details class="ej" markdown="1">
<summary>2. Usa la fórmula de Euler para demostrar que sin²θ + cos²θ = 1 y que cos(α − β) = cos α·cos β + sin α·sin β, sin dibujar ningún triángulo.</summary>

Para la primera: |e^(iθ)|² = e^(iθ)·conj(e^(iθ)) = e^(iθ)·e^(−iθ) = e⁰ = 1. Y por otro lado |cos θ + i·sin θ|² = cos²θ + sin²θ. Así que cos²θ + sin²θ = 1: el punto e^(iθ) está siempre en la circunferencia de radio 1.

Para la segunda: e^(i(α−β)) = e^(iα)·e^(−iβ) = (cos α + i·sin α)(cos β − i·sin β). Multiplicando, la parte real es cos α·cos β + sin α·sin β. Y la parte real del lado izquierdo es cos(α − β). Igualando partes reales sale la fórmula (y, de paso, igualando las imaginarias, la del seno de una resta).

La idea es la de siempre con Euler: las identidades trigonométricas son propiedades de la exponencial (e^(a+b) = e^a·e^b) vistas por partes.

```python
import math

a, b = 1.1, 0.4
print(abs(math.cos(a - b) - (math.cos(a) * math.cos(b) + math.sin(a) * math.sin(b))) < 1e-15)  # => True
```
</details>

<details class="ej" markdown="1">
<summary>3. Con el mismo RLC (L = 10 mH, C = 1 µF), ¿qué resistencia hace que las raíces de la ecuación característica dejen de ser complejas? ¿Qué le pasa a la respuesta? Relaciónalo con el factor de amortiguamiento de Circuitos.</summary>

Las raíces de LC·s² + RC·s + 1 = 0 son complejas cuando el discriminante es negativo: (RC)² < 4LC, es decir, R < 2·√(L/C) = 2·√(10⁻²/10⁻⁶) = 2·100 = **200 Ω**. Es la resistencia crítica de *Circuitos* (capítulo 16).

- Con R < 200 Ω, raíces −α ± iω_d: la respuesta oscila mientras se apaga (subamortiguada). Cuanto más cerca de 200 Ω, menor ω_d y más deprisa se apaga.
- Con R = 200 Ω, una raíz doble real, s = −α = −1/√(LC) = −10.000 s⁻¹: la respuesta vuelve a cero lo más rápido posible sin pasarse (amortiguamiento crítico). Con una raíz doble, la solución es (A + Bt)·e^(st), no una suma de dos exponenciales (lo verás en *Ecuaciones diferenciales*).
- Con R > 200 Ω, dos raíces reales negativas: dos exponenciales que se apagan sin oscilar (sobreamortiguada), más despacio cuanto mayor es R.

El factor de amortiguamiento ζ = α/ω₀ = (R/2L)·√(LC) vale exactamente 1 en la frontera: ζ < 1 son raíces complejas y ζ > 1, reales. En el plano complejo, al subir R, las dos raíces conjugadas se mueven por un arco de circunferencia de radio ω₀ hacia el eje real, chocan en −ω₀ con R = 200 Ω y luego se separan por el eje real.

```python
import cmath
import math

L, C = 10e-3, 1e-6
print(round(2 * math.sqrt(L / C), 9))  # => 200.0
for R in (20.0, 199.0, 201.0):
    disc = cmath.sqrt((R * C) ** 2 - 4 * L * C)
    s1 = (-R * C + disc) / (2 * L * C)
    print(R, abs(s1) if disc.imag else None, round(s1.imag, 1))
```

```text
20.0 10000.0 9949.9
199.0 10000.0 998.7
201.0 None 0.0
```

Con R = 20 y 199 Ω, el módulo de la raíz vale 10.000 en los dos casos (las raíces están en la circunferencia de radio ω₀ = 10.000 rad/s), mientras que la parte imaginaria baja de 9950 a 999 rad/s. Con 201 Ω, la raíz ya es real.
</details>
