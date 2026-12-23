# De 8 a 32 bits

El ATmega328P es un chip pequeño a propósito: 2 KB de RAM, un reloj, registros que caben en la cabeza. Por eso este libro lo ha usado para entenderlo todo desde abajo. Pero la mayoría de los productos nuevos (un mando, un termostato con wifi, el controlador de una impresora 3D) llevan un **ARM Cortex-M** de 32 bits, y la Raspberry Pi Pico, con su RP2040, cuesta lo mismo que un Arduino. Todo lo que has aprendido sigue valiendo: registros mapeados en memoria, interrupciones, temporizadores, UART, SPI, I2C, `volatile`, máquinas de estados, el planificador. Lo que cambia es la escala, y con ella aparecen piezas que el AVR no necesitaba.

Este capítulo es el puente: qué cambia en el código al pasar a 32 bits, por qué hay que configurar el **árbol de relojes**, qué aporta el **NVIC**, el **DMA** y el **PIO** del RP2040, los 3,3 V, las capas de software y la depuración por **SWD**. No hay toolchain de ARM en la máquina del autor, así que el código para ARM va en bloques sin comprobar, escrito contra la documentación oficial (hoja de datos del RP2040, *release* 14, y Pico SDK 2.3.1); los cálculos sí van en Python comprobado. Al final, el cierre del libro.

## La familia Cortex-M

ARM no fabrica chips: diseña núcleos y los licencia. Los perfiles **Cortex-M** son los de microcontrolador:

- **Cortex-M0+** (arquitectura ARMv6-M): el más pequeño. Es el del RP2040: dos núcleos a 133 MHz (o 200 MHz a 1,15 V de núcleo), 264 KB de SRAM y sin flash interna: el programa vive en una flash QSPI externa (2 MB en la Pico) y se ejecuta desde ella (*XIP*, sección 2.2 de la hoja de datos).
- **Cortex-M4** (ARMv7E-M): instrucciones DSP y, en la variante M4F, unidad de coma flotante. Es el de muchos STM32 (la serie F4, por ejemplo).
- **Cortex-M33** (ARMv8-M): TrustZone y coma flotante. El RP2350 de la Pico 2 lleva dos, y además dos núcleos RISC-V (Hazard3) entre los que se elige al arrancar.

Lo que comparten todos: 32 bits, el juego de instrucciones Thumb, un mapa de memoria de 4 GB, el controlador de interrupciones NVIC y el temporizador SysTick, definidos por ARM y no por el fabricante. Por eso el mismo RTOS (FreeRTOS, capítulo 25; su repositorio tiene port para el RP2040) o la misma interfaz CMSIS sirven para chips de fabricantes distintos.

```python
atmega = {"bits": 8, "MHz": 16, "SRAM_KB": 2, "flash_KB": 32}
rp2040 = {"bits": 32, "MHz": 133, "SRAM_KB": 264, "flash_KB": 2048}  # flash: la de la Pico
print({k: round(rp2040[k] / atmega[k], 1) for k in atmega})  # => {'bits': 4.0, 'MHz': 8.3, 'SRAM_KB': 132.0, 'flash_KB': 64.0}
```

132 veces más RAM cambia el diseño: búferes de varios KB, un RTOS con diez tareas, una pila de red. Pero la disciplina del capítulo 11 sigue: sin `malloc` en tiempo de ejecución en lo crítico, pilas medidas, nada de recursión sin límite.

## Qué cambia en el código

**`int` es de 32 bits.** El `300 * 200` del capítulo 11, que en el AVR desbordaba, ahora da 60 000. Los tipos de `<stdint.h>` siguen siendo la forma correcta de decir lo que quieres. Y la aritmética de 32 bits pasa de cuatro instrucciones a una. Esto es lo que genera avr-gcc 16 con `-Os` para sumar dos `uint32_t` (salida real):

```asm
suma:
	add r22,r18
	adc r23,r19
	adc r24,r20
	adc r25,r21
	ret
```

En Thumb, una suma de 32 bits es `adds r0, r0, r1` y volver, `bx lr` (los argumentos llegan en r0 y r1 según el convenio AAPCS de ARM). No lo he compilado: es el juego de instrucciones de ARMv6-M, no la salida de un compilador.

