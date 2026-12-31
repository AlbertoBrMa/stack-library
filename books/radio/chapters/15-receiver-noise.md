# Sensibilidad y ruido del receptor

Una pregunta práctica decide casi todo en radiofrecuencia: ¿cuál es la señal más débil que el receptor puede entender? A esa cifra se la llama **sensibilidad**, y se da en dBm, es decir, en la potencia que llega a la entrada del receptor. Un enlace con 1 km de distancia puede funcionar o no según que la sensibilidad sea −120 dBm o −137 dBm, y esa diferencia de 17 dB no se nota en el tamaño del módulo, sino en el alcance.

La sensibilidad la pone el ruido. Todo componente con temperatura genera un ruido térmico que se suma a la señal, y el receptor no puede separar una señal que cae por debajo de ese ruido más un margen. Este capítulo explica de dónde sale ese ruido, cómo se calcula el límite de sensibilidad a partir de la figura de ruido y de la relación señal-ruido necesaria, y qué error de bits se obtiene en cada caso. Los números de la tabla de sensibilidad de un chip LoRa sirven de comprobación.

## El ruido térmico

Cualquier resistencia o conductor a una temperatura $T$ tiene electrones que se mueven al azar, y esa agitación produce una tensión de ruido. Su potencia disponible en una banda $B$ es

$$P_n = k T B$$

donde $k = 1{,}380649 \cdot 10^{-23}$ J/K es la constante de Boltzmann (exacta en el SI desde 2019) y $T$ es la temperatura absoluta. El ruido no depende de la resistencia concreta: solo de la temperatura y de la banda. Es el mismo ruido que estudias en *Probabilidad y procesos aleatorios* (capítulo 18) y en *Electrónica analógica* (capítulo 23), con $T = 300$ K.

A 300 K, la densidad de ruido, es decir, la potencia por hercio, es

```python
import math

K = 1.380649e-23  # J/K
T = 300.0         # K
print(round(10 * math.log10(K * T / 1e-3), 2), "dBm/Hz")  # => -173.83 dBm/Hz
```

Esa es la cifra de referencia de toda la radiofrecuencia: unos −174 dBm por hercio. Para una banda de 125 kHz, el ruido sube $10\log_{10}(125 \cdot 10^3) \approx 51$ dB:

```python
ruido = 10 * math.log10(K * T / 1e-3 * 125e3)
print(round(ruido, 2), "dBm")  # => -122.86 dBm
```

Esos −122,9 dBm son el ruido de una resistencia ideal a la entrada, en 125 kHz. Un receptor real hace ruido propio.

## La figura de ruido

Cada etapa del receptor añade ruido. La **figura de ruido** $F$ compara la relación señal-ruido a la entrada con la de la salida: si el receptor no añade nada, $F = 1$ (0 dB); si la duplica en ruido, $F = 2$ (3 dB). En decibelios, $NF = 10\log_{10} F$. El capítulo 2 explica cómo se combinan las etapas con la fórmula de Friis: en una cadena, la primera etapa manda, y por eso el amplificador de bajo ruido (LNA) va justo detrás del filtro de entrada.

Con la figura de ruido, la sensibilidad mínima de un receptor es

$$S_{min} = -174 + 10\log_{10} B + NF + SNR_{min}$$

en dBm, con $B$ en hercios y $SNR_{min}$ la relación señal-ruido mínima para demodular con el error que se quiera. Cada término tiene su sentido:

- $-174$ dBm/Hz es el ruido térmico a 300 K;
- $10\log_{10} B$ es el ensanchamiento del ruido con la banda: el receptor que filtra más estrecho tiene menos ruido;
- $NF$ es lo que añade el propio receptor;
- $SNR_{min}$ es lo que la modulación necesita para funcionar, y aquí entra el diseño: cuanto menos señal se necesite, mejor.

## La relación señal-ruido mínima

La $SNR_{min}$ depende de la modulación y del tipo de codificación. Los chips LoRa son un caso extremo: pueden demodular con la señal por debajo del ruido. El SX1276 de Semtech (Rev. 7, mayo de 2020, tabla 13 de su hoja de datos) lo da por factor de propagación:

| Factor de propagación (SF) | SNR mínima del demodulador |
|---|---|
| 7 | −7,5 dB |
| 9 | −12,5 dB |
| 10 | −15 dB |
| 12 | −20 dB |

Cuanto mayor es el factor, más tiempo se integra cada símbolo y más ruido se promedia: por eso SF12 llega a −20 dB de SNR, pero tarda mucho más en transmitir. El capítulo 23 usa esto para elegir el SF del proyecto de mesa.

Con esos datos, la sensibilidad de un receptor LoRa con 125 kHz de ancho de banda y una figura de ruido de 6 dB (un valor supuesto para este ejemplo, no el de un chip concreto) sale así:

```python
B = 125e3
NF = 6.0  # dB, supuesto
sens_sf12 = -174 + 10 * math.log10(B) + NF + (-20.0)
print(round(sens_sf12, 1), "dBm")  # => -137.0 dBm
```

La hoja de datos del SX1276 da, para la banda 1 (la de 868 MHz) con la ganancia máxima del LNA y LnaBoost activado, un valor típico de −136 dBm para SF12 a 125 kHz (su tabla de sensibilidad, página 20 de la Rev. 7; la cifra es típica, no garantizada). Nuestra estimación de −137,0 dBm queda a 1 dB del valor típico, que es exactamente lo que cabe esperar de una estimación con una figura de ruido supuesta. Para SF7 la misma cuenta da $-174 + 51{,}0 + 6 - 7{,}5 = -124{,}5$ dBm, frente a los −123 dBm típicos de la hoja.

La lección es que la sensibilidad se puede estimar con cuatro números antes de comprar nada. Lo que no se puede estimar así es la de un módulo de 433 MHz con modulación ASK: su $SNR_{min}$ depende de su detección por umbral y del control de ganancia, no de una tabla como la de LoRa. Por eso el libro no da cifras de sensibilidad para el módulo ASK de referencia: depende del módulo, y solo su hoja de datos las tiene.

## Del SNR al error de bits

La sensibilidad se da para un **error de bits** (BER) concreto. Para la modulación binaria BPSK con ruido blanco gaussiano, la BER es $P_b = Q\left(\sqrt{2E_b/N_0}\right)$, donde $E_b/N_0$ es la energía por bit entre la densidad de ruido, y la función $Q(x)$ es la cola de la gaussiana, $Q(x) = \tfrac{1}{2}\operatorname{erfc}(x/\sqrt{2})$. La relación entre $E_b/N_0$ y SNR es $E_b/N_0 = SNR \cdot B / R_b$, con $B$ la banda y $R_b$ la tasa de bits.

La curva cae deprisa: a $E_b/N_0 = 0$ dB la BER es de casi un 8 %; a 9,6 dB baja a una parte entre cien mil. Lo comprobamos con la función exacta:

```python
import math

def q(x):
    return 0.5 * math.erfc(x / math.sqrt(2))

def ber_bpsk(ebn0_db):
    return q(math.sqrt(2 * 10 ** (ebn0_db / 10)))

print(f"{ber_bpsk(0):.2e}")  # => 7.86e-02
print(f"{ber_bpsk(9.6):.1e}")  # => 9.7e-06
```

![Curva de la tasa de error de bits de BPSK en ruido gaussiano, con Eb/N0 de 0 a 12 dB en el eje horizontal y la BER en escala logarítmica de 1 a 10 elevado a menos 6 en el vertical. La curva baja desde unos 8 · 10⁻² a 0 dB hasta 1,25 · 10⁻² a 4 dB, marcado en amarillo, y hasta 10⁻⁵ a unos 9,6 dB, también marcado, y sigue bajando hasta salir por abajo de la gráfica, a partir de unos 10,5 dB.](figures/15-ber.svg "BPSK en AWGN: la BER cae deprisa con Eb/N0; los dos puntos marcan 4 dB y 9,6 dB")

