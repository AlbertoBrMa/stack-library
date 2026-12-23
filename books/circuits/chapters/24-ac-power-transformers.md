# Potencia en alterna y transformadores

En continua, la potencia era P = V·I (capítulo 4). En alterna, tensión y corriente cambian a cada instante y, con condensadores o bobinas, ni siquiera suben y bajan a la vez: un motor puede pedir 5 A a 230 V y consumir bastante menos de 1.150 W. Para entenderlo hacen falta tres potencias (activa, reactiva y aparente) y el **factor de potencia**.

La segunda mitad va del aparato que hace posible la red: el **transformador**. Verás por qué la red transporta la energía a cientos de miles de voltios, qué es la trifásica y cómo te protegen el transformador, el diferencial y el magnetotérmico. Todo lo que toca la red de 230 V es **teoría y simulación**: la práctica se queda en la salida de baja tensión de un adaptador cerrado.

!!! nota "Seguridad: la red de 230 V no es para practicar"
    No abras aparatos conectados a la red, no midas en enchufes ni en cuadros eléctricos y no desmontes adaptadores ni fuentes. Según el INSST (NTP 400, que recoge la norma IEC 60479-1), una corriente alterna de 50 Hz se empieza a percibir hacia 0,5 mA y a partir de unos 10 mA puede impedir soltar lo que agarras; la red puede hacer pasar por el cuerpo muchísimo más. Trabajar en la red es del libro previsto *Electrónica de potencia*, con sus precauciones; aquí, solo cálculo y simulación.

## Potencia instantánea

En cada instante, p(t) = v(t)·i(t). Con una resistencia, tensión y corriente van en fase y el producto es siempre positivo: la potencia **late** al doble de la frecuencia (100 veces por segundo con 50 Hz), sin volver nunca a la fuente. Lo que importa para el calor o la factura es su **media**: el área bajo la curva en un periodo dividida por el periodo, sumando rebanadas finas como en el capítulo 14.

```python
import math, cmath

f = 50
w = 2 * math.pi * f
T = 1 / f
N = 10_000

def media(funcion):
    """Media de una función del tiempo a lo largo de un periodo."""
    return sum(funcion(k * T / N) for k in range(N)) / N

Vm, R = 10, 10                     # 10 V de pico sobre 10 Ω
p = media(lambda t: (Vm * math.cos(w * t)) ** 2 / R)
print(round(p, 6))  # => 5.0
```

5 W, que es Vm²/(2R): justo lo que daría una continua de Vm/√2 ≈ 7,07 V. Es la definición del valor eficaz del capítulo 19, vista desde la potencia: **con valores eficaces, P = V·I vuelve a funcionar en una resistencia**.

## Potencia activa: cuando tensión y corriente se desfasan

Ahora pon una carga con bobina, como un motor: la corriente va retrasada un ángulo φ respecto a la tensión (capítulo 22). Durante una parte de cada ciclo, v e i tienen signos opuestos y p(t) es **negativa**: la carga devuelve a la red energía que había guardado en su campo magnético. La media es menor que el producto de los eficaces.

```python
Im = 1
fi = math.radians(60)              # corriente retrasada 60°
p = media(lambda t: Vm * math.cos(w * t) * Im * math.cos(w * t - fi))
print(round(p, 6))  # => 2.5
print(round(Vm * Im / 2 * math.cos(fi), 6))  # => 2.5
```

La media es (Vm·Im/2)·cos φ, o con eficaces:

**P = V·I·cos φ**

Es la **potencia activa**, en vatios (W): la que se convierte de verdad en calor, luz o trabajo mecánico, y la que mide el contador. Con φ = 0 (resistencia) es V·I; con φ = ±90° (condensador o bobina ideales) es **cero**: la energía va y vuelve cada medio ciclo sin quedarse.

## Reactiva, aparente y el triángulo de potencias

Lo que va y vuelve también tiene nombre. Con fasores **eficaces** (el módulo es el valor eficaz, no el pico: el convenio que anunciaba el capítulo 21, y el habitual en potencia) se define la **potencia compleja**:

**S = V·I\***

