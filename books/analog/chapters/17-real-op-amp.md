# El operacional real

En los capítulos 15 y 16 el operacional era casi ideal. Con eso se diseñan casi todos los circuitos, y luego el montaje falla por algo que no estaba ahí: un amplificador de ganancia 100 que da 0,3 V sin señal, un seguidor de 4 V que se queda en 3,5 V, una cuadrada que sale con rampas. Nada está roto: la hoja de datos lo avisaba.

Este capítulo lee las hojas de dos chips muy distintos, el **LM358**, el clásico barato de 1976, y el **MCP6002**, un CMOS de baja tensión *rail-to-rail*, y el macromodelo con el que el libro simula todos los operacionales: qué hace y qué no.

## Cómo leer la tabla de características

Las cifras salen de *LM158, LM258, LM358, LM2904 Industry-Standard Dual Operational Amplifiers* de Texas Instruments (SLOS068AB, octubre de 2024), tabla 5.7 (LM358 a 5 V y 25 °C), y de *MCP6001/1R/1U/2/4 1 MHz, Low-Power Op Amp* de Microchip (DS20001733L), tablas *DC* y *AC Electrical Specifications*. Un **mínimo** o un **máximo** es una garantía; un **típico**, lo que da un ejemplar medio a 25 °C. Diseña con garantías y estima con típicos, y mira las condiciones de cada cifra (la ganancia del LM358 se da con 15 V y 2 kΩ de carga). Ojo a la versión: la misma hoja describe el LM358, el LM358A y el LM358B, un rediseño con otras cifras (1,2 MHz de GBW en lugar de 0,7). Aquí se usa el LM358 a secas.

## Tensión de offset

Con las dos entradas a la misma tensión, un operacional real se comporta como si tuviera una pequeña pila en serie con una entrada: la **tensión de offset**, Vos. Sale del desemparejamiento de los transistores del par diferencial (capítulo 12): un 10 % de diferencia en sus corrientes de saturación ya son 2,5 mV de VBE.

La realimentación no distingue esa pila de una señal: la amplifica con la **ganancia de ruido**, 1 + R2/R1 (la del no inversor, aunque el circuito sea un inversor). El LM358 da 3 mV típicos y **7 mV máximos** (9 mV de 0 a 70 °C); el MCP6002, ±4,5 mV como máximo. Con ganancia 101:

```python
ganancia_ruido = 1 + 100e3 / 1e3
print(round(3e-3 * ganancia_ruido, 3))  # => 0.303
print(round(7e-3 * ganancia_ruido, 3))  # => 0.707
print(round(9e-3 * ganancia_ruido, 3))  # => 0.909
```

Con el máximo garantizado, **0,7 V de salida sin señal**. Si tu sensor da 10 mV a fondo de escala, el error es del tamaño de la señal. La **deriva** es lo que cambia con la temperatura: 7 µV/°C típicos en el LM358, ±2 µV/°C en el MCP6002. Calibrar en firmware (capítulo 27) corrige el valor, no la deriva.

Para simularlo hacen falta los modelos del libro, que se explican en los capítulos 2, 5, 6 y, el del operacional, en este. Este bloque los escribe para el resto del capítulo:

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

## Corrientes de polarización

Las entradas del LM358 son bases de transistores PNP (capítulo 12) y necesitan corriente: la **corriente de polarización**, IB, −20 nA típicos y −250 nA máximos (el signo dice que **sale** de la patilla). La diferencia entre las dos entradas es la **corriente de offset**, IOS: 2 nA típicos, 50 nA máximos. El MCP6002 tiene puertas CMOS: ±1 pA típico a 25 °C, 19 pA a 85 °C y 1100 pA a 125 °C (fugas de los diodos de protección).

En un inversor de R3 = 100 kΩ y R4 = 1 MΩ con la entrada a masa, la corriente que sale de la entrada inversora solo puede ir por la realimentación: aparece a la salida como IB·Rf. El remedio clásico es la **resistencia de compensación**: en la entrada no inversora, una igual a la que ve la inversora (R3‖R4 = 90,9 kΩ; en E24, 91 kΩ), donde la misma corriente crea una tensión que cancela la anterior. La netlist simula también el no inversor de ganancia 101 con el LM358 del libro (R1 = 1 kΩ, R2 = 100 kΩ, entrada a masa), y para aislar el efecto de IB usa el operacional genérico con solo una corriente de polarización:

```spice
Offset y corriente de polarizacion
.include modelos.lib
Vcc vcc 0 9
Vee vee 0 -9
R1 n1 0 1k
R2 out1 n1 100k
X1 0 n1 vcc vee out1 LM358
R3 0 n2 100k
R4 out2 n2 1meg
X2 0 n2 vcc vee out2 OPAMP ib=-20n
R5 0 n3 100k
R6 out3 n3 1meg
R7 p3 0 91k
X3 p3 n3 vcc vee out3 OPAMP ib=-20n
.control
op
print v(out1)  $ => 199,8 mV
print v(out2)  $ => -20 mV
print v(out3)  $ => 0 V ±0,001
.endc
.end
```

El no inversor da los 2 mV de offset del modelo por 101, menos 2 mV que aporta IB al salir por R1‖R2. Tu chip tendrá otro offset entre −7 y +7 mV: la simulación dice cómo se propaga, no cuánto vale. En el inversor, 20 nA por 1 MΩ son −20 mV; con la compensación, casi cero. En el modelo las dos corrientes son idénticas y la cancelación es perfecta; en el chip queda IOS·Rf, 50 mV en el peor caso. Con el MCP6002 nada de esto importa salvo con resistencias de gigaohmios (un fotodiodo, capítulo 26).

## Ganancia en lazo abierto y GBW

La ganancia en lazo abierto del LM358 es de 100 dB típicos y **88 dB mínimos** (25 V/mV); la del MCP6002, 112 y 88 dB. Con el mínimo, un no inversor de ganancia 101 se equivoca un 1/(1 + Aβ) ≈ 0,4 % (capítulo 15): como la tolerancia de las resistencias.

Lo que limita de verdad es que esa ganancia cae desde unos pocos hercios: el **polo dominante** de la compensación interna (capítulo 18). Por encima baja 20 dB por década y el producto ganancia por frecuencia es constante, el **GBW**: 0,7 MHz típicos en el LM358 y 1 MHz en el MCP6002 (sin mínimo). El ancho de banda en lazo cerrado es, aproximadamente, GBW dividido por la ganancia de ruido. Un no inversor de ganancia 11 a 5 V con masa virtual a 2,5 V:

```spice
Ancho de banda del no inversor de ganancia 11
.include modelos.lib
Vcc vcc 0 5
Vref ref 0 2.5
Vin in ref dc 0 ac 1
R1 n ref 10k
R2 out n 100k
X1 in n vcc 0 out MCP6002
R3 n2 ref 10k
R4 out2 n2 100k
X2 in n2 vcc 0 out2 LM358
.control
ac dec 100 10 10meg
let g = vdb(out)
let g2 = vdb(out2)
meas ac g0 find g at=100
meas ac f3 when g=17.827
meas ac f3b when g2=17.827
print g0  $ => 20,83
print f3  $ => 94,9 kHz
print f3b  $ => 66,4 kHz
.endc
.end
```

A mano, 1 MHz/11 = 91 kHz y 0,7 MHz/11 = 64 kHz; la simulación da algo más porque el segundo polo levanta un poco la curva antes de caer (capítulo 18). Con ganancia 100, ninguno llegaría a 20 kHz: reparte la ganancia en dos etapas.

## *Slew rate* y ancho de banda de potencia

Con señales grandes aparece otro límite: la salida no puede cambiar más deprisa que el ***slew rate***, SR: 0,3 V/µs típicos en el LM358 y 0,6 V/µs en el MCP6002. El porqué está en el macromodelo de más abajo: la etapa de entrada da una corriente máxima para cargar el condensador de compensación, y dV/dt = I/C. Un escalón de 4 V en un seguidor sale como una rampa:

```spice
Slew rate del LM358 como seguidor
.include modelos.lib
Vcc vcc 0 9
Vin in 0 pulse(2 6 10u 10n 10n 40u 80u)
X1 in out vcc 0 out LM358
.control
tran 20n 60u
meas tran tsub trig v(out) val=2.8 rise=1 targ v(out) val=5.2 rise=1
let sr = 2.4/tsub
print tsub  $ => 8 us
print sr  $ => 0,3 meg
.endc
.end
```

8 µs para recorrer 2,4 V (del 20 al 80 % del escalón): 0,3 V/µs. Con una senoide, la pendiente máxima es 2π·f·Vp, así que para una amplitud dada hay una frecuencia máxima, el **ancho de banda de potencia**: f = SR/(2π·Vp). Para 3 V de pico con el LM358, 0,3·10⁶/(2π·3) ≈ 15,9 kHz, aunque su GBW diga 0,7 MHz. Por encima, la senoide se convierte en un triángulo cada vez más pequeño. A 50 kHz, cada semiperiodo dura 10 µs y a 0,3 V/µs la salida solo recorre 3 V: un triángulo de 3 V de pico a pico donde pedías 6. Es **distorsión**, no atenuación, y un `.ac` no la ve, porque linealiza el circuito y nunca llega a la saturación: solo aparece en un `.tran`.

## Rango de entrada y excursión de salida

Dos límites distintos que se confunden:

- **Rango de entrada en modo común**: entre qué tensiones pueden estar las entradas. En el LM358, de V− a V+ − 1,5 V a 25 °C (V+ − 2 V en todo el rango de temperatura). Su gracia es que incluye **V−**: con alimentación única mide cerca de masa. En el MCP6002, de VSS − 0,3 V a VDD + 0,3 V.
- **Excursión de salida**: hasta dónde llega la salida. El LM358 a 5 V, como mucho a 1,5 V del positivo (con 2 kΩ o más) y a 5 mV típicos (20 mV máximos) del negativo con carga ligera a masa. El MCP6002, a 25 mV de cada raíl con 10 kΩ a VDD/2, garantizado.

*Rail-to-rail* de verdad es lo del MCP6002 con carga ligera; de mentira, llamar así a un LM358, error típico de los esquemas que propone una IA. Dos seguidores a 5 V con 4 V a la entrada:

```spice
Excursion de salida de dos seguidores a 5 V
.include modelos.lib
Vcc vcc 0 5
Vin in 0 4
X1 in o1 vcc 0 o1 LM358
X2 in o2 vcc 0 o2 MCP6002
Vb inb 0 0.01
X3 inb o3 vcc 0 o3 LM358
Rl o4 0 100
X4 in o4 vcc 0 o4 MCP6002
.control
op
let il = v(o4)/100
print v(o1)  $ => 3,51 V
print v(o2)  $ => 4 V
print v(o3)  $ => 12 mV
print v(o4)  $ => 3,32 V
print il  $ => 33,2 mA
.endc
.end
```

El LM358 se queda en 3,5 V; el MCP6002 sigue a los 4 V; abajo, el LM358 sigue 10 mV (más sus 2 mV de offset). En la última línea el modelo miente: con 100 Ω, el MCP6002 simulado da 33 mA, porque su salida es una fuente ideal con 50 Ω en serie; la hoja da ±23 mA típicos de cortocircuito a 5,5 V. Para 100 Ω hace falta una etapa de salida (capítulo 13).

El **CMRR** dice cuánto cambia el offset cuando las entradas se mueven juntas: 80 dB típicos y 65 mínimos en el LM358, 76 y 60 en el MCP6002. 60 dB son 1 mV de offset por voltio de modo común: en un seguidor, un 0,1 % de error de ganancia. El **PSRR** es lo mismo frente a la alimentación: 100 dB típicos (65 mínimos) en el LM358, 86 dB en el MCP6002. 100 mV de rizado de un cargador USB con 65 dB son 56 µV en la entrada: nada a ganancia 1, 56 mV a ganancia 1000. Los dos empeoran con la frecuencia.

La **corriente de salida** del LM358 es de 30 mA típicos dando, con 15 V; pero con la salida a 200 mV del negativo absorbe solo 30 µA típicos (12 mínimos): llega a masa si la carga va a masa, no si tira hacia el positivo.

