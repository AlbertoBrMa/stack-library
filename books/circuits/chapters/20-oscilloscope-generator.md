# El osciloscopio y el generador de señales

El multímetro te da un número: la tensión media, o la eficaz si es *true RMS* (capítulo 19). Para lo que viene ahora, un número no basta. Quieres ver la **forma** de una señal: si una senoide está limpia o recortada, cuánto dura el rebote de un pulsador (capítulo 18), si un RLC oscila (capítulo 16), cuánto se retrasa la salida de un filtro respecto a la entrada (capítulo 23). Eso lo hace el **osciloscopio**, y su compañero natural es el **generador de señales**, que fabrica las senoides y cuadradas con las que pruebas un circuito.

Verás qué controles importan, cuánto osciloscopio necesitas, el peligro escondido en la pinza de masa y la alternativa barata y segura para empezar: **la tarjeta de sonido del ordenador**, con tonos que fabricarás con Python.

## Qué muestra un osciloscopio

Un osciloscopio dibuja **tensión frente a tiempo**: el eje vertical es la tensión y el horizontal, el tiempo. La pantalla tiene una cuadrícula, normalmente de 10 divisiones en horizontal y 8 en vertical, y dos mandos deciden cuánto vale cada división:

- **V/div** (escala vertical): con 0,5 V/div, una señal que ocupa 4 divisiones de pico a pico tiene 2 V de pico a pico.
- **s/div** (base de tiempos): con 0,2 ms/div, la pantalla entera son 2 ms; una senoide de 1 kHz (periodo 1 ms) se ve dos veces.

Un osciloscopio digital **muestrea** la tensión (toma valores a intervalos regulares), los guarda y los dibuja, y por eso también los mide por ti: frecuencia, pico a pico, eficaz. Fíate de esas medidas solo si la señal ocupa buena parte de la pantalla.

Cada **canal** tiene además un **acoplamiento**. En **DC** ves la señal tal cual, con su parte continua. En **AC** se interpone un condensador en serie que bloquea la continua (un filtro paso alto, capítulo 23): sirve para ver un rizado de 50 mV montado sobre 12 V sin que se salga de la pantalla, pero deforma las señales lentas, porque un condensador en serie no deja pasar lo que no cambia.

## El disparo: por qué la señal no baila

El osciloscopio redibuja la pantalla muchas veces por segundo. Si cada dibujo empezara en un instante cualquiera, cada uno pillaría la senoide en un punto distinto de su ciclo y verías una maraña que se desliza. El **disparo** (*trigger*) lo resuelve: cada dibujo empieza **en el mismo punto de la señal**, por ejemplo cuando cruza 0 V subiendo. Se ajusta con:

- **Nivel**: la tensión que hay que cruzar. Tiene que estar dentro de la señal: si la señal va de −1 a +1 V y pones el nivel en 2 V, no se cruza nunca.
- **Flanco**: subiendo o bajando.
- **Fuente**: qué canal vigila.
- **Modo**: en *auto* dibuja aunque no haya disparo (útil para encontrar la señal); en *normal* solo dibuja cuando se dispara; en *single* dibuja una vez y se para (ideal para capturar un rebote).

Así funciona por dentro, con una senoide muestreada en Python. Tomar tramos cada 2,3 ms sin disparo da tramos que empiezan cada uno en un punto distinto del ciclo; buscar antes el cruce por cero subiendo los alinea todos:

```python
import math

FS = 48_000                                       # muestras por segundo
senal = [math.sin(2 * math.pi * 1000 * k / FS) for k in range(FS)]


def disparo(muestras, nivel, desde):
    """Índice del primer cruce de `nivel` subiendo a partir de `desde`."""
    for k in range(max(desde, 1), len(muestras)):
        if muestras[k - 1] < nivel <= muestras[k]:
            return k
    return None


sin_disparo = [round(senal[k], 2) for k in range(0, 5 * 110, 110)]
con_disparo = [round(senal[disparo(senal, 0.0, k)], 2) for k in range(0, 5 * 110, 110)]
print(sin_disparo)  # => [0.0, 0.97, -0.5, -0.71, 0.87]
print(con_disparo)  # => [0.13, 0.13, 0.13, 0.13, 0.13]
```

Sin disparo, cada tramo empieza en un valor distinto: la imagen baila. Con disparo, todos empiezan en la misma muestra del ciclo, la primera por encima de 0 V (0,13, porque con 48 muestras por periodo no hay ninguna que caiga justo en el cero), y se superponen exactamente.