donde I\* es el **conjugado** de I (la misma flecha reflejada: a − jb en lugar de a + jb, el mismo módulo y el ángulo cambiado de signo). Conjugar sirve para que el ángulo de S sea la diferencia de fases entre tensión y corriente, φ. Sus partes:

- la parte real es la **potencia activa** P = V·I·cos φ, en vatios (W);
- la parte imaginaria es la **potencia reactiva** Q = V·I·sin φ, en voltamperios reactivos (var): la amplitud del vaivén de energía con los campos de bobinas y condensadores (positiva en bobinas, negativa en condensadores);
- el módulo es la **potencia aparente** |S| = V·I, en voltamperios (VA): lo que tienen que aguantar los cables y el transformador, porque la corriente circula entera aunque parte de la energía vuelva.

Las tres forman un triángulo rectángulo: |S|² = P² + Q². Un ejemplo con una carga de 30 + j40 Ω (una resistencia con mucha bobina) a 230 V eficaces:

```python
V = 230                            # fasor eficaz de referencia, 230∠0°
Z = 30 + 40j
I = V / Z
S = V * I.conjugate()
print(round(abs(I), 2))  # => 4.6
print(round(S.real, 1), round(S.imag, 1), round(abs(S), 1))  # => 634.8 846.4 1058.0
print(round(S.real / abs(S), 2))  # => 0.6
```

Circulan 4,6 A, la aparente es 1.058 VA, pero solo 634,8 W se aprovechan; 846,4 var van y vienen.

## El factor de potencia

El cociente P/|S| es el **factor de potencia** (FP). Con tensión y corriente senoidales vale cos φ: 0,6 en el ejemplo. Dice qué fracción de la corriente que circula hace trabajo útil.

¿Por qué le importa a la compañía eléctrica? Porque sus cables, transformadores y generadores se calientan con la corriente total, no con la parte útil (el efecto Joule del capítulo 4 depende de I²). Una carga con FP 0,6 obliga a mover un 67 % más de corriente que una con FP 1 para la misma potencia útil. Por eso a los consumidores grandes (industria con muchos motores) se les penaliza un FP bajo, y por eso existe la **corrección del factor de potencia**: un condensador en paralelo con la carga inductiva aporta reactiva negativa que cancela la de la bobina, y la red solo tiene que suministrar la activa.

```python
C = S.imag / (w * V ** 2)          # condensador que aporta -846,4 var a 50 Hz
I_total = V / Z + V * (1j * w * C)
print(f"{C * 1e6:.1f} µF")  # => 50.9 µF
print(round(abs(I_total), 2))  # => 2.76
```

Con unos 51 µF en paralelo, la corriente de la red baja de 4,6 A a 2,76 A, y la carga sigue recibiendo lo mismo. (Es un cálculo: un condensador conectado a la red guarda carga peligrosa aun desenchufado, y su montaje es de un instalador.)

Una **fuente de PC** tiene otro problema: su entrada es un rectificador con condensador (capítulo 25), que pide corriente en picos estrechos cerca del máximo de la tensión. Sin desfase, el FP cae igual, porque esos picos tienen mucha corriente eficaz para poca potencia. Las fuentes actuales llevan una etapa de **PFC** (*power factor correction*) que obliga a la corriente a seguir la forma senoidal de la tensión (libro previsto *Electrónica de potencia*).

## Energía y la factura

La compañía cuenta la energía (capítulo 4) en **kilovatios hora**: 1 kWh es 1.000 W durante una hora, 3,6 millones de julios, y el contador mide la energía **activa**. Una estufa de 2 kW encendida tres horas consume 6 kWh; en euros, multiplícalo por el precio del kWh de tu factura, que añade además un término fijo por la potencia contratada.

## El transformador ideal

Un **transformador** son dos bobinas enrolladas sobre el mismo núcleo de hierro. Una corriente alterna en el **primario** crea un campo magnético alterno (capítulo 15); el núcleo lo conduce casi entero a través del **secundario**, y por la ley de Faraday ese campo variable induce una tensión en cada espira del secundario. Como el flujo es el mismo para todas las espiras de los dos devanados, cada espira tiene la misma tensión, y las tensiones son proporcionales al número de espiras:

V₂/V₁ = N₂/N₁

Si el secundario tiene menos espiras, la tensión baja: un adaptador de 230 V a 12 V tiene unas 19 veces menos espiras en el secundario. Y como un transformador ideal no pierde energía, la potencia que sale es la que entra, V₁·I₁ = V₂·I₂: **las corrientes van al revés**, la corriente del primario es 19 veces menor que la del secundario.

Además, una carga Z en el secundario se ve desde el primario multiplicada por (N₁/N₂)²: así se **adaptan impedancias** (el transformador de salida de un amplificador de válvulas hace que un altavoz de 8 Ω parezca miles de ohmios).

```python
n = 230 / 12                       # relación de espiras N1/N2
I2 = 0.5                           # 500 mA en el secundario
print(round(n, 2), round(I2 / n * 1000, 1))  # => 19.17 26.1
print(round(8 * n ** 2))  # => 2939
```

El transformador **solo funciona en alterna**: en continua el campo no cambia y no induce nada, y el primario sería casi un cortocircuito.

## El transformador real

Un transformador de verdad se aleja del ideal en cuatro cosas:

- **Pérdidas en el cobre.** Los devanados tienen resistencia, así que la tensión **baja al cargarlo**, como la pila del capítulo 10.
- **Corriente de vacío.** Sin carga, el primario es una bobina enorme conectada a la red y deja pasar una pequeña **corriente magnetizante**.
- **Pérdidas en el hierro.** El campo alterno remagnetiza el núcleo cien veces por segundo (**histéresis**) e induce corrientes dentro del hierro (**corrientes de Foucault**); por eso el núcleo es de chapas finas aisladas, no un bloque.
- **Flujo de dispersión.** Parte del campo no pasa por el secundario.

El **zumbido** viene de que las chapas cambian un poquito de tamaño al magnetizarse (**magnetostricción**) y se atraen entre sí, dos veces por ciclo: vibran a 100 Hz con la red de 50 Hz. Con las chapas flojas, zumba más.

Este modelo de un adaptador de 12 V AC y 500 mA tiene valores inventados pero plausibles: 612 Ω de hilo en el primario, 2,4 Ω en el secundario y una inductancia magnetizante de 36,6 H. Dos inductancias con acoplamiento `K` casi perfecto son el transformador en ngspice; la relación de espiras es la raíz del cociente de inductancias. Hay dos copias, una con la carga nominal de 24 Ω y otra en vacío, y `meas tran … rms` calcula el valor eficaz en los últimos ciclos. Es una simulación de la red: no es una práctica.

```spice
Adaptador de alterna: modelo con carga y en vacio
V1 p 0 sin(0 325.27 50)
Rp p a 612
L1 a 0 36.6
L2 s 0 0.1435
K1 L1 L2 0.999
Rs s o 2.4
Rc o 0 24
V2 p2 0 sin(0 325.27 50)
Rp2 p2 a2 612
L3 a2 0 36.6
L4 s2 0 0.1435
K2 L3 L4 0.999
Rs2 s2 o2 2.4
Rv o2 0 1meg
.control
tran 50u 400m
meas tran vcarga rms v(o) from=300m to=400m
meas tran vvacio rms v(o2) from=300m to=400m
meas tran ivacio rms i(V2) from=300m to=400m
print vcarga  $ => 11,98 V
print vvacio  $ => 14,37 V
print ivacio  $ => 19,97 mA
.endc
.end
```

Con su carga nominal da 12 V; **en vacío, 14,4 V**: es normal, porque sin corriente no hay caída en los devanados. Y aun sin carga, por el primario circulan unos 20 mA eficaces: la corriente magnetizante.

## Por qué la red transporta en alta tensión

Una central produce la energía lejos de donde se consume, y los cables tienen resistencia. Para transportar una potencia P a una tensión U hace falta una corriente I = P/U, y la línea pierde I²·R. Con un ejemplo redondo de 100 MW por una línea de 5 Ω (simplificado a una sola fase):

