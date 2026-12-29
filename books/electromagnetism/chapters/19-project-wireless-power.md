# Proyecto de mesa: transferencia de energía sin cables

Vas a pasar energía de una bobina a otra a través del aire, como un cargador inalámbrico de móvil, con dos bobinas de 20 espiras que bobinarás tú, dos condensadores que las hacen resonar a unos 146 kHz y el inversor de referencia de *Máquinas* (el ATmega328P con el DRV8313) como emisor. Después medirás cuánta potencia llega a una carga de 10 Ω y con qué rendimiento, al ir separando las bobinas de 5 a 80 mm, y qué pasa cuando el emisor y el receptor no resuenan a la misma frecuencia. Todos los números se calculan antes de encender: Neumann, fasores y ngspice.

Repasa la ley de Faraday (capítulo 16), la inductancia propia y mutua, el coeficiente de acoplamiento y las bobinas de referencia con su tabla de k (capítulo 17), y la resonancia serie y el factor Q (capítulo 23 de *Circuitos*). El inversor de referencia está en el capítulo 21 de *Máquinas* (lo usan también el 11, el 16 y el 28; el 19 usa, como aquí, dos semipuentes como puente completo); el Timer1 en CTC, en el capítulo 14 de *Electrónica digital*.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: cada cálculo cabe en unas pocas líneas de Python, y el objetivo es que lo hagas tú antes de medir. Las pistas están plegadas; ábrelas solo cuando te atasques.

    **Seguridad**: la potencia sale de una **fuente de laboratorio a 9 V con el límite de corriente en 0,6 A**; nada se conecta a la red. La **resistencia serie de 22 Ω** disipa hasta 2,8 W cuando no hay receptor y se pone muy caliente: que sea de 5 W, móntala al aire, lejos de los cables y de la mesa, y no la toques hasta un rato después de apagar. En los condensadores de resonancia hay unos 20 V de pico, y en los bornes de las bobinas, otro tanto: inofensivo, pero no los toques con la emisión en marcha. Cambia el cableado siempre con la fuente apagada.

    **No es una emisora de radio**: a 146 kHz la longitud de onda es de dos kilómetros, y una espira de 8 cm de diámetro es una antena pésima. El acoplamiento es magnético, de campo cercano: la primera sección calcula cuánto radia.

## Qué vas a construir

![Esquema del montaje. A la izquierda, el ATmega328P a 16 MHz, con sus pines PB1 (OC1A) y PB2 (OC1B) conectados a IN1 e IN2 del DRV8313; PD5 y PD6 a EN1 y EN2; PD4 a nSLEEP; PD3 a nRESET; y nFAULT a PD2. El DRV8313 se alimenta con 9 V de una fuente de laboratorio limitada a 0,6 A. Entre sus salidas OUT1 y OUT2, el circuito del emisor en serie: la resistencia Rs de 22 Ω y 5 W, el condensador C1 de 27 nF y la bobina L1 de 20 espiras. Frente a L1, separada una distancia s, la bobina L2, igual, en serie con el condensador C2 de 27 nF y la carga RL de 10 Ω. Bajo las dos bobinas, una flecha doble rotulada «s, k» marca la separación entre ellas y su coeficiente de acoplamiento k.](figures/19-wpt-setup.svg "El montaje: el puente del DRV8313 excita la serie resonante del emisor; el receptor, también resonante, alimenta la carga")

El ATmega genera dos ondas cuadradas de 145,45 kHz en oposición; el DRV8313 las amplifica a 9 V, así que entre OUT1 y OUT2 hay una cuadrada de ±9 V. La serie R-C-L del emisor resuena cerca de esa frecuencia, deja pasar casi solo la componente fundamental y la convierte en una corriente casi senoidal por L1. El flujo de L1 atraviesa L2 (la mutua del capítulo 17), induce en ella una fem (Faraday) y, como el receptor también resuena, esa fem mueve corriente por la carga.

¿Por qué no radia? La resistencia de radiación de una espira pequeña, la que mide qué parte de su potencia se va en ondas (capítulo 26), es unos 31.150·(N·A/λ²)² ohmios:

```python
import math

C0 = 299_792_458.0
F_PUENTE = 16e6 / (2 * 55)                 # el Timer1 con TOP = 54
N_WPT, R_WPT = 20, 37.9e-3
lam = C0 / F_PUENTE
area = math.pi * R_WPT ** 2
r_radiacion = 31150 * (N_WPT * area / lam ** 2) ** 2
print(round(F_PUENTE, 1), "Hz", round(lam), "m")  # => 145454.5 Hz 2061 m
print(f"{r_radiacion:.1e} Ω  {0.5 * 0.5 ** 2 * r_radiacion:.1e} W")  # => 1.4e-11 Ω  1.8e-12 W
```

Un billonésimo de vatio radiado con medio amperio en la bobina, frente a los 0,35 Ω de su resistencia de cobre: de cada vatio que entra en la bobina, se radian 10⁻¹¹. Lo que pasa de una bobina a otra no es una onda, es el campo magnético cercano de la propia bobina, que cae con el cubo de la distancia (capítulo 17).

## Lo que necesitas

