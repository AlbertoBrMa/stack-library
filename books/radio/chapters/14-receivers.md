# Receptores

La antena no sabe qué quieres escuchar. Capta a la vez la emisora que te interesa, la de al lado, el móvil de la calle, el microondas de la cocina y el ruido térmico de todo lo que la rodea. El receptor tiene que separar una sola señal de ese conjunto, bajarla a una frecuencia en la que se pueda procesar y, por último, extraer los datos. Todo el diseño de un receptor sale de esas tres tareas: **seleccionar**, **convertir** y **demodular**.

Este capítulo compara las dos arquitecturas que casi todo el mundo usa. El **superheterodino** convierte la señal a una **frecuencia intermedia** (FI) fija, donde los filtros son estrechos y baratos; la **conversión directa** la baja a cero hercios y la trata como dos señales, I y Q. Con la segunda sale la idea que más se repite en el resto del libro: una señal real no tiene signo de frecuencia, pero dos señales en cuadratura sí.

## El problema de la frecuencia imagen

Para sintonizar una frecuencia $f_{RF}$ se mezcla la señal con un oscilador local (OL) de frecuencia $f_{OL}$. Un mezclador multiplica las dos señales y produce sumas y diferencias de frecuencias. El receptor se queda con la diferencia:

$$f_{FI} = |f_{RF} - f_{OL}|$$

Hay dos frecuencias de entrada que dan el mismo resultado: una por debajo del oscilador y otra por encima, a la misma distancia. La primera es la que quieres. La segunda es la **frecuencia imagen**. Si el oscilador está por encima de la señal ($f_{OL} = f_{RF} + f_{FI}$), la imagen está en $f_{OL} + f_{FI}$.

```python
RF = 433.92  # MHz, la señal deseada
IF = 10.7    # MHz, frecuencia intermedia de ejemplo
LO = RF + IF
IMAGE = LO + IF
print(round(LO, 2), round(IMAGE, 2))  # => 444.62 455.32
```

La figura 14-image muestra el espectro en la entrada. La señal y su imagen están a un lado y otro del oscilador, separadas dos veces la frecuencia intermedia. Si la imagen entra en el mezclador con la misma potencia que la señal, el receptor la convierte a la misma FI y no hay forma de separarlas después. Por eso el filtro de radiofrecuencia, el primero de la cadena, tiene que dejar pasar la banda que te interesa y atenuar la imagen, y por eso conviene elegir una FI alta: cuanto más lejos esté la imagen, más fácil es filtrarla.

![Espectro de la entrada de un superheterodino entre 425 y 465 MHz. Una raya azul marca la señal deseada en 433,92 MHz. Una raya amarilla, de casi la misma altura, marca la frecuencia imagen en 455,32 MHz. Una línea discontinua en 444,62 MHz marca el oscilador local, justo a mitad de camino entre las dos.](figures/14-image.svg "Señal e imagen a cada lado del oscilador local: ambas dan la misma frecuencia intermedia")

## El superheterodino

La cadena de un superheterodino es la que muestra la figura 14-receivers, arriba. La antena entrega la señal a un **filtro de RF** que deja pasar la banda y atenúa lo lejano. Un amplificador de bajo ruido (LNA, capítulo 15) la sube de nivel. El **mezclador** la convierte a la FI, donde un **filtro de FI** muy estrecho elige el canal: como la frecuencia es siempre la misma, el filtro puede ser un resonador de cuarzo o cerámica con un ancho de unos pocos kilohercios, algo que sería muy caro si hubiera que sintonizarlo en toda la banda. Por último, el **detector** saca los datos.

La ventaja es esa: sintonizar cambia el oscilador local, no los filtros de la frecuencia de trabajo. El coste es la imagen, que obliga a un filtro de RF y a una FI elegida con cuidado. Muchos receptores tienen dos conversiones, la primera a una FI alta (para alejar la imagen) y la segunda a una FI baja (para filtrar bien el canal). Los receptores de los módulos de 433 MHz baratos suelen ser de una sola conversión. No he comprobado la frecuencia intermedia de ningún módulo concreto, así que no la doy como cifra.

## La conversión directa

La alternativa es bajar la señal directamente a banda base, es decir, mezclarla con un oscilador igual a su frecuencia (figura 14-receivers, abajo). No hay FI ni imagen, porque la imagen de una señal centrada en cero hercios cae sobre sí misma. Así se ahorran los filtros caros de FI y la cadena es más pequeña, lo que explica que casi todos los teléfonos y los módulos de Wi-Fi la usen.

El problema aparece en el detalle. Con un solo mezclador, no se distingue si la señal está por encima o por debajo del oscilador: una señal a $+f$ y otra a $-f$ dan la misma salida real. Por eso la conversión directa usa **dos** mezcladores con osciladores desfasados 90°, uno en fase (I) y otro en cuadratura (Q). Las dos salidas juntas forman una señal compleja, $I + jQ$, y el signo de la frecuencia sí se conserva. Además, cualquier desequilibrio entre los dos canales deja una imagen residual, y la corriente continua del mezclador ensucia la banda cerca de cero. Son los problemas típicos de este diseño, y el capítulo 19 los verá con datos reales de un receptor SDR.

## Ver el signo de la frecuencia

El siguiente ejemplo lo comprueba con números. Primero, una señal real: un coseno a 3 ciclos por cada 16 muestras tiene el mismo espectro en $+3$ y en $-3$. Después, una señal compleja: una exponencial de frecuencia $+3$ tiene un único pico, en la posición 3, y la de $-3$ tiene el suyo en la posición 13 (que es $16-3$).

