# Proyecto de mesa: cargador solar con MPPT

El último proyecto junta casi todo el libro en un aparato que funciona solo: un panel solar de 10 W carga una celda LiFePO4 a través del buck de referencia, y el ATmega decide en cada instante cuánta energía sacar del panel. Lo difícil no es el convertidor, que ya conoces, sino que la fuente ya no es una fuente de laboratorio: un panel es una fuente de corriente que se hunde si le pides demasiado, y su punto de máxima potencia se mueve con cada nube. El algoritmo que lo persigue, **perturbar y observar** (P&O), cabe en veinte líneas de C, y lo probarás primero en el PC contra un panel, un buck y una celda simulados antes de dejarlo suelto con una batería de verdad.

Repasa el buck y sus pérdidas (capítulos 12 y 14), el driver de lado alto (capítulo 8), el modelo promediado (capítulo 18), el control digital (capítulo 21), el modelo de celda y la seguridad del litio (capítulo 23), la carga CC/CV (capítulo 24) y el layout (capítulo 26). Del lado del microcontrolador, el ADC (capítulo 16 de *Electrónica digital*) y el Timer1 en fast PWM (capítulo 14 de *Electrónica digital*).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el algoritmo es corto y el objetivo es que lo escribas tú y lo veas fallar en el simulador antes que en la mesa. Las pistas están plegadas. Seguridad: nada se conecta a la red de 230 V; la tensión más alta es la del panel en vacío, unos 22 V (más con frío). La celda es **LiFePO4**, la química más tolerante (capítulo 23), pero sigue guardando unos 8 Wh: cárgala siempre sobre una superficie que no arda, con el fusible puesto, sin dejarla sola y nunca por encima de 3,65 V ni por debajo de 0 °C. No cortocircuites sus bornes ni para probar el fusible. Al sol, el marco del panel quema y el diodo del buck y la resistencia de carga de la etapa 2 se calientan: no los toques en marcha.

## Qué vas a construir

![Esquema eléctrico del cargador solar. A la izquierda, el panel de 10 W entre el nudo pv y masa, con un condensador Cin de 22 µF y 35 V a masa. Del nudo pv sale el MOSFET de canal P MIRF9540N, con la fuente en pv y el drenador en el nudo sw; su puerta la mueve el driver del capítulo 8, con un zener de 5,1 V añadido en serie con el colector de Q1, y el driver recibe la orden del pin OC1A (PB1) del ATmega. Del nudo sw a masa va el diodo SS34, con el ánodo a masa. La bobina de 100 µH une sw con el nudo bat, que tiene un condensador Cout de 100 µF a masa. De bat, un fusible de 3 A lleva al positivo de la celda LiFePO4 A123 ANR26650M1-B; su negativo va a masa a través de la resistencia de medida Rm de 0,05 Ω. La tensión de Rm entra en un MCP6002 con ganancia 40 (39 kΩ y 1 kΩ) cuya salida va a ADC1. Un divisor de 22 kΩ y 47 kΩ lleva la tensión de bat a ADC0; otro de 100 kΩ y 22 kΩ lleva la de pv a ADC2; una NTC de 10 kΩ pegada a la celda, con 10 kΩ hacia 5 V, va a ADC3. Junto al divisor del panel, un regulador 7805 alimentado desde pv da los 5 V del ATmega, del amplificador y del driver. El otro extremo de la NTC va a masa.](figures/28-solar-charger.svg "El cargador: el buck de referencia entre el panel y la celda, con cuatro medidas para el ATmega y el PWM de vuelta al driver")

El aparato hace tres cosas, en este orden de prioridad:

1. **Proteger la celda**: nunca por encima de 3,65 V, nunca más de 2 A, nunca fuera de 0–45 °C. Si la tensión pasa de 3,65 V, se para y no vuelve a arrancar solo.
2. **Cargar con CC/CV**: corriente limitada a 2 A hasta 3,60 V, y después tensión constante hasta que la corriente cae a C/20 (125 mA).
3. **Exprimir el panel**: mientras ningún límite mande, buscar el ciclo de trabajo que saca más corriente hacia la celda.

Por el puerto serie, el ATmega cuenta una vez por segundo lo que ve, en cuentas del ADC: estado, ciclo de trabajo, tensión de la celda, corriente, tensión del panel y temperatura.

## Lo que necesitas

- **Panel solar**: uno de 10 Wp y unos 18 V, como el Waveshare «Solar Panel (18V 10W)». Según su página de producto: 10 Wp, 17,6 V y 0,57 A en el punto de máxima potencia, 21,6 V en vacío y 0,61 A en cortocircuito, de silicio policristalino, 340 × 232 × 17 mm. No da las condiciones de prueba; se supone que son las estándar (STC: 1000 W/m² y 25 °C en la célula), como en todos los paneles. Cualquier panel de 12 V nominales y 5–10 W sirve con otros números.
- **Celda**: una LiFePO4 **A123 ANR26650M1-B** (2,5 Ah, 3,3 V nominales; se carga a 3,6 V según su hoja) con su portapilas de 26650 y cables de 0,5 mm² o más. No uses una de ion de litio: el firmware está ajustado a 3,6 V y una NMC se quedaría a medio cargar, pero sobre todo no tiene sentido arriesgar una química más delicada en un primer cargador.
- **Protección independiente**: un **fusible de 3 A** rápido en serie con el positivo de la celda, lo más cerca posible de ella. Si tienes una placa de protección 1S para LiFePO4, añádela entre la celda y el resto, con sus umbrales comprobados en su hoja (las de ion de litio con DW01A cortan a 4,3 V: no protegen una LFP).
- **El buck**, el de referencia con tres cambios (la sección siguiente explica por qué): MIRF9540N (un IRF9540N), diodo **SS34**, bobina de **100 µH con 3 A de saturación o más** y DCR de unos 50 mΩ, Cin de **22 µF y 35 V o más**, Cout de 100 µF y 10 V o más.
- **El driver** del capítulo 8 (dos 2N3904, un 2N3906 y sus resistencias) con un **zener de 5,1 V y ½ W** añadido.
- **Medidas**: resistencia de medida de **0,05 Ω, 1 % y 1 W**; un **MCP6002** con 39 kΩ y 1 kΩ al 1 %; divisores de 22 kΩ/47 kΩ y 100 kΩ/22 kΩ al 1 %; una NTC de 10 kΩ y B = 3950 con su resistencia de 10 kΩ; condensadores de 100 nF en cada entrada del ADC.
- **Control**: un ATmega328P en una placa con cristal de 16 MHz y conversor USB-serie (un Arduino Uno o Nano, programado sin el framework) y un regulador **7805** con sus condensadores, alimentado desde el panel.
- **Para la etapa 2**: una resistencia de 2,2 Ω y 10 W.
- **Instrumentos**: fuente de laboratorio de 0–20 V con límite de corriente; dos multímetros (uno como amperímetro de 10 A en serie con la celda); osciloscopio; una lámpara halógena o un día de sol con alguna nube; termómetro de termopar.
- Montaje en placa de topos o soldado, con el lazo caliente (Cin, MOSFET, diodo) apretado y la masa de potencia separada de la de señal hasta un solo punto (capítulo 26). La protoboard no aguanta 2 A con garantías.

## El circuito

Es el buck de referencia (capítulo 1), pero tres de sus condiciones cambian, y con ellas algunas piezas:

- **La entrada ya no es de 12 V.** El panel da hasta 21,6 V en vacío a 25 °C, y más con frío, porque la tensión de un panel de silicio cristalino sube con el frío (−0,35 % por grado en la tensión en vacío es lo que dan, por ejemplo, las hojas de los paneles policristalinos de Victron; la página del Waveshare no da su coeficiente). Cin y el diodo tienen que aguantarlo con margen: 35 V para Cin, y el SS34 es de 40 V.
- **El driver tira la puerta a 0 V.** Con 12 V de entrada daba V_GS ≈ −12 V; con 21,6 V daría −21 V, más allá de los ±20 V del máximo absoluto del IRF9540N. El zener de 5,1 V en serie con el colector de Q1 hace que el nudo de las bases ya no baje de unos 5,2 V, así que la puerta se queda en unos 5,9 V y V_GS va de −8 a −16 V en todo el rango del panel: de sobra para encender el MOSFET y lejos del límite.
- **La corriente es de 2 A, no de 1 A.** 10 W en una celda de 3,3 V serían unos 3 A. Se limita a 2 A (0,8C, por debajo de la carga de 2,5 A hasta 3,6 V en 60 minutos y de la rápida de 10 A que da la hoja de A123) porque la bobina, el diodo y la resistencia de medida se calientan con el cuadrado de la corriente. Por eso la bobina tiene que aguantar 3 A sin saturarse: la corriente de pico es la media más medio rizado, y el límite no es exacto.

