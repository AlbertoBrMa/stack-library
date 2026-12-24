# Potencia y energía

Un cargador de móvil se calienta. Un cable USB largo y fino carga más despacio que uno corto. Una resistencia de 1/4 W huele a quemado aunque «tenía el valor correcto». La batería del portátil dice 60 Wh y la del móvil 5.000 mAh, y no hay forma de compararlas a simple vista. Todo eso es la misma pregunta: **cuánta energía se mueve, a qué ritmo y adónde va a parar**.

Juntarás tensión y corriente en la **potencia**, verás por qué toda resistencia es una pequeña estufa (el **efecto Joule**), elegirás la potencia de una resistencia con margen, pasarás de mAh a Wh y a horas de autonomía y calcularás por qué un cable USB fino carga más lento. En la mesa calentarás una resistencia cerca de su límite y diagnosticarás una quemada.

## De dónde sale P = V · I

La **potencia** es energía por unidad de tiempo; se mide en **vatios** (W), un julio por segundo. Ya tienes las dos piezas para calcularla:

- La tensión es energía por unidad de carga: julios por culombio (capítulo 2).
- La corriente es carga por unidad de tiempo: culombios por segundo.

Multiplica y los culombios se cancelan: julios por segundo. Es decir:

P = V · I

P es la potencia que un elemento **recibe** (si la corriente entra por su lado de mayor tensión) o **entrega** (si sale por él, como en una pila). Vale para todo: resistencias, LED, motores, pilas. Si el elemento cumple la ley de Ohm (capítulo 3), sustituyendo V = I · R o I = V / R salen otras dos formas:

P = I² · R    y    P = V² / R

Si conoces la corriente, P = I² · R; si conoces la tensión entre sus extremos, P = V² / R.

```python
def potencia(v=None, i=None, r=None):
    if v is not None and i is not None:
        return v * i
    if i is not None and r is not None:
        return i ** 2 * r
    return v ** 2 / r

print(round(potencia(v=9, i=0.009), 6))  # => 0.081
print(round(potencia(i=0.009, r=1000), 6))  # => 0.081
print(round(potencia(v=9, r=1000), 6))  # => 0.081
```

Las tres dan 81 mW para la pila de 9 V y la resistencia de 1 kΩ del capítulo 1 (el `round` solo quita el ruido del último decimal de los flotantes). En ngspice, la potencia es una expresión más:

```spice
Potencia en una resistencia de 1 kOhm a 9 V
V1 1 0 9
R1 1 0 1k
.control
op
let p_r = v(1) * (-i(V1))
print p_r  $ => 81 mW
.endc
.end
```

Ojo: con P = V² / R, duplicar la tensión sobre una resistencia **cuadruplica** su calor. Es fácil olvidarlo al pasar un montaje de 5 V a 12 V.

## El efecto Joule: toda resistencia es una estufa

¿Adónde va esa potencia en una resistencia? Recuerda el mecanismo del capítulo 3: los electrones ganan energía del campo y la pierden al chocar con la red del material, que vibra más. Esa vibración es **calor**. Toda la energía eléctrica que entra en una resistencia sale como calor; es el **efecto Joule**, y lo describe la forma P = I² · R.

Es útil cuando lo quieres (un secador, un hervidor) y una **pérdida** cuando no: todo cable, pista y conector se calienta cuando pasa corriente. Con el **cuadrado** de la corriente: el doble de corriente por el mismo cable produce **cuatro veces** más calor. Por eso los cables se dimensionan por su corriente: uno demasiado fino se calienta, su resistencia sube (capítulo 3), se calienta más y puede fundir el aislante.

¿Y el cargador que se calienta? Por dentro convierte una tensión en otra con transistores, bobinas y condensadores (lo verás en el libro previsto *Electrónica de potencia*), y ninguno es perfecto: tienen resistencias, conmutan con pérdidas. La diferencia entre lo que el cargador toma y lo que entrega se convierte en calor dentro de la carcasa.

## Rendimiento y pérdidas

El **rendimiento** η de un aparato que convierte energía es la fracción de la potencia de entrada que sale como potencia útil:

η = P_salida / P_entrada

y lo que falta, P_entrada − P_salida, son las **pérdidas**, casi siempre en forma de calor. Supón un cargador que entrega 20 W con un rendimiento del 88 % (el valor es un ejemplo; el de tu cargador estará en su hoja de datos si el fabricante la publica):

