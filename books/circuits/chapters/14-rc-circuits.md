# Circuitos RC: cargar y descargar

En el capítulo 13 viste descargarse un condensador siguiendo una curva que aceptaste sin demostración. Esa curva está en el retardo de encendido de un circuito, en el filtro que limpia la lectura de un sensor y en el condensador que evita que un pulsador cuente cinco pulsaciones. Todo eso es una resistencia y un condensador: un **circuito RC**.

Para entenderlo de verdad hacen falta dos ideas del cálculo, la **derivada** y la **integral**, y una **ecuación diferencial**, la más sencilla que existe. Las verás desde cero, con Python comprobando cada paso: de dónde sale la exponencial, qué es la **constante de tiempo** τ = RC, por qué se habla del 63 % y de 5τ, y cómo se aplica a un temporizador, un antirrebote y el desacoplo.

## Por qué la tensión de un condensador no puede saltar

Con q = C·V (capítulo 13), pasar de 0 V a 5 V **instantáneamente** exigiría meter la carga C·5 V en un tiempo cero: una corriente infinita. Así que la tensión de un condensador cambia sin saltos. Esta regla, junto con «en continua estable es un circuito abierto», resuelve muchos circuitos de cabeza:

- **Justo después** de un cambio brusco, conserva la tensión que tenía. Si estaba descargado, se comporta como un cable (0 V).
- **Mucho después**, no circula corriente por él: es un circuito abierto.

Entre los dos extremos está la curva, y para describirla hay que medir **a qué ritmo** cambia la tensión.

## La derivada: el ritmo de cambio

El velocímetro mide lo rápido que cambia tu posición: una **derivada**: el ritmo de cambio de una magnitud respecto a otra, aquí respecto al tiempo. Se escribe dv/dt y se calcula como la pendiente en un punto: cuánto cambia v en un intervalo muy pequeño de tiempo, dividido por ese intervalo.

Con un condensador, la relación es directa. Si en un tiempo pequeño Δt entra una carga Δq = i·Δt, la tensión sube Δv = Δq/C. Dividiendo por Δt y haciendo Δt cada vez más pequeño:

```text
i = C · dv/dt
```

Es la ley del condensador. La corriente no depende de la tensión que tenga, sino de **lo rápido que cambia**: tensión constante, corriente cero (circuito abierto); tensión que sube deprisa, mucha corriente. Una derivada se puede calcular numéricamente con dos puntos muy cercanos:

```python
import math

def derivada(f, t, h=1e-6):
    return (f(t + h) - f(t - h)) / (2 * h)

v = lambda t: 3 * t**2           # una tensión que crece con el cuadrado del tiempo
print(round(derivada(v, 2.0), 4))  # => 12.0
print(round(derivada(math.exp, 1.0), 4), round(math.e, 4))  # => 2.7183 2.7183
```

La derivada de 3t² en t = 2 es 12 (la regla es 6t). La segunda línea enseña la propiedad que hace especial a la exponencial: **eˣ es su propia derivada**. Ese hecho es la razón de que la curva del RC sea una exponencial, como verás enseguida.

## La integral: el área acumulada

La operación inversa responde a otra pregunta: si sé la corriente en cada instante, ¿cuánta carga ha entrado en total? Si la corriente fuera constante, carga = corriente · tiempo, el área de un rectángulo. Si varía, se divide el tiempo en trocitos, en cada uno se suma un rectángulo estrecho y el total es el **área bajo la curva** i(t). Eso es una **integral**:

```text
q = ∫ i dt          v = (1/C) · ∫ i dt
```

Numéricamente es sumar trapecios. Comprueba con una corriente constante de 1 mA durante 1 ms en 10 µF (el ejemplo de ngspice del capítulo 13) y con una que crece en rampa, cuya área es un triángulo:

```python
def integral(f, a, b, n=10_000):
    h = (b - a) / n
    return h * (f(a) / 2 + sum(f(a + k * h) for k in range(1, n)) + f(b) / 2)

C = 10e-6
print(round(integral(lambda t: 1e-3, 0, 1e-3) / C, 6))  # => 0.1
print(round(integral(lambda t: t, 0, 2), 6))  # => 2.0
```

Salen los 0,1 V del capítulo 13 y el área del triángulo. Derivar e integrar son operaciones opuestas: la derivada de la carga es la corriente y la integral de la corriente, la carga. La integral vuelve en el capítulo 19, para el valor eficaz.

## La ecuación del circuito RC

Ahora el circuito: una fuente V que se conecta en t = 0 a una resistencia R en serie con un condensador C descargado.

![Esquema del circuito RC: una fuente V, con su positivo unido por la resistencia R al extremo de arriba del condensador C; el otro extremo de C vuelve al negativo de la fuente. Del extremo de arriba de C sale el terminal v (la tensión del condensador) y del de abajo el terminal 0.](figures/14-rc-circuit.svg "El circuito RC: la fuente V carga el condensador C a través de R")

La ley de las tensiones de Kirchhoff (capítulo 7) dice que la tensión de la fuente se reparte entre la resistencia y el condensador: V = R·i + v. Y la corriente de la resistencia es la del condensador, i = C·dv/dt. Sustituyendo:

```text
R·C · dv/dt = V − v
```

Esta es una **ecuación diferencial**: una ecuación cuya incógnita no es un número, sino una función, v(t), y que relaciona esa función con su derivada. Se lee así: el ritmo al que sube la tensión es proporcional a **lo que le falta** para llegar a V. Al principio le falta todo y sube deprisa; cerca del final le falta poco y sube despacio. Nunca llega del todo.

Se resuelve por **separación de variables**: todo lo que tiene v a un lado y todo lo que tiene t al otro.

```text
dv / (V − v) = dt / (RC)
```

Ahora se integran los dos lados. El derecho es fácil: la integral de una constante es la constante por el tiempo, t/RC. El izquierdo pide saber qué función tiene como derivada 1/(V − v): es −ln(V − v), donde ln es el **logaritmo neperiano**, la función inversa de la exponencial (si eˣ = y, entonces ln y = x). Integrando desde el instante 0, con v = 0, hasta un instante t, con tensión v:

```text
ln( V / (V − v) ) = t / RC
V − v = V · e^(−t/RC)
v(t) = V · (1 − e^(−t/RC))
```

Compruébala de dos formas: que cumple la ecuación (con la derivada numérica) y que coincide con una simulación que avanza en pasitos, subiendo en cada uno (V − v)/RC por el tiempo del paso. Ese método se llama **Euler explícito**, y el capítulo 17 lo convierte en un simulador de verdad.

```python
V, R, C = 5.0, 1e3, 1e-6
tau = R * C
exacta = lambda t: V * (1 - math.exp(-t / tau))

t = 0.7e-3
izquierda = R * C * derivada(exacta, t)
print(round(izquierda, 6) == round(V - exacta(t), 6))  # => True

v, h = 0.0, 1e-7                # Euler explícito: 10 000 pasos de 0,1 us
for _ in range(10_000):
    v += h * (V - v) / tau
print(round(v, 3), round(exacta(1e-3), 3))  # => 3.161 3.161
```

Para la **descarga**, sin fuente y con el condensador inicialmente a V0, la ecuación es RC·dv/dt = −v, y la solución es la que usaste en el capítulo 13: v(t) = V0·e^(−t/RC).

## La constante de tiempo τ = RC

El producto RC aparece dividiendo al tiempo en el exponente, así que tiene que medirse en segundos: ohmios por faradios dan segundos. Se llama **constante de tiempo**, τ (tau), y es la escala natural del circuito. 1 kΩ con 1 µF da 1 ms; 100 kΩ con 100 µF, 10 s. Midiendo el tiempo en múltiplos de τ, la curva es siempre la misma:

```python
for n in (1, 2, 3, 4, 5):
    print(n, f"{100 * (1 - math.exp(-n)):.1f} %")
```