La celda se mide con una resistencia de 0,05 Ω en su negativo, en el lado bajo, para que el amplificador trabaje cerca de masa. Tiene un precio: el divisor de la batería mide de su positivo a masa, así que ve la celda **más** la caída en esa resistencia (100 mV a 2 A). El firmware lo acepta: la fase de tensión constante empieza un poco antes, pero al final de la carga, con 125 mA, el error es de 6 mV.

Por la noche, el ATmega se apaga con el panel (el 7805 se queda sin entrada) y nada descarga la celda salvo el divisor de 69 kΩ, unos 48 µA: tardaría años en vaciarla. El diodo del buck y el propio panel impiden que la celda alimente nada hacia atrás.

## Las medidas esperadas

Lo primero es el panel. El modelo de un diodo (una fuente de corriente proporcional a la luz, un diodo que se come parte de ella y una resistencia en serie) se ajusta a los cuatro datos de la página: con 36 células en serie, n = 1,3 y R_s = 1,27 Ω, sale una curva que pasa por el punto de máxima potencia y por la tensión en vacío. El número de células no lo da Waveshare; 36 es lo habitual en los paneles de «12 V».

```python
import math

ISC, VOC, NS, N, RS = 0.61, 21.6, 36, 1.3, 1.27     # página del panel, más 36 células, n y Rs
VT = 1.380649e-23 * 298.15 / 1.602176634e-19        # tensión térmica a 25 °C
A = N * NS * VT                                     # la de las 36 uniones en serie
I0 = ISC / (math.exp(VOC / A) - 1)                  # la que hace que en vacío salgan 21,6 V


def corriente(v, sol=1.0):
    """Corriente del panel a la tensión v: i = Iph - I0·(e^((v + i·Rs)/A) - 1), por bisección."""
    lo, hi = 0.0, ISC * sol
    for _ in range(60):
        i = (lo + hi) / 2
        if ISC * sol - I0 * (math.exp((v + i * RS) / A) - 1) - i > 0:
            lo = i
        else:
            hi = i
    return (lo + hi) / 2


def mpp(sol=1.0):
    """Potencia máxima y su tensión, barriendo de 10 en 10 mV."""
    return max((v / 100 * corriente(v / 100, sol), v / 100) for v in range(2200))


p, v = mpp()
p2, v2 = mpp(0.5)
print(f"I0 = {I0:.3e} A, N para SPICE = {N * NS:.1f}")  # => I0 = 9.632e-09 A, N para SPICE = 46.8
print(f"pleno sol: {p:.2f} W a {v:.2f} V, {p / v:.3f} A")  # => pleno sol: 10.03 W a 17.62 V, 0.569 A
print(f"medio sol: {p2:.2f} W a {v2:.2f} V")  # => medio sol: 4.88 W a 17.15 V
print(f"{corriente(12.0):.3f} A a 12 V, {corriente(19.0):.3f} A a 19 V")  # => 0.610 A a 12 V, 0.492 A a 19 V
```

![Curvas de un panel de 10 W, calculadas con el modelo de un diodo. En el eje horizontal, la tensión del panel de 0 a 22 V; en el vertical, la corriente de 0 a 0,7 A a la izquierda y la potencia de 0 a 11 W a la derecha. La curva de corriente a pleno sol es casi plana en 0,61 A hasta unos 15 V y cae en picado hasta cero en 21,6 V; la de medio sol hace lo mismo a 0,305 A y llega a cero un poco antes. Las curvas de potencia son jorobas con su máximo marcado con un punto: 10,03 W en 17,62 V a pleno sol y 4,88 W en 17,15 V a medio sol. Encima, una marca en el codo y dos flechas indican que a la izquierda del máximo el panel se comporta como una fuente de corriente y a la derecha como una fuente de tensión. Las curvas de medio sol van en trazo discontinuo.](figures/28-pv-curve.svg "El panel: una fuente de corriente hasta el codo, una de tensión después, y el máximo de potencia justo en el codo")

Lo importante está en la forma: a la izquierda del codo, el panel da casi la misma corriente a cualquier tensión, y la potencia crece con la tensión; a la derecha, la corriente se desploma. El máximo está siempre en el codo, a un 80 % de la tensión en vacío, y se mueve poco con la luz (17,6 V a pleno sol, 17,2 V a medio sol) pero bastante con la temperatura. Un cargador que fije la tensión del panel acertaría a medias; uno que la busque acierta siempre.

ngspice tiene que dar lo mismo con el panel escrito como subcircuito. El diodo del modelo representa las 36 uniones en serie: en SPICE es un solo diodo con N = 1,3 · 36 = 46,8.

```spice
Panel de 10 W: punto de maxima potencia a pleno sol y a medio sol
.options temp=25 tnom=25
.model DPANEL D(IS=9.632n N=46.8)
.subckt PANEL p n params: sol=1
Iph n a {0.61*sol}
Dp a n DPANEL
Rs a p 1.27
.ends PANEL
X1 p1 0 PANEL sol=1
X2 p2 0 PANEL sol=0.5
V1 p1 0 0
E2 p2 0 p1 0 1
.control
dc V1 0 22 0.01
let pot = v(p1)*i(V1)
let pot2 = v(p2)*i(E2)
meas dc pmax max pot
meas dc vmp max_at pot
meas dc voc when i(V1)=0 cross=1
meas dc pmax2 max pot2
meas dc vmp2 max_at pot2
print pmax  $ => 10,03 W
print vmp  $ => 17,62 V
print voc  $ => 21,6 V
print pmax2  $ => 4,88 W
print vmp2  $ => 17,15 V
.endc
.end
```

Ahora el buck conmutado de verdad, con el panel a medio sol, el ciclo de trabajo que el MPPT acaba eligiendo (34 de 160) y la celda como una fuente de 3,27 V con su resistencia interna de 8 mΩ (el modelo del capítulo 23 a media carga, sin la parte lenta, que en 4 ms no cambia). La puerta es una fuente de pulsos de 12 V referida a la entrada, que sustituye al driver con el zener: con el panel a 17,5 V, el driver real da unos 11,7 V. Es el bloque `potencia.lib` de todo el libro.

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
Buck adaptado: panel de 10 W a medio sol, D = 34/160, celda LFP como fuente de 3,27 V con su R0
.include potencia.lib
.options temp=25 tnom=25
.model DPANEL D(IS=9.632n N=46.8)
.subckt PANEL p n params: sol=1
Iph n a {0.61*sol}
Dp a n DPANEL
Rs a p 1.27
.ends PANEL
Xpv pv 0 PANEL sol=0.5
Vmpv pv vin 0
Cin vin 0 22u IC=17.5
* puerta: 12 V por debajo de vin durante 34 de los 160 pasos (el driver con el zener, idealizado)
Vg vin g pulse(0 12 0 10n 10n 2.115u 10u)
M1 sw g vin vin MIRF9540N
D1 0 sw DSS34
L1 sw o 100u IC=1.3
RL o b 50m
Cout b 0 100u IC=3.29
Rsh b c 50m
Rcel c d 8m
Vcel d 0 3.27
.control
tran 10n 4m 3m 10n uic
let pin = v(vin) * i(Vmpv)
let pbat = v(c) * i(Vcel)
meas tran vpv avg v(vin) from=3.5m to=4m
meas tran ibat avg i(Vcel) from=3.5m to=4m
meas tran ppv avg pin from=3.5m to=4m
meas tran pout avg pbat from=3.5m to=4m
let rend = 100 * pout / ppv
print vpv  $ => 17,49 V
print ibat  $ => 1,298 A
print ppv  $ => 4,865 W
print rend  $ => 87,5
.endc
.end
```

El panel entrega 4,86 W de los 4,88 posibles y la celda recibe 1,30 A con un rendimiento del 87,5 %: con una salida de 3,3 V, los 0,4 V del diodo durante el 79 % del periodo son la pérdida que manda. El modelo promediado del firmware (la etapa 4) da 17,58 V y 1,299 A para el mismo ciclo de trabajo: casi lo mismo, y miles de veces más rápido de calcular.

El resto son cuentas de divisores, del amplificador, de la NTC y de calor:

```python
def cuentas(v):
    """ADC de 10 bits con AVCC = 5 V como referencia."""
    return min(1023, int(v / 5.0 * 1024))


