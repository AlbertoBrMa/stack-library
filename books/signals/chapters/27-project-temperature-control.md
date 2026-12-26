# Proyecto de mesa: control de temperatura

En este proyecto vas a convertir la planta térmica de referencia en un pequeño horno controlado de verdad: regula el disipador a la temperatura que le pidas por la UART, informa cada segundo de lo que hace y, sobre todo, **sabe cuándo algo va mal** y se apaga. Es lo que separa un lazo de control de un producto: el PI son treinta líneas; las protecciones, la vigilancia del sensor, del actuador y del propio firmware son el resto, y son lo que evita que un cable suelto deje un calefactor encendido toda la noche.

Juntarás todo lo de la parte: la planta y su identificación (capítulos 18 y 19), la sintonía del PI (capítulo 22), el PI en enteros con su anti-windup (capítulo 24) y el observador del disipador con su innovación (capítulo 26). Del microcontrolador, el Timer1 y el PWM (capítulo 14 de *Electrónica digital*), el ADC y el NTC (capítulo 16), las interrupciones (capítulo 13), la UART (capítulo 20) y el perro guardián (capítulo 26).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: cada protección es una decisión (qué vigilar, con qué umbral, durante cuánto tiempo, qué hacer después) y el objetivo es que sepas justificar las tuyas. Prueba primero cada pieza en el PC contra la planta simulada, como en los capítulos 24 y 26, y graba el ATmega solo cuando el PC dé los números esperados.

    **Seguridad**: la planta se calienta de verdad. El disipador llega a 60 °C y la resistencia pasa de 70 °C: **no los toques** en marcha ni hasta un buen rato después de apagar, apoya el disipador en una superficie que aguante el calor (una baldosa, una placa de aluminio) y lejos de papeles y cables, y **no dejes el montaje encendido sin vigilar**. La resistencia va a una **fuente de laboratorio de 12 V con el límite de corriente en 1,3 A**; nada usa la red de 230 V. El firmware **limita el ciclo de trabajo al 70 %** (unos 10 W): no quites ese límite. Y no confíes la seguridad solo al firmware: la etapa 1 añade un corte térmico que no depende de él.

## Lo que necesitas

- **La planta térmica del capítulo 18**: la resistencia de 10 Ω en TO-220 (de 20 W o más con disipador, según su hoja de datos) atornillada con pasta térmica a un disipador de aluminio de unos 5 K/W, el IRLZ44N de lado bajo con 100 Ω en serie con la puerta y 100 kΩ de puerta a masa, y el 1N4007 en antiparalelo con la resistencia.
- **El NTC de 10 kΩ** (B = 3977 K) pegado al disipador con una gota de pasta térmica y cinta de aluminio, a unos centímetros de la resistencia, y su divisor con una resistencia de 10 kΩ al 1 % hacia A0 (PC0). Masa del divisor y masa de la planta unidas en un solo punto, junto a la placa.
- **Un corte térmico independiente**: un termostato bimetálico normalmente cerrado que abra entre 70 y 80 °C, de los que se atornillan a un disipador, en serie con la resistencia y capaz de cortar 1,5 A a 12 V en continua (mira las dos cosas en su hoja de datos). Es la protección para el día en que el firmware no pueda hacer nada (etapa 3).
- **Placa con ATmega328P a 16 MHz** (un Arduino Uno sirve, programado con avr-gcc), con el cable USB para la UART y un terminal serie a 9600 baudios.
- Fuente de laboratorio de 12 V con límite de corriente, y un **multímetro con termopar** (tipo K) para medir el disipador por tu cuenta. Opcional, una segunda punta de termopar o un termómetro para el aire de la habitación.

## Las medidas esperadas

Los valores salen del modelo de referencia (G(s) = 5/((300 s + 1)(15 s + 1)) K/W, ambiente a 25 °C) y de la simulación en C del firmware de la solución, con la planta, el NTC, el ADC y las mismas cuentas enteras. El escalón en lazo abierto es el del capítulo 19:

```python
import math

def escalon(t, potencia=0.4 * 14.4):
    """Incremento sobre el ambiente del modelo de dos polos, t segundos después del escalón."""
    return 5 * potencia * (1 - (300 * math.exp(-t / 300) - 15 * math.exp(-t / 15)) / 285)

print(round(25 + escalon(115), 1), round(25 + escalon(315), 1), round(25 + escalon(1e9), 1))  # => 33.1 43.2 53.8
reposo = 7612 / 15625                         # el ciclo de trabajo en reposo a 60 °C (solución)
print(round(100 * reposo, 1), round(14.4 * reposo, 2), round(1.2 * reposo, 3))  # => 48.7 7.02 0.585
```

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Escalón del 40 % (6250 cuentas, 5,76 W) desde 25 °C: NTC a 115 s, 315 s y final | 33,1, 43,2 y 53,8 °C | ±2 K (depende de tu disipador y del ambiente) |
| Arranque de 25 a 60 °C: pico del disipador | 60,1 °C | hasta 61,5 °C |
| Tiempo hasta quedarse a ±0,5 K de la consigna | 473 s | de 356 s (ambiente a 32 °C) a 621 s (a 18 °C) |
| Ciclo de trabajo en reposo a 60 °C | 7612 cuentas: 48,7 %, 7,0 W | 39 % (6090) a 32 °C de ambiente; 58,4 % (9131) a 18 °C |
| Corriente de la fuente con el MOSFET conduciendo; media en reposo | 1,2 A; 0,585 A | ±5 % con la resistencia al 5 % |
| Innovación del observador con la planta sana, incluidos cambios de consigna | menos de 0,21 K | hasta 0,4 K con otra planta |
| Fuente apagada (calefactor sin corriente) con el lazo en reposo | alarma «modelo» a los 81 s | de 60 a 120 s |
| NTC desconectado | alarma «sensor» en el segundo siguiente; PB1 a 0 V | — |
| Coste de un segundo de control (`horno_paso`) | 2630 ciclos, 164 µs | — |

## Etapa 1: montaje y lazo abierto

Monta la planta como en el capítulo 18, con el termostato bimetálico **en serie con la resistencia**, atornillado al disipador junto a ella. Comprueba primero en frío, sin el ATmega: con la puerta del IRLZ44N unida a 5 V a través de su resistencia de 100 Ω, la fuente debe dar 1,2 A (12 V sobre 10 Ω); con la puerta a masa, nada. Pega la punta del termopar al disipador junto al NTC.

Luego, el escalón del capítulo 19: con el disipador a temperatura ambiente después de media hora apagado, un 40 % fijo (OCR1A = 6249) y la UART enviando cada segundo el código del ADC y la temperatura de `ntc_decimas`. A los 115 s, el NTC debe pasar por unos 33 °C; a los 315 s, por unos 43; y tender hacia 53,8 °C. Si tu ambiente no es de 25 °C, suma la diferencia. Si los instantes o el final se separan mucho, identifica tu planta con los dos puntos del capítulo 19: los números del firmware de la solución (el PI y el observador) son para el modelo de referencia, y con una planta muy distinta habrá que recalcularlos.

