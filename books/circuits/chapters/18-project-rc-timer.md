# Proyecto de mesa: temporizador RC y antirrebote

En el capítulo 14 viste en las fórmulas que un condensador que se carga a través de una resistencia sigue una exponencial con constante de tiempo τ = RC. En este proyecto la vas a **ver en la mesa**: un RC con τ de unos 10 segundos, lo bastante lento para seguirlo con el multímetro y un cronómetro, comparado punto a punto con la curva calculada y simulada. Después montarás el circuito que convierte esa misma exponencial en algo útil para el libro previsto *Electrónica digital y microcontroladores*: el **antirrebote** de un pulsador, primero a cámara lenta, para verlo con el multímetro, y luego con sus valores reales.

Repasa el capítulo 14 (carga, descarga, τ y el 63 %), el 10 (el equivalente de Thévenin, que usarás para meter el multímetro en las cuentas) y el 13 (polaridad y tensión de los electrolíticos).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**: monta, mide y razona tú; las pistas están plegadas. Todo funciona con una pila de 9 V y tres pilas AA. **Seguridad**: el condensador electrolítico tiene polaridad; su patilla negativa (marcada con una franja y más corta) va a masa, y su tensión nominal tiene que ser al menos 16 V. Uno al revés o por encima de su tensión puede calentarse, hincharse y reventar (capítulo 13). No cortocircuites el condensador cargado directamente con un cable: descárgalo siempre a través de una resistencia.

## Lo que necesitas

- Una **pila de 9 V** alcalina con su clip y un **portapilas de 3 pilas AA** (4,5 V).
- **C1**: condensador electrolítico de **100 µF**, 16 V o más. La tolerancia típica es ±20 %: es la de la hoja de datos de la serie UVR de Nichicon, una serie corriente de uso general, medida a 120 Hz y 20 °C.
- Resistencias (±5 % o mejor): **100 kΩ** (dos), **10 kΩ** (dos) y **1 kΩ**.
- Un condensador de **1 µF** (cerámico o electrolítico) para el antirrebote real.
- Un **pulsador** de placa, la placa de prototipos y cables.
- El **multímetro**, en tensión continua. Busca en su manual la resistencia de entrada en tensión (*input impedance*): en muchos multímetros digitales es de unos 10 MΩ, y es el valor que usan las cuentas. Si el tuyo mide capacidades, mejor.
- Un cronómetro, o mejor el móvil **grabando en vídeo** la pantalla del multímetro junto a un cronómetro: luego paras el vídeo y lees con calma.

## Las medidas esperadas

Todo sale de los cálculos y las simulaciones de la solución, con una pila de 9,00 V. Las tensiones son proporcionales a la de la pila: si la tuya da 9,4 V en vacío, multiplica las tensiones por 9,4/9 (los tiempos no cambian). El margen sale de combinar C ±20 % y R ±5 %.

| Medida | Esperado | Margen razonable |
|---|---|---|
| Etapa 1: C con el pulsador apretado | 0,09 V | menos de 0,1 V |
| Etapa 2: C a los 5 s de soltar | 3,59 V | 3,0 – 4,4 V |
| Etapa 2: C a los 10 s | 5,70 V | 4,9 – 6,6 V |
| Etapa 2: C a los 20 s | 7,74 V | 7,1 – 8,3 V |
| Etapa 2: C a los 30 s | 8,48 V | 8,1 – 8,8 V |
| Etapa 2: C a los 60 s | 8,89 V | 8,84 – 8,91 V |
| Etapa 3: tiempo hasta 6 V | 11,0 s | 8,3 – 13,8 s |
| Etapa 3: descarga, tiempo hasta la mitad | 6,9 s | 5,2 – 8,6 s |
| Etapa 4 (4,5 V): salida en reposo | 4,45 V | 4,4 – 4,5 V |
| Etapa 4: salida tras 1 s pulsado | 4,02 V | 3,9 – 4,1 V |
| Etapa 4: tiempo pulsado hasta 2,25 V | 6,8 s | 5,1 – 8,5 s |

Ojo a la última fila de la etapa 2: la tensión final **no es 9 V** sino 8,91 V, aunque esperes una hora. No es un fallo: es el multímetro, como verás en la etapa 2.

## Etapa 1: el montaje y la puesta a cero

