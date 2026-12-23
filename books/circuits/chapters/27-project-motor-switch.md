# Proyecto de mesa: un pulsador que gobierna un motor

En este proyecto vas a gobernar un motor de continua pequeño con un pulsador a través de un MOSFET, con todo lo que un circuito así necesita para durar: el diodo de libre circulación, un condensador en el motor y otro en la alimentación, y una resistencia que mantiene la puerta apagada. Medirás lo que un motor tiene de especial: al arrancar pide **diez veces más corriente** que girando, y al cortarlo intenta devolverte un pico de tensión. El pulsador es el sustituto provisional del pin de un microcontrolador: en el libro previsto *Electrónica digital y microcontroladores*, este mismo circuito lo gobernará un programa.

Repasa antes la bobina y su pico (capítulo 15), la resistencia interna de las pilas (capítulo 10), el diodo de libre circulación (capítulo 25) y el MOSFET como interruptor (capítulo 26).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: calcula tú cada valor esperado antes de medir y compáralo con lo que mides. Si algo no cuadra, el razonamiento para averiguar por qué es la parte más valiosa del proyecto.

    **Seguridad**: solo pilas AA alcalinas (o una fuente de laboratorio de 6 V con el límite de corriente a 1 A). No uses baterías de litio sin protección: un cortocircuito en la placa puede hacer que se incendien. Con el motor bloqueado, la bobina disipa unos 4 W: bloquéalo solo un par de segundos. El electrolítico tiene polaridad (la banda marca el negativo) y el diodo también (la banda es el cátodo).

## Lo que necesitas

- **Un motor de continua de tamaño 130** para 6 V. Los valores esperados usan los de uno de catálogo (Pololu, artículo 1117, «130-Size, 6V»: unos 70 mA girando libre y 800 mA bloqueado, a 6 V, aproximados según el distribuidor). Si el tuyo es otro, mide su resistencia en la etapa 1 y recalcula.
- **Cuatro pilas AA alcalinas** en un portapilas (6 V nominales) o una fuente de laboratorio de 6 V.
- **Un MOSFET de canal N de nivel lógico** IRLZ44N (o equivalente con la R_DS(on) garantizada a 5 V o menos).
- **Un diodo** 1N4001 (o cualquiera de la serie hasta el 1N4007, o un Schottky 1N5817).
- **Condensadores**: 100 nF cerámico (marcado 104) y 470 µF electrolítico de 16 V o más.
- **Resistencias**: 100 Ω y 100 kΩ.
- **Un pulsador** de placa, la placa de prototipos y cables cortos y algo gruesos para el motor.
- **Multímetro** con escala de 10 A (con su fusible: compruébalo antes, capítulo 5).

## El circuito

```text
  +6 V (pilas) --+-----------+----------+---------+
                 |           |          |         |
                 |        motor M     100 nF     D1 (cátodo arriba)
              470 µF +       |          |         |
                 |           +----------+---------+--- drenador (D)
                 |                                     |
                 |   pulsador                     ||---+ IRLZ44N
                 +----o  o-----[100 Ω]---+--------||  G
                                         |        ||---+ fuente (S)
                                      [100 kΩ]         |
                                         |             |
  0 V -----------------------------------+-------------+
```

El motor está en el **lado bajo** (capítulo 26): el MOSFET lo conecta a masa. Al pulsar, la puerta recibe la tensión de las pilas a través de 100 Ω y el MOSFET conduce; al soltar, la resistencia de 100 kΩ descarga la puerta y lo apaga. El diodo y el condensador de 100 nF van **en paralelo con el motor**, lo más cerca posible de sus terminales; el electrolítico, entre +6 V y masa junto al portapilas.

## Las medidas esperadas

Para calcular hace falta un modelo del motor. Uno de escobillas, eléctricamente, es una **resistencia** (el bobinado), una **bobina** y una **fuerza contraelectromotriz**: al girar, el motor es también un generador, y produce una tensión proporcional a su velocidad que se opone a la de la pila. Parado no la hay, y solo la resistencia limita la corriente; girando libre, esa tensión casi iguala a la de la pila, y solo pasa la corriente necesaria para vencer el rozamiento. Ese es el porqué de la diferencia entre arranque y régimen.

