# Microcontroladores y firmware

Una placa con un microcontrolador que «no hace nada» asusta más de lo que debería. Casi nunca es el chip, que es de lo más robusto de la placa: es la alimentación (capítulo 17), el reloj, el reset, la configuración que lleva grabada antes del programa o el propio programa, que hace algo distinto de lo que su autor cree. Lo bueno es que el microcontrolador, a diferencia de un amplificador, puede **contar lo que le pasa**: por qué se reinició, cuántas veces, con qué configuración arrancó. Este capítulo enseña a preguntárselo y a interpretar la respuesta.

Partimos del ATmega328P de *Electrónica digital y microcontroladores*: sus *fuses* (capítulo 9), la cadena de programación y el ISP (capítulo 10), el *watchdog*, la causa del reset y el *brown-out* (capítulo 26), y la placa con ATmega328P de *Diseño de placas* (capítulos 15, 16 y 24) como aparato que reparar. Verás las placas «muertas» por los *fuses* y cómo se recuperan (y cuáles no se recuperan con un ISP), el *bootloader* borrado, el *brown-out* mal elegido, el oscilador que no arranca, el reset que se dispara solo y dos fallos de firmware que se disfrazan de reset. Los programas se ejecutan en simavr, que en un caso concreto no se comporta como el chip; lo diremos en su sitio.

## Qué puede estar mal en una placa «muerta»

Para que un ATmega ejecute la primera instrucción de un programa tienen que cumplirse cinco condiciones, y cada una tiene su medida:

1. **Alimentación** dentro de lo que pide su frecuencia: a 16 MHz, unos 3,8 V como mínimo según la figura 29-1 de la hoja de datos (capítulo 26 de *Digital*). Se mide con el multímetro en las patillas VCC y AVCC, no en el conector.
2. **Reloj**: el que dicen los *fuses* CKSEL, presente y oscilando. Se ve con el osciloscopio en XTAL2 (con cuidado: la sonda carga el oscilador) o, mejor, programando el *fuse* CKOUT para sacar el reloj por PB0 (capítulo 24 de *Diseño de placas*).
3. **Reset** liberado: la patilla RESET en alto, sin pulsos. Osciloscopio en la patilla 29 del TQFP.
4. **Programa** en la flash, en la dirección donde salta el reset (0, o el *bootloader* si BOOTRST está programado).
5. **El programa hace lo que debe**: no se cuelga, no salta a donde no debe, no se reinicia.

Las tres primeras se miden con instrumentos; la cuarta, con un programador ISP, que además prueba media placa de una vez: si lee la **firma** del chip (`0x1E 0x95 0x0F` en el ATmega328P), la alimentación, el reloj, el reset y las patillas del ISP están bien. Si lee `0x00 0x00 0x00` o `0xFF 0xFF 0xFF`, el chip no responde, y la pregunta es por qué.

![Escalera de diagnóstico de una placa con ATmega328P que no funciona. Arriba, el síntoma: la placa no hace nada o se comporta de forma rara. Primer peldaño: ¿VCC y AVCC están bien en las patillas del chip, medidas con el multímetro? Si no, la avería es de alimentación (capítulo 17). Segundo peldaño: ¿el ISP lee la firma 1E 95 0F, con el reloj SCK lento (la opción -B de avrdude)? Si no la lee, se revisan el reloj, el reset y los fuses: reloj externo, RSTDISBL o debugWIRE. Tercer peldaño: ¿la flash verifica contra el fichero HEX, con avrdude -U flash:v? Si no verifica, la flash está corrupta o el bootloader borrado, y se regraba. Cuarto peldaño: ¿MCUSR dice que hay resets, con un registro de la causa? Si los hay: WDRF es el watchdog, BORF el brown-out y EXTRF la patilla de reset. Quinto peldaño: ¿hay reinicios con MCUSR a cero? Si los hay, no son resets: es un salto a la dirección 0 por una interrupción sin rutina o una pila corrupta. Si nada de eso aparece, el hardware está bien y la avería está en la lógica del programa.](figures/20-mcu-ladder.svg "La escalera de un microcontrolador: alimentación, firma, flash, causa del reset y saltos que parecen resets")

## Las placas «muertas» por los *fuses*

Los *fuses* (capítulo 9 de *Digital*) son tres bytes que se escriben con el programador y deciden el reloj, el *bootloader*, el *brown-out* y algunas cosas más. Un *fuse* mal escrito no rompe nada, pero puede dejar el chip en un estado en que el programador ya no lo alcanza. Las combinaciones peligrosas son pocas y conviene tenerlas en una lista, porque cada una tiene un síntoma y una salida distintos. Un decodificador que mira solo los bits peligrosos (con las tablas de la sección 28.2 de la hoja de datos y la del reloj del capítulo 9 de *Digital*: un bit **programado vale 0**):

