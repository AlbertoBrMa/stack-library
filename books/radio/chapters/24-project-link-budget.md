# Proyecto de mesa final: presupuesto de enlace, del modelo a la medida

Este es el proyecto que cierra el libro. Vas a usar dos placas del proyecto anterior, cada una con su SX1276 y su antena de 868 MHz, y a medir la intensidad con la que una recibe a la otra a distintas distancias. Antes de salir, calcularás con Python qué debería llegar, con su margen. Después saldrás a medir, compararás lo medido con lo calculado y averiguarás qué es lo que no encaja: la antena, la altura, el obstáculo o el modelo. El resultado no es un número bonito, sino saber cuál de tus suposiciones era la mala.

Repasa el presupuesto de enlace del capítulo 2 de este libro (dB, dBm, e.r.p. y e.i.r.p.), la sensibilidad y el ruido del capítulo 15, las antenas del capítulo 21 y la normativa del capítulo 22. Para la propagación, el capítulo 27 de *Electromagnetismo y ondas* explica la fórmula de Friis y el enlace entre antenas; el 26 explica el campo radiado.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. El presupuesto son unas pocas líneas de Python, y lo que cuenta es que las escribas tú y veas por qué cada término está ahí. Las pistas están plegadas.

    **Seguridad y normativa**: alimenta las placas con pilas o USB; nada se conecta a la red. **No transmitas sin antena**. La potencia es de 14 dBm, dentro del límite de la subbanda (capítulo 22 de este libro). Con SF 12, el 1 % de ciclo exige un mensaje cada 132 s como mínimo, y las pruebas lo cumplen igual que el sensor: transmite cada 140 s. No hagas pruebas cerca de servicios de emergencia ni de instalaciones sensibles, y no toques una antena mientras transmite.

## Lo que necesitas

- **Dos placas del proyecto de mesa anterior** (capítulo 23), con su SX1276 de 868 MHz, cada una con su antena de cuarto de onda o de chip, adaptada a 50 Ω. Si cambias de antena, cambia el presupuesto.
- **Una pila o una batería USB** para cada placa, y un ordenador o un teléfono para leer el RSSI por USB-serie.
- **Medidas de distancia**: una cinta de 50 m o una aplicación de mapas con GPS. La altura de las antenas, con una regla, sobre la hierba o el suelo.
- **Un sitio para las pruebas**: un campo o un parque llano, sin edificios entre las dos placas, y otro en interior (un pasillo largo) para comparar.
- Opcional: un analizador de espectros o un SDR (capítulo 19) para ver la portadora, y el medidor de la batería.

## Las medidas esperadas

Las cifras de esta sección son **calculadas** con el modelo de espacio libre del capítulo 27 de *Electromagnetismo y ondas*, con 14 dBm de salida, 2 dBi en cada antena y 868 MHz. Ninguna está medida: es lo que tu medida tiene que comparar. La fórmula de la pérdida en el espacio libre es `32,44 + 20 log10(d_km) + 20 log10(f_MHz)`:

```python
import math


def fspl_db(d_m, f_mhz):
    return 32.44 + 20 * math.log10(d_m / 1000) + 20 * math.log10(f_mhz)


def presupuesto(d_m, p_dbm=14.0, g_tx=2.0, g_rx=2.0, f_mhz=868.0, perdidas=0.0):
    return p_dbm + g_tx + g_rx - fspl_db(d_m, f_mhz) - perdidas


print(round(presupuesto(10), 1))  # => -33.2
print(round(presupuesto(100), 1))  # => -53.2
print(round(presupuesto(1000), 1))  # => -73.2
```

El margen es lo que sobra sobre la sensibilidad (capítulo 15): con SF 12, −137 dBm; con SF 7, −125 dBm.

```python
print(round(presupuesto(10) + 137, 1))  # => 103.8
print(round(presupuesto(100) + 137, 1))  # => 83.8
print(round(presupuesto(1000) + 137, 1))  # => 63.8
print(round(presupuesto(1000) + 125, 1))  # => 51.8
```

Así, a 1 km en campo libre, el margen con SF 12 es de 63,8 dB. Es enorme, y por eso mismo el modelo engaña: con ese margen, el alcance del modelo es de unos 1500 km (la distancia a la que el margen se hace cero), algo que ningún enlace de este tipo hace en la práctica. El terreno, los edificios, la vegetación, la curvatura de la Tierra y el suelo cerca de las antenas recortan ese número en órdenes de magnitud.

