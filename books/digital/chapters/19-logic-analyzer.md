# El analizador lógico

Con el multímetro ves una tensión quieta; con el osciloscopio, cómo cambia una o dos señales en el tiempo. Pero cuando un microcontrolador habla con un sensor por un bus, lo que importa son varias líneas digitales a la vez, durante miles de bits, y qué **significan**: qué byte se envió, si el periférico respondió, cuánto tardó. Para eso está el **analizador lógico**, el multímetro de lo digital. Sin él, depurar una comunicación es adivinar.

Este capítulo explica qué hace por dentro, cuánto hay que muestrear, qué dan los analizadores USB baratos y cómo se usan con **sigrok** y **PulseView**. Como en la máquina del autor no hay analizador ni sigrok, las trazas son **reales del simulador**: simavr vuelca las señales de los pines en un fichero VCD, el mismo formato que importa sigrok, y un decodificador escrito aquí en Python saca los bytes. Es la base para los tres capítulos de buses que siguen.

## Qué es y en qué se diferencia del osciloscopio

Un analizador lógico tiene muchos canales (8, 16 o más) y, por cada uno, un **comparador** con un umbral fijo: cada muestra es un 0 o un 1, nada más. Las muestras se toman a ritmo fijo (la **frecuencia de muestreo**) y se guardan en una memoria o se envían al PC. Un **disparo** (*trigger*) decide desde cuándo interesa: «el primer flanco de bajada en el canal 1», o «el canal 0 bajo y el 2 alto».

El osciloscopio del capítulo 20 de *Circuitos* hace otra cosa: mide **tensiones** con un ADC rápido en dos o cuatro canales. Ve lo que el analizador no puede: un flanco lento, un nivel que se queda a medias (un 0 a 1,5 V por un *pull-up* demasiado fuerte), el rebote de un flanco, el ruido. A cambio, captura poco tiempo y no sabe qué es un byte. Se complementan:

- ¿Qué bytes van por el bus y en qué orden? ¿Responde el esclavo? ¿Cuánto tarda la ISR en reaccionar? **Analizador.**
- ¿Por qué el analizador ve basura si el protocolo está bien? ¿Llega el flanco a tiempo? ¿Hay sobreoscilación? **Osciloscopio.**

La regla en la mesa: empieza por el analizador, y si lo que ve no tiene sentido eléctrico, pasa al osciloscopio.

## Cuánto hay que muestrear

Una señal digital no se reconstruye como una analógica: el analizador solo tiene que saber **en qué muestra** cambió cada línea. Si muestrea cada `1/fs` segundos, un flanco se sitúa con un error de hasta una muestra. De ahí salen dos reglas:

- Para **ver** un bit, hacen falta al menos dos muestras por bit (Nyquist); con dos, cualquier variación de los tiempos ya lo rompe. La regla práctica es **de 4 a 10 muestras por bit** de la señal más rápida.
- Para **medir** un tiempo, la resolución es `1/fs`: a 24 MHz, 41,7 ns. Un pulso más corto que eso puede no aparecer.

Con un analizador de 24 MHz y los buses de este libro:

```python
fs = 24e6
buses = {"UART 9600": 9600, "UART 115200": 115200, "I2C 400 kHz": 400e3,
         "SPI 4 MHz": 4e6, "SPI 8 MHz": 8e6}
print({nombre: round(fs / bits, 1) for nombre, bits in buses.items()})  # => {'UART 9600': 2500.0, 'UART 115200': 208.3, 'I2C 400 kHz': 60.0, 'SPI 4 MHz': 6.0, 'SPI 8 MHz': 3.0}
print(round(1e9 / fs, 1))  # => 41.7
```

La UART y el I2C sobran; el SPI a 4 MHz queda justo, y a 8 MHz (la máxima del ATmega328P a 16 MHz, capítulo 21) no da: tres muestras por bit no aguantan los retrasos entre la línea de reloj y la de datos. Para eso, baja el reloj del SPI mientras depuras, o un analizador más rápido.

