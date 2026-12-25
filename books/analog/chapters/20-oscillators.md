# Osciladores

En el capítulo 18 la oscilación era un fallo. Aquí es el objetivo: un reloj, la senoide de un generador, la cuadrada de un zumbador. Un **oscilador** fabrica una señal periódica a partir de una alimentación continua.

Hay dos familias. Los **armónicos** (Wien, cristal) usan realimentación con un filtro que solo deja pasar una frecuencia y dan una senoide. Los **de relajación** (el operacional con un RC, el 555) cargan y descargan un condensador entre dos umbrales y dan una cuadrada. Este capítulo construye los dos tipos y abre por dentro el 555 y el cristal que da el reloj al ATmega del libro 2.

## El criterio de Barkhausen

Un amplificador A con una red β que devuelve parte de la salida a la entrada **sin invertirla**: si a una frecuencia la vuelta completa tiene ganancia 1 y fase 0°, una señal a esa frecuencia se mantiene sola. Es el **criterio de Barkhausen**, A·β = 1 en módulo y fase: la condición que en el capítulo 18 hacía oscilar un amplificador por accidente, ahora buscada con una red que la cumple a una sola frecuencia.

La trampa: con |Aβ| exactamente 1, la amplitud ni crece ni decrece, un equilibrio que nada real mantiene. Algo menos de 1 y se apaga; algo más y crece hasta que la recortan los raíles. Un oscilador práctico necesita **|Aβ| > 1 al arrancar**, para que el ruido crezca, y una **no linealidad** que baje la ganancia cuando la amplitud sube, hasta dejarla en 1 de media. Esa no linealidad decide la amplitud y la distorsión.

## El puente de Wien

La red de Wien es un RC serie seguido de un RC paralelo, con resistencias y condensadores iguales. A baja frecuencia, el condensador serie bloquea; a alta, el paralelo cortocircuita; en medio, a **f0 = 1/(2πRC)**, la salida está en fase con la entrada y vale exactamente un tercio:

```python
import cmath, math
r, c = 10e3, 15e-9
f0 = 1 / (2 * math.pi * r * c)

def beta(f):
    w = 2 * math.pi * f
    zs = r + 1 / (1j * w * c)            # RC serie
    zp = 1 / (1 / r + 1j * w * c)        # RC paralelo
    return zp / (zs + zp)

b = beta(f0)
print(round(f0, 1), round(abs(b), 4), round(math.degrees(cmath.phase(b)), 2))  # => 1061.0 0.3333 0.0
print(round(abs(beta(500)), 3), round(math.degrees(cmath.phase(beta(500))), 1))  # => 0.292 28.8
```

A 1061 Hz, β = 1/3 con fase 0°; a 500 Hz, la fase ya se ha ido 29°. Para cumplir Barkhausen, el amplificador tiene que dar **ganancia 3 sin invertir**: un no inversor con Rf = 2·Rg. Con el MCP6002 a 5 V y la masa virtual a 2,5 V:

![Esquema del oscilador de puente de Wien con el MCP6002. Desde la salida out, Rs de 10 kΩ va al nodo a y Cs de 15 nF de a al nodo p, la entrada + del operacional. De p a ref están, en paralelo, Rp de 10 kΩ y Cp de 15 nF. La entrada − es el nodo n: Rg de 10 kΩ va de n a ref y Rf, igual a 2·Rg, va de out a n. ref es la masa virtual de 2,5 V.](figures/20-wien-bridge.svg "Puente de Wien: la red RC realimenta la entrada + y Rf con Rg dan ganancia 3")

Los modelos del libro (capítulos 2, 5, 6 y 17), que usan todas las netlists del capítulo:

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

Dos osciladores iguales, uno con Rf = 19 kΩ (ganancia 2,9) y otro con 22 kΩ (ganancia 3,2), arrancando con 0,1 V en el condensador serie (`uic` hace que la simulación empiece de esas condiciones iniciales en lugar de calcular un punto de trabajo, donde todo estaría quieto):

