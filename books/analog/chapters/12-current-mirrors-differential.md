# Fuentes de corriente, espejos y par diferencial

Busca el esquema interno de cualquier operacional: casi no verás resistencias ni condensadores de acoplo, sino transistores emparejados, flechas con «6 µA» o «100 µA» y un solo condensador pequeño. Dentro de un chip las resistencias ocupan mucho y los condensadores grandes son imposibles, pero los transistores son baratos y salen casi idénticos si están juntos. Por eso el diseño integrado se hace con tres piezas: la **fuente de corriente**, el **espejo de corriente** y el **par diferencial**.

Al terminar las entenderás con el modelo de pequeña señal del capítulo 9, sabrás por qué un par diferencial rechaza lo que entra igual por sus dos entradas (el **CMRR**), podrás leer el esquema interno del LM358 y sabrás por qué un espejo con dos 2N3904 en la placa de prototipos copia mal.

## La fuente de corriente

Un transistor en zona activa ya es casi una fuente de corriente: su corriente apenas depende de V_CE, y ese «apenas» es r_o (unos 150 kΩ a 0,69 mA, capítulo 9). Con resistencia de emisor mejora mucho: si la corriente intenta subir, sube la tensión en RE, baja V_BE y la corriente se corrige. Quita RC del amplificador de referencia y conecta el colector a una tensión variable; resolviendo el híbrido-π con RE en el emisor y la base vista a través de R1‖R2 = 8,5 kΩ:

```text
R_out ≈ r_o · (1 + β·RE / (RE + r_π + R1‖R2))
```

```python
import math

VT = 1.380649e-23 * 300.15 / 1.602176634e-19
def par(*rs):
    return 1 / sum(1 / r for r in rs)

beta, ro, RE, RB = 230, 152e3, 1e3, par(56e3, 10e3)
rpi = beta * VT / 0.69e-3
print(round(ro * (1 + beta * RE / (RE + rpi + RB)) / 1e6, 2))  # => 2.08
```

Unos 2 MΩ, catorce veces r_o (el límite, con la base a una tensión perfecta y RE grande, es β·r_o).

## El espejo de corriente

El **espejo** usa un transistor conectado como diodo (colector unido a la base) para «medir» la V_BE que hace falta para una corriente de referencia, y se la aplica a otro transistor igual, que copia esa corriente.

![Esquema eléctrico del espejo de corriente. Dos transistores NPN frente a frente con las bases unidas y los emisores a masa. A la izquierda, Q1 conectado como diodo: Rref de 8,2 kΩ baja de +9 V al nudo d, que es su colector y que está unido a las dos bases. A la derecha, Q2: su colector, el nudo y, va a +9 V a través de la carga.](figures/12-current-mirror.svg "Espejo de corriente: Q1 conectado como diodo fija la V_BE que copia Q2")

Rref fija la referencia: (9 − 0,66)/8,2 kΩ ≈ 1,02 mA. Con la misma V_BE, dos transistores iguales y a la misma temperatura llevan la misma corriente. Hay dos errores:

- **Por β**: las dos bases se alimentan de la referencia: I_out = I_ref/(1 + 2/β), un 0,9 % menos con β = 230.
- **Por Early**: Q1 tiene V_CE = 0,66 V y Q2 la que imponga la carga; su corriente sube (1 + ΔV_CE/V_A), un 8 % con 9 V. La resistencia de salida es r_o de Q2, unos 100 kΩ.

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
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=2m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

La fuente de corriente con RE y el espejo, cada uno con su colector en una fuente de tensión que se barre (la corriente de salida es la que entra por esa fuente):

```spice
Fuente de corriente con resistencia de emisor y espejo de corriente
.include modelos.lib
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RE e 0 1k
Q1 x b e Q2N3904
Vx x 0 5
Rref vcc d 8.2k
Q2 d d 0 Q2N3904
Q3 y d 0 Q2N3904
Vy y 0 5
.control
dc Vx 1 10 0.01
meas dc i2 find i(vx) at=2
meas dc i9 find i(vx) at=9
let rout = 7/(i2 - i9)
print rout  $ => 2,09 MegOhm
dc Vy 0.2 10 0.01
let iref = (9 - v(d))/8200
let iout = -i(vy)
meas dc iref1 find iref at=1
meas dc io_vbe find iout at=0.656
meas dc io2 find iout at=2
meas dc io9 find iout at=9
let ro = 7/(io9 - io2)
print iref1  $ => 1,018 mA
print io_vbe  $ => 1,009 mA
print io9  $ => 1,092 mA
print ro  $ => 100 kOhm
.endc
.end
```

