# Proyecto de mesa: velocidad y posición del motor

El proyecto final del libro junta casi todo lo que has visto en un servo de verdad: el motor de referencia con un encoder, el puente H del capítulo 11 de *Electrónica de potencia* y el ATmega cerrando dos lazos, uno de velocidad cada milisegundo y otro de posición por encima, con un perfil trapezoidal y su prealimentación. Al terminar, el eje de salida de la reductora irá a 90° (o a donde le pidas por la UART) en poco más de un segundo, sin pasarse, con una precisión de una milésima de grado, y se quedará ahí aunque le cuelgues carga. Y el firmware sabrá reconocer las tres averías que convierten un servo en un peligro: el encoder al revés, el encoder desconectado y el eje bloqueado.

Repasa el modelo del motor (capítulo 19), la sintonía del PI de velocidad (capítulo 22), el PID en enteros y el anti-windup (capítulo 24), la cascada, los perfiles y la prealimentación (capítulo 25) y la estimación de la velocidad con el encoder (capítulo 26). Del hardware, el motor y su reductora (capítulo 9 de *Potencia*) y el controlador con su `puente.h` (capítulo 11 de *Potencia*); del microcontrolador, las interrupciones externas (capítulo 13 de *Electrónica digital*), los temporizadores (capítulo 14) y la UART (capítulo 20).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el objetivo es que sepas de dónde sale cada número del firmware (las ganancias en cuentas, los topes, los umbrales de las protecciones) y por qué está ahí. Prueba la lógica en el PC contra el motor simulado y el firmware en simavr; graba el ATmega solo cuando las dos pruebas den lo esperado.

    **Seguridad**: el motor se alimenta con una **fuente de laboratorio de 12 V con el límite de corriente en 1,5 A**, como en el capítulo 11 de *Potencia*; nada usa la red de 230 V. Monta y cambia cables con la fuente apagada. El motorreductor hace mucha fuerza en el eje de salida (más de 6 N·m con el rotor parado y la tensión entera): **sujeta el motor a la mesa** con una brida o un soporte, **no metas los dedos en la reductora** ni frenes el eje con la mano, y no le pongas en el eje nada que pueda salir despedido. Para la prueba de carga, usa un brazo corto con un peso colgado de un hilo, no la mano. Ten la mano cerca del interruptor de la fuente la primera vez que cierres el lazo: si el motor se embala, corta.

## Lo que necesitas

- **El controlador del capítulo 11 de *Potencia***: placa con ATmega328P a 16 MHz, puente H con dos IRF9540N arriba (con los drivers de lado alto del capítulo 8) en PD6 y PD7 y dos IRLZ44N abajo en OC1A (PB1) y OC1B (PB2), con PWM de 20 kHz en signo y magnitud, los SS34 y las protecciones de la entrada. El shunt y su filtro pueden quedarse: este firmware no los usa (la etapa 3 dice por qué).
- **El motor de referencia**, Ametek Pittman GM8224S026 (capítulo 9 de *Potencia*), **con el encoder E30A de 500 líneas por vuelta**. Según el catálogo de encoders incrementales de Pittman (edición de 2012), el E30A es un encoder óptico de dos canales en cuadratura con salidas TTL, alimentado entre 4,5 y 5,5 V con un consumo máximo de 40 mA, que admite hasta 100 kHz por canal y se ofrece, entre otras, con 500 líneas; se monta en la serie 8220, a la que pertenece el 8224. Sus cinco hilos: 1 negro (masa), 2 sin conexión, 3 amarillo (canal A), 4 rojo (+5 V) y 5 azul (canal B). Si el tuyo es otro modelo, comprueba en su hoja la resolución, la alimentación y el tipo de salida: con salidas de colector abierto (como el E30B, con canal de índice), pon resistencias de *pull-up* a 5 V (el catálogo recomienda 2,7 kΩ para el E30B).
- Canal A del encoder a **PD2** (INT0, el pin D2 de la placa), canal B a **PD3** (INT1, D3), el rojo a 5 V con un condensador de 100 nF junto al conector y el negro a la masa de la placa.
- Una **aguja en el eje de salida** (un trozo de pletina o una tira de cartón rígido con un tornillo prisionero) y un **transportador** impreso en papel y pegado detrás, para ver los grados.
- Fuente de laboratorio de 12 V con límite de corriente, **multímetro**, **osciloscopio** de dos canales (o el analizador lógico del capítulo 19 de *Digital*) y un cable USB para la UART. Para la prueba de carga, un brazo de 10 cm en el eje de salida y pesos de 0,5 y 1,2 kg (0,49 y 1,18 N·m con el brazo horizontal).

## Las medidas esperadas

Las cuentas del encoder y lo que le cuestan al procesador, con los 95 ciclos por flanco que mide la etapa 2:

```python
import math

CUENTAS = 4 * 500                             # cuatro flancos por línea
REDUCTORA = 187.7
por_vuelta = CUENTAS * REDUCTORA              # cuentas por vuelta del eje de salida
print(round(por_vuelta), round(por_vuelta / 360, 1), round(360 / por_vuelta, 5))  # => 375400 1042.8 0.00096

w_vacio = 521.0                               # rad/s del motor a 12 V sin carga (capítulo 9 de Potencia)
canal = w_vacio / (2 * math.pi) * 500         # flancos de subida por segundo en un canal
flancos = 4 * canal
print(round(canal / 1000, 1), round(flancos / 1000, 1), round(100 * flancos * 95 / 16e6))  # => 41.5 165.8 98
w_max = 80 * 2 * math.pi / CUENTAS * 1000     # la consigna máxima: 80 cuentas por milisegundo
print(round(w_max, 1), round(100 * 80_000 * 95 / 16e6, 1), round(w_max / REDUCTORA * 180 / math.pi, 1))  # => 251.3 47.5 76.7
```

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Cuentas por vuelta del eje de salida (girándolo a mano, sin alimentar el motor) | 375 400 | ±0,5 %: la relación exacta de la reductora |
| Frecuencia de un canal con el motor a 12 V sin carga, en lazo abierto | 41,5 kHz | ±10 % |
| Coste de la interrupción del encoder por flanco | 95 ciclos (5,9 µs) | — |
| Procesador ocupado por el encoder a la consigna máxima (251 rad/s) | 47,5 % | — |
| Escalón de velocidad de 0 a 94 rad/s (30 cuentas/ms): tiempo hasta el 90 % y sobrepico | 17 ms; 0,2 % | de 12 a 25 ms; menos del 5 % |
| Corriente de pico en ese escalón | 0,52 A | por debajo de 0,54 A |
| Velocidad media a 6,3 rad/s (2 cuentas/ms) y su rizado eficaz | 6,28 rad/s; 0,18 rad/s | ±0,1 rad/s; menos de 0,5 rad/s |
| Movimiento de 90° del eje de salida: tiempo y error final | 1,26 s; 0 cuentas | ±0,05 s; ±2 cuentas |
| Error de seguimiento máximo durante el movimiento | 52 cuentas (0,05°) | menos de 100 cuentas |
| Desvío de la posición al colgar 0,49 N·m (0,5 kg a 10 cm) y al pasar después a 1,18 N·m (1,2 kg) | 17 y 24 cuentas, y vuelve a 0 | del doble a la mitad |
| Encoder con A y B intercambiados: alarma «sentido» | a los 22 ms | de 15 a 40 ms |
| Encoder desconectado o eje bloqueado: alarma «quieto» | a los 200 ms | — |