![Esquema del temporizador: una pila de 9 V pone a +9 V un extremo de R1 de 100 kΩ, cuyo otro extremo es el nodo de arriba del condensador C1 de 100 µF (electrolítico, con el + arriba), que baja a GND. En paralelo con C1, una rama con R3 de 1 kΩ y el pulsador S1 en serie, también hasta GND. El nodo de arriba va al terminal (V) del multímetro y GND al (COM).](figures/18-timer-circuit.svg "El temporizador: R1 carga C1 y el pulsador S1, con R3, lo descarga")

```spice
* archivo: timer.cir
* La pila, R1 y el multímetro (10 MΩ) en paralelo con C1
V1 bat 0 9
R1 bat c 100k
Rm c 0 10meg
```

R1 carga el condensador desde la pila. El pulsador, con R3 en serie, lo descarga casi del todo mientras lo mantienes apretado: es el botón de «reiniciar». R3 limita la corriente de descarga a 9 V / 1 kΩ = 9 mA como mucho, que el pulsador aguanta sin problema, y descarga el condensador con τ = 1 kΩ · 100 µF = 0,1 s: medio segundo apretado basta.

Antes de nada, mide la tensión de la pila en vacío y anótala: es tu V_pila. Mide también R1 fuera del circuito, y C1 si tu multímetro mide capacidades. Monta el circuito, conecta el multímetro a C1 y aprieta el pulsador: deberías leer menos de 0,1 V. No es exactamente cero porque, con el pulsador apretado, R1 y R3 forman un divisor (capítulo 8): 9 V · 1 kΩ / 101 kΩ ≈ 0,09 V.

<details class="ej" markdown="1">
<summary>Pista: si al conectar la pila el multímetro marca negativo</summary>

Tienes las puntas al revés (la roja en masa), o, peor, el electrolítico al revés. Comprueba la franja del condensador antes de seguir: si está al revés, desconecta la pila enseguida. A 9 V y con 100 kΩ en serie la corriente es pequeña y no debería haberle pasado nada, pero un electrolítico polarizado al revés deja pasar una corriente de fuga grande y se degrada.
</details>

## Etapa 2: la curva de carga

Empieza a grabar, aprieta el pulsador un segundo y **suéltalo**: ese es el instante cero. Deja que la tensión suba durante un minuto. Luego, en el vídeo, apunta la tensión a los 5, 10, 20, 30 y 60 s y compárala con la tabla.

Lo que esperas no es la curva «de libro» `9·(1 - e^(-t/10 s))`. El multímetro, con sus 10 MΩ, está conectado en paralelo con C1 todo el rato, y forma con R1 un divisor. Por el teorema de Thévenin (capítulo 10), el condensador ve una pila de

```text
V_th = 9 V · 10 MΩ / (100 kΩ + 10 MΩ) = 8,911 V
R_th = 100 kΩ ∥ 10 MΩ = 99,0 kΩ      =>   τ = R_th · C = 9,90 s
```

Así que la curva sube hacia 8,91 V, no hacia 9 V, con τ = 9,90 s en vez de 10 s. Es una diferencia del 1 %, más pequeña que la tolerancia del condensador, pero explica por qué nunca verás los 9 V. Si tu multímetro tiene otra resistencia de entrada, rehaz la cuenta con la suya.

<details class="ej" markdown="1">
<summary>Pista: cómo comprobar τ con tus propios datos</summary>

Si la curva es una exponencial, `V_final - V(t)` decae como `e^(-t/τ)`. Con dos lecturas, por ejemplo a 5 s y a 20 s, `τ = 15 s / ln((V_f - V₅)/(V_f - V₂₀))`, usando como V_f la tensión a los 60 s (aún le falta un poquito, pero el error es pequeño). Si te sale un τ de 8 s con R1 midiendo 100 kΩ, tu condensador tiene unos 80 µF: dentro del −20 %.
</details>

## Etapa 3: el temporizador y la descarga

Un **temporizador RC** es exactamente esto: esperar a que la tensión del condensador cruce un umbral. El clásico NE555 compara la tensión del condensador con dos tercios de la alimentación, y en su modo de un solo disparo el tiempo es 1,1·RC, que es `ln 3 ≈ 1,0986` redondeado (hoja de datos del NE555 de Texas Instruments): justo el tiempo que tarda una exponencial en llegar a 2/3 de su valor final.

