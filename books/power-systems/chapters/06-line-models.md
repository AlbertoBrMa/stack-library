# Modelos de línea

El capítulo 5 dejó cada línea de la red de referencia reducida a tres números por kilómetro. Pero el flujo de cargas no trabaja con kilómetros: necesita, para cada línea, un circuito con dos bornes que diga qué corriente entra por un extremo cuando hay una tensión en cada uno. ¿Basta con multiplicar por la longitud y poner una impedancia? Para 30 km, sí. Para 300 km, el error en la reactiva ya es del orden de la propia reactiva. Y en una línea de 600 km sin carga, la tensión en el extremo abierto sube un 24 % sobre la del origen, sin que nada la empuje: es el **efecto Ferranti**, y es la razón por la que de noche, con poca demanda, los operadores conectan reactancias para que las tensiones no se disparen.

Este capítulo construye los tres modelos clásicos (línea corta, media en π y larga con las ecuaciones del telegrafista), los escribe como **constantes ABCD**, explica la **potencia natural** y por qué una línea puede generar reactiva o consumirla según lo que lleve, repasa los tres límites de lo que puede transportar (térmico, de tensión y de estabilidad) y termina con las **ondas viajeras** que recorren una línea al conectarla, simuladas en ngspice. Las líneas de transmisión ya salieron en *Diseño de placas* (capítulos 12 y 13), con pistas de centímetros y flancos de nanosegundos; aquí la misma física se mueve a la escala de cientos de kilómetros y de la frecuencia de la red. Necesitas el capítulo 5, los fasores de *Circuitos* (capítulo 21) y el planteamiento de potencia activa y reactiva del capítulo 2.

## El problema: una línea es un circuito distribuido

Imagina la línea L13 de la red de referencia, de 80 km, como una cadena de 80 tramos de 1 km. Cada tramo tiene su impedancia serie `z·Δx` y, entre el conductor y el neutro, su admitancia en paralelo `y·Δx`. La corriente que entra por un extremo no es la que sale por el otro: por el camino, cada tramo deriva una parte por su capacidad. La tensión tampoco cae igual en todos los tramos, porque la corriente que los cruza es distinta.

Los modelos de este capítulo son tres formas de resumir esa cadena en un circuito de dos puertos. Todas parten de los mismos datos por km, que para la red de referencia son:

```python
import cmath
import math

F = 50
W = 2 * math.pi * F
Z_KM = complex(0.06, 0.40)              # ohmios/km
Y_KM = 1j * W * 9.0e-9                  # siemens/km (g = 0)
U_NOM = 220e3

print(round(Y_KM.imag * 1e6, 4), "µS/km")  # => 2.8274 µS/km
```

La convención de todo el capítulo: tensiones de fase y corrientes de línea en fasores eficaces, el subíndice `s` (*sending*) para el origen y `r` (*receiving*) para el final, y la corriente del final saliendo de la línea hacia la carga. La potencia trifásica es tres veces la de una fase.

## Línea corta: solo la impedancia serie

Si la línea es corta (menos de unos 80 km en líneas aéreas, según los textos clásicos), la corriente que se va por la capacidad es despreciable frente a la de la carga, y el modelo se queda en una impedancia serie `Z = z·l`. La tensión de origen es la del final más la caída:

```text
Vs = Vr + Z·Ir        Is = Ir
```

Esa es la ecuación del capítulo 2, con su consecuencia: la caída de tensión depende sobre todo de `X·Q`, y el ángulo, de `X·P`.

## Línea media: el modelo en π nominal

Si la capacidad ya cuenta, se reparte la admitancia total `Y = y·l` en dos mitades, una en cada extremo, y la impedancia total va en medio. Es el **π nominal**: cada mitad de la capacidad representa la mitad de la línea que tiene más cerca.

![Dos esquemas de un modelo en π, uno encima de otro. Arriba, el π nominal: entre los bornes Vs y Vr, una caja en serie con la impedancia total Z = z·l, y en cada extremo una caja en paralelo a masa con la mitad de la admitancia total, Y/2. Abajo, el π equivalente de la línea larga: la caja en serie lleva Z' = Zc·senh(γl) y las dos en paralelo, Y'/2 = tanh(γl/2)/Zc, con el mismo dibujo.](figures/06-pi-models.svg "El π nominal (arriba) y el π equivalente exacto de la línea larga (abajo): el mismo circuito con valores corregidos")