Con los datos del catálogo y la resistencia interna de una pila AA alcalina nueva según la hoja de datos de la Energizer EN91 (entre 150 y 300 mΩ):

```python
v_pilas = 6.0                         # 4 x 1,5 V nominales
r_motor = 6.0 / 0.8                   # bloqueado: 800 mA a 6 V -> resistencia del bobinado
r_int = (4 * 0.15, 4 * 0.30)          # pilas nuevas, de mejor a peor
r_ds = 0.025                          # IRLZ44N, máximo con VGS = 5 V

print(f"{r_motor:.1f} ohmios")  # => 7.5 ohmios
for r in r_int:
    i_bloq = v_pilas / (r_motor + r + r_ds)
    print(f"Rint {r:.1f}: {i_bloq:.3f} A, pilas a {v_pilas - i_bloq * r:.2f} V, "
          f"VDS {i_bloq * r_ds * 1000:.0f} mV")

i_bloq = v_pilas / (r_motor + r_int[0] + r_ds)
p_mos = i_bloq**2 * r_ds
print(f"{p_mos * 1000:.1f} mW")  # => 13.6 mW
print(f"{p_mos * 62:.1f} °C de subida")  # => 0.8 °C de subida
print(f"{i_bloq**2 * r_motor:.1f} W en el motor bloqueado")  # => 4.1 W en el motor bloqueado
print(f"{0.070 * r_ds * 1000:.2f} mV de VDS girando libre")  # => 1.75 mV de VDS girando libre
```

```text
7.5 ohmios
Rint 0.6: 0.738 A, pilas a 5.56 V, VDS 18 mV
Rint 1.2: 0.688 A, pilas a 5.17 V, VDS 17 mV
13.6 mW
0.8 °C de subida
4.1 W en el motor bloqueado
1.75 mV de VDS girando libre
```

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Resistencia del motor (óhmetro) | unos 7,5 Ω | 5–10 Ω, cambia al girar el eje a mano |
| Corriente girando libre | unos 70 mA | 50–120 mA (depende del motor y de la temperatura) |
| Corriente con el eje bloqueado | 0,69–0,74 A | ±15 % (resistencia del motor, pilas, cables y multímetro) |
| Tensión de las pilas con el motor bloqueado | 5,2–5,6 V | según el estado de las pilas |
| V_DS conduciendo, motor bloqueado | menos de 18 mV | puede ser bastante menos (la hoja da el máximo) |
| V_DS conduciendo, girando libre | unos 2 mV | casi en el límite de resolución del multímetro |
| Temperatura del MOSFET | sin cambio apreciable | menos de 1 °C de subida |
| Tensión de puerta con el pulsador apretado | la de las pilas | menos de 0,1 V de diferencia |

El arranque es demasiado rápido para un multímetro, así que lo simulamos. El modelo eléctrico del motor añade a la resistencia una bobina de 1 mH y una fuerza contraelectromotriz que crece con la velocidad, representada por un condensador que se «carga» como lo hace la velocidad del rotor (con una constante de tiempo de unos 50 ms). La inductancia y la inercia son **suposiciones de orden de magnitud**, no datos del catálogo: lo que importa es la forma. `F1` inyecta en el nodo `e` la corriente del motor (medida por la fuente de 0 V `Vsen`) y `Bemf` es una fuente de tensión que vale lo que valga `v(e)`:

```spice
Arranque de un motor 130 con MOSFET y pilas nuevas
Vb bat0 0 6
Rint bat0 vcc 0.6
Cbus vcc 0 470u
Rm vcc m1 7.5
Lm m1 m2 1m
Bemf m2 m3 v=v(e)
Vsen m3 d 0
F1 0 e Vsen 1
Rf e 0 78.2
Cm e 0 7.3m
Cmot vcc d 100n
D1 d vcc D1N400X
M1 d g 0 0 NMOSG
Rg pul g 100
Rpd g 0 100k
Vpul pul 0 pulse(0 6 10m 1u 1u 1 2)
.model D1N400X D(IS=15n N=1.8 RS=0.03)
.model NMOSG NMOS(LEVEL=1 VTO=1.8 KP=20)
.control
tran 10u 0.5 0 10u
meas tran ipico max i(Vsen) from=10m to=0.5
meas tran ireg find i(Vsen) at=0.49
meas tran vmin min v(vcc) from=10m to=0.5
meas tran t100 when i(Vsen)=0.1 fall=1
print ipico  $ => 0,745 A ±2 %
print ireg  $ => 69,6 mA ±2 %
print vmin  $ => 5,57 V ±2 %
print t100  $ => 0,176 s ±5 %
.endc
.end
```

Al pulsar, la corriente salta a unos 0,75 A, casi la de motor bloqueado, porque el rotor está parado y no hay fuerza contraelectromotriz. Según gana velocidad, la corriente baja: en unos 0,17 s ya está por debajo de 100 mA, y se asienta en unos 70 mA. Con tu motor y su carga real, los tiempos cambiarán; el pico no, porque solo depende de la resistencia.

## Etapa 1: conoce tu motor

Antes de montar nada, mide la resistencia del motor con el óhmetro. Gira el eje con los dedos poco a poco y mira cómo cambia: las escobillas tocan delgas distintas del colector y la resistencia varía. Apunta el valor más bajo y el típico.

Después, conecta el motor directamente a las pilas con el multímetro en serie en la escala de 10 A (borne de 10 A, no el de mA). Mide la corriente girando libre. Luego, con cuidado, sujeta el eje con los dedos para frenarlo hasta pararlo **un par de segundos**: es la corriente de arranque. Mide también la tensión de las pilas en los dos casos.

<details class="ej" markdown="1">
<summary>Pista: por qué la corriente de bloqueo es la de arranque</summary>

En el instante de arrancar, el rotor está quieto: no genera fuerza contraelectromotriz y la corriente solo la limita la resistencia del bobinado (más las de las pilas y los cables). Con el eje sujeto, el rotor sigue quieto: es exactamente la misma situación, pero mantenida el tiempo suficiente para que el multímetro la lea. Por eso la corriente de bloqueo es una medida directa del pico de arranque, y por eso todo lo que alimente un motor debe aguantar ese pico, aunque dure décimas de segundo.
</details>

<details class="ej" markdown="1">
<summary>Pista: si la corriente bloqueada sale mucho menor de lo calculado</summary>

Suma resistencias: el bobinado, las cuatro pilas (de 0,6 Ω a 1,2 Ω nuevas, mucho más gastadas), los muelles del portapilas, los cables y la propia escala de 10 A del multímetro con sus puntas. Si la tensión de las pilas cae mucho con el motor bloqueado, el culpable es la resistencia interna (capítulo 10): con la caída y la corriente puedes calcularla.
</details>

## Etapa 2: el interruptor con MOSFET

Monta el circuito completo salvo el diodo y los condensadores. Identifica las patas del IRLZ44N en su hoja de datos (mirándolo de frente, con las letras hacia ti y las patas hacia abajo, de izquierda a derecha: puerta, drenador, fuente). Comprueba que con el pulsador suelto el motor está parado y que con él apretado gira.

Mide con el pulsador apretado: la tensión entre puerta y fuente, y la tensión entre drenador y fuente con el motor girando libre y con el eje bloqueado. Con el pulsador suelto, la tensión de puerta debe ser 0 V.

<details class="ej" markdown="1">
<summary>Pista: por qué no un 2N2222A</summary>

Con el motor bloqueado pasan unos 0,74 A, más que los 600 mA de corriente continua máxima del P2N2222A. Y para saturarlo con un β forzado de 10 harían falta unos 74 mA de base, que ningún pin de microcontrolador puede dar. El IRLZ44N, en cambio, solo necesita tensión en la puerta, y con 25 mΩ como mucho disipa unos 14 mW con el motor bloqueado.
</details>

