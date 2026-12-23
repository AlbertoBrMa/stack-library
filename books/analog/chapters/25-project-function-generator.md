# Proyecto de mesa: generador de funciones

En *Circuitos* (capítulo 20) usabas un generador de funciones como una caja negra que da senoidal, cuadrada y triangular. En este proyecto construyes uno pequeño con dos MCP6002 a 5 V: un **oscilador de puente de Wien** a 1 kHz con la amplitud estabilizada por diodos, y un generador de **cuadrada y triangular** hecho con un disparador Schmitt y un integrador que se persiguen en lazo. No compite con el de tu mesa (una sola frecuencia, sin ajuste de amplitud fino, distorsión de unos pocos por ciento), pero cada defecto que le veas en el osciloscopio tiene una causa que ya sabes calcular.

Repasa la realimentación negativa (capítulo 15), el integrador (capítulo 16), el *slew rate* y la excursión de salida del operacional real (capítulo 17), los comparadores con histéresis (capítulo 19) y, sobre todo, el criterio de Barkhausen y el puente de Wien (capítulo 20). Para medir, el osciloscopio de *Circuitos* (capítulo 20); si tiene FFT, mejor.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: calcula cada valor antes de montarlo y compáralo con lo que ves. Todo funciona a 5 V de un USB o de una fuente de laboratorio; **el MCP6002 admite como mucho 6 V** de alimentación (hoja de datos DS20001733L de Microchip, nota 2 de la tabla de continua): no lo conectes a una pila de 9 V. Los electrolíticos tienen polaridad: la banda marca el negativo. Ningún valor de este capítulo está medido: salen de cálculos en Python y de simulaciones en ngspice con los modelos del libro, y el texto dice qué puede cambiar en la mesa.

## Lo que necesitas

- **Dos MCP6002** (cuatro operacionales). Por qué no el LM358 lo verás en «Las medidas esperadas» y en la avería.
- **Resistencias al 5 %**: 10 kΩ (×4), 16 kΩ (×2), 22 kΩ y 56 kΩ. **Al 1 %**: 10 kΩ (×2) y 11 kΩ, para la red de ganancia del Wien (la etapa 2 explica por qué esas tres tienen que ser buenas).
- **Condensadores**: 10 nF (×3), mejor de película o cerámicos C0G que X7R (capítulo 22); 10 µF electrolítico (×2) y 100 nF cerámicos de desacoplo (×2).
- **Dos 1N4148**.
- Placa de prototipos, cables, una alimentación de 5 V (USB o fuente de laboratorio con el límite de corriente a unos 50 mA).
- **Instrumentos**: multímetro y osciloscopio de dos canales (con FFT si lo tiene).

Los dos chips se reparten así: el primero lleva el Wien (A1) y el seguidor de la masa virtual (A4); el segundo, el Schmitt (A2) y el integrador (A3). Cada chip lleva su 100 nF entre las patillas 8 y 4, lo más cerca posible.

## Las medidas esperadas

Este es el circuito completo. Todos los nodos `ref` son el mismo: la masa virtual de 2,5 V que da A4.

```text
  Masa virtual                    Oscilador de Wien (A1)
  5 V                              R1 16k    C1 10n
   |                       sen o--[    ]--||--+--- inp (+ A1)
  Rd1 10k                      |              |
   |                           |        R2 16k || C2 10n
   +--- d ---(+ A4) A4 --- ref |              |
   |         (- A4 = ref)      |             ref
  Rd2 10k   Cd 10u (d-0)       +--[Ra 11k]--m--[Rb 10k]--+-- fb (- A1)
   |                                        |  D1  D2    |
   0                                        +-->|--|<|---+
                                                         |
                                                     Rg 10k
                                                         |
                                                        ref

  Cuadrada y triangular (A2 Schmitt, A3 integrador)
           R1 10k          R2 22k
  tri o---[    ]--- s ---[    ]----o cua (salida de A2)
                    |
               (+ A2), (- A2 = ref)
                     Ri 56k
  cua o-------------[    ]--- n --(- A3)   (+ A3 = ref)
                              |
                         Ci 10n
                              |
                             tri (salida de A3)
```