Haz lo mismo con el cronómetro: suelta el pulsador y para el cronómetro cuando el multímetro pase de **6 V** (dos tercios de 9 V). La tabla dice 11,0 s: un poco más que 1,1·τ, porque con el multímetro la tensión final es 8,91 V y 6 V es algo más de dos tercios de ella. Repite tres veces: verás que la parte más incierta de tu medida es tu reflejo con el cronómetro, unas décimas de segundo.

Después, la **descarga**: con C1 cargado (espera un minuto tras soltar), desconecta el extremo de R1 que va a +9 V y llévalo a **masa**. Ahora C1 se descarga a través de R1 (y del multímetro, en paralelo). Mide cuánto tarda en caer a la mitad de la tensión de partida: τ·ln 2 = 9,90 s · 0,693 ≈ 6,9 s, sea cual sea la tensión de partida.

<details class="ej" markdown="1">
<summary>Pista: por qué la mitad no depende de la tensión inicial</summary>

En la descarga, `V(t) = V₀·e^(-t/τ)`. Para que `V = V₀/2` hace falta `e^(-t/τ) = 1/2`, es decir, `t = τ·ln 2`. V₀ se cancela: es la misma propiedad que la vida media de un isótopo radiactivo. Por eso medir el tiempo hasta la mitad es una forma cómoda de medir τ sin preocuparte de la tensión exacta de la pila.
</details>

## Etapa 4: el antirrebote, a cámara lenta y de verdad

Un pulsador no cierra limpio. Sus contactos metálicos chocan y rebotan, y durante unos milisegundos el circuito se abre y se cierra varias veces. Jack Ganssle midió el rebote de casi veinte interruptores y pulsadores distintos (*A Guide to Debouncing*): de media duraba 1,6 ms, y el peor, 6,2 ms. Tú no lo notas, pero un microcontrolador, que lee un pin millones de veces por segundo, ve cinco pulsaciones donde tú hiciste una: el contador de tu proyecto salta de 1 a 6. El libro previsto *Electrónica digital y microcontroladores* lo resolverá también por software; aquí lo resuelves con un RC.

![Esquema del antirrebote de la mesa: una pila de 4,5 V pone a +4,5 V un extremo de R4 de 10 kΩ, cuyo otro extremo es el nodo a. Del nodo a, el pulsador S1 baja a GND, y R2 lleva a la salida. De la salida, el condensador C baja a GND. La salida va al terminal (V) del multímetro y GND al (COM).](figures/18-debounce-bench.svg "El antirrebote: al apretar S1, el nodo a va a masa y C se descarga a través de R2")

Con el pulsador suelto, C se carga a través de R4 y R2 hasta casi 4,5 V: la salida es un «1». Al apretar, el nodo `a` va a masa y C se descarga a través de R2. Un rebote abre el contacto unas décimas de milisegundo: C apenas se recarga en ese tiempo, y la salida sigue bajando de forma suave. El RC convierte una ráfaga de flancos en **una sola** rampa.

**A cámara lenta**: monta R2 = 100 kΩ y C = 100 µF (τ de unos 10 s al apretar), con tres pilas AA. Mide la salida en reposo (4,45 V), dale **un toque** de un segundo al pulsador y mira cuánto baja (a unos 4,02 V: sigue siendo claramente un «1»). Luego mantenlo apretado y cronometra cuánto tarda en bajar de 2,25 V, la mitad de la alimentación (6,8 s). Acabas de ver un filtro que **ignora las pulsaciones cortas**: con los valores reales hace lo mismo con rebotes de milisegundos.

**De verdad**: cambia a R2 = 10 kΩ y C = 1 µF. Ahora τ al apretar es 10 ms, y la salida tarda unos 7 ms en cruzar la mitad. El multímetro solo verá 4,5 V y 0 V; el rebote no se puede ver sin un osciloscopio o la tarjeta de sonido (capítulo 20). La simulación de la solución lo enseña con un pulsador que rebota tres veces: la entrada cruza la mitad de la alimentación varias veces, y la salida, solo una.

<details class="ej" markdown="1">
<summary>Pista: por qué el «1» de la cámara lenta no es 4,5 V</summary>

