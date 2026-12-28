# Proyecto de mesa: un motor de inducción de juguete

En este proyecto vas a construir un motor de inducción de verdad, aunque diminuto: el estátor serán las tres bobinas del capítulo 11, con sus núcleos apuntando hacia dentro; el rotor, una **lata de refresco de aluminio** invertida que gira sobre una aguja, con un núcleo de hierro inmóvil dentro; y el inversor, el ATmega328P con el DRV8313 del capítulo 21 generando tres senoides de baja frecuencia. Es el motor de **copa de arrastre** (*drag cup*) de los antiguos contadores de energía de disco y de los servomotores de dos fases: un rotor sin barras ni hierro, una simple lámina conductora en la que el campo giratorio induce corrientes de Foucault.

Al terminar habrás medido la corriente de las bobinas, la velocidad de la lata frente a la del campo y, con un ensayo de deceleración, el par que la frena; con todo ello sacarás el **deslizamiento** de tu motor y la constante que lo liga al par, y los compararás con un modelo simplificado que el capítulo calcula de antemano. Repasa el capítulo 11 (campo giratorio, montaje de las bobinas), el 13 y el 14 (deslizamiento, par frente a velocidad, rotor de mucha resistencia), el 21 (el inversor y su firmware) y el ensayo de deceleración del capítulo 12.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**: con el libro, las hojas de datos y una libreta. Las pistas están plegadas; ábrelas solo cuando lleves un rato atascado. Y respeta estas normas:

    - Todo funciona con la **fuente de laboratorio a 12 V y la corriente limitada a 0,5 A**. Nada de la red de 230 V, ni de adaptadores abiertos.
    - **La lata gira**, hasta 900 rpm a 15 Hz, y el borde cortado de una lata **corta**. Lima o cubre con cinta el borde, trabaja con gafas y pon encima una tapa transparente (un táper o un vaso de plástico grande invertido) antes de arrancar. El firmware limita la frecuencia a 15 Hz: no lo cambies.
    - **Las bobinas se calientan**: con la modulación del 50 % disipan unos 0,7 W cada una, y el carrete es de plástico. El firmware para solo a los 120 s; toca las bobinas entre ensayo y ensayo, y si queman al tacto, espera a que se enfríen.
    - Desconecta los 12 V antes de tocar el cableado de las bobinas. El DRV8313 se protege contra cortocircuitos, pero un cable suelto que toque la lata en marcha la frena de golpe.

## Lo que necesitas

- Las **tres bobinas** del capítulo 11 (600 espiras de hilo esmaltado de 0,30 mm sobre tornillos M8 de 40 mm, unos 5,7 Ω cada una), montadas en estrella.
- El **inversor** del capítulo 21: ATmega328P a 16 MHz con su convertidor USB-serie, y un DRV8313 en una placa de módulo, con su condensador de 100 µF en VM. Pines: IN1-IN3 en PB1, PB2 y PB3; EN1-EN3 en PD5-PD7; nSLEEP en PD4; nRESET en PD3; nFAULT en PD2.
- Una **lata de refresco de 330 ml** de aluminio (no de acero: comprueba con un imán que no se pega), cortada a unos 45 mm de altura desde el fondo, y una **aguja de coser**.
- El **núcleo interior**: una pila de unos 15 mm de arandelas anchas de acero de unos 60 mm de diámetro exterior, en una **varilla roscada M8** atornillada verticalmente a una base de madera o contrachapado. La aguja va pegada en la punta de la varilla, por encima de las arandelas.
- Un **aro de fleje perforado de acero** (el galvanizado de ferretería) de unos 14 cm de diámetro, que une los extremos exteriores de los tres tornillos y cierra el camino del flujo, con tres soportes que fijen las bobinas en el plano de las arandelas.
- Un **módulo sensor de reflexión TCRT5000** con comparador (salida digital D0) y un trozo de **cinta aislante negra**.
- **Instrumentos**: multímetro, osciloscopio, una báscula de cocina que resuelva 0,1 g (o 1 g, con menos precisión) y un calibre.

## Las medidas esperadas

Las frecuencias y las corrientes salen del firmware y de la ley de Ohm, y se pueden comprobar con poco margen. El par y el deslizamiento salen de un **modelo simplificado** con varios factores supuestos: sirven para saber qué orden de magnitud esperar, no para comparar al 10 %. Tu medida es la buena.

| Etapa | Medida | Valor esperado | Margen razonable |
|---|---|---|---|
| 1 | Resistencia de cada bobina | 5,69 Ω | ±10 % (hilo y longitud) |
| 2 | Frecuencia del PWM en IN1 | 31,37 kHz | ±0,5 % (cristal) |
| 2 | Corriente de pico de una bobina a 0,2 Hz, m = 50 % | 0,500 A | ±10 % |
| 2 | Tensión de pico entre OUT1 y el punto de estrella | 2,97 V | ±5 % |
| 2 | Corriente media de la fuente de 12 V | 0,19 A (más unos 20 mA de la lógica) | ±20 % |
| 3 | Velocidad que muestra el firmware, girando la lata a mano | la que le des | — |
| 4 | Tiempo de parada de la lata desde 230 rpm | unos 40 s (con la carga supuesta) | ×0,3 a ×3 |
| 5 | Deslizamiento a 5 Hz, m = 50 % | 23 % (modelo) | entre 5 y 60 % |
| 5 | Cociente de velocidades de deslizamiento, m = 30 % frente a 50 % | 2,1 (modelo) | ±30 % |

