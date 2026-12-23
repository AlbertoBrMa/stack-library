# Señales senoidales

Hasta aquí, las fuentes del libro han sido pilas: una tensión que no cambia, o que cambia una vez (los escalones de la parte III). El enchufe de tu casa, el altavoz, la antena de la Wi-Fi y el transformador que zumba trabajan con tensiones que **suben y bajan sin parar**, y casi siempre con una forma concreta: la **senoide**. Esta parte del libro es la corriente alterna, y empieza por describir bien esa forma.

Al terminar sabrás por qué se usan senoides y no otra cosa, qué significan amplitud, frecuencia y fase, qué es de verdad el **valor eficaz** que imprime cualquier aparato («230 V») y por qué la red tiene picos de unos 325 V, y por qué un multímetro barato puede equivocarse un 11 % con una onda cuadrada. El capítulo 20 te dará los instrumentos para verlas, y el 21, las matemáticas (números complejos) para calcular con ellas sin dolor.

## Por qué senoides

Hay dos razones, una de fabricación y otra matemática.

La de fabricación: un **alternador** es una bobina que gira dentro de un campo magnético (o un imán que gira dentro de bobinas). Por la ley de Faraday (capítulo 15), la tensión inducida es proporcional a la rapidez con que cambia el flujo que atraviesa la bobina, y el flujo que atraviesa una espira que gira a velocidad constante es proporcional al coseno del ángulo. Su ritmo de cambio es, por tanto, un seno. Las centrales generan senoides porque es lo que sale, sin esfuerzo, de algo que gira.

La matemática es más profunda: la senoide es la única forma de onda que **sobrevive intacta** a un circuito de resistencias, condensadores y bobinas. La razón es que esos componentes derivan o integran (i = C·dv/dt, v = L·di/dt, capítulos 14 y 15), y la derivada de una senoide es otra senoide de la misma frecuencia, desplazada un cuarto de periodo:

```python
import math

f = 50
h = 1e-7
t = 0.0013                                     # un instante cualquiera
derivada = (math.sin(2 * math.pi * f * (t + h)) - math.sin(2 * math.pi * f * t)) / h
formula = 2 * math.pi * f * math.cos(2 * math.pi * f * t)
print(round(derivada, 2), round(formula, 2))  # => 288.32 288.32
```

Ninguna otra forma tiene esa propiedad. La derivada de una onda cuadrada son picos en los flancos; la de una triangular, una cuadrada. Así que un circuito lineal puede **escalar** una senoide (cambiar su amplitud) y **retrasarla** (cambiar su fase), pero no deformarla. Con cualquier otra forma, el circuito cambia la forma misma.

Míralo en ngspice: la misma senoide y una onda cuadrada, las dos de 1 kHz y ±1 V, pasan por un filtro RC paso bajo idéntico (el capítulo 23 los estudia a fondo). Para saber si la forma de la salida ha cambiado, el bloque mide su **factor de cresta**, el cociente entre el pico y el valor eficaz (que verás en este capítulo): una senoide tiene √2 ≈ 1,414; una cuadrada, 1, y una triangular, √3 ≈ 1,732.

```spice
Senoide y onda cuadrada por el mismo RC paso bajo de 100 Hz
Vs in 0 sin(0 1 1k)
R1 in out 1k
C1 out 0 1.5915u
Vq inq 0 pulse(-1 1 0 1n 1n 0.5m 1m)
R2 inq outq 1k
C2 outq 0 1.5915u
.tran 1u 40m
.control
run
meas tran s_rms rms v(out) from=20m to=40m
meas tran s_max max v(out) from=20m to=40m
meas tran q_rms rms v(outq) from=20m to=40m
meas tran q_max max v(outq) from=20m to=40m
let cresta_s = s_max/s_rms
let cresta_q = q_max/q_rms
print s_max      $ => 99,5 mV
print cresta_s   $ => 1,414
print cresta_q   $ => 1,73 ±1 %
.endc
.end
```

La senoide sale como senoide (factor de cresta 1,414), solo más pequeña: de 1 V a 99,5 mV. La cuadrada entra cuadrada (1) y sale **casi triangular** (1,73): el filtro ha cambiado su forma. Esto es lo que hace que las senoides sean la «base» natural del análisis de circuitos: cualquier señal periódica se puede escribir como una suma de senoides (la idea de Fourier, que llegará en el libro previsto *Señales y control*), y cada una de ellas atraviesa el circuito sin deformarse.

## Amplitud, frecuencia, periodo y fase

Una tensión senoidal se escribe así:

```text
v(t) = Vp · sin(2π·f·t + φ)  =  Vp · sin(ω·t + φ)
```

- **Vp, la amplitud o tensión de pico**: el valor máximo, en voltios. La senoide va de +Vp a −Vp.
- **f, la frecuencia**: cuántos ciclos completos por segundo, en hercios (Hz). La red europea va a 50 Hz; el *la* de un diapasón, a 440 Hz; la Wi-Fi, a 2,4 o 5 GHz.
- **T = 1/f, el periodo**: lo que dura un ciclo. A 50 Hz, 20 ms.
- **ω = 2π·f, la frecuencia angular**, en radianes por segundo. Aparece porque el seno trabaja con ángulos: en un periodo, el ángulo avanza 2π radianes (una vuelta). A 50 Hz, ω ≈ 314 rad/s.
- **φ, la fase**: en qué punto del ciclo está la senoide en t = 0, en radianes o en grados.

La fase solo tiene sentido **comparando dos senoides de la misma frecuencia**: dice cuánto va una por delante de otra. Una diferencia de fase se traduce en un desfase de tiempo con `Δt = φ/(2π·f)`:

```python
def desfase_ms(grados, f):
    return grados / 360 / f * 1000


print(desfase_ms(90, 50), desfase_ms(360, 50))  # => 5.0 20.0
print(round(desfase_ms(45, 1000), 3))  # => 0.125
```

Un desfase de 90° a 50 Hz son 5 ms; a 1 kHz serían 0,25 ms. En el condensador y la bobina, la corriente y la tensión están desfasadas exactamente 90° (la derivada del seno es el coseno, que es el mismo seno adelantado un cuarto de vuelta): el capítulo 22 convierte ese desfase en la **impedancia**.

## Valor medio, de pico a pico y eficaz

Una senoide pura tiene **valor medio cero**: pasa la mitad del tiempo por encima de cero y la otra mitad por debajo, con la misma forma. Por eso un multímetro en continua, que mide la media, marca 0 V en el enchufe (y por eso nunca debes probarlo: en este libro, ni lo midas). El **valor de pico a pico**, de −Vp a +Vp, es 2·Vp: es lo que verás en la pantalla de un osciloscopio (capítulo 20).

Ninguno de los dos responde a la pregunta práctica: **¿cuánto calienta?** Una estufa de 2000 W conectada a la red calienta lo mismo que si la conectaras a una tensión continua de cierto valor. Ese valor es el **valor eficaz** o **RMS** (del inglés *root mean square*, raíz de la media de los cuadrados), y es el que significan «230 V».

De dónde sale: en una resistencia, la potencia en cada instante es `p(t) = v(t)²/R` (capítulo 4). Lo que calienta es su **media** a lo largo de un periodo, que es la integral de `p(t)` dividida por la duración (capítulo 14: la integral como área acumulada). Si quieres una tensión continua `V_ef` que dé la misma potencia, `V_ef²/R` tiene que ser igual a la media de `v²/R`, de donde:

```text
V_ef = √( media de v(t)² )          ← raíz (root) de la media (mean) del cuadrado (square)
```

Para una senoide, la media de `sin²` en un periodo es exactamente 1/2 (porque `sin² + cos² = 1` y los dos tienen la misma media), así que `V_ef = Vp/√2 ≈ 0,707·Vp`. Compruébalo integrando numéricamente, con la suma de rectángulos del capítulo 14:

```python
def eficaz(forma, n=100_000):
    """Valor eficaz de una función de periodo 1, con n rectángulos."""
    return math.sqrt(sum(forma((k + 0.5) / n) ** 2 for k in range(n)) / n)


def seno(x):
    return math.sin(2 * math.pi * x)


print(round(eficaz(seno), 5), round(1 / math.sqrt(2), 5))  # => 0.70711 0.70711
print(round(230 * math.sqrt(2), 1), round(2 * 230 * math.sqrt(2)))  # => 325.3 651
```

Los 230 V de la red son eficaces: su pico es de 325 V, y su valor de pico a pico, de unos 650 V. Una resistencia de 100 Ω con una senoide de 10 V de pico disipa `(10/√2)²/100 = 0,5 W`, no `10²/100 = 1 W`. ngspice lo confirma con `meas … rms` y la media de la potencia instantánea:

```spice
Potencia de una senoide en una resistencia
V1 a 0 sin(0 10 50)
R1 a 0 100
.tran 10u 40m
.control
run
let p = v(a)*v(a)/100
meas tran vef rms v(a) from=0 to=40m
meas tran pmed avg p from=0 to=40m
print vef    $ => 7,071 V
print pmed   $ => 0,5 W
.endc
.end
```