Con el π nominal, la corriente que entra es la de la carga más las dos ramas en paralelo:

```text
Vs = (1 + Z·Y/2)·Vr + Z·Ir
Is = Y·(1 + Z·Y/4)·Vr + (1 + Z·Y/2)·Ir
```

Ese es el modelo que usan pandapower y casi todos los programas de flujo de cargas: cada `create_line_from_parameters` acaba como una rama en π con `Z = z·l` y `Y/2` a cada lado en la matriz de admitancias (capítulo 4). Lo comprobarás en «Con el ordenador».

## Las constantes ABCD

Las dos ecuaciones de cada modelo tienen la misma forma: un sistema lineal que da las magnitudes de origen a partir de las del final,

```text
| Vs |   | A  B | | Vr |
| Is | = | C  D | | Ir |
```

Las **constantes ABCD** de un cuadripolo (*two-port*) son una forma compacta de guardar cualquier modelo de línea, y tienen dos propiedades útiles. La primera: para un cuadripolo pasivo y recíproco, como una línea, `A·D − B·C = 1`. La segunda: dos cuadripolos en cascada se combinan multiplicando sus matrices, así que una línea con una reactancia en el extremo, o dos tramos de líneas distintas, se reducen a una sola matriz.

```python
def corta(km):
    return 1, Z_KM * km, 0, 1

def pi_nominal(km):
    z, y = Z_KM * km, Y_KM * km
    return 1 + z * y / 2, z, y * (1 + z * y / 4), 1 + z * y / 2

def cascada(m1, m2):
    a1, b1, c1, d1 = m1
    a2, b2, c2, d2 = m2
    return a1 * a2 + b1 * c2, a1 * b2 + b1 * d2, c1 * a2 + d1 * c2, c1 * b2 + d1 * d2

a, b, c, d = pi_nominal(80)
print(abs(a * d - b * c - 1) < 1e-12)  # => True
a2, b2, c2, d2 = cascada(pi_nominal(40), pi_nominal(40))
print(round(abs(a2 - a), 5), round(abs(b2 - b), 2))  # => 0.0 0.03
```

Dos π nominales de 40 km en cascada no dan exactamente un π nominal de 80 km: `A` coincide hasta la quinta cifra y `B` se separa unas centésimas de ohmio. Esa diferencia es el error del propio modelo π, que desaparece al partir la línea en tramos cada vez más cortos. Su límite es el modelo exacto.

## Línea larga: las ecuaciones del telegrafista

Toma el tramo de longitud `dx` a una distancia `x` del final. La tensión cae en su impedancia serie y la corriente se deriva por su admitancia:

```text
dV/dx = z·I        dI/dx = y·V
```

Derivando la primera y sustituyendo la segunda sale `d²V/dx² = z·y·V`: una ecuación diferencial lineal de segundo orden con coeficientes constantes. Son las **ecuaciones del telegrafista** de Heaviside, las mismas de las pistas de *Diseño de placas* (capítulo 12) en régimen senoidal. Su solución es una suma de dos exponenciales, `e^(γx)` y `e^(−γx)`, con la **constante de propagación** `γ = √(z·y)`; el cociente entre tensión y corriente de cada onda es la **impedancia característica** `Zc = √(z/y)`. Imponiendo las condiciones del final (`V = Vr`, `I = Ir` en `x = 0`) y reescribiendo las exponenciales como funciones hiperbólicas, las constantes ABCD exactas de una línea de longitud `l` son:

```text
A = D = cosh(γl)        B = Zc·senh(γl)        C = senh(γl) / Zc
```

```python
ZC = cmath.sqrt(Z_KM / Y_KM)
GAMMA = cmath.sqrt(Z_KM * Y_KM)

def larga(km):
    gl = GAMMA * km
    return cmath.cosh(gl), ZC * cmath.sinh(gl), cmath.sinh(gl) / ZC, cmath.cosh(gl)

print(round(ZC.real, 1), round(ZC.imag, 1), "ohmios")  # => 377.2 -28.1 ohmios
print(round(GAMMA.real * 1e3, 4), round(GAMMA.imag * 1e3, 4), "por km (x 1000)")  # => 0.0795 1.0664 por km (x 1000)
print(round(W / GAMMA.imag), "km/s")  # => 294586 km/s
```