## Etapa 1: el encoder

Con el motor **sin alimentar** (fuente apagada), conecta el encoder y graba un programa que inicie `encoder.h` y envíe la cuenta por la UART cada 100 ms. Gira el eje de salida a mano una vuelta completa, despacio, con la aguja como referencia: la cuenta debe cambiar en unas 375 400. Gira hacia el otro lado: debe volver a cero, sin perder cuentas. Apunta en qué sentido sube.

Después, con la fuente encendida y el límite en 1,5 A, aplica en lazo abierto un 25 % hacia delante (`puente_aplicar(1, 200)`, unos 3 V) durante un segundo: la cuenta tiene que **subir**. Si baja, intercambia los hilos A y B del encoder (o los dos cables del motor): el lazo cerrado necesita que tensión positiva dé cuentas positivas, y si no es así la realimentación pasa a ser positiva (es la avería de este capítulo). Con el osciloscopio en A y B y el motor a 12 V sin carga, mide la frecuencia de un canal y comprueba el desfase de un cuarto de periodo.

![Cronograma de los dos canales del encoder en cuadratura. Arriba, el canal A, en PD2; debajo, el canal B, en PD3; los dos son ondas cuadradas desfasadas un cuarto de periodo. En la primera parte, hacia delante, A cambia antes que B; tras una línea discontinua vertical, hacia atrás, B cambia antes que A. Debajo de cada tramo entre flancos, el estado de los dos canales, escrito BA: hacia delante, 00, 01, 11, 10, 00, 01, 11, 10 y 00, y la cuenta sube de 0 a 8, una por flanco; hacia atrás, 10, 11, 01, 00, 10, 11, y la cuenta baja de 7 a 2.](figures/28-quadrature.svg "Cuatro flancos por línea: el estado anterior y el nuevo dicen si la cuenta sube o baja")

<details class="ej" markdown="1">
<summary>Pista: cómo se sabe el sentido con dos canales</summary>

Con un canal solo, cada flanco dice que el eje se ha movido, pero no hacia dónde. Con dos canales desfasados un cuarto de periodo, los dos bits pasan por cuatro estados en un orden fijo (00, 01, 11, 10 hacia delante, si A va por delante de B) y en el orden contrario hacia atrás: el estado anterior y el nuevo bastan para saber el sentido. Una tabla de 16 entradas, indexada por los dos estados, da +1, −1 o 0 sin una sola comparación. Un salto de dos posiciones (los dos canales cambian a la vez) no se puede interpretar: o el encoder va más deprisa de lo que la interrupción lee, o hay ruido. La tabla da 0, y se pierde una cuenta.
</details>

## Etapa 2: lo que cuesta contar

Cuatro flancos por línea y 500 líneas son 2000 cuentas por vuelta del motor, y a 12 V sin carga el motor da 83 vueltas por segundo: **166 000 interrupciones por segundo**, una cada 96 ciclos del procesador. Mide cuántos ciclos cuesta cada una: genera flancos de cuadratura con dos pines libres (PD4 y PD5) unidos con cables a PD2 y PD3, cuenta los ciclos que tarda una ráfaga de 200 flancos con las interrupciones activadas y sin ellas, y divide la diferencia entre 200. La solución lo hace en simavr: **95 ciclos por flanco**.

95 ciclos de 96: a la velocidad máxima del motor, el ATmega no haría otra cosa que contar, y en cuanto un flanco llegara antes de que terminara la interrupción anterior, perdería cuentas y no le quedaría tiempo para el control. Por eso el firmware limita la consigna a 80 cuentas por milisegundo (251 rad/s en el motor, 76,7°/s en el eje de salida): el encoder se queda con el 47,5 % del procesador y el resto alcanza para el control y la UART. Comprueba en la mesa que la interrupción cuesta lo que dice el simulador: pon a 1 un pin libre al entrar en ella y a 0 al salir, y mide con el osciloscopio el ancho de los pulsos (más los ciclos de entrada y de salida, que el pin no ve).

![Gráfica del porcentaje del procesador ocupado por la interrupción del encoder frente a la velocidad del motor, de 0 a 600 rad/s. Tres rectas desde el origen: la de la cuenta de cuatro flancos con un contador de 32 bits, 95 ciclos por flanco, llega al 100 % justo en la velocidad sin carga a 12 V, 521 rad/s, marcada con una línea vertical discontinua; la de un contador de 16 bits, 74 ciclos, llega a un 77 % en ese punto; y la de contar solo dos flancos por línea, a la mitad que la primera, un 49 %. Otra línea vertical en la consigna máxima del firmware, 251 rad/s, donde la primera recta marca un 47,5 %. Una línea horizontal discontinua en el 100 %.](figures/28-isr-load.svg "A toda velocidad, contar los cuatro flancos se come el procesador entero")

<details class="ej" markdown="1">
<summary>Pista: de dónde salen 95 ciclos para sumar un número</summary>

La suma en sí son unas pocas instrucciones; lo caro es todo lo demás. El salto a la interrupción y el `reti` cuestan unos 10 ciclos; el compilador guarda y recupera en la pila cada registro que usa (el registro de estado y una docena más, dos ciclos por `push` y otros dos por `pop`); leer y escribir un `int32_t` volátil son ocho accesos a memoria; y la tabla está en RAM, con su cálculo de dirección. Con un contador de 16 bits (que se amplía a 32 fuera de la interrupción, sumando diferencias), la solución mide 74 ciclos. Otras salidas: contar solo los flancos de un canal (×2, la mitad de interrupciones a cambio de la mitad de resolución), un chip decodificador de cuadratura con su propio contador, o un microcontrolador de 32 bits con un periférico de encoder que cuenta en hardware sin interrumpir a nadie (capítulo 28 de *Digital*).
</details>

## Etapa 3: el lazo de velocidad

El lazo de velocidad es el PI del capítulo 22 (Kp = 0,074 V/(rad/s), Ti = 13,8 ms, muestreado a 1 kHz) en las unidades del firmware: velocidad en cuentas por milisegundo y tensión en cuentas del Timer1 (800 son 12 V). Tres añadidos del capítulo 25:

- **Prealimentación de la fuerza contraelectromotriz**: k·ω_ref, la tensión que el motor necesita para girar a la consigna sin carga. Así la integral solo tiene que poner la fricción y la carga.
- **Tope de corriente sin medirla**: con el modelo del motor, la corriente es (u − k·ω)/R en régimen, así que limitar la tensión a k·ω_medida ± R·I_max limita la corriente a I_max. Con I_max = 0,54 A (el límite de la reductora del capítulo 11 de *Potencia*: los 0,421 A de par útil más los 0,115 A que se lleva la fricción) son ±156 cuentas alrededor de la fuerza contraelectromotriz. Es el lazo de corriente del capítulo 25 convertido en protección: el shunt del capítulo 11, con su filtro de 1 ms, es demasiado lento para cerrar un lazo de corriente a 500 Hz, pero el modelo no tiene retardo.
- **La pinza contra esos topes**, que se mueven con la velocidad: la integral no crece mientras la salida esté en un tope y el error empuje hacia fuera.