<details class="ej" markdown="1">
<summary>Pista: por qué el termostato va en serie con la resistencia y no en la puerta del MOSFET</summary>

Porque tiene que proteger contra el fallo del propio MOSFET. Cuando un MOSFET de potencia se rompe, por sobretensión o por calor, lo normal es que quede en **corto** entre drenador y fuente: entonces la puerta ya no manda, y un corte en la puerta no serviría de nada. En serie con la resistencia, el bimetálico corta la corriente sea cual sea la causa: MOSFET en corto, firmware colgado con la salida en alto, un error en el código. Y no depende de ningún componente que pueda fallar con el resto.
</details>

## Etapa 2: el lazo

Cierra el lazo con el PI en enteros del capítulo 24 (`pi_horno.h`, Kp = 2 W/K y Ti = 120 s en cuentas del Timer1, con la pinza) y la tabla del NTC (`ntc.h`). Arranca con la planta fría y la consigna en 60 °C, y apunta cada 30 s la medida del NTC, la del termopar y las cuentas que aplica el firmware. Debe subir con el actuador en su tope (10 937 cuentas) durante unos siete minutos, llegar a 60 °C sin pasarse más de una décima y quedarse en unas 7600 cuentas.

Comprueba también lo que dice la tabla de las medidas esperadas sobre el ambiente: el tiempo de llegada y la potencia en reposo dependen de él. Con la habitación a 20 °C hacen falta (60 − 20)/5 = 8 W en reposo, no 7. Si el pico se pasa mucho más de lo esperado, mira el anti-windup antes que la sintonía: sin la pinza, el pico sube a 72 °C (capítulo 24).

<details class="ej" markdown="1">
<summary>Pista: el termopar y el NTC no marcan lo mismo durante el arranque</summary>

Es lo esperado: el NTC va unos 15 s por detrás del disipador, y durante la subida, a unos 6 K por minuto al principio, eso son un par de grados. En reposo deben coincidir a menos de medio grado (la tolerancia del NTC, la de la resistencia del divisor y la del termopar juntas). Si en reposo difieren mucho más, el NTC no está bien pegado: lo verás también en la avería de este capítulo.
</details>

## Etapa 3: las protecciones

Ahora, lo importante. Escribe un `horno.h` que envuelva el PI y el observador del capítulo 26 en una función `horno_paso(horno_t *h, uint16_t adc)` que se llame cada segundo con la lectura del ADC y devuelva las cuentas que hay que aplicar. Además del PI, tiene que vigilar tres cosas y, si alguna falla, apagar el calefactor y **quedarse apagado** hasta que alguien reinicie la placa:

1. **El sensor**: un código del ADC fuera de la tabla (por debajo de 0 °C o por encima de 80 °C) es un NTC desconectado, en corto o un cable roto. Con el NTC arriba en el divisor, desconectarlo deja la entrada en 0 V; un corto, en 5 V.
2. **La temperatura**: ni la medida ni la estimación del disipador del observador pasan de 75 °C. La estimación va 15 s por delante del NTC (capítulo 26).
3. **El modelo**: si la innovación del observador se queda fuera de ±0,5 K durante un minuto seguido, la planta no se comporta como el modelo dice: el calefactor no calienta (fusible, cable, MOSFET abierto, fuente apagada) o calienta sin que se lo pidan (MOSFET en corto).

![Diagrama de bloques de las protecciones del horno. A la izquierda, el NTC con su divisor en A0 entra en un recuadro llamado horno_paso, cada segundo, que contiene cuatro bloques en columna: ¿Sensor? (código dentro de la tabla), ¿Temperatura? (medida y estimación por debajo de 75 °C), ¿Modelo? (innovación dentro de ±0,5 K) y, al final, el PI en enteros del capítulo 24. El observador del capítulo 26, a la derecha de la columna, alimenta las comprobaciones de temperatura y de modelo. Una nota dice que un fallo pone u a cero y se queda así. Del PI sale una flecha hacia una cadena vertical a la derecha: Timer1 y OC1A, con PWM a 1 Hz y tope del 70 %; el IRLZ44N, con 100 kΩ de puerta a masa; la resistencia de 10 Ω en el disipador; y el termostato bimetálico, que abre a 70–80 °C, alimentado a 12 V con límite de 1,3 A, y que corta aunque el MOSFET esté en corto. Abajo a la izquierda, el perro guardián, que reinicia el chip tras 2 s sin alimentar; una flecha discontinua hasta el MOSFET indica que al reiniciarse los pines quedan en entrada y la puerta, a masa.](figures/27-protections.svg "Cuatro capas: el sensor, la temperatura y el modelo en el firmware; el perro guardián si el firmware se cuelga; y el bimetálico si falla el MOSFET")

Antes de grabar nada, prueba cada caso en el PC con una planta simulada que tenga esas averías: calefactor abierto, MOSFET en corto, NTC desconectado y fuente baja (que **no** debe dar alarma). La solución tiene los tiempos que salen.

<details class="ej" markdown="1">
<summary>Pista: por qué la alarma del modelo espera un minuto</summary>

Porque la innovación no es cero ni con la planta sana: el ADC cuantiza (0,17 K por código cerca de 60 °C), el modelo no es perfecto y en los cambios de consigna el observador va un poco por detrás. En la simulación, con la planta sana y cambios de consigna, la innovación llega a 52/256 K, unas 0,2 K. El umbral tiene que estar por encima de eso, con margen para tu planta, que no es el modelo: 0,5 K. Y la duración filtra los picos: un error de modelo de verdad (un calefactor que no calienta) es **sostenido**, y en un minuto la innovación lo deja claro; un salto del ADC o una corriente de aire, no. Más corto, más falsas alarmas; más largo, más tiempo con un fallo sin detectar.
</details>

<details class="ej" markdown="1">
<summary>Pista: el MOSFET en corto, ¿lo arregla el firmware?</summary>

No. El firmware lo **detecta** (la innovación se vuelve positiva: llega más calor del que manda), apaga su salida y avisa, pero con el MOSFET en corto la salida ya no manda: la resistencia sigue recibiendo 14,4 W y el disipador sube hacia 25 + 5 · 14,4 = 97 °C. Por eso el termostato bimetálico de la etapa 1. El firmware puede hacer algo más si tiene con qué: un relé o un segundo MOSFET en serie, en el lado alto, que solo se cierre mientras el firmware esté sano. Es la idea de los sistemas de seguridad de verdad: dos caminos independientes para cortar la energía.
</details>

## Etapa 4: el firmware completo

