# Proyecto de mesa final: FOC de un motor de gimbal con el ATmega328P

Este proyecto cierra el libro con un accionamiento completo en la mesa: el motor de gimbal de referencia, el inversor de referencia del capítulo 21 y un sensor magnético AS5600 que lee el ángulo del eje, todo gobernado por el ATmega328P con control vectorial. Al terminar, el eje irá a la posición que le pidas por la UART, la mantendrá aunque lo empujes y se negará a funcionar (con un mensaje que diga por qué) si el sensor no está, si el imán no se ve o si el motor está mal conectado.

Repasa el inversor y su firmware (capítulo 21), las transformadas en coma fija (capítulo 23), el FOC del PMSM y su variante en tensión, la alineación y el sentido (capítulo 24), el modelo dq del simulador (capítulo 26), el I2C del ATmega (capítulo 22 de *Electrónica digital*) y la sintonía de lazos en cascada (capítulos 22 y 25 de *Señales y control*). El ATmega no da para lazos de corriente rápidos (capítulo 23): este proyecto hace un FOC **en tensión** a 2 kHz, y la primera etapa de diseño es convencerte de que es la decisión correcta y de qué se pierde con ella.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el objetivo es que cada número del firmware salga de una cuenta tuya, y que sepas leer cada fallo con el multímetro, el osciloscopio y la UART. Usa la fuente de laboratorio a 12 V con el **límite de corriente en 0,3 A**, como en el capítulo 24: el motor no pide más de 0,15 A a la fuente en funcionamiento normal, y el límite protege el puente y el devanado si algo sale mal. Sujeta el motor a la mesa y no toques la campana mientras el puente esté habilitado: es un *outrunner*, gira la carcasa. El circuito no pasa de 12 V y nada se conecta a la red.

## Lo que necesitas

- **Motor de gimbal 2804** (12 ranuras y 14 polos, p = 7): el de referencia del libro, con Rs = 5 Ω por fase en estrella, Ls = 1,5 mH, λm = 0,0045 V·s y J = 3·10⁻⁶ kg·m². Las hojas de los 2804 del mercado varían: la del iPower GM2804 da 9 Ω ±5 % entre fases y 1602–1771 rpm en vacío a 10 V (λm de 0,0045 a 0,0049 V·s); la de DFRobot (FIT1034) da 5,1 Ω y 2,8 mH entre fases y 0,0035 Wb. Mide el tuyo en la etapa 2 y ajusta las constantes si se aparta.
- **Imán diametral** de 6 mm de diámetro pegado en el centro del eje, por el lado contrario a la campana, y el **AS5600** en un módulo con sus condensadores (100 nF en VDD5V y 1 µF en VDD3V3, los de la tabla de componentes de la hoja de ams, versión 1-06), alimentado a 5 V, centrado con el eje y a 1–2 mm del imán. La hoja pide un campo de 30 a 90 mT; el registro STATUS dice si es demasiado débil o fuerte. El pin DIR, a masa (no lo dejes al aire).
- **Resistencias de *pull-up*** de 4,7 kΩ en SDA y SCL a 5 V (el valor opcional de la hoja), si el módulo no las trae.
- El **inversor de referencia** del capítulo 21 (DRV8313 con su aplicación típica) y la **placa con el ATmega328P** a 16 MHz, cableados como en ese capítulo: IN1–IN3 en PB1, PB2 y PB3; EN1–EN3 en PD5–PD7; nSLEEP en PD4; nRESET en PD3; nFAULT en PD2. El AS5600, en PC4 (SDA) y PC5 (SCL).
- Fuente de laboratorio de 12 V con límite de corriente, el cable USB-serie, multímetro y osciloscopio de dos canales.
- Un transportador de ángulos impreso, pegado en la mesa bajo una marca de cinta en la campana.

![Diagrama de bloques del montaje. El PC se conecta por USB-serie, PD0 y PD1, al ATmega328P, que trabaja a 16 MHz y 5 V con el lazo a 2 kHz en el Timer0 y el PWM a 31,4 kHz en el Timer1 y el Timer2. El ATmega manda al DRV8313 los tres PWM por PB1, PB2 y PB3 y las señales de habilitación por PD3 a PD7, y recibe nFAULT por PD2. El DRV8313, alimentado con VM a 12 V desde la fuente con límite de 0,3 A, mueve las fases a, b y c del motor 2804 (12N14P, p = 7, 5 ohmios y 1,5 mH), que lleva un imán diametral en el eje. El campo del imán llega al AS5600 (12 bits, dirección 0x36, filtro SF = 11 de 0,286 ms), que habla con el ATmega por I2C a 400 kHz en PC4 (SDA) y PC5 (SCL).](figures/28-gimbal-wiring.svg "El montaje: el ATmega cierra el lazo con el ángulo que lee del AS5600")

## Las medidas esperadas

Lo esperado sale de los cálculos de este apartado y de las simulaciones de la Solución (el motor simulado en C y el firmware en simavr); nada está medido.

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Resistencia entre dos fases, motor parado | 10 Ω (2·Rs) | ±10 %, y las tres parejas iguales al 2 % |
| Tensión media de las fases durante la alineación (multímetro en DC) | 7,48 V, 4,52 V y 4,52 V | ±0,15 V |
| Corriente de la fuente durante la alineación | 0,10 A | 0,08–0,13 A |
| Frecuencia de SCL | 400 kHz | ±1 % (cristal de 16 MHz) |
| Duración de una lectura del ángulo en el bus | 90 µs de datos (36 pulsos de reloj) | algo más con START, START repetido y STOP |
| Giro del sensor en la calibración | ±585 cuentas (1/7 de vuelta) | el firmware acepta de 527 a 644 |
| Un cuarto de vuelta pedido con `+` | 90° | ±1° |
| Velocidad máxima en el movimiento | 30 rad/s (unos 290 rpm) | la limita el firmware |
| Un empujón de 5 mN·m en el eje | se desvía unos 20° y vuelve | depende de la fricción real |
| Escalón de velocidad a 20 rad/s (solo en la simulación) | 90 % en 15,5 ms, pico de 23,7 rad/s | — |

Las constantes del firmware, en sus unidades enteras. El ángulo del AS5600 va en cuentas (4096 por vuelta) y se lee cada Ts = 0,5 ms, así que una cuenta por periodo son 3,07 rad/s: demasiado gruesa para un lazo de velocidad, de modo que la velocidad se guarda multiplicada por 16 y una unidad son 0,192 rad/s. Las tensiones van en milivoltios y las corrientes en miliamperios. Cada ganancia se multiplica por una potencia de 2 (Q8, Q14, Q16) para que la cuenta sea una multiplicación y un desplazamiento:

```python
import math

RS, LS, LAM, P, J = 5.0, 1.5e-3, 0.0045, 7, 3e-6
KT = 1.5 * P * LAM
TS = 0.5e-3
UNIDAD = 2 * math.pi / 4096 / TS / 16              # rad/s por unidad de velocidad
print(round(UNIDAD, 4), round(KT, 5))  # => 0.1917 0.04725

print(round(P * LAM * UNIDAD * 1000 * 256), round(LS * P * UNIDAD * 16384))  # => 1546 33
kp = J * 100 / KT                                  # A por rad/s, para ωc = 100 rad/s
print(round(kp * 1000, 2), round(kp * 1000 * UNIDAD * 256), round(kp * 1000 * UNIDAD * TS / 0.040 * 65536))  # => 6.35 312 997
print(round(20 * 2 * math.pi / 4096 / UNIDAD * 256), int(30 / UNIDAD))  # => 41 156
```

Por orden: la unidad de velocidad y Kt; la prealimentación de la fuerza contraelectromotriz (p·λm·ω, 6,04 mV por unidad, 1546 en Q8) y la del desacoplo (ωe·Ls, en Q14); el PI de velocidad para un cruce de 100 rad/s con Ti = 40 ms (6,35 mA por rad/s); y el lazo de posición con 20 s⁻¹ de ganancia y la velocidad limitada a 30 rad/s.

La alineación, el bus y el retraso del sensor:

```python
import math

RS = 5.0
v = [2000, -1000, -1000]                           # vd = 2 V con el ángulo en 0: mV de fase
cero = -((max(v) + min(v)) >> 1)
ocr = [128 + (((x + cero) * 87) >> 12) for x in v]
print(ocr, [round(12 * o / 255, 2) for o in ocr])  # => [159, 96, 96] [7.48, 4.52, 4.52]
ia = (12 * (ocr[0] - ocr[1]) / 255) * 2 / 3 / RS   # la tensión de fase real, con la cuantificación
print(round(ia, 3), round(1.5 * RS * ia**2, 2), round(1.5 * RS * ia**2 / 12, 3))  # => 0.395 1.17 0.098
print(round(4096 / 7), round(4096 / 7 * 0.9), round(4096 / 7 * 1.1))  # => 585 527 644
bits = 4 * 9                                        # dirección, registro, dirección y dos datos
print(bits / 400e3 * 1e6, round(1832 / 16, 1))  # => 90.0 114.5
print(round(0.8473 * 4.7e3 * 50e-12 * 1e9), round((5 - 0.4) / 3e-3))  # => 199 1533
print(round(2.2e-3 * 100 * 7 * 180 / math.pi), round(0.286e-3 * 100 * 7 * 180 / math.pi, 1))  # => 88 11.5
```

Con 2 V en el eje d y el ángulo en 0°, la fase a lleva 2 V y las otras dos −1 V; la secuencia cero min-max las sube 0,5 V (capítulo 21) y los ciclos de trabajo quedan en 159, 96 y 96 de 255: 7,48 V y 4,52 V de media, lo que lee el multímetro en cada salida. La cuantificación del PWM deja la tensión de fase en 1,976 V: 0,395 A en la fase a y 1,17 W en el cobre, unos 0,1 A de la fuente. El DRV8313 pone en serie sus transistores (0,24 Ω típicos cada uno, según su hoja): unos miliamperios menos. Después, la ventana de la calibración (585 cuentas ±10 %), la lectura del ángulo (36 bits a 400 kHz son 90 µs; simavr tarda 114,5 µs con las órdenes del ATmega), las *pull-ups* (con 4,7 kΩ y 50 pF de bus, 199 ns de subida, dentro de los 300 ns que permite el modo rápido de I2C; no deben bajar de 1,5 kΩ para que el ATmega pueda tirar de la línea con 3 mA) y el motivo del filtro rápido del AS5600: con el de fábrica (SF = 00, 2,2 ms de respuesta), a 100 rad/s el ángulo llega 88° eléctricos tarde; con SF = 11, 11,5°, a cambio de más ruido (0,043° eficaces en lugar de 0,015°).

## Etapa 1: el sensor por el bus

Monta el AS5600 sin el motor conectado al puente y escribe las funciones del bus y del sensor. El AS5600 se lee con la lectura aleatoria de siempre: START, dirección 0x36 con escritura, el número de registro, START repetido, dirección con lectura y dos bytes (ACK en el primero, NACK en el último), STOP. Los registros que hacen falta, de la hoja: STATUS en 0x0B (bit 5, MD, imán detectado; bit 4, ML, demasiado débil; bit 3, MH, demasiado fuerte), RAW ANGLE en 0x0C (los 4 bits altos) y 0x0D, y CONF en 0x07 y 0x08, cuyo campo SF (bits 9:8) elige el filtro.