Primero, lo que sale a mano. La frecuencia del Wien es la del capítulo 20, f₀ = 1/(2π·R·C). La del generador de triangular sale de que el integrador recorre, con pendiente (V_alta − V_ref)/(Ri·Ci), la distancia entre los dos umbrales del Schmitt, que están a ±(V_alta − V_ref)·R1/R2 de la referencia; la amplitud de la cuadrada se va y queda f = R2/(4·R1·Ri·Ci). Los márgenes por tolerancias salen de un Monte Carlo de 500 montajes (capítulo 8), con las resistencias al 5 % y los condensadores al 10 %, quedándonos con el 98 % central:

```python
import math
import random

R, C = 16e3, 10e-9                       # Wien: las dos R y los dos C iguales
R1, R2, RI, CI = 10e3, 22e3, 56e3, 10e-9   # Schmitt e integrador
V_ALTA, V_BAJA, V_REF = 4.975, 0.025, 2.5  # salida del MCP6002 a 25 mV de los raíles

def f_wien(r_a, r_b, c_a, c_b):
    return 1 / (2 * math.pi * math.sqrt(r_a * r_b * c_a * c_b))

def triangular(r1, r2, ri, ci, v_ref=V_REF):
    """Frecuencia, amplitud de pico y ciclo de trabajo de la cuadrada."""
    salto = (V_ALTA - V_BAJA) * r1 / r2     # distancia entre los dos umbrales
    sube = salto * ri * ci / (v_ref - V_BAJA)   # tiempo con la cuadrada abajo
    baja = salto * ri * ci / (V_ALTA - v_ref)   # tiempo con la cuadrada arriba
    return 1 / (sube + baja), salto / 2, baja / (sube + baja)

print(round(f_wien(R, R, C, C), 1))  # => 994.7
f_tri, a_tri, ciclo = triangular(R1, R2, RI, CI)
print(round(f_tri, 1), round(2 * a_tri, 3), ciclo)  # => 982.1 2.25 0.5

# La masa virtual con dos resistencias al 5 % en el peor caso
v_ref_alta = 5 * 10.5e3 / (10.5e3 + 9.5e3)
print(v_ref_alta, round(triangular(R1, R2, RI, CI, v_ref_alta)[2], 3))  # => 2.625 0.525

random.seed(1)
def tol(valor, t):
    return valor * random.uniform(1 - t, 1 + t)

wien, tri = [], []
for _ in range(500):
    wien.append(f_wien(tol(R, 0.05), tol(R, 0.05), tol(C, 0.1), tol(C, 0.1)))
    tri.append(triangular(tol(R1, 0.05), tol(R2, 0.05), tol(RI, 0.05), tol(CI, 0.1))[0])
wien.sort()
tri.sort()
print(round(wien[5]), round(wien[-6]))  # => 907 1105
print(round(tri[5]), round(tri[-6]))  # => 837 1165
```

La simulación del Wien, con la masa virtual de verdad (el divisor y A4) y el arranque provocado con una condición inicial (en la mesa lo arranca el ruido). Deja pasar 80 ms para que la amplitud se asiente, mide en los 20 ms siguientes y calcula la **distorsión armónica total** (THD) con el comando `fourier` de ngspice, que guarda las amplitudes de los armónicos en el vector `fourier11`:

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

Los modelos del libro (capítulos 2, 5, 6 y 17) quedan escritos en `modelos.lib`; el Wien los usa:

```spice
Wien de 1 kHz con MCP6002 a 5 V y diodos en la realimentación
.include modelos.lib
Vcc vcc 0 5
Rd1 vcc d 10k
Rd2 d 0 10k
Cd d 0 10u
X4 d ref vcc 0 ref MCP6002
R1 sen a 16k
C1 a inp 10n
R2 inp ref 16k
C2 inp ref 10n
Rg fb ref 10k
Ra sen m 11k
Rb m fb 10k
D1 m fb D1N4148
D2 fb m D1N4148
X1 inp fb vcc 0 sen MCP6002
.ic v(inp)=2.6 v(d)=2.5 v(ref)=2.5
.control
tran 1u 100m 0 1u uic
meas tran vmax max v(sen) from=80m to=100m
meas tran vmin min v(sen) from=80m to=100m
let vpp = vmax - vmin
let centro = (vmax + vmin)/2
meas tran t1 when v(sen)=2.5 rise=70
meas tran t2 when v(sen)=2.5 rise=90
let f = 20/(t2 - t1)
fourier $&f v(sen)
let mag = fourier11[1]
let thd = 100*sqrt(mag[2]^2+mag[3]^2+mag[4]^2+mag[5]^2+mag[6]^2+mag[7]^2+mag[8]^2+mag[9]^2)/mag[1]
print vpp  $ => 2,744 V ±2 %
print centro  $ => 2,50 V
print f  $ => 988,7 Hz
print thd  $ => 2,47 ±0,2
.endc
.end
```