Junta todo en el ATmega:

- El **Timer1** a 1 Hz como en el capítulo 24 (modo 14, divisor de 1024, ICR1 = 15 624) da el PWM del calefactor en OC1A (PB1) y, con su interrupción de desbordamiento, el tic de cada segundo. Con u = 0, desconecta la salida del temporizador en lugar de escribir OCR1A = 0.
- **La UART** recibe órdenes por interrupción: `c 550` (y un salto de línea) cambia la consigna a 55,0 °C; fuera de 30–70 °C, se rechaza. Cada segundo, envía una línea con el tiempo, la consigna, la medida, la estimación del disipador, las cuentas, la innovación y el estado.
- Entre tics, el procesador **duerme** (modo *idle*: el Timer1 y la UART siguen funcionando y lo despiertan).
- **El perro guardián** a 2 s, que se alimenta una vez por segundo en el bucle: si el firmware se cuelga, el chip se reinicia, y al reiniciarse los pines vuelven a ser entradas, con la puerta del MOSFET a masa por su resistencia de 100 kΩ. Calefactor apagado.

<details class="ej" markdown="1">
<summary>Pista: por qué las órdenes llegan por interrupción y no se leen esperando en el bucle</summary>

Un `fgets` en el bucle principal se queda esperando hasta que llegue una línea completa, y mientras tanto no hay control ni perro guardián que alimentar: el chip se reiniciaría a los 2 s. Leer el registro de estado de la UART en un bucle sin esperar (*polling*) funciona, pero no deja dormir al procesador. Con la interrupción de recepción, cada carácter se guarda en un búfer al llegar y el bucle principal solo mira, una vez por segundo, si hay una línea completa. (En simavr, además, el *polling* de la UART es muy lento: el simulador frena a propósito cada lectura del registro de estado sin datos.)
</details>

## Etapa 5: provocar las averías

Con el lazo en reposo a 60 °C, provoca las averías que se pueden provocar sin tocar nada caliente:

1. **Calefactor sin corriente**: apaga la salida de la fuente de laboratorio (no la placa: el ATmega va por USB). La innovación debe empezar a bajar y, en algo más de un minuto, el estado pasar a «modelo» y las cuentas a 0. Vuelve a encender la fuente: el firmware sigue apagado hasta que pulses el reset.
2. **Sensor**: con la planta enfriándose por debajo de 40 °C y la fuente apagada, desconecta un extremo del NTC del divisor. En el segundo siguiente, estado «sensor».
3. **Orden fuera de rango**: envía `c 900`. La consigna no debe cambiar.

![Dos gráficas frente al tiempo, de 1400 a 1700 segundos, con el horno en reposo a 60 °C y una avería a los 1500 s, en dos simulaciones. Arriba, la temperatura del disipador: con el MOSFET en corto sube desde 60 °C hacia 78 °C a los 1700 s; con el calefactor abierto baja hacia 43 °C. Una línea discontinua vertical hacia los 1580 s marca las dos alarmas, que saltan casi a la vez. Abajo, la innovación del observador, con dos líneas discontinuas horizontales en ±0,5 K: antes de la avería oscila unas décimas alrededor de cero; con el MOSFET en corto sube hasta unos 1,6 K y se queda ahí; con el calefactor abierto baja hasta −1,1 K y, tras la alarma, cuando el firmware deja de mandar potencia y el modelo vuelve a coincidir con la planta, regresa a cero.](figures/27-faults.svg "Dos averías vistas por la innovación: un minuto fuera de ±0,5 K y salta la alarma")

El MOSFET en corto no lo provoques: ya está probado en el PC, y en la mesa lo único que verías es cómo actúa el bimetálico, que abre por encima de los 70 °C. Si quieres comprobar el bimetálico, hazlo con un polímetro en continuidad y el disipador calentado con el propio lazo hasta 65 °C: debe seguir cerrado.

## Avería

Un compañero ha desmontado tu planta para limpiar el disipador y la ha vuelto a montar. Al arrancar con la consigna en 60 °C, el firmware da la alarma «modelo» a los 78 s y apaga el calefactor. Las últimas líneas de la UART antes de la alarma dicen que la medida del NTC está en 28,1 °C, la estimación del disipador en 30,9 °C y la innovación ronda −0,6 K. El termopar en el disipador marca 36,5 °C. La fuente daba 1,2 A con el MOSFET conduciendo, y el bimetálico está cerrado.

<details class="ej" markdown="1">
<summary>¿Qué pasa? ¿Está roto el calefactor, como dice la alarma?</summary>

El calefactor está bien: la fuente daba su 1,2 A y el disipador, según el termopar, ha subido 11,5 K en 78 s, lo que corresponde a unos 10 W. El que está mal es **el contacto térmico del NTC**: lo han vuelto a pegar sin pasta o con la cinta floja, y en lugar de seguir al disipador con 15 s de retraso lo sigue con muchos más. En la simulación, con la constante del NTC en 120 s en lugar de 15, la alarma salta exactamente a los 78 s, con el disipador a 36,5 °C, el NTC a 28,2 °C y la estimación del observador en 30,9 °C.

La alarma «modelo» no dice qué parte falla, solo que la planta ya no se parece al modelo: el observador espera que el NTC suba más deprisa de lo que sube, y la innovación negativa sostenida es lo mismo que daría un calefactor que calienta poco. Para distinguirlo hace falta una medida más: la corriente de la fuente (el calefactor) o el termopar (el disipador). Por eso las averías se diagnostican con medidas, no con el mensaje de error.

Y la alarma, aunque se equivoque de culpable, ha hecho bien en saltar. Sin protecciones, el PI regulando con ese NTC lento deja que el disipador llegue a 63,5 °C mientras el NTC no pasa de 60,9: el lazo es más lento de lo diseñado y se pasa, y la medida no se entera. Con un NTC despegado del todo (colgando en el aire), el PI calentaría al 70 % sin parar mientras el NTC marca la temperatura del aire, y solo la alarma del modelo y el bimetálico lo pararían. La reparación: limpiar, poner pasta, pegar bien el NTC y repetir el escalón de la etapa 1.
</details>

## Para ir más allá

- **Estimar el ambiente**: añade al observador un tercer estado, el desplazamiento del ambiente respecto a 25 °C (como el par desconocido del motor en el capítulo 26), para que la estimación no se desvíe en invierno ni en verano.
- **Realimentar la estimación**: regula la estimación del disipador en lugar de la medida del NTC y vuelve a sintonizar el PI con un θ más pequeño (ejercicio 2 del capítulo 26). Mantén las protecciones mirando la medida cruda.
- **Autoajuste por relé**: añade una orden que haga el ensayo del relé del capítulo 22, mida Ku y Tu y calcule Kp y Ti solo.
- **Un segundo camino de corte**: un MOSFET de canal P en el lado alto (con su driver, capítulo 8 de *Potencia*) que el firmware solo cierra mientras el estado es «en marcha» y que se abre si el perro guardián reinicia el chip.
- **Registro de fallos**: guarda en la EEPROM interna el último fallo, con su hora en segundos desde el arranque, para que sobreviva a un reinicio.