Conviene separar el sensor del bus: que `as5600.h` llame a cuatro funciones (`i2c_inicio`, `i2c_escribir`, `i2c_leer`, `i2c_parar`) que en el ATmega da el TWI y en el PC, un bus de mentira con los registros del sensor. Así pruebas el protocolo sin hardware y, con el hardware, compruebas en el osciloscopio lo mismo que la prueba: 36 pulsos de SCL a 400 kHz por cada lectura.

Lo que debes ver: STATUS con MD a 1 y ML y MH a 0, y el ángulo cambiando de 0 a 4095 al girar el eje a mano (creciente en el sentido de las agujas del reloj mirando el chip desde arriba, con DIR a masa). Si STATUS dice que el imán está débil, acércalo; si fuerte, aléjalo.

<details class="ej" markdown="1">
<summary>Pista: por qué no leer el ángulo con dos lecturas de un byte</summary>

Porque entre las dos el ángulo puede cambiar. Si lees el byte alto con el eje en 0x0FF (255) y, antes de leer el bajo, el eje pasa a 0x100, te quedas con 0x000 o 0x1FF según el orden: un salto de media vuelta de byte. Leyendo los dos en la misma transacción, el AS5600 entrega un valor coherente. Y fíjate en el detalle de la hoja: en ANGLE, RAW ANGLE y MAGNITUDE el puntero no avanza más allá del byte bajo, vuelve al alto, para que puedas releer sin volver a escribir el registro (la usarás en «Para ir más allá»).
</details>

<details class="ej" markdown="1">
<summary>Pista: qué hacer si el sensor no contesta</summary>

Que la función lo diga en vez de devolver basura: si no hay ACK en la dirección, devuelve −1 (el ángulo válido va de 0 a 4095, así que no hay ambigüedad) y que el firmware apague el puente. Y que la espera de TWINT tenga un límite: un bus con SDA cortocircuitada a masa deja el TWI esperando para siempre, y un lazo de control colgado con el puente encendido es lo peor que puede pasar.
</details>

## Etapa 2: el vector a mano y la calibración

Conecta el motor y mide primero la resistencia entre cada pareja de fases con el puente deshabilitado: tres valores iguales de unos 10 Ω. Uno más alto delata una soldadura mala en el motor, y una fase abierta, la avería del capítulo 25.

Escribe `foc_tensiones`: recibe vd y vq en milivoltios y el ángulo eléctrico en 16 bits (65.536 son una vuelta eléctrica, y el desbordamiento da la vuelta solo), hace la Park inversa con la tabla de senos del capítulo 21, la Clarke inversa, la secuencia cero min-max y la conversión a ciclos de trabajo (128 en el centro, 255 son 12 V). Con vd = 2000 y el ángulo en 0, mide con el multímetro la tensión media de las tres salidas y la corriente de la fuente: los valores de la tabla. El rotor salta a una posición y se queda clavado: cada 1/7 de vuelta hay una posición de equilibrio, una por par de polos.

Después, la **calibración**, que tiene que contestar a dos preguntas: dónde está el cero eléctrico en la escala del sensor y si el sensor cuenta en el mismo sentido que el ángulo eléctrico. El procedimiento:

1. Alinear: vd = 2 V con el ángulo en 0 durante 0,5 s (1000 periodos) y guardar la lectura como `cero`.
2. Girar el vector una vuelta eléctrica entera en 1 s, despacio para que el rotor lo siga como un paso a paso.
3. Medir cuánto ha girado el sensor: unas +585 cuentas si cuenta en el sentido eléctrico (`dir = +1`), unas −585 si cuenta al revés (`dir = −1`). Cualquier otra cosa (el eje no gira, el motor no tiene 7 pares, el imán está suelto) es un fallo, y el firmware se niega a seguir.

<details class="ej" markdown="1">
<summary>Pista: el ángulo eléctrico con el sensor</summary>

θe = p·(lectura − cero) en cuentas del sensor, y en las unidades de 16 bits de la tabla, multiplicado otra vez por 65.536/4096 = 16: θe = (lectura − cero)·112, en aritmética de 16 bits sin signo. Como 4096·16 = 65.536, la vuelta mecánica completa son exactamente siete vueltas eléctricas y el desbordamiento las descarta sin una sola operación de módulo (es la cuenta del capítulo 18). Con `dir = −1`, cambia el signo del resultado. Ojo en el ATmega: `int` tiene 16 bits, y una resta de `uint16_t` que se promociona a `int` puede volverse negativa y desbordar al multiplicar; haz las conversiones explícitas.
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué girar despacio en la calibración</summary>

Porque el rotor solo sigue al vector si el par de alineación (que crece con el seno del ángulo entre el vector y el imán) vence a la inercia y la fricción. Una vuelta eléctrica en 1 s son 0,9 rad/s mecánicos: con 0,4 A, sobra. Si girases deprisa, el rotor se quedaría atrás o saltaría un polo y la cuenta final no sería 585. Y el giro de la vuelta entera, en lugar de un pequeño empujón, también comprueba los pares de polos: con un motor de 6 pares saldrían 683 cuentas, fuera de la ventana.
</details>

## Etapa 3: el lazo de velocidad en tensión

Sin sensores de corriente, el FOC es en tensión (capítulo 24): el PI de velocidad pide una corriente iq y la tensión que la produciría sale del modelo del motor,

vq = Rs·iq + ωe·λm, vd = −ωe·Ls·iq,

aplicada con el ángulo medido. Con este motor funciona bien porque la resistencia manda: a 30 rad/s, ωe·Ls es el 6 % de Rs, y el término de desacoplo es pequeño. Lo que se pierde es la exactitud del par (un motor 50 K más caliente da un 16 % menos de corriente, capítulo 24) y la protección: nadie mide la corriente, así que el firmware la limita en la consigna (±400 mA) y confía en el modelo. El límite de la fuente es la red de seguridad real.

El lazo de velocidad corre en cada periodo de 0,5 ms. La velocidad se estima con la diferencia de dos lecturas (con el salto de 4095 a 0 resuelto con aritmética modular), filtrada con una media exponencial de 1/8, porque el ruido del AS5600 con el filtro rápido es de 0,5 cuentas eficaces y la diferencia lo multiplica. Ese filtro (3,7 ms de constante de tiempo) y los retrasos (el del sensor, el del bus y el medio periodo del PWM sostenido) deciden el cruce del lazo. El capítulo 24 cruza en unos 190 rad/s con un encoder que no necesita filtro; aquí:

```python
import cmath
import math

J, KT, TS = 3e-6, 0.04725, 0.5e-3
TAU = -TS / math.log(7 / 8)                        # la media exponencial con 1/8
RETARDO = 0.286e-3 + 0.11e-3 + TS / 2 + TS / 2     # sensor, I2C, PWM sostenido, derivada
print(round(TAU * 1000, 2), round(RETARDO * 1000, 2))  # => 3.74 0.9


def margen(wc):
    kp, ti = J * wc / KT, 4 / wc

    def lazo(w):
        s = 1j * w
        return kp * (1 + 1 / (ti * s)) * KT / (J * s) / (TAU * s + 1) * cmath.exp(-s * RETARDO)

    w = 1.0
    while abs(lazo(w)) > 1:                        # el cruce de verdad, con el filtro dentro
        w *= 1.001
    return round(w), round(180 + math.degrees(cmath.phase(lazo(w))))

print(margen(100), margen(200), margen(400))  # => (97, 51) (174, 32) (288, 9)
```

Con 100 rad/s pedidos, el lazo cruza en 97 rad/s con 51° de margen; con 200 rad/s, 32°, y con 400 rad/s, 9°: oscilaría. Por eso el cruce de 100 rad/s, la mitad que en el capítulo 24 y en el simulador del capítulo 26.

Compensa también el retraso en el ángulo: entre la lectura y el centro del periodo en que se aplica la tensión, el rotor avanza; sumar a la lectura una velocidad por periodo (en cuentas, w16/16) adelanta el ángulo lo que el rotor va a girar.

<details class="ej" markdown="1">
<summary>Pista: el sesgo de los desplazamientos</summary>

En C, `x >> 3` con x negativa redondea hacia −∞: −3 >> 3 es −1, pero 3 >> 3 es 0. Si el filtro de velocidad es `w += (x − w) >> 3`, con w entre −7 y 0 y x = 0 el incremento es 0 o −1 y w se queda atascado en valores negativos: el lazo ve una velocidad de −0,6 rad/s con el eje quieto, y el de posición nunca llega. Guarda el estado del filtro con tres bits más de resolución y redondea al sacar el valor (sumando la mitad antes de desplazar). Es un error que las pruebas en el PC con el motor simulado encuentran en segundos, y en la mesa costaría una tarde.
</details>

<details class="ej" markdown="1">
<summary>Pista: la protección contra el bloqueo</summary>

Si el PI pide el máximo de corriente durante medio segundo y el rotor no se mueve, algo va mal: el eje está trabado o el sentido es el contrario y la realimentación es positiva. Con el FOC en tensión el motor sigue disipando 1,2 W, que en un 2804 sin ventilación es mucho. Apaga y di por qué: el firmware cuenta los periodos con iq en el límite y la velocidad por debajo de 1 rad/s, y a los 1000 pasa a fallo.
</details>

## Etapa 4: el lazo de posición

Por encima del lazo de velocidad, uno de posición proporcional: la consigna de velocidad es 20 s⁻¹ por el error de posición, limitada a ±30 rad/s. La posición se acumula con las mismas diferencias que dan la velocidad, así que sigue contando más allá de una vuelta. No hace falta integral en el lazo de posición: la del lazo de velocidad ya mantiene la corriente que haga falta para sostener una carga con el eje quieto.

El firmware acepta cuatro órdenes por la UART, sin esperar (mira RXC0 y sigue): `+` y `-` mueven la consigna un cuarto de vuelta (1024 cuentas), `0` vuelve al origen e `i` imprime posición, consigna y corriente. Imprimir a 9600 bit/s bloquea el lazo unos 25 ms: con el eje quieto no pasa nada, porque la tensión se queda como estaba, pero no lo hagas en marcha.

Lo que debes ver: tras la calibración, `calibrado: dir 1, cero …` por la UART y el eje quieto y firme; con `+`, un cuarto de vuelta exacto sobre el transportador, rápido al principio y más despacio al final (la simulación llega a 1° de la consigna en unos 0,3 s), sin pasarse; con el dedo, notarás que cede unos grados y vuelve.

<details class="ej" markdown="1">
<summary>Pista: por qué el eje se para a medio grado y no en el valor exacto</summary>