- **Bobinas**: unos 10 m de hilo de cobre esmaltado de **0,8 mm** (grado 1) y dos trozos de unos 4 cm de **tubo de PVC de evacuación de 75 mm** (el gris de los desagües). En cada uno, 20 espiras juntas, en una sola capa, empezando a 2 mm de un extremo (el que mirará a la otra bobina); sujétalas con cinta de Kapton o una gota de cola. Deja colas de 10 cm y estáñalas tras rascar el esmalte.
- **Condensadores**: dos de **27 nF** de polipropileno (MKP), ±5 %, de 250 V o más. Nada de cerámicos de clase II (X7R): su capacidad cambia con la tensión y la temperatura (capítulo 8), y su resonancia se movería sola. Para la etapa 5, uno de **22 nF** igual.
- **Resistencias**: **22 Ω y 5 W** (de hilo bobinado o cementada) para el emisor; **10 Ω y 2 W** (de película metálica o de hilo, ±1 % si puede ser) como carga; **10 kΩ ±1 %** para la etapa 1.
- **Emisor**: el **inversor de referencia** de *Máquinas* (capítulo 21): placa con ATmega328P a 16 MHz con su USB-serie, y un DRV8313 en placa de módulo con su condensador de 100 µF en VM. Según su hoja de datos (Texas Instruments, SLVSBA5D), el DRV8313 funciona entre 8 y 60 V, admite PWM hasta 250 kHz en sus entradas, tiene 0,24 Ω por transistor a 25 °C (a 24 V; algo más a tensiones bajas), mete 90 ns de tiempo muerto y se protege por sobrecorriente entre 3 y 5 A apagando el canal hasta que se active nRESET. Por eso el bus es de **9 V** y no de 5: por debajo de 8 V, el DRV8313 se bloquea por subtensión.
- **Separadores** de cartón, madera o plástico (nada metálico) de 4, 9, 19, 39 y 79 mm: con los 0,9 mm del hilo dan s = 5, 10, 20, 40 y 80 mm. Un listón o una regla para mantener las bobinas coaxiales.
- **Instrumentos**: fuente de laboratorio de 0–30 V con limitación de corriente; generador de funciones; osciloscopio de dos canales con sus sondas ×10 (y la función matemática de multiplicar, si la tiene); multímetro. Opcional: medidor LCR.

## Las medidas esperadas

Todos los valores de esta sección salen de cálculos y simulaciones; ninguno está medido. Las bobinas son las del capítulo 17: **L = 43,7 µH** cada una, con estos acoplamientos frente a la separación s entre los centros de los hilos de las espiras enfrentadas (el grosor del separador más 0,9 mm):

```python
L_WPT = 43.7e-6                           # H, capítulo 17
K_WPT = {5: 0.362, 10: 0.284, 20: 0.186, 30: 0.127, 40: 0.09, 60: 0.049, 80: 0.029}
C_RES = 27e-9
f0 = 1 / (2 * math.pi * math.sqrt(L_WPT * C_RES))
print(round(f0 / 1e3, 1), "kHz")  # => 146.5 kHz
```

Cada circuito resonante, por separado, resuena a 146,5 kHz; el Timer1 da 145,45 kHz con TOP = 54 (148,1 con 53), un 0,7 % por debajo, que con el Q de los circuitos cargados apenas importa (lo verás en la etapa 5). La resistencia en alterna de cada bobina es la que más incertidumbre tiene: el hilo de 0,8 mm tiene 0,163 Ω en continua; a 146 kHz el efecto pelicular (la corriente se apelotona en una capa de 0,17 mm, capítulo 21) la sube a unos 0,23 Ω, y el de proximidad entre espiras vecinas la sube más. Trabajamos con **R_ac ≈ 0,35 Ω**, una estimación que la etapa 1 sustituirá por tu medida. Con ella, el Q de la bobina es ωL/R:

```python
R_AC = 0.35
w0 = 2 * math.pi * f0
print(round(w0 * L_WPT, 1), "Ω", round(w0 * L_WPT / R_AC))  # => 40.2 Ω 115
```

**El modelo del sistema.** El puente da una cuadrada de ±9 V; su componente fundamental tiene una amplitud de 4/π veces 9 V (capítulo 4 de *Señales y control*), y los armónicos, a tres y cinco veces la frecuencia, caen fuera de la resonancia y casi no hacen corriente. Con fasores (capítulo 21 de *Circuitos*), el emisor es una malla con la fuente, la resistencia serie, los dos transistores que conducen en cada instante, el condensador y la bobina; el receptor, otra malla con la bobina, el condensador y la carga; y las dos se acoplan por la mutua: en cada malla aparece una fem j·ω·M por la corriente de la otra.

```python
R_DS, R_S, R_CARGA, V_BUS = 0.24, 22.0, 10.0, 9.0

def enlace(k, f, c2=C_RES, r_carga=R_CARGA):
    """Corrientes de pico, potencia en la carga y rendimientos (total y del enlace) a la fundamental."""
    w = 2 * math.pi * f
    v1 = 4 / math.pi * V_BUS
    z1 = R_S + 2 * R_DS + R_AC + 1j * (w * L_WPT - 1 / (w * C_RES))
    z2 = r_carga + R_AC + 1j * w * L_WPT + (1 / (1j * w * c2) if c2 else 0)
    zm = 1j * w * k * L_WPT
    i1 = v1 / (z1 - zm ** 2 / z2)          # la malla 2, vista desde la 1: la impedancia reflejada
    i2 = -zm * i1 / z2
    p_carga = abs(i2) ** 2 / 2 * r_carga
    p_entrada = (v1 * i1.conjugate()).real / 2
    p_bobina = p_entrada - abs(i1) ** 2 / 2 * (R_S + 2 * R_DS)   # lo que entra en C1 + L1
    return abs(i1), abs(i2), p_carga, p_carga / p_entrada, p_carga / p_bobina

for s, k in K_WPT.items():
    i1, i2, p, total, del_enlace = enlace(k, F_PUENTE)
    print(f"{s:2} mm: I1 {i1:.3f} A, I2 {i2:.3f} A, P {p * 1e3:3.0f} mW,"
          f" total {total:5.1%}, enlace {del_enlace:5.1%}, V_RL {i2 * R_CARGA / math.sqrt(2):.2f} V")
```

