# Diagnóstico sobre papel

Una instalación que falla casi nunca dice qué le pasa. Dice «salta el diferencial cuando llueve», «se fundieron la nevera y el router a la vez», «el neutro del cuadro huele a quemado», «el automático de la cocina nunca salta, pero la placa calienta el enchufe». Entre el síntoma y la causa hay un razonamiento, y ese razonamiento se puede hacer **sobre papel** con lo aprendido en el libro: cada hipótesis predice unos números, y las medidas (que hace un profesional, como en el capítulo 25) dicen cuál encaja.

Este capítulo recorre cinco casos con ese método: un defecto de aislamiento que solo aparece con humedad, un neutro cortado en la red de baja tensión, un neutro que se calienta con las fases a media carga, una toma de tierra que mide bien pero no protege y, en la avería, un cable más fino de lo que pide su automático. Varios de los temas ya tuvieron su avería en capítulos anteriores (las fugas acumuladas en el 12, la tierra corroída en el 13, el empalme de neutro y protección en el 11, el neutro de los LED en el 21): aquí no se repiten, sino que se ven desde otro síntoma.

!!! nota "Sobre papel, de verdad"
    Ninguno de estos casos se diagnostica abriendo un cuadro con este libro en la mano. Los datos vienen dados, como vendrían en el parte de una empresa instaladora; tu trabajo es razonar qué hipótesis los explica y qué medida la confirmaría. Un neutro cortado, en particular, es una emergencia: se corta la alimentación y se llama a la distribuidora.

## El método

Los cinco casos siguen los mismos cuatro pasos:

1. **Leer el síntoma con precisión.** Cuándo pasa, cuándo no, qué cambia entre una cosa y otra. «Salta el diferencial» no es lo mismo que «salta el diferencial solo si llueve» ni que «salta el automático».
2. **Listar las hipótesis** y, para cada una, qué número tendría que salir. Si una hipótesis predice 300 mA y el diferencial salta con 20, no es esa.
3. **Calcular** con los datos de la instalación: la resistencia de un conductor, el reparto de una corriente, una suma de fasores.
4. **Decir qué medida discrimina**, aunque no la hagas tú: una prueba de aislamiento circuito a circuito, una pinza en el neutro, una tensión entre fase y neutro en dos puntos.

Lo que este método evita es el error más caro del oficio: cambiar piezas hasta que el síntoma desaparece. Un diferencial cambiado «porque estaba viejo» que deja de saltar puede haber dejado sin diagnosticar un defecto de aislamiento que sigue ahí.

## Caso 1: salta el diferencial cuando llueve

**Datos.** En la vivienda de referencia, el diferencial ID2 (C6 a C10) salta algunas noches de lluvia, nunca con tiempo seco. En la verificación del capítulo 25, el C8 (bomba de calor, unidad exterior) dio 0,32 MΩ de aislamiento con la máquina conectada, y la fuga permanente de ID2 con todo en marcha fue de unos 8 mA en un día seco. El diferencial dispara en la prueba a 21 mA.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Las fugas permanentes de los aparatos (capítulo 12) no dependen de la lluvia: los condensadores de filtro fugan igual con sol. Lo que depende de la humedad es el **aislamiento** de lo que está fuera: la caja de conexiones de la unidad exterior, un tubo que recoge agua, un prensaestopas mal apretado. ¿Cuánto tiene que bajar ese aislamiento para que el diferencial salte?

```python
U0 = 230.0
fuga_base_ma = 8.0


def aislamiento_que_dispara(umbral_ma, base_ma=fuga_base_ma):
    """Resistencia de aislamiento (Ω) con la que la fuga total llega al umbral del diferencial."""
    return U0 / ((umbral_ma - base_ma) / 1000)


print(round(aislamiento_que_dispara(21)), round(aislamiento_que_dispara(30)))  # => 17692 10455
print(round(U0 / 0.32e6 * 1000, 2))  # => 0.72
```