El firmware del inversor, primero. Con la modulación al 50 % (`m 50`), la amplitud en Q7 es 64, y el pico de cada senoide en la tabla, 127·64 >> 7 = 63 cuentas de 255. La secuencia cero que añade `inversor.h` (capítulo 21) mueve las tres salidas a la vez y no llega a las bobinas, cuyo punto de estrella flota; entre cada salida y la estrella queda la senoide pura:

```python
import math

F_PWM = 16e6 / 510

def paso(f):
    return round(f * 2**32 / F_PWM)

print(f"PWM {F_PWM:.1f} Hz; paso a 5 Hz {paso(5)}, a 15 Hz {paso(15)}")  # => PWM 31372.5 Hz; paso a 5 Hz 684510, a 15 Hz 2053531
AMP = 50 * 128 // 100
PICO = 127 * AMP >> 7
V_FASE = 12 * PICO / 255
print(AMP, PICO, f"{V_FASE:.3f} V")  # => 64 63 2.965 V
```

La corriente la limita la resistencia: la de la bobina más la de los dos transistores del DRV8313 que conducen en cada instante, uno por rama (0,24 Ω cada uno a 25 °C; en la estrella, cada fase ve el suyo). La inductancia de cada bobina, con el entrehierro de 4 mm entre la cabeza del tornillo y el núcleo interior, se estima con el circuito magnético del capítulo 2 (cara de 13 mm más el entrehierro, por los bordes; el hierro, ideal):

```python
R_BOB, R_DS, N, MU0 = 5.69, 0.24, 600, 4e-7 * math.pi
ENTREHIERRO = 1.0e-3 + 0.1e-3 + (65.8e-3 - 60e-3) / 2   # al aire, pared, al núcleo
CARA = math.pi * ((13e-3 + ENTREHIERRO) / 2) ** 2
L_BOB = N**2 * MU0 * CARA / ENTREHIERRO
print(f"entrehierro {ENTREHIERRO * 1e3:.1f} mm, L = {L_BOB * 1e3:.1f} mH")  # => entrehierro 4.0 mm, L = 25.7 mH

def corriente(f):
    return V_FASE / abs(complex(R_BOB + R_DS, 2 * math.pi * f * L_BOB))

for f in (0.2, 5, 15):
    i = corriente(f)
    print(f"{f:4} Hz: {i:.3f} A de pico, {i * i / 2 * R_BOB:.2f} W en cada bobina")
p_fuente = 3 * corriente(0.2) ** 2 / 2 * (R_BOB + R_DS)
print(f"{p_fuente:.2f} W de la fuente: {p_fuente / 12 * 1e3:.0f} mA")  # => 2.22 W de la fuente: 185 mA
```

```text
 0.2 Hz: 0.500 A de pico, 0.71 W en cada bobina
   5 Hz: 0.495 A de pico, 0.70 W en cada bobina
  15 Hz: 0.463 A de pico, 0.61 W en cada bobina
```

Medio amperio de pico, muy lejos de los 2,5 A del DRV8313: aquí manda la bobina, no el puente. La reactancia apenas cuenta (a 15 Hz, 2,4 Ω frente a 5,93 Ω), así que, a diferencia de un motor de verdad, no hace falta subir la tensión con la frecuencia (el control V/f del capítulo 22): a estas frecuencias, la corriente es casi la misma. El dato de 25,7 mH es una estimación de orden de magnitud: la constante de tiempo L/R, unos 4 ms, es mucho mayor que el periodo del PWM (32 µs), así que la corriente apenas tiene rizado.

El **modelo del par**. La lata es una lámina de aluminio de espesor t y radio a. Bajo cada polo, el campo es radial; si la lámina se mueve respecto a él a una velocidad v, se induce en ella un campo eléctrico v·B, que mueve una densidad de corriente σ·v·B a lo largo del eje de la lata; esa corriente, en el mismo campo, sufre una fuerza σ·v·B² por unidad de volumen, que frena el movimiento relativo. Si el campo es una onda senoidal de amplitud B₁ que gira a ω_s y la lata gira a ω, integrando por toda la pared:

T = k_e · π · σ · t · h · a³ · B₁² · (ω_s − ω)

Es la recta de par de un motor de inducción con un rotor de muchísima resistencia: el par máximo está en el arranque y cae linealmente hasta cero en el sincronismo (el caso extremo de la figura del rotor bobinado del capítulo 14). El modelo hace cuatro simplificaciones, y conviene tenerlas a la vista:

- **Sin reacción del rotor**: las corrientes de la lata no cambian el campo. Es correcto aquí, porque el campo que crean es una fracción μ₀·σ·t·a·(ω_s − ω) del que reciben, del orden del 0,3 %.
- **El campo en el entrehierro**, μ₀·N·Î/g, con un factor de **0,7 supuesto** por las fugas: parte del flujo de cada tornillo no cruza la lata.
- **Tres polos estrechos** en lugar de un devanado repartido: de su campo solo se cuenta el armónico fundamental, B₁ = (3/2)·(2/π)·B·sen(α/2), con α el ángulo que abarca la cara del polo vista desde el eje (los armónicos espaciales del capítulo 11 también hacen par, en parte en contra, y se ignoran).
- **k_e = 0,5 supuesto**: la corriente inducida bajo un polo tiene que volver por la lámina fuera del polo, y en ese camino pierde par (el efecto de los extremos de los motores lineales).

```python
SIGMA = 0.42 * 5.8e7                     # aleación 3004: un 42 % del cobre recocido
PARED, RADIO = 0.1e-3, 33e-3
ANCHO = 13e-3 + ENTREHIERRO              # cara del polo más el borde

def k_par(f, fugas=0.7, extremos=0.5):
    b = fugas * MU0 * N * corriente(f) / ENTREHIERRO
    b1 = 1.5 * (2 / math.pi) * b * math.sin(ANCHO / RADIO / 2)
    return extremos * math.pi * SIGMA * PARED * ANCHO * RADIO**3 * b1**2, b, b1

k5, b5, b1_5 = k_par(5)
print(f"B = {b5 * 1e3:.0f} mT bajo el polo, B1 = {b1_5 * 1e3:.1f} mT, k = {k5:.2e} N·m·s")  # => B = 65 mT bajo el polo, B1 = 15.9 mT, k = 5.91e-07 N·m·s
print(f"reacción del rotor a 30 rad/s de deslizamiento: {MU0 * SIGMA * PARED * RADIO * 30:.4f}")  # => reacción del rotor a 30 rad/s de deslizamiento: 0.0030
print(f"par de arranque a 5 Hz: {k5 * 2 * math.pi * 5 * 1e6:.1f} µN·m")  # => par de arranque a 5 Hz: 18.6 µN·m
```

Unos 19 µN·m: el par de un mosquito. Basta, porque la lata pesa unos gramos y casi no tiene rozamiento, pero obliga a cuidar la aguja. La conductividad de la aleación 3004 de las latas (un 42 % IACS) es un dato de tablas de materiales y el espesor de la pared, unas décimas de milímetro según la zona: mide el tuyo con el calibre en el borde cortado y cámbialo en el modelo.

Falta la **carga**: el rozamiento de la aguja y el del aire. Para el modelo previo se supone T = T₀ + c·ω², con T₀ = 2 µN·m y c = 4·10⁻⁹ N·m·s² (un rozamiento seco más uno aerodinámico, de órdenes de magnitud razonables para una lata en una aguja, pero **supuestos**); en la etapa 4 los medirás. El punto de trabajo es donde se cruzan la recta del motor y la curva de la carga:

```python
T0, C_AIRE = 2e-6, 4e-9

def punto(f, k, t0=T0, c=C_AIRE):
    """Velocidad (rad/s) a la que el par del modelo iguala la carga t0 + c·w²."""
    ws = 2 * math.pi * f
    return (-k + math.sqrt(k * k - 4 * c * (t0 - k * ws))) / (2 * c)

for f in (5, 10, 15):
    w = punto(f, k_par(f)[0])
    print(f"{f:2} Hz: {w * 30 / math.pi:3.0f} rpm, deslizamiento {1 - w / (2 * math.pi * f):.0%}")
```

```text
 5 Hz: 230 rpm, deslizamiento 23%
10 Hz: 429 rpm, deslizamiento 29%
15 Hz: 585 rpm, deslizamiento 35%
```

![Gráfica del par en micronewton metro frente a la velocidad en rpm, de 0 a 900 rpm. Tres rectas azules, una por frecuencia, bajan desde el par de arranque hasta cero en la velocidad de sincronismo: la de 5 Hz desde unos 19 µN·m hasta 300 rpm, la de 10 Hz desde unos 35 hasta 600 rpm y la de 15 Hz desde unos 49 hasta 900 rpm. Una curva amarilla, la carga supuesta, parte de 2 µN·m y sube como una parábola hasta unos 37 µN·m a 900 rpm. Los cruces, marcados con círculos, están en unas 230, 429 y 585 rpm.](figures/16-slip-model.svg "El modelo simplificado: rectas de par del motor de lata y una carga supuesta; los cruces son los puntos de trabajo")

Lo que el modelo predice con más seguridad no es el número, sino las **proporciones**: como el par va con B², y B con la corriente, bajar la modulación del 50 al 30 % divide la constante del par por (37/63)², casi por tres, y la velocidad de deslizamiento (ω_s − ω) crece en la misma proporción si la carga no cambia mucho:

```python
AMP_30 = 30 * 128 // 100
PICO_30 = 127 * AMP_30 >> 7
k30 = k5 * (PICO_30 / PICO) ** 2
w50, w30 = punto(5, k5), punto(5, k30)
ws = 2 * math.pi * 5
print(PICO_30, f"{(ws - w30) / (ws - w50):.1f}")  # => 37 2.1
```

