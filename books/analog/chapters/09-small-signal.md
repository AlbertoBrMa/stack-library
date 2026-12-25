# El modelo de pequeña señal

El capítulo 8 dejó el amplificador de referencia polarizado: el Q2N3904 en el centro de la zona activa, con unos 0,69 mA de colector y el colector a unos 5,8 V. Ahora toca la pregunta para la que existe: si a la base le llega una señal de unos milivoltios, ¿cuánto sale por el colector? El transistor es exponencial, pero si la señal es lo bastante pequeña la curva se confunde con su tangente y el transistor se comporta como un circuito lineal.

Ese circuito lineal es el **modelo de pequeña señal**. Al terminar sabrás calcular a mano la ganancia y la impedancia de entrada, y entenderás por qué la ganancia depende de la corriente de reposo y no de β, por qué quitar el condensador de emisor la hunde de 80 a 3 a cambio de estabilidad (la semilla del capítulo 15) y cuánta señal cabe antes de que la distorsión se note.

## Linealizar: la exponencial y su tangente

En zona activa, la corriente de colector sigue a la tensión base-emisor con la ley del diodo (capítulos 2 y 5): I_C = I_S · e^(V_BE/V_T). Separa la tensión en su parte de reposo y una señal pequeña, V_BE = V_BEQ + v_be. Entonces I_C = I_CQ · e^(v_be/V_T), y si v_be es mucho menor que V_T, e^x ≈ 1 + x:

```text
i_c ≈ I_CQ · v_be / V_T = g_m · v_be        con  g_m = I_CQ / V_T
```

La corriente de señal es proporcional a la tensión de señal: el transistor se ha vuelto una **transconductancia**. ¿Cuánto vale «mucho menor»? Mira la corriente real frente a la recta para el punto de trabajo del capítulo 8:

```python
import math

VT = 1.380649e-23 * 300.15 / 1.602176634e-19   # kT/q a 27 °C
IC = 0.69e-3
print(round(VT * 1000, 2))  # => 25.86
for v in (1e-3, 5e-3, 10e-3):
    sube = IC * (math.exp(v / VT) - 1)
    baja = IC * (math.exp(-v / VT) - 1)
    recta = IC * v / VT
    print(f"{v*1000:.0f} mV: +{sube*1e6:.1f} µA / {baja*1e6:.1f} µA (recta ±{recta*1e6:.1f} µA)")
```

```text
1 mV: +27.2 µA / -26.2 µA (recta ±26.7 µA)
5 mV: +147.2 µA / -121.3 µA (recta ±133.4 µA)
10 mV: +325.7 µA / -221.3 µA (recta ±266.8 µA)
```

Con 1 mV, las dos semiondas casi coinciden con la recta. Con 10 mV, la positiva crece un 47 % más que la negativa: la salida ya no es una copia de la entrada. Esa asimetría es **distorsión de segundo armónico**, y la medirás al final del capítulo. Un transistor solo es «lineal» para señales de base de unos pocos milivoltios.

## Los tres parámetros: g_m, r_π y r_o

Del punto de trabajo salen tres números, y los tres dependen de la corriente de reposo:

- **g_m = I_C/V_T**: no depende del ejemplar ni de β: con 1 mA, 38,7 mS en cualquier bipolar de silicio. Es su gran ventaja frente al MOSFET (capítulo 6).
- **r_π = β/g_m**: la resistencia entre base y emisor: la base solo se lleva 1/β de la corriente, así que parece β veces mayor que 1/g_m. Aquí β es la de pequeña señal, h_fe en las hojas de datos.
- **r_o = (V_A + V_CE)/I_C**: el efecto Early (capítulo 5) visto como una resistencia en paralelo con la salida.

Con β = 230 (el del modelo a 0,69 mA), V_A = 100 V y V_CE ≈ 5,06 V:

```python
beta, VA, VCE = 230, 100, 5.06
gm = IC / VT
rpi = beta / gm
ro = (VA + VCE) / IC
print(round(gm * 1000, 2), round(rpi), round(ro / 1000))  # => 26.68 8622 152
```

Es decir, g_m ≈ 26,7 mS, r_π ≈ 8,6 kΩ y r_o ≈ 152 kΩ. La hoja de datos del 2N3904 (onsemi, documento 2N3903/D, tabla *Small-Signal Characteristics*, a 1 mA y 10 V) garantiza una h_fe entre 100 y 400 y una admitancia de salida h_oe entre 1 y 40 µS (r_o entre 25 kΩ y 1 MΩ): el modelo cae dentro, tu ejemplar puede estar en cualquier punto.

