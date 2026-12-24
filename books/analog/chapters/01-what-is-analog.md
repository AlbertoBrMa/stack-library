# Qué es la electrónica analógica

En *Electrónica digital y microcontroladores* decidiste que solo importaban dos valores, alto y bajo, y gracias a eso una señal podía atravesar mil puertas sin degradarse. Pero el mundo no habla en unos y ceros. La voz que llega al micrófono del portátil es una presión que sube y baja; la galga de una báscula de cocina cambia su resistencia unas milésimas; un auricular necesita una corriente que siga la música punto a punto. Entre el mundo y el ADC, y entre el DAC y el altavoz, siempre hay una etapa **analógica**: si recorta, mete ruido o se deja cargar, ningún firmware lo arregla después.

Este libro trata de esas etapas: cómo funcionan por dentro, cómo se diseñan y cómo se reparan. Este capítulo pone el vocabulario (ganancia, linealidad, ruido, impedancias), presenta los **modelos** de componentes del libro y, en la mesa, mide cuánto carga el circuito tu propio osciloscopio.

## Por qué sigue haciendo falta lo analógico

Sigue tu voz en una videollamada. La cápsula del micrófono entrega unos milivoltios; un **preamplificador** los multiplica por cientos sin añadir demasiado soplido y un **filtro** quita lo que está por encima de la mitad de la frecuencia de muestreo (el *aliasing* del capítulo 16 de *Electrónica digital*). Al otro lado, el DAC de los auriculares no puede mover 32 Ω de bobina: hace falta una **etapa de salida** que entregue corriente.

Lo mismo pasa con un sensor en un proyecto con Arduino. El ADC del ATmega328P quiere entre 0 y 5 V, de una fuente de 10 kΩ o menos; un termopar da decenas de microvoltios por grado, una célula de carga un par de milivoltios a plena escala, un fotodiodo nanoamperios. Por eso hay placas de sensor baratas que miden mal: el problema casi nunca está en el código, sino en una etapa analógica escasa.

La división del trabajo es clara: **lo digital recupera la señal, lo analógico la cuida**. Lo que la etapa analógica estropea (ruido, distorsión, un error de ganancia) entra en el ADC como si fuera información.

## La señal y la ganancia

Una **señal** es una tensión o corriente cuyo valor lleva información. Suele tener un nivel de continua (el **punto de trabajo** de la parte II) y una variación pequeña encima, que es lo que interesa.

La **ganancia** de una etapa es cuánto multiplica la señal: salida entre entrada. Como en el Bode del capítulo 23 de *Circuitos*, se da en veces o en **decibelios**. Para tensiones, `G_dB = 20·log10(Vsal/Vent)`; para potencias, `10·log10(Psal/Pent)`, porque la potencia va con el cuadrado de la tensión. La ventaja de los decibelios es que las ganancias de etapas en cadena **se suman**:

```python
import math

def db(veces):
    """Ganancia de tensión en decibelios."""
    return 20 * math.log10(veces)

print(round(db(1000), 1))  # => 60.0
print(round(db(0.5), 2))  # => -6.02
# Un micrófono de 5 mV que tiene que llegar a 2 V: dos etapas, de 20 y de 20 veces
print(round(2 / 5e-3))  # => 400
print(round(db(20) + db(20), 1), round(db(400), 1))  # => 52.0 52.0
```

Retén: ×10 son 20 dB, ×2 son 6 dB, la mitad −6 dB. Menos de 1 vez es negativo en dB: el divisor o el filtro **atenúan**.

## Linealidad y distorsión

Una etapa es **lineal** si su salida es la entrada multiplicada por una constante: una senoide sale senoide. Ninguna lo es del todo: los transistores son exponenciales (capítulos 2 y 5) y la salida no pasa de la alimentación. Se consigue que la curva sea **casi** una recta donde trabaja la señal.