```python
def perdidas(P, U, R_linea=5):
    I = P / U
    return round(I), round(I ** 2 * R_linea / P, 5)   # corriente y fracción perdida

print(perdidas(100e6, 230))  # => (434783, 9451.79584)
print(perdidas(100e6, 400e3))  # => (250, 0.00313)
```

A 230 V es absurdo: harían falta 435.000 A y la línea «perdería» miles de veces la potencia transportada (en realidad, la tensión se hundiría en el cable y no llegaría nada). A 400 kV basta con 250 A y se pierden 312,5 kW, un 0,3 %. Multiplicar la tensión por 1.739 divide las pérdidas por 1.739² ≈ 3 millones. Por eso la red de transporte española trabaja a 400 kV y 220 kV, y los transformadores de las subestaciones van bajando la tensión hasta los 230/400 V de las casas. Y esa es la razón histórica por la que la red es de **alterna**: el transformador solo funciona con ella, y durante décadas fue la única forma práctica de cambiar de tensión (hoy también hay líneas de continua en alta tensión, con convertidores electrónicos).

## La trifásica

La red no es un par de cables, sino **tres fases**: tres senoides de la misma amplitud desfasadas 120° entre sí, más un neutro. Con fasores se ve su primera virtud:

```python
Va = cmath.rect(230, 0)
Vb = cmath.rect(230, math.radians(-120))
Vc = cmath.rect(230, math.radians(120))
print(round(abs(Va + Vb + Vc), 9))  # => 0.0
print(round(abs(Va - Vb), 1))  # => 398.4
```

- **Las tres suman cero.** Con tres cargas iguales, las corrientes también suman cero y el neutro no lleva nada: tres circuitos con cuatro cables (o tres) en lugar de seis.
- **Entre dos fases hay √3 veces más tensión**: 230·√3 ≈ 398 V, los «400 V» de la trifásica (por eso se escribe 230/400 V).
- **La potencia total es constante.** En monofásica la potencia late a 100 Hz; con tres fases equilibradas los latidos se compensan y la suma no varía, lo que hace que los motores trifásicos giren suaves. Las tres fases desfasadas crean además un campo magnético giratorio que hace girar un motor sin escobillas (libro previsto *Electrónica de potencia*).

```python
def p_trifasica(t, R=23):
    return sum((230 * math.sqrt(2) * math.cos(w * t + a)) ** 2 / R
               for a in (0, -2 * math.pi / 3, 2 * math.pi / 3))

valores = [p_trifasica(k * T / 100) for k in range(100)]
print(round(min(valores), 3), round(max(valores), 3))  # => 6900.0 6900.0
```

En casa llega normalmente una sola fase y el neutro (230 V); la trifásica llega a edificios, talleres y algunas viviendas grandes.

## Seguridad: transformador, diferencial y magnetotérmico

- **El aislamiento galvánico del transformador.** Entre primario y secundario no hay conexión eléctrica, solo el campo magnético. El neutro de la red está unido a tierra en la instalación de la compañía, así que tocar la fase y el suelo cierra un circuito a través de tu cuerpo. El secundario de un transformador de aislamiento, en cambio, no tiene ninguna referencia a tierra: tocar uno solo de sus bornes no cierra ningún circuito. Por eso los adaptadores de pared, que llevan dentro un transformador (de hierro o de alta frecuencia, en los conmutados), te dan una salida segura de baja tensión. Esa protección depende de que el aislamiento esté intacto: un adaptador con la carcasa rota o quemado no se usa.
- **El interruptor diferencial.** Compara la corriente que sale por la fase con la que vuelve por el neutro. Si no son iguales, la diferencia se está escapando por otro camino, quizá una persona, y corta. En España, el Reglamento Electrotécnico para Baja Tensión (ITC-BT-25) exige en las viviendas diferenciales de 30 mA de sensibilidad como máximo. Protege a las **personas** frente a fugas a tierra, pero no ve una corriente que entre por una mano desde la fase y salga por la otra hacia el neutro: para él es un consumo normal.
- **El magnetotérmico** (interruptor automático). Corta cuando la corriente supera la que aguanta el cable de ese circuito: por calentamiento lento (parte térmica, sobrecargas) o de golpe (parte magnética, cortocircuitos). Protege los **cables** de incendiarse; sus disparos son de amperios, miles de veces más de lo que hace falta para hacer daño a una persona.

