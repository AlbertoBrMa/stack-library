# Proyecto final: el Bode de un filtro, simulado y medido

Este proyecto cierra el libro juntando el cálculo y la mesa. Primero ampliarás el simulador del capítulo 11 para resolver circuitos en **alterna**: con complejos (capítulo 21) e impedancias (capítulo 22), el mismo análisis nodal modificado calcula la ganancia y la fase de un filtro a cualquier frecuencia, y un barrido logarítmico dibuja su **diagrama de Bode** (capítulo 23), que compararás con fórmulas y con ngspice. Después montarás el filtro, medirás su Bode con tonos generados en Python y la tarjeta de sonido (o con generador y osciloscopio, capítulo 20) y explicarás por qué lo medido no coincide exactamente con lo simulado.

Repasa el análisis nodal (capítulo 9), el MNA y la eliminación gaussiana del simulador de continua (capítulo 11), los fasores (capítulo 21), la impedancia (capítulo 22) y los filtros (capítulo 23). Si no tienes tarjeta de sonido con entrada estéreo ni osciloscopio, haz la segunda parte con los valores simulados: el capítulo te dice en cada paso qué medirías y qué deberías ver.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA. Cada capítulo de este libro se ejecuta por separado, así que el proyecto trae todo lo que necesita: no hace falta que tengas a mano tu simulador del capítulo 11, aunque si lo tienes, amplíalo a él. En la parte de mesa, la tarjeta de sonido solo admite señales de alrededor de 1 V: no conectes a su entrada nada que no sea la salida del filtro alimentado por la propia tarjeta (capítulo 20).

## Qué vas a construir

```py
paso_bajo = """Paso bajo RC
V1 ent 0 ac 1
R1 ent sal 1k
C1 sal 0 100n
"""
for f, ganancia_db, fase in barrido(paso_bajo, "sal", 100, 10e3, 1):
    print(f"{f:8.0f} Hz {ganancia_db:7.2f} dB {fase:7.1f}°")
#      100 Hz   -0.02 dB    -3.6°
#     1000 Hz   -1.45 dB   -32.1°
#    10000 Hz  -16.07 dB   -81.0°
print(cruce(paso_bajo, "sal", 10, 100e3, -3.0103))   # frecuencia de corte
# 1591.549...
```

Cinco funciones: `valor` (lee «4.7u» o «1meg»), `leer_netlist`, `resolver_ac` (las tensiones complejas de los nodos a una frecuencia), `barrido` (ganancia en dB y fase en grados en un barrido logarítmico) y `cruce` (la frecuencia a la que la ganancia pasa por un nivel: con −3 dB, el corte).

## Las pruebas

Las pruebas comparan con soluciones exactas (el paso bajo en su frecuencia de corte, un RLC serie en resonancia, el paso banda de dos etapas resuelto a mano con impedancias) y con los valores que da ngspice para el paso banda en la etapa 5.