Pruébalo con escalones de consigna desde la UART (`v 30`, `v 0`, `v -30`, `v 2`) y el eje libre. A 30 cuentas/ms (94 rad/s) debe llegar al 90 % en unos 17 ms sin pasarse; a 2 cuentas/ms (6,3 rad/s, 0,03 vueltas por segundo en la salida), girar despacio pero sin tirones.

<details class="ej" markdown="1">
<summary>Pista: el cambio de sentido</summary>

`puente_aplicar` apaga los cuatro transistores antes de cambiar de sentido, pero el PWM del nuevo sentido empieza en la misma llamada. Un lazo de velocidad que invierte la tensión cerca de cero lo hace a menudo, y cada inversión es un momento en el que un transistor de arriba todavía se está apagando cuando el de abajo de la misma rama empieza a conducir. El firmware de la solución obliga a pasar por un milisegundo con todo apagado en cada cambio de signo: para el lazo es una perturbación mínima, y el puente no se juega nada.
</details>

## Etapa 4: posición y perfil

Por encima del lazo de velocidad, el lazo de posición: un proporcional, ω_ref = (posición de consigna − posición medida)/32 cuentas/ms por cuenta, que son 31,25 s⁻¹: unos 5 Hz, como en el capítulo 25. La consigna de posición sale de un **perfil trapezoidal** generado cada milisegundo: acelera a 1 cuenta/ms² (3142 rad/s²), sigue a 80 cuentas/ms y frena justo a tiempo de llegar con velocidad cero. Y la velocidad del perfil se suma a la consigna de velocidad (prealimentación de velocidad): así el proporcional solo corrige el error, no tiene que generar el movimiento.

La orden `p 90` lleva el eje de salida a 90° del punto de arranque: 93 850 cuentas. Pruébalo con la aguja y el transportador. Luego, con el eje parado en 90°, cuelga del brazo el peso de 0,5 kg y luego el de 1,2 kg: la aguja no debe moverse a simple vista (son 17 cuentas al colgar el primero y otras 24 al cambiarlo por el segundo, dos centésimas de grado, y la integral las devuelve a cero en unas décimas de segundo).

![Tres gráficas frente al tiempo, de 0 a 1400 ms, durante el movimiento de 90° del eje de salida, simulado con el firmware y el modelo del motor. Arriba, la velocidad del motor: el perfil, en trazo discontinuo, sube en rampa hasta 251 rad/s a los 80 ms, se mantiene hasta unos 1170 ms y baja en rampa hasta cero a los 1250 ms; la velocidad real lo sigue casi superpuesta, con un pequeño sobrepico de unos 10 rad/s al terminar la aceleración. En medio, el error de seguimiento en cuentas: sube a 52 durante la aceleración, baja a −27 al terminarla y se apaga hacia los 250 ms; al frenar, baja a −35 y, al llegar, sube a unas 10 cuentas y vuelve despacio a cero. Abajo, la corriente del motor: un pico de unos 440 mA al arrancar y unos 360 mA durante el resto de la aceleración, unos 130 mA a velocidad constante y entre −100 y −200 mA al frenar, con un pico de unos −490 mA justo al llegar; dos líneas discontinuas en ±540 mA marcan el límite de la reductora.](figures/28-position-move.svg "Noventa grados en 1,26 s: el perfil manda el movimiento y el lazo solo corrige unas decenas de cuentas")

<details class="ej" markdown="1">
<summary>Pista: cuándo empezar a frenar</summary>

Con velocidad v y deceleración a, la distancia de frenada es v²/(2a). Cada milisegundo, el generador compara lo que queda hasta el objetivo con esa distancia (más lo que avanzará en este mismo paso): si ya no cabe, frena; si cabe, acelera o sigue a la velocidad máxima. Y en el último paso salta justo al objetivo, para no acabar oscilando media cuenta a un lado y a otro. Con todo en Q8 (8 bits de fracción), v² cabe en 32 bits: 20 480² son 4,2·10⁸.
</details>

## Etapa 5: las protecciones

Un servo con la realimentación rota no se queda quieto: se embala o empuja contra lo que le frena con toda su fuerza. El firmware vigila dos cosas, cada milisegundo, y si alguna falla apaga el puente y se queda apagado hasta un reinicio:

1. **Sentido**: la tensión aplicada pasa de 50 cuentas (0,75 V, por encima de la zona muerta de 0,50 V del capítulo 19) y la velocidad medida va al revés durante 20 ms seguidos. Es la realimentación positiva: encoder o motor con los cables cruzados.
2. **Quieto**: la tensión pasa de 50 cuentas, la consigna pide moverse (al menos 1 cuenta/ms) y el encoder no cuenta nada durante 200 ms. Encoder desconectado, o eje bloqueado.

Además, el **perro guardián** a 60 ms: si el bucle de 1 kHz se cuelga (o la interrupción del encoder se come el procesador), el chip se reinicia y el puente se apaga.

Provoca en la mesa la que se puede provocar sin riesgo: con el motor parado, desconecta el hilo amarillo (A) y el azul (B) del encoder y envía `v 30`. El motor debe girar unos 200 ms (sin realimentación, el tope de corriente lo deja en unos 80 rad/s) y pararse con la alarma «quieto». El bloqueo no lo provoques con la mano: ya está probado en el PC.

<details class="ej" markdown="1">
<summary>Pista: por qué la alarma de quieto exige que la consigna pida moverse</summary>

Porque sostener una carga con el eje parado es legítimo: con 1,2 kg en el brazo, el lazo de posición aplica 115 cuentas (1,7 V) con el encoder completamente quieto, y eso puede durar horas. Sin la condición de la consigna, la alarma saltaría a los 200 ms. Con ella, solo salta si el lazo está pidiendo movimiento y no lo consigue. Sostener la carga con el rotor parado es seguro gracias al tope de corriente: como mucho 0,54 A, 1,3 W en el bobinado.
</details>

## Avería

Has desmontado el motor para cambiarle la aguja y lo has vuelto a conectar. Al enviar `v 30`, el motor da un tirón y se para; la UART dice «fallo: sentido». Al enviar `p 90` después de reiniciar, pasa lo mismo: un tirón de una fracción de grado, y fallo. En lazo abierto, con `puente_aplicar(1, 200)` durante un segundo, el motor gira hacia delante con normalidad y la cuenta del encoder **baja**, unas 36 000 cuentas.

<details class="ej" markdown="1">
<summary>¿Qué has conectado mal? ¿Qué haría el motor sin la protección?</summary>

Los canales A y B del encoder están intercambiados (o los dos cables del motor, que tiene el mismo efecto: lo que importa es el signo relativo entre la tensión y la cuenta). La prueba en lazo abierto lo dice: tensión positiva, cuenta que baja. En lazo cerrado, el lazo ve que la velocidad va al revés de lo pedido y aplica todavía más tensión en el mismo sentido: la realimentación es positiva. La simulación con A y B intercambiados da la alarma a los 22 ms, con el motor a 38 rad/s y 0,65 rad de giro en el motor (0,2° en el eje de salida): el tirón.

¿Y sin la alarma? El tope de corriente sigue la velocidad **medida**, que ahora tiene el signo cambiado: a medida que el motor acelera hacia delante, el tope superior, k·ω_medida + R·I_max, baja. El motor se queda girando a 41,9 rad/s con 96 cuentas (1,4 V), sin hacer caso a la consigna, y con un perfil de posición seguiría así indefinidamente, alejándose del objetivo. Sin el tope de corriente, sería peor: el PI llevaría la tensión al 95 % y el motor se embalaría hacia los 500 rad/s. La reparación: intercambiar A y B en el conector (o los cables del motor) y repetir la prueba de la etapa 1.
</details>

