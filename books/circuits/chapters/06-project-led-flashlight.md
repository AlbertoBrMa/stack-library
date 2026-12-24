# Proyecto de mesa: una linterna con LED

Es hora de construir algo que haga algo: una linterna. Una pila, un LED, una resistencia y un pulsador o un cable que hace de interruptor. Parece trivial, pero es el circuito que más veces montarás en tu vida (el LED de estado de un Arduino, de un router, de un cargador) y es el primero en el que vas a **diseñar**: partir de una hoja de datos, calcular un valor, elegirlo entre los que existen de verdad, comprobar que nada se calienta más de la cuenta y predecir lo que vas a medir antes de medirlo.

Repasa la ley de Ohm, las series E12 y el código de colores (capítulo 3), la potencia y la energía en Wh y mAh (capítulo 4) y el multímetro y la placa de prototipos (capítulo 5). Del LED solo necesitas, por ahora, una idea: es un componente que **solo conduce en un sentido** y que, cuando conduce, mantiene entre sus patas una tensión **casi fija**, la que dice su hoja de datos. Por qué ocurre eso (la unión PN, la curva exponencial) lo explica el capítulo 25; aquí lo usarás como una pieza con un dato.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA y con papel: cada etapa tiene pistas plegadas que explican el porqué sin darte el número. Calcula primero, apunta lo que esperas medir y solo entonces monta y mide; si no coincide, la diferencia es lo más interesante del proyecto. **Seguridad**: solo pilas (una de 9 V o dos AA). Nunca conectes un LED directamente a la pila sin resistencia, nunca unas los bornes de la pila entre sí y, cuando midas corriente, el multímetro va **en serie** (capítulo 5).

## Qué vas a construir

![Esquema de la linterna: el positivo de una pila de 9 V va a la resistencia R (a calcular); de ella sale el punto A, que llega al ánodo del LED. El triángulo del LED apunta hacia la derecha, hacia el cátodo, y del cátodo un cable baja y vuelve al negativo de la pila, que es la masa.](figures/06-led-flashlight.svg "La linterna: pila de 9 V, resistencia R y LED, del ánodo al cátodo y de vuelta a masa")

El triángulo del LED apunta en el sentido en que deja pasar la corriente convencional: del **ánodo** (`A`, la pata que va hacia el positivo) al **cátodo**. La resistencia está ahí para fijar la corriente: el LED no la limita por sí mismo, como verás en la avería.

El LED de referencia es el **Kingbright WP7113ID**, un LED rojo de 5 mm muy corriente. Su hoja de datos (revisión V.14A, 2026) da:

```text
Tensión directa VF a IF = 10 mA:  típica 1,9 V, máxima 2,3 V
Corriente directa continua máx.:  30 mA
Potencia disipada máx.:           75 mW
Tensión inversa máx.:             5 V
```

Si tu LED es otro, busca los mismos cuatro datos en su hoja y rehaz los números: el método es idéntico. Diseñaremos para **10 mA**, el punto al que la hoja da la tensión directa, con margen de sobra hasta los 30 mA máximos: un LED de indicador luce de sobra a esa corriente.

## Lo que necesitas

- **Pila de 9 V** alcalina con su broche (la referencia es la Energizer 522). Alternativa: dos pilas AA en un portapilas, con la etapa 2 rehecha para 3 V.
- **LED rojo de 5 mm** (WP7113ID o equivalente) y, para la etapa 5, otro igual.
- **Resistencias** de 1/4 W al 5 %: el valor que calcularás (spoiler en la tabla de abajo) y, para comparar, el siguiente valor E12; dos iguales para la etapa 5.
- Placa de prototipos, cables y, si quieres, un pulsador de dos patas para la placa.
- **Multímetro** con escala de 20 mA (o autorrango en mA) y prueba de diodo.

## Las medidas esperadas

Con la pila a **9,00 V** en carga y el diseño de la etapa 2 (resistencia de 680 Ω). Todos los valores salen de los cálculos y la simulación de la solución; los márgenes cubren la tensión directa del LED entre 1,8 y 2,3 V (la hoja da 1,9 V típica, 2,3 V máxima, con ±0,1 V de error de medida) y la tolerancia del 5 % de la resistencia. Si tu pila marca otra tensión, recalcula con las fórmulas de la solución.