```spice
Puente de Wien con MCP6002: ganancia 2,9 y 3,2
.include modelos.lib
Vcc vcc 0 5
Vref ref 0 2.5
Rs1 out1 a1 10k
Cs1 a1 p1 15n IC=0.1
Rp1 p1 ref 10k
Cp1 p1 ref 15n
X1 p1 n1 vcc 0 out1 MCP6002
Rg1 n1 ref 10k
Rf1 out1 n1 19k
Rs2 out2 a2 10k
Cs2 a2 p2 15n IC=0.1
Rp2 p2 ref 10k
Cp2 p2 ref 15n
X2 p2 n2 vcc 0 out2 MCP6002
Rg2 n2 ref 10k
Rf2 out2 n2 22k
.control
tran 2u 60m uic
meas tran pa pp v(out1) from=50m to=60m
meas tran pb pp v(out2) from=50m to=60m
print pa  $ => 0 V ±0,001
print pb  $ => 4,95 V
.endc
.end
```

Con 2,9, a los 50 ms no queda nada: la oscilación se ha apagado. Con 3,2, la salida ocupa todo el rango, de 25 mV a 4,975 V: crece hasta que la recortan los raíles, y la senoide sale achatada. Ninguna de las dos sirve.

### Control de amplitud con diodos

La solución clásica: partir Rf en dos, R2a y R2b, con dos diodos 1N4148 en antiparalelo sobre R2b. Con amplitud pequeña, los diodos no conducen y la ganancia es 1 + (R2a + R2b)/Rg, mayor que 3: arranca. Al crecer la amplitud, la tensión en R2b llega a la de conducción de los diodos (unos 0,5 V con corrientes pequeñas, capítulo 2), que la puentean en los picos y bajan la ganancia hacia 1 + R2a/Rg, menor que 3. La amplitud se estabiliza donde la ganancia media es 3. Con R2a = 10 kΩ y R2b = 12 kΩ (ganancia de arranque 3,2):

```spice
Puente de Wien estabilizado con diodos
.include modelos.lib
Vcc vcc 0 5
Vref ref 0 2.5
Rs out a 10k
Cs a p 15n IC=0.1
Rp p ref 10k
Cp p ref 15n
X1 p n vcc 0 out MCP6002
Rg n ref 10k
R2a out m 10k
R2b m n 12k
D1 m n D1N4148
D2 n m D1N4148
.control
tran 1u 150m uic
meas tran pp pp v(out) from=130m to=150m
meas tran t1 when v(out)=2.5 rise=2 from=130m
meas tran t2 when v(out)=2.5 rise=12 from=130m
let f = 10/(t2-t1)
fourier $&f v(out)
print pp  $ => 2,63 V
print f  $ => 1051 Hz
print thd11  $ => 4,34 ±0,2
.endc
.end
```

2,6 V de pico a pico sin tocar los raíles, a 1051 Hz (un 1 % por debajo de f0: el desfase que añade el operacional con su GBW finito). `fourier` calcula los armónicos a la frecuencia medida y deja la distorsión armónica total en el vector `thd11`: un 4,3 %. La amplitud la fijan los diodos, así que depende de la temperatura (su VF baja unos 2 mV/°C, capítulo 2), y la distorsión es el precio de recortar la ganancia de golpe en cada pico. Un generador de calidad ajusta la ganancia despacio, a lo largo de muchos ciclos (un JFET, una NTC): lo verás en el capítulo 25.

## El oscilador de relajación con operacional

Un Schmitt (capítulo 19) cuya salida carga un condensador por una resistencia, y cuyo condensador es la entrada del Schmitt. La salida alta carga el condensador hacia el positivo; cuando llega al umbral superior, la salida cae, el umbral baja y el condensador empieza a descargarse hacia el negativo, hasta el umbral inferior. Y vuelta a empezar.

Con el divisor de la realimentación positiva a la mitad (dos resistencias iguales de la salida a la referencia), los umbrales están a la mitad de la excursión por encima y por debajo de la referencia. El condensador recorre de un tercio a dos tercios del salto que ve, y cada semiperiodo dura RC·ln 3:

```text
   f = 1 / (2·R·C·ln 3)       10 kΩ y 100 nF → 455 Hz
```

```spice
Oscilador de relajacion con MCP6002
.include modelos.lib
Vcc vcc 0 5
Vref ref 0 2.5
R out c 10k
C c ref 100n IC=0
Ra out p 100k
Rb p ref 100k
X1 p c vcc 0 out MCP6002
.control
tran 1u 20m uic
meas tran t1 when v(out)=2.5 rise=3
meas tran t2 when v(out)=2.5 rise=8
let f = 5/(t2-t1)
meas tran cmax max v(c) from=10m to=20m
meas tran cmin min v(c) from=10m to=20m
print f  $ => 452 Hz
print cmax  $ => 3,74 V
print cmin  $ => 1,26 V
.endc
.end
```

452 Hz frente a 455: cada flanco tarda unos 8 µs en recorrer 5 V a 0,6 V/µs. El condensador va de 1,26 a 3,74 V, los umbrales del Schmitt. Con un LM358, cuya salida no sube de VCC − 1,5 V, los umbrales se descolocan y el ciclo deja de ser del 50 %.

## El 555 por dentro

El **555** es un oscilador de relajación en un chip de 8 patillas, de 1971. Por dentro (hoja de datos *xx555 Precision Timers* de TI, SLFS022K):

- Un **divisor de tres resistencias iguales** entre VCC y masa que da dos referencias: 2/3·VCC (accesible en la patilla CONT) y 1/3·VCC.
- Dos **comparadores**: el de **umbral** (THRES, patilla 6) se dispara cuando la entrada pasa de 2/3·VCC; el de **disparo** (TRIG, patilla 2), cuando baja de 1/3·VCC.
- Un **biestable** SR: el disparo lo pone a 1 y el umbral a 0. Su estado es la salida (OUT, patilla 3).
- Un **transistor de descarga** (DISCH, patilla 7), de colector abierto, que conduce cuando la salida está a 0.

En **astable**, RA va de VCC a DISCH, RB de DISCH al condensador, y el condensador a THRES y TRIG unidas. Con la salida alta, el condensador se carga por RA + RB hasta 2/3·VCC; el biestable cambia, el transistor de descarga conduce y el condensador se descarga solo por RB hasta 1/3·VCC; vuelta a empezar. Las ecuaciones de la hoja (sección del modo astable, ecuaciones 1 a 4):

```text
   tH ≈ 0,693·(RA + RB)·C      tL ≈ 0,693·RB·C
   f ≈ 1,44 / ((RA + 2·RB)·C)
```

El 0,693 es ln 2: el condensador recorre la mitad del camino que le queda (de 1/3 a 2/3 hacia VCC, o al revés hacia 0), así que la frecuencia no depende de VCC. El ciclo siempre pasa del 50 %: carga por RA + RB y descarga solo por RB.

Lo modelamos de idea con las piezas del libro: los comparadores con fuentes B y una tanh muy empinada, el biestable con un operacional genérico rápido con realimentación positiva (el truco del Schmitt), y la descarga con un Q2N3904. Con RA = 1 kΩ, RB = 10 kΩ y C = 100 nF a 5 V:

```spice
Un 555 de idea en astable
.include modelos.lib
Vcc vcc 0 5
Rd1 vcc c23 5k
Rd2 c23 c13 5k
Rd3 c13 0 5k
Br r 0 V=2.5+2.5*tanh(1000*(v(cap)-v(c23)))
Bs s 0 V=2.5+2.5*tanh(1000*(v(c13)-v(cap)))
Bx x 0 V=v(s)-v(r)+0.5*(v(q)-2.5)
Xl x 0 vcc 0 q OPAMP gbw=50meg sr=50meg fp2=500meg
Bqn qn 0 V=5-v(q)
Rb qn b 2.2k
Qd dis b 0 Q2N3904
Ra vcc dis 1k
Rbb dis cap 10k
C cap 0 100n IC=0
.control
tran 0.5u 10m uic
meas tran t1 when v(q)=2.5 rise=2
meas tran t2 when v(q)=2.5 rise=6
meas tran tb when v(q)=2.5 fall=3
let f = 4/(t2-t1)
let ciclo = (tb-t1)*f*100
meas tran cmax max v(cap) from=3m to=10m
meas tran cmin min v(cap) from=3m to=10m
print f  $ => 680 Hz
print ciclo  $ => 51,9
print cmax  $ => 3,333 V
print cmin  $ => 1,666 V
.endc
.end
```

