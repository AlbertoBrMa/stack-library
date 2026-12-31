# Protocolos de corta distancia: BLE, Wi-Fi, 802.15.4 y LoRa

Hasta aquí has visto el enlace por partes: la portadora, la modulación, el receptor. Un protocolo inalámbrico es la respuesta a una pregunta de ingeniería que siempre tiene la misma forma: cuánto alcance, cuánta velocidad y cuánta energía, con qué espectro y con cuánto coste de chip. Cuatro protocolos que vas a encontrar en casi cualquier producto (el auricular, el router, el sensor de la finca, el medidor del contador) dan respuestas muy distintas a esa pregunta, y entender por qué te ayuda a elegir y a diagnosticar un problema real.

Repasa el presupuesto de enlace del capítulo 2 de este libro (la potencia en dBm y el margen) y la modulación digital del capítulo 13, que es lo que cada protocolo hace con los bits. Para las redes por encima de la capa física, el libro *Redes* lo explica en sus capítulos 1 y 2 (Ethernet y Wi-Fi).

![Cuatro cajas en cuadrícula, una por protocolo. Arriba a la izquierda, BLE: 2,4 GHz, 40 canales de 2 MHz, de 1 a 2 Mb/s y decenas de metros. Arriba a la derecha, Wi-Fi: 2,4 y 5 GHz con canales de 20 MHz, megabits por segundo y decenas de metros. Abajo a la izquierda, IEEE 802.15.4, usado por Thread y Zigbee: 2,4 GHz, 16 canales de 5 MHz, 250 kb/s y malla de nodos. Abajo a la derecha, LoRa: 868 MHz en Europa, de 0,3 a 11 kb/s y kilómetros de alcance.](figures/20-protocol-map.svg "Cuatro protocolos de corta distancia, con su banda, su velocidad y su alcance típico")

## El compromiso que hay detrás

Un receptor solo entiende un mensaje si la potencia que llega supera su sensibilidad con un margen (capítulo 15). Como la pérdida de propagación crece con la distancia, hay tres formas de ganar alcance: subir la potencia (lo limita la normativa, capítulo 22), bajar la velocidad (más energía por bit, más robustez frente al ruido, capítulo 15) o usar una red de nodos que se pasan el mensaje (sumas alcance sin subir la potencia de cada uno). Cada protocolo elige una mezcla distinta.

- **BLE** prefiere la energía: pocos bytes, poca velocidad y ciclos de sueño muy cortos.
- **Wi-Fi** prefiere la velocidad: anchos de banda grandes y mucha potencia consumida.
- **802.15.4** prefiere la malla: muchos nodos modestos que se reenvían los datos.
- **LoRa** prefiere el alcance: la velocidad más baja de las cuatro, a cambio de sensibilidades muy altas.

## BLE: anunciarse y saltar de canal

Bluetooth de baja energía divide los 2,4 GHz en 40 canales de 2 MHz, desde 2402 MHz. Tres de ellos (el 37, el 38 y el 39, en 2402, 2426 y 2480 MHz) son de **anuncio**: el dispositivo emite pequeños paquetes para que otro lo descubra, sin conexión previa. Los otros 37 son de **datos**: una vez conectados, el maestro y el esclavo cambian de canal según una secuencia pactada y evitan los canales donde hay interferencias (el salto adaptativo). Eso explica por qué una conexión BLE sobrevive a un Wi-Fi cercano: cambia de canal cuando el de turno está ocupado.

La capa física tiene dos velocidades: el **LE 1M**, obligatorio, a 1 millón de símbolos por segundo, y el **LE 2M**, añadido en la versión 5.0, que transmite al doble de velocidad y usa la mitad del tiempo en el aire. Con el LE 2M, el mismo mensaje consume la mitad de energía en emisión, aunque el receptor necesite un margen algo mayor.

```python
ble_anuncio = {37: 2402, 38: 2426, 39: 2480}
print(ble_anuncio[38])  # => 2426
```

## Wi-Fi: el ancho de banda manda

La norma IEEE 802.11 usa canales de 20 MHz en la banda de 2,4 GHz. El canal 1 está centrado en 2412 MHz y los siguientes, cada 5 MHz, así que los canales se solapan: solo tres de ellos (el 1, el 6 y el 11) no se pisan entre sí en la práctica, y por eso son los que usa casi todo el mundo. Una red de 20 MHz da varios megabits por segundo, pero su potencia de transmisión, su consumo y su protocolo de asociación la hacen mala para un sensor que vive con una pila.

