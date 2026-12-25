# Las tres configuraciones

El amplificador del capítulo 9 multiplica la señal por 80 con su carga de 10 kΩ. Conéctale una carga de 1 kΩ y la ganancia cae a 21; unos auriculares de 32 Ω y no queda casi nada. No es una avería: es su **impedancia de salida**, unos 4,5 kΩ, que forma un divisor con la carga. El emisor común amplifica tensión, pero no es capaz de entregarla a una carga baja.

Un transistor tiene tres patillas, y con una conectada a masa para la señal (la «común»), la entrada en otra y la salida en la tercera, salen tres amplificadores distintos: **emisor común**, **colector común** y **base común**. Cada uno tiene su ganancia y sus impedancias, y casi todo amplificador real es una cadena de ellos. Al terminar sabrás calcularlos, medir la impedancia de entrada y de salida de cualquier etapa, y por qué un seguidor detrás del amplificador de referencia arregla el problema de la carga de 1 kΩ pero no el de los auriculares.

## La impedancia de salida del emisor común

Los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17:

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

Vuelve al híbrido-π del capítulo 9 y mira el colector desde la carga, con la entrada quieta: la fuente g_m·v_be no da nada (v_be = 0) y lo que queda es RC en paralelo con r_o. Esa es la **impedancia de salida**: 4,7 kΩ ‖ 152 kΩ ≈ 4,56 kΩ. Para la carga, el amplificador es un generador de Thévenin (capítulo 10 de *Circuitos*) con una tensión de 119 veces la entrada y 4,56 kΩ en serie. Con 10 kΩ queda en 82; con 1 kΩ, 119 · 1/(1 + 4,56) ≈ 21.

Puedes bajar RC, pero la ganancia baja con ella (A_v = −g_m·RC) y el punto de trabajo se mueve. El emisor común no sabe ser a la vez de mucha ganancia y de salida baja. Hace falta otra etapa.

## Medir impedancias de entrada y de salida

En la mesa no tienes un óhmetro para «impedancias de señal»: se miden con amplitudes y el divisor de tensión.

- **Entrada**: mide la salida con el generador conectado directamente y luego con una resistencia R_s en serie. Si la salida cae a una fracción r, la entrada forma un divisor con R_s: Z_in = R_s · r/(1 − r). Si eliges R_s parecida a Z_in, la salida cae a la mitad y la medida es la más precisa.
- **Salida**: mide la salida en vacío, V_0, y con una carga R_L, V_L. Z_out = R_L · (V_0/V_L − 1).

Las dos son válidas mientras el amplificador trabaje en pequeña señal (sin recortar) y a una frecuencia donde los condensadores sean cortocircuitos. En ngspice, el mismo procedimiento sobre el amplificador de referencia; los resultados de cada `ac` se guardan en el plot `const` para poder compararlos después:

```spice
Medir Z de entrada y de salida del emisor común
.include modelos.lib
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RC vcc c 4.7k
RE e 0 1k
CE e 0 100u
Q1 c b e Q2N3904
Vin g 0 dc 0 ac 1
Rs g in 1m
Cin in b 10u
Cout c out 10u
RL out 0 1k
.control
op
ac lin 1 1k 1k
let const.a1 = mag(v(out))
alter Rs = 4.7k
ac lin 1 1k 1k
let r = mag(v(out))/const.a1
let zin = 4700*r/(1 - r)
print zin  $ => 4,38 kOhm
alter Rs = 1m
alter RL = 1meg
ac lin 1 1k 1k
let zout = 1000*(mag(v(out))/const.a1 - 1)
print const.a1  $ => 21,5
print zout  $ => 4,53 kOhm
.endc
.end
```

Z_in ≈ 4,38 kΩ, la misma que el capítulo 9 sacó directamente de la corriente de la fuente, y Z_out ≈ 4,53 kΩ. Con 1 kΩ de carga, la ganancia es de 21,5.

## Colector común: el seguidor

Ahora la entrada va a la base, la salida sale del **emisor** y el colector va directo a la alimentación (masa para la señal). Es el **colector común**, más conocido como **seguidor de emisor**: el emisor sigue a la base a una V_BE por debajo.