```text
1 63.2 %
2 86.5 %
3 95.0 %
4 98.2 %
5 99.3 %
```

De ahí las dos reglas que oirás siempre: **en un τ, el condensador hace el 63 % del camino**; **en 5τ, se considera cargado** (99,3 %). En la descarga, en un τ queda el 37 %.

Cambia R y C en el visor y mira cómo se mueven τ y la curva: ¿qué pasa con la curva si doblas R, y qué si doblas C?

<div class="visor" data-visor="rc"></div>

Compruébalo en ngspice. La fuente `PULSE(0 5 0 1n 1n 1 2)` es un escalón: pasa de 0 a 5 V en t = 0 con una subida de 1 ns y se queda arriba 1 s. `meas … when v(2)=3.161 rise=1` mide cuándo la tensión cruza ese valor subiendo por primera vez:

```spice
Carga de un RC de 1 kohm y 1 uF con un escalon de 5 V
V1 1 0 PULSE(0 5 0 1n 1n 1 2)
R1 1 2 1k
C1 2 0 1u IC=0
.control
tran 1u 6m uic
meas tran t63 when v(2)=3.161 rise=1
meas tran v5tau find v(2) at=5m
print t63  $ => 1 ms
print v5tau  $ => 4,966 V
.endc
.end
```

## Escalones y pulsos: el RC como filtro en el tiempo

¿Qué hace un RC si la entrada es una onda cuadrada? Depende de la relación entre τ y la duración de los pulsos:

- Si los pulsos duran **mucho más que τ**, el condensador tiene tiempo de cargarse y descargarse del todo: la salida es la cuadrada con las esquinas redondeadas.
- Si duran **mucho menos que τ**, el condensador apenas se mueve en cada pulso: la salida oscila un poco alrededor del **valor medio** de la entrada.

En el segundo caso, el RC **filtra**: deja pasar lo lento y frena lo rápido. Es un **filtro paso bajo** visto en el tiempo (el capítulo 23 lo mira en frecuencia), y así se convierte la señal PWM de un microcontrolador en una tensión casi continua. Simúlalo con una cuadrada de 0 a 5 V de 1 kHz (medio milisegundo arriba y medio abajo) en un RC de τ = 10 ms:

```spice
Cuadrada de 1 kHz en un RC de 10 ms: queda el valor medio
V1 1 0 PULSE(0 5 0 1u 1u 0.5m 1m)
R1 1 2 10k
C1 2 0 1u IC=0
.control
tran 2u 100m uic
meas tran vmedia avg v(2) from=80m to=100m
meas tran vmax max v(2) from=80m to=100m
meas tran vmin min v(2) from=80m to=100m
print vmedia  $ => 2,5 V
print vmax - vmin  $ => 125 mV ±3 %
.endc
.end
```

Tras unos 5τ, la salida se queda en 2,5 V, la media, con unos 125 mV de rizado. Un τ mayor da menos rizado, pero reacciona más despacio: el compromiso de todo filtro.

## Aplicaciones: temporizador, antirrebote y desacoplo

**Temporizador.** Si algo reacciona cuando la tensión del condensador cruza un umbral, el tiempo hasta ese cruce es t = τ·ln(V/(V − Vumbral)). Con el umbral a la mitad de la alimentación, t = τ·ln 2 ≈ 0,69τ.

**Antirrebote.** Un pulsador real no cierra limpiamente: sus contactos metálicos chocan y **rebotan** durante un tiempo, abriendo y cerrando varias veces. Jack Ganssle, en su conocida *A Guide to Debouncing*, probó una colección de interruptores y obtuvo un rebote medio de unos 1,6 ms, con algunos que pasaban de 6 ms. Un microcontrolador que lee el pin millones de veces por segundo ve cada rebote como una pulsación distinta. La solución hardware más sencilla es un RC: el pulsador descarga el condensador a través de una resistencia pequeña (rápido) y la resistencia de *pull-up* lo recarga despacio (lento). Durante un rebote de 50 µs, con τ = 10 ms, la tensión apenas sube.

