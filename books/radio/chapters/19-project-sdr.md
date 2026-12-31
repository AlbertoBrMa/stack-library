# Proyecto de software: un receptor SDR con muestras IQ

Un receptor de radio tradicional hace casi todo con circuitos: filtra, mezcla y demodula con componentes analógicos, y lo que sale es audio o bits. Un **SDR** (radio definida por software) hace lo contrario: un chip de bajo coste convierte una parte del espectro en una secuencia de números, y todo lo que es «radio» pasa a ser programa. El RTL-SDR de referencia de este libro entrega hasta unos 2,4 millones de pares de muestras por segundo, con 8 bits por componente, y el resto (filtrar, demodular, decodificar) es código. Lo que vas a hacer en este capítulo es ese código, sin hardware: generarás una señal FM sintética, la cuantizarás a 8 bits como lo haría el chip, y la demodularás hasta recuperar el mensaje.

Repasa la representación de señales con fasores y complejos del capítulo 21 de *Circuitos*, la transformada de Fourier discreta del capítulo 5 de *Señales y control* (y su versión rápida del proyecto 6 del mismo libro), el muestreo y el aliasing del capítulo 12 de *Señales y control*, y la modulación FM del capítulo 12 de este libro, que es la que el proyecto demodula.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Solo necesitas la biblioteca estándar de Python (`cmath`, `math`, `random`). Cada etapa tiene pistas plegadas: ábrelas solo si llevas más de quince minutos atascado. La solución completa está al final, también plegada. No hay ningún dispositivo que conectar: todas las muestras salen de una semilla fija, `random.Random(2026)`, y por eso los resultados son los mismos en tu máquina que en la del libro.

## Qué vas a construir

Seis funciones que, encadenadas, forman un receptor de juguete. El uso final sería este (no hace falta que lo ejecutes: sirve para ver las piezas y sus tipos):

```py
import random

azar = random.Random(2026)
iq = generar_fm(961, 48_000, 500.0, 2000.0, 0.0, azar)  # una FM con un tono de 500 Hz
bytes_chip = cuantizar(iq)                               # lo que escribe el ADC: 8 bits por componente
muestras = leer(bytes_chip)                              # lo que lee el programa
audio = demodular_fm(muestras, 48_000)                   # frecuencia instantánea, en Hz
mensaje = decimar(audio, 2)                              # reducir la tasa de muestreo
print(pico_frecuencia(audio, 48_000))                    # el tono que llevaba la portadora
```

Cada función recibe listas de Python: complejos para las muestras IQ, enteros de 0 a 255 para lo que escribe el chip, y reales para el audio.

- `generar_fm(n, fs, f_tono, desviacion, ruido, azar) -> list[complex]`: n muestras de una portadora FM con un tono de `f_tono` Hz y desviación `desviacion` Hz, con ruido gaussiano de desviación típica `ruido` por componente.
- `cuantizar(iq) -> list[int]`: convierte cada muestra en dos bytes (I y Q intercalados), con 0 para −1 y 255 para +1.
- `leer(bytes_iq) -> list[complex]`: la operación inversa, con la misma escala.
- `demodular_fm(x, fs) -> list[float]`: la frecuencia instantánea de la señal en hercios, una por cada par de muestras consecutivas.
- `decimar(x, m) -> list[float]`: promedia bloques de `m` valores y devuelve uno por bloque.
- `pico_frecuencia(x, fs) -> float`: la frecuencia del componente más fuerte de `x`, con signo, por una DFT escrita a mano.

## Las pruebas

Copia este bloque en tu archivo. `comprobar` recibe tus seis funciones y devuelve `"todas las pruebas superadas"` si todas cumplen lo que el enunciado dice. Ejecútalo cuando termines cada etapa: las pruebas que dependan de una función que todavía no existe fallarán en su línea.

