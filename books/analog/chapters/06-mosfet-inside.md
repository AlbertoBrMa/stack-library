# El MOSFET

En el capítulo 26 de *Circuitos*, el MOSFET era el interruptor bueno: se gobierna por tensión, la puerta no consume corriente y, bien excitado, conduce como una resistencia pequeña. Bastaba saber que por debajo del umbral está abierto y muy por encima, cerrado. Para amplificar interesa lo que hay entre medias, y para entenderlo hay que ver cómo se forma el canal.

Verás la estructura MOS, el umbral, la ley cuadrática y la zona óhmica, la modulación de longitud de canal, la zona por debajo del umbral y las capacidades de puerta; después, el modelo **MBS170** del libro parámetro a parámetro, lo que no sabe hacer, y por qué bipolar y MOSFET no son intercambiables como amplificadores.

## La estructura MOS: un condensador que fabrica su canal

Un MOSFET de canal N de los sencillos es un bloque de silicio P (el **sustrato**) con dos islas N muy dopadas, la **fuente** y el **drenador**. Entre ellas, sobre la superficie, una capa finísima de óxido y encima un electrodo, la **puerta**: metal, óxido y semiconductor, de ahí el nombre.

![Corte esquemático de un MOSFET de canal N. Un bloque de sustrato P, con el terminal del sustrato (B) debajo. En su superficie, a los lados, dos islas N++: la de la izquierda es la fuente (S) y la de la derecha el drenador (D), cada una con su terminal encima. Entre ellas, sobre la superficie, una capa fina de óxido aislante y encima el electrodo de puerta, con el terminal G. Bajo el óxido, entre las dos islas, una franja discontinua marca dónde se forma el canal N cuando V_GS supera el umbral V_T.](figures/06-nmos-structure.svg "Un MOSFET de canal N: fuente y drenador N++ en un sustrato P, y la puerta sobre el óxido")

Sin tensión en la puerta, entre fuente y drenador hay dos uniones PN espalda con espalda: no pasa corriente. Puerta y sustrato forman un condensador con el óxido como dieléctrico. Al hacer la puerta positiva:

1. El campo repele los huecos de la superficie y deja una **zona de agotamiento** con los aceptores fijos, cargados negativamente.
2. Si la tensión sigue subiendo, atrae a la superficie electrones (minoritarios en el sustrato, y los que aportan fuente y drenador). A partir de cierta tensión, en una capa de nanómetros bajo el óxido hay más electrones que huecos: el silicio P se ha **invertido**. Ese es el **canal**, un puente N entre fuente y drenador.

Como el canal lo forma un campo a través de un aislante, la puerta no consume corriente en continua: la hoja del BS170 (onsemi, documento MMBF170/D, revisión 9 de febrero de 2026, tabla *Electrical Characteristics*) da una fuga de puerta de 10 nA como máximo con 15 V. En el BS170, fuente y sustrato están unidos dentro de la cápsula, lo que deja un **diodo de cuerpo** entre fuente y drenador; en los modelos, el cuarto terminal también va a la fuente.

## La tensión umbral

La **tensión umbral**, V_T (V_GS(th) en las hojas), es la V_GS a partir de la cual hay canal. Depende del dopado, del grosor del óxido y de cargas atrapadas en él, y varía mucho entre lotes: la hoja del BS170 da **de 0,8 a 3 V**, típico 2,1 V, definida como la V_GS que deja pasar 1 mA con V_DS = V_GS. Es una definición práctica: a 1 mA el canal ya existe. Dos consecuencias:

- **El umbral no es la tensión de trabajo.** Con V_GS(th), el BS170 deja pasar 1 mA; para conducir de verdad necesita varios voltios más (la hoja da su resistencia con 10 V). Es la avería de este capítulo.
- **Un circuito que dependa de V_T exacto no se puede fabricar.** Por eso el capítulo 8 polariza el MOSFET con una resistencia de fuente.

El umbral, además, baja unos milivoltios por grado al calentarse.

## La ley cuadrática y la zona óhmica