`Br` y `Bs` dan 0 o 5 V según el condensador pase de 2/3 o baje de 1/3 de VCC; en `Bx`, con `s` y `r` a 0, `q` se realimenta y conserva su estado. Las fórmulas, en Python:

```python
import math
ra, rb, c = 1e3, 10e3, 100e-9
print(round(1 / (0.693 * (ra + 2 * rb) * c), 1), round(100 * (ra + rb) / (ra + 2 * rb), 1))  # => 687.1 52.4
```

687 Hz y 52,4 % en la fórmula; 680 Hz y 51,9 % en la simulación, que añade la tensión que le queda al transistor de descarga y los retardos de los comparadores. El chip real tiene más dispersión que eso: la tabla 5.5 de TI da, a VCC = 5 V, el umbral de THRES entre 2,4 y 4,2 V (3,3 V típicos) y el de TRIG entre 1,1 y 2,2 V (1,67 V típicos) para el NE555, así que espera unos cuantos por ciento de error además de la tolerancia del condensador. El NE555 bipolar pide de 4,5 a 16 V; con 3,3 V o para consumir poco, la versión CMOS (TLC555).

## El cristal de cuarzo

Para un reloj, ni el RC ni el 555 bastan: varían por cientos o miles de partes por millón con la temperatura y la tolerancia. Un **cristal de cuarzo** es una lámina tallada que vibra mecánicamente a una frecuencia fijada por su geometría; por el efecto piezoeléctrico, esa vibración se ve en sus terminales como un circuito eléctrico: una rama serie **Lm, Cm, Rm** (la masa, la elasticidad y las pérdidas de la vibración) en paralelo con **C0**, la capacidad de los electrodos. Con valores de ejemplo para uno de 16 MHz (los de tu cristal, en su hoja de datos):

```python
lm, cm, rm, c0 = 4.947e-3, 20e-15, 20, 5e-12
fs = 1 / (2 * math.pi * math.sqrt(lm * cm))
q = 2 * math.pi * fs * lm / rm
print(round(fs), round(q), round(fs * cm / (2 * c0)))  # => 16000523 24867 32001
```

Un **factor de calidad** de unos 25 000: la rama serie es un RLC (capítulo 16 de *Circuitos*) tan afilado que la fase pasa de −90° a +90° en unos pocos hercios. Tiene dos frecuencias notables: la **resonancia serie** fs, donde la rama serie es solo Rm, y la **paralelo** fp, unos 32 kHz por encima, donde la rama serie (inductiva) resuena con C0:

```spice
Impedancia de un cristal de 16 MHz de ejemplo
Iin 0 n dc 0 ac 1
Rm n a 20
Lm a b 4.947m
Cm b 0 20f
C0 n 0 5p
.control
ac lin 40001 15.98meg 16.06meg
let ph = 180/3.14159265*cph(v(n))
meas ac fs when ph=0 rise=1
meas ac fp when ph=0 fall=1
meas ac zs min vm(n)
meas ac zp max vm(n)
print fs  $ => 16,0005 MHz ±0,0001 %
print fp  $ => 16,0325 MHz ±0,0001 %
print zs  $ => 20 Ω
print zp  $ => 197 kΩ ±2 %
.endc
.end
```