**Atomicidad.** El fallo del capítulo 13 (leer un contador de 16 bits que la ISR cambia a mitad de lectura) desaparece con variables de 32 bits alineadas: en ARMv6-M, un acceso alineado de 32 bits es atómico. Pero `contador++` sigue siendo leer, sumar y escribir, tres instrucciones: necesita proteger la sección (`__disable_irq()`/`__enable_irq()` en CMSIS, o `save_and_disable_interrupts()` en el Pico SDK). Con dos núcleos, desactivar interrupciones ya no basta, y el M0+ no tiene las instrucciones exclusivas (`LDREX`/`STREX`) de los Cortex-M mayores: el RP2040 añade 32 **spinlocks** por hardware en su bloque SIO (sección 2.3.1.3).

**Alineación.** El AVR lee cualquier dato en cualquier dirección. El Cortex-M0+ no admite accesos desalineados: leer un `uint32_t` en una dirección que no es múltiplo de 4 provoca una excepción *HardFault*. Y el compilador alinea los campos de las estructuras: lo verás en la avería.

## El árbol de relojes

En el ATmega328P, el reloj lo eligen los *fuses* y ya está. Un Cortex-M arranca con un oscilador interno lento e impreciso y el firmware construye el resto: el RP2040 arranca con su oscilador de anillo (ROSC, nominal 6,5 MHz, garantizado entre 1,8 y 12 MHz, sección 2.17.1), arranca el cristal de 12 MHz (XOSC), multiplica con un **PLL** y reparte a cada periférico un reloj con su propio divisor (`clk_sys`, `clk_peri`, `clk_usb`, `clk_adc`, `clk_rtc`). Por qué tanto lío: cada bloque tiene su frecuencia óptima (el USB necesita 48 MHz exactos, el ADC también 48), y apagar o bajar relojes es como se ahorra energía (el PRR del capítulo 26, a lo grande).

El PLL multiplica la referencia por `FBDIV` hasta un oscilador interno (VCO) de 750 a 1600 MHz y luego lo divide por dos post-divisores de 1 a 7 (sección 2.18.2). Buscar la combinación es un problema de enteros:

```python
def pll(objetivo_mhz, xosc_mhz=12):
    opciones = []
    for fbdiv in range(16, 321):                  # límites de la sección 2.18.2
        vco = xosc_mhz * fbdiv
        if not 750 <= vco <= 1600:
            continue
        for postdiv1 in range(1, 8):
            for postdiv2 in range(1, postdiv1 + 1):  # el mayor, en POSTDIV1
                if vco == objetivo_mhz * postdiv1 * postdiv2:
                    opciones.append((vco, fbdiv, postdiv1, postdiv2))
    return max(opciones, default=None)            # el VCO más alto: menos jitter


print(pll(125))  # => (1500, 125, 6, 2)
print(pll(133))  # => (1596, 133, 6, 2)
print(pll(48, xosc_mhz=12))  # => (1440, 120, 6, 5)
```

125 MHz con el VCO a 1500 MHz y 6 · 2 es justo lo que el Pico SDK configura por defecto en el RP2040, y 133 MHz salen con 1596 MHz. Para el USB, el SDK prefiere 1200 MHz / 5 / 5, que también da 48 MHz: la hoja de datos explica que un VCO más alto da menos *jitter* y consume más, y aquí elige consumir menos. En C, con el Pico SDK, cambiar la frecuencia es una llamada. Hazla antes de iniciar la UART, porque el reloj de los periféricos cambia con ella y los divisores de baudios calculados antes dejarían de valer:

```arm
#include "pico/stdlib.h"

int main(void) {
    set_sys_clock_khz(133000, true);   // true: falla si no hay combinación exacta
    stdio_init_all();                  // después: los baudios se calculan con el reloj nuevo
}
```

## El NVIC: prioridades de verdad