```python
def riesgos(bajo, alto, extendido):
    """Lista de configuraciones de los fuses del ATmega328P que dificultan o impiden el ISP."""
    avisos = []
    cksel = bajo & 0x0F
    if cksel == 0b0000:
        avisos.append("reloj externo en XTAL1: sin él, el chip está parado")
    elif cksel == 0b0011:
        avisos.append("RC de 128 kHz: el ISP tiene que ir muy despacio")
    elif cksel >= 0b0100 and cksel != 0b0010:
        avisos.append("cristal o resonador: sin él, no arranca")
    if not bajo & 0x80:
        avisos.append("CKDIV8: el reloj se divide entre 8")
    if not alto & 0x80:
        avisos.append("RSTDISBL: la patilla de reset es un pin normal; el ISP ya no entra")
    if not alto & 0x40:
        avisos.append("DWEN: la patilla de reset es debugWIRE; el ISP ya no entra")
    if alto & 0x20:
        avisos.append("SPIEN sin programar: el ISP está desactivado")
    if (extendido & 0x07) == 0b111:
        avisos.append("sin brown-out")
    return avisos

print(riesgos(0x62, 0xD9, 0xFF))
print(riesgos(0xF7, 0xDE, 0xFD))
print(riesgos(0x43, 0xD9, 0xFF))
print(riesgos(0xFF, 0x59, 0xFD))
```

```text
['CKDIV8: el reloj se divide entre 8', 'sin brown-out']
['cristal o resonador: sin él, no arranca']
['RC de 128 kHz: el ISP tiene que ir muy despacio', 'CKDIV8: el reloj se divide entre 8', 'sin brown-out']
['cristal o resonador: sin él, no arranca', 'RSTDISBL: la patilla de reset es un pin normal; el ISP ya no entra']
```

Los *fuses* de fábrica (0x62, 0xD9, 0xFF) solo avisan del divisor entre 8 y de que no hay *brown-out*: el chip arranca a 1 MHz con su oscilador interno. Los de la placa de *Diseño de placas* (0xF7 con el cristal de oscilación completa, como en su capítulo 24) avisan de que sin el cristal no arranca, que es lo esperado. Los dos últimos son los problemáticos. Las cuatro situaciones que dejan una placa «muerta», de la más fácil a la más difícil de recuperar:

**Reloj externo o cristal que no está.** Los *fuses* piden un reloj que la placa no tiene (el 0xE0 de la avería del capítulo 9 de *Digital*, o un cristal configurado en una placa sin cristal). El chip está parado y el ISP no responde, porque el ISP necesita el reloj del chip. Se recupera dándole un reloj por XTAL1: una onda cuadrada de 1–8 MHz de un generador de funciones (de 0 a 5 V, con las masas unidas) o de otro microcontrolador con un temporizador. Con el reloj presente, el ISP lee la firma y se reescribe el *fuse* bajo.

**Un reloj muy lento.** Con el RC de 128 kHz y el divisor entre 8 (el 0x43 de la lista), el chip funciona a 16 kHz. El ISP responde, pero solo si su reloj SCK es lo bastante lento: la sección 28.8 de la hoja de datos (capítulo 10 de *Digital*) pide que cada semiperiodo de SCK dure más de 2 ciclos de la CPU por debajo de 12 MHz (3 ciclos por encima). Es decir, SCK por debajo de la cuarta parte del reloj del chip:

```python
def sck_maximo(f_cpu):
    ciclos = 2 if f_cpu < 12e6 else 3
    return f_cpu / (2 * ciclos)

for f in (16e6, 1e6, 128e3 / 8):
    print(f, round(sck_maximo(f)))
```

```text
16000000.0 2666667
1000000.0 250000
16000.0 4000
```

A 16 kHz, el SCK tiene que bajar de 4 kHz: un periodo de más de 250 µs. En `avrdude`, la opción `-B` fija el periodo del reloj del programador en microsegundos (`-B 500` deja margen). Muchos programadores baratos tienen un mínimo de velocidad más alto que eso y no lo consiguen; entonces vale el truco del reloj externo de la situación anterior. Es la «placa muerta» que más gente da por perdida y que con un parámetro se recupera.

**DWEN: el reset convertido en debugWIRE.** Con el *fuse* DWEN programado, la patilla de reset pasa a ser la línea de un solo hilo de depuración debugWIRE, y el ISP deja de funcionar porque necesita el reset. Lo programan a propósito los entornos de depuración, y a veces se queda programado si la sesión se corta. Se recupera con una herramienta que hable debugWIRE (un depurador de Microchip u otro compatible): envía la orden que desactiva debugWIRE hasta el siguiente arranque, y en ese hueco se entra por ISP y se borra DWEN. Para que debugWIRE funcione, la línea de reset no puede tener condensadores: en la placa de *Diseño de placas*, el condensador de 100 nF que une RESET con DTR (el reinicio automático del *bootloader*) va tras un puente que se corta para depurar, precisamente por eso.

**RSTDISBL o SPIEN: fuera del alcance del ISP.** Con RSTDISBL programado (el 0x59 de la lista: el 0xD9 de fábrica con el bit 7 a 0), la patilla de reset es un pin de E/S más y el ISP, que necesita mantener el chip en reset, no puede entrar nunca. SPIEN es el permiso del propio ISP; no se puede cambiar desde el ISP (la hoja dice que no es accesible en programación serie), así que solo se desactiva por otro camino. En los dos casos, la única salida es la **programación paralela de alta tensión** (capítulo 28 de la hoja de datos): se aplican unos 12 V a la patilla de reset y se gobiernan una docena de patillas con un protocolo propio para escribir los *fuses*. Existen programadores que lo hacen y montajes caseros con otro microcontrolador, pero exige sacar el chip o aislar casi todas sus patillas del resto de la placa. En un TQFP soldado, lo razonable suele ser **cambiar el chip** (capítulo 23). Este libro no monta un programador de alta tensión; lo que importa es reconocer el caso antes de perder una tarde.