def r_ntc(t_c, r25=10e3, beta=3950):
    return r25 * math.exp(beta * (1 / (t_c + 273.15) - 1 / 298.15))


div_bat, div_pv = 47 / (22 + 47), 22 / (100 + 22)
gan_i = 0.050 * (1 + 39 / 1)                        # voltios por amperio a la salida del MCP6002
v_ntc = [5.0 * r_ntc(t) / (r_ntc(t) + 10e3) for t in (0, 25, 45)]

print([cuentas(v * div_bat) for v in (3.30, 3.60, 3.65)])  # => [460, 502, 509]
print(cuentas(6.0 * div_pv), round(VOC * (1 + 0.0035 * 35) * div_pv, 2))  # => 221 4.37
print(cuentas(2.0 * gan_i), cuentas(0.125 * gan_i), round(0.0045 * 40 / 5 * 1024))  # => 819 51 37
print([cuentas(v) for v in v_ntc])  # => [789, 512, 310]
print(f"{VOC * (1 - 0.0035 * 25):.1f} V con la célula a 50 °C")  # => 19.7 V con la célula a 50 °C

VF, R_DS, R_L = 0.40, 0.093, 0.050                  # diodo, MOSFET y bobina del buck
d = 34 / 160
i_o = (d * 18.0 - (1 - d) * VF) / (2.2 + d * R_DS + R_L)        # etapa 2: buck promediado
p_in = i_o**2 * 2.2 + VF * i_o * (1 - d) + i_o**2 * (d * R_DS + R_L)
print(f"{i_o * 2.2:.2f} V, {i_o:.2f} A; de la fuente, {p_in / 18.0:.2f} A")  # => 3.40 V, 1.55 A; de la fuente, 0.33 A
print(f"rizado {(18.0 - i_o * 2.2) * d * 10e-6 / 100e-6:.2f} A")  # => rizado 0.31 A
print([round(5.1 + 0.1 + 0.7 - v_in, 1) for v_in in (14.0, 17.6, 21.6)])  # => [-8.1, -11.7, -15.7]

i, d = 2.0, 3.4 / 17.6                              # a 2 A con la celda a 3,4 V
print(f"diodo {VF * i * (1 - d):.2f} W, MOSFET {i**2 * R_DS * d:.2f} W, bobina {i**2 * R_L:.2f} W")  # => diodo 0.65 W, MOSFET 0.07 W, bobina 0.20 W
```

El divisor del panel deja margen para el frío: con la célula a −10 °C, 35 grados por debajo de la referencia, el panel podría dar 24,2 V en vacío, que en ADC2 son 4,37 V, todavía por debajo de los 5 V de la referencia. El amplificador de corriente llega a 5 V con 2,5 A: el límite de 2 A queda dentro de la escala con un 20 % de margen.

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Panel en vacío, al sol | 21,6 V con la célula a 25 °C; unos 19,7 V con la célula a 50 °C | ±5 % sobre la corrección por temperatura |
| Panel en cortocircuito (con el amperímetro) | 0,61 A × la fracción de sol | proporcional a la luz |
| Etapa 2: fuente de 18 V, D = 34/160, carga de 2,2 Ω | 3,40 V y 1,55 A en la carga; unos 0,33 A de la fuente; rizado de 0,31 A en la bobina | ±10 % |
| V_GS del MOSFET encendido | −11,7 V con 17,6 V de entrada; −15,7 V en el peor caso (21,6 V) | ±0,5 V |
| ADC0 con la celda a 3,30 / 3,60 / 3,65 V | 460 / 502 / 509 cuentas | ±1 % (las resistencias) más la tolerancia de AVCC |
| ADC1 con 2,0 A en la celda | 819 cuentas (4,0 V a la salida del MCP6002) | el offset: hasta ±37 cuentas sin calibrar |
| ADC3 con la NTC a 0 / 25 / 45 °C | 789 / 512 / 310 cuentas | la tolerancia de tu NTC |
| Medio sol, en régimen | panel a unos 17,5 V, 1,30 A en la celda, D entre 33 y 36 | la luz manda: compara con el máximo del momento |
| Pleno sol | estado LIMITE, 1,91 A de media, saltando entre 1,75 y 2,07 A | ±0,1 A |
| Fin de carga | celda a 3,60 V, corriente por debajo de 0,125 A, PWM parado | ±20 mV |
| Calor a 2 A | diodo 0,65 W, bobina y resistencia de medida 0,20 W cada una, MOSFET 0,07 W | el diodo es el que más se calienta |

## Etapa 1: el panel al sol

Antes de conectar nada, mide el panel solo. Al sol directo y perpendicular, apunta la tensión en vacío con el multímetro y, a continuación, la corriente de cortocircuito con el amperímetro directamente entre sus bornes (un panel aguanta el cortocircuito: su corriente está limitada por la luz; una celda **no**). Si tienes un día de nubes, apunta también los valores con el sol tapado.

Después, mide la curva con cargas: las resistencias de 2,2 Ω, 10 Ω, 22 Ω, 33 Ω y 47 Ω (o un reóstato), una a una, con tensión y corriente a la vez. Calcula la potencia de cada punto y compárala con la curva del modelo.

<details class="ej" markdown="1">
<summary>Pista: la tensión en vacío sale más baja de lo que dice la etiqueta</summary>

Lo normal. La etiqueta es a 25 °C en la célula, y al sol la célula está bastante por encima del aire: con un coeficiente típico de −0,35 %/°C, 25 °C de más bajan la tensión en vacío de 21,6 a unos 19,7 V. La corriente de cortocircuito apenas cambia con la temperatura y sí con la luz: es tu medidor de irradiancia. Si a mediodía de verano no pasa de 0,5 A, el panel no está perpendicular al sol, está sucio o hay calima.
</details>

<details class="ej" markdown="1">
<summary>Pista: las medidas con resistencias no dibujan el codo</summary>

Las resistencias se escogen para que caigan a los dos lados: 22 Ω con 0,57 A pedirían 12,5 V (lado de corriente), 33 Ω pedirían 19 V (pasado el codo) y la resistencia óptima es V/I = 17,6/0,57 ≈ 31 Ω. Si el sol cambia mientras mides, cada punto es de una curva distinta: mide rápido y con el cielo estable, y mira la corriente de cortocircuito antes y después.
</details>

## Etapa 2: el buck con ciclo de trabajo fijo

Monta el buck y el driver con el zener, pero sin la celda: con una resistencia de 2,2 Ω y 10 W como carga y la fuente de laboratorio a 18 V con el límite de corriente en 0,6 A como «panel» (una fuente con límite de corriente es un panel muy cuadrado). Programa el ATmega con un ciclo de trabajo fijo: el Timer1 en fast PWM a 100 kHz con ICR1 = 159 y OCR1A = 33 (34 pasos encendido).

Mide con el osciloscopio la puerta respecto a la fuente del MOSFET (la sonda en la puerta y su masa en la entrada: es V_GS), la tensión del nudo sw y la tensión y la corriente de la carga. Después sube la fuente a 21,6 V y comprueba que V_GS no pasa de −16 V. Ojo: la resistencia de 2,2 Ω disipa más de 5 W.

<details class="ej" markdown="1">
<summary>Pista: la salida da menos que D · V_in</summary>

34/160 · 18 = 3,83 V sería un buck ideal. Durante el 79 % del periodo conduce el diodo, que pone 0,4 V en contra, y las resistencias en serie (MOSFET, bobina) se comen otro poco: el modelo promediado da 3,40 V. Con una salida tan baja, el diodo es la pérdida principal, y por eso los cargadores solares serios usan un buck síncrono (capítulo 12).
</details>

<details class="ej" markdown="1">
<summary>Pista: V_GS sale de −21 V o el MOSFET se calienta mucho</summary>

Si V_GS llega casi a toda la tensión de entrada, el zener no está, está al revés o está en cortocircuito: con él bien puesto (cátodo hacia el nudo de las bases), el nudo no baja de unos 5,2 V. Si V_GS se queda en −3 o −4 V, el zener está en el sitio equivocado y el MOSFET conduce a medias: se calienta y la salida baja.
</details>

## Etapa 3: las medidas del ATmega

Conecta los divisores, el amplificador y la NTC, y escribe un programa que lea los cuatro canales (con AVCC como referencia y la media de 16 conversiones) y los mande por la UART. Sin PWM, compara cada lectura con el multímetro:

- ADC0 con la celda (o la fuente de laboratorio en su lugar) a 3,30 y 3,60 V.
- ADC2 con la fuente a 12 y 18 V.
- ADC3 con la NTC al aire y en la mano.
- ADC1 **sin corriente**: es el offset del amplificador.

Con la fuente en el lugar de la celda y la carga de 2,2 Ω, haz pasar 1 y 2 A por la resistencia de medida (la fuente en la entrada y el PWM fijo de la etapa 2) y comprueba la cuenta de ADC1 contra el amperímetro.

<details class="ej" markdown="1">
<summary>Pista: sin corriente, ADC1 no marca cero</summary>

El MCP6002 tiene hasta ±4,5 mV de offset a la entrada, según la hoja de Microchip. Con ganancia 40, son ±180 mV a la salida, ±37 cuentas, ±90 mA: tanto como la corriente de fin de carga. Si el offset es positivo, el firmware lo mide al arrancar, con el PWM parado, y lo resta. Si es negativo, la salida se queda pegada a 0 V hasta que la corriente lo compensa, y la lectura pierde los primeros miliamperios; para un fin de carga a 125 mA, aún es aceptable. Un amplificador con menos offset (o uno de deriva cero) lo arregla de raíz.
</details>

<details class="ej" markdown="1">
<summary>Pista: todas las tensiones salen un 2 % altas o bajas</summary>

La referencia del ADC es AVCC, que es la salida del 7805: según la hoja de ST del L7805C, puede estar entre 4,8 y 5,2 V a 25 °C. Mide los 5 V con el multímetro y corrige la escala en el firmware, o mejor, calibra la tensión de la celda directamente: el umbral de 3,60 V es el que importa y un 2 % son 72 mV.
</details>

## Etapa 4: el algoritmo, primero en el PC

Antes de tocar la celda, el algoritmo se prueba contra una planta simulada: el panel del modelo de un diodo, el buck promediado en conducción continua (capítulo 18) y la celda LFP del capítulo 23, con el ADC del ATmega en medio. Cada paso son 50 ms: el ATmega lee, decide el ciclo de trabajo y la planta avanza. El buck se resuelve como un punto de equilibrio: la tensión del panel a la que la corriente que da el panel es la que el buck le pide (D por la de la bobina).

```c
// archivo: planta.h
// El panel, el buck y la celda, simulados: lo que el ATmega vería por sus entradas.
#ifndef PLANTA_H
#define PLANTA_H
#include <stdint.h>

