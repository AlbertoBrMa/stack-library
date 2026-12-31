# Proyecto de mesa: sensor inalámbrico a 868 MHz con LoRa

Vas a montar un sensor que mide una temperatura con una NTC y la envía por radio a 868 MHz, con un módulo basado en el SX1276 conectado por SPI a un ATmega328P. Antes de encender nada, calcularás cuánto dura cada mensaje en el aire, cuántos puedes mandar sin pasarte del 1 % de ciclo de trabajo de la subbanda, y qué frecuencia tiene que fijar el chip. Después medirás el tiempo en el aire con un analizador lógico y comprobarás que el número sale. Lo que vas a comparar son **valores calculados**, no medidos: las medidas que aparecen en la sección correspondiente son las esperadas, y tu montaje las confirmará o no.

Repasa el capítulo 20 de este libro (la fórmula de la velocidad de LoRa y el chirp), el 22 (el ciclo de trabajo y las subbandas de 868 MHz), y el 21 de *Electrónica digital y microcontroladores*, que es el bus SPI del ATmega. Para la NTC y el divisor, el capítulo 16 de *Electrónica digital y microcontroladores* (el ADC) y el divisor del capítulo 8 de *Circuitos*. La placa de referencia es la del capítulo 16 de *Diseño de placas*, aunque cualquier placa con ATmega328P sirve.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Los cálculos son de unas pocas líneas de Python, y el objetivo es que los hagas tú antes de medir. Las pistas están plegadas.

    **Seguridad y normativa**: la alimentación es de 3,3 V o de USB, nunca de la red. **Nunca transmitas sin antena**: sin carga, la etapa de salida del SX1276 puede dañarse; conecta la antena antes de alimentar el módulo y comprueba el conector. La potencia de salida es de 14 dBm como mucho (lo que pide el enlace de referencia), y la subbanda de 868 MHz exige un ciclo de trabajo de como mucho el 1 %, es decir, 36 s de emisión por cada hora. Si el programa no lo cumple, lo sabrás por los cálculos de la sección siguiente, no por la normativa de tu vecino.

    **Tensiones**: el SX1276 funciona a 3,3 V. Sus entradas digitales no toleran 5 V; la tabla de valores máximos absolutos (la tabla 3 de su hoja de datos) fija el límite. Alimenta el ATmega a 3,3 V y 8 MHz, o pon adaptadores de nivel en las líneas que van de 5 V a 3,3 V.

## Lo que necesitas

- **Placa**: un ATmega328P con su USB-serie, a 3,3 V y 8 MHz (o a 5 V con adaptadores de nivel en MOSI, SCK, NSS y RESET).
- **Módulo de radio**: un SX1276 de 868 MHz (módulo comercial con su cristal de 32 MHz y su conector de antena), con su antena de 868 MHz de cuarto de onda o de chip, adaptada a 50 Ω.
- **Sensor**: una NTC de 10 kΩ y una resistencia de 10 kΩ en divisor, con 100 nF en la entrada del ADC.
- **Cables**: cinco o seis de SPI y de control (SCK, MOSI, MISO, NSS, RESET y DIO0), en lo posible cortos y con masa común.
- **Instrumentos**: multímetro, osciloscopio o analizador lógico de dos o cuatro canales (uno para DIO0 y otro para NSS), y, si puedes, un analizador de espectros o un receptor de SDR (capítulo 19) para ver la portadora.

## Las medidas esperadas

Todas las cifras de esta sección son **calculadas**: salen de la fórmula de duración de paquete de la hoja de datos del SX1276 (revisión 7, mayo de 2020) y de la velocidad nominal del capítulo 20. Ninguna está medida.

El tiempo en el aire de un paquete es el de los preámbulos más el de la carga útil, con un símbolo de duración `2^SF / BW`. Para un mensaje de 20 bytes, con CRC, cabecera activa y tasa de código 4/5:

```python
import math


def toa(pl, sf, bw=125_000, cr=1, npre=8, crc=1, ih=0):
    de = 1 if 2 ** sf / bw > 0.016 else 0
    ts = 2 ** sf / bw
    npay = 8 + max(math.ceil((8 * pl - 4 * sf + 28 + 16 * crc - 20 * ih)
                             / (4 * (sf - 2 * de))) * (cr + 4), 0)
    return (npre + 4.25) * ts + npay * ts


print(round(toa(20, 7) * 1000, 1))  # => 56.6
print(round(toa(20, 9) * 1000, 1))  # => 185.3
print(round(toa(20, 12) * 1000, 1))  # => 1318.9
```