## Los analizadores USB baratos

Los analizadores de unos pocos euros son casi todos el mismo circuito: un microcontrolador **Cypress FX2** (CY7C68013A) con un puerto USB 2.0, un cristal de 24 MHz y sus 8 líneas del puerto B como canales. Copian el diseño del primer **Saleae Logic**. No tienen lógica propia: el FX2 lee el puerto y lo manda por USB. sigrok los maneja con un firmware libre, **fx2lafw**, que el PC carga en el chip al conectarlo. Según la wiki de sigrok, el Saleae Logic original y sus clones:

- muestrean **hasta 24 MHz** en **8 canales**;
- **no tienen memoria** propia ni disparo por hardware: todo va por USB en tiempo real, el disparo lo hace el software, y si el PC o el USB no dan abasto, la captura se corta;
- admiten entre −0,5 y 5,25 V en las entradas, con umbrales fijos: **VIL ≤ 0,8 V y VIH ≥ 2,0 V** (niveles TTL, válidos para 3,3 y 5 V, capítulo 2);
- algunos clones llevan un *buffer* 74HC245 con resistencias de 100 Ω en las entradas, y otros nada: sin *buffer*, una sobretensión llega directa al FX2.

Nunca los conectes a algo de más de 5 V, y **une siempre la masa** del analizador con la del circuito: sin masa común, los umbrales no significan nada.

**sigrok** es el conjunto de software libre (biblioteca, `sigrok-cli` en la terminal y **PulseView** con ventanas). Su fuerza son los **decodificadores de protocolo**: la wiki lista 131, entre ellos `uart`, `spi`, `i2c` y uno que interpreta las órdenes de una EEPROM 24xx sobre el de I2C (los decodificadores se apilan). Las órdenes de `sigrok-cli` tendrían esta forma, según su documentación (no las he ejecutado: no hay analizador ni sigrok en la máquina del autor):

```bash
sigrok-cli --scan                                  # ¿qué analizadores ve?
sigrok-cli -d fx2lafw --config samplerate=1m --samples 200000 -o captura.sr
sigrok-cli -i captura.sr -P uart:rx=D1:baudrate=9600
```

## Una traza de verdad: el VCD de simavr

**VCD** (*Value Change Dump*) es un formato de texto estándar (lo define la norma de Verilog, IEEE 1364) que no guarda muestras, sino **cambios**: «en el instante t, la señal x pasó a valer v». `run_avr`, el simulador de línea de órdenes de simavr, lo genera con `-o` y una señal por cada `-at`. `portpin@D6` es el pin 6 del puerto D. Con el PWM al 25 % del capítulo 17, que se detiene a los 40 µs para que el fichero sea corto:

```avr
#include <avr/io.h>
#include <util/delay.h>

int main(void) {
    DDRD |= _BV(PD6);                                 // OC0A = PD6 (D6)
    OCR0A = 63;                                       // 64 cuentas de 256 en alto: 25 %
    TCCR0A = _BV(COM0A1) | _BV(WGM01) | _BV(WGM00);   // PWM rápido
    TCCR0B = _BV(CS00);                               // 62,5 kHz
    _delay_us(40);                                    // unos periodos y termina
}
```

```bash
avr-gcc -mmcu=atmega328p -Os -DF_CPU=16000000UL -o pwm.elf pwm.c
run_avr -f 16000000 -m atmega328p -o pwm.vcd -at "pwm=portpin@D6" pwm.elf
```

```text
Loaded 160 bytes of Flash data at 0
Adding portpin trace on address 0x0006, mask 0x44 ('pwm')
```

El fichero, sin las líneas de fecha y versión, y con los cambios en dos columnas para que quepa:

```text
$timescale 1ns $end
$scope module logic $end
$var wire 1 ! pwm $end
$upscope $end
$enddefinitions $end
$dumpvars
x!
$end
#1250  1!        #1251  1!
#5312  0!        #5313  0!
#17312 1!        #17313 1!
#21250 0!        #21251 0!
#33250 1!        #33251 1!
#37250 0!        #37251 0!
```

La cabecera dice que el tiempo va en nanosegundos y que la señal `pwm` se llama `!` en el resto del fichero. Al principio vale `x` (desconocido: el pin aún es entrada). Después, cada `#tiempo` va seguido de los cambios en ese instante: `1!` es «`pwm` pasa a 1». simavr escribe cada cambio dos veces, a 1 ns de distancia; es un detalle de cómo lo vuelca y no significa nada. Medido sobre los flancos:

```python
flancos = [(1250, 1), (5312, 0), (17312, 1), (21250, 0), (33250, 1), (37250, 0)]
subidas = [t for t, v in flancos if v == 1]
bajadas = [t for t, v in flancos if v == 0]
altos = [b - s for s, b in zip(subidas, bajadas)]
print(altos)  # => [4062, 3938, 4000]
print((subidas[-1] - subidas[0]) / (len(subidas) - 1))  # => 16000.0
```

El periodo medio son 16 µs (62,5 kHz) y el tiempo en alto medio, 4 µs: 64 ciclos de 256, el 25 %, como dice la hoja de datos para OCR0A = 63. Pero cada pulso, suelto, sale de 65, 63 y 64 ciclos: simavr mueve los flancos del PWM un ciclo (62,5 ns) adelante o atrás. En el chip real, el hardware del temporizador da siempre 64. Es una lección útil sobre cualquier instrumento: antes de culpar al circuito de un *jitter* de una muestra, comprueba que no es la resolución de lo que mide. Un analizador a 24 MHz vería también esos ±41,7 ns de incertidumbre en cada flanco.

## Un decodificador UART propio

El periférico UART de simavr no mueve el pin TXD (entrega el byte entero al banco de pruebas), así que para tener una trama en el VCD hace falta una UART **por software**: un pin que el programa sube y baja al ritmo de los baudios. El temporizador 1 en modo CTC marca cada bit (1667 ciclos: 9598 baudios, un −0,02 %); la trama, como verás en el capítulo 20, es un bit de inicio a 0, los 8 bits de datos empezando por el menos significativo y un bit de parada a 1:

```avr
#include <avr/io.h>

#define CICLOS_BIT 1667   // 16 MHz / 9600 baudios = 1666,7 ciclos

static void esperar_bit(void) {
    while (!(TIFR1 & _BV(OCF1A))) {}
    TIFR1 = _BV(OCF1A);            // la bandera se borra escribiendo un 1
}

static void enviar(uint8_t c) {
    uint16_t trama = (uint16_t)(c << 1) | 0x200;   // inicio (0), 8 datos, parada (1)
    for (uint8_t i = 0; i < 10; i++) {
        esperar_bit();
        if (trama & 1) {
            PORTB |= _BV(PB0);
        } else {
            PORTB &= ~_BV(PB0);
        }
        trama >>= 1;
    }
}

int main(void) {
    PORTB |= _BV(PB0);                 // línea en reposo: alto
    DDRB |= _BV(PB0);                  // PB0 (D8) como salida
    OCR1A = CICLOS_BIT - 1;
    TCCR1B = _BV(WGM12) | _BV(CS10);   // CTC, sin preescalador
    enviar('O');
    enviar('K');
    esperar_bit();                     // el último bit de parada, entero
}
```

Con `run_avr -f 16000000 -m atmega328p -o uart.vcd -at "tx=portpin@B0" uart_sw.elf` sale un VCD de 15 cambios. El decodificador hace lo mismo que un analizador con su decodificador `uart`: primero **muestrea** la señal a una frecuencia fija y luego, sobre las muestras, busca cada flanco de bajada (el bit de inicio), salta medio bit para quedarse en el centro y lee los siguientes cada `fs/baudios` muestras. Leer en el centro del bit es lo que da margen frente a flancos que no llegan exactamente donde se esperan. Los cambios del VCD, con cada instante y su valor en una línea:

```python
VCD = """$timescale 1ns $end
$var wire 1 ! tx $end
$enddefinitions $end
#812 1!
#106187 0!
#210187 1!
#627062 0!
#835312 1!
#939625 0!
#1043812 1!
#1148062 0!
#1252062 1!
#1460625 0!
#1564625 1!
#1668937 0!
#1877187 1!
#1981500 0!
#2085687 1!
"""

def leer_vcd(texto):
    """Cambios (tiempo en ns, nivel) de la señal '!' de un VCD con escala de 1 ns."""
    assert "$timescale 1ns $end" in texto
    cambios, t = [], 0
    for palabra in texto.split("$enddefinitions")[1].split():
        if palabra.startswith("#"):
            t = int(palabra[1:])
        elif palabra in ("0!", "1!"):
            cambios.append((t, int(palabra[0])))
    return cambios

def muestrear(cambios, fs, duracion):
    """Lo que hace el analizador: mira el nivel cada 1/fs segundos."""
    muestras, nivel, j = [], 1, 0
    for k in range(int(duracion * fs)):
        t = k * 1e9 / fs
        while j < len(cambios) and cambios[j][0] <= t:
            nivel = cambios[j][1]
            j += 1
        muestras.append(nivel)
    return muestras

def decodificar_uart(muestras, fs, baudios):
    """8N1: espera un flanco de bajada y lee cada bit en su centro."""
    por_bit = fs / baudios
    datos, errores, i = [], 0, 1
    while i < len(muestras):
        if muestras[i - 1] == 1 and muestras[i] == 0:
            centro = i + por_bit / 2
            def bit(n):
                return muestras[min(int(centro + n * por_bit), len(muestras) - 1)]
            if bit(0) == 0:                       # sigue a 0: es un bit de inicio
                datos.append(sum(bit(n + 1) << n for n in range(8)))
                errores += bit(9) != 1            # parada a 0: error de trama
                i = int(centro + 9 * por_bit)
        i += 1
    return bytes(datos), errores

cambios = leer_vcd(VCD)
duracion = cambios[-1][0] / 1e9 + 2 / 9600
def analizar(fs, baudios):
    return decodificar_uart(muestrear(cambios, fs, duracion), fs, baudios)

print(analizar(1e6, 9600))  # => (b'OK', 0)
print(analizar(24e6, 9600))  # => (b'OK', 0)
```

Mira la traza a mano una vez: el primer bajón, a los 106 µs, es el bit de inicio de la `O` (0x4F = 0100 1111). Los cuatro bits bajos son unos y la línea sube a los 210 µs y se queda en alto 417 µs, cuatro bits; luego dos ceros, un uno, un cero y el bit de parada. Es lo que verías en PulseView con el decodificador puesto encima, byte a byte.

Los parámetros del decodificador importan tanto como la señal:

```python
print(analizar(1e6, 19200))  # => (b'\xfe\x98\x9e\x98', 0)
print(analizar(1e6, 4800))  # => (b'\xce', 0)
print(analizar(20e3, 9600))  # => (b'OK', 0)
print(analizar(12e3, 9600))  # => (b'OZ', 1)
```

- **Baudios equivocados.** A 19 200, el decodificador lee dos bits donde hay uno y cuatro bytes donde hay dos; a 4800, se come un byte entero. Y en ninguno de los dos casos hay errores de trama: el bit de parada cae, por casualidad, en un 1. **Un decodificador que no se queja no garantiza que los datos estén bien.**
- **Muestreo justo.** Con 20 kHz (2,1 muestras por bit) ha salido bien, por suerte: los centros de los bits han caído lejos de los flancos. Con 12 kHz (1,25 muestras por bit), la `K` sale como `Z` y con error de trama. Entre «funciona» y «no funciona» no hay aviso: por eso se muestrea con margen.