```python
p_salida = 20.0
eta = 0.88
p_entrada = p_salida / eta
print(f"{p_entrada:.1f} W de entrada, {p_entrada - p_salida:.1f} W de calor")  # => 22.7 W de entrada, 2.7 W de calor
```

2,7 W dentro de una caja pequeña bastan para que se note templada: lo que calienta es el 12 % restante.

## Potencia nominal: elegir con margen

Una resistencia aguanta una potencia máxima, su **potencia nominal**, antes de que el calor la dañe: la película se degrada, cambia de valor o se quema. Pero ese número tiene letra pequeña:

- Las hojas de datos lo dan para una **temperatura ambiente** concreta, normalmente **70 °C**. Por encima, la potencia permitida baja en línea recta hasta cero a la temperatura máxima del componente. La serie CFR de resistencias de carbón de Yageo, por ejemplo, da 1/4 W a 70 °C y una temperatura máxima de funcionamiento de 155 °C.
- A la potencia nominal, la resistencia está **caliente**: la potencia nominal es lo que soporta, no lo que es cómodo.
- Montada en una placa de prototipos, sin aire alrededor o junto a otras piezas calientes, disipa peor que en las condiciones de la hoja de datos.

La regla práctica de diseño es no pasar del **50–60 %** de la potencia nominal. Ejemplo: quieres poner 100 Ω entre 5 V y masa.

```python
p = potencia(v=5, r=100)
print(p, "W")  # => 0.25 W
for nominal in (0.25, 0.5, 1.0):
    print(nominal, f"{p / nominal:.0%}")
# 1/4 W al 100 %: no. 1/2 W al 50 %: sí.
print(f"{p / 0.5:.0%}")  # => 50%
```

Una de 1/4 W iría justo a su límite: elige una de **1/2 W**. Y si el circuito puede ver más tensión de la nominal (una fuente de 5 V que da 5,25 V; una batería recién cargada), haz la cuenta con la peor tensión, recordando el cuadrado.

¿Cuánto se calienta una resistencia? Las hojas de datos lo dan en una curva de «aumento de temperatura frente a potencia», o se puede estimar de la curva de reducción: si a 70 °C la resistencia admite su potencia nominal y su película puede llegar a una temperatura máxima, el cociente es aproximadamente su **resistencia térmica** (kelvin de aumento por vatio). Con dos hojas de datos reales:

```python
# (temperatura máxima - 70 °C) / potencia nominal a 70 °C
vishay_0204 = (125 - 70) / 0.25    # Vishay MBA 0204: P70 = 0,25 W, película hasta 125 °C
yageo_cfr25 = (155 - 70) / 0.25    # Yageo CFR-25: 1/4 W a 70 °C, hasta 155 °C
print(round(vishay_0204), round(yageo_cfr25), "K/W")  # => 220 340 K/W
```

Es una estimación del punto más caliente, que depende del montaje, pero da el orden de magnitud: **una resistencia pequeña sube entre 200 y 350 °C por cada vatio**. A 1/4 W, de 55 a 85 °C por encima del ambiente: quema al tacto.

## Energía: julios, vatios-hora y miliamperios-hora

La **energía** es potencia por tiempo. En el SI se mide en **julios** (J, vatio por segundo), pero para baterías y facturas se usa el **vatio-hora** (Wh): un vatio durante una hora, 3.600 J. El kilovatio-hora (kWh) de la factura de la luz son 3,6 millones de julios.

Las baterías se etiquetan a menudo en **mAh**, y eso confunde porque **no es energía, es carga** (capítulo 2). Para pasar a energía hay que multiplicar por la tensión de la batería:

E (Wh) = carga (Ah) × tensión (V)

Una batería de móvil de, por ejemplo, 5.000 mAh a 3,87 V nominales:

```python
def wh(mah, voltios):
    return mah / 1000 * voltios

e = wh(5000, 3.87)
print(round(e, 2), "Wh =", round(e * 3600 / 1000, 1), "kJ")  # => 19.35 Wh = 69.7 kJ
```

Los portátiles se etiquetan directamente en Wh porque es lo que importa para comparar, y porque es lo que regula el transporte aéreo: la IATA permite llevar en cabina baterías de ion de litio de **hasta 100 Wh** sin autorización especial. La **autonomía** sale de dividir la energía entre la potencia que consume el aparato:

```python
bateria_portatil = 60      # Wh
consumo = 15               # W, navegando con la pantalla a media luz
print(bateria_portatil / consumo, "horas")  # => 4.0 horas
```