```python
import math


def comprobar(generar_fm, cuantizar, leer, demodular_fm, decimar, pico_frecuencia):
    import random

    fs = 48_000

    # Etapa 1: la señal y el ADC
    azar = random.Random(2026)
    x = generar_fm(961, fs, 500.0, 2000.0, 0.0, azar)
    assert len(x) == 961
    assert all(abs(abs(z) - 1.0) < 1e-12 for z in x), "una FM sin ruido tiene módulo 1"
    b = cuantizar([0j, 1 + 0j, -1 - 1j])
    assert b == [128, 128, 255, 128, 0, 0], b
    assert leer([255, 0]) == [complex(1.0, -1.0)]
    xr = leer(cuantizar(x))
    assert len(xr) == len(x)
    assert max(abs(a - c) for a, c in zip(xr, x)) <= 0.006, "error de cuantización de 8 bits"

    # Etapa 2: demodulación
    d = demodular_fm(x, fs)
    assert len(d) == 960
    assert abs(max(d) - 2000.0) <= 20.0, "la frecuencia instantánea debe llegar a la desviación"
    assert abs(abs(pico_frecuencia(d, fs)) - 500.0) < 1e-6, "el mensaje es un tono de 500 Hz"

    # Etapa 3: decimación y espectro
    assert decimar([1.0, 2, 3, 4, 5, 6, 7], 2) == [1.5, 3.5, 5.5]
    assert decimar([1.0, 2, 3, 4, 5, 6], 3) == [2.0, 5.0]
    s = [math.cos(2 * math.pi * 1000 * i / 8000) for i in range(256)]
    assert abs(abs(pico_frecuencia(s, 8000)) - 1000.0) < 1e-6
    assert pico_frecuencia([complex(math.cos(2 * math.pi * 3 * i / 16),
                                    math.sin(2 * math.pi * 3 * i / 16))
                            for i in range(16)], 16) == 3.0, "un complejo solo tiene un lado"

    return "todas las pruebas superadas"
```

## Etapa 1: la señal y el ADC de 8 bits

Una FM con tono de mensaje conserva su amplitud constante: la información está en la fase. Si la fase de la portadora es φ(t) = (Δf / f_m) · sen(2π · f_m · t), la frecuencia instantánea, que es la derivada de la fase dividida por 2π, resulta Δf · cos(2π · f_m · t). Con Δf = 2000 Hz y f_m = 500 Hz, la frecuencia instantánea (en banda base, respecto a la portadora) oscila entre −2000 y +2000 Hz, dos veces por cada periodo del mensaje: un máximo y un mínimo.

En el programa, cada muestra es `cmath.exp(1j * fase)`, y el ruido se suma como un complejo con parte real e imaginaria gaussianas. Para el ADC, la escala de −1 a +1 pasa a 0 a 255: `round((v + 1) * 127.5)`, con un recorte a ese rango.

<details class="ej" markdown="1">
<summary>Pista: la fase de la FM</summary>

La fase de la portadora es la integral de la frecuencia. Si la frecuencia es un coseno de amplitud Δf, la fase es un seno de amplitud Δf / f_m, en radianes. No hace falta un 2π extra si ya lo has aplicado dentro del seno.

</details>

## Etapa 2: demodular FM con la derivada de la fase

Aquí está el truco de la radio por software. Si `x[n]` y `x[n-1]` son dos muestras consecutivas, el producto `x[n] · conj(x[n-1])` tiene por fase la diferencia de fases entre ambas, es decir, el avance de la fase en un paso de muestreo. Ese avance, multiplicado por la tasa `fs` y dividido por 2π, es la frecuencia instantánea. Ningún componente analógico hace esa cuenta: es una resta de ángulos y una multiplicación.

Tu función tiene que devolver `n - 1` valores, uno por cada par de muestras consecutivas.

<details class="ej" markdown="1">
<summary>Pista: el ángulo de un producto</summary>