El cociente no es 2,9 porque al ir más despacio la carga del aire baja: la lata pierde velocidad, pero el par que necesita también disminuye. Por último, la parada de la etapa 4, con la carga supuesta y la inercia de la lata (pared de 45 mm de 2,5 g y fondo de 2,5 g, un ejemplo; tú pesarás los tuyos). La ecuación J·dω/dt = −(T₀ + c·ω²) tiene solución cerrada:

```python
M_PARED, M_FONDO = 2.5e-3, 2.5e-3
J = (M_PARED + M_FONDO / 2) * RADIO**2      # cilindro de pared fina más un disco
w0 = punto(5, k5)
t_parada = J / math.sqrt(T0 * C_AIRE) * math.atan(w0 * math.sqrt(C_AIRE / T0))
print(f"J = {J:.2e} kg·m², parada desde {w0 * 30 / math.pi:.0f} rpm en {t_parada:.0f} s")  # => J = 4.08e-06 kg·m², parada desde 230 rpm en 38 s
```

![A la izquierda, vista desde arriba del motor de lata: un aro de fleje grande; dentro, tres bobinas de eje radial a 0, 120 y 240 grados, rotuladas a, b y c, con los tornillos asomando por dentro hacia la lata; en el centro, el círculo de la lata y, dentro, el del núcleo de arandelas, algo menor, con el punto de la aguja en el centro. Una marca negra en la pared de la lata y, fuera, el sensor, entre las bobinas a y b. A la derecha, un corte: una base, una varilla roscada vertical con la pila de arandelas que forma el núcleo y, encima, la aguja; sobre la aguja, la lata invertida, con el fondo arriba y la pared bajando hasta por debajo de las arandelas; a los lados, a la altura de las arandelas, la cabeza de un tornillo y su bobina a cada lado, con un pequeño hueco hasta la pared de la lata; arriba a la izquierda, el sensor frente a la cinta negra de la pared.](figures/16-can-motor.svg "El motor de lata: estátor de tres polos con su aro de retorno, núcleo inmóvil de arandelas y la lata girando sobre la aguja")

## Etapa 1: el estátor y el núcleo

Monta las tres bobinas con los ejes en un mismo plano horizontal, a 120° entre sí, con la **cabeza del tornillo hacia dentro**: la cabeza hexagonal de 13 mm hace de cara del polo, más ancha que la caña de 8 mm. Los extremos roscados salen por los agujeros del aro de fleje y se aprietan con tuercas; el aro cierra el circuito magnético por fuera, como la culata de un motor. En el centro, la varilla roscada vertical con la pila de arandelas, a la altura de las cabezas de los tornillos.

Coloca las bobinas de modo que, con la lata puesta, quede **1 mm** entre cada cabeza y la pared de aluminio. Con arandelas de 60 mm y una lata de 65,8 mm por dentro, quedan 2,9 mm entre la pared y las arandelas: 4 mm de entrehierro en total, el del modelo. Si tus arandelas son de otro diámetro o tu lata es distinta, calcula tu entrehierro y cámbialo en el modelo; el par va con 1/g², así que cada milímetro cuenta.

Mide la resistencia de cada bobina con el multímetro (5,69 Ω esperados, del capítulo 11) y une sus finales en el punto de estrella. Conecta los principios a OUT1, OUT2 y OUT3 en el orden a, b, c, en el **sentido contrario a las agujas del reloj** visto desde arriba: así, la secuencia a, b, c hace girar el campo en ese sentido.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué hace falta el núcleo interior, si la lata no es de hierro?</summary>

Sin él, el flujo que sale de la cabeza de un tornillo tendría que volver por el aire, en un camino de varios centímetros, y el campo en la lata sería decenas de veces menor. Con el núcleo, el flujo cruza la pared de la lata en sentido radial, entra en las arandelas, sale por los otros dos polos (las corrientes de las tres fases suman cero) y vuelve por el aro. El circuito magnético se reduce a dos entrehierros de 4 mm en serie con hierro. Es la misma razón por la que el rotor de un motor de inducción de verdad está lleno de chapa, aunque la corriente vaya solo por las barras. Que el núcleo no gire es lo que permite que el rotor sea solo una lámina ligera: es el principio del motor de copa de arrastre.
</details>

## Etapa 2: el inversor y la corriente

El firmware usa los tres ficheros del capítulo 21, sin cambiar nada: el `uart.h` de los demás libros, la tabla del seno y `inversor.h`. Cópialos de allí; aquí se repiten para que el proyecto sea completo.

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

El programa principal (lo escribes tú: la solución está al final) añade tres cosas: órdenes por la UART (`f 5` para la frecuencia, `m 50` para la modulación, `p` para parar), un cronómetro con el Timer0, que el inversor no usa, y la medida de la velocidad con el sensor. Empieza por la parte del inversor y compruébala sin rotor:

1. Con el osciloscopio en IN1 (PB1), mide la frecuencia del PWM: 31,37 kHz. El ciclo de trabajo varía despacio, siguiendo la senoide.
2. Ordena `f 0.2`: el campo dará una vuelta cada 5 s. Pon el multímetro, en la escala de amperios de continua, en serie con la bobina a: su lectura irá de −0,50 a +0,50 A y vuelta, despacio. El multímetro promedia el PWM y sigue la senoide porque es muy lenta.
3. Con el multímetro en voltios de continua entre OUT1 y el punto de estrella, la lectura oscilará entre −2,97 y +2,97 V. Si en lugar de eso mides OUT1 respecto a masa, verás una onda entre unos 3,5 y 8,5 V que no es senoidal: es la senoide más la secuencia cero, que la estrella no ve.
4. Mide la corriente de la fuente: unos 0,19 A más lo que consuman el ATmega y el DRV8313.

<details class="ej" markdown="1">
<summary>Pista: la corriente de pico es mucho menor que 0,50 A, pero las tres bobinas miden bien</summary>

Mira primero la modulación: el firmware arranca con `m 50`, y si has escrito `m 5` (cinco por ciento) la corriente será diez veces menor. Después, la tensión entre OUT1 y la estrella: si es la esperada, el problema está en el multímetro (escala de miliamperios con su fusible fundido, o una resistencia interna grande en esa escala). Si no lo es, mira si los tres EN están a 1: con una fase al aire, las otras dos llevan la misma corriente con signos opuestos, y el campo no gira (el caso del motor que pierde una fase, capítulo 15).
</details>

## Etapa 3: el rotor y el sensor

Corta la lata a unos 45 mm desde el fondo, con un cúter y paciencia, y lima el borde. Marca con un punzón un **hoyuelo en el centro del fondo, por dentro**: ahí apoya la punta de la aguja, y el hoyuelo la centra. La lata tiene que quedar a la misma altura que las arandelas, con su borde inferior un par de milímetros por debajo de ellas, y girar libre al darle con el dedo: si roza con una cabeza de tornillo, se para en una vuelta. Equilíbrala: si siempre se detiene en la misma posición, pesa más por ese lado; un trocito de cinta en el lado opuesto lo corrige.

Pega una tira de cinta aislante negra de 1 cm de ancho, vertical, en la pared, por encima de los polos, y coloca el sensor TCRT5000 a 2 o 3 mm de ella. El aluminio refleja y la cinta no: el comparador del módulo da un flanco por vuelta. Conecta su salida D0 a PB0 (con el *pull-up* interno activado) y su alimentación a los 5 V del ATmega. Ajusta el potenciómetro del módulo hasta que su LED se encienda y apague limpiamente al pasar la cinta a mano.

El firmware mide el tiempo entre dos flancos de subida con el Timer0 (cuentas de 4 µs) y calcula las rpm: a 230 rpm, una vuelta son 261 ms, unas 65.000 cuentas, así que la resolución sobra. Haz girar la lata a mano y comprueba que el número tiene sentido.

<details class="ej" markdown="1">
<summary>Pista: la velocidad medida sale el doble (o la mitad) de la real</summary>

El doble: el sensor ve dos flancos por vuelta, porque además de la cinta detecta otra zona oscura (la costura de la lata, una abolladura, el borde de la etiqueta pintada) o porque el comparador rebota al pasar la cinta. Mira la salida D0 con el osciloscopio mientras giras la lata despacio. La mitad: un flanco se pierde porque la cinta es demasiado estrecha para la velocidad del comparador, o porque el umbral está justo en el límite. Ajusta el potenciómetro y, si hace falta, usa una cinta más ancha.
</details>

## Etapa 4: la carga, con un ensayo de deceleración

Antes de medir el deslizamiento, mide lo que frena la lata: es el par que el motor tiene que dar. El método es el ensayo de deceleración del capítulo 12: lleva la lata a velocidad con el motor (`f 5`), apágalo (`p`: las salidas quedan al aire y no frenan) y apunta la velocidad que imprime el firmware cada segundo hasta que se pare. Sin par motor, J·dω/dt = −T_carga(ω): la pendiente de la curva de parada, por la inercia, es el par de carga a cada velocidad.

La inercia: pesa la lata cortada (con la cinta y lo que le hayas pegado) y estima por separado el fondo, que es más grueso que la pared (pesa un recorte de pared de área conocida y deduce la masa de la pared por su área). Con la pared como cilindro de pared fina y el fondo como un disco, J = (m_pared + m_fondo/2)·a².

Con la lista de tiempos y velocidades, ajusta T₀ y c por mínimos cuadrados: −J·dω/dt frente a ω² es una recta de ordenada T₀ y pendiente c. La función de abajo lo hace; para probarla, se alimenta con una parada **sintética**, calculada con la carga supuesta y redondeada a décimas de rpm como las imprime el firmware (no son medidas):