![Esquema eléctrico del seguidor de emisor. La entrada, el colector c de Q1, va directa a la base del transistor Q2, un 2N3904, cuyo colector va a +9 V (vcc). Del emisor (nudo s) baja la resistencia RE2 de 2,2 kΩ a masa, y en serie sale el electrolítico Cout de 220 µF, con el positivo hacia s, hasta el terminal out; entre out y masa está la carga RL.](figures/10-emitter-follower.svg "Seguidor de emisor: Q2 con RE2 a masa y la carga acoplada con Cout")

Sus tres propiedades salen del híbrido-π con una resistencia R = RE2‖RL en el emisor (la misma cuenta del emisor sin desacoplar del capítulo 9):

- **Ganancia**: A_v = R/(1/g_m + R), un poco menos de 1 y sin invertir. El emisor copia la base.
- **Impedancia de entrada**: (β + 1)·(1/g_m + R). La carga del emisor se ve desde la base multiplicada por β + 1, porque la base solo aporta una parte de cada β + 1 de la corriente.
- **Impedancia de salida**: 1/g_m + R_fuente/(β + 1). Lo que tiene delante (aquí, RC del emisor común) se ve desde el emisor **dividido** por β + 1.

Es un transformador de impedancias: no gana tensión, pero gana corriente, unas β veces. Lo vas a poner detrás del amplificador de referencia, acoplado en continua: la base de Q2 va directa al colector de Q1 (a 5,7 V), así que el emisor queda a unos 5,0 V y, con RE2 = 2,2 kΩ, por Q2 circulan unos 2,3 mA. El condensador de salida es de 220 µF porque ahora la carga puede ser de decenas de ohmios: con 10 µF y 32 Ω, el polo del condensador estaría en 1/(2π·64 Ω·10 µF) ≈ 250 Hz. A mano:

```python
import math

VT = 1.380649e-23 * 300.15 / 1.602176634e-19
def par(*rs):
    return 1 / sum(1 / r for r in rs)

beta, IC2, RC, RE2 = 230, 2.28e-3, 4.7e3, 2.2e3
re2 = VT / IC2
R = par(RE2, 1e3)
print(round(re2, 1), round(R / (re2 + R), 3))  # => 11.3 0.984
print(round((beta + 1) * (re2 + R) / 1e3))  # => 161
print(round(re2 + RC / (beta + 1), 1))  # => 31.7
```

Con 1 kΩ de carga: ganancia 0,984, impedancia de entrada de 161 kΩ (frente a los 4,56 kΩ que la cargan, casi nada) e impedancia de salida de 31,7 Ω, ciento cuarenta veces menos que la del emisor común. Fíjate en el segundo término de Z_out: 4,7 kΩ/231 ≈ 20 Ω, más que los 11 Ω de 1/g_m. La impedancia de salida de un seguidor depende de lo que lo alimenta.

## Encadenar etapas

Ahora el amplificador de referencia con el seguidor detrás, medido como en la mesa: con 1 kΩ, en vacío y con 32 Ω.

```spice
Amplificador de referencia con un seguidor detrás
.include modelos.lib
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RC vcc c 4.7k
RE e 0 1k
CE e 0 100u
Q1 c b e Q2N3904
Cin in b 10u
Vin in 0 dc 0 ac 1
Q2 vcc c s Q2N3904
RE2 s 0 2.2k
Cout s out 220u
RL out 0 1k
.control
op
print v(c)  $ => 5,71 V
print v(s)  $ => 5,03 V
print @q2[ic]  $ => 2,28 mA
ac lin 1 1k 1k
let a1k = mag(v(out))
print a1k  $ => 114
alter RL = 1meg
ac lin 1 1k 1k
let const.a0 = mag(v(out))
alter RL = 32
ac lin 1 1k 1k
let a32 = mag(v(out))
let zout = 32*(const.a0/a32 - 1)
print const.a0  $ => 118
print a32  $ => 60,0
print zout  $ => 31,0 Ohm
.endc
.end
```

Con 1 kΩ, la ganancia pasa de 21,5 a 114: el seguidor ha hecho su trabajo. La corriente de base de Q2 (unos 10 µA) baja el colector de Q1 apenas 47 mV, de 5,76 a 5,71 V.