La prevención es barata: antes de escribir un *fuse*, se decodifica con la hoja de datos (o con una calculadora de *fuses* de confianza) y se lee de vuelta; nunca se escribe el byte alto con RSTDISBL o DWEN si no se sabe exactamente por qué; y en un taller, cada placa lleva apuntados sus *fuses*.

## La flash corrupta y el *bootloader* borrado

La flash del ATmega328P guarda el programa durante años y aguanta 10 000 ciclos de escritura según la primera página de su hoja de datos: nunca se gasta por grabarla durante el desarrollo. Se corrompe por otras razones:

- **Escritura interrumpida**: una grabación cortada por un cable que se mueve o una alimentación que cae a mitad. Queda parte del programa viejo y parte del nuevo.
- **Autoprogramación sin protección**: el *bootloader* escribe la flash con la instrucción SPM. Si la tensión baja durante la escritura y no hay *brown-out*, la página se queda a medias (el capítulo del *bootloader* de la hoja de datos lo advierte en «Preventing Flash Corruption»: con poca tensión, la CPU puede ejecutar mal y escribir donde no debe). Un programa que escribe su propia flash para guardar datos es un candidato.
- **El *bootloader* borrado**: una grabación por ISP borra la flash entera, *bootloader* incluido. La placa funciona con el programa grabado, pero ya no se puede programar por USB. Es la avería más frecuente de las placas tipo Arduino después de usar un programador.

Los síntomas son poco específicos (un programa que hace cosas raras, que arranca a veces, que se cuelga siempre en el mismo sitio), así que la prueba es directa: leer la flash y compararla con el fichero que se grabó. `avrdude -U flash:v:programa.hex` lee y verifica byte a byte; si difiere, se regraba y se vuelve a verificar. Si después de regrabar vuelve a corromperse, el problema es de alimentación o del propio programa, no de la flash.

El *bootloader* se reconoce por su comportamiento: en una placa con optiboot, al pulsar reset, el LED de PB5 parpadea rápido unas veces antes de saltar al programa; sin *bootloader*, el programa arranca al instante. Y `avrdude` por el puerto serie responde con errores de sincronización (los del capítulo 10 de *Digital*). Se recupera grabando el *bootloader* por ISP, con los *fuses* que le corresponden (BOOTSZ y BOOTRST: los 512 bytes y el salto al *bootloader* del byte alto 0xDE del Uno, capítulo 9 de *Digital*).

## El *watchdog* que se queda encendido

El capítulo 26 de *Digital* explica el *watchdog* y cómo se lee MCUSR para saber la causa del último reset. Hay un detalle de la hoja de datos que convierte un *watchdog* bien intencionado en un bucle de reinicios: después de un reset **por el propio *watchdog***, el bit WDRF de MCUSR queda a 1, y mientras WDRF esté a 1, **WDE no se puede borrar** (sección 11.9.2). El *watchdog* sigue activo tras el reset, y con su plazo más corto: los bits WDP vuelven a cero, 2048 ciclos de su oscilador de 128 kHz, unos 16 ms.

Si el programa tarda más de 16 ms en llegar al punto donde atiende al *watchdog* (porque espera a un sensor, imprime un mensaje largo por la UART a 9600 baudios o llama a una iniciación lenta), el *watchdog* lo reinicia otra vez antes de que llegue. Y otra. La placa se queda reiniciándose para siempre, y desde fuera parece muerta o con un LED que tiembla. Lo que pasa justo después del reset se ve leyendo los registros en cuanto arranca el programa, antes de hacer nada más. El `uart.h` es el común del libro (capítulo 10 de *Digital*):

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

El programa provoca un reset por *watchdog* en su primer arranque y, en el segundo, se limita a contar qué encuentra. Las variables en `.noinit` sobreviven al reset (capítulo 26 de *Digital*):

```avr
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <avr/wdt.h>

static uint8_t arranques __attribute__((section(".noinit")));
static uint16_t marca __attribute__((section(".noinit")));
static volatile uint8_t ocupado;

int main(void) {
    uint8_t mcusr = MCUSR, wdtcsr = WDTCSR;     // lo primero: leer antes de tocar nada
    uart_iniciar();
    if (marca != 0xBEEF) {                      // primer arranque: RAM con basura
        marca = 0xBEEF;
        arranques = 0;
    }
    arranques++;
    if (arranques == 1) {
        printf("%u: MCUSR %02X WDTCSR %02X\n", arranques, mcusr, wdtcsr);  // => 1: MCUSR 01 WDTCSR 00
        wdt_enable(WDTO_120MS);
        for (;;) { ocupado++; }                 // colgado: el watchdog lo reinicia
    }
    printf("%u: MCUSR %02X WDTCSR %02X\n", arranques, mcusr, wdtcsr);  // => 2: MCUSR 09 WDTCSR 08
    cli();
    sleep_enable();
    sleep_cpu();
}
```