En seco, los 0,32 MΩ del C8 dejan pasar 0,72 mA: nada. Para que ID2 salte con su umbral real de 21 mA, el aislamiento tiene que caer a unos **18 kΩ**; para un diferencial que llegara a 30 mA, a unos 10 kΩ. Un aislamiento que pasa de cientos de kiloohmios a decenas cuando se moja es el comportamiento típico de una caja con agua: la película húmeda sobre los bornes es una resistencia que baja con la humedad.

Que el C8 ya diera solo 0,32 MΩ en seco (cumple el mínimo de 0,5 MΩ en el límite, si se tolera el receptor, como explicaba el capítulo 25) era el aviso. La medida que lo confirma es la de aislamiento del C8 con la máquina desconectada, en seco y después de una lluvia: si los cables dan cientos de megaohmios en los dos casos, el defecto está en la máquina; si el cable baja con la lluvia, está en la canalización. Lo que no se hace: cambiar el diferencial por otro «menos sensible», que dejaría el defecto conectado y la carcasa de la máquina expuesta.
</details>

## Caso 2: el neutro cortado en la red

**Datos.** Una noche de invierno, en una calle con casas alimentadas desde la misma línea subterránea de baja tensión de la red de referencia (capítulo 3), se rompe el neutro de la línea por la corrosión de un empalme, aguas arriba de las acometidas. Cada vivienda es monofásica y cuelga de una fase: en la de referencia, en la fase L1, solo están el frigorífico y algún aparato en reposo, unos 300 W; las casas de L2 consumen entre todas unos 4 kW (calefacción, cocinas) y las de L3, unos 2 kW. En la de referencia se funden a la vez el router, el cargador de un portátil y la fuente de la caldera; los vecinos de L2 dicen que «las luces van muy flojas».

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Sin neutro, las tres cargas monofásicas quedan en estrella con el centro flotante: el punto común ya no está a 0 V, sino donde lo pongan las admitancias de las tres cargas. Es el **teorema de Millman**: la tensión del centro es la media de las tensiones de fase ponderada por las admitancias de cada rama.

```python
import cmath
import math


def tensiones_de_fase():
    return [cmath.rect(U0, math.radians(a)) for a in (0, -120, 120)]


def neutro_cortado(potencias_w, z_neutro=None):
    """Tensión en cada grupo de cargas resistivas y desplazamiento del neutro, en V.

    Sin `z_neutro`, el neutro está cortado; con él, es la impedancia del neutro que queda.
    """
    y = [p / U0 ** 2 for p in potencias_w]          # admitancia de cada grupo (S)
    e = tensiones_de_fase()
    y_neutro = 0 if z_neutro is None else 1 / z_neutro
    vn = sum(ei * yi for ei, yi in zip(e, y)) / (sum(y) + y_neutro)
    return [round(abs(ei - vn), 1) for ei in e], round(abs(vn), 1)


print(neutro_cortado([300, 4000, 2000]))  # => ([334.6, 136.9, 262.9], 117.1)
print(neutro_cortado([2000, 2000, 2000]))  # => ([230.0, 230.0, 230.0], 0.0)
print(neutro_cortado([300, 4000, 2000], z_neutro=0.1))  # => ([231.2, 228.8, 230.1], 1.4)
```

Con el neutro sano (0,1 Ω de neutro que queda), el desequilibrio apenas mueve el centro: 1,4 V. Cortado, el centro se va 117 V hacia la fase más cargada. La casa de referencia, la que menos consume, recibe **335 V**, un 45 % más de la tensión nominal; las de L2, 137 V. Si las cargas estuvieran equilibradas no pasaría nada, y por eso el defecto puede estar ahí semanas sin que nadie lo note, hasta una noche de consumos desiguales.

Las fuentes de alimentación de la casa llevan un varistor a la entrada, previsto para las sobretensiones transitorias, no para cientos de voltios durante minutos: conduce, se calienta y se destruye, a veces llevándose la fuente. Las cargas resistivas de L2 simplemente calientan menos, y los motores (frigoríficos, bombas) se calan o se recalientan con 137 V.

