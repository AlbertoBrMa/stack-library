# Proyecto de mesa: trazador de curvas

Los capítulos 2 a 6 han presentado cada semiconductor con su ecuación y con un modelo ajustado «a valores típicos de las hojas de datos». En este proyecto das la vuelta al proceso: mides tú, punto a punto, la curva corriente-tensión de un 1N4148, un LED rojo, el zener de 5,1 V y un 2N3904, y luego sacas de tus medidas los parámetros del modelo, I_S y N, con un ajuste por mínimos cuadrados escrito a mano en Python. Al final compruebas en ngspice que tu modelo reproduce tus medidas, y lo comparas con el del libro.

Es lo que hace, a lo grande, quien escribe un modelo de SPICE: medir, ajustar y comprobar. Repasa la ecuación de Shockley y la resistencia serie (capítulo 2), el zener (capítulo 4) y el bipolar (capítulo 5). Un trazador de curvas comercial hace esto en segundos con un barrido automático; aquí lo harás con un potenciómetro y el polímetro, que es más lento pero enseña dónde está cada error.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el ajuste es una regresión lineal de veinte líneas, y escribirla tú es la mitad del proyecto. Todo funciona con una pila de 9 V. Respeta las resistencias de medida mínimas que indica cada etapa: son las que limitan la corriente cuando el potenciómetro llega al tope, y sin ellas el LED o el diodo se queman. Las tablas de este capítulo están **calculadas y simuladas** con los modelos del libro, no medidas: tus componentes darán otros números, y entender por qué es parte del proyecto.

## Lo que necesitas

- **Pila de 9 V** con su conector (o fuente de laboratorio a 9 V con límite de corriente a 50 mA).
- **Potenciómetro** de 10 kΩ lineal.
- **Resistencias de medida** del 1 % si las tienes (si no, del 5 % y mídelas con el polímetro): 390 Ω, 1 kΩ, 10 kΩ, 100 kΩ y 1 MΩ.
- **Componentes a medir**: un 1N4148, un LED rojo, un zener BZX55C5V1 (o similar de 5,1 V y 0,5 W) y un 2N3904.
- **Un polímetro** (mejor dos, para leer tensión y corriente a la vez sin cambiar las puntas) con escala de 2 V o automática y resolución de 1 mV.
- Un termómetro de ambiente o, al menos, saber a qué temperatura está la habitación: la tensión de un diodo cambia unos 2 mV por grado (capítulo 2).

## Las medidas esperadas

Lo que daría un componente idéntico al modelo del libro, a 27 °C. Primero, los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17:

```spice
* archivo: modelos.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DZ5V1 D(IS=1n N=1.8 RS=1 CJO=200p VJ=0.75 M=0.33 BV=5.1 IBV=5m NBV=1.5)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
.model MBS170 NMOS(LEVEL=1 VTO=2.1 KP=0.07 LAMBDA=0.01 RD=0.1 RS=0.1 CGSO=200n CGDO=40n CBD=20p)
.model DCLAMP D(IS=1e-15 N=0.01)
* Operacional genérico: entradas inp inn, alimentación vcc vee, salida out.
.subckt OPAMP inp inn vcc vee out params: avol=100k gbw=1meg sr=0.5meg fp2=2meg vos=0 ib=0
+ rin=10meg rout=50 vhi=0.05 vlo=0.05 iq=0.5m
.param cc=1n gm={6.283185307*gbw*cc} imax={sr*cc} ro1={avol/gm}
Rin inp inn {rin}
Iinp inp 0 {ib}
Iinn inn 0 {ib}
Iq vcc vee {iq}
Bmid mid 0 V=(v(vcc)+v(vee))/2
Bg mid n1 I={imax}*tanh({gm}*(v(inp)-v(inn)+{vos})/{imax})
C1 n1 mid {cc}
R1 n1 mid {ro1}
Bhi rh 0 V=v(vcc)-{vhi}
Blo rl 0 V=v(vee)+{vlo}
Dh n1 rh DCLAMP
Dl rl n1 DCLAMP
E2 n2a 0 n1 0 1
R2 n2a n2 1k
C2 n2 0 {1/(6.283185307*1k*fp2)}
Eo no 0 n2 0 1
Ro no out {rout}
.ends OPAMP
* Valores típicos de las hojas de datos (un amplificador del encapsulado doble).
.subckt LM358 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=3m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

Para los diodos, una fuente de corriente impone cada punto (D4 es el zener en directa):

```spice
Curvas de los diodos del libro, punto a punto
.include modelos.lib
I1 0 a 10u
D1 a 0 D1N4148
I2 0 b 1m
D2 b 0 DLEDR
I3 0 z 1m
D3 0 z DZ5V1
I4 0 f 1m
D4 f 0 DZ5V1
.control
op
print v(f)  $ => 0,644 V
print v(a)  $ => 0,409 V
alter I1 dc=100u
op
print v(a)  $ => 0,513 V
alter I1 dc=1m
op
print v(a)  $ => 0,618 V
alter I1 dc=10m
op
print v(a)  $ => 0,727 V
alter I1 dc=20m
op
print v(a)  $ => 0,765 V
print v(b)  $ => 1,819 V
print v(z)  $ => 5,039 V
alter I2 dc=10m
alter I3 dc=5m
op
print v(b)  $ => 2,004 V
print v(z)  $ => 5,105 V
alter I3 dc=10m
op
print v(z)  $ => 5,137 V
.endc
.end
```

Y el 2N3904 con V_CE = 5 V, barriendo V_BE:

```spice
Curva de Gummel y beta del 2N3904 del libro
.include modelos.lib
Vce c 0 5
Vbe b 0 0.6
Q1 c b 0 Q2N3904
.control
dc Vbe 0.4 0.85 0.2m
let ic = -i(vce)
let beta = ic/(-i(vbe))
meas dc v10u find v(b) when ic=10u
meas dc v1m find v(b) when ic=1m
meas dc v10m find v(b) when ic=10m
meas dc b10u find beta when ic=10u
meas dc b1m find beta when ic=1m
meas dc b10m find beta when ic=10m
print v10u  $ => 0,535 V
print v1m  $ => 0,655 V
print v10m  $ => 0,719 V
print b10u  $ => 173
print b1m  $ => 232
print b10m  $ => 222
.endc
.end
```

Ninguna hoja de datos da I_S, así que el margen entre ejemplares hay que suponerlo. Si I_S varía un factor 2 arriba o abajo de un ejemplar a otro (una suposición prudente para componentes del mismo tipo) y la habitación está a 5 °C de los 27 del modelo, la tensión de un diodo puede apartarse:

```python
import math

VT = 0.025865
def margen_mv(n, factor_is=2, grados=5, mv_por_grado=2):
    return n * VT * math.log(factor_is) * 1000 + grados * mv_por_grado