```text
 5 mm: I1 0.267 A, I2 0.372 A, P 692 mW, total 45.3%, enlace 95.0%, V_RL 2.63 V
10 mm: I1 0.325 A, I2 0.356 A, P 634 mW, total 34.0%, enlace 94.0%, V_RL 2.52 V
20 mm: I1 0.407 A, I2 0.292 A, P 426 mW, total 18.2%, enlace 90.6%, V_RL 2.06 V
30 mm: I1 0.453 A, I2 0.222 A, P 245 mW, total  9.5%, enlace 84.7%, V_RL 1.57 V
40 mm: I1 0.476 A, I2 0.165 A, P 136 mW, total  5.0%, enlace 75.4%, V_RL 1.17 V
60 mm: I1 0.494 A, I2 0.093 A, P  43 mW, total  1.5%, enlace 49.6%, V_RL 0.66 V
80 mm: I1 0.499 A, I2 0.056 A, P  16 mW, total  0.5%, enlace 26.0%, V_RL 0.39 V
```

Dos rendimientos que no hay que confundir. El **del enlace** es la fracción de lo que entra en el emisor resonante (C1 y L1) que llega a la carga: mide el acoplamiento, y es lo que optimiza un cargador comercial. El **total** cuenta además la resistencia serie, que aquí se lleva la mayor parte y está para que, sin receptor, la corriente no se dispare. Fíjate en que al separar las bobinas I1 **sube** hacia medio amperio:

```python
print([round(x, 3) for x in enlace(0.0, F_PUENTE)[:3]])  # => [0.502, 0.0, 0.0]
r_reflejada = (2 * math.pi * F_PUENTE * K_WPT[20] * L_WPT) ** 2 / (R_CARGA + R_AC)
print(round(r_reflejada, 2), "Ω")  # => 5.33 Ω
```

Sin receptor, el emisor solo tiene sus resistencias: 0,50 A de pico. Con el receptor a 20 mm, la malla del receptor aparece en la del emisor como una resistencia más, la **resistencia reflejada** (ω·M)²/(R2 + RL) = 5,3 Ω, que es por donde se va la potencia hacia la carga: cuanto mayor es frente a la resistencia del propio emisor, mejor el rendimiento del enlace. Sin la resistencia de 22 Ω, el emisor sin receptor solo tendría 0,83 Ω: 4/π·9/0,83 = 14 A de pico, y el DRV8313 se protegería en pocos microsegundos.

La simulación con ngspice comprueba el modelo con la onda cuadrada de verdad, con sus armónicos: cada salida del DRV8313 es una fuente de pulsos de 0 a 9 V con flancos de 50 ns y 0,24 Ω en serie (la resistencia del transistor que conduce), y las bobinas, dos inductancias con su resistencia acopladas por un elemento K (capítulo 15 de *Circuitos*):

```spice
Transferencia inalambrica serie-serie a 20 mm, con el puente del DRV8313
.param T=6.875u
Va a0 0 PULSE(0 9 0 50n 50n {T/2-50n} {T})
Vb b0 0 PULSE(0 9 {T/2} 50n 50n {T/2-50n} {T})
Rda a0 a 0.24
Rdb b0 b 0.24
Rs a s 22
C1 s p 27n
L1 p q 43.7u
R1 q b 0.35
L2 x 0 43.7u
R2 x y 0.35
C2 y z 27n
RL z 0 10
K1 L1 L2 0.186
.control
tran 2n 300u 200u
let p_carga = v(z) * v(z) / 10
let p_rs = (v(a) - v(s)) * (v(a) - v(s)) / 22
let p_tanque = (v(a) - v(b)) * i(Vb)
let p_puente = -(v(a0) * i(Va) + v(b0) * i(Vb))
meas tran i1 max i(Vb) from=250u to=300u
meas tran pl avg p_carga from=231.25u to=300u
meas tran ps avg p_rs from=231.25u to=300u
meas tran pt avg p_tanque from=231.25u to=300u
meas tran pp avg p_puente from=231.25u to=300u
let rend_enlace = pl / (pt - ps)
let rend_total = pl / pp
print i1  $ => 407 mA ±2 %
print pl  $ => 426 mW ±2 %
print rend_enlace  $ => 0,906 ±2 %
print rend_total  $ => 0,182 ±3 %
.endc
.end
```

Las cuatro cifras coinciden con las de los fasores dentro de un 1 o 2 %: los armónicos de la cuadrada casi no cuentan, porque la resonancia los filtra. (La potencia se promedia en diez periodos completos, de 231,25 a 300 µs, para que no quede un trozo de ciclo suelto.) Sin receptor, con el mismo emisor:

```spice
Emisor sin receptor: solo la resistencia serie limita la corriente
.param T=6.875u
Va a0 0 PULSE(0 9 0 50n 50n {T/2-50n} {T})
Vb b0 0 PULSE(0 9 {T/2} 50n 50n {T/2-50n} {T})
Rda a0 a 0.24
Rdb b0 b 0.24
Rs a s 22
C1 s p 27n
L1 p q 43.7u
R1 q b 0.35
.control
tran 2n 300u 200u
let p_rs = (v(a) - v(s)) * (v(a) - v(s)) / 22
let v_c1 = v(s) - v(p)
meas tran i1 max i(Vb) from=250u to=300u
meas tran ps avg p_rs from=231.25u to=300u
meas tran vc1 max v_c1 from=250u to=300u
print i1  $ => 502 mA ±3 %
print ps  $ => 2,84 W ±3 %
print vc1  $ => 20,2 V ±3 %
.endc
.end
```

Medio amperio, 2,8 W en la resistencia serie (por eso es de 5 W) y 20 V de pico en el condensador.

**El Q, en la etapa 1.** Para medir la resistencia en alterna de cada bobina la conectarás en paralelo con su condensador y la alimentarás desde el generador a través de 10 kΩ. En resonancia, el paralelo se comporta como una resistencia R_p = (ωL)²/R_ac (el tanque del capítulo 23 de *Circuitos*, con 10 mH y 10 Ω, daba así 10 kΩ), y el divisor con los 10 kΩ da una tensión en el paralelo proporcional a ella:

```spice
Bobina y condensador en paralelo, alimentados a traves de 10 k
V1 g 0 AC 1
R1 g t 10k
L1 t x 43.7u
Rac x 0 0.35
C1 t 0 27n
.control
ac lin 4001 130k 165k
let vt = vm(t)
meas ac pico max vt
let umbral = pico / sqrt(2)
meas ac fa when vt=umbral rise=1
meas ac fb when vt=umbral fall=1
let q_medido = sqrt(fa * fb) / (fb - fa)
print pico  $ => 0,316
print q_medido  $ => 78,6
.endc
.end
```

```python
cociente = 0.316                                   # pico / amplitud del generador
r_p = 10e3 * cociente / (1 - cociente)
print(round(r_p), "Ω", round((w0 * L_WPT) ** 2 / r_p, 3), "Ω", round(r_p / (w0 * L_WPT)))  # => 4620 Ω 0.35 Ω 115
```

Un cociente de 0,316 en el pico da R_p = 4,6 kΩ, de donde R_ac = 0,35 Ω y Q = 115. El ancho de banda a −3 dB da un Q menor, 79, porque mide el Q del paralelo **cargado** por los 10 kΩ; el cociente del pico es la medida buena.

| Medida | Valor esperado | Margen razonable | Dónde |
|---|---|---|---|
| L de cada bobina | 43,7 µH | ±10 % | Etapa 1 |
| Resonancia de cada bobina con 27 nF | 146,5 kHz | ±7 % (C ±5 %, L ±10 %) | Etapa 1 |
| Cociente del pico con 10 kΩ | 0,32 | 0,2–0,4 (R_ac de 0,25 a 0,6 Ω) | Etapa 1 |
| k a 5 / 10 / 20 / 40 / 80 mm | 0,36 / 0,28 / 0,19 / 0,09 / 0,03 | ±10 % | Etapa 2 |
| Frecuencia del puente (TOP = 54) | 145,45 kHz | exacta: la da el cristal | Etapa 3 |
| I1 de pico sin receptor (en Rs: 11 V) | 0,50 A | ±5 % | Etapa 3 |
| Potencia en la carga a 5 / 20 / 40 / 80 mm | 692 / 426 / 136 / 16 mW | ±25 % | Etapa 4 |
| V eficaz en la carga a 5 / 20 / 40 / 80 mm | 2,63 / 2,06 / 1,17 / 0,39 V | ±12 % | Etapa 4 |
| Rendimiento del enlace a 5 / 20 / 40 / 80 mm | 95 / 91 / 75 / 26 % | ±5 puntos (más lejos, más) | Etapa 4 |
| Potencia a 20 mm sin C2 / con 22 nF en C2 | 39 / 270 mW | ±25 % | Etapa 5 |

El margen de las potencias es amplio porque se suman las tolerancias de L, de k y, sobre todo, de R_ac, que dentro del rendimiento del enlace pesa mucho cuando las bobinas están lejos.

## Etapa 1: las bobinas y su resonancia

Bobina las dos bobinas, igual de apretadas y en el mismo sentido, y mide su resistencia en continua con el multímetro (en la escala más baja, restando la de las puntas cortocircuitadas): unos 0,16 Ω. Si tienes medidor LCR, mide L a 100 kHz.

Después, cada bobina con su condensador de 27 nF **en paralelo**, alimentada desde el generador por la resistencia de 10 kΩ, con una senoide de 5 V de pico. Con el osciloscopio en el paralelo (sonda ×10), barre la frecuencia de 130 a 165 kHz y busca el máximo: esa es f0, y de ella sale L = 1/((2π·f0)²·C). Apunta también el cociente entre la amplitud del pico y la del generador (mide las dos con el osciloscopio): con él, R_p = 10 kΩ·cociente/(1 − cociente), R_ac = (ωL)²/R_p y Q = R_p/(ωL), como en las medidas esperadas. Rehaz la tabla del modelo con tus L y R_ac: a partir de aquí, tus valores esperados son esos.