La impedancia característica es de unos 377 Ω, casi real, y la parte imaginaria de `γ`, la **constante de fase** β, vale 1,066 mrad/km: la onda gira un radián cada 938 km. La velocidad a la que se propaga, `ω/β`, es el 98 % de la de la luz en el vacío, porque el dieléctrico es aire. A 50 Hz, la longitud de onda es de unos 5900 km: una línea de 300 km es una veinteava parte de onda, y por eso los modelos agrupados funcionan tan bien en la red y tan mal en una placa con flancos de nanosegundos.

### Cuánto se equivocan los modelos agrupados

Pon una carga como la C5 de la red de referencia, 100 MW y 40 Mvar, al final de una línea, con 220 kV en sus bornes, y calcula qué tensión hace falta en el origen y qué potencia entra, con los tres modelos y tres longitudes:

```python
def origen(modelo, km, s_carga=complex(100e6, 40e6)):
    a, b, c, d = modelo(km)
    vr = U_NOM / math.sqrt(3)
    ir = (s_carga / 3 / vr).conjugate()
    vs, i_s = a * vr + b * ir, c * vr + d * ir
    s_s = 3 * vs * i_s.conjugate()
    return abs(vs) * math.sqrt(3) / 1e3, s_s.real / 1e6, s_s.imag / 1e6

for km in (30, 80, 300):
    print(km, [tuple(round(v, 1) for v in origen(m, km)) for m in (corta, pi_nominal, larga)])
```

```text
30 [(223.1, 100.4, 42.9), (222.9, 100.4, 38.7), (222.9, 100.4, 38.7)]
80 [(228.4, 101.2, 47.7), (227.6, 101.1, 36.1), (227.6, 101.1, 36.1)]
300 [(255.2, 104.3, 68.8), (244.6, 103.9, 19.8), (243.9, 103.8, 19.2)]
```

Cada terna es la tensión de origen en kV, la potencia activa y la reactiva que entran por el origen. Mira la reactiva. En 30 km, el modelo corto ya se equivoca en 4 Mvar sobre 39; en 80 km, en 12 sobre 36, porque ignora los 11 Mvar que genera la capacidad de la línea. En 300 km, el modelo corto se va 30 kV en la tensión y es inútil. El π nominal, en cambio, se separa del exacto menos de una décima hasta 80 km, y en 300 km se queda a 0,7 kV y 0,7 Mvar. La regla clásica (corta hasta 80 km, media hasta 250 km, larga a partir de ahí) sale de números como estos, y es prudente: para la red de referencia, cuya línea más larga mide 80 km, el π nominal de pandapower es exacto en la práctica.

### El π equivalente

Que la línea larga tenga sus propias ABCD no obliga a abandonar el circuito en π. Si se igualan las ABCD del π con las exactas, sale un π con los valores corregidos: `Z' = Zc·senh(γl)` en serie e `Y'/2 = tanh(γl/2)/Zc` en cada extremo. Es el **π equivalente**, exacto a la frecuencia de cálculo, y es lo que se mete en la matriz de admitancias cuando una línea es muy larga. Los **factores de corrección** frente al π nominal miden la diferencia:

```python
def correcciones(km):
    gl = GAMMA * km
    kz = cmath.sinh(gl) / gl                  # Z' = Z · kz
    ky = cmath.tanh(gl / 2) / (gl / 2)        # Y' = Y · ky
    return abs(kz), abs(ky)

for km in (80, 300, 600):
    print(km, [round(k, 4) for k in correcciones(km)])
```

```text
80 [0.9988, 1.0006]
300 [0.9831, 1.0086]
600 [0.9335, 1.0353]
```

A 300 km, la impedancia serie del π equivalente es un 1,7 % menor que la nominal y la admitancia, un 0,9 % mayor. A 600 km, un 6,7 % y un 3,5 %. No parece mucho, pero en una línea en vacío esos porcentajes deciden la tensión en el extremo, como verás ahora.

## El efecto Ferranti

Deja la línea en vacío: `Ir = 0`. Entonces `Vs = A·Vr`, y la tensión del final es `Vs/A`. En una línea sin pérdidas, `A = cos(βl)`, que es menor que 1. La tensión del extremo abierto es **mayor** que la del origen:

```python
def ferranti(km, modelo=larga):
    return abs(1 / modelo(km)[0])

for km in (80, 300, 600):
    print(km, round(ferranti(km), 4), round(ferranti(km, pi_nominal), 4))
```