!!! nota "La corriente eficaz y la potencia"
    Todo lo anterior vale igual para la corriente: `I_ef = Ip/√2`, y en una resistencia `P = V_ef · I_ef = I_ef²·R`. Los cables, fusibles y enchufes se especifican en amperios eficaces porque lo que los daña es el calor. Con condensadores y bobinas, tensión y corriente están desfasadas y `V_ef·I_ef` ya no es la potencia que calienta: el capítulo 24 lo explica.

## Otras formas de onda

El valor eficaz se define igual para cualquier forma, pero el factor no es √2:

```python
def cuadrada(x):
    return 1.0 if x < 0.5 else -1.0


def triangular(x):
    return 4 * x - 1 if x < 0.5 else 3 - 4 * x


def pulsos(x, ciclo=0.25):            # 0 o 1, encendida el 25 % del tiempo
    return 1.0 if x < ciclo else 0.0


print(round(eficaz(cuadrada), 4), round(eficaz(triangular), 4), round(1 / math.sqrt(3), 4))  # => 1.0 0.5774 0.5774
print(round(eficaz(pulsos), 4))  # => 0.5
```

- **Cuadrada de ±Vp**: `V_ef = Vp`. Su cuadrado es siempre Vp², así que calienta como una continua de Vp.
- **Triangular de ±Vp**: `V_ef = Vp/√3 ≈ 0,577·Vp`.
- **Pulsos de 0 a Vp** con un **ciclo de trabajo** D (la fracción del tiempo que está arriba): `V_ef = Vp·√D`, y su valor medio es `Vp·D`. Con D = 25 %, el eficaz es la mitad de Vp. Así funciona el PWM con el que un microcontrolador regula el brillo de un LED o la velocidad de un motor (libro previsto *Electrónica digital y microcontroladores*).

Si una señal tiene una parte continua y otra alterna (unos pulsos de 0 a 5 V, por ejemplo), su eficaz total cumple `V_ef² = V_media² + V_ef(alterna)²`: los cuadrados se suman porque las potencias se suman. Lo usarás en la avería.

## La red eléctrica

!!! nota "Seguridad: la red es teoría en este libro"
    Todo lo de esta sección es para entender, no para medir. **No abras aparatos conectados a la red, no midas en enchufes ni en cuadros eléctricos y no manipules nada conectado a ella.** Los 325 V de pico de la red pueden hacer pasar por tu cuerpo corrientes peligrosas (el capítulo 1 explica, con sus fuentes, qué corriente hace daño y por qué), y un multímetro de baja categoría de medida puede fallar con los picos de la red. Trabajar con la red es del libro previsto *Electrónica de potencia*.

En Europa, la tensión nominal de la red de baja tensión es de **230 V eficaces a 50 Hz** entre fase y neutro. La norma europea **EN 50160** describe lo que la compañía debe entregar en el punto de suministro en condiciones normales; para la baja tensión, en resumen (según las notas técnicas de fabricantes de analizadores de red que la aplican):

- **Tensión**: en una semana, el 95 % de los valores eficaces medidos cada 10 minutos debe estar dentro de **230 V ±10 %** (de 207 a 253 V), y todos dentro de −15 % y +10 %.
- **Frecuencia**: en las redes interconectadas, el 99,5 % del año, dentro de **50 Hz ±1 %** (de 49,5 a 50,5 Hz), con medias de 10 segundos.

```python
for v_ef in (207, 230, 253):
    print(v_ef, round(v_ef * math.sqrt(2)))
print([round(v * math.sqrt(2)) for v in (207, 253)])  # => [293, 358]
```

Es decir, el pico de tu enchufe puede estar entre unos 293 V y 358 V sin salirse de la norma. Por eso los componentes que se conectan a la red se especifican con mucho margen: un condensador de una fuente de alimentación de 230 V tiene que aguantar al menos esos 358 V de pico, más los picos transitorios que la red trae de propina.

## El multímetro y el *true RMS*

Calcular el valor eficaz de verdad exige elevar al cuadrado, promediar y sacar la raíz, en tiempo real. Los multímetros sencillos no lo hacen: **rectifican** la señal (le dan la vuelta a la parte negativa), miden su **valor medio** y lo multiplican por el factor que convertiría ese valor medio en el eficaz *si la señal fuera una senoide*: `(Vp/√2) / (2·Vp/π) = π/(2√2) ≈ 1,111`. Con una senoide aciertan; con cualquier otra forma, se equivocan. Los que sí calculan el eficaz se anuncian como ***true RMS*** (eficaz verdadero).