## La sonda ×1 o ×10 y su compensación

La entrada de un osciloscopio es, eléctricamente, una resistencia de **1 MΩ en paralelo con un condensador** de unas decenas de picofaradios (el valor exacto suele venir grabado junto al conector, del tipo «1 MΩ 20 pF»). Una sonda **×1** es un cable apantallado: lleva la señal tal cual, pero añade la capacidad del cable, y todo ese conjunto carga el circuito que mides (el efecto de carga del capítulo 5, ahora con condensadores).

La sonda **×10** mete en la punta una resistencia de **9 MΩ** en serie, que forma con el megaohmio de la entrada un divisor de 10. Divide la señal entre 10, pero el circuito ve ahora 10 MΩ en vez de 1 MΩ, y mucha menos capacidad: molesta mucho menos. Por eso es la posición normal de trabajo. El precio: hay que decirle al osciloscopio que la sonda es ×10 (en el menú del canal) para que multiplique la escala, o leerás diez veces menos.

El divisor tiene una trampa. Con solo resistencias funcionaría en continua, pero el condensador de la entrada, en paralelo con el megaohmio, desequilibra el divisor en cuanto la señal cambia deprisa. La sonda lleva un condensador ajustable en paralelo con sus 9 MΩ (el *trimmer* de compensación) para que los dos lados tengan la misma constante de tiempo: `9 MΩ · C_sonda = 1 MΩ · C_entrada`. Con 20 pF de entrada, eso son 2,22 pF. Si el ajuste está mal, el divisor es de 10 en continua pero no en los flancos rápidos, donde manda el divisor de condensadores, `C_sonda / (C_sonda + C_entrada)`:

```spice
Sonda x10 sobre la entrada de un osciloscopio: tres ajustes del trimmer
V1 in 0 pulse(0 1 10u 1n 1n 500u 1m)
* bien compensada: 9 MΩ · 2,222 pF = 1 MΩ · 20 pF
R1 in a 9meg
C1 in a 2.222p
Ra a 0 1meg
Ca a 0 20p
* sobrecompensada
R2 in b 9meg
C2 in b 3p
Rb b 0 1meg
Cb b 0 20p
* subcompensada
R3 in c 9meg
C3 in c 1.5p
Rc c 0 1meg
Cc c 0 20p
.tran 10n 200u
.control
run
meas tran va find v(a) at=11u
meas tran vb find v(b) at=11u
meas tran vc find v(c) at=11u
meas tran vfin find v(a) at=200u
print va    $ => 100 mV
print vb    $ => 129 mV
print vc    $ => 71,3 mV
print vfin  $ => 100 mV
.endc
.end
```

Un microsegundo después del flanco de un escalón de 1 V, la sonda bien compensada ya da los 100 mV finales; la sobrecompensada da 129 mV (un pico del 29 % que luego cae despacio), y la subcompensada, 71 mV, con una subida lenta. Por eso los osciloscopios tienen en el panel una salida de **onda cuadrada de calibración** (suele ser de 1 kHz): conectas la sonda, miras la cuadrada y giras el *trimmer* con un destornillador de plástico hasta que las esquinas queden rectas, sin pico ni redondeo. Hazlo cada vez que cambies una sonda de canal o de osciloscopio.

## Ancho de banda y frecuencia de muestreo

Las dos cifras grandes de cualquier osciloscopio.

El **ancho de banda** es la frecuencia a la que una senoide se ve con el 70,7 % de su amplitud real (−3 dB, capítulo 23): la entrada se comporta como un filtro paso bajo. A esa frecuencia, el osciloscopio **ya miente un 29 %**. Si su respuesta es como la de un RC (primer orden), el error a frecuencias más bajas es:

```python
def amplitud_vista(f, ancho_de_banda):
    return 1 / math.sqrt(1 + (f / ancho_de_banda) ** 2)


for veces in (1, 3, 5):
    print(veces, f"{amplitud_vista(1, veces):.3f}")
print(round(2.2 / (2 * math.pi), 3))  # => 0.35
print(round(0.35 / 20e6 * 1e9, 1))  # => 17.5
```

```text
1 0.707
3 0.949
5 0.981
```