<details class="ej" markdown="1">
<summary>Pista: para qué la resistencia de 100 kΩ</summary>

Sin ella, al soltar el pulsador la puerta queda al aire y conserva su carga: el MOSFET puede seguir conduciendo, total o parcialmente (capítulo 26). Pruébalo si quieres: quita la de 100 kΩ, pulsa y suelta. Es posible que el motor siga girando, o que se pare al acercar la mano a la puerta.
</details>

## Etapa 3: el diodo y los condensadores

Añade el diodo en paralelo con el motor (cátodo, la banda, hacia +6 V), el condensador de 100 nF también en paralelo con el motor, y el electrolítico de 470 µF en la alimentación.

No hace falta romper un MOSFET para saber qué pasaría sin diodo: lo simulamos. El motor girando libre se modela con su fuerza contraelectromotriz constante (durante unos microsegundos la velocidad no cambia), y la única capacidad que frena el pico es la de salida del MOSFET, unos 400 pF según la hoja de datos del IRLZ44N:

```spice
Corte del motor en marcha sin diodo ni condensador
Vb bat0 0 6
Rint bat0 vcc 0.6
Rm vcc m1 7.5
Lm m1 m2 1m
Vemf m2 d 5.475
Coss d 0 400p
M1 d g 0 0 NMOSG
Vg g 0 pulse(6 0 1m 100n 100n 1 2)
.model NMOSG NMOS(LEVEL=1 VTO=1.8 KP=20)
.control
tran 1n 1.2m 0.9m 1n
meas tran vpico max v(d)
print vpico  $ => 102 V ±5 %
.endc
.end
```

Unos 100 V en el drenador de un MOSFET que aguanta 55 V. Y es el caso suave: si cortas con el motor bloqueado, la corriente es diez veces mayor. Con el diodo en su sitio, el pico se queda en la tensión de las pilas más una caída de diodo, incluso cortando con el motor bloqueado:

```spice
Corte del motor bloqueado con diodo de libre circulacion
Vb bat0 0 6
Rint bat0 vcc 0.6
Rm vcc m1 7.5
Lm m1 m2 1m
Vemf m2 d 0
Coss d 0 400p
D1 d vcc D1N400X
M1 d g 0 0 NMOSG
Vg g 0 pulse(6 0 1m 100n 100n 1 2)
.model D1N400X D(IS=15n N=1.8 RS=0.03)
.model NMOSG NMOS(LEVEL=1 VTO=1.8 KP=20)
.control
tran 1n 1.2m 0.9m 1n
meas tran vpico max v(d)
print vpico  $ => 6,94 V ±2 %
.endc
.end
```

<details class="ej" markdown="1">
<summary>Pista: ¿no bastaría con el condensador de 100 nF?</summary>

Absorbe parte de la energía de la bobina, pero no la limita: la tensión que alcanza es aproximadamente I·√(L/C). Con 70 mA, 1 mH y 100 nF son unos 7 V por encima de la alimentación, tolerable; cortando con el motor bloqueado (0,74 A), unos 74 V, más que los 55 V del MOSFET. El condensador está para otra cosa: las escobillas abren y cierran contactos cientos de veces por segundo y cada apertura es una pequeña chispa que llena la alimentación de ruido de alta frecuencia. El de 100 nF, pegado al motor, lo cortocircuita en origen. El diodo es el que garantiza el límite.
</details>

## Etapa 4: arranque frente a régimen

Con el multímetro de 10 A en serie con el motor (entre +6 V y el motor), pulsa y observa el display. Verás un valor alto durante un instante (si tu multímetro es rápido) y después la corriente de régimen. Compara la corriente de régimen con la de la etapa 1: deben coincidir, porque el MOSFET apenas añade resistencia.

Toca el MOSFET después de unos segundos con el motor girando y después de un par de segundos con el eje bloqueado: no debe notarse más caliente que el ambiente. Si se calienta, algo va mal (ve a la avería).

<details class="ej" markdown="1">
<summary>Pista: por qué el display no enseña el pico</summary>