```python
def canal_wifi(k):
    return 2407 + 5 * k
print(canal_wifi(1), canal_wifi(6), canal_wifi(11))  # => 2412 2437 2462
```

Los canales de 40 MHz, que admite el 802.11n, en 2,4 GHz ocupan dos canales a la vez y se usan poco por esa razón: el espectro está lleno.

## IEEE 802.15.4: nodos que se reenvían

El estándar IEEE 802.15.4 define solo la capa física y el acceso al medio de una radio de bajo consumo. Thread y Zigbee le añaden la red por encima: una malla en la que cada nodo que tiene alimentación puede reenviar los mensajes de otro. En 2,4 GHz hay 16 canales, numerados del 11 al 26, separados 5 MHz; la frecuencia del canal `k` es `2405 + 5 · (k − 11)` MHz. La modulación es O-QPSK a 250 kb/s. En 868 y 915 MHz, con velocidades menores, hay otros canales (del 0 al 10).

```python
def canal_802154(k):
    return 2405 + 5 * (k - 11)
print(canal_802154(11), canal_802154(26))  # => 2405 2480
```

La malla compensa la poca potencia: si un nodo no alcanza al concentrador, lo alcanza el vecino. El coste es la latencia (cada salto espera su turno) y el tráfico extra de mantener la malla.

## LoRa: un chirp en lugar de un tono

LoRa es una capa física, no una red. Modula cada símbolo con un **chirp**: una frecuencia que barre el ancho de banda (125, 250 o 500 kHz) en un tiempo que depende del factor de dispersión `SF`, de 7 a 12. Un valor alto de SF da más tiempo a cada símbolo, más energía por bit y más sensibilidad, pero tarda mucho más en transmitir. Los chirps de distinto SF son casi ortogonales entre sí, y eso permite que varios enlaces compartan el canal sin destruirse.

La velocidad nominal de LoRa, según la nota de aplicación AN1200.22 de Semtech (revisión 2, de 2015), es:

$$R_b = SF \cdot \frac{4}{4 + CR} \cdot \frac{BW}{2^{SF}}$$

con `CR` de 1 a 4 (la tasa de código 4/5 a 4/8) y `BW` en hercios. La duración de un símbolo es `2^SF / BW`, y la velocidad de chip, igual a `BW`.

```python
def tasa_lora(sf, bw=125_000, cr=1):
    return sf * 4 / (4 + cr) * bw / 2**sf
print(round(tasa_lora(7)))  # => 5469
print(round(tasa_lora(12), 1))  # => 293.0
```

Con SF 7, un bit sale en unos 0,2 ms y el enlace llega a 5,5 kb/s; con SF 12, la velocidad cae a 293 b/s, cincuenta veces menos. Esa es la compensación: cada paso de SF a SF+1 gana entre 1 y 3 dB de sensibilidad (capítulo 15), según la tabla de la hoja de datos, a costa de duplicar la duración de cada símbolo y, con ella, el tiempo en el aire. La sensibilidad concreta del chip la fija su hoja de datos: en el SX1276, la tabla de sensibilidad del modo LoRa da −125 dBm con SF 7 y −137 dBm con SF 12, a 125 kHz de ancho de banda (revisión 7 de la hoja de datos, mayo de 2020).

LoRa suele ir acompañado de **LoRaWAN**, la capa de red que define la LoRa Alliance: direcciones, cifrado, clases de recepción y el modo de anunciarse a una pasarela. El capítulo 23 monta un enlace LoRa sin LoRaWAN, a nivel de chip.

## Cómo elegir

| Necesidad | Protocolo habitual | Por qué |
|---|---|---|
| Auriculares, pulsómetro, mando | BLE | Consumo mínimo y chips de muy bajo coste |
| Vídeo, descargas, red de casa | Wi-Fi | Megabits por segundo, con infraestructura que ya existe |
| Domótica con muchos sensores en interiores | 802.15.4 (Thread) | Malla que se autorreparan y ahorra energía en cada nodo |
| Sensores repartidos por una finca o una ciudad | LoRa (LoRaWAN) | Kilómetros con pocos bytes y una pila durante años |

La regla práctica es que no hay un protocolo mejor: cada uno mueve el punto de trabajo en el compromiso, y el mismo sensor puede usar BLE para configurarse en la mano y LoRa para transmitir en el campo.

## Resumen