Con el pulsador suelto, la pila carga C a través de R4 + R2 = 110 kΩ, y el multímetro, con 10 MΩ, forma un divisor con ellas: 4,5 V · 10 MΩ / 10,11 MΩ ≈ 4,45 V. Con los valores reales (20 kΩ en total), la caída es diez veces menor. Es el mismo efecto de carga que en la etapa 2 y en los capítulos 5 y 8.
</details>

<details class="ej" markdown="1">
<summary>Pista: el umbral de un microcontrolador</summary>

Un pin de entrada no lee «1» o «0» exactamente en la mitad de la alimentación: tiene una zona de tensiones que garantiza como «0», otra como «1» y una zona prohibida entre ellas, que da su hoja de datos (libro 2). Aquí la mitad es solo una referencia razonable. Una rampa lenta que pasa despacio por esa zona puede leerse varias veces seguidas con el ruido; por eso los antirrebotes con RC suelen ir seguidos de una entrada con **histéresis** (un disparador de Schmitt), que tiene dos umbrales distintos para subir y para bajar.
</details>

## Avería

Dos lectores han montado el temporizador y escriben preocupados:

- **Avería A**: «La curva no llega nunca a 9 V. Mi pila da 9,3 V en vacío, pero el condensador se queda en 8,1 V aunque espere cinco minutos. He cambiado el multímetro por otro de 10 MΩ y pasa lo mismo.»
- **Avería B**: «Para la descarga he desconectado R1 de la pila y la he dejado suelta. El condensador no se descarga: tras un minuto ha bajado de 8,9 V a 8,4 V. ¿Está estropeado?»

<details class="ej" markdown="1">
<summary>Diagnóstico de la avería A</summary>

Con 9,3 V y 10 MΩ, la tensión final debería ser 9,3 · 0,990 ≈ 9,2 V. Quedarse en 8,1 V significa que hay **otra resistencia en paralelo con C1** que forma un divisor con R1. Si el multímetro es inocente (ha cambiado de aparato y no cambia nada), el sospechoso es el propio condensador: la **corriente de fuga** del dieléctrico. Si la tratas como una resistencia, el cálculo de la solución dice que 8,1 V con 9 V de pila equivalen a 1 MΩ en paralelo, unos 8 µA de fuga. La hoja de datos de la serie UVR de Nichicon garantiza como mucho `0,01·C·V` µA (C en µF, V la tensión nominal) o 3 µA, lo que sea mayor, medida tras dos minutos con la tensión nominal: para 100 µF y 16 V, hasta 16 µA. Un condensador correcto suele fugar bastante menos, pero uno viejo, que ha estado años guardado o que se calentó, puede acercarse a ese límite o pasarlo. Que la hoja de datos especifique la fuga «tras dos minutos» ya te dice que al principio es mayor.

Cómo confirmarlo: cambia C1 por otro y repite. O desconecta la pila con C1 cargado y mide cuánto tarda en descargarse solo con el multímetro: con 10 MΩ, τ = 1000 s, y en un minuto debería perder un 6 %; si pierde mucho más, la fuga es del condensador. Con este diagnóstico has aprendido algo que importa en los temporizadores: con resistencias grandes, la fuga del electrolítico es otra resistencia del circuito.
</details>

<details class="ej" markdown="1">
<summary>Diagnóstico de la avería B</summary>

No está estropeado: le **falta la resistencia de descarga**. Con R1 suelta, el único camino para la carga del condensador es el multímetro (10 MΩ) más la fuga del propio condensador. La constante de tiempo con solo el multímetro es 10 MΩ · 100 µF = 1000 s: en 60 s, la tensión baja a `8,9 · e^(-60/1000) ≈ 8,4 V`, justo lo que ve. El extremo libre de R1 tiene que ir a **masa**, no quedarse al aire: un cable suelto no es «0 V», es un circuito abierto, y por un circuito abierto no pasa corriente. Con R1 a masa, τ = 9,9 s, y la mitad se alcanza en 6,9 s.

La lección sirve para reparar: un condensador grande puede quedarse cargado mucho tiempo si no tiene un camino de descarga. En los aparatos con condensadores de alta tensión (fuentes conectadas a la red, que no son de este libro) eso es peligroso, y por eso llevan resistencias de descarga.
</details>

## Para ir más allá