```python
import cmath
import math

N = 16

def dft(x):
    return [abs(sum(x[n] * cmath.exp(-2j * math.pi * k * n / N) for n in range(N))) for k in range(N)]

real = [math.cos(2 * math.pi * 3 * n / N) for n in range(N)]
espectro = dft(real)
print(round(espectro[3], 1), round(espectro[13], 1))  # => 8.0 8.0

compleja = [cmath.exp(2j * math.pi * (-3) * n / N) for n in range(N)]
pico = max(range(N), key=lambda k: dft(compleja)[k])
print(pico)  # => 13
```

Con la señal real no hay forma de saber si la frecuencia es $+3$ o $-3$: los dos picos son iguales. Con la compleja, el pico dice el signo. Esa es la razón de la señal IQ.

## Muestras IQ sintéticas

Para ver cómo sale una señal IQ de un receptor real hace falta una captura, que llega en el capítulo 19 con un RTL-SDR. Mientras tanto, generamos muestras sintéticas: una señal que queda 1 kHz por encima del centro, muestreada a 8 kHz, con un poco de ruido gaussiano de semilla fija. Así cualquiera obtiene los mismos números.

```python
import cmath
import math
import random

FS = 8000    # muestras por segundo
F_SENAL = 1000  # Hz, por encima del centro
N = 32
gen = random.Random(2026)
muestras = [cmath.exp(2j * math.pi * F_SENAL * n / FS) + 0.05 * complex(gen.gauss(0, 1), gen.gauss(0, 1))
            for n in range(N)]

def pico_dft(x):
    valores = [abs(sum(x[n] * cmath.exp(-2j * math.pi * k * n / len(x)) for n in range(len(x))))
               for k in range(len(x))]
    k = max(range(len(x)), key=lambda i: valores[i])
    return k if k < len(x) // 2 else k - len(x)

print(pico_dft(muestras))  # => 4
```

El pico cae en la posición 4 de 32, lo que da $4 \cdot 8000 / 32 = 1000$ Hz, con signo positivo, es decir, por encima del centro. Si hubieras usado solo la parte real de las muestras, el espectro tendría dos picos, uno en $+1000$ Hz y otro en $-1000$ Hz, y no sabrías cuál es. Un receptor de conversión directa siempre trabaja así, con I y Q.

## Qué afecta a la elección

Para elegir entre las dos arquitecturas se miran varias cosas a la vez:

- **Selectividad**: el superheterodino filtra canales estrechos a una frecuencia fija; la conversión directa filtra en banda base, con filtros de paso bajo más fáciles de hacer pero que deben ser muy lineales.
- **Imagen y desequilibrios**: el superheterodino sufre la imagen, la conversión directa, el desequilibrio entre I y Q.
- **Coste y tamaño**: la conversión directa necesita menos componentes de precisión.
- **Ruido y deriva**: con la FI, el oscilador local trabaja a una frecuencia fija; en la conversión directa, el oscilador es la señal misma y tiene que estar en la frecuencia exacta.

Un módulo de 433 MHz de los baratos suele ser un superheterodino de una conversión, porque su filtro de FI de cerámica es barato y eficaz. Un receptor de Wi-Fi o de móvil casi siempre es de conversión directa, porque la banda es grande y la integración en un chip lo compensa.

## Resumen

- Un receptor tiene que seleccionar la señal, convertirla de frecuencia y demodularla; cada decisión de diseño sale de esas tres tareas.
- El mezclador produce $|f_{RF} - f_{OL}|$, y dos frecuencias de entrada (la señal y la imagen) dan la misma salida.
- El superheterodino convierte a una frecuencia intermedia fija, con filtros estrechos y baratos, y sintoniza cambiando el oscilador local.
- La conversión directa baja la señal a banda base, sin imagen, pero necesita dos mezcladores en cuadratura para conservar el signo de la frecuencia.
- Una señal real tiene dos picos simétricos en el espectro; una señal IQ, un solo pico con signo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un receptor sintonizado a 868,30 MHz usa un oscilador local por encima de la señal y una FI de 10,7 MHz. ¿Cuál es la frecuencia imagen?</summary>

El oscilador está en $f_{OL} = 868{,}30 + 10{,}7 = 879{,}00$ MHz. La imagen está a la misma distancia por encima del oscilador: $879{,}00 + 10{,}7 = 889{,}70$ MHz. Comprueba que la diferencia entre la imagen y la señal es $2 \cdot 10{,}7 = 21{,}4$ MHz, que es lo que el filtro de RF tiene que atenuar.

</details>

<details class="ej" markdown="1">
<summary>2. Cambias el oscilador local de un superheterodino para bajar de 433,92 a 433,00 MHz con la misma FI. ¿Qué frecuencia se recibe ahora?</summary>

Como el oscilador es el mismo tipo y la FI no cambia, el oscilador pasa a $433{,}00 + 10{,}7 = 443{,}70$ MHz para recibir la señal de 433,00 MHz. La idea es que sintonizar cambia el oscilador y no los filtros de FI: el filtro de FI sigue igual, y el de RF es el que tiene que cubrir la banda entera. Si el oscilador estuviera por debajo de la señal, la imagen caería por debajo, y el resultado sería el mismo con el signo cambiado.

</details>

<details class="ej" markdown="1">
<summary>3. Tomas las muestras IQ del ejemplo y les quitas la parte imaginaria, quedándote solo con la real. ¿Qué pasa con el pico del espectro?</summary>

La parte real de una exponencial compleja es un coseno, y un coseno tiene dos picos de igual altura, en $+1000$ Hz y en $-1000$ Hz. El pico positivo sigue ahí, pero el negativo tiene la misma altura, así que el receptor no puede decidir si la señal está por encima o por debajo del centro. Por eso la conversión directa necesita la parte en cuadratura: sin ella, el signo de la frecuencia se pierde.

</details>