La protección para esto existe y tiene nombre: un **protector contra sobretensiones permanentes (temporales)**, el que la ITC-BT-52 exige para la recarga «para una máxima sobretensión entre fase y neutro hasta 440 V» (capítulo 23), que dispara el interruptor general en cuanto la tensión se queda alta. Con él, la casa se habría quedado a oscuras y con los aparatos intactos. La medida que confirma el diagnóstico es la tensión entre fase y neutro en el cuadro de varias casas de fases distintas: distintas entre sí, y que cambian cuando una casa enciende o apaga algo. Y la solución la da la distribuidora, que repara el neutro de su red.
</details>

![Diagrama fasorial de un sistema trifásico con el neutro cortado. Desde el origen, el neutro de la red, salen en gris discontinuo las tres tensiones de fase de 230 V, separadas 120 grados: L1 hacia la derecha, L2 hacia abajo a la izquierda y L3 hacia arriba a la izquierda. Una flecha azul lleva del origen al neutro desplazado, que se ha movido 117 V hacia L2, la fase más cargada. Desde ese punto salen las tensiones que reciben las cargas: 335 V hasta L1, la menos cargada, con 300 W; 137 V hasta L2, con 4 kW; y 263 V hasta L3, con 2 kW.](figures/26-broken-neutral-phasor.svg "El neutro cortado: el centro de la estrella se va hacia la fase más cargada y la menos cargada recibe la sobretensión")

## Caso 3: el neutro se calienta con las fases a media carga

**Datos.** En una oficina con alimentación trifásica, la línea a un cuadro de planta es de 4 × 10 mm² en bandeja, con un automático tetrapolar de 40 A sin protección del neutro. El borne del neutro del cuadro aparece decolorado. Un analizador de redes da, para cada fase, la componente fundamental y los armónicos (valores eficaces y ángulos medidos respecto a la tensión de su propia fase):

| Fase | Fundamental | 3.º | 5.º |
|---|---|---|---|
| L1 | 20 A, −10° | 12 A, 170° | 7 A, 0° |
| L2 | 14 A, −10° | 9 A, 170° | 5 A, 0° |
| L3 | 10 A, −10° | 6 A, 170° | 3,5 A, 0° |

El capítulo 21 vio el caso equilibrado: con pulsos estrechos, el neutro lleva √3 veces la corriente de fase. Aquí las fases no están equilibradas y no todo es tercer armónico: ¿cuánto lleva el neutro?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El neutro lleva la suma de las tres corrientes, armónico a armónico. Para el armónico de orden h, la fase k está retrasada `120° · k · h` respecto a la primera: para la fundamental, 0°, 120° y 240° (se cancelan si son iguales); para el tercero, 0°, 360° y 720°, es decir, **en fase** (se suman siempre); para el quinto, giran en sentido contrario y también se cancelan si son iguales. Los valores eficaces de cada orden se combinan como raíz de la suma de cuadrados:

```python
def i_neutro(espectros, ordenes=(1, 3, 5)):
    """Corriente eficaz del neutro a partir del espectro de cada fase {orden: (A, grados)}."""
    total2 = 0.0
    for h in ordenes:
        suma = sum(cmath.rect(espectro[h][0], math.radians(espectro[h][1] - 120 * k * h))
                   for k, espectro in enumerate(espectros))
        total2 += abs(suma) ** 2
    return math.sqrt(total2)


fases = [{1: (20, -10), 3: (12, 170), 5: (7, 0)},
         {1: (14, -10), 3: (9, 170), 5: (5, 0)},
         {1: (10, -10), 3: (6, 170), 5: (3.5, 0)}]
eficaces = [math.sqrt(sum(a ** 2 for a, _ in f.values())) for f in fases]
print([round(i, 1) for i in eficaces], round(i_neutro(fases), 1))  # => [24.4, 17.4, 12.2] 28.5
```

El neutro lleva **28,5 A**, más que la fase más cargada (24,4 A). De ellos, 27 A son tercer armónico (12 + 9 + 6, sumados en fase), y el resto es el desequilibrio de la fundamental y del quinto. Ninguna fase pasa de 40 A, así que el automático no dispara nunca, y tampoco vigila el neutro.

