# El modelo promediado

El buck del capítulo 12 da Vout = D·Vin, pero solo si nada cambia: si la entrada baja de 12 a 10 V, la salida baja con ella; si la carga pasa de 0,5 a 1 A, las caídas en el MOSFET, el diodo y la bobina se llevan unos milivoltios más; y en cada cambio la salida oscila un rato antes de asentarse. Una fuente de verdad mide su salida y corrige el ciclo de trabajo sin parar: un **lazo de control**. Y para diseñar un lazo que no oscile hace falta saber cómo responde lo que se controla, la **planta**, a cada frecuencia: su diagrama de Bode.

El problema es que un convertidor conmutado no es un circuito lineal: es un interruptor que cambia la topología cien mil veces por segundo. Este capítulo explica el truco que lo convierte en uno lineal, el **promediado**: cómo sale de él la función de transferencia del buck, con su **doble polo LC** y el **cero de la ESR**, cómo se mide en ngspice con un análisis AC y por qué hay que comprobarla contra la simulación conmutada. Es la base de los tres capítulos siguientes. La estabilidad (ganancia de lazo, márgenes) ya la viste en el capítulo 18 de *Electrónica analógica*; aquí se aplica a una planta nueva.

## Por qué no basta con Vout = D·Vin

Vout = D·Vin es la relación en **régimen permanente**: lo que queda cuando todo se ha asentado. Dice adónde va la salida, pero no cómo llega ni cuánto tarda. Para un lazo de control importa justo lo segundo: si el controlador corrige deprisa algo que la planta transmite con retraso, se pasa de frenada y oscila.

La forma clásica de describir esa dinámica es la respuesta a una pequeña senoide: si el ciclo de trabajo vale 0,43 más una oscilación de 0,01 a 500 Hz, ¿cuánto oscila la salida y con qué desfase? ¿Y a 5 kHz? Esa respuesta, en módulo y fase, frecuencia a frecuencia, es la **función de transferencia** de control a salida, Gvd(f) = v̂out/d̂ (el gorro marca la parte pequeña que oscila alrededor del punto de trabajo). Es el diagrama de Bode del capítulo 23 de *Circuitos*, solo que la entrada no es una tensión sino un ciclo de trabajo.

El análisis AC de SPICE calcula justo eso, pero no sabe hacerlo con un interruptor que conmuta: linealiza el circuito alrededor de un punto de trabajo fijo, y un MOSFET que pasa de cortado a saturado no tiene un punto de trabajo. Hay que darle un circuito que haga lo mismo que el convertidor **en promedio**, sin conmutar.

## Promediar en un periodo

La idea es la del capítulo 12: la bobina y el condensador forman un paso bajo con la frecuencia de corte muy por debajo de la de conmutación. Lo que llega a la salida es, en la práctica, el **valor medio** del nodo de conmutación en cada periodo, y el rizado es un pequeño residuo. Si el ciclo de trabajo cambia despacio comparado con un periodo de 10 µs, la tensión media del nodo sw en cada periodo es:

- durante D·T, el MOSFET conduce y sw vale Vin;
- durante (1 − D)·T, conduce el diodo y sw vale casi 0.

En promedio, ⟨v_sw⟩ = d·Vin, donde d es el ciclo de trabajo de ese periodo (en minúscula, porque ahora puede variar). Lo mismo con la corriente que sale de la fuente de entrada: es la de la bobina mientras el MOSFET conduce y cero el resto, así que ⟨i_in⟩ = d·i_L.

Con esas dos relaciones, el par MOSFET-diodo se sustituye por dos fuentes controladas: una de tensión d·Vin en el nodo sw y una de corriente d·i_L que la entrada entrega. Es el **interruptor promediado** (*averaged switch*): un transformador ideal de relación d:1 que funciona también en continua. Lo que queda detrás (bobina, condensador, carga) es lineal y no se toca:

![Esquema del modelo promediado del buck. A la izquierda, la fuente Vin de 12 V; de ella sale una fuente de corriente controlada que consume d·i_L, la corriente que el interruptor toma de la entrada en promedio. En el nodo sw, una fuente de tensión controlada d·Vin sustituye al MOSFET y al diodo. De sw sale la bobina L de 100 µH con su resistencia DCR de 50 mΩ hasta el nodo out. De out a masa, el condensador C de 100 µF en serie con su ESR de 50 mΩ, y en paralelo la carga R de 5 Ω.](figures/18-averaged-buck.svg "El MOSFET y el diodo, sustituidos por lo que hacen en promedio: d·Vin en la salida del interruptor y d·i_L en su entrada")