<details class="ej" markdown="1">
<summary>Pista: la resonancia sale un 10 % por debajo de lo esperado, y la de las dos bobinas, distinta</summary>

Una resonancia más baja es más L o más C. El condensador da como mucho ±2,5 % en f0; un 10 % es un 20 % más de L, y eso suele ser el entorno: acero cerca (una mesa, un tornillo), que concentra el flujo. Repite sobre un taco de madera, lejos de metales. Si las dos bobinas difieren sin metal cerca, cuenta las espiras: una de más son un 10 % más de L (va con N²).
</details>

## Etapa 2: el acoplamiento frente a la distancia

Coloca las dos bobinas coaxiales, con s = 5 mm (un separador de 4,1 mm entre los hilos), sin condensadores. Alimenta la emisora directamente desde el generador con una senoide de 100 kHz y 5 V de pico, mide con un canal la tensión V1 en sus bornes y con el otro la tensión V2 en los bornes de la receptora, que queda **abierta** (la sonda ×10 casi no le pide corriente). Con la receptora abierta no circula corriente por ella, así que V2 es la fem j·ω·M·I1, y V1 es casi j·ω·L1·I1 (la resistencia de 0,35 Ω no pesa frente a los 27 Ω de ωL a 100 kHz). Su cociente es k, sin depender del generador:

```python
w_100k = 2 * math.pi * 100e3
for s in (5, 20, 80):
    k = K_WPT[s]
    v2_v1 = k * w_100k * L_WPT / abs(R_AC + 1j * w_100k * L_WPT)
    print(s, "mm:", round(v2_v1, 4))
```

```text
5 mm: 0.362
20 mm: 0.186
80 mm: 0.029
```

Repite con 10, 20, 40 y 80 mm. Con 80 mm, V2 son unos 150 mV de pico: usa la escala más sensible y el promedio del osciloscopio.

<details class="ej" markdown="1">
<summary>Pista: k sale bien de cerca, pero de lejos no baja de 0,05 aunque separes más</summary>

De lejos, lo que mides incluye el acoplamiento entre los cables del generador y los de la sonda (el lazo de la sonda del capítulo 16). Trenza los cables de cada bobina hasta muy cerca de ella, llévalos en direcciones opuestas y conecta la pinza de masa en el borne de la propia receptora. Para ver el «suelo» de la medida, retira la receptora y deja la sonda en su sitio con sus bornes unidos.
</details>

## Etapa 3: el emisor

Monta el inversor como en el capítulo 21 de *Máquinas*, con IN1 en PB1, IN2 en PB2, EN1 y EN2 en PD5 y PD6, nSLEEP en PD4, nRESET en PD3 y nFAULT en PD2, y la alimentación VM a 9 V con su condensador de 100 µF. Entre OUT1 y OUT2 va la serie del emisor: Rs de 22 Ω, C1 de 27 nF y L1. La tercera salida, sin usar, con EN3 a masa.

El firmware es corto: el Timer1 en modo CTC con OCR1A = OCR1B = TOP, y las dos salidas de comparación en modo «conmutar» (COM1A0 y COM1B0): cada vez que el contador llega a TOP, las dos patillas cambian a la vez, y se obtiene una cuadrada de periodo 2·(TOP + 1) ciclos en cada una. Para que estén en **oposición** hay que empezar con una a 0 y la otra a 1; las dos salidas del comparador arrancan a 0, y el bit FOC1B fuerza un cambio en OC1B sin esperar a la coincidencia.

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
// archivo: wpt.h
// El emisor: el inversor de referencia de Máquinas con dos semipuentes como puente completo.
// IN1 = OC1A (PB1), IN2 = OC1B (PB2): Timer1 en CTC, las dos salidas conmutan a la vez y en
// oposición. EN1, EN2 en PD5, PD6; nRESET en PD3; nSLEEP en PD4; nFAULT en PD2.
#ifndef WPT_H
#define WPT_H
#include <avr/io.h>
#include <util/delay.h>

#define TOP_NOMINAL 54u                  // 16 MHz / (2 · 55) = 145,45 kHz
#define TOP_MIN 48u                      // 163 kHz
#define TOP_MAX 62u                      // 127 kHz

static inline uint32_t wpt_frecuencia(uint8_t top) {
    return F_CPU / (2UL * (top + 1u));
}

static inline void wpt_iniciar(void) {
    PORTB &= ~(_BV(PB1) | _BV(PB2));
    DDRB |= _BV(PB1) | _BV(PB2);
    PORTD |= _BV(PD2);                   // pull-up de nFAULT, que es de drenador abierto
    DDRD |= _BV(PD3) | _BV(PD4) | _BV(PD5) | _BV(PD6);
    PORTD |= _BV(PD3) | _BV(PD4);        // nRESET y nSLEEP a 1: el DRV8313 despierta
    _delay_ms(1);
}

static inline void wpt_arrancar(uint8_t top) {
    TCCR1B = 0;                          // reloj parado mientras se configura
    TCNT1 = 0;
    OCR1A = top;
    OCR1B = top;                         // las dos conmutan en el mismo instante
    TCCR1A = _BV(COM1A0) | _BV(COM1B0);  // conmutar OC1A y OC1B en cada coincidencia
    uint8_t a = (PINB & _BV(PB1)) ? 1 : 0;
    uint8_t b = (PINB & _BV(PB2)) ? 1 : 0;
    if (a == b) {
        TCCR1C = _BV(FOC1B);             // si están iguales, se fuerza un cambio en OC1B: oposición
    }
    PORTD |= _BV(PD5) | _BV(PD6);        // EN1 y EN2: las salidas siguen a IN1 e IN2
    TCCR1B = _BV(WGM12) | _BV(CS10);     // CTC con TOP = OCR1A, sin preescalado
}