## Solución

<details class="ej" markdown="1">
<summary>La solución completa: el código, las pruebas en el PC y en el simulador, y por qué cada valor</summary>

### Las piezas comunes

La tabla del NTC y el PI en enteros son los del capítulo 24 y el observador, el del capítulo 26, sin cambiar una línea:

```c
// archivo: ntc.h
// ntc.h: lectura del ADC a décimas de grado, con la tabla de 0 a 80 °C cada 5 °C.
#ifndef NTC_H
#define NTC_H
#include <stdint.h>

// Códigos del ADC a 0, 5, 10... 80 °C (NTC de 10 kΩ y B = 3977 K arriba, 10 kΩ abajo).
static const uint16_t NTC_TABLA[17] = {233, 284, 338, 396, 454, 512, 568, 621, 670,
                                       715, 755, 790, 822, 849, 872, 893, 910};
#define NTC_FALLO INT16_MIN       // fuera de la tabla: sensor abierto, en corto o fuera de rango

static inline int16_t ntc_decimas(uint16_t c) {
    if (c < NTC_TABLA[0] || c >= NTC_TABLA[16]) return NTC_FALLO;
    uint8_t i = 0;
    while (c >= NTC_TABLA[i + 1]) i++;
    uint16_t a = NTC_TABLA[i], b = NTC_TABLA[i + 1];
    return (int16_t)(50 * i + 50 * (c - a) / (b - a));
}
#endif
```

```c
// archivo: pi_horno.h
// pi_horno.h: el PI de la planta térmica en enteros, igual en el PC y en el ATmega.
#ifndef PI_HORNO_H
#define PI_HORNO_H
#include <stdint.h>

#define PERIODO 15625      // cuentas del Timer1 por segundo (16 MHz / 1024)
#define U_MAX 10937        // el 70 % del periodo: unos 10 W
#define KP64 13888         // Kp = 2 W/K = 217 cuentas por décima de grado, por 64
#define KI64 116           // Kp·Ts/Ti = 217/120 = 1,81 cuentas por décima y segundo, por 64

typedef struct { int32_t i64; } pi_t;       // la parte integral, en 1/64 de cuenta

static inline int32_t limitar(int32_t x, int32_t lo, int32_t hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

// Una muestra (cada segundo): referencia y medida en décimas de grado; devuelve las cuentas en alto.
static inline uint16_t pi_paso(pi_t *c, int16_t ref, int16_t medida) {
    int16_t e = ref - medida;
    int32_t v64 = KP64 * (int32_t)e + c->i64;
    int32_t u64 = limitar(v64, 0, 64L * U_MAX);
    int32_t di = KI64 * (int32_t)e;
    if (v64 == u64 || (v64 > u64) != (di > 0))   // pinza: no integrar hacia el tope
        c->i64 = limitar(c->i64 + di, 0, 64L * U_MAX);
    return (uint16_t)(u64 >> 6);
}

// Paso de manual a automático sin salto: la integral que da la misma salida ahora mismo.
static inline void pi_enganchar(pi_t *c, int16_t ref, int16_t medida, uint16_t u) {
    c->i64 = limitar(64L * u - KP64 * (int32_t)(ref - medida), 0, 64L * U_MAX);
}
#endif
```

```c
// archivo: observador.h
// observador.h: el observador de la planta térmica en enteros, igual en el PC y en el ATmega.
#ifndef OBSERVADOR_H
#define OBSERVADOR_H
#include <stdint.h>

// Estados en 1/256 de kelvin por encima del ambiente supuesto (25 °C).
#define OBS_A11 32659L     // 0,996672 en Q15: el disipador se enfría por Rth
#define OBS_A21 2110L      // 0,064384: el calor que llega al NTC
#define OBS_A22 30655L     // 0,935507: el NTC, con su retardo de 15 s
#define OBS_L1 4758L       // 0,1452: corrección del disipador
#define OBS_L2 4332L       // 0,1322: corrección del NTC
#define OBS_B1 4116L       // 1/256 K por cuenta del Timer1 en el disipador, en Q20
#define OBS_B2 134L        // y en el NTC
#define OBS_AMB 250        // el ambiente supuesto, en décimas de grado

typedef struct { int32_t xd, xs; } observador_t;

// Un segundo: n cuentas de calefactor aplicadas y la medida del NTC en décimas.
// Devuelve la innovación (medida menos estimación del NTC), en 1/256 de kelvin.
static inline int32_t observador_paso(observador_t *o, uint16_t n, int16_t decimas) {
    int32_t y = ((int32_t)(decimas - OBS_AMB) * 128) / 5;      // décimas a 1/256 K
    int32_t e = y - o->xs;
    int32_t xd = ((OBS_A11 * o->xd + OBS_L1 * e + 16384) >> 15) + ((OBS_B1 * n + 524288L) >> 20);
    int32_t xs = ((OBS_A21 * o->xd + OBS_A22 * o->xs + OBS_L2 * e + 16384) >> 15)
                 + ((OBS_B2 * n + 524288L) >> 20);
    o->xd = xd;
    o->xs = xs;
    return e;
}

// La temperatura estimada del disipador, en décimas de grado.
static inline int16_t observador_disipador(const observador_t *o) {
    return (int16_t)(OBS_AMB + (o->xd * 10 + 128) / 256);
}
#endif
```

### La planta con averías, para el PC

La planta de referencia con lo que puede fallar: la constante del NTC (su contacto con el disipador), la fracción de la potencia que llega de verdad, el MOSFET en corto y el NTC desconectado. El parámetro que recibe es el que manda el firmware, en cuentas del Timer1:

```c
// archivo: planta.h
// planta.h: la planta térmica de referencia con sus averías, para probar el firmware en el PC.
#ifndef PLANTA_H
#define PLANTA_H
#include <math.h>

#define P_MAX 14.4      // W: 12 V sobre 10 ohmios, con el MOSFET siempre cerrado

typedef struct {
    double td, ts;      // disipador y NTC, en °C
    double amb;         // ambiente, en °C
    double tau_s;       // contacto del NTC con el disipador, en s (15 s con pasta y cinta)
    double ganancia;    // potencia que llega / potencia que se manda (1: sana; 0: calefactor abierto)
    int corto;          // el MOSFET en corto: P_MAX siempre
    int ntc_abierto;    // el NTC desconectado: el ADC lee 0
} termica_t;

static inline termica_t termica_nueva(double amb) {
    return (termica_t){amb, amb, amb, 15, 1, 0, 0};
}

// Avanza t segundos con n cuentas en alto de las 15625 de cada periodo.
static inline void termica_avanzar(termica_t *q, unsigned n, double t) {
    double p = q->corto ? P_MAX : q->ganancia * n * P_MAX / 15625;
    for (double h = 0; h < t - 1e-9; h += 0.05) {
        q->td += (p - (q->td - q->amb) / 5.0) / 60.0 * 0.05;
        q->ts += (q->td - q->ts) / q->tau_s * 0.05;
    }
}

static inline unsigned termica_adc(const termica_t *q) {
    if (q->ntc_abierto) return 0;
    double r = 10e3 * exp(3977.0 * (1 / (q->ts + 273.15) - 1 / 298.15));
    return (unsigned)(1024 * 10e3 / (10e3 + r));
}
#endif
```