Porque cerca de la consigna, la corriente que pide el lazo es de pocos miliamperios y la tensión, de pocos milivoltios, y el PWM de 8 bits solo tiene escalones de 12 V/255 = 47 mV: por debajo de 10 mA, la tensión aplicada es cero o un escalón entero. La fricción del motor real (y el *cogging*, que el modelo no tiene) se suma. El resultado es una zona muerta de unas cuentas: en la simulación, el eje se queda a 0,3° de la consigna. Para un gimbal sobra; para hacerlo mejor, haría falta más resolución de PWM (los 10 bits del Timer1 servirían para dos fases, pero no para la tercera, que va en el Timer2 de 8 bits).
</details>

## Etapa 5: el presupuesto de ciclos

Todo tiene que caber en 0,5 ms: 8000 ciclos a 16 MHz. La prueba en simavr de la Solución mide cada parte con el Timer1 contando ciclos: la lectura del ángulo por el bus, 1832; `foc_paso` en marcha, 1710 como mucho; durante la calibración, 1100. Quedan unos 4400 ciclos libres. Y el firmware completo, en simavr, termina su trabajo como muy tarde en la cuenta 45 de las 125 del Timer0 (180 µs de 500) mientras calibra.

![Tres barras horizontales sobre una escala de 0 a 8000 ciclos de reloj, el periodo de 0,5 ms del lazo. En marcha: lectura I2C de 1832 ciclos y foc_paso de 1710, con 4456 libres. Calibrando: 1832 de I2C y 1100 de cálculo, con 5068 libres. Con divisiones: 1832 de I2C y 4137 de un foc_paso que divide entre 127, con 2031 libres.](figures/28-cycle-budget.svg "El presupuesto del periodo de 0,5 ms, medido en simavr")

La tercera barra es la lección de esta etapa. La primera versión del firmware dividía entre 127 (para quitar la escala de la tabla de senos) y entre 2 (en la Clarke inversa y la secuencia cero): `foc_paso` costaba 4137 ciclos, porque el ATmega no tiene instrucción de división y la de 32 bits es una función de la biblioteca de varios cientos de ciclos (cuatro divisiones explican los 2400 de diferencia). Sustituir /127 por ·129 >> 14 (129/16.384 = 1/127,0) y /2 por >> 1 bajó el coste a 1710. Los desplazamientos de números negativos redondean hacia abajo en lugar de hacia cero: medio milivoltio de diferencia, irrelevante aquí.

<details class="ej" markdown="1">
<summary>Pista: cómo medir el presupuesto en la placa real</summary>

Con un pin libre (PB0, por ejemplo) a 1 al empezar el periodo y a 0 al terminar, y el osciloscopio en ese pin: el ancho del pulso es el tiempo de trabajo, y su variación, la fluctuación. Es la técnica del capítulo 19 de *Electrónica digital*, y en la mesa da lo que simavr no puede: el tiempo del bus I2C real, con sus flancos y el START repetido.
</details>

## Avería

Alguien ha «mejorado» el firmware: para no esperar 1,5 s de calibración en cada arranque, guarda `cero` y `dir` en la EEPROM la primera vez y los recupera después. Funciona durante semanas. Un día se desmonta el gimbal para limpiarlo y, al volver a montarlo, el motor da un salto de unos grados al arrancar, se queda clavado y, poco más de medio segundo después, la UART dice `fallo a los … ms: bloqueado`. Durante ese medio segundo, la fuente marca unos 0,1 A, y con la orden `i` (si se quita la protección) la corriente sale en −400 mA, el límite, con la posición quieta. El sensor responde, STATUS dice que el imán está bien y la resistencia entre fases da 10 Ω en las tres parejas.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Al volver a montar, se han cruzado dos de los tres cables del motor. Cambiar dos fases invierte el sentido del campo giratorio: el ángulo eléctrico real corre al revés respecto al del sensor, y el `dir` guardado ya no es el bueno. El firmware aplica la tensión «en el eje q» de un ángulo que no es el del rotor: el par empuja hacia el lado en el que el error crece, el PI pide más corriente y el rotor se queda en el punto en que el vector aplicado tira de él hacia sí mismo, alineado, sin par neto. Es la realimentación positiva del capítulo 24, que en *Señales y control* (capítulo 28) embalaba un motor de continua y aquí lo bloquea, porque un síncrono no puede embalarse sin un ángulo correcto.

Las pistas que lo descartan todo lo demás: las resistencias iguales excluyen una fase abierta (que en el capítulo 25 daba un motor que se arrastraba), el sensor responde y ve el imán, y la corriente en el límite con el eje quieto es justo lo que vigila la protección. La prueba en el PC lo reproduce: con la calibración vieja y dos fases cruzadas, fallo por bloqueo a los 571 ms; recalibrando, `dir` pasa a −1 y el eje vuelve a obedecer, pero gira en el sentido contrario al de antes para la misma orden, porque el sentido positivo lo deciden los cables. La lección: una calibración guardada tiene que comprobarse en cada arranque (un pequeño giro en el sentido positivo, mirando hacia dónde va el sensor, cuesta 100 ms), y la protección contra el bloqueo es la que salvó el motor.
</details>

## Para ir más allá

- **Releer sin escribir el registro.** Con el puntero del AS5600 en RAW ANGLE, una lectura de dos bytes deja el puntero otra vez en el byte alto: basta START, dirección con lectura y dos bytes, 27 pulsos de reloj en lugar de 36. Mide cuántos ciclos ahorras en simavr.
- **Medir la corriente.** Con resistencias de 0,1 Ω en PGND1–PGND3 del DRV8313 y un amplificador (capítulo 26 de *Electrónica analógica*), el ADC puede leer dos corrientes. A 2 kHz no da para un lazo de corriente como el del capítulo 24, pero sí para corregir Rs en marcha: compara la corriente medida con la que predice el modelo y ajusta la resistencia del firmware.
- **Más resolución de PWM.** Pasa el Timer1 a 9 bits (fase correcta con TOP = 511, 15,7 kHz) y mira si desaparece la zona muerta de la etapa 4. El Timer2 se queda en 8 bits: tendrás que buscar cómo repartir las fases.
- **Estabilizar de verdad.** Un gimbal real mide la inclinación con un giróscopio y mueve el motor para compensarla: la consigna de posición sale de un acelerómetro y un giróscopio por I2C en el mismo bus. Es el lazo de posición de este proyecto con otro lazo por encima.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa: las pruebas en el PC, el firmware y su simulación en simavr</summary>

La lógica está en dos cabeceras que no saben en qué máquina corren: `as5600.h` (el sensor sobre las cuatro funciones del bus) y `foc.h` (la calibración, los lazos y la modulación). En el PC las pruebas les dan un bus de mentira y un motor simulado; en el ATmega, el TWI y el inversor. Como cada comprobador trabaja en su propio directorio, los ficheros comunes van dos veces: primero para el PC (```` ```c ````) y después para el ATmega (```` ```avr ````). La tabla de senos es la del capítulo 21; en el PC, `pgm_read_byte` es una lectura normal:

```c
// archivo: avr/pgmspace.h
// avr/pgmspace.h de mentira para el PC: la flash es memoria normal.
#ifndef PGMSPACE_PC_H
#define PGMSPACE_PC_H
#include <stdint.h>
#define PROGMEM
#define pgm_read_byte(p) (*(const uint8_t *)(p))
#endif
```

```c
// archivo: seno.h
// round(127·sin(2πk/256)) para k = 0…255, en la flash.
#ifndef SENO_H
#define SENO_H
#include <avr/pgmspace.h>
#include <stdint.h>
static const int8_t seno[256] PROGMEM = {
    0, 3, 6, 9, 12, 16, 19, 22, 25, 28, 31, 34, 37, 40, 43, 46,
    49, 51, 54, 57, 60, 63, 65, 68, 71, 73, 76, 78, 81, 83, 85, 88,
    90, 92, 94, 96, 98, 100, 102, 104, 106, 107, 109, 111, 112, 113, 115, 116,
    117, 118, 120, 121, 122, 122, 123, 124, 125, 125, 126, 126, 126, 127, 127, 127,
    127, 127, 127, 127, 126, 126, 126, 125, 125, 124, 123, 122, 122, 121, 120, 118,
    117, 116, 115, 113, 112, 111, 109, 107, 106, 104, 102, 100, 98, 96, 94, 92,
    90, 88, 85, 83, 81, 78, 76, 73, 71, 68, 65, 63, 60, 57, 54, 51,
    49, 46, 43, 40, 37, 34, 31, 28, 25, 22, 19, 16, 12, 9, 6, 3,
    0, -3, -6, -9, -12, -16, -19, -22, -25, -28, -31, -34, -37, -40, -43, -46,
    -49, -51, -54, -57, -60, -63, -65, -68, -71, -73, -76, -78, -81, -83, -85, -88,
    -90, -92, -94, -96, -98, -100, -102, -104, -106, -107, -109, -111, -112, -113, -115, -116,
    -117, -118, -120, -121, -122, -122, -123, -124, -125, -125, -126, -126, -126, -127, -127, -127,
    -127, -127, -127, -127, -126, -126, -126, -125, -125, -124, -123, -122, -122, -121, -120, -118,
    -117, -116, -115, -113, -112, -111, -109, -107, -106, -104, -102, -100, -98, -96, -94, -92,
    -90, -88, -85, -83, -81, -78, -76, -73, -71, -68, -65, -63, -60, -57, -54, -51,
    -49, -46, -43, -40, -37, -34, -31, -28, -25, -22, -19, -16, -12, -9, -6, -3,
};
#endif
```

```c
// archivo: as5600.h
// as5600.h: el sensor magnético AS5600 por I2C (dirección 0x36), según su hoja de datos.
// Usa cuatro funciones del bus que da quien lo incluye: twi.h en el ATmega, una de mentira en el PC.
#ifndef AS5600_H
#define AS5600_H
#include <stdint.h>

uint8_t i2c_inicio(uint8_t direccion_rw);  // START (o START repetido) y dirección; 1 si hay ACK
uint8_t i2c_escribir(uint8_t dato);        // 1 si hay ACK
uint8_t i2c_leer(uint8_t ack);             // ack = 1 si se van a leer más bytes
void i2c_parar(void);

#define AS5600_DIR 0x36
#define AS5600_CONF_H 0x07                 // CONF(13:8): WD, FTH(2:0), SF(1:0)
#define AS5600_ESTADO 0x0B                 // MD (bit 5), ML (bit 4), MH (bit 3)
#define AS5600_CRUDO 0x0C                  // RAW ANGLE(11:8) y, en 0x0D, RAW ANGLE(7:0)
#define AS5600_MD 0x20
#define AS5600_ML 0x10
#define AS5600_MH 0x08

typedef enum { AS_BIEN, AS_NO_RESPONDE, AS_SIN_IMAN, AS_IMAN_DEBIL, AS_IMAN_FUERTE } as_estado_t;

// Lectura aleatoria: dirección + registro, START repetido, dirección de lectura y n bytes.
static inline uint8_t as5600_leer(uint8_t reg, uint8_t *dato, uint8_t n) {
    if (!i2c_inicio(AS5600_DIR << 1) || !i2c_escribir(reg) || !i2c_inicio((AS5600_DIR << 1) | 1)) {
        i2c_parar();
        return 0;
    }
    for (uint8_t k = 0; k < n; k++) dato[k] = i2c_leer(k + 1 < n);
    i2c_parar();
    return 1;
}

// Ángulo crudo de 12 bits (0–4095) o -1 si el sensor no responde.
static inline int16_t as5600_crudo(void) {
    uint8_t b[2];
    if (!as5600_leer(AS5600_CRUDO, b, 2)) return -1;
    return (int16_t)(((b[0] & 0x0F) << 8) | b[1]);
}

static inline as_estado_t as5600_estado(void) {
    uint8_t e;
    if (!as5600_leer(AS5600_ESTADO, &e, 1)) return AS_NO_RESPONDE;
    if (!(e & AS5600_MD)) return AS_SIN_IMAN;
    if (e & AS5600_ML) return AS_IMAN_DEBIL;
    if (e & AS5600_MH) return AS_IMAN_FUERTE;
    return AS_BIEN;
}

// Filtro lento en 2x (SF = 11): 0,286 ms de respuesta en lugar de los 2,2 ms de fábrica.
// Se escribe solo el byte alto de CONF; sin la orden BURN, se pierde al apagar.
static inline uint8_t as5600_filtro_rapido(void) {
    uint8_t bien = i2c_inicio(AS5600_DIR << 1) && i2c_escribir(AS5600_CONF_H) && i2c_escribir(0x03);
    i2c_parar();
    return bien;
}
#endif
```