Comparar mAh de baterías con **tensiones distintas** es un error clásico. Una batería externa «de 10.000 mAh» suele contar los mAh de sus celdas de litio a unos 3,7 V, pero entrega 5 V por el USB, y la conversión tiene pérdidas. Con un rendimiento del 85 % (supuesto):

```python
energia = wh(10000, 3.7) * 0.85          # lo que llega a la salida
print(round(energia / 5 * 1000), "mAh a 5 V")  # => 6290 mAh a 5 V
```

Unos 6.300 mAh a 5 V, no 10.000. No es un engaño, es que los mAh no son una medida de energía.

## La caída de tensión en un cable

Un cable no es un conductor ideal: tiene resistencia (capítulo 3) y, por la ley de Ohm, una corriente que lo atraviesa provoca una **caída de tensión** V = I · R a lo largo de él. Además, el circuito tiene **dos** conductores: la corriente va por uno y vuelve por el otro, y la caída se suma en los dos.

Un cable USB de 1 m. La especificación USB 2.0 permite conductores de alimentación desde 28 AWG (finos y baratos) hasta 20 AWG (gruesos). El móvil pide 2 A:

![Esquema del cable USB: el cargador, una fuente de 5 V con el negativo a masa, alimenta al móvil por el conductor de ida, una resistencia de 0,213 Ω que llega al nodo 2. El móvil es una fuente de corriente de 2 A que va del nodo 2 al nodo 3, con la flecha hacia abajo. Del nodo 3, el conductor de vuelta, otra resistencia de 0,213 Ω, regresa a la masa del cargador.](figures/04-usb-cable.svg "Un cable USB de 1 m en 28 AWG: dos resistencias de 0,213 Ω, una en la ida y otra en la vuelta")

```spice
Cable USB de 1 m en 28 AWG con 2 A
Vcarg 1 0 5
Rida 1 2 0.213
Imovil 2 3 2
Rvuelta 3 0 0.213
.control
op
print v(2) - v(3)  $ => 4,15 V
print (v(1) - v(2)) * 2 * 2  $ => 1,7 W
.endc
.end
```

El móvil se modela como una **fuente de corriente** de 2 A (`Imovil 2 3 2` hace pasar 2 A del nodo 2 al 3 a través de sí misma), como se comporta mientras carga a corriente fija. Al móvil le llegan **4,15 V** en lugar de 5, y el cable disipa 1,7 W (la caída de cada conductor por la corriente, por dos conductores). Con 20 AWG:

```python
def r_awg(n, metros=1.0):
    d = 0.127 * 92 ** ((36 - n) / 39)               # mm
    return (1 / 58) * metros / (3.14159265 * d ** 2 / 4)

for calibre in (28, 24, 20):
    caida = 2 * 2 * r_awg(calibre)
    print(calibre, "AWG:", round(5 - caida, 2), "V en el móvil")
print(round(5 - 2 * 2 * r_awg(20), 2))  # => 4.87
```

A eso hay que sumarle la resistencia de los contactos de los conectores, que no es despreciable. ¿Por qué el móvil carga más despacio con el cable fino? La especificación USB 2.0 pide que la tensión en el puerto esté entre 4,75 y 5,25 V, y los cargadores y teléfonos están diseñados para **reducir la corriente** cuando la tensión que les llega cae demasiado, para no seguir hundiéndola. Menos corriente, menos potencia, más tiempo de carga. Por eso los cables para carga rápida son más gruesos, y por eso **USB Power Delivery** sube la tensión (a 9, 15 o 20 V) en lugar de la corriente para dar más potencia: con la misma corriente, la caída en el cable es la misma, pero es una fracción mucho menor de la tensión.

## En la mesa: una resistencia cerca de su límite

Vas a calentar una resistencia de 1/4 W a un 80 % de su potencia nominal, sin superarla, y a comprobar que se calienta como predice la estimación.

Material: un portapilas de 3 pilas AA (4,5 V nominales), una resistencia de **1 kΩ** y otra de **100 Ω**, ambas de **1/4 W**, cables con pinzas cocodrilo y, si tienes, un termómetro de contacto o un multímetro con sonda de temperatura (termopar tipo K, muchos lo incluyen).

!!! nota "Precauciones"
    No toques la resistencia de 100 Ω mientras esté conectada ni justo después: puede superar los 60 °C y quemar. Móntala con las patillas largas, **en el aire** (sujeta con las pinzas), sin apoyar el cuerpo en la placa de prototipos ni en nada que se derrita. No uses pilas de litio ni una fuente de más tensión: con 5 V ya estarías al 100 %, y con 9 V, al 324 %.