```python
import cmath
import math

def comprobar(valor, leer_netlist, resolver_ac, barrido, cruce):
    paso_bajo = """Paso bajo RC
V1 ent 0 ac 1
R1 ent sal 1k
C1 sal 0 100n
"""
    paso_banda = """Paso banda RC de dos etapas
V1 ent 0 dc 0 ac 1
C1 ent a 1u
R1 a 0 1k
R2 a sal 10k
C2 sal 0 1n
"""
    rlc = """RLC serie
V1 ent 0 ac 2 30
L1 ent a 10m
C1 a r 100n
R1 r 0 50
"""
    # Etapa 1: valores y netlist
    assert valor("1k") == 1000 and valor("4.7u") == 4.7e-6 and valor("10") == 10
    assert valor("1meg") == 1e6 and valor("1M") == 1e-3  # M es mili, como en SPICE
    assert abs(valor("100nF") - 100e-9) < 1e-21
    elementos = leer_netlist(paso_bajo)
    assert [e[0] for e in elementos] == ["V", "R", "C"]
    _, _, n1, n2, c = elementos[2]
    assert (n1, n2) == ("sal", "0") and abs(c - 100e-9) < 1e-21
    try:
        leer_netlist("Titulo\nQ1 c b 0 npn\n")
        raise AssertionError("un elemento desconocido debe dar ValueError")
    except ValueError:
        pass
    # Etapa 2: MNA en alterna
    fc = 1 / (2 * math.pi * 1e3 * 100e-9)
    v = resolver_ac(elementos, fc)
    assert v["0"] == 0
    assert abs(abs(v["sal"]) - 1 / math.sqrt(2)) < 1e-9
    assert abs(math.degrees(cmath.phase(v["sal"])) + 45) < 1e-6
    f0 = 1 / (2 * math.pi * math.sqrt(10e-3 * 100e-9))
    v = resolver_ac(leer_netlist(rlc), f0)  # en resonancia, L y C se anulan
    assert abs(v["r"] - cmath.rect(2, math.radians(30))) < 1e-9
    assert abs(abs(v["ent"] - v["a"]) - 2 * 316.23 / 50) < 0.01  # la bobina sola: Q·V
    try:
        resolver_ac(leer_netlist("Flotante\nV1 a 0 ac 1\nR1 b c 1k\n"), 1e3)
        raise AssertionError("un nodo flotante debe dar ValueError")
    except ValueError:
        pass
    # Etapa 3: barrido y decibelios
    filas = barrido(paso_bajo, "sal", 10, 100e3, 10)
    assert len(filas) == 41
    assert abs(filas[10][0] - 100) < 1e-9 and abs(filas[-1][0] - 100e3) < 1e-6
    assert abs(filas[0][1]) < 0.01 and abs(filas[0][2]) < 1
    assert abs((filas[-1][1] - filas[-11][1]) + 20) < 0.2  # -20 dB por década
    assert abs(filas[-1][2] + 90) < 1
    # Etapa 4: frecuencia de corte
    assert abs(cruce(paso_bajo, "sal", 10, 100e3, -3.0103) / fc - 1) < 1e-4
    # Etapa 5: paso banda frente a la fórmula y frente a ngspice
    w = 2 * math.pi * 1e3
    z_c1, z_c2 = 1 / (1j * w * 1e-6), 1 / (1j * w * 1e-9)
    z_rama = 10e3 + z_c2
    z_par = 1e3 * z_rama / (1e3 + z_rama)
    esperado = z_par / (z_par + z_c1) * z_c2 / z_rama
    filas = barrido(paso_banda, "sal", 10, 100e3, 100)
    f, g, fase = filas[200]                   # 1 kHz
    assert abs(f - 1e3) < 1e-9
    assert abs(g - 20 * math.log10(abs(esperado))) < 1e-9
    assert abs(fase - math.degrees(cmath.phase(esperado))) < 1e-9
    assert abs(g - (-0.1343)) < 0.001 and abs(fase - 5.442) < 0.001  # ngspice
    nivel = max(fila[1] for fila in filas) - 3.0103
    assert abs(cruce(paso_banda, "sal", 10, 1e3, nivel) / 155.93 - 1) < 1e-3
    assert abs(cruce(paso_banda, "sal", 1e3, 100e3, nivel) / 16246.5 - 1) < 1e-3
    return "todas las pruebas superadas"
```

## Etapa 1: leer la netlist

Lee una netlist de estilo SPICE con resistencias, condensadores, bobinas y fuentes de tensión: `R1 ent sal 1k`, `C1 sal 0 100n`, `V1 ent 0 ac 1 30` (amplitud 1 y fase 30°; puede llevar delante `dc 0`, que en alterna se ignora). La primera línea es el título; las que empiezan por `*` son comentarios, las de `.` son órdenes que tu simulador ignora, y a partir de `.control` o `.end` no hay más elementos. Cada elemento será una tupla `(tipo, nombre, nodo1, nodo2, valor)`; el de una fuente es su fasor, un complejo. Sin distinguir mayúsculas, como SPICE.

<details class="ej" markdown="1">
<summary>Pista: los prefijos y la trampa de la M</summary>

En SPICE, `m` y `M` son lo mismo: **mili**. Un megaohmio se escribe `meg`. Es una fuente clásica de errores al pasar esquemas a netlist (un «1M» de un esquema es 1 mΩ en el simulador). Como `meg` empieza por `m`, compruébalo antes que el resto de prefijos, y acepta letras detrás del prefijo (`100nF`, `10kohm`): SPICE las ignora. Una expresión regular con el número, el prefijo opcional y letras de relleno lo resuelve en una línea. Ojo: por la misma regla, `1F` es un femtofaradio.
</details>

## Etapa 2: el análisis nodal en alterna

En el capítulo 11, el MNA llenaba una matriz con conductancias y una columna por cada fuente de tensión. En alterna, con fasores, todo es igual salvo que cada elemento aporta su **admitancia** (la inversa de su impedancia, capítulo 22): 1/R, jωC o 1/(jωL). La matriz y las tensiones pasan a ser complejas, y la eliminación gaussiana funciona sin cambios, porque Python opera con `complex` como con `float`.

