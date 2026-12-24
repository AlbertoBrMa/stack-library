# Circuitos RL y RLC: oscilaciones

Con una resistencia y un condensador (capítulo 14) la tensión se acerca a su destino sin pasarse nunca. Con una resistencia y una bobina pasa lo mismo con la corriente. Pero junta un condensador y una bobina en el mismo circuito y aparece algo nuevo: el circuito se **pasa** de largo, vuelve, se vuelve a pasar y **oscila**. La energía va y viene entre el campo eléctrico del condensador y el campo magnético de la bobina, como un péndulo, hasta que la resistencia la gasta.

Esa oscilación está detrás del *ringing* de una señal digital con cables largos, de la sintonía de una radio y de los filtros del capítulo 23. Verás el RL, que es el RC con los papeles cambiados, y el RLC: su ecuación de segundo orden, qué significan sus raíces (con un primer contacto con los números complejos, que desarrolla el capítulo 21), los tres tipos de respuesta, su frecuencia y su amortiguamiento, comprobados en Python y con ngspice.

## El circuito RL

Una fuente V que se conecta a una resistencia R en serie con una bobina L. Justo al conectar, la corriente de la bobina no puede saltar (capítulo 15): vale cero y toda la tensión cae en la bobina. Mucho después, la corriente es constante, la bobina es un cable y la corriente vale V/R. Entre medias, la ley de Kirchhoff de las tensiones da:

```text
V = R·i + L · di/dt        →        (L/R) · di/dt = V/R − i
```

Es **la misma ecuación** que la del RC del capítulo 14 (RC·dv/dt = V − v), con la corriente en lugar de la tensión y L/R en lugar de RC. Así que la solución es la misma exponencial, sin repetir la separación de variables:

```text
i(t) = (V/R) · (1 − e^(−t/τ))        τ = L/R
```

Henrios entre ohmios dan segundos. Para la bobina del relé del capítulo 15 (supuesta de 100 mH, con 63 Ω y 4,5 V), τ = 100 mH / 63 Ω ≈ 1,6 ms: la corriente tarda unos milisegundos en establecerse, y esa es una de las razones de que un relé no conmute al instante.

```python
import math, cmath

L_RELE, R_RELE, V_RELE = 0.1, 63.0, 4.5
tau_rl = L_RELE / R_RELE
print(round(tau_rl * 1e3, 3), "ms")  # => 1.587 ms
print(round(0.632 * V_RELE / R_RELE * 1e3, 2), "mA")  # => 45.14 mA
```

La simulación mide cuándo la corriente llega al 63 % de su valor final:

```spice
RL de la bobina de un rele: 100 mH y 63 ohm con 4,5 V
V1 1 0 PULSE(0 4.5 0 1n 1n 1 2)
R1 1 2 63
L1 2 0 100m IC=0
.control
tran 1u 10m uic
meas tran t63 when i(L1)=45.15m rise=1
meas tran ifin find i(L1) at=10m
print t63  $ => 1,587 ms
print ifin  $ => 71,3 mA
.endc
.end
```

Todo lo del RC vale aquí: el 63 % en un τ, 5τ para terminar, la descarga exponencial (si la corriente tiene por dónde seguir, como el diodo del capítulo 15). Pero un τ largo con un RL exigiría una bobina enorme: por eso los temporizadores se hacen con condensadores.

## El RLC: una ecuación de segundo orden

Ahora las tres piezas en serie: fuente, resistencia, bobina y condensador. La salida es la tensión del condensador.

![Esquema del RLC serie: una fuente V con su positivo unido a la resistencia R, después a la bobina L y después al extremo de arriba del condensador C; el otro extremo de C vuelve al negativo de la fuente. Del extremo de arriba de C sale el terminal v (condensador) y del de abajo el terminal 0.](figures/16-rlc-circuit.svg "El RLC serie: fuente V, R, L y C, con la salida en el condensador")

Kirchhoff: V = R·i + L·di/dt + v. La corriente es la misma en las tres piezas y vale i = C·dv/dt. Sustituye, y aparece algo nuevo, la derivada de una derivada:

```text
L·C · d²v/dt² + R·C · dv/dt + v = V
```

La **segunda derivada** d²v/dt² es el ritmo de cambio del ritmo de cambio: si la primera es una velocidad, la segunda es una **aceleración**. La ecuación es de **segundo orden**, como la de una masa con un muelle y un amortiguador (la suspensión de un coche): la bobina hace de masa, el condensador de muelle y la resistencia de amortiguador. Con un amortiguador fuerte, la masa vuelve sin oscilar.

¿Cómo se pasa de largo? Cuando el condensador llega a V, la bobina tiene 0 V, pero la corriente **sigue circulando**: la bobina no la deja pararse de golpe. El condensador sigue cargándose por encima de V hasta que la tensión de más frena la corriente y la invierte. Y vuelta a empezar.

## La energía va y viene

Se ve mejor sin fuente: un condensador cargado a 1 V que se conecta en t = 0 a la bobina y a la resistencia. Con L = 10 mH, C = 1 µF y R = 20 Ω, la solución exacta (la deducirás en la sección siguiente) da la tensión y la corriente en cada instante, y con ellas la energía de cada campo, ½Cv² y ½Li²:

```python
L, C, R = 10e-3, 1e-6, 20.0
alfa = R / (2 * L)                    # rapidez con que se apaga
w0 = 1 / math.sqrt(L * C)             # pulsación natural
wd = math.sqrt(w0**2 - alfa**2)       # pulsación de la oscilación

def libre(t, v0=1.0):
    e = math.exp(-alfa * t)
    v = v0 * e * (math.cos(wd * t) + alfa / wd * math.sin(wd * t))
    i = v0 / (L * wd) * e * math.sin(wd * t)
    return v, i

periodo = 2 * math.pi / wd
for k in range(5):
    v, i = libre(k * periodo / 4)
    print(f"{k}/4 T  E_C={0.5 * C * v**2 * 1e6:.3f} uJ  E_L={0.5 * L * i**2 * 1e6:.3f} uJ")
```

```text
0/4 T  E_C=0.500 uJ  E_L=0.000 uJ
1/4 T  E_C=0.004 uJ  E_L=0.368 uJ
2/4 T  E_C=0.266 uJ  E_L=0.000 uJ
3/4 T  E_C=0.002 uJ  E_L=0.196 uJ
4/4 T  E_C=0.141 uJ  E_L=0.000 uJ
```

Un cuarto de periodo después, la energía está en la bobina (condensador a 0 V, corriente máxima); medio periodo después vuelve al condensador, **con la tensión invertida**. En cada ida y vuelta, la resistencia se queda una parte: de 0,5 µJ a 0,141 µJ en un periodo. Sin resistencia oscilaría para siempre, pero siempre la hay (el hilo de la bobina, como mínimo).

ngspice da el mismo primer mínimo, en medio periodo: la tensión invertida, −0,729 V (la raíz cuadrada del cociente de energías, 0,266/0,5):

```spice
RLC sin fuente: condensador cargado a 1 V
C1 1 0 1u IC=1
L1 1 2 10m IC=0
R1 2 0 20
.control
tran 0.2u 1m uic
meas tran vmin min v(1)
print vmin  $ => -0,729 V
.endc
.end
```

## Las raíces de la ecuación característica

¿De dónde sale esa solución? El truco para estas ecuaciones es probar con una exponencial, v = e^(st), porque su derivada es ella misma multiplicada por s (capítulo 14): la primera derivada es s·e^(st) y la segunda, s²·e^(st). Sin fuente (V = 0), al sustituir todo queda multiplicado por e^(st), que nunca es cero, y se puede tachar:

```text
L·C·s² + R·C·s + 1 = 0
```

Una ecuación de segundo grado en s, la **ecuación característica**, que se resuelve con la fórmula de toda la vida. Escrita con dos parámetros con significado físico, α = R/(2L) y ω0 = 1/√(LC):