**Paso 1: 1 kΩ.** Conecta la resistencia de 1 kΩ a las pilas durante un par de minutos. La potencia es pequeña:

```spice
Tres pilas AA con 1 kOhm y con 100 Ohm
Vpilas 1 0 4.5
R1k 1 0 1k
Vpilas2 2 0 4.5
R100 2 0 100
.control
op
print v(1) * (-i(Vpilas))  $ => 20,3 mW
print v(2) * (-i(Vpilas2))  $ => 202,5 mW
print v(2) * (-i(Vpilas2)) / 0.25  $ => 0,81
.endc
.end
```

20 mW: con 220–340 K/W, sube solo unos 4–7 °C. Al tacto la notarás, como mucho, tibia.

**Paso 2: 100 Ω.** Desconecta y pon la de 100 Ω. Ahora son 0,2 W, el 81 % de su nominal:

```python
for rth in (220, 340):                  # K/W, de las dos hojas de datos
    print(round(0.2025 * rth), "K de aumento")
print(round(0.2025 * 220), round(0.2025 * 340))  # => 45 69
```

Tras uno o dos minutos, deberías medir con el termómetro entre **unos 45 y 70 °C por encima del ambiente** (es decir, de 65 a 90 °C en una habitación a 20 °C), según el tipo de resistencia, el aire y cómo hagan contacto la sonda y el cuerpo de la resistencia (un termopar apoyado suele leer **menos** que el punto más caliente de la película). Sin termómetro, acerca el dorso del dedo a unos milímetros, sin tocar: notarás el calor. Si tus pilas son nuevas y dan algo más de 1,5 V cada una, la potencia sube un poco, siempre por debajo de 1/4 W con pilas alcalinas.

La conclusión: 20 mW no son nada y 200 mW en una pieza de 6 mm ya son mucho.

## Avería: una resistencia quemada

En un montaje alimentado con una pila de 9 V, dos resistencias de 100 Ω y 1/4 W forman un divisor (la primera del positivo a un punto medio, la segunda del punto medio a masa). Al cabo de unos minutos huele a quemado: la **primera** resistencia está ennegrecida, con una banda marrón en el centro, y mide `OL`. La segunda está intacta. Alguien la cambia por otra igual y, a los pocos minutos, se vuelve a quemar.

<details class="ej" markdown="1">
<summary>¿Por qué se quema, y qué hay que buscar?</summary>

Primero, comprobar si el diseño era correcto. Con el divisor sano, cada resistencia tiene 4,5 V y disipa 0,2 W: el 81 %, apretado pero por debajo de 1/4 W (el diseño ya era mejorable: una de 1/2 W habría ido al 40 %). Una resistencia correctamente elegida no debería quemarse.

Que la **sustituta** se queme igual es la pista clave: **la resistencia quemada es la víctima, no la causa**. Algo hace que pase por ella más potencia de la calculada. Lo más probable es que el punto medio esté en **cortocircuito con masa**: un cable mal pinchado en la placa, una gota de estaño, o la segunda resistencia en cortocircuito. Entonces la primera recibe los 9 V enteros:

```spice
Divisor de 9 V sano y con el punto medio a masa
V1 1 0 9
R1 1 2 100
R2 2 0 100
V2 3 0 9
R3 3 4 100
Rcorto 4 0 1m
.control
op
print (v(1) - v(2)) * (-i(V1))  $ => 0,2025 W
print (v(3) - v(4)) * (-i(V2))  $ => 0,81 W
.endc
.end
```

0,81 W en una resistencia de 0,25 W: más del triple. (`Rcorto`, de 1 mΩ, representa el cortocircuito; SPICE no acepta resistencias de 0 Ω.)

Cómo se diagnostica, en orden y **sin tensión**:

1. Medir la resistencia entre el punto medio y masa **con la pila desconectada**: si marca casi 0 Ω, hay un cortocircuito.
2. Buscarlo: inspeccionar la placa (filas equivocadas, cables sueltos, patillas que se tocan) y medir la segunda resistencia fuera del circuito.
3. Comprobar los **colores** de lo que hay montado: un 10 Ω (marrón-negro-negro) en lugar de un 100 Ω (marrón-negro-marrón) en la segunda posición da el mismo síntoma con otra causa.
4. Solo cuando la causa esté corregida, poner una resistencia nueva (y, ya que estamos, de 1/2 W).

Los signos de una resistencia quemada son el cuerpo oscurecido, bandas que han cambiado de color (y engañan al leer el valor) y el olor a barniz quemado. La pregunta no es «¿qué resistencia pongo?», sino «¿qué la hizo disipar tanto?».
</details>

