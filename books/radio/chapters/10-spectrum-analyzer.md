# El analizador de espectros

Un osciloscopio te enseña una señal en el tiempo. Pero en radiofrecuencia la pregunta casi siempre es otra: ¿qué frecuencias contiene y con qué nivel? Un transmisor que emite a 433 MHz puede también emitir armónicos y espurios a 866 MHz o a 1299 MHz, y un osciloscopio de 100 MHz no los ve. El **analizador de espectros** responde justamente a esa pregunta: muestra la potencia en función de la frecuencia. Es, en el fondo, un receptor de superheterodino (capítulo 14) que se sintoniza solo, barriendo el rango y dibujando lo que encuentra.

En este capítulo verás cómo funciona por dentro (el oscilador que barre, el filtro de frecuencia intermedia y sus anchuras), qué significan la resolución (RBW) y el filtro de vídeo (VBW), qué detectores tiene y cuál usar, y cómo sale el suelo de ruido a partir de la constante de Boltzmann. Al final, cómo medir una emisión sin engañarte con el propio instrumento.

## Un receptor que barre

El analizador tiene por dentro un mezclador, un oscilador local que se mueve en el tiempo y un filtro de frecuencia intermedia. Cuando el oscilador pasa por una frecuencia, la señal que cae en la FI del filtro sale por el detector y se dibuja en la pantalla en la posición que corresponde a esa frecuencia. Dicho de otro modo, el analizador mide, en cada instante, la potencia de una franja estrecha de frecuencias centrada en el oscilador, y la pantalla registra esa potencia en función del tiempo, que a su vez es la frecuencia.

El mezclador es el del capítulo 7, con sus imágenes y espurios: un analizador de espectros tiene sus propias frecuencias imagen, y los fabricantes las evitan con una primera conversión a una FI alta y un filtro de preselección. Por eso, cuando un pico aparece en la pantalla, lo primero que tienes que sospechar es que sea un espurio del propio analizador (lo ves cambiando la frecuencia del centro o el atenuador de entrada: un espurio interno cambia de sitio).

![Diagrama de bloques de un analizador de espectros de barrido: la entrada pasa por un atenuador y un mezclador, luego por un filtro de frecuencia intermedia de anchura RBW, luego por el detector y la pantalla; un oscilador que barre se conecta al mezclador y a la pantalla a la vez.](figures/10-analyzer-block.svg "El barrido mueve el oscilador y la horizontal de la pantalla a la vez")

## RBW: la anchura que separa dos señales

La **resolución de ancho de banda** (RBW, *resolution bandwidth*) es la anchura del filtro de FI. Decide qué tan cerca pueden estar dos señales y seguir apareciendo como dos picos. Si quieres separar dos tonos a 1 MHz de distancia, el RBW tiene que ser claramente menor que 1 MHz: con un RBW de 3 MHz, se funden en un solo pico ancho.

Hay una consecuencia que a mucha gente le sorprende. El ruido, que es potencia repartida por toda la banda, se mide dentro del RBW. Si bajas el RBW diez veces, el ruido que entra en el filtro baja diez veces, es decir, 10 dB. Una señal senoidal pura, en cambio, mantiene su potencia total aunque cambies el RBW, y por eso sube sobre el suelo de ruido cuando lo estrechas. Para comparar niveles de ruido, siempre tienes que dar el RBW; y para comparar niveles de señales, lo que cuenta es que el RBW sea lo bastante menor que la separación entre ellas.

## El tiempo de barrido

Un filtro estrecho necesita tiempo para responder. Si el barrido es demasiado rápido, el filtro no llega a alcanzar el nivel de la señal antes de que el oscilador se mueva y la pantalla muestra una señal más baja de la real. La regla práctica es que el tiempo de barrido crece con el rango de frecuencias y con el inverso del cuadrado del RBW: si divides el RBW por diez, el barrido tarda cien veces más. Los analizadores modernos calculan el tiempo mínimo y lo fijan solos en el modo automático; si lo cambias tú, observa si el nivel del pico cambia al bajar el barrido. Si cambia, el barrido es demasiado rápido.