![Esquema del antirrebote: de 5 V baja R1 de 10 kΩ hasta el nodo de salida, que va al microcontrolador. Del nodo de salida bajan a 0 V dos ramas: una con R2 de 100 Ω y el pulsador en serie, y otra con el condensador C1 de 1 µF.](figures/14-debounce.svg "Antirrebote RC: R1 de 10 kΩ carga C1 de 1 µF y el pulsador lo descarga a través de R2 de 100 Ω")

La simulación modela un pulsador que se cierra en t = 1 ms, rebota dos veces (se abre 50 µs a los 1,5 ms y a los 1,8 ms) y se suelta a los 30 ms. El elemento `S1` es un interruptor que gobierna la tensión `ctl` (fuente `PWL`, que da tensiones por tramos: pares de tiempo y valor):

```spice
Antirrebote RC con un pulsador que rebota
V1 vcc 0 DC 5
R1 vcc out 10k
C1 out 0 1u IC=5
R2 out sw 100
S1 sw 0 ctl 0 pulsador
Vctl ctl 0 PWL(0 0 1m 0 1.001m 1 1.5m 1 1.501m 0 1.55m 0 1.551m 1 1.8m 1 1.801m 0 1.85m 0 1.851m 1 30m 1 30.001m 0)
.model pulsador sw(vt=0.5 ron=0.05 roff=100meg)
.control
tran 1u 50m uic
meas tran vrebote max v(out) from=1.5m to=29m
meas tran vpulsado find v(out) at=29m
meas tran tsuelta when v(out)=2.5 rise=1
print vrebote  $ => 106 mV ±3 %
print vpulsado  $ => 49,5 mV
print tsuelta  $ => 36,83 ms
.endc
.end
```

Durante los rebotes, la salida no pasa de unos 0,1 V: el microcontrolador ve un 0 limpio. Al soltar, la salida tarda 6,8 ms (0,69τ) en cruzar los 2,5 V. Sin el condensador, cada rebote sería un pulso de 0 a 5 V. La subida lenta tiene su propio problema (una entrada digital que pasa despacio por la zona intermedia puede dudar), y por eso estos antirrebotes se completan con una entrada con histéresis o se hacen por software: el libro 2 lo trata.

**Desacoplo con números.** El capítulo 13 presentó el condensador de desacoplo como un depósito. Ahora puedes medirlo: si un chip pide un tirón de 100 mA durante 10 ns y lo da un cerámico de 100 nF, la tensión cae Δv = I·Δt / C:

```python
print(round(100e-3 * 10e-9 / 100e-9 * 1e3, 1), "mV")  # => 10.0 mV
```

Con 10 nF serían 100 mV, una caída ya preocupante en un chip de 1,8 V.

## En la mesa

Vas a cargar un condensador lento y seguir la curva con el multímetro y un cronómetro (o grabando con el móvil la pantalla del multímetro junto a un cronómetro, que es más preciso).

Material: pila de 9 V, resistencia de **100 kΩ** (±5 % o mejor), electrolítico de **100 µF** y al menos **16 V**, un cable para cortocircuitar el condensador y el multímetro en tensión continua. τ = 100 kΩ · 100 µF = 10 s.

![Esquema de la práctica: una pila de 9 V carga, a través de una resistencia de 100 kΩ, un electrolítico de 100 µF con el + arriba, que vuelve a 0 V. En paralelo con el condensador, un cable discontinuo, el que se pone para descargarlo, y los terminales del multímetro: V en el lado de arriba y COM en 0 V.](figures/14-bench-rc.svg "La práctica: 9 V, 100 kΩ y 100 µF, con el multímetro y el cable de descarga en paralelo con el condensador")