## Diagnosticar con el analizador

Además de decodificar, el analizador es un cronómetro de varios canales. Usos típicos en firmware:

- **Medir tiempos del propio programa.** Sube un pin libre al entrar en una ISR y bájalo al salir: el ancho del pulso es lo que dura, y la distancia desde el flanco que la provocó, la latencia (capítulo 13). Cuesta dos instrucciones `sbi`/`cbi` (capítulo 12) y no altera los tiempos como lo haría un `printf`.
- **Ver un rebote.** Un pulsador en un canal muestra, al pulsar, una ráfaga de pulsos de microsegundos durante unos milisegundos (capítulo 14 de *Circuitos*): cuántos son y cuánto duran decide el antirrebote.
- **Encontrar un *glitch*.** Un pulso espurio de decenas de nanosegundos (capítulo 3) puede no salir a 24 MHz, o salir como una muestra suelta. Si sospechas uno, dispara en el flanco de ese canal y míralo con el osciloscopio.
- **Ver la conversación entera.** Con SPI o I2C, el decodificador dice qué dirección, qué orden y qué respuesta; si el esclavo no responde (un NACK en I2C, capítulo 22), lo verás antes de leer una línea de código.

## En la mesa

Vas a capturar dos señales que ya conoces. Necesitas el analizador, PulseView instalado (búscalo en los paquetes de tu distribución como `pulseview`) y la placa.

1. **El PWM.** Graba el programa del PWM al 25 % de este capítulo quitando el `_delay_us` y añadiendo `for (;;) {}`. Conecta el canal D0 del analizador a PD6 (D6) y la masa del analizador a GND. Captura a 4 MHz o más. Esperado: periodo de 16 µs (62,5 kHz; con el cristal o el resonador de la placa, dentro de su tolerancia) y 4 µs en alto, el 25 %. A 4 MHz el tiempo en alto sale de 16 muestras; a 24 MHz, de 96.
2. **La UART.** Con un programa del capítulo 10 que imprime por la UART, conecta el canal D1 a PD1 (D1, el TX del chip) y captura a 1 MHz mientras imprime. Pon el decodificador UART a 9600 baudios, 8 bits, sin paridad, un bit de parada, sobre D1. Esperado: bits de 104 µs y los caracteres del texto. PD1 va también al chip USB-serie de la placa; el analizador solo escucha, así que no estorba.

Mide con los cursores el ancho de un bit aislado (un 0 entre dos 1). Debería salir 104 µs con un error de una muestra (1 µs a 1 MHz). Si tu placa usa un resonador cerámico en lugar de un cristal, puede desviarse algo más: compáralo con la tolerancia del capítulo 20.

## Avería

Capturas la UART de una placa a 9600 baudios y el decodificador da caracteres sin sentido y algún error de trama. Con los cursores, el bit más corto mide 52 µs, y la frecuencia de muestreo es de 1 MHz.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

A 1 MHz, 52 µs son 52 muestras: el muestreo sobra, no es el problema. El problema es la velocidad: un bit de 52 µs es de **19 200 baudios** (1/52 µs ≈ 19 230), no de 9600. O el firmware está configurado a 19 200, o el decodificador está mal puesto. Es el caso del primer ejemplo de baudios equivocados, al revés: la señal va al doble de lo que espera el decodificador, que lee un bit de cada dos.

Los dos motivos típicos en el firmware son una `BAUD` distinta o una `F_CPU` que no corresponde al reloj real (capítulo 20): un programa compilado para 8 MHz en un chip a 16 MHz va al doble de deprisa. La forma de distinguirlos es mirar `F_CPU` en el `Makefile` y comprobar otra señal de tiempo conocido (un parpadeo de `_delay_ms(500)` que dura 250 ms delata la `F_CPU`). La regla: **mide el bit más corto antes de configurar el decodificador**. Es la autodetección de baudios de muchos programas, hecha a mano. El otro caso, el de muestrear demasiado despacio, se reconoce porque los anchos de los bits salen en dos o tres muestras y cambian de un byte a otro.
</details>

