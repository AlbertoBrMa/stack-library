# Proyecto de mesa: un buck controlado por el ATmega

Vas a cerrar el lazo del buck de referencia con el ATmega328P y a convertirlo en una fuente de verdad: 12 V a la entrada, 5 V y hasta 1 A a la salida, con **arranque suave**, **regulación** ante escalones de carga y dos **protecciones**: por sobrecorriente, con el comparador analógico del chip, y por subtensión de entrada, con el ADC. El firmware es el del capítulo 21 con lo que le falta a una fuente para dejarla encendida sobre la mesa sin vigilarla a cada segundo: una máquina de estados que decide cuándo puede funcionar el PWM.

Repasa el buck y sus componentes (capítulos 12 y 14), el driver de lado alto (capítulo 8), el regulador lineal (capítulo 5), el modelo con pérdidas (capítulo 18), el arranque suave del capítulo 19 y, sobre todo, el control digital del capítulo 21: este proyecto reutiliza su PID, su dithering y su planta en C sin cambiar una línea.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: las cuentas de cada etapa caben en una calculadora y el firmware se escribe a partir del del capítulo 21; las pistas están plegadas, ábrelas solo cuando te atasques. Seguridad: todo funciona con una fuente de laboratorio de 12 V (nada se conecta a la red de 230 V), con el **límite de corriente en 1 A**. Las resistencias de carga disipan de 2,5 a 10 W y pasan de 100 °C; el MOSFET, el diodo y la bobina se calientan también: no los toques en marcha ni al apagar, apoya las resistencias sobre algo que no se derrita y no dejes el montaje encendido sin vigilar. Graba el firmware con la etapa de potencia **sin alimentar**: un programa a medio grabar puede dejar PB1 a 1 y el MOSFET encendido sin control.

## Qué vas a construir

![Esquema eléctrico del proyecto. La fuente de laboratorio de 12 V alimenta el nudo in, con Cin de 22 µF a masa. El MOSFET de canal P M1 (IRF9540N) tiene la fuente en in y el drenador en sw; su puerta la mueve el driver de lado alto del capítulo 8, gobernado por PB1 (OC1A) del ATmega328P. El diodo Schottky D1 (SS34) va de masa a sw. La bobina L1 de 100 µH une sw con out, donde está Cout de 100 µF a masa. La carga, de 10 Ω, va de out al nudo s, y el shunt Rs de 0,1 Ω, de s a masa (la segunda resistencia de carga y los IRLZ44N de las pruebas, en paralelo con la carga, no están dibujados). Un divisor de 10 kΩ y 10 kΩ lleva out a ADC0 (PC0), con 1 nF a masa; otro de 47 kΩ y 10 kΩ lleva in a ADC2 (PC2). El nudo s llega por un filtro de 1 kΩ y 1 nF a AIN1 (PD7), y un divisor de 47 kΩ y 2 kΩ desde los 5 V da el umbral de 0,204 V en AIN0 (PD6). El ATmega se alimenta de 5 V desde un regulador lineal conectado a in (no dibujado), y su AVCC es la referencia del ADC.](figures/22-digital-buck.svg "La fuente completa: el buck de referencia, el ATmega con sus tres medidas (Vout, Vin y la corriente) y el driver de lado alto")

Al encenderla, la fuente espera a que la entrada pase de 10 V, sube la salida en rampa durante unos 10 ms y se queda regulando 5 V. Si la entrada baja de 9 V, para; si vuelve, arranca otra vez. Si la corriente pasa de unos 2 A, el comparador apaga el MOSFET en microsegundos; la fuente espera 100 ms y reintenta, y al cuarto disparo seguido se queda **bloqueada** hasta que la apagues. Por la UART cuenta cada cambio de estado (esta es la salida del firmware en el simulador del ATmega, que está en la solución):

```text
4 ms ARRANQUE (Vin 430); 17 ms REGULANDO (Vin 430); 304 ms ESPERA (Vin 305); 604 ms ARRANQUE (Vin 430); …
```

## Lo que necesitas

- **La etapa de potencia del capítulo 14**: MOSFET IRF9540N, diodo SS34, bobina Würth 7447709101 de 100 µH, OS-CON 16SVPT100M de 100 µF y 16 V a la salida, dos cerámicos GRM32ER71E226K de 22 µF y 25 V pegados al MOSFET y un electrolítico de 100 µF y 25 V en los bornes de entrada. Montada en placa perforada o en una placa propia, **no en protoboard**: la corriente y los flancos de 100 kHz no lo perdonan.
- **El driver de lado alto del capítulo 8**: 2N3904 (×2), 2N3906, resistencias de 1 kΩ (×2), 10 kΩ y 4,7 Ω, y un cerámico de 220 pF. No invierte: PB1 a 1 enciende el MOSFET.
- **El ATmega328P** con su cristal de 16 MHz y sus condensadores (capítulo 9 de *Electrónica digital*), o una placa Arduino Uno o Nano programada sin el framework. Un adaptador USB-serie para la UART y un programador ISP.
- **Su alimentación**: un regulador lineal de 5 V desde los 12 V de entrada (un 7805 o el LM2940 del capítulo 6), con sus condensadores. AVCC es la referencia del ADC, así que la precisión de la fuente es la de este regulador: el LM2940 garantiza entre 4,85 y 5,15 V a 25 °C según su hoja, un ±3 %.
- **Medidas**: resistencias de película metálica al 1 %, de ¼ W: 10 kΩ (×3), 47 kΩ (×2), 2 kΩ y 1 kΩ; cerámicos de 1 nF (×2) y 100 nF para desacoplar el ATmega.
- **Shunt**: una resistencia de 0,1 Ω al 1 % y 1 W o más (con 1 A disipa 0,1 W, pero en un cortocircuito pasa de 2 A durante microsegundos y conviene que sea robusta).
- **Carga**: dos resistencias de 10 Ω y 10 W, de cápsula de aluminio, y un IRLZ44N para conectar la segunda con un pin libre del ATmega (PD2) o con el generador. Para la prueba de sobrecorriente, otro IRLZ44N directamente entre out y s, con cables cortos.
- **Instrumentos**: fuente de laboratorio de 0–15 V y 2 A con límite de corriente; multímetro; osciloscopio de dos canales (mejor si tiene modo de disparo único); y la UART en el PC a 9600 baudios.

## Las medidas esperadas

Las tensiones de los divisores y los códigos del ADC, con AVCC = 5 V:

```python
AVCC = 5.0

def codigo(v):                            # el ADC del ATmega: 1024 escalones de AVCC
    return int(v / AVCC * 1024)

def volt(c, divisor):                     # el código, de vuelta a voltios antes del divisor
    return c * AVCC / 1024 / divisor

k_vout = 10 / (10 + 10)                   # 10 kΩ y 10 kΩ
k_vin = 10 / (47 + 10)                    # 47 kΩ y 10 kΩ
print(round(5 * k_vout, 3), codigo(5 * k_vout), round(12 * k_vin, 3), codigo(12 * k_vin))  # => 2.5 512 2.105 431
print(round(volt(323, k_vin), 2), round(volt(359, k_vin), 2), round(25 * k_vin, 2))  # => 8.99 9.99 4.39
umbral = AVCC * 2 / (47 + 2)              # 47 kΩ y 2 kΩ desde AVCC hasta AIN0
r_shunt = 0.1
print(round(umbral, 4), round(umbral / r_shunt, 2), round((umbral - 0.04) / r_shunt, 2), round((umbral + 0.04) / r_shunt, 2))  # => 0.2041 2.04 1.64 2.44
print(codigo(1.0 * r_shunt), round(AVCC / 1024 / r_shunt * 1000), round(1.0**2 * r_shunt, 2))  # => 20 49 0.1
```

El umbral de subtensión queda en 9,0 V y el de vuelta en 10,0 V: un voltio de **histéresis**, para que una entrada que ronda los 9 V no haga arrancar y parar la fuente cien veces por segundo. Con 25 V en la entrada (un error con la fuente de laboratorio), ADC2 recibe 4,39 V: el divisor protege el pin hasta unos 28 V. La corriente de disparo es de 2,04 A, pero el comparador del ATmega tiene una tensión de offset de menos de 10 mV típica y de 40 mV como máximo (sección 29.2 de la hoja, medida con las entradas a VCC/2: con 0,2 V el fabricante no garantiza nada). Con 40 mV, el disparo puede caer en cualquier punto entre 1,64 y 2,44 A. El shunt da 0,1 V con 1 A, o 20 códigos del ADC: medir la corriente con el ADC1 sería posible, con 49 mA por código.

El ciclo de trabajo que pedirá el lazo, con el modelo con pérdidas del capítulo 18, y la avería de este capítulo (el ciclo de trabajo máximo, el 85 %, con 10 Ω de carga):

```python
RDS, VF0, RD, DCR = 0.093, 0.317, 0.053, 0.05   # el modelo con pérdidas del capítulo 18

def ciclo(vout, i, vin=12):               # el ciclo de trabajo que da esa salida con esa corriente
    return (vout + DCR * i + VF0 + RD * i) / (vin - RDS * i + VF0 + RD * i)

def salida(d, r, vin=12):                 # la salida con un ciclo de trabajo fijo y una carga r
    # vout = d·(vin − RDS·i) − (1 − d)·(VF0 + RD·i) − DCR·i, con i = vout / r
    return (d * vin - (1 - d) * VF0) / (1 + (d * RDS + (1 - d) * RD + DCR) / r)

d05, d1 = ciclo(5, 0.5), ciclo(5, 1.0)
print(round(d05 * 160, 1), round(d1 * 160, 1), round(d1 * 10, 2))  # => 69.9 70.6 4.41
print(round(salida(70 / 160, 10), 2), round(salida(70 / 160, 5), 2))  # => 5.01 4.95
v = salida(136 / 160, 10.1)               # la avería: 85 %, 10 Ω y el shunt
print(round(v, 2), round(v / 10.1, 2), round(v**2 / 10, 1))  # => 10.02 0.99 10.0
```