En el segundo arranque, MCUSR vale 0x09: WDRF (0x08) más el PORF (0x01) del encendido, que sigue ahí porque nadie lo borró; los bits de MCUSR se acumulan hasta que el programa escribe en él, y un programa que no lo borra no sabe cuál de los dos fue el último. Y WDTCSR vale 0x08: WDE a 1 y WDP a cero, el *watchdog* activo con 16 ms. El programa no lo ha encendido: viene encendido del reset. Un detalle del simulador: simavr pone bien los registros, pero en mis pruebas no reinicia el chip a los 16 ms en los arranques siguientes, sino con plazos más largos que varían; por eso el ejemplo se queda en leer los registros y no simula el bucle de reinicios, que en el chip real es inmediato.

El arreglo es el del ejemplo de la documentación de `<avr/wdt.h>`, el que usan el capítulo 26 de *Digital* y el arranque defensivo del capítulo 9: una función en la sección `.init3`, que el arranque de avr-libc ejecuta antes que `main` (y antes de inicializar las variables), guarda MCUSR, lo borra (primero WDRF, para poder borrar WDE) y apaga el *watchdog*. El programa decide después si lo vuelve a encender:

```avr
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <avr/wdt.h>

static uint8_t mcusr_copia __attribute__((section(".noinit")));
static uint8_t arranques __attribute__((section(".noinit")));
static uint16_t marca __attribute__((section(".noinit")));
static volatile uint8_t ocupado;

__attribute__((naked, used, section(".init3"))) static void apagar_watchdog(void) {
    mcusr_copia = MCUSR;
    MCUSR = 0;
    wdt_disable();
}

int main(void) {
    uint8_t wdtcsr = WDTCSR;
    uart_iniciar();
    if (marca != 0xBEEF) {
        marca = 0xBEEF;
        arranques = 0;
    }
    arranques++;
    if (arranques == 1) {
        printf("%u: MCUSR %02X WDTCSR %02X\n", arranques, mcusr_copia, wdtcsr);  // => 1: MCUSR 01 WDTCSR 00
        wdt_enable(WDTO_120MS);
        for (;;) { ocupado++; }
    }
    printf("%u: MCUSR %02X WDTCSR %02X\n", arranques, mcusr_copia, wdtcsr);  // => 2: MCUSR 08 WDTCSR 00
    cli();
    sleep_enable();
    sleep_cpu();
}
```

La causa del reset sigue a mano (MCUSR 0x08 en la copia) y el *watchdog* llega apagado a `main`. Con un *bootloader* hay que mirar también qué hace él: optiboot apaga el *watchdog* y borra MCUSR antes de saltar al programa (capítulo 26 de *Digital*), así que con él este bucle no aparece, pero tampoco se ve la causa del reset. Un *bootloader* antiguo que no apague el *watchdog* produce el bucle aunque el programa esté bien: si una placa entra en bucle solo después de un reset por *watchdog*, es lo primero que se sospecha.

## Reinicios que no son resets

Hay otra forma de que un programa vuelva a empezar, y engaña mucho: **saltar a la dirección 0**. La dirección 0 es el vector de reset, así que el programa vuelve a ejecutar el arranque de avr-libc y `main` como si se hubiera reiniciado, pero el hardware **no** se ha reiniciado: los registros de E/S conservan sus valores, los periféricos siguen configurados y MCUSR no cambia. Las causas típicas:

- **Una interrupción habilitada sin su rutina.** avr-libc rellena los vectores sin rutina con `__bad_interrupt`, que salta a la dirección 0. Habilitar una interrupción y olvidar escribir su ISR (o escribirla con el nombre del vector mal, `TIMER0_OVF_vect` frente a `TIMER0_OVF_vector`) produce exactamente esto.
- **Una pila desbordada o corrupta**: un `ret` que saca una dirección de vuelta falsa, que muchas veces es 0.
- **Un puntero a función nulo** llamado.

El síntoma que lo delata es que **MCUSR vale 0** en el nuevo arranque (si el programa lo borró en el anterior) y que los periféricos no están en su estado de reset. Un programa que habilita la interrupción de desbordamiento del Timer0 sin rutina:

```avr
// simular: 200 ms
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

static uint8_t arranques __attribute__((section(".noinit")));
static uint16_t marca __attribute__((section(".noinit")));

int main(void) {
    uint8_t mcusr = MCUSR, timsk = TIMSK0;
    MCUSR = 0;
    uart_iniciar();
    if (marca != 0xBEEF) {
        marca = 0xBEEF;
        arranques = 0;
    }
    arranques++;
    if (arranques == 1) {
        printf("%u: MCUSR %02X TIMSK0 %02X\n", arranques, mcusr, timsk);  // => 1: MCUSR 01 TIMSK0 00
    } else {
        printf("%u: MCUSR %02X TIMSK0 %02X\n", arranques, mcusr, timsk);  // => 2: MCUSR 00 TIMSK0 01
        cli();
        sleep_enable();
        sleep_cpu();
    }
    TCCR0B = _BV(CS01);              // Timer0 a 2 MHz: se desborda cada 128 µs
    TIMSK0 = _BV(TOIE0);             // su interrupción, habilitada... y sin ISR
    sei();
    for (;;) {}
}
```