## El modelo híbrido-π

Con esos tres elementos, el transistor se dibuja así para la señal:

![Esquema eléctrico del modelo híbrido-π. Entre el terminal de base (b) y la línea de emisor (e) está la resistencia r_π; la tensión en ella es v_be, con el positivo en la base. Entre el terminal de colector (c) y la línea de emisor están, en paralelo, una fuente de corriente controlada de valor g_m·v_be, con la flecha hacia abajo (la corriente entra por el colector y sale por el emisor), y la resistencia r_o. Las dos mitades solo comparten el emisor.](figures/09-hybrid-pi.svg "El modelo híbrido-π: r_π en la entrada, g_m·v_be y r_o en la salida")

Es el **modelo híbrido-π**; a frecuencias altas se le añaden dos condensadores, C_π y C_μ, protagonistas del capítulo 11. Para usarlo, el resto del esquema se pasa a «pequeña señal» con dos reglas que salen de la superposición (capítulo 10 de *Circuitos*):

1. Las **fuentes de continua** se apagan: la de 9 V pasa a ser un cortocircuito a masa. Para la señal, R1 y RC acaban conectadas a masa.
2. Los **condensadores grandes** son cortocircuitos a la frecuencia de la señal: 10 µF tienen 16 Ω de reactancia a 1 kHz, 100 µF tienen 1,6 Ω.

El amplificador de referencia queda así:

![Esquema eléctrico del amplificador de referencia en pequeña señal. A la izquierda, entre el terminal vin y la masa, están en paralelo R1 de 56 kΩ, R2 de 10 kΩ y r_π; el nudo de arriba es la base (b), y el emisor (e) está a masa por CE. A la derecha, entre el colector (c) y la masa, están en paralelo la fuente de corriente controlada g_m·v_be (flecha hacia abajo), r_o, RC de 4,7 kΩ y RL de 10 kΩ; el nudo de arriba es la salida, vout.](figures/09-small-signal-amplifier.svg "El amplificador de referencia en pequeña señal: la fuente de 9 V y los condensadores, en cortocircuito")

El emisor está a masa a través de CE, así que v_be = v_in y la corriente g_m·v_in cae por RC, RL y r_o en paralelo. Con el signo menos porque la corriente que entra en el colector hace bajar su tensión:

```text
A_v = v_out / v_in = −g_m · (RC ‖ RL ‖ r_o)
```

```python
def par(*rs):
    return 1 / sum(1 / r for r in rs)

RC, RL, RE, R1, R2 = 4.7e3, 10e3, 1e3, 56e3, 10e3
av = gm * par(RC, RL, ro)
print(round(av, 1), round(20 * math.log10(av), 1))  # => 83.5 38.4
```

Unas 83 veces, 38,4 dB, invirtiendo la señal. Fíjate en lo que **no** aparece: β. La ganancia depende de g_m, es decir, de la corriente de reposo, que la polarización del capítulo 8 fija casi sin depender de β.

La **impedancia de entrada** es R1‖R2‖r_π, unos 4,3 kΩ: una fuente con mucha resistencia interna, como una cápsula piezoeléctrica, perdería buena parte de su señal (el efecto de carga del capítulo 1).

## La comprobación en ngspice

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

ngspice deja los parámetros de pequeña señal en `@q1[gm]`, `@q1[gpi]` (1/r_π) y `@q1[go]` (1/r_o). El análisis `ac` hace lo mismo que tú a mano: linealiza alrededor del `op` y resuelve con fasores (capítulo 21 de *Circuitos*); con una fuente de amplitud 1, `v(out)` es la ganancia. Luego `alter` deja CE en 1 pF, como si lo arrancaras:

```spice
Amplificador de referencia: pequeña señal con y sin desacoplo de emisor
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
Cout c out 10u
RL out 0 10k
.control
op
let gm = @q1[gm]
let rpi = 1/@q1[gpi]
let ro = 1/@q1[go]
print @q1[ic]  $ => 0,690 mA
print v(c)  $ => 5,76 V
print gm  $ => 26,5 mS
print rpi  $ => 8,96 kOhm
print ro  $ => 151 kOhm
ac lin 1 1k 1k
let av = mag(v(out))
let zin = mag(1/i(vin))
print av  $ => 82,3
print zin  $ => 4,38 kOhm
alter CE = 1p
ac lin 1 1k 1k
let av2 = mag(v(out))
let zin2 = mag(1/i(vin))
print av2  $ => 3,06
print zin2  $ => 8,20 kOhm
.endc
.end
```