Y el generador de cuadrada y triangular:

```spice
Cuadrada y triangular con dos MCP6002
.include modelos.lib
Vcc vcc 0 5
Rd1 vcc d 10k
Rd2 d 0 10k
Cd d 0 10u
X4 d ref vcc 0 ref MCP6002
R1 tri s 10k
R2 cua s 22k
X2 s ref vcc 0 cua MCP6002
Ri cua n 56k
Ci n tri 10n
X3 ref n vcc 0 tri MCP6002
.ic v(d)=2.5 v(ref)=2.5 v(tri)=2.5 v(cua)=0.025 v(s)=1.7
.control
tran 1u 30m 0 1u uic
meas tran tmax max v(tri) from=20m to=30m
meas tran tmin min v(tri) from=20m to=30m
let tpp = tmax - tmin
meas tran t1 when v(cua)=2.5 rise=5
meas tran t2 when v(cua)=2.5 rise=15
meas tran tb when v(cua)=2.5 fall=15
let f = 10/(t2 - t1)
let ciclo = 100*(tb - t2)*f
meas tran r10 when v(cua)=0.52 rise=15
meas tran r90 when v(cua)=4.48 rise=15
let subida = r90 - r10
print tmax  $ => 3,639 V
print tmin  $ => 1,362 V
print tpp  $ => 2,276 V
print f  $ => 971,5 Hz
print ciclo  $ => 50 ±0,5
print subida  $ => 6,68 µs ±3 %
.endc
.end
```

| Medida | Esperado (simulado o calculado) | Margen razonable |
|---|---|---|
| Masa virtual `ref` | 2,50 V | 2,38 a 2,63 V (divisor al 5 %) |
| Wien: frecuencia | 989 Hz (995 Hz ideal) | 907 a 1105 Hz |
| Wien: amplitud | 2,74 V pico a pico, centrada en 2,50 V | 2,46 a 2,98 V con la red al 1 %; ±15 % con otros diodos |
| Wien: THD | 2,5 % | 1,5 a 3,3 % |
| Cuadrada: niveles | 0,03 V y 4,97 V | hasta 25 mV de cada raíl (hoja de datos) |
| Triangular: picos | 1,36 V y 3,64 V (2,28 V pico a pico; 2,25 a mano) | ±10 % (cociente R1/R2) |
| Cuadrada y triangular: frecuencia | 972 Hz (982 Hz a mano) | 837 a 1165 Hz |
| Ciclo de trabajo de la cuadrada | 50,0 % | 47,5 a 52,5 % (masa virtual al 5 %) |
| Flancos de la cuadrada (10–90 %) | 6,7 µs | depende del *slew rate*, que solo tiene valor típico |

Los márgenes del Wien en amplitud salen de simular la red de ganancia con sus resistencias al 1 % en los dos extremos (la solución lo explica); la amplitud depende además de la tensión de los diodos, que cambia de un ejemplar a otro y con la temperatura (capítulo 2).

¿Por qué el MCP6002 y no el LM358? Porque con 5 V la salida del LM358 no pasa de unos 3,5 V (VCC − 1,5 V, capítulo 17): la cuadrada quedaría entre 0 y 3,5 V, descentrada respecto a la masa virtual, y el integrador ni siquiera llegaría al umbral superior del Schmitt (la avería lo muestra). A ±9 V el LM358 funcionaría, pero su *slew rate* de 0,3 V/µs haría flancos de unos 50 µs en una cuadrada de 16 V, un 5 % del periodo. El MCP6002 llega a 25 mV de los raíles y sube a 0,6 V/µs: con 5 V tiene la excursión justa y los flancos son ocho veces más cortos.