Pero con 32 Ω la ganancia es de 60, la mitad de la de vacío. Z_out = 31 Ω es igual a la carga: divisor a la mitad. Y hay un límite peor, el de corriente: en el semiciclo negativo, quien tira de la carga hacia abajo es RE2, no el transistor, y lo más que puede bajar el emisor respecto a su reposo es I_E·(RE2‖RL) ≈ 2,3 mA · 31,5 Ω ≈ 72 mV. Por encima de unos 70 mV de pico sobre los auriculares, la salida se recorta por abajo. Un seguidor en clase A con 2,3 mA de reposo no mueve unos auriculares; para eso están las etapas de salida del capítulo 13.

La regla de las cadenas: **cada etapa debe tener una impedancia de entrada mucho mayor que la de salida de la anterior** (diez veces o más), y entonces las ganancias se multiplican casi sin pérdidas. Es la misma lógica del efecto de carga del capítulo 1, aplicada etapa a etapa.

## Base común

La tercera: la base a masa para la señal (con un condensador de 10 µF del divisor a masa), la entrada por el emisor y la salida por el colector. Con la polarización del amplificador de referencia y sin CE:

![Esquema eléctrico del amplificador en base común, dibujado con el transistor Q1 (2N3904) de lado: el emisor a la izquierda, el colector a la derecha y la base abajo. Desde el terminal vin, el electrolítico Cin de 100 µF (positivo hacia el emisor) llega al emisor (e), y de e baja RE de 1 kΩ a masa. La base (b) va a masa por R2 de 10 kΩ y por el condensador CB de 10 µF, y a +9 V por R1 de 56 kΩ. El colector (c) va a +9 V por RC de 4,7 kΩ y, por el electrolítico Cout de 10 µF (positivo hacia c), al terminal out, con la carga RL de 10 kΩ a masa.](figures/10-common-base.svg "Base común: la señal entra por el emisor y CB fija la base en alterna")

La señal de entrada mueve el emisor con la base quieta, así que v_be = −v_in: la corriente de colector es la misma g_m·v_in de siempre y la ganancia vale **+g_m·(RC‖RL‖r_o)**, igual que el emisor común pero sin invertir. La diferencia está en la entrada: toda la corriente de emisor sale de la fuente, así que Z_in = RE ‖ 1/g_m ≈ 37 Ω. Por eso el condensador de entrada es de 100 µF: con 10 µF, sus 16 Ω a 1 kHz serían comparables a la entrada.

```spice
Base común con la polarización de referencia
.include modelos.lib
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
CB b 0 10u
RC vcc c 4.7k
RE e 0 1k
Q1 c b e Q2N3904
Cin in e 100u
Vin in 0 dc 0 ac 1
Cout c out 10u
RL out 0 10k
.control
op
ac lin 1 1k 1k
let av = mag(v(out))
let zin = mag(1/i(vin))
print av  $ => 82,3
print zin  $ => 37,2 Ohm
.endc
.end
```

¿Para qué sirve una entrada de 37 Ω? Para fuentes que dan **corriente**, como un fotodiodo, o de baja impedancia, como un cable de antena de 50 Ω. Y tiene una virtud que no se ve aquí: el colector y la entrada no comparten ninguna capacidad, así que no sufre el **efecto Miller**, que el capítulo 11 explicará como el principal límite de frecuencia del emisor común. Montada encima de un emisor común, forma el **cascodo**, la cura de ese capítulo.

## Con MOSFET: fuente común y drenador común

Las tres configuraciones existen igual con un MOSFET (capítulo 6): **fuente común**, **drenador común** (seguidor de fuente) y **puerta común**. Las fórmulas son las mismas cambiando la g_m y poniendo r_π infinita, porque la puerta no se lleva corriente. Eso es su gran ventaja: la impedancia de entrada la fija solo la red de polarización, y puede ser de megaohmios. El precio es una g_m mucho menor a la misma corriente. Con el modelo MBS170 (nivel 1, I_D = KP/2·(V_GS − V_T)²), g_m = √(2·KP·I_D):

```python
KP, ID = 0.07, 1e-3
gm_mos = math.sqrt(2 * KP * ID)
gm_bjt = ID / VT
print(round(gm_mos * 1000, 1), round(gm_bjt * 1000, 1))  # => 11.8 38.7
print(round(1 / gm_mos), round(1 / gm_bjt))  # => 85 26
RS = 1e3
print(round(gm_mos * RS / (1 + gm_mos * RS), 3))  # => 0.922
```

