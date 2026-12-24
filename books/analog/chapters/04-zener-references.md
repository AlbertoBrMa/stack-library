# Zener y referencias de tensión

Un ADC no mide tensiones: mide **proporciones**. El ATmega328P compara la entrada con su referencia (capítulo 16 de *Electrónica digital*), y si la referencia está un 2 % alta, todas las lecturas salen un 2 % bajas, por bien que esté el resto del circuito. Lo mismo vale para un multímetro, para el umbral de un termostato o para el cargador que decide cuándo una batería está llena. En algún sitio de todos ellos hay una tensión que se toma como verdad.

Este capítulo trata de cómo se fabrica esa verdad: el zener y su regulador paralelo, la referencia *bandgap* que hay dentro de casi todos los chips, el TL431 y lo que la referencia le hace a la precisión de un ADC.

## Ruptura zener y ruptura por avalancha

La **ruptura** del capítulo 2 tiene dos mecanismos físicos, con consecuencias opuestas.

- **Efecto zener (túnel)**. Con los dos lados muy dopados, la zona de agotamiento es finísima y el campo eléctrico enorme. Los electrones de la banda de valencia del lado P pueden atravesar la barrera por **efecto túnel** y aparecer en la banda de conducción del lado N, sin necesidad de superarla. Domina en las rupturas por debajo de unos 5 V. Al calentarse, la banda prohibida se estrecha, el túnel se hace más fácil y la tensión de ruptura **baja**: coeficiente de temperatura negativo.
- **Avalancha**. Con dopados menores, la zona de agotamiento es más ancha. Un portador acelerado por el campo gana energía suficiente para arrancar otro par electrón-hueco al chocar, que arranca otros: una cascada. Domina por encima de unos 6 V. Al calentarse, la red vibra más, los portadores chocan antes de ganar energía y hace falta más campo: la tensión **sube**, coeficiente positivo.

A todos se les llama «zener», aunque los de 12 V sean de avalancha. Entre 5 y 6 V conviven los dos y sus derivas casi se cancelan. La hoja de datos de la serie BZX55 de Vishay (documento 85604, tabla *Electrical Characteristics*) lo muestra en su columna TKVZ, en %/K; pasado a milivoltios por grado:

```python
import math

tk = {          # tensión nominal: (TKVZ mínimo, máximo) en %/K, de la hoja de la serie BZX55
    3.3: (-0.08, -0.05),
    5.1: (-0.02, 0.02),
    6.2: (0.03, 0.06),
    12: (0.03, 0.11),
}
for vz, (lo, hi) in tk.items():
    print(f"{vz:>4} V: {vz * lo * 10:+.1f} a {vz * hi * 10:+.1f} mV/K")
```

```text
 3.3 V: -2.6 a -1.7 mV/K
 5.1 V: -1.0 a +1.0 mV/K
 6.2 V: +1.9 a +3.7 mV/K
  12 V: +3.6 a +13.2 mV/K
```

El de 5,1 V, el del libro, queda a ±1 mV/K en el peor caso. Eso es la mejor deriva de la serie, y aun así son ±30 mV entre una mañana fría y una tarde de verano dentro de una caja. Ten en cuenta otra columna de la misma tabla: la tensión del BZX55C5V1 a 5 mA está garantizada **entre 4,8 y 5,4 V**, un ±6 %. Un zener es estable con la temperatura (si eliges bien la tensión), pero no es preciso.

## El regulador paralelo

El montaje clásico es una resistencia en serie desde una tensión mayor y el zener en paralelo con la carga. La resistencia fija una corriente total; el zener se queda con la que la carga no usa y, mientras le llegue la suficiente, mantiene la tensión casi constante:

![Esquema eléctrico del regulador paralelo. Desde el terminal ent, la resistencia R1 de 270 Ω llega a la línea de salida, que termina en el terminal sal. Entre esa línea y la de 0 V están en paralelo el zener DZ de 5,1 V, con el cátodo arriba (hacia sal) y el ánodo a 0 V, y la carga RL.](figures/04-zener-regulator.svg "Regulador paralelo con zener: R1 en serie y DZ en paralelo con la carga")