### El control con sus protecciones

```c
// archivo: horno.h
// horno.h: el control de la planta térmica con sus protecciones, igual en el PC y en el ATmega.
#ifndef HORNO_H
#define HORNO_H
#include <stdint.h>
#include "ntc.h"
#include "pi_horno.h"
#include "observador.h"

#define T_LIMITE 750        // décimas: ni el NTC ni la estimación del disipador pasan de 75 °C
#define INNOV_LIMITE 128    // 1/256 K: medio grado de desacuerdo entre el modelo y la medida...
#define INNOV_SEGUNDOS 60   // ...durante un minuto seguido
#define CONSIGNA_MIN 300
#define CONSIGNA_MAX 700

typedef enum { HORNO_EN_MARCHA, HORNO_SENSOR, HORNO_SOBRETEMPERATURA, HORNO_MODELO } estado_t;

typedef struct {
    pi_t pi;
    observador_t obs;
    estado_t estado;        // cualquier estado distinto de EN_MARCHA se queda: hay que reiniciar
    int16_t consigna;       // décimas
    int16_t medida;         // la última medida, en décimas
    int32_t innovacion;     // la última innovación, en 1/256 K
    uint16_t u;             // cuentas aplicadas en el último segundo
    uint8_t segundos_mal;   // segundos seguidos con la innovación fuera de su banda
} horno_t;

// Arranque: el observador empieza en la temperatura que mide el NTC (disipador y NTC iguales).
static inline estado_t horno_iniciar(horno_t *h, uint16_t adc, int16_t consigna) {
    *h = (horno_t){.estado = HORNO_EN_MARCHA, .consigna = consigna};
    h->medida = ntc_decimas(adc);
    if (h->medida == NTC_FALLO) return h->estado = HORNO_SENSOR;
    h->obs.xd = h->obs.xs = ((int32_t)(h->medida - OBS_AMB) * 128) / 5;
    return h->estado;
}

static inline estado_t horno_fallo(horno_t *h, estado_t e) {
    h->u = 0;
    return h->estado = e;
}

// Cada segundo: la lectura del ADC del NTC. Devuelve las cuentas que hay que aplicar ahora.
static inline uint16_t horno_paso(horno_t *h, uint16_t adc) {
    if (h->estado != HORNO_EN_MARCHA) return 0;
    h->medida = ntc_decimas(adc);
    if (h->medida == NTC_FALLO) return horno_fallo(h, HORNO_SENSOR), 0;
    h->innovacion = observador_paso(&h->obs, h->u, h->medida);
    if (h->medida > T_LIMITE || observador_disipador(&h->obs) > T_LIMITE)
        return horno_fallo(h, HORNO_SOBRETEMPERATURA), 0;
    if (h->innovacion > INNOV_LIMITE || h->innovacion < -INNOV_LIMITE) {
        if (++h->segundos_mal >= INNOV_SEGUNDOS) return horno_fallo(h, HORNO_MODELO), 0;
    } else {
        h->segundos_mal = 0;
    }
    h->u = pi_paso(&h->pi, h->consigna, h->medida);
    return h->u;
}

// Cambio de consigna desde la UART: fuera de rango, se rechaza.
static inline int horno_consigna(horno_t *h, int16_t c) {
    if (c < CONSIGNA_MIN || c > CONSIGNA_MAX) return 0;
    h->consigna = c;
    return 1;
}
#endif
```

Detalles que merece la pena mirar:

- **El observador empieza donde está la planta**: `horno_iniciar` pone el disipador y el NTC estimados en la temperatura medida. Si la placa se reinicia con el disipador a 50 °C, el observador no empieza creyendo que está a 25 y no da una falsa alarma.
- **Al observador se le pasa lo que se aplicó**, `h->u`, las cuentas del segundo que acaba de terminar, no las que se van a aplicar ahora: es la entrada que ha producido la medida.
- **Los fallos se enclavan**: una vez fuera de `HORNO_EN_MARCHA`, `horno_paso` devuelve 0 sin mirar nada más. Un fallo que se arregla solo (un cable que hace contacto intermitente) no debe volver a encender el calefactor sin que nadie lo sepa.
- **El orden de las comprobaciones**: el sensor primero, porque sin medida no tiene sentido ni el observador ni el PI; luego la temperatura, que no espera; luego el modelo, que sí espera.

### Las pruebas en el PC

El arranque con la planta sana, con cambios de consigna para ver hasta dónde llega la innovación:

```c
#include <stdio.h>
#include "planta.h"
#include "horno.h"

int main(void) {
    termica_t q = termica_nueva(25);
    horno_t h;
    horno_iniciar(&h, (uint16_t)termica_adc(&q), 600);
    double pico = 0;
    int t_banda = 0;
    int32_t innov_max = 0;
    uint16_t u_reposo = 0;
    for (int k = 0; k < 5500; k++) {
        if (k == 2000) horno_consigna(&h, 400);
        if (k == 3500) horno_consigna(&h, 650);
        uint16_t n = horno_paso(&h, (uint16_t)termica_adc(&q));
        termica_avanzar(&q, n, 1);
        if (k < 2000 && q.td > pico) pico = q.td;
        if (k < 2000 && fabs(q.ts - 60) > 0.5) t_banda = k + 1;
        if (k == 1999) u_reposo = n;
        int32_t a = h.innovacion < 0 ? -h.innovacion : h.innovacion;
        if (a > innov_max) innov_max = a;
    }
    printf("pico %.2f C, en banda desde %d s, reposo %u cuentas\n", pico, t_banda, u_reposo);  // => pico 60.11 C, en banda desde 473 s, reposo 7612 cuentas
    printf("innovacion maxima %ld/256 K, estado %d, final %.2f C\n", (long)innov_max, h.estado, q.ts);  // => innovacion maxima 52/256 K, estado 0, final 65.05 C
}
```

Y las averías, cada una a los 1500 s, con la planta ya en reposo a 60 °C, más la fuente baja desde el principio y el ambiente distinto del supuesto:

```c
#include <stdio.h>
#include "planta.h"
#include "horno.h"

static const char *const ESTADO[] = {"en marcha", "sensor", "sobretemperatura", "modelo"};

typedef enum { NINGUNA, CALEFACTOR_ABIERTO, MOSFET_EN_CORTO, NTC_ABIERTO, FUENTE_BAJA } averia_t;

static void probar(const char *nombre, termica_t q, averia_t averia, int t_averia) {
    horno_t h;
    horno_iniciar(&h, (uint16_t)termica_adc(&q), 600);
    int t_fallo = -1;
    double td_fallo = 0;
    for (int k = 0; k < 3600; k++) {
        if (k == t_averia) {
            if (averia == CALEFACTOR_ABIERTO) q.ganancia = 0;
            if (averia == MOSFET_EN_CORTO) q.corto = 1;
            if (averia == NTC_ABIERTO) q.ntc_abierto = 1;
            if (averia == FUENTE_BAJA) q.ganancia = 0.766;      // 10,5 V: (10,5/12)²
        }
        uint16_t n = horno_paso(&h, (uint16_t)termica_adc(&q));
        if (h.estado != HORNO_EN_MARCHA && t_fallo < 0) {
            t_fallo = k - t_averia;
            td_fallo = q.td;
        }
        termica_avanzar(&q, n, 1);
    }
    if (t_fallo < 0)
        printf("%s: %s; disipador %.2f C al cabo de una hora\n", nombre, ESTADO[h.estado], q.td);
    else
        printf("%s: %s a los %d s, disipador %.2f C; al cabo de una hora, %.2f C\n", nombre, ESTADO[h.estado], t_fallo, td_fallo, q.td);
}

int main(void) {
    probar("calefactor abierto", termica_nueva(25), CALEFACTOR_ABIERTO, 1500);  // => calefactor abierto: modelo a los 81 s, disipador 51.76 C; al cabo de una hora, 25.03 C
    probar("MOSFET en corto", termica_nueva(25), MOSFET_EN_CORTO, 1500);  // => MOSFET en corto: modelo a los 79 s, disipador 68.61 C; al cabo de una hora, 96.97 C
    probar("NTC abierto", termica_nueva(25), NTC_ABIERTO, 1500);  // => NTC abierto: sensor a los 0 s, disipador 60.06 C; al cabo de una hora, 25.03 C
    probar("fuente a 10,5 V", termica_nueva(25), FUENTE_BAJA, 0);  // => fuente a 10,5 V: en marcha; disipador 60.07 C al cabo de una hora
    probar("ambiente a 18 C", termica_nueva(18), NINGUNA, -1);  // => ambiente a 18 C: en marcha; disipador 60.08 C al cabo de una hora
}
```

Cómo leerlo:

- **Calefactor abierto**: la medida empieza a bajar y el modelo, que cree que recibe 7 W, espera que se quede: la innovación pasa de −0,5 K a los 21 s y la alarma salta 60 s después. El disipador ha bajado a 51,8 °C. Nada que proteger, pero sí que avisar: el horno no está haciendo su trabajo.
- **MOSFET en corto**: llega más calor del que se manda, la medida sube por encima de la consigna, el PI baja a cero y el modelo, que cree que el calefactor está apagado, espera que la temperatura baje. Innovación positiva; alarma a los 79 s, con el disipador a 68,6 °C, antes de que la sobretemperatura de 75 °C llegue a actuar. Y luego, nada: el firmware ya no puede cortar, y la planta sube hasta 97 °C. En la mesa, el bimetálico abriría antes.
- **NTC abierto**: en el mismo segundo.
- **Fuente baja** y **ambiente distinto**: sin alarma. Son errores de modelo pequeños (la innovación se queda en −0,23 K y −0,15 K en el peor momento), por debajo del umbral de 0,5 K: el lazo los corrige con la integral y es lo que debe hacer. Un umbral más bajo convertiría cada invierno en una falsa alarma.

### La avería, simulada

```c
#include <stdio.h>
#include "planta.h"
#include "horno.h"

int main(void) {
    termica_t q = termica_nueva(25);
    q.tau_s = 120;                            // el NTC mal pegado: 120 s en lugar de 15
    horno_t h;
    horno_iniciar(&h, (uint16_t)termica_adc(&q), 600);
    int k = 0;
    while (h.estado == HORNO_EN_MARCHA) {
        uint16_t n = horno_paso(&h, (uint16_t)termica_adc(&q));
        if (h.estado != HORNO_EN_MARCHA) break;
        termica_avanzar(&q, n, 1);
        k++;
    }
    printf("alarma a los %d s: disipador %.2f C, NTC %.2f C, estimado %.1f C\n", k, q.td, q.ts, observador_disipador(&h.obs) / 10.0);  // => alarma a los 78 s: disipador 36.54 C, NTC 28.17 C, estimado 30.9 C

    termica_t sin = termica_nueva(25);        // y con el PI solo, sin protecciones
    sin.tau_s = 120;
    pi_t pi = {0};
    double pico_td = 0, pico_ts = 0;
    for (int s = 0; s < 6000; s++) {
        termica_avanzar(&sin, pi_paso(&pi, 600, ntc_decimas((uint16_t)termica_adc(&sin))), 1);
        if (sin.td > pico_td) pico_td = sin.td;
        if (sin.ts > pico_ts) pico_ts = sin.ts;
    }
    printf("sin protecciones: pico del disipador %.2f C, del NTC %.2f C\n", pico_td, pico_ts);  // => sin protecciones: pico del disipador 63.48 C, del NTC 60.86 C
}
```

### En el ATmega

Los mismos ficheros, más la UART del capítulo 24:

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
// archivo: ntc.h
// ntc.h: lectura del ADC a décimas de grado, con la tabla de 0 a 80 °C cada 5 °C.
#ifndef NTC_H
#define NTC_H
#include <stdint.h>

// Códigos del ADC a 0, 5, 10... 80 °C (NTC de 10 kΩ y B = 3977 K arriba, 10 kΩ abajo).
static const uint16_t NTC_TABLA[17] = {233, 284, 338, 396, 454, 512, 568, 621, 670,
                                       715, 755, 790, 822, 849, 872, 893, 910};
#define NTC_FALLO INT16_MIN       // fuera de la tabla: sensor abierto, en corto o fuera de rango

static inline int16_t ntc_decimas(uint16_t c) {
    if (c < NTC_TABLA[0] || c >= NTC_TABLA[16]) return NTC_FALLO;
    uint8_t i = 0;
    while (c >= NTC_TABLA[i + 1]) i++;
    uint16_t a = NTC_TABLA[i], b = NTC_TABLA[i + 1];
    return (int16_t)(50 * i + 50 * (c - a) / (b - a));
}
#endif
```

```avr
// archivo: pi_horno.h
// pi_horno.h: el PI de la planta térmica en enteros, igual en el PC y en el ATmega.
#ifndef PI_HORNO_H
#define PI_HORNO_H
#include <stdint.h>