## Etapa 1: la masa virtual

Monta el divisor de 2 × 10 kΩ con el electrolítico de 10 µF y A4 como seguidor (salida unida a la entrada inversora, divisor a la no inversora). Todo lo demás se refiere a su salida, `ref`. Mide `ref` con el multímetro respecto a masa: entre 2,38 y 2,63 V. Si montas el generador por partes, no dejes al aire los operacionales que aún no uses: conéctalos como seguidores de `ref`.

<details class="ej" markdown="1">
<summary>Pista: por qué no basta el divisor solo</summary>

El divisor tiene una resistencia de Thévenin de 5 kΩ (capítulo 10 de *Circuitos*). Si conectaras las redes del Wien y del integrador directamente a él, sus corrientes (decenas de microamperios que cambian al ritmo de la señal) moverían la «masa» unos cientos de milivoltios al ritmo de la señal, y cada etapa vería la de las otras: el Wien se colaría en la triangular. El seguidor convierte esos 5 kΩ en los ohmios de salida de un operacional realimentado. El electrolítico filtra el ruido y el rizado de los 5 V del USB, con una constante de 5 kΩ · 10 µF = 50 ms.
</details>

## Etapa 2: el oscilador de Wien

Monta A1 con la red serie R1-C1 y la paralela R2-C2 hacia su entrada no inversora, y la red de ganancia Rg, Ra, Rb con los dos diodos en antiparalelo sobre Rb. A la frecuencia f₀ = 994,7 Hz la red de Wien atenúa exactamente a 1/3 y no desfasa (capítulo 20), así que el amplificador tiene que dar ganancia 3 justa. Con señal pequeña, los diodos no conducen y la ganancia es 1 + (Ra + Rb)/Rg = 3,1: un poco más de lo necesario, y la oscilación crece. Al crecer, la tensión en Rb pasa de unos 0,4 V, los diodos empiezan a conducir, la resistencia equivalente de esa rama baja y la ganancia se acerca a 3 desde arriba. La amplitud se queda donde la ganancia media vale exactamente 3: ese es el control de amplitud.

Mira la salida `sen` en el osciloscopio con acoplo en continua: una senoidal de unos 2,7 V pico a pico centrada en 2,5 V. Mide la frecuencia con el cursor o con la medida automática.

<details class="ej" markdown="1">
<summary>Pista: por qué la red de ganancia va al 1 %</summary>

El margen de arranque es pequeño a propósito: cuanto más sobra de ganancia, más tienen que conducir los diodos y más se deforma la senoidal. Con 11 kΩ + 10 kΩ sobre 10 kΩ, la ganancia de pequeña señal es 3,1. Con resistencias al 5 % en el peor caso, (10,45 + 9,5)/10,5 da una ganancia de 2,90: **no arranca**. Al 1 %, el peor caso es 3,058, que sigue por encima de 3. La simulación del peor caso al 5 % lo confirma: a los 80 ms no queda nada.

```spice
Wien con la red de ganancia al 5 % en el peor caso: no arranca
.include modelos.lib
Vcc vcc 0 5
Rd1 vcc d 10k
Rd2 d 0 10k
Cd d 0 10u
X4 d ref vcc 0 ref MCP6002
R1 sen a 16k
C1 a inp 10n
R2 inp ref 16k
C2 inp ref 10n
Rg fb ref 10.5k
Ra sen m 10.45k
Rb m fb 9.5k
D1 m fb D1N4148
D2 fb m D1N4148
X1 inp fb vcc 0 sen MCP6002
.ic v(inp)=2.6 v(d)=2.5 v(ref)=2.5
.control
tran 1u 100m 0 1u uic
meas tran vmax max v(sen) from=80m to=100m
meas tran vmin min v(sen) from=80m to=100m
let vpp = vmax - vmin
print vpp  $ => 0 V ±0,01
.endc
.end
```

Si no tienes resistencias al 1 %, mide varias de 10 kΩ y 11 kΩ con el multímetro y elige la pareja que dé la ganancia más alta, o pon Ra de 12 kΩ y acepta más distorsión.
</details>

<details class="ej" markdown="1">
<summary>Pista: si la senoidal sale recortada arriba y abajo</summary>