Con el canal formado, la corriente depende de cuánta carga hay en él y de cómo se reparte la tensión de drenador. El modelo más simple, el de Shichman y Hodges (1968), el **nivel 1** de SPICE, distingue dos zonas (V_ov = V_GS − V_T es la **tensión de sobreexcitación**):

```text
zona óhmica (V_DS < V_ov):    I_D = KP · (V_ov − V_DS/2) · V_DS
saturación  (V_DS ≥ V_ov):    I_D = (KP/2) · V_ov² · (1 + λ·V_DS)
```

KP (A/V²) agrupa la movilidad de los electrones, la capacidad del óxido y la relación anchura/longitud del canal.

- En la **zona óhmica**, con V_DS pequeña, el canal es uniforme y se comporta como una resistencia controlada por V_GS: R ≈ 1/(KP·V_ov). Es la zona del interruptor cerrado, la de la R_DS(on).
- Al subir V_DS, junto al drenador queda menos tensión respecto a la puerta y el canal se estrecha. Cuando V_DS llega a V_ov, se **estrangula** y la corriente deja de crecer: **saturación**. Ojo: es la zona de amplificar, la equivalente a la zona *activa* del bipolar, no a su saturación.

En saturación, la corriente crece con el **cuadrado** de V_ov. Con el modelo del libro (KP = 0,07 A/V², V_T = 2,1 V):

```python
import math

KP, VT = 0.07, 2.1

def id_sat(vgs):
    return KP / 2 * (vgs - VT) ** 2

def vgs_para(i_d):
    return VT + math.sqrt(2 * i_d / KP)

print(round(vgs_para(1e-3), 3))  # => 2.269
print(round(id_sat(3.0) * 1000, 2))  # => 28.35
print(round(1 / (KP * (10 - VT)), 2))  # => 1.81
```

1 mA a 2,27 V (el umbral «de hoja» del modelo), 28 mA con 3 V y una resistencia de canal de 1,81 Ω con 10 V en la puerta, a la que el modelo suma 0,1 Ω de drenador y 0,1 Ω de fuente. Primero, los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17:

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

Y la simulación de esas tres cifras. Para la corriente, se barre V_GS con V_DS = 10 V; para la resistencia, V_DS = 0,1 V (zona óhmica):

```spice
Umbral, corriente y resistencia del MBS170
.include modelos.lib
Vds d 0 10
Vgs g 0 3
M1 d g 0 0 MBS170
.control
dc Vgs 0 6 1m
let id = -i(vds)
meas dc vth find v(g) when id=1m
meas dc id3 find id at=3
meas dc id18 find id at=1.8
print vth  $ => 2,26 V
print id3  $ => 31,0 mA
print id18  $ => 0 A ±1e-9
alter Vds dc=0.1
alter Vgs dc=10
op
let rdson = v(d)/(-i(vds))
print rdson  $ => 2,02 Ohm
.endc
.end
```

Los 31,0 mA a 3 V frente a los 28,35 del cálculo son el factor (1 + λ·V_DS) = 1,1 con 10 V de drenador. A 1,8 V, por debajo de V_T, el modelo da cero (los 10 pA que imprime ngspice salen de la conductancia mínima que el simulador pone en cada unión).

## La modulación de longitud de canal

En saturación, el punto de estrangulamiento se aleja del drenador al subir V_DS, el canal efectivo se acorta y la corriente crece un poco: el equivalente del efecto Early (capítulo 5). El modelo lo resume en λ, y la **resistencia de salida** es r_o ≈ 1/(λ·I_D): con λ = 0,01 V⁻¹ y 1 mA, unos 100 kΩ. En los canales cortos de los chips modernos λ es mucho mayor, y limita la ganancia de un solo transistor.

## Por debajo del umbral

El nivel 1 dice que por debajo de V_T no hay corriente. Es falso: la superficie está débilmente invertida, con pocos electrones que se mueven por **difusión**, como en la base de un bipolar, y la corriente es **exponencial** con V_GS:

```text
I_D ≈ I_0 · e^((V_GS − V_T) / (n·V_T))      n entre 1 y 2; V_T = kT/q
```