Entre fs y fp, el cristal es **inductivo**, y ahí trabaja el oscilador **Pierce** que llevan los microcontroladores: un inversor (en el ATmega, entre XTAL1 y XTAL2) con el cristal de su salida a su entrada y un condensador de cada patilla a masa. El inversor da 180°; el cristal inductivo con los dos condensadores forma una red en π que da los otros 180°, y solo en esa franja estrecha la fase sale bien: la frecuencia queda clavada. La hoja del ATmega328P (DS40002061B, tablas 9-3 y 9-5) recomienda condensadores C1 = C2 de 12 a 22 pF para cristales de 0,4 a 20 MHz.

Esos condensadores no son decorativos: en serie, más la capacidad parásita de la placa, son la **capacidad de carga** CL, y la frecuencia se desplaza fs·Cm/(2·(C0 + CL)) por encima de fs. El fabricante del cristal lo ajusta para una CL concreta; con otra, el reloj se desvía:

```python
def desvio_ppm(cl):
    return cm / (2 * (c0 + cl)) * 1e6
print(round(desvio_ppm(16e-12)), round(desvio_ppm(11e-12)))  # => 476 625
```

Con el cristal de ejemplo, cambiar CL de 16 a 11 pF mueve la frecuencia unas 150 ppm, diez veces la tolerancia de un cristal normal: por eso la hoja del cristal da su CL y hay que elegir los condensadores para ella (el capítulo 4 de *Electrónica digital* contaba qué significan esas ppm en segundos al día).

Y en una frase, el **oscilador de desplazamiento de fase**: un inversor (180°) y tres redes RC que dan los otros 180° a f = 1/(2π·√6·RC), donde atenúan 29 veces; pide ganancia 29 y es menos estable que el Wien.

## En la mesa

Monta el Wien estabilizado con diodos: MCP6002 a 5 V (USB) con 100 nF de desacoplo, la masa virtual de 2,5 V con dos resistencias de 10 kΩ y un electrolítico de 10 µF (con el positivo hacia el nodo de 2,5 V), la red de Wien con 10 kΩ y 15 nF (cerámicos o de película), Rg = 10 kΩ, R2a = 10 kΩ y R2b = 12 kΩ con dos 1N4148 en antiparalelo sobre R2b. Osciloscopio en la salida, acoplado en continua.

Lo esperado, de la simulación: una senoide de unos 1050 Hz y 2,6 V de pico a pico centrada en 2,5 V, con una distorsión del orden del 4 % (en el osciloscopio parece una senoide; en el modo FFT, si lo tiene, verás el tercer armónico). La frecuencia depende sobre todo de R y C: con resistencias del 5 % y condensadores del 10 %, puede salir un 10 % arriba o abajo. La amplitud la fijan los diodos: si los calientas con los dedos, bajará un poco. Prueba también a quitar los diodos: la salida tiene que irse a los raíles, recortada.

## Avería

Montas el oscilador con R2b = 10 kΩ, porque no tenías de 12 kΩ. En la placa de un compañero, con los mismos valores, funciona; en la tuya, la salida es una continua de 2,5 V. Si tocas con el dedo la red de Wien, aparece un momento una senoide que se apaga enseguida.

<details class="ej" markdown="1">
<summary>¿Por qué no arranca y por qué en la otra placa sí?</summary>

Con R2b = 10 kΩ, la ganancia sin diodos es 1 + (10 + 10)/10 = 3,0: justo el límite de Barkhausen. Las tolerancias deciden: si sale algo por encima de 3, arranca; si sale por debajo, cualquier perturbación (tu dedo) se apaga en unos ciclos, que es lo que ves. Un Monte Carlo con resistencias del 5 % lo cuantifica:

```python
import random
random.seed(1)
def ganancia(rg, r2a, r2b, tol):
    u = lambda: random.uniform(1 - tol, 1 + tol)
    return 1 + (r2a * u() + r2b * u()) / (rg * u())
resultado = []
for r2b in (12e3, 10e3):
    g = [ganancia(10e3, 10e3, r2b, 0.05) for _ in range(400)]
    resultado.append((r2b, round(min(g), 3), round(sum(x < 3 for x in g) / len(g) * 100)))
print(resultado)  # => [(12000.0, 3.028, 0), (10000.0, 2.84, 46)]
```