La ganancia es demasiado alta y los diodos no llegan a contenerla antes de que la salida toque los raíles: Ra demasiado grande (un 22 kΩ en lugar de 11 kΩ), Rg demasiado pequeña o un diodo abierto (con uno solo, se limita un semiciclo y el otro se recorta). Mide las tres resistencias fuera del circuito y comprueba los diodos con la función de diodo del multímetro: unos 0,6 V en un sentido y nada en el otro.
</details>

## Etapa 3: la cuadrada y la triangular

Monta A2 como Schmitt no inversor: la triangular entra por R1 a su entrada no inversora, la salida cuadrada vuelve por R2 a esa misma entrada, y la inversora va a `ref`. Monta A3 como integrador inversor: Ri desde la cuadrada a su entrada inversora, Ci de ahí a su salida (la triangular), y su no inversora a `ref`. Las dos etapas se cierran en lazo: cuando la cuadrada está abajo, el integrador sube; cuando la triangular llega al umbral superior, el Schmitt cambia, la cuadrada sube y el integrador baja, hasta el umbral inferior.

Mira las dos señales a la vez: la cuadrada entre 0 y 5 V, la triangular entre 1,36 y 3,64 V, cambiando de sentido justo en los flancos de la cuadrada. Mide la frecuencia y el ciclo de trabajo.

<details class="ej" markdown="1">
<summary>Pista: de dónde salen los umbrales</summary>

El Schmitt cambia cuando su entrada no inversora cruza `ref`. Esa entrada es un divisor entre la triangular y la cuadrada: v_s = (v_tri·R2 + v_cua·R1)/(R1 + R2). Igualando a `ref` y despejando, v_tri = ref + (ref − v_cua)·R1/R2. Con la cuadrada abajo (0,025 V) el umbral queda en 2,5 + 2,475 · 10/22 = 3,625 V; con la cuadrada arriba, en 1,375 V. La simulación da 3,639 y 1,362 V: los 14 mV de más son el retardo, porque mientras la cuadrada sube a 0,6 V/µs, el integrador sigue andando.
</details>

<details class="ej" markdown="1">
<summary>Pista: si la cuadrada no es del 50 %</summary>

El ciclo de trabajo depende de que `ref` esté justo en el centro de los dos niveles de la cuadrada: si `ref` vale 2,625 V, el integrador sube con (2,625 − 0,025)/(Ri·Ci) y baja con (4,975 − 2,625)/(Ri·Ci), y el tiempo arriba pasa a ser el 52,5 % del periodo, como calcula el bloque de Python. La triangular sale asimétrica (una rampa más rápida que la otra). Si te importa, cambia el divisor por dos resistencias del 1 % o ajusta `ref` con un potenciómetro.
</details>

## Etapa 4: distorsión y flancos

Con la FFT del osciloscopio sobre la senoidal (ventana de Hann, unos 10 kHz de ancho), verás el fundamental a 1 kHz y armónicos impares: el tercero unos 32 dB por debajo (la simulación da 0,025 veces el fundamental) y el quinto, unos 50 dB por debajo. Casi no hay pares porque los dos diodos recortan igual los dos semiciclos. Con la cuadrada, amplía un flanco: tarda unos 6,7 µs del 10 al 90 %, que es (4,48 − 0,52) V / 0,6 V/µs. Esos flancos tienen dos efectos que puedes ver: la frecuencia del generador baja de 982 a 972 Hz (mientras la cuadrada sube, el integrador recibe menos corriente de la prevista y llega tarde), y los picos de la triangular se pasan de los umbrales unos milivoltios.

<details class="ej" markdown="1">
<summary>Pista: si tu osciloscopio no tiene FFT</summary>

Puedes estimar la distorsión con la tarjeta de sonido y el código del capítulo 28 de *Circuitos*: graba la senoidal (a través de un condensador de 1 µF y un divisor que la deje por debajo de 1 V) y calcula con `amplitud_fase` la amplitud del fundamental y de los armónicos 2.º a 9.º. La THD es la raíz de la suma de los cuadrados de los armónicos dividida por el fundamental, exactamente lo que hace el `let thd` de la simulación.
</details>

## Avería