Es lo mismo que hiciste en el capítulo 17 para simular deprisa: allí, el modelo promediado servía para no tener que resolver cada conmutación; aquí sirve para algo más, porque es un circuito que SPICE puede linealizar.

El precio es una condición: **el promediado solo vale muy por debajo de la frecuencia de conmutación**. Una variación de d a 40 kHz cambia de un periodo al siguiente, y «el valor medio en un periodo» deja de tener sentido. La regla práctica es fiarse del modelo hasta un décimo de fsw y no esperar nada de él por encima de fsw/2: con 100 kHz, hasta 10 kHz bien, hasta 50 kHz con reservas. Por eso un lazo de control de un convertidor cruza 0 dB hacia fsw/10 como mucho (capítulo 19).

## La función de transferencia del buck

Con el interruptor promediado, una variación d̂ del ciclo de trabajo genera una variación Vin·d̂ en sw (con Vin fija), y lo que llega a la salida es la de un divisor de impedancias: la de la bobina con su resistencia arriba, Z_L = DCR + sL, y abajo la carga en paralelo con el condensador y su ESR, Z_o = R ∥ (ESR + 1/sC). Con s = j2πf (capítulo 22 de *Circuitos*):

Gvd(s) = Vin · Z_o / (Z_L + Z_o)

Desarrollada, es un **segundo orden** con un cero:

Gvd(s) ≈ Vin · (1 + s/ωz) / (1 + s/(Q·ω0) + s²/ω0²)

donde ω0 = 1/√(LC) es la frecuencia de resonancia del LC (capítulo 16 de *Circuitos*), Q el factor de calidad que fijan la carga y las resistencias parásitas, y ωz = 1/(ESR·C) el cero que añade la ESR del condensador. Con los componentes del capítulo 14:

```python
import cmath
import math

L, C, R = 100e-6, 100e-6, 5.0      # buck de referencia (capítulos 12 y 14)
DCR, ESR, VIN = 0.05, 0.05, 12.0

f0 = 1 / (2 * math.pi * math.sqrt(L * C))       # doble polo LC
z0 = math.sqrt(L / C)                            # impedancia característica
q = 1 / (z0 / R + (DCR + ESR) / z0)              # la carga y las pérdidas amortiguan
fz = 1 / (2 * math.pi * ESR * C)                 # cero de la ESR
print(round(f0), z0, round(q, 2), round(fz))  # => 1592 1.0 3.33 31831
```

Tres números que mandan en todo lo que sigue:

- **f0 = 1592 Hz**, el doble polo. Por debajo, la salida sigue al ciclo de trabajo con ganancia Vin; por encima, el LC filtra y la ganancia cae a 40 dB por década, con 180° de retraso.
- **Q = 3,33**. En la resonancia, la ganancia sube Q veces (10,5 dB) por encima de la de continua, y la fase pasa de 0 a −180° en poco más de una octava. Un Q alto es un pico estrecho y un salto de fase brusco: lo peor para un lazo.
- **fz = 31,8 kHz**, el cero de la ESR. A partir de ahí, el condensador es una resistencia, la pendiente vuelve a −20 dB por década y la fase sube 90°.

El Q merece una mirada: la carga de 5 Ω contribuye con z0/R = 0,2 y las resistencias en serie (DCR y ESR) con (0,05 + 0,05)/z0 = 0,1. Con poca carga, el primer término desaparece y el Q crece: con 20 Ω, Q = 1/(0,05 + 0,1) ≈ 6,7. **La planta cambia con la carga**, y el lazo tiene que aguantar todas.

El Bode completo, punto a punto:

```python
def gvd(f, vin=VIN, r=R, rs=DCR):
    """Ganancia de control a salida: divisor entre Z_L y Z_o."""
    s = 2j * math.pi * f
    zo = 1 / (1 / r + 1 / (ESR + 1 / (s * C)))
    return vin * zo / (rs + s * L + zo)

def bode(f):
    g = gvd(f)
    return round(20 * math.log10(abs(g)), 1), round(math.degrees(cmath.phase(g)), 1)

print(bode(10), bode(500), bode(1592))  # => (21.5, -0.1) (22.4, -5.0) (32.0, -87.2)
print(bode(5000), bode(10000))  # => (2.6, -165.1) (-9.8, -159.8)
print(bode(31831), bode(100000))  # => (-27.5, -134.1) (-40.1, -107.4)
```