Con el ancho de banda tres veces mayor que la frecuencia de la señal, el error baja al 5 %; con cinco veces, al 2 %. Por eso la regla práctica habitual es elegir un ancho de banda de **3 a 5 veces** la frecuencia más alta que quieras ver. Con señales cuadradas, lo que cuenta son sus flancos: un RC tarda 2,2·τ en subir del 10 % al 90 %, y como su ancho de banda es `1/(2πτ)`, el **tiempo de subida** que añade el propio osciloscopio es de unos `0,35 / ancho de banda`: 17,5 ns con 20 MHz.

La **frecuencia de muestreo** es cuántas muestras por segundo toma. El teorema del muestreo pide **más del doble** de la frecuencia más alta de la señal; por debajo, la señal no solo se ve mal: se ve **otra**. Es el *aliasing*:

```python
def frecuencia_aparente(f, fs, duracion=1.0):
    n = round(duracion * fs)
    muestras = [math.sin(2 * math.pi * f * k / fs - 0.1) for k in range(n)]   # fase -0,1 rad
    cruces = sum(1 for a, b in zip(muestras, muestras[1:]) if a < 0 <= b)
    return cruces / duracion


print(frecuencia_aparente(1000, 48000), frecuencia_aparente(1000, 1100))  # => 1000.0 100.0
```

Una senoide de 1 kHz muestreada a 1100 muestras por segundo parece una de 100 Hz, perfectamente limpia y perfectamente falsa. Los osciloscopios muestrean varias veces por encima de su ancho de banda para evitarlo, y las tarjetas de sonido llevan un filtro que corta antes de la mitad de su frecuencia de muestreo.

## La masa de la sonda: un aviso

!!! nota "Seguridad: la pinza de masa"
    En un osciloscopio que se enchufa a la red, la pinza de masa de **todas** las sondas está conectada a la carcasa y, a través del cable de alimentación, a la **toma de tierra** de la instalación. Si la enganchas a un punto de un circuito que no está a potencial de tierra, provocas un **cortocircuito a través de la tierra**: en un circuito alimentado por la red, eso puede quemar la sonda, el circuito o el osciloscopio, y es un peligro para ti. Por eso en este libro solo se mide en circuitos alimentados con pilas o con el USB de un portátil, que flotan respecto a tierra. Medir en equipos conectados a la red exige sondas diferenciales o aisladas y una formación que es del libro previsto *Electrónica de potencia*.

Aunque trabajes con pilas, recuerda que todas las pinzas de masa de un osciloscopio están unidas entre sí: si conectas dos sondas a un circuito, sus masas tienen que ir al **mismo** nodo. Si las pones en nodos distintos, cortocircuitas lo que haya entre ellos.

## El generador de funciones

Un **generador de funciones** fabrica senoides, cuadradas y triangulares con la frecuencia, la amplitud y la **tensión continua añadida** (*offset*) que le digas. Dos detalles evitan sustos:

- Su salida tiene una resistencia interna, normalmente de **50 Ω** (el equivalente de Thévenin del capítulo 10).
- Muchos generadores suponen que los cargas con 50 Ω y ajustan la amplitud mostrada para ese caso. Si conectas su salida a algo de impedancia alta (la entrada del osciloscopio, 1 MΩ), el divisor de 50 Ω con 50 Ω ya no existe y verás el **doble** de la amplitud que pone en su pantalla. Busca en el menú el ajuste de la carga (*load* u *output termination*: 50 Ω o *High Z*).

## La tarjeta de sonido: generador y osciloscopio de audio

La salida de auriculares de un ordenador es un generador de señales de audio, y la entrada de línea, un osciloscopio de audio. Para empezar, es lo más barato que hay, y, si trabajas con pilas, seguro. Sus límites:

- **Solo audio**: de unos 20 Hz a 20 kHz. A 48 000 muestras por segundo, nada por encima de 24 kHz.
- **Acoplada en alterna**: la entrada y la salida llevan condensadores en serie. No ve continua ni la genera, y deforma las cuadradas lentas.
- **Tensiones pequeñas**: el nivel de línea doméstico nominal es −10 dBV, unos 0,32 V eficaces (`10^(−10/20)`); las entradas suelen saturar en torno a 1 V, según el equipo y la ganancia. La de micrófono, mucho antes.
- **Impedancias**: la entrada de línea suele ser de unos kilohmios a decenas de kilohmios, bastante menos que el megaohmio de un osciloscopio, así que carga más el circuito.
- **Sin calibrar**: el programa ve números, no voltios. Para medir voltios hay que calibrar con una tensión conocida (lo harás en la mesa).