typedef struct {
    double sol;           // irradiancia relativa: 1,0 = 1000 W/m² (STC)
    double soc, v1;       // estado de la celda LFP (modelo del capítulo 23)
    double v_pv, i_bat;   // resultado del último paso
} Planta;

extern double planta_r_medida;  // ohmios: la avería la cambia
double panel_corriente(double v, double sol);
void planta_paso(Planta *p, uint8_t d, double dt);
uint16_t adc_v_bat(const Planta *p);
uint16_t adc_i_bat(const Planta *p);
uint16_t adc_v_pv(const Planta *p);
double planta_v_bat(const Planta *p);
#endif
```

```c
// archivo: planta.c
#include <math.h>
#include "planta.h"

// Panel de 10 W: un diodo con n = 1,3, 36 células y Rs = 1,27 ohmios, a 25 °C.
#define ISC 0.61
#define VOC 21.6
#define A_PV (1.3 * 36 * 0.025692579)
#define RS_PV 1.27
// Buck: diodo de 0,40 V, MOSFET de 93 mΩ, bobina de 50 mΩ y la resistencia de medida.
#define VF 0.40
#define R_DS 0.093
#define R_BOBINA 0.050
double planta_r_medida = 0.050;                    // la de la lista de material
// Celda LFP del modelo del libro.
#define CAP (2.5 * 3600)
#define R0 0.008
#define R1 0.006
#define C1 5000.0

static const double SOC_T[] = {0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1};
static const double OCV_T[] = {2.50, 3.00, 3.15, 3.22, 3.26, 3.28, 3.29, 3.30, 3.31, 3.32, 3.34, 3.37, 3.60};

static double ocv(double soc) {
    if (soc <= 0) return OCV_T[0];
    for (int i = 0; i < 12; i++)
        if (soc <= SOC_T[i + 1])
            return OCV_T[i] + (soc - SOC_T[i]) / (SOC_T[i + 1] - SOC_T[i]) * (OCV_T[i + 1] - OCV_T[i]);
    return OCV_T[12] + (soc - 1.0) * 4.6;          // pasada de carga: sigue subiendo
}

double panel_corriente(double v, double sol) {
    double i0 = ISC / (exp(VOC / A_PV) - 1);
    double iph = ISC * sol, lo = 0, hi = iph;
    for (int k = 0; k < 50; k++) {                 // bisección: i = iph - i0·(e^((v+i·Rs)/a) - 1)
        double i = (lo + hi) / 2;
        if (iph - i0 * (exp((v + i * RS_PV) / A_PV) - 1) - i > 0) lo = i; else hi = i;
    }
    return (lo + hi) / 2;
}

// Corriente de la bobina (= de la batería) si el panel está a v_pv: modelo promediado en continuo.
static double corriente_bobina(double v_pv, double d, double v_int) {
    double i = (d * v_pv - (1 - d) * VF - v_int) / (d * R_DS + R_BOBINA + planta_r_medida + R0);
    return i > 0 ? i : 0;                          // el diodo no deja que la corriente se invierta
}

void planta_paso(Planta *p, uint8_t d_pasos, double dt) {
    double d = d_pasos / 160.0, v_int = ocv(p->soc) - p->v1;
    double lo = 0, hi = VOC + 1;
    for (int k = 0; k < 50; k++) {                 // el punto en que el panel da lo que el buck toma
        double v = (lo + hi) / 2;
        if (panel_corriente(v, p->sol) > d * corriente_bobina(v, d, v_int)) lo = v; else hi = v;
    }
    p->v_pv = (lo + hi) / 2;
    p->i_bat = corriente_bobina(p->v_pv, d, v_int);
    p->soc += p->i_bat * dt / CAP;
    p->v1 += dt * (p->i_bat - p->v1 / R1) / C1;
}

double planta_v_bat(const Planta *p) { return ocv(p->soc) + p->v1 + p->i_bat * R0; }

static uint16_t cuentas(double v) {                // ADC de 10 bits, 5 V de referencia
    double c = v / 5.0 * 1024.0;
    return c > 1023 ? 1023 : (uint16_t)c;
}
// El divisor de la batería va de su positivo a masa: ve también la caída en la resistencia de medida.
uint16_t adc_v_bat(const Planta *p) { return cuentas((planta_v_bat(p) + p->i_bat * planta_r_medida) * 47.0 / 69.0); }
uint16_t adc_i_bat(const Planta *p) { return cuentas(p->i_bat * planta_r_medida * 40.0); }
uint16_t adc_v_pv(const Planta *p) { return cuentas(p->v_pv * 22.0 / 122.0); }
```

El firmware tiene que cumplir esta interfaz, con los umbrales en cuentas del ADC calculados en la tabla:

```c
// archivo: mppt.h
// La lógica del cargador solar, sin hardware: MPPT por perturbar y observar, CC/CV y protecciones.
#ifndef MPPT_H
#define MPPT_H
#include <stdint.h>

// Umbrales en cuentas del ADC de 10 bits con AVCC = 5 V (la tabla de las medidas esperadas).
#define V_CV 502          // 3,60 V en la batería: fin de la fase de corriente constante
#define V_OV 509          // 3,65 V: sobretensión, se corta y no se rearma solo
#define V_REARME 460      // 3,30 V: tras terminar, vuelve a cargar por debajo de esto
#define I_MAX 819         // 2,0 A: límite de corriente de carga
#define I_FIN 51          // 0,125 A (C/20): fin de carga en la fase de tensión constante
#define V_PV_MIN 221      // 6 V en el panel: por debajo, es de noche
#define T_FRIO 789        // NTC a 0 °C (la cuenta sube con el frío)
#define T_CALOR 310       // NTC a 45 °C
#define D_ARRANQUE 16     // 10 % al empezar: el panel cerca de su tensión en vacío
#define D_MAXIMO 150      // de 160 pasos: nunca más del 94 %
#define PASOS_FIN 20      // 20 pasos de 50 ms (1 s) por debajo de I_FIN para terminar