| Medida | Esperado | Margen razonable |
|---|---|---|
| Resistencia suelta | 680 Ω | 646–714 Ω |
| Tensión en el LED | 1,9 V | 1,8–2,3 V |
| Tensión en la resistencia | 7,1 V | 6,7–7,2 V |
| Corriente (escala de 20 mA, *shunt* de 10 Ω) | 10,3 mA | 9,3–11,0 mA |
| Potencia en la resistencia | 74 mW | 63–80 mW |
| Potencia en el LED | 20 mW | 17–22 mW |
| Rendimiento (potencia en el LED / total) | 21 % | 20–26 % |
| Autonomía estimada con la Energizer 522 | unas 57 h a plena luz | del orden de días |
| Dos LED, cada uno con su 680 Ω: corriente total | 21 mA | 19–22 mA |

## Etapa 1: conocer el LED

Antes de montar nada, identifica las patas y comprueba que el LED funciona, con el multímetro en **prueba de diodo**. Por convenio, la **pata larga** es el ánodo y el borde del encapsulado tiene un **lado plano** junto al cátodo, pero patas cortadas y fabricantes despistados existen: la prueba de diodo es la que manda.

Pon la punta roja en una pata y la negra en la otra. En un sentido el multímetro mostrará una tensión de algo menos de 2 V (y, con muchos multímetros, el LED brillará débilmente); en el otro, `OL`. Cuando ves la tensión, la punta roja está en el **ánodo**.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la prueba de diodo da menos tensión que la hoja de datos?</summary>

La prueba de diodo hace pasar una corriente pequeña, normalmente de alrededor de un miliamperio (míralo en el manual de tu multímetro), mucho menos que los 10 mA de la hoja. Con menos corriente, la tensión directa de un LED baja un poco: «casi fija» no es «fija». El capítulo 25 explica por qué la relación es exponencial: hace falta multiplicar la corriente muchas veces para que la tensión suba unas décimas.
</details>

## Etapa 2: calcular la resistencia

Con el LED conduciendo, sus patas están a VF ≈ 1,9 V. La pila da 9 V. Por la ley de las tensiones (que formalizarás en el capítulo 7), las tensiones del recorrido cerrado tienen que cuadrar: lo que no cae en el LED cae en la resistencia. Y como la corriente es la misma en todo el recorrido, ya puedes despejar R con la ley de Ohm.

1. Calcula la resistencia ideal para 10 mA.
2. Ese valor no existe en las tiendas. Busca los dos valores **E12** más cercanos (capítulo 3) y calcula la corriente con cada uno. Elige.
3. Calcula la potencia en la resistencia y comprueba que cabe con margen en 1/4 W; haz lo mismo con el LED y sus 75 mW.

<details class="ej" markdown="1">
<summary>Pista: ¿redondeo hacia arriba o hacia abajo?</summary>

Hacia abajo, la corriente sale algo por encima de los 10 mA; hacia arriba, algo por debajo. Las dos opciones son válidas, porque tienes margen de sobra hasta los 30 mA máximos. Lo que importa es comprobar el peor caso: con la resistencia al −5 % y el LED con la tensión directa más baja, ¿sigues lejos del máximo? En diseño se elige el valor normalizado y **después** se recalcula todo con él, no con el ideal.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿y con dos pilas AA?</summary>

Haz la misma cuenta con 3 V. La resistencia sale mucho más pequeña, y ahí está la trampa: la tensión que «sobra» para la resistencia es solo algo más de 1 V, así que una variación de unas décimas en VF (entre un LED y otro, o con la temperatura) o en la pila (una AA gastada baja de 1,5 a 1,2 V o menos) cambia la corriente en proporción mucho mayor que con 9 V. Calcula la corriente con VF = 1,8 V y con 2,3 V en los dos casos y compara. Es la razón por la que se dice que una resistencia en serie es una mala fuente de corriente cuando le queda poca tensión.
</details>

## Etapa 3: montar y medir

Monta en la placa siguiendo el esquema: positivo de la pila al raíl `+`, negativo al raíl `-`, la resistencia del raíl `+` a una tira libre, el ánodo del LED en esa misma tira y el cátodo en otra tira unida al raíl `-` con un cable. Si tienes pulsador, intercálalo entre la pila y la resistencia: es tu interruptor.

Luego mide, en este orden, y anota cada valor junto al esperado de la tabla:

1. La pila en carga (con el LED encendido), entre los raíles.
2. La tensión en el LED (roja en el ánodo, negra en el cátodo) y en la resistencia.
3. La corriente: punta roja a `mA`, escala de 20 mA, y el multímetro en lugar del cable que une el cátodo con el raíl `-`. Al terminar, la punta vuelve a `VΩ`.
4. Comprueba que tensión en el LED + tensión en la resistencia = tensión de la pila (con el amperímetro quitado).

<details class="ej" markdown="1">
<summary>Pista: la corriente medida sale un poco más baja que la calculada</summary>

Recuerda el capítulo 5: el amperímetro en la escala de 20 mA mete su *shunt* (10 Ω en el diseño clásico) en serie con tus 680 Ω. Es un 1,5 % más de resistencia, y por eso la tabla espera 10,3 mA y no 10,4. Para saber la corriente sin el instrumento, divide la tensión medida en la resistencia entre su valor medido: no necesitas abrir el circuito.
</details>

## Etapa 4: potencia, rendimiento y autonomía

Con tus medidas, calcula:

1. La potencia en la resistencia y en el LED (P = V·I con la tensión de cada uno y la misma corriente) y la que entrega la pila.
2. El **rendimiento**: qué fracción de la potencia de la pila llega al LED. Lo demás se convierte en calor en la resistencia (efecto Joule, capítulo 4).
3. La **autonomía**: la hoja de producto de la Energizer 522 (formulario 522GL1019) da, en una gráfica, su capacidad en descarga continua hasta 4,8 V a varias corrientes; a 10 mA se lee algo más de 600 mAh. Divide entre tu corriente.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el rendimiento es tan bajo y cómo se mejoraría?</summary>

El rendimiento es simplemente VF / V_pila, porque la corriente es la misma en los dos componentes: P_LED / P_total = (VF·I) / (V·I). Con 9 V y 1,9 V, casi cuatro quintas partes de la energía calientan la resistencia. Con dos AA el rendimiento sube mucho (1,9 / 3), pero pierdes la estabilidad de la etapa 2. Las linternas de verdad usan un **convertidor conmutado** que fija la corriente sin quemar la diferencia en una resistencia; los verás en el libro previsto *Electrónica de potencia*.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿es exacta la autonomía?</summary>

No. La corriente no se mantiene en 10 mA: a medida que la pila se descarga, su tensión baja y, con ella, la tensión que le queda a la resistencia. Cuando la pila llega a los 4,8 V del final de la gráfica, la corriente ha caído a menos de la mitad y el LED luce mucho menos. La cuenta «capacidad / corriente» da un orden de magnitud para el tramo de luz plena; después, la linterna sigue luciendo cada vez menos durante bastante tiempo.
</details>

## Etapa 5: varios LED en paralelo

Quieres más luz y añades un segundo LED. La tentación es ponerlo **en paralelo** con el primero y compartir la resistencia, recalculada para el doble de corriente. Hazlo bien: **cada LED con su propia resistencia**, cada rama entre el raíl `+` y el raíl `-`. Mide la corriente total y la de cada rama.

![Esquema de dos LED en paralelo: desde el terminal + salen dos ramas iguales, cada una con una resistencia de 680 Ω seguida de un LED con el triángulo hacia la derecha; las dos ramas se juntan al otro lado y van a masa.](figures/06-parallel-leds.svg "Dos LED en paralelo, cada uno con su propia resistencia de 680 Ω")

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no compartir una sola resistencia?</summary>

En paralelo, los dos LED tienen **la misma tensión** entre sus patas. Pero dos LED del mismo modelo no tienen la misma tensión directa: la hoja admite variaciones de décimas de voltio. Como la corriente de un LED crece de forma exponencial con la tensión, el que tenga la VF más baja se lleva la mayor parte de la corriente, se calienta más, su VF baja aún más (el coeficiente de temperatura de la hoja es negativo, −1,9 mV/°C) y acapara todavía más. La simulación de la solución lo cuantifica con dos LED cuya VF difiere 0,1 V. Con una resistencia por rama, cada una fija su propia corriente y la diferencia de VF apenas importa.
</details>

## Avería

Tres linternas montadas por otras personas, tres síntomas. Diagnostica cada una con las medidas que se dan antes de desplegar la solución.

### Linterna A: no luce nada