```python
def ajustar(tiempos, rpm, j):
    """T0 y c de una parada: regresión de -J·dw/dt frente a w², con derivadas centradas."""
    w = [n * math.pi / 30 for n in rpm]
    xs, ys = [], []
    for k in range(1, len(w) - 1):
        if w[k + 1] <= 0:
            break
        xs.append(w[k] ** 2)
        ys.append(-j * (w[k + 1] - w[k - 1]) / (tiempos[k + 1] - tiempos[k - 1]))
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    c = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - c * mx, c

def parada_sintetica(w0, j, t0, c, paso=1.0):
    q = math.sqrt(t0 * c)
    total = j / q * math.atan(w0 * math.sqrt(c / t0))
    tiempos = [k * paso for k in range(int(total / paso) + 1)]
    rpm = [round(math.sqrt(t0 / c) * math.tan(math.atan(w0 * math.sqrt(c / t0)) - q * t / j)
                 * 30 / math.pi, 1) for t in tiempos]
    return tiempos, rpm

tiempos, rpm = parada_sintetica(w0, J, T0, C_AIRE)
t0_aj, c_aj = ajustar(tiempos, rpm, J)
print(len(tiempos), rpm[:4])
print(f"T0 = {t0_aj * 1e6:.2f} µN·m, c = {c_aj * 1e9:.2f}e-9 N·m·s²")
```

```text
38 [230.1, 220.3, 210.8, 201.8]
T0 = 2.00 µN·m, c = 4.00e-9 N·m·s²
```

La función recupera los valores con los que se fabricaron los datos, con un error menor del 1 % (las derivadas centradas no son exactas). Con tus datos, el ajuste será peor: la aguja no roza siempre igual y el sensor tiene su propio error. Repite la parada tres veces y quédate con la media.

## Etapa 5: el deslizamiento

Ahora sí: arranca a 5 Hz con `m 50`, espera a que la velocidad se estabilice (unos segundos: la constante de tiempo mecánica es J dividido por la pendiente de la recta del motor, del orden de 7 s) y apunta la velocidad y el deslizamiento que imprime el firmware. Repite a 2, 10 y 15 Hz, y a 5 Hz con `m 30`. Con cada punto:

1. El **deslizamiento**, s = 1 − n/n_s, con n_s = 60·f para este estátor de un par de polos.
2. El **par** en ese punto, el de la carga a esa velocidad: T = T₀ + c·ω², con los valores de tu etapa 4.
3. La **constante del motor** medida: k = T/(ω_s − ω). Si el modelo de la recta es bueno, sale la misma a todas las frecuencias (un poco menor a 15 Hz, porque la corriente baja); compárala con los 5,9·10⁻⁷ N·m·s del modelo.

Si tu k es la mitad o el doble que la del modelo, no te extrañe: los factores 0,7 y 0,5 están puestos a ojo, el espesor de tu lata puede no ser 0,1 mm y la conductividad de su aleación puede no ser la de la tabla. Lo importante es que k no dependa de la frecuencia y que, a 30 %, salga dividida por casi tres. Si la lata no arranca sola, mira la pista de abajo.

<details class="ej" markdown="1">
<summary>Pista: la lata no arranca, o arranca solo si la empujas</summary>

Si no arranca ni empujándola, el par de arranque es menor que el rozamiento de la aguja: el hoyuelo está mal hecho (la aguja raspa en vez de pivotar), la lata roza con una cabeza o el entrehierro es mayor de lo que crees. Con 19 µN·m de par de arranque, cualquier roce gana. Si arranca solo empujándola y en cualquiera de los dos sentidos, el campo no gira: late. Es un motor monofásico (capítulo 15); mira que los tres EN estén a 1 y que las tres bobinas lleven corriente.
</details>

## Avería

Un compañero monta su motor y la lata gira, pero en **sentido contrario** al de la secuencia a, b, c y mucho más despacio que la tuya: 107 rpm a 5 Hz con `m 50`, cuando la tuya da unas 230. Las tres bobinas miden 5,7 Ω, las tres llevan 0,50 A de pico y la tensión entre cada salida y la estrella es la esperada.

<details class="ej" markdown="1">
<summary>Solución</summary>

Si las tres corrientes y las tres tensiones son correctas, el inversor está bien y el problema está en el campo que crean las bobinas: una de ellas está **conectada al revés** (su principio en la estrella y su final en la salida). Es la avería del capítulo 11, ahora con un rotor que la delata. Con la bobina c invertida, su corriente efectiva es −i_c, y la descomposición en secuencias del capítulo 4 da un campo directo de 1/3 y un **inverso de 2/3** de la amplitud normal:

```python
import cmath

A3 = cmath.exp(2j * math.pi / 3)
signos = (1, 1, -1)                        # la bobina c, al revés
directa = abs(sum(s for s in signos)) / 3
inversa = abs(sum(s * A3 ** (2 * k) for k, s in enumerate(signos))) / 3
print(f"directa {directa:.3f}, inversa {inversa:.3f}")  # => directa 0.333, inversa 0.667
```

El campo inverso gana, y la lata gira al revés. En el sentido en que gira (llamemos ω a su velocidad en ese sentido), el par es el del campo inverso con su deslizamiento menos el del directo, que ahora la frena con un deslizamiento mayor que 1: T = k·[(2/3)²·(ω_s − ω) − (1/3)²·(ω_s + ω)]. Con la carga supuesta:

```python
def par_averia(w, k=k5, ws=2 * math.pi * 5):
    return k * (inversa**2 * (ws - w) - directa**2 * (ws + w))

bajo, alto = 0.0, 2 * math.pi * 5
for _ in range(60):
    medio = (bajo + alto) / 2
    if par_averia(medio) > T0 + C_AIRE * medio**2:
        bajo = medio
    else:
        alto = medio
print(f"al revés, a {medio * 30 / math.pi:.0f} rpm; par de arranque {par_averia(0) / (k5 * ws):.2f} del normal")  # => al revés, a 107 rpm; par de arranque 0.33 del normal
```

