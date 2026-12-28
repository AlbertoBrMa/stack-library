# La caída de tensión

El capítulo 6 eligió secciones para que el cable no se caliente. Pero un cable que no se calienta puede seguir siendo demasiado fino: si es largo, su resistencia se come una parte de la tensión, y al final del circuito llegan 215 V en lugar de 230. La lavadora tarda más en calentar el agua, el motor de un compresor arranca con esfuerzo y algún equipo electrónico se reinicia cuando arranca otro. Ningún cable se quema, ninguna protección dispara: la avería es silenciosa, y por eso el REBT pone límites a la **caída de tensión**.

Al terminar entenderás de dónde sale la fórmula de la caída de tensión (y cuándo deja de valer), qué límites pone el reglamento a cada tramo de la instalación y cómo se reparten, y elegirás con ellos la derivación individual y las longitudes de los circuitos de la vivienda de referencia, que se usarán en el resto del libro. También verás que la «tensión que llega» depende de cómo se porta la carga, algo que la fórmula del reglamento no cuenta.

## De dónde sale la fórmula

Un tramo de cable es una impedancia en serie: una resistencia R y, en menor medida, una reactancia X (la inductancia del bucle que forman la ida y la vuelta). Si por él pasa una corriente I con un desfase φ respecto a la tensión del final, la tensión del principio es la del final más la caída en la impedancia, sumadas como fasores:

**U1 = U2 + (R + jX)·I**

La GUÍA-BT-ANEXO 2 (la guía técnica del Ministerio para el cálculo de caídas de tensión, edición de febrero de 2026) dibuja el diagrama de fasores y hace una observación: el ángulo entre U1 y U2 es tan pequeño que la diferencia de **módulos** coincide, en la práctica, con la proyección de la caída sobre U2:

**ΔU = U1 − U2 ≈ R·I·cos φ + X·I·sen φ**

![Diagrama de fasores de una línea, con los ángulos exagerados para que se vean. Un fasor horizontal U2, la tensión al final de la línea; la corriente I retrasada un ángulo fi por debajo de él. Desde la punta de U2 salen, encadenados, el fasor R por I, paralelo a la corriente, y el fasor jX por I, perpendicular a ella, que acaban en la punta de U1, la tensión al principio. Una línea discontinua baja desde la punta de U1 hasta la prolongación horizontal de U2: la proyección. El tramo horizontal entre las puntas de U2 y la proyección, en trazo grueso, está marcado como R I cos fi más X I sen fi, la caída de tensión aproximada. Un arco discontinuo con centro en el origen lleva la punta de U1 hasta el eje: cae apenas un poco más allá de la proyección, y un rótulo explica que esa diferencia es el error de la aproximación.](figures/07-drop-phasor.svg "La caída de tensión es casi exactamente la proyección de la caída en la impedancia")

Puedes comprobar cuánto se pierde con la aproximación. La línea de baja tensión de la calle de la vivienda de referencia (capítulo 3) son 150 m de aluminio de 240 mm², con 0,160 Ω/km de resistencia a 90 °C y 0,085 Ω/km de reactancia por conductor. Con 200 A por fase y un factor de potencia de 0,9:

```python
import cmath
import math

u2 = 230.0                                       # V fase-neutro al final
phi = math.acos(0.9)
i = 200 * cmath.exp(-1j * phi)                   # la corriente, retrasada φ respecto a U2
z = complex(0.160, 0.085) * 0.150                # Ω de un conductor de fase en 150 m
u1 = u2 + z * i
exacta = abs(u1) - u2
aproximada = abs(i) * (z.real * math.cos(phi) + z.imag * math.sin(phi))
print(round(exacta, 4), round(aproximada, 4), round(math.degrees(cmath.phase(u1)), 3))  # => 5.4316 5.4315 0.049
```

Una décima de milivoltio de diferencia en cinco voltios, con un ángulo de 0,05°. En baja tensión, la fórmula aproximada es exacta a todos los efectos. (En trifásico equilibrado el neutro no lleva corriente, así que esa es la caída de una fase; en monofásico, la corriente vuelve por el neutro y la caída es el doble.)

Dos consecuencias de la fórmula:

- Con **cos φ = 1** desaparece el término de la reactancia y la caída es la máxima para una corriente dada si R pesa más que X, que es lo normal en cables de vivienda. Por eso la guía calcula los circuitos con cos φ = 1: es el caso más desfavorable.
- La reactancia de un cable apenas depende de la sección (unos 0,08–0,1 Ω/km en BT), mientras que la resistencia baja con ella. En secciones pequeñas X es despreciable; la guía la desprecia hasta 120 mm² y, en las redes trenzadas aéreas, propone tomar X = 0,1 Ω/km. En la línea de 240 mm² de la calle ya no es despreciable: 0,085 frente a 0,160.

## Las fórmulas de la guía

Escribiendo la corriente en función de la potencia transportada (P = U·I·cos φ en monofásico, P = √3·U·I·cos φ en trifásico), la guía llega a sus fórmulas [4] y [5]:

- Trifásico: **ΔU = (R + X·tan φ)·P/U**, con U = 400 V, y ΔU la caída de tensión de línea (entre fases).
- Monofásico: **ΔU = 2·(R + X·tan φ)·P/U**, con U = 230 V; el 2 son la ida y la vuelta.

donde R y X son las del conductor de fase en toda la longitud del tramo. Si además se desprecia X y se escribe R = L/(γ·S), con γ la **conductividad** (el inverso de la resistividad), se despeja la sección mínima para una caída admisible e (en voltios): S = P·L/(γ·e·U) en trifásico y **S = 2·P·L/(γ·e·U)** en monofásico, las fórmulas [15] y [16]. La conductividad depende de la temperatura del conductor; la tabla 3 de la guía da:

| γ (m/(Ω·mm²)) | 20 °C | 70 °C | 90 °C |
|---|---|---|---|
| Cobre | 56 | 48 | 44 |
| Aluminio | 35 | 30 | 28 |

Con eso ya puedes reproducir los ejemplos de la guía. El suyo de una derivación individual de electrificación elevada (40 A, 9200 W, 1 % de caída admisible, conductores de PVC a 70 °C) para tres longitudes:

```python
def seccion_mono(p, longitud, gamma, e_pct, u=230.0):
    """Sección mínima (mm²) por caída de tensión en monofásico: fórmula [16] de la guía."""
    return 2 * p * longitud / (gamma * e_pct / 100 * u * u)

def caida_mono_pct(i, longitud, seccion, rho, u=230.0):
    """Caída (%) de un tramo monofásico con cos φ = 1 y resistividad rho (Ω·mm²/m)."""
    return 2 * longitud * i * rho / seccion / u * 100

print([round(seccion_mono(9200, l, 48, 1), 2) for l in (10, 22, 35)])  # => [7.25, 15.94, 25.36]
```

Los mismos 7,2, 15,9 y 25,3 mm² de la guía (que trunca la segunda cifra decimal), que se convierten en 10, 16 y 35 mm²: las secciones comerciales inmediatamente superiores.

## Los límites del reglamento

El REBT no pone un límite único: reparte la caída entre los tramos de la instalación, y cada ITC fija el suyo. Todos son porcentajes de la tensión nominal (230 V en monofásico, 400 V en trifásico):

| Tramo | Límite | Dónde |
|---|---|---|
| Línea general de alimentación (edificios con contadores centralizados) | 0,5 % (totalmente centralizados) o 1 % (en varios lugares) | ITC-BT-14 |
| Derivación individual | 1 % (contadores totalmente centralizados), 0,5 % (en varios lugares), **1,5 %** (único usuario sin línea general de alimentación) | ITC-BT-15, 3 b) |
| Circuitos interiores de una vivienda | **3 %** | ITC-BT-19, 2.2.2, e ITC-BT-25, 3 |
| Circuitos de otras instalaciones interiores | 3 % alumbrado, 5 % los demás usos | ITC-BT-19, 2.2.2 |
| Circuito de un punto de recarga de vehículo eléctrico | 5 % desde el origen del circuito | ITC-BT-52 |

(Ojo con la derivación individual: el límite es más estricto, 0,5 %, cuando los contadores están en varios lugares, porque entonces la línea general de alimentación, que llega a cada centralización, se lleva el 1 %.) Lo que pasa antes de la caja general de protección es cosa de la distribuidora, que se lo reparte en su red para que en esa caja la tensión quede dentro de los márgenes reglamentarios: la norma particular de e-distribución (NRZ002, apartado 6) pide que a la caja general de protección no llegue menos del 93 % ni más del 107 % de la tensión nominal.