- Haz un **registro automático**: si tu multímetro tiene salida de datos, o grabando el vídeo, apunta una lectura por segundo, y ajusta τ con todos los puntos en Python (la recta de `ln(V_f - V)` frente a `t`, por mínimos cuadrados con `statistics.linear_regression`).
- Cambia R1 por **220 kΩ** y predice antes τ, la tensión final con el multímetro y el tiempo hasta 6 V. Con resistencias cada vez más grandes, el multímetro y la fuga pesan cada vez más: ¿a partir de qué R1 el error del multímetro supera el 5 %?
- Con osciloscopio o la tarjeta de sonido (capítulo 20, con su divisor de protección), mira el nodo `a` del antirrebote al apretar el pulsador: verás los rebotes. Luego mira la salida.

## Solución

<details class="ej" markdown="1">
<summary>Ver los cálculos, las simulaciones y por qué sale cada valor</summary>

**Etapas 1 a 3: la carga y la descarga.** El circuito visto desde C1 es un Thévenin de la pila con R1 y el multímetro. Con el pulsador apretado, R3 queda en paralelo con el multímetro y forma un divisor con R1, que da la tensión de partida:

```python
import math

VB, R1, C1, RM, R_RESET = 9.0, 100e3, 100e-6, 10e6, 1e3


def paralelo(a, b):
    return a * b / (a + b)


def thevenin(vb, r, rm):
    """La pila con R1, vista desde el condensador con el multímetro conectado."""
    return vb * rm / (r + rm), paralelo(r, rm)


vth, rth = thevenin(VB, R1, RM)
tau = rth * C1
v0 = VB * paralelo(R_RESET, RM) / (R1 + paralelo(R_RESET, RM))   # pulsador apretado
print(round(vth, 3), round(rth), round(tau, 2), round(v0, 3))  # => 8.911 99010 9.9 0.089


def carga(t, tau, v0=v0, vfin=vth):
    return vfin + (v0 - vfin) * math.exp(-t / tau)


def instante(v, tau, v0=v0, vfin=vth):
    return tau * math.log((vfin - v0) / (vfin - v))


taus = [rth * C1 * c * r for c in (0.8, 1.2) for r in (0.95, 1.05)]   # C ±20 %, R ±5 %
for t in (5, 10, 20, 30, 60):
    rango = [carga(t, x) for x in taus]
    print(t, round(carga(t, tau), 2), round(min(rango), 2), round(max(rango), 2))
rango = [instante(6, x) for x in taus]
print(round(instante(6, tau), 2), round(min(rango), 1), round(max(rango), 1))  # => 10.98 8.3 13.8
```

```text
5 3.59 3.0 4.37
10 5.7 4.95 6.58
20 7.74 7.14 8.29
30 8.48 8.11 8.75
60 8.89 8.84 8.91
```

La descarga, el antirrebote a cámara lenta y la avería, con las mismas funciones:

```python
tau_descarga = [x * math.log(2) for x in taus]
print(round(tau * math.log(2), 2), round(min(tau_descarga), 1), round(max(tau_descarga), 1))  # => 6.86 5.2 8.6

# Antirrebote lento: 4,5 V, R4 = 10k, R2 = 100k, C = 100 µF, multímetro en la salida
reposo = 4.5 * RM / (10e3 + 100e3 + RM)
tau_pulsado = paralelo(100e3, RM) * 100e-6
toque = reposo * math.exp(-1 / tau_pulsado)
hasta_mitad = tau_pulsado * math.log(reposo / 2.25)
print(round(reposo, 2), round(tau_pulsado, 2), round(toque, 2), round(hasta_mitad, 2))  # => 4.45 9.9 4.02 6.75
taus_lento = [tau_pulsado * c * r for c in (0.8, 1.2) for r in (0.95, 1.05)]
print([round(reposo * math.exp(-1 / x), 2) for x in (min(taus_lento), max(taus_lento))])  # => [3.9, 4.11]
print([round(x * math.log(reposo / 2.25), 1) for x in (min(taus_lento), max(taus_lento))])  # => [5.1, 8.5]

# Antirrebote real: 10k y 1 µF al apretar; 20k y 1 µF al soltar
print(round(10e3 * 1e-6 * math.log(2) * 1e3, 2), round(20e3 * 1e-6 * math.log(2) * 1e3, 2))  # => 6.93 13.86

# Avería A: ¿qué resistencia de fuga deja el final en 8,1 V con 9 V de pila?
# 9·Rp/(R1 + Rp) = 8,1  =>  Rp = 8,1·R1/0,9, con Rp = fuga ∥ multímetro
rp = 8.1 * R1 / (9 - 8.1)
fuga = 1 / (1 / rp - 1 / RM)
print(round(fuga / 1e6, 2), round(8.1 / fuga * 1e6, 1))  # => 0.99 8.2
print(round(0.01 * 100 * 16, 1))  # => 16.0

# Avería B: solo el multímetro descarga el condensador
print(round(8.9 * math.exp(-60 / (RM * C1)), 2))  # => 8.38
```