```text
80 1.0036 1.0036
300 1.0531 1.0536
600 1.2444 1.2547
```

Una línea de 600 km en vacío, alimentada a 220 kV, tendría 274 kV en el otro extremo. La explicación física es la del capítulo 2: la capacidad de la línea genera reactiva, y esa corriente capacitiva, al pasar por la inductancia serie, **sube** la tensión en vez de bajarla. Lo notó Sebastian de Ferranti a finales de la década de 1880, con la central de Deptford y su cable hasta Londres, y es uno de los problemas de operación más corrientes: las líneas largas y, sobre todo, los cables (con veinte o treinta veces más capacidad por km) levantan la tensión de su entorno cuando llevan poca carga. Por eso las subestaciones de la red de transporte tienen **reactancias en paralelo** que se conectan de noche y en los valles de demanda, y por eso la reactiva y la tensión son un problema cotidiano del operador del sistema (capítulo 11). El capítulo 22 contará el papel que tuvieron las sobretensiones en el apagón ibérico de 2025.

El efecto tiene un caso extremo: si `βl = 90°`, el coseno es cero y la tensión del final, infinita (en la práctica, la limitan las pérdidas y la saturación). Es la línea de **cuarto de onda**, que a 50 Hz mide unos 1470 km. Ninguna línea de corriente alterna se acerca a eso sin compensación, y es una de las razones por las que las conexiones muy largas, y los cables submarinos de más de unas decenas de km, se hacen en corriente continua.

## La potencia natural

Hay una carga especial para cada línea: la que hace que la tensión sea la misma a lo largo de todo el recorrido. Si la carga es una resistencia igual a la impedancia característica (sin pérdidas, `Zc` es real), la línea se comporta como si fuese infinita: no hay onda reflejada, la tensión solo gira de fase a lo largo de la línea y su módulo es constante. La potencia que consume esa carga a la tensión nominal es la **potencia natural** (en inglés, *surge impedance loading*, SIL):

```python
zc_sin_perdidas = math.sqrt(Z_KM.imag / Y_KM.imag)
SIL = U_NOM**2 / zc_sin_perdidas
print(round(zc_sin_perdidas, 1), "ohmios;", round(SIL / 1e6, 1), "MW")  # => 376.1 ohmios; 128.7 MW
```

Con la potencia natural, la reactiva que genera la capacidad de la línea (`V²·ωC` por km, constante porque la tensión lo es) es justo la que consume su inductancia (`I²·ωL` por km, constante porque la corriente lo es). Por debajo de la potencia natural, sobra capacidad: la línea **genera** reactiva y la tensión sube hacia el centro o hacia el final. Por encima, sobra inductancia: la línea **consume** reactiva y la tensión cae. El valor de 128,7 MW es pequeño para una línea de 220 kV, porque la línea de referencia es de un solo conductor por fase; con haces, el capítulo 5 dio potencias naturales de 500 a 600 MW a 400 kV.

![Gráfica de la tensión a lo largo de una línea sin pérdidas de 300 km con los parámetros de la red de referencia, alimentada con 1,0 por unidad en el origen, frente a la distancia al origen, de 0 a 300 km. Cuatro curvas, una por carga resistiva al final, expresada como fracción de la potencia natural: en vacío, la tensión sube hasta 1,053 al final; con la mitad de la potencia natural, sube a 1,039; con la potencia natural, la tensión se queda en 1,000 en toda la línea; con 1,5 veces la potencia natural, baja hasta 0,944 al final.](figures/06-voltage-profile.svg "Tensión a lo largo de 300 km de línea según la carga, en fracciones de la potencia natural: solo con la natural es plana")

## Los límites de una línea

¿Cuánta potencia puede llevar una línea? Depende de su longitud, y hay tres límites que mandan en tramos distintos:

- El **límite térmico**: la corriente que calienta el conductor hasta su temperatura máxima (capítulo 5). No depende de la longitud. En la red de referencia, 1,0 kA, que a 220 kV son `√3·220·1,0 = 381` MVA.
- El **límite de caída de tensión**: la tensión del final no debe bajar más de un 5 % (un criterio habitual de planificación, no una ley física) respecto a la de origen. Con más kilómetros, más caída. El cálculo de abajo usa una carga con factor de potencia 1; con carga inductiva, el límite baja bastante (ejercicio 3).
- El **límite de estabilidad**: la potencia que cruza una línea es `P = Vs·Vr·sen δ / X` (capítulo 2, con la reactancia corregida de la línea larga). El máximo está en `δ = 90°`, pero un sistema que opere cerca de ahí pierde el sincronismo con cualquier perturbación (capítulo 20). Los planificadores dejan margen y limitan el ángulo de la línea, con todo lo que tiene a los lados, a unos 30 o 35°.