Dos frases del reglamento cambian mucho el cálculo. La ITC-BT-25 dice cómo calcular la caída de los circuitos de una vivienda: «para una intensidad de funcionamiento del circuito igual a la intensidad nominal del interruptor automático de dicho circuito y para una distancia correspondiente a la del punto de utilización más alejado del origen de la instalación interior». No hace falta saber qué se enchufará: se supone el circuito cargado hasta su automático, y toda la carga al final. Es pesimista, y a propósito.

La otra está en la ITC-BT-19 y en la ITC-BT-25: la caída «podrá compensarse entre la de la instalación interior y la de las derivaciones individuales, de forma que la caída de tensión total sea inferior a la suma de los valores límite especificados para ambas». En una vivienda unifamiliar con caja de protección y medida, 1,5 % + 3 % = 4,5 %: un circuito interior puede pasar del 3 % si la derivación individual cae menos del 1,5 % y la suma no llega al 4,5 %.

![Gráfica del perfil de tensión desde la caja de protección y medida de la vivienda de referencia hasta el final de dos circuitos, con la distancia de 0 a 50 metros en horizontal y la tensión en porcentaje de 230 voltios en vertical, de 94 a 100 %. De 0 a 20 metros, la derivación individual de 16 milímetros cuadrados con 40 amperios baja la tensión del 100 al 99,0 %, por encima de la línea discontinua del límite de la derivación, 98,5 %. Desde ahí salen dos rectas: la del circuito C7 de tomas, de 4 milímetros cuadrados y 30 metros con 16 amperios, que acaba en el 96,8 %; y la del circuito C6 de iluminación, de 1,5 milímetros cuadrados y 28 metros con 10 amperios, que acaba en el 95,6 %, por debajo de la línea del 3 % del circuito pero por encima de la línea del límite total, 95,5 %, gracias a la compensación con la derivación individual.](figures/07-voltage-profile.svg "Del contador al último enchufe: la derivación cae poco y deja sitio a los circuitos largos")

## La derivación individual de la vivienda

La vivienda de referencia (capítulo 4) es una unifamiliar con electrificación elevada: 9200 W a 230 V, interruptor general de 40 A. Su caja de protección y medida está en la linde de la parcela y la derivación individual va enterrada bajo tubo hasta el cuadro general, 20 m. Al ir en un tubo enterrado, la ITC-BT-15 pide cables de 0,6/1 kV; el libro usa un RZ1-K (AS) de cobre, con aislamiento de XLPE, que es el habitual. Es un suministro de un único usuario sin línea general de alimentación: el límite es el 1,5 %. La sección mínima de la ITC-BT-15 es 6 mm².

La duda es qué conductividad usar, y es la que decide la sección:

```python
for gamma in (48, 44):
    print(gamma, round(seccion_mono(9200, 20, gamma, 1.5), 2))
```

```text
48 9.66
44 10.54
```

Con γ = 48 (cobre a 70 °C) basta 10 mm²; con γ = 44 (cobre a 90 °C) hacen falta 16 mm². La guía es clara en el criterio: la conductividad corresponde a la temperatura del conductor, y en el método simplificado se toma la **máxima de servicio de su aislamiento**, 70 °C para los termoplásticos y 90 °C para los termoestables. El RZ1-K es de XLPE, termoestable: γ = 44, y la sección por el método simplificado es **16 mm²**. Los ejemplos de la guía usan γ = 48 porque sus derivaciones son de cables termoplásticos.

El método simplificado supone el conductor a su temperatura máxima, y con 40 A un conductor que admite 100 A está muy lejos de ella. La guía propone también un cálculo más fino (su ejemplo 1): estimar la temperatura real con **T = T0 + (Tmáx − T0)·(I/Imáx)²** (la forma del régimen permanente del capítulo 6, sin la variación de R) y calcular la resistividad a esa temperatura. Para el tubo enterrado, T0 = 25 °C y las Iz de la tabla D de la GUÍA-BT-19 (77 A en 10 mm², 100 A en 16 mm²):