## LM358 frente a MCP6002, y frente al modelo

| Parámetro | LM358 (hoja) | Modelo | MCP6002 (hoja) | Modelo |
|---|---|---|---|---|
| Alimentación | 3 a 30 V | — | 1,8 a 6,0 V | — |
| Offset | 3 mV típ., 7 máx. | 2 mV | ±4,5 mV máx. | 0 |
| Polarización | −20 nA típ., −250 máx. | −20 nA | ±1 pA típ. | 1 pA |
| Entrada en modo común | V− a V+ − 1,5 V | sin límite | VSS − 0,3 a VDD + 0,3 V | sin límite |
| Ganancia en lazo abierto | 100 dB típ., 88 mín. | 100 dB | 112 dB típ., 88 mín. | 112 dB |
| GBW | 0,7 MHz típ. | 0,7 MHz | 1,0 MHz típ. | 1 MHz |
| *Slew rate* | 0,3 V/µs típ. | 0,3 V/µs | 0,6 V/µs típ. | 0,6 V/µs |
| Salida alta | V+ − 1,5 V máx. | V+ − 1,5 V | VDD − 25 mV | VDD − 25 mV |
| Salida baja | 5 mV típ., 20 máx. | 5 mV | VSS + 25 mV | 25 mV |
| Consumo por amplificador | 350 µA típ. | 0,35 mA | 100 µA típ. | 0,1 mA |
| Margen de fase (seguidor) | no lo da | 65,5° | 90° típ. (60 pF) | 65,5° |

El modelo reproduce los típicos salvo el offset del LM358, que es el típico del LM358A (da igual: el de tu chip será otro), y el margen de fase del MCP6002, más pesimista que el de Microchip (capítulo 18). La regla práctica: a 5 V o 3,3 V, MCP6002; con ±9 V, LM358. **Nunca alimentes el MCP6002 con dos pilas de 9 V**: su máximo absoluto es 7 V.

## El macromodelo del libro, línea a línea

Un **macromodelo** imita en los terminales las decenas de transistores de un operacional (capítulo 12) con pocos elementos ideales. El del libro:

1. `Rin`: 10 MΩ entre las entradas. `Iinp`, `Iinn`: las corrientes de polarización, iguales (sin IOS); con `ib=-20n`, 20 nA salen de cada patilla. `Iq`: el consumo en reposo, y nada más.
2. `Bmid`: un nodo a mitad de los raíles, la referencia interna, para que valga igual con ±9 V que con 0 y 5 V.
3. `Bg`: el corazón. Una corriente I = imax·tanh(gm·(vd + vos)/imax). Con vd pequeña, tanh(x) ≈ x y la corriente es gm·vd: una **transconductancia**; con vd grande, se satura en ±imax. Es el par diferencial del capítulo 12, cuya curva de transferencia es una tanh. `vos` es la pila del offset.
4. `C1` y `R1`: el condensador de compensación Cc = 1 nF y ro1 = avol/gm en paralelo. En continua la ganancia es gm·ro1 = avol; el polo, en GBW/avol; por encima, la ganancia es gm/(2π·f·Cc), que vale 1 en f = gm/(2π·Cc). Por eso `gm = 2π·gbw·cc`.
5. Con la entrada saturada, Bg da imax y C1 se carga a imax/Cc voltios por segundo: el *slew rate*. Por eso `imax = sr·cc`.
6. `Bhi`, `Blo`, `Dh`, `Dl`: las **pinzas**. Dos diodos casi ideales (N = 0,01) impiden que n1 pase de vcc − vhi o baje de vee + vlo.
7. `E2`, `R2`, `C2`: un buffer y un RC de 1 kΩ, el **segundo polo** en fp2. Es lo que quita margen de fase al seguidor (capítulo 18).
8. `Eo`, `Ro`: la salida, una fuente ideal con 50 Ω en serie.