`cmath.phase(z)` devuelve el ángulo de `z`. La fase de `a · conj(b)` es la fase de `a` menos la fase de `b`, y no hace falta restarlas a mano.

</details>

## Etapa 3: decimar y encontrar el pico del espectro

Un receptor real no necesita 2,4 millones de muestras por segundo para el audio: reduce la tasa promediando bloques (un filtro de media móvil seguido de una submuestra). `decimar` hace esas dos cosas a la vez, y sirve también para bajar la tasa de la demodulación antes de guardarla.

Para ver a qué frecuencia está el tono, calcula la DFT: `X[k] = Σ x[i] · e^(−j2πki/N)`. El índice `k` corresponde a la frecuencia `k · fs / N`. Para señales complejas, las frecuencias de `k` mayor que `N/2` son negativas: el espectro de una señal IQ tiene los dos lados, no uno.

<details class="ej" markdown="1">
<summary>Pista: los índices de la DFT</summary>

Con N muestras y una tasa `fs`, la resolución es `fs / N`. Los índices de `N/2` a `N−1` representan las frecuencias negativas: el índice `k` corresponde a `k − N`. Para una señal real, el componente de `+500 Hz` y el de `−500 Hz` tienen el mismo módulo, así que el valor absoluto de la frecuencia es el que puedes comprobar.

</details>

## Para ir más allá

- **Filtro de canal antes de demodular.** Con `generar_fm` puedes añadir una señal vecina a 10 kHz del canal y comprobar que la demodulación falla. Un filtro FIR de paso bajo (capítulo 14 de *Señales y control*) sobre las muestras IQ, antes de demodular, la resuelve.
- **Medir la relación señal-ruido.** Calcula la potencia de `x` y la del ruido que has añadido, y compara la relación con la que predice la demodulación: el umbral de la FM aparece cuando la relación cae por debajo de unos pocos decibelios.
- **Una AM y una ASK.** La envolvente `abs(x)` demodula la AM sin cambios; un ASK on-off, como el del capítulo 16, es lo mismo con un tren de bits en lugar de un tono.
- **Un espectrograma.** Aplica `pico_frecuencia` a ventanas de 256 muestras que avanzan de 128 en 128: verás el tono aparecer y desaparecer en el tiempo.

## Resumen

- Un SDR entrega muestras IQ: pares de números que representan la amplitud y la fase de la señal en cada instante.
- El ADC de 8 bits añade un error de cuantización de como mucho 1/255 de la escala completa por componente, unos 0,4 %.
- En FM, la información está en la fase: su derivada, calculada con `arg(x[n] · conj(x[n-1]))`, es la frecuencia instantánea y, con ella, el mensaje.
- La decimación promedia bloques de muestras y baja la tasa; antes de decimar conviene filtrar el canal para no mezclar señales vecinas.
- La DFT da el espectro, con las frecuencias negativas en la mitad alta de los índices cuando la señal es compleja.
- La resolución del espectro es `fs / N`: para distinguir 50 Hz hacen falta al menos 960 muestras a 48 kHz.

## Ejercicios

1. **Comprensión.** Con muestras a 48 kHz, ¿cuál es la frecuencia más alta que puede representar `demodular_fm`? ¿Qué condición deben cumplir la desviación y la frecuencia del mensaje para que no se mezclen?

<details class="ej" markdown="1">
<summary>Solución</summary>

La frecuencia máxima representable es la de Nyquist, `fs / 2` = 24 kHz, porque la salida es una secuencia muestreada a 48 kHz. Para que el mensaje no se doble sobre sí mismo (aliasing), la frecuencia instantánea máxima, que es la desviación más la del propio tono en el caso de una FM de banda estrecha, debe quedar por debajo de 24 kHz. Con Δf = 2 kHz, el límite no se alcanza con ningún mensaje audible.

</details>

2. **Práctico.** ¿Cuántas muestras necesita `pico_frecuencia` para resolver 1 Hz a 48 kHz, y cuántas operaciones cuesta con la DFT directa?