Cuando la curva se dobla, una senoide de frecuencia f sale deformada, y una onda deformada que se repite es una suma de senoides de f, 2f, 3f… (la serie de Fourier): los **armónicos**. La **distorsión armónica total** (THD) es la amplitud de todos los armónicos juntos, sumados en cuadratura, comparada con la fundamental.

Pasa una senoide por una curva que se satura suavemente, `tanh`, y calcula los armónicos con una transformada discreta de Fourier escrita a mano:

```python
import cmath


def armonicos(curva, amplitud, n=64, hasta=5):
    """Amplitud de los armónicos 1..hasta de curva(amplitud·sen(ωt))."""
    muestras = [curva(amplitud * math.sin(2 * math.pi * k / n)) for k in range(n)]
    resultado = []
    for h in range(1, hasta + 1):
        suma = sum(m * cmath.exp(-2j * math.pi * h * k / n) for k, m in enumerate(muestras))
        resultado.append(2 * abs(suma) / n)
    return resultado


def thd(curva, amplitud):
    a = armonicos(curva, amplitud)
    return math.sqrt(sum(x * x for x in a[1:])) / a[0]


for amplitud in (0.1, 0.5, 2.0):
    print(amplitud, f"{100 * thd(math.tanh, amplitud):.2f} %")
print([round(x, 4) for x in armonicos(math.tanh, 0.5)])  # => [0.4711, 0.0, 0.0092, 0.0, 0.0002]
```

```text
0.1 0.08 %
0.5 1.96 %
2.0 17.32 %
```

Dos lecciones que vas a usar todo el libro. La distorsión **crece con la amplitud**: con señal pequeña, cualquier curva suave parece una recta (de ahí el «modelo de pequeña señal» del capítulo 9). Y la forma de la curva decide qué armónicos salen: `tanh` es simétrica y solo da impares (3f, 5f); una curva asimétrica, como la exponencial de un transistor, da también pares. La realimentación negativa (capítulo 15) la reduce sin pedir componentes perfectos.

## Ruido y relación señal/ruido

Sin señal, la salida de un amplificador nunca está quieta: los electrones de una resistencia se agitan con la temperatura y la corriente son cargas discretas que llegan a destiempo. Es el **ruido**, y no se elimina, solo se hace pequeño frente a la señal (capítulo 23). No lo confundas con las **interferencias**, como el zumbido de 50 Hz, que vienen de fuera (el libro previsto *Diseño de placas*).

La medida es la **relación señal/ruido** (SNR): `20·log10(Vseñal/Vruido)`, en valores eficaces. El ruido de la primera etapa se amplifica en todas las siguientes; por eso es la que se diseña con más cuidado:

```python
def snr_db(v_senal, v_ruido):
    return 20 * math.log10(v_senal / v_ruido)

print(round(snr_db(5e-3, 5e-6), 1))  # => 60.0
# Si la segunda etapa añade 5 µV en su entrada, cuando la señal ya vale 100 mV, apenas importa:
ruido_total = math.sqrt((5e-6 * 20) ** 2 + 5e-6 ** 2) / 20    # referido a la entrada
print(round(snr_db(5e-3, ruido_total), 2))  # => 59.99
# El límite del ADC de 10 bits ideal, por cuantificación, con una senoide a plena escala:
print(round(6.02 * 10 + 1.76, 1))  # => 62.0
```

Fuentes independientes se suman **en cuadratura**: una diez veces menor que otra casi no cuenta. Y la última línea es un techo: un ADC de 10 bits ideal no da más de unos 62 dB; una etapa de 40 dB delante tira bits a la basura.

## Qué es un modelo y por qué el libro escribe los suyos

ngspice no sabe qué es un 1N4148. Sabe resolver ecuaciones de un **diodo genérico**, con una lista de parámetros: la corriente de saturación, el factor de idealidad, la resistencia serie, las capacidades… Un **modelo** es esa lista con números concretos, elegidos para que el diodo simulado se parezca al real. «Se parezca»: un modelo siempre deja cosas fuera (el ruido, el envejecimiento, la dispersión entre ejemplares), y saber qué deja fuera es tan importante como saber qué incluye.