```python
print(round(10 ** ((14 + 2 + 2 + 137 - 32.44 - 20 * math.log10(868)) / 20)))  # => 1547
```

El modelo de espacio libre supone que no hay suelo. Con las dos antenas a 1,5 m sobre el suelo, la onda reflejada por el suelo suma una segunda contribución a partir de una distancia de cruce `4 h1 h2 / λ`, y a partir de ahí la pérdida crece como 40 log10(d):

```python
lam = 299_792_458 / 868e6
print(round(4 * 1.5 * 1.5 / lam, 1))  # => 26.1
pl_dos_rayos = 40 * math.log10(100) - 20 * math.log10(1.5 * 1.5)
print(round(pl_dos_rayos - fspl_db(100, 868), 1))  # => 1.7
```

A 100 m, el modelo de dos rayos añade 1,7 dB de pérdida respecto al espacio libre, y el suelo, como ves, no cambia mucho el resultado. Lo que cambia es la pendiente: a partir de 26 m, la pérdida sube unos 12 dB por cada vez que se duplica la distancia, y no 6 dB.

Con el RSSI del chip, el valor leído es `RegRssiValue` y la intensidad es `RSSI = −157 + RegRssiValue` (en la entrada de alta frecuencia, que es la que se usa a 868 MHz, según la hoja de datos). Por tanto, un −53 dBm se lee como 104 en el registro:

```python
print(-157 + 104)  # => -53
```

La tabla resume lo que debes encontrar:

| Distancia | Pérdida en espacio libre | Potencia recibida | Margen con SF 12 | Margen con SF 7 |
|---|---|---|---|---|
| 10 m | 51,2 dB | −33,2 dBm | 103,8 dB | 91,8 dB |
| 100 m | 71,2 dB | −53,2 dBm | 83,8 dB | 71,8 dB |
| 1 km | 91,2 dB | −73,2 dBm | 63,8 dB | 51,8 dB |

Espera, en un campo abierto y con antenas en el mismo plano, una diferencia de hasta ±6 dB respecto a la tabla: la tolerancia de cada antena (±2 dB) y las de la orientación y la altura bastan para explicarla. Una diferencia mayor es la señal de algo que el modelo no ve.

## Etapa 1: el presupuesto en tu hoja

Escribe la función `presupuesto` y sus términos sin mirar la tabla. Pon, además, dos pérdidas: el cable o el conector (si los usas) y una pérdida de polarización (si las antenas no están en el mismo plano: una vertical y otra horizontal pierden mucho). Calcula el margen con SF 12 y con SF 7 para tres distancias: 10 m, 100 m y 1 km.

<details class="ej" markdown="1">
<summary>Pista: los términos del presupuesto</summary>

El presupuesto es una suma de dB: potencia de salida, más ganancia del transmisor, más ganancia del receptor, menos pérdida en el espacio libre, menos pérdidas adicionales. Las ganancias y pérdidas se suman en dB porque son factores que se multiplican en lineal. La potencia que llega se compara con la sensibilidad, y la diferencia es el margen.

</details>

## Etapa 2: medir el RSSI a 10 m y a 100 m

Pon las dos placas a 1,5 m del suelo, con las antenas en la misma orientación (las dos verticales), y transmite con SF 12 un mensaje cada 140 s. En el receptor, lee el RSSI del último paquete recibido y convierte la lectura con `−157 + RegRssiValue`. Repite a 10 m y a 100 m. Anota la altura, la orientación y el día: el RSSI de un enlace de intemperie cambia con la humedad y con el viento que mueve la hierba.

<details class="ej" markdown="1">
<summary>Pista: el RSSI del paquete, no el de la portadora</summary>

El registro de RSSI del paquete (`RegPktRssiValue`) mide la intensidad del paquete recibido, y el de RSSI general (`RegRssiValue`) la de la banda en ese instante. Para comparar con el presupuesto, usa el del paquete, con la misma fórmula, y ten en cuenta que con SNR negativa, la hoja de datos suma a la lectura el 25 % de la SNR (`PacketSnr × 0,25`).

</details>

## Etapa 3: comparar y explicar la diferencia