Te quedaste sin MCP6002 y montaste el generador de cuadrada y triangular con un LM358, que tiene el mismo patillaje. El Wien funciona bien con su MCP6002, pero la triangular sube una vez, **se aplana arriba** y se queda ahí. Mides:

- `ref`: 2,50 V.
- Salida del integrador (`tri`): 3,50 V, fija.
- Salida del Schmitt (`cua`): 0,00 V, fija.
- Alimentación del LM358: 5,0 V.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Con la cuadrada abajo, el Schmitt solo cambia cuando la triangular pase de ref + (2,5 − 0)·10/22 = 3,64 V. Pero la salida del LM358 no sube de unos VCC − 1,5 V = 3,5 V (capítulo 17): el integrador se queda pegado a su techo, saturado, a 0,14 V del umbral, y el lazo se para. Los 3,50 V medidos en `tri` son exactamente el techo del LM358 con 5 V: esa cifra es la que delata la causa. La simulación con los modelos del libro da lo mismo:

```spice
Avería: el generador de cuadrada y triangular con un LM358 a 5 V
.include modelos.lib
Vcc vcc 0 5
Rd1 vcc d 10k
Rd2 d 0 10k
Cd d 0 10u
X4 d ref vcc 0 ref MCP6002
R1 tri s 10k
R2 cua s 22k
X2 s ref vcc 0 cua LM358
Ri cua n 56k
Ci n tri 10n
X3 ref n vcc 0 tri LM358
.ic v(d)=2.5 v(ref)=2.5 v(tri)=2.5 v(cua)=0.025 v(s)=1.7
.control
tran 1u 30m 0 1u uic
meas tran tfin find v(tri) at=30m
meas tran cfin find v(cua) at=30m
print tfin  $ => 3,50 V
print cfin  $ => 0 V ±0,01
.endc
.end
```

Hay tres arreglos: volver al MCP6002 (lo correcto a 5 V); bajar el umbral con R2 de 47 kΩ, que deja la triangular en ±0,53 V y cabe bajo los 3,5 V, aunque la cuadrada seguirá descentrada (0 a 3,5 V respecto a una referencia de 2,5 V) y la triangular, asimétrica; o alimentar el LM358 a ±9 V con la referencia a masa. Fíjate en que la entrada del integrador del LM358 también está a 2,5 V, cerca del límite de su rango en modo común (VCC − 1,5 V): otro motivo para no usarlo aquí, aunque el modelo del libro no lo simule (capítulo 17).

Es el error típico de un esquema propuesto por una IA: «cualquier operacional doble vale». El patillaje es el mismo; la excursión de salida, no.
</details>

## Para ir más allá

- **Salida utilizable**: las tres señales están centradas en 2,5 V. Pon a cada salida un condensador de 10 µF en serie y un potenciómetro de 10 kΩ a masa: tendrás alterna pura con amplitud ajustable. Calcula el corte paso alto que forman (1,6 Hz) y comprueba que no deforma la cuadrada de 1 kHz.
- **Frecuencia ajustable**: cambia Ri por un potenciómetro de 100 kΩ en serie con 10 kΩ. ¿Entre qué frecuencias se mueve? ¿Cambia la amplitud de la triangular? (No: la fijan R1 y R2.) En el Wien hace falta un potenciómetro doble, y las dos pistas tienen que seguirse bien.
- **Menos distorsión**: los diodos recortan dentro de cada ciclo. Los generadores clásicos de baja distorsión controlan la ganancia con un elemento que responde a la amplitud media y no a la instantánea: la bombilla del primer oscilador de Hewlett y Packard (una resistencia que sube al calentarse, y su inercia térmica promedia muchos ciclos), un termistor PTC de vidrio en lugar de Rg, o un JFET como resistencia variable gobernado por un detector de pico. Con un control lento, la THD baja por debajo del 0,1 %. Simula la idea con una resistencia controlada por una fuente B que dependa de la amplitud filtrada.

## Solución

<details class="ej" markdown="1">
<summary>Cálculos, simulación y por qué cada valor</summary>

**Masa virtual.** Divisor de 2 × 10 kΩ: 2,5 V nominales; con el 5 % en el peor caso, 5 · 10,5/(10,5 + 9,5) = 2,625 V (y 2,375 V al revés). El seguidor A4 no cambia el valor, solo la impedancia. El MCP6002 tiene una tensión de offset de hasta ±4,5 mV (tabla de continua de su hoja de datos), despreciable aquí.