Los fabricantes publican modelos, pero suelen llevar licencias que no permiten redistribuirlos, y se usan como cajas negras. Este libro hace lo contrario: escribe **sus propios modelos**, aproximados, ajustados a valores típicos de las hojas de datos, y explica cada parámetro. El del diodo se construye en el capítulo 2, el del bipolar en el 5, el del MOSFET en el 6 y el del amplificador operacional en el 17. Están todos en la biblioteca `modelos.lib`, que cada capítulo escribe en su primer bloque ```` ```spice ```` (este es; no hace falta que lo leas ahora) y que los circuitos cargan con `.include modelos.lib`:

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
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=2m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

Contiene:

| Modelo | Qué imita |
|---|---|
| `D1N4148`, `DZ5V1`, `DLEDR` | diodo de señal, zener de 5,1 V, LED rojo |
| `Q2N3904`, `Q2N3906` | bipolares NPN y PNP de señal |
| `MBS170` | MOSFET de canal N pequeño (BS170, 2N7000) |
| `OPAMP`, `LM358`, `MCP6002` | operacional genérico y dos reales, con sus límites |

Una primera comprobación: la tensión del diodo a 1 mA y la del LED a 10 mA, con fuentes de corriente (`I1 0 a 1m` empuja 1 mA del nodo 0 al nodo `a`, a través de la fuente):

```spice
Primera prueba de la biblioteca
.include modelos.lib
I1 0 a 1m
D1 a 0 D1N4148
I2 0 b 10m
D2 b 0 DLEDR
.control
op
print v(a)  $ => 0,618 V
print v(b)  $ => 2,00 V
.endc
.end
```

Los «0,6 V» del diodo y los «2 V» del LED rojo del capítulo 25 de *Circuitos*, ahora saliendo de un modelo que vas a entender parámetro a parámetro.

## Impedancia de entrada y de salida

Vista desde su entrada, toda etapa es una carga: su **impedancia de entrada**. Vista desde su salida, es un equivalente de Thévenin (capítulo 10 de *Circuitos*) con su **impedancia de salida**. Al encadenar dos etapas, las dos forman un **divisor de tensión** y parte de la señal se pierde: el **efecto de carga**.

![Esquema eléctrico del efecto de carga. A la izquierda, en un recuadro discontinuo rotulado «etapa 1 (Thévenin)», una fuente de tensión Vs con su positivo en el nudo s y su negativo a masa, y la resistencia Rs entre s y el terminal de salida a. A la derecha, en otro recuadro rotulado «etapa 2», la resistencia de entrada Rin, conectada entre a y la línea de 0 V. Rs y Rin forman un divisor de tensión.](figures/01-loading-effect.svg "El Thévenin de una etapa cargado por la entrada de la siguiente")

Con una fuente de 1 V y 10 kΩ de salida (un divisor con una NTC, por ejemplo) y dos etapas posibles, una de 10 kΩ de entrada y otra de 1 MΩ:

```spice
Efecto de carga: la misma fuente con dos entradas distintas
Vs s 0 1
Rs s a 10k
Rin a 0 10k
Vs2 s2 0 1
Rs2 s2 b 10k
Rin2 b 0 1meg
.control
op
print v(a)  $ => 0,5 V
print v(b)  $ => 0,990 V
.endc
.end
```

Con 10 kΩ de entrada se pierde la mitad de la señal (−6 dB); con 1 MΩ, solo un 1 %. La regla práctica: **la entrada de una etapa debe ser al menos diez veces mayor que la salida de la anterior** (y entonces se pierde menos de un 10 %). Por eso existen los seguidores, que no amplifican pero cambian impedancias (capítulos 10 y 15), y por eso unos auriculares de 32 Ω en una salida de 100 Ω suenan flojos sin que falte ganancia.

Con condensadores en juego, la impedancia cambia con la frecuencia y el efecto de carga también: es lo que vas a medir en la mesa.

## El mapa del libro y cómo se trabaja

Este es el tercer libro de la serie de electrónica. La parte I (capítulos 1–7) abre los semiconductores: la unión PN, los circuitos con diodos, el zener y las referencias, el bipolar y el MOSFET. La II (8–14) amplifica con transistores, hasta un amplificador de auriculares discreto. La III (15–21) está dedicada al amplificador operacional: realimentación, circuitos, el operacional real, estabilidad, comparadores y osciladores. La IV (22–25) trata filtros activos, ruido y la frontera con el ADC, y la V (26–28) las etapas de sensor, hasta una báscula completa con el ATmega328P. Los reguladores, motores y la disipación a fondo quedan para el libro previsto *Electrónica de potencia*; las masas, el desacoplo y la compatibilidad electromagnética, para *Diseño de placas*; Laplace y el PID, para *Señales y control*.

Cada circuito pasa por cuatro fases, en este orden:

1. **Cálculo a mano**, en Python cuando hay números. Es lo que te permite revisar un esquema en dos minutos y ver que el que te propone una IA tiene un operacional sin alimentación negativa con la entrada a 0 V, o una polarización que depende de β.
2. **Simulación** en ngspice con los modelos del libro, que confirma el cálculo y ve lo que el cálculo simplifica.
3. **La mesa**: montar, medir y comparar. Ningún valor de este libro se ha medido: están calculados o simulados, y cada práctica dice cuánto puede apartarse tu medida.
4. **La avería**: un síntoma con sus medidas, para razonar de la medida a la causa.

El material, además del multímetro, el osciloscopio y el generador de *Circuitos* (capítulo 20): resistencias E12/E24 (5 % y algunas del 1 %), potenciómetros, condensadores cerámicos y electrolíticos; diodos 1N4148, zener de 5,1 V y LED rojos; transistores 2N3904, 2N3906 y BS170 (o 2N7000); operacionales LM358 y MCP6002, un TL431 y un NE555 (opcionales); NTC de 10 kΩ, LDR, fotodiodo, una célula de carga de báscula de cocina, unos auriculares y la placa con el ATmega328P del libro anterior. Alimentación con pilas de 9 V (dos en serie con toma central dan ±9 V), USB o una fuente de laboratorio de baja tensión: **nada de este libro usa la red de 230 V**.

!!! nota "El MCP6002 y los 6 V"
    El MCP6002 es el operacional por defecto del libro, a 5 V. Su hoja de datos (Microchip, MCP6001/1R/1U/2/4, documento DS20001733L) le da un rango de alimentación de 1,8 a 6,0 V, y 7,0 V entre VDD y VSS destruyen el chip (valores máximos absolutos): nunca lo pongas entre ±9 V, que son 18 V.

## En la mesa

Vas a medir la impedancia de entrada del multímetro y del osciloscopio, con el mismo truco: poner una resistencia conocida **en serie** y ver cuánto baja la lectura. Si la lectura baja a la mitad, la entrada vale lo mismo que la resistencia; en general, despejando el divisor, `Rin = Rs · V2 / (V1 − V2)`.

**Multímetro.** Mide la tensión de una pila de 9 V directamente (V1) y luego a través de una resistencia de 10 MΩ en serie con la punta roja (V2). Si tu multímetro tiene 10 MΩ de entrada, como la mayoría de los digitales en continua (capítulo 5 de *Circuitos*), V2 será la mitad de V1; con 11 MΩ, algo más:

```python
def r_entrada(rs, v1, v2):
    return rs * v2 / (v1 - v2)

