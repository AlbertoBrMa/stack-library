# Proyecto de mesa: enlace ASK a 433 MHz con módulos de baja potencia

Vas a montar un enlace de radio de juguete: un ATmega328P emite una trama de bits por un módulo transmisor de 433,92 MHz; otro ATmega, con un módulo receptor, la recibe, comprueba su suma de control y la muestra por la UART. Es el enlace más sencillo que se puede hacer con un microcontrolador y, por eso, el que mejor enseña lo que hay detrás: la modulación OOK del capítulo 13, el superheterodino del capítulo 14, el ruido y la sensibilidad del capítulo 15 y la temporización de bits que se hace con el reloj del chip.

Repasa la modulación ASK y el espectro del capítulo 13, el superheterodino y la frecuencia imagen del capítulo 14, y del capítulo 15 la idea de que el receptor solo ve lo que queda por encima del ruido. Del lado del chip, el temporizador, la interrupción de un cambio de pin y la UART de *Electrónica digital y microcontroladores* (capítulos 12, 14 y 20).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el código del firmware son unas cien líneas de C, y lo que aprendes está en predecir cada medida antes de tomarla. Las pistas están plegadas; ábrelas solo si te atascas. Seguridad: los módulos son de 5 V, alimentados por el USB del ATmega; no conectes nada a la red y no alteres el módulo transmisor (ni le añadas amplificador ni una antena más larga de la prevista). La potencia de un módulo de este tipo está pensada para usarse sin licencia en la banda, así que no lo uses para nada que emita sin parar.

## Lo que necesitas

- **Dos placas ATmega328P** a 16 MHz, con su USB-serie (la placa de *Electrónica digital y microcontroladores* sirve tal cual).
- **Un módulo transmisor ASK de 433,92 MHz** (de tipo STX882 o equivalente) y **un módulo receptor** de tipo superheterodino (SRX882 o equivalente). Mira la hoja de datos de los dos: la tasa de datos máxima, la tensión y la potencia de salida son las cifras que mandan, y el libro no da ninguna de ellas.
- **Dos hilos de antena** de 17,3 cm, rectos, soldados o sujetos al pin de antena del módulo. Son un cuarto de onda a 433,92 MHz (el cálculo está en las medidas esperadas).
- **Condensadores de 100 nF** cerca de cada módulo, entre 5 V y masa, y cables cortos.
- **Un analizador lógico o un osciloscopio** con dos canales, para ver la línea DATA del receptor y la temporización de los bits. Un multímetro no basta para ver la trama.
- **Un LED con su resistencia** en PB5 (el LED de la placa sirve) para indicar que una trama es correcta.

!!! nota "Normativa"
    La banda 433,05–434,79 MHz está en el cuadro de la norma europea EN 300 220-2 (versión 3.1.1, de 2017), en la fila de 10 mW e.r.p. con un ciclo de trabajo del 10 %. He comprobado esa fila en el documento de ETSI. **No he comprobado la transposición española** (el cuadro nacional de atribución y la orden que lo desarrolla): antes de usar el enlace fuera de la mesa, consúltalo. Con una trama de 24 ms por segundo estás muy por debajo del 10 %, como verás en las medidas.

## Las medidas esperadas

Todas las cifras de esta sección son cálculos, no medidas. Primero, la antena: un cuarto de onda a 433,92 MHz.

```python
C = 299_792_458  # m/s
F = 433.92e6     # Hz
print(round(C / F / 4 * 100, 1), "cm")  # => 17.3 cm
```

El enlace usa una trama de 2 bytes de carga útil, con preámbulo, sincronismo, longitud y control de suma. A 2 kbit/s, la duración de la trama es:

```python
BITS_TRAMA = 8 + 8 + 8 + 8 * 2 + 8  # preámbulo, sincronismo, longitud, carga, CRC
DURACION_MS = BITS_TRAMA / 2000 * 1000
print(BITS_TRAMA, DURACION_MS, "ms")  # => 48 24.0 ms
```

Si mandas una trama por segundo, el ciclo de trabajo es $24 / 1000 = 2{,}4\,\%$, muy por debajo del 10 % de la banda. Las pérdidas de espacio libre (la fórmula de *Electromagnetismo y ondas*, capítulo 27, que da lo que atenúa el aire entre dos antenas) son:

```python
import math

def fspl_db(d_m, f_mhz):
    return 32.44 + 20 * math.log10(d_m / 1000) + 20 * math.log10(f_mhz)

print(round(fspl_db(10, 433.92), 1), "dB a 10 m")  # => 45.2 dB a 10 m
```

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Longitud de cada antena de hilo | 17,3 cm | ±0,5 cm |
| Duración de un bit a 2 kbit/s | 500 µs | ±1 % (reloj del ATmega) |
| Duración de la trama de 2 bytes | 24,0 ms | ±1 % |
| Ciclo de trabajo con una trama por segundo | 2,4 % | menos del 10 % |
| Pérdida de espacio libre a 1 m y a 10 m | 25,2 dB y 45,2 dB | solo referencia |
| Tramas correctas, a 1 m, con las antenas montadas | las 100 primeras | ninguna errónea |
| Alcance con paredes | lo marcas tú | — |

El alcance no está en la tabla a propósito: depende de la sensibilidad del módulo, que su hoja de datos da o no da, y de la antena y el entorno. Es la medida que hay que hacer y no predecir.

## Etapa 1: el emisor y la antena

![Diagrama de conexiones del enlace de juguete. En el centro, un ATmega328P con tres conexiones: PD4 como salida de datos hacia el emisor, PD2 (INT0) como entrada de datos desde el receptor, y PB5 hacia un LED de prueba con su resistencia. Arriba a la izquierda, el emisor de 433,92 MHz, con alimentación de 5 V, masa, DATA y una antena de hilo de 17,3 cm; arriba a la derecha, el receptor, igual, con su DATA hacia el ATmega. Una leyenda indica que la trama viaja por el aire y que los módulos solo ven niveles 1 y 0 en la línea DATA.](figures/16-ask-wiring.svg "Las conexiones del enlace: el ATmega genera la trama y, en el otro extremo, lee los niveles del receptor")

Conecta el transmisor a 5 V y masa, con su condensador de 100 nF y su antena de 17,3 cm vertical. Por el pin DATA mete una señal de 1 kHz (un pin del ATmega que alterne cada 500 µs) y mide la salida de RF con el receptor de la otra placa, o con el analizador sobre la línea DATA del receptor. Lo que esperas: la línea DATA del receptor sigue a la del emisor con un retraso de unos pocos microsegundos.

<details class="ej" markdown="1">
<summary>Pista 1</summary>

Si no ves nada, mira primero la antena: un hilo de 17 cm a 433,92 MHz es el dato más importante del enlace, y un hilo de 10 cm o de 25 cm ya reduce mucho la señal. Después comprueba que el módulo tiene la tensión que pide su hoja de datos y que el pin DATA es de entrada al transmisor, no de salida.

</details>

## Etapa 2: la trama

El emisor manda la trama bit a bit, con un temporizador a 2 kHz que cambia el pin DATA en cada tic. La trama es: 0xAA (preámbulo 10101010), 0x2D (sincronismo), longitud (1 byte), carga útil (2 bytes) y CRC-8 con polinomio 0x07 sobre la longitud y la carga. Con el analizador, cuenta los bits de una trama: deben ser 48, y la trama debe durar 24 ms.

<details class="ej" markdown="1">
<summary>Pista 2</summary>

No envíes la trama con un bucle que espere con `_delay_us`: la interrupción del temporizador hace que el tiempo de cada bit sea exacto, y un bucle de espera no lo es si el resto del programa hace algo a la vez. Usa el temporizador en modo CTC para que dispare 2000 veces por segundo, y una variable que avance por el buffer de la trama en cada disparo.

</details>

## Etapa 3: la recepción

El receptor da una línea DATA con niveles 1 y 0. El ATmega la lee por PD2 (INT0), con interrupción en cualquier flanco: en cada flanco guarda el tiempo del temporizador. Con los tiempos entre flancos reconstruyes los bits: un intervalo de 500 µs es un bit, uno de 1 ms son dos bits iguales. Para tener margen, muestrea la línea en el centro de cada bit, o mejor 8 veces por bit y decide por mayoría.

<details class="ej" markdown="1">
<summary>Pista 3</summary>

Con un bit de 500 µs, el muestreo en el centro está a 250 µs del flanco, así que el error de reloj entre emisor y receptor de unas decenas de ppm no lo afecta. Lo que sí lo afecta es el ruido: un pulso espurio de 20 µs en un receptor ASK es un bit falso que la mayoría debe filtrar, por eso se descartan los pulsos de menos de 100 µs.