```text
s = −α ± √(α² − ω0²)
```

Todo depende del signo dentro de la raíz:

- **α > ω0** (mucha resistencia): dos raíces reales y negativas. La solución es la suma de dos exponenciales que decaen: sin oscilación.
- **α = ω0**: una raíz doble. Es la frontera.
- **α < ω0** (poca resistencia): la raíz es de un **número negativo**.

Aquí entran los **números complejos**, que el capítulo 21 explica con calma. En dos párrafos: los ingenieros llaman *j* a un número que cumple j² = −1 (los matemáticos lo llaman *i*, pero en electrónica la *i* ya es la corriente), y así √(−9) = 3j. Las raíces son entonces s = −α ± jωd, con ωd = √(ω0² − α²). Python los trae de serie, con la `j` detrás del número:

```python
def raices(R, L=10e-3, C=1e-6):
    a, b, c = L * C, R * C, 1.0
    d = cmath.sqrt(b * b - 4 * a * c)
    return (-b + d) / (2 * a), (-b - d) / (2 * a)

s1, s2 = raices(20)
print(round(s1.real), round(s1.imag, 1))  # => -1000 9949.9
print([round(s.real) for s in raices(1000)])  # => [-1010, -98990]
```

¿Y qué significa una exponencial con exponente complejo? La **fórmula de Euler**, que también desarrolla el capítulo 21, dice que e^(jωt) = cos(ωt) + j·sen(ωt): un exponente imaginario no crece ni decae, **gira**, y su parte real es un coseno. Así que e^((−α + jωd)t) = e^(−αt)·(cos ωd·t + j·sen ωd·t): una oscilación de pulsación ωd **multiplicada por una exponencial que decae** con rapidez α. La parte real de la raíz dice cuánto se amortigua; la imaginaria, a qué ritmo oscila. Combinando las dos raíces con las condiciones iniciales sale la función `libre` de antes.

## Los tres casos

Se resume todo en un número, el **factor de amortiguamiento** ζ = α/ω0 (zeta), y en la resistencia que hace ζ = 1, la **crítica**, R = 2·√(L/C). Con L = 10 mH y C = 1 µF, la resistencia crítica es 200 Ω:

```python
print(round(2 * math.sqrt(L / C)), "ohm")  # => 200 ohm
for r in (20, 200, 1000):
    print(r, round(r / (2 * L) * math.sqrt(L * C), 2))
```

```text
20 0.1
200 1.0
1000 5.0
```

- **Subamortiguado** (ζ < 1): oscila al llegar y se va calmando. Rápido, pero se pasa.
- **Crítico** (ζ = 1): llega lo más rápido posible **sin pasarse**.
- **Sobreamortiguado** (ζ > 1): llega despacio, sin pasarse nunca.

Para la respuesta a un escalón de 1 V (el condensador empieza descargado), las soluciones exactas de cada caso, evaluadas a los 0,5 ms, y el pico del subamortiguado, que llega a medio periodo de la oscilación:

```python
t = 0.5e-3
v_crit = 1 - (1 + w0 * t) * math.exp(-w0 * t)
a_s = 1000 / (2 * L)
r1, r2 = -a_s + math.sqrt(a_s**2 - w0**2), -a_s - math.sqrt(a_s**2 - w0**2)
v_sobre = 1 + (r2 * math.exp(r1 * t) - r1 * math.exp(r2 * t)) / (r1 - r2)
print(round(v_crit, 4), round(v_sobre, 4))  # => 0.9596 0.3903
t_pico = math.pi / wd
v_pico = 1 - libre(t_pico)[0]          # escalón = 1 menos la respuesta libre
print(round(t_pico * 1e6, 1), "us", round(v_pico, 4), "V")  # => 315.7 us 1.7292 V
```

El subamortiguado sube a 1,73 V con un escalón de 1 V: se pasa un 73 %. El crítico, a los 0,5 ms, ya está al 96 %; el sobreamortiguado, al 39 %. La simulación de los tres circuitos con ngspice coincide:

```spice
Escalon de 1 V en tres RLC: 20, 200 y 1000 ohm
V1 1 0 PULSE(0 1 0 1n 1n 1 2)
Ra 1 2 20
La 2 3 10m IC=0
Ca 3 0 1u IC=0
Rc 1 4 200
Lc 4 5 10m IC=0
Cc 5 0 1u IC=0
Rs 1 6 1k
Ls 6 7 10m IC=0
Cs 7 0 1u IC=0
.control
tran 0.2u 2m uic
meas tran vpico max v(3) from=0 to=0.5m
meas tran t1 when v(3)=1 rise=1
meas tran t2 when v(3)=1 rise=2
meas tran vcrit find v(5) at=0.5m
meas tran maxcrit max v(5)
meas tran vsobre find v(7) at=0.5m
let td = t2 - t1
print vpico  $ => 1,7292 V
print td  $ => 631,5 us
print vcrit  $ => 0,9596 V
print maxcrit  $ => 1 V ±0,001
print vsobre  $ => 0,3903 V
.endc
.end
```

`td` es el tiempo entre dos cruces sucesivos de 1 V hacia arriba: el **periodo** de la oscilación, 2π/ωd = 631,5 µs.

## Frecuencia natural y amortiguamiento

Los dos números que describen un RLC tienen nombre:

- La **frecuencia natural** f0 = 1/(2π√(LC)): a la que oscilaría sin resistencia. Con 10 mH y 1 µF, 1592 Hz, un tono de audio.
- La **frecuencia de la oscilación amortiguada**, fd = f0·√(1 − ζ²), un poco menor: 1584 Hz con ζ = 0,1. Con poco amortiguamiento, casi no se distinguen.

El amortiguamiento se **mide** en la propia oscilación: cada pico es el anterior por e^(−α·Td), con Td el periodo. El capítulo 23 lo expresa con el **factor de calidad** Q, aproximadamente 1/(2ζ) para ζ pequeño: un Q alto oscila mucho tiempo y responde a una banda estrecha de frecuencias.

```python
f0 = w0 / (2 * math.pi)
print(round(f0), round(wd / (2 * math.pi)), "Hz")  # => 1592 1584 Hz
print(round(math.exp(-alfa * periodo), 3))  # => 0.532
```

Con R = 20 Ω, cada pico de la oscilación es el 53 % del anterior.

## Dónde aparece en la vida real

- **El *ringing* de una señal digital**: la inductancia de un cable y la capacidad de una entrada forman un RLC, y un flanco es un escalón. Es la avería de este capítulo.
- **El arranque de una fuente**: con bobinas y condensadores, la salida puede pasarse y oscilar al encender o ante un cambio brusco de carga (libro previsto *Electrónica de potencia*).
- **La sintonía**: una radio elige emisora con un LC cuya frecuencia natural coincide con la suya; la Wi-Fi usa filtros y antenas resonantes. Es la **resonancia** del capítulo 23.

## En la mesa

Para **ver** un RLC hace falta algo que dibuje la tensión frente al tiempo: un osciloscopio o la tarjeta de sonido del PC usada como osciloscopio, con un tono generado por ti, como explica el capítulo 20 (léelo antes; ahí están los límites de tensión de la tarjeta y cómo protegerla). Si no tienes ninguno de los dos, esta práctica queda **simulada**, y así lo indican los valores: nada de esto se ha medido.

Material: bobina de **10 mH**, condensador de **1 µF** (de película, para que no tenga polaridad ni pierda capacidad con la tensión) y una señal cuadrada de unos **100 Hz** de amplitud baja (el capítulo 20 explica cómo generarla en un WAV con Python). Mide con el multímetro la resistencia de tu bobina: el hilo de una bobina pequeña suma ohmios, y esa resistencia, más la de salida del generador, es la R del circuito. Con R total de 50 Ω y una cuadrada de 0 a 0,5 V:

```spice
RLC excitado con una cuadrada de 100 Hz, R total 50 ohm
V1 1 0 PULSE(0 0.5 1m 1u 1u 5m 10m)
R1 1 2 50
L1 2 3 10m IC=0
C1 3 0 1u IC=0
.control
tran 0.5u 6m uic
meas tran vpico max v(3) from=1m to=1.5m
meas tran t1 when v(3)=0.5 rise=1
meas tran t2 when v(3)=0.5 rise=2
let fd = 1/(t2 - t1)
print vpico  $ => 0,722 V
print fd  $ => 1541 Hz
.endc
.end
```

```python
def predecir(r_total, l=10e-3, c=1e-6, amplitud=0.5):
    a, w = r_total / (2 * l), 1 / math.sqrt(l * c)
    z, w_d = a / w, math.sqrt(w**2 - a**2)
    pico = amplitud * (1 + math.exp(-z * math.pi / math.sqrt(1 - z * z)))
    return round(z, 3), round(w_d / (2 * math.pi)), round(pico, 3), round(math.exp(-a * 2 * math.pi / w_d), 3)

print(predecir(50))  # => (0.25, 1541, 0.722, 0.197)
```

En cada flanco de la cuadrada deberías ver en el condensador una oscilación de unos **1,5 kHz** (unos 0,65 ms entre picos) que sube a 1,44 veces el escalón y se apaga en pocos ciclos, con cada pico al 20 % del anterior. Usa `predecir` con la R que hayas medido. Las diferencias esperables: la frecuencia va con 1/√(LC), así que un 10 % de tolerancia en L la mueve un 5 %; y el núcleo de la bobina tiene pérdidas que amortiguan más de lo que dice su resistencia en continua. Con la tarjeta de sonido, acoplada en alterna (capítulo 20), la cuadrada se verá centrada en cero, con las mismas oscilaciones.

## Avería

Un microcontrolador a 3,3 V manda una señal de reloj a un chip montado en otra placa de prototipos, a través de un par de cables sueltos de un metro. A veces el chip cuenta **dos flancos** donde solo hay uno, y en el osciloscopio la señal en la entrada del chip sube hasta **unos 6 V** y luego baja hasta **cerca de 1 V** antes de asentarse en 3,3 V.

<details class="ej" markdown="1">
<summary>¿Qué pasa y cómo se arregla?</summary>

Es *ringing*: los cables y la entrada del chip forman un RLC subamortiguado. Un modelo razonable: el lazo de un metro de cable tiene una inductancia del orden de 1 µH (la cifra exacta depende de la geometría: cables separados, más; trenzados con su masa, menos), la entrada del chip, unos 20 pF (míralo en su hoja de datos), y la salida del microcontrolador, del orden de 25 Ω.

```python
def zeta(r, l=1e-6, c=20e-12):
    return r / 2 * math.sqrt(c / l)

print(round(zeta(25), 3), round(1 / (2 * math.pi * math.sqrt(1e-6 * 20e-12)) / 1e6, 1), "MHz")  # => 0.056 35.6 MHz
print(round(2 * math.sqrt(1e-6 / 20e-12)), "ohm")  # => 447 ohm
```

ζ ≈ 0,06: muy subamortiguado, con una oscilación de unos 36 MHz. El primer pico casi duplica el escalón (unos 6 V, por encima del máximo que admite una entrada de 3,3 V), y el primer valle cae a 1 V, por debajo del umbral de un 1 lógico: el chip ve una bajada y otra subida, **un flanco de más**.

El arreglo es amortiguar: una resistencia en serie **junto a la salida** del microcontrolador, para que la R total se acerque a la crítica (447 Ω). Con 330 Ω en serie (355 Ω en total, ζ ≈ 0,8), la simulación da un pico de solo 3,35 V:

```spice
Reloj por un metro de cable, sin y con resistencia en serie
Vg g 0 PULSE(0 3.3 10n 2n 2n 200n 400n)
Rs1 g a 25
Lc1 a b 1u
Cin1 b 0 20p
Rs2 g c 355
Lc2 c d 1u
Cin2 d 0 20p
.control
tran 0.05n 300n
meas tran vmax1 max v(b) from=10n to=100n
meas tran vmin1 min v(b) from=30n to=200n
meas tran vmax2 max v(d) from=10n to=100n
print vmax1  $ => 6,04 V
print vmin1  $ => 1 V ±3 %
print vmax2  $ => 3,35 V
.endc
.end
```