Un multímetro hace unas pocas lecturas por segundo y promedia. El pico de arranque dura unas décimas de segundo y va bajando, así que lo más probable es que veas un valor intermedio o nada. Para verlo de verdad hace falta un osciloscopio (capítulo 20) midiendo la tensión en una resistencia pequeña en serie (por ejemplo, 0,1 Ω: 0,74 A dan 74 mV). Mientras tanto, la corriente con el eje bloqueado es tu mejor medida del pico.
</details>

## Etapa 5: preparar el microcontrolador

El pulsador está haciendo lo que hará un pin: poner la puerta a «alto» o dejarla en «bajo». Antes de cambiarlo por un microcontrolador, piensa dos cosas.

La primera: **qué tensión dará el pin**. Un ATmega328P a 5 V da más de 4,2 V con 20 mA (capítulo 26), y la puerta casi no pide corriente: el IRLZ44N tiene garantizados 35 mΩ con 4 V. Un RP2040 da 3,3 V, y para esa tensión la hoja del IRLZ44N no garantiza nada: hay que buscar otro MOSFET o poner un intermedio.

La segunda: **de dónde se alimenta el microcontrolador**. Si sale de las mismas pilas, el arranque del motor hunde la tensión, y un microcontrolador se reinicia cuando su alimentación cae por debajo de su umbral de *brown-out*. El del ATmega328P se puede fijar en 4,3 V típicos (entre 4,1 y 4,5 V según la hoja de datos). Con pilas nuevas la caída es pequeña; con pilas gastadas (supongamos 5 V en vacío y 3 Ω de resistencia interna en total, unos valores de pilas muy usadas, no de una hoja de datos):

```spice
Arranque del motor con pilas gastadas
Vb bat0 0 5
Rint bat0 vcc 3
Cbus vcc 0 470u
Rm vcc m1 7.5
Lm m1 m2 1m
Bemf m2 m3 v=v(e)
Vsen m3 d 0
F1 0 e Vsen 1
Rf e 0 78.2
Cm e 0 7.3m
Cmot vcc d 100n
D1 d vcc D1N400X
M1 d g 0 0 NMOSG
Rg pul g 100
Rpd g 0 100k
Vpul pul 0 pulse(0 5 10m 1u 1u 1 2)
.model D1N400X D(IS=15n N=1.8 RS=0.03)
.model NMOSG NMOS(LEVEL=1 VTO=1.8 KP=20)
.control
tran 10u 0.5 0 10u
meas tran vmin min v(vcc) from=10m to=0.5
print vmin  $ => 3,66 V ±2 %
.endc
.end
```

3,66 V: por debajo del umbral, el microcontrolador se reinicia cada vez que arranca el motor. El electrolítico de 470 µF no lo evita: con 3 Ω de pilas, su constante de tiempo es de 1,4 ms, y el arranque dura cientos de milisegundos (la simulación con 4700 µF todavía baja a unos 4 V). Lo que sí funciona es separar las alimentaciones: el microcontrolador con su propio regulador y margen, o con otra fuente, y las masas unidas. Lo verás en los libros previstos *Electrónica digital y microcontroladores* y *Electrónica de potencia*.

## Avería

Tres síntomas, cada uno con lo que mides. Diagnostica cada uno antes de abrir la solución.

**Síntoma A: el motor no arranca.** Al pulsar se oye un zumbido leve pero el eje no gira; con un empujón con el dedo, arranca y gira despacio. Mides: pilas a 4,6 V en vacío y 2,9 V con el pulsador apretado; V_GS = 2,9 V; V_DS = 0,02 V.

<details class="ej" markdown="1">
<summary>Diagnóstico A</summary>