<details class="ej" markdown="1">
<summary>Pista: el «sello» de un elemento</summary>

Un elemento de admitancia y entre los nodos p y q suma y en las posiciones (p, p) y (q, q) y resta y en (p, q) y (q, p); lo que toca al nodo `0` (masa) no se escribe, porque masa no tiene incógnita. Una fuente de tensión añade una fila y una columna con +1 en su nodo positivo y −1 en el negativo, y su fasor en el lado derecho. Para el pivoteo, compara módulos (`abs`), no los complejos: los complejos no se ordenan.
</details>

<details class="ej" markdown="1">
<summary>Pista: cuándo la matriz es singular</summary>

Un nodo que solo se conecta consigo mismo o con otros nodos aislados (dos nodos unidos por una resistencia y nada más) deja filas que suman cero: la tensión de ese grupo no está definida. Durante la eliminación aparecerá un pivote nulo; conviértelo en un `ValueError` con un mensaje que oriente. Es el mismo diagnóstico del capítulo 11.
</details>

## Etapa 3: barrido y decibelios

Un **barrido logarítmico** reparte los puntos por igual en cada década: f_ini·10^(i/n) para i = 0, 1, 2…, con n puntos por década, como `ac dec n f_ini f_fin` en ngspice. Para cada frecuencia, la **función de transferencia** H es la tensión del nodo de salida dividida por el fasor de la fuente; de ella salen la ganancia, 20·log₁₀|H| dB, y la fase, en grados.

<details class="ej" markdown="1">
<summary>Pista: cuántos puntos</summary>

De 10 Hz a 100 kHz hay cuatro décadas: con 10 puntos por década son 40 intervalos y 41 frecuencias, incluidos los dos extremos. Calcula el número de pasos con `round`, no con `int`: `log10` puede devolver 3.9999999999999996 y te comerías el último punto.
</details>

## Etapa 4: la frecuencia de corte

La frecuencia de corte es donde la ganancia ha caído 3 dB respecto a la de la banda de paso (exactamente 20·log₁₀(1/√2) = −3,0103 dB: la mitad de potencia). Escribe `cruce(texto, nodo, f_a, f_b, nivel_db)`, que busque entre f_a y f_b la frecuencia a la que la ganancia vale `nivel_db`.

<details class="ej" markdown="1">
<summary>Pista: bisección en escala logarítmica</summary>

Si la ganancia menos el nivel cambia de signo entre f_a y f_b, hay un cruce dentro. Parte el intervalo por su **media geométrica**, √(f_a·f_b), no por la aritmética: en escala logarítmica, el punto medio entre 10 Hz y 100 kHz es 1 kHz, no 50 kHz. Sesenta iteraciones bastan para la precisión de un `float`. Si no hay cambio de signo, lanza `ValueError`: un paso bajo no tiene corte inferior, y buscarlo es un error del que llama.
</details>

## Etapa 5: comparar con ngspice

El filtro de mesa más interesante es un **paso banda** de dos etapas: un paso alto (1 µF y 1 kΩ, corte en unos 159 Hz) seguido de un paso bajo (10 kΩ y 1 nF, corte en unos 15,9 kHz). La segunda etapa carga a la primera (capítulo 23), así que los cortes reales no son exactamente los de cada etapa por separado. Esto es lo que da ngspice, que tu simulador debe reproducir:

![Esquema del paso banda de mesa: del terminal ent, el condensador C1 de 1 µF llega al nodo a, del que baja R1 de 1 kΩ a la línea de 0 V (el paso alto). De a, R2 de 10 kΩ llega a la salida sal, de la que baja C2 de 1 nF a la línea de 0 V (el paso bajo).](figures/28-bandpass-bench.svg "Paso alto (C1 de 1 µF y R1 de 1 kΩ) seguido de paso bajo (R2 de 10 kΩ y C2 de 1 nF)")

```spice
Paso banda RC de dos etapas
V1 ent 0 dc 0 ac 1
C1 ent a 1u
R1 a 0 1k
R2 a sal 10k
C2 sal 0 1n
.control
ac dec 100 10 100k
meas ac g1k find vdb(sal) at=1k
meas ac f1k find vp(sal) at=1k
let fase1k = f1k*180/pi
meas ac gmax max vdb(sal)
let nivel = gmax - 3.0103
meas ac fbaja when vdb(sal)=nivel rise=1
meas ac falta when vdb(sal)=nivel fall=1
print g1k  $ => -0,1343 ±0,001
print fase1k  $ => 5,442 ±0,01
print fbaja  $ => 155,9 Hz ±0,2 %
print falta  $ => 16,25 kHz ±0,2 %
.endc
.end
```