```c
// archivo: foc.h
// foc.h: FOC en modo tensión del PMSM de referencia con el AS5600, cada 0,5 ms (2 kHz).
// La misma lógica en el PC (con el motor y el sensor simulados) y en el ATmega.
// Unidades: ángulo del sensor en cuentas (4096 por vuelta); velocidad en cuentas por periodo,
// por 16 (1 = 0,192 rad/s); corriente en mA; tensiones en mV; ángulo eléctrico en 16 bits.
#ifndef FOC_H
#define FOC_H
#include <stdint.h>
#include "seno.h"

#define PARES 7
#define R_MV_MA 5             // Rs = 5 Ω: 5 mV por mA
#define KE_Q8 1546            // p·λm·ω: 6,04 mV por unidad de velocidad, por 256
#define KL_Q14 33             // ωe·Ls: 0,00201 mV por mA y unidad de velocidad, por 16384
#define V_MAX 6928            // 12/√3 V: el límite lineal con la secuencia cero
#define IQ_MAX 400            // mA
#define KP_Q8 312             // PI de velocidad: 1,22 mA por unidad, por 256 (ωc = 100 rad/s)
#define KI_Q16 997            // Kp·Ts/Ti con Ti = 40 ms, por 65536
#define KPOS_Q8 41            // posición: 0,16 unidades por cuenta (20 s⁻¹), por 256
#define W_MAX 156             // 30 rad/s
#define V_ALINEA 2000         // mV en el eje d para calibrar (0,4 A)
#define RAIZ3_2_Q15 28378     // √3/2
#define GIRO_MIN 527          // una vuelta eléctrica son 4096/7 = 585 cuentas: ±10 %
#define GIRO_MAX 644
#define BLOQUEO 1000          // 0,5 s con iq en el límite y el rotor quieto: fallo

typedef enum { APAGADO, CALIBRANDO, VELOCIDAD, POSICION, FALLO } modo_t;
typedef enum { SIN_FALLO, FALLO_SENSOR, FALLO_BLOQUEO } fallo_t;

typedef struct {
    modo_t modo;
    fallo_t fallo;
    int8_t dir;               // +1 si el ángulo del sensor crece con el eléctrico
    uint16_t cero;            // lectura del sensor con el rotor en 0° eléctricos
    uint16_t ultimo;          // lectura anterior
    uint16_t pasos;           // contador de la calibración y del bloqueo
    uint16_t th_cal;          // ángulo del vector durante la calibración
    int32_t pos, pos_ref;     // posición desenrollada y consigna, en cuentas
    int32_t wf;               // estado del filtro de velocidad (w16 por 8)
    int16_t w16, w16_ref;     // velocidad medida (filtrada) y consigna
    int32_t integral;         // integral del PI de velocidad, mA en Q16
    int16_t iq, vd, vq;       // lo aplicado
    uint8_t ocr[3];           // ciclos de trabajo de las fases a, b y c
} foc_t;

static inline int16_t foc_seno(uint8_t i) { return (int8_t)pgm_read_byte(&seno[i]); }
static inline int32_t foc_acotar(int32_t x, int32_t lo, int32_t hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

// vd y vq (mV) en los ejes del ángulo th -> tres ciclos de trabajo con la secuencia cero min-max.
static inline void foc_tensiones(foc_t *f, int16_t vd, int16_t vq, uint16_t th) {
    uint8_t i = th >> 8;
    int32_t s = foc_seno(i), c = foc_seno((uint8_t)(i + 64));
    int32_t alfa = ((vd * c - vq * s) * 129) >> 14;            // 129/16384 ≈ 1/127, sin dividir
    int32_t beta = ((vd * s + vq * c) * 129) >> 14;
    int32_t b3 = (beta * RAIZ3_2_Q15) >> 15;
    int32_t v[3] = {alfa, -(alfa >> 1) + b3, -(alfa >> 1) - b3};
    int32_t mx = v[0], mn = v[0];
    for (uint8_t k = 1; k < 3; k++) {
        if (v[k] > mx) mx = v[k];
        if (v[k] < mn) mn = v[k];
    }
    int32_t cero = -((mx + mn) >> 1);
    for (uint8_t k = 0; k < 3; k++)
        f->ocr[k] = (uint8_t)foc_acotar(128 + (((v[k] + cero) * 87) >> 12), 0, 255);  // 255/12000
    f->vd = vd;
    f->vq = vq;
}

static inline void foc_calibrar(foc_t *f, uint16_t crudo) {
    f->modo = CALIBRANDO;
    f->pasos = 0;
    f->th_cal = 0;
    f->ultimo = crudo;
}

// Calibración: 0,5 s alineado en 0°, una vuelta eléctrica en 1 s y, al final, el sentido.
static inline void foc_paso_calibrar(foc_t *f, uint16_t crudo) {
    f->pasos++;
    if (f->pasos == 1000) f->cero = crudo;
    if (f->pasos > 1000 && f->th_cal < 65535 - 33) f->th_cal += 33;
    if (f->pasos == 3000) {
        int16_t giro = (int16_t)((uint16_t)(crudo - f->cero + 2048) & 4095) - 2048;
        if (giro >= GIRO_MIN && giro <= GIRO_MAX) f->dir = 1;
        else if (giro <= -GIRO_MIN && giro >= -GIRO_MAX) f->dir = -1;
        else f->fallo = FALLO_SENSOR;          // ni 4096/7 ni −4096/7: no gira o no es p = 7
        f->modo = f->fallo ? FALLO : POSICION;
        f->pasos = 0;
        f->ultimo = crudo;
        f->pos = f->pos_ref = 0;
        f->w16 = 0;
        f->wf = 0;
        f->integral = 0;
        foc_tensiones(f, 0, 0, 0);
        return;
    }
    foc_tensiones(f, V_ALINEA, 0, f->th_cal);
}

// Un periodo del control con la lectura del sensor (0–4095).
static inline void foc_paso(foc_t *f, uint16_t crudo) {
    if (f->modo == CALIBRANDO) {
        foc_paso_calibrar(f, crudo);
        return;
    }
    int16_t delta = f->dir * ((int16_t)((uint16_t)(crudo - f->ultimo + 2048) & 4095) - 2048);
    f->ultimo = crudo;
    f->pos += delta;
    f->wf += delta * 16 - (f->wf >> 3);                       // media exponencial, 4 ms
    f->w16 = (int16_t)((f->wf + 4) >> 3);                     // redondeada, sin sesgo
    if (f->modo != VELOCIDAD && f->modo != POSICION) {
        f->iq = 0;
        foc_tensiones(f, 0, 0, 0);
        return;
    }
    if (f->modo == POSICION)
        f->w16_ref = (int16_t)foc_acotar(((f->pos_ref - f->pos) * KPOS_Q8 + 128) >> 8, -W_MAX, W_MAX);
    int32_t e = f->w16_ref - f->w16;
    int32_t p = (KP_Q8 * e) >> 8, candidata = f->integral + KI_Q16 * e;
    int32_t iq = p + (candidata >> 16);
    if (iq > IQ_MAX || iq < -IQ_MAX)                          // pinza: no integra hacia fuera
        iq = foc_acotar(p + (f->integral >> 16), -IQ_MAX, IQ_MAX);
    else
        f->integral = candidata;
    f->iq = (int16_t)iq;
    if ((iq == IQ_MAX || iq == -IQ_MAX) && f->w16 > -5 && f->w16 < 5) {
        if (++f->pasos == BLOQUEO) {           // empuja con todo y no se mueve
            f->modo = FALLO;
            f->fallo = FALLO_BLOQUEO;
            f->iq = 0;
            foc_tensiones(f, 0, 0, 0);
            return;
        }
    } else {
        f->pasos = 0;
    }
    int32_t vq = R_MV_MA * iq + (((int32_t)f->w16 * KE_Q8) >> 8);
    int32_t vd = -(((int32_t)f->w16 * iq * KL_Q14) >> 14);
    vq = foc_acotar(vq, -V_MAX, V_MAX);
    uint16_t adelanto = (uint16_t)(f->dir * (f->w16 >> 4));     // un periodo de retraso
    uint16_t th = (uint16_t)((uint16_t)(crudo + adelanto - f->cero) * (uint16_t)(PARES * 16));
    if (f->dir < 0) th = (uint16_t)-th;                        // 4096 · 16 = 65536: da la vuelta solo
    foc_tensiones(f, (int16_t)vd, (int16_t)vq, th);
}
#endif
```

La planta: el PMSM de referencia con el modelo dq del capítulo 26 (Euler con pasos de 5 µs, cien por periodo), el inversor promediado (cada fase da 12 V·OCR/255 de media, y con `cruzadas` se intercambian b y c), y un AS5600 que entrega el ángulo de hace 0,286 ms, con ruido de 0,043° eficaces, en 12 bits, a través de un bus que anota cada operación (`S6C` es START con la dirección 0x36 de escritura; `W`, un byte escrito; `R+` y `R-`, un byte leído con ACK o NACK; `P`, STOP):