**Protégela** siempre: nunca le metas más de 1 V. Entre el circuito y la entrada, pon una resistencia de 10 kΩ en serie y, si la señal puede superar 1 V, un divisor (capítulo 8). Y conecta solo circuitos alimentados con pilas: su masa es la de tu ordenador.

En Linux existe software libre para esto. **xoscope** es un osciloscopio que usa la tarjeta de sonido (su última versión, la 2.3, es de 2020; está empaquetado en Debian). **Audacity** genera tonos (menú *Generar*) y graba la entrada, y si amplías la forma de onda grabada ves las muestras una a una. Pero no necesitas nada más que Python: el módulo `wave` de la biblioteca estándar escribe y lee ficheros WAV, y las herramientas `aplay` y `arecord` de ALSA los reproducen y graban. Este bloque define el generador de tonos que usará el resto del libro y comprueba, leyéndolo de nuevo, la frecuencia y la amplitud de lo que escribe:

```python
import struct
import tempfile
import wave
from pathlib import Path


def escribir_tono(ruta, f=1000.0, amplitud=0.5, duracion=1.0, fs=48_000, canales=1):
    """Senoide en un WAV de 16 bits; amplitud de 0 a 1 (fondo de escala).
    Con canales=2 escribe la misma senoide en los dos canales (estéreo)."""
    n = round(duracion * fs)
    muestras = [round(amplitud * 32767 * math.sin(2 * math.pi * f * k / fs)) for k in range(n)]
    intercaladas = [m for m in muestras for _ in range(canales)]   # L, R, L, R…
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(canales)
        w.setsampwidth(2)
        w.setframerate(fs)
        w.writeframes(struct.pack(f"<{len(intercaladas)}h", *intercaladas))


def leer_wav(ruta):
    """Lee un WAV mono de 16 bits: frecuencia de muestreo y muestras entre -1 y 1."""
    with wave.open(str(ruta), "rb") as w:
        fs, n = w.getframerate(), w.getnframes()
        datos = w.readframes(n)
    return fs, [m / 32768 for m in struct.unpack(f"<{n}h", datos)]


def medir(fs, muestras):
    """Frecuencia (por cruces por cero subiendo, interpolados), pico y eficaz."""
    cruces = [k - 1 + (-a) / (b - a) for k, (a, b) in enumerate(zip(muestras, muestras[1:]), 1)
              if a < 0 <= b]
    f = (len(cruces) - 1) * fs / (cruces[-1] - cruces[0])
    eficaz = math.sqrt(sum(m * m for m in muestras) / len(muestras))
    return f, max(abs(m) for m in muestras), eficaz


with tempfile.TemporaryDirectory() as directorio:
    ruta = Path(directorio) / "tono-1k.wav"
    escribir_tono(ruta)
    fs, muestras = leer_wav(ruta)
    f, pico, ef = medir(fs, muestras)
print(fs, len(muestras), round(f, 2), round(pico, 3), round(ef, 4))  # => 48000 48000 1000.0 0.5 0.3535

with tempfile.TemporaryDirectory() as directorio:
    ruta = Path(directorio) / "tono-159-estereo.wav"
    escribir_tono(ruta, f=159, duracion=2.0, canales=2)
    with wave.open(str(ruta), "rb") as w:
        estereo = (w.getnchannels(), w.getnframes(), w.getframerate())
print(estereo)  # => (2, 96000, 48000)
```

`escribir_tono` es el programa que usarán los capítulos 22, 23 y 28 para sus tonos de prueba: cambia `f`, `duracion` y `amplitud`, y usa `canales=2` si tu equipo reproduce mejor en estéreo. `leer_wav` solo lee ficheros mono, que es como conviene grabar con `arecord` (`-c 1`). Fuera del ejemplo, guarda los ficheros en tu carpeta de trabajo y usa las herramientas de ALSA (los dispositivos dependen de tu equipo; `aplay -l` y `arecord -l` los listan):

```bash
aplay tono-1k.wav                                   # reproduce por la salida por defecto
arecord -f S16_LE -r 48000 -c 1 -d 2 captura.wav    # graba 2 s, 16 bits, 48 kHz, mono
```

`captura.wav` se analiza con las mismas `leer_wav` y `medir`, y con la función `disparo` de antes puedes alinear tramos: es un osciloscopio de software.

## Osciloscopios USB y de bolsillo