```python
for s, iz in ((10, 77), (16, 100)):
    t = 25 + (90 - 25) * (40 / iz) ** 2
    rho = 0.018 * (1 + 0.00392 * (t - 20))
    print(s, round(t, 1), round(caida_mono_pct(40, 20, s, rho), 2), round(caida_mono_pct(40, 20, s, 1 / 44), 2))
```

```text
10 42.5 1.36 1.58
16 35.4 0.83 0.99
```

Con la temperatura real, 10 mm² cumpliría por poco (1,36 % frente al 1,5 %); con el método simplificado, no (1,58 %). La guía admite los dos métodos, así que 10 mm² se podría justificar con el detallado. El libro elige **16 mm²** por dos razones: es lo que da el método simplificado con la conductividad correcta, el que usará cualquiera que revise la memoria, y deja margen para compensar la caída de los circuitos interiores largos, que es lo que necesita la vivienda, como vas a ver. El coste de pasar de 10 a 16 mm² en 20 m de cable es pequeño frente a lo que cuesta abrir una zanja otra vez. La derivación queda: **RZ1-K (AS) 0,6/1 kV de 2×16 mm² + protección de 16 mm²**, con 0,99 % de caída por el método simplificado (el 1,0 % de las figuras).

!!! nota "El hilo de mando"
    La ITC-BT-15 pide que cada derivación individual lleve un hilo de mando de 1,5 mm², de color rojo, para cambiar de tarifa. La ITC-BT-16 exime de él a las derivaciones que salen de contadores inteligentes con telegestión en una centralización; en una caja de protección y medida individual, como la de la vivienda, el libro lo mantiene, como hacen las normas de las distribuidoras.

## Los circuitos de la vivienda

Los circuitos interiores (ITC-BT-25, tabla 1) tienen secciones mínimas por calentamiento; falta comprobar la caída con la In de su automático y la longitud hasta el punto más alejado, con cobre a 70 °C (H07Z1-K, termoplástico: γ = 48, ρ = 0,021). Las longitudes son las del recorrido real del cable desde el cuadro general, en una casa de dos plantas de 12 × 8 m; las fija este capítulo para el resto del libro:

```python
CIRCUITOS = {   # nombre: (automático en A, sección en mm², longitud en m)
    "C1": (10, 1.5, 22), "C2": (16, 2.5, 24), "C3": (25, 6, 12), "C4": (20, 4, 16),
    "C5": (16, 2.5, 18), "C6": (10, 1.5, 28), "C7": (16, 2.5, 30), "C8": (25, 6, 24),
    "C9": (25, 6, 30), "C10": (16, 2.5, 12),
}
CAIDA_DI = caida_mono_pct(40, 20, 16, 1 / 44)

for nombre, (i_n, s, l) in CIRCUITOS.items():
    caida = caida_mono_pct(i_n, l, s, 0.021)
    if caida <= 3:
        veredicto = "cumple"
    elif caida + CAIDA_DI <= 4.5:
        veredicto = f"compensando con la DI: {caida + CAIDA_DI:.2f} %"
    else:
        veredicto = "NO CUMPLE"
    print(f"{nombre:4} {i_n:2} A {s:>3} mm² {l:2} m  {caida:.2f} %  {veredicto}")
```

```text
C1   10 A 1.5 mm² 22 m  2.68 %  cumple
C2   16 A 2.5 mm² 24 m  2.80 %  cumple
C3   25 A   6 mm² 12 m  0.91 %  cumple
C4   20 A   4 mm² 16 m  1.46 %  cumple
C5   16 A 2.5 mm² 18 m  2.10 %  cumple
C6   10 A 1.5 mm² 28 m  3.41 %  compensando con la DI: 4.40 %
C7   16 A 2.5 mm² 30 m  3.51 %  compensando con la DI: 4.49 %
C8   25 A   6 mm² 24 m  1.83 %  cumple
C9   25 A   6 mm² 30 m  2.28 %  cumple
C10  16 A 2.5 mm² 12 m  1.40 %  cumple
```

Dos circuitos se pasan del 3 %, y son los que llegan a la planta alta, los más largos:

- **C6** (el segundo de iluminación) cumple gracias a la compensación: 3,41 % + 0,99 % = 4,40 % < 4,5 %. Con una derivación de 10 mm² y su caída calculada con la temperatura real (1,36 %), la suma sería 4,77 %, y no cumpliría. Esta es la razón práctica de los 16 mm².
- **C7** (el segundo de tomas) también cumpliría compensando, pero por seis milésimas: 4,494 % frente a 4,5 %. Cualquier metro más de recorrido en la obra lo saca del límite, y es un circuito de tomas, al que se enchufará cualquier cosa. El libro lo sube a **4 mm²**, con lo que cae un 2,19 % y no necesita compensar. Es el caso del ejemplo de la guía para un circuito de tomas de 30 m: «habría que elegir la sección normalizada inmediatamente superior que es; S = 4 mm2, superior al mínimo reglamentario exigible».

![Diagrama de barras horizontales con la caída de tensión de los diez circuitos de la vivienda de referencia frente al límite del 3 %, calculada con la intensidad del automático y la longitud al punto más alejado. Cada barra es una caja que representa el 3 % y un relleno con la caída: C1 2,68 %, C2 2,80 %, C3 0,91 %, C4 1,46 %, C5 2,10 %, C6 3,41 %, en amarillo porque se pasa del 3 % y solo cumple compensando con la derivación individual, C7 con 2,5 milímetros cuadrados 3,51 %, también en amarillo, C7 con 4 milímetros cuadrados 2,19 %, C8 1,83 %, C9 2,28 % y C10 1,40 %.](figures/07-circuit-drops.svg "La caída de cada circuito con la In de su automático, frente al 3 %")

La sección mínima de la tabla de la ITC-BT-25 es eso, un mínimo, y la nota (5) de esa tabla lo avisa: «otras secciones pueden ser requeridas para otros tipos de cable o condiciones de instalación». En una vivienda pequeña las secciones mínimas casi siempre cumplen la caída; en una casa de dos plantas, los circuitos que suben son los que hay que mirar. Una solución alternativa al C7 de 4 mm² habría sido llevar a la planta alta un cuadro secundario con su propia línea, de mayor sección; para una vivienda, la del libro es la más sencilla.

## Con el ordenador: la carga también cuenta

La fórmula del reglamento supone que la corriente del circuito es fija, la In del automático. Pero una carga real no se porta así cuando baja la tensión:

- Una **resistencia** (un calefactor, un horno) consume I = U/R: con menos tensión, menos corriente, y la caída se corrige un poco a sí misma.
- Una carga de **potencia constante** (una fuente conmutada, el variador de un compresor, un cargador) pide la misma potencia aunque baje la tensión, así que consume más corriente: I = P/U. La caída empeora a sí misma.

Programo el final del C7 alimentado a través de la derivación individual, con la tensión en la caja de protección y medida en el valor nominal y en el mínimo que garantiza la distribuidora (93 %), y una carga de 3680 W (16 A a 230 V) de los tres tipos. La tensión final depende de la corriente y la corriente de la tensión final: lo resuelvo por sustitución, que converge porque la resistencia de la línea es pequeña frente a la de la carga.

```python
R_DI = 2 * 20 * 0.018 * (1 + 0.00392 * (35.4 - 20)) / 16    # Ω de ida y vuelta, a 35 °C
R_C7 = 2 * 30 * 0.021 / 4                                      # Ω de ida y vuelta, a 70 °C

def tension_final(u0, modelo, p_nominal=3680.0):
    r_carga = 230**2 / p_nominal
    u = u0
    for _ in range(100):
        if modelo == "resistencia":
            i = u / r_carga
        elif modelo == "corriente":
            i = p_nominal / 230
        else:                                          # potencia constante
            i = p_nominal / u
        u = u0 - (R_DI + R_C7) * i
    return u, i

for u0 in (230.0, 0.93 * 230):
    for modelo in ("resistencia", "corriente", "potencia"):
        u, i = tension_final(u0, modelo)
        print(f"{u0:5.1f} V  {modelo:11} {u:5.1f} V  {i:5.2f} A  {u / 230 * 100:4.1f} %")
```

```text
230.0 V  resistencia 224.3 V  15.61 A  97.5 %
230.0 V  corriente   224.2 V  16.00 A  97.5 %
230.0 V  potencia    224.0 V  16.43 A  97.4 %
213.9 V  resistencia 208.6 V  14.51 A  90.7 %
213.9 V  corriente   208.1 V  16.00 A  90.5 %
213.9 V  potencia    207.5 V  17.74 A  90.2 %
```