Con SF 7, el paquete dura 56,6 ms; con SF 12, 1318,9 ms, casi 23 veces más. El ciclo del 1 % limita la cadencia, y ese es el cálculo que importa en un sensor que vive de una pila:

```python
print(round(0.01 * 3600 / toa(20, 12), 1))  # => 27.3
print(round(toa(20, 12) / 0.01, 1))  # => 131.9
print(round(toa(20, 7) / 0.01, 2))  # => 5.66
```

Con SF 12, el 1 % permite unos 27 mensajes por hora, uno cada 131,9 s como mínimo. Con SF 7, el mínimo es cada 5,66 s. Si el sensor envía cada 60 s con SF 12, su ciclo es del 2,2 %, y no cumple.

La frecuencia del chip se fija con el registro `RegFrf`, de 24 bits, que vale `f / FSTEP` con `FSTEP = FXOSC / 2^19` y `FXOSC` de 32 MHz. Para 868,1 MHz, que está en la subbanda de 868 a 868,6 MHz:

```python
fstep = 32e6 / 2 ** 19
frf = round(868.1e6 / fstep)
print(frf)  # => 14222950
print(hex(frf))  # => 0xd90666
```

Por último, el registro de versión `RegVersion` (dirección 0x42) de un SX1276 real devuelve 0x12. Si lo lees y te sale otro valor, el problema está en el cableado o en la alimentación, antes que en el programa.

La tabla resume lo que tienes que ver en el analizador:

| Medida | Valor esperado | Cómo se mide |
|---|---|---|
| Duración de un paquete de 20 bytes, SF 7 | 56,6 ms | Analizador lógico: DIO0 sube al terminar de transmitir, y la transmisión empieza en NSS |
| Duración de un paquete de 20 bytes, SF 12 | 1318,9 ms | Lo mismo, con SF 12 |
| Lectura de `RegVersion` | 0x12 | SPI: lectura de la dirección 0x42 |
| Frecuencia de portadora | 868,1 MHz | Analizador de espectros o SDR, con el valor de `RegFrf` |

Las tolerancias son las de tu reloj y de tus instrumentos. Un analizador lógico con 1 MHz de muestreo aprecia el tiempo con 1 µs. Un cristal de 20 ppm, en 1,3 s, se aparta unos 26 µs: la medida confirma el valor calculado con un error relativo de unas dos milésimas de por ciento, y lo que cambia la duración es el SF o el ancho de banda, no el reloj.

## Etapa 1: el SPI y el chip

Conecta el módulo con los pines de la tabla de conexiones que ves en el texto (SCK, MOSI, MISO, NSS, RESET y DIO0). Un SX1276 se reinicia tirando de RESET a masa unos milisegundos, y después su lectura de `RegVersion` es el primer diagnóstico de todo el proyecto.

Escribe una función que lea un registro por SPI: baja NSS, envía la dirección con el bit de escritura a cero y lee el byte que llega por MISO.

<details class="ej" markdown="1">
<summary>Pista: el bit de lectura y escritura</summary>

En el SX1276, el bit 7 de la primera byte del SPI indica escritura (1) o lectura (0). Para leer la dirección 0x42, la primera byte es 0x42 (bit 7 a cero), y la segunda, la que devuelve el chip, es el valor del registro. Sin el paso de NSS a nivel bajo antes y después, el chip ignora la transacción.

</details>

## Etapa 2: el modo LoRa y la frecuencia

Con `RegVersion` leído, el paso siguiente es poner el chip en modo LoRa (el bit `LongRange` de `RegOpMode`) y escribir `RegFrf` con el valor de la sección anterior. Después, configura el ancho de banda de 125 kHz, el SF, la tasa de código y la potencia en el registro de la salida, la PA, con 14 dBm como mucho.

<details class="ej" markdown="1">
<summary>Pista: el orden de la configuración</summary>

El bit que activa el modo LoRa solo se puede cambiar en modo sueño: si lo intentas en otro modo, el registro no cambia. La frecuencia se escribe en tres registros consecutivos, del byte más significativo al menos significativo, y el chip la toma al pasar a *standby*.

</details>

## Etapa 3: un paquete y su duración