82,3 frente a 83,5 a mano: la diferencia sale de la resistencia de base interna del modelo y de su β de pequeña señal (237, no 230). Un 1,5 %, enterrado en la mesa bajo la tolerancia de las resistencias.

## Sin condensador de emisor: ganancia a cambio de estabilidad

Quita CE y la señal ve RE entera en el emisor. Ahora v_be ya no es v_in: la corriente de señal sube por RE y levanta el emisor, que «persigue» a la base. Con el híbrido-π, la base ve r_π más RE multiplicada por (β + 1), y la ganancia queda:

```text
A_v = −β·(RC‖RL) / (r_π + (β+1)·RE)  ≈  −(RC‖RL) / (1/g_m + RE)  ≈  −(RC‖RL) / RE
```

```python
av_sin = beta * par(RC, RL) / (rpi + (beta + 1) * RE)
print(round(av_sin, 2))  # => 3.07
print(round(par(R1, R2, rpi)), round(par(R1, R2, rpi + (beta + 1) * RE)))  # => 4276 8195
```

De 83 a 3, como en la simulación. Parece absurdo, pero mira la última aproximación: la ganancia ya no depende de g_m, β ni la temperatura, solo del cociente de **dos resistencias**. Si el transistor se calienta y g_m sube un 10 %, la ganancia con CE sube un 10 %; sin CE, menos de un 0,5 %. Y la distorsión de la sección anterior se reduce en la misma proporción en que cae la ganancia, porque el emisor corrige la no linealidad de la unión. De paso, la impedancia de entrada casi se duplica.

Lo que ha pasado es que una parte de la salida (la corriente de colector, convertida en tensión en RE) se resta de la entrada. Eso es **realimentación negativa**, y el capítulo 15 la convierte en la herramienta central del diseño analógico: cambiar ganancia sobrante por precisión. El término medio habitual es dejar sin desacoplar solo una parte de RE (el ejercicio 2).

## Cuánta señal es «pequeña»: distorsión y recorte

Un `tran` de diez periodos y la serie de Fourier de la salida, calculada con medias del producto por un seno y un coseno (`linearize` reparte antes los puntos a intervalos iguales), dan la **distorsión de segundo armónico**: su amplitud dividida por la de la fundamental. La orden `fourier` de ngspice imprime una tabla con la THD, pero no deja el resultado en una variable:

```spice
Distorsión del amplificador de referencia con 1, 5, 20 y 50 mV
.include modelos.lib
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RC vcc c 4.7k
RE e 0 1k
CE e 0 100u
Q1 c b e Q2N3904
Cin in b 10u
Vin in 0 dc 0 sin(0 1m 1k)
Cout c out 10u
RL out 0 10k
.control
let const.k = 0
let const.hd2 = vector(4)
foreach amp 1m 5m 20m 50m
  alter @vin[sin] = [ 0 $amp 1k ]
  tran 1u 20m 10m 1u
  linearize v(out)
  let w = 2*pi*1k*time
  let v = v(out) - mean(v(out))
  let h1 = 2*sqrt(mean(v*cos(w))^2 + mean(v*sin(w))^2)
  let h2 = 2*sqrt(mean(v*cos(2*w))^2 + mean(v*sin(2*w))^2)
  let const.hd2[const.k] = 100*h2/h1
  let const.k = const.k + 1
end
setplot const
print hd2[0]  $ => 0,897 %
print hd2[1]  $ => 4,49 %
print hd2[2]  $ => 17,6 % ±2 %
print hd2[3]  $ => 40,0 % ±2 %
.endc
.end
```

Los resultados se guardan en un vector del plot `const`, que sobrevive a cada nuevo `tran`. Un 0,9 % con 1 mV, un 4,5 % con 5 mV, un 18 % con 20 mV y un 40 % con 50 mV. La cuenta a mano: el segundo armónico vale aproximadamente v_be/(4·V_T), un 1 % por milivoltio. Con 50 mV la salida pediría 4 V de pico y choca además con la saturación (el colector no baja del emisor) y el corte. Para audio se pide menos del 0,1 %: este amplificador solo lo da con fracciones de milivoltio, y por eso se le pone realimentación (la RE sin desacoplar o un operacional, en la parte III).

## En la mesa

Monta el amplificador de referencia del capítulo 8 y comprueba la ganancia. El problema práctico es la señal: un generador de funciones normal no da 5 mV limpios. Ponle detrás un **atenuador** de 100 a 1: 10 kΩ en serie y 100 Ω a masa. El generador, a 1 kHz y 1 V pico a pico; el atenuador deja unos 10 mV pico a pico en la entrada.