Un tercio del par de arranque y una recta más empinada: en vacío llegaría solo a 0,6·n_s, porque el campo directo, más débil, siempre frena. Para confirmar la avería sin desmontar nada, gira el campo a 0,2 Hz con una brújula en el centro en lugar de la lata (el montaje del capítulo 11): verás que la aguja gira hacia atrás, acelerando y frenando en cada vuelta: el campo es elíptico. Invierte los dos extremos de la bobina sospechosa y vuelve a probar.
</details>

## Para ir más allá

- **Invierte el giro** cambiando dos fases en el firmware (intercambia los desfases de 171 y 85 en `inv_actualizar`, o los cables de dos bobinas). Comprueba que la velocidad es la misma en los dos sentidos: si no, la lata o la aguja no son simétricas.
- **Cambia de rotor**: una lata de acero (de conservas) no funciona como copa de arrastre, porque el hierro se queda pegado a un polo; una copa de cobre fina daría unas 2,4 veces más par que el aluminio, por su conductividad. Calcula k antes de probar.
- **Mide el par directamente**: sujeta la lata con un hilo y un dinamómetro de precisión (o un muelle calibrado y un ángulo), y traza la recta de par frente a la velocidad, con la lata frenada a distintas velocidades.
- **Prueba la curva V/f**: sube la frecuencia por encima de 15 Hz con la lata frenada y la tapa puesta; la corriente bajará por la reactancia, como en el capítulo 22.

## Solución

<details class="ej" markdown="1">
<summary>Firmware completo, cálculos y por qué cada valor</summary>

El programa principal, con los tres ficheros de la etapa 2. Esta prueba en simavr le da la orden `f 5`, simula un sensor que da una vuelta cada 260 ms (230,8 rpm) y comprueba lo que imprime. Lo que simavr no reproduce bien (el PWM en modo *phase correct*, el arranque sincronizado con GTCCR) no se anota: el capítulo 21 lo comprueba aparte. El cronómetro usa el Timer0 en modo normal, que sí simula bien.