Pon en una columna lo medido y en otra lo calculado, y calcula la diferencia en cada distancia. Si la diferencia es de unos pocos dB, el modelo sirve. Si es mayor, busca la causa en la lista de la avería, en el orden en que la ves: antena, orientación, altura, obstáculo, cable. Anota cada cambio con su efecto esperado antes de hacerlo.

## Etapa 4: el alcance real con SF 12

Aléjate con las placas hasta que el receptor deje de recibir paquetes con SF 12. La distancia en la que la última recepción es válida define tu alcance real. Compara ese valor con el de la tabla: con un margen de 63,8 dB a 1 km, el alcance de espacio libre es de cientos de kilómetros, y el tuyo, de unos cientos de metros o de un kilómetro si hay campo abierto. La diferencia entre ambas cifras es la lección del proyecto: el alcance de un enlace lo marca el terreno y la antena, no la potencia de la hoja de datos.

## Avería

**Síntoma**: a 100 m, con las dos placas en campo abierto, el RSSI medido es de −75 dBm, 22 dB por debajo de los −53,2 dBm del modelo. El enlace funciona, pero con menos margen del que esperabas. A 10 m, el RSSI medido es de −50 dBm, unos 17 dB por encima del modelo de espacio libre, que a esa distancia hace −33,2 dBm.

**Medidas**: una antena de las dos está horizontal y la otra vertical; el cable que va a la antena de una placa tiene un conector de mala calidad. A 10 m, el resultado es mayor de lo esperado, algo que no sale del modelo de espacio libre.

```python
print(round(-75 - presupuesto(100), 1))  # => -21.8
```

**Diagnóstico**: la diferencia de 22 dB a 100 m es del orden de la pérdida por polarización cruzada, que puede ser de 20 dB o más entre una antena vertical y una horizontal. Gira una placa 90° y repite la medida: si el RSSI sube unos 20 dB, el problema era la orientación. El resultado de 10 m, por encima del modelo, no lo explica la polarización: lo explica el suelo cercano y las reflexiones, que suman potencia en algunos puntos. Eso se ve en el modelo de dos rayos: el suelo suma o resta potencia según la distancia, y produce máximos y mínimos.

<details class="ej" markdown="1">
<summary>Solución de la avería</summary>

La antena horizontal recibe de la vertical solo lo que tiene de componente horizontal: casi nada en campo abierto, y la diferencia típica es de unos 20 dB. Al girar una placa 90°, las dos quedan en el mismo plano, y el RSSI sube hacia el valor del modelo, con la tolerancia de ±6 dB de la tabla. La diferencia de 17 dB a 10 m sobre el modelo de espacio libre no se explica por la antena: la explica el suelo y las reflexiones cercanas, que a 10 m suman potencia de forma irregular. Por eso la regla es medir a varias alturas y orientaciones antes de sacar una conclusión sobre el modelo.

</details>

## Para ir más allá

- **Mide con el analizador vectorial.** Con un NanoVNA (capítulo 9), mide el S11 de la antena a 868 MHz y calcula su pérdida de desadaptación: si es de 3 dB o más, esa pérdida es la primera de tu lista.
- **Compara SF 7 y SF 12 a la misma distancia.** La diferencia de margen debe ser de unos 12 dB (137 − 125), y se nota en la tasa de paquetes perdidos antes que en el RSSI.
- **Un obstáculo.** Pon una pared o un árbol entre las placas y mide la pérdida adicional. Compara con la zona de Fresnel del capítulo 27 de *Electromagnetismo y ondas*.
- **El presupuesto de otra banda.** Recalcula con 433,92 MHz (la longitud de onda es el doble y la pérdida de espacio libre, 6 dB menos) y con las potencias de la tabla del capítulo 22. Lo que cambia es el alcance y el ciclo, no la física.

## Resumen

- El presupuesto de enlace es una suma de dB: potencia, ganancias, pérdida en el espacio libre y pérdidas adicionales, comparada con la sensibilidad.
- A 868 MHz, la pérdida de espacio libre es 51,2 dB a 10 m, 71,2 dB a 100 m y 91,2 dB a 1 km.
- El margen con SF 12 (−137 dBm) es de 63,8 dB a 1 km en campo libre: un número que el terreno consume casi entero.
- El RSSI se lee con `−157 + RegRssiValue`, y −53 dBm es el valor 104 en el registro.
- Una diferencia de 22 dB a 100 m suele ser una antena girada; una de 17 dB a 10 m, suelo y reflexiones.
- El alcance real se mide, no se calcula: el modelo da el techo, el campo da el suelo.