1. Monta el circuito sin la pila, con el multímetro conectado al condensador.
2. Descarga el condensador uniendo sus patas con el cable un par de segundos (la corriente la limita la resistencia interna del condensador; con 100 µF a pocos voltios no pasa nada) y quita el cable.
3. Conecta la pila y arranca el cronómetro. Anota la tensión a los 5, 10, 20, 30 y 50 s.

El multímetro, con sus 10 MΩ, está en paralelo con el condensador todo el tiempo. Por Thévenin (capítulo 10), lo que ve el condensador es una fuente de 9 V · 10 MΩ / 10,1 MΩ con una resistencia de 100 kΩ en paralelo con 10 MΩ:

```python
Vb, R, Rm, C = 9.0, 100e3, 10e6, 100e-6
vth, rth = Vb * Rm / (R + Rm), R * Rm / (R + Rm)
tau = rth * C
print(round(vth, 3), round(rth), round(tau, 3))  # => 8.911 99010 9.901
carga = lambda t, tau=tau: vth * (1 - math.exp(-t / tau))
print([round(carga(t), 2) for t in (5, 10, 20, 30, 50)])  # => [3.53, 5.67, 7.73, 8.48, 8.85]
print(round(carga(10, rth * 80e-6), 2), round(carga(10, rth * 120e-6), 2))  # => 6.39 5.07
```

La misma cuenta con ngspice:

```spice
RC de 100 kohm y 100 uF con el multimetro de 10 Mohm conectado
V1 1 0 DC 9
R1 1 2 100k
C1 2 0 100u IC=0
Rmult 2 0 10meg
.control
tran 10m 50 uic
meas tran v10 find v(2) at=10
meas tran v50 find v(2) at=50
print v10  $ => 5,67 V
print v50  $ => 8,85 V
.endc
.end
```

Deberías leer unos **5,7 V a los 10 s** y acercarte a **8,9 V** (no 9 V: el multímetro se queda una parte) hacia los 50 s. El margen lo domina el electrolítico: con ±20 %, a los 10 s, entre 5,1 V y 6,4 V. Una pila nueva da algo más de 9 V, así que todo sube en proporción; mide su tensión en vacío y escala. Tu reacción con el cronómetro añade unas décimas de segundo de error, que pesan más al principio.

## Avería

Un compañero ha montado el mismo circuito para un temporizador: algo debe ocurrir cuando el condensador llega a 5,7 V, a los 10 s. En su montaje ocurre a los **5 s**. Mides la resistencia fuera del circuito: 99,5 kΩ. La pila da 9,1 V. El condensador es un electrolítico de 100 µF sacado de una placa vieja, con la funda algo descolorida.

<details class="ej" markdown="1">
<summary>¿Qué falla y cómo lo confirmas?</summary>

El tiempo hasta un umbral es proporcional a τ = R·C. La resistencia está bien y la pila también, así que el sospechoso es la **capacidad**. Despeja la capacidad que explica 5 s:

```python
t_medido, umbral = 5.0, 5.69
c_real = t_medido / (rth * math.log(vth / (vth - umbral)))
print(round(c_real * 1e6, 1), "uF")  # => 49.6 uF
```

Tiene la mitad de capacidad de la marcada. La tolerancia del ±20 % no llega a tanto, y una fuga lo haría al revés: una fuga es una resistencia en paralelo que **baja** la tensión final y hace que el umbral se alcance **más tarde** (o nunca). Así que el condensador ha **perdido capacidad**: un electrolítico viejo, que ha pasado calor (la funda descolorida es pista), con el electrolito secándose. Los fabricantes dan por terminada su vida útil cuando la capacidad se aleja un 20 % o un 30 % de la inicial; este está muy pasado.

Confírmalo con la escala de capacidad del multímetro o sustituyéndolo por uno nuevo (y descarta un 47 µF leído como 100 µF). Moraleja para reparar: en un temporizador o un retardo que «va rápido», el primer sospechoso es un electrolítico seco, y en uno que «no llega nunca», la fuga o una carga en paralelo.
</details>

## Resumen