Ni el diferencial ni el magnetotérmico hacen segura la red para trastear: te salvan en muchos accidentes, no en todos.

## En la mesa: un adaptador de alterna

Para esta práctica necesitas un **adaptador de pared de salida en alterna** (marcado «AC» o «~» en la salida, por ejemplo «12 V ~ 500 mA»), entero y cerrado. Son menos comunes que los de continua; los usan algunos timbres, módems antiguos o guirnaldas. Si no tienes uno, sigue la práctica con el modelo simulado de arriba.

Con el adaptador enchufado en una toma protegida por diferencial, trabaja **solo con su cable de salida**:

1. Multímetro en V~: mide la tensión de salida **en vacío**, V₀.
2. Conecta una resistencia de carga que el adaptador aguante y que no se queme: por ejemplo, 100 Ω de 3 W o más (con 14 V disiparía casi 2 W: se calentará; no la toques y móntala separada de la mesa). Mide la tensión con carga, V.
3. Si tu multímetro mide frecuencia (Hz), mide la salida: deberías ver unos 50 Hz, la de la red (capítulo 19).
4. Calcula la resistencia interna equivalente del adaptador con el método del capítulo 10: R_int = R·(V₀/V − 1).

Nunca conectes un condensador electrolítico directamente a la salida de alterna: lo polarizarías al revés en cada semiciclo (capítulo 13). Rectificar esa salida es del capítulo 25.

Lo que deberías ver: V₀ **por encima** de lo nominal. Cuánto, depende del adaptador. Con el modelo de este capítulo (que da 14,37 V en vacío y una resistencia interna equivalente de unos 4,8 Ω vista desde el secundario), la carga de 100 Ω dejaría unos 13,7 V:

```python
def tension_con_carga(v0, r_int, r_carga):
    return v0 * r_carga / (r_carga + r_int)

def r_interna(v0, v, r_carga):
    return r_carga * (v0 / v - 1)

v = tension_con_carga(14.37, 4.8, 100)
print(round(v, 2))  # => 13.71
print(round(r_interna(14.37, v, 100), 2))  # => 4.8
print(round(v ** 2 / 100, 2))  # => 1.88
```

Tu adaptador dará otros números, pero el patrón debe ser el mismo: en vacío, más que la nominal; con carga, baja hacia ella. A 50 Hz y con una onda casi senoidal, el multímetro mide bien aunque no sea *true RMS* (capítulo 19).

## Avería: el adaptador se calienta sin carga y da de más

Un adaptador de 12 V ~ está enchufado sin nada conectado y, al tocarlo, está templado. Mides 14,4 V en su salida en vacío. ¿Está estropeado?

<details class="ej" markdown="1">
<summary>Diagnóstico y solución</summary>

Probablemente no. Las dos cosas son normales en un adaptador de transformador:

- **Tensión de más en vacío.** El fabricante da la tensión nominal **a plena carga**. Sin corriente no hay caída en los devanados, y la salida sube, como en la simulación (14,37 V en vacío frente a 11,98 V con su carga). La prueba de que está bien es cargarlo: con una resistencia que pida su corriente nominal (12 V / 0,5 A = 24 Ω, de 10 W o más, que se calentará mucho), la tensión debe acercarse a los 12 V.
- **Calor sin carga.** La corriente magnetizante calienta el primario y el núcleo tiene pérdidas por histéresis y Foucault aunque no haya carga. En la Unión Europea, el Reglamento (UE) 2019/1782 limita desde abril de 2020 el consumo en vacío de las fuentes de alimentación externas de alterna a alterna a 0,21 W; un adaptador más antiguo puede consumir bastante más y notarse templado.

Lo que **no** es normal y obliga a desenchufarlo y desecharlo (sin abrirlo): que se caliente tanto que no puedas mantener la mano, olor a quemado, zumbido que cambia o crece, carcasa deformada, o una tensión en vacío muy por debajo de la nominal (espiras en cortocircuito). La lección de diagnóstico: antes de declarar un fallo, compara con lo que el componente debe hacer **en esas condiciones** (en vacío o con carga), no con el número de la etiqueta.
</details>

