# Números complejos y fasores

En el capítulo 19 viste que la red, el audio y la radio son senoides, y en el 20 aprendiste a verlas en una pantalla. Ahora toca calcular con ellas, y enseguida aparece un problema: en cuanto un circuito tiene un condensador o una bobina, las tensiones y las corrientes siguen siendo senoides de la misma frecuencia, pero **desplazadas en el tiempo** unas respecto a otras. Para aplicar Kirchhoff (capítulo 7) hay que sumar senoides con fases distintas, y con trigonometría eso se convierte en una pelea con fórmulas de suma de ángulos en cada paso.

La salida es un cambio de herramienta: representar cada senoide con un **número complejo**, el **fasor**, que guarda su amplitud y su fase. Sumar senoides pasa a ser sumar números, y (lo verás en el capítulo 22) derivar pasa a ser multiplicar. En este capítulo vas a construir los números complejos desde cero, con la intuición geométrica primero, a entender la fórmula de Euler como un punto que gira y a comprobar en Python, muestra a muestra, que el atajo de los fasores da lo mismo que sumar las senoides a lo bruto. Es un capítulo de matemáticas: **no tiene práctica de mesa**, porque lo que se mide con estas ideas llega en los capítulos 22 a 24.

## El problema: sumar senoides desfasadas

Imagina un nodo al que llegan dos corrientes de 1 kHz por dos ramas distintas. Una va por una resistencia y otra por un condensador, así que no están sincronizadas:

- i₁(t) = 2 · cos(ωt + 30°) mA
- i₂(t) = 3 · cos(ωt − 45°) mA

con ω = 2π·1000 rad/s (la **frecuencia angular** del capítulo 19). Por la ley de las corrientes, la que sale del nodo es la suma, instante a instante. ¿Cuánto vale su pico? La tentación es decir 2 + 3 = 5 mA, y es falso: los picos no ocurren a la vez, así que cuando i₁ está en su máximo, i₂ todavía no ha llegado al suyo.

La forma honrada y lenta de averiguarlo es la del programador: muestrear un periodo entero, sumar las dos senoides en cada instante y buscar el máximo.

```python
import math

f = 1000
w = 2 * math.pi * f
T = 1 / f
N = 100_000

def i1(t):
    return 2 * math.cos(w * t + math.radians(30))

def i2(t):
    return 3 * math.cos(w * t - math.radians(45))

instantes = [k * T / N for k in range(N)]
suma = [i1(t) + i2(t) for t in instantes]
k_max = max(range(N), key=lambda k: suma[k])
pico = suma[k_max]
fase = -360 * instantes[k_max] / T     # en qué ángulo del ciclo cae el pico
print(round(pico, 3))  # => 4.013
print(round(fase, 1))  # => -16.2
```

La suma es otra senoide de 1 kHz (eso no es casualidad: lo justificaremos enseguida) con un pico de unos 4,01 mA, no 5, y desplazada −16,2°. Has necesitado cien mil evaluaciones para obtener dos números. Con trigonometría se puede hacer a mano, desarrollando cos(a + b) en cada término y volviendo a agrupar, pero en un circuito con diez ramas sería un infierno. Queremos algo que, dados (2; 30°) y (3; −45°), dé (4,01; −16,2°) con una cuenta de una línea.

## La senoide como sombra de algo que gira

La pista está en el propio capítulo 19: una senoide es lo que se ve cuando algo gira. Piensa en un punto que da vueltas a velocidad constante por una circunferencia de radio A, y míralo de canto, de modo que solo ves su posición horizontal. Esa sombra sube y baja como A · cos(ωt + φ): el **radio** es la amplitud, la **velocidad de giro** es ω y el **ángulo de salida** es la fase φ.

![Diagrama de un punto que gira: unos ejes horizontal y vertical con una circunferencia centrada en el origen. Un radio de longitud A va del origen a un punto de la circunferencia, el punto que gira, formando con el eje horizontal el ángulo ωt + φ. Desde el punto baja una línea discontinua vertical hasta el eje horizontal, donde está su sombra: la posición horizontal del punto, A · cos(ωt + φ).](figures/21-rotating-point.svg "La senoide como sombra de un punto que gira: radio A, ángulo ωt + φ")

Ahora el truco: dos senoides de la **misma frecuencia** son dos puntos que giran juntos, a la misma velocidad, con un ángulo fijo entre ellos. Si sumas sus posiciones como flechas (vectores: primero un desplazamiento, luego el otro), la flecha suma también gira a la misma velocidad, con un radio y un ángulo fijos. Y su sombra es la suma de las sombras, porque proyectar sobre el eje horizontal es una operación lineal. Por eso la suma del ejemplo es otra senoide de 1 kHz: es la sombra de la flecha suma.