typedef enum { ESPERA, MPPT, LIMITE, FIN, FALLO } Estado;

typedef struct {
    uint8_t d;            // ciclo de trabajo en pasos de 1/160 (lo que va a OCR1A)
    int8_t sentido;       // +1 o -1: hacia dónde perturba el P&O
    uint16_t i_ant;       // corriente del paso anterior
    uint8_t cuenta_fin;
    Estado estado;
} Mppt;

void mppt_iniciar(Mppt *m);
uint8_t mppt_paso(Mppt *m, uint16_t v_bat, uint16_t i_bat, uint16_t v_pv, uint16_t ntc);
#endif
```

Escribe `mppt.c`: `mppt_paso` recibe las cuatro lecturas y devuelve el ciclo de trabajo del siguiente paso. El P&O es así: sube el ciclo de trabajo un paso; si la corriente hacia la celda ha subido, sigue en la misma dirección; si ha bajado, da la vuelta. Alrededor del máximo, oscila de un lado a otro, que es el precio de buscar sin conocer la curva.

Después, un programa que lo pruebe contra la planta: un minuto a medio sol (compara la corriente media con la mejor posible, la que da el mejor ciclo de trabajo en cada instante), medio minuto a pleno sol (tiene que mandar el límite de 2 A), el final de una carga y las protecciones con lecturas fabricadas.

<details class="ej" markdown="1">
<summary>Pista: por qué maximizar la corriente de la celda y no la potencia del panel</summary>

Lo que interesa es la potencia que llega a la celda, y con la celda casi a tensión constante (la meseta de la LFP), maximizar su corriente es maximizar esa potencia. Así basta con una medida de corriente, la que el cargador necesita de todas formas para el límite. Además, incluye las pérdidas del buck: maximizar la potencia del panel buscaría el máximo del panel, no el del conjunto. Lo que **no** sirve es mirar la tensión del panel sola.
</details>

<details class="ej" markdown="1">
<summary>Pista: arranca y se queda en el ciclo de trabajo máximo con el panel hundido</summary>

Si empiezas en D = 0 y vas subiendo, todo va bien; pero si el panel llega a hundirse (D demasiado grande, el panel en el lado de fuente de corriente con la tensión cayendo), al subir D la corriente puede no bajar lo bastante para que el P&O dé la vuelta. Por eso el arranque es con D pequeño (16 pasos, con el panel cerca de su tensión en vacío) y el máximo está limitado a 150 pasos.
</details>

<details class="ej" markdown="1">
<summary>Pista: tras un límite, el P&O se queda bajando para siempre</summary>

En la rama del límite bajas D. Cuando el límite deja de mandar, el P&O compara la corriente con la del paso anterior, que era más alta (la del límite): cree que ha empeorado, da la vuelta y baja otra vez, y así hasta abajo. Al salir de un límite hay que olvidar la historia: sentido hacia arriba y corriente anterior a cero, para que el siguiente paso suba hasta tocar el límite otra vez.
</details>

## Etapa 5: la celda y el sol

Pasa el firmware al ATmega con los registros de la etapa 2 y el bucle de 50 ms (en la solución). Antes de poner la celda, prueba la protección de sobretensión con la fuente de laboratorio en su lugar, sin panel conectado a la entrada del buck: alimenta el ATmega aparte, sube la fuente despacio de 3,3 a 3,7 V y comprueba que el estado pasa a FALLO al cruzar 3,65 V, el PWM se para y no vuelve aunque bajes la tensión.

Después, la celda: medio descargada (por ejemplo, tras una hora con la resistencia de 2,2 Ω y el multímetro vigilando que no baje de 2,5 V), con el fusible y el amperímetro en serie y la NTC pegada con cinta de Kapton. Conecta primero la celda y después el panel. Apunta cada minuto la corriente del amperímetro y la tensión de la celda, con sol y con nubes.

<details class="ej" markdown="1">
<summary>Pista: la corriente salta arriba y abajo a pleno sol</summary>

Es el límite con un PWM de 160 pasos. La celda es una fuente de tensión muy rígida detrás de unas décimas de ohmio, así que un paso de D (1/160 de 18 V, unos 0,11 V más en la salida) cambia la corriente en cientos de miliamperios: el firmware salta entre un paso por encima de 2 A y otro por debajo. La simulación da de 1,75 a 2,07 A. Más resolución (un reloj más rápido, PWM con *dithering*, capítulo 21) o un lazo de corriente analógico lo suavizan.
</details>

<details class="ej" markdown="1">
<summary>Pista: el amperímetro y la lectura del ATmega no coinciden por poco</summary>

El amperímetro tiene su propia resistencia (decenas de miliohmios en la escala de 10 A) y la lectura del ATmega lleva el offset y la tolerancia de las resistencias. Diferencias de 30–50 mA son normales; una diferencia que es una proporción fija (el doble, la mitad) no lo es: mira la avería.
</details>

## Avería

Un cargador montado por un compañero funciona, pero carga despacio. A pleno sol, con la celda a media carga, la UART dice que está en el estado LIMITE con unas 659 cuentas de corriente, unos 1,6 A según la escala del firmware. El amperímetro en serie con la celda marca unos 0,8 A, y la tensión del panel está a 21 V, casi en vacío: el panel da unos 3 W de los 10 que podría dar. Las tensiones de la celda que lee el ATmega coinciden con el multímetro con unos 80 mV de error, siempre por arriba. ¿Qué pasa?

<details class="ej" markdown="1">
<summary>Solución</summary>

La lectura de corriente es **el doble** de la real: la ganancia de la cadena de medida está mal, y ni el panel ni el algoritmo tienen la culpa. Con el amperímetro marcando 0,8 A, la tensión en la resistencia de medida debería ser de 40 mV; mídela con el multímetro: da unos 80 mV. La resistencia es de **0,1 Ω** en lugar de 0,05 Ω (los códigos R050 y R100 se confunden con facilidad).

El firmware cree que pasan 1,6 A de media y, como el límite está en 2 A y la lectura salta con cada paso de D, la rama del límite manda con mucha frecuencia: de hecho, está limitando a algo menos de 1 A reales. El P&O no llega nunca al codo, y el panel se queda en el lado de tensión de su curva, casi en vacío. El error de la tensión de la celda viene de lo mismo: el divisor mide la celda más la caída en la resistencia de medida, que ahora es el doble.

La simulación de la solución, con la planta cambiada a 0,1 Ω, da 0,81 A reales, el panel a 21,1 V y 3,1 W, 659 cuentas (1,61 A según el firmware) y 81 mV en la resistencia. Lo que lo delata es la proporción: un error fijo del doble es de escala, no de offset ni de ruido. Arreglo: la resistencia de 0,05 Ω. Si no la tienes, se puede cambiar la ganancia del amplificador a 20 (19 kΩ y 1 kΩ) en lugar de tocar el firmware, aunque la resistencia de 0,1 Ω disipa el doble.
</details>

## Para ir más allá

- **Buck síncrono.** Sustituye el diodo por un MOSFET de canal N con un driver de medio puente (capítulo 8): a 2 A, los 0,65 W del diodo pasan a ser I²·R_DS(on) del MOSFET de abajo, unos 0,065 W con uno de 20 mΩ conduciendo el 81 % del tiempo. A cambio, hay que cuidar el tiempo muerto y evitar que la corriente se invierta y descargue la celda hacia el panel.
- **Barrido periódico.** Con sombras parciales (una hoja sobre una célula), la curva del panel tiene dos jorobas y el P&O se queda en la que encuentra primero. Cada pocos minutos, barre todo el rango de D y empieza el P&O desde el mejor punto.
- **Conductancia incremental.** Otro algoritmo clásico: en el máximo, dI/dV = −I/V. Responde mejor a los cambios rápidos de luz, a cambio de medir también la corriente del panel.
- **Watchdog y registro.** Activa el watchdog (capítulo 26 de *Electrónica digital*) para que un cuelgue del firmware no deje el MOSFET encendido, y guarda en la EEPROM los amperios-hora cargados cada día.
- **Ion de litio.** Con una placa de protección 1S de ion de litio, una NCR18650B y V_CV = 4,20 V (y el resto de umbrales recalculados), el mismo cargador sirve para otra química. Repasa antes la seguridad del capítulo 23.

## Solución

<details class="ej" markdown="1">
<summary>El firmware completo, las pruebas en el PC y en el ATmega, y por qué sale cada valor</summary>

**El algoritmo.** El orden de las comprobaciones es el orden de las prioridades: la sobretensión primero (y bloqueada en FALLO, para que un fallo del sensor no se convierta en un ciclo de cargar y cortar), después las condiciones que impiden cargar (noche, temperatura), el rearme tras el fin de carga, el arranque, el fin de carga, los límites y, solo si nada de lo anterior manda, el P&O.

```c
// archivo: mppt.c
#include "mppt.h"