Si quieres un osciloscopio de verdad (de sobremesa, USB o de bolsillo), más que la marca mira: el **ancho de banda** (para audio, microcontroladores y esta serie, unas decenas de MHz bastan para empezar); la **frecuencia de muestreo en tiempo real**, varias veces el ancho de banda, y la **profundidad de memoria** (con poca, la frecuencia de muestreo cae en bases de tiempo lentas); **dos canales** como mínimo; sondas ×10 incluidas; disparo *single*; y, en los USB, si la entrada está **aislada** del ordenador (si no, su masa es la del PC). Muchos incluyen un pequeño **generador**, y con eso tienes el banco completo para el resto del libro.

## En la mesa

Vas a generar un tono, medirlo y calibrar la escala.

1. **Genera dos tonos** con `escribir_tono`: uno de **1 kHz** y otro de **100 Hz**, ambos de unos segundos y con `amplitud=0.5`. El de 100 Hz es para el multímetro: está dentro del rango de frecuencias de alterna de casi cualquiera (mira el del tuyo).
2. **Prepara la salida**: con el volumen del sistema bajo, lleva la punta y la masa (la base del conector) de un cable de audio a la placa. Pon una resistencia de 10 kΩ en serie y una de 1 kΩ a masa como carga y divisor de protección: la tensión en la de 1 kΩ es la que medirás.
3. **Calibra con el multímetro**: reproduce en bucle el tono de 100 Hz, mide en la resistencia de 1 kΩ con el multímetro en alterna y sube el volumen hasta leer unos **0,2 V eficaces**. Anota el valor exacto: es tu `V_ef`.
4. **Predice** lo que verás: una senoide de pico `V_ef·√2` y de pico a pico `2·√2·V_ef`. Con 0,200 V eficaces, 0,283 V de pico y 0,566 V de pico a pico; el periodo, 10 ms a 100 Hz y 1 ms a 1 kHz.
5. **Mira**: con osciloscopio, sonda en ×10, canal en DC, 0,2 ms/div con el tono de 1 kHz y el disparo en el flanco de subida a 0 V. Con 50 mV/div ocuparía unas 11 divisiones, que no caben en 8: pon 100 mV/div, y verás dos ciclos de unas 5,7 divisiones. Con la tarjeta de sonido, lleva la tensión de la resistencia de 1 kΩ a la entrada de línea, graba con `arecord` y pásale `medir` al fichero.

```python
v_ef = 0.200
print(round(v_ef * math.sqrt(2), 3), round(2 * math.sqrt(2) * v_ef, 3))  # => 0.283 0.566
print(round(2 * math.sqrt(2) * v_ef / 0.05, 1), round(2 * math.sqrt(2) * v_ef / 0.1, 1))  # => 11.3 5.7
```

Qué esperar: la frecuencia debería salir **1000 Hz** con un error mínimo (los relojes de las tarjetas de sonido van controlados por cristal), y el pico, `V_ef·√2` con la precisión de tu multímetro en alterna (unos pocos por ciento: mira su especificación). Con el tono de 1 kHz, el multímetro puede marcar menos que con el de 100 Hz si se sale de su rango de frecuencias; el osciloscopio no. Con la tarjeta de sonido, el pico que da `medir` sale en «fracción del fondo de escala»: dividiendo `V_ef·√2` entre ese número tienes los voltios por unidad de tu entrada, y queda calibrada para las prácticas de los capítulos 22, 23 y 28 (mientras no toques el volumen de grabación).

## Avería

Un lector monta lo de la mesa con un osciloscopio y escribe dos veces:

- **Primero**: «La senoide no se está quieta: se desliza hacia la izquierda y a ratos aparecen varias superpuestas. El indicador de disparo parpadea "Auto".»
- **Después**: «Ya se está quieta, pero el osciloscopio dice 57 mV de pico a pico donde esperaba 566 mV, y el multímetro sigue marcando 0,2 V. ¿Está roto?»

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

**La señal que baila** es el disparo. «Auto» parpadeando significa que el osciloscopio no encuentra ningún cruce del nivel de disparo y dibuja a su aire, sin alinear los barridos: el caso «sin disparo» del ejemplo en Python. Lo más probable es que el nivel esté fuera de la señal (por ejemplo, en 1 V con una senoide de 0,28 V de pico) o que la fuente del disparo sea el canal 2, donde no hay nada. Pon el nivel en 0 V (o pulsa el botón de nivel al 50 % que tienen muchos), elige como fuente el canal de la señal y el flanco de subida.