**Wien.** Con R = 16 kΩ y C = 10 nF, f₀ = 1/(2π · 16 kΩ · 10 nF) = 994,7 Hz. La simulación da 988,7 Hz: un 0,6 % menos, porque los diodos, al conducir solo en los picos, añaden un pequeño desfase en el fundamental y el oscilador se va a la frecuencia en la que el lazo completo no desfasa (el operacional, con su GBW de 1 MHz y ganancia 3, aporta muy poco: unos 0,2°). Con tolerancias de 5 % y 10 %, el 98 % de los montajes cae entre 907 y 1105 Hz: domina el condensador, por eso merece la pena uno de película o C0G al 5 % o mejor.

La ganancia de pequeña señal es 3,1 y el peor caso con la red al 1 % es 3,058: arranca siempre. La amplitud se fija donde la ganancia media vale 3: hace falta que la rama Rb ‖ diodos baje de 10 kΩ a unos 9 kΩ efectivos en promedio, lo que exige que los diodos conduzcan en los picos, con unos 0,45 V. A mano: con ganancia 3, la entrada inversora sigue a la salida con 1/3 de su amplitud, la corriente por Rg es A/(3·Rg) y la tensión en Rb, sin diodos, sería A·Rb/(3·Rg) = A/3. Para que llegue a unos 0,45 V, A ≈ 1,35 V de pico, 2,7 V pico a pico: la simulación da 2,744 V. Con la red al 1 % en los dos extremos (Ra y Rb un 1 % arriba con Rg un 1 % abajo, y al revés), la simulación da 2,98 y 2,46 V pico a pico, con THD de 3,3 % y 1,5 %: más ganancia de sobra, más amplitud y más distorsión. Los diodos aportan su propia dispersión: un diodo con 20 mV más de caída sube la amplitud en proporción, unos 60 mV de pico, y con la temperatura la amplitud baja al bajar VF (unos −2 mV/°C, capítulo 2).

La THD de 2,47 % sale del vector `fourier11`, cuya fila 1 guarda la amplitud de cada armónico: es la raíz de la suma de los cuadrados del 2.º al 9.º, dividida por el fundamental. La misma cifra que imprime ngspice en su informe. Con un paso de 0,5 µs sale lo mismo; el límite es el modelo del diodo, aproximado: en la mesa espera entre el 1,5 y el 4 %.

**Cuadrada y triangular.** Los umbrales del Schmitt están a ±(4,975 − 0,025)/2 · 10/22 = ±1,125 V de `ref`: picos de 1,375 y 3,625 V, 2,25 V pico a pico. La frecuencia, R2/(4·R1·Ri·Ci) = 22/(4 · 10 · 56 kΩ · 10 nF) = 982 Hz. La simulación da 971,5 Hz y 2,276 V: los flancos de la cuadrada, de 6,7 µs, retrasan cada cambio unos 3 µs y dejan que el integrador se pase del umbral. Con tolerancias, 837 a 1165 Hz: aquí entran cuatro componentes en el producto, por eso el margen es más ancho que el del Wien.

El ciclo de trabajo sale del 50,0 % porque `ref` está justo entre los dos niveles de la cuadrada (0,025 y 4,975 V). Si `ref` se desplaza, el integrador sube y baja a ritmos distintos: con 2,625 V, 52,5 %.

**Flancos.** Del 10 al 90 % de 4,95 V son 3,96 V; a 0,6 V/µs, 6,6 µs; la simulación da 6,68 µs porque el inicio del flanco aún no va a pleno *slew rate*. La hoja de datos solo da el valor típico (0,6 V/µs en la tabla de alterna), sin mínimo: tu chip puede ser algo más lento o más rápido.

**Consumo.** Cuatro operacionales a unos 100 µA típicos (170 µA como máximo), más 250 µA del divisor y las redes: menos de 1 mA.

Si simulas las dos partes en una sola netlist (las dos anteriores, con nombres distintos para R1 y R2 de cada una), dan prácticamente las mismas cifras que por separado (la triangular, 2,281 V pico a pico frente a 2,276 V): la masa virtual con seguidor las aísla.
</details>