El diseño parte del caso peor: **tensión de entrada mínima con la carga máxima**, que es cuando menos corriente le queda al zener. Hay que dejarle una corriente mínima para que siga en la zona de ruptura: la hoja del BZX55 especifica su resistencia dinámica a 5 mA (como mucho 35 Ω) y en el codo, a 1 mA (como mucho 550 Ω); por debajo de 1 mA, la tensión cae deprisa. Para una pila de 9 V que se gastará hasta 7 V y una carga de hasta 5 mA:

```python
vz, iz_min, il_max = 5.1, 1e-3, 5e-3
vin_min, vin_max = 7.0, 9.5            # pila gastada y pila nueva
r_max = (vin_min - vz) / (il_max + iz_min)
print(round(r_max))  # => 317
r = 270                                # valor E12 por debajo, con margen
iz_peor = (vin_min - vz) / r - il_max
print(f"{iz_peor * 1000:.1f} mA")  # => 2.0 mA
iz_vacio = (vin_max - vz) / r          # pila nueva, sin carga: todo por el zener
print(f"{iz_vacio * 1000:.1f} mA, {vz * iz_vacio * 1000:.0f} mW")  # => 16.3 mA, 83 mW
```

El otro caso extremo, **entrada máxima sin carga**, fija la potencia del zener: 83 mW, lejos de los 500 mW de la hoja de datos. Pero fíjate en lo que significa: con la pila nueva y nada conectado, el circuito gasta 16 mA calentando el zener. Un regulador paralelo **consume siempre** el máximo, use la carga lo que use.

### Cuánto regula

El zener en ruptura se comporta como una fuente de tensión V_Z con una resistencia pequeña en serie, la **resistencia dinámica** r_z (la pendiente de su curva). Con ese modelo lineal, el circuito es un divisor de Thévenin (capítulo 10 de *Circuitos*) y sus dos cifras de mérito salen solas:

- **Regulación de línea**: cuánto se mueve la salida cuando se mueve la entrada, `ΔV_sal/ΔV_ent ≈ r_z/(R + r_z)`.
- **Regulación de carga**: cuánto baja la salida por cada miliamperio que pide la carga, `ΔV_sal/ΔI_L ≈ −(R ∥ r_z)`.

```python
def paralelo(a, b):
    return a * b / (a + b)

for rz in (9, 35):                     # el del modelo a unos 5 mA, el máximo de la hoja
    linea = rz / (r + rz)
    carga = paralelo(r, rz)
    print(rz, f"línea {linea * 1000:.0f} mV/V", f"carga {carga:.1f} mV/mA")
```

```text
9 línea 32 mV/V carga 8.7 mV/mA
35 línea 115 mV/V carga 31.0 mV/mA
```

El modelo DZ5V1 del libro tiene unos 9 Ω de resistencia dinámica a 5 mA, mejor que el máximo garantizado (35 Ω): es un ejemplar «bueno». La simulación, con los casos de diseño (antes, la biblioteca de modelos del libro, que se explica en los capítulos 2, 5, 6 y 17):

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

```spice
Regulador paralelo con zener de 5,1 V y 270 ohmios
.include modelos.lib
V1 ent 0 9
R1 ent sal 270
DZ 0 sal DZ5V1
RL sal 0 1k
.control
op
print v(sal)  $ => 5,133 V
alter RL 10meg
op
print v(sal)  $ => 5,155 V
alter RL 1k
alter V1 dc=7
op
let izmin = (v(ent)-v(sal))/270 - v(sal)/1k
print v(sal)  $ => 5,068 V
print izmin  $ => 2,09 mA
alter V1 dc=9.5
alter RL 10meg
op
let pz = v(sal)*(v(ent)-v(sal))/270
print pz  $ => 82,9 mW
.endc
.end
```

Quitar la carga de 1 kΩ (5,1 mA) sube la salida 22 mV, y bajar la entrada de 9 a 7 V con carga la baja 65 mV, del orden de lo que predicen las fórmulas con 9 Ω (la r_z real cambia con la corriente: es menor a 14 mA y mayor a 2 mA). En el peor caso de la hoja (35 Ω), multiplica esas cifras por tres o cuatro.