n mide qué parte de V_GS llega a la superficie (el resto se lo queda el divisor capacitivo entre óxido y zona de agotamiento). La cifra práctica es la **pendiente subumbral**, los milivoltios que multiplican la corriente por diez:

```python
import math

VT_TERMICA = 0.025865
print(round(1.0 * VT_TERMICA * math.log(10) * 1000))  # => 60
print(round(1.5 * VT_TERMICA * math.log(10) * 1000))  # => 89
fuga = 10 ** (-0.4 / (1.5 * VT_TERMICA * math.log(10)))
print(f"{fuga:.1e}")  # => 3.3e-05
```

Ningún MOSFET baja de 60 mV por década a temperatura ambiente: es la física de la difusión, la misma de la V_BE del bipolar. La última línea es un problema de la electrónica digital: con un umbral de 0,4 V y 89 mV por década, un transistor «apagado» deja pasar 3,3·10⁻⁵ veces su corriente de umbral; por miles de millones de transistores, es la fuga de un procesador, y por eso los umbrales no pueden bajar mucho más. Al revés, los circuitos de **muy bajo consumo** trabajan aquí a propósito, donde g_m/I_D es máxima.

Con el modelo del libro, ese régimen no existe: no lo uses para estudiar fugas ni circuitos de microamperios con MOSFET.

## Las capacidades de la puerta

Hay capacidad de puerta a fuente, de puerta a drenador (la del efecto Miller, capítulo 11) y de drenador a fuente. La hoja del BS170 da las combinaciones medibles desde fuera, con V_DS = 10 V y 1 MHz: **C_iss** (entrada) de 24 pF típica y 40 máxima, **C_oss** (salida) de 17 pF y **C_rss** (puerta-drenador) de 7 pF típicas. En un amplificador fijan el ancho de banda; en un interruptor, lo que tarda el driver en cargarlas (la **carga de puerta** de los MOSFET de potencia, en el libro previsto *Electrónica de potencia*).

!!! nota "Un límite del modelo del libro"
    En el nivel 1 de SPICE, CGSO y CGDO no son faradios sino **faradios por metro** de anchura de canal, y el modelo no da anchura: ngspice usa 100 µm por defecto. Por eso la biblioteca escribe CGSO = 200n y CGDO = 40n, que con esa anchura dan 20 pF de puerta a fuente y 4 pF de puerta a drenador: los 24 pF de la C_iss típica de la hoja. Son capacidades fijas: en el BS170 real, la de puerta a drenador crece mucho cuando V_DS baja, y sin grosor de óxido (TOX) el modelo tampoco tiene la capacidad intrínseca del canal. Sirve para estimar el ancho de banda de una etapa con MOSFET; para tiempos de conmutación precisos hace falta un modelo de fabricante.

## Por qué los MOSFET reales se apartan de la ley cuadrática

La ley cuadrática supone que la velocidad de los electrones es proporcional al campo. En un canal corto el campo es tan intenso que llegan a una **velocidad de saturación** y no corren más, y el campo vertical de la puerta los aprieta contra la superficie y reduce su movilidad: a V_ov alta, I_D crece casi linealmente con V_GS. El BS170, además, es un **DMOS** vertical, de canal muy corto, pensado para conmutar. Para él, el nivel 1 es una caricatura útil: acierta cerca del umbral y se equivoca lejos.

## El modelo MBS170 del libro, parámetro a parámetro

```text
.model MBS170 NMOS(LEVEL=1 VTO=2.1 KP=0.07 LAMBDA=0.01 RD=0.1 RS=0.1
+ CGSO=200n CGDO=40n CBD=20p)
```

| Parámetro | Valor | Qué hace |
|---|---|---|
| LEVEL | 1 | ecuaciones de Shichman-Hodges (las de este capítulo) |
| VTO | 2,1 V | umbral físico del modelo: I_D = 0 por debajo |
| KP | 0,07 A/V² | transconductancia del proceso (con W/L = 1) |
| LAMBDA | 0,01 V⁻¹ | modulación de longitud de canal: r_o ≈ 100 kΩ a 1 mA |
| RD, RS | 0,1 Ω | resistencias óhmicas de drenador y fuente |
| CGSO, CGDO | 200n, 40n (F/m) | solapamiento de puerta: 20 pF y 4 pF con la anchura por defecto (ver la nota) |
| CBD | 20 pF | capacidad drenador-sustrato a 0 V |