Pila a 9,2 V. Tensión en la resistencia: 0,00 V. Tensión en el LED: 9,2 V. Corriente: 0,00 mA.

<details class="ej" markdown="1">
<summary>Diagnóstico de la linterna A</summary>

Corriente cero y **toda** la tensión de la pila en el LED: el LED no conduce, pero el circuito no está abierto en otro sitio (la tensión llega a sus dos patas). Un LED que bloquea con la pila conectada está **al revés**. Cuando un componente bloquea, no pasa corriente, en la resistencia no cae nada y toda la tensión aparece en él. Compruébalo con la prueba de diodo y dale la vuelta.

Detalle importante: la hoja de datos da una **tensión inversa máxima de 5 V**, y aquí el LED soporta 9,2 V al revés. La resistencia limita la corriente inversa, así que lo más probable es que sobreviva a un rato así, pero está fuera de lo que garantiza el fabricante: no lo dejes montado al revés, y si en adelante luce menos que su pareja, sustitúyelo.
</details>

### Linterna B: lució un instante muy fuerte y se apagó para siempre

Quien la montó «se ahorró la resistencia» y conectó el LED directamente a la pila de 9 V. Ahora, con la resistencia puesta, el LED no luce, la prueba de diodo da `OL` en los dos sentidos y la corriente es cero.

<details class="ej" markdown="1">
<summary>Diagnóstico de la linterna B</summary>

`OL` en los dos sentidos: el LED está **abierto** por dentro, quemado. ¿Por qué? Sin resistencia, la única forma de que la tensión cuadre es que el LED tenga 9 V entre sus patas, y la corriente de un LED crece de forma **exponencial** con la tensión: con el modelo aproximado de la solución, cada décima de voltio por encima de 1,9 V multiplica la corriente por casi siete. Lo único que limita la corriente es la resistencia interna de la pila y la del propio LED: cientos de miliamperios, muy por encima de los 30 mA máximos, y la unión se destruye por calor en un instante. El LED no se puede reparar; cámbialo y monta la resistencia. Por eso la resistencia es obligatoria y no un adorno.
</details>

### Linterna C: luce muy poco

Pila a 4,6 V en carga (7 V en vacío, sin el LED). Tensión en el LED: 1,85 V. Corriente: 4,0 mA.

<details class="ej" markdown="1">
<summary>Diagnóstico de la linterna C</summary>

El circuito está bien: la corriente cuadra con la ley de Ohm, (4,6 − 1,85) V / 680 Ω ≈ 4,0 mA. El problema es la **pila**: está gastada, y su tensión cae mucho en cuanto le pides corriente (de 7 V en vacío a 4,6 V con solo 4 mA), señal de una resistencia interna alta (capítulo 10). Ya está por debajo de los 4,8 V a los que el fabricante da por terminada la descarga. Lección de reparación: **mide las pilas en carga**, no en vacío; una pila gastada «tiene tensión» sin nada conectado y se hunde al usarla.
</details>

## Para ir más allá

- **Otros colores**: un LED verde, azul o blanco tiene una VF mayor (cerca de 3 V en los azules y blancos; búscala en su hoja). Rehaz el cálculo. ¿Funciona un LED blanco con dos AA?
- **LED en serie**: con 9 V puedes poner dos o tres LED rojos en serie con una sola resistencia, porque la corriente es la misma en todos. Calcula la resistencia y el rendimiento, que mejora porque hay más tensión útil y menos desperdiciada.
- **Interruptor con memoria**: el pulsador solo enciende mientras lo aprietas. En el libro previsto *Electrónica digital y microcontroladores*, un pin de un microcontrolador hará de interruptor, y verás por qué un pin puede encender este LED pero no un motor.
- **Medir la curva**: con varias resistencias (10 kΩ, 4,7 kΩ, 2,2 kΩ, 1 kΩ, 680 Ω), anota VF e I en cada caso. Es la curva I–V del LED, que el capítulo 25 explica.

## Solución

<details class="ej" markdown="1">
<summary>Cálculos, simulación y por qué cada valor</summary>

**Etapa 2.** La resistencia ideal y los valores E12 más cercanos (IEC 60063):