- La tensión de un condensador **no puede saltar**: justo tras un cambio se comporta como una fuente con su tensión anterior; mucho después, como un circuito abierto.
- La **derivada** es un ritmo de cambio (pendiente); la **integral**, el área acumulada. **i = C·dv/dt** y v = (1/C)∫i dt.
- El RC cumple **RC·dv/dt = V − v**: sube más deprisa cuanto más le falta. Separando variables sale **v = V(1 − e^(−t/RC))**; la descarga es V0·e^(−t/RC).
- **τ = RC** en segundos: 63 % en un τ, 99,3 % en 5τ. El tiempo hasta un umbral es τ·ln(V/(V − Vumbral)).
- Con pulsos mucho más cortos que τ, el RC deja el **valor medio**: es un filtro paso bajo.
- El **antirrebote** RC carga lento y descarga rápido; el **desacoplo** se calcula con Δv = I·Δt/C.
- Midiendo con un voltímetro, calcula su efecto con **Thévenin**. Un temporizador que va rápido apunta a un electrolítico **seco**; uno que no llega, a una **fuga**.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un condensador descargado se conecta a 12 V a través de una resistencia. ¿Cuánto vale la corriente justo al conectar, y cuánto mucho después? ¿Y la tensión en la resistencia?</summary>

Justo al conectar, la tensión del condensador no ha podido cambiar: sigue a 0 V. Toda la tensión cae en la resistencia, 12 V, y la corriente es la máxima, **12 V / R**. Mucho después (más de 5τ), el condensador está cargado a 12 V, no circula corriente (circuito abierto) y la resistencia tiene **0 V**. Entre medias, la corriente cae con la misma exponencial: i(t) = (V/R)·e^(−t/RC), que es la derivada de la curva de carga multiplicada por C.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres que un LED se encienda unos 2 s después de alimentar un circuito a 5 V, cuando un condensador llegue a 3 V. Tienes un electrolítico de 220 µF. ¿Qué resistencia eliges de la serie E12?</summary>

El tiempo hasta el umbral es t = R·C·ln(V/(V − Vumbral)). Despejando R:

```python
r = 2.0 / (220e-6 * math.log(5 / (5 - 3)))
print(round(r / 1e3, 2), "kohm")  # => 9.92 kohm
print(round(10e3 * 220e-6 * math.log(5 / 2), 2), "s")  # => 2.02 s
```

Unos 9,9 kΩ: el valor E12 más cercano es **10 kΩ**, que da 2,02 s. Con ±20 % en el electrolítico, el retardo real estará entre unos 1,6 s y 2,4 s, así que afinar más la resistencia no tiene sentido. Se supone que lo que vigila el umbral no carga al condensador; si lo hiciera, aplica Thévenin como en la mesa.
</details>

<details class="ej" markdown="1">
<summary>3. Lees un potenciómetro con el ADC de un microcontrolador y el valor «baila» unas unidades. Alguien propone un condensador de 10 µF entre la entrada y masa, con el potenciómetro de 10 kΩ. ¿Qué gana y qué pierde?</summary>

Gana un filtro paso bajo: el ruido rápido (interferencias, conmutaciones) se promedia y la lectura se estabiliza. Pierde rapidez: la resistencia que ve el condensador es, como mucho, unos 2,5 kΩ (el potenciómetro a mitad de recorrido son dos resistencias de 5 kΩ en paralelo, por Thévenin), así que τ llega a unos 25 ms y tras un giro rápido la lectura tarda unos 5τ, más de 100 ms, en asentarse:

```python
rth_pot = 5e3 * 5e3 / (5e3 + 5e3)
print(rth_pot, round(5 * rth_pot * 10e-6 * 1e3), "ms")  # => 2500.0 125 ms
```

Para un mando de volumen es imperceptible; para algo que cambia deprisa, demasiado. El condensador funciona, pero hay que saber qué compromiso se acepta; el libro 2 muestra la alternativa por software, promediando lecturas.
</details>