## Por qué un zener no es una fuente de alimentación

El regulador paralelo funciona para referencias y cargas de pocos miliamperios, y sus límites salen de lo anterior:

- **Rendimiento**: la corriente que no usa la carga se quema en el zener; con carga pequeña, casi todo es calor.
- **Corriente máxima**: si la carga pide más de `(V_ent − V_Z)/R`, el zener sale de la ruptura y la salida es un divisor (la avería). Bajar R sube el consumo en vacío.
- **Precisión**: ±6 % de fábrica, milivoltios por miliamperio de carga y la deriva térmica. Además, la avalancha es ruidosa.

Para alimentar un circuito se usa un regulador lineal o conmutado (el libro previsto *Electrónica de potencia*), y la referencia que lleva dentro casi siempre es la siguiente.

## La referencia *bandgap* por dentro

La idea es de las más bonitas de la electrónica analógica. Del capítulo 2 sabes que la tensión base-emisor de un transistor (una unión PN) **baja** unos 2 mV por grado. Ahora toma dos transistores iguales a **distinta densidad de corriente**, uno con 1 mA y otro con 0,1 mA. Por Shockley, la diferencia entre sus V_BE vale:

```text
ΔV_BE = V_T · ln(I1/I2) = (k·T/q) · ln 10
```

Esa diferencia **sube** con la temperatura, proporcional a T (se la llama PTAT, *proportional to absolute temperature*), y no depende de I_S, que es lo que varía entre ejemplares y con la temperatura. Si sumas V_BE (que baja) y K veces ΔV_BE (que sube) con el K justo, las dos derivas se cancelan. El resultado cae siempre cerca de **1,2 V**, el valor de la banda prohibida del silicio extrapolado al cero absoluto; de ahí el nombre.

Un circuito de idea, con dos Q2N3904 conectados como diodos y fuentes de corriente ideales, para medir las dos pendientes con un barrido de temperatura:

```spice
Bandgap, paso 1: las dos derivas
.include modelos.lib
I1 0 b1 1m
Q1 b1 b1 0 Q2N3904
I2 0 b2 0.1m
Q2 b2 b2 0 Q2N3904
.control
dc temp -20 80 1
let dvbe = v(b1) - v(b2)
meas dc vbe27 find v(b1) at=27
meas dc d27 find dvbe at=27
meas dc vbe17 find v(b1) at=17
meas dc vbe37 find v(b1) at=37
meas dc d17 find dvbe at=17
meas dc d37 find dvbe at=37
let pvbe = (vbe37 - vbe17)/20*1000
let pdelta = (d37 - d17)/20*1000
let k = -pvbe/pdelta
print vbe27  $ => 0,6556 V
print d27  $ => 60,1 mV
print pvbe  $ => -1,773
print pdelta  $ => 0,1994
print k  $ => 8,89
.endc
.end
```

V_BE baja 1,77 mV/°C; ΔV_BE sube 0,199 mV/°C, que es justo `k·ln 10/q`:

```python
print(round(1.380649e-23 * math.log(10) / 1.602176634e-19 * 1000, 4), "mV/K")  # => 0.1984 mV/K
print(round(0.6556 + 8.89 * 0.0601, 3), "V")  # => 1.19 V
```

Hace falta multiplicar ΔV_BE por 8,89. En un chip lo hacen resistencias en una relación fija y un amplificador (las topologías de Widlar y Brokaw son las clásicas); aquí, para ver la idea, una fuente de comportamiento (`B`):

```spice
Bandgap, paso 2: la suma compensada
.include modelos.lib
I1 0 b1 1m
Q1 b1 b1 0 Q2N3904
I2 0 b2 0.1m
Q2 b2 b2 0 Q2N3904
Bref ref 0 V=v(b1) + 8.89*(v(b1)-v(b2))
Rref ref 0 1meg
.control
dc temp -20 80 1
meas dc v27 find v(ref) at=27
meas dc vmax max v(ref)
meas dc vmin min v(ref)
meas dc vbem20 find v(b1) at=-20
meas dc vbe80 find v(b1) at=80
let variacion = (vmax - vmin)*1000
let variacionbe = (vbem20 - vbe80)*1000
print v27  $ => 1,1896 V
print variacion  $ => 1,17
print variacionbe  $ => 177
.endc
.end
```