La misma carga en ngspice, con el multímetro como una resistencia de 10 MΩ y la tensión inicial del pulsador apretado (`uic` arranca de esa condición inicial). El bloque usa el fichero `timer.cir` de la etapa 1, que ya tiene la pila, R1 y el multímetro:

```spice
Temporizador RC: carga con el multímetro conectado
.include timer.cir
C1 c 0 100u ic=0.0891
.tran 10m 60 uic
.control
run
meas tran v10 find v(c) at=10
meas tran t6 when v(c)=6 rise=1
meas tran v60 find v(c) at=60
print v10  $ => 5,70 V
print t6   $ => 10,98 s
print v60  $ => 8,89 V
.endc
.end
```

**Etapa 4: el pulsador que rebota.** Un interruptor controlado por tensión (`S1`, con 0,1 Ω cerrado y 100 MΩ abierto) hace de pulsador. Su tensión de control, una lista de puntos (`pwl`, tiempo y valor), lo cierra a 1 ms, lo abre a 1,2 ms, lo cierra a 1,5 ms, lo abre a 1,6 ms y lo cierra del todo a 2 ms: tres contactos en 1 ms, dentro de lo que midió Ganssle.

```spice
Antirrebote RC con un pulsador que rebota
V1 vcc 0 4.5
R4 vcc a 10k
S1 a 0 ctrl 0 pulsador
.model pulsador sw vt=0.5 vh=0.1 ron=0.1 roff=100meg
Vc ctrl 0 pwl(0 0 1m 0 1.001m 1 1.2m 1 1.201m 0 1.5m 0 1.501m 1 1.6m 1 1.601m 0 2m 0 2.001m 1)
R2 a out 10k
C1 out 0 1u
.tran 1u 20m
.control
run
meas tran ta2 when v(a)=2.25 rise=2
meas tran vmin min v(out) from=0 to=2.6m
meas tran tout when v(out)=2.25 fall=1
meas tran vdespues max v(out) from=10m to=20m
print ta2        $ => 1,6 ms
print vmin       $ => 4,12 V
print tout       $ => 8,64 ms
print vdespues   $ => 1,96 V
.endc
.end
```

Cómo leerlo: `ta2` es el **segundo** cruce hacia arriba de la mitad de la alimentación en el nodo `a`, a 1,6 ms: la entrada sin filtrar sube y baja varias veces, y un microcontrolador conectado ahí vería varias pulsaciones. En la salida, durante los rebotes, la tensión no baja de 4,12 V (`vmin`): los rebotes apenas la mueven. Cruza la mitad **una sola vez**, a 8,64 ms, y después no vuelve a subir (`vdespues`, el máximo de 10 a 20 ms, es 1,96 V). El precio es un retraso de unos 7 ms entre la pulsación y su lectura, imperceptible para una persona. La cuenta sin rebotes da 6,93 ms desde el cierre definitivo; aquí sale algo antes porque los contactos del rebote ya habían empezado a descargar C.

Por qué cada valor:

- **0,09 V con el pulsador apretado**: el divisor de R1 con R3 (y el multímetro en paralelo, que casi no cuenta).
- **8,91 V de final**: el divisor de R1 con el multímetro. El margen de la fila de 60 s es estrecho porque a los 60 s la carga ya ha terminado casi del todo con cualquier τ del rango; lo que lo mueve es la pila.
- **Los márgenes de los tiempos** (8,3–13,8 s) son tan anchos por el ±20 % del electrolítico: el componente menos preciso del montaje manda. Si quieres un temporizador preciso, usa un condensador de película (±5 % o mejor) y una resistencia de ±1 %.
- **La mitad en 6,9 s** no depende de la tensión de partida (pista de la etapa 3).
- **La cámara lenta** tiene el mismo comportamiento que el antirrebote real, con todos los tiempos multiplicados por 1000: τ pasa de 10 ms a 10 s.
</details>