En el segundo «arranque», MCUSR es 0x00 (nadie ha reiniciado el chip: el programa lo borró en el primero) y TIMSK0 sigue valiendo 0x01, lo que un reset de verdad habría borrado. Si el programa no se detuviera, se repetiría cada vez que el Timer0 se desbordase después de `sei()`: un bucle de «reinicios» de 128 µs, sin pasar nunca de la iniciación. Con un registro de la causa de cada reset en EEPROM (capítulo 26 de *Digital*), estos saltos aparecen como arranques sin ninguna causa: un indicio que vale más que horas de depurar a ciegas.

La reparación es del programa: escribir la ISR que falta (y comprobar el nombre del vector en `<avr/interrupt.h>`), o encontrar el desbordamiento de pila (el capítulo 9 de este libro comprueba la pila en tiempo de ejecución). Una defensa útil: definir `ISR(BADISR_vect)`, que avr-libc llama en lugar de saltar a 0, y que haga algo visible (encender un LED, guardar un código en EEPROM, provocar un reset de verdad con el *watchdog*).

## El *brown-out* mal elegido

El detector de *brown-out* (capítulo 26 de *Digital*) mantiene el chip en reset mientras la tensión está por debajo de su umbral: 1,8, 2,7 o 4,3 V típicos, con márgenes de 1,7–2,0, 2,5–2,9 y 4,1–4,5 V según la tabla 29-12 de la hoja de datos. Falla de dos maneras opuestas.

**Sin *brown-out*, o demasiado bajo.** Con la tensión cayendo despacio (una pila que se agota, una fuente que se apaga), el chip pasa un rato funcionando por debajo de lo que necesita su reloj: a 16 MHz, la figura 29-1 pide unos 3,8 V, y con el umbral en 2,7 V hay un voltio entero en el que la CPU puede ejecutar mal. Los síntomas son los más desconcertantes del capítulo: la EEPROM con valores corrompidos, una configuración que «se borra sola», un relé que se activa al apagar. Se confirma leyendo los *fuses* (el byte extendido) y midiendo cómo baja VCC al apagar, con el osciloscopio.

**Demasiado alto para la alimentación.** Con el umbral en 4,3 V (el coherente con 16 MHz) y una placa alimentada por USB, la tensión que llega al chip puede bajar de 4,3 V en los picos de consumo: un cable largo y fino (el capítulo 17 calcula 3,9 V con 2 A y un metro de AWG 28), un hub sin alimentación, un relé o un motor que arranca. El chip se reinicia **cada vez que hay un pico**, y MCUSR lo dice: BORF, 0x04. Con la placa de *Diseño de placas*, que consume unas decenas de miliamperios, la caída es pequeña; pero si de su 5 V cuelga algo más:

```python
def vcc_placa(i, r_cable=0.546, v_puerto=5.0):
    """Tensión en la placa con la resistencia de un cable de un metro AWG 28 (capítulo 17)."""
    return round(v_puerto - i * r_cable, 2)

for i in (0.05, 0.5, 1.0):
    v = vcc_placa(i)
    print(i, v, "riesgo de reset" if v < 4.5 else "bien")
```

```text
0.05 4.97 bien
0.5 4.73 bien
1.0 4.45 riesgo de reset
```

![Gráfica de la tensión en la placa, de 3,6 a 5,2 V, frente a la corriente que consume, de 0 a 1,6 A. Una recta azul baja desde 5 V sin corriente con la pendiente de un metro de cable AWG 28, 0,546 ohmios ida y vuelta, y llega a unos 4,13 V con 1,6 A; dos puntos marcan 4,73 V con 0,5 A y 4,45 V con 1 A. Una banda amarilla horizontal entre 4,1 y 4,5 V es el margen del umbral del brown-out de 4,3 V según la hoja de datos. Una línea gris discontinua en 3,8 V marca el mínimo para funcionar a 16 MHz. La recta entra en la banda un poco por debajo de 1 A.](figures/20-bod-window.svg "Con un cable fino, un pico de un amperio lleva la placa a la zona donde salta el brown-out de algunos chips")

Con 1 A de pico (un servo, un motor pequeño), la placa ve 4,45 V, dentro del margen de 4,1–4,5 V en que un chip concreto puede tener su umbral: unos reiniciarán y otros no, y la avería parecerá aleatoria. Un puerto USB 2.0 de ordenador ni siquiera debería dar ese amperio. El arreglo es alimentar la carga grande por otro camino, poner un cable corto y grueso o, si la aplicación tolera bajar el reloj, bajar el umbral a 2,7 V con un reloj de 8 MHz, que la figura 29-1 permite a esa tensión.

## El oscilador que no arranca

El oscilador Pierce del ATmega (capítulo 15 de *Diseño de placas*) necesita que su inversor tenga ganancia de sobra para compensar las pérdidas del cristal. La nota de aplicación AN2867 de STMicroelectronics da la transconductancia crítica, `gm_crit = 4·ESR·(2πf)²·(C0 + CL)²`, y recomienda que la del inversor sea cinco veces mayor. El capítulo 15 de *Diseño de placas* la calculó para el cristal ABM8 de la placa (ESR de 70 Ω como máximo y C0 de 3 pF según su hoja) con sus condensadores de 15 pF. Lo que interesa al reparador es qué pasa cuando alguien se equivoca de condensador. Los cerámicos pequeños no llevan marca, y un 150 pF (código 151) o un 100 nF metidos en el sitio del 15 pF son errores de montaje o de reparación reales:

```python
import math

def gm_critica(esr, f, c0, cl):
    return 4 * esr * (2 * math.pi * f) ** 2 * (c0 + cl) ** 2

def carga_vista(c1, c2, cs=5e-12):
    return c1 * c2 / (c1 + c2) + cs        # Cs = 5 pF, la hipótesis del capítulo 15 de Placas

base = gm_critica(70, 16e6, 3e-12, carga_vista(15e-12, 15e-12))
for c in (15e-12, 22e-12, 150e-12, 100e-9):
    cl = carga_vista(15e-12, c)
    print(c, round(cl * 1e12, 1), round(gm_critica(70, 16e6, 3e-12, cl) / base, 1))
```

```text
1.5e-11 12.5 1.0
2.2e-11 13.9 1.2
1.5e-10 18.6 1.9
1e-07 20.0 2.2
```

Con un condensador de 150 pF o de 100 nF en lugar de uno de los dos de 15 pF, la carga vista sube a 19–20 pF (el condensador grande en serie con el de 15 pF deja casi 15 pF) y el inversor necesita el doble de ganancia (1,9 y 2,2 veces): puede arrancar o no, según el margen del chip, que la hoja del ATmega no da. Peor es el caso de los **dos** cambiados: con dos de 100 nF, la carga serían 50 nF y el oscilador no arranca nunca. Y si arranca con un condensador equivocado, la frecuencia se desplaza algo (el cristal se «estira» con la carga, cuánto depende de su sensibilidad, que muchas hojas no dan), pero lejos de lo que notaría una UART: el síntoma es arrancar o no arrancar. El capítulo 15 de *Diseño de placas* hace una cuenta parecida para la carga que añade la sonda del osciloscopio.

Los síntomas de un oscilador débil son los más traicioneros: la placa arranca en la mesa y no en el frío, o arranca al tocar el cristal con el dedo (que añade capacidad y pérdidas... o al revés), o al acercar la sonda del osciloscopio. Las medidas:

- **CKOUT**: si el chip se puede programar, el *fuse* CKOUT saca el reloj por PB0, que se mide sin tocar el oscilador. Si no hay reloj en PB0 con los *fuses* del cristal, el oscilador no arranca.
- **El osciloscopio en XTAL2**, con la sonda en ×10 (unos 10 pF, que se suman a la carga): una senoide de unos voltios de pico a pico con el oscilador de oscilación completa. En XTAL1, la sonda puede pararlo.
- **Los condensadores**, medidos fuera de la placa con un capacímetro. En la placa no se miden bien: el cristal y el chip están en paralelo.
- **El cristal**, por sustitución: es un componente frágil, que se rompe con un golpe (una placa que se cae al suelo) o con el calor excesivo al soldarlo.

Y una prueba rápida que separa el oscilador del resto: dar un reloj externo por XTAL1 con el generador (como en la sección de los *fuses*); si con él todo funciona, el problema está en el cristal o sus condensadores.

## El reset que se dispara solo

La patilla de reset del ATmega es una entrada que reinicia el chip mientras está en bajo. La placa de *Diseño de placas* la sujeta con una resistencia de 10 kΩ a VCC, un diodo 1N4148 a VCC (que descarga el condensador al apagar y limita los picos positivos) y un condensador de 100 nF desde la línea DTR del CH340C, que da el pulso de reinicio automático al abrir el puerto serie. Cada pieza tiene su fallo:

- **La resistencia de *pull-up* abierta o sin soldar**: queda la interna del chip, de decenas de kilohmios, y la patilla recoge ruido. El chip se reinicia al acercar la mano, al conmutar un relé cercano o al pasar un pico por la masa. MCUSR dice EXTRF, 0x02.
- **El condensador de DTR**: cada vez que un programa del ordenador abre el puerto serie, la placa se reinicia (es lo que hace a propósito con el *bootloader*); si el programa que vigila la placa abre y cierra el puerto, la reinicia cada vez. No es una avería, pero lo parece.
- **Un pulsador de reset con un cable largo**: el cable recoge interferencias y los rebotes del pulsador dan varios resets seguidos, que no hacen daño pero sí confunden si el programa cuenta arranques.

El diagnóstico es el registro de la causa: si todos los resets misteriosos son EXTRF, el problema está en la patilla, y el osciloscopio en ella (disparo en flanco de bajada, modo de captura única) enseña el pulso que los produce. La cura es la de diseño: la resistencia de 10 kΩ en su sitio, un condensador pequeño a masa si la placa vive en un ambiente ruidoso (sin olvidar que debugWIRE no lo admite) y el cable del pulsador corto o trenzado con su masa.

## En la mesa

Vas a provocar y leer las dos causas de «reinicio» del capítulo en la placa con ATmega328P de *Diseño de placas* (o en cualquier placa con ATmega328P y un USB-serie), con los programas del capítulo grabados por ISP (para que no intervenga el *bootloader*, que borra MCUSR):