```python
def limites(km, delta_max=30, caida=0.05, fp=1.0):
    a, b, _, _ = larga(km)
    termico = math.sqrt(3) * U_NOM * 1000 / 1e6
    estabilidad = U_NOM**2 / abs(b) * math.sin(math.radians(delta_max)) / 1e6
    # caída: la mayor P con factor de potencia fp que deja la tensión final al 95 %
    vr_obj, p = (1 - caida) * U_NOM / math.sqrt(3), 0.0
    while True:
        s = complex(p, p * math.tan(math.acos(fp))) * 1e6
        ir = (s / 3 / vr_obj).conjugate()
        if abs(a * vr_obj + b * ir) * math.sqrt(3) > U_NOM:
            break
        p += 1
    return round(termico), round(p), round(estabilidad)

for km in (50, 150, 300, 500):
    print(km, limites(km))
```

```text
50 (381, 468, 1197)
150 (381, 178, 401)
300 (381, 122, 203)
500 (381, 109, 125)
```

En 50 km manda el límite térmico (381 MVA, frente a 468 MW por caída de tensión y 1197 por estabilidad). En 150 km ya manda la caída de tensión, y a partir de unos 500 km la estabilidad la alcanza (en 600 km, las dos dan 107 MW). Esta es la forma de la **curva de St. Clair**, la regla empírica de 1953 que los planificadores usan desde entonces para saber cuánto puede llevar una línea según su longitud, expresada en múltiplos de su potencia natural: varias veces la natural en líneas cortas y por debajo de ella en las muy largas. Los números exactos dependen del criterio de caída, del factor de potencia y de lo fuerte que sea la red en cada extremo; la tendencia, no.

![Gráfica de la potencia máxima que puede transportar una línea de 220 kV de la red de referencia frente a su longitud, de 20 a 600 km. Tres curvas: el límite térmico, horizontal en 381 MVA; el límite por caída de tensión del 5 % con factor de potencia 1, que baja de 1150 MW en 20 km a 107 MW en 600 km; y el límite de estabilidad con un ángulo de 30 grados, que baja de casi 3000 MW en 20 km a 107 MW en 600 km. Una línea horizontal gris marca la potencia natural (SIL), 128,7 MW. El eje vertical es logarítmico, de 50 a 4000. La envolvente inferior, la potencia admisible, es la térmica hasta unos 60 km y la de caída de tensión a partir de ahí, con la de estabilidad casi encima al final.](figures/06-loadability.svg "Los tres límites de una línea frente a su longitud: el que queda más abajo manda")

Para el lector que trabaja con colas de acceso de renovables, aquí está una de las razones físicas de por qué un parque no puede conectarse «donde hay línea»: una línea larga de 220 kV en una zona con poca demanda puede estar limitada por la tensión o por la estabilidad mucho antes que por su corriente.

## Ondas viajeras: conectar una línea

Todo lo anterior es régimen permanente. En el instante en que un interruptor conecta una línea en vacío, la tensión no aparece a la vez en todo el recorrido: entra una **onda** que viaja a 294.000 km/s, llega al extremo abierto, se refleja con el mismo signo (el coeficiente de reflexión de un circuito abierto es +1, *Diseño de placas*, capítulo 13) y vuelve. En el extremo abierto, onda incidente y reflejada se suman, y la tensión llega casi al doble. Es la física de las pistas de una placa, con los milisegundos en lugar de los nanosegundos.

La simulación en ngspice conecta 200 km de línea en vacío a una red de 220 kV con 5000 MVA de potencia de cortocircuito (una inductancia de 30,8 mH en serie con la fuente: `220²/5000 = 9,68 Ω` a 50 Hz). La fuente se conecta en el pico de la tensión de fase, `220·√2/√3 = 179,6` kV, que es el peor caso; con `uic`, la línea arranca descargada. Primero, la línea sin pérdidas (el elemento `T`, con la impedancia característica y el retardo de 200 km), y después la misma con pérdidas (el modelo `LTRA`, con r, l y c por km):