void mppt_iniciar(Mppt *m) {
    m->d = 0;
    m->sentido = 1;
    m->i_ant = 0;
    m->cuenta_fin = 0;
    m->estado = ESPERA;
}

static uint8_t parar(Mppt *m, Estado e) {
    m->d = 0;
    m->estado = e;
    m->cuenta_fin = 0;
    return 0;
}

uint8_t mppt_paso(Mppt *m, uint16_t v_bat, uint16_t i_bat, uint16_t v_pv, uint16_t ntc) {
    if (v_bat >= V_OV || m->estado == FALLO) return parar(m, FALLO);   // lo primero, siempre
    if (v_pv < V_PV_MIN || ntc > T_FRIO || ntc < T_CALOR) return parar(m, ESPERA);
    if (m->estado == FIN) {
        if (v_bat >= V_REARME) return 0;
        m->estado = ESPERA;
    }
    if (m->estado == ESPERA) {                     // arranque: lejos del cortocircuito
        m->d = D_ARRANQUE;
        m->sentido = 1;
        m->i_ant = 0;
        m->estado = MPPT;
        return m->d;
    }
    if (v_bat >= V_CV - 2 && i_bat < I_FIN) {      // tensión constante y poca corriente
        if (++m->cuenta_fin >= PASOS_FIN) return parar(m, FIN);
    } else {
        m->cuenta_fin = 0;
    }
    if (v_bat > V_CV || i_bat > I_MAX) {           // manda el límite: bajar
        if (m->d > 0) m->d--;
        m->sentido = 1;                            // y luego volver a subir hasta el límite
        m->i_ant = 0;
        m->estado = LIMITE;
        return m->d;
    } else {                                       // perturbar y observar
        if (i_bat < m->i_ant) m->sentido = -m->sentido;
        if (m->sentido > 0 && m->d < D_MAXIMO) m->d++;
        if (m->sentido < 0 && m->d > 1) m->d--;
        m->estado = MPPT;
    }
    m->i_ant = i_bat;
    return m->d;
}
```

La prueba contra la planta:

```c
// con: planta.c mppt.c
// El MPPT contra el panel, el buck y la celda simulados: seguimiento, límite, fin de carga y protecciones.
#include <stdio.h>
#include "mppt.h"
#include "planta.h"

static const char *const NOMBRE[] = {"ESPERA", "MPPT", "LIMITE", "FIN", "FALLO"};

static uint8_t paso(Mppt *m, Planta *p, uint16_t ntc) {   // 50 ms de la vida del cargador
    uint8_t d = mppt_paso(m, adc_v_bat(p), adc_i_bat(p), adc_v_pv(p), ntc);
    planta_paso(p, d, 0.05);
    return d;
}

static double mejor(Planta p) {                // la corriente con el mejor ciclo de trabajo posible
    double m = 0;
    for (int d = 1; d <= D_MAXIMO; d++) {
        Planta q = p;
        planta_paso(&q, (uint8_t)d, 0);
        if (q.i_bat > m) m = q.i_bat;
    }
    return m;
}

int main(void) {
    Planta p = {.sol = 0.5, .soc = 0.30};
    Mppt m;
    mppt_iniciar(&m);
    double suma = 0, suma_mejor = 0;
    for (int k = 0; k < 1200; k++) {           // 1 minuto a medio sol; cuenta a partir de los 10 s
        paso(&m, &p, 512);
        if (k >= 200) { suma += p.i_bat; suma_mejor += mejor(p); }
    }
    printf("medio sol: d=%u v_pv=%.2f V i=%.3f A\n", m.d, p.v_pv, p.i_bat);  // => medio sol: d=34 v_pv=17.58 V i=1.299 A
    printf("seguimiento: %.1f %% de lo posible\n", 100 * suma / suma_mejor);  // => seguimiento: 99.7 % de lo posible

    p.sol = 1.0;                               // sale el sol del todo: manda el límite de 2 A
    double s = 0, imin = 10, imax = 0;
    for (int k = 0; k < 600; k++) {
        paso(&m, &p, 512);
        if (k >= 400) { s += p.i_bat; imin = p.i_bat < imin ? p.i_bat : imin; imax = p.i_bat > imax ? p.i_bat : imax; }
    }
    printf("pleno sol: %s, media %.2f A (de %.2f a %.2f); sin límite, %.2f A\n", NOMBRE[m.estado], s / 200, imin, imax, mejor(p));  // => pleno sol: LIMITE, media 1.91 A (de 1.75 a 2.07); sin límite, 2.57 A

    p.soc = 0.97;                              // casi llena: tensión constante y fin
    int t = 0;
    while (m.estado != FIN && t < 100000) { paso(&m, &p, 512); t++; }
    printf("fin a los %.1f min: soc %.3f, celda a %.3f V\n", t * 0.05 / 60, p.soc, planta_v_bat(&p));  // => fin a los 7.5 min: soc 1.001, celda a 3.606 V
    for (int k = 0; k < 600; k++) paso(&m, &p, 512);
    printf("30 s después: %s, d=%u\n", NOMBRE[m.estado], m.d);  // => 30 s después: FIN, d=0

    Mppt f;                                    // protecciones, con lecturas fabricadas
    mppt_iniciar(&f);
    mppt_paso(&f, 470, 400, 640, 512);
    uint8_t d_ov = mppt_paso(&f, V_OV, 400, 640, 512);
    uint8_t d_luego = mppt_paso(&f, 470, 400, 640, 512);
    printf("sobretensión: d=%u, después d=%u (%s)\n", d_ov, d_luego, NOMBRE[f.estado]);  // => sobretensión: d=0, después d=0 (FALLO)
    mppt_iniciar(&f);
    uint8_t d_frio = mppt_paso(&f, 470, 0, 640, 800);
    uint8_t d_templado = mppt_paso(&f, 470, 0, 640, 512);
    printf("a -1 °C: d=%u (%s); a 25 °C: d=%u\n", d_frio, NOMBRE[ESPERA], d_templado);  // => a -1 °C: d=0 (ESPERA); a 25 °C: d=16
    uint8_t d_noche = mppt_paso(&f, 470, 0, 100, 512);
    printf("de noche: d=%u (%s)\n", d_noche, NOMBRE[f.estado]);  // => de noche: d=0 (ESPERA)
    return 0;
}
```

- **Medio sol.** El P&O oscila alrededor del mejor ciclo de trabajo, que con pasos de 1/160 es D = 35 (el panel a 17,1 V, justo su máximo); al final de la prueba está en 34, con el panel a 17,58 V y 1,299 A frente a los 1,304 A del mejor. La curva es tan plana cerca del máximo que oscilar un paso a cada lado cuesta poco: el seguimiento saca el 99,7 % de lo que daría el mejor ciclo de trabajo en cada instante.
- **Pleno sol.** Sin límite, el mejor ciclo de trabajo daría 2,57 A. El límite lo baja a 1,91 A de media, saltando entre 1,75 y 2,07 A: es la resolución de 160 pasos contra una celda rígida, como en la pista de la etapa 5.
- **Fin de carga.** Desde el 97 %, la tensión constante tarda 7,5 minutos en bajar la corriente a 125 mA, con la celda a 3,606 V (el modelo pone el 100 % en 3,60 V y la pasada sigue subiendo). Después, FIN y D = 0: hasta que la celda no baje de 3,30 V no se rearma, así que no hay ciclos de recarga a cada nube.
- **Protecciones.** La sobretensión deja el estado en FALLO aunque la lectura vuelva a ser normal; la NTC fuera de la ventana o el panel por debajo de 6 V dejan el cargador en ESPERA, que rearranca solo y desde D = 16.

La avería, simulada con la misma planta y una resistencia de medida de 0,1 Ω:

```c
// con: planta.c mppt.c
// La avería: una resistencia de medida de 0,1 Ω donde el firmware cree que hay 0,05 Ω.
#include <stdio.h>
#include "mppt.h"
#include "planta.h"