```c
// archivo: planta.h
// planta.h: el PMSM de referencia, el inversor promediado y un AS5600 de mentira con su bus I2C.
#ifndef PLANTA_H
#define PLANTA_H
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define DOS_PI 6.283185307179586
typedef struct {
    double id, iq, w, th;      // corrientes dq, velocidad y ángulo mecánicos
    double carga;              // par de carga, N·m
    int cruzadas;              // 1 si las fases b y c están intercambiadas
    int sentido_sensor;        // +1 o -1: cómo está montado el imán respecto al sensor
    double cero_sensor;        // lectura del sensor con el rotor en 0° eléctricos
    uint32_t semilla;
    uint8_t reg[256];          // los registros del AS5600
    char traza[64];            // las operaciones del bus, para comprobarlas
} planta_t;

static planta_t P;

// Ruido del AS5600 (0,043° eficaces con SF = 11) con un generador lineal congruente.
static double ruido(void) {
    double u1, u2;
    P.semilla = P.semilla * 1664525u + 1013904223u;
    u1 = (P.semilla >> 8) / 16777216.0 + 1e-9;
    P.semilla = P.semilla * 1664525u + 1013904223u;
    u2 = (P.semilla >> 8) / 16777216.0;
    return sqrt(-2 * log(u1)) * cos(DOS_PI * u2);
}

// Lo que leería el sensor: el ángulo de hace 0,286 ms (su filtro), con ruido, en 12 bits.
static void planta_sensor(void) {
    double th = P.th - P.w * 0.286e-3;
    double c = P.cero_sensor + P.sentido_sensor * th / DOS_PI * 4096 + ruido() * 0.043 / 360 * 4096;
    long n = lround(c);
    uint16_t crudo = (uint16_t)(((n % 4096) + 4096) % 4096);
    P.reg[0x0C] = crudo >> 8;
    P.reg[0x0D] = crudo & 0xFF;
}

// 0,5 ms con los ciclos de trabajo dados, en pasos de 5 µs.
static void planta_avanzar(const uint8_t ocr[3]) {
    const double RS = 5.0, LS = 1.5e-3, LAM = 0.0045, J = 3e-6, B = 1e-5;
    double v[3];
    for (int k = 0; k < 3; k++) v[k] = 12.0 * ocr[k] / 255;
    if (P.cruzadas) { double t = v[1]; v[1] = v[2]; v[2] = t; }
    double alfa = (2 * v[0] - v[1] - v[2]) / 3, beta = (v[1] - v[2]) / sqrt(3);
    for (int n = 0; n < 100; n++) {
        double the = 7 * P.th, c = cos(the), s = sin(the);
        double vd = alfa * c + beta * s, vq = -alfa * s + beta * c, we = 7 * P.w;
        double did = (vd - RS * P.id + we * LS * P.iq) / LS;
        double diq = (vq - RS * P.iq - we * LS * P.id - we * LAM) / LS;
        double par = 1.5 * 7 * LAM * P.iq - B * P.w - P.carga;
        P.id += did * 5e-6;
        P.iq += diq * 5e-6;
        P.th += P.w * 5e-6;
        P.w += par / J * 5e-6;
    }
    planta_sensor();
}

// El bus I2C de mentira: solo el AS5600 en 0x36, con puntero de registro.
static uint8_t puntero, base, escribiendo;
static void anota(const char *t) { strncat(P.traza, t, sizeof P.traza - strlen(P.traza) - 1); }
uint8_t i2c_inicio(uint8_t d) {
    char t[8];
    snprintf(t, sizeof t, "S%02X ", d);
    anota(t);
    if ((d >> 1) != 0x36) return 0;
    escribiendo = 0;
    return 1;
}
uint8_t i2c_escribir(uint8_t b) {
    char t[8];
    snprintf(t, sizeof t, "W%02X ", b);
    anota(t);
    if (!escribiendo) {
        puntero = base = b;
        escribiendo = 1;
    } else {
        P.reg[puntero++] = b;
    }
    return 1;
}
uint8_t i2c_leer(uint8_t ack) {
    anota(ack ? "R+ " : "R- ");
    uint8_t b = P.reg[puntero];
    // ANGLE, RAW ANGLE y MAGNITUDE: tras el byte bajo, el puntero vuelve al alto (hoja, p. 13).
    if (base == 0x0C || base == 0x0E || base == 0x1B) puntero = puntero == base ? base + 1 : base;
    else puntero++;
    return b;
}
void i2c_parar(void) { anota("P"); }
#endif
```

Las pruebas, en el orden de las etapas: el protocolo, la calibración con el imán en los dos sentidos, el escalón de velocidad, el cuarto de vuelta, el empujón y la avería:

```c
// cc: -I.
// Las pruebas del firmware en el PC: el protocolo del AS5600, la calibración y los tres lazos.
#include "planta.h"
#include "as5600.h"
#include "foc.h"

static foc_t f;
static const double GRADOS = 57.29577951308232;

static void preparar(int sentido, double cero, int cruzadas) {
    memset(&P, 0, sizeof P);
    memset(&f, 0, sizeof f);
    P.sentido_sensor = sentido;
    P.cero_sensor = cero;
    P.cruzadas = cruzadas;
    P.semilla = 28;
    P.reg[AS5600_ESTADO] = AS5600_MD;
    P.th = 0.3;                                // el rotor, donde lo dejaron
    planta_sensor();
}

static void correr(int periodos) {
    for (int n = 0; n < periodos && f.modo != FALLO; n++) {
        int16_t crudo = as5600_crudo();
        foc_paso(&f, (uint16_t)crudo);
        planta_avanzar(f.ocr);
    }
}

static void calibrado(int sentido, double cero, int cruzadas) {
    preparar(sentido, cero, cruzadas);
    foc_calibrar(&f, (uint16_t)as5600_crudo());
    correr(3000);
}

static const char *NOMBRE[] = {"apagado", "calibrando", "velocidad", "posicion", "fallo"};
static const char *POR[] = {"", "sensor", "bloqueo"};

int main(void) {
    preparar(1, 1234, 0);
    int16_t c = as5600_crudo();
    printf("%s -> %d\n", P.traza, c);  // => S6C W0C S6D R+ R- P -> 1430
    as_estado_t bien = as5600_estado();
    P.reg[AS5600_ESTADO] = AS5600_MD | AS5600_ML;
    printf("estado %d, con el iman lejos %d\n", bien, as5600_estado());  // => estado 0, con el iman lejos 3
    P.traza[0] = 0;
    as5600_filtro_rapido();
    printf("%s CONF=%02X\n", P.traza, P.reg[AS5600_CONF_H]);  // => S6C W07 W03 P CONF=03

    calibrado(1, 1234, 0);
    printf("calibracion: %s, dir %d, cero %u\n", NOMBRE[f.modo], f.dir, f.cero);  // => calibracion: posicion, dir 1, cero 1234
    calibrado(-1, 3000, 0);
    printf("iman al reves: %s, dir %d, cero %u\n", NOMBRE[f.modo], f.dir, f.cero);  // => iman al reves: posicion, dir -1, cero 3000

    // Escalón de velocidad: 0 -> 104 unidades (20 rad/s), con el cero del sensor cerca de 4095.
    calibrado(1, 3500, 0);
    f.modo = VELOCIDAD;
    f.w16_ref = 104;
    double t90 = 0, pico = 0;
    for (int n = 1; n <= 400; n++) {
        correr(1);
        if (t90 == 0 && P.w >= 18) t90 = n * 0.5;
        if (P.w > pico) pico = P.w;
    }
    printf("velocidad: 90 %% en %.1f ms, pico %.1f rad/s, final %.2f rad/s\n", t90, pico, P.w);  // => velocidad: 90 % en 15.5 ms, pico 23.7 rad/s, final 19.88 rad/s

    // Un cuarto de vuelta en posición.
    calibrado(1, 1234, 0);
    double th0 = P.th, wmax = 0, sobre = 0;
    f.pos_ref = 1024;
    for (int n = 1; n <= 1000; n++) {
        correr(1);
        if (fabs(P.w) > wmax) wmax = fabs(P.w);
        if ((P.th - th0) * GRADOS - 90 > sobre) sobre = (P.th - th0) * GRADOS - 90;
    }
    printf("posicion: %.1f grados, sobrepico %.2f, %.1f rad/s como mucho\n", (P.th - th0) * GRADOS, sobre, wmax);  // => posicion: 89.7 grados, sobrepico 0.00, 29.1 rad/s como mucho

    // Un empujón de 5 mN·m sobre el eje parado.
    P.carga = 0.005;
    double peor = 0;
    for (int n = 1; n <= 1000; n++) {
        correr(1);
        double e = (P.th - th0) * GRADOS - 90;
        if (fabs(e) > fabs(peor)) peor = e;
    }
    printf("carga: se desvia %.1f grados y vuelve a %.1f, con iq = %d mA\n", peor, (P.th - th0) * GRADOS - 90, f.iq);  // => carga: se desvia -19.7 grados y vuelve a -0.6, con iq = 110 mA

    // La avería: dos fases cruzadas después de calibrar.
    calibrado(1, 1234, 0);
    P.cruzadas = 1;
    f.pos_ref = 1024;
    int n = 0;
    while (f.modo != FALLO && n < 4000) {
        correr(1);
        n++;
    }
    printf("fases cruzadas: %s por %s a los %.1f ms\n", NOMBRE[f.modo], POR[f.fallo], n * 0.5);  // => fases cruzadas: fallo por bloqueo a los 571.0 ms
    calibrado(1, 1234, 1);
    th0 = P.th;
    f.pos_ref = 1024;
    correr(1000);
    printf("recalibrado: dir %d, %.1f grados\n", f.dir, (P.th - th0) * GRADOS);  // => recalibrado: dir -1, -89.7 grados
    return 0;
}
```

Para el ATmega, el `uart.h` de los demás libros, la tabla y el `inversor.h` del capítulo 21, idénticos:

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
// archivo: seno.h
// round(127·sin(2πk/256)) para k = 0…255, en la flash.
#ifndef SENO_H
#define SENO_H
#include <avr/pgmspace.h>
#include <stdint.h>
static const int8_t seno[256] PROGMEM = {
    0, 3, 6, 9, 12, 16, 19, 22, 25, 28, 31, 34, 37, 40, 43, 46,
    49, 51, 54, 57, 60, 63, 65, 68, 71, 73, 76, 78, 81, 83, 85, 88,
    90, 92, 94, 96, 98, 100, 102, 104, 106, 107, 109, 111, 112, 113, 115, 116,
    117, 118, 120, 121, 122, 122, 123, 124, 125, 125, 126, 126, 126, 127, 127, 127,
    127, 127, 127, 127, 126, 126, 126, 125, 125, 124, 123, 122, 122, 121, 120, 118,
    117, 116, 115, 113, 112, 111, 109, 107, 106, 104, 102, 100, 98, 96, 94, 92,
    90, 88, 85, 83, 81, 78, 76, 73, 71, 68, 65, 63, 60, 57, 54, 51,
    49, 46, 43, 40, 37, 34, 31, 28, 25, 22, 19, 16, 12, 9, 6, 3,
    0, -3, -6, -9, -12, -16, -19, -22, -25, -28, -31, -34, -37, -40, -43, -46,
    -49, -51, -54, -57, -60, -63, -65, -68, -71, -73, -76, -78, -81, -83, -85, -88,
    -90, -92, -94, -96, -98, -100, -102, -104, -106, -107, -109, -111, -112, -113, -115, -116,
    -117, -118, -120, -121, -122, -122, -123, -124, -125, -125, -126, -126, -126, -127, -127, -127,
    -127, -127, -127, -127, -126, -126, -126, -125, -125, -124, -123, -122, -122, -121, -120, -118,
    -117, -116, -115, -113, -112, -111, -109, -107, -106, -104, -102, -100, -98, -96, -94, -92,
    -90, -88, -85, -83, -81, -78, -76, -73, -71, -68, -65, -63, -60, -57, -54, -51,
    -49, -46, -43, -40, -37, -34, -31, -28, -25, -22, -19, -16, -12, -9, -6, -3,
};
#endif
```

```avr
// archivo: inversor.h
// Inversor de referencia: DRV8313 con IN1-IN3 en OC1A, OC1B y OC2A (phase correct, 31,37 kHz),
// EN1-EN3 en PD5-PD7, nSLEEP en PD4, nRESET en PD3 y nFAULT en PD2 (INT0).
#ifndef INVERSOR_H
#define INVERSOR_H
#include <avr/interrupt.h>
#include <avr/io.h>
#include <util/delay.h>
#include "seno.h"