Envía un mensaje de 20 bytes con SF 7. Con el analizador, mide desde la transacción SPI que pone el chip en transmisión hasta que DIO0 sube al terminar (la señal de fin de transmisión): esa es la duración del paquete. Debe salir cerca de 56,6 ms. Si no, o el ancho de banda o el SF no son los que crees, y la avería de más abajo te dice dónde mirar.

Repite con SF 12 y compara con 1318,9 ms. La diferencia de tiempo es la razón de que el SF se elija según la cadencia del sensor y no solo según el alcance.

## Etapa 4: el sensor y la cadencia

Lee la NTC con el ADC del ATmega y convierte la lectura en temperatura con la ecuación de la NTC. Envía un byte de temperatura por paquete. Fija el intervalo entre envíos con el cálculo del ciclo: con SF 12, no menos de 131,9 s; con SF 7, no menos de 5,66 s. Para tu proyecto, un intervalo de 10 minutos con SF 12 deja un ciclo de 0,22 %, que sí cumple.

Mide la corriente con el multímetro en serie con la alimentación del módulo, en reposo y en transmisión. Este valor no lo tengo calculado aquí: sale de la hoja de datos (la corriente de transmisión a 14 dBm está en la tabla de consumo) y de tu medida. Compara con la hoja y anótalo.

## Avería

**Síntoma**: el programa lee `RegVersion` como 0x12, el módulo transmite, pero el analizador mide 2,64 s por paquete de 20 bytes con SF 12 en lugar de 1,32 s.

**Medidas**: con SF 12 y 2,64 s, el paquete dura exactamente el doble que con 1,32 s, y los demás registros están bien. Con SF 7 mides 113 ms en lugar de 56,6 ms.

```python
print(round(toa(20, 12, 62_500) * 1000, 1))  # => 2637.8
```

**Diagnóstico**: el tiempo se duplica al cambiar el ancho de banda de 125 a 62,5 kHz. Un paquete con el mismo SF y la mitad de ancho de banda dura el doble, porque cada símbolo dura el doble. Lo más probable es que el campo de ancho de banda de `RegModemConfig1` tenga otro código del esperado: comprueba en la hoja de datos el código de 125 kHz y el de 62,5 kHz, y escribe el de 125 kHz. El resto de la configuración puede estar bien.

<details class="ej" markdown="1">
<summary>Solución de la avería</summary>

El campo de ancho de banda de `RegModemConfig1` tenía el código de 62,5 kHz, y por eso el símbolo dura `2^12 / 62 500` = 65,5 ms en lugar de 32,8 ms. Con 20 bytes hay 28 símbolos de carga útil y 12,25 de preámbulo, cada uno de 65,5 ms: 2637,8 ms en total, el doble. Corrige el campo, vuelve a medir y comprueba que SF 7 da 56,6 ms.

</details>

## Para ir más allá

- **Ajusta el SF por la distancia.** Mide la intensidad recibida (`RegRssi`) a 1 m, 10 m y 50 m con antenas idénticas. Con la fórmula del capítulo 24, la pérdida crece 20 dB por cada década de distancia en el espacio libre: si no lo ves así en interiores, el capítulo 24 te dirá por qué.
- **LBT.** Antes de transmitir, escucha la portadora (el registro de RSSI en modo recepción) durante un tiempo. Compara el resultado con la norma de la subbanda, que permite el ciclo del 1 % sin LBT.
- **Una cadena completa.** Conecta el sensor a un SDR (capítulo 19), que capte el paquete, y escribe un decodificador en Python. El tono del chirp se ve en el espectrograma.

## Resumen

- El tiempo en el aire de un paquete LoRa lo fijan el SF, el ancho de banda, la tasa de código y la longitud de la carga útil; con 20 bytes va de 56,6 ms (SF 7) a 1318,9 ms (SF 12).
- El ciclo del 1 % se cumple contando el tiempo en el aire por hora, no el número de mensajes: 27 mensajes por hora con SF 12, 636 con SF 7.
- La frecuencia de 868,1 MHz se escribe como 14222950 en `RegFrf` (0xD90666), con FSTEP de 61 Hz.
- `RegVersion` debe leer 0x12: es la primera prueba del SPI.
- Una duración doble de la esperada casi siempre viene del ancho de banda o del SF, y se detecta comparando con la tabla de medidas.

## Ejercicios