```spice
Conectar 200 km de línea de 220 kV en vacío, en el pico de la tensión
Vs s 0 dc 0 ac 1 sin(0 179.6k 50 0 0 90)
Ls s a 30.8m
T1 a 0 r 0 Z0=376.1 TD=0.679m
Rr r 0 1g
Vs2 s2 0 dc 0 sin(0 179.6k 50 0 0 90)
Ls2 s2 a2 30.8m
O1 a2 0 r2 0 linea
.model linea ltra r=0.06 l=1.2732m g=0 c=9n len=200
Rr2 r2 0 1g
.control
tran 1u 10m uic
meas tran vmax max v(r)
meas tran vmax2 max v(r2)
let k = vmax / 179.6k
let k2 = vmax2 / 179.6k
print k  $ => 2,26 ±2 %
print k2  $ => 2,21 ±2 %
ac lin 1 50 50
let ferr = vm(r) / vm(a)
print ferr  $ => 1,0231
.endc
.end
```

En los primeros 10 ms, el extremo abierto llega a 2,26 veces el pico de la tensión normal en la línea ideal y a 2,21 con pérdidas, las dos a los 2,1 ms, al cabo de tres viajes: una sobretensión de maniobra de más del doble. No es solo el rebote en el extremo: la inductancia de la red y la capacidad de la línea forman un circuito que oscila (en la línea ideal, sin nada que amortigüe, la oscilación no se apaga y, con una simulación más larga, los picos siguen creciendo), y la tensión de régimen ya es un 2,3 % mayor por el efecto Ferranti (la última línea, con el análisis de alterna, da 1,0231, que es `1/cos(βl)` para 200 km). El aislamiento de la red de transporte se dimensiona para estas **sobretensiones de maniobra**, y los interruptores de las líneas largas las limitan con resistencias de preinserción o con maniobra sincronizada (cerrar cada polo cuando su tensión pasa por cero), además de los pararrayos de las subestaciones.

![Gráfica de la tensión en el extremo abierto de una línea de 200 km sin pérdidas al conectarla en el pico de la tensión, en por unidad del pico de fase, durante los primeros 10 ms. La tensión es cero hasta 0,68 ms, cuando llega la onda; sube en menos de medio milisegundo a casi 2 por unidad y se mantiene ahí hasta los 2,04 ms, cuando un nuevo frente la lleva al pico de 2,26 por unidad; cae a unos −0,5 hacia los 3,4 ms y sigue oscilando con un periodo de unos 2,7 ms (cuatro veces el retardo de la línea), con pequeños rizos en cada llegada de un frente, entre −2,6 y +1,5 por unidad hasta los 10 ms, mientras la tensión de la fuente baja hacia su valle. Una línea discontinua marca 1 por unidad.](figures/06-energization.svg "Las ondas viajeras al conectar 200 km de línea sin pérdidas en vacío, calculadas con el método de Bergeron (el mismo resultado que el elemento T de ngspice)")

## Con el ordenador

El experimento: comprobar que pandapower modela cada línea como un π nominal, medir cuánto se equivoca eso en una línea muy larga y ver cómo se arregla sin tocar el programa, partiendo la línea en tramos.

```python
import warnings

warnings.filterwarnings("ignore")
import pandapower as pp

def linea_en_vacio(km, tramos=1):
    net = pp.create_empty_network(sn_mva=100, f_hz=50)
    nudos = [pp.create_bus(net, 220) for _ in range(tramos + 1)]
    pp.create_ext_grid(net, nudos[0], vm_pu=1.0)
    for k in range(tramos):
        pp.create_line_from_parameters(net, nudos[k], nudos[k + 1], km / tramos, r_ohm_per_km=0.06,
                                       x_ohm_per_km=0.40, c_nf_per_km=9.0, max_i_ka=1.0)
    pp.runpp(net, numba=False)
    return net.res_bus.vm_pu.iloc[-1], net.res_ext_grid.q_mvar[0]

v1, q1 = linea_en_vacio(600)
print(abs(v1 - ferranti(600, pi_nominal)) < 1e-6)  # => True
print(round(v1, 4), round(q1, 1))  # => 1.2547 -92.5
v10, _ = linea_en_vacio(600, tramos=10)
print(round(v10, 4), round(ferranti(600), 4))  # => 1.2445 1.2444
```