![Esquema eléctrico del atenuador. El generador (1 Vpp, 1 kHz), con un borne a masa, alimenta la resistencia Ra de 10 kΩ, que llega al nudo in. De in baja la resistencia Rb de 100 Ω a masa, y en serie sigue el condensador Cin de 10 µF hasta la base b del amplificador. La línea de masa sigue hasta la masa del amplificador.](figures/09-attenuator.svg "Atenuador 1:100 (Ra y Rb) entre el generador y la entrada del amplificador")

Mide con el osciloscopio la entrada (`in`, sonda en ×1 o con el canal en la escala más sensible) y la salida sobre la carga de 10 kΩ, y el emisor. La simulación, con los 50 Ω del generador:

```spice
En la mesa: generador, atenuador 1:100 y amplificador de referencia
.include modelos.lib
Vgen g0 0 dc 0 sin(0 0.5 1k)
Rgen g0 g 50
Ra g in 10k
Rb in 0 100
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RC vcc c 4.7k
RE e 0 1k
CE e 0 100u
Q1 c b e Q2N3904
Cin in b 10u
Cout c out 10u
RL out 0 10k
.control
tran 2u 30m 20m 2u
meas tran inmax max v(in)
meas tran inmin min v(in)
meas tran omax max v(out)
meas tran omin min v(out)
meas tran emax max v(e)
meas tran emin min v(e)
let vin_pp = inmax - inmin
let vout_pp = omax - omin
let ve_pp = emax - emin
print vin_pp  $ => 9,63 mV
print vout_pp  $ => 791 mV
print ve_pp  $ => 0,40 mV ±0,05
alter CE = 1p
tran 2u 30m 20m 2u
meas tran omax2 max v(out)
meas tran omin2 min v(out)
meas tran emax2 max v(e)
meas tran emin2 min v(e)
let vout_sin_ce = omax2 - omin2
let ve_sin_ce = emax2 - emin2
print vout_sin_ce  $ => 29,8 mV
print ve_sin_ce  $ => 9,37 mV
.endc
.end
```

Espera unos 9,6 mV pico a pico a la entrada, unos 0,79 V a la salida, en oposición de fase, y casi nada en el emisor (0,4 mV: CE lo sujeta). Las últimas líneas repiten la medida sin CE, para la avería. ¿Cuánto puede variar en tu montaje? Con resistencias del 5 % y la h_fe de la hoja de datos (entre 100 y 400), un Monte Carlo con las fórmulas de este capítulo y del 8:

```python
import random

random.seed(9)
def ganancia(r1, r2, rc, re, b, vbe=0.645):
    vth = 9 * r2 / (r1 + r2)
    rth = par(r1, r2)
    ic = b * (vth - vbe) / (rth + (b + 1) * re)
    vce = 9 - ic * rc - ic * (b + 1) / b * re
    return ic / VT * par(rc, RL, (VA + vce) / ic)

t = lambda x, p=0.05: x * random.uniform(1 - p, 1 + p)
gs = [ganancia(t(R1), t(R2), t(RC), t(RE), random.uniform(100, 400)) for _ in range(500)]
print(round(min(gs)), round(max(gs)))  # => 65 99
```

Entre 65 y 99 veces. Si el osciloscopio no resuelve bien los 10 mV de la entrada, mide el generador y divide entre 100. Sube luego a 3 y 5 V pico a pico (30 y 50 mV de entrada): las crestas negativas se estiran y las positivas se achatan, y si el osciloscopio tiene FFT verás crecer el pico de 2 kHz.

## Avería

Un compañero ha montado el mismo amplificador y obtiene una ganancia de 3: con 9,6 mV pico a pico en la entrada, unos 30 mV a la salida. Sin señal mide, con el multímetro, V_B = 1,34 V, V_E = 0,69 V y V_C = 5,76 V. Con señal, el osciloscopio en el emisor muestra unos 9 mV pico a pico, en fase con la entrada.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Las tensiones de continua son las del capítulo 8: la polarización está bien, así que el fallo es de alterna. La pista es el emisor: con CE funcionando está a masa para la señal (0,4 mV en la simulación); aquí persigue a la base, y la ganancia de 3 es justo la de −(RC‖RL)/(1/g_m + RE). **CE no hace su trabajo**: está abierto (una pata sin soldar, un contacto flojo en la placa de prototipos) o es mucho menor de lo previsto (100 nF en vez de 100 µF son 1,6 kΩ a 1 kHz, más que RE). La simulación de «En la mesa» sin CE da lo mismo: 30 mV a la salida y 9,4 mV en el emisor.