```python
import math

VF_TIP, VF_MIN, VF_MAX = 1.9, 1.8, 2.3  # WP7113ID a 10 mA
V_PILA = 9.0
I_OBJETIVO = 0.010
E12 = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2]

def e12_cercanos(r):
    decada = 10 ** math.floor(math.log10(r))
    valores = [v * decada for v in E12] + [10 * decada]
    abajo = max(v for v in valores if v <= r)
    arriba = min(v for v in valores if v >= r)
    return round(abajo), round(arriba)

def corriente(r, v=V_PILA, vf=VF_TIP):
    return (v - vf) / r

r_ideal = (V_PILA - VF_TIP) / I_OBJETIVO
print(round(r_ideal))  # => 710
print(e12_cercanos(r_ideal))  # => (680, 820)
print(round(corriente(680) * 1000, 2))  # => 10.44
print(round(corriente(820) * 1000, 2))  # => 8.66
```

Las dos sirven; elegimos 680 Ω (10,4 mA). El peor caso por arriba (resistencia al −5 %, VF mínima) y por abajo, y la corriente que marcará el amperímetro con su *shunt* de 10 Ω:

```python
R = 680
SHUNT = 10
i_max = corriente(R * 0.95, vf=VF_MIN)
i_min = corriente(R * 1.05, vf=VF_MAX)
print(round(i_min * 1000, 2), round(i_max * 1000, 2))  # => 9.38 11.15
print(round(corriente(R + SHUNT) * 1000, 1))  # => 10.3
amp_min = corriente(R * 1.05 + SHUNT, vf=VF_MAX)
amp_max = corriente(R * 0.95 + SHUNT, vf=VF_MIN)
print(round(amp_min * 1000, 2), round(amp_max * 1000, 2))  # => 9.25 10.98
```

Incluso en el peor caso, 11,2 mA quedan muy lejos de los 30 mA máximos.

**Potencias** (con el valor típico y los extremos):

```python
I = corriente(R)
p_r = (V_PILA - VF_TIP) * I
p_led = VF_TIP * I
p_total = V_PILA * I
print(round(p_r * 1000, 1), round(p_led * 1000, 1), round(p_total * 1000, 1))  # => 74.1 19.8 94.0
print(round((V_PILA - VF_MAX) * i_min * 1000), round((V_PILA - VF_MIN) * i_max * 1000))  # => 63 80
print(round(VF_MIN * i_min * 1000), round(VF_MAX * i_min * 1000))  # => 17 22
```

74 mW en una resistencia de 250 mW: un factor de más de tres, el margen habitual (capítulo 4). El LED disipa unos 20 mW de sus 75 mW máximos. Para el margen del LED, la tabla toma la corriente más baja con la VF mínima (17 mW) y con la máxima (22 mW); la VF alta y la corriente alta no pueden darse a la vez, porque una VF alta deja menos tensión a la resistencia.

**Rendimiento y autonomía**:

```python
print(round(VF_TIP / V_PILA * 100, 1))  # => 21.1
print(round(VF_MIN / V_PILA * 100), round(VF_MAX / V_PILA * 100))  # => 20 26
capacidad_mah = 600  # gráfica de la Energizer 522: descarga continua a 10 mA hasta 4,8 V
print(round(capacidad_mah / (I * 1000)))  # => 57
print(round(corriente(R, v=4.8) * 1000, 1))  # => 4.3
```

Unas 57 horas de luz casi plena. Al final de la gráfica (4,8 V) la corriente ya ha bajado a 4,3 mA, y la pila sigue dando algo de luz más allá; el número es un orden de magnitud, no una promesa.

**La comparación con dos AA** (la pista de la etapa 2): con 3 V y el E12 de 120 Ω, la corriente varía casi al doble entre los extremos de VF, frente a menos de un 20 % con 9 V:

```python
r_aa = 120
print(round(corriente(r_aa, v=3.0, vf=VF_MAX) * 1000, 1), round(corriente(r_aa, v=3.0, vf=VF_MIN) * 1000, 1))  # => 5.8 10.0
print(round(corriente(R, vf=VF_MAX) * 1000, 1), round(corriente(R, vf=VF_MIN) * 1000, 1))  # => 9.9 10.6
```

**Por qué muere un LED sin resistencia** (linterna B), con el modelo aproximado de diodo que usa la simulación, I = I_S·e^(V/(n·V_T)), sin su resistencia interna:

```python
IS, N = 1.8e-18, 2
VT = 0.025865  # tensión térmica a 27 °C, en voltios
def i_led(v):
    return IS * math.exp(v / (N * VT))

print(round(i_led(1.9) * 1000, 1))  # => 16.1
print(round(i_led(2.0) / i_led(1.9), 1))  # => 6.9
print(round(i_led(2.2) * 1000))  # => 5311
```

Solo la parte exponencial ya da 16 mA a 1,9 V (el modelo completo, con su resistencia interna de 2 Ω, da 10 mA a esa tensión en sus patas), y cada décima más multiplica la corriente por 6,9: a 2,2 V serían más de 5 A. En la realidad no llega a tanto porque la resistencia interna de la pila y la del LED lo frenan, pero se queda muy por encima de los 30 mA. Este modelo es una aproximación pensada para que su VF sea de unos 1,9 V a 10 mA como la del WP7113ID, no el modelo del fabricante; el capítulo 25 lo explica.

**La simulación** del circuito con el modelo aproximado del LED y, en un segundo nodo, con el amperímetro de 20 mA en serie:

```spice
Linterna: pila de 9 V, 680 ohm y LED rojo (modelo aproximado)
.model LEDROJO D(IS=1.8e-18 N=2 RS=2)
V1 1 0 9
R1 1 2 680
D1 2 0 LEDROJO
V2 11 0 9
Rshunt 11 12 10
R2 12 13 680
D2 13 0 LEDROJO
.control
op
print v(2)  $ => 1.9 V
print v(1)-v(2)  $ => 7.1 V
print -i(V1)  $ => 10.44 mA
print -i(V2)  $ => 10.3 mA
.endc
.end
```

La simulación confirma el cálculo «a mano» con VF fija: el modelo exponencial apenas mueve la tensión del LED al cambiar la corriente en un 1,5 %, y por eso la aproximación de tensión casi fija funciona tan bien aquí.

**Etapa 5.** Dos LED cuya VF difiere 0,1 V (un modelo con 1,9 V a 10 mA y otro con 1,8 V, dentro de lo que admite la hoja), primero compartiendo una resistencia de 330 Ω (el E12 cercano a la mitad de 680) y luego cada uno con su 680 Ω. Las fuentes de 0 V hacen de amperímetros:

```spice
Dos LED en paralelo con una sola resistencia
.model LEDA D(IS=1.8e-18 N=2 RS=2)
.model LEDB D(IS=1.25e-17 N=2 RS=2)
V1 1 0 9
R1 1 2 330
VA 2 3 0
DA 3 0 LEDA
VB 2 4 0
DB 4 0 LEDB
.control
op
print i(VA)  $ => 4.21 mA
print i(VB)  $ => 17.49 mA
.endc
.end
```

```spice
Dos LED en paralelo, cada uno con su resistencia
.model LEDA D(IS=1.8e-18 N=2 RS=2)
.model LEDB D(IS=1.25e-17 N=2 RS=2)
V1 1 0 9
R1 1 2 680
VA 2 3 0
DA 3 0 LEDA
R2 1 4 680
VB 4 5 0
DB 5 0 LEDB
.control
op
print i(VA)  $ => 10.44 mA
print i(VB)  $ => 10.59 mA
print -i(V1)  $ => 21.03 mA
.endc
.end
```

Compartiendo resistencia, un LED se lleva 17,5 mA y el otro 4,2 mA: uno brilla y el otro apenas, y el primero se calienta y acapara aún más. Con una resistencia por rama, 10,4 y 10,6 mA: casi iguales, porque cada resistencia «absorbe» la diferencia de VF (0,1 V sobre 7 V es poco más de un 1 %). La corriente total, 21 mA, entra en el margen de la tabla, que sale de doblar los extremos de una rama (de 2 × 9,4 a 2 × 11,1 mA) redondeados.

Detalles que merece la pena mirar:

- El diseño se hace con el dato **típico** y se comprueba con los **extremos**. Ninguna pieza real coincide con el típico, y lo que debe funcionar es el peor caso.
- La resistencia hace dos cosas: fija la corriente y convierte la variación de VF (o de la pila) en una variación pequeña de corriente. Cuanta más tensión le queda, mejor hace lo segundo y peor el rendimiento: un compromiso que verás una y otra vez.
- Que la tensión inversa máxima sea de 5 V significa que un LED al revés con 9 V está fuera de especificación. Leer los máximos absolutos de una hoja de datos no es opcional.
</details>