## Para ir más allá

- **La cascada completa**: añade el lazo de corriente del capítulo 25 con un amplificador para el shunt y el ADC sincronizado con el centro del pulso del PWM, y compara el escalón de velocidad y la caída de tensión de la fuente con los de este firmware.
- **Medir la velocidad con un observador**: sustituye la diferencia de cuentas por el observador de tres estados del capítulo 26, en enteros, y compara el rizado a 2 cuentas/ms.
- **Volver a casa**: con un encoder con canal de índice (el E30B), busca el pulso de índice al arrancar para que el cero de posición sea siempre el mismo.
- **Perfil en S**: limita también la derivada de la aceleración (el tirón) y mira la corriente durante el arranque.
- **Menos interrupciones**: cuenta solo los flancos del canal A (×2) y compara la carga del procesador y el rizado de la velocidad a poca velocidad.

## Solución

<details class="ej" markdown="1">
<summary>La solución completa: el control en el PC, el firmware en simavr y por qué cada valor</summary>

### El control, igual en el PC y en el ATmega

```c
// archivo: control.h
// control.h: velocidad y posición del motor de referencia con el encoder, cada milisegundo.
// La misma lógica en el PC (con el motor simulado) y en el ATmega (con el puente H).
#ifndef CONTROL_H
#define CONTROL_H
#include <stdint.h>

// Unidades: velocidad en cuentas por milisegundo (1 = 3,14 rad/s en el motor), con 8 bits de
// fracción (Q8) en las consignas; tensión en cuentas del Timer1 (800 = 12 V, con signo).
#define D_MAX 760           // el 95 % del periodo
#define KP64 992            // Kp = 0,074 V/(rad/s) = 15,5 cuentas por cuenta/ms, por 64
#define KI64 72             // Kp·Ts/Ti = 15,5/13,8 = 1,12 por milisegundo, por 64
#define KW 1169             // k·ω: 4,566 cuentas del Timer1 por cuenta/ms, por 256
#define RI 156              // R·I: 4,33 ohmios por 0,54 A, en cuentas del Timer1
#define KPOS_SHIFT 5        // posición: ω_ref = error / 32 cuentas/ms por cuenta (31,25 s⁻¹)
#define V_MAX8 20480        // 80 cuentas/ms (251 rad/s) en Q8
#define A_MAX8 256          // 1 cuenta/ms por milisegundo (3142 rad/s²) en Q8
#define U_ACTIVA 50         // 0,75 V: por encima de la zona muerta, el motor tiene que moverse
#define MS_SENTIDO 20
#define MS_QUIETO 200

typedef enum { EN_MARCHA, FALLO_SENTIDO, FALLO_QUIETO } estado_t;
typedef enum { VELOCIDAD, POSICION } modo_t;

typedef struct {
    modo_t modo;
    estado_t estado;
    int32_t ref8;           // consigna de velocidad (modo VELOCIDAD), Q8
    int32_t objetivo8;      // posición final (modo POSICION), en cuentas, Q8
    int32_t p8, v8;         // el perfil: posición y velocidad de la consigna, Q8
    int32_t i64;            // la integral del PI, en 1/64 de cuenta del Timer1
    int32_t ultimo;         // las cuentas del encoder en el milisegundo anterior
    int16_t u;              // la tensión aplicada, en cuentas del Timer1 con signo
    int16_t w;              // la última velocidad medida, en cuentas/ms
    uint8_t mal_sentido, quieto;
} control_t;

static inline int32_t acotar(int32_t x, int32_t lo, int32_t hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

// Un paso del perfil trapezoidal hacia objetivo8: acelera, sigue a V_MAX8 o frena a tiempo.
static inline int32_t perfil_paso(control_t *c) {
    int32_t resto = c->objetivo8 - c->p8;
    int32_t sentido = resto >= 0 ? 1 : -1;
    int32_t v = c->v8 * sentido;                       // la velocidad, en el sentido del resto
    int32_t frenada = v > 0 ? v * v / (2 * A_MAX8) : 0;
    if (resto * sentido <= frenada + v) v -= A_MAX8;   // si no frena ya, se pasa
    else v += A_MAX8;
    v = acotar(v, 0, V_MAX8);
    if (resto * sentido <= v) {                        // el último paso: justo al objetivo
        c->p8 = c->objetivo8;
        c->v8 = 0;
    } else {
        c->p8 += v * sentido;
        c->v8 = v * sentido;
    }
    return c->v8;
}

// Órdenes: una velocidad (en cuentas/ms) o una posición (en cuentas desde el arranque). Al pasar
// a posición, el perfil sale de donde está el motor y a la velocidad que lleva: sin saltos.
static inline void control_velocidad(control_t *c, int32_t ref) {
    c->modo = VELOCIDAD;
    c->ref8 = acotar(ref, -V_MAX8 / 256, V_MAX8 / 256) * 256;
}

static inline void control_ir_a(control_t *c, int32_t objetivo) {
    if (c->modo != POSICION) {
        c->p8 = c->ultimo * 256;
        c->v8 = (int32_t)c->w * 256;
        c->modo = POSICION;
    }
    c->objetivo8 = objetivo * 256;
}

// Cada milisegundo: las cuentas del encoder. Devuelve la tensión, en cuentas del Timer1.
static inline int16_t control_ms(control_t *c, int32_t cuentas) {
    int32_t w = cuentas - c->ultimo;
    c->ultimo = cuentas;
    c->w = (int16_t)w;
    if (c->estado != EN_MARCHA) return c->u = 0;
    int32_t ref8 = c->ref8;
    if (c->modo == POSICION)
        ref8 = perfil_paso(c) + ((c->p8 - cuentas * 256) >> KPOS_SHIFT);
    int32_t e8 = ref8 - w * 256;
    int32_t bemf = (w * KW) >> 8;                      // k·ω medida, en cuentas del Timer1
    int32_t lo = acotar(bemf - RI, -D_MAX, D_MAX), hi = acotar(bemf + RI, -D_MAX, D_MAX);
    int32_t v64 = 64 * ((ref8 * KW) >> 16) + ((KP64 * e8) >> 8) + c->i64;
    int32_t u64 = acotar(v64, 64 * lo, 64 * hi);
    int32_t di = (KI64 * e8) >> 8;
    if (v64 == u64 || (v64 > u64) != (di > 0))         // pinza contra los topes del momento
        c->i64 = acotar(c->i64 + di, -64L * D_MAX, 64L * D_MAX);
    int32_t u = u64 / 64;
    if ((u > U_ACTIVA && w < -1) || (u < -U_ACTIVA && w > 1)) {
        if (++c->mal_sentido >= MS_SENTIDO) c->estado = FALLO_SENTIDO;
    } else {
        c->mal_sentido = 0;
    }
    if ((u > U_ACTIVA || u < -U_ACTIVA) && w == 0 && (ref8 >= 256 || ref8 <= -256)) {   // se le pide moverse
        if (++c->quieto >= MS_QUIETO) c->estado = FALLO_QUIETO;
    } else {
        c->quieto = 0;
    }
    if (c->estado != EN_MARCHA) u = 0;
    if ((u > 0 && c->u < 0) || (u < 0 && c->u > 0)) u = 0;   // cambio de sentido: 1 ms apagado
    return c->u = (int16_t)u;
}
#endif
```