A 1 mA, el BS170 da un tercio de la g_m del bipolar: el seguidor de fuente tiene una salida de 85 Ω frente a 26 Ω y, con 1 kΩ en la fuente, una ganancia de 0,92 en vez de 0,97. Los transistores de efecto de campo se eligen donde importa la entrada sin corriente: la cápsula de un micrófono de electret, con una impedancia altísima, lleva dentro un JFET precisamente por eso.

## El Darlington

Si un seguidor divide por β, dos seguidores en cascada dividen por β²: el emisor del primero alimenta la base del segundo, y los dos colectores van juntos. Es el **Darlington**, que se comporta como un transistor de β ≈ β₁·β₂ (decenas de miles) con dos V_BE en serie (unos 1,2–1,4 V). Sirve para que una corriente de base de microamperios gobierne cientos de miliamperios, y es lo que hay en la salida del LM358 (capítulo 12). Su precio: dos V_BE de caída, una V_CE de saturación de más de 0,6 V y lentitud al cortar.

## En la mesa

Añade al amplificador de referencia el seguidor: un segundo 2N3904 con la base al colector de Q1, el colector a +9 V, RE2 = 2,2 kΩ del emisor a masa y un electrolítico de 220 µF (16 V o más; el positivo hacia el emisor, que está a 5 V) hacia la carga. Usa el atenuador 1:100 del capítulo 9 con el generador a 1 V pico a pico y 1 kHz.

Mide en continua V_C ≈ 5,71 V y V_S ≈ 5,03 V (Q2 disipa unos (9 − 5,03)·2,3 mA ≈ 9 mW: ni se nota). Luego, en alterna, la salida en vacío, con 1 kΩ y con 100 Ω, y calcula Z_out con la fórmula del principio. Con 100 Ω, baja el generador a 0,4 V pico a pico: el límite de recorte que viste con 32 Ω, I_E·(RE2‖R_L), es aquí de unos 0,22 V de pico, y con 1 V pico a pico la salida pediría más de 0,4 V.

¿Cuánto puede variar Z_out entre ejemplares? Casi todo depende de RC/(β + 1), y la h_fe del 2N3904 va de 100 a 400 según su hoja de datos (onsemi, 2N3903/D, *Small-Signal Characteristics*):

```python
print([round(re2 + RC / (b + 1)) for b in (100, 230, 400)])  # => [58, 32, 23]
```

Espera entre unos 23 y 58 Ω. En vacío, unas 118 veces, con la misma dispersión relativa que el Monte Carlo del capítulo 9 (alrededor de un ±20 %); con 1 kΩ, un 3 % menos que en vacío; con 100 Ω, entre un 19 % (100/123) y un 37 % (100/158) menos.

## Avería

Un compañero ha montado el amplificador con el seguidor y lo ha probado con 1 kΩ de carga: la ganancia es de 112, perfecto. Al conectar unos auriculares de 32 Ω, la ganancia cae a la mitad, y si sube el volumen el sonido se rompe enseguida. Las tensiones de continua son V_C = 5,7 V y V_S = 5,0 V. Con el osciloscopio en la salida, a partir de unos 70 mV de pico la semionda negativa sale plana.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La continua es correcta, así que no hay nada roto: el circuito está haciendo lo que su diseño permite. Dos síntomas, dos causas.

La ganancia a la mitad es un divisor: la impedancia de salida del seguidor, unos 31 Ω (1/g_m más RC/(β + 1)), contra 32 Ω de carga. Con 1 kΩ, la misma impedancia solo restaba un 3 %.

El recorte de la semionda negativa a unos 70 mV es el límite de la clase A: para bajar la salida por debajo del reposo, el transistor reduce su corriente, y lo más que puede «tirar» hacia abajo es la corriente de reposo por la carga vista desde el emisor, 2,3 mA · (2,2 kΩ‖32 Ω) ≈ 72 mV. La semionda positiva aguanta más, porque ahí el transistor puede dar toda la corriente que pida.