Unas 70 cuentas de las 160: PB1 está en alto unos 4,4 µs de cada 10. La simulación conmutada, con 71 cuentas fijas, 1 A de carga, el shunt y el divisor con su condensador de 1 nF (la puerta, como siempre en este libro, movida por una fuente PULSE de 12 a 0 V en lugar del driver):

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
Buck del proyecto con 71 cuentas de 160 y 1 A, con el shunt y el divisor
.include potencia.lib
Vin in 0 12
Cin in 0 22u
Vg g 0 PULSE(12 0 0 20n 20n 4.4375u 10u)
M1 sw g in in MIRF9540N
D1 0 sw DSS34
L1 sw x 100u
RL x out 50m
C1 out c 100u
Resr c 0 50m
Rload out s 4.9
Rsh s 0 0.1
Ra out adc0 10k
Rb adc0 0 10k
Cf adc0 0 1n
.control
tran 10n 12m 0 10n uic
meas tran vo avg v(out) from=11.9m to=12m
meas tran rizado pp v(out) from=11.9m to=12m
meas tran dil pp i(L1) from=11.9m to=12m
meas tran vadc pp v(adc0) from=11.9m to=12m
meas tran vsh avg v(s) from=11.9m to=12m
print vo  $ => 5,068 V
print rizado  $ => 15 mV ±10 %
print dil  $ => 0,303 A ±2 %
print vadc  $ => 1,9 mV ±10 %
print vsh  $ => 0,1014 V
.endc
.end
```

Con 71 cuentas, la simulación conmutada da 5,07 V; el modelo con pérdidas pedía 70,6 para 5,00 V: los 40 mV de diferencia son los del capítulo 18 entre el modelo y la conmutación, y al lazo le dan igual. El rizado en el pin ADC0 es de 1,9 mV de pico a pico, menos de medio código del ADC: el divisor lo reduce a la mitad y el condensador de 1 nF, que con los 5 kΩ del divisor pone un polo a 32 kHz, quita el resto.

El arranque, el escalón de carga y las dos protecciones salen de la prueba en C de la solución: la planta del capítulo 21, el mismo PID, la misma máquina de estados que el firmware y un modelo del comparador. Su salida:

```text
1 ARRANQUE, 11 REGULANDO, 51 ESPERA, 81 ARRANQUE, 91 REGULANDO
escalón de 0,5 a 1 A: mínimo 4.598 V, al final 4.989 V
201 PAUSA, 301 ESPERA, 302 ARRANQUE, 304 PAUSA, 404 ESPERA, 405 ARRANQUE, 407 PAUSA, 507 ESPERA, 508 ARRANQUE, 510 BLOQUEADA
picos en el corto: 2.18 A en la bobina, 25.2 A en el shunt
```

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| ADC0 con la salida a 5 V | 2,50 V, código 512 | ±1 % por los divisores; lo que dé la UART, ±3 códigos |
| ADC2 con 12 V de entrada | 2,105 V, código 431 | ±1,5 %: 425–437 |
| Umbral en AIN0 | 0,204 V | ±2 % (las dos resistencias y el regulador de 5 V) |
| PB1 en régimen, con 1 A | 100 kHz, unos 4,4 µs en alto (70–71 cuentas) | ±1 cuenta; el dithering alterna dos anchuras que se diferencian en 62,5 ns |
| Salida con 0,5 y con 1 A | 5,00 V | ±3 %, lo que se aparte el regulador del ATmega; entre las dos cargas, menos de 20 mV |
| Rizado de la salida | 15 mV de pico a pico | 10–25 mV según la ESR real del condensador |
| Tensión en el shunt con 1 A | 0,10 V | ±2 % |
| Arranque suave: de 0 a 5 V | 10 ms, sin sobrepasar los 5 V | 9–12 ms; un sobrepico de más de 50 mV indica un fallo |
| Escalón de 0,5 a 1 A | caída hasta 4,60 V, vuelta a 4,99 V | caída de 0,3–0,5 V; recuperación en 1–2 ms |
| Subtensión: la fuente para | 9,0 V en la entrada | 8,8–9,2 V |
| Subtensión: vuelve a arrancar | 10,0 V | 9,8–10,2 V |
| Disparo por sobrecorriente | 2,04 A | 1,64–2,44 A por el offset del comparador |
| Pico en el shunt al cortocircuitar | unos 2,5 V (25 A) durante unos 20 µs | es Cout descargándose por el corto: depende de su ESR y de los cables |
| Pico de corriente en la bobina | 2,18 A | no se mide sin sonda de corriente |
| Reintentos en un corto | 3, cada 100 ms; bloqueada a los 310 ms | ±1 ms |
| Avería: salida sin realimentación | 10,0 V con 10 Ω | 9,7–10,2 V |

## Etapa 1: la potencia en lazo abierto

Monta la etapa de potencia, el driver y el ATmega, con el regulador de 5 V, pero sin los divisores ni el shunt (puentea el shunt con un cable). Graba un firmware de prueba que configure el Timer1 en modo 14 con ICR1 = 159 y deje **OCR1A = 69** (70 cuentas en alto), sin interrupciones. Con la carga de 10 Ω, la fuente de laboratorio a 12 V y el límite en 1 A:

1. Antes de conectar la potencia, deja suelto el cable que lleva los 12 V a la fuente del MOSFET, alimenta solo el regulador del ATmega y mira PB1 con el osciloscopio: 100 kHz y 4,4 µs en alto.
2. Apaga, conecta el cable, enciende con 12 V y mide la salida con el multímetro: unos 5,0 V. Pon la segunda resistencia en paralelo (1 A) y vuelve a medir: baja unos 60 mV (el modelo con pérdidas da 5,01 V con 10 Ω y 4,95 V con 5 Ω), porque sin lazo nadie corrige las pérdidas.
3. Con el osciloscopio en alterna y punta con muelle de masa, el rizado: unos 15 mV.

<details class="ej" markdown="1">
<summary>Pista: la salida da 4,6 V en lugar de 5</summary>

Mira la puerta del MOSFET, no PB1. Si el driver no la lleva hasta casi 0 V, el IRF9540N conduce con más resistencia de la debida y la caída se come la salida; si el condensador de aceleración de 220 pF no está, el apagado es lento y el ciclo de trabajo efectivo cambia (capítulo 8). Y comprueba que la fuente de laboratorio no está limitando: con el límite en 1 A y 1 A de salida, la entrada solo pide medio amperio, así que no debería.
</details>

## Etapa 2: las medidas del ATmega

Quita el puente del shunt y monta los divisores, el condensador de 1 nF en ADC0, el filtro de AIN1 y el divisor del umbral. Amplía el firmware de prueba para que, cada medio segundo, mida ADC0 y ADC2 (con la referencia en AVCC, REFS0 = 1) y envíe los códigos por la UART. Comprueba con el multímetro las tres tensiones en los pines y compara con los códigos: 512 en ADC0 con la salida a 5 V (o el que corresponda a lo que mida el multímetro), 431 en ADC2 con 12 V y 0,204 V en AIN0.

Antes de dar las medidas por buenas, mide AVCC: si el regulador da 4,95 V en lugar de 5, todos los códigos suben un 1 %, y la salida regulada bajará un 1 % al cerrar el lazo.

<details class="ej" markdown="1">
<summary>Pista: el código de ADC2 baila 10 o 20 unidades</summary>

El divisor de 47 kΩ y 10 kΩ tiene una resistencia de Thévenin de 8,2 kΩ, por encima de los 10 kΩ que la hoja del ATmega recomienda como máximo para la fuente que ve el ADC, y los 12 V de la entrada llevan el rizado y los picos de conmutación del buck. Un cerámico de 100 nF entre ADC2 y masa, junto al chip, lo arregla: Vin cambia despacio y con un polo a 200 Hz se mide de sobra. A ADC0 no se le puede hacer lo mismo con tanto condensador: es la realimentación del lazo, y un polo a 200 Hz le quitaría casi toda la fase a 570 Hz (capítulo 21).
</details>

## Etapa 3: el lazo y el arranque suave

Ahora el firmware de verdad, sin protecciones todavía: el del capítulo 21, con el PID calculado en el bucle principal cada vez que la interrupción del ADC avisa, el dithering en la interrupción del Timer1 y una referencia que sube de 0 a 512 en unos 10 ms. Con la carga de 10 Ω:

1. Osciloscopio en la salida, en continua, 1 V por división y 2 ms por división, disparo único en flanco de subida a 0,5 V. Enciende la fuente de laboratorio: la salida sube en rampa durante unos 10 ms y se queda en 5 V **sin pasarse**.
2. Pon el IRLZ44N de la segunda resistencia en un pin y haz que cambie cada 50 ms. Osciloscopio en alterna, 100 mV por división y 1 ms por división, disparando en ese pin: la salida cae unos 0,4 V al conectar la carga y vuelve en un par de milisegundos.

<details class="ej" markdown="1">
<summary>Pista: cómo se hace la rampa sin perder resolución</summary>

La referencia tiene que pasar de 0 a 512 en 200 muestras (10 ms a 50 µs por muestra): 2,56 códigos por muestra, que no es un entero. El truco es el mismo que en el dithering: guardar la referencia multiplicada por 16 y sumarle 41 cada muestra (41/16 = 2,5625), y pasarle al PID la parte entera. Y el integrador tiene que empezar en el mínimo: si conserva lo que tenía de un arranque anterior, la salida pega un salto al principio.
</details>

<details class="ej" markdown="1">
<summary>Pista: la salida se pasa hasta 5,3 V al arrancar</summary>

Si la referencia salta directamente a 512, el integrador se carga durante todo el tiempo que la salida tarda en subir y luego tiene que descargarse: el sobrepico del capítulo 19. Con la rampa, el error es pequeño durante todo el arranque y el integrador sigue a la referencia. Si con la rampa sigue pasándose, mira el límite del integrador: si U_MAX vale 160·16 en lugar de 136·16, al principio pide más de lo que el modelo del lazo supone.
</details>

## Etapa 4: la subtensión de entrada

Añade la máquina de estados (ESPERA, ARRANQUE, REGULANDO) y la lectura de Vin: una muestra de cada 64 se toma de ADC2 en lugar de ADC0, y cada milisegundo la máquina decide. En ESPERA el PWM está desconectado (PB1 a 0); pasa a ARRANQUE cuando el código de Vin llega a 359 (10 V) y para, de ARRANQUE o REGULANDO, si baja de 323 (9 V).

Con la carga de 10 Ω, baja la fuente de laboratorio despacio desde 12 V mirando la UART y la salida: a 9,0 V, la fuente para y la UART dice ESPERA. Súbela: a 10,0 V vuelve a arrancar, con su rampa.

<details class="ej" markdown="1">
<summary>Pista: por qué hace falta la subtensión</summary>

Con 8 V de entrada, el buck necesitaría un ciclo de trabajo de algo más del 60 % para dar 5 V, y puede darlo. Pero el driver lleva la puerta hasta casi 0 V, así que V_GS es casi −V_in, y la hoja del IRF9540N solo garantiza su R_DS(on) con −10 V: a 6 V de entrada conduce bastante peor, se calienta, el lazo pide el 85 % y la salida cae de todas formas. Y el regulador del ATmega, por debajo de su tensión mínima de entrada (unos 7 V un 7805, algo menos el LM2940), deja de dar 5 V: la referencia del ADC se hunde y el lazo regula algo que ya no es 5 V. Mejor parar con claridad que funcionar mal.
</details>

## Etapa 5: la sobrecorriente

Conecta el comparador: AIN1 es el shunt filtrado y AIN0 el umbral, con la interrupción en el flanco de bajada de ACO (ACIS1 = 1 en ACSR), que es cuando el shunt pasa del umbral. La interrupción tiene que apagar el MOSFET **ya**: desconecta OC1A del pin (COM1A1 = 0) y deja PB1 a 0. La máquina de estados ve el disparo en su siguiente milisegundo y pasa a PAUSA; a los 100 ms, a ESPERA, que vuelve a arrancar si Vin está bien; al cuarto disparo seguido, a BLOQUEADA, de la que solo se sale apagando la fuente. Un segundo regulando sin disparos borra la cuenta.

Con la carga de 10 Ω, haz que el IRLZ44N del cortocircuito conduzca un instante (con un pulsador entre su puerta y 5 V y 10 kΩ a masa). En el osciloscopio, disparo único en flanco de subida a 0,15 V: la tensión del shunt pega un salto de unos 2,5 V y cae a cero en unas decenas de microsegundos. Ese pico no es la bobina: es el condensador de salida descargándose por el corto (25 A según la prueba en C), y ninguna protección puede evitarlo, porque el MOSFET no está en su camino. Lo que la protección limita es la corriente de la bobina y del MOSFET, a unos 2,2 A. En la UART: PAUSA, y luego, si has soltado el pulsador, ESPERA, ARRANQUE y REGULANDO. Mantén el pulsador: tres reintentos y BLOQUEADA.

<details class="ej" markdown="1">
<summary>Pista: por qué un comparador y no el ADC</summary>

El ADC mide una vez cada 50 µs y tarda 26 en hacerlo: en el peor caso, el firmware se entera de un corto 76 µs tarde. Con la salida en corto, la bobina ve casi los 12 V de la entrada mientras conduce el MOSFET, y con un ciclo de trabajo del 44 % su corriente sube unos 5 V / 100 µH de media: casi 4 A más en esos 76 µs. El comparador del ATmega responde en unos 500 ns típicos con 4 V de alimentación (sección 29.2 de la hoja), y su interrupción entra en un par de microsegundos, o en unos 5 si estaba atendiendo la del Timer1: la corriente de la bobina apenas pasa del umbral. Por la misma razón, la interrupción del comparador no llama a nada lento ni espera: desconecta el pin y se va.
</details>

<details class="ej" markdown="1">
<summary>Pista: dispara solo, sin cortocircuito, al arrancar</summary>

En el arranque, el condensador de salida se carga, y si el ciclo de trabajo sube de golpe, la corriente de carga del condensador pasa por la bobina, pero no por el shunt (está en el retorno de la carga). Así que no es eso. Mira los flancos: cada vez que conmuta el MOSFET, el nodo sw salta 12 V y por las capacidades parásitas se cuelan picos de cientos de milivoltios en cualquier pista cercana, incluida la de AIN1. El filtro de 1 kΩ y 1 nF (1 µs) los quita; si no basta, aleja la pista del nodo sw y lleva la masa del shunt al ATmega por su propio cable, no por la masa de potencia.
</details>

## Avería

Un compañero ha montado la fuente y la ha probado sin problemas. Al día siguiente, la enciende con la carga de 10 Ω y la resistencia de carga se calienta mucho más que ayer; el multímetro marca 10,0 V en la salida. La UART dice «4 ms ARRANQUE (Vin 431); 15 ms REGULANDO (Vin 431);» y nada más; no hay ningún disparo. En el pin ADC0, el multímetro marca 0 V; en el osciloscopio, PB1 está en alto unos 8,5 µs de cada 10. ¿Qué ha pasado y qué le falta al firmware?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

ADC0 a 0 V con la salida a 10 V: la **resistencia de arriba del divisor está abierta** (una soldadura fría, una patilla que se ha soltado) y la de abajo lleva el pin a masa. El lazo ve una salida de 0 V, el error es máximo, el integrador sube hasta su límite y el ciclo de trabajo se queda en U_MAX: 136 de 160 cuentas, 8,5 µs. Con el modelo con pérdidas, el 85 % da 10,0 V con 10 Ω (segundo bloque de Python): **10 W** en una resistencia de 10 W, que se pone a más de 150 °C. No dispara la sobrecorriente porque la corriente es de 0,99 A, por debajo del umbral, y la máquina de estados dice REGULANDO porque solo mira Vin y la rampa: nadie comprueba que la salida tenga sentido. El OS-CON de 16 V aguanta los 10 V; un electrolítico de 6,3 V, no.

Al firmware le falta una **prueba de plausibilidad**: si el ciclo de trabajo lleva más de unos milisegundos en el máximo y la salida sigue muy por debajo de la referencia, algo está roto (la realimentación, o un corto que no llega al umbral): a BLOQUEADA. Y, mejor aún, una protección que no dependa del lazo, porque el lazo es justo lo que ha fallado: una medida independiente de Vout por otro canal del ADC, con su propio divisor, que apague si pasa de 5,5 V. Es el principio de las fuentes serias: la protección contra sobretensión nunca comparte la medida con el lazo que regula.
</details>

## Para ir más allá

- **La prueba de plausibilidad.** Añádela a la máquina de estados: un contador de milisegundos con u en U_MAX y la muestra por debajo de 400 códigos; a los 20 ms, BLOQUEADA. Escribe primero la prueba en C con la resistencia del divisor abierta (que `adc` devuelva 0) y comprueba que la fuente se bloquea antes de que la salida pase de 6 V.
- **Una referencia de verdad.** Pon una referencia de 2,5 V (un TL431 o un LM4040) en AREF y cambia el divisor de salida para que 5 V den 2,0 V: la salida dejará de depender del regulador del ATmega. Recalcula REF_5V y comprueba que la ganancia del lazo no cambia (si cambias la escala, cambia la ganancia del ADC y hay que ajustar Ki y Kd).
- **Compensar el shunt.** La carga ve 0,1 V menos que la salida con 1 A, porque el shunt está en su retorno. Mide la corriente con ADC1 (el mismo nudo s) y suma a la referencia 20 códigos por amperio; o, mejor, lleva el divisor a los bornes de la carga con dos cables propios (medida a cuatro hilos, *remote sense*).
- **Limitación de corriente en lugar de corte.** En vez de apagar al pasar de 2 A, haz que la fuente baje la tensión para no pasar de 1,2 A, midiendo la corriente con ADC1 y usando un segundo PID cuya salida limite a la del primero. Es como funcionan las fuentes de laboratorio en modo de corriente constante.

## Solución

<details class="ej" markdown="1">
<summary>La prueba en C, el firmware y por qué sale cada valor</summary>

**La prueba en el PC.** La planta y el PID son los del capítulo 21, sin cambiar nada:

```c
// archivo: planta.h
// planta.h: el buck de referencia, cuenta a cuenta del Timer1 (62,5 ns), y el ADC.
#ifndef PLANTA_H
#define PLANTA_H
#include <stdint.h>