Detalles que merece la pena mirar:

- **Las ganancias en cuentas**: Kp = 0,074 V/(rad/s) por 3,1416 rad/s por cuenta/ms por 66,67 cuentas del Timer1 por voltio son 15,5 cuentas del Timer1 por cuenta/ms (por 64, 992); Kp·Ts/Ti = 15,5/13,8 = 1,12 (por 64, 72). k = 0,0218 V/(rad/s) da 4,566 cuentas del Timer1 por cuenta/ms (por 256, 1169), y R·I_max = 4,33 Ω · 0,54 A = 2,34 V, 156 cuentas.
- **La posición en Q8**: 93 850 cuentas por 256 son 2,4·10⁷, lejos del límite de 2,1·10⁹ de un `int32_t`; cabrían 22 vueltas del eje de salida. El proporcional de posición es un desplazamiento: (p8 − cuentas·256) >> 5 es el error en cuentas por 256/32 = 8 en Q8, es decir, error/32 cuentas/ms.
- **Los topes se calculan con la velocidad medida**, no con la consigna: es lo que limita la corriente de verdad, y lo que explica el comportamiento de la avería.
- **El cambio de sentido pasa por cero** en la última línea, y las dos protecciones van antes, para que un fallo apague el puente en el mismo milisegundo.

### El motor simulado

El motor del capítulo 26 (con el par en el eje de salida como dato) y un milisegundo de simulación: el control lee las cuentas, decide, y el motor avanza un milisegundo con esa tensión media:

```c
// archivo: motor.h
// motor.h: el motor de referencia promediado (capítulo 25) y su encoder.
#ifndef MOTOR_H
#define MOTOR_H
#include <math.h>

#define R_M 4.33
#define L_M 2.34e-3
#define K_M 0.0218
#define J_M 1.6e-6
#define TF_M 2.5e-3
#define D_M 1.4e-6
#define REDUCTORA 187.7
#define RENDIMIENTO 0.72
#define CUENTAS 2000
#define DT_MOTOR 5e-6
#define PI_ 3.14159265358979323846

typedef struct { double i, w, theta, par_salida; } motor_t;

static inline void motor_avanzar(motor_t *m, double v, double t) {
    for (double h = 0; h < t - 1e-12; h += DT_MOTOR) {
        double roce = TF_M * tanh(m->w / 2) + D_M * m->w + m->par_salida / (REDUCTORA * RENDIMIENTO);
        m->i += (v - R_M * m->i - K_M * m->w) / L_M * DT_MOTOR;
        m->w += (K_M * m->i - roce) / J_M * DT_MOTOR;
        m->theta += m->w * DT_MOTOR;
    }
}

static inline long motor_cuentas(const motor_t *m) { return (long)floor(m->theta * CUENTAS / (2 * PI_)); }
#endif
```

```c
// archivo: sim.h
// sim.h: el motor simulado con el puente promediado y el encoder, para probar control.h.
#ifndef SIM_H
#define SIM_H
#include "motor.h"
#include "control.h"

typedef struct { double pico_i, i_max_abs; } medidas_t;

// Un milisegundo: el control decide con las cuentas y el motor avanza con esa tensión media.
static inline int16_t sim_ms(control_t *c, motor_t *m, int invertir, medidas_t *med) {
    long n = motor_cuentas(m);
    int16_t u = control_ms(c, invertir ? -n : n);
    for (int k = 0; k < 10; k++) {
        motor_avanzar(m, u * 12.0 / 800, 1e-4);
        double a = fabs(m->i);
        if (a > med->pico_i) med->pico_i = a;
    }
    return u;
}
#endif
```

### Las pruebas en el PC

```c
#include <stdio.h>
#include "sim.h"

int main(void) {
    motor_t m = {0};
    control_t c = {0};
    medidas_t med = {0};
    control_velocidad(&c, 30);                 // 94,25 rad/s
    double pico = 0;
    int t90 = -1;
    for (int k = 0; k < 300; k++) {
        sim_ms(&c, &m, 0, &med);
        if (m.w > pico) pico = m.w;
        if (t90 < 0 && m.w > 0.9 * 94.25) t90 = k + 1;
    }
    printf("escalon a 30: 90 %% a los %d ms, sobrepico %.1f %%, corriente maxima %.2f A\n", t90, (pico / 94.25 - 1) * 100, med.pico_i);  // => escalon a 30: 90 % a los 17 ms, sobrepico 0.2 %, corriente maxima 0.52 A

    motor_t lento = {0};
    control_t cl = {0};
    medidas_t ml = {0};
    control_velocidad(&cl, 2);                 // 6,28 rad/s
    double s = 0, s2 = 0;
    for (int k = 0; k < 2000; k++) {
        sim_ms(&cl, &lento, 0, &ml);
        if (k >= 1000) { s += lento.w / 1000; s2 += lento.w * lento.w / 1000; }
    }
    printf("a 2 cuentas/ms: media %.2f rad/s, rizado eficaz %.2f rad/s\n", s, sqrt(s2 - s * s));  // => a 2 cuentas/ms: media 6.28 rad/s, rizado eficaz 0.18 rad/s

    motor_t mi = {0};
    control_t ci = {0};
    medidas_t mm = {0};
    uint8_t peor = 0;
    int32_t refs[6] = {80, 0, -80, 80, 2, -2};  // inversiones, a toda velocidad y despacio
    for (int k = 0; k < 3000; k++) {
        if (k % 500 == 0) control_velocidad(&ci, refs[k / 500]);
        sim_ms(&ci, &mi, 0, &mm);
        if (ci.mal_sentido > peor) peor = ci.mal_sentido;
    }
    printf("inversiones: estado %d, %u ms seguidos como mucho al reves de 20\n", ci.estado, peor);  // => inversiones: estado 0, 8 ms seguidos como mucho al reves de 20
}
```

La posición, con carga:

```c
#include <stdio.h>
#include <stdlib.h>
#include "sim.h"

// Cuelga una carga en el eje de salida durante 3 s; devuelve el mayor desvío, en cuentas.
static long cargar(control_t *c, motor_t *m, double par) {
    medidas_t med = {0};
    long desvio = 0;
    m->par_salida = par;
    for (int k = 0; k < 3000; k++) {
        sim_ms(c, m, 0, &med);
        long e = 93850 - motor_cuentas(m);
        if (labs(e) > labs(desvio)) desvio = e;
    }
    return desvio;
}

int main(void) {
    motor_t m = {0};
    control_t c = {0};
    medidas_t med = {0};
    control_ir_a(&c, 93850);                   // 90 grados en el eje de salida
    long emax = 0, emin = 0;
    int llega = -1;
    for (int k = 0; k < 2000; k++) {
        sim_ms(&c, &m, 0, &med);
        long e = (c.p8 >> 8) - c.ultimo;       // el error que ve el control
        if (e > emax) emax = e;
        if (e < emin) emin = e;
        if (llega < 0 && c.p8 == c.objetivo8 && labs(93850 - motor_cuentas(&m)) <= 10) llega = k + 1;
    }
    printf("90 grados: error de %ld a %ld cuentas, llega a los %d ms, final %ld, %.3f A\n", emin, emax, llega, 93850 - motor_cuentas(&m), med.pico_i);  // => 90 grados: error de -35 a 52 cuentas, llega a los 1262 ms, final 0, 0.497 A
    long d1 = cargar(&c, &m, 0.49), d2 = cargar(&c, &m, 1.18);
    printf("0,49 N.m: desvio %ld cuentas; 1,18 N.m: %ld cuentas, final %ld, u = %d\n", d1, d2, 93850 - motor_cuentas(&m), c.u);  // => 0,49 N.m: desvio 17 cuentas; 1,18 N.m: 24 cuentas, final 0, u = 115
}
```