Comparado con la hoja de onsemi, más la transconductancia a 200 mA:

```spice
Transconductancia del MBS170 en las condiciones de la hoja
.include modelos.lib
Vds d 0 10
Vgs g 0 4
M1 d g 0 0 MBS170
.control
dc Vgs 3 6 1m
let id = -i(vds)
let gm = deriv(id)
meas dc gm200 find gm when id=200m
print gm200  $ => 172 mS ±2 %
.endc
.end
```

| Dato (onsemi MMBF170/D) | Hoja de datos | Modelo del libro |
|---|---|---|
| V_GS(th) a 1 mA, V_DS = V_GS | 0,8 / 2,1 / 3 V (mín./típ./máx.) | 2,26 V |
| R_DS(on) a 10 V, 200 mA | 1,2 Ω típ., 5 Ω máx. | 2,0 Ω |
| g_FS a 10 V, 200 mA | 320 mS típ. | 172 mS |
| C_iss a 10 V | 24 pF típ. | 24 pF (fija) |
| Subumbral | exponencial | no existe |

El umbral y la resistencia caen dentro de lo garantizado. La transconductancia a 200 mA sale la mitad de la típica: es la ley cuadrática quedándose corta lejos del umbral, en un dispositivo que no la sigue. Para lo que hace el libro con el MBS170 (puntos de trabajo de miliamperios y etapas de pequeña señal) basta.

## Bipolar frente a MOSFET como amplificador

Lo que más importa de un transistor que amplifica es cuánta corriente de salida mueve por cada voltio de entrada: la **transconductancia** g_m (capítulo 9). En el bipolar, derivando la exponencial, g_m = I_C/V_T, solo depende de la corriente. En el MOSFET, derivando la cuadrática, g_m = 2·I_D/V_ov = √(2·KP·I_D):

```python
import math

VT_TERMICA, KP = 0.025865, 0.07
gm_bjt = 1e-3 / VT_TERMICA
gm_mos = math.sqrt(2 * KP * 1e-3)
print(round(gm_bjt * 1000, 1), round(gm_mos * 1000, 1))  # => 38.7 11.8
print(round(2 * VT_TERMICA * 1000))  # => 52
```

A 1 mA, 38,7 mS frente a 11,8. g_m/I vale 1/V_T ≈ 39 V⁻¹ en el bipolar y 2/V_ov en el MOSFET: igualarlo exigiría V_ov ≈ 52 mV, ya en la zona subumbral, donde la exponencial del MOSFET, con su n > 1, sigue por debajo de la del bipolar. Pero:

| | Bipolar (Q2N3904) | MOSFET (MBS170) |
|---|---|---|
| g_m a 1 mA | 38,7 mS, igual en todos los ejemplares | 11,8 mS, depende de KP |
| Corriente de entrada | I_C/β: microamperios | nula en continua |
| Tensión de entrada para 1 mA | 0,65 V ± decenas de mV | V_T + 0,17 V; V_T de 0,8 a 3 V |
| Ruido a baja frecuencia | menor | mayor (1/f, capítulo 23) |

Bipolar para ganancia y precisión; MOSFET cuando la fuente no puede dar corriente (un electrodo, un sensor capacitivo, un integrador). Por eso el MCP6002, de entradas CMOS, tiene corrientes de entrada de picoamperios (capítulo 17).

## En la mesa

Vas a trazar la curva I_D–V_GS de un BS170 (o 2N7000; mira la hoja, el orden de patas cambia) con la pila de 9 V:

![Esquema eléctrico para trazar la curva del BS170. De +9 V baja la resistencia Rtop de 10 kΩ en serie con el potenciómetro pot de 10 kΩ hasta 0 V. El cursor del potenciómetro va a la puerta (g) del MOSFET M1, un BS170. La resistencia RD de 220 Ω va de +9 V al drenador (d), y la fuente (s), unida al sustrato, va a 0 V.](figures/06-bs170-tracer.svg "El cursor del potenciómetro fija V_GS y RD limita la corriente de drenador")

El cursor va de 0 a 4,5 V, suficiente para cualquier umbral de la hoja, y RD limita la corriente a unos 40 mA. Como la puerta no consume corriente, V_GS es la tensión del cursor (en la simulación, una fuente). Mide V_GS y la tensión en RD (I_D = V_RD/220 Ω):

```spice
Curva ID-VGS del BS170 con resistencia de drenador de 220 ohmios
.include modelos.lib
Vbat vbat 0 9
Vg g 0 2.5
RD vbat d 220
M1 d g 0 0 MBS170
.control
dc Vg 0 4.5 1m
let id = (9 - v(d))/220
let pd = v(d)*id
meas dc vg1 find v(g) when id=1m
meas dc vg5 find v(g) when id=5m
meas dc vg10 find v(g) when id=10m
meas dc vg20 find v(g) when id=20m
meas dc pmax max pd
print vg1  $ => 2,262 V
print vg5  $ => 2,464 V
print vg10  $ => 2,618 V
print vg20  $ => 2,841 V
print pmax  $ => 92 mW
.endc
.end
```

De 1 a 20 mA en poco más de medio voltio: gira el potenciómetro despacio. En tu BS170 la curva estará desplazada (umbral de 0,8 a 3 V) y con otra pendiente, pero con esta forma. Disipa como mucho 92 mW (con V_DS ≈ 4,5 V), lejos de los 830 mW de la hoja.

Con dos puntos puedes sacar V_T y KP de tu transistor: en saturación, √I_D es una recta en V_GS que corta el eje en V_T.

```python
import math

def umbral_y_kp(v1, i1, v2, i2):
    r1, r2 = math.sqrt(i1), math.sqrt(i2)
    vt = (v1 * r2 - v2 * r1) / (r2 - r1)
    kp = 2 * i1 / (v1 - vt) ** 2
    return vt, kp

vt, kp = umbral_y_kp(2.262, 1e-3, 2.841, 20e-3)
print(round(vt, 3), round(kp, 4))  # => 2.095 0.0719
```

Con los puntos del modelo salen 2,095 V y 0,072 A/V², casi los parámetros VTO y KP: la pequeña diferencia es el factor (1 + λ·V_DS), distinto en cada punto. Con tus medidas, compáralos con la hoja. Si los puntos de corriente alta se quedan por debajo de la recta, estás viendo la desviación de la ley cuadrática de la sección anterior.

## Avería

Un lector gobierna con un BS170 una carga de 100 Ω a 9 V (una tira corta de LED con su resistencia) desde la salida de 3 V de una placa con microcontrolador. La carga luce floja y el transistor quema. Mide: V_GS = 3,0 V, V_DS = 6,0 V, 3,0 V en la carga.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Un MOSFET cerrado tendría unas décimas entre drenador y fuente; con 6 V está en **saturación** (la zona de amplificar), limitando la corriente: I_D = 3 V/100 Ω = 30 mA en vez de los 90 mA que pide la carga. El transistor disipa 6 V · 30 mA = 0,18 W, y con los 150 °C/W de la hoja (cápsula TO-92), unos 27 °C por encima del ambiente: caliente al tacto.

La causa es que 3 V está a menos de un voltio del umbral típico (2,1 V) y por debajo del máximo garantizado (3 V): la hoja solo garantiza la resistencia de 5 Ω con 10 V. Con el modelo, 3 V dan unos 30 mA de saturación, justo lo medido:

```spice
BS170 con 3 V de puerta y una carga de 100 ohmios
.include modelos.lib
Vcc vcc 0 9
Vg g 0 3
RL vcc d 100
M1 d g 0 0 MBS170
.control
op
let id = (9 - v(d))/100
let p = v(d)*id
print v(d)  $ => 6,01 V
print p  $ => 180 mW
alter Vg dc=10
op
print v(d)  $ => 0,179 V
.endc
.end
```