static inline void wpt_parar(void) {
    PORTD &= ~(_BV(PD5) | _BV(PD6));     // salidas en alta impedancia
    TCCR1B = 0;
}

static inline uint8_t wpt_fallo(void) {
    return !(PIND & _BV(PD2));
}
#endif
```

Antes de grabar nada, el banco de pruebas del libro comprueba la frecuencia y la oposición: un cable une cada salida a una patilla del puerto C, una interrupción de cambio de patilla cuenta los flancos de subida de OC1A durante 10 ms medidos con el Timer2 y, en cada uno, mira si OC1B está también a 1:

```avr
// puente: PB1 -> PC0
// puente: PB2 -> PC1
#include "uart.h"
#include "wpt.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

static volatile uint16_t subidas;
static volatile uint16_t en_fase;
static volatile uint8_t ms;

ISR(PCINT1_vect) {
    if (PINC & _BV(PC0)) {
        subidas++;
        if (PINC & _BV(PC1)) en_fase++;
    }
}

ISR(TIMER2_COMPA_vect) {
    ms++;
}

static void medir(uint8_t top) {
    wpt_arrancar(top);
    subidas = 0;
    en_fase = 0;
    ms = 0;
    TCNT2 = 0;
    PCIFR = _BV(PCIF1);
    PCICR = _BV(PCIE1);
    TCCR2B = _BV(CS22);                  // Timer2 a 250 kHz: una interrupción por milisegundo
    while (ms < 10) {}
    PCICR = 0;
    TCCR2B = 0;
    printf("TOP %u: %lu Hz, %u flancos en 10 ms, %u en fase\n",
           top, wpt_frecuencia(top), subidas, en_fase);
}

int main(void) {
    uart_iniciar();
    wpt_iniciar();
    PCMSK1 = _BV(PCINT8);
    TCCR2A = _BV(WGM21);                 // CTC: el reloj de la ventana de medida
    OCR2A = 249;
    TIMSK2 = _BV(OCIE2A);
    sei();
    medir(TOP_NOMINAL);  // => TOP 54: 145454 Hz, 1455 flancos en 10 ms, 0 en fase
    medir(TOP_MIN);  // => TOP 48: 163265 Hz, 1633 flancos en 10 ms, 0 en fase
    wpt_parar();
    cli();
    sleep_mode();
}
```

1455 flancos en 10 ms son 145,5 kHz, y ninguno con las dos salidas a 1: oposición perfecta. (La ventana la mide el Timer2: `_delay_ms` se alargaría con tantas interrupciones.) El firmware de la mesa arranca a 145,45 kHz, acepta por la UART un TOP nuevo entre 48 y 62 y, si el DRV8313 avisa por nFAULT de que se ha protegido, apaga las salidas y lo dice. La prueba le manda «52» por la UART y baja nFAULT a los 50 ms:

```avr
// simular: 150 ms
// uart-entrada: 52\n
// entrada: PD2 = 1; PD2 = 0 @ 50 ms
#include "uart.h"
#include "wpt.h"
#include <stdlib.h>

static void atender_orden(void);
static void parar_por_fallo(void);

int main(void) {
    uart_iniciar();
    wpt_iniciar();
    wpt_arrancar(TOP_NOMINAL);
    printf("emitiendo a %lu Hz\n", wpt_frecuencia(TOP_NOMINAL));  // => emitiendo a 145454 Hz
    for (;;) {
        if (UCSR0A & _BV(RXC0)) atender_orden();
        if (wpt_fallo()) parar_por_fallo();
    }
}

static void atender_orden(void) {
    char linea[8];
    if (fgets(linea, sizeof linea, stdin) == NULL) return;
    long pedido = strtol(linea, NULL, 10);
    if (pedido < TOP_MIN || pedido > TOP_MAX) {
        printf("TOP fuera de %u-%u\n", TOP_MIN, TOP_MAX);
        return;
    }
    wpt_arrancar((uint8_t)pedido);
    printf("emitiendo a %lu Hz\n", wpt_frecuencia((uint8_t)pedido));  // => emitiendo a 150943 Hz
}