## Resumen

- Un **analizador lógico** muestrea muchos canales digitales con un umbral fijo y decodifica protocolos; el **osciloscopio** mide tensiones en pocos canales. Empieza por el analizador; si lo que ves no tiene sentido eléctrico, osciloscopio.
- Muestrea **de 4 a 10 veces** la señal más rápida; la resolución temporal es `1/fs` (41,7 ns a 24 MHz).
- Los analizadores USB baratos son un **Cypress FX2** con el firmware libre **fx2lafw**: 8 canales, hasta 24 MHz, sin memoria, entradas de −0,5 a 5,25 V con umbrales TTL. Se usan con **sigrok** (`sigrok-cli`, **PulseView**) y sus decodificadores apilables.
- El **VCD** guarda cambios con su instante; simavr lo genera con `run_avr -o … -at …` y sigrok lo importa.
- Un decodificador UART muestrea, busca el flanco de inicio y lee cada bit en su centro. Con baudios equivocados da basura **sin avisar**; con pocas muestras por bit, a veces funciona y a veces no.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Quieres capturar una ráfaga de 2 s de un bus I2C a 400 kHz con un analizador de 8 canales sin memoria propia. ¿A qué frecuencia muestreas y cuántos datos viajan por el USB?</summary>

Con 4–10 muestras por bit de 400 kHz, de 1,6 a 4 MHz: elige 4 MHz (10 muestras por bit). Cada muestra lleva los 8 canales en un byte, así que el USB transporta 4 MB/s y la captura ocupa 8 MB en 2 s. Es poco para USB 2.0, pero no hay memoria intermedia: si el PC se distrae, la captura se corta. A 24 MHz serían 24 MB/s y 48 MB, sin ganar nada útil en un bus de 400 kHz. Muestrear más de lo necesario no da más información; da capturas más cortas y más frágiles.
</details>

<details class="ej" markdown="1">
<summary>2. Modifica <code>decodificar_uart</code> para que lea en la muestra donde empieza cada bit en lugar de en el centro. ¿Qué pasa con la traza del ejemplo a 1 MHz?</summary>

Cambia `centro = i + por_bit / 2` por `centro = i`. Con la traza del ejemplo, a 1 MHz sale `b'_K'` y a 24 MHz, dos bytes basura con dos errores de trama. Los flancos no caen exactamente cada 104,17 µs: el bit dura 1667 ciclos (104,19 µs) y el programa tarda unos ciclos en reaccionar a la bandera, así que en la traza hay separaciones de 104,0 µs. Una muestra tomada justo en el flanco cae unas veces en un bit y otras en el anterior: en la `O` se ha perdido un bit. Leyendo en el centro, hay medio bit de margen a cada lado: es lo que hace el hardware de la UART del ATmega328P, que toma tres muestras en el centro de cada bit y vota (capítulo 20).
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero depura un SPI a 8 MHz con su analizador de 24 MHz y ve que el decodificador saca bytes distintos en cada captura del mismo mensaje. El firmware parece correcto. ¿Qué le dices?</summary>

A 24 MHz, un bit de 8 MHz dura tres muestras, y el decodificador de SPI lee el dato en el flanco de reloj que muestrea: si el reloj y el dato cambian con unos nanosegundos de diferencia (lo normal), en cada captura el flanco de reloj cae en una muestra distinta respecto al dato, y el bit leído cambia. Es el instrumento, no el firmware. Para depurar, baja el reloj del SPI (con el preescalador de SPCR, capítulo 21) a 1 o 2 MHz: 12–24 muestras por bit. Si el error desaparece, el firmware está bien; si el problema solo aparece a 8 MHz, ya es eléctrico (cables largos, flancos lentos) y toca el osciloscopio.
</details>