1. **Comprensión.** Calcula el tiempo en el aire de un paquete de 20 bytes con SF 10 y 125 kHz, con CRC, cabecera y CR 4/5.

<details class="ej" markdown="1">
<summary>Solución</summary>

El símbolo dura `2^10 / 125 000` = 8,192 ms, y como es menor que 16 ms, `LowDataRateOptimize` está apagado (DE = 0). El preámbulo son 8 + 4,25 = 12,25 símbolos, unos 100,4 ms. La carga útil tiene `8 + ⌈(160 − 40 + 28 + 16) / 40⌉ · 5` = 8 + 25 = 33 símbolos, unos 270,3 ms. El total es 370,7 ms. Con SF 7 el mismo mensaje dura 56,6 ms: cada paso de SF duplica la duración del símbolo.

</details>

2. **Práctico.** ¿Cada cuántos segundos, como mínimo, puede enviar ese mismo mensaje con SF 10 si la subbanda es la del 1 %?

<details class="ej" markdown="1">
<summary>Solución</summary>

Con un ciclo del 1 %, cada transmisión de 370,7 ms necesita 100 veces ese tiempo en silencio: `370,7 / 0,01` = 37 070 ms, es decir, 37,07 s. Con el intervalo de 37,1 s, el ciclo es exactamente el 1 %. Es un intervalo corto para un sensor de temperatura; a 10 minutos, el ciclo sería de 0,06 %.

</details>

3. **Conectado con un caso real.** El mismo sensor de SF 7 se traslada a la subbanda de 868,7 a 869,2 MHz, con un ciclo de 0,1 %. ¿Cuántos mensajes de 20 bytes puede enviar por hora?

<details class="ej" markdown="1">
<summary>Solución</summary>

El presupuesto por hora es 0,001 · 3600 s = 3,6 s. Cada mensaje dura 56,6 ms, así que caben `3,6 / 0,0566` = 63,6, es decir, 63 mensajes completos por hora. El cambio de subbanda reduce a la décima parte el número de mensajes respecto al 1 % (636 con el mismo SF). Si el sensor necesita más de 63 lecturas por hora, tiene que cambiar de subbanda, de SF (con más velocidad, menos alcance) o de estrategia, como agrupar lecturas en un mismo mensaje.

</details>

## Solución

<details class="ej" markdown="1">
<summary>Solución completa del proyecto</summary>

El firmware en C (la secuencia de registros, la lectura de la NTC y el bucle de envío) no va en un bloque comprobable aquí. Sigue las etapas 1 a 4 en orden: lectura de `RegVersion`, modo LoRa y `RegFrf`, configuración de SF, ancho de banda y tasa de código, envío de 20 bytes y lectura de la NTC con el intervalo que da el ciclo del 1 %. El bloque de abajo comprueba las cifras que tu medida tiene que confirmar.

```python
import math


def toa(pl, sf, bw=125_000, cr=1, npre=8, crc=1, ih=0):
    de = 1 if 2 ** sf / bw > 0.016 else 0
    ts = 2 ** sf / bw
    npay = 8 + max(math.ceil((8 * pl - 4 * sf + 28 + 16 * crc - 20 * ih)
                             / (4 * (sf - 2 * de))) * (cr + 4), 0)
    return (npre + 4.25) * ts + npay * ts


def comprobar_proyecto():
    assert round(toa(20, 7) * 1000, 1) == 56.6
    assert round(toa(20, 12) * 1000, 1) == 1318.9
    assert round(0.01 * 3600 / toa(20, 12)) == 27
    assert round(toa(20, 12) / 0.01, 1) == 131.9
    assert round(toa(20, 12, 62_500) * 1000, 1) == 2637.8
    assert round(868.1e6 / (32e6 / 2 ** 19)) == 14222950
    return "todas las medidas esperadas coinciden"


print(comprobar_proyecto())  # => todas las medidas esperadas coinciden
```

</details>

**Detalles que merece la pena mirar.** El tiempo en el aire es un cálculo exacto de la fórmula de la hoja de datos; lo que no es exacto es el reloj de tu placa, y eso es lo que se ve en la medida. La cadencia de 131,9 s con SF 12 es el mínimo legal con un solo sensor; con varios sensores en la misma banda y la misma frecuencia, el límite es compartido, y la norma lo tiene en cuenta con LBT y AFA en las subbandas donde se exige.