```python
def media_rectificada(forma, n=100_000):
    return sum(abs(forma((k + 0.5) / n)) for k in range(n)) / n


FACTOR = math.pi / (2 * math.sqrt(2))
print(round(FACTOR, 4))  # => 1.1107
for nombre, forma in (("seno", seno), ("cuadrada", cuadrada), ("triangular", triangular)):
    lectura = FACTOR * media_rectificada(forma)
    error = (lectura / eficaz(forma) - 1) * 100
    print(nombre, round(lectura, 4), f"{error:+.1f} %")
```

```text
1.1107
seno 0.7071 +0.0 %
cuadrada 1.1107 +11.1 %
triangular 0.5554 -3.8 %
```

Con una cuadrada, el multímetro que no es *true RMS* marca un **11 % de más**; con una triangular, un 4 % de menos; con pulsos estrechos o la corriente de una fuente conmutada, se puede equivocar mucho más. Para alterna senoidal de la red cualquier multímetro vale; en cuanto midas señales de microcontroladores, PWM o fuentes conmutadas, el *true RMS* deja de ser un lujo. Fíjate también en el manual en el **rango de frecuencias** de la medida de alterna: en muchos modelos económicos solo se garantiza la precisión hasta unos cientos de hercios, así que una senoide de 5 kHz puede leerse muy por debajo de su valor aunque el multímetro sea *true RMS*.

Otro detalle: muchos multímetros, en la escala de alterna, bloquean la parte continua con un condensador y solo miden la alterna. El *true RMS* de una señal con continua sale entonces menor que su eficaz total. Los que miden las dos lo indican como **AC+DC**.

## En la mesa

Esta práctica es **opcional**: necesitas un **adaptador de pared de alterna** de baja tensión (un transformador cerrado que dé, por ejemplo, 9 o 12 V AC; lo pone en su etiqueta como «OUTPUT: 12 V ~» o «12 V AC»), de los que usaban algunos aparatos antiguos. **Solo** uno cerrado y en buen estado: el transformador separa la red de su salida (capítulo 24), y lo único que tocas son los cables de baja tensión de su salida. No lo abras nunca. Si no tienes uno, la práctica de este capítulo va en el siguiente, con la tarjeta de sonido.

1. Con el adaptador **desenchufado**, prepara el multímetro en **tensión alterna** (V~) en una escala de al menos 20 V, y conecta las puntas a los dos contactos de su conector de salida (con pinzas de cocodrilo, para no sujetarlas con los dedos).
2. Enchufa el adaptador y lee la tensión. Desenchúfalo antes de soltar las pinzas.
3. Si tu multímetro tiene función de frecuencia (Hz), mídela: deberías leer 50 Hz, porque el transformador no cambia la frecuencia.

Qué esperar: el valor de la etiqueta es la tensión eficaz **con la carga nominal**. Sin carga, un transformador pequeño da **más** tensión que la nominal, a veces bastante más; el capítulo 24 explica por qué (la resistencia de sus devanados, como la resistencia interna de una pila del capítulo 10), y lo normal es que leas por encima de la etiqueta. Con tu lectura `V`, calcula el pico, `V·√2`: es la tensión que verán los diodos y el condensador de un rectificador conectado ahí (capítulo 25). Con un adaptador de 12 V AC que marque, digamos, 14 V en vacío, son casi 20 V de pico: un condensador de 16 V no valdría.

## Avería

Un lector quiere saber la tensión eficaz de la señal PWM con la que regula un LED: pulsos de 0 a 5 V con un ciclo de trabajo del 50 % a 1 kHz. Tiene dos multímetros en la escala de alterna. El primero, uno barato, marca **2,78 V**. El segundo, *true RMS*, marca **2,50 V**. El lector pensaba que la respuesta era 3,54 V, porque «el eficaz de unos pulsos es Vp·√D». ¿Cuál está roto?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Ninguno: los tres números son correctos para tres preguntas distintas.

- **3,54 V** es el eficaz total (AC+DC): `5·√0,5 = 3,54 V`. Es el que calienta una resistencia.
- Los dos multímetros, en la escala de alterna, **bloquean la continua** con un condensador. La media de los pulsos es `5 · 0,5 = 2,5 V`; quitándola queda una cuadrada de ±2,5 V, cuyo eficaz es 2,5 V. Eso marca el *true RMS*, y cuadra con `3,54² = 2,5² + 2,5²`.
- El barato rectifica esa cuadrada de ±2,5 V, mide su media (2,5 V) y la multiplica por 1,111, el factor de las senoides: **2,78 V**, un 11 % de más.