#define DT 62.5e-9

typedef struct { double il, vc, vin, rcarga; } buck_t;

static double vsalida(const buck_t *b) {          // la ESR reparte la corriente del condensador
    return (b->vc + 0.05 * b->il) / (1 + 0.05 / b->rcarga);
}

static void paso(buck_t *b, int encendido) {
    double vout = vsalida(b);
    double vsw = encendido ? b->vin - 0.093 * b->il       // MOSFET: Rds(on)
                           : -(0.317 + 0.053 * b->il);   // Schottky: VF0 + rd·i
    if (!encendido && b->il <= 0) vsw = vout;             // diodo cortado: discontinuo
    b->il += (vsw - 0.05 * b->il - vout) / 100e-6 * DT;   // bobina: 100 µH y 50 mΩ
    if (!encendido && b->il < 0) b->il = 0;
    b->vc += (b->il - vout / b->rcarga) / 100e-6 * DT;    // condensador: 100 µF
}

static int16_t adc(double v) {                     // divisor a la mitad, AVCC = 5 V
    int c = (int)(v * 0.5 * 1024 / 5);
    return (int16_t)(c < 0 ? 0 : (c > 1023 ? 1023 : c));
}
#endif
```

```c
// archivo: pid.h
// pid.h: el controlador del buck, en enteros, igual en el PC y en el ATmega.
#ifndef PID_H
#define PID_H
#include <stdint.h>