`vdb` y `vp` son la ganancia en dB y la fase en radianes del nodo, y `meas ac … when` busca el cruce como tu `cruce`. Fíjate en que el corte bajo sale en 156 Hz y no en 159, y el alto en 16,2 kHz y no en 15,9: es el efecto de carga entre etapas.

## Lo que necesitas

Para la parte de mesa:

- **Resistencias** de 1 kΩ (dos) y 10 kΩ, y **condensadores** de 100 nF (104), 1 µF y 1 nF (102), de película o cerámicos C0G si los tienes (capítulo 13). Mide cada componente y apunta su valor.
- **Una tarjeta de sonido con salida y entrada de línea estéreo** (una entrada de micrófono mono no sirve) y cables de 3,5 mm que puedas pelar o un adaptador a pinzas; o un **generador de funciones y un osciloscopio** de dos canales.
- **Resistencias de protección** para la entrada de la tarjeta, si tu salida da más de 1 V (capítulo 20).
- Un programa para reproducir y grabar a la vez (en Linux, `aplay` y `arecord`, de ALSA).

## Las medidas esperadas

El montaje: la salida izquierda de la tarjeta alimenta el filtro; la entrada **izquierda** graba la entrada del filtro y la entrada **derecha**, su salida. Así cada grabación lleva las dos señales con el mismo reloj, y la ganancia y la fase se miden como cociente entre canales: no importa a qué volumen salga el tono ni cuánto amplifique la entrada (siempre que los dos canales amplifiquen igual).

La entrada de una tarjeta de sonido no es un voltímetro ideal: tiene una impedancia de entrada del orden de 10 kΩ (mira la de la tuya en su ficha técnica; si no la encuentras, mídela como en el capítulo 10). Esos 10 kΩ quedan en paralelo con el condensador de salida del filtro. El paso bajo (1 kΩ y 100 nF, corte en 1592 Hz) con sus márgenes por tolerancias (resistencia ±5 %, condensador ±10 %) y con la carga de la tarjeta:

```python
import cmath
import math

R, C, R_TARJETA = 1e3, 100e-9, 10e3
FRECS = (100, 200, 500, 1000, 1592, 2000, 5000, 10000)

def paso_bajo_db(f, r=R, c=C, carga=None):
    if carga is None:
        h = 1 / (1 + 2j * math.pi * f * r * c)
    else:
        r_th = r * carga / (r + carga)          # Thévenin visto desde la carga
        h = carga / (r + carga) / (1 + 2j * math.pi * f * r_th * c)
    return 20 * math.log10(abs(h))

def margen(f):
    esquinas = [paso_bajo_db(f, R * a, C * b) for a in (0.95, 1.05) for b in (0.9, 1.1)]
    return min(esquinas), max(esquinas)

print("   f (Hz)  nominal   con tolerancias    con la tarjeta")
for f in FRECS:
    bajo, alto = margen(f)
    print(f"{f:9d} {paso_bajo_db(f):7.2f} dB  {bajo:6.2f} a {alto:6.2f}  {paso_bajo_db(f, carga=R_TARJETA):7.2f} dB")
print(f"{paso_bajo_db(1592):.2f} dB")  # => -3.01 dB
print(f"{paso_bajo_db(100, carga=R_TARJETA):.2f} dB")  # => -0.84 dB
r_th = R * R_TARJETA / (R + R_TARJETA)
print(f"{-math.degrees(math.atan(2 * math.pi * 1592 * r_th * C)):.1f}°")  # => -42.3°
```

```text
   f (Hz)  nominal   con tolerancias    con la tarjeta
      100   -0.02 dB   -0.02 a  -0.01    -0.84 dB
      200   -0.07 dB   -0.09 a  -0.05    -0.88 dB
      500   -0.41 dB   -0.54 a  -0.30    -1.17 dB
     1000   -1.45 dB   -1.84 a  -1.10    -2.05 dB
     1592   -3.01 dB   -3.68 a  -2.38    -3.45 dB
     2000   -4.11 dB   -4.92 a  -3.33    -4.45 dB
     5000  -10.36 dB  -11.51 a  -9.15   -10.45 dB
    10000  -16.07 dB  -17.30 a -14.75   -16.09 dB
```

La carga de 10 kΩ baja toda la curva unos 0,8 dB (el divisor de 1 kΩ con 10 kΩ) y mueve el corte hacia arriba. Para el paso banda, la carga es mucho peor, porque su salida sale por una resistencia de 10 kΩ, la misma que la carga:

```spice
Paso banda cargado con la entrada de la tarjeta de sonido
V1 ent 0 dc 0 ac 1
C1 ent a 1u
R1 a 0 1k
R2 a sal 10k
C2 sal 0 1n
Rtarjeta sal 0 10k
.control
ac dec 100 10 100k
meas ac g1k find vdb(sal) at=1k
meas ac gmax max vdb(sal)
let nivel = gmax - 3.0103
meas ac fbaja when vdb(sal)=nivel rise=1
meas ac falta when vdb(sal)=nivel fall=1
print g1k  $ => -6,15 ±0,02
print fbaja  $ => 165,4 Hz ±0,5 %
print falta  $ => 32,2 kHz ±0,5 %
.endc
.end
```

| Medida | Sin carga (simulado) | Con 10 kΩ de tarjeta (simulado) | Margen razonable |
|---|---|---|---|
| Paso bajo, ganancia a 100 Hz | −0,02 dB | −0,84 dB | ±0,3 dB (canales desiguales) |
| Paso bajo, ganancia a 1592 Hz | −3,01 dB | −3,45 dB | ±0,7 dB más lo anterior (tolerancias) |
| Paso bajo, fase a 1592 Hz | −45° | −42,3° | ±5° |
| Paso bajo, ganancia a 10 kHz | −16,07 dB | −16,09 dB | ±1,3 dB |
| Paso banda, ganancia a 1 kHz | −0,13 dB | −6,15 dB | ±0,5 dB |
| Paso banda, corte inferior | 156 Hz | 165 Hz | ±10 % |
| Paso banda, corte superior | 16,2 kHz | 32,2 kHz (fuera del rango útil) | ±10 % |

Por encima de unos 20 kHz, la tarjeta ya no mide (a 48 kHz de muestreo, el límite teórico es 24 kHz, y su filtro antialiasing corta antes, capítulo 20): el corte superior del paso banda cargado no se puede medir con ella.

## Etapa 6: generar los tonos

Un tono por frecuencia, de 3 segundos, en WAV de 16 bits a 48 kHz, como en el capítulo 20. La rampa de 10 ms al principio y al final evita el chasquido que daría arrancar la senoide de golpe:

```python
import math
import struct
import tempfile
import wave
from pathlib import Path

FS = 48_000          # muestras por segundo
AMPLITUD = 0.3       # fracción del fondo de escala: deja margen y no satura

def escribir_tono(ruta, f, segundos=3.0):
    n = int(FS * segundos)
    rampa = int(FS * 0.01)                     # 10 ms de subida y bajada: sin chasquidos
    muestras = bytearray()
    for i in range(n):
        envolvente = min(1.0, i / rampa, (n - 1 - i) / rampa)
        x = AMPLITUD * envolvente * math.sin(2 * math.pi * f * i / FS)
        muestras += struct.pack("<h", round(x * 32767))
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)                       # 16 bits
        w.setframerate(FS)
        w.writeframes(bytes(muestras))

carpeta = Path(tempfile.mkdtemp())             # cámbiala por una tuya para guardarlos
for f in (100, 200, 500, 1000, 1592, 2000, 5000, 10000):
    escribir_tono(carpeta / f"tono-{f}.wav", f)
with wave.open(str(carpeta / "tono-1000.wav")) as w:
    print(w.getnframes(), w.getframerate(), w.getnchannels())  # => 144000 48000 1
print(len(list(carpeta.glob("tono-*.wav"))))  # => 8
```

Reproduce cada tono por la salida y grábalo a la vez en estéreo, por ejemplo con `aplay tono-1000.wav` en una terminal y `arecord -f dat -d 3 grabacion-1000.wav` en otra (`-f dat` es 16 bits, 48 kHz y estéreo). Antes de nada, ajusta los volúmenes con el tono de 1 kHz: que la grabación no sature (ningún valor cerca de ±32767) y que no quede tan baja que el ruido pese.

<details class="ej" markdown="1">
<summary>Pista: comprobar la tarjeta antes que el filtro</summary>

Antes de montar el filtro, conecta la salida directamente a las dos entradas a la vez y graba todos los tonos. La «ganancia» de derecha frente a izquierda debería ser 0 dB y la fase 0° en todas las frecuencias. Lo que salga es el error de tu sistema de medida (canales con ganancias distintas, filtros internos), y lo puedes restar después de cada medida. Es la **calibración**, y es lo que hace cualquier instrumento serio.
</details>