static void parar_por_fallo(void) {
    wpt_parar();
    printf("FALLO: el DRV8313 se ha protegido; reinicia para seguir\n");  // => FALLO: el DRV8313 se ha protegido; reinicia para seguir
    for (;;) {}
}
```

Con el firmware grabado y **sin receptor**, enciende la fuente (9 V, límite de 0,6 A) y mira con el osciloscopio la tensión en la resistencia de 22 Ω (con las dos sondas, una en cada extremo, y la función de resta; o con una sonda diferencial). Esperas una senoide casi limpia de 11 V de pico (0,50 A por 22 Ω) a 145,45 kHz. La fuente marcará unos 0,32 A (2,9 W a 9 V). No lo dejes así más de un minuto: la resistencia se calienta.

<details class="ej" markdown="1">
<summary>Pista: el DRV8313 se apaga en cuanto lo enciendes, y el firmware escribe FALLO</summary>

El DRV8313 se protege si una salida pasa de 3 A (como mínimo) durante 5 µs, y con la Rs de 22 Ω la corriente no pasa de 0,5 A: algo la puentea. Mira si la Rs está bien soldada y sin cortocircuitos. La causa más habitual: haber probado sin ella «para ver más potencia». Sin receptor, el emisor queda en 0,83 Ω y la corriente subiría a 14 A de pico.
</details>

## Etapa 4: la potencia frente a la distancia

Coloca la receptora con su C2 de 27 nF y la carga de 10 Ω, coaxial con la emisora, con s = 80 mm, y enciende. Mide en cada separación (80, 40, 20, 10 y 5 mm, en ese orden):

1. La tensión de pico en Rs: I1 = V/22 Ω.
2. La tensión eficaz en la carga (el osciloscopio la calcula; un multímetro normal no sirve a 145 kHz): P = V²/10 Ω.
3. Con el osciloscopio, la tensión entre el nudo de Rs y C1 y la salida OUT2 (lo que entra en el emisor resonante) y la corriente I1, para calcular la potencia que entra en C1 + L1 con la función de multiplicar y la media. Sin la función de multiplicar, usa la cuenta del modelo: P_bobina = P_entrada − I1²·(Rs + 2·R_DS)/2.

Compara con la tabla: la potencia en la carga sube al acercar las bobinas, I1 **baja**, y el rendimiento del enlace pasa del 26 % al 95 %.

<details class="ej" markdown="1">
<summary>Pista: de cerca, la potencia no sube tanto como esperabas y la tensión en la carga se queda en 2,3 V</summary>

Mide R_ac de la receptora (etapa 1): una resistencia mayor de la esperada pesa sobre todo de cerca, donde I2 es mayor (0,37 A de pico a 5 mm: 24 mW con 0,35 Ω, 70 mW con 1 Ω). Otra causa: una carga de hilo bobinado tiene inductancia (5 µH son 4,6 Ω a 145 kHz) y desintoniza el receptor; usa una de película metálica.
</details>

## Etapa 5: la desintonía

Con las bobinas a 20 mm, cambia la frecuencia del emisor por la UART con TOP de 48 a 62 (de 163 a 127 kHz) y apunta la potencia en la carga. Después vuelve a TOP = 54 y prueba dos receptores desintonizados: sin condensador (puentea C2 con un cable) y con 22 nF en lugar de 27 nF.

```python
for top in (48, 51, 53, 54, 56, 59, 62):
    f = 16e6 / (2 * (top + 1))
    print(top, round(f / 1e3, 1), "kHz", round(enlace(K_WPT[20], f)[2] * 1e3), "mW")
print("sin C2:", round(enlace(K_WPT[20], F_PUENTE, c2=None)[2] * 1e3), "mW")  # => sin C2: 39 mW
print("con 22 nF:", round(enlace(K_WPT[20], F_PUENTE, c2=22e-9)[2] * 1e3), "mW")  # => con 22 nF: 270 mW
```

```text
48 163.3 kHz 334 mW
51 153.8 kHz 419 mW
53 148.1 kHz 434 mW
54 145.5 kHz 426 mW
56 140.4 kHz 378 mW
59 133.3 kHz 267 mW
62 127.0 kHz 164 mW
```

La curva es ancha: un 12 % de frecuencia por debajo de la resonancia (127 kHz) todavía deja pasar el 40 % de la potencia. La razón es el Q **cargado**: la carga de 10 Ω está en serie con el receptor, y su Q baja de 115 a ωL/(R_ac + RL) ≈ 4; y la resistencia de 22 Ω hace lo mismo con el emisor. Lo que sí hunde la potencia es quitar la resonancia del receptor: sin C2, la reactancia de 40 Ω de L2 queda en serie con la carga y la corriente del receptor se divide por cuatro (39 mW en lugar de 426). Con 22 nF, el receptor resuena a 162 kHz y la pérdida es moderada (270 mW).

<details class="ej" markdown="1">
<summary>Pista: el máximo de potencia no está en TOP = 54 sino en 53, y con tus bobinas, quizá en otro</summary>

Es lo esperado: los circuitos resuenan a 146,5 kHz, entre los 145,45 kHz de TOP = 54 y los 148,1 de TOP = 53, y la curva no es simétrica en frecuencia. Con tus L y C de la etapa 1, recalcula f0; si el máximo sale a más de dos pasos, una bobina resuena en otro sitio.
</details>

## Avería

Un compañero ha escrito su propio firmware para el emisor. Con el receptor a 20 mm no llega nada a la carga: 0 V. La fuente marca 15 mA a 9 V, la resistencia de 22 Ω está fría y el DRV8313 no avisa de ningún fallo. Con el osciloscopio, OUT1 y OUT2, cada una respecto a masa, son dos cuadradas de 0 a 9 V a 145,45 kHz, limpias y del mismo aspecto. Con las dos sondas a la vez se ven superpuestas, exactamente.

<details class="ej" markdown="1">
<summary>¿Qué falla?</summary>

Las dos salidas son **iguales y en fase**: OUT1 − OUT2 es cero en todo momento, así que el emisor resonante no ve ninguna tensión y no circula corriente (los 15 mA son el consumo del DRV8313 y de su regulador, más el ATmega). El puente está bien y el Timer1 está bien configurado en frecuencia: lo que falta es la oposición. En modo CTC con conmutación, las dos salidas de comparación arrancan a 0 y cambian en el mismo instante; si nadie fuerza un cambio en una de ellas antes de arrancar, siguen en fase para siempre. A su firmware le falta la línea `TCCR1C = _BV(FOC1B);` de `wpt_arrancar()`.

La prueba con simavr lo detecta: sin esa línea, la medida de la etapa 3 da 1455 flancos de subida y **1455 en fase**. (Poner OCR1B en la mitad del periodo no arregla del todo: las salidas quedan desfasadas 90°, no 180°, y la fundamental entre ellas es √2 veces menor.)
</details>

## Para ir más allá

- **Encender algo**. Cambia la carga por un puente de cuatro Schottky (SS34, como en *Electrónica de potencia*), 10 µF y una resistencia de 47 Ω. La carga ya no es lineal y la resistencia reflejada cambia con la tensión: compáralo con el modelo.
- **La carga óptima**. El rendimiento del enlace es máximo con R_L = R_ac·√(1 + k²·Q²) (la solución lo calcula). Pruébalo a 20 mm.
- **Quitar la resistencia serie**. Los cargadores reales no la llevan: detectan el receptor (por la corriente del emisor), solo emiten cuando lo hay y regulan con la frecuencia o el ciclo de trabajo. Diseña la detección con el ADC y una ráfaga corta cada segundo.
- **Objetos extraños**. Pon una arandela de acero entre las bobinas (poco rato: se calienta por Foucault, capítulo 16) y mide cómo cambian I1 y la potencia.

## Solución

<details class="ej" markdown="1">
<summary>Cálculos, simulación y por qué cada valor</summary>

**Las bobinas**. L y k salen de la suma de Neumann del capítulo 17; f0, de 43,7 µH con 27 nF.

**El modelo de dos mallas**. Las dos ecuaciones de malla, con fasores y la mutua, son Z1·I1 + j·ω·M·I2 = V1 y j·ω·M·I1 + Z2·I2 = 0. Despejando I2 de la segunda y sustituyendo, el emisor ve Z1 + (ω·M)²/Z2: la impedancia del receptor, reflejada. En resonancia, Z2 = R_ac + R_L es real, y la reflejada es una resistencia, por donde se va la potencia hacia el receptor; de ella, la fracción R_L/(R_ac + R_L) llega a la carga. El rendimiento del enlace es, por tanto:

```python
def rendimiento_enlace(k, r_carga=R_CARGA, w=2 * math.pi * F_PUENTE):
    x = (w * k * L_WPT) ** 2
    return x * r_carga / ((R_AC + r_carga) * ((R_AC + r_carga) * R_AC + x))