¿Por qué se calienta el borne y no el cable? Un 10 mm² en bandeja aguanta bastante más de 28,5 A (capítulo 6). El punto débil es la conexión: un borne con algo de resistencia de contacto disipa `I²·R`, y lo hace en un punto, sin la superficie de un metro de cable para evacuar el calor. El calor oxida el contacto, la resistencia sube y el proceso se acelera; si acaba cortando el neutro, la planta pasa al caso 2.

La medida que lo confirma es la que dio los datos, un analizador de redes o una pinza de verdadero valor eficaz en el neutro (una de valor medio, calibrada para senoidales, se equivoca con esta forma de onda; capítulo 21). Las soluciones: protección del neutro (automático con el polo de neutro protegido, que dispare por el neutro), más sección de neutro si la carga va a seguir así, y equilibrar las fases, que aquí reduce la parte de fundamental pero no la del tercer armónico. Y rehacer el borne.
</details>

## Caso 4: la tierra que mide bien y no protege

**Datos.** Una vivienda como la de referencia, revisada hace un mes: la empresa instaladora midió la tierra con el telurómetro y dio 11 Ω, todo correcto. Hoy, la propietaria nota un cosquilleo al tocar a la vez la lavadora y el grifo del fregadero; el diferencial no salta. Un técnico mide 96 V entre la carcasa de la lavadora y el grifo, y 0 V entre el grifo y el borne principal de tierra.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Hay una tensión de 96 V en la carcasa de la lavadora respecto al grifo, y el grifo está al potencial del borne principal de tierra (la unión equipotencial de las tuberías funciona). Así que la carcasa **no está unida al borne de tierra**: algo en el camino del conductor de protección de la lavadora está abierto, y la lavadora tiene un defecto de aislamiento que pone su carcasa a una tensión intermedia (un defecto resistivo, que forma un divisor con la capacidad y el aislamiento hasta tierra).

¿Por qué no salta el diferencial? Porque no hay corriente de defecto: sin conductor de protección, la corriente solo puede salir por un camino que la carcasa no tiene hasta que alguien la toca. Cuando la propietaria toca carcasa y grifo a la vez, cierra el circuito con su cuerpo. Con los valores convencionales del cuerpo del capítulo 10 (de 1.000 a 2.500 Ω, dados allí de mano a pies; de mano a mano, como aquí, el orden de magnitud es el mismo), la corriente es:

```python
for z_cuerpo in (1000, 2500):
    print(z_cuerpo, round(96 / z_cuerpo * 1000))
print(round(96 / 1000 * 1000) > 30)  # => True
```

```text
1000 96
2500 38
```

Entre 38 y 96 mA. Con eso el diferencial de 30 mA tendría que disparar, y en cuanto lo hiciera cortaría la corriente en unas decenas de milisegundos: el «cosquilleo» dice que el contacto fue breve o con mucha más impedancia (manos secas, contacto con la punta de los dedos), de modo que la corriente se quedó por debajo de su umbral. Es la última barrera funcionando en el límite: la protección de esta vivienda contra ese defecto ha pasado a depender del cuerpo de quien toca, que es justo lo que el TT con conductor de protección quiere evitar (capítulos 10 y 11).

¿Y la tierra de 11 Ω? Estaba bien medida, pero mide **el electrodo**, no la continuidad de cada conductor de protección hasta cada toma. El defecto está entre el borne principal y la lavadora: la toma no tiene conectado su contacto de tierra, el alargador o la regleta no lo llevan, o el conductor de protección del C4 se soltó en una caja de registro. La medida que lo localiza es la continuidad del conductor de protección (capítulo 25) desde el borne de tierra del cuadro hasta el contacto de tierra de la toma de la lavadora, y luego hasta la carcasa. Hasta entonces, la lavadora se desenchufa.
</details>

## Con el ordenador

El caso 2 depende del reparto de cargas. ¿Cuánta tensión recibe la casa de referencia, en L1, según lo que consuma ella, si L2 y L3 siguen con 4 y 2 kW? Primero, una comprobación del cálculo de Millman con ngspice, con las tres cargas como resistencias (`R = U0²/P`) y el neutro de las cargas unido a la red por 1 GΩ, es decir, cortado:

```spice
Neutro cortado: tres grupos de carga resistiva en estrella sin neutro
VA a 0 ac 230 0
VB b 0 ac 230 -120
VC c 0 ac 230 120
RA a n 176.33
RB b n 13.225
RC c n 26.45
RN n 0 1e9
.control
ac lin 1 50 50
let ua = mag(v(a,n))
let ub = mag(v(b,n))
let uc = mag(v(c,n))
let un = mag(v(n))
print ua  $ => 334,6 V
print ub  $ => 136,9 V
print uc  $ => 262,9 V
print un  $ => 117,1 V
.endc
.end
```

Coincide con el cálculo. Ahora, el barrido:

```python
for p_casa in (100, 300, 1000, 2000, 4000, 6000):
    tensiones, desplazamiento = neutro_cortado([p_casa, 4000, 2000])
    print(p_casa, tensiones[0], desplazamiento)
```

```text
100 345.6 127.4
300 334.6 117.1
1000 301.1 86.9
2000 263.5 57.5
4000 210.8 46.0
6000 175.7 66.4
```

La casa que menos consume es la que más sufre: con 100 W, 346 V. Para que su tensión baje a la nominal tendría que consumir unos 3,2 kW; y si consume más que las demás (6 kW), se queda ella con la tensión baja, 176 V. Por eso los daños de un neutro cortado son tan desiguales entre vecinos y tan desconcertantes: dependen de qué tenía encendido cada uno en ese momento. La figura lo muestra para las tres fases:

![Gráfica de la tensión que reciben las cargas de cada fase con el neutro de la red cortado, frente a la potencia que consume la vivienda de la fase L1, de 0 a 6 kW, con L2 fija en 4 kW y L3 en 2 kW. La tensión de L1 baja desde unos 350 V con muy poco consumo, pasa por 230 V hacia los 3,2 kW y sigue bajando hasta unos 176 V con 6 kW. La de L2 sube de unos 133 a unos 239 V. La de L3 se mantiene entre unos 262 y 289 V, siempre por encima del margen. Una franja marca el margen de ±7 % alrededor de 230 V y una línea discontinua, los 440 V para los que la ITC-BT-52 pide prever los protectores contra sobretensiones temporales.](figures/26-broken-neutral-sweep.svg "Con el neutro cortado, la tensión de cada casa depende de lo que consuman las demás")

## Avería

**El enchufe de la placa se calienta y el automático nunca salta.** Revisas la memoria técnica de una reforma de cocina generada con un asistente de IA: «C3 cocina y horno: interruptor automático de 25 A, curva C; conductor H07Z1-K de 2,5 mm² bajo tubo empotrado, 12 m; cumple caída de tensión (2,2 %)». La propietaria cuenta que, tras horas de horno y placa a la vez, la toma de la placa está muy caliente y la placa se ha apagado alguna vez sola; el automático no ha saltado nunca.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La memoria comprueba la caída de tensión y se olvida de la intensidad admisible. Un 2,5 mm² en el método B1 admite 21 A (tabla A de la GUÍA-BT-19, capítulo 6), y la ITC-BT-25 pide para el C3 un automático de 25 A con **6 mm²**. Con 25 A, la condición `IB ≤ In ≤ Iz` del capítulo 16 falla (25 > 21), y también la segunda: `I2 = 1,45 · 25 = 36,25 A` frente a `1,45 · Iz = 30,45 A`. El automático puede dejar pasar 36 A durante su tiempo convencional (una hora) sin disparar.

¿Qué temperatura alcanza el conductor? Con la resistencia térmica que implica la tabla para el B1 (3,56 K·m/W con 2,5 mm², capítulo 6) y la resistencia del cobre corregida con la temperatura, el equilibrio se calcula por iteración:

```python
R20_KM = {2.5: 7.98, 6: 3.30}


def r_metro(seccion, theta):
    return R20_KM[seccion] / 1000 * (234.5 + theta) / (234.5 + 20)


def temperatura_equilibrio(i, seccion=2.5, rth=3.56, ambiente=40.0):
    """Temperatura del conductor en régimen: θ = θa + Rth · 2 · I² · R'(θ)."""
    theta = ambiente
    for _ in range(100):
        theta = ambiente + rth * 2 * i ** 2 * r_metro(seccion, theta)
    return theta


for i in (21, 25, 30, 36.25):
    print(i, round(temperatura_equilibrio(i), 1))
print(round(temperatura_equilibrio(21), 1))  # => 70.0
```

```text
21 70.0
25 84.5
30 109.0
36.25 154.0
```

Con 21 A el conductor llega a los 70 °C del PVC (es la definición de Iz, y el cálculo la reproduce). Con 25 A, la corriente del automático, ya pasa de 84 °C; con 30 A, de 109 °C; con 36 A, la corriente que el automático puede tolerar una hora, se acerca a 154 °C, una temperatura que el PVC solo admite durante los segundos de un cortocircuito. El aislamiento envejece deprisa, se ablanda y se agrieta. La toma recibe ese calor por el cable y añade el suyo en los contactos, y la placa se apaga porque su protección térmica interna detecta la temperatura de la toma o de su propia electrónica.

La caída de tensión del 2,2 % que daba la memoria era correcta, y por eso es un error tan traicionero: el cable «cumple» el criterio que se comprobó y falla el que no. La ITC-BT-05 lo clasifica como defecto grave («falta de protección adecuada contra cortocircuitos y sobrecargas en los conductores, en función de la intensidad máxima admisible en los mismos»). La solución es tender el C3 en 6 mm² (36 A en B1, y la caída baja a menos del 1 %); bajar el automático a 20 A cumpliría `IB ≤ In ≤ Iz` con el cable actual, pero dejaría la placa y el horno sin la potencia que el circuito tiene que dar, y la ITC-BT-25 fija para el C3 el de 25 A con 6 mm².
</details>

## Resumen

- Diagnosticar es convertir el síntoma en números: cada hipótesis predice una corriente, una tensión o una resistencia, y la medida que discrimina entre ellas es la que hay que pedir. Cambiar piezas hasta que el síntoma desaparece deja el defecto escondido.
- Un diferencial que salta solo con humedad apunta a un aislamiento que baja de cientos de kiloohmios a decenas: con 8 mA de fuga de base, basta con unos 18 kΩ para llegar a un umbral de 21 mA.
- Con el neutro de la red cortado, las cargas monofásicas quedan en estrella con el centro flotante (Millman): la fase menos cargada recibe la sobretensión (335 V en el ejemplo, 346 V con 100 W). Lo evita un protector contra sobretensiones permanentes que dispare el interruptor general.
- El neutro lleva la suma de los terceros armónicos de las tres fases, aunque estén a media carga y desequilibradas: 28,5 A con fases de 24, 17 y 12 A en el ejemplo. Un automático sin el polo de neutro protegido no lo ve.
- Una tierra que mide bien solo dice que el electrodo está bien; la continuidad de cada conductor de protección es otra medida. Sin ella, el diferencial solo actúa cuando la corriente pasa por una persona.
- Un cable que cumple la caída de tensión puede no cumplir la intensidad admisible: 2,5 mm² con un automático de 25 A puede llegar a unos 154 °C con la corriente que el automático tolera una hora.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el caso 2, ¿por qué el desequilibrio de cargas no mueve casi nada las tensiones cuando el neutro está sano, y sí cuando está cortado? Usa la fórmula de Millman para explicarlo.</summary>

La tensión del centro de la estrella de cargas es `Vn = Σ(Ei · Yi) / (ΣYi + Yneutro)`. Con el neutro sano, `Yneutro` es la admitancia de un conductor grueso, del orden de 10 S (0,1 Ω), mientras que las cargas suman `ΣYi = 6300 / 230² ≈ 0,12 S`. El denominador lo domina el neutro, y Vn es pequeño: el neutro clava el centro de la estrella en el potencial del neutro del transformador, y el desequilibrio solo produce la pequeña caída de la corriente de neutro en su resistencia (1,4 V en el ejemplo).