pandapower da exactamente el π nominal: 1,2547 en el extremo abierto de 600 km, frente al 1,2444 exacto. El nudo de la red absorbe 92,5 Mvar: el signo negativo es la red **recibiendo** la reactiva que genera la línea. Con diez tramos de 60 km, el resultado se queda a una diezmilésima del exacto. Esta es la manera práctica de modelar una línea larga en un programa que solo tiene π nominales: trocearla. Para la red de referencia no hace falta, porque sus líneas no pasan de 80 km.

## Avería

Un estudio de una línea de 300 km de 220 kV, generado con ayuda de una IA, analiza qué pasa de noche, con la línea en vacío. El informe dice que la tensión del extremo abierto se queda en 1,000 p.u. y que la red no intercambia reactiva con la línea: «la línea no plantea problemas de sobretensión en vacío». El script construye la red en pandapower con la red exterior, dos nudos de 220 kV y un único elemento entre ellos. ¿Qué se ha modelado mal?

<details class="ej" markdown="1">
<summary>Solución</summary>

Una tensión de 1,000 exacto y cero reactiva son lo que da una línea **sin capacidad**. Con la capacidad, el efecto Ferranti es inevitable: 300 km dan un 5 % de subida y unos 42 Mvar generados. Lo más probable es que el script haya usado `pp.create_impedance`, que modela una impedancia serie entre dos nudos (el modelo de línea corta), en lugar de `create_line_from_parameters`:

```python
def entre_nudos(con_capacidad):
    net = pp.create_empty_network(sn_mva=100, f_hz=50)
    a, b = pp.create_bus(net, 220), pp.create_bus(net, 220)
    pp.create_ext_grid(net, a, vm_pu=1.0)
    if con_capacidad:
        pp.create_line_from_parameters(net, a, b, 300, r_ohm_per_km=0.06, x_ohm_per_km=0.40,
                                       c_nf_per_km=9.0, max_i_ka=1.0)
    else:
        z_pu = Z_KM * 300 / (220**2 / 100)
        pp.create_impedance(net, a, b, rft_pu=z_pu.real, xft_pu=z_pu.imag, sn_mva=100)
    pp.runpp(net, numba=False)
    return round(float(net.res_bus.vm_pu[b]), 4), round(float(net.res_ext_grid.q_mvar[0]), 1)

print(entre_nudos(False), entre_nudos(True))  # => (1.0, 0.0) (1.0536, -42.2)
```

La conclusión del informe es justo la contraria de la real. En una línea de 300 km, el modelo corto no vale para nada que tenga que ver con la reactiva o la tensión en vacío. La forma de pillarlo sin leer el código es la de siempre: una línea larga en vacío que no genera reactiva es imposible, y un resultado «demasiado limpio» (1,000 exacto) es una pista de que falta algo en el modelo.
</details>

## Resumen

- Una línea es un circuito distribuido; los modelos la resumen en un cuadripolo con **constantes ABCD** (`A·D − B·C = 1`, cascada multiplicando matrices).
- **Línea corta** (impedancia serie): vale para la tensión y la activa en líneas de decenas de km, pero ignora la reactiva que genera la capacidad.
- **π nominal** (`Z` en serie e `Y/2` en cada extremo): es lo que usan pandapower y casi todos los programas, y en la red de referencia es exacto en la práctica.
- **Línea larga**: `γ = √(z·y)`, `Zc = √(z/y)`, `A = cosh γl`, `B = Zc·senh γl`, `C = senh γl/Zc`; su π equivalente corrige `Z` y `Y`. Trocear la línea en π nominales converge al exacto.
- **Efecto Ferranti**: en vacío, la tensión del final es `Vs/cos(βl)`: un 5 % más en 300 km y un 24 % en 600 km. Se combate con reactancias en paralelo.
- **Potencia natural** (128,7 MW en la línea de referencia): por debajo, la línea genera reactiva; por encima, la consume.
- Los límites de transporte son el térmico (líneas cortas), la caída de tensión (medias) y la estabilidad (largas): la forma de la curva de St. Clair.
- Conectar una línea lanza **ondas viajeras** que se reflejan en el extremo abierto y producen sobretensiones de maniobra de más de 2 p.u.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el modelo de línea corta da una reactiva de origen mayor que el exacto, y por qué la diferencia crece con la longitud más deprisa que la longitud?</summary>