Entre −20 y 80 °C, V_BE se mueve 177 mV y la suma, 1,2 mV: unas 10 ppm/K, cien veces mejor que el zener de 5,1 V. Queda la curvatura de V_BE, y en un chip real se añaden el emparejamiento de transistores y resistencias y el offset del amplificador. Por eso la referencia interna de 1,1 V del ATmega328P va de 1,0 a 1,2 V entre chips (capítulo 16 de *Electrónica digital*): es estable, pero cada ejemplar tiene su propio valor y hay que calibrarla.

## El TL431: un zener ajustable

El TL431 es una *bandgap* de 2,5 V con un amplificador y un transistor de salida en tres patas, que se usa como **zener programable**: absorbe corriente por el cátodo hasta que su patilla de referencia vale V_ref (TI, TL431, TL432, documento SLVS543S). Con un divisor desde el cátodo:

![Esquema eléctrico del TL431 como zener ajustable. Desde el terminal ent, la resistencia R3 (que viene de la alimentación) llega al cátodo del TL431 y al terminal sal, donde está V_KA. El TL431 se dibuja como un zener con el cátodo arriba y el ánodo a 0 V, y con una tercera patilla, ref, a un lado. Desde sal baja el divisor R1 de 6,49 kΩ y R2 de 10 kΩ hasta 0 V, y el punto medio del divisor va a la patilla ref.](figures/04-tl431.svg "El TL431 con el divisor R1-R2 desde el cátodo hasta su patilla de referencia")

```text
V_KA = V_ref · (1 + R1/R2) + I_ref · R1
```

Las cifras de la tabla 6.5 (*Electrical Characteristics, TL431C*, a 25 °C): V_ref de 2440 a 2550 mV (2495 típica), I_ref de 2 µA típica y 4 µA máxima, corriente mínima de regulación de 1 mA como máximo, impedancia dinámica de 0,2 Ω típica y 0,5 Ω máxima, cátodo hasta 36 V y entre 1 y 100 mA. Las versiones A y B reducen la tolerancia al 1 % y al 0,5 %. Para una referencia de unos 4,1 V con resistencias del 1 %:

```python
vref_min, vref_typ, vref_max = 2.440, 2.495, 2.550   # TL431C
iref = 2e-6
r1, r2 = 6.49e3, 10e3                                 # E96, del 1 %

def vka(vref):
    return vref * (1 + r1 / r2) + iref * r1

print(round(vka(vref_typ), 3))  # => 4.127
print(round(vka(vref_min), 3), round(vka(vref_max), 3))  # => 4.037 4.218
print(f"{0.5 / 35:.3f}")  # => 0.014
```

Sale 4,13 V típicos, ±2 % por el chip (más las resistencias). La ventaja sobre el zener es la última línea: 0,5 Ω de impedancia dinámica como máximo frente a 35 Ω, porque el amplificador interno corrige la tensión. R3 se calcula como la del zener, dejando al menos 1 mA. Muchos cargadores USB llevan un TL431 fijando su tensión de salida.

## La referencia limita la precisión del ADC

Volviendo al principio: el ADC del ATmega da `ADC = V_ent · 1024 / V_ref` (capítulo 16 de *Electrónica digital*). Un error relativo en la referencia es el mismo error relativo en **todas** las lecturas, y a plena escala se traduce en LSB:

```python
fuentes = {                              # tolerancia relativa de la referencia
    "AVCC de un USB (4,75-5,25 V)": 0.05,
    "interna de 1,1 V (1,0-1,2 V)": 0.09,
    "TL431C (2440-2550 mV)": 0.022,
    "TL431B (±0,5 %)": 0.005,
}
for nombre, tol in fuentes.items():
    print(f"{nombre}: ±{tol * 1023:.0f} LSB a plena escala")
```