print(round(margen_mv(1.75)))  # => 41
print(round(margen_mv(1.9)))  # => 44
print(round(margen_mv(1.0)))  # => 28
```

| Medida | Esperado (modelo) | Margen razonable | Lo que garantiza la hoja |
|---|---|---|---|
| 1N4148, V_F a 10 µA | 0,409 V | ±41 mV | — |
| 1N4148, V_F a 1 mA | 0,618 V | ±41 mV | — |
| 1N4148, V_F a 10 mA | 0,727 V | ±41 mV | ≤ 1 V (Vishay) |
| LED rojo, V_F a 1 mA | 1,82 V | ±44 mV (más entre fabricantes) | — |
| LED rojo, V_F a 10 mA | 2,00 V | ±44 mV (más entre fabricantes) | — |
| Zener, V_Z a 5 mA | 5,105 V | de 4,8 a 5,4 V | 4,8–5,4 V |
| Zener, r_z de 1 a 10 mA | 11 Ω | — | Z_Z < 35 Ω a 5 mA |
| 2N3904, V_BE a 1 mA | 0,655 V | ±28 mV | — |
| 2N3904, β a 1 mA | 232 | — | ≥ 70 |
| 2N3904, β a 10 mA | 222 | — | 100–300 |

Las referencias: Vishay, *1N4148 Small Signal Fast Switching Diode*, documento 81857, revisión 1.6 de noviembre de 2024 (V_F máxima de 1 V a 10 mA); Vishay, *BZX55 Series*, documento 85604, revisión 2.0 (BZX55C5V1: de 4,8 a 5,4 V a 5 mA e impedancia dinámica menor de 35 Ω); onsemi, 2N3903/D, revisión 9 (h_FE del 2N3904). Para el LED rojo no hay una hoja única: los de distintos fabricantes y químicas se separan más de lo que dice la tabla, así que compara la forma de la curva (su N) más que el valor absoluto. Fíjate también en lo poco que garantiza la hoja: el modelo cae dentro, y tu componente también caerá, pero no hay ninguna promesa de que coincidan entre sí.

## Etapa 1: el montaje de medida

El principio es el de cualquier trazador: una tensión variable empuja corriente a través de una resistencia de medida conocida y del componente; la corriente se calcula con la tensión en la resistencia.

![Esquema eléctrico del trazador para componentes de dos terminales. El potenciómetro pot de 10 kΩ va de +9 V a 0 V. Desde su cursor, la resistencia de medida Rm llega al nudo a, del que sale un terminal para medir; entre a y 0 V está el componente que se mide.](figures/07-tracer-two-terminal.svg "El cursor del potenciómetro empuja corriente por Rm y por el componente")

Mide V_Rm y la tensión del componente, V_a. La corriente es I = V_Rm/Rm. Elige Rm según la corriente:

| Corrientes | Rm | Corriente máxima con el cursor arriba |
|---|---|---|
| 1–80 µA | 100 kΩ | 83 µA |
| 10–800 µA | 10 kΩ | 0,83 mA |
| 0,1–8 mA | 1 kΩ | 8,3 mA |
| 1–20 mA | 390 Ω | 21 mA |

Nunca bajes de 390 Ω: es la que impide pasar de unos 21 mA (y de 0,2 W en la propia resistencia, que tiene que ser de 1/4 W como poco) cuando el cursor llega al tope.

Mide como mínimo dos puntos por década, de 10 µA a 20 mA, y apúntalos en una tabla con tres columnas: V_Rm, Rm (el valor medido) y V_a.

<details class="ej" markdown="1">
<summary>Pista: el polímetro también es parte del circuito</summary>

Un voltímetro digital tiene unos 10 MΩ de resistencia de entrada. Al medir V_a, esos 10 MΩ quedan en paralelo con el diodo: a 0,4 V se llevan 40 nA, un 0,4 % de 10 µA. Al medir V_Rm con Rm = 100 kΩ, el voltímetro en paralelo con Rm la convierte en 99 kΩ: un 1 % de error en la corriente, que en tensión de diodo son N·V_T·ln(1,01) ≈ 0,5 mV. Por debajo de 10 µA el error crece: por eso la tabla empieza ahí. Si tienes un solo polímetro, mide primero V_Rm y luego V_a sin tocar el potenciómetro.
</details>

## Etapa 2: el 1N4148 y el LED

Con el ánodo en el nodo `a` y el cátodo a masa. Empieza con Rm = 100 kΩ y el cursor abajo; sube despacio y apunta. Cambia de Rm cuando V_Rm pase de unos 8 V.

Antes de pasar a la etapa siguiente, haz una comprobación rápida en una hoja de cálculo o en papel semilogarítmico: con la corriente en escala logarítmica y la tensión en lineal, los puntos tienen que formar una recta. Su pendiente, en milivoltios por década, es N·V_T·ln 10: para el modelo del 1N4148, 1,75·59,6 ≈ 104 mV por década.

Repite con el LED. Es otra recta, más a la derecha (el semiconductor tiene la banda prohibida más ancha, capítulo 2) y con algo más de pendiente.

<details class="ej" markdown="1">
<summary>Pista: puntos que no caen en la recta</summary>

Si un punto aislado se sale, revisa primero la cuenta (¿usaste la Rm que estaba puesta?). Si todos los puntos de una misma Rm se desplazan juntos respecto a los de la Rm anterior, el valor de esa Rm no es el que crees: mídela. Si los puntos de corriente alta se doblan y se apartan de la recta, ve a la sección «Avería».
</details>

## Etapa 3: el zener, en inversa y en directa

Coloca el zener con el **cátodo** en el nodo `a`: en inversa. Hasta unos 4,5 V apenas conduce, luego la corriente se dispara. Usa Rm = 1 kΩ y 390 Ω, y apunta V_Z a 1, 5 y 10 mA. La **resistencia dinámica** es la pendiente: con los valores del modelo, (5,137 − 5,039) V / 9 mA ≈ 11 Ω, por debajo de los 35 Ω que la hoja garantiza a 5 mA.

Dale la vuelta y mídelo en directa: es un diodo más, parecido al 1N4148 (en el modelo, 0,644 V a 1 mA).

<details class="ej" markdown="1">
<summary>Pista: por qué V_Z sube con la corriente</summary>

Porque no es una fuente de tensión ideal: tiene una resistencia dinámica, como cualquier diodo tiene su R_S. Y porque, al pasar 10 mA con 5,1 V, disipa 51 mW y se calienta: en un zener de 5,1 V el coeficiente de temperatura está cerca de cero (capítulo 4), así que el efecto térmico es pequeño, pero en uno de 12 V verías V_Z derivar mientras esperas a que se estabilice la lectura.
</details>

## Etapa 4: el 2N3904

Para el bipolar hacen falta dos resistencias de medida, una en la base y otra en el colector:

![Esquema eléctrico del trazador para el 2N3904. El potenciómetro pot de 10 kΩ va de +9 V a 0 V. Desde su cursor, la resistencia RB llega a la base (b) del transistor Q1, un 2N3904. La resistencia RC va de +9 V a su colector (c) y el emisor (e) va a 0 V.](figures/07-tracer-bjt.svg "Para el bipolar, RB mide la corriente de base y RC la de colector")

Mide V_BE, V_RB y V_RC: I_B = V_RB/RB, I_C = V_RC/RC y β = I_C/I_B. Dos escalas:

| I_C | RB | RC | V_CE resultante |
|---|---|---|---|
| 10–500 µA | 1 MΩ | 10 kΩ | de 9 a 4 V |
| 0,5–10 mA | 100 kΩ | 390 Ω | de 8,8 a 5 V |

Comprueba en cada punto que V_CE está por encima de 1 V (zona activa, capítulo 5). La simulación de la tabla usa V_CE = 5 V; con 9 V, el efecto Early sube I_C un 4 % (con V_A = 100 V), algo que verás en el β.

<details class="ej" markdown="1">
<summary>Pista: la corriente de base a 10 µA de colector</summary>

Con β ≈ 170, I_B es de unos 60 nA: en 1 MΩ son 60 mV, que el polímetro lee con un 2 % de resolución. Ahí el β medido es poco preciso; no le des más importancia que a los puntos de corriente media.
</details>

## Etapa 5: el ajuste por mínimos cuadrados

La ecuación de Shockley, lejos de corrientes muy pequeñas (donde el −1 importa) y de corrientes altas (donde manda R_S), es I = I_S·e^(V/(N·V_T)). Tomando logaritmos:

```text
ln I = ln I_S + V / (N·V_T)
       ───┬───   ────┬────
          a        b · V        una recta en V