Cada pareja es el módulo en decibelios y la fase en grados, a 10 Hz, 500 Hz, f0, 5 kHz, 10 kHz, fz y 100 kHz.

En continua, 21,5 dB: 11,9 V de salida por unidad de ciclo de trabajo, los 12 V de Vin menos lo que se queda en la DCR. En la resonancia, 32 dB y −87°. A 5 kHz la fase toca fondo en −165°, y a partir de ahí el cero de la ESR la va devolviendo hacia −90°. Ese mínimo de −165° hacia los 5 kHz es la mala noticia del capítulo 19: si el lazo cruza 0 dB por ahí, el compensador tiene que aportar casi toda la fase que le falta.

## La planta en ngspice: análisis AC del modelo promediado

En SPICE, el interruptor promediado es una fuente B cuya tensión es el producto de dos tensiones del circuito. El ciclo de trabajo es una fuente de tensión, `Vd`, que vale 0,43 en continua y lleva `ac 1`: así el análisis `op` calcula el punto de trabajo con d = 0,43 y el `ac` linealiza el producto alrededor de él, que es exactamente d̂·Vin. La primera netlist escribe los modelos del libro (capítulo 1), que usan las simulaciones conmutadas de más abajo:

```spice
* archivo: potencia.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model MIRLZ44N VDMOS(Vto=1.6 Kp=35 Lambda=0.003 Rd=7m Rs=5m Rg=2 Ksubthres=0.1
+ Cgdmax=1.4n Cgdmin=80p A=0.5 Cgs=1.5n Cjo=0.9n M=0.5 Vj=0.8 Is=2p N=1.05 Rb=6m Tt=60n BV=55 trd1=12m)
.model MIRF9540N VDMOS(pchan Vto=-3.1 Kp=8 Lambda=0.003 Rd=55m Rs=20m Rg=3 Ksubthres=0.1
+ Cgdmax=1n Cgdmin=100p A=0.5 Cgs=1.2n Cjo=0.7n M=0.5 Vj=0.8 Is=5p N=1.05 Rb=20m Tt=100n BV=100)
.model D1N4007 D(IS=7n N=1.9 RS=40m CJO=15p M=0.33 VJ=0.5 TT=4u BV=1000 IBV=5u)
.model DSS34 D(IS=5u N=1.1 RS=25m CJO=250p M=0.5 VJ=0.4 BV=40 IBV=0.5m)
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DSMAJ15A D(IS=1p N=1.2 RS=0.4 CJO=600p BV=16.7 IBV=1m NBV=1.3)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
* Interruptor ideal controlado por tensión: cerrado por encima de 2,5 V.
.model SWIDEAL SW(Ron=10m Roff=100meg Vt=2.5 Vh=0.1)
```

```spice
Modelo promediado ideal del buck: Bode de la planta
Vin in 0 12
Vd d 0 dc 0.43 ac 1
Bsw sw 0 V=v(d)*v(in)
L1 sw x 100u
RL x out 50m
C1 out c 100u
Resr c 0 50m
Rload out 0 5
.control
op
print v(out)  $ => 5,109 V
ac dec 200 10 1meg
let g = vdb(out)
let fase = 180/pi*cph(out)
meas ac g10 find g at=10
meas ac gmax max g
meas ac fres when fase=-90
meas ac fmin min fase
meas ac g10k find g at=10k
print g10  $ => 21,50
print gmax  $ => 32,13
print fres  $ => 1604 Hz
print fmin  $ => -165,1
print g10k  $ => -9,81
.endc
.end
```

Coincide con Python, como debe: es la misma ecuación. El máximo del módulo cae algo por debajo de f0 (hacia 1,55 kHz) y el cruce de −90°, algo por encima (1604 Hz), porque las resistencias desplazan un poco la resonancia. El punto de trabajo, en cambio, dice algo incómodo: 5,109 V. El modelo ideal promete 12 · 0,43 = 5,16 V menos la caída en la DCR, y el convertidor real no da eso.

## Lo que el modelo ideal olvida

