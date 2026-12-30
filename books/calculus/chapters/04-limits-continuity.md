# Límites y continuidad

En el capítulo 1 calculaste el ritmo de cambio de la tensión del condensador con intervalos cada vez más cortos y viste que los resultados se acercaban a 1,8394 V/s. En el capítulo 3, que (1 + 1/n)ⁿ se acercaba a 2,71828… al crecer n. En los dos casos el valor que interesa no se puede calcular directamente (un intervalo de duración cero da 0/0; n no puede ser infinito), pero sí se puede decir **a qué se acerca** el cálculo. Esa idea es el **límite**, y todo el cálculo descansa en ella: la derivada es un límite, la integral es un límite, la suma de una serie es un límite.

Este capítulo la trabaja primero con tablas, luego con los casos en que la tabla engaña y después con la definición exacta, la de ε y δ, contada como un juego entre dos personas. Con ella llegan la **continuidad**, el teorema de **Bolzano** (que garantiza que una ecuación tiene solución y da el método más seguro para encontrarla, la bisección) y una advertencia: cerca de un límite, la coma flotante se equivoca de formas que hay que reconocer.

## Acercarse sin llegar

Toma la función f(x) = sin(x)/x. En x = 0 no está definida: da 0/0, que no es ningún número. Pero puedes calcularla tan cerca de 0 como quieras:

```python
import math

for x in (1.0, 0.1, 0.01, 0.001, -0.001, -0.1):
    print(f"x = {x:>6}   sin(x)/x = {math.sin(x) / x:.10f}")
```

```text
x =    1.0   sin(x)/x = 0.8414709848
x =    0.1   sin(x)/x = 0.9983341665
x =   0.01   sin(x)/x = 0.9999833334
x =  0.001   sin(x)/x = 0.9999998333
x = -0.001   sin(x)/x = 0.9999998333
x =   -0.1   sin(x)/x = 0.9983341665
```

Por los dos lados, los valores se acercan a 1. Se dice que **el límite de sin(x)/x cuando x tiende a 0 es 1**, y se escribe

lim (x→0) sin(x)/x = 1

No dice que la función valga 1 en x = 0 (no está definida), sino que se acerca a 1 tanto como quieras si x está lo bastante cerca de 0. El valor en el punto **no importa** para el límite; solo importa lo que pasa alrededor. Este límite decide que la derivada del seno sea el coseno (capítulo 6) si los ángulos van en radianes (capítulo 3).

Otro ejemplo: g(x) = (x² − 1)/(x − 1) tampoco está definida en x = 1 (otra vez 0/0). Pero x² − 1 = (x − 1)·(x + 1), y para cualquier x ≠ 1 se puede simplificar: g(x) = x + 1. Su gráfica es la recta y = x + 1 con un **agujero** en el punto (1, 2). El límite en 1 es 2, aunque g(1) no exista.

```python
g = lambda x: (x ** 2 - 1) / (x - 1)
print([round(g(1 + h), 6) for h in (0.1, 0.001, -0.001, -0.1)])  # => [2.1, 2.001, 1.999, 1.9]
```