```

Si ajustas una recta y = a + b·x con x = V e y = ln I, entonces I_S = e^a y N = 1/(b·V_T). Escribe:

1. `recta(xs, ys)`, que devuelve `(a, b)` por mínimos cuadrados (sin bibliotecas).
2. `ajustar(medidas)`, que recibe una lista de pares `(corriente, tensión)` y devuelve `(i_s, n)`.
3. `residuos(medidas, i_s, n)`, que para cada punto devuelve la diferencia, en milivoltios, entre la tensión medida y la que da la exponencial ajustada.

Pruébalo con los puntos que daría el modelo del 1N4148, redondeados al milivoltio como los leería el polímetro, ajustando solo hasta 3 mA. Tienes que obtener valores cercanos a los del modelo (I_S = 1,2 nA, N = 1,75).

<details class="ej" markdown="1">
<summary>Pista: la recta de mínimos cuadrados</summary>

Es la recta que minimiza la suma de los cuadrados de las distancias verticales. Con las medias x̄ e ȳ, la pendiente es b = Σ(x − x̄)(y − ȳ) / Σ(x − x̄)² y la ordenada, a = ȳ − b·x̄. Calcula las medias primero y luego las dos sumas: así se evitan los errores de redondeo de la fórmula «de una pasada» con Σx² y (Σx)².
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué I_S sale tan distinto con muy poco cambio</summary>

I_S es la ordenada en el origen, a = ln I_S, y el origen (V = 0) está muy lejos de tus puntos, que van de 0,4 a 0,77 V: un error pequeño en la pendiente mueve mucho la ordenada. Por eso un ajuste puede dar I_S un 10 % distinto y, aun así, reproducir tus tensiones con menos de 1 mV de error. I_S y N no son independientes: lo que el circuito «ve» es la curva, no cada parámetro.
</details>

## Etapa 6: comparar con ngspice

Con tu I_S y tu N (y una R_S sacada del residuo del punto de 20 mA: R_S ≈ residuo/I), escribe un `.model` y simula los mismos puntos que el modelo del libro. Si tu ajuste es bueno, las tensiones coincidirán con tus medidas dentro de 1 o 2 mV en todo el rango.

Después compara tus parámetros con los del libro. Si tu 1N4148 da otra I_S, haz la cuenta: ¿cuántos milivoltios de diferencia supone a 1 mA? Eso es lo que separa tu ejemplar del «típico» del libro, y te dice cuánto confiar en una simulación cuando el margen de un diseño es estrecho.

## Avería

Un compañero ha medido su 1N4148 de otra manera: un polímetro en la escala de miliamperios, en serie con el diodo, para leer la corriente directamente, y el otro midiendo la tensión entre la salida de Rm y masa, es decir, en el diodo **y** el amperímetro juntos. Sus puntos de baja corriente cuadran con la tabla, pero por encima de 1 mA la curva en escala logarítmica se dobla hacia abajo: a 10 mA lee 0,83 V y a 20 mA, 0,97 V. Su conclusión: «este diodo tiene una resistencia serie enorme».

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Doblarse «hacia abajo» en una gráfica de ln I frente a V significa que, para la misma corriente, la tensión es mayor de lo que da la exponencial: hay una caída extra proporcional a la corriente, una resistencia en serie. La pregunta es de quién es. Los residuos lo dicen:

```python
import math