Y las protecciones: A y B intercambiados (con y sin la alarma), el encoder desconectado y el eje bloqueado a mitad de movimiento:

```c
#include <stdio.h>
#include "sim.h"

int main(void) {
    motor_t m = {0};
    control_t c = {0};
    medidas_t med = {0};
    control_velocidad(&c, 30);
    int k = 0;
    while (c.estado == EN_MARCHA) { sim_ms(&c, &m, 1, &med); k++; }   // 1: A y B intercambiados
    printf("A y B al reves: estado %d a los %d ms, %.0f rad/s, %.2f rad\n", c.estado, k, m.w, m.theta);  // => A y B al reves: estado 1 a los 22 ms, 38 rad/s, 0.65 rad

    motor_t m2 = {0};
    control_t c2 = {0};
    control_velocidad(&c2, 30);
    for (k = 0; k < 1000; k++) { c2.mal_sentido = 0; sim_ms(&c2, &m2, 1, &med); }   // sin la alarma
    printf("sin la alarma: %.1f rad/s con u = %d\n", m2.w, c2.u);  // => sin la alarma: 41.9 rad/s con u = 96

    motor_t m3 = {0};
    control_t c3 = {0};
    control_velocidad(&c3, 30);
    double wmax = 0;
    for (k = 0; c3.estado == EN_MARCHA; k++) {           // las cuentas no cambian nunca
        motor_avanzar(&m3, control_ms(&c3, 0) * 12.0 / 800, 1e-3);
        if (m3.w > wmax) wmax = m3.w;
    }
    printf("sin encoder: estado %d a los %d ms; el motor llego a %.0f rad/s\n", c3.estado, k, wmax);  // => sin encoder: estado 2 a los 200 ms; el motor llego a 83 rad/s

    motor_t m4 = {0};
    control_t c4 = {0};
    control_ir_a(&c4, 93850);
    double bloqueo = 0;
    for (k = 0; ; k++) {
        if (k == 300) bloqueo = m4.theta;
        sim_ms(&c4, &m4, 0, &med);
        if (c4.estado != EN_MARCHA) break;
        if (k >= 300) { m4.w = 0; m4.theta = bloqueo; }  // algo atasca el eje
    }
    printf("bloqueo a los 300 ms: estado %d, %d ms despues\n", c4.estado, k - 300);  // => bloqueo a los 300 ms: estado 2, 200 ms despues
}
```

### En el ATmega

La UART, el puente del capítulo 11 de *Potencia* sin cambiar una línea, el encoder y el control:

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
// archivo: puente.h
// El puente H del proyecto: QA y QB (MIRF9540N, con el driver del capítulo 8) en PD6 y PD7;
// QC y QD (IRLZ44N) en OC1A (PB1) y OC1B (PB2). PWM de 20 kHz en signo y magnitud.
#ifndef PUENTE_H
#define PUENTE_H
#include <avr/io.h>

#define TOP_PWM 799u                    // 16 MHz / 800 = 20 kHz

static inline void puente_iniciar(void) {
    PORTD &= ~(_BV(PD6) | _BV(PD7));    // los dos de arriba, apagados
    DDRD |= _BV(PD6) | _BV(PD7);
    PORTB &= ~(_BV(PB1) | _BV(PB2));    // los de abajo, a 0 mientras no haya PWM
    DDRB |= _BV(PB1) | _BV(PB2);
    ICR1 = TOP_PWM;
    TCCR1A = _BV(WGM11);                // modo 14: fast PWM con TOP = ICR1; salidas desconectadas
    TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS10);
}

// La única función que toca los pines del puente. dir: +1 adelante (QA fijo y PWM en QD),
// -1 atrás (QB fijo y PWM en QC), 0 todo apagado. d de 0 a 800.
static inline void puente_aplicar(int8_t dir, uint16_t d) {
    static int8_t dir_actual = 0;
    if (dir != dir_actual) {            // cambio de sentido: primero, todo apagado
        TCCR1A &= ~(_BV(COM1A1) | _BV(COM1B1));
        PORTD &= ~(_BV(PD6) | _BV(PD7));
        dir_actual = 0;
        if (dir == 0) return;
        PORTD |= (dir > 0) ? _BV(PD6) : _BV(PD7);
        dir_actual = dir;
    }
    if (dir == 0) return;
    uint8_t com = (dir > 0) ? _BV(COM1B1) : _BV(COM1A1);
    if (d == 0) {
        TCCR1A &= ~com;                 // 0 %: el pin vuelve a PORTB, que está a 0
    } else {
        if (dir > 0) OCR1B = d - 1; else OCR1A = d - 1;
        TCCR1A |= com;
    }
}
#endif
```

```avr
// archivo: encoder.h
// encoder.h: el encoder de cuadratura en PD2 (A, INT0) y PD3 (B, INT1), contando los 4 flancos.
#ifndef ENCODER_H
#define ENCODER_H
#include <avr/interrupt.h>
#include <avr/io.h>
#include <util/atomic.h>

// Índice: (estado anterior << 2) | estado nuevo, con estado = (B << 1) | A. Adelante (A por
// delante de B), los estados van 0, 1, 3, 2, 0: +1 cada flanco. Un salto de dos (los dos canales
// a la vez) no se puede saber hacia dónde va: 0.
static const int8_t ENCODER_PASO[16] = {0, 1, -1, 0, -1, 0, 0, 1, 1, 0, 0, -1, 0, -1, 1, 0};

static volatile int32_t encoder_cuentas;
static volatile uint8_t encoder_estado;

ISR(INT0_vect) {
    uint8_t nuevo = (PIND >> PD2) & 3;              // PD2 = A, PD3 = B
    encoder_cuentas += ENCODER_PASO[(encoder_estado << 2) | nuevo];
    encoder_estado = nuevo;
}
ISR(INT1_vect, ISR_ALIASOF(INT0_vect));

static inline void encoder_iniciar(void) {
    DDRD &= ~(_BV(PD2) | _BV(PD3));                 // entradas (las salidas del E30A son TTL)
    encoder_estado = (PIND >> PD2) & 3;
    EICRA = _BV(ISC10) | _BV(ISC00);                // INT0 e INT1 en cualquier cambio
    EIFR = _BV(INTF1) | _BV(INTF0);
    EIMSK = _BV(INT1) | _BV(INT0);
}

static inline int32_t encoder_leer(void) {         // cuatro bytes que la interrupción cambia
    int32_t n;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { n = encoder_cuentas; }
    return n;
}
#endif
```

```avr
// archivo: control.h
// control.h: velocidad y posición del motor de referencia con el encoder, cada milisegundo.
// La misma lógica en el PC (con el motor simulado) y en el ATmega (con el puente H).
#ifndef CONTROL_H
#define CONTROL_H
#include <stdint.h>