#define INV_EN (_BV(PD5) | _BV(PD6) | _BV(PD7))
#define INV_AMP_MAX 147                    // 2/√3 · 128: el límite lineal con secuencia cero

static volatile uint32_t inv_paso;         // f = paso · 31 372,5 / 2³² Hz (50 Hz: 6 845 104)
static volatile uint8_t inv_amp;           // amplitud en Q7: 128 es m = 1
static volatile uint8_t inv_fallo;
static uint32_t inv_fase;

static inline int16_t inv_escala(uint8_t i, uint8_t amp) {
    return ((int16_t)(int8_t)pgm_read_byte(&seno[i]) * amp) >> 7;
}

// Ciclos del periodo siguiente: tres senoides más la secuencia cero min-max.
static inline void inv_actualizar(void) {
    inv_fase += inv_paso;
    uint8_t i = inv_fase >> 24, amp = inv_amp;
    int16_t a = inv_escala(i, amp);
    int16_t b = inv_escala((uint8_t)(i + 171), amp);
    int16_t c = inv_escala((uint8_t)(i + 85), amp);
    int16_t mx = a > b ? a : b, mn = a < b ? a : b;
    if (c > mx) mx = c;
    if (c < mn) mn = c;
    int16_t cero = -(mx + mn) / 2;
    OCR1A = (uint8_t)(128 + a + cero);
    OCR1B = (uint8_t)(128 + b + cero);
    OCR2A = (uint8_t)(128 + c + cero);
}

static inline void inv_frecuencia(uint32_t paso) {
    uint8_t sreg = SREG;                   // cuatro bytes: sin interrupciones a medias
    cli();
    inv_paso = paso;
    SREG = sreg;
}

static inline void inv_amplitud(uint8_t amp) {
    inv_amp = amp > INV_AMP_MAX ? INV_AMP_MAX : amp;
}

static inline void inversor_iniciar(void) {
    DDRB |= _BV(PB1) | _BV(PB2) | _BV(PB3);
    DDRD |= _BV(PD3) | _BV(PD4) | INV_EN;  // nRESET, nSLEEP y EN a 0: puente apagado
    PORTD |= _BV(PD2);                     // pull-up de nFAULT
    GTCCR = _BV(TSM) | _BV(PSRASY) | _BV(PSRSYNC);   // preescaladores parados
    TCCR1A = _BV(COM1A1) | _BV(COM1B1) | _BV(WGM10); // phase correct de 8 bits, no invertido
    TCCR1B = _BV(CS10);                              // sin preescalado
    TCCR2A = _BV(COM2A1) | _BV(WGM20);
    TCCR2B = _BV(CS20);
    TCNT1 = 0;
    TCNT2 = 0;
    OCR1A = OCR1B = OCR2A = 128;
    GTCCR = 0;                                       // arrancan en el mismo ciclo
    EICRA = _BV(ISC01);                              // INT0 en flanco de bajada: nFAULT
    EIMSK = _BV(INT0);
    TIMSK1 = _BV(TOIE1);                             // una interrupción en cada fondo
}

static inline void inversor_habilitar(void) {
    PORTD |= _BV(PD3) | _BV(PD4);          // nRESET y nSLEEP a 1
    _delay_ms(1);                          // el DRV8313 tarda alrededor de 1 ms en despertar
    if (PIND & _BV(PD2)) PORTD |= INV_EN;  // solo si nFAULT no avisa de un fallo
}

ISR(TIMER1_OVF_vect) { inv_actualizar(); }

ISR(INT0_vect) {                           // fallo del puente: todo apagado hasta rearmar
    PORTD &= ~INV_EN;
    inv_fallo = 1;
}
#endif
```

El bus con el TWI a 400 kHz, con las esperas limitadas:

```avr
// archivo: bus.h
// bus.h: las cuatro funciones del bus que pide as5600.h, con el TWI del ATmega328P a 400 kHz.
#ifndef BUS_H
#define BUS_H
#include <avr/io.h>
#include <util/twi.h>

static inline void bus_iniciar(void) {
    TWSR = 0;                                  // preescalador 1
    TWBR = (F_CPU / 400000UL - 16) / 2;        // 400 kHz: TWBR = 12
}

// Da una orden y espera TWINT, con límite. Devuelve el estado, o 0 si TWINT no llega.
static uint8_t bus_orden(uint8_t control) {
    TWCR = control | _BV(TWINT) | _BV(TWEN);
    uint16_t vueltas = 0;
    while (!(TWCR & _BV(TWINT)))
        if (++vueltas == 2000) return 0;      // un byte a 400 kHz son 360 ciclos
    return TW_STATUS;
}

uint8_t i2c_inicio(uint8_t d) {
    uint8_t e = bus_orden(_BV(TWSTA));
    if (e != TW_START && e != TW_REP_START) return 0;
    TWDR = d;
    e = bus_orden(0);
    return e == TW_MT_SLA_ACK || e == TW_MR_SLA_ACK;
}

uint8_t i2c_escribir(uint8_t b) {
    TWDR = b;
    return bus_orden(0) == TW_MT_DATA_ACK;
}

uint8_t i2c_leer(uint8_t ack) {
    bus_orden(ack ? _BV(TWEA) : 0);
    return TWDR;
}

void i2c_parar(void) {
    TWCR = _BV(TWINT) | _BV(TWEN) | _BV(TWSTO);
    uint16_t vueltas = 0;
    while ((TWCR & _BV(TWSTO)) && ++vueltas < 2000) {}
}
#endif
```

Las mismas `as5600.h` y `foc.h` que en el PC:

```avr
// archivo: as5600.h
// as5600.h: el sensor magnético AS5600 por I2C (dirección 0x36), según su hoja de datos.
// Usa cuatro funciones del bus que da quien lo incluye: twi.h en el ATmega, una de mentira en el PC.
#ifndef AS5600_H
#define AS5600_H
#include <stdint.h>

uint8_t i2c_inicio(uint8_t direccion_rw);  // START (o START repetido) y dirección; 1 si hay ACK
uint8_t i2c_escribir(uint8_t dato);        // 1 si hay ACK
uint8_t i2c_leer(uint8_t ack);             // ack = 1 si se van a leer más bytes
void i2c_parar(void);

#define AS5600_DIR 0x36
#define AS5600_CONF_H 0x07                 // CONF(13:8): WD, FTH(2:0), SF(1:0)
#define AS5600_ESTADO 0x0B                 // MD (bit 5), ML (bit 4), MH (bit 3)
#define AS5600_CRUDO 0x0C                  // RAW ANGLE(11:8) y, en 0x0D, RAW ANGLE(7:0)
#define AS5600_MD 0x20
#define AS5600_ML 0x10
#define AS5600_MH 0x08

typedef enum { AS_BIEN, AS_NO_RESPONDE, AS_SIN_IMAN, AS_IMAN_DEBIL, AS_IMAN_FUERTE } as_estado_t;

// Lectura aleatoria: dirección + registro, START repetido, dirección de lectura y n bytes.
static inline uint8_t as5600_leer(uint8_t reg, uint8_t *dato, uint8_t n) {
    if (!i2c_inicio(AS5600_DIR << 1) || !i2c_escribir(reg) || !i2c_inicio((AS5600_DIR << 1) | 1)) {
        i2c_parar();
        return 0;
    }
    for (uint8_t k = 0; k < n; k++) dato[k] = i2c_leer(k + 1 < n);
    i2c_parar();
    return 1;
}

// Ángulo crudo de 12 bits (0–4095) o -1 si el sensor no responde.
static inline int16_t as5600_crudo(void) {
    uint8_t b[2];
    if (!as5600_leer(AS5600_CRUDO, b, 2)) return -1;
    return (int16_t)(((b[0] & 0x0F) << 8) | b[1]);
}

static inline as_estado_t as5600_estado(void) {
    uint8_t e;
    if (!as5600_leer(AS5600_ESTADO, &e, 1)) return AS_NO_RESPONDE;
    if (!(e & AS5600_MD)) return AS_SIN_IMAN;
    if (e & AS5600_ML) return AS_IMAN_DEBIL;
    if (e & AS5600_MH) return AS_IMAN_FUERTE;
    return AS_BIEN;
}

// Filtro lento en 2x (SF = 11): 0,286 ms de respuesta en lugar de los 2,2 ms de fábrica.
// Se escribe solo el byte alto de CONF; sin la orden BURN, se pierde al apagar.
static inline uint8_t as5600_filtro_rapido(void) {
    uint8_t bien = i2c_inicio(AS5600_DIR << 1) && i2c_escribir(AS5600_CONF_H) && i2c_escribir(0x03);
    i2c_parar();
    return bien;
}
#endif
```

```avr
// archivo: foc.h
// foc.h: FOC en modo tensión del PMSM de referencia con el AS5600, cada 0,5 ms (2 kHz).
// La misma lógica en el PC (con el motor y el sensor simulados) y en el ATmega.
// Unidades: ángulo del sensor en cuentas (4096 por vuelta); velocidad en cuentas por periodo,
// por 16 (1 = 0,192 rad/s); corriente en mA; tensiones en mV; ángulo eléctrico en 16 bits.
#ifndef FOC_H
#define FOC_H
#include <stdint.h>
#include "seno.h"

#define PARES 7
#define R_MV_MA 5             // Rs = 5 Ω: 5 mV por mA
#define KE_Q8 1546            // p·λm·ω: 6,04 mV por unidad de velocidad, por 256
#define KL_Q14 33             // ωe·Ls: 0,00201 mV por mA y unidad de velocidad, por 16384
#define V_MAX 6928            // 12/√3 V: el límite lineal con la secuencia cero
#define IQ_MAX 400            // mA
#define KP_Q8 312             // PI de velocidad: 1,22 mA por unidad, por 256 (ωc = 100 rad/s)
#define KI_Q16 997            // Kp·Ts/Ti con Ti = 40 ms, por 65536
#define KPOS_Q8 41            // posición: 0,16 unidades por cuenta (20 s⁻¹), por 256
#define W_MAX 156             // 30 rad/s
#define V_ALINEA 2000         // mV en el eje d para calibrar (0,4 A)
#define RAIZ3_2_Q15 28378     // √3/2
#define GIRO_MIN 527          // una vuelta eléctrica son 4096/7 = 585 cuentas: ±10 %
#define GIRO_MAX 644
#define BLOQUEO 1000          // 0,5 s con iq en el límite y el rotor quieto: fallo