print(round(9.2 * 11e6 / (11e6 + 10e6), 2))  # => 4.82
print(round(r_entrada(10e6, 9.2, 4.6) / 1e6, 2))  # => 10.0
```

Con la resistencia al 5 %, el resultado lleva su ±5 %.

**Osciloscopio.** Con la sonda en ×1, pon el generador a 1 Vpp (pon su ajuste de carga en *High Z*: capítulo 20 de *Circuitos*), primero a 100 Hz, con 1 MΩ en serie con la punta. Deberías ver la mitad: 1 MΩ de entrada. Sube la frecuencia: hacia unos kilohercios la amplitud empieza a caer, porque la capacidad de la entrada más la del cable de la sonda (unos 20 pF de entrada y del orden de 100 pF por metro de coaxial: 120 pF en la simulación) se lleva la señal a masa. Con ×10, el instrumento presenta 10 MΩ en paralelo con una décima parte de esa capacidad:

```spice
Osciloscopio a traves de 1 Mohm: sonda x1 y sonda x10 compensada
Vg g 0 dc 0 ac 1
Rser g x 1meg
Rin x 0 1meg
Cin x 0 120p
Rser2 g y 1meg
Rp y z 9meg
Cp y z 13.333p
Rin2 z 0 1meg
Cin2 z 0 120p
.control
ac dec 50 10 1meg
meas ac a100 find vm(x) at=100
meas ac a1k find vm(x) at=1k
meas ac a10k find vm(x) at=10k
meas ac b100 find vm(y) at=100
meas ac b10k find vm(y) at=10k
print a100  $ => 0,500
print a1k  $ => 0,468
print a10k  $ => 0,128
print b100  $ => 0,909
print b10k  $ => 0,750
.endc
.end
```

Los nodos `x` e `y` son la punta de la sonda (con ×10 bien configurada, el osciloscopio te enseña el valor de la punta). La frecuencia a la que la lectura con ×1 cae al 70 % de la de 100 Hz da la capacidad de tu montaje: `C = 1 / (2π · f · 0,5 MΩ)`; en la simulación, unos 2,7 kHz para 120 pF. Tu sonda tendrá otra capacidad: el ejercicio es medirla.

## Avería

Montas la entrada de un pedal de guitarra: un divisor de dos resistencias de 1 MΩ (es lo que se usa para no cargar la pastilla) al que llega, a través de un condensador grande, una senoide de 2 Vpp y 10 kHz del generador. Esperas 1 Vpp en el punto medio. Con la sonda en ×1 ves unos 0,25 Vpp, y la onda está desfasada respecto a la del generador. Cambias la sonda a ×10 y ves 0,9 Vpp.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El circuito está bien: lo que cambia es el instrumento. El punto medio del divisor tiene 1 MΩ ∥ 1 MΩ = 500 kΩ de impedancia de salida.

Con ×1, el osciloscopio pone 1 MΩ en paralelo con unos 120 pF. A 10 kHz, ese condensador tiene una reactancia de `1/(2π·10⁴·120·10⁻¹²) ≈ 133 kΩ`, menos que los 500 kΩ del nodo: la sonda se come la mayor parte de la señal y además la desfasa, como un filtro paso bajo RC (capítulo 23 de *Circuitos*). Con ×10, 10 MΩ y unos 12 pF molestan mucho menos. Simulado:

```spice
Divisor de 1 Mohm medido con sonda x1 y x10
Vg g 0 dc 0 ac 1
R1 g x 1meg
R2 x 0 1meg
Rin x 0 1meg
Cin x 0 120p
R3 g y 1meg
R4 y 0 1meg
Rin2 y 0 10meg
Cin2 y 0 12p
.control
ac lin 1 10k 10k
print vm(x)  $ => 0,123
print vm(y)  $ => 0,448
.endc
.end
```

Por cada voltio del generador, la sonda ×1 lee 0,123 (0,25 Vpp con 2 Vpp) y la ×10, 0,448 (0,9 Vpp): incluso la ×10 se queda un 10 % corta. El multímetro, con un ancho de banda en alterna que en muchos modelos no llega a 10 kHz, tampoco sirve.

Las curas: ×10 siempre en nodos de impedancia alta, desconfiar de una lectura que cambia al cambiar de sonda y, para medir de verdad, un **seguidor** (capítulos 10 y 15) entre el nodo y el instrumento. Un instrumento es una carga más.
</details>

## Resumen

- Todo sensor, micrófono, altavoz y ADC tiene una etapa analógica delante o detrás; lo que estropea, el firmware lo recibe como información.
- La ganancia se da en veces o en dB (`20·log10` para tensiones); en dB, las etapas en cadena se suman: ×10 son 20 dB, ×2 son 6 dB.
- Una etapa no lineal genera armónicos; la distorsión crece con la amplitud. Curvas simétricas dan armónicos impares; asimétricas, también pares.
- El ruido no se elimina: se compara con la señal (SNR en dB). Fuentes independientes se suman en cuadratura y manda la primera etapa.
- Salida de una etapa y entrada de la siguiente forman un divisor: entrada al menos diez veces mayor que la salida anterior. Con condensadores, el efecto de carga depende de la frecuencia.
- Un modelo es una lista de parámetros para las ecuaciones de un componente genérico. El libro usa sus propios modelos (`modelos.lib`), explicados en los capítulos 2, 5, 6 y 17.
- Cada circuito se calcula a mano, se simula, se monta y se avería, en ese orden. Ningún valor del libro está medido.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un preamplificador tiene 34 dB de ganancia y el filtro que le sigue atenúa 3 dB en la banda de paso. ¿Qué ganancia total tienen, en dB y en veces? ¿Cuánto sale con 10 mV a la entrada?</summary>

En decibelios se suman: 34 − 3 = 31 dB. En veces, `10^(31/20) ≈ 35,5`. Con 10 mV salen unos 355 mV.

Por separado: 34 dB son 50,1 veces y −3 dB, 0,708; su producto, 35,5. En dB el Bode de una cadena es la suma de los Bode de sus etapas.
</details>

<details class="ej" markdown="1">
<summary>2. Un sensor de humedad da su señal a través de 47 kΩ. Lo conectas al ADC del ATmega328P, cuya hoja de datos recomienda una fuente de 10 kΩ o menos, y a la entrada de un módulo amplificador que presenta 100 kΩ. ¿Qué porcentaje de señal pierdes en el módulo? ¿Qué impedancia de entrada haría falta para perder menos del 1 %?</summary>

El divisor es `100/(47 + 100) = 0,680`: se pierde un 32 %. Para perder menos del 1 %, `Rin/(47k + Rin) > 0,99`, es decir, `Rin > 99 · 47 kΩ ≈ 4,7 MΩ`. Lo limpio es un **seguidor** con operacional: megaohmios de entrada y pocos ohmios de salida, que además cumple lo que pide el ADC (capítulo 24).
</details>

<details class="ej" markdown="1">
<summary>3. En un esquema que te propone una IA para un amplificador de micrófono, la primera etapa tiene una ganancia de 2 y la segunda de 200. Ambas añaden el mismo ruido, 2 µV eficaces referidos a su propia entrada. ¿Qué ganarías dándoles la vuelta (primero ×200, luego ×2)?</summary>

Refiere todo a la entrada. Con ×2 primero, el ruido de la segunda etapa (2 µV en su entrada) equivale a `2/2 = 1 µV` en la entrada del conjunto: total `√(2² + 1²) ≈ 2,24 µV`. Con ×200 primero, equivale a `2/200 = 0,01 µV`: total `√(2² + 0,01²) ≈ 2,00 µV`. Un 11 % menos de ruido, unos 0,97 dB más de SNR.

La regla: **la ganancia, cuanto antes mejor**. El límite es no recortar: ×200 a una señal de 50 mV se sale de la alimentación.
</details>