La simulación conmutada del buck de referencia, con el MIRF9540N, el DSS34 y la puerta movida por una fuente PULSE de 12 a 0 V en lugar del driver de lado alto del capítulo 8:

```spice
Buck de referencia conmutado, D = 0,43
.include potencia.lib
Vin in 0 12
Cin in 0 22u
Vg g 0 PULSE(12 0 0 20n 20n 4.3u 10u)
M1 sw g in in MIRF9540N
D1 0 sw DSS34
L1 sw x 100u
RL x out 50m
C1 out c 100u
Resr c 0 50m
Rload out 0 5
.control
tran 10n 10m 0 10n uic
meas tran vo avg v(out) from=9.9m to=10m
meas tran rizado pp v(out) from=9.9m to=10m
print vo  $ => 4,904 V
print rizado  $ => 15 mV ±10 %
.endc
.end
```

4,90 V, no 5,11. Faltan 200 mV, y no es un detalle: un 4 % de error en la ganancia de continua. Las cuentas del capítulo 7 dicen dónde están. Mientras conduce el MOSFET, sw no vale 12 V, sino 12 V menos la caída en su Rds(on) (unos 93 mΩ con −12 V en la puerta); y mientras conduce el diodo, sw no vale 0, sino −VF, unos −0,37 V con 1 A. Un modelo promediado más fiel cambia la fuente ideal por:

⟨v_sw⟩ = d·(Vin − Rds·i_L) − (1 − d)·(VF0 + r_d·i_L)

con el diodo aproximado por una recta: VF0 = 0,317 V y una resistencia dinámica r_d de unos 53 mΩ (los 25 mΩ de RS del modelo más n·VT/I ≈ 28 mΩ a 1 A, capítulo 2 de *Electrónica analógica*), que dan los 0,37 V a 1 A. Una fuente B sabe usar la corriente de una fuente de 0 V puesta en serie con la bobina:

```spice
Modelo promediado con las perdidas del MOSFET y del diodo
Vin in 0 12
Vd d 0 dc 0.43 ac 1
Bsw sw 0 V=v(d)*(v(in)-0.093*i(Vs)) - (1-v(d))*(0.317+0.053*i(Vs))
Vs sw s1 0
L1 s1 x 100u
RL x out 50m
C1 out c 100u
Resr c 0 50m
Rload out 0 5
.control
op
print v(out)  $ => 4,862 V
ac dec 200 10 1meg
meas ac g10 find vdb(out) at=10
meas ac gmax max vdb(out)
meas ac m500 find vm(out) at=500
meas ac m1500 find vm(out) at=1.5k
meas ac m5k find vm(out) at=5k
print g10  $ => 21,58
print gmax  $ => 30,48
print m500  $ => 13,18
print m1500  $ => 33,0
print m5k  $ => 1,378
.endc
.end
```

4,86 V: de 200 mV de error a 40 mV. Lo que queda son los retrasos de conmutación del capítulo 7, que alargan un poco el tiempo efectivo de conducción. Y el pico de resonancia ha bajado de 32,1 a 30,5 dB: al derivar la fuente con respecto a i_L aparece una resistencia en serie de d·Rds + (1 − d)·r_d ≈ 0,07 Ω que se suma a la DCR y amortigua el LC. Es una lección que vale para cualquier convertidor: **las pérdidas amortiguan**. Un buck con MOSFET síncrono de pocos miliohmios y bobina buena tiene un pico más alto que uno con diodo, y es más difícil de compensar.

## Comprobarlo contra la simulación conmutada

Un modelo hay que confrontarlo con algo que no dependa de él. La prueba directa es hacer en el circuito conmutado lo que el análisis AC hace en el promediado: modular el ciclo de trabajo con una senoide pequeña y medir cuánto oscila la salida a esa frecuencia.

Para modular el ciclo de trabajo, la puerta ya no puede ser una PULSE fija. Un **modulador PWM** compara una tensión de control `vc` con una rampa de 0 a 1 V que se repite cada 10 µs: mientras vc supera a la rampa, el MOSFET conduce, así que d = vc. Es el mismo bloque que usará el lazo analógico del capítulo 19. El comparador es una fuente B con una tanh muy empinada (una transición de 1 mV de anchura) en lugar de un salto, que a ngspice le sienta mejor. Con vc = 0,43 + 0,01·sen(2πft), la componente de la salida a f se saca con la media del producto por un seno y un coseno, sobre un número entero de periodos (el truco del capítulo 13 de *Electrónica analógica*); las condiciones iniciales de la bobina y el condensador (`ic=`) ponen el circuito cerca del régimen permanente para no esperar al arranque:

```spice
Buck conmutado con el ciclo de trabajo modulado: ganancia a tres frecuencias
.include potencia.lib
.param fm=500
Vin in 0 12
Cin in 0 22u
Vramp ramp 0 PULSE(0 1 0 9.98u 10n 10n 10u)
Bvc vc 0 V=0.43+0.01*sin(2*pi*fm*time)
Bg g 0 V=6-6*tanh(2000*(v(vc)-v(ramp)))
M1 sw g in in MIRF9540N
D1 0 sw DSS34
L1 sw x 100u ic=0.98
RL x out 50m
C1 out c 100u ic=4.9
Resr c 0 50m
Rload out 0 5
.control
foreach f 500 1500 5000
  alterparam fm=$f
  reset
  tran 10n 8.9999m 5m 10n uic
  linearize v(out)
  let w = 2*pi*$f*time
  let amp = 2*sqrt(mean(v(out)*sin(w))^2 + mean(v(out)*cos(w))^2)
  let ganancia = amp/0.01
  let const.g$f = ganancia
end
print const.g500  $ => 13,13 ±2 %
print const.g1500  $ => 32,56 ±2 %
print const.g5000  $ => 1,384 ±2 %
.endc
.end
```

Los 4 ms de medida, de 5 a 9 ms, son 2, 6 y 20 periodos exactos de las tres frecuencias. La comparación, en veces (módulo de Gvd):

| Frecuencia | Promediado ideal | Promediado con pérdidas | Conmutado |
|---|---|---|---|
| 500 Hz | 13,11 | 13,18 | 13,13 |
| 1,5 kHz | 39,4 | 33,0 | 32,6 |
| 5 kHz | 1,348 | 1,378 | 1,384 |

Lejos de la resonancia, los tres coinciden con un 3 % de diferencia; cerca de ella, el modelo ideal se pasa un 21 %, porque olvida el amortiguamiento de las pérdidas, y el modelo con pérdidas acierta con un 1,5 %. Por eso el capítulo 19 diseña con el modelo con pérdidas y comprueba siempre el resultado final en conmutado.

!!! nota "Por qué no medir directamente con un análisis AC del conmutado"
    ngspice no puede hacer un análisis AC de un circuito que conmuta: su punto de trabajo `op` es un único estado, con el MOSFET encendido o apagado. Los simuladores especializados (SIMPLIS, PLECS) calculan el Bode de un convertidor conmutado inyectando perturbaciones periodo a periodo, que es lo mismo que acabas de hacer a mano con la `foreach`. En el laboratorio se hace igual: un analizador de respuesta en frecuencia inyecta una senoide en el lazo y mide a esa frecuencia.

## Las otras dos funciones de transferencia

El ciclo de trabajo es la entrada que maneja el controlador, pero hay otras dos que el controlador sufre:

- **De la entrada a la salida**, Gvg = v̂out/v̂in: cómo pasa a la salida una perturbación de Vin (el rizado de 100 Hz de una fuente rectificada, una batería que cae). Con el interruptor promediado, una variación de Vin entra en sw multiplicada por D, así que Gvg tiene la misma forma que Gvd, escalada por D/Vin: 0,43 en continua, con el mismo pico de resonancia. Sin lazo, el 43 % del rizado de entrada llega a la salida, y amplificado 3,3 veces cerca de 1,6 kHz.
- **La impedancia de salida**, Zout: cuánto baja la salida por cada amperio de más que pide la carga. Con el interruptor promediado y d fijo, sw es una fuente ideal, así que Zout es (DCR + sL) en paralelo con (ESR + 1/sC) y con R.

La segunda decide el **escalón de carga** del capítulo 19. Con la misma netlist con pérdidas, cambiando la fuente `ac` de sitio (una fuente de corriente de prueba en la salida):