Con la tensión nominal en la caja, los tres modelos dan casi lo mismo: la caída es pequeña y la corriente apenas cambia. Con la tensión baja de la red, la carga de potencia constante consume 17,7 A en un circuito de 16 A: un 11 % más de lo previsto. El automático no dispara (su zona de disparo térmico empieza por encima de 1,13·In, capítulo 15), pero el conductor trabaja más cargado de lo que supone el cálculo, y la caída real es mayor que la del reglamento.

Dos lecciones de este programa. La primera, que los límites del REBT empiezan en la caja general de protección, y lo que llega a ella puede estar ya un 7 % por debajo: el 4,5 % de la instalación se suma a eso, y en el peor caso el último enchufe puede quedar cerca del 90 % de 230 V. La segunda, que cuanta más carga electrónica de potencia constante haya (y en una vivienda con bomba de calor, aire acondicionado e inducción es casi toda), menos se puede confiar en que la tensión baja «se corrija sola».

## Avería

**La hidrolimpiadora del jardín.** El propietario de la vivienda de referencia compra una hidrolimpiadora de 2000 W, con motor de inducción y, según su manual, una corriente de arranque de unos 40 A durante una fracción de segundo. La enchufa en el jardín con un alargador de 25 m de cable H05VV-F 3G1,5, desenrollado del todo, a la toma más alejada del C2 (24 m de 2,5 mm² desde el cuadro). La máquina zumba, no llega a arrancar y al rato salta su protección térmica interna. Enchufada en una toma junto al cuadro, sin el alargador, arranca a la primera. La empresa instaladora revisa el C2: aprieta bien en todos los bornes y su aislamiento está bien. ¿Qué pasa?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

No hay ninguna avería en la instalación: es caída de tensión durante el arranque. Un motor de inducción arranca con una corriente varias veces la nominal, y el par de arranque es proporcional al cuadrado de la tensión: si la tensión cae mucho en ese momento, el motor puede no tener par para vencer la bomba y se queda bloqueado (en el libro *Máquinas eléctricas y accionamientos*, capítulo 14, está el porqué del cuadrado).

```python
tramos = ((20, 16, 1 / 44), (24, 2.5, 0.021), (25, 1.5, 0.021))   # DI, C2, alargador
caida = sum(caida_mono_pct(40, l, s, rho) for l, s, rho in tramos)
caida_alargador = caida_mono_pct(40, 25, 1.5, 0.021)
par = (1 - caida / 100) ** 2
print(round(caida, 1), round(caida_alargador, 1), round(par, 2))  # => 20.2 12.2 0.64
```

Con 40 A, la tensión en el motor cae un 20 %: 12 puntos se los lleva el alargador, 7 el C2 y 1 la derivación individual. El par de arranque queda en el 64 % del que tendría a 230 V. Junto al cuadro, la caída de arranque es solo la de la derivación individual (alrededor de un 1 %), y arranca.

El C2 cumple el reglamento: su caída con 16 A es del 2,80 %. El reglamento no puede prever un arranque de 40 A al final de 25 m de alargador. Las soluciones, del lado del usuario: un alargador más corto o de más sección (con 2,5 mm², la caída del alargador baja del 12,2 al 7,3 %), o usar una toma más cercana al cuadro. Si el uso fuera habitual, la empresa instaladora podría añadir un circuito propio para una toma exterior. Y un detalle de seguridad que nada tiene que ver con la tensión: un alargador enrollado en su carrete con 9 A durante mucho tiempo se calienta como el agrupamiento del capítulo 6, multiplicado; los carretes indican la corriente admisible enrollado y desenrollado.
</details>

## Resumen