// Unidades: velocidad en cuentas por milisegundo (1 = 3,14 rad/s en el motor), con 8 bits de
// fracción (Q8) en las consignas; tensión en cuentas del Timer1 (800 = 12 V, con signo).
#define D_MAX 760           // el 95 % del periodo
#define KP64 992            // Kp = 0,074 V/(rad/s) = 15,5 cuentas por cuenta/ms, por 64
#define KI64 72             // Kp·Ts/Ti = 15,5/13,8 = 1,12 por milisegundo, por 64
#define KW 1169             // k·ω: 4,566 cuentas del Timer1 por cuenta/ms, por 256
#define RI 156              // R·I: 4,33 ohmios por 0,54 A, en cuentas del Timer1
#define KPOS_SHIFT 5        // posición: ω_ref = error / 32 cuentas/ms por cuenta (31,25 s⁻¹)
#define V_MAX8 20480        // 80 cuentas/ms (251 rad/s) en Q8
#define A_MAX8 256          // 1 cuenta/ms por milisegundo (3142 rad/s²) en Q8
#define U_ACTIVA 50         // 0,75 V: por encima de la zona muerta, el motor tiene que moverse
#define MS_SENTIDO 20
#define MS_QUIETO 200

typedef enum { EN_MARCHA, FALLO_SENTIDO, FALLO_QUIETO } estado_t;
typedef enum { VELOCIDAD, POSICION } modo_t;

typedef struct {
    modo_t modo;
    estado_t estado;
    int32_t ref8;           // consigna de velocidad (modo VELOCIDAD), Q8
    int32_t objetivo8;      // posición final (modo POSICION), en cuentas, Q8
    int32_t p8, v8;         // el perfil: posición y velocidad de la consigna, Q8
    int32_t i64;            // la integral del PI, en 1/64 de cuenta del Timer1
    int32_t ultimo;         // las cuentas del encoder en el milisegundo anterior
    int16_t u;              // la tensión aplicada, en cuentas del Timer1 con signo
    int16_t w;              // la última velocidad medida, en cuentas/ms
    uint8_t mal_sentido, quieto;
} control_t;