Cortado, `Yneutro = 0` y el denominador es solo la suma de las cargas. Vn pasa a ser la media de las tensiones de fase ponderada por las admitancias, y una media ponderada de tres fasores de 230 V a 120° solo es cero si los pesos son iguales. Con pesos 0,3, 4 y 2 kW, el centro se va hacia la fase de más peso (L2), y la tensión de cada carga es la distancia entre su fase y ese centro: grande para la que está lejos (L1).

```python
print(neutro_cortado([300, 4000, 2000], z_neutro=1.0))  # => ([240.6, 219.0, 230.9], 12.5)
```

Con un neutro de 1 Ω (un empalme muy deteriorado, pero no cortado del todo), el desplazamiento ya es de 12,5 V y la casa de L1 recibe casi 241 V: el neutro en mal estado avisa con tensiones desiguales antes de cortarse.
</details>

<details class="ej" markdown="1">
<summary>2. Con la función del caso 3: ¿cuánto llevaría el neutro si las tres fases tuvieran el espectro de L1? ¿Y si las cargas fueran lineales, sin armónicos, con las mismas fundamentales desequilibradas (20, 14 y 10 A)?</summary>

```python
iguales = [{1: (20, -10), 3: (12, 170), 5: (7, 0)}] * 3
lineales = [{1: (20, -10)}, {1: (14, -10)}, {1: (10, -10)}]
print(round(i_neutro(iguales), 1), round(i_neutro(lineales, ordenes=(1,)), 1))  # => 36.0 8.7
```

Equilibradas con el espectro de L1, la fundamental y el quinto se cancelan y queda solo el tercero, sumado tres veces: 3 · 12 = 36 A en el neutro, frente a 24,4 A en cada fase. Con cargas lineales desequilibradas, el neutro lleva solo el desequilibrio de la fundamental, 8,7 A, menos que cualquier fase.

La comparación es la clave del caso: con cargas lineales, equilibrar las fases reduce el neutro hasta cero; con cargas electrónicas monofásicas sin corrección del factor de potencia, equilibrar **empeora** el neutro relativo a las fases, porque cancela lo que se cancelaba y deja intacto lo que se suma. Por eso la ITC-BT-19 (2.2.2) no deja reducir la sección del neutro en instalaciones interiores salvo justificación por cálculo (capítulo 21).
</details>

<details class="ej" markdown="1">
<summary>3. Un parte de averías dice: «Diferencial general de 40 A y 30 mA de la vivienda: salta al encender el horno. Sustituido por uno nuevo: sigue saltando. Sustituido por uno de 300 mA: ya no salta. Avería resuelta». ¿Qué le dirías a quien lo firmó, y qué hipótesis no se comprobaron?</summary>

Que el síntoma no se ha diagnosticado: se ha tapado. Cambiar el diferencial por otro igual y ver que sigue saltando **descartaba** el aparato; el paso siguiente era buscar la corriente diferencial, no subir el umbral. Con 300 mA la vivienda queda sin protección complementaria contra contactos directos, que la ITC-BT-25 exige con 30 mA, y la ITC-BT-05 lo clasificaría como defecto grave («inexistencia de medidas adecuadas de seguridad contra contactos indirectos»), o muy grave si se considera la protección contra contactos directos.

Las hipótesis que había que comprobar, cada una con su número:

- **Defecto de aislamiento del horno** (su resistencia cae al calentarse): medir el aislamiento del horno en frío y en caliente; con 230 V, por debajo de unos 10 a 15 kΩ ya da más de 15 a 23 mA.
- **Neutro y conductor de protección unidos aguas abajo del diferencial** (la avería del capítulo 11): con el horno, una fracción de su corriente vuelve por la tierra; la prueba es medir aislamiento entre neutro y protección con la instalación sin tensión.
- **Fugas acumuladas** (la avería del capítulo 12): fugas permanentes cerca del umbral, y el horno añade su parte; se mide la fuga con la pinza por circuito, con y sin horno.

La primera y la segunda son defectos peligrosos que el diferencial de 300 mA ahora no ve. Lo correcto: volver a poner uno de 30 mA, desenchufar el horno hasta medirlo, y hacer las tres medidas.
</details>