## VBW: suavizar la pantalla

La **anchura de vídeo** (VBW) es un filtro paso bajo después del detector. Suaviza la traza de la pantalla, que queda más limpia cuando la señal está en el ruido. Pero no cambia la medida del nivel de ruido ni el de una señal senoidal: es un filtro de visualización. La regla que se usa con frecuencia es fijar la VBW igual o menor que el RBW para ver una traza limpia, y bajarla solo cuando necesitas quitar el ruido visualmente para leer un pico.

## Los detectores

El detector es la función que decide qué número representa cada punto de la traza, porque dentro de un RBW pueden entrar muchas muestras de la señal.

- **Pico** (*peak*): el máximo de la señal dentro de cada franja. Es el más usado para buscar emisiones, porque nunca subestima un pico.
- **Muestra** (*sample*): una sola muestra por franja. Es rápido, pero puede perderse una señal intermitente.
- **RMS**: la potencia media cuadrática dentro de la franja. Es el que te da la potencia real de una señal ancha o de ruido.
- **Promedio** (*average*): promedio de varias barridas. Reduce la variación del ruido en la traza sin cambiar su nivel medio.
- **Cuasi pico** (*quasi-peak*): un detector con constantes de carga y descarga fijadas por la normativa de compatibilidad electromagnética. Lo verás en el capítulo 22, con su norma; aquí solo lo nombro.

Para buscar un pico, pico; para medir el nivel de ruido, RMS o promedio. Usar el detector que no toca es la causa más habitual de que una medida no se parezca a la del compañero.

## El suelo de ruido

Todo receptor, y por tanto todo analizador, tiene un **suelo de ruido**: el nivel más bajo que puede mostrar. Sale de la agitación térmica de los electrones, que da una densidad de potencia de ruido de kT por hercio, con k la constante de Boltzmann y T la temperatura absoluta. A 300 K (unos 27 °C), kT da −173,8 dBm por hercio. La potencia de ruido dentro de un RBW es ese valor más 10 log₁₀ del RBW, y más la figura de ruido del propio instrumento (capítulo 2).

```python
import math

KT_300 = -173.83  # dBm/Hz: 10 log10(k · 300 K / 1 mW)
print(round(KT_300 + 10 * math.log10(1e3), 1))  # => -143.8
print(round(KT_300 + 10 * math.log10(1e5), 1))  # => -123.8
```

Con un RBW de 1 kHz, el suelo de ruido de la pantalla cae hacia −143,8 dBm, y con 100 kHz, hacia −123,8 dBm, antes de sumar la figura de ruido del analizador. Un tono que quieras ver tiene que estar por encima de ese suelo, con su margen. Esto es la razón por la que el capítulo 15 habla de la sensibilidad: la misma cuenta, aplicada a un receptor.

## Medir una emisión

Ahora una medida. Un transmisor de juguete emite un pico a 433 MHz. El analizador lo muestra a −30 dBm. ¿Qué tensión es esa, en un sistema de 50 Ω? La potencia es P = V²/R, así que V = √(P · R). Con P = 1 µW (−30 dBm) y R = 50 Ω, V = 7,07 mV. En **dBµV** (decibelios sobre 1 µV en 50 Ω), eso son 20 · log₁₀(7070) = 77 dBµV.

```python
import math

p_dbm = -30
p_w = 10 ** (p_dbm / 10) / 1000
v = math.sqrt(p_w * 50)
print(round(20 * math.log10(v / 1e-6), 1))  # => 77.0
```

La relación es simple: dBµV = dBm + 107, porque 1 µV en 50 Ω corresponden a −107 dBm. La mayoría de las normas de emisiones se escriben en dBµV o en dBµV/m, así que tendrás que hacer esta conversión a menudo. El propio analizador suele tener una unidad seleccionable; lo que no debes hacer es mezclar las dos sin darte cuenta.