N, IS, RS, VT = 1.75, 1.2e-9, 0.6, 0.025865
def extra(i, v):
    diodo = N * VT * math.log(i / IS) + RS * i
    return (v - diodo) / i

print(round(extra(10e-3, 0.83), 1))  # => 10.3
print(round(extra(20e-3, 0.97), 1))  # => 10.3
```

Unos 10 Ω en serie, iguales a las dos corrientes. La hoja no da R_S, y 0,83 V a 10 mA incluso cumple su V_F máxima de 1 V, así que con ella no basta para descartar el diodo. Lo que lo descarta es el montaje: un amperímetro digital mide la corriente con una resistencia interna (el *shunt*) más el fusible y los cables, y en la escala de miliamperios esa **caída del amperímetro** (*burden voltage*) son fácilmente décimas de voltio a fondo de escala. Midiendo la tensión en el diodo **y** el amperímetro, el compañero sumó esa caída a la del diodo.

La comprobación: mide la tensión directamente en las patas del diodo con el amperímetro todavía en serie. Si a 20 mA lee unos 0,76 V, el diodo está bien. Por eso el trazador de este proyecto mide la corriente como tensión en una resistencia conocida y la tensión, siempre, en las patas del componente.

Hay otro efecto que dobla la curva, y en sentido contrario: el **calentamiento**. A 20 mA y 0,77 V, el diodo disipa 15 mW; si se calienta unos grados mientras esperas, su tensión baja unos 2 mV por grado y la curva se dobla hacia arriba (más corriente a igual tensión). Si al dejar el cursor quieto la lectura de V_a baja poco a poco, es eso: apunta la primera lectura estable.
</details>

## Para ir más allá

- **Automatízalo con el ATmega328P** del libro 2: una salida PWM filtrada (capítulo 17 de *Electrónica digital*) como fuente variable a través de un seguidor con operacional (capítulo 15), y dos canales del ADC midiendo V_Rm y V_a. Con 10 bits y 5 V de referencia, la resolución es de 4,9 mV: peor que el polímetro, y el sobremuestreo del capítulo 24 lo mejora.
- **Ajusta también R_S** con todos los puntos a la vez: ya no es una recta, así que prueba un barrido de R_S y, para cada valor, ajusta la recta con V − I·R_S en lugar de V; quédate con la R_S que da la menor suma de residuos al cuadrado.
- **Mide el diodo a dos temperaturas** (en la nevera, dentro de una bolsa, y a temperatura ambiente) y saca el coeficiente de temperatura a corriente constante. Compáralo con el del capítulo 2.
- **Traza las curvas de salida del 2N3904** (I_C frente a V_CE con I_B fija) cambiando la resistencia de colector por un segundo potenciómetro, y saca la tensión de Early de la pendiente (capítulo 5).

## Solución

<details class="ej" markdown="1">
<summary>El ajuste completo y la comparación con ngspice</summary>

Los «datos medidos» son los del modelo del libro redondeados al milivoltio, como los leería un polímetro de 3½ dígitos en la escala de 2 V:

```python
import math