Esa es la forma de la figura 15-ber: cada 3 dB de más en $E_b/N_0$ bajan la BER varias veces. Para un enlace, la pregunta práctica es cuál es el margen: cuántos decibelios hay entre lo que llega y lo que necesita la modulación para la BER que se quiera.

## Qué mide el receptor y qué mides tú

El margen se pierde por muchas vías: pérdidas de cable y de conectores, una antena desadaptada (capítulo 3), una polarización cruzada, un obstáculo, un filtro con demasiadas pérdidas de inserción (capítulo 8). Cada una se suma en el presupuesto del enlace, que el capítulo 24 del libro trabajará con números. Lo que importa aquí es que la sensibilidad es la frontera inferior de ese presupuesto: lo que llega a la entrada tiene que quedar por encima de ella con el margen que pida la aplicación.

Un receptor con un detector de RSSI, como el de LoRa, da una lectura de potencia recibida, pero esa lectura es poco fiable por debajo del ruido, porque el RSSI mide la potencia total del canal, señal más ruido. Para medir la sensibilidad de verdad, hay que bajar la potencia del transmisor (o añadir atenuación calibrada) hasta que la tasa de paquetes perdidos suba. Eso es lo que hará el proyecto del capítulo 16, con un módulo ASK y sin atenuador, y lo que verás en el capítulo 23 con LoRa.

## Resumen

- El ruido térmico es $kTB$; a 300 K son unos −174 dBm por hercio.
- La figura de ruido $NF$ mide lo que añade el receptor; en cascada, manda la primera etapa.
- La sensibilidad es $S_{min} = -174 + 10\log_{10}B + NF + SNR_{min}$ en dBm.
- La $SNR_{min}$ de LoRa va de −7,5 dB (SF7) a −20 dB (SF12), según la tabla de la hoja de datos del SX1276.
- Con 125 kHz, NF de 6 dB y SF12, la estimación da −137,0 dBm, a 1 dB del valor típico de la hoja.
- La BER de BPSK es $Q(\sqrt{2E_b/N_0})$: a 9,6 dB baja a unos 10⁻⁵.
- Un RSSI por debajo del ruido no es fiable; la sensibilidad se mide bajando la potencia y contando errores.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un receptor tiene una figura de ruido de 8 dB y una banda de 10 kHz. ¿Cuál es su sensibilidad si necesita una SNR mínima de 10 dB?</summary>

$S_{min} = -174 + 10\log_{10}(10 \cdot 10^3) + 8 + 10 = -174 + 40 + 8 + 10 = -116$ dBm. Comprueba que el término de la banda es $10\log_{10}(10^4) = 40$ dB, no $10\log_{10} 10 = 10$ dB: los kilohercios cuentan.

</details>

<details class="ej" markdown="1">
<summary>2. Con la misma figura de ruido y banda, ¿cuánto mejora la sensibilidad si bajas la SNR mínima de 10 dB a 0 dB, por ejemplo cambiando de modulación?</summary>

La sensibilidad mejora exactamente en la misma cantidad que baja la SNR mínima: 10 dB. Pasa de −116 a −126 dBm. Esa es la razón por la que las modulaciones con SNR mínima baja, como LoRa con SF alto, dan más alcance: el ruido no cambia, pero el receptor necesita menos señal para acertar. El coste es el tiempo: más integración por símbolo significa menos bits por segundo.

</details>

<details class="ej" markdown="1">
<summary>3. Un receptor en BPSK tiene $E_b/N_0 = 4$ dB y una BER de unos 1,25 · 10⁻². ¿Cuánto más $E_b/N_0$ necesita para bajar la BER a 10⁻⁴?</summary>

Para una BER de $10^{-4}$ hace falta $\sqrt{2E_b/N_0} \approx 3{,}72$, es decir, $E_b/N_0 \approx 6{,}9$ veces (no decibelios), que son unos 8,4 dB. Pasar de 4 dB a 8,4 dB exige unos 4,4 dB más. Compruébalo con la función del capítulo, buscando el valor de $E_b/N_0$ en dB para el que la BER baja de $10^{-4}$.

</details>