La fuente con RE da 2,09 MΩ, como el cálculo. El espejo copia 1,009 mA de 1,018 mA con Q2 a la V_CE de Q1 (el error de β) y 1,092 mA con Q2 a 9 V (el de Early). El **espejo de Wilson** añade un tercer transistor que realimenta la salida a la referencia: el error de β baja a unos 2/β² y la resistencia de salida se multiplica por unas β/2. En discreto rara vez compensa, por lo que viene ahora.

## Por qué en discreto copia mal

El espejo supone dos transistores **iguales** (misma I_S) y a la **misma temperatura**. Con la ley de Shockley, una diferencia ΔV_BE entre lo que «necesitan» los dos se convierte en un factor e^(ΔV/V_T) en la copia:

```python
print([round(math.exp(dv * 1e-3 / VT), 2) for dv in (1, 2, 5, 18)])  # => [1.04, 1.08, 1.21, 2.01]
```

(El factor de copia para 1, 2, 5 y 18 mV de diferencia.)

Un 4 % por milivoltio. La hoja de datos del 2N3904 no especifica emparejamiento, y dos ejemplares pueden diferir en algunos milivoltios; además la V_BE baja unos 2 mV por grado (capítulo 2): 1 °C de diferencia es un 8 % de error. En un chip, los transistores están a micras y comparten proceso y temperatura.

La cura son las **resistencias de emisor**: con 1 kΩ en cada emisor caen unos 0,9 V, y 18 mV de diferencia de V_BE son solo un 2 % de eso. ngspice, con tres espejos: Q2 de doble área (el `area` de la instancia duplica I_S, como 18 mV de diferencia), el mismo con 1 kΩ en cada emisor, y Q2 5 °C más caliente (`dtemp`):

```spice
Espejos con transistores distintos y a distinta temperatura
.include modelos.lib
Vcc vcc 0 9
Rref vcc d 8.2k
Q1 d d 0 Q2N3904
Q2 y d 0 Q2N3904 2
RL vcc y 2.2k
Rref2 vcc d2 8.2k
Q3 d2 d2 e3 Q2N3904
R3 e3 0 1k
Q4 y2 d2 e4 Q2N3904 2
R4 e4 0 1k
RL2 vcc y2 2.2k
Rref3 vcc d3 8.2k
Q5 d3 d3 0 Q2N3904
Q6 y3 d3 0 Q2N3904 dtemp=5
RL3 vcc y3 2.2k
.control
op
let copia_area = ((9 - v(y))/2200)/((9 - v(d))/8200)
let copia_con_re = ((9 - v(y2))/2200)/((9 - v(d2))/8200)
let copia_5grados = ((9 - v(y3))/2200)/((9 - v(d3))/8200)
print copia_area  $ => 2,05
print copia_con_re  $ => 1,012
print copia_5grados  $ => 1,44
.endc
.end
```

Con doble área copia el doble (el 5 % extra es Early); con 1 kΩ en los emisores, la misma pareja copia un 1,2 % de más; y 5 °C de diferencia bastan para un 44 % de error. En discreto: resistencias de emisor y los dos transistores pegados, cara con cara.

## El par diferencial

Dos transistores iguales con los emisores unidos y una corriente fija que sale de ese nudo (la **cola**): es el **par diferencial**, la entrada de todos los operacionales. Con ±9 V (dos pilas de 9 V en serie con la toma central a masa), RC = 10 kΩ en cada colector y la cola de 1 mA:

![Esquema eléctrico del par diferencial. Dos transistores NPN, Q1 y Q2, con las entradas in1 e in2 en sus bases. Los colectores, c1 y c2, van a +9 V a través de RC1 y RC2, de 10 kΩ cada una. Los dos emisores se unen en el nudo t, del que baja la cola RT de 8,2 kΩ a −9 V (en su lugar puede ir un espejo de 1 mA).](figures/12-differential-pair.svg "Par diferencial con cola de resistencia (o de espejo de 1 mA)")

La cola se reparte según la diferencia entre las bases, v_d = v_in1 − v_in2. Si las dos suben juntas (**modo común**), los emisores las siguen y el reparto no cambia; si una sube y la otra baja (**modo diferencial**), una corriente crece y la otra baja lo mismo. En pequeña señal, cada transistor lleva 0,5 mA (g_m ≈ 20 mS) y, por simetría, el nudo de emisores no se mueve con la señal diferencial: cada mitad es un emisor común que recibe v_d/2, y tomando un solo colector A_d = g_m·RC/2 ≈ 98. En modo común el nudo sí se mueve: la cola R_T hace de resistencia de emisor compartida, cada mitad ve 2R_T y A_cm ≈ RC/(2R_T). El cociente es el **CMRR** (*common-mode rejection ratio*):