typedef enum { APAGADO, CALIBRANDO, VELOCIDAD, POSICION, FALLO } modo_t;
typedef enum { SIN_FALLO, FALLO_SENSOR, FALLO_BLOQUEO } fallo_t;

typedef struct {
    modo_t modo;
    fallo_t fallo;
    int8_t dir;               // +1 si el ángulo del sensor crece con el eléctrico
    uint16_t cero;            // lectura del sensor con el rotor en 0° eléctricos
    uint16_t ultimo;          // lectura anterior
    uint16_t pasos;           // contador de la calibración y del bloqueo
    uint16_t th_cal;          // ángulo del vector durante la calibración
    int32_t pos, pos_ref;     // posición desenrollada y consigna, en cuentas
    int32_t wf;               // estado del filtro de velocidad (w16 por 8)
    int16_t w16, w16_ref;     // velocidad medida (filtrada) y consigna
    int32_t integral;         // integral del PI de velocidad, mA en Q16
    int16_t iq, vd, vq;       // lo aplicado
    uint8_t ocr[3];           // ciclos de trabajo de las fases a, b y c
} foc_t;

static inline int16_t foc_seno(uint8_t i) { return (int8_t)pgm_read_byte(&seno[i]); }
static inline int32_t foc_acotar(int32_t x, int32_t lo, int32_t hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

// vd y vq (mV) en los ejes del ángulo th -> tres ciclos de trabajo con la secuencia cero min-max.
static inline void foc_tensiones(foc_t *f, int16_t vd, int16_t vq, uint16_t th) {
    uint8_t i = th >> 8;
    int32_t s = foc_seno(i), c = foc_seno((uint8_t)(i + 64));
    int32_t alfa = ((vd * c - vq * s) * 129) >> 14;            // 129/16384 ≈ 1/127, sin dividir
    int32_t beta = ((vd * s + vq * c) * 129) >> 14;
    int32_t b3 = (beta * RAIZ3_2_Q15) >> 15;
    int32_t v[3] = {alfa, -(alfa >> 1) + b3, -(alfa >> 1) - b3};
    int32_t mx = v[0], mn = v[0];
    for (uint8_t k = 1; k < 3; k++) {
        if (v[k] > mx) mx = v[k];
        if (v[k] < mn) mn = v[k];
    }
    int32_t cero = -((mx + mn) >> 1);
    for (uint8_t k = 0; k < 3; k++)
        f->ocr[k] = (uint8_t)foc_acotar(128 + (((v[k] + cero) * 87) >> 12), 0, 255);  // 255/12000
    f->vd = vd;
    f->vq = vq;
}

static inline void foc_calibrar(foc_t *f, uint16_t crudo) {
    f->modo = CALIBRANDO;
    f->pasos = 0;
    f->th_cal = 0;
    f->ultimo = crudo;
}

// Calibración: 0,5 s alineado en 0°, una vuelta eléctrica en 1 s y, al final, el sentido.
static inline void foc_paso_calibrar(foc_t *f, uint16_t crudo) {
    f->pasos++;
    if (f->pasos == 1000) f->cero = crudo;
    if (f->pasos > 1000 && f->th_cal < 65535 - 33) f->th_cal += 33;
    if (f->pasos == 3000) {
        int16_t giro = (int16_t)((uint16_t)(crudo - f->cero + 2048) & 4095) - 2048;
        if (giro >= GIRO_MIN && giro <= GIRO_MAX) f->dir = 1;
        else if (giro <= -GIRO_MIN && giro >= -GIRO_MAX) f->dir = -1;
        else f->fallo = FALLO_SENSOR;          // ni 4096/7 ni −4096/7: no gira o no es p = 7
        f->modo = f->fallo ? FALLO : POSICION;
        f->pasos = 0;
        f->ultimo = crudo;
        f->pos = f->pos_ref = 0;
        f->w16 = 0;
        f->wf = 0;
        f->integral = 0;
        foc_tensiones(f, 0, 0, 0);
        return;
    }
    foc_tensiones(f, V_ALINEA, 0, f->th_cal);
}

// Un periodo del control con la lectura del sensor (0–4095).
static inline void foc_paso(foc_t *f, uint16_t crudo) {
    if (f->modo == CALIBRANDO) {
        foc_paso_calibrar(f, crudo);
        return;
    }
    int16_t delta = f->dir * ((int16_t)((uint16_t)(crudo - f->ultimo + 2048) & 4095) - 2048);
    f->ultimo = crudo;
    f->pos += delta;
    f->wf += delta * 16 - (f->wf >> 3);                       // media exponencial, 4 ms
    f->w16 = (int16_t)((f->wf + 4) >> 3);                     // redondeada, sin sesgo
    if (f->modo != VELOCIDAD && f->modo != POSICION) {
        f->iq = 0;
        foc_tensiones(f, 0, 0, 0);
        return;
    }
    if (f->modo == POSICION)
        f->w16_ref = (int16_t)foc_acotar(((f->pos_ref - f->pos) * KPOS_Q8 + 128) >> 8, -W_MAX, W_MAX);
    int32_t e = f->w16_ref - f->w16;
    int32_t p = (KP_Q8 * e) >> 8, candidata = f->integral + KI_Q16 * e;
    int32_t iq = p + (candidata >> 16);
    if (iq > IQ_MAX || iq < -IQ_MAX)                          // pinza: no integra hacia fuera
        iq = foc_acotar(p + (f->integral >> 16), -IQ_MAX, IQ_MAX);
    else
        f->integral = candidata;
    f->iq = (int16_t)iq;
    if ((iq == IQ_MAX || iq == -IQ_MAX) && f->w16 > -5 && f->w16 < 5) {
        if (++f->pasos == BLOQUEO) {           // empuja con todo y no se mueve
            f->modo = FALLO;
            f->fallo = FALLO_BLOQUEO;
            f->iq = 0;
            foc_tensiones(f, 0, 0, 0);
            return;
        }
    } else {
        f->pasos = 0;
    }
    int32_t vq = R_MV_MA * iq + (((int32_t)f->w16 * KE_Q8) >> 8);
    int32_t vd = -(((int32_t)f->w16 * iq * KL_Q14) >> 14);
    vq = foc_acotar(vq, -V_MAX, V_MAX);
    uint16_t adelanto = (uint16_t)(f->dir * (f->w16 >> 4));     // un periodo de retraso
    uint16_t th = (uint16_t)((uint16_t)(crudo + adelanto - f->cero) * (uint16_t)(PARES * 16));
    if (f->dir < 0) th = (uint16_t)-th;                        // 4096 · 16 = 65536: da la vuelta solo
    foc_tensiones(f, (int16_t)vd, (int16_t)vq, th);
}
#endif
```

El firmware: inicia el inversor sin su interrupción (los ciclos los pone el lazo), comprueba el sensor, pone el filtro rápido, arranca el Timer0 en CTC a 2 kHz, habilita el puente y calibra. Después, en cada periodo: leer, calcular, escribir los tres OCR, vigilar los fallos y atender la UART.

```avr
// archivo: gimbal.h
// gimbal.h: el firmware completo. Lazo a 2 kHz con el Timer0; órdenes por la UART:
// '+' y '-' giran un cuarto de vuelta, '0' vuelve al origen e 'i' dice cómo va.
#ifndef GIMBAL_H
#define GIMBAL_H
#include <avr/interrupt.h>
#include "uart.h"
#include "inversor.h"
#include "bus.h"
#include "as5600.h"
#include "foc.h"

static volatile uint8_t tic;
static foc_t foc;
static uint8_t peor_cuentas;               // lo más tarde que ha acabado un periodo (4 µs por cuenta)

ISR(TIMER0_COMPA_vect) { tic = 1; }

static const char *const MOTIVO[] = {"", "el sensor no ve 1/7 de vuelta", "bloqueado"};

static void gimbal_apagar(void) {
    PORTD &= ~INV_EN;                      // las tres salidas en alta impedancia
    OCR1A = OCR1B = OCR2A = 128;
}

static void gimbal_orden(void) {
    if (!(UCSR0A & _BV(RXC0))) return;     // sin esperar: el lazo no se puede parar
    char c = UDR0;
    if (c == '+') foc.pos_ref += 1024;
    if (c == '-') foc.pos_ref -= 1024;
    if (c == '0') foc.pos_ref = 0;
    if (c == 'i') printf("pos %ld, ref %ld, iq %d mA\n", foc.pos, foc.pos_ref, foc.iq);  // para el lazo unos 25 ms
}

static char motivo[64];

// Devuelve solo si algo va mal, y dice qué.
static const char *gimbal(void) {
    inversor_iniciar();
    TIMSK1 = 0;                            // los ciclos los pone el lazo, no la interrupción
    bus_iniciar();
    as_estado_t e = as5600_estado();
    if (e != AS_BIEN) {
        static const char *const QUE[] = {"", "no responde", "sin iman", "iman debil", "iman fuerte"};
        snprintf(motivo, sizeof motivo, "AS5600: %s", QUE[e]);
        return motivo;
    }
    as5600_filtro_rapido();
    TCCR0A = _BV(WGM01);                   // CTC: 16 MHz / 64 / 125 = 2 kHz
    TCCR0B = _BV(CS01) | _BV(CS00);
    OCR0A = 124;
    TIMSK0 = _BV(OCIE0A);
    sei();
    inversor_habilitar();
    foc_calibrar(&foc, (uint16_t)as5600_crudo());
    uint16_t periodos = 0;
    modo_t antes = CALIBRANDO;
    for (;;) {
        while (!tic) {}
        tic = 0;
        int16_t crudo = as5600_crudo();
        if (crudo < 0) {
            gimbal_apagar();
            snprintf(motivo, sizeof motivo, "AS5600 perdido a los %u ms", periodos / 2);
            return motivo;
        }
        foc_paso(&foc, (uint16_t)crudo);
        OCR1A = foc.ocr[0];
        OCR1B = foc.ocr[1];
        OCR2A = foc.ocr[2];
        periodos++;
        if (antes == CALIBRANDO && foc.modo == POSICION)   // con las tensiones a cero
            printf("calibrado: dir %d, cero %u\n", foc.dir, foc.cero);
        antes = foc.modo;
        if (foc.modo == FALLO || inv_fallo) {
            gimbal_apagar();
            snprintf(motivo, sizeof motivo, "fallo a los %u ms: %s", periodos / 2,
                     inv_fallo ? "DRV8313" : MOTIVO[foc.fallo]);
            return motivo;
        }
        gimbal_orden();
        uint8_t t = TCNT0;
        if (!tic && periodos > 2 && t > peor_cuentas) peor_cuentas = t;  // los primeros llegan tarde
    }
}
#endif
```

El presupuesto de ciclos, con una 24C02 en la dirección 0x36 haciendo de AS5600 (el banco no tiene uno; se le escriben el estado y el ángulo como si fuera memoria):

```avr
// i2c-eeprom: 0x36
// El sensor por el bus y lo que cuesta cada parte del periodo, en ciclos de reloj.
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <util/delay.h>
#include "uart.h"
#include "bus.h"
#include "as5600.h"
#include "foc.h"

static foc_t f;

int main(void) {
    uart_iniciar();
    bus_iniciar();
    printf("TWBR=%u\n", TWBR);  // => TWBR=12
    // El banco no tiene un AS5600: una 24C02 en 0x36 hace de él. Se le escriben el estado y el ángulo.
    uint8_t bien = i2c_inicio(AS5600_DIR << 1) && i2c_escribir(AS5600_ESTADO) &&
                   i2c_escribir(AS5600_MD) && i2c_escribir(0x04) && i2c_escribir(0xD2);
    i2c_parar();
    _delay_ms(6);                          // lo que tarda la 24C02 en grabar
    printf("escrito %u: estado %d, crudo %d\n", bien, as5600_estado(), as5600_crudo());  // => escrito 1: estado 0, crudo 1234
    TCCR1A = 0;                            // Timer1 en modo normal a 16 MHz: cuenta ciclos
    TCCR1B = _BV(CS10);
    uint16_t t0 = TCNT1;
    int16_t c = as5600_crudo();
    uint16_t t1 = TCNT1;
    printf("lectura del angulo: %u ciclos (%d)\n", t1 - t0, c);  // => lectura del angulo: 1832 ciclos (1234)
    foc_calibrar(&f, 1234);
    uint16_t peor = 0;
    for (uint16_t n = 0; n < 1500; n++) {
        t0 = TCNT1;
        foc_paso(&f, 1234);
        t1 = TCNT1;
        if (t1 - t0 > peor) peor = t1 - t0;
    }
    printf("calibrando: %u ciclos como mucho\n", peor);  // => calibrando: 1100 ciclos como mucho
    f.modo = VELOCIDAD;
    f.cero = 1234;
    f.w16_ref = 104;
    peor = 0;
    for (int8_t dir = -1; dir <= 1; dir += 2) {
        f.dir = dir;
        for (uint16_t n = 0; n < 2000; n++) {
            uint16_t crudo = (uint16_t)(1234 + dir * 7 * (int16_t)n) & 4095;
            t0 = TCNT1;
            foc_paso(&f, crudo);
            t1 = TCNT1;
            if (t1 - t0 > peor) peor = t1 - t0;
        }
    }
    printf("foc_paso: %u ciclos como mucho\n", peor);  // => foc_paso: 1710 ciclos como mucho
    cli();
    sleep_mode();
}
```

El programa que se graba en la placa. En el banco no hay nada en el bus, y el firmware lo dice y se para con el puente apagado:

```avr
// El programa que se graba. En el banco no hay nada en el bus: el AS5600 no responde.
#include <avr/sleep.h>
#include "gimbal.h"

int main(void) {
    uart_iniciar();
    printf("%s\n", gimbal());  // => AS5600: no responde
    cli();                                 // algo ha ido mal: el puente ya está apagado
    sleep_mode();
}
```

Y el firmware completo con un sensor que no se mueve (la 24C02 siempre devuelve el mismo ángulo): calibra, no ve girar el eje y se niega a seguir a los 1500 ms, los 3000 periodos de la calibración:

```avr
// i2c-eeprom: 0x36
// Todo el firmware con un «sensor» que no se mueve: la calibración tiene que fallar.
#include <avr/sleep.h>
#include <util/delay.h>
#include "gimbal.h"

int main(void) {
    uart_iniciar();
    bus_iniciar();
    uint8_t bien = i2c_inicio(AS5600_DIR << 1) && i2c_escribir(AS5600_ESTADO) &&
                   i2c_escribir(AS5600_MD) && i2c_escribir(0x04) && i2c_escribir(0xD2);
    i2c_parar();
    _delay_ms(6);
    printf("%u\n", bien);  // => 1
    printf("%s\n", gimbal());  // => fallo a los 1500 ms: el sensor no ve 1/7 de vuelta
    printf("peor: %u de 125 cuentas\n", peor_cuentas);  // => peor: 45 de 125 cuentas
    cli();
    sleep_mode();
}
```

Detalles que merece la pena mirar:

- **La lógica, probada antes de tocar la placa.** Las pruebas en el PC encontraron tres errores que en la mesa habrían costado horas: el sesgo del filtro de velocidad (el eje se paraba a 1,5° de la consigna), la aritmética de 16 bits del ATmega en el ángulo eléctrico, y las divisiones que se comían la mitad del presupuesto.
- **La calibración decide el sentido, no lo supone.** Con el imán al revés (`iman al reves`), el firmware encuentra `dir = −1` y el cero correcto; con el eje que no gira, se niega. Lo único que no detecta es un cambio de cables después de calibrar, y para eso está la protección contra el bloqueo.
- **El escalón de velocidad tiene un 18 % de sobrepico** (23,7 rad/s para 20): es lo que corresponde a 51° de margen y a un PI cuyo cero está a un cuarto del cruce. En posición no se nota, porque el lazo de posición pide la velocidad poco a poco y el movimiento de 90° llega sin pasarse.
- **El empujón de 5 mN·m desvía el eje 20°**: es un cuarto del par máximo (0,4 A·0,04725 N·m/A = 19 mN·m), y el lazo de velocidad lento (100 rad/s) tarda en reunir la corriente. Un gimbal real lo hace mejor con un motor de más par o con un lazo más rápido, que necesitaría un sensor con menos retraso.
- **El sensor y el bus en simavr.** El banco no tiene un AS5600, así que la 24C02 hace de él: el protocolo de lectura aleatoria es el mismo y el ángulo se escribe como un dato. simavr no cobra el tiempo del START y del STOP, así que la placa real tardará algo más que los 1832 ciclos de la lectura; con 4400 libres, sobra.
- **Lo que no se ha comprobado aquí**: el modo phase correct del PWM (simavr no lo simula, capítulo 21), el comportamiento magnético del imán y el *cogging* del motor, que el modelo no tiene. Esas tres cosas son las que mide la mesa.

</details>

## Resumen

- Un motor de gimbal tiene tanta resistencia que el FOC **en tensión** funciona: vq = Rs·iq + ωe·λm, aplicada con el ángulo del sensor, sin medir la corriente. Se pierde exactitud de par con la temperatura y la protección por medida: el límite de corriente va en la consigna y en la fuente.
- La **calibración** responde a dos preguntas: dónde está el cero eléctrico (alinear con poca tensión y esperar) y en qué sentido cuenta el sensor (girar una vuelta eléctrica y comprobar ±4096/p cuentas).
- El ángulo eléctrico de un sensor de 12 bits con p = 7 es (lectura − cero)·112 en 16 bits: el desbordamiento hace el módulo.
- El cruce del lazo de velocidad lo limitan el **filtro de la velocidad** y los retrasos del sensor y del bus: 100 rad/s con 51° de margen.
- En el ATmega, las **divisiones** cuestan centenares de ciclos: multiplicar y desplazar bajó `foc_paso` de 4137 a 1710 ciclos de los 8000 del periodo.
- Los desplazamientos de números negativos **redondean hacia abajo**, y un filtro con ese sesgo deja el eje lejos de la consigna.
- Un firmware de accionamiento **se niega a funcionar** cuando algo no cuadra: sensor que no responde, imán que no se ve, calibración que no da 1/7 de vuelta o un rotor que no se mueve con la corriente máxima.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con un motor de 11 pares de polos (un 5010 de 24N22P) y el mismo AS5600, ¿qué cambia en el firmware? ¿Sigue valiendo el truco del desbordamiento para el ángulo eléctrico?</summary>

Cambian PARES y la ventana de la calibración: una vuelta eléctrica son 4096/11 = 372,4 cuentas, así que la ventana pasa a 335–410. El truco del desbordamiento sigue valiendo: θe = (lectura − cero)·11·16 en 16 bits, porque 4096·16 = 65.536 sigue siendo la vuelta mecánica y 11 vueltas eléctricas caben en ella exactamente. Lo que empeora es la resolución eléctrica: cada cuenta del sensor son 11·360/4096 = 0,97° eléctricos en lugar de 0,62°, y el ruido de 0,043° mecánicos se convierte en 0,47° eléctricos. Las constantes KE_Q8 y KL_Q14 cambian con p, λm y Ls del motor nuevo, y las ganancias del PI, con su J y su Kt.
</details>

<details class="ej" markdown="1">
<summary>2. Con el filtro de fábrica del AS5600 (SF = 00, 2,2 ms), ¿cuánto par se pierde a 30 rad/s por el retraso del ángulo, si no se compensa? ¿Y con SF = 11?</summary>

El retraso en ángulo eléctrico es p·ω·t, y el par cae con el coseno del error (capítulo 23):

```python
def retraso(w, t, p=7):
    grados = math.degrees(p * w * t)
    return round(grados, 1), round(100 * (1 - math.cos(math.radians(grados))), 1)

print(retraso(30, 2.2e-3), retraso(30, 0.286e-3))  # => (26.5, 10.5) (3.4, 0.2)
print(retraso(100, 2.2e-3)[0], retraso(100, 0.286e-3)[0])  # => 88.2 11.5
```

Con SF = 00, 26,5° y un 10,5 % menos de par, y además aparece una componente de corriente en el eje d que solo calienta. Con SF = 11, 3,4° y un 0,2 %: despreciable. A 100 rad/s la diferencia es dramática: 88° con SF = 00 (el par casi desaparece) frente a 11,5° con SF = 11. La compensación del firmware (adelantar un periodo) corrige la parte que conoce, pero adelantar 2,2 ms con una velocidad ruidosa añade ruido al ángulo: mejor un sensor rápido que una corrección grande.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un firmware de gimbal generado por IA y ves que calcula la velocidad como `(crudo - ultimo) * 16` con `crudo` y `ultimo` de tipo `uint16_t` y el resultado en `int16_t`. ¿Qué pasa cuando el eje cruza el cero del sensor? ¿Cómo lo arreglarías?</summary>

Al pasar de 4095 a 3 (girando en positivo), la resta da 3 − 4095 = −4092 en lugar de +4: la velocidad sale como −65.472 (que además no cabe en `int16_t` y se desborda) durante un periodo. El lazo de velocidad ve un escalón enorme hacia atrás y el PI da un golpe de corriente máxima en el sentido contrario: un tirón en el motor cada vez que el eje pasa por el cero del sensor. El arreglo es la aritmética modular: sumar 2048, quedarse con los 12 bits bajos (`& 4095`) y restar 2048, lo que da la diferencia en el intervalo −2048…2047; es correcto mientras el eje gire menos de media vuelta por periodo (6283 rad/s a 2 kHz, imposible aquí). Las conversiones, explícitas, para que el ATmega no promocione a `int` de 16 bits por el camino. Es lo que hace `foc_paso`, y el escalón de velocidad de las pruebas, con el cero del sensor en 3500, cruza el 4095 a mitad del arranque: si la resta no fuera modular, el sobrepico no sería el 18 % que mide.
</details>