print(round(rendimiento_enlace(K_WPT[20]), 3), round(enlace(K_WPT[20], F_PUENTE)[4], 3))  # => 0.907 0.906
```

0,907 con la fórmula en resonancia y 0,906 con el modelo completo a 145,45 kHz, un poco fuera de ella. La fórmula muestra lo que manda: el producto k·Q. Con k·Q ≫ 1, la resistencia reflejada es mucho mayor que la del propio emisor y casi toda la potencia que entra en él pasa al receptor; con k·Q ≪ 1, casi toda se queda calentando el cobre del emisor. La carga óptima y el rendimiento máximo, que solo dependen de k·Q:

```python
q_bobina = 2 * math.pi * F_PUENTE * L_WPT / R_AC
for s in (20, 40, 80):
    kq = K_WPT[s] * q_bobina
    r_opt = R_AC * math.sqrt(1 + kq ** 2)
    eta_max = kq ** 2 / (1 + math.sqrt(1 + kq ** 2)) ** 2
    print(f"{s} mm: kQ {kq:.1f}, R_L óptima {r_opt:.2f} Ω, rendimiento máximo {eta_max:.1%}")
```

```text
20 mm: kQ 21.2, R_L óptima 7.44 Ω, rendimiento máximo 91.0%
40 mm: kQ 10.3, R_L óptima 3.61 Ω, rendimiento máximo 82.3%
80 mm: kQ 3.3, R_L óptima 1.21 Ω, rendimiento máximo 55.1%
```

La resonancia es lo que hace útil un acoplamiento pequeño: con k = 0,03 (80 mm) y Q = 114, k·Q vale 3,3 y todavía se puede pasar la mitad de la potencia; sin condensadores, los 40 Ω de reactancia de cada bobina se comerían la corriente (como en la etapa 5, sin C2). Y la carga de 10 Ω es buena de cerca y mala de lejos: a 80 mm, la óptima es de 1,2 Ω.

**La corriente sin receptor**. Sin acoplamiento, el emisor es Rs + 2·R_DS + R_ac = 22,83 Ω en resonancia, y la fundamental de la cuadrada, 4/π·9 = 11,5 V de pico: 0,50 A, 2,8 W en Rs y 20 V de pico en C1 (0,50 A por su reactancia, 40 Ω). Son los números de la segunda simulación.

**La simulación**. Las fuentes de pulsos con 0,24 Ω son el DRV8313 visto desde fuera (el tiempo muerto de 90 ns es despreciable frente a 6,9 µs de periodo), y que coincida con los fasores en un 1–2 % dice que la fundamental basta: los armónicos de la cuadrada, a 436 y 727 kHz, ven reactancias de más de 100 Ω.



**Por qué 9 V, 22 Ω y 10 Ω**. 9 V, porque el DRV8313 no baja de 8 V; 22 Ω, para que sin receptor todo quede en valores seguros; 10 Ω, porque está cerca de la carga óptima a 20 mm.
</details>