V_DS = 0,02 V: el MOSFET conduce bien, no es él. La pista es la tensión de las pilas: 4,6 V en vacío ya es poco para cuatro pilas (1,15 V cada una: gastadas), y se hunden hasta 2,9 V al pedir corriente. De la caída (1,7 V) y la corriente que pasa (2,9 V sobre unos 7,5 Ω de motor parado, unos 0,39 A) sale una resistencia interna de unos 4,4 Ω: pilas agotadas. Con tan poca corriente, el par de arranque no vence el rozamiento estático del motor; con un empujón, ya gira. Cambia las pilas. Ojo también a la V_GS: con 2,9 V un MOSFET de nivel lógico aún conduce, pero ya estás cerca de la zona en que dejaría de hacerlo bien.
</details>

**Síntoma B: el MOSFET se calienta.** Con una hélice de juguete en el eje, el motor gira bastante más despacio que conectado directamente a las pilas, y el MOSFET se nota muy caliente a los pocos segundos. Mides con el pulsador apretado: V_GS = 1,9 V; V_DS = 3,1 V; corriente del motor, 0,15 A. La resistencia entre puerta y masa tiene las bandas amarillo, violeta y negro.

<details class="ej" markdown="1">
<summary>Diagnóstico B</summary>

V_DS = 3,1 V con el motor en marcha: el MOSFET no conduce del todo. La causa es V_GS = 1,9 V, cuando debería ser la tensión de las pilas. Amarillo, violeta y negro es **47 Ω** (capítulo 3), no 100 kΩ: con los 100 Ω de puerta forma un **divisor** (capítulo 8), y 6 · 47/(100 + 47) ≈ 1,9 V. Eso está dentro del margen del umbral del IRLZ44N (1,0–2,0 V): el MOSFET conduce a medias y limita la corriente, como el de 2,2 V de la simulación del capítulo 26. Disipa P = V_DS·I = 3,1 · 0,15 ≈ 0,47 W; con 62 °C/W, unos 29 °C por encima del ambiente.

El arreglo es la resistencia de 100 kΩ (marrón, negro, amarillo), que casi no carga el divisor: 6 · 100.000/100.100 ≈ 6 V en la puerta. Y la regla general del capítulo 26: si un transistor de conmutación se calienta, mide V_DS (o V_CE) con la carga encendida.
</details>

**Síntoma C: el circuito «se reinicia».** Has añadido un LED de aviso con un temporizador sencillo alimentado de las mismas pilas, y cada vez que pulsas el motor el temporizador vuelve a empezar. Con el multímetro, la tensión de las pilas parece normal (5,9 V en reposo, 5,5 V con el motor girando).

<details class="ej" markdown="1">
<summary>Diagnóstico C</summary>

El multímetro miente por lento: muestra el valor medio de unas décimas de segundo, y la caída del arranque dura muy poco. La simulación con pilas nuevas da un mínimo de unos 5,57 V, inofensivo; si aun así el temporizador se reinicia, las pilas o las conexiones tienen más resistencia de la que crees (con 3 Ω y 5 V la simulación baja a 3,66 V, por debajo del umbral de reinicio de muchos circuitos de 5 V), y a la caída del arranque se suman los picos de las escobillas. Comprobaciones: que el condensador de 100 nF está pegado al motor y el diodo bien orientado; cables cortos y gruesos del portapilas al motor, para que la corriente del motor no pase por los mismos cables finos que alimentan el temporizador; y pilas nuevas. La solución de verdad es alimentar la electrónica por separado (etapa 5) o con un regulador con margen, y unir las masas en un solo punto junto a las pilas.
</details>

## Para ir más allá

- **Velocidad variable**: si encendieras y apagaras el MOSFET muy deprisa (cientos o miles de veces por segundo), el motor «vería» la tensión media. Es el PWM, la técnica con la que un microcontrolador regula la velocidad de un motor o el brillo de un LED; lo verás en el libro previsto *Electrónica digital y microcontroladores*. Fíjate en que con PWM el diodo de libre circulación trabaja en cada ciclo: ahí un Schottky (más rápido y con menos caída) es mejor elección.
- **Sentido de giro**: para invertir el giro hay que invertir la tensión del motor; con cuatro transistores se forma un **puente en H**. Dibuja uno con lo que sabes y piensa qué pasaría si se encendieran a la vez los dos transistores de un mismo lado.
- **Ver el arranque**: con un osciloscopio o la tarjeta de sonido (capítulo 20; ¡con el divisor de protección!), mide la tensión en una resistencia de 0,1 Ω en serie con el motor y compara la curva con la simulación.