int main(void) {
    planta_r_medida = 0.100;
    Planta p = {.sol = 1.0, .soc = 0.50};
    Mppt m;
    mppt_iniciar(&m);
    double i = 0, v = 0, c = 0;
    for (int k = 0; k < 1200; k++) {
        planta_paso(&p, mppt_paso(&m, adc_v_bat(&p), adc_i_bat(&p), adc_v_pv(&p), 512), 0.05);
        if (k >= 1000) { i += p.i_bat / 200; v += p.v_pv / 200; c += adc_i_bat(&p) / 200.0; }
    }
    printf("de verdad: %.2f A, panel a %.1f V y %.1f W\n", i, v, v * panel_corriente(v, 1.0));  // => de verdad: 0.81 A, panel a 21.1 V y 3.1 W
    printf("lo que cree el ATmega: %.0f cuentas = %.2f A\n", c, c * 5.0 / 1024 / (0.050 * 40));  // => lo que cree el ATmega: 659 cuentas = 1.61 A
    printf("en la resistencia de medida: %.0f mV\n", i * 0.100 * 1000);  // => en la resistencia de medida: 81 mV
    return 0;
}
```

**El ATmega.** La lógica no cambia ni una línea al pasar al microcontrolador: los mismos `mppt.h` y `mppt.c` se compilan con avr-gcc. Lo nuevo es el hardware, en una cabecera:

```avr
// archivo: uart.h
// La UART como salida y entrada estándar: printf y fgets viajan por el cable USB-serie.
#ifndef UART_H
#define UART_H
#include <avr/io.h>
#include <stdio.h>
#define BAUD 9600
#include <util/setbaud.h>

static int uart_escribir(char c, FILE *flujo) {
    (void)flujo;
    while (!(UCSR0A & _BV(UDRE0))) {}
    UDR0 = c;
    return 0;
}

static int uart_leer(FILE *flujo) {
    (void)flujo;
    while (!(UCSR0A & _BV(RXC0))) {}
    return UDR0;
}

static FILE uart = FDEV_SETUP_STREAM(uart_escribir, uart_leer, _FDEV_SETUP_RW);

static inline void uart_iniciar(void) {
    UBRR0H = UBRRH_VALUE;
    UBRR0L = UBRRL_VALUE;
#if USE_2X
    UCSR0A |= _BV(U2X0);
#else
    UCSR0A &= ~_BV(U2X0);
#endif
    UCSR0B = _BV(TXEN0) | _BV(RXEN0);
    stdout = stdin = &uart;
}
#endif
```

```avr
// archivo: mppt.h
// La lógica del cargador solar, sin hardware: MPPT por perturbar y observar, CC/CV y protecciones.
#ifndef MPPT_H
#define MPPT_H
#include <stdint.h>

// Umbrales en cuentas del ADC de 10 bits con AVCC = 5 V (la tabla de las medidas esperadas).
#define V_CV 502          // 3,60 V en la batería: fin de la fase de corriente constante
#define V_OV 509          // 3,65 V: sobretensión, se corta y no se rearma solo
#define V_REARME 460      // 3,30 V: tras terminar, vuelve a cargar por debajo de esto
#define I_MAX 819         // 2,0 A: límite de corriente de carga
#define I_FIN 51          // 0,125 A (C/20): fin de carga en la fase de tensión constante
#define V_PV_MIN 221      // 6 V en el panel: por debajo, es de noche
#define T_FRIO 789        // NTC a 0 °C (la cuenta sube con el frío)
#define T_CALOR 310       // NTC a 45 °C
#define D_ARRANQUE 16     // 10 % al empezar: el panel cerca de su tensión en vacío
#define D_MAXIMO 150      // de 160 pasos: nunca más del 94 %
#define PASOS_FIN 20      // 20 pasos de 50 ms (1 s) por debajo de I_FIN para terminar

typedef enum { ESPERA, MPPT, LIMITE, FIN, FALLO } Estado;

typedef struct {
    uint8_t d;            // ciclo de trabajo en pasos de 1/160 (lo que va a OCR1A)
    int8_t sentido;       // +1 o -1: hacia dónde perturba el P&O
    uint16_t i_ant;       // corriente del paso anterior
    uint8_t cuenta_fin;
    Estado estado;
} Mppt;

void mppt_iniciar(Mppt *m);
uint8_t mppt_paso(Mppt *m, uint16_t v_bat, uint16_t i_bat, uint16_t v_pv, uint16_t ntc);
#endif
```

```avr
// archivo: mppt.c
#include "mppt.h"

void mppt_iniciar(Mppt *m) {
    m->d = 0;
    m->sentido = 1;
    m->i_ant = 0;
    m->cuenta_fin = 0;
    m->estado = ESPERA;
}

static uint8_t parar(Mppt *m, Estado e) {
    m->d = 0;
    m->estado = e;
    m->cuenta_fin = 0;
    return 0;
}

uint8_t mppt_paso(Mppt *m, uint16_t v_bat, uint16_t i_bat, uint16_t v_pv, uint16_t ntc) {
    if (v_bat >= V_OV || m->estado == FALLO) return parar(m, FALLO);   // lo primero, siempre
    if (v_pv < V_PV_MIN || ntc > T_FRIO || ntc < T_CALOR) return parar(m, ESPERA);
    if (m->estado == FIN) {
        if (v_bat >= V_REARME) return 0;
        m->estado = ESPERA;
    }
    if (m->estado == ESPERA) {                     // arranque: lejos del cortocircuito
        m->d = D_ARRANQUE;
        m->sentido = 1;
        m->i_ant = 0;
        m->estado = MPPT;
        return m->d;
    }
    if (v_bat >= V_CV - 2 && i_bat < I_FIN) {      // tensión constante y poca corriente
        if (++m->cuenta_fin >= PASOS_FIN) return parar(m, FIN);
    } else {
        m->cuenta_fin = 0;
    }
    if (v_bat > V_CV || i_bat > I_MAX) {           // manda el límite: bajar
        if (m->d > 0) m->d--;
        m->sentido = 1;                            // y luego volver a subir hasta el límite
        m->i_ant = 0;
        m->estado = LIMITE;
        return m->d;
    } else {                                       // perturbar y observar
        if (i_bat < m->i_ant) m->sentido = -m->sentido;
        if (m->sentido > 0 && m->d < D_MAXIMO) m->d++;
        if (m->sentido < 0 && m->d > 1) m->d--;
        m->estado = MPPT;
    }
    m->i_ant = i_bat;
    return m->d;
}
```

```avr
// archivo: cargador.h
// El hardware del cargador: el PWM del buck en OC1A, cuatro canales del ADC y el cero del amplificador.
#ifndef CARGADOR_H
#define CARGADOR_H
#include <avr/io.h>
#include "mppt.h"

enum { CANAL_V_BAT, CANAL_I_BAT, CANAL_V_PV, CANAL_NTC };   // ADC0 a ADC3 (PC0 a PC3)

static uint16_t cero_i;                        // la salida del amplificador sin corriente: su offset

static inline void cargador_iniciar(void) {
    PORTB &= ~_BV(PB1);
    DDRB |= _BV(PB1);                          // PB1 a 0: el MOSFET apagado desde el principio
    ICR1 = 159;                                // 16 MHz / 160 = 100 kHz
    TCCR1A = _BV(WGM11);                       // modo 14: fast PWM con TOP = ICR1; OC1A aún desconectado
    TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS10);
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);  // reloj del ADC: 16 MHz / 128
}

static inline uint16_t leer(uint8_t canal) {   // media de 16 conversiones
    ADMUX = _BV(REFS0) | canal;                // referencia: AVCC
    uint16_t suma = 0;
    for (uint8_t k = 0; k < 16; k++) {
        ADCSRA |= _BV(ADSC);
        while (ADCSRA & _BV(ADSC)) {}
        suma += ADC;
    }
    return suma / 16;
}

static inline void aplicar(uint8_t d) {
    if (d == 0) {                              // OCR1A = 0 daría un pulso de 62,5 ns en cada periodo
        TCCR1A &= ~_BV(COM1A1);                // OC1A desconectado: PB1 vuelve a ser una salida a 0
    } else {
        OCR1A = d - 1;                         // el pin está a 1 durante OCR1A + 1 ciclos de 160
        TCCR1A |= _BV(COM1A1);
    }
}