```text
CMRR = A_d / A_cm ≈ g_m · R_T
```

Con R_T = 8,2 kΩ: A_cm ≈ 0,61 y CMRR ≈ 160 (44 dB). Con un espejo en la cola, R_T es su resistencia de salida, unos 100 kΩ, y el CMRR sube a unos 2000 (66 dB).

## La curva del par: tanh

Para señales grandes, el reparto de la corriente de cola I_EE sale de dividir las dos exponenciales: i_c1 − i_c2 = I_EE·tanh(v_d/(2·V_T)). Lineal para unos milivoltios; a partir de unos 100 mV toda la corriente va por un lado y el par **satura**. Nunca da más corriente que la de la cola, y ese límite es el origen del *slew rate* de los operacionales: ante un salto grande, el par solo puede cargar el condensador de compensación con I_EE. Por eso el macromodelo del capítulo 17 tiene una línea `Bg … I={imax}*tanh(…)`.

```python
print(round(math.tanh(VT / (2 * VT)), 3), round(math.tanh(0.1 / (2 * VT)), 3))  # => 0.462 0.959
```

Con v_d = V_T, el 46 % de la diferencia máxima; con 100 mV, el 96 %. En ngspice, los dos pares a la vez: el de cola de resistencia (`c1`, `c2`) y el de cola de espejo de 1 mA (`d1`, `d2`, con Rref = 18 kΩ entre +9 y −9 V). `Ep` y `En` reparten la señal diferencial en ±v_d/2 sobre el modo común `cm`. Tras las ganancias, un barrido `dc` de v_d da la curva del segundo par:

```spice
Par diferencial: cola de resistencia frente a cola de espejo
.include modelos.lib
Vcc vcc 0 9
Vee vee 0 -9
Vd d 0 dc 0 ac 1
Vc cm 0 dc 0 ac 0
Ep in1 cm d 0 0.5
En in2 cm d 0 -0.5
RC1 vcc c1 10k
RC2 vcc c2 10k
Q1 c1 in1 t Q2N3904
Q2 c2 in2 t Q2N3904
RT t vee 8.2k
RD1 vcc d1 10k
RD2 vcc d2 10k
Q5 d1 in1 t2 Q2N3904
Q6 d2 in2 t2 Q2N3904
Rref vcc m 18k
Q3 m m vee Q2N3904
Q4 t2 m vee Q2N3904
.control
op
print @q1[ic]  $ => 0,508 mA
print @q4[ic]  $ => 1,028 mA
ac lin 1 1k 1k
let const.ad_r = mag(v(c2))
let const.ad_e = mag(v(d2))
alter Vd ac = 0
alter Vc ac = 1
ac lin 1 1k 1k
let cmrr_r = db(const.ad_r/mag(v(c2)))
let cmrr_e = db(const.ad_e/mag(v(d2)))
print const.ad_r  $ => 92,6
print const.ad_e  $ => 93,3
print cmrr_r  $ => 43,7 dB
print cmrr_e  $ => 66,0 dB
dc Vd -0.2 0.2 0.0005
let i1 = (9 - v(d1))/10k
let i2 = (9 - v(d2))/10k
let x = (i1 - i2)/(i1 + i2)
meas dc x_vt find x at=0.02586
meas dc x_100 find x at=0.1
print x_vt  $ => 0,441
print x_100  $ => 0,949
.endc
.end
```

La ganancia diferencial apenas cambia y el CMRR sube de 44 a 66 dB: por eso los operacionales llevan fuentes de corriente en la cola, y un CMRR de 70–100 dB es lo que permite medir unos milivoltios de un puente sobre 2,5 V de modo común (capítulo 26). En la curva, 0,44 y 0,95 frente a 0,46 y 0,96: las resistencias internas de emisor y de base del modelo la linealizan un poco.

## Carga activa

Para más ganancia, RC tendría que crecer y con ella la caída de continua. La salida es sustituir las resistencias por un **espejo PNP**: Q5 (como diodo) en el colector de Q1 y Q6 en el de Q2. El espejo lleva la corriente de Q1 a la salida, que recibe i_c1 − i_c2 (las dos mitades contribuyen), y la carga del colector de Q2 es r_o de Q2 en paralelo con r_o de Q6, decenas de kilohmios sin caída de continua:

```text
A_d = g_m · (r_o2 ‖ r_o6)
```

```spice
Par diferencial con carga activa
.include modelos.lib
Vcc vcc 0 9
Vee vee 0 -9
Vd d 0 dc 0 ac 1
Ep in1 0 d 0 0.5
En in2 0 d 0 -0.5
Q5 c1 c1 vcc Q2N3906
Q6 c2 c1 vcc Q2N3906
Q1 c1 in1 t Q2N3904
Q2 c2 in2 t Q2N3904
Rref vcc m 18k
Q3 m m vee Q2N3904
Q4 t m vee Q2N3904
.control
op
print v(c2)  $ => 7,93 V
ac lin 1 1k 1k
let ad = mag(v(c2))
print ad  $ => 1487
.endc
.end
```

Casi 1500 (63 dB) con cinco transistores y una resistencia. Pero la salida está a 7,93 V, no a los 8,36 de c1, por las corrientes de base del espejo PNP, y 1 mV de diferencia entre las entradas la movería 1,5 V: una etapa así solo se usa dentro de un lazo de realimentación que fije su punto de trabajo (capítulo 15).

## El esquema interno del LM358

Ya puedes leer el diagrama de la hoja de datos de TI (SLOS068AB, sección 7.2, *Functional Block Diagram*, rotulado para las versiones LM358B y LM2904B):

1. **Entrada**: un par diferencial de transistores **PNP**, cada uno precedido por otro PNP en seguidor (un par Darlington por entrada), alimentado por una fuente de cola de unos 6 µA. Con PNP, las entradas pueden llegar a la alimentación negativa: el «rango en modo común que incluye masa» de la primera página.
2. **Carga activa**: un espejo NPN, la versión invertida del de la sección anterior.
3. **Etapa de ganancia**: un seguidor PNP (con su propia fuente de 6 µA) y un Darlington NPN en emisor común, con una fuente de corriente de unos 100 µA como carga activa. Entre su entrada y su salida va el **condensador de compensación**: un Miller (capítulo 11) puesto a propósito para crear el polo dominante del capítulo 18.
4. **Salida**: un Darlington NPN hacia la alimentación positiva, con una resistencia en serie y un transistor que mide su caída para limitar la corriente en cortocircuito, y un PNP hacia masa. Una fuente de unos 120 µA tira de la salida hacia masa.

De aquí salen dos rasgos famosos: el Darlington de salida deja dos V_BE y la resistencia entre la salida y V_CC, así que no sube de V_CC − 1,5 V (el `vhi=1.5` del modelo), y con cargas ligeras la fuente de 120 µA la lleva casi a 0 V (`vlo=0.005`). El capítulo 17 lo pone en números.

## En la mesa

Monta el espejo con dos 2N3904, sin resistencias de emisor: Rref = 8,2 kΩ desde +9 V al colector y base de Q1, y una carga de 2,2 kΩ desde +9 V al colector de Q2. Mide la tensión en Rref y en la carga y calcula las dos corrientes. La simulación del montaje, con Q2 a su temperatura de reposo y luego con los 1,4 °C de más que le corresponden por disipar 7 mW con los 200 °C/W de su cápsula TO-92 (onsemi, 2N3903/D, *Thermal Characteristics*):

```spice
En la mesa: espejo con dos 2N3904
.include modelos.lib
Vcc vcc 0 9
Rref vcc d 8.2k
Q1 d d 0 Q2N3904
Q2 y d 0 Q2N3904
RL vcc y 2.2k
.control
op
let iref = (9 - v(d))/8200
let iout = (9 - v(y))/2200
let p2 = v(y)*iout
print iref  $ => 1,018 mA
print iout  $ => 1,068 mA
print v(y)  $ => 6,65 V
print p2  $ => 7,10 mW
alter @q2[dtemp] = 1.4
op
let iout_caliente = (9 - v(y))/2200
print iout_caliente  $ => 1,170 mA
.endc
.end
```

Espera una referencia de 1,02 mA (8,35 V en Rref; de 0,97 a 1,07 mA con Rref del 5 %) y una salida de 1,07 mA por el Early, que sube hacia 1,17 mA en unos segundos al calentarse Q2 por su propia disipación. Además, cada milivoltio de diferencia entre tus dos ejemplares añade o quita un 4 %. Toca Q2 con el dedo (unos 5 °C más) y la corriente subirá un 40 %; toca Q1 y bajará. Añade luego 1 kΩ en cada emisor: la copia se vuelve casi exacta y el dedo apenas la mueve.