Estos «0/0» se llaman **indeterminaciones**: la expresión, tal cual, no dice nada, y hay que trabajar (simplificar, hacer una tabla o aplicar la regla de L'Hôpital del capítulo 8) para saber a qué tiende. La derivada entera es una: en (f(x + h) − f(x))/h, numerador y denominador se van a cero a la vez.

### Las reglas de los límites

Si dos funciones tienen límite en un punto, sus combinaciones también, y se calculan con las reglas que esperarías:

- el límite de una suma es la suma de los límites, y lo mismo con la resta y el producto;
- el límite de un cociente es el cociente de los límites, **si el del denominador no es cero**;
- si f es una función «sin saltos» (continua, como se define más abajo) en el punto al que tiende g, entonces lim f(g(x)) = f(lim g(x)).

Son **teoremas** que se demuestran con la definición exacta de más abajo (la de la suma la verás entera). La condición del cociente es la que falla en las indeterminaciones.

### El teorema del sándwich

Cuando una función no se deja simplificar, a veces se puede **encajar** entre dos que sí. **Teorema del sándwich** (o del encaje): si g(x) ≤ f(x) ≤ h(x) cerca de a, y g y h tienden las dos a L, entonces f también tiende a L; no le queda sitio para ir a otra parte. Por ejemplo, x·sin(1/x) oscila sin parar cerca de 0, pero como el seno está entre −1 y 1, queda entre −|x| y |x|, que tienden a 0: su límite es 0. Y con un dibujo de áreas en la circunferencia de radio 1 se prueba que cos x ≤ sin(x)/x ≤ 1 para x pequeño (distinto de cero); como cos x → 1, el sándwich demuestra que sin(x)/x → 1, el límite de la tabla del principio.

```python
for x in (0.1, 1e-3, 1e-5):
    print(math.cos(x) <= math.sin(x) / x <= 1, abs(x * math.sin(1 / x)) <= abs(x))
```

```text
True True
True True
True True
```

## Cuando la tabla engaña

Las tablas son una buena pista, pero no una demostración, y a veces mienten. Mira sin(1/x) cerca de 0, evaluada en los puntos x = 1/(n·π):

```python
for n in (1, 10, 100, 1000):
    x = 1 / (n * math.pi)
    print(f"x = {x:.6f}   sin(1/x) = {math.sin(1 / x):.1e}")
```

```text
x = 0.318310   sin(1/x) = 1.2e-16
x = 0.031831   sin(1/x) = -1.2e-15
x = 0.003183   sin(1/x) = 2.0e-15
x = 0.000318   sin(1/x) = -3.2e-13
```

La tabla «dice» que el límite es 0 (los valores no son exactamente cero por el redondeo de π). Pero en los puntos x = 1/(π/2 + 2nπ), igual de cerca de 0, la función vale 1, y en x = 1/(3π/2 + 2nπ) vale −1. Cerca de 0, sin(1/x) oscila entre −1 y 1 infinitas veces, cada vez más deprisa, y **no tiene límite**: no se acerca a ningún número. La tabla eligió, por mala suerte, justo los puntos donde vale cero.

Es el **aliasing** del muestreo (capítulo 12 de *Señales y control*): una tabla es un muestreo de la función, y muestrear algo que oscila más deprisa que tus muestras enseña lo que no hay. Por eso hace falta una definición que hable de **todos** los puntos cercanos, no de unos cuantos.

## Límites laterales

Cierra el interruptor del RC de referencia en t = 0. Antes, la corriente es cero; justo después, toda la tensión de la fuente cae en la resistencia y pasan 5 V / 10 kΩ = 0,5 mA. La corriente **salta**:

i(t) = 0 si t < 0, e i(t) = 0,5·e^(−t) mA si t ≥ 0.

¿Cuál es el límite de i(t) cuando t tiende a 0? Depende de por dónde te acerques. Por la izquierda (tiempos negativos), la corriente vale siempre 0; por la derecha, se acerca a 0,5 mA. Son los **límites laterales**:

lim (t→0⁻) i(t) = 0  y  lim (t→0⁺) i(t) = 0,5 mA

El superíndice − significa «por la izquierda» (valores menores) y el +, «por la derecha». Cuando los dos laterales existen y coinciden, ese valor es el límite; cuando no coinciden, como aquí, **el límite no existe**, aunque cada lateral tenga todo el sentido físico. Los valores i(0⁻) e i(0⁺), «justo antes» y «justo después» de conmutar, son lo primero que se calcula en un transitorio (capítulos 14 y 16 de *Circuitos*).

```python
def corriente_ma(t):
    return 0.0 if t < 0 else 0.5 * math.exp(-t)


print([corriente_ma(-h) for h in (0.1, 1e-6, 1e-12)])  # => [0.0, 0.0, 0.0]
print([round(corriente_ma(h), 6) for h in (0.1, 1e-6, 1e-12)])  # => [0.452419, 0.5, 0.5]
```

La tensión del condensador, en cambio, no salta (un salto pediría una corriente infinita): en matemáticas, eso se llama **continuidad**, y tiene sección propia más abajo.

## Límites infinitos y en el infinito

### Cuando la función se dispara

Cerca de x = 0, 1/x no se acerca a ningún número: crece sin límite por la derecha y decrece sin límite por la izquierda.

```python
print([1 / x for x in (0.1, 0.001, 1e-6)])  # => [10.0, 1000.0, 1000000.0]
print([1 / x for x in (-0.1, -0.001, -1e-6)])  # => [-10.0, -1000.0, -1000000.0]
```

Se escribe lim (x→0⁺) 1/x = +∞ y lim (x→0⁻) 1/x = −∞. Ojo con la notación: ∞ no es un número, y «el límite es ∞» es una forma abreviada de decir que la función supera cualquier valor que te propongan si x está lo bastante cerca. La recta vertical x = 0 a la que se pega la gráfica es una **asíntota vertical**.

### Cuando x se va al infinito

La otra pregunta es a qué tiende una función cuando **x** crece sin límite. La tensión de carga del RC, 5·(1 − e^(−t)), tiende a 5 cuando t → ∞, porque e^(−t) se acerca a 0. La recta horizontal v = 5 es una **asíntota horizontal**; que el condensador «nunca llegue» a 5 V es cierto y físicamente irrelevante.

Con cocientes de polinomios, manda el término de mayor grado, que acaba dominando a los demás:

```python
r = lambda x: (3 * x ** 2 + 2 * x) / (x ** 2 + 1)
print([round(r(x), 6) for x in (10.0, 1e3, 1e6)])  # => [3.168317, 3.001997, 3.000002]
```

Para x grande, 3x² + 2x ≈ 3x² y x² + 1 ≈ x², así que el cociente tiende a 3. Es la misma idea de «quedarse con lo que crece» de la notación asintótica (capítulo 2 de *Estructuras de datos y algoritmos*): un algoritmo de coste 3n² + 2n es Θ(n²) por el mismo motivo.

Entre familias de funciones hay una jerarquía que conviene saber: **cualquier exponencial acaba ganando a cualquier potencia** (lim (x→∞) xⁿ/e^x = 0 para cualquier n) **y cualquier potencia gana a cualquier logaritmo**. e^x/x¹⁰ tiende a infinito, aunque x¹⁰ vaya por delante durante un buen rato:

```python
x = 2.0
while math.exp(x) < x ** 10:
    x += 0.01
print(round(x, 2))  # => 35.78
print(round(math.log(1e100), 1), math.log(1e100) < 1e100 ** 0.1)  # => 230.3 True
```

La exponencial alcanza a x¹⁰ en x ≈ 35,78 y a partir de ahí la deja atrás para siempre (para x muy pequeño también va por delante: el bucle empieza en x = 2 para buscar el segundo cruce). El logaritmo de un gúgol (10¹⁰⁰) es solo 230, y su raíz décima, 10¹⁰.

Además de 0/0 hay otras formas indeterminadas: ∞/∞, ∞ − ∞, 0·∞ y 1^∞, la del número e: (1 + 1/n)ⁿ no tiende a 1 ni a infinito, sino a 2,71828… La regla de L'Hôpital (capítulo 8) resuelve las que no se simplifican con álgebra.

## La definición exacta: un juego

Hasta aquí, «f(x) tiende a L cuando x tiende a a» ha significado «f(x) se acerca a L tanto como quieras, si x está lo bastante cerca de a». La definición exacta solo dice eso con números. Se entiende mejor como un **juego entre dos personas**: el retador y tú.

1. El retador elige una tolerancia ε > 0 (épsilon), tan pequeña como quiera: «quiero que f(x) esté a menos de ε de L».
2. Tú respondes con una distancia δ > 0 (delta): «de acuerdo: si x está a menos de δ de a (sin ser a), te lo garantizo».
3. Ganas si de verdad, **para todos** los x con 0 < |x − a| < δ, se cumple |f(x) − L| < ε.

El límite es L si **puedes ganar siempre**, sea cual sea el ε que te propongan. Escrito de una tirada:

lim (x→a) f(x) = L  si para todo ε > 0 existe un δ > 0 tal que 0 < |x − a| < δ implica |f(x) − L| < ε.

Los dos valores absolutos son las distancias del capítulo 2: |x − a| < δ es «x en el intervalo (a − δ, a + δ)», y |f(x) − L| < ε, «f(x) en la banda (L − ε, L + ε)». El «0 <» excluye x = a, porque el valor en el punto no cuenta.

![Gráfica de una función creciente que pasa por el punto (a, L). Alrededor de L hay una banda horizontal amarilla entre L − ε y L + ε, delimitada por dos rectas discontinuas. Alrededor de a hay una franja vertical azul entre a − δ y a + δ. El tramo de la curva que queda dentro de la franja azul está resaltado y cae entero dentro de la banda amarilla: con ese δ, todos los x a menos de δ de a dan valores a menos de ε de L. Hay un punto hueco en (a, L), porque lo que valga la función justo en a no importa.](figures/04-epsilon-delta.svg "El juego de ε y δ: para cada banda de tolerancia ε alrededor de L hay que encontrar una franja δ alrededor de a cuya curva quepa dentro")

### Un juego que se gana: tolerancias

Hay una lectura de ingeniería que lo hace natural. Una resistencia de 10 Ω disipa P = V²/10; con 5 V, 2,5 W. Quieres que la potencia quede a menos de 0,05 W de 2,5 W. ¿Con qué precisión tiene que estar la tensión alrededor de 5 V? Es exactamente el juego: el retador pide ε = 0,05 W y tú tienes que dar el δ en voltios.

La cuenta: |P − 2,5| = |V² − 25|/10 = |V − 5|·|V + 5|/10. El factor |V − 5| es lo que controlas con δ; el otro, |V + 5|, hay que acotarlo. Si te comprometes a que δ ≤ 1, entonces V está entre 4 y 6, y |V + 5| < 11. Así |P − 2,5| < |V − 5|·11/10, que es menor que ε si |V − 5| < 10·ε/11. Tu respuesta, para cualquier ε:

δ = el menor de 1 y 10·ε/11

Con ε = 0,05 W, δ = 0,0455 V. Un programa no puede demostrar que ganas (no puede probar todos los x), pero puede **atacar** tu respuesta con miles de puntos y fallar si encuentra uno que la rompa:

```python
import random


def ataque(f, a, limite, eps, delta, intentos=100_000, semilla=2026):
    """Busca un x con 0 < |x − a| < delta y |f(x) − limite| ≥ eps. Devuelve el primero o None."""
    azar = random.Random(semilla)
    for _ in range(intentos):
        x = a + azar.uniform(-delta, delta)
        if x != a and abs(f(x) - limite) >= eps:
            return x
    return None


potencia = lambda v: v ** 2 / 10
delta_para = lambda eps: min(1.0, 10 * eps / 11)
for eps in (0.5, 0.05, 1e-4):
    print(eps, round(delta_para(eps), 6), ataque(potencia, 5.0, 2.5, eps, delta_para(eps)))
print(round(ataque(potencia, 5.0, 2.5, 0.05, 0.06), 3))  # => 5.058
```

```text
0.5 0.454545 None
0.05 0.045455 None
0.0001 9.1e-05 None
```

Con tu δ, el ataque no encuentra nada. Con un δ demasiado generoso, 0,06 V, encuentra enseguida una tensión (5,058 V) que se pasa de la tolerancia. Es el análisis de tolerancias de cualquier diseño: **dime qué precisión quieres a la salida y te digo cuánta necesitas a la entrada**. La definición de límite dice que, en un punto donde la función tiene límite, esa pregunta tiene respuesta para cualquier precisión que pidas.

### Demostrar la regla de la suma

Con el juego, la regla «el límite de una suma es la suma de los límites» se demuestra en cuatro líneas, y la idea (repartir la tolerancia) se usa en muchas otras demostraciones. Supón que f → L y g → M cuando x → a. Te piden que f + g esté a menos de ε de L + M.

1. Pide a f que esté a menos de ε/2 de L: como f → L, hay un δ₁ que lo garantiza.
2. Pide lo mismo a g: hay un δ₂ con el que g está a menos de ε/2 de M.
3. Toma δ = el menor de δ₁ y δ₂, así que las dos garantías valen a la vez.
4. Por la desigualdad triangular (capítulo 2): |(f + g) − (L + M)| ≤ |f − L| + |g − M| < ε/2 + ε/2 = ε.

Es repartir una tolerancia entre dos fuentes de error, media para cada una.

### Un juego que se pierde

El límite **no existe** si el retador tiene un ε con el que te gana siempre, des el δ que des. Con sin(1/x) en 0 y cualquier candidato a límite L, el retador elige ε = 1/2: la banda (L − 1/2, L + 1/2) mide 1 de alto, y la función, en cualquier franja alrededor de 0 por pequeña que sea, toca 1 y −1, que están a distancia 2. No caben los dos en una banda de altura 1.

Para cualquier δ, los puntos x = 1/(π/2 + 2nπ) y x = 1/(3π/2 + 2nπ), con n lo bastante grande, caen dentro de (0, δ) y dan 1 y −1.

Para x → ∞ el juego solo cambia la respuesta: en vez de una distancia δ, das un umbral N a partir del cual |f(x) − L| < ε. Con la carga del RC, 5·e^(−t) < ε en cuanto t > ln(5/ε): para 1 mV, 8,5 constantes de tiempo.

## Continuidad

Una función es **continua** en un punto a si se cumplen tres cosas:

1. f(a) existe (a está en el dominio);
2. el límite de f(x) cuando x → a existe;
3. los dos coinciden: lim (x→a) f(x) = f(a).

Intuitivamente, la gráfica pasa por a **sin levantar el lápiz**. Según qué condición falle, hay cuatro tipos de discontinuidad:

![Cuatro gráficas en una cuadrícula de dos por dos. Arriba a la izquierda, discontinuidad evitable: la recta y = x + 1 con un punto hueco en (1, 2), la función (x² − 1)/(x − 1), que tiene límite pero no valor en x = 1. Arriba a la derecha, salto: la corriente de carga del RC, que vale 0 para t < 0, con un punto hueco en (0, 0), y salta a 0,5 mA en t = 0, con un punto lleno, desde donde baja como una exponencial. Abajo a la izquierda, discontinuidad infinita: y = 1/x, con una rama que sube sin límite al acercarse a 0 por la derecha y otra que baja sin límite por la izquierda. Abajo a la derecha, discontinuidad oscilante: y = sin(1/x), que oscila entre −1 y 1 cada vez más deprisa al acercarse a 0 y no tiene límite.](figures/04-discontinuities.svg "Los cuatro tipos de discontinuidad: evitable, salto, infinita y oscilante")

- **Evitable**: el límite existe pero no coincide con el valor (o no hay valor), como (x² − 1)/(x − 1) en 1. Se arregla definiendo f(1) = 2, como la función sinc de las señales, que vale 1 en 0 por definición.
- **De salto**: los límites laterales existen pero son distintos, como la corriente del RC al cerrar el interruptor, o la salida de un comparador.
- **Infinita**: algún lateral se va a ±∞, como 1/x en 0.
- **Oscilante**: algún lateral no existe porque la función no se asienta, como sin(1/x) en 0.

Las funciones de los capítulos 2 y 3 (polinomios, raíces, e^x, ln x, seno y coseno) son continuas en todo su dominio, y también sus sumas, productos, cocientes con denominador no nulo y composiciones: es un teorema que sale de las reglas de los límites. Por eso v(t) = 5·(1 − e^(−t)) es continua sin comprobar nada.

En física, la continuidad no es un capricho matemático, sino una consecuencia de que la **energía no puede saltar**. La energía de un condensador es ½·C·v², así que su tensión es continua; la de una bobina es ½·L·i², así que su corriente es continua. Son las dos reglas con las que se resuelven los transitorios de *Circuitos* (capítulos 14 y 16), y la razón del diodo de libre circulación de un relé (capítulo 10 de *Electrónica de potencia*): sin él, la corriente de la bobina tendría que caer a cero de golpe.

## El teorema de Bolzano

Si a las 7 de la mañana hacía 5 °C y a las 3 de la tarde 20 °C, en algún momento entre medias hizo exactamente 12 °C. La temperatura no salta: para pasar de 5 a 20 tiene que pasar por todos los valores intermedios. Es el **teorema de Bolzano** (y su versión general, el del valor intermedio):

**Teorema.** Si f es continua en el intervalo cerrado [a, b] y f(a) y f(b) tienen signos opuestos, entonces existe al menos un c entre a y b con f(c) = 0.

Las hipótesis importan, y conviene ver qué pasa sin ellas. Sin continuidad, falla: f(x) = 1/x en [−1, 1] vale −1 en un extremo y 1 en el otro, y no vale cero en ningún sitio (salta por el infinito en 0). Una función con salto, como el signo de x, tampoco.

La demostración completa necesita la propiedad de que los reales «no tienen huecos» (capítulo 2), que se formaliza en cursos de análisis y aquí se omite. Pero su idea es un algoritmo, y es la mejor forma de entenderla: **parte el intervalo por la mitad**. En el punto medio m, o f(m) = 0 (has terminado), o f(m) tiene el mismo signo que f(a), o el mismo que f(b). Quédate con la mitad cuyos extremos siguen teniendo signos opuestos y repite. Los intervalos se encogen a la mitad en cada paso, cada uno dentro del anterior, y se cierran sobre un único punto c (aquí entra la ausencia de huecos de los reales). Como en cada intervalo f cambia de signo y f es continua, f(c) no puede ser ni positivo ni negativo: es cero.

### La bisección

Esa idea, programada, es el **método de bisección**, el más sencillo y seguro para resolver una ecuación f(x) = 0. ¿Qué x cumple cos x = x? No hay fórmula. Pero f(x) = cos x − x es continua, vale 1 en x = 0 y cos 1 − 1 = −0,46 en x = 1: hay una raíz entre medias.

```python
def biseccion(f, a, b, tolerancia):
    """Raíz de f en [a, b] (f continua, f(a) y f(b) de signos opuestos), con error ≤ tolerancia."""
    fa = f(a)
    if fa * f(b) > 0:
        raise ValueError("f(a) y f(b) tienen el mismo signo: Bolzano no garantiza nada")
    pasos = 0
    while b - a > 2 * tolerancia:
        m = (a + b) / 2
        fm = f(m)
        if fa * fm <= 0:
            b = m
        else:
            a, fa = m, fm
        pasos += 1
    return (a + b) / 2, pasos


raiz, pasos = biseccion(lambda x: math.cos(x) - x, 0.0, 1.0, 1e-6)
print(round(raiz, 6), pasos)  # => 0.739085 19
print(abs(math.cos(raiz) - raiz) < 1e-5)  # => True
```

![Gráfica de f(x) = cos x − x entre x = 0 y x = 1: una curva que baja desde 1 hasta −0,46 y cruza el eje horizontal cerca de x = 0,739. Debajo del eje, cinco barras horizontales apiladas, una por paso de la bisección, cada una la mitad de larga que la anterior: [0, 1], [0,5, 1], [0,5, 0,75], [0,625, 0,75] y [0,6875, 0,75]. Todas contienen la raíz, marcada con una línea vertical discontinua que las atraviesa.](figures/04-bisection.svg "La bisección: cada paso se queda con la mitad del intervalo en la que f cambia de signo")

Dos propiedades hacen a la bisección especial entre los métodos numéricos:

- **Siempre funciona**, si la función es continua y los extremos tienen signos opuestos. Otros métodos más rápidos (el de Newton del capítulo 8) pueden perderse; este no.
- **Su error está garantizado de antemano**: tras n pasos, el intervalo mide (b − a)/2ⁿ, y la raíz está dentro. Como el programa devuelve el centro, que está a menos de media anchura de la raíz, para un error de 10⁻⁶ desde un intervalo de 1 hacen falta log₂(1/(2·10⁻⁶)) ≈ 18,9, o sea 19 pasos: se sabe antes de empezar.

Es la misma idea que la **búsqueda binaria** en un array ordenado (capítulo 9 de *Estructuras de datos y algoritmos*): allí garantiza el resultado que el array esté ordenado; aquí, que la función sea continua y cambie de signo. En los dos casos cada paso descarta la mitad, y `git bisect` hace lo mismo con la historia de un repositorio: «funciona» y «falla» son los signos.

## Por qué la coma flotante falla cerca de un límite

La definición de límite habla de x tan cerca de a como quieras. El ordenador no puede acercarse tanto como quieras: los `float` tienen unas 16 cifras significativas (capítulo 3 de *Cómo funciona un ordenador*). Casi nunca importa, pero muchos límites del cálculo son cocientes del tipo 0/0, y ahí sí. Mira (1 − cos x)/x², cuyo límite en 0 es 1/2 (lo comprobarás en el capítulo 8):

```python
ingenua = lambda x: (1 - math.cos(x)) / x ** 2
estable = lambda x: 2 * math.sin(x / 2) ** 2 / x ** 2
for x in (1e-2, 1e-4, 1e-6, 1e-7, 1e-8):
    print(f"x = {x:.0e}   ingenua = {ingenua(x):.10f}   estable = {estable(x):.10f}")
```

```text
x = 1e-02   ingenua = 0.4999958333   estable = 0.4999958333
x = 1e-04   ingenua = 0.4999999970   estable = 0.4999999996
x = 1e-06   ingenua = 0.5000444503   estable = 0.5000000000
x = 1e-07   ingenua = 0.4996003611   estable = 0.5000000000
x = 1e-08   ingenua = 0.0000000000   estable = 0.5000000000
```

La fórmula ingenua empeora a medida que te acercas al límite, y en x = 10⁻⁸ da 0, completamente mal. La estable, que es la misma función reescrita con la identidad 1 − cos x = 2·sin²(x/2) del capítulo 3, da 0,5 con todas las cifras.

El culpable se llama **cancelación catastrófica**. cos(10⁻⁸) = 0,99999999999999995…, que en un `float` se redondea a 1 exactamente. Restar 1 − 1 da 0. Con x = 10⁻⁶, cos x = 0,9999999999995: la resta se come los 12 nueves y solo quedan unas 4 cifras con sentido. La regla general:

**Restar dos números casi iguales conserva el error absoluto de cada uno, pero el resultado es pequeño, así que el error relativo se dispara.** Si a y b tienen un error relativo de 10⁻¹⁶ y a − b es 10¹² veces más pequeño que ellos, a − b tiene un error relativo de 10⁻⁴.

Conviene reconocerlo en tres sitios:

- **La derivada numérica**: (f(x + h) − f(x))/h resta dos valores casi iguales si h es pequeño. El capítulo 5 mide el h óptimo, que equilibra el error de truncamiento con el de cancelación.
- **e^x − 1 y ln(1 + x) para x pequeño**: la biblioteca estándar tiene `math.expm1` y `math.log1p`, que los calculan sin restar. El diodo de la sección siguiente usa `expm1`.
- **La fórmula de segundo grado** del capítulo 2, si b² es mucho mayor que 4ac: una de las raíces resta −b y √(b² − 4ac), casi iguales. Se calcula la otra y esta se saca del producto de las raíces, c/a.

```python
print((math.exp(1e-10) - 1) / 1e-10, math.expm1(1e-10) / 1e-10)  # => 1.000000082740371 1.00000000005
b = -1e8                                     # x² − 10⁸·x + 1 = 0: raíces ≈ 10⁸ y 10⁻⁸
grande = (-b + math.sqrt(b * b - 4)) / 2
print((-b - math.sqrt(b * b - 4)) / 2, 1 / grande)  # => 7.450580596923828e-09 1e-08
```

La raíz pequeña sale con un 25 % de error con la fórmula y bien con c/a. La moraleja: cerca de un límite, **reescribe la fórmula** para no restar números casi iguales; casi siempre hay una identidad que lo evita.

![Gráfica log-log del error relativo de las dos fórmulas de (1 − cos x)/x² frente a x, con x de 10⁻⁹ a 10⁻¹ y el error de 10⁻¹⁷ a 1. La fórmula ingenua, en amarillo, tiene un error que crece al acercarse x a cero: es de unos 10⁻¹⁴ en x = 10⁻², sube aproximadamente como 1/x², con dientes por el redondeo, hasta 10⁻⁴ en x = 10⁻⁶, y a partir de x ≈ 10⁻⁸ el error es 1, el 100 %, porque el resultado es 0. La fórmula reescrita, en azul, se mantiene pegada al suelo, en torno a 10⁻¹⁶ o por debajo, en todo el rango.](figures/04-cancellation.svg "Error relativo de (1 − cos x)/x²: la fórmula ingenua se hunde por cancelación al acercarse al límite; la reescrita no")

## Con el ordenador: el punto de trabajo de un diodo

Un diodo D1N4148 en serie con una resistencia de 1 kΩ, alimentados con 5 V. ¿Qué tensión cae en el diodo? La corriente del diodo, según el modelo de Shockley (capítulo 2 de *Electrónica analógica*), es I = I_S·(e^(V/(N·V_T)) − 1), y la de la resistencia, (5 − V)/1000. Tienen que ser iguales. No hay forma de despejar V (aparece a la vez dentro y fuera de una exponencial), pero la función

f(V) = I_S·(e^(V/(N·V_T)) − 1) − (5 − V)/1000

es continua, vale −5 mA en V = 0 y es enorme y positiva en V = 5 V. Bolzano garantiza un cero entre 0 y 5 V, y la bisección lo encuentra con el error que pidas. Los parámetros son los del modelo D1N4148 de *Electrónica analógica* (I_S = 1,2 nA, N = 1,75), a 27 °C, la temperatura nominal de SPICE; la resistencia interna del diodo (0,6 Ω) se desprecia, porque con unos pocos miliamperios solo añade un par de milivoltios.

```python
K_BOLTZMANN, Q_ELECTRON = 1.380649e-23, 1.602176634e-19
V_T = K_BOLTZMANN * 300.15 / Q_ELECTRON           # tensión térmica a 27 °C
I_S, N = 1.2e-9, 1.75


def desajuste(v, vf=5.0, r=1000.0):
    """Corriente del diodo menos la de la resistencia, en amperios: cero en el punto de trabajo."""
    return I_S * math.expm1(v / (N * V_T)) - (vf - v) / r


v_diodo, pasos = biseccion(desajuste, 0.0, 5.0, 1e-9)
print(round(V_T * 1000, 3), "mV")  # => 25.865 mV
print(round(v_diodo, 6), pasos, round((5.0 - v_diodo) / 1000 * 1000, 4), "mA")  # => 0.683285 32 4.3167 mA
for vf in (3.3, 5.0, 12.0):
    v, _ = biseccion(lambda v: desajuste(v, vf), 0.0, vf, 1e-9)
    print(vf, round(v, 4), round((vf - v), 3))
```

```text
3.3 0.661 2.639
5.0 0.6833 4.317
12.0 0.7267 11.273
```

Con 5 V caen 0,683 V en el diodo y circulan 4,32 mA. La bisección ha necesitado 32 pasos para un error de un nanovoltio, como predice log₂(5/(2·10⁻⁹)). Y la tabla del final enseña lo que hace útil a un diodo como referencia de tensión barata: multiplicando la corriente por más de cuatro (de 2,6 a 11,3 mA), su tensión solo sube 66 mV. Es la exponencial del capítulo 3 al revés: cada factor e de corriente cuesta solo N·V_T = 45 mV.

## Resumen

- **lim (x→a) f(x) = L** significa que f(x) se acerca a L tanto como quieras si x está lo bastante cerca de a; lo que valga f en a no importa.
- Las tablas sugieren límites pero pueden engañar: sin(1/x) no tiene límite en 0.
- Los **límites laterales** (por la izquierda, 0⁻, y por la derecha, 0⁺) pueden ser distintos: la corriente del RC salta de 0 a 0,5 mA. El límite existe solo si coinciden.
- Un límite **infinito** describe una asíntota vertical; un límite **en el infinito**, una horizontal. Las exponenciales ganan a las potencias, y las potencias a los logaritmos.
- **Definición ε-δ**: para cada tolerancia ε hay una distancia δ que la garantiza, como en un análisis de tolerancias. Con ella se demuestran las reglas de los límites.
- **Continua** en a: f(a) existe, el límite existe y coinciden. Las discontinuidades son evitables, de salto, infinitas u oscilantes. La tensión de un condensador es continua porque la energía no salta.
- **Bolzano**: una función continua que cambia de signo en [a, b] tiene un cero dentro. La **bisección** lo encuentra con un error garantizado de (b − a)/2ⁿ tras n pasos, como la búsqueda binaria.
- Cerca de un límite, la coma flotante sufre **cancelación catastrófica** al restar números casi iguales; se evita reescribiendo la fórmula (identidades, `expm1`, `log1p`).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuál es el límite de (√(x + 9) − 3)/x cuando x → 0? Haz primero una tabla, después calcúlalo exacto multiplicando arriba y abajo por (√(x + 9) + 3) y, por último, explica qué le pasa a la tabla con x = 10⁻¹².</summary>

```python
h = lambda x: (math.sqrt(x + 9) - 3) / x
print([round(h(x), 8) for x in (0.1, 1e-3, 1e-5)])  # => [0.16620626, 0.16666204, 0.16666662]
print(h(1e-12), h(1e-15))  # => 0.16653345369377348 0.44408920985006256
```

La tabla apunta a 0,16666… = 1/6. Para demostrarlo, multiplica por el «conjugado»: (√(x + 9) − 3)·(√(x + 9) + 3) = (x + 9) − 9 = x, así que

(√(x + 9) − 3)/x = x/(x·(√(x + 9) + 3)) = 1/(√(x + 9) + 3)

para x ≠ 0. Esta última es continua en 0, y su valor es 1/(3 + 3) = 1/6. Con x = 10⁻¹², la fórmula original resta √(9,000000000001) − 3, dos números casi iguales: cancelación, y solo quedan tres cifras buenas; con 10⁻¹⁵ sale 0,44, un disparate, porque x + 9 se redondea al `float` más cercano, que está a 1,8·10⁻¹⁵ de 9. La forma reescrita no resta y da 1/6 con todas las cifras: el truco del conjugado es una «reescritura estable».
</details>

<details class="ej" markdown="1">
<summary>2. Juega al juego de ε y δ con f(x) = 1/x en a = 2 (límite 1/2). Encuentra una fórmula para δ en función de ε y atácala con el programa del capítulo.</summary>

|1/x − 1/2| = |2 − x|/(2·|x|). El numerador es |x − 2|, que controla δ; el denominador hay que acotarlo **por abajo** (si |x| puede ser pequeño, el cociente crece). Comprometiéndote a δ ≤ 1, x está entre 1 y 3, así que |x| > 1 y |1/x − 1/2| < |x − 2|/2. Basta |x − 2| < 2ε: δ = el menor de 1 y 2ε.

```python
inversa = lambda x: 1 / x
delta_inversa = lambda eps: min(1.0, 2 * eps)
print([ataque(inversa, 2.0, 0.5, eps, delta_inversa(eps)) for eps in (0.3, 0.01, 1e-5)])  # => [None, None, None]
print(ataque(inversa, 2.0, 0.5, 0.3, 1.9) is not None)  # => True
```

El «δ ≤ 1» no es un adorno: si dejaras δ = 2ε sin tope y te pidieran ε = 0,95, la franja (0,1; 3,9) incluiría x = 0,2, donde 1/x vale 5. Es la idea de la pequeña señal del capítulo 8: analizar cerca del punto de trabajo.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un termostato tiene un NTC de 10 kΩ (B = 3977 K) en un divisor con una resistencia de 10 kΩ, alimentado a 5 V, y el NTC está arriba. El microcontrolador lee 3,1 V. ¿Qué temperatura es? Resuélvelo con bisección sin despejar nada, y comprueba el resultado despejando con el logaritmo.</summary>

La ecuación beta del NTC (proyecto 12 de *Circuitos*) es R(T) = 10.000·e^(B·(1/T − 1/298,15)), con T en kelvin. Con el NTC arriba, la tensión en el divisor es 5·10.000/(R(T) + 10.000), que **sube** al calentarse (el NTC baja su resistencia). La función «tensión calculada menos tensión leída» es continua y cambia de signo entre 0 °C y 100 °C:

```python
def r_ntc(t_c, r25=10e3, beta=3977):
    return r25 * math.exp(beta * (1 / (t_c + 273.15) - 1 / 298.15))


def divisor(t_c):
    return 5 * 10e3 / (r_ntc(t_c) + 10e3)


lectura = 3.1
t_bisec, pasos = biseccion(lambda t: divisor(t) - lectura, 0.0, 100.0, 1e-6)
r = 10e3 * (5 / lectura - 1)                                 # despejando el divisor
t_exacta = 1 / (math.log(r / 10e3) / 3977 + 1 / 298.15) - 273.15
print(round(t_bisec, 4), round(t_exacta, 4), pasos)  # => 36.3592 36.3592 26
```

36,36 °C por los dos caminos, en 26 pasos. Aquí se podía despejar (la resistencia del divisor primero y la temperatura después, con el logaritmo), pero la bisección no necesita saberlo: le basta con poder **calcular** la tensión a partir de la temperatura, que es lo que da la hoja de datos. Con un modelo más complicado (Steinhart-Hart, o el divisor cargado por el ADC) seguiría funcionando sin cambiar una línea. Es la forma general de calcular una **función inversa** (capítulo 2) cuando no sabes despejarla: Bolzano garantiza que existe y la bisección la evalúa punto a punto.
</details>