![Diagrama de bloques del macromodelo de operacional del libro, de arriba abajo. Las entradas inp e inn llegan a «Entradas»: Rin de 10 MΩ entre inp e inn, e Iinp e Iinn, la corriente ib de cada patilla. De ahí, una flecha a «Bg: transconductancia», una fuente de corriente I = imax·tanh(gm·(vd + vos)/imax). Otra flecha al «Nodo n1: polo dominante», con C1 = Cc = 1 nF en paralelo con R1 = ro1 = avol/gm hacia mid; al lado, unidas a n1, las «Pinzas» Dh y Dl, que mantienen n1 entre vee + vlo y vcc − vhi. Otra flecha a «E2, R2 y C2: segundo polo», un buffer y un RC de 1 kΩ con su polo en fp2, y otra a «Eo y Ro: salida», una fuente ideal con 50 Ω en serie, que da out. Aparte, Bmid fija mid = (vcc + vee)/2 e Iq es el consumo de vcc a vee.](figures/17-macromodel.svg "El macromodelo del libro: de la transconductancia de entrada a la salida con 50 Ω")

Las cuentas para las dos variantes:

```python
import math

def macromodelo(avol, gbw, sr, cc=1e-9):
    gm = 2 * math.pi * gbw * cc
    return {"gm_mS": round(gm * 1e3, 3), "imax_uA": round(sr * cc * 1e6, 1),
            "ro1_Mohm": round(avol / gm / 1e6, 2), "fp1_Hz": round(gbw / avol, 2),
            "lineal_mV": round(sr * cc / gm * 1e3, 1)}

print(macromodelo(100e3, 0.7e6, 0.3e6))  # => {'gm_mS': 4.398, 'imax_uA': 300.0, 'ro1_Mohm': 22.74, 'fp1_Hz': 7.0, 'lineal_mV': 68.2}
print(macromodelo(400e3, 1e6, 0.6e6))  # => {'gm_mS': 6.283, 'imax_uA': 600.0, 'ro1_Mohm': 63.66, 'fp1_Hz': 2.5, 'lineal_mV': 95.5}
```

`lineal_mV` es imax/gm: la tensión diferencial a partir de la cual la entrada se satura y manda el *slew rate*, unas decenas de milivoltios. El LM358 en lazo abierto, con su offset anulado por −2 mV en la entrada:

```spice
Lazo abierto del LM358
.include modelos.lib
Vcc vcc 0 15
Vee vee 0 -15
Vin inp 0 dc -2m ac 1
X1 inp 0 vcc vee out LM358
.control
ac dec 50 0.1 10meg
let a = vdb(out)
let ph = 180/3.14159265*cph(out)
meas ac a0 find a at=0.1
meas ac f3 when a=97
meas ac fu when a=0
meas ac phu find ph when a=0
let mf = 180 + phu
print a0  $ => 100 dB
print f3  $ => 6,98 Hz
print fu  $ => 637 kHz
print mf  $ => 65,5
.endc
.end
```

100 dB, polo dominante a 7 Hz, ganancia unidad a 637 kHz (algo menos que el GBW, por el segundo polo) y 65,5° de margen de fase como seguidor: 90° menos atan(637/1400), la fase que roba el segundo polo.

**Lo que el modelo no hace**: limitar el rango de entrada en modo común (un LM358 simulado con 4,5 V en la entrada y 5 V de alimentación sigue funcionando); la **inversión de fase** de algunos operacionales con la entrada fuera de rango (el MCP6002 garantiza que no la tiene, sección 4.1.1); limitar la corriente de salida, ni sacarla de los raíles (`Eo` la toma de masa: el consumo con carga sale mal); el ruido; la deriva térmica; la absorción escasa del LM358 cerca de masa, y la recuperación de la saturación, aquí instantánea (capítulo 19).

## En la mesa

Monta un LM358 como seguidor (patilla 1 unida a la 2, señal a la 3) con una pila de 9 V entre las patillas 8 y 4 y 100 nF entre ellas, cerca del chip. En el generador, una cuadrada de 1 kHz entre 2 y 6 V, dentro del rango de entrada (0 a 7,5 V). Sonda en x10.