static inline int32_t acotar(int32_t x, int32_t lo, int32_t hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

// Un paso del perfil trapezoidal hacia objetivo8: acelera, sigue a V_MAX8 o frena a tiempo.
static inline int32_t perfil_paso(control_t *c) {
    int32_t resto = c->objetivo8 - c->p8;
    int32_t sentido = resto >= 0 ? 1 : -1;
    int32_t v = c->v8 * sentido;                       // la velocidad, en el sentido del resto
    int32_t frenada = v > 0 ? v * v / (2 * A_MAX8) : 0;
    if (resto * sentido <= frenada + v) v -= A_MAX8;   // si no frena ya, se pasa
    else v += A_MAX8;
    v = acotar(v, 0, V_MAX8);
    if (resto * sentido <= v) {                        // el último paso: justo al objetivo
        c->p8 = c->objetivo8;
        c->v8 = 0;
    } else {
        c->p8 += v * sentido;
        c->v8 = v * sentido;
    }
    return c->v8;
}

// Órdenes: una velocidad (en cuentas/ms) o una posición (en cuentas desde el arranque). Al pasar
// a posición, el perfil sale de donde está el motor y a la velocidad que lleva: sin saltos.
static inline void control_velocidad(control_t *c, int32_t ref) {
    c->modo = VELOCIDAD;
    c->ref8 = acotar(ref, -V_MAX8 / 256, V_MAX8 / 256) * 256;
}

static inline void control_ir_a(control_t *c, int32_t objetivo) {
    if (c->modo != POSICION) {
        c->p8 = c->ultimo * 256;
        c->v8 = (int32_t)c->w * 256;
        c->modo = POSICION;
    }
    c->objetivo8 = objetivo * 256;
}

// Cada milisegundo: las cuentas del encoder. Devuelve la tensión, en cuentas del Timer1.
static inline int16_t control_ms(control_t *c, int32_t cuentas) {
    int32_t w = cuentas - c->ultimo;
    c->ultimo = cuentas;
    c->w = (int16_t)w;
    if (c->estado != EN_MARCHA) return c->u = 0;
    int32_t ref8 = c->ref8;
    if (c->modo == POSICION)
        ref8 = perfil_paso(c) + ((c->p8 - cuentas * 256) >> KPOS_SHIFT);
    int32_t e8 = ref8 - w * 256;
    int32_t bemf = (w * KW) >> 8;                      // k·ω medida, en cuentas del Timer1
    int32_t lo = acotar(bemf - RI, -D_MAX, D_MAX), hi = acotar(bemf + RI, -D_MAX, D_MAX);
    int32_t v64 = 64 * ((ref8 * KW) >> 16) + ((KP64 * e8) >> 8) + c->i64;
    int32_t u64 = acotar(v64, 64 * lo, 64 * hi);
    int32_t di = (KI64 * e8) >> 8;
    if (v64 == u64 || (v64 > u64) != (di > 0))         // pinza contra los topes del momento
        c->i64 = acotar(c->i64 + di, -64L * D_MAX, 64L * D_MAX);
    int32_t u = u64 / 64;
    if ((u > U_ACTIVA && w < -1) || (u < -U_ACTIVA && w > 1)) {
        if (++c->mal_sentido >= MS_SENTIDO) c->estado = FALLO_SENTIDO;
    } else {
        c->mal_sentido = 0;
    }
    if ((u > U_ACTIVA || u < -U_ACTIVA) && w == 0 && (ref8 >= 256 || ref8 <= -256)) {   // se le pide moverse
        if (++c->quieto >= MS_QUIETO) c->estado = FALLO_QUIETO;
    } else {
        c->quieto = 0;
    }
    if (c->estado != EN_MARCHA) u = 0;
    if ((u > 0 && c->u < 0) || (u < 0 && c->u > 0)) u = 0;   // cambio de sentido: 1 ms apagado
    return c->u = (int16_t)u;
}
#endif
```

El encoder, con un generador de cuadratura en PD4 y PD5 cableado a PD2 y PD3 (las directivas `puente`):

```avr
// puente: PD4 -> PD2
// puente: PD5 -> PD3
#include "uart.h"
#include "encoder.h"
#include <avr/sleep.h>
#include <util/delay.h>

static const uint8_t GRAY[4] = {0, 1, 3, 2};        // (B << 1) | A, adelante
static uint8_t fase;

static void paso(int8_t sentido) {                  // un flanco de un encoder de mentira
    fase = (uint8_t)(fase + sentido) & 3;
    uint8_t g = GRAY[fase];
    PORTD = (uint8_t)((PORTD & ~(_BV(PD4) | _BV(PD5))) | ((g & 1) << PD4) | ((g & 2) << (PD5 - 1)));
}

static uint16_t rafaga(uint16_t n) {                // n flancos adelante, tan deprisa como se pueda
    TCNT1 = 0;
    for (uint16_t k = 0; k < n; k++) paso(1);
    return TCNT1;
}

int main(void) {
    uart_iniciar();
    DDRD |= _BV(PD4) | _BV(PD5);
    encoder_iniciar();
    sei();
    for (uint16_t k = 0; k < 1000; k++) { paso(1); _delay_us(10); }
    for (uint16_t k = 0; k < 300; k++) { paso(-1); _delay_us(10); }
    int32_t despacio = encoder_leer();
    TCCR1B = _BV(CS10);                             // el Timer1 cuenta ciclos
    uint16_t con = rafaga(200);
    _delay_us(10);
    int32_t deprisa = encoder_leer() - despacio;
    EIMSK = 0;
    uint16_t sin = rafaga(200);
    printf("1000 adelante y 300 atras: %ld cuentas\n", (long)despacio);  // => 1000 adelante y 300 atras: 700 cuentas
    printf("rafaga de 200: %ld cuentas\n", (long)deprisa);  // => rafaga de 200: 200 cuentas
    printf("%u ciclos con interrupciones, %u sin ellas: %u por flanco\n", con, sin, (con - sin) / 200);  // => 25203 ciclos con interrupciones, 6203 sin ellas: 95 por flanco
    cli();
    sleep_mode();
}
```

Ida y vuelta sin perder una cuenta, también en la ráfaga, donde cada flanco llega tan pronto como el anterior termina su interrupción: 25 203 ciclos con interrupciones y 6203 sin ellas, 95 por flanco.

El coste del control, en modo velocidad y en modo posición (con la división de la distancia de frenada):

```avr
#include "uart.h"
#include "control.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

control_t c;

__attribute__((noinline)) int16_t paso(int32_t n) { return control_ms(&c, n); }

static uint16_t medir(int32_t n, int16_t *u) {
    TCNT1 = 0;
    *u = paso(n);
    return TCNT1;
}

int main(void) {
    uart_iniciar();
    TCCR1B = _BV(CS10);
    int16_t u1, u2;
    c.ref8 = 30L * 256;
    uint16_t velocidad = medir(0, &u1);
    c = (control_t){.modo = POSICION, .objetivo8 = 93850L * 256, .v8 = 40L * 256, .p8 = 20000L * 256, .ultimo = 19960};
    uint16_t posicion = medir(20000, &u2);
    printf("velocidad: u = %d en %u ciclos\n", u1, velocidad);  // => velocidad: u = 156 en 1437 ciclos
    printf("posicion: u = %d en %u ciclos\n", u2, posicion);  // => posicion: u = 228 en 2000 ciclos
    cli();
    sleep_mode();
}
```

1437 y 2000 ciclos: 125 µs por milisegundo en el peor caso, un 12,5 %. Con el encoder a la consigna máxima, un 47,5 %, queda un 40 % libre.

Y el firmware completo. Sin motor ni encoder en el simulador, la orden `v 30` llega por la UART en los primeros milisegundos, el lazo aplica el tope (156 cuentas: QA encendido, OCR1B = 155) y, como las cuentas no se mueven, la alarma «quieto» apaga el puente 200 ms después:

```avr
// uart-entrada: v 30\n
#include "uart.h"
#include "puente.h"
#include "encoder.h"
#include "control.h"
#include <avr/sleep.h>
#include <avr/wdt.h>
#include <stdlib.h>

static volatile uint8_t tic;
ISR(TIMER2_COMPA_vect) { tic = 1; }                 // cada milisegundo

static volatile char linea[12];
static volatile uint8_t largo, lista;

ISR(USART_RX_vect) {                                // como en el capítulo 27
    char ch = UDR0;
    if (lista) return;
    if (ch == '\n' || ch == '\r') {
        linea[largo] = 0;
        lista = largo > 0;
        largo = 0;
    } else if (largo < sizeof linea - 1) {
        linea[largo++] = ch;
    }
}

// v 30: 30 cuentas/ms (94 rad/s en el motor); p 90: el eje de salida a 90 grados del arranque.
static void ordenes(control_t *c) {
    if (!lista) return;
    int32_t valor = atol((const char *)linea + 1);
    if (linea[0] == 'v') control_velocidad(c, valor);
    if (linea[0] == 'p') control_ir_a(c, valor * 375400 / 360);   // 2000 · 187,7 cuentas por vuelta
    lista = 0;
}

static void aplicar(int16_t u) {
    if (u > 0) puente_aplicar(1, (uint16_t)u);
    else if (u < 0) puente_aplicar(-1, (uint16_t)-u);
    else puente_aplicar(0, 0);
}

int main(void) {
    uart_iniciar();
    puente_iniciar();
    encoder_iniciar();
    TCCR2A = _BV(WGM21);                            // Timer2 en CTC: 16 MHz / 128 / 125 = 1 kHz
    OCR2A = 124;
    TCCR2B = _BV(CS22) | _BV(CS20);
    TIMSK2 = _BV(OCIE2A);
    UCSR0B |= _BV(RXCIE0);
    wdt_enable(WDTO_60MS);
    sei();
    control_t c = {0};
    int16_t u10 = 0;
    uint8_t pd6_10 = 0;
    uint16_t ocr_10 = 0;
    uint16_t t_fallo = 0;
    for (uint16_t ms = 1; ms <= 260; ms++) {
        while (!tic) sleep_mode();
        tic = 0;
        wdt_reset();
        ordenes(&c);
        aplicar(control_ms(&c, encoder_leer()));
        if (ms == 10) {
            u10 = c.u;
            pd6_10 = (PORTD >> PD6) & 1;
            ocr_10 = OCR1B;
        }
        if (c.estado != EN_MARCHA && t_fallo == 0) t_fallo = ms;
    }
    cli();
    wdt_disable();
    printf("10 ms: u = %d, PD6 = %u, OCR1B = %u\n", u10, pd6_10, ocr_10);  // => 10 ms: u = 156, PD6 = 1, OCR1B = 155
    printf("fallo %d a los %u ms; PD6 = %u, PWM %s\n", c.estado, t_fallo, (PORTD >> PD6) & 1, (TCCR1A & (_BV(COM1A1) | _BV(COM1B1))) ? "conectado" : "desconectado");  // => fallo 2 a los 206 ms; PD6 = 0, PWM desconectado
    sleep_mode();
}
```

Por qué cada valor de la tabla de medidas esperadas:

- **Las cuentas por vuelta y la frecuencia** salen del bloque de Python: 2000 · 187,7, y 521 rad/s entre 2π por 500 líneas.
- **El escalón de velocidad** llega en 17 ms porque el tope de corriente limita la aceleración: (k·0,54 A − Tf)/J = 5800 rad/s² sin carga, y hasta 85 rad/s son unos 15 ms; la prealimentación y la pinza dejan el sobrepico en 0,2 %. El pico de corriente, 0,52 A, es el tope (0,54 A en régimen) con la bobina.
- **El movimiento de 90°**: 93 850 cuentas a 80 cuentas/ms son 1173 ms, más los 80 ms de la rampa; el error de seguimiento sale de las rampas de aceleración (la prealimentación de velocidad no incluye la de corriente del capítulo 25).
- **El desvío con carga**: la carga entra de golpe; el proporcional de posición y el PI de velocidad la frenan en decenas de cuentas y la integral la devuelve a cero. Con 1,18 N·m (casi el límite de 1,24 N·m de la reductora) la corriente es de 0,40 A, por debajo del tope.
- **Las alarmas**: 20 ms de velocidad al revés más los 2 ms que tarda el motor en empezar a moverse; y 200 ms de encoder quieto desde que la consigna pide moverse.
</details>