- La caída de tensión de un tramo es **ΔU ≈ R·I·cos φ + X·I·sen φ** (la proyección de la caída en la impedancia); en monofásico, el doble, por la ida y la vuelta. En baja tensión, la aproximación es exacta a efectos prácticos.
- En potencia: ΔU = 2·(R + X·tan φ)·P/U en monofásico; despreciando X, **S = 2·P·L/(γ·e·U)**. La conductividad γ corresponde a la temperatura del conductor: en el método simplificado, la máxima de servicio del aislamiento (cobre: 48 a 70 °C, 44 a 90 °C).
- Límites del REBT: línea general de alimentación 0,5–1 %; derivación individual 0,5–1,5 % (1,5 % para un único usuario sin línea general de alimentación); circuitos de vivienda 3 %; otros, 3 % alumbrado y 5 % el resto. Se pueden **compensar** la derivación y los circuitos mientras la suma sea inferior a la suma de los límites.
- En una vivienda, la caída se calcula con la **In del automático** y la distancia al **punto más alejado**.
- Vivienda de referencia: derivación individual **RZ1-K 2×16 mm² + 16 mm²**, 20 m, 0,99 %; el C6 cumple compensando (4,40 %) y el C7 sube a **4 mm²** (2,19 %).
- Las cargas de potencia constante consumen más corriente cuando baja la tensión: con la red en el 93 %, la caída real supera a la del reglamento.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la caída de tensión de un circuito de vivienda se calcula con cos φ = 1 si muchas cargas tienen un factor de potencia menor?</summary>

Porque con la corriente fijada (la In del automático), la caída es R·I·cos φ + X·I·sen φ, y en un cable de vivienda X es despreciable frente a R: la caída queda en R·I·cos φ, máxima con cos φ = 1. Con un factor de potencia de 0,8, la misma corriente produciría un 20 % menos de caída. Calcular con cos φ = 1 es tomar el caso más desfavorable, que es lo que dice la guía.

El razonamiento cambia en un cable grande, donde X no es despreciable: con cos φ = 0,8 (sen φ = 0,6) y X comparable a R, R·0,8 + X·0,6 puede superar a R. Ahí hay que calcular con el factor de potencia real de la carga.
</details>

<details class="ej" markdown="1">
<summary>2. Un local tiene un circuito trifásico de 30 m para un horno industrial de 15 kW (cos φ = 1), con cobre de XLPE. ¿Qué sección mínima pide la caída de tensión, con el límite del 5 % para usos distintos del alumbrado? ¿Y si el horno estuviera a 90 m?</summary>

Fórmula [15], trifásico: S = P·L/(γ·e·U), con γ = 44 (XLPE a 90 °C), e = 5 % de 400 V = 20 V.

```python
def seccion_tri(p, longitud, gamma, e_pct, u=400.0):
    return p * longitud / (gamma * e_pct / 100 * u * u)

print(round(seccion_tri(15000, 30, 44, 5), 2), round(seccion_tri(15000, 90, 44, 5), 2))  # => 1.28 3.84
```

1,28 mm² a 30 m, y 3,84 mm² a 90 m. En el primer caso manda el calentamiento: la corriente es 15000/(√3·400) = 21,7 A y, en bandeja perforada (método E, 3 conductores, XLPE), 1,5 mm² admite 20 A y 2,5 mm², 26,5 A: hacen falta 2,5 mm². En el segundo, la caída obliga a 4 mm², que por calentamiento no haría falta. Es la regla general: en tramos cortos manda la intensidad admisible; en tramos largos, la caída de tensión.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas la memoria de una vivienda generada con una herramienta automática. Calcula la derivación individual (RZ1-K, 15 m, 40 A, único usuario) con γ = 56, elige 10 mm² y da un 0,93 % de caída, que luego usa para compensar un circuito interior que cae un 3,5 %. ¿Qué está mal?</summary>

γ = 56 es la conductividad del cobre a **20 °C**. La guía pide la de la temperatura de servicio del aislamiento (44 para el XLPE) en el método simplificado, o una temperatura estimada con la carga en el detallado.

```python
print(round(caida_mono_pct(40, 15, 10, 1 / 56), 2), round(caida_mono_pct(40, 15, 10, 1 / 44), 2))  # => 0.93 1.19
```

Con γ = 56 sale el 0,93 % de la memoria; con γ = 44, un 1,19 %. La sección de la derivación sigue siendo válida (1,19 % < 1,5 %), pero la compensación no: 3,5 + 0,93 = 4,43 % parece cumplir, y 3,5 + 1,19 = 4,69 % no cumple. El error de la conductividad, inofensivo en un tramo, decide el resultado cuando se suman tramos y se apura el límite. Lo primero que hay que revisar en una memoria es la temperatura a la que se tomó la resistividad: es el error más frecuente de las hojas de cálculo y las plantillas.
</details>