## Etapa 7: medir y construir el Bode

Para cada grabación, la amplitud y la fase del tono en cada canal salen de correlacionar las muestras con un seno y un coseno de esa frecuencia: es una sola componente de la transformada de Fourier, que verás en el libro previsto *Señales y control*. Basta con usar un número entero de ciclos. El código lo comprueba con una grabación sintética, en la que el canal derecho es el izquierdo multiplicado por la H exacta del paso bajo a 1 kHz:

```python
import array
import shutil

def amplitud_fase(x, f, fs=FS):
    """Amplitud y fase (grados) de la componente de frecuencia f, con un número entero de ciclos."""
    ciclos = int(len(x) * f / fs)
    n = round(ciclos * fs / f)
    s = c = 0.0
    for i in range(n):
        angulo = 2 * math.pi * f * i / fs
        s += x[i] * math.sin(angulo)
        c += x[i] * math.cos(angulo)
    return 2 * math.hypot(s, c) / n, math.degrees(math.atan2(c, s))

def leer_estereo(ruta, saltar=0.5):
    with wave.open(str(ruta)) as w:
        assert w.getnchannels() == 2 and w.getsampwidth() == 2
        fs = w.getframerate()
        datos = array.array("h", w.readframes(w.getnframes()))
    inicio = int(saltar * fs) * 2                 # descarta el principio (la rampa, el arranque)
    return datos[inicio::2], datos[inicio + 1::2], fs

def medir(ruta, f):
    izq, der, fs = leer_estereo(ruta)
    a_ent, fase_ent = amplitud_fase(izq, f, fs)
    a_sal, fase_sal = amplitud_fase(der, f, fs)
    fase = (fase_sal - fase_ent + 180) % 360 - 180
    return 20 * math.log10(a_sal / a_ent), fase

# Una «grabación» sintética: el canal derecho es el izquierdo pasado por el paso bajo ideal
f = 1000
h = 1 / (1 + 2j * math.pi * f * 1e3 * 100e-9)
grabacion = bytearray()
for i in range(2 * FS):
    angulo = 2 * math.pi * f * i / FS
    izq = 0.3 * math.sin(angulo)
    der = 0.3 * abs(h) * math.sin(angulo + cmath.phase(h))
    grabacion += struct.pack("<hh", round(izq * 32767), round(der * 32767))
with wave.open(str(carpeta / "grabacion-1000.wav"), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(FS)
    w.writeframes(bytes(grabacion))

ganancia, fase = medir(carpeta / "grabacion-1000.wav", f)
print(f"{ganancia:.2f} dB, {fase:.1f}°")  # => -1.45 dB, -32.1°

shutil.rmtree(carpeta)   # borra los ficheros de este ejemplo; los tuyos, guárdalos
```

Mide todos los tonos con el paso bajo, apunta ganancia y fase y compáralos con la tabla. Dibuja los puntos sobre la curva simulada (con tu `barrido`, añadiendo a la netlist una resistencia de 10 kΩ de la salida a masa para representar la tarjeta): es tu Bode medido. Repite con el paso banda.

<details class="ej" markdown="1">
<summary>Pista: si la fase sale con el signo cambiado o desplazada 180°</summary>

Revisa qué canal es cuál: si grabas la entrada por la derecha y la salida por la izquierda, la ganancia sale con el signo cambiado y la fase también. Un desplazamiento de 180° indica que la tarjeta invierte uno de sus canales o que un cable está al revés; compruébalo con la calibración de la etapa 6.
</details>

## Avería

Montas el paso banda, mides y a 1 kHz te sale −6,2 dB en lugar de los −0,13 dB que daba tu simulador. El corte inferior coincide más o menos (unos 165 Hz) y el superior no lo encuentras. Has comprobado los valores de los componentes con el multímetro y son correctos.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La pista es el número: unos 6 dB es la mitad de la tensión, lo que da un divisor de dos resistencias iguales. La salida del paso banda sale por R2 = 10 kΩ, y la entrada de la tarjeta tiene del orden de 10 kΩ: forman un divisor por 2. La simulación con la carga de la tarjeta (−6,15 dB, corte inferior en 165 Hz, superior en 32 kHz, fuera del alcance de la tarjeta) explica las tres observaciones. No es una avería del filtro, sino del sistema de medida: **el instrumento forma parte del circuito**, como el voltímetro sobre un divisor del capítulo 5.