## Resumen

- En alterna, p(t) = v·i late a 2f. La **potencia activa** es su media: P = V·I·cos φ con valores eficaces; es la que hace trabajo y cobra el contador.
- Con fasores eficaces, **S = V·I\***: parte real, activa (W); parte imaginaria, **reactiva** (var), energía que va y viene; módulo, **aparente** (VA), lo que cargan cables y transformadores.
- El **factor de potencia** P/|S| (cos φ si todo es senoidal) mide qué parte de la corriente es útil; se corrige con condensadores o, en las fuentes de PC, con PFC.
- Un **transformador** ideal cumple V₂/V₁ = N₂/N₁, corrientes al revés y potencia conservada; refleja impedancias por (N₁/N₂)². Solo funciona en alterna.
- Uno real tiene pérdidas en el cobre (su tensión baja al cargarlo: en vacío da más que la nominal), corriente magnetizante y pérdidas en el hierro (se calienta sin carga), y zumba a 100 Hz por magnetostricción.
- La red transporta en alta tensión porque las pérdidas son I²R: subir la tensión ×1.739 las divide por unos 3 millones.
- Trifásica: tres fases a 120° que suman cero, 400 V entre fases, potencia constante.
- El transformador aísla, el diferencial (30 mA en viviendas) protege a las personas de fugas a tierra y el magnetotérmico protege los cables. Ninguno hace segura la red para trastear.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un aparato indica «230 V, 500 VA, FP 0,8». ¿Qué potencia activa consume, qué corriente pide y qué reactiva intercambia?</summary>

P = |S|·FP = 400 W; I = |S|/V ≈ 2,17 A; Q = √(|S|² − P²) = 300 var (el triángulo 3-4-5).

```python
S_ap, fp = 500, 0.8
print(S_ap * fp, round(S_ap / 230, 2), round(math.sqrt(S_ap ** 2 - (S_ap * fp) ** 2)))  # => 400.0 2.17 300
```

Para dimensionar el cable o el enchufe cuenta la corriente (2,17 A), no los 400 W: con 400 W y FP 1 serían solo 1,74 A.
</details>

<details class="ej" markdown="1">
<summary>2. Un transformador de 230 V a 9 V alimenta una resistencia de 18 Ω. Suponiéndolo ideal, ¿qué corriente circula por el secundario y por el primario, y qué resistencia «ve» la red?</summary>

Secundario: 9/18 = 0,5 A. Relación de espiras n = 230/9 ≈ 25,6, así que por el primario pasa 0,5/25,6 ≈ 19,6 mA, y la red ve 18·n² ≈ 11,8 kΩ.

```python
n2 = 230 / 9
print(round(9 / 18 / n2 * 1000, 1), round(18 * n2 ** 2))  # => 19.6 11756
print(round(230 * 9 / 18 / n2, 2), 9 * 9 / 18)  # => 4.5 4.5
```

La última línea comprueba que la potencia del primario (230 V × 19,6 mA) y la del secundario (4,5 W) coinciden, como debe ser en uno ideal. En uno real, el primario pediría algo más: las pérdidas y la corriente magnetizante.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un taller tiene motores que en conjunto consumen 20 kW con FP 0,7 a 400 V trifásicos. ¿Cuánta corriente de línea piden, y cuánta con FP 0,95?</summary>

En trifásica equilibrada, P = √3·U_línea·I·FP. Despejando:

```python
def corriente_trifasica(P, U, fp):
    return P / (math.sqrt(3) * U * fp)

print(round(corriente_trifasica(20e3, 400, 0.7), 1), round(corriente_trifasica(20e3, 400, 0.95), 1))  # => 41.2 30.4
```

41,2 A por fase con FP 0,7 y 30,4 A con 0,95. Las pérdidas en los cables van con I² y bajan casi a la mitad ((30,4/41,2)² ≈ 0,54). Por eso la industria instala baterías de condensadores (montadas por un instalador autorizado).
</details>