Con 10 V en la puerta, V_DS cae a 0,18 V. Desde un pin de 3 V o 3,3 V, la solución es un MOSFET cuya hoja garantice R_DS(on) con 2,5 V de puerta, o un bipolar con su resistencia de base (capítulo 26 de *Circuitos*).
</details>

## Resumen

- La puerta, el óxido y el sustrato forman un condensador: con V_GS por encima del umbral, la superficie se invierte y aparece un canal N. La puerta no consume corriente en continua.
- V_GS(th) es una definición de hoja (1 mA en el BS170) y varía muchísimo: de 0,8 a 3 V. No es la tensión a la que el MOSFET conduce bien.
- Zona óhmica (V_DS < V_ov): resistencia controlada por tensión. Saturación (V_DS ≥ V_ov): I_D = (KP/2)·V_ov²·(1 + λ·V_DS), la zona de amplificar.
- λ da una resistencia de salida r_o ≈ 1/(λ·I_D), como el efecto Early.
- Por debajo del umbral la corriente es exponencial (60 mV por década como poco): fugas de los chips y circuitos de bajo consumo. El nivel 1 no lo modela.
- Los MOSFET reales se apartan de la cuadrática por la velocidad de saturación; el MBS170 del libro acierta umbral y R_DS(on), subestima g_m lejos del umbral y tiene capacidades de puerta fijas, sin la dependencia de V_DS del componente real.
- A igual corriente, el bipolar tiene más g_m (I_C/V_T); el MOSFET gana cuando la fuente no puede dar corriente.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la «saturación» del MOSFET es la zona de amplificar, si la del bipolar es la del interruptor cerrado?</summary>

Son dos nombres para cosas distintas. En el MOSFET, «saturación» se refiere a que la **corriente** se satura: al estrangularse el canal junto al drenador, subir V_DS ya no aumenta I_D (salvo por λ). El drenador se comporta como una fuente de corriente controlada por V_GS, que es justo lo que se necesita para amplificar, como en la zona activa del bipolar. En el bipolar, «saturación» se refiere a que la corriente de base sobra: las dos uniones están en directa y V_CE queda en décimas. El equivalente en el MOSFET es la zona óhmica.
</details>

<details class="ej" markdown="1">
<summary>2. Con el modelo del libro, ¿qué V_GS hace falta para 10 mA y qué resistencia de salida tiene el MOSFET con esa corriente? ¿Y la g_m?</summary>

```python
import math

KP, VT, LAM = 0.07, 2.1, 0.01
i_d = 10e-3
print(round(VT + math.sqrt(2 * i_d / KP), 3))  # => 2.635
print(round(1 / (LAM * i_d)))  # => 10000
print(round(math.sqrt(2 * KP * i_d) * 1000, 1))  # => 37.4
```

V_GS ≈ 2,63 V (la simulación de la mesa da 2,62 V, porque allí V_DS = 6,8 V y el factor 1 + λ·V_DS sube la corriente un 7 %), r_o ≈ 10 kΩ y g_m ≈ 37 mS. Un bipolar a 10 mA tendría 387 mS, diez veces más. La r_o de 10 kΩ limita la ganancia máxima de una etapa en fuente común a g_m·r_o ≈ 374 con una carga ideal.
</details>

<details class="ej" markdown="1">
<summary>3. En un esquema generado por IA, un sensor de humedad capacitivo con salida de 1 MΩ de impedancia ataca la base de un 2N3904 en emisor común. ¿Qué problema ves y qué propondrías?</summary>

La base consume I_C/β: con 1 mA y β ≈ 200, 5 µA, que en 1 MΩ son 5 V de caída. La polarización cargaría el sensor, y la señal quedaría atenuada por el divisor entre 1 MΩ y la resistencia de entrada de la etapa (β/g_m ≈ 5 kΩ). Una fuente de alta impedancia pide un MOSFET, cuya puerta no consume corriente, o un operacional CMOS como seguidor (capítulo 15).
</details>