## Ejercicios

1. **Comprensión.** Con SF 9 (sensibilidad de −131 dBm), ¿cuál es el margen a 500 m en campo libre a 868 MHz, con las mismas antenas y potencia que en el texto?

<details class="ej" markdown="1">
<summary>Solución</summary>

La pérdida a 500 m es 32,44 + 20 log10(0,5) + 20 log10(868) = 85,2 dB. La potencia recibida es 14 + 2 + 2 − 85,2 = −67,2 dBm, y el margen, −67,2 + 131 = 63,8 dB. Es el mismo margen que a 1 km con SF 12: la mitad de distancia gana 6 dB, y pasar de SF 12 a SF 9 cuesta 6 dB de sensibilidad. El presupuesto muestra que la velocidad y la distancia son dos caras de la misma moneda.

</details>

2. **Práctico.** ¿A qué distancia se agota el margen con SF 7 (−125 dBm) en campo libre?

<details class="ej" markdown="1">
<summary>Solución</summary>

El margen es cero cuando la pérdida en el espacio libre iguala 14 + 2 + 2 + 125 = 143 dB. Despejando, 20 log10(d_km) = 143 − 32,44 − 58,77 = 51,79, así que d = 10^(51,79/20) ≈ 389 km. Es el cálculo de siempre y da un número absurdo para un enlace real, porque el terreno y la curvatura lo recortan de forma radical. El ejercicio sirve para aprender a leer el resultado: el modelo da el techo, no el alcance.

</details>

3. **Conectado con un caso real.** El transmisor usa un hilo de 0 dBi en lugar de una antena de 2 dBi, y hay 1 dB de cable en cada extremo. ¿Cuánto margen queda a 1 km con SF 12?

<details class="ej" markdown="1">
<summary>Solución</summary>

La potencia es 14 + 0 + 2 − 1 − 1 − 91,2 = −77,2 dBm, y el margen con −137 dBm de sensibilidad es 59,8 dB. Han costado 4 dB: 2 de la antena del transmisor y 2 de los cables. Sigue siendo mucho margen, pero en el campo el margen se consume rápido, por eso el presupuesto se escribe con cada pérdida en su línea y no como un número redondo.

</details>

## Solución

<details class="ej" markdown="1">
<summary>Solución completa del proyecto</summary>

El presupuesto, las cifras de la tabla y la comprobación de la avería están en los bloques de la sección de medidas esperadas, con los valores que el programa imprime. La solución del proyecto consiste en que tus medidas y tu tabla de diferencias coincidan con esos valores dentro de la tolerancia de ±6 dB, o en que expliques, con una de las causas de la avería, por qué no coinciden.

```python
import math


def fspl_db(d_m, f_mhz):
    return 32.44 + 20 * math.log10(d_m / 1000) + 20 * math.log10(f_mhz)


def presupuesto(d_m, p_dbm=14.0, g_tx=2.0, g_rx=2.0, f_mhz=868.0, perdidas=0.0):
    return p_dbm + g_tx + g_rx - fspl_db(d_m, f_mhz) - perdidas


def comprobar_presupuesto():
    assert round(presupuesto(10), 1) == -33.2
    assert round(presupuesto(100), 1) == -53.2
    assert round(presupuesto(1000), 1) == -73.2
    assert round(presupuesto(1000) + 137, 1) == 63.8
    assert round(presupuesto(100) + 125, 1) == 71.8
    assert -157 + 104 == -53
    return "el presupuesto coincide con el modelo"


print(comprobar_presupuesto())  # => el presupuesto coincide con el modelo
```

</details>

**Detalles que merece la pena mirar.** El margen de 63,8 dB es el que la tabla de la hoja de datos hace posible, y el alcance que prometen muchos fabricantes sale de ese mismo número, con el modelo de espacio libre y sin terreno. Por eso el alcance comercial es una cifra de campo abierto y de antena alta, y la tuya, en un barrio, será otra. El presupuesto no es una promesa sino una herramienta: sirve para decidir cuánto margen necesitas para tu caso (por ejemplo, 20 dB para un obstáculo y 10 dB para la lluvia y el envejecimiento) y para saber, con números, qué cambiarías si no te llega.