En el AVR las interrupciones tienen prioridad fija (por número de vector) y no se anidan salvo que tú reactives I dentro de la ISR (capítulo 13). El **NVIC** (*Nested Vectored Interrupt Controller*) de ARM da a cada interrupción una prioridad configurable y **anida** solo: una interrupción más prioritaria interrumpe a una ISR en curso. En el M0+ hay 4 niveles (se implementan los dos bits altos de un campo de 8, sección 2.3.2) y 26 líneas de interrupción por núcleo; en un M4 suele haber 16 niveles y decenas de líneas.

La otra diferencia: al entrar en una excepción, el hardware guarda en la pila r0–r3, r12, lr, pc y xPSR, los registros que el convenio de llamada permite machacar. Una ISR es una **función C normal**, sin atributos especiales ni prólogo que guarde registros. La latencia en el peor caso es de 15 ciclos (sección 2.4.3.6.1) y, si al terminar una ISR hay otra pendiente, se encadena sin restaurar y volver a guardar (*tail-chaining*). Con el Pico SDK:

```arm
#include "hardware/irq.h"
#include "hardware/uart.h"

static volatile char ultimo;

static void al_recibir(void) {                 // una función normal
    while (uart_is_readable(uart0)) {
        ultimo = uart_getc(uart0);
    }
}

void uart_con_interrupcion(void) {
    irq_set_exclusive_handler(UART0_IRQ, al_recibir);
    irq_set_priority(UART0_IRQ, PICO_HIGHEST_IRQ_PRIORITY);   // 0x00: la más alta
    uart_set_irqs_enabled(uart0, true, false);                // recepción sí, envío no
    irq_set_enabled(UART0_IRQ, true);
}
```

`volatile` y las secciones críticas siguen siendo cosa tuya: el NVIC no cambia las reglas del capítulo 13, solo da más control.

## DMA: mover datos sin la CPU

En el AVR, cada byte que llega por la UART o sale del ADC pasa por una instrucción de la CPU (o de una ISR). El **DMA** es un periférico que copia datos entre periféricos y memoria por su cuenta: el RP2040 tiene 12 canales, cada uno capaz de una lectura y una escritura de hasta 32 bits por ciclo (sección 2.5). El periférico avisa al DMA cuando tiene un dato (una señal **DREQ**) y la CPU solo se entera al final. Así se muestrea el ADC a 500 000 muestras por segundo sin perder ninguna, o se alimenta un display por SPI mientras la CPU calcula el siguiente fotograma.

```arm
#include "hardware/adc.h"
#include "hardware/dma.h"

static uint16_t muestras[1000];

void capturar(void) {                          // 1000 lecturas del ADC, sin la CPU
    adc_init();
    adc_gpio_init(26);                         // GP26 = ADC0
    adc_select_input(0);
    adc_fifo_setup(true, true, 1, false, false);   // FIFO y DREQ con 1 muestra
    int canal = dma_claim_unused_channel(true);
    dma_channel_config_t c = dma_channel_get_default_config(canal);
    channel_config_set_transfer_data_size(&c, DMA_SIZE_16);
    channel_config_set_read_increment(&c, false);  // siempre del FIFO del ADC
    channel_config_set_write_increment(&c, true);  // a posiciones sucesivas
    channel_config_set_dreq(&c, DREQ_ADC);
    dma_channel_configure(canal, &c, muestras, &adc_hw->fifo, 1000, true);
    adc_run(true);
    dma_channel_wait_for_finish_blocking(canal);
    adc_run(false);
}
```

El precio: otro actor que escribe en la memoria. La CPU no debe leer `muestras` hasta que el DMA termine, y el compilador no lo sabe; por eso se espera a la señal de fin (o a su interrupción) antes de tocar el búfer, igual que con una ISR.

## 3,3 V y la memoria a gran escala

Casi todos los Cortex-M funcionan a 3,3 V o menos. En el RP2040, la tensión máxima absoluta en un pin es IOVDD + 0,5 V (tabla 643, sección 5.5.3.1): con 3,3 V, 3,8 V. **Un sensor de 5 V conectado directo lo daña.** Vuelve al capítulo 6: divisor para entradas lentas, MOSFET bidireccional para I2C, traductor de niveles para señales rápidas; y una salida de 3,3 V puede no llegar al VIH de un chip 74HC a 5 V (capítulo 2: usa 74HCT).