1. Graba el primer programa del *watchdog* y abre el terminal serie a 9600 baudios. Pulsa reset: el primer arranque tiene que decir `MCUSR 02` (EXTRF, la patilla de reset), no 01. Desconecta y vuelve a conectar el USB: ahora `MCUSR 01` (PORF), o `05` si además actuó el *brown-out* durante la subida de la tensión.
2. Con el mismo programa, mira el segundo arranque: `MCUSR 0A WDTCSR 08` (WDRF más el EXTRF del pulsador) o `09` si vienes de conectar el USB. Cambia el programa para que, en el segundo arranque, espere 100 ms con `_delay_ms` antes del segundo `printf` y observa en el terminal que la línea no llega nunca y que el LED de recepción del CH340C parpadea sin parar: es el bucle de reinicios del *watchdog*, que en el chip real sí aparece.
3. Graba la versión con `.init3` y la misma espera: la línea llega.
4. Graba el programa de la interrupción sin ISR y comprueba `MCUSR 00 TIMSK0 01`.

Lo esperado, de la simulación y de la hoja de datos:

| Prueba | Esperado |
|---|---|
| Primer arranque tras pulsar reset | `MCUSR 02` |
| Primer arranque tras conectar el USB | `MCUSR 01` o `05` |
| Segundo arranque, sin `.init3` | `MCUSR 0A` o `09`, `WDTCSR 08`; con una espera de 100 ms, bucle de reinicios |
| Segundo arranque, con `.init3` | `MCUSR 08 WDTCSR 00` y el programa sigue |
| Interrupción sin ISR | `MCUSR 00 TIMSK0 01` |

## Avería

Una estación meteorológica con la placa del ATmega328P y un sensor I2C se reinicia de vez en cuando: el registro de arranques que guarda en la EEPROM (un contador por cada causa de MCUSR, más uno para «sin causa») dice, tras una semana: 1 por encendido, 0 por *brown-out*, 0 por la patilla de reset, 2 por *watchdog* y 213 «sin causa». La placa se alimenta de un buen adaptador USB con un cable corto. El firmware usa el Timer1 con su interrupción de comparación para leer el sensor cada segundo, el *watchdog* con 2 s y, desde la última actualización, la interrupción de desbordamiento del mismo Timer1 para contar el tiempo de funcionamiento.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

213 arranques sin causa en MCUSR no son resets: son **saltos a la dirección 0**. Un reset de verdad, sea cual sea su origen, pone su bit en MCUSR (PORF, EXTRF, BORF o WDRF); un salto a 0 vuelve a ejecutar el arranque sin tocar MCUSR, que el firmware borró en el arranque anterior. La alimentación queda descartada por el registro (ningún *brown-out*) y la patilla de reset también (ningún EXTRF).

La pista está en la actualización: se habilitó la interrupción de desbordamiento del Timer1 (`TOIE1` en `TIMSK1`). Si la rutina se escribió con el nombre del vector mal (por ejemplo `TIMER1_OVF_vector` en lugar de `TIMER1_OVF_vect`), el compilador la acepta como una función que nadie llama (avr-gcc 16 avisa, sin parar: «'TIMER1_OVF_vector' appears to be a misspelled 'signal' handler», un aviso que se pierde entre otros si no se compila con `-Werror`), y la tabla de vectores apunta a `__bad_interrupt`, que salta a 0. Con el Timer1 en modo CTC a 1 s, el desbordamiento no se produce nunca (el contador vuelve a cero en la comparación, antes de llegar a 0xFFFF), salvo cuando algo cambia el modo o el TOP, por ejemplo una rutina que reconfigura el temporizador al recuperarse de un error del sensor. Eso explica que los saltos sean esporádicos y no continuos. Los 2 resets por *watchdog* probablemente son el bus I2C colgado del capítulo 22 de *Digital*, otro problema aparte.

La confirmación, sin hardware: recompilar y leer los avisos, y mirar el desensamblado (`avr-objdump -d`) de la tabla de vectores: la entrada del desbordamiento del Timer1 (el vector 14 de la tabla de vectores de la hoja de datos, en la dirección 0x001A) salta a `__bad_interrupt` en lugar de a la rutina. La reparación es corregir el nombre del vector. La defensa para el futuro, una `ISR(BADISR_vect)` que guarde un código en la EEPROM y fuerce un reset de verdad con el *watchdog*: así un error así aparece en el registro con su nombre.
</details>

## Resumen

- Para ejecutar, el ATmega necesita alimentación adecuada a su reloj, el reloj que dicen sus *fuses*, el reset liberado y un programa en la flash. El ISP leyendo la firma `1E 95 0F` prueba las tres primeras de una vez.
- Las placas «muertas» por los *fuses*: reloj externo o cristal ausente (se recupera con un reloj por XTAL1), reloj muy lento (ISP con SCK por debajo de la cuarta parte del reloj: 4 kHz a 16 kHz, `-B` en `avrdude`), DWEN (se desactiva con una herramienta debugWIRE) y RSTDISBL o SPIEN (solo programación paralela de alta tensión, con 12 V en reset; en un TQFP soldado, mejor cambiar el chip).
- La flash no se gasta grabándola (10 000 ciclos); se corrompe por escrituras interrumpidas o autoprogramación sin *brown-out*. Se comprueba con `avrdude -U flash:v`. Grabar por ISP borra el *bootloader*.
- Tras un reset por *watchdog*, WDRF impide borrar WDE y el *watchdog* sigue activo con 16 ms (`WDTCSR = 0x08`): una iniciación lenta entra en un bucle de reinicios. Se evita apagándolo en `.init3`.
- Un «reinicio» con MCUSR a 0 y los periféricos configurados es un salto a la dirección 0: una interrupción sin ISR, una pila corrupta o un puntero nulo. `ISR(BADISR_vect)` lo hace visible.
- El *brown-out* demasiado bajo deja la CPU funcionando mal mientras la tensión cae (EEPROM corrupta); demasiado alto para la alimentación, reinicia con cada pico (BORF). Con 1 A por un metro de AWG 28, la placa ve 4,45 V, dentro del margen del umbral de 4,3 V.
- Un condensador del cristal equivocado sube la ganancia que necesita el oscilador (casi el doble con 150 pF o 100 nF en uno de los dos) o lo para del todo (los dos de 100 nF). Se mide con CKOUT o con un reloj externo de prueba.
- Los resets por la patilla (EXTRF) vienen del *pull-up* abierto, del condensador de DTR o de cables largos; el registro de la causa los separa de los demás.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un programador ISP lee la firma de una placa como `0x1E 0x95 0x0F` a veces y `0x00 0x00 0x00` otras, sin cambiar nada. ¿Qué tres causas comprobarías y en qué orden?</summary>