## Avería

Un compañero usa el espejo para alimentar un LED con una corriente fija. Mide 8,35 V en Rref (1,02 mA, bien), pero 4,6 V en la carga de 2,2 kΩ: el espejo copia 2,1 mA, el doble. Las dos V_BE miden 0,66 V. Si toca Q2, la corriente sube todavía más.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La referencia está bien y las V_BE son iguales porque bases y emisores están unidos: medirlas no delata nada. Con la misma V_BE, un transistor lleva el doble de corriente que otro solo si su I_S es el doble: no son iguales. Es la simulación con doble área de este capítulo (2,05 veces). Lo habitual es que Q2 sea de otra referencia o fabricante, con otro tamaño de chip (mira su cápsula). Que suba al tocarlo es la otra mitad: sin resistencias de emisor, un 8 % por grado.

El arreglo: dos transistores iguales, pegados, y resistencias de emisor; con 1 kΩ, hasta esta pareja copia con un 1,2 % de error. Para precisión de verdad, un operacional que regule la corriente (capítulo 16).
</details>

## Resumen

- **Fuente de corriente** con resistencia de emisor: R_out ≈ r_o·(1 + β·RE/(RE + r_π + R_B)), 2 MΩ con la polarización de referencia.
- **Espejo**: un transistor como diodo fija la V_BE de otro. Errores de 2/β (0,9 %) y de Early (8 % con 9 V); R_out = r_o.
- En discreto copia mal: un 4 % por milivoltio de diferencia de V_BE y un 8 % por grado. Cura: resistencias de emisor y transistores juntos.
- **Par diferencial**: A_d ≈ g_m·RC/2, A_cm ≈ RC/(2R_T), CMRR ≈ g_m·R_T (44 dB con resistencia, 66 dB con espejo en la cola). Su curva es una tanh que satura hacia 100 mV: el *slew rate* y la línea `Bg` del macromodelo.
- **Carga activa**: A_d = g_m·(r_o‖r_o), casi 1500, solo usable con realimentación.
- El LM358: par PNP con Darlington, carga activa, etapa de ganancia con condensador Miller de compensación y salida Darlington NPN más PNP.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el transistor de referencia del espejo tiene que estar conectado como diodo? ¿Qué pasaría si fijaras su base con un divisor?</summary>

Como diodo, Q1 se pone solo la V_BE exacta para la corriente de referencia, sea cual sea su I_S y su temperatura: si fuera pequeña, el colector no tragaría toda la corriente de Rref, su tensión subiría y con ella la base, hasta equilibrarse. Con un divisor, la V_BE quedaría fijada desde fuera y la corriente sería I_S·e^(V_BE/V_T) con la I_S y la temperatura de turno, sin nada que lo corrija.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña un espejo que dé 0,5 mA desde 9 V a una carga cuyo extremo está a +5 V (el colector de Q2 queda a unos 5 V). Calcula Rref y la corriente esperada con los errores de β y de Early.</summary>

Rref = (9 − 0,64)/0,5 mA ≈ 16,7 kΩ: un valor E24 de **16 kΩ** da (9 − 0,64)/16 kΩ ≈ 0,52 mA (V_BE algo menor a 0,5 mA: 0,656 − V_T·ln 2 ≈ 0,64 V). Error de β: ×1/(1 + 2/230) ≈ 0,991. Early: Q2 a 5 V frente a 0,64 V de Q1, ×(1 + 4,36/100,6) ≈ 1,043. Corriente esperada: 0,52 · 0,991 · 1,043 ≈ 0,54 mA. Con 18 kΩ quedaría en unos 0,48 mA. Y en la placa, súmale el 4 % por milivoltio de diferencia entre ejemplares.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone alimentar ocho tiras de LED en paralelo, de unos 20 mA cada una, con un espejo: un transistor de referencia y ocho transistores de salida con las bases unidas, sin resistencias de emisor. ¿Qué pasará?</summary>

Cada transistor disipa unas decenas de milivatios y se calienta distinto. El más caliente conduce más (un 8 % por grado), disipa más y se calienta más: la **deriva térmica** del capítulo 13. Unas tiras brillarán más que otras. Además, la referencia tiene que dar la corriente de ocho bases: con 160 mA y β ≈ 100, 1,6 mA de error. El arreglo es una resistencia de emisor por transistor que haga caer unos cientos de milivoltios (22 Ω con 20 mA, 0,44 V).
</details>