#define PERIODO 15625      // cuentas del Timer1 por segundo (16 MHz / 1024)
#define U_MAX 10937        // el 70 % del periodo: unos 10 W
#define KP64 13888         // Kp = 2 W/K = 217 cuentas por décima de grado, por 64
#define KI64 116           // Kp·Ts/Ti = 217/120 = 1,81 cuentas por décima y segundo, por 64

typedef struct { int32_t i64; } pi_t;       // la parte integral, en 1/64 de cuenta

static inline int32_t limitar(int32_t x, int32_t lo, int32_t hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

// Una muestra (cada segundo): referencia y medida en décimas de grado; devuelve las cuentas en alto.
static inline uint16_t pi_paso(pi_t *c, int16_t ref, int16_t medida) {
    int16_t e = ref - medida;
    int32_t v64 = KP64 * (int32_t)e + c->i64;
    int32_t u64 = limitar(v64, 0, 64L * U_MAX);
    int32_t di = KI64 * (int32_t)e;
    if (v64 == u64 || (v64 > u64) != (di > 0))   // pinza: no integrar hacia el tope
        c->i64 = limitar(c->i64 + di, 0, 64L * U_MAX);
    return (uint16_t)(u64 >> 6);
}

// Paso de manual a automático sin salto: la integral que da la misma salida ahora mismo.
static inline void pi_enganchar(pi_t *c, int16_t ref, int16_t medida, uint16_t u) {
    c->i64 = limitar(64L * u - KP64 * (int32_t)(ref - medida), 0, 64L * U_MAX);
}
#endif
```

```avr
// archivo: observador.h
// observador.h: el observador de la planta térmica en enteros, igual en el PC y en el ATmega.
#ifndef OBSERVADOR_H
#define OBSERVADOR_H
#include <stdint.h>

// Estados en 1/256 de kelvin por encima del ambiente supuesto (25 °C).
#define OBS_A11 32659L     // 0,996672 en Q15: el disipador se enfría por Rth
#define OBS_A21 2110L      // 0,064384: el calor que llega al NTC
#define OBS_A22 30655L     // 0,935507: el NTC, con su retardo de 15 s
#define OBS_L1 4758L       // 0,1452: corrección del disipador
#define OBS_L2 4332L       // 0,1322: corrección del NTC
#define OBS_B1 4116L       // 1/256 K por cuenta del Timer1 en el disipador, en Q20
#define OBS_B2 134L        // y en el NTC
#define OBS_AMB 250        // el ambiente supuesto, en décimas de grado

typedef struct { int32_t xd, xs; } observador_t;

// Un segundo: n cuentas de calefactor aplicadas y la medida del NTC en décimas.
// Devuelve la innovación (medida menos estimación del NTC), en 1/256 de kelvin.
static inline int32_t observador_paso(observador_t *o, uint16_t n, int16_t decimas) {
    int32_t y = ((int32_t)(decimas - OBS_AMB) * 128) / 5;      // décimas a 1/256 K
    int32_t e = y - o->xs;
    int32_t xd = ((OBS_A11 * o->xd + OBS_L1 * e + 16384) >> 15) + ((OBS_B1 * n + 524288L) >> 20);
    int32_t xs = ((OBS_A21 * o->xd + OBS_A22 * o->xs + OBS_L2 * e + 16384) >> 15)
                 + ((OBS_B2 * n + 524288L) >> 20);
    o->xd = xd;
    o->xs = xs;
    return e;
}

// La temperatura estimada del disipador, en décimas de grado.
static inline int16_t observador_disipador(const observador_t *o) {
    return (int16_t)(OBS_AMB + (o->xd * 10 + 128) / 256);
}
#endif
```

```avr
// archivo: horno.h
// horno.h: el control de la planta térmica con sus protecciones, igual en el PC y en el ATmega.
#ifndef HORNO_H
#define HORNO_H
#include <stdint.h>
#include "ntc.h"
#include "pi_horno.h"
#include "observador.h"

#define T_LIMITE 750        // décimas: ni el NTC ni la estimación del disipador pasan de 75 °C
#define INNOV_LIMITE 128    // 1/256 K: medio grado de desacuerdo entre el modelo y la medida...
#define INNOV_SEGUNDOS 60   // ...durante un minuto seguido
#define CONSIGNA_MIN 300
#define CONSIGNA_MAX 700

typedef enum { HORNO_EN_MARCHA, HORNO_SENSOR, HORNO_SOBRETEMPERATURA, HORNO_MODELO } estado_t;

typedef struct {
    pi_t pi;
    observador_t obs;
    estado_t estado;        // cualquier estado distinto de EN_MARCHA se queda: hay que reiniciar
    int16_t consigna;       // décimas
    int16_t medida;         // la última medida, en décimas
    int32_t innovacion;     // la última innovación, en 1/256 K
    uint16_t u;             // cuentas aplicadas en el último segundo
    uint8_t segundos_mal;   // segundos seguidos con la innovación fuera de su banda
} horno_t;

// Arranque: el observador empieza en la temperatura que mide el NTC (disipador y NTC iguales).
static inline estado_t horno_iniciar(horno_t *h, uint16_t adc, int16_t consigna) {
    *h = (horno_t){.estado = HORNO_EN_MARCHA, .consigna = consigna};
    h->medida = ntc_decimas(adc);
    if (h->medida == NTC_FALLO) return h->estado = HORNO_SENSOR;
    h->obs.xd = h->obs.xs = ((int32_t)(h->medida - OBS_AMB) * 128) / 5;
    return h->estado;
}

static inline estado_t horno_fallo(horno_t *h, estado_t e) {
    h->u = 0;
    return h->estado = e;
}

// Cada segundo: la lectura del ADC del NTC. Devuelve las cuentas que hay que aplicar ahora.
static inline uint16_t horno_paso(horno_t *h, uint16_t adc) {
    if (h->estado != HORNO_EN_MARCHA) return 0;
    h->medida = ntc_decimas(adc);
    if (h->medida == NTC_FALLO) return horno_fallo(h, HORNO_SENSOR), 0;
    h->innovacion = observador_paso(&h->obs, h->u, h->medida);
    if (h->medida > T_LIMITE || observador_disipador(&h->obs) > T_LIMITE)
        return horno_fallo(h, HORNO_SOBRETEMPERATURA), 0;
    if (h->innovacion > INNOV_LIMITE || h->innovacion < -INNOV_LIMITE) {
        if (++h->segundos_mal >= INNOV_SEGUNDOS) return horno_fallo(h, HORNO_MODELO), 0;
    } else {
        h->segundos_mal = 0;
    }
    h->u = pi_paso(&h->pi, h->consigna, h->medida);
    return h->u;
}

// Cambio de consigna desde la UART: fuera de rango, se rechaza.
static inline int horno_consigna(horno_t *h, int16_t c) {
    if (c < CONSIGNA_MIN || c > CONSIGNA_MAX) return 0;
    h->consigna = c;
    return 1;
}
#endif
```

El coste de un segundo de control, con el disipador a 57 °C y la consigna en 60:

```avr
#include "uart.h"
#include "horno.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

horno_t h;

__attribute__((noinline)) uint16_t paso(uint16_t adc) { return horno_paso(&h, adc); }

int main(void) {
    uart_iniciar();
    horno_iniciar(&h, 803, 600);
    TCCR1B = _BV(CS10);                   // el Timer1 cuenta ciclos
    TCNT1 = 0;
    uint16_t u = paso(803);
    uint16_t ciclos = TCNT1;
    printf("u = %u en %u ciclos\n", u, ciclos);  // => u = 6510 en 2630 ciclos
    cli();
    sleep_mode();
}
```

2630 ciclos, 164 µs por segundo: el observador se lleva casi la mitad. El procesador sigue libre el 99,98 % del tiempo.

Y el firmware completo. En la placa, el bucle es infinito y envía su línea de informe cada segundo; aquí guarda tres segundos y los imprime al final, para que el comprobador pueda compararlos. La directiva `adc` pone el NTC a 40 °C y lo desconecta (0 V) a los 2,5 s; la orden `c 550` llega por la UART en el primer segundo:

```avr
// adc: ADC0 = 3,2726 V; ADC0 = 0 V @ 2,5 s
// uart-entrada: c 550\n
#include "uart.h"
#include "horno.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <avr/wdt.h>
#include <stdlib.h>

static volatile uint8_t tic;
ISR(TIMER1_OVF_vect) { tic = 1; }

static uint16_t adc_leer(void) {
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

static void calefactor(uint16_t u) {
    if (u == 0) {
        TCCR1A &= ~_BV(COM1A1);
        return;
    }
    OCR1A = u - 1;
    TCCR1A |= _BV(COM1A1);
}

static volatile char linea[12];
static volatile uint8_t largo, lista;

// Cada carácter que llega por la UART: se guarda hasta el fin de línea, que deja la orden lista.
ISR(USART_RX_vect) {
    char c = UDR0;
    if (lista) return;                          // la orden anterior aún no se ha atendido
    if (c == '\n' || c == '\r') {
        linea[largo] = 0;
        lista = largo > 0;
        largo = 0;
    } else if (largo < sizeof linea - 1) {
        linea[largo++] = c;
    }
}

// Atiende la orden pendiente, si la hay. Devuelve 1 si era una consigna válida.
static uint8_t ordenes(horno_t *h) {
    uint8_t aceptada = 0;
    if (lista) {
        if (linea[0] == 'c') aceptada = (uint8_t)horno_consigna(h, (int16_t)atoi((const char *)linea + 1));
        lista = 0;
    }
    return aceptada;
}

static const char *const ESTADO[] = {"en marcha", "sensor", "sobretemperatura", "modelo"};

int main(void) {
    uart_iniciar();
    DDRB |= _BV(PB1);
    ADMUX = _BV(REFS0);
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
    adc_leer();
    horno_t h;
    horno_iniciar(&h, adc_leer(), 600);
    ICR1 = PERIODO - 1;
    TCCR1A = _BV(WGM11);
    TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS12) | _BV(CS10);
    TIMSK1 = _BV(TOIE1);
    UCSR0B |= _BV(RXCIE0);                  // la UART avisa de cada carácter
    wdt_enable(WDTO_2S);                    // si el bucle se cuelga, reinicio a los 2 s
    sei();
    uint8_t nueva = 0;
    int16_t m[3], c[3];
    uint16_t a[3], u[3];
    uint8_t e[3];
    for (uint8_t s = 0; s < 3; s++) {
        while (!tic) sleep_mode();          // dormido hasta la próxima interrupción
        tic = 0;
        nueva |= ordenes(&h);
        wdt_reset();
        a[s] = adc_leer();
        u[s] = horno_paso(&h, a[s]);
        calefactor(u[s]);
        m[s] = h.medida;
        c[s] = h.consigna;
        e[s] = (uint8_t)h.estado;
    }
    cli();
    wdt_disable();
    printf("orden aceptada: %u\n", nueva);  // => orden aceptada: 1
    printf("1 s: %d decimas, consigna %d, u = %u, %s\n", m[0], c[0], u[0], ESTADO[e[0]]);  // => 1 s: 398 decimas, consigna 550, u = 10937, en marcha
    printf("2 s: %d decimas, consigna %d, u = %u, %s\n", m[1], c[1], u[1], ESTADO[e[1]]);  // => 2 s: 398 decimas, consigna 550, u = 10937, en marcha
    printf("3 s: ADC %u, u = %u, %s, OC1A %s\n", a[2], u[2], ESTADO[e[2]], (TCCR1A & _BV(COM1A1)) ? "conectada" : "desconectada");  // => 3 s: ADC 0, u = 0, sensor, OC1A desconectada
    sleep_mode();
}
```

- **La orden** llega carácter a carácter por la interrupción de recepción y se atiende al principio del segundo siguiente: en el primer segundo, la consigna ya es 550.
- **A 40 °C**, con la consigna en 55, el actuador está en su tope, 10 937 cuentas.
- **A los 3 s**, el ADC lee 0: fuera de la tabla, estado «sensor», salida desconectada del temporizador. PB1 vuelve al valor de PORTB1, que es 0: puerta del MOSFET a masa.

Por qué cada valor de la tabla de medidas esperadas:

- **El escalón** es el modelo de dos polos: 5 K/W por 5,76 W son 28,8 K, y los instantes del 28,3 % y del 63,2 % son los del capítulo 19.
- **El arranque** es el del capítulo 24 con el PI en enteros: la pinza deja el pico en una décima y el tiempo en la banda, en 473 s. Con otro ambiente cambia el trabajo que hay que hacer: a 18 °C hacen falta 42 K de subida en lugar de 35 y más potencia en reposo, y tarda más.
- **La potencia en reposo** es (60 − 25)/5 = 7 W: 7612 cuentas de 15 625, un 48,7 %. La fuente da 1,2 A durante el 48,7 % de cada segundo, y un multímetro que promedie marca unos 0,585 A (la mayoría promedian bien a 1 Hz si la lectura se toma en varios segundos; otros saltan entre 0 y 1,2 A).
- **La alarma del calefactor** tarda lo que tarda la innovación en pasar de 0,5 K (unos 21 s con el disipador enfriándose desde 60 °C) más el minuto de espera.
</details>