VT = 0.025865
MEDIDAS = [  # (corriente en A, tensión en V)
    (10e-6, 0.409), (30e-6, 0.458), (100e-6, 0.513), (300e-6, 0.563),
    (1e-3, 0.618), (3e-3, 0.669), (10e-3, 0.727), (20e-3, 0.765),
]

def recta(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sxy / sxx
    return my - b * mx, b

def ajustar(medidas):
    a, b = recta([v for _, v in medidas], [math.log(i) for i, _ in medidas])
    return math.exp(a), 1 / (b * VT)

def residuos(medidas, i_s, n):
    return [round((v - n * VT * math.log(i / i_s)) * 1000, 1) for i, v in medidas]

i_s, n = ajustar(MEDIDAS[:6])
print(f"{i_s:.2e} {n:.3f}")  # => 1.29e-09 1.763
print(residuos(MEDIDAS, i_s, n))  # => [0.7, -0.4, -0.3, -0.4, -0.3, 0.6, 3.7, 10.1]
r_s = (MEDIDAS[-1][1] - n * VT * math.log(MEDIDAS[-1][0] / i_s)) / MEDIDAS[-1][0]
print(round(r_s, 2))  # => 0.51
i_s2, n2 = ajustar(MEDIDAS)
print(f"{i_s2:.2e} {n2:.3f}")  # => 1.61e-09 1.799
```

Detalles que merece la pena mirar:

- **Hasta 3 mA**, los residuos son menores de 1 mV: el redondeo del polímetro. La exponencial describe el diodo con dos parámetros en más de dos décadas.
- **A 10 y 20 mA**, el residuo crece en proporción a la corriente (3,7 y 10,1 mV): es la R_S. Dividiendo, 0,51 Ω, cerca de los 0,6 del modelo (la diferencia sale de que el ajuste ya ha absorbido una parte de R_S en N).
- **Si ajustas con todos los puntos**, la R_S contamina la recta: N sube a 1,80 e I_S a 1,6 nA. Un ajuste no te avisa de que está mezclando dos fenómenos; los residuos, sí. Míralos siempre.
- **I_S sale un 7 % por encima del modelo** con solo redondear al milivoltio: es la sensibilidad de la ordenada en el origen de la pista de la etapa 5.

Y la comparación en ngspice del modelo ajustado (`DAJ`) con el del libro:

```spice
Diodo ajustado frente al modelo del libro
.include modelos.lib
.model DAJ D(IS=1.29n N=1.763 RS=0.51)
I1 0 a 1m
D1 a 0 D1N4148
I2 0 b 1m
D2 b 0 DAJ
.control
op
let dif1 = (v(b) - v(a))*1000
print dif1  $ => 1,2 ±0,3
alter I1 dc=20m
alter I2 dc=20m
op
let dif20 = (v(b) - v(a))*1000
print dif20  $ => 0,5 ±0,3
.endc
.end
```

1,2 mV de diferencia a 1 mA y 0,5 mV a 20 mA: el modelo que has sacado de tus «medidas» y el del libro son, a efectos prácticos, el mismo diodo, aunque sus parámetros no coincidan. Con un 1N4148 real, la diferencia con el del libro será de decenas de milivoltios (el margen de la tabla), y tu modelo será mejor que el del libro **para tu ejemplar**.

Para el 2N3904, el mismo ajuste sobre ln I_C frente a V_BE da I_S y un N cercano a 1, porque la corriente de colector es difusión pura; el de ln I_B, un N algo mayor a baja corriente (la recombinación que modelan ISE y NE, capítulo 5). Con los valores del modelo de la tabla (0,535 V a 10 µA y 0,655 V a 1 mA), la pendiente es de 60 mV por década:

```python
import math

VT = 0.025865
b = (math.log(1e-3) - math.log(10e-6)) / (0.655 - 0.535)
print(round(1 / (b * VT), 3))  # => 1.007
print(f"{math.exp(math.log(1e-3) - b * 0.655):.1e}")  # => 1.2e-14
```

N = 1,007 e I_S = 12 fA frente a los 10 fA del modelo: la diferencia es otra vez el redondeo de la tabla a 1 mV.
</details>