Qué hacer: o lo tienes en cuenta en la simulación (añade la resistencia de 10 kΩ, como en este capítulo) o rediseñas para que la carga importe poco: divide las resistencias de la segunda etapa por 10 y multiplica el condensador por 10 (1 kΩ y 10 nF, mismo corte), de modo que la salida tenga 1 kΩ frente a los 10 kΩ de la tarjeta. A cambio, la segunda etapa carga más a la primera; con tu simulador puedes comprobar cuánto en un minuto. La solución de verdad es un **seguidor de tensión** con un amplificador operacional, que tiene una impedancia de entrada altísima y de salida casi nula; lo verás en el libro previsto *Electrónica analógica*.
</details>

## Para ir más allá

- **Impedancias**: añade fuentes de corriente (`I1 a b ac 1`) y mide la impedancia de un circuito como la tensión que aparece al inyectarle 1 A.
- **El RLC en resonancia**: busca con `cruce` el ancho de banda del RLC serie de las pruebas y comprueba que Q = f₀/BW (capítulo 23).
- **Más resolución**: automatiza la reproducción y la grabación desde Python con `subprocess` y mide 30 frecuencias en lugar de 8.

## Solución

<details class="ej" markdown="1">
<summary>El simulador en alterna completo</summary>

```python
import cmath
import math
import re

PREFIJOS = {"f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3,
            "k": 1e3, "meg": 1e6, "g": 1e9, "t": 1e12}
NUMERO = re.compile(r"([-+]?\d*\.?\d+(?:e[-+]?\d+)?)(meg|[fpnumkgt])?[a-z]*")


def valor(texto):
    encaje = NUMERO.fullmatch(texto.lower())
    if encaje is None:
        raise ValueError(f"valor ilegible: {texto!r}")
    numero, prefijo = encaje.groups()
    return float(numero) * PREFIJOS.get(prefijo, 1)


def leer_fuente(campos):
    amplitud, fase = 0.0, 0.0
    if "ac" in campos:
        resto = campos[campos.index("ac") + 1:]
        amplitud = valor(resto[0]) if resto else 1.0
        fase = valor(resto[1]) if len(resto) > 1 else 0.0
    return cmath.rect(amplitud, math.radians(fase))


def leer_netlist(texto):
    elementos = []
    for linea in texto.splitlines()[1:]:      # la primera línea es el título
        campos = linea.lower().split()
        if campos and campos[0] in (".control", ".end"):
            break                             # lo que sigue no son elementos
        if not campos or campos[0][0] in "*.":
            continue
        nombre, n1, n2 = campos[:3]
        tipo = nombre[0].upper()
        if tipo in "RCL":
            elementos.append((tipo, nombre, n1, n2, valor(campos[3])))
        elif tipo == "V":
            elementos.append((tipo, nombre, n1, n2, leer_fuente(campos[3:])))
        else:
            raise ValueError(f"elemento desconocido: {nombre}")
    return elementos


def gauss(a, b):
    n = len(b)
    m = [fila[:] + [b[i]] for i, fila in enumerate(a)]
    for col in range(n):
        pivote = max(range(col, n), key=lambda f: abs(m[f][col]))
        if abs(m[pivote][col]) < 1e-18:
            raise ValueError("matriz singular: ¿nodo flotante o fuentes en paralelo?")
        m[col], m[pivote] = m[pivote], m[col]
        for f in range(col + 1, n):
            factor = m[f][col] / m[col][col]
            for c in range(col, n + 1):
                m[f][c] -= factor * m[col][c]
    x = [0j] * n
    for f in range(n - 1, -1, -1):
        x[f] = (m[f][n] - sum(m[f][c] * x[c] for c in range(f + 1, n))) / m[f][f]
    return x


def admitancia(tipo, v, w):
    return {"R": 1 / v, "C": 1j * w * v, "L": 1 / (1j * w * v)}[tipo]


def resolver_ac(elementos, f):
    w = 2 * math.pi * f
    nodos = sorted({n for e in elementos for n in e[2:4]} - {"0"})
    indice = {n: i for i, n in enumerate(nodos)}
    fuentes = [e for e in elementos if e[0] == "V"]
    tam = len(nodos) + len(fuentes)
    a = [[0j] * tam for _ in range(tam)]
    b = [0j] * tam
    for tipo, _, n1, n2, v in elementos:
        if tipo == "V":
            continue
        y = admitancia(tipo, v, w)
        for p, sp in ((n1, 1), (n2, -1)):
            for q, sq in ((n1, 1), (n2, -1)):
                if p != "0" and q != "0":
                    a[indice[p]][indice[q]] += sp * sq * y
    for k, (_, _, n1, n2, v) in enumerate(fuentes):
        fila = len(nodos) + k
        for n, s in ((n1, 1), (n2, -1)):
            if n != "0":
                a[indice[n]][fila] += s
                a[fila][indice[n]] += s
        b[fila] = v
    x = gauss(a, b)
    return {"0": 0j} | {n: x[indice[n]] for n in nodos}


def frecuencias(f_ini, f_fin, por_decada):
    pasos = round(math.log10(f_fin / f_ini) * por_decada)
    return [f_ini * 10 ** (i / por_decada) for i in range(pasos + 1)]


def respuesta(elementos, nodo, f):
    entrada = next(e[4] for e in elementos if e[0] == "V")
    return resolver_ac(elementos, f)[nodo] / entrada


def barrido(texto, nodo, f_ini, f_fin, por_decada=10):
    elementos = leer_netlist(texto)
    filas = []
    for f in frecuencias(f_ini, f_fin, por_decada):
        h = respuesta(elementos, nodo, f)
        filas.append((f, 20 * math.log10(abs(h)), math.degrees(cmath.phase(h))))
    return filas


def cruce(texto, nodo, f_a, f_b, nivel_db):
    elementos = leer_netlist(texto)

    def exceso(f):
        return 20 * math.log10(abs(respuesta(elementos, nodo, f))) - nivel_db

    e_a = exceso(f_a)
    if e_a * exceso(f_b) > 0:
        raise ValueError("la ganancia no cruza ese nivel en el intervalo")
    for _ in range(60):
        f_m = math.sqrt(f_a * f_b)
        e_m = exceso(f_m)
        if e_a * e_m <= 0:
            f_b = f_m
        else:
            f_a, e_a = f_m, e_m
    return math.sqrt(f_a * f_b)


print(comprobar(valor, leer_netlist, resolver_ac, barrido, cruce))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **El MNA no cambia**: comparado con el del capítulo 11, solo cambia la función `admitancia`. Es la gracia de los fasores (capítulo 21): convierten las derivadas en multiplicaciones por jω y la alterna en un problema de continua con complejos.
- **Las bobinas en continua**: `admitancia` divide por jωL, así que `resolver_ac` no acepta f = 0. Es correcto: a 0 Hz una bobina es un cortocircuito y un condensador un circuito abierto, y eso es el análisis de continua del capítulo 11.
- **El pivoteo compara módulos** con `abs`: con admitancias de órdenes de magnitud muy distintos evita dividir por números pequeños que amplifican el redondeo.
- **La parte de mesa**: si tus medidas están dentro de los márgenes de la tabla, el filtro y el sistema de medida se comportan como el modelo. Las diferencias que quedan se explican por las tolerancias reales de tus componentes (si los mediste, mételos en la netlist y verás cómo se acerca la curva), por la diferencia entre los dos canales de la tarjeta (la calibración de la etapa 6 la quita) y por la impedancia de entrada de la tarjeta, que no es exactamente 10 kΩ ni puramente resistiva.
</details>

## Lo que ya sabes hacer

Has llegado al final de *Circuitos*. Lo que tienes ahora en la mano:

- **Medir con criterio**: tensión, corriente y resistencia con el multímetro, sabiendo qué error introduce el instrumento y por qué (capítulos 5, 7 y este).
- **Analizar cualquier circuito lineal**: Kirchhoff, divisores, análisis nodal, Thévenin, y un simulador propio que resuelve continua, transitorios y alterna (capítulos 7 a 11, 17 y este).
- **Entender el tiempo y la frecuencia**: condensadores y bobinas, constantes de tiempo, oscilaciones, fasores, impedancia, filtros y resonancia (partes III y IV).
- **Dar los primeros pasos con semiconductores**: diodos, LED, rectificadores y transistores como interruptor, con sus protecciones (capítulos 25 a 27).
- **Diagnosticar**: cada capítulo te ha puesto delante una avería, y el método es siempre el mismo: medir, comparar con lo que debería haber y razonar qué explica la diferencia.

El siguiente libro de la serie, *Electrónica digital y microcontroladores*, cambia el pulsador del capítulo 27 por un programa en C: puertas lógicas en chips reales, microcontroladores, interrupciones, temporizadores, el ADC que leerá los sensores del capítulo 12 y los buses con los que hablan los circuitos integrados. Si quieres consolidar lo de este libro antes, ahora es buen momento para el curso *Circuits and Electronics* (6.002) del MIT en OpenCourseWare, que cubre con más matemáticas casi todo lo que has visto aquí, y para tener a mano *Practical Electronics for Inventors* como consulta mientras montas.