```text
AVCC de un USB (4,75-5,25 V): ±51 LSB a plena escala
interna de 1,1 V (1,0-1,2 V): ±92 LSB a plena escala
TL431C (2440-2550 mV): ±23 LSB a plena escala
TL431B (±0,5 %): ±5 LSB a plena escala
```

Con la referencia AVCC sin calibrar, el error (±51 LSB) es cincuenta veces el escalón del ADC: la resolución de 10 bits sobra si no corriges la referencia. Tres salidas, que el libro irá usando:

- **Calibrar**: si la referencia es estable aunque no sea exacta (la interna de 1,1 V, un TL431C), basta medirla una vez y guardar su valor (capítulo 27).
- **Medir de forma ratiométrica**: si el sensor (un puente, un potenciómetro, una NTC con su divisor) se alimenta de la **misma** tensión que hace de referencia, el error se cancela, porque los dos cambian juntos (capítulo 26).
- **Una referencia externa en AREF**, que en el ATmega no puede superar AVCC: un zener de 5,1 V no vale con 5 V de alimentación, y uno de 4,7 V es estable pero impreciso; un TL431 a 4,1 V es una buena opción barata.

## En la mesa

Monta el regulador del ejemplo: pila de 9 V, 270 Ω y el zener de 5,1 V (banda del cátodo hacia la salida), y como carga resistencias de 1 kΩ, 470 Ω y 330 Ω, una cada vez. Mide la tensión de la pila con el circuito conectado, la salida y la tensión en la resistencia de 270 Ω, de la que sacas la corriente total. Lo que da la simulación con la pila a 9,0 V:

```spice
Regulador zener en la mesa con varias cargas
.include modelos.lib
V1 ent 0 9
R1 ent sal 270
DZ 0 sal DZ5V1
RL sal 0 1k
.control
op
print v(sal)  $ => 5,133 V
alter RL 470
op
print v(sal)  $ => 5,104 V
alter RL 330
op
print v(sal)  $ => 4,950 V
.endc
.end
```

Con 1 kΩ y 470 Ω la salida apenas se mueve; con 330 Ω la carga pide `5,1/330 ≈ 15,5 mA`, más de los `(9 − 5,1)/270 ≈ 14,4 mA` que da la resistencia, y la salida es el divisor `9 · 330/600 = 4,95 V`. Qué esperar de verdad: tu zener puede estar entre 4,8 y 5,4 V, así que el valor absoluto puede diferir unos 0,3 V; lo que debe salir parecido es que con 470 Ω la salida baje solo unas decenas de milivoltios y que con 330 Ω deje de regular o quede al borde (según tu zener y tu pila).

## Avería

Un montaje del regulador para alimentar un sensor de 1 kΩ (unos 5 mA) da 5,09 V sin el sensor, pero **4,09 V** con él conectado. La pila marca 9,0 V con todo conectado y el zener, medido aparte con la prueba de diodo, conduce en un sentido y no en el otro. En la resistencia serie caen 4,9 V.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

En vacío la salida está bien, así que el zener funciona. Con carga, la salida cae casi un voltio: el zener ha salido de la ruptura y la salida es un divisor. La corriente total sale de la resistencia serie, 4,9 V entre su valor; y la carga a 4,09 V consume 4,09 mA. Si la resistencia fuera de 270 Ω, por ella pasarían 18 mA y en ella caerían 3,9 V, no 4,9. Con 4,9 V y unos 4,1 mA por ella (el zener ya no se lleva nada), vale unos **1,2 kΩ**: alguien leyó «marrón-rojo-rojo» (1,2 kΩ) donde debía ir «rojo-violeta-marrón» (270 Ω), o calculó la resistencia para la carga que no era.

Simulado:

```spice
Regulador zener con la resistencia serie equivocada
.include modelos.lib
V1 ent 0 9
R1 ent sal 1.2k
DZ 0 sal DZ5V1
RL sal 0 1k
.control
op
print v(sal)  $ => 4,091 V
alter RL 10meg
op
print v(sal)  $ => 5,087 V
.endc
.end
```