Con 12 kΩ, la ganancia más baja de 400 montajes es 3,03: siempre arranca. Con 10 kΩ, casi la mitad de los montajes quedan por debajo de 3 y no arrancan. Además, la ganancia de arranque tiene que superar 3 con margen también por el GBW finito del operacional, que añade desfase. Arreglo: R2b de 12 kΩ (o 10 kΩ más 2,2 kΩ en serie), o un potenciómetro para ajustarla, sabiendo que más ganancia de arranque es más distorsión.
</details>

## Resumen

- Un oscilador cumple el **criterio de Barkhausen**: Aβ = 1 con fase 0° a una frecuencia. Para arrancar necesita |Aβ| > 1, y una **no linealidad** que baje la ganancia hasta 1 y fije la amplitud.
- **Puente de Wien**: β = 1/3 con fase 0° a f0 = 1/(2πRC); ganancia 3. Con 2,9 se apaga, con 3,2 recorta en los raíles; los **diodos** estabilizan la amplitud a costa de unos porcentajes de distorsión.
- **Relajación con operacional**: un Schmitt que carga su propio condensador; f = 1/(2RC·ln 3) con el divisor a la mitad.
- **555**: divisor de tres resistencias, dos comparadores (1/3 y 2/3 de VCC), biestable y transistor de descarga; f ≈ 1,44/((RA + 2RB)·C), independiente de VCC.
- **Cristal**: un RLC mecánico con Q de decenas de miles; entre fs y fp es inductivo y ahí oscila el **Pierce** del microcontrolador. Los condensadores de carga fijan la frecuencia exacta.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un oscilador de Wien con ganancia exactamente 3, con componentes perfectos, tampoco sería un buen oscilador?</summary>

Porque nada fija su amplitud: con Aβ = 1 exacto, se mantiene la que dejara el arranque, y la menor deriva la haría crecer hasta los raíles o apagarse. Hace falta que la ganancia dependa de la amplitud (mayor que 1 con amplitud pequeña, menor con grande): eso fija una amplitud de equilibrio estable.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres un zumbido de 2 kHz con un 555 a 9 V y un condensador de 10 nF, con un ciclo de trabajo cercano al 50 %. Elige RA y RB.</summary>

Para acercarse al 50 %, RB mucho mayor que RA. De f ≈ 1,44/((RA + 2RB)·C): RA + 2RB = 1,44/(2000 · 10 nF) = 72 kΩ. Con RA = 2,2 kΩ, RB ≈ 35 kΩ: 33 kΩ en E12 da f ≈ 1,44/(68,2 kΩ · 10 nF) ≈ 2,1 kHz y un ciclo de (2,2 + 33)/68,2 ≈ 52 %. RA no puede ser muy pequeña: con la descarga activa, RA va directamente de VCC al transistor y le haría pasar 9 V/RA (con 2,2 kΩ, 4 mA, razonable). La frecuencia no depende de los 9 V, pero sí de la tolerancia del condensador, que en cerámicos baratos puede ser del 10 % o más.
</details>

<details class="ej" markdown="1">
<summary>3. Una placa con ATmega328P y cristal de 16 MHz no arranca, o arranca solo a veces, desde que la rediseñaste. Una IA te sugiere quitar los condensadores de 22 pF «porque no hacen falta con el oscilador interno del chip». ¿Qué le contestas y qué miras?</summary>

Que con los *fuses* en cristal externo el oscilador es un Pierce y los condensadores son parte de la red que da los 180°: sin ellos puede no arrancar. La hoja (tablas 9-3 y 9-5) pide de 12 a 22 pF. Mira que estén y vayan a masa, que las pistas del cristal sean cortas (la capacidad parásita cuenta en CL), la CL del cristal y el modo de los *fuses* (el de bajo consumo es más sensible al ruido, según la hoja). La disposición en la placa, en el libro previsto *Diseño de placas*.
</details>