El arreglo no es un ajuste: hace falta una **etapa de salida** que dé corriente en los dos sentidos, como el push-pull del capítulo 13, que es lo que monta el proyecto del capítulo 14. Subir la corriente del seguidor a 50 mA también funcionaría, pero el transistor disiparía unos 200 mW en reposo y la pila de 9 V duraría horas.
</details>

## Resumen

- Emisor común: ganancia alta e invertida (−g_m·RC‖RL), Z_in ≈ R1‖R2‖r_π (4,4 kΩ), Z_out ≈ RC‖r_o (4,5 kΩ). Amplifica tensión, pero no la entrega a cargas bajas.
- Colector común (seguidor): ganancia ≈ 1, Z_in ≈ (β + 1)·(1/g_m + R_carga), Z_out ≈ 1/g_m + R_fuente/(β + 1). Transforma impedancias.
- Base común: ganancia como la del emisor común pero sin invertir, Z_in ≈ 1/g_m (37 Ω); útil con fuentes de corriente y a alta frecuencia (sin Miller).
- Las impedancias se miden con el divisor: Z_in = R_s·r/(1 − r) con una resistencia en serie; Z_out = R_L·(V_0/V_L − 1) con una carga.
- En una cadena, cada etapa debe tener Z_in mucho mayor que la Z_out de la anterior. El seguidor tras el amplificador de referencia sube la ganancia con 1 kΩ de 21,5 a 114.
- Un seguidor en clase A no maneja cargas de decenas de ohmios: su Z_out (31 Ω) divide y su corriente de reposo limita la excursión negativa.
- Con MOSFET, las mismas configuraciones con entrada sin corriente pero g_m tres veces menor a la misma corriente; el Darlington multiplica las β.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la impedancia de salida del seguidor depende de RC, si RC está en la etapa anterior?</summary>

Porque el seguidor «ve» desde su emisor lo que tiene en la base dividido por β + 1. Si la carga pide una corriente de salida i, el transistor tiene que tomar i/(β + 1) por la base, que sale de la impedancia de Thévenin del colector de Q1 (RC‖r_o ≈ 4,56 kΩ) y hace bajar la tensión de la base i·4,56 kΩ/(β + 1). A eso se suma la caída en 1/g_m. Con β = 230, los 20 Ω de RC/(β + 1) pesan más que los 11 Ω de 1/g_m: un ejemplar con β = 100 tendría unos 58 Ω.
</details>

<details class="ej" markdown="1">
<summary>2. En la mesa, con el seguidor y el generador a 1 kHz, mides 0,40 V pico a pico en vacío y 0,27 V con una carga de 100 Ω. ¿Cuánto vale Z<sub>out</sub>? ¿Está dentro de lo esperado?</summary>

Z_out = R_L·(V_0/V_L − 1) = 100·(0,40/0,27 − 1) ≈ 48 Ω. Está dentro de los 23–58 Ω calculados para el rango de h_fe de la hoja de datos: tu Q2 tiene un β bajo (despejando 48 = 11,3 + 4700/(β + 1), β ≈ 127). Antes de fiarte, mira la forma de onda con 100 Ω: 0,135 V de pico está por debajo del límite de recorte de unos 0,22 V, pero si una semionda saliera plana la amplitud pico a pico sería más baja y la Z_out calculada, falsa.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para leer con el ADC de un Arduino un sensor de 100 kΩ de impedancia de salida, «un seguidor de emisor con un 2N3904 para bajar la impedancia». ¿Qué problemas le ves?</summary>

Tres. El primero, que un seguidor de emisor resta una V_BE (unos 0,6–0,7 V) y esa caída varía con la temperatura unos −2 mV/°C (capítulo 2): el ADC leería un valor desplazado y que deriva. El segundo, que la entrada del seguidor se lleva corriente de base: con 1 mA de emisor y β = 100, 10 µA, que sobre 100 kΩ son 1 V de error, y cambian de un ejemplar a otro. El tercero, que la señal no puede bajar de unos 0,7 V ni subir hasta casi 5 V sin que el transistor se corte o se sature: no cubre el rango del ADC.

La solución correcta es un operacional como seguidor (capítulo 15), con un MCP6002 de entrada y salida *rail-to-rail*, que no resta V_BE (la realimentación la corrige) ni se lleva corriente apreciable.
</details>