<details class="ej" markdown="1">
<summary>Solución</summary>

La resolución es `fs / N`, así que para 1 Hz, N = 48 000. La DFT directa hace N² operaciones complejas, unos 2,3 · 10⁹, que en Python tardan minutos. Una FFT las hace en N log₂ N, unas 7,7 · 10⁵: tres órdenes de magnitud menos. Es la razón de que la DFT escrita a mano sirva para entender el espectro y no para usarlo en un receptor.

</details>

3. **Conectado con un caso real.** Un RTL-SDR entrega 2,4 millones de muestras IQ por segundo con 8 bits por componente. ¿Cuántos bytes por segundo y por hora produce?

<details class="ej" markdown="1">
<summary>Solución</summary>

Cada muestra son dos bytes (I y Q), así que 2,4 · 10⁶ × 2 = 4,8 MB/s, y 4,8 × 3600 = 17,28 GB por hora. Por eso un receptor SDR se usa para capturas cortas o para filtrar el canal antes de guardar nada: guardar la banda entera durante horas no cabe en un disco normal. El filtro del canal y la decimación de este capítulo reducen ese volumen en el orden de la relación entre las tasas.

</details>

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
import cmath
import math
import random


def generar_fm(n, fs, f_tono, desviacion, ruido, azar):
    x = []
    for i in range(n):
        t = i / fs
        fase = (desviacion / f_tono) * math.sin(2 * math.pi * f_tono * t)
        muestra = cmath.exp(1j * fase)
        if ruido:
            muestra += complex(azar.gauss(0, ruido), azar.gauss(0, ruido))
        x.append(muestra)
    return x


def cuantizar(iq):
    salida = []
    for z in iq:
        for v in (z.real, z.imag):
            salida.append(min(255, max(0, round((v + 1) * 127.5))))
    return salida


def leer(bytes_iq):
    return [complex((bytes_iq[k] - 127.5) / 127.5, (bytes_iq[k + 1] - 127.5) / 127.5)
            for k in range(0, len(bytes_iq) - 1, 2)]


def demodular_fm(x, fs):
    return [cmath.phase(x[n] * x[n - 1].conjugate()) * fs / (2 * math.pi)
            for n in range(1, len(x))]


def decimar(x, m):
    return [sum(x[k * m:(k + 1) * m]) / m for k in range(len(x) // m)]


def pico_frecuencia(x, fs):
    n = len(x)
    mejor_k, mejor_mag = 0, -1.0
    for k in range(n):
        s = sum(x[i] * cmath.exp(-2j * math.pi * k * i / n) for i in range(n))
        if abs(s) > mejor_mag:
            mejor_k, mejor_mag = k, abs(s)
    if mejor_k > n // 2:
        mejor_k -= n
    return mejor_k * fs / n


print(comprobar(generar_fm, cuantizar, leer, demodular_fm, decimar, pico_frecuencia))  # => todas las pruebas superadas
print(round(max(demodular_fm(generar_fm(961, 48_000, 500.0, 2000.0, 0.0, random.Random(2026)), 48_000)), 1))  # => 1998.6
```

</details>

**Detalles que merece la pena mirar.** La mayor frecuencia que mide el programa es 1998,6 Hz, y no 2000: la derivada de la fase se aproxima con una diferencia de dos muestras consecutivas, y ese paso de muestreo finito (el mismo efecto que el del capítulo 12 de *Señales y control*) recorta el máximo en una fracción muy pequeña, aquí de 0,07 %. La prueba lo admite con una tolerancia de 20 Hz. La DFT escrita a mano cuesta N² operaciones; una FFT la hace en N log N, y es la forma de hacerlo con muestras reales de 2,4 millones por segundo. Y el ruido de la solución sale de un generador `random.Random`, no del global: así cada ejecución y cada alumno obtienen la misma señal.
</details>