```spice
Impedancia de salida del buck en lazo abierto
Vin in 0 12
Vd d 0 0.43
Bsw sw 0 V=v(d)*(v(in)-0.093*i(Vs)) - (1-v(d))*(0.317+0.053*i(Vs))
Vs sw s1 0
L1 s1 x 100u
RL x out 50m
C1 out c 100u
Resr c 0 50m
Rload out 0 5
Iz out 0 dc 0 ac 1
.control
ac dec 200 10 1meg
meas ac z10 find vm(out) at=10
meas ac zmax max vm(out)
meas ac fzmax when vp(out)=0 cross=1
print z10  $ => 0,1175
print zmax  $ => 2,715
print fzmax  $ => 1,60 kHz ±2 %
.endc
.end
```

En continua, 0,12 Ω: las resistencias en serie del camino de potencia, que cada amperio de más convierte en 120 mV menos. En la resonancia, 2,7 Ω: un escalón de carga excita el LC y la salida oscila a 1,6 kHz con amplitudes de voltios por amperio. Un lazo que cruce a 10 kHz divide esa impedancia por la ganancia de lazo hasta varios kilohercios; uno que cruce a 500 Hz, como el digital del capítulo 21, apenas la toca en la resonancia y depende del amortiguamiento que le dé al LC.

## Modo discontinuo: otra planta

Todo lo anterior supone **modo continuo** (capítulo 12): la corriente de la bobina nunca llega a cero. Con poca carga, el valle del rizado de corriente toca cero y el diodo se corta antes de que acabe el periodo. A partir de ahí, la bobina empieza cada periodo descargada: ya no guarda estado de un periodo al siguiente y deja de ser una variable de la dinámica.

```python
FSW, VOUT, VF = 100e3, 4.9, 0.37
D = (VOUT + VF) / (VIN + VF)                     # balance voltios-segundo con el diodo
delta_i = (VIN - VOUT) * D / (L * FSW)           # rizado de corriente
print(round(D, 3), round(delta_i, 3), round(VOUT / (delta_i / 2)))  # => 0.426 0.302 32
```

El rizado de 0,30 A pone el límite en una corriente media de 0,15 A: por debajo, unos 32 Ω de carga, el buck de referencia entra en discontinuo. Allí Gvd pierde el doble polo: queda un **polo simple**, a una frecuencia que depende de la carga, más uno muy alto, cerca de fsw. La ganancia de continua también cambia (ya no es Vin, porque Vout deja de valer D·Vin). Un compensador pensado para el doble polo sigue siendo estable en discontinuo, porque la planta es más benigna, pero el lazo se vuelve más lento. Lo que hay que comprobar es la transición: el arranque y los escalones que cruzan esa frontera, que el capítulo 22 prueba con la simulación en C.

## Lo que el modelo no ve

El promediado tira información a la basura a cambio de linealidad, y conviene saber cuál:

- **El rizado.** El modelo da el valor medio; el rizado de 15 mV sale del análisis del capítulo 14. Si el lazo mide la salida con un ADC, muestrea un punto concreto del rizado, no la media (capítulo 21).
- **Lo que pasa cerca de fsw.** Por encima de unos 10 kHz, el modulador PWM no es una ganancia simple: muestrea la tensión de control una vez por periodo. Con control en modo corriente, ese muestreo crea un doble polo a fsw/2 que el capítulo 20 no puede ignorar.
- **Las no linealidades grandes.** El modelo con fuentes B es válido para grandes señales (d puede ir de 0 a 1 en un `tran`), pero no sabe que el ciclo de trabajo no puede salir de [0, 1], ni que la bobina se satura (capítulo 4), ni que el modo cambia a discontinuo. Para un arranque o un cortocircuito, simulación conmutada.

## En la mesa

Sin lazo todavía, la forma más sencilla de ver la planta es su **respuesta a un escalón**: cambiar el ciclo de trabajo de golpe y mirar cómo llega la salida al valor nuevo. Monta el buck del capítulo 14 con el driver de lado alto del capítulo 8, alimentado a 12 V desde una fuente de laboratorio con el límite de corriente a 1,5 A, y una carga de 5 Ω y 10 W (dos de 10 Ω y 5 W en paralelo; **se calientan**: no las toques en marcha). El ATmega genera el PWM con el Timer1 a 100 kHz (TOP = 159, como en el capítulo 21) y cambia OCR1A cada 5 ms entre 55 y 68, es decir, entre 56 y 69 cuentas en alto de 160: d = 0,35 y d = 0,43.

Con el osciloscopio en la salida (sonda en x10, acoplamiento en continua y la pinza de masa corta, junto al condensador de salida) y el disparo en el flanco del pin que cambia OCR1A, la simulación conmutada del mismo escalón (con el comparador de antes y vc pasando de 0,35 a 0,43 a los 4 ms) da:

```spice
Escalon del ciclo de trabajo de 0,35 a 0,43 en el buck conmutado
.include potencia.lib
Vin in 0 12
Cin in 0 22u
Vramp ramp 0 PULSE(0 1 0 9.98u 10n 10n 10u)
Vvc vc 0 PWL(0 0.35 4m 0.35 4.0001m 0.43)
Bg g 0 V=6-6*tanh(2000*(v(vc)-v(ramp)))
M1 sw g in in MIRF9540N
D1 0 sw DSS34
L1 sw x 100u ic=0.79
RL x out 50m
C1 out c 100u ic=3.95
Resr c 0 50m
Rload out 0 5
.control
tran 10n 8m 0 10n uic
meas tran v0 avg v(out) from=3.8m to=4m
meas tran v1 avg v(out) from=7.8m to=8m
meas tran vpico max v(out) from=4m to=5m
let sobre = (vpico - v1)/(v1 - v0)*100
meas tran t1 when v(out)=v1 cross=1 from=4m
meas tran t2 when v(out)=v1 cross=3 from=4m
let frec = 1/(t2 - t1)
print v0  $ => 3,916 V
print v1  $ => 4,873 V
print sobre  $ => 56,7 ±3 %
print frec  $ => 1582 Hz ±2 %
.endc
.end
```

De 3,92 a 4,87 V, con una sobreoscilación del 57 % (la salida sube hasta 5,41 V antes de asentarse) y un rizo a 1,58 kHz que tarda un par de milisegundos en apagarse. Es el segundo orden de Q ≈ 3: con ζ = 1/(2Q), la fórmula del capítulo 18 de *Electrónica analógica* da un 62 % sin las pérdidas; con ellas, algo menos. En tu montaje, espera la frecuencia entre 1,4 y 1,8 kHz (la bobina y el electrolítico tienen tolerancias del 20 %) y una sobreoscilación algo menor si tu bobina o tus cables tienen más resistencia. Mide también el rizado con acoplamiento en alterna: unos 15 mV de pico a pico, casi todo de la ESR.

## Avería

Has cambiado el condensador de salida por otro de 100 µF que había en un cajón. El escalón ya casi no oscila: la salida llega al valor nuevo con una sola sobreoscilación pequeña. Pero el rizado de salida, en alterna, ha pasado de 15 a unos 150 mV de pico a pico, con forma de triángulo, no de parábolas.

<details class="ej" markdown="1">
<summary>¿Qué tiene el condensador nuevo y qué le pasará a un lazo de control?</summary>

Un rizado triangular, en fase con la corriente de la bobina, es caída en la ESR: ΔI·ESR. Con ΔI ≈ 0,3 A, 150 mV piden una ESR de unos 0,5 Ω: un electrolítico de propósito general, viejo o pensado para baja frecuencia, no uno de baja ESR (capítulo 4). Esa misma ESR amortigua el LC: Q = 1/(z0/R + (DCR + ESR)/z0) = 1/(0,2 + 0,55) ≈ 1,3, y por eso el escalón casi no oscila.

```python
def con_esr(esr):
    q = 1 / (z0 / R + (DCR + esr) / z0)
    return round(q, 2), round(1 / (2 * math.pi * esr * C)), round(0.302 * esr * 1000)

print(con_esr(0.05), con_esr(0.5))  # => (3.33, 31831, 15) (1.33, 3183, 151)
```

Para cada ESR: el Q, el cero en hercios y el rizado en milivoltios.

Para un lazo, la planta es otra: el cero de la ESR baja de 31,8 a 3,2 kHz. Un compensador diseñado para el condensador bueno (capítulo 19) recibe 90° más de fase y mucha más ganancia por encima de 3 kHz: el cruce se va hacia arriba, hacia donde el modelo promediado ya no es fiable, y el margen de ganancia a fsw/2 puede desaparecer. Además, la ESR de un electrolítico cambia con la temperatura (se multiplica varias veces en frío) y con la edad. Por eso el capítulo 14 elige el condensador por su ESR, no solo por su capacidad, y por eso el compensador se comprueba con la ESR mínima y la máxima de la hoja.
</details>

## Resumen