El mapa de 4 GB se reparte en regiones fijas (tabla 16 del RP2040): ROM en 0x00000000, la flash XIP en 0x10000000, la SRAM en 0x20000000, los periféricos en 0x40000000 y 0x50000000, el SIO (GPIO rápido, spinlocks) en 0xd0000000 y los registros internos del Cortex-M0+ (NVIC, SysTick) en 0xe0000000. Un `*(volatile uint32_t *)0x40014000` es el mismo mecanismo que el `PORTB = 0x20` del capítulo 9, con direcciones más largas.

Y una mejora directa sobre el problema de leer-modificar-escribir del capítulo 12: cada bloque de registros del RP2040 aparece cuatro veces en el mapa (sección 2.1.2). Escribir en la dirección + 0x1000 hace XOR con el registro; en + 0x2000, pone a 1 los bits marcados; en + 0x3000, los pone a 0. Es una sola escritura, atómica frente a ISR y frente al otro núcleo. El Pico SDK lo envuelve en `hw_set_bits` y `hw_clear_bits`.

## Las capas de software

En el AVR has escrito en los registros a mano. En un Cortex-M, con cientos de registros, casi nadie lo hace. Las capas, de abajo arriba:

- **CMSIS** (ARM): cabeceras con las estructuras de registros de cada chip (`UART0->DR`) y funciones del núcleo (`NVIC_EnableIRQ`, `__disable_irq`), comunes a todos los fabricantes.
- **La biblioteca del fabricante**: el HAL y la LL de STM32Cube, el Pico SDK (en C, con CMake) para RP2040 y RP2350. El Pico SDK es fino: `gpio_put` es casi una escritura en un registro, y su código se lee bien.
- **Un RTOS**: FreeRTOS, o **Zephyr** (de la Linux Foundation), que además trae controladores, árbol de dispositivos y pila de red, al estilo de Linux.
- **Otros lenguajes**: **Rust embebido** (el ecosistema `embedded-hal`, con HAL para el RP2040 y *frameworks* asíncronos como Embassy) da comprobaciones de concurrencia y de memoria en tiempo de compilación que en C son disciplina; MicroPython corre en la Pico para prototipos.

El criterio del capítulo 10 sobre Arduino vale aquí: usa la capa que te deje terminar, pero sabe qué hace por debajo, porque cuando falle tendrás que bajar.

## El PIO del RP2040

El PIO es lo que hace especial al RP2040. Son dos bloques con cuatro **máquinas de estados** cada uno, pequeños procesadores con nueve instrucciones (`JMP`, `WAIT`, `IN`, `OUT`, `PUSH`, `PULL`, `MOV`, `IRQ` y `SET`), 32 posiciones de programa compartidas por bloque y colas FIFO hacia la CPU (sección 3.2.1). Cada instrucción tarda un ciclo, más una espera opcional, así que el tiempo es exacto: es el *bit-banging* del capítulo 21, pero sin CPU y sin *jitter*. Con él se implementan protocolos que el chip no trae (WS2812, VGA, un bus paralelo, otro UART más) sin hardware extra. Una onda cuadrada en ensamblador de PIO (sin comprobar: se ensambla con `pioasm`, del Pico SDK):

```text
.program cuadrada
    set pindirs, 1          ; el pin, como salida
.wrap_target
    set pins, 1 [31]        ; 1 ciclo + 31 de espera
    set pins, 0 [31]
.wrap                       ; vuelve a wrap_target sin gastar un ciclo
```

```python
clk_sys = 125e6                   # el reloj por defecto del Pico SDK en el RP2040
ciclos = 2 * (1 + 31)             # dos instrucciones de 1 ciclo con 31 de espera
print(clk_sys / ciclos)  # => 1953125.0
print(clk_sys / 1000 / ciclos)  # => 1953.125
```

Con `clk_sys` de 125 MHz, 64 ciclos por periodo dan 1,95 MHz, y cada máquina tiene un divisor de reloj fraccionario para bajar.