**El factor 10** es la sonda: está en ×10 pero el canal está configurado como ×1, así que el osciloscopio enseña la tensión ya dividida entre 10: 566 mV / 10 ≈ 57 mV. El multímetro, que mide directamente en la resistencia, no tiene ese problema, y es tu testigo. Ajusta el menú del canal a ×10. El síntoma contrario, una tensión diez veces mayor de lo esperado, es el mismo error al revés: sonda en ×1 y canal en ×10.

La regla que has seguido sirve siempre: cuando dos instrumentos discrepan por un factor redondo (2, 10, 1,11), sospecha antes de la configuración que del circuito. Un 2 sería el generador que supone una carga de 50 Ω; un 1,11, un multímetro sin *true RMS* con una onda que no es senoidal (capítulo 19).
</details>

## Resumen

- El osciloscopio dibuja tensión frente a tiempo; V/div y s/div fijan la escala, y el acoplamiento AC quita la continua con un condensador en serie.
- El **disparo** alinea cada barrido en el mismo punto de la señal (nivel, flanco, fuente y modo); sin él, la imagen baila.
- La sonda **×10** divide entre 10 y carga mucho menos el circuito; hay que **compensarla** con su *trimmer* en la cuadrada de calibración y decírselo al osciloscopio.
- El **ancho de banda** es donde la amplitud cae al 70,7 %: pide de 3 a 5 veces la frecuencia que quieras ver. El tiempo de subida propio es de unos 0,35/ancho de banda. Muestrear por debajo del doble de la frecuencia da *aliasing*: una señal falsa.
- La pinza de masa de un osciloscopio de red está unida a la toma de tierra: en este libro, solo se mide en circuitos con pilas o USB de un portátil.
- La **tarjeta de sonido** es un generador y un osciloscopio de audio (20 Hz–20 kHz, acoplada en alterna, menos de 1 V, entrada de kilohmios, sin calibrar). Protégela con resistencias; los tonos se generan y analizan con el módulo `wave` de Python, `aplay` y `arecord`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Quieres ver una onda cuadrada de 1 MHz con las esquinas razonablemente rectas. ¿Te vale un osciloscopio de 20 MHz? ¿Y para medir su amplitud?</summary>

Para la amplitud, sí: la fundamental de 1 MHz está veinte veces por debajo del ancho de banda y se ve casi sin error. Para la forma depende de lo rápidos que sean los flancos: el osciloscopio añade un tiempo de subida propio de unos 0,35/20 MHz = 17,5 ns. Los semiperiodos de 1 MHz duran 500 ns, así que unos flancos de 17,5 ns se ven como esquinas bastante rectas. Si los flancos reales son de 5 ns, verás algo más de 17,5 ns y no podrás medirlos: para eso necesitarías un ancho de banda de unos 0,35/5 ns = 70 MHz, y mejor el doble.
</details>

<details class="ej" markdown="1">
<summary>2. Grabas con la tarjeta de sonido a 48 kHz un circuito que, por un fallo, oscila a 40 kHz. ¿Qué verías?</summary>

En principio, por *aliasing*, una oscilación de `48 − 40 = 8 kHz`, completamente falsa, como la senoide de 1 kHz que parece de 100 Hz en el ejemplo. En la práctica, las tarjetas de sonido llevan un filtro antes del convertidor que corta por encima del audio precisamente para evitarlo, así que lo más probable es que **no veas nada**, o un resto muy atenuado. Las dos respuestas son malas para diagnosticar: la tarjeta de sonido no sirve para buscar oscilaciones fuera del audio, y para eso hace falta un osciloscopio.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero mide con el osciloscopio la salida de 5 V de una fuente de laboratorio y ve una línea plana a 0 V con el canal en AC, y a 5 V en DC. Dice que el modo AC «está roto». ¿Qué le explicas?</summary>

Que el modo AC funciona perfectamente: pone un condensador en serie, y un condensador no deja pasar la continua. La salida de una fuente ideal es pura continua, así que en AC no queda nada. El modo AC sirve justo para lo contrario: quitar esos 5 V y ver lo que **cambia** encima de ellos. Si sube la sensibilidad a 10 mV/div en AC, verá el rizado y el ruido de la fuente, que en DC no cabrían en la pantalla sin sacar la línea de 5 V fuera de ella. Es la misma razón por la que la tarjeta de sonido no ve continua.
</details>