Con 1,2 kΩ, la resistencia solo puede dar `(9 − 5,1)/1200 ≈ 3,25 mA`, menos de lo que pide el sensor. La regla al revisar un regulador paralelo: calcula `(V_ent_mín − V_Z)/R` y compárala con la carga máxima más 1 mA para el zener. Si no llega, la salida no es 5,1 V con carga, por bien que se vea en vacío.
</details>

## Resumen

- Por debajo de unos 5 V domina la ruptura por efecto túnel (coeficiente de temperatura negativo) y por encima de unos 6 V la avalancha (positivo); los zener de 5–6 V derivan muy poco, pero el BZX55C5V1 tiene ±6 % de tolerancia.
- Regulador paralelo: R se calcula con la entrada mínima y la carga máxima más una corriente mínima para el zener; la potencia del zener, con la entrada máxima sin carga.
- Regulación de línea ≈ r_z/(R + r_z) y de carga ≈ R ∥ r_z. El regulador paralelo consume siempre el máximo y no da más corriente que (V_ent − V_Z)/R.
- Una *bandgap* suma una V_BE (que baja con T) y K veces ΔV_BE de dos uniones a distinta densidad de corriente (que sube, PTAT): sale ~1,2 V con deriva casi nula.
- El TL431 es un zener ajustable de V_ref a 36 V, con 0,5 Ω de impedancia dinámica como máximo frente a decenas de ohmios de un zener.
- El error de la referencia es el error de todas las lecturas del ADC: se combate calibrando, midiendo de forma ratiométrica o con una referencia externa.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué, si quieres una referencia estable con la temperatura, conviene elegir un zener de 5,1 o 5,6 V antes que uno de 3,3 V o de 12 V? ¿Hay alguna forma de compensar uno de 6,2 V?</summary>

Porque hacia 5–6 V conviven el efecto túnel (coeficiente negativo) y la avalancha (positivo) y se compensan: la hoja del BZX55 da ±0,02 %/K para el de 5,1 V frente a −0,08…−0,05 %/K para el de 3,3 V y hasta +0,11 %/K para el de 12 V.

Uno de 6,2 V tiene +1,9 a +3,7 mV/K. Un diodo normal en directa, en serie con él, aporta unos −2 mV/K (capítulo 2): la suma, unos 6,8 V, deriva mucho menos. Así se hacían las «referencias zener compensadas» de antes de las *bandgap*: la misma idea de sumar una deriva positiva y una negativa.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña un regulador paralelo con el zener de 5,1 V para un sensor que consume entre 2 y 8 mA, alimentado desde un USB de 5 V... ¿Por qué es imposible? ¿Y desde 12 V (entre 11 y 13 V)?</summary>

Desde 5 V es imposible: el zener necesita una tensión de entrada **mayor** que la suya para que R tenga algo que caer. Con 5 V de entrada no llega ni a la ruptura.

Desde 12 V: `R ≤ (11 − 5,1)/(8 mA + 1 mA) = 656 Ω`; con margen, 560 Ω (E12). Peor caso de potencia, 13 V con 2 mA de sensor: `(13 − 5,1)/560 ≈ 14,1 mA` en total, 12,1 mA por el zener (62 mW) y 111 mW en la resistencia (una de 1/4 W sirve). Y gasta siempre unos 14 mA.
</details>

<details class="ej" markdown="1">
<summary>3. Una placa con un ATmega mide la tensión de una batería con la referencia AVCC y la alimentación de un USB. El cliente dice que «la lectura cambia según el cargador». ¿Por qué? Propón dos soluciones.</summary>

Con AVCC como referencia, la lectura es `V_bat · 1024 / AVCC`. La batería no cambia al cambiar de cargador, pero AVCC sí: un USB puede dar entre 4,75 y 5,25 V, y una diferencia de 0,25 V son un 5 %, unos 50 LSB a plena escala. No es ruido: es la referencia.

Soluciones: una referencia que no dependa de la alimentación, como la interna de 1,1 V (con un divisor que deje la batería por debajo de 1,1 V, y calibrando su valor real) o un TL431 en AREF; o medir también la interna con AVCC como referencia (el canal 14 del capítulo 16 de *Electrónica digital*) y despejar AVCC en cada lectura. La medida ratiométrica no sirve: la batería no se alimenta de AVCC.
</details>