Para medir bien la emisión, sigue tres reglas. Primero, ajusta el RBW a la anchura que pide la norma (o al menos un valor fijo que documentes, porque un pico se mide distinto con un RBW u otro). Segundo, usa el detector de pico para buscar y el que pida la norma para el valor final. Tercero, mide también con el transmisor apagado: el suelo de ruido te dice si tu señal está realmente por encima, o si lo que ves es el propio analizador.

## Qué se mide en la mesa

Con un analizador de espectros (o con un SDR, del capítulo 19, que hace algo parecido en software) y un transmisor de juguete de 433 MHz, mide el nivel del pico con RBW de 100 kHz y de 10 kHz, y observa cuánto cambia el suelo de ruido y cuánto no cambia el pico. Esa es la prueba que mejor fija el concepto: el ruido se mueve con el RBW y la senoidal no. Los valores que obtengas deben estar cerca de los de la cuenta anterior; si no, revisa el atenuador de entrada y el tiempo de barrido antes de dudar de la teoría.

## Resumen

- El analizador de espectros es un receptor que barre en frecuencia: muestra la potencia en función de la frecuencia.
- El RBW es la anchura del filtro de FI: decide la resolución y el suelo de ruido. El ruido baja 10 dB por cada reducción de 10 veces del RBW; una senoidal no.
- El tiempo de barrido crece con el rango y con el inverso del cuadrado del RBW. Si el pico cambia al barrer más lento, el barrido era demasiado rápido.
- La VBW suaviza la traza sin cambiar el nivel medio. El detector decide qué número representa cada punto: pico para buscar, RMS o promedio para el ruido.
- El suelo de ruido es kT por hercio, −173,8 dBm/Hz a 300 K, más 10 log₁₀(RBW) y la figura de ruido del instrumento.
- dBµV = dBm + 107 en 50 Ω. Las normas de emisiones se escriben en dBµV, así que la conversión será frecuente.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. El suelo al cambiar el RBW</summary>

Con un RBW de 3 kHz, ¿cuál es el suelo de ruido, sin contar la figura de ruido del instrumento? ¿Y si pasas a 300 Hz?

Solución: −173,83 + 10·log₁₀(3000) = −173,83 + 34,77 = −139,1 dBm. Con 300 Hz, −173,83 + 24,77 = −149,1 dBm. Bajar el RBW diez veces baja el suelo 10 dB, como dice el texto. Comprobación con Python: `round(-173.83 + 10 * math.log10(3000), 1)` da −139,1.

</details>

<details class="ej" markdown="1">
<summary>2. Pasar de dBm a dBµV</summary>

Un pico aparece a −45 dBm en un sistema de 50 Ω. Calcula su tensión en dBµV y compara con el ejemplo de −30 dBm.

Solución: dBµV = −45 + 107 = 62 dBµV. La diferencia con el ejemplo es de 15 dB, y se mantiene al pasar de potencia a tensión: el pico de −30 dBm son 77 dBµV, y el de −45 dBm, 62 dBµV. Comprobación con Python: `round(20 * math.log10(math.sqrt(10 ** (-45/10) / 1000 * 50) / 1e-6), 1)` da 62,0.

</details>

<details class="ej" markdown="1">
<summary>3. Un espurio que cambia de sitio</summary>

Al cambiar el centro del barrido de 433 MHz a 500 MHz, un pico que estaba en la pantalla a 866 MHz aparece ahora a 932 MHz. ¿Es una emisión del transmisor o un espurio del analizador? Razona.

Solución: un espurio interno del analizador se mueve con la frecuencia del oscilador local, de modo que su posición en la pantalla depende del centro. Una emisión real del transmisor es fija en frecuencia: estaría a 866 MHz tanto con el centro en 433 como en 500 MHz. Como el pico sí cambia de sitio con el centro de la pantalla, es muy probable que sea un espurio del instrumento. Prueba a cambiar el atenuador de entrada: un espurio interno cambia de nivel con él, y una emisión real no.

</details>