- Un protocolo es una elección de alcance, velocidad y consumo dentro de la normativa del espectro.
- BLE divide 2,4 GHz en 40 canales de 2 MHz; tres son de anuncio y el resto de datos, con salto de canal. Su LE 2M duplica la velocidad.
- Wi-Fi usa canales de 20 MHz, que se solapan en 2,4 GHz: 1, 6 y 11 son los que no se pisan.
- 802.15.4 tiene 16 canales de 5 MHz en 2,4 GHz (del 11 al 26) y 250 kb/s; Thread y Zigbee le añaden la malla.
- LoRa usa chirps con SF de 7 a 12: su velocidad nominal se calcula con `R_b = SF · 4/(4+CR) · BW/2^SF`, y cada paso de SF da más sensibilidad y menos velocidad.
- La sensibilidad de un chip la fija su hoja de datos, no la teoría: en el SX1276 es −137 dBm con SF 12 a 125 kHz.

## Ejercicios

1. **Comprensión.** Un sensor usa un canal de 802.15.4 con `k = 15`. ¿A qué frecuencia está? ¿Y un canal de Wi-Fi 6 cuyo centro está a 2437 MHz, ocupa el mismo espacio que el canal 15?

<details class="ej" markdown="1">
<summary>Solución</summary>

El canal 15 de 802.15.4 está en `2405 + 5 · (15 − 11)` = 2425 MHz, y ocupa unos 2 MHz, de 2424 a 2426 MHz. El canal de Wi-Fi centrado en 2437 MHz ocupa 20 MHz, de 2427 a 2447 MHz. No se solapan: queda 1 MHz libre entre ambos. Pero tampoco hay mucho margen: el canal 6 de Wi-Fi está pegado al 15 de 802.15.4, y un router con ese canal y mucha potencia puede hacer que el sensor pierda paquetes. Por eso, en una casa con Wi-Fi en el canal 6, los dispositivos 802.15.4 suelen ir en los canales altos (el 25 o el 26), lejos de él.

</details>

2. **Práctico.** Quieres una velocidad de al menos 1 kb/s en LoRa con CR 4/5 y BW 125 kHz. ¿Cuál es el SF más alto que la cumple? Calcula la velocidad de SF 9 y de SF 10.

<details class="ej" markdown="1">
<summary>Solución</summary>

La velocidad nominal con SF 9 es `9 · 0,8 · 125 000 / 512` = 1758 b/s, que cumple. Con SF 10 es `10 · 0,8 · 125 000 / 1024` = 976,6 b/s, por debajo de 1 kb/s. El SF más alto que cumple es el 9. Lo que ganas con SF 10 (3 dB más de sensibilidad) no compensa el hecho de que no llegue a 1 kb/s para este caso; si el requisito fuera de velocidad y no de alcance, la respuesta cambia.

</details>

3. **Conectado con un caso real.** Un fabricante dice que su módulo LoRa «llega a 5 km». ¿Qué datos pedirías para comprobarlo? Describe el presupuesto que harías con ellos.

<details class="ej" markdown="1">
<summary>Solución</summary>

Pedirías el SF y el ancho de banda con los que se midió (de ellos sale la sensibilidad, y el alcance cambia mucho con el SF), la potencia de salida y la ganancia de las antenas, la altura de las antenas y el tipo de terreno, y la sensibilidad de la hoja de datos con esos parámetros. Con el presupuesto del capítulo 2 sumas potencia, ganancias y restas la pérdida en el espacio libre a la distancia dada; el margen que sobra debe cubrir la pérdida adicional de obstáculos, que en ciudad es enorme. Un 5 km en campo libre con antenas altas no dice nada de un 5 km con edificios por medio. El capítulo 24 hace ese presupuesto paso a paso.

</details>

## Referencias

- Bluetooth Core Specification, versión 5.0 (anuncios, canales de 2 MHz y LE 2M): fuente primaria; la comprobación de esta tanda se hizo con la presentación oficial «Bluetooth 5» de Bluetooth SIG (2019) y documentación de fabricantes de chips.
- IEEE 802.15.4 y 802.11: la comprobación de los canales se hizo con borradores de la norma de 802.15.4 y con documentación de fabricantes; no se consultó el texto oficial de 802.11, así que los canales de Wi-Fi se dan como usos habituales.
- Semtech, AN1200.22, *LoRa Modulation Basics*, revisión 2 (mayo de 2015): fórmulas de la velocidad.
- Semtech, SX1276/77/78/79, hoja de datos, revisión 7 (mayo de 2020): sensibilidad y tiempo en el aire.