El modelo corto no tiene capacidad, así que ignora la reactiva que genera la línea, `V²·ωC` por km: el origen tiene que poner toda la reactiva de la carga y de la inductancia. La reactiva generada crece con la longitud (más capacidad), y la que consume la inductancia también (`I²·X`, con `X` proporcional a la longitud). Pero hay un efecto más: con el modelo corto, la tensión de origen sale mayor (más caída que compensar), y con ella crece la corriente reactiva. Por eso, entre 80 y 300 km, el error en la reactiva pasa de 12 a 50 Mvar, más que la proporción de longitudes:

```python
for km in (80, 300):
    q_corta, q_exacta = origen(corta, km)[2], origen(larga, km)[2]
    print(km, round(q_corta - q_exacta, 1), round(Y_KM.imag * km * U_NOM**2 / 1e6, 1))
```

```text
80 11.6 10.9
300 49.6 41.1
```

La segunda columna es la reactiva que generaría la capacidad total de la línea a la tensión nominal: explica casi todo el error en 80 km y bastante menos de la mitad del exceso en 300, donde la caída de tensión del modelo corto añade el resto.
</details>

<details class="ej" markdown="1">
<summary>2. Una reactancia en paralelo en el extremo de una línea de 300 km en vacío: ¿de cuántos Mvar (a 220 kV) tiene que ser para que la tensión del extremo vuelva a 1,0 p.u.?</summary>

Una reactancia en paralelo en el extremo es un cuadripolo con `A = D = 1`, `B = 0` y `C = 1/(jXL)`. En cascada con la línea, la nueva `A` es `A_línea + B_línea/(jXL)`, y queremos que su módulo sea 1. Se puede buscar con una bisección sobre la potencia de la reactancia:

```python
def a_con_reactancia(km, mvar):
    xl = U_NOM**2 / (mvar * 1e6)
    reactancia = (1, 0, 1 / (1j * xl), 1)
    return abs(cascada(larga(km), reactancia)[0])

lo, hi = 1.0, 100.0
for _ in range(60):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if a_con_reactancia(300, mid) < 1 else (lo, mid)
print(round(mid, 1), "Mvar")  # => 20.7 Mvar
```

Unos 21 Mvar, la mitad de los 42 que genera la línea entera: la reactancia en un extremo compensa la mitad de la línea que tiene más cerca, que es la que más sube la tensión. En la red real, las reactancias de compensación de una línea larga se reparten en los dos extremos y se dimensionan con el mismo cálculo, para todo el rango de carga, no solo en vacío.
</details>

<details class="ej" markdown="1">
<summary>3. Un centro de datos de 100 MW, con factor de potencia 1, quiere conectarse al final de una línea de 220 kV de 150 km. ¿Lo limita la corriente, la tensión o la estabilidad? ¿Y si fuesen 300 MW? ¿Y si su factor de potencia fuese 0,95?</summary>

Con la función de límites de este capítulo, a 150 km: térmico 381 MVA, caída de tensión 178 MW, estabilidad 401 MW. Un centro de datos de 100 MW cabe en los tres. Con 300 MW, la corriente cabría (300 MVA), pero la caída de tensión no. Con el modelo exacto y la tensión de origen fija, la tensión del final sale de iterar `Vr = (Vs − B·Ir)/A` con la corriente de la carga:

```python
a, b, _, _ = larga(150)
vs = U_NOM / math.sqrt(3)
for p in (100, 300):
    s = p * 1e6
    vr = vs
    for _ in range(200):                      # punto fijo: Vs = A·Vr + B·Ir
        ir = (s / 3 / vr).conjugate()
        vr = (vs - b * ir) / a
    print(p, round(abs(vr) / vs, 3))
print(limites(150, fp=0.95))
```

```text
100 0.986
300 0.842
(381, 90, 401)
```

Con 100 MW, el extremo queda al 98,6 %. Con 300 MW, al 84,2 %: inadmisible. Con factor de potencia 0,95, el límite de caída baja de 178 a 90 MW (la última línea), y ni siquiera los 100 MW cabrían sin aportar reactiva. Habría que compensar reactiva en el centro de datos (sus convertidores pueden hacerlo) o reforzar la red. Esta es la pregunta que se hace en cualquier solicitud de acceso a la red, y la respuesta no la da la corriente nominal de la línea.
</details>