Como todas las flechas giran a la vez, basta con hacer **una foto** en t = 0 y sumarlas ahí. Esa foto, una flecha con su longitud y su ángulo, es el **fasor**. Para sumar flechas en el plano necesitamos una aritmética de puntos del plano, y eso son exactamente los números complejos.

## Los números complejos desde cero

Un número complejo es un punto del plano escrito como **a + jb**: a es la coordenada horizontal (la **parte real**) y b la vertical (la **parte imaginaria**). La letra **j** marca qué parte va en vertical. En matemáticas se escribe *i*, pero en electrónica la *i* ya es la corriente, así que se usa *j*. Python, que viene de una tradición de ingeniería, también usa `j`:

```python
z = 3 + 4j
print(z.real, z.imag)  # => 3.0 4.0
print(abs(z))  # => 5.0
print((3 + 4j) + (1 - 2j))  # => (4+2j)
```

**Sumar** complejos es sumar flechas: las partes reales por un lado y las imaginarias por otro. El **módulo** `abs(z)` es la longitud de la flecha, √(a² + b²) por Pitágoras: 5 para 3 + 4j.

¿Y qué es j por sí sola? Es el punto (0, 1): una flecha de longitud 1 que apunta hacia arriba. Su propiedad famosa es **j² = −1**. Dicho así parece un capricho («la raíz de menos uno, que no existe»), pero en el plano tiene un significado limpio que veremos en la sección siguiente: multiplicar por j es **girar 90°**. Girar dos veces 90° es girar 180°, y girar 180° la flecha del 1 la deja en −1. No hay misterio, solo geometría.

```python
print(1j * 1j)  # => (-1+0j)
print(1j * (3 + 4j))  # => (-4+3j)
```

El segundo resultado es la flecha (3, 4) girada 90° en sentido antihorario: (−4, 3). Misma longitud, cuarto de vuelta.

!!! nota "«Imaginario» es un mal nombre"
    Los números imaginarios no son menos reales que los negativos, que también parecieron absurdos durante siglos («¿cómo voy a tener −3 manzanas?»). Son una herramienta que codifica giros. En un circuito, nada «imaginario» ocurre: las tensiones que mides son siempre números reales. Lo complejo es la contabilidad intermedia, y al final te quedas con la parte real o con el módulo.

## Forma binómica y forma polar

Un punto del plano se puede describir de dos maneras: con sus coordenadas (a, b), que es la **forma binómica** a + jb, o con su distancia al origen y su ángulo, que es la **forma polar**: r∠θ, con r el módulo y θ el **argumento** (ángulo medido desde el eje real, en sentido antihorario). En electrónica la polar es la natural, porque una senoide se describe por su amplitud y su fase.

El paso de una a otra es trigonometría de triángulo rectángulo:

- de polar a binómica: a = r·cos θ, b = r·sin θ
- de binómica a polar: r = √(a² + b²), θ = ángulo de la flecha

El módulo `cmath` de la biblioteca estándar hace las dos conversiones: `cmath.rect(r, θ)` y `cmath.polar(z)`, con ángulos en radianes.

```python
import cmath

z = cmath.rect(2, math.radians(30))     # 2∠30°
print(round(z.real, 4), round(z.imag, 4))  # => 1.7321 1.0
r, theta = cmath.polar(-3 - 4j)
print(round(r, 3), round(math.degrees(theta), 2))  # => 5.0 -126.87
```

Cuidado con el ángulo. La fórmula de libro θ = arctan(b/a) **no** distingue −3 − 4j de 3 + 4j: el cociente b/a es 4/3 en los dos casos.

```python
print(round(math.degrees(math.atan(-4 / -3)), 2))  # => 53.13
print(round(math.degrees(math.atan2(-4, -3)), 2))  # => -126.87
```

`atan` devuelve 53,13°, que apunta al primer cuadrante, cuando la flecha está en el tercero. `math.atan2(b, a)` (y `cmath.phase`, que la usa) mira los signos de los dos argumentos por separado y acierta el cuadrante. Si alguna vez revisas código que calcula fases (tuyo o generado por una IA) y ves `atan(b / a)`, sospecha: además de equivocarse de cuadrante, divide por cero cuando a = 0, justo el caso de un condensador o una bobina pura.

## Multiplicar es girar y escalar