```avr
// simular: 1300 ms
// uart-entrada: f 5\n
// entrada: PB0 = 0; PB0 = 1 @ 100 ms; PB0 = 0 @ 120 ms; PB0 = 1 @ 360 ms; PB0 = 0 @ 380 ms; PB0 = 1 @ 620 ms; PB0 = 0 @ 640 ms; PB0 = 1 @ 880 ms; PB0 = 0 @ 900 ms; PB0 = 1 @ 1140 ms
// Motor de lata: SPWM con el inversor de referencia, órdenes por la UART y medida de la velocidad.
#include <stdlib.h>
#include "uart.h"
#include "inversor.h"

#define F_MAX_DHZ 150                      // 15,0 Hz: la lata no pasa de 900 rpm
#define M_MAX 60                           // % de modulación: más calienta las bobinas
#define TICKS_S 250000UL                   // Timer0 a 16 MHz/64: 4 µs por cuenta
#define PARADA_S 120                       // apagado automático, en segundos

static volatile uint32_t t0_desbordes, periodo, ultimo_flanco;
static volatile uint8_t sensor_antes, flancos;
static uint16_t f_dhz;                     // frecuencia en décimas de hercio
static uint8_t m_pct = 50, en_marcha;

ISR(TIMER0_OVF_vect) { t0_desbordes++; }

static uint32_t ahora(void) {              // cuentas de 4 µs; con las interrupciones apagadas
    uint8_t bajo = TCNT0;
    uint32_t alto = t0_desbordes;
    if ((TIFR0 & _BV(TOV0)) && bajo < 128) alto++;   // desbordó y la ISR aún no ha corrido
    return (alto << 8) | bajo;
}

ISR(PCINT0_vect) {                         // sensor en PB0: un flanco de subida por vuelta
    uint8_t ahora_alto = PINB & _BV(PB0);
    if (ahora_alto && !sensor_antes) {
        uint32_t t = ahora();
        periodo = t - ultimo_flanco;
        ultimo_flanco = t;
        if (flancos < 2) flancos++;
    }
    sensor_antes = ahora_alto;
}

static uint32_t leer(volatile uint32_t *v) {
    cli();
    uint32_t x = *v;
    sei();
    return x;
}

static void orden(char *linea);
static void informar(void);
static void parar(const char *motivo);

int main(void) {
    uart_iniciar();
    inversor_iniciar();
    TCCR0B = _BV(CS01) | _BV(CS00);        // Timer0 normal, 16 MHz/64
    TIMSK0 = _BV(TOIE0);
    PCMSK0 = _BV(PCINT0);                  // sensor en PB0, con pull-up
    PORTB |= _BV(PB0);
    PCICR = _BV(PCIE0);
    sei();
    printf("motor de lata: f <Hz>, m <%%>, p\n");  // => motor de lata: f <Hz>, m <%>, p
    char linea[16];
    uint8_t n = 0;
    uint32_t proximo = TICKS_S, segundos = 0;
    for (;;) {
        if (UCSR0A & _BV(RXC0)) {
            char ch = UDR0;
            if (ch == '\n' || ch == '\r') {
                linea[n] = '\0';
                if (n) orden(linea);
                n = 0;
            } else if (n < sizeof linea - 1) {
                linea[n++] = ch;
            }
        }
        cli();
        uint32_t t = ahora();
        sei();
        if (t >= proximo) {
            proximo += TICKS_S;
            if (en_marcha) {
                informar();
                if (++segundos >= PARADA_S) parar("tiempo");
            } else {
                segundos = 0;
            }
        }
        if (inv_fallo && en_marcha) parar("nFAULT del DRV8313");
    }
}

static void arrancar(uint16_t dhz) {
    f_dhz = dhz > F_MAX_DHZ ? F_MAX_DHZ : dhz;
    uint32_t paso = (uint64_t)f_dhz * 219043332096ULL / 16000000UL;   // f · 2³² · 510 / 16 MHz
    inv_frecuencia(paso);
    inv_amplitud((uint8_t)(m_pct * 128U / 100U));
    if (!en_marcha) inversor_habilitar();
    en_marcha = 1;
    printf("f %u,%u Hz (paso %lu), m %u %%\n", f_dhz / 10, f_dhz % 10, paso, m_pct);  // => f 5,0 Hz (paso 684510), m 50 %
}

static void parar(const char *motivo) {
    PORTD &= ~INV_EN;                      // salidas al aire: la lata sigue por inercia
    en_marcha = 0;
    printf("parado: %s\n", motivo);
}

static void orden(char *linea) {
    char *resto;
    unsigned long entero = strtoul(linea + 1, &resto, 10);
    unsigned decima = (*resto == '.' || *resto == ',') ? (unsigned)(resto[1] - '0') % 10 : 0;
    if (linea[0] == 'f') {
        arrancar((uint16_t)(entero * 10 + decima));
    } else if (linea[0] == 'm') {
        m_pct = entero > M_MAX ? M_MAX : (uint8_t)entero;
        if (en_marcha) arrancar(f_dhz);
    } else if (linea[0] == 'p') {
        parar("orden");
    }
}

static void informar(void) {
    uint32_t t = leer(&ultimo_flanco), p = leer(&periodo);
    uint32_t rpm10 = 0;
    if (flancos == 2 && leer(&t0_desbordes) * 256 - t < TICKS_S) rpm10 = 150000000UL / p;
    int32_t s_pm = f_dhz ? 1000 - (int32_t)(rpm10 * 100 / (6UL * f_dhz)) : 0;
    uint16_t f_e = f_dhz / 10, f_d = f_dhz % 10;
    uint32_t n_e = rpm10 / 10, n_d = rpm10 % 10;
    long s_e = s_pm / 10, s_d = labs(s_pm % 10);
    printf("f %u,%u Hz, n %lu,%lu rpm, s %ld,%ld %%\n", f_e, f_d, n_e, n_d, s_e, s_d);  // => f 5,0 Hz, n 230,7 rpm, s 23,1 %
}
```

Detalles que merece la pena mirar:

- **El cronómetro**: el Timer0 cuenta a 250 kHz y desborda cada 1,024 ms; `ahora()` combina los desbordes con TCNT0 y corrige el caso en que el contador acaba de desbordar y la interrupción aún no ha corrido (TOV0 a 1 con TCNT0 pequeño), el error clásico que da saltos de 1 ms en las medidas.
- **La frecuencia** se calcula en décimas de hercio con aritmética de 64 bits: 50 décimas dan el paso 684.510, el mismo del capítulo 21.
- **Medir el periodo y no contar pulsos**: con un flanco por vuelta, contar pulsos durante un segundo daría una resolución de 60 rpm; medir el tiempo entre dos flancos con cuentas de 4 µs da una resolución mejor que 0,01 %. Con dos flancos válidos o más, el firmware informa; sin flancos durante un segundo, dice 0 rpm.
- **Seguridad en el firmware**: frecuencia limitada a 15 Hz, modulación al 60 %, parada a los 120 s y parada si el DRV8313 avisa por nFAULT. El puente no se habilita hasta la primera orden `f`, porque con la frecuencia a cero el inversor pondría una corriente continua permanente en las bobinas.
- **Por qué el modelo da 23 % y no 3 %**: este motor es un rotor de altísima resistencia (una lámina de 0,1 mm de aluminio), con el par máximo en el arranque. Un motor de jaula industrial, como el de referencia, tiene su par máximo a s = 0,24 y trabaja al 3,5 %; la copa de arrastre trabaja siempre con mucho deslizamiento y por eso se usaba en contadores y servos de dos fases, donde importa que el par sea proporcional a la tensión y no el rendimiento.
- **Lo que no recoge el modelo**: los armónicos espaciales de los tres polos (el de orden 2 gira hacia atrás a media velocidad y frena), la saturación del fleje, la variación de la resistencia de la lata con la temperatura y la reacción del rotor. Cualquiera de ellos mueve el resultado más que la precisión de tus medidas; por eso el valor bueno es el que mides.
</details>