- Un lazo de control necesita la **función de transferencia** de la planta, y el análisis AC no sabe linealizar un interruptor que conmuta.
- El **promediado** sustituye el MOSFET y el diodo por lo que hacen en un periodo: d·Vin en el nodo de conmutación y d·i_L tomada de la entrada (el **interruptor promediado**). Vale muy por debajo de fsw: hasta fsw/10 con confianza.
- El buck tiene un **doble polo LC** en f0 = 1/(2π√(LC)) (1,59 kHz en el de referencia), con un pico de Q (3,3 con 5 Ω, más con menos carga) y una caída de fase de 180°, y un **cero de la ESR** en 1/(2π·ESR·C) (31,8 kHz) que devuelve 90°.
- En ngspice, una fuente B `V=v(d)*v(in)` con `Vd … dc 0.43 ac 1` da el Bode con un `ac`. Añadirle la Rds(on) y el diodo corrige la ganancia de continua y **amortigua la resonancia**: las pérdidas bajan el pico de 32,1 a 30,5 dB.
- El modelo se comprueba modulando el ciclo de trabajo en la **simulación conmutada**: coincide con un 1,5 % cuando incluye las pérdidas.
- Además de Gvd están **Gvg** (de la entrada a la salida) y la **impedancia de salida**, que en la resonancia llega a 2,7 Ω y decide el escalón de carga.
- Con poca carga, el buck entra en **discontinuo** (por debajo de 0,15 A en el de referencia) y la planta pasa a tener un polo simple.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Si cambias la bobina del buck de referencia por una de 47 µH, ¿qué pasa con f0, Q y el cero de la ESR? ¿Y con el modo discontinuo?</summary>

f0 = 1/(2π√(47 µH · 100 µF)) ≈ 2,32 kHz: sube con la raíz de la relación. z0 = √(L/C) baja a 0,69 Ω, así que el término de la carga, z0/R, baja a 0,14 y el de las pérdidas, (DCR + ESR)/z0, sube a 0,15 (si la DCR sigue en 50 mΩ): Q ≈ 1/(0,14 + 0,15) ≈ 3,4, casi igual. El cero de la ESR no depende de L: sigue en 31,8 kHz. El rizado de corriente se duplica de largo (0,64 A), así que el límite del discontinuo sube a 0,32 A de carga, y el rizado de tensión también crece. A cambio, el doble polo sube y el lazo puede cruzar más arriba.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe en ngspice el modelo promediado de un boost (capítulo 13) con una fuente B y mide su Gvd. ¿Qué cambia respecto al buck?</summary>

En el boost, el interruptor está en el lado de masa y el diodo hacia la salida. Promediado, la tensión media en el nodo del interruptor es (1 − d)·Vout y la corriente media del diodo, (1 − d)·i_L: `Bsw sw 0 V=(1-v(d))*v(out)` en el extremo de la bobina que va al interruptor y `Bd 0 out I=(1-v(d))*i(Vs)` entregando corriente a la salida, con `Vs` en serie con la bobina para medir i_L. Al analizar con `ac` aparecen dos novedades: el doble polo se mueve con el punto de trabajo (la L efectiva es L/(1 − D)²), y hay un **cero en el semiplano derecho**: la ganancia sube como la de un cero normal, pero la fase baja otros 90°. Físicamente, al alargar d, el diodo conduce menos tiempo y la salida primero baja antes de subir. Ese cero limita el ancho de banda del lazo de un boost muy por debajo de su doble polo.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te diseña el lazo de un buck «con el modelo ideal Vin·d, porque las pérdidas son pequeñas» y te asegura 45° de margen de fase. ¿Qué compruebas antes de fiarte?</summary>

Tres cosas. Primero, con qué carga lo calculó: el Q del LC depende de ella, y con poca carga el pico es mayor (y en discontinuo la planta es otra); el margen hay que comprobarlo en todo el rango de carga. Segundo, con qué ESR: el cero se mueve con el condensador, su temperatura y su edad, y un cerámico tiene una ESR diez veces menor que un electrolítico. Tercero, que el resultado aguanta en la simulación conmutada o en la mesa: las pérdidas amortiguan, así que suelen jugar a favor del margen, pero cambian la ganancia de continua y la forma del pico, y el modulador real puede tener una ganancia distinta de la supuesta. Si la frecuencia de cruce está por encima de fsw/10, desconfía del modelo promediado en sí.
</details>