</details>

## Etapa 4: sincronismo y suma de control

Cuando el receptor ve el preámbulo seguido del sincronismo 0x2D, empieza a guardar bits. Al terminar la longitud y la carga, calcula el CRC-8 y compara con el recibido: si coincide, la trama es válida y el LED de PB5 parpadea una vez; si no, ignora la trama y cuenta el error. Imprime por la UART el contador de tramas válidas y erróneas.

<details class="ej" markdown="1">
<summary>Pista 4</summary>

El CRC-8 con polinomio 0x07 y valor inicial 0 da, para la longitud 2 y la carga 0x01 0x02 (los datos son 0x02 0x01 0x02), un valor concreto que puedes comprobar con el bloque de la solución antes de programar el receptor. Si tu CRC no coincide con ese, el error está en el algoritmo, no en el enlace.

</details>

## Etapa 5: la distancia

Coloca el emisor en una mesa y aleja el receptor en tramos de un metro, midiendo con una cinta. En cada posición manda 100 tramas y cuenta cuántas llegan bien. Anota la distancia en la que las tramas empiezan a fallar y la proporción de fallos. Repite con el receptor detrás de una pared.

<details class="ej" markdown="1">
<summary>Pista 5</summary>

Mueve el receptor de uno en uno los metros, pero también prueba a girar el hilo de la antena una vez, en vertical y horizontal. Un hilo en el eje equivocado puede costar varios decibelios, y la diferencia es mayor que la que da alejarte un metro.

</details>

## Avería

Montas el receptor, el emisor está apagado, y la línea DATA del receptor no para de dar 1: el microcontrolador ve una trama de ruido en cada ciclo y no encuentra el preámbulo. Con el emisor encendido, las tramas no llegan. ¿Qué compruebas, en qué orden?

<details class="ej" markdown="1">
<summary>Solución de la avería</summary>

La causa más probable es el ruido del propio receptor: un superheterodino de bajo coste sube su ganancia cuando no hay señal (capítulo 13), y amplifica el ruido de fondo hasta que la línea DATA se ve como un 1 casi permanente. Antes de culpar al firmware, mira: que el receptor tenga 5 V limpios, con su condensador de 100 nF pegado al módulo, y que no esté cerca del regulador de un cargador o de un portátil con fuente conmutada, que ensucian la banda. Después, que la antena sea de 17,3 cm y vertical. Si la línea sigue alta con todo esto, el módulo tiene la ganancia de ruido alta: el firmware tiene que descartar pulsos de menos de 100 µs y, si aun así no hay trama, no hacer caso a la línea hasta que llegue el preámbulo completo.

</details>

## Para ir más allá

- Añade una trama de confirmación: el receptor responde por un segundo módulo emisor, y el emisor reintenta si no la recibe. Mide cuánto baja el número de tramas perdidas.
- Cambia la codificación a Manchester (cada bit es un flanco): la línea queda equilibrada y el receptor puede detectar pulsos largos sin contar bits. Compara la duración de la trama con el ciclo de trabajo.
- Mide la sensibilidad de verdad: pon un atenuador calibrado (o aleja el emisor) y busca la potencia mínima con la que el 95 % de las tramas llega bien.

## Solución

<details class="ej" markdown="1">
<summary>Solución: cálculos y comprobaciones</summary>

Las cifras de la tabla salen de estos cálculos. El CRC de la pista 4 se calcula así:

```python
def crc8(datos, poli=0x07):
    crc = 0
    for byte in datos:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ poli) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc

print(hex(crc8(bytes([0x02, 0x01, 0x02]))))  # => 0xcd
```

Los puntos que merece la pena mirar:

- La trama dura 24 ms porque la mandas a 2 kbit/s; si el módulo no llega a esa velocidad, baja a 1 kbit/s y la trama dura 48 ms. El ciclo de trabajo se duplica, pero sigue por debajo del 10 %.
- La distancia la fija el módulo, no la pérdida de espacio libre: la de 45,2 dB a 10 m es el mismo valor en cualquier módulo; lo que cambia de uno a otro es cuánta de esa pérdida puede soportar el receptor.
- Un enlace ASK es un enlace de presencia de energía: el ruido se parece a la señal, y por eso el mejor remedio es la antena y la alimentación limpia, antes que el software.

</details>