Sumar complejos es fácil en binómica. **Multiplicar** es fácil en polar, y aquí está la magia: al multiplicar dos complejos, **los módulos se multiplican y los ángulos se suman**.

(r₁∠θ₁) · (r₂∠θ₂) = (r₁·r₂)∠(θ₁ + θ₂)

Es decir, multiplicar por un complejo r∠θ **escala** la flecha por r y la **gira** un ángulo θ. Multiplicar por j = 1∠90° gira un cuarto de vuelta sin cambiar la longitud, como viste antes. Dividir hace lo contrario: divide módulos y resta ángulos.

```python
a = cmath.rect(2, math.radians(30))
b = cmath.rect(3, math.radians(50))
r, theta = cmath.polar(a * b)
print(round(r, 3), round(math.degrees(theta), 1))  # => 6.0 80.0
r, theta = cmath.polar(a / b)
print(round(r, 4), round(math.degrees(theta), 1))  # => 0.6667 -20.0
```

Esto será el corazón del capítulo 22: un condensador o una bobina, ante una senoide, hacen exactamente eso, cambiar su amplitud (escalar) y desplazarla (girar). Si a cada componente le asignas un complejo, calcular su efecto será una multiplicación.

Para quien quiera la regla en binómica, sale de multiplicar como polinomios y sustituir j² = −1: (a + jb)(c + jd) = (ac − bd) + j(ad + bc). Es la que usa Python por dentro, y no hace falta memorizarla.

## La fórmula de Euler: un punto que gira

Falta una pieza para escribir «un punto que gira» con una fórmula compacta. Es la **fórmula de Euler**:

e^(jθ) = cos θ + j·sin θ

Léela con la geometría: e^(jθ) es el punto de la circunferencia de radio 1 con ángulo θ. Por tanto r·e^(jθ) es la forma polar r∠θ escrita como exponencial, y **e^(jωt)** es un punto que da vueltas a velocidad ω.

¿Por qué una exponencial? Una intuición que se puede comprobar: la exponencial real e^x es lo que sale de crecer «un poco cada vez» muchas veces, (1 + x/n)ⁿ con n muy grande (el interés compuesto). Con jθ en lugar de x, cada paso multiplica por 1 + jθ/n, que es una flecha casi de longitud 1 con un ángulo diminuto: un giro pequeñito. Muchos giros pequeñitos dan un giro de θ en total.

```python
n = 1_000_000
paso = 1 + 1j * (math.pi / 2) / n
z = paso ** n                  # un millón de giros diminutos
print(round(z.real, 4), round(z.imag, 4))  # => 0.0 1.0
e = cmath.exp(1j * math.pi / 2)
print(round(e.real, 4), round(e.imag, 4))  # => 0.0 1.0
```

Un millón de giros de π/2 millonésimas llevan el punto a j, un cuarto de vuelta, igual que `cmath.exp(1j*pi/2)`. Esta propiedad (la exponencial convierte sumas de ángulos en productos) es la misma de antes, e^(jθ₁)·e^(jθ₂) = e^(j(θ₁+θ₂)): multiplicar gira.

De la fórmula de Euler sale la relación que usaremos siempre: la parte real de un punto que gira es una senoide.

A·cos(ωt + φ) = Re{ A·e^(j(ωt + φ)) } = Re{ (A·e^(jφ)) · e^(jωt) }

## El fasor: la foto de una senoide

Mira el último paréntesis: A·e^(jφ) es un número complejo **fijo**, que no depende del tiempo; e^(jωt) es el giro, igual para todas las señales del circuito. Ese complejo fijo es el **fasor** de la senoide:

v(t) = A·cos(ωt + φ)  ⟷  **V** = A∠φ

El fasor se escribe en negrita o con mayúscula (V, I), y la señal en el tiempo con minúscula (v(t), i(t)). Es la foto de la flecha en t = 0. Para volver al tiempo, multiplicas por e^(jωt) y te quedas con la parte real.

Dos convenios que conviene fijar porque cada libro elige el suyo:

- **Coseno como referencia.** Un fasor 1∠0° es un coseno. Un seno es un coseno retrasado 90°: sin(ωt) = cos(ωt − 90°), así que su fasor es 1∠−90°. Si mezclas los dos convenios en una cuenta, la fase sale 90° desplazada.
- **Amplitud o valor eficaz.** En este libro, y en ngspice, el módulo del fasor es la **amplitud de pico**. Muchos textos de potencia y de instalaciones usan el valor eficaz (capítulo 19) como módulo, que es la amplitud dividida por √2 en una senoide. Las dos cosas valen si no las mezclas; en el capítulo 24 verás por qué los de potencia prefieren la eficaz.