#define FINO 16                    // pasos de dithering por cuenta del Timer1
#define U_MIN (1 * FINO)           // al menos una cuenta encendido
#define U_MAX (136 * FINO)         // 85 % como máximo
#define REF_5V 512                 // 5 V con el divisor a la mitad y AVCC = 5 V

typedef struct {
    int32_t integral;              // 8 veces la parte integral, en 1/16 de cuenta
    int16_t medida_ant;            // la muestra anterior, para la derivada
} control_t;

static inline int32_t limitar(int32_t x, int32_t lo, int32_t hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

// Una muestra. Ganancias en 1/16 de cuenta por código del ADC: Ki = 3/8, Kd = 12/8, Kp = 0.
// Todo va multiplicado por 8 para no dividir: un desplazamiento de un número positivo.
static inline uint16_t pid_paso(control_t *c, int16_t ref, int16_t medida) {
    int16_t error = ref - medida;
    c->integral = limitar(c->integral + 3 * (int32_t)error, 8L * U_MIN, 8L * U_MAX);
    int16_t derivada = medida - c->medida_ant;       // sobre la medida, no sobre el error
    c->medida_ant = medida;
    int32_t u8 = limitar(c->integral - 12 * (int32_t)derivada, 8L * U_MIN, 8L * U_MAX);
    return (uint16_t)(u8 >> 3);
}
#endif
```

La máquina de estados va en un fichero sin registros, para usar exactamente el mismo código en el PC y en el ATmega:

```c
// archivo: proteccion.h
// proteccion.h: los estados de la fuente, sin registros: igual en el PC y en el ATmega.
#ifndef PROTECCION_H
#define PROTECCION_H
#include <stdint.h>

#define VIN_OFF 323               // 9,0 V con el divisor de 47 kΩ y 10 kΩ
#define VIN_ON 359                // 10,0 V: 1 V de histéresis
#define REINTENTOS 3              // disparos seguidos antes de bloquearse
#define PAUSA_MS 100              // entre un disparo y el reintento
#define SANA_MS 1000              // regulando este tiempo, se olvidan los disparos

typedef enum { ESPERA, ARRANQUE, REGULANDO, PAUSA, BLOQUEADA } estado_t;

typedef struct {
    estado_t estado;
    uint8_t disparos;
    uint16_t ms;                  // milisegundos en el estado actual
} fuente_t;

// Una vez por milisegundo: la última lectura de Vin, si ha saltado el comparador y si la rampa
// del arranque suave ha terminado. El PWM solo funciona en ARRANQUE y REGULANDO.
static inline estado_t fuente_tick(fuente_t *f, uint16_t vin, uint8_t disparo, uint8_t rampa_hecha) {
    estado_t antes = f->estado;
    f->ms++;
    if (disparo && (f->estado == ARRANQUE || f->estado == REGULANDO)) {
        f->estado = ++f->disparos > REINTENTOS ? BLOQUEADA : PAUSA;
    } else if (f->estado == ESPERA) {
        if (vin >= VIN_ON) f->estado = ARRANQUE;
    } else if (f->estado == ARRANQUE || f->estado == REGULANDO) {
        if (vin < VIN_OFF) f->estado = ESPERA;
        else if (f->estado == ARRANQUE && rampa_hecha) f->estado = REGULANDO;
        else if (f->estado == REGULANDO && f->ms >= SANA_MS) f->disparos = 0;
    } else if (f->estado == PAUSA && f->ms >= PAUSA_MS) {
        f->estado = ESPERA;
    }
    if (f->estado != antes) f->ms = 0;
    return f->estado;
}

static inline uint8_t pwm_activo(estado_t e) {
    return e == ARRANQUE || e == REGULANDO;
}
#endif
```

El banco junta la planta, el PWM con dithering, el ADC (que muestrea en la cuenta 64 de cada quinto periodo), el PID, la máquina de estados y un modelo del comparador: cuando la corriente por el shunt pasa de 2,04 A, el MOSFET se apaga 48 cuentas (3 µs) después, lo que suman el filtro, el comparador y la entrada a la interrupción. Los cambios de estado se apuntan en una línea:

```c
// archivo: banco.h
// banco.h: la fuente completa en el PC: planta, PWM con dithering, ADC, PID y protecciones.
#ifndef BANCO_H
#define BANCO_H
#include <stdio.h>
#include <string.h>
#include "pid.h"
#include "planta.h"
#include "proteccion.h"

#define I_DISPARO 2.04            // el comparador: 0,204 V en el shunt de 0,1 Ω
#define LATENCIA 48               // cuentas (3 µs): filtro, comparador y entrada a la interrupción

typedef struct {
    buck_t buck;
    control_t ctl;
    fuente_t fuente;
    uint16_t u_fino;
    uint8_t acum, disparo;
    int alto_sig, apagar_en;
    int16_t muestra;
    int32_t ref16;
    long periodo;
    double il_max, ic_max, v_min;  // picos de la bobina y de la carga, mínimo de la salida
    char registro[256];           // los cambios de estado, en una línea
} banco_t;

static uint16_t adc_vin(double vin) { return (uint16_t)(vin * 10 / 57 * 1024 / 5); }

static const char *const NOMBRES[] = {"ESPERA", "ARRANQUE", "REGULANDO", "PAUSA", "BLOQUEADA"};

// Un periodo del PWM (10 µs); cada 100, el milisegundo de las protecciones.
static void banco_periodo(banco_t *b) {
    long p = b->periodo++;
    uint8_t activo = pwm_activo(b->fuente.estado);
    if (activo && p % 5 == 0) {
        if (b->ref16 < 16L * REF_5V) b->ref16 += 41;
        b->u_fino = pid_paso(&b->ctl, (int16_t)(b->ref16 / 16), b->muestra);
    }
    int alto = activo ? b->alto_sig : 0;
    uint8_t base = (uint8_t)(b->u_fino / FINO);
    b->acum += b->u_fino % FINO;
    if (b->acum >= FINO) { b->acum -= FINO; base++; }
    b->alto_sig = base;
    for (int k = 0; k < 160; k++) {
        if (p % 5 == 0 && k == 64) b->muestra = adc(vsalida(&b->buck));
        double ic = vsalida(&b->buck) / b->buck.rcarga;    // la corriente del shunt
        if (ic > b->ic_max) b->ic_max = ic;
        if (!b->disparo && ic > I_DISPARO) {
            b->disparo = 1;
            b->apagar_en = k + LATENCIA;
        }
        if (b->disparo && k >= b->apagar_en) alto = 0;      // la interrupción del comparador
        paso(&b->buck, k < alto);
        if (b->buck.il > b->il_max) b->il_max = b->buck.il;
        if (vsalida(&b->buck) < b->v_min) b->v_min = vsalida(&b->buck);
    }
    if (b->disparo) b->apagar_en = 0;
    if (p % 100 == 99) {
        estado_t antes = b->fuente.estado;
        estado_t e = fuente_tick(&b->fuente, adc_vin(b->buck.vin), b->disparo, b->ref16 >= 16L * REF_5V);
        b->disparo = 0;
        if (e == ARRANQUE && antes != ARRANQUE) {          // arranque suave desde cero
            b->ctl = (control_t){8L * U_MIN, 0};
            b->ref16 = 0;
            b->u_fino = U_MIN;
        }
        if (e != antes) {
            size_t n = strlen(b->registro);
            snprintf(b->registro + n, sizeof b->registro - n, "%s%ld %s",
                     n ? ", " : "", (p + 1) / 100, NOMBRES[e]);
        }
    }
}
#endif
```

```c
#include "banco.h"

static void hasta(banco_t *b, long ms) {          // corre la fuente hasta ese milisegundo
    while (b->periodo < ms * 100) banco_periodo(b);
}

int main(void) {
    banco_t b = {.buck = {0, 0, 12, 10.1}, .u_fino = U_MIN};   // 10 Ω y el shunt: 0,5 A
    hasta(&b, 50);
    b.buck.vin = 8.5;                                 // 50 ms: la entrada cae
    hasta(&b, 80);
    b.buck.vin = 12;                                  // 80 ms: vuelve
    hasta(&b, 150);
    printf("%s\n", b.registro);  // => 1 ARRANQUE, 11 REGULANDO, 51 ESPERA, 81 ARRANQUE, 91 REGULANDO
    b.registro[0] = 0;
    b.v_min = 99;
    b.buck.rcarga = 5.1;                              // 150 ms: 5 Ω y el shunt, 1 A
    hasta(&b, 200);
    printf("escalón de 0,5 a 1 A: mínimo %.3f V, al final %.3f V\n", b.v_min, vsalida(&b.buck));  // => escalón de 0,5 a 1 A: mínimo 4.598 V, al final 4.989 V
    b.il_max = b.ic_max = 0;
    b.buck.rcarga = 0.15;                             // 200 ms: corto (shunt, MOSFET y cables)
    hasta(&b, 1000);
    printf("%s\n", b.registro);  // => 201 PAUSA, 301 ESPERA, 302 ARRANQUE, 304 PAUSA, 404 ESPERA, 405 ARRANQUE, 407 PAUSA, 507 ESPERA, 508 ARRANQUE, 510 BLOQUEADA
    printf("picos en el corto: %.2f A en la bobina, %.1f A en el shunt\n", b.il_max, b.ic_max);  // => picos en el corto: 2.18 A en la bobina, 25.2 A en el shunt
}
```

**Arranque.** La rampa sube 41/16 códigos por muestra: 200 muestras, 10 ms, y la máquina pasa a REGULANDO en el milisegundo siguiente. Como el integrador empieza en el mínimo y la referencia sube despacio, no hay sobrepico.

**Subtensión.** Con 8,5 V, el código de Vin es 305, por debajo de 323: la fuente para en el primer milisegundo. A 12 V, 431 ≥ 359: arranca en el primer milisegundo con su rampa. El divisor de 47 kΩ y 10 kΩ pone 9,0 y 10,0 V en códigos con un error de 10 mV.

**Escalón.** De 0,5 a 1 A, la salida cae a 4,60 V: el lazo digital del capítulo 21 cruza a 570 Hz, unas diecisiete veces más despacio que el analógico del capítulo 19, y mientras el integrador alcanza el nuevo ciclo de trabajo, el condensador de salida pone la diferencia. Vuelve a 4,99 V en un par de milisegundos. Si necesitas menos caída, la solución no es el firmware sino un condensador mayor o un control más rápido (capítulo 21, ejercicio 1).

**Cortocircuito.** Con 0,15 Ω (el shunt, el IRLZ44N y los cables), la corriente del shunt salta enseguida: el condensador de salida se descarga por el corto con 25 A de pico (5 V entre los 0,2 Ω del corto y su ESR), con una constante de tiempo de unos 20 µs. El comparador salta y el MOSFET se apaga en 3 µs. El pico de la bobina, 2,18 A, no llega ahí, sino en el segundo reintento, 1,2 ms después de arrancar (lo puedes comprobar apuntando el instante del máximo en `banco_periodo`): con el condensador descargado, parte de la corriente de la bobina se va a cargarlo y no pasa por el shunt, así que la bobina supera el umbral antes de que el shunt se entere. Por eso cambiar LATENCIA a 96 (6 µs) no cambia el pico. Es el precio de medir en el retorno de la carga: un shunt en serie con la bobina o con el MOSFET vería su corriente, a cambio de estar en un nodo que salta 12 V cien mil veces por segundo (o en el lado alto), que es lo que resuelven los amplificadores de corriente de lado alto y el control en modo corriente del capítulo 20. La máquina ve el disparo en el siguiente milisegundo (201 ms), espera 100 ms, arranca en 302 ms, dispara otra vez a los 2 ms de rampa, y así hasta el cuarto disparo, a los 510 ms: BLOQUEADA. En cada reintento, la salida apenas sube 0,3 V (2,04 A por 0,15 Ω) antes de que la corriente vuelva a pasar del umbral.

**El firmware.** La UART escribe por interrupción, con una cola de 64 caracteres: un `printf` que esperara al registro de datos tardaría 1 ms por carácter (la avería del capítulo 21). La interrupción del Timer1 hace el dithering, arranca las conversiones y lleva el reloj de milisegundos; la del ADC guarda la muestra; la del comparador apaga; y el bucle principal calcula el PID y, una vez por milisegundo, la máquina de estados. Los ficheros, en el simulador del ATmega:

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
// archivo: pid.h
// pid.h: el controlador del buck, en enteros, igual en el PC y en el ATmega.
#ifndef PID_H
#define PID_H
#include <stdint.h>

#define FINO 16                    // pasos de dithering por cuenta del Timer1
#define U_MIN (1 * FINO)           // al menos una cuenta encendido
#define U_MAX (136 * FINO)         // 85 % como máximo
#define REF_5V 512                 // 5 V con el divisor a la mitad y AVCC = 5 V

typedef struct {
    int32_t integral;              // 8 veces la parte integral, en 1/16 de cuenta
    int16_t medida_ant;            // la muestra anterior, para la derivada
} control_t;

static inline int32_t limitar(int32_t x, int32_t lo, int32_t hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

// Una muestra. Ganancias en 1/16 de cuenta por código del ADC: Ki = 3/8, Kd = 12/8, Kp = 0.
// Todo va multiplicado por 8 para no dividir: un desplazamiento de un número positivo.
static inline uint16_t pid_paso(control_t *c, int16_t ref, int16_t medida) {
    int16_t error = ref - medida;
    c->integral = limitar(c->integral + 3 * (int32_t)error, 8L * U_MIN, 8L * U_MAX);
    int16_t derivada = medida - c->medida_ant;       // sobre la medida, no sobre el error
    c->medida_ant = medida;
    int32_t u8 = limitar(c->integral - 12 * (int32_t)derivada, 8L * U_MIN, 8L * U_MAX);
    return (uint16_t)(u8 >> 3);
}
#endif
```

```avr
// archivo: proteccion.h
// proteccion.h: los estados de la fuente, sin registros: igual en el PC y en el ATmega.
#ifndef PROTECCION_H
#define PROTECCION_H
#include <stdint.h>

#define VIN_OFF 323               // 9,0 V con el divisor de 47 kΩ y 10 kΩ
#define VIN_ON 359                // 10,0 V: 1 V de histéresis
#define REINTENTOS 3              // disparos seguidos antes de bloquearse
#define PAUSA_MS 100              // entre un disparo y el reintento
#define SANA_MS 1000              // regulando este tiempo, se olvidan los disparos

typedef enum { ESPERA, ARRANQUE, REGULANDO, PAUSA, BLOQUEADA } estado_t;

typedef struct {
    estado_t estado;
    uint8_t disparos;
    uint16_t ms;                  // milisegundos en el estado actual
} fuente_t;

// Una vez por milisegundo: la última lectura de Vin, si ha saltado el comparador y si la rampa
// del arranque suave ha terminado. El PWM solo funciona en ARRANQUE y REGULANDO.
static inline estado_t fuente_tick(fuente_t *f, uint16_t vin, uint8_t disparo, uint8_t rampa_hecha) {
    estado_t antes = f->estado;
    f->ms++;
    if (disparo && (f->estado == ARRANQUE || f->estado == REGULANDO)) {
        f->estado = ++f->disparos > REINTENTOS ? BLOQUEADA : PAUSA;
    } else if (f->estado == ESPERA) {
        if (vin >= VIN_ON) f->estado = ARRANQUE;
    } else if (f->estado == ARRANQUE || f->estado == REGULANDO) {
        if (vin < VIN_OFF) f->estado = ESPERA;
        else if (f->estado == ARRANQUE && rampa_hecha) f->estado = REGULANDO;
        else if (f->estado == REGULANDO && f->ms >= SANA_MS) f->disparos = 0;
    } else if (f->estado == PAUSA && f->ms >= PAUSA_MS) {
        f->estado = ESPERA;
    }
    if (f->estado != antes) f->ms = 0;
    return f->estado;
}

static inline uint8_t pwm_activo(estado_t e) {
    return e == ARRANQUE || e == REGULANDO;
}
#endif
```

```avr
// cc: -DFIN_MS=650
// adc: ADC0 = 2,49 V; ADC2 = 2,105 V; ADC2 = 1,491 V @ 300 ms; ADC2 = 2,105 V @ 600 ms
#include "uart.h"
#include "pid.h"
#include "proteccion.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <util/atomic.h>

#define ADC_ARRANCAR (_BV(ADEN) | _BV(ADSC) | _BV(ADIE) | _BV(ADPS2) | _BV(ADPS0))  // 500 kHz
#define LIBRE 0xFF
enum { CANAL_VOUT = 0, CANAL_VIN = 2 };

static volatile uint8_t base = 1, frac, disparo, lista, canal = LIBRE;
static volatile uint16_t ms, muestra, vin_cod;

// La UART por interrupción: printf copia a una cola y vuelve; la interrupción envía.
static volatile char cola[64];
static volatile uint8_t cabeza, rabo;

static int poner(char c, FILE *flujo) {
    (void)flujo;
    uint8_t sig = (cabeza + 1) & 63;
    while (sig == rabo) {}                   // cola llena: solo entonces espera
    cola[cabeza] = c;
    cabeza = sig;
    UCSR0B |= _BV(UDRIE0);
    return 0;
}

static FILE salida = FDEV_SETUP_STREAM(poner, NULL, _FDEV_SETUP_WRITE);

ISR(USART_UDRE_vect) {
    UDR0 = cola[rabo];
    rabo = (rabo + 1) & 63;
    if (rabo == cabeza) UCSR0B &= ~_BV(UDRIE0);
}

ISR(TIMER1_OVF_vect) {                       // cada 10 µs: dithering, ADC y reloj
    static uint8_t acum, cuenta, centenas, n;
    uint8_t alto = base;
    acum += frac;
    if (acum >= FINO) {
        acum -= FINO;
        alto++;
    }
    OCR1A = alto - 1;
    if (++cuenta >= 5 && canal == LIBRE) {   // cada 50 µs, si la anterior ya se leyó
        cuenta = 0;
        n = (n + 1) & 63;                    // una muestra de cada 64 es para Vin
        canal = n == 0 ? CANAL_VIN : CANAL_VOUT;
        ADMUX = _BV(REFS0) | canal;          // quien arranca la conversión elige el canal
        ADCSRA = ADC_ARRANCAR;
    }
    if (++centenas == 100) {
        centenas = 0;
        ms++;
    }
}

ISR(ADC_vect) {
    uint16_t m = ADC;
    if (canal == CANAL_VOUT) {
        muestra = m;
        lista = 1;
    } else {
        vin_cod = m;
    }
    canal = LIBRE;
}

static void pwm_parar(void) {
    TCCR1A = _BV(WGM11);                     // OC1A desconectado: PB1 vuelve a ser un pin normal
    PORTB &= ~_BV(PB1);                      // a 0: MOSFET apagado
}

ISR(ANALOG_COMP_vect) {                      // la corriente ha pasado el umbral: fuera, ya
    pwm_parar();
    disparo = 1;
}

static const char *const NOMBRES[] = {"ESPERA", "ARRANQUE", "REGULANDO", "PAUSA", "BLOQUEADA"};

int main(void) {
    uart_iniciar();
    stdout = &salida;
    DDRB |= _BV(PB1);
    ICR1 = 159;                              // 100 kHz, modo 14
    TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS10);
    pwm_parar();
    TIMSK1 = _BV(TOIE1);
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS0);
    DIDR0 = _BV(ADC0D) | _BV(ADC2D);
    DIDR1 = _BV(AIN1D) | _BV(AIN0D);
    ACSR = _BV(ACIS1);                       // flanco de bajada de ACO: AIN1 (shunt) > AIN0 (umbral)
    ACSR |= _BV(ACI);
    ACSR |= _BV(ACIE);
    sei();
    fuente_t f = {ESPERA, 0, 0};
    control_t ctl = {8L * U_MIN, 0};
    int32_t ref16 = 0;
    uint16_t hechos = 0, ahora;
    for (;;) {
        if (lista) {                         // cada 50 µs: el PID
            lista = 0;
            if (ref16 < 16L * REF_5V) ref16 += 41;
            uint16_t u = pid_paso(&ctl, (int16_t)(ref16 / 16), (int16_t)muestra);
            ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
                base = (uint8_t)(u / FINO);
                frac = u % FINO;
            }
        }
        ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { ahora = ms; }
        if (ahora == hechos) continue;
        hechos = ahora;                      // cada milisegundo: las protecciones
#ifdef FIN_MS
        if (hechos == FIN_MS) break;         // en el banco de pruebas: fin del ensayo
#endif
        uint8_t d;
        ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
            d = disparo;
            disparo = 0;
        }
        estado_t antes = f.estado;
        estado_t e = fuente_tick(&f, vin_cod, d, ref16 >= 16L * REF_5V);
        if (e == antes) continue;
        if (e == ARRANQUE) {                 // arranque suave desde cero
            ctl = (control_t){8L * U_MIN, 0};
            ref16 = 0;
            ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
                base = 1;
                frac = 0;
                TCCR1A = _BV(COM1A1) | _BV(WGM11);
            }
        } else if (!pwm_activo(e)) {
            ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { pwm_parar(); }
        }
        printf("%u ms %s (Vin %u); ", hechos, NOMBRES[e], vin_cod);
    }
    printf("\n");  // => 4 ms ARRANQUE (Vin 430); 17 ms REGULANDO (Vin 430); 304 ms ESPERA (Vin 305); 604 ms ARRANQUE (Vin 430); 617 ms REGULANDO (Vin 430);
    while (rabo != cabeza) {}                // que salga la cola antes de dormir
    cli();
    sleep_mode();
}
```

En el simulador, ADC0 está fijo en 2,49 V, y ADC2 baja de 2,105 V (12 V) a 1,491 V (8,5 V) a los 300 ms y vuelve a los 600. La directiva `cc` define FIN_MS para que el ensayo termine a los 650 ms y la línea de sucesos salga entera; en el chip, sin esa definición, el bucle no acaba nunca. Tres diferencias con la prueba en C, todas del simulador: los códigos de Vin son 430 en lugar de 431, porque simavr escala con 1023 en lugar de 1024; la primera lectura de Vin llega con la muestra 64, a los 3,8 ms; y la rampa dura 13 ms en lugar de 10, porque simavr tarda 768 ciclos (48 µs) en cada conversión con el divisor de 32, en lugar de los 13 ciclos del ADC (26 µs), y con la entrada a la interrupción la conversión no ha terminado cuando llega el quinto periodo: el Timer1 la arranca en el sexto, cada 60 µs. En el chip, la conversión dura 26 µs y la rampa, 10 ms. El comparador analógico no se puede probar en este simulador; por eso su comportamiento se comprueba en la prueba en C.

**Lo que no sale en ninguna simulación.** El offset del comparador (hasta 40 mV, es decir, ±0,4 A en el disparo), la precisión del regulador de 5 V (que es la de la salida), el ruido de conmutación sobre las medidas y la temperatura de las piezas. Por eso la tabla da márgenes amplios, y por eso merece la pena hacer la etapa 2 con cuidado: medir AVCC y los divisores con el multímetro antes de cerrar el lazo te dice cuánto se apartará la salida de 5 V antes de encenderla.
</details>