static inline uint8_t cargador_paso(Mppt *m) {
    uint16_t i = leer(CANAL_I_BAT);
    i = i > cero_i ? i - cero_i : 0;
    uint8_t d = mppt_paso(m, leer(CANAL_V_BAT), i, leer(CANAL_V_PV), leer(CANAL_NTC));
    aplicar(d);
    return d;
}
#endif
```

- **Timer1 en modo 14** (fast PWM con TOP en ICR1): `WGM11` en TCCR1A y `WGM13 | WGM12` en TCCR1B, con `CS10` (sin preescalador). Con ICR1 = 159, el periodo es de 160 ciclos de 62,5 ns: 10 µs, 100 kHz. TCCR1A vale 0x02 con OC1A desconectado y 0x82 con `COM1A1` (salida no inversora).
- **OCR1A = d − 1.** En fast PWM el pin está a 1 desde el desbordamiento hasta la igualdad incluida: OCR1A + 1 ciclos. Por eso D = 34 pasos es OCR1A = 33, y por eso D = 0 no puede ser OCR1A = 0: daría un pulso de 62,5 ns en cada periodo, que con el driver (más lento que eso) acabaría como un encendido parcial del MOSFET. Para D = 0 se desconecta OC1A y el pin queda como una salida normal a 0.
- **El ADC**, con AVCC como referencia y el reloj a 16 MHz / 128 = 125 kHz (dentro de los 50–200 kHz que pide la hoja para 10 bits). Cada lectura es la media de 16 conversiones de 13 ciclos de ADC: 1,7 ms por canal, 6,7 ms por paso. La media no quita el rizado de 100 kHz (no está sincronizada con el PWM), pero los condensadores de 100 nF de las entradas, con los divisores, lo filtran.

El firmware de verdad es el bucle de 50 ms:

```avr
// solo-compilar
// con: mppt.c
// El firmware del cargador: un paso del MPPT cada 50 ms y una línea por la UART cada segundo.
#include <util/delay.h>
#include "uart.h"
#include "cargador.h"

int main(void) {
    uart_iniciar();
    cargador_iniciar();
    _delay_ms(100);                            // que se asienten el 7805 y el amplificador
    cero_i = leer(CANAL_I_BAT);                // con el PWM parado, la corriente es cero
    Mppt m;
    mppt_iniciar(&m);
    for (uint8_t n = 0;; n++) {
        uint8_t d = cargador_paso(&m);
        if (n == 20) {                         // estado, D y las cuatro lecturas, en cuentas
            printf("%d %u %u %u %u %u\n", m.estado, d, leer(CANAL_V_BAT), leer(CANAL_I_BAT), leer(CANAL_V_PV), leer(CANAL_NTC));
            n = 0;
        }
        _delay_ms(50);
    }
}
```

Y una prueba del mismo hardware en el simulador del ATmega, con las tensiones de los cuatro canales cambiando en el tiempo: noche, amanecer, una corriente por encima del límite, una sobretensión y la vuelta a la normalidad. Las tensiones de la directiva `adc` son las que llegarían a los pines: 2,21 V en ADC0 son 3,25 V en la celda, 3,25 V en ADC2 son 18 V en el panel, 50 mV en ADC1 son el offset del amplificador y 2,05 V, 1 A de carga.

```avr
// con: mppt.c
// adc: ADC0 = 2,21 V; ADC1 = 50 mV; ADC2 = 0,54 V; ADC3 = 2,5 V; ADC2 = 3,25 V @ 450 ms; ADC1 = 2,05 V @ 450 ms; ADC1 = 4,45 V @ 1350 ms; ADC0 = 2,52 V @ 1960 ms; ADC0 = 2,21 V @ 2360 ms; ADC1 = 50 mV @ 2360 ms
// El cargador en el banco de pruebas: noche, amanecer, límite de corriente y sobretensión.
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <util/delay.h>
#include "uart.h"
#include "cargador.h"

static const char *const NOMBRE[] = {"ESPERA", "MPPT", "LIMITE", "FIN", "FALLO"};
static Mppt m;

static void pasos(uint8_t n) {
    for (uint8_t k = 0; k < n; k++) {
        cargador_paso(&m);
        _delay_ms(50);
    }
}

int main(void) {
    uart_iniciar();
    cargador_iniciar();
    cero_i = leer(CANAL_I_BAT);
    mppt_iniciar(&m);
    printf("TCCR1A=0x%02X TCCR1B=0x%02X ICR1=%u cero=%u\n", TCCR1A, TCCR1B, ICR1, cero_i);  // => TCCR1A=0x02 TCCR1B=0x19 ICR1=159 cero=10
    pasos(4);
    printf("noche: %s d=%u\n", NOMBRE[m.estado], m.d);  // => noche: ESPERA d=0
    _delay_ms(300);                            // en las pausas cambian las tensiones de los canales
    pasos(10);
    printf("día: %s d=%u OCR1A=%u TCCR1A=0x%02X\n", NOMBRE[m.estado], m.d, OCR1A, TCCR1A);  // => día: MPPT d=25 OCR1A=24 TCCR1A=0x82
    _delay_ms(300);
    pasos(5);
    printf("2,2 A: %s d=%u\n", NOMBRE[m.estado], m.d);  // => 2,2 A: LIMITE d=20
    _delay_ms(300);
    pasos(1);
    printf("3,70 V: %s d=%u TCCR1A=0x%02X PB1=%u\n", NOMBRE[m.estado], m.d, TCCR1A, (PORTB >> PB1) & 1);  // => 3,70 V: FALLO d=0 TCCR1A=0x02 PB1=0
    _delay_ms(300);
    pasos(5);
    printf("vuelta a 3,25 V: %s d=%u\n", NOMBRE[m.estado], m.d);  // => vuelta a 3,25 V: FALLO d=0
    cli();
    sleep_mode();
}
```

- **Arranque.** El cero del amplificador sale de 10 cuentas, que se restan a todas las lecturas de corriente.
- **De noche**, el panel a 3 V (110 cuentas, menos de las 221 de 6 V): ESPERA, D = 0.
- **Al amanecer**, el primer paso arranca en D = 16 y cada paso siguiente sube uno, porque la corriente fabricada no cambia y el P&O no tiene motivo para dar la vuelta: 25 tras diez pasos, OCR1A = 24 y OC1A conectado.
- **Con 2,2 A** (911 − 10 = 901 cuentas, más de 819), el límite baja un paso cada vez: 20 tras cinco.
- **Con la celda a 3,70 V** (516 cuentas, más de 509), FALLO al primer paso: OC1A desconectado (TCCR1A = 0x02) y PB1 a 0. Y aunque las tensiones vuelvan a ser normales, sigue en FALLO.

**El panel.** El modelo de un diodo con n = 1,3, 36 células y R_s = 1,27 Ω reproduce el punto de máxima potencia de la página (10,03 W en 17,62 V frente a 17,6 V y 0,57 A) y su tensión en vacío; la corriente de saturación I0 sale de imponer la tensión en vacío. ngspice da lo mismo que Python con el subcircuito. Es un modelo a 25 °C: con calor, I0 crece muchísimo y la tensión baja; para un cargador que busca el máximo, da igual, porque lo encuentra donde esté.

**El buck.** La simulación conmutada da 1,30 A con el panel a 17,49 V y un 87,5 % de rendimiento; el modelo promediado de la planta, 1,299 A con 17,58 V. La diferencia de tensión (0,5 %) viene de lo que el modelo promediado no tiene: el rizado y los tiempos de conmutación. Para probar un algoritmo que da pasos de 50 ms, el promediado sobra; para elegir el diodo o el disipador, mira la conmutada y el capítulo 14.

**Calor.** A 2 A y D ≈ 0,19, el diodo conduce el 81 % del tiempo: 0,4 · 2 · 0,81 = 0,65 W. La bobina y la resistencia de medida, I²R = 0,2 W cada una; el MOSFET, solo 0,07 W en conducción (más algo de conmutación). El SS34 en su encapsulado SMA se calienta bastante con 0,65 W: dale cobre alrededor (capítulo 26) y no lo toques.

**Por qué 2 A, 3,60 V, C/20 y 0–45 °C.** 3,6 V es la tensión de carga de la hoja de A123 y 2 A queda por debajo de su carga de 2,5 A. La hoja no da corriente de fin de carga ni ventana de temperatura de carga: C/20 y 0–45 °C son elecciones prudentes de este proyecto, habituales en cargadores de LFP, y así hay que decirlo. 3,65 V para la sobretensión deja 50 mV de margen por encima de la CV para que el ruido no la dispare, y queda por debajo de lo que admitiría la propia celda.
</details>