## Depurar por SWD

En el AVR has depurado con `printf` y el simulador. Los Cortex-M traen depuración en el chip, accesible por **SWD** (*Serial Wire Debug*): dos hilos (SWDIO y SWCLK) y masa. Con una sonda (la Raspberry Pi Debug Probe, otra Pico con el firmware `debugprobe`, un ST-LINK) y OpenOCD, `gdb` puede parar el núcleo, ir paso a paso, leer cualquier registro de periférico y poner puntos de ruptura: el M0+ del RP2040 tiene 4 puntos de ruptura por hardware y admite los software que quieras con la instrucción `BKPT` (sección 2.4.2.4). Grabar también va por ahí, sin *bootloader*. Es la herramienta que más cambia el día a día respecto al AVR: un *HardFault* deja de ser un misterio cuando ves el PC y la pila en el momento del fallo.

## Avería

Portas al RP2040 el firmware de la estación de datos del capítulo 23. Envía por la UART una estructura con un byte de tipo y un `uint32_t` de valor, con `fwrite(&m, sizeof m, 1, stdout)`, y el programa de Python del PC, que funcionaba con el ATmega, ahora lee valores absurdos y se desincroniza: parece que sobran bytes. En el AVR, con el `uart.h` del capítulo 10:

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
#include "uart.h"

struct medida {                           // lo que el firmware envía por la UART
    uint8_t tipo;
    uint32_t valor;
};

int main(void) {
    uart_iniciar();
    printf("%u\n", (unsigned)sizeof(struct medida));  // => 5
}
```

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

En el AVR, todo tiene alineación 1: la estructura ocupa 5 bytes. En ARM, el convenio AAPCS alinea un `uint32_t` a 4 bytes, así que el compilador mete 3 bytes de relleno detrás de `tipo` y la estructura ocupa 8. Se puede comprobar en el PC, que en x86-64 alinea `uint32_t` igual que ARM:

```c
#include <stdalign.h>
#include <stdint.h>
#include <stdio.h>

struct medida {
    uint8_t tipo;
    uint32_t valor;
};