Una lectura que va y viene dice que el chip responde a medias: no es un *fuse* que lo bloquee (eso daría siempre lo mismo). Por orden de probabilidad y de facilidad:

1. **El reloj del programador es demasiado rápido** para el reloj del chip. Si el chip va a 1 MHz (los *fuses* de fábrica), el SCK tiene que bajar de 250 kHz; justo en el límite, unas lecturas salen y otras no. Se prueba con `-B` más lento: si siempre lee bien, era eso.
2. **Las conexiones del ISP**: un cable plano largo, un conector flojo, una masa compartida débil entre el programador y la placa. Se prueban cambiando el cable por uno corto y midiendo la continuidad de cada línea.
3. **La alimentación de la placa**: si el programador la alimenta y no da corriente suficiente, o si la placa tiene un consumo que la hunde, el chip puede funcionar al límite. Se mide VCC en la patilla del chip durante la lectura.

Un cuarto candidato, menos frecuente: algo más conectado a MISO, MOSI o SCK (PB3, PB4 y PB5, que en la placa también lleva el LED) que carga las líneas. El LED con su 1 kΩ en SCK es aceptable; un módulo SPI con su propio *pull-up* o un condensador en esas patillas, no.
</details>

<details class="ej" markdown="1">
<summary>2. Con el decodificador `riesgos` del capítulo, ¿qué avisos da para los fuses 0xE2, 0x99 y 0xFC? ¿Es una configuración razonable y qué pasa si alguien la escribe en una placa sin cristal y con la patilla de reset usada como pin?</summary>

```python
print(riesgos(0xE2, 0x99, 0xFC))  # => ['DWEN: la patilla de reset es debugWIRE; el ISP ya no entra']
```

0xE2 es el RC interno de 8 MHz sin dividir (CKSEL = 0010, CKDIV8 sin programar): no da aviso, funciona sin cristal. 0xFC pone el *brown-out* en 4,3 V: tampoco avisa (y con 8 MHz podría bajarse a 2,7 V si la placa va a 3,3 V). El problema es el byte alto: 0x99 = 1001 1001 tiene **DWEN programado** (bit 6 a 0). Es razonable para depurar con debugWIRE, y lo escriben así los entornos de depuración; no lo es para una placa que se vaya a programar por ISP o con un *bootloader*.

Si la placa usa la patilla de reset como pin (para lo que haría falta RSTDISBL, que aquí no está programado), con DWEN programado esa patilla es la línea de debugWIRE: lo que haya conectado a ella (un pulsador, un condensador a masa, otra salida) impedirá que debugWIRE funcione, y tampoco entrará el ISP. Para recuperarla habría que desconectar lo que cargue la patilla de reset, desactivar debugWIRE con un depurador y borrar DWEN por ISP.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un firmware generado por una IA para la placa del ATmega. En `main`, la primera línea es `wdt_enable(WDTO_15MS);`, después inicializa la UART, imprime un mensaje de bienvenida de 60 caracteres a 9600 baudios, configura el sensor I2C y entra en el bucle, donde llama a `wdt_reset()`. ¿Funcionará?</summary>

No. El mensaje de 60 caracteres a 9600 baudios tarda unos 62 ms (10 bits por carácter: inicio, 8 de datos y parada), y el *watchdog* de 15 ms reiniciará el chip a mitad del mensaje, siempre. La placa se quedará en un bucle de reinicios desde el primer arranque, y el terminal mostrará los primeros 14 o 15 caracteres del mensaje una y otra vez (o nada, si el reinicio llega antes de que salga el primer carácter completo).

```python
print(round(60 * 10 / 9600 * 1000, 1))  # => 62.5
```

Las correcciones: encender el *watchdog* al final de la iniciación, justo antes del bucle (o atenderlo durante la iniciación larga); elegir un plazo acorde con el peor caso del bucle con margen, no el mínimo; y añadir la función en `.init3` del capítulo, para que un reset por *watchdog* no deje el *watchdog* activo con 16 ms durante la iniciación. Y una revisión más de fondo: llamar a `wdt_reset()` en cualquier punto del bucle no vigila nada si las tareas se pueden colgar sin bloquear el bucle; el patrón de los bits de vida del capítulo 26 de *Digital* es el adecuado.
</details>