El precio es un flanco más lento, sin importancia para un reloj de unos MHz. Además, acorta los cables y trenza la señal con su masa. El libro previsto *Diseño de placas* lo trata con líneas de transmisión, el modelo correcto para cables largos; el RLC es una primera aproximación que ya explica el síntoma.
</details>

## Resumen

- El **RL** cumple la misma ecuación que el RC, con la corriente en lugar de la tensión: **τ = L/R**.
- El **RLC** serie cumple **LC·v'' + RC·v' + v = V**, de segundo orden, como una masa con un muelle y un amortiguador.
- La energía **va y viene** entre el condensador y la bobina, y la resistencia se queda una parte en cada ciclo.
- Probando v = e^(st) sale la **ecuación característica**, con raíces **s = −α ± √(α² − ω0²)**, α = R/(2L), ω0 = 1/√(LC).
- Raíces complejas, −α ± jωd, significan una **oscilación que decae**: la parte real da el amortiguamiento y la imaginaria, la frecuencia (fórmula de Euler; capítulo 21).
- **ζ = α/ω0**: subamortiguado (< 1, se pasa), crítico (= 1, R = 2√(L/C)) y sobreamortiguado (> 1, lento).
- **f0 = 1/(2π√(LC))**; cada pico es el anterior por e^(−α·Td).
- El *ringing* de una señal digital por cables largos es un RLC subamortiguado; se cura con una **resistencia en serie** y cables cortos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Si un RLC sin resistencia oscilaría para siempre, ¿por qué un circuito LC real siempre acaba parándose? Di al menos dos causas.</summary>

Porque algo convierte la energía en otra cosa: la **resistencia del hilo** y la ESR del condensador (capítulo 13), en calor; el **núcleo** de la bobina, al magnetizarse y desmagnetizarse; y una parte se **radia** como onda electromagnética. Por eso un oscilador real necesita un amplificador que reponga la energía en cada ciclo (*Electrónica analógica*).
</details>

<details class="ej" markdown="1">
<summary>2. Con una bobina de 1 mH quieres un RLC con frecuencia natural de 5 kHz y amortiguamiento crítico. ¿Qué C y qué R necesitas?</summary>

De f0 = 1/(2π√(LC)) se despeja C = 1/((2πf0)²·L), y la resistencia crítica es R = 2·√(L/C):

```python
c = 1 / ((2 * math.pi * 5e3) ** 2 * 1e-3)
print(round(c * 1e6, 3), "uF", round(2 * math.sqrt(1e-3 / c), 1), "ohm")  # => 1.013 uF 62.8 ohm
```

Un condensador de 1 µF (f0 queda en unos 5,03 kHz) y unos 63 Ω en total, contando el hilo de la bobina. Con las tolerancias, quedará algo por encima o por debajo del crítico, y suele bastar: un ζ entre 0,7 y 1 llega rápido y casi sin pasarse.
</details>

<details class="ej" markdown="1">
<summary>3. Miras con el osciloscopio el flanco de una señal digital limpia y ves una oscilación de unos 100 MHz tras cada flanco. Al cambiar la pinza de masa larga de la sonda por un muelle de masa corto, la oscilación casi desaparece. ¿Qué estaba pasando?</summary>

El *ringing* estaba en la **medida**. El cable de la pinza de masa forma un lazo con inductancia, y la sonda tiene capacidad: un RLC con muy poca resistencia que cada flanco excita. El osciloscopio mostraba la oscilación de su propia sonda.

El muelle reduce el lazo y su inductancia, y la oscilación sube de frecuencia y se amortigua fuera de lo que ves. Antes de culpar al circuito, comprueba que la medida no fabrica el síntoma (capítulo 20).
</details>