int main(void) {
    printf("%zu\n", sizeof(struct medida));  // => 8
    printf("%zu\n", alignof(uint32_t));  // => 4
    return 0;
}
```

El PC recibe 8 bytes por medida donde esperaba 5, y lee el relleno como si fuera el valor. Además, el orden de los bytes coincide (los dos son *little-endian*) solo por suerte.

El arreglo no es `__attribute__((packed))` sin más: en el M0+ leer un campo desalineado de una estructura empaquetada a través de un puntero puede provocar un *HardFault*. Lo robusto es **serializar a mano**: escribir el tipo y luego los cuatro bytes del valor en un orden fijo (`valor & 0xFF`, `valor >> 8`…), y leerlos igual en el otro extremo. Un formato de transmisión no debe depender de cómo un compilador coloca una estructura en memoria.
</details>

## Resumen

- Los Cortex-M (M0+, M4, M33) comparten núcleo, Thumb, NVIC, SysTick y mapa de memoria: el software se reutiliza entre fabricantes.
- `int` pasa a 32 bits y la aritmética de 32 bits a una instrucción. Los accesos alineados de 32 bits son atómicos, pero leer-modificar-escribir sigue necesitando protección; con dos núcleos, spinlocks.
- El M0+ no admite accesos desalineados, y el compilador alinea las estructuras: no envíes estructuras en crudo.
- El árbol de relojes lo construye el firmware: oscilador interno, cristal, PLL (VCO de 750–1600 MHz en el RP2040) y divisores por periférico.
- El NVIC da prioridades configurables y anidamiento; el hardware guarda los registros y una ISR es una función C normal.
- El DMA mueve datos sin la CPU; el PIO del RP2040 ejecuta protocolos con tiempos exactos.
- A 3,3 V, un pin no tolera 5 V: adapta niveles. Depura por SWD.

## Lo que ya sabes hacer

Empezaste con un inversor CMOS y dos MOSFET. Ahora sabes leer los umbrales de una hoja de datos y por qué una entrada al aire calienta un chip; diseñar lógica combinacional y secuencial con chips reales, con sus retardos, su metaestabilidad y sus *glitches*; pensar en máquinas de estados; programar un microcontrolador en C sin capas, registro a registro, con interrupciones, temporizadores, PWM, ADC, UART, SPI e I2C; ver lo que pasa en un bus con un analizador lógico; estructurar un firmware que no se bloquea, probar su lógica en el PC, escribir un planificador con cambio de contexto, dormir el chip y recuperarte de un cuelgue. Y, sobre todo, diagnosticar: cada práctica tenía su avería.

Lo que no has tocado es la electrónica analógica entre el sensor y el ADC: cuando la señal es pequeña, ruidosa o hay que filtrarla de verdad. Es el siguiente libro de la serie, *Electrónica analógica*: el amplificador operacional y sus configuraciones, filtros activos, referencias de tensión, acondicionar la señal de un sensor para el ADC del capítulo 16 y el ruido. Después vendrán la potencia (motores y fuentes conmutadas), el diseño de placas, el control y la reparación.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué en el RP2040 una ISR puede ser una función normal y en el AVR necesita <code>ISR()</code>?</summary>

En el AVR, al entrar en una interrupción el hardware solo guarda el PC (sección 7.7.1 de su hoja de datos); todo lo demás (SREG y los registros que use la ISR) lo tiene que guardar el código, y por eso `ISR()` genera un prólogo y un epílogo especiales y termina con `reti` (capítulo 13). En un Cortex-M, el hardware apila r0–r3, r12, lr, pc y xPSR, justo los registros que el convenio AAPCS permite machacar a una función; los demás los conserva cualquier función C por convenio. Y vuelve de la excepción con un `bx lr` normal, porque lr contiene un valor especial (EXC_RETURN) que el núcleo reconoce. Resultado: el compilador no necesita saber que la función es una ISR.
</details>

<details class="ej" markdown="1">
<summary>2. Con un cristal de 12 MHz, ¿qué parámetros del PLL darían 100 MHz? ¿Y si el cristal fuera de 16 MHz?</summary>

Con la función `pll` del capítulo, `pll(100)` da `(1500, 125, 5, 3)`: el VCO a 1500 MHz, dividido entre 5 · 3 = 15. Hay otras combinaciones válidas (1200 MHz / 6 / 2, por ejemplo); la función elige la del VCO más alto, que según la sección 2.18.2.1 da menos *jitter* a cambio de más consumo. Para gastar menos, buscarías el VCO más bajo: la hoja de datos pone el ejemplo de 750 MHz / 6 / 1 para 125 MHz.

Con `pll(100, xosc_mhz=16)` la función devuelve `(1600, 100, 4, 4)`, pero esa respuesta no vale: la función solo comprueba los límites del PLL, y el oscilador de cristal del RP2040 admite de 1 a 15 MHz (sección 2.16). Además, el *bootloader* USB de la ROM exige un cristal (o reloj) de 12 MHz. Es la lección general de los árboles de relojes: cada eslabón tiene sus límites, y hay que mirarlos todos.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone portar a la Pico un programa del AVR que usaba <code>ATOMIC_BLOCK</code> para incrementar un contador compartido entre una ISR y el bucle principal, y el código usa ahora los dos núcleos. ¿Qué cambia?</summary>

`ATOMIC_BLOCK` es de avr-libc y no existe en ARM; lo equivalente en un núcleo es desactivar las interrupciones (`save_and_disable_interrupts()` y `restore_interrupts()` en el Pico SDK). Pero con dos núcleos eso solo protege del núcleo propio: el otro sigue corriendo y puede incrementar a la vez. Hace falta un **spinlock** (en el SDK, `spin_lock_blocking()` y `spin_unlock()`, que además desactivan las interrupciones locales), o una sola escritura atómica si el diseño lo permite (que solo un núcleo escriba y el otro lea un `uint32_t` alineado). Y, si el contador solo cuenta eventos de la ISR, a veces lo mejor es que cada núcleo tenga el suyo y sumarlos al leer: sin compartir, no hay carrera.
</details>