```python
def fasor(amplitud, fase_grados):
    return cmath.rect(amplitud, math.radians(fase_grados))

def en_el_tiempo(V, w, t):
    return (V * cmath.exp(1j * w * t)).real

V = fasor(3, -45)
t = 0.000123
print(round(en_el_tiempo(V, w, t), 6) == round(i2(t), 6))  # => True
```

## Sumar senoides con fasores

Ahora el problema del principio se resuelve en una línea: los fasores de i₁ e i₂ son 2∠30° y 3∠−45°; el de la suma es la suma de los fasores.

```python
I = fasor(2, 30) + fasor(3, -45)
amplitud, fase_rad = cmath.polar(I)
print(round(amplitud, 3))  # => 4.013
print(round(math.degrees(fase_rad), 1))  # => -16.2
```

Lo mismo que las cien mil muestras, con dos conversiones y una suma. Para quedarnos tranquilos, comparemos la senoide reconstruida desde el fasor con la suma muestra a muestra en todo el periodo, no solo en el pico:

```python
error = max(abs(en_el_tiempo(I, w, t) - s) for t, s in zip(instantes, suma))
print(error < 1e-12)  # => True
```

El error máximo es del orden del redondeo de los flotantes: no es una aproximación, es la misma señal. Lo que justifica el atajo es que la parte real de una suma es la suma de las partes reales, y que todas las señales comparten el mismo e^(jωt).

ngspice hace esto de serie. Su análisis en alterna (`.ac`) trabaja con fasores: cada fuente lleva `ac <amplitud> <fase en grados>` y el resultado de cada nodo es un complejo. En el capítulo 5 viste la notación de las netlists; aquí hay dos fuentes en serie, una encima de otra, así que la tensión del nodo `b` es la suma de las dos. `ac lin 1 1k 1k` pide un solo punto, a 1 kHz; `vm()` da el módulo y `vp()` la fase en radianes.

```spice
Suma de dos senoides con fasores
V1 a 0 dc 0 ac 2 30
V2 b a dc 0 ac 3 -45
R1 b 0 1k
.control
ac lin 1 1k 1k
let modulo = vm(b)
let fase = vp(b)*180/pi
print modulo  $ => 4,013 V
print fase  $ => -16,2
.endc
.end
```

Y la misma cuenta a lo bruto, con un análisis transitorio de verdad: dos fuentes senoidales en serie (`sin(offset amplitud frecuencia retardo amortiguamiento fase)`, donde la fase es la de un **seno**, por eso 30° de coseno son 120° de seno), simuladas tres periodos, y el máximo del último:

```spice
Suma de dos senoides en el tiempo
V1 a 0 sin(0 2 1k 0 0 120)
V2 b a sin(0 3 1k 0 0 45)
R1 b 0 1k
.control
tran 1u 3m
meas tran pico max v(b) from=2m to=3m
print pico  $ => 4,013 V
.endc
.end
```

Las dos formas de simular coinciden con las dos formas de calcular. Cuando en el capítulo 23 pidas a ngspice un barrido de frecuencias, estará resolviendo un sistema de ecuaciones con fasores en cada frecuencia, que es lo que harás tú en Python en el proyecto del capítulo 28.

## Qué se pierde con los fasores

El atajo tiene condiciones, y saltárselas da resultados que parecen buenos y no lo son:

- **Una sola frecuencia.** Todas las flechas tienen que girar a la misma velocidad; si no, la foto en t = 0 no sirve para t = 1 ms. Si en un circuito hay señales de 50 Hz y de 1 kHz, se resuelve el circuito dos veces, una con cada frecuencia, y se suman los resultados **en el tiempo** (superposición, capítulo 10). Una onda cuadrada es una suma de muchas senoides (lo verás con Fourier en el libro previsto *Señales y control*), y se trata igual: frecuencia a frecuencia.
- **Régimen permanente.** El fasor describe la senoide que lleva «toda la vida» sonando. El transitorio del arranque, cuando conectas la fuente y el condensador se va cargando (capítulos 14 y 16), no aparece. Si te importa qué pasa en los primeros milisegundos, necesitas el análisis en el tiempo (`tran` en ngspice, o el simulador del capítulo 17).
- **Circuitos lineales.** Resistencias, condensadores y bobinas cumplen que el doble de entrada da el doble de salida, y por eso una senoide entra y una senoide de la misma frecuencia sale. Un diodo (capítulo 25) no: deforma la senoide y crea frecuencias nuevas. ngspice, en un análisis `.ac`, sustituye diodos y transistores por su versión linealizada en el punto de trabajo; es útil para señales pequeñas, pero no te dirá que un diodo recorta una señal grande.
- **Los picos no se suman.** Es la consecuencia práctica más útil: en alterna, las amplitudes de dos tensiones en serie no se suman salvo que estén en fase. Lo verás medido en el capítulo 22: en un RC, la tensión en la resistencia más la del condensador, leídas con el multímetro, da **más** que la de la fuente, y no hay ningún error.