De la simulación: rampas de unos 13 µs de 2 a 6 V, 8 µs del 20 al 80 %: 0,3 V/µs. Es un **típico** sin mínimo, así que tu chip puede apartarse (un LM358B, unos 0,5 V/µs). Compara subida y bajada: en muchos operacionales no son iguales, y el modelo las hace simétricas. Luego, una senoide de 3 V de pico: hacia 16 kHz empezará a verse triangular.

## Avería

Un seguidor con LM358 a 5 V (USB) aísla un divisor que da 4 V hacia el ADC del ATmega, y el ADC lee 3,5 V. Mides: entrada no inversora, 4,00 V; salida, 3,5 V; alimentación, 5,0 V. Con 3 V en la entrada, la salida da 3,00 V.

<details class="ej" markdown="1">
<summary>¿Qué falla y cómo lo arreglas?</summary>

Con 3 V va bien: ni el chip ni el montaje están mal, falla por encima de cierta tensión. Es la hoja de datos, por partida doble: la salida del LM358 no pasa de V+ − 1,5 V a 5 V (tabla 5.7), y la entrada tampoco a 25 °C. La simulación da 3,51 V (el modelo solo representa el límite de salida). Arreglos: un MCP6002, que seguiría los 4 V; el LM358 a 9 V (pero su salida podría pasar de 5 V y dañar el pin); o un divisor que no pase de 3 V.
</details>

## Resumen

- **Mínimos y máximos son garantías**; los típicos, una estimación a 25 °C.
- El **offset** se amplifica con la ganancia de ruido: 7 mV por 101 son 0,7 V. Calibrar corrige el valor, no la deriva.
- La **corriente de polarización** por la resistencia de cada entrada da otro offset; la **resistencia de compensación** deja solo IOS·R. En un CMOS casi no importa.
- Ancho de banda en lazo cerrado ≈ **GBW / ganancia de ruido**; con señales grandes manda el ***slew rate***: ancho de banda de potencia = SR/(2π·Vp).
- **Rango de entrada** y **excursión de salida** son límites distintos. El LM358 llega a masa, no al positivo; el MCP6002 es *rail-to-rail* y solo admite 6 V.
- El **macromodelo**: transconductancia con tanh (gm = 2π·GBW·Cc, imax = SR·Cc), polo dominante, segundo polo, pinzas y 50 Ω de salida. No modela rango de entrada, inversión de fase, límite de corriente, corriente de los raíles ni ruido.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un inversor con LM358 tiene R1 = 10 kΩ y Rf = 1 MΩ. Sin señal y sin resistencia de compensación, ¿cuál es la peor tensión de salida a 25 °C?</summary>

El offset por la ganancia de ruido, 101: 0,707 V. La corriente de polarización máxima por Rf: 250 nA · 1 MΩ = 0,25 V. En el peor caso se suman: casi 0,96 V. Con 9,9 kΩ de compensación, el segundo término baja a IOS·Rf = 50 mV, pero el offset de tensión sigue.
</details>

<details class="ej" markdown="1">
<summary>2. Necesitas amplificar 100 veces audio de hasta 20 kHz con un MCP6002 a 5 V. ¿Basta un no inversor?</summary>

No: 1 MHz/100 = 10 kHz. Con dos etapas de ganancia 10, cada una llega a unos 100 kHz y el conjunto cae 3 dB hacia 64 kHz (donde cada polo pierde 1,5 dB: 100 kHz·√(√2 − 1)). El *slew rate* cumple: para 2 V de pico, 0,6 V/µs/(2π·2 V) ≈ 48 kHz. Acopla las etapas con un condensador para que el offset de la primera no salga multiplicado por 100.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA propone un LM358 a 3,3 V como seguidor de un sensor de 0–3 V, delante del ADC de una Raspberry Pi Pico. ¿Qué le contestas?</summary>

Arranca (admite desde 3 V), pero a 3,3 V su entrada solo funciona hasta 1,8 V (1,3 V en todo el rango de temperatura) y su salida tampoco pasa de ahí: el sensor se recortaría. Hace falta uno *rail-to-rail* de entrada y salida a 3,3 V, como el MCP6002. En lo que propone una IA, comprueba siempre alimentación, rango de entrada y excursión de salida.
</details>