```python
vp, d = 5, 0.5
total = vp * math.sqrt(d)
media = vp * d
alterna = math.sqrt(total**2 - media**2)
print(round(total, 2), round(alterna, 2), round(alterna * FACTOR, 2))  # => 3.54 2.5 2.78
```

Para diagnosticar mediciones raras, pregúntate siempre tres cosas sobre tu multímetro: si calcula el eficaz de verdad (*true RMS*), si quita la continua en la escala de alterna y si la frecuencia de la señal está dentro de su rango. Y si de verdad necesitas el eficaz total, mide aparte la continua (la media, 2,5 V en la escala de continua) y combínalas con la raíz de la suma de cuadrados, o usa un multímetro que mida AC+DC.
</details>

## Resumen

- Las senoides salen de forma natural de un generador que gira, y son la única forma que un circuito de R, L y C no deforma: solo la escala y la retrasa.
- Una senoide se describe por su amplitud (Vp), su frecuencia (f, con T = 1/f y ω = 2πf) y su fase (φ), que solo tiene sentido entre senoides de la misma frecuencia: `Δt = φ/(2πf)`.
- El **valor eficaz** (RMS) es la tensión continua que daría la misma potencia en una resistencia: la raíz de la media del cuadrado. En una senoide, `Vp/√2`; en una cuadrada, `Vp`; en una triangular, `Vp/√3`; en pulsos de ciclo D, `Vp·√D`.
- Los 230 V de la red son eficaces: unos 325 V de pico. La EN 50160 admite ±10 % en el 95 % de las medidas de una semana y 50 Hz ±1 %.
- Un multímetro que no es ***true RMS*** acierta con senoides y se equivoca con otras formas (+11 % con una cuadrada). Muchos quitan la continua en alterna, y su rango de frecuencias es limitado.
- La red es teoría en este libro: no se abre, no se mide y no se toca.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un amigo dice que, como la red tiene valor medio cero, «en promedio no hay tensión» y no puede dar energía. ¿Dónde está el error?</summary>

En confundir el valor medio de la tensión con el de la **potencia**. La potencia en una resistencia es `v²/R`, que es siempre positiva: cuando la tensión es negativa, la corriente también lo es, y el producto sigue siendo positivo. La tensión media es cero, pero la media de `v²` no lo es: para una senoide, es `Vp²/2`. Por eso se define el valor eficaz a partir del cuadrado: es la magnitud que se relaciona con la energía. Un calefactor calienta igual en los semiciclos positivos que en los negativos.
</details>

<details class="ej" markdown="1">
<summary>2. Una resistencia de 47 Ω y 1/2 W se conecta a una senoide de 6 V de pico. ¿Aguanta? ¿Y si fuera una onda cuadrada de ±6 V?</summary>

Con la senoide, `V_ef = 6/√2 ≈ 4,24 V` y `P = 4,24²/47 ≈ 0,38 W`: por debajo de 0,5 W, aunque con poco margen (el capítulo 4 recomienda no pasar de la mitad o dos tercios de la potencia nominal, así que mejor 1 W). Con la cuadrada, `V_ef = 6 V` y `P = 36/47 ≈ 0,77 W`: se pasa. La misma amplitud de pico calienta el doble con una cuadrada, porque pasa todo el tiempo en el valor máximo. Si hubieras calculado con la tensión de pico en los dos casos (`36/47`), habrías sobredimensionado la senoide; si hubieras usado `Vp/√2` en los dos, habrías quemado la resistencia con la cuadrada.
</details>

<details class="ej" markdown="1">
<summary>3. En un taller miden con un multímetro sin <i>true RMS</i> la corriente que consume una fuente conmutada y les sale menos de lo que dice su etiqueta. ¿Por qué no deberían fiarse?</summary>

La corriente que toma de la red una fuente conmutada barata sin corrección del factor de potencia no es una senoide: son **pulsos estrechos** cerca de los picos de la tensión, cuando el condensador de entrada se recarga (capítulos 24 y 25). Un multímetro sin *true RMS* mide la media rectificada y la multiplica por 1,111, y con pulsos estrechos el eficaz es mucho mayor que esa media (el factor de cresta de unos pulsos estrechos es alto): el multímetro marca **menos** de lo real, y los cables y los fusibles se calientan con el eficaz verdadero. Necesitan una pinza amperimétrica o un multímetro *true RMS* con un factor de cresta suficiente (viene en su hoja de características). Y como es una medida en la red, es trabajo para quien tenga la formación y el instrumental de categoría adecuada: en este libro, solo teoría.
</details>