## Solución

<details class="ej" markdown="1">
<summary>Cálculos y simulaciones, paso a paso</summary>

**Modelo del motor.** Del catálogo, 800 mA bloqueado a 6 V: R = 6/0,8 = 7,5 Ω. Girando libre, 70 mA: la fuerza contraelectromotriz es lo que no cae en la resistencia, 6 − 0,07 · 7,5 ≈ 5,48 V. En la simulación, la parte mecánica se representa con un condensador (la inercia) y una resistencia (el rozamiento): la corriente del motor «carga» la velocidad igual que una corriente carga un condensador (capítulo 14). La resistencia de 78,2 Ω sale de exigir que, con 70 mA, la tensión del nodo `e` sea 5,475 V (5,475/0,07 = 78,2); el condensador de 7,3 mF, de suponer una constante de tiempo mecánica de unos 50 ms. La bobina de 1 mH es un orden de magnitud típico de estos motores, no un dato del catálogo: con un medidor LCR podrías medir la del tuyo.

**Corriente bloqueada.** I = V/(R_motor + R_int + R_DS(on)): con pilas nuevas (0,6 Ω entre las cuatro) 0,738 A, y en el peor caso de pilas nuevas (1,2 Ω) 0,688 A. Las pilas caen a 5,56 y 5,17 V. El margen del ±15 % de la tabla cubre la resistencia real del motor (el catálogo da valores aproximados y la resistencia cambia con la posición de las escobillas y la temperatura) y la de cables y multímetro.

**MOSFET.** Con la puerta a unos 6 V, la R_DS(on) es como mucho la de 5 V (25 mΩ); V_DS bloqueado ≤ 0,738 · 0,025 ≈ 18 mV y P ≈ 13,6 mW, menos de 1 °C de subida con 62 °C/W. Girando libre, 70 mA · 25 mΩ ≈ 1,75 mV. Ninguna de las dos se calienta; si se calienta, el MOSFET no está conduciendo del todo (síntoma B).

**Arranque.** La simulación da un pico de 0,745 A, un poco mayor que el bloqueado calculado (0,738 A), porque los primeros milisegundos el electrolítico aporta corriente y la tensión del motor es algo mayor que la de las pilas ya cargadas. Después la corriente baja a medida que el rotor acelera: menos de 100 mA a los 0,18 s, y 69,6 mA de régimen (algo menos que los 70 mA del catálogo, porque el motor recibe un poco menos de 6 V).

**Sin diodo.** Al cortar, la bobina del motor mantiene la corriente y carga la capacidad de salida del MOSFET (400 pF): V ≈ I·√(L/C) = 0,065 · √(10⁻³/4·10⁻¹⁰) ≈ 103 V sobre la tensión del drenador, que coincide con la simulación. Con diodo, la tensión del drenador queda en la de las pilas más la caída del diodo con 0,74 A: 6,94 V.

**Pilas gastadas.** Con 5 V y 3 Ω, el mínimo es de 3,66 V. Ni 470 µF ni 4700 µF lo evitan, porque el arranque dura cientos de milisegundos y el condensador se descarga en unos pocos.

Detalles que merece la pena mirar:

- **El pico de arranque solo depende de resistencias**: del motor, de las pilas y del cableado. Por eso un motor de 70 mA exige una fuente y un transistor de casi un amperio.
- **El pulsador lleva la tensión de las pilas a la puerta**: si lo cambias por un pin de 3,3 V y el MOSFET no está especificado a esa tensión, puedes acabar con algo parecido al síntoma B sin ningún error de montaje.
- **El diodo trabaja al soltar, no al pulsar**: si lo pones al revés, al pulsar cortocircuita las pilas a través del MOSFET y del diodo (y uno de los dos se quema, o se funde el fusible del multímetro si lo tenías en serie).
</details>