## Resumen

- Dos senoides de la misma frecuencia sumadas dan otra senoide de esa frecuencia, pero su amplitud no es la suma de las amplitudes salvo que estén en fase.
- Un número complejo a + jb es un punto del plano. En electrónica se usa *j* porque la *i* es la corriente; Python también usa `j`.
- Sumar complejos es sumar flechas (en binómica); multiplicar es escalar y girar (en polar: módulos que se multiplican, ángulos que se suman). j² = −1 porque dos giros de 90° son media vuelta.
- Para el ángulo, usa `math.atan2(b, a)` o `cmath.phase`, nunca `atan(b/a)`, que confunde cuadrantes y divide por cero.
- La fórmula de Euler, e^(jθ) = cos θ + j sin θ, describe un punto en la circunferencia unidad; e^(jωt) es un punto que gira.
- El fasor A∠φ representa A·cos(ωt + φ): la foto de la flecha en t = 0. En este libro y en ngspice, el módulo es la amplitud de pico.
- Los fasores solo valen con una sola frecuencia, en régimen permanente senoidal y en circuitos lineales.
- Este capítulo no tiene práctica de mesa: las medidas que usan estas ideas llegan en los capítulos 22 a 24.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Dos tensiones de 5 V de pico y 1 kHz están en serie. ¿Entre qué valores puede estar el pico de la suma, y cuánto vale si una está adelantada 90° respecto a la otra?</summary>

Según el desfase, la suma va de 0 V (desfase de 180°: flechas opuestas, se anulan) a 10 V (en fase: flechas alineadas). Con 90°, las flechas forman un ángulo recto y la suma es la hipotenusa: √(5² + 5²) ≈ 7,07 V, con una fase intermedia de 45° respecto a la retrasada.

```python
S = fasor(5, 0) + fasor(5, 90)
print(round(abs(S), 2), round(math.degrees(cmath.phase(S)), 1))  # => 7.07 45.0
```

La idea útil: el pico de una suma depende de las fases, y nunca supera la suma de los picos.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula a mano (y comprueba con Python) el fasor de 4·sin(ωt + 60°) y el resultado de multiplicarlo por 2j. ¿Qué senoide representa el producto?</summary>

Con el coseno como referencia, sin(x) = cos(x − 90°), así que 4·sin(ωt + 60°) = 4·cos(ωt − 30°): el fasor es 4∠−30°. Multiplicar por 2j = 2∠90° duplica el módulo y suma 90°: 8∠60°, es decir, 8·cos(ωt + 60°).

```python
V = fasor(4, 60 - 90)
P = 2j * V
print(round(abs(P), 3), round(math.degrees(cmath.phase(P)), 1))  # => 8.0 60.0
```

Fíjate en lo que ha hecho el 2j: escalar y adelantar un cuarto de ciclo. En el capítulo 22 verás que una bobina hace exactamente eso con la corriente: su tensión es la corriente multiplicada por jωL.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: alguien dimensiona un fusible para un cable que lleva dos corrientes de 50 Hz de 6 A y 8 A de pico, procedentes de dos cargas distintas, y supone 14 A de pico. Las mediciones de un compañero dan unos 10 A. ¿Quién tiene razón y qué desfase hay?</summary>

Los dos pueden tener razón: 14 A sería el peor caso (corrientes en fase). Si el pico real es 10 A, las flechas de 6 y 8 forman un ángulo recto, porque 6² + 8² = 10²: una carga es resistiva y la otra, por ejemplo, tiene mucha bobina (un motor) y su corriente va retrasada 90°.

```python
I = fasor(6, 0) + fasor(8, -90)
print(round(abs(I), 3))  # => 10.0
```

Para dimensionar una protección se usa el peor caso razonable o se mide con un instrumento de verdadero valor eficaz (capítulo 19); lo que no vale es sumar los picos y creer que eso es lo que circula. En el capítulo 24 verás que ese desfase entre tensión y corriente tiene nombre, el factor de potencia, y que a la compañía eléctrica le importa mucho.
</details>