## Resumen

- **Potencia** = energía por segundo (vatios). P = V · I vale para cualquier elemento; con Ohm, también P = I² · R y P = V² / R. La potencia crece con el **cuadrado** de la tensión o de la corriente.
- **Efecto Joule**: toda la energía que entra en una resistencia sale como calor, por los choques de los electrones con la red. Cables, pistas y conectores también se calientan.
- **Rendimiento** = potencia útil / potencia de entrada. Lo que falta son pérdidas, casi siempre calor: por eso se calienta un cargador.
- La **potencia nominal** de una resistencia se da a 70 °C y supone que está caliente; diseña al **50–60 %** y con la peor tensión. Una resistencia pequeña sube del orden de 200–350 °C por vatio.
- **Energía** en julios o **Wh** (3.600 J). Los **mAh son carga**: para comparar baterías de distinta tensión, pásalos a Wh. Autonomía = energía / potencia.
- Un cable de ida y vuelta tiene **dos** caídas de tensión. Un USB fino (28 AWG) con 2 A pierde casi 1 V; los aparatos reducen la corriente y cargan más lento. USB PD sube la tensión para no subir la corriente.
- Una resistencia quemada suele ser la **víctima**: busca el cortocircuito o el error de valor antes de cambiarla.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el transporte de energía eléctrica usa tensiones muy altas? Razónalo con P = V · I y P = I² · R.</summary>

Para transportar una potencia P hace falta una corriente I = P / V: cuanto mayor es la tensión, **menor** la corriente para la misma potencia. Y las pérdidas en los cables son I² · R: dependen del cuadrado de la corriente. Multiplicar la tensión por 10 divide la corriente por 10 y las pérdidas por **100**, con los mismos cables.

```python
p, r_linea = 1e6, 1.0           # 1 MW por una línea de 1 Ω
for v in (10e3, 100e3):
    i = p / v
    print(int(v), "V:", int(i), "A,", int(i ** 2 * r_linea), "W perdidos")
print(int((1e6 / 10e3) ** 2), int((1e6 / 100e3) ** 2))  # => 10000 100
```

Es el mismo argumento que USB Power Delivery a pequeña escala. El capítulo 24 hace la cuenta con la red real y explica cómo los transformadores cambian la tensión.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes que poner una resistencia de 47 Ω entre una fuente de 3,3 V y masa. ¿De qué potencia la eliges? ¿Y si la fuente fuera de 5 V?</summary>

```python
for v in (3.3, 5.0):
    print(v, "V:", round(potencia(v=v, r=47), 3), "W")
print(round(potencia(v=3.3, r=47), 3), round(potencia(v=5, r=47), 3))  # => 0.232 0.532
```

A 3,3 V disipa 0,23 W: una de 1/4 W iría al 93 %, demasiado. Elige **1/2 W** (al 46 %). A 5 V son 0,53 W: ni siquiera una de 1/2 W aguanta; hace falta **1 W** (al 53 %) o, mejor, 2 W si va encerrada. Pasar de 3,3 a 5 V es multiplicar la tensión por 1,5 y la potencia por 2,3 (1,5²).
</details>

<details class="ej" markdown="1">
<summary>3. Un usuario se queja de que su Raspberry Pi se reinicia cuando conecta un disco USB, alimentándola con un cable USB largo y fino. Mide 5,1 V en el cargador sin nada conectado. ¿Qué le dices?</summary>

Que los 5,1 V en vacío no dicen nada sobre lo que llega a la placa **con carga**. Con un cable largo de conductores de 28 AWG, cada metro de ida y vuelta tiene unos 0,43 Ω; si la Raspberry Pi y el disco piden juntos, por ejemplo, 1,5 A en el arranque del disco, la caída en un cable de 1,5 m es de casi 1 V:

```python
r_total = 2 * r_awg(28, 1.5)    # ida y vuelta, 1,5 m
print(round(5.1 - 1.5 * r_total, 2), "V en la placa")  # => 4.14 V en la placa
```

Unos 4,1 V, más la caída de los conectores: por debajo de lo que la placa tolera, y se reinicia. Se comprueba **midiendo en la propia placa** (pines de 5 V y masa) mientras arranca el disco. Soluciones: un cable corto y grueso, el alimentador recomendado o un concentrador USB con alimentación propia. Es la avería de las pilas del capítulo 2 con otro disfraz: hay que medir con carga y donde se consume.
</details>