## Resumen

- Un RC con τ de segundos se puede seguir con un multímetro y un vídeo del móvil, y comparar con la exponencial calculada y simulada.
- El multímetro forma parte del circuito: con 10 MΩ y R1 = 100 kΩ, la tensión final baja un 1 % y τ también. Con resistencias más grandes, el efecto crece.
- El ±20 % del electrolítico domina la incertidumbre de un temporizador RC; su **fuga** es otra resistencia en paralelo que puede impedir que llegue a la tensión final.
- Un temporizador es esperar a que el condensador cruce un umbral; el NE555 usa 2/3 de la alimentación, de ahí su 1,1·RC.
- Un pulsador **rebota** durante milisegundos; un RC convierte la ráfaga de flancos en una sola rampa, a cambio de un retraso de unos τ.
- Un condensador sin camino de descarga se queda cargado: un cable suelto no es masa.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la constante de tiempo de la carga (9,90 s) es menor que R1·C1 (10 s) cuando conectas el multímetro, si el multímetro solo «añade» una resistencia?</summary>

Porque la añade **en paralelo** con el condensador, no en serie con R1. Visto desde el condensador, el resto del circuito es un equivalente de Thévenin (capítulo 10) cuya resistencia es R1 en paralelo con el multímetro, 99,0 kΩ, algo menor que R1. Una resistencia de Thévenin menor carga antes el condensador, pero hasta una tensión también menor (8,91 V): el multímetro «roba» parte de la corriente de R1. Las dos cosas pasan a la vez, y por eso la curva llega antes a su final, pero a un final más bajo.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña un temporizador que llegue a 6 V unos 30 s después de soltar el pulsador, con la misma pila de 9 V y C1 = 100 µF. ¿Qué R1 de la serie E12 eliges, y cuánto pesa el multímetro?</summary>

Sin multímetro, para llegar a 2/3 de la tensión final hace falta `t = RC·ln 3`, así que `R = 30 s / (100 µF · 1,0986) ≈ 273 kΩ`. En la serie E12, los vecinos son 270 kΩ y 330 kΩ: 270 kΩ da `270 kΩ · 100 µF · 1,0986 ≈ 29,7 s`. Con el multímetro de 10 MΩ: `V_th = 9 · 10/10,27 = 8,76 V` y `R_th = 270 kΩ ∥ 10 MΩ ≈ 263 kΩ`, τ = 26,3 s, y el tiempo hasta 6 V es `26,3 · ln(8,76/(8,76 − 6)) ≈ 30,3 s` (con la condición inicial en 0 V). Ahora el multímetro desplaza la tensión final un 2,7 %, casi el triple que con 100 kΩ. Y con el ±20 % del condensador, tu temporizador durará entre unos 24 y 36 s: si necesitas precisión, mide C1 y ajusta R1.
</details>

<details class="ej" markdown="1">
<summary>3. Un amigo tiene un mando con un pulsador que, desde hace un tiempo, a veces cuenta dos pulsaciones en vez de una. El circuito tiene un antirrebote RC de 10 kΩ y 100 nF. ¿Qué puede pasar y qué mirarías?</summary>

Con 10 kΩ y 100 nF, τ = 1 ms: suficiente para los rebotes de un pulsador nuevo (de media, 1,6 ms en las medidas de Ganssle, y el antirrebote necesita aguantar un tiempo comparable). Pero los contactos se desgastan y se ensucian con el uso, y un pulsador viejo puede rebotar durante más tiempo: el RC ya no basta. Sospechosos, en orden: el pulsador (prueba a cambiarlo, es lo más barato y lo más probable), el condensador (si es un cerámico de alta capacidad en poco tamaño, pierde capacidad con la tensión y el tiempo, capítulo 13; si se ha soltado una soldadura, el RC no existe) y la falta de histéresis en la entrada. Para verlo, el osciloscopio en el nodo del pulsador (capítulo 20) enseña cuánto dura el rebote; si dura más que unos τ, sube C a 1 µF o pide al programa que espere unos milisegundos tras el primer flanco (libro 2).
</details>