Un electrolítico al revés acaba igual: con 0,69 V inversos no revienta, pero se degrada. El positivo va al emisor. Comprobación rápida: puentea CE con otro electrolítico; si la ganancia vuelve a unas 80 veces, ya está.
</details>

## Resumen

- Alrededor del punto de trabajo, la exponencial del transistor se aproxima por su tangente: i_c = g_m·v_be, válido para v_be de pocos milivoltios (el segundo armónico vale cerca de un 1 % por milivoltio).
- **g_m = I_C/V_T** (26,7 mS a 0,69 mA), **r_π = β/g_m**, **r_o = (V_A + V_CE)/I_C**. Los tres dependen de la corriente de reposo; solo r_π depende de β.
- El **híbrido-π**: r_π en la entrada, fuente g_m·v_be y r_o en la salida. Para usarlo, las fuentes de continua son cortocircuitos y los condensadores grandes también.
- Emisor común con emisor desacoplado: A_v = −g_m·(RC‖RL‖r_o) ≈ −83 en el circuito de referencia (82,3 en ngspice); Z_in = R1‖R2‖r_π ≈ 4,4 kΩ.
- Sin desacoplo: A_v ≈ −(RC‖RL)/RE ≈ −3, pero estable, lineal y casi independiente del transistor: es realimentación negativa (capítulo 15).
- En la mesa, con resistencias del 5 % y la h_fe de la hoja de datos, la ganancia con carga puede ir de unas 65 a 99 veces.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué duplicar la corriente de reposo duplica la ganancia del emisor común con el emisor desacoplado, pero no cambia la del emisor común sin desacoplar?</summary>

Desacoplado, A_v = −g_m·(RC‖RL‖r_o) y g_m = I_C/V_T es proporcional a la corriente (mientras el transistor siga en zona activa: con 1,4 mA y RC = 4,7 kΩ el colector bajaría a unos 2,5 V).

Sin desacoplar, A_v ≈ −(RC‖RL)/(1/g_m + RE), y 1/g_m (38 Ω) es pequeño frente a RE: pasar a 19 Ω mueve la ganancia de unas 3,08 a 3,14 veces. La realimentación de RE hace que la ganancia dependa de las resistencias, no del transistor.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres una ganancia de unas 20 veces con la carga de 10 kΩ, sin tocar la polarización. Divide RE en dos: una parte sin desacoplar y el resto con CE en paralelo. ¿Cuánto vale cada parte?</summary>

La continua sigue viendo 1 kΩ en total, así que el punto de trabajo no cambia. Para la señal solo cuenta la parte sin desacoplar, R_E1: A_v ≈ (RC‖RL)/(1/g_m + R_E1). Con RC‖RL = 3,2 kΩ y 1/g_m ≈ 38 Ω, 20 = 3197/(38 + R_E1) da R_E1 ≈ 122 Ω: un valor E12 de **120 Ω** sin desacoplar y **880 Ω** (820 + 56, o 1 kΩ si aceptas que el punto de trabajo baje un poco) con CE en paralelo. ngspice lo confirma:

```spice
Ejercicio: emisor parcialmente desacoplado
.include modelos.lib
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RC vcc c 4.7k
RE1 e e2 120
RE2 e2 0 880
CE e2 0 100u
Q1 c b e Q2N3904
Cin in b 10u
Vin in 0 dc 0 ac 1
Cout c out 10u
RL out 0 10k
.control
op
print @q1[ic]  $ => 0,690 mA
ac lin 1 1k 1k
let av = mag(v(out))
print av  $ => 20,1
.endc
.end
```

A cambio de perder un factor 4 de ganancia, la distorsión cae a una cuarta parte y la ganancia depende sobre todo de RC‖RL y de los 120 Ω.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone un preamplificador de micrófono de electret con este mismo emisor común (emisor desacoplado) y dice que «amplifica 80 veces sin distorsión». El micrófono da hasta 30 mV de pico con voces fuertes. ¿Qué le contestas?</summary>

Que 80 veces solo vale en pequeña señal. Con 30 mV de pico en la base, según la simulación de este capítulo, el segundo armónico pasaría del 20 % y la salida pediría 2,4 V de pico, cerca del recorte. Sonaría a radio rota en los gritos.

La salida es añadir realimentación: dejar parte de RE sin desacoplar (ejercicio 2) o usar un operacional (capítulos 15 y 16), como hacen los preamplificadores de verdad.
</details>
