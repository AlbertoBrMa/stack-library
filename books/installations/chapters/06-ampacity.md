# La sección por calentamiento

Pregunta a cualquiera que haya hecho una instalación cuánta corriente aguanta un conductor de 2,5 mm² y te dirá un número sin pensar: 16 A, 20 A, 21 A, «depende». La respuesta buena es la última, y este capítulo explica de qué depende. El capítulo 5 dejó el cable convertido en una resistencia que se calienta dentro de un aislamiento con una temperatura máxima. La **intensidad admisible** Iz es la corriente que, en régimen permanente, lleva el conductor justo a esa temperatura. No es una propiedad del cable: es una propiedad del cable **en un sitio**. El mismo conductor admite 16 A dentro de un tabique con aislante térmico y 26 A sobre una bandeja al aire.

Al terminar sabrás leer la tabla de intensidades admisibles de la Guía Técnica de la ITC-BT-19 (qué es cada método, cada columna, «2x» y «3x»), corregirla por temperatura ambiente, agrupamiento y terreno, y sabrás de dónde salen sus números: programarás el balance de calor de un cable al aire y lo compararás con la tabla. Es el primero de los tres criterios con los que se elige una sección; los otros dos, la caída de tensión y el cortocircuito, son los capítulos 7 y 8.

## De la temperatura máxima a la corriente admisible

La ecuación del régimen permanente del capítulo 5, θc = θa + n·I²·R'(θc)·Rth, despejada para el caso límite θc = θmáx, da la intensidad admisible:

**Iz = √[(θmáx − θa) / (n · R'(θmáx) · Rth)]**

Todo lo que se puede variar está ahí:

- **θmáx** depende del aislamiento: 70 °C los termoplásticos, 90 °C los termoestables.
- **θa** es la temperatura del ambiente: del aire (40 °C de referencia en España) o del terreno (25 °C).
- **n** es el número de **conductores cargados**: dos en un circuito monofásico (fase y neutro llevan la misma corriente), tres en uno trifásico equilibrado (el neutro no lleva corriente y no cuenta). El conductor de protección nunca cuenta.
- **R'** depende de la sección y del metal.
- **Rth**, la resistencia térmica entre el conductor y el ambiente, depende de **todo lo demás**: aislamiento, cubierta, tubo, pared, aire, otros cables cerca.

Fíjate en la raíz. La corriente no es proporcional a nada: duplicar la diferencia de temperatura disponible solo multiplica Iz por 1,41, y duplicar la resistencia térmica la divide por 1,41. Y como R' baja con la sección pero el cable grueso tiene menos superficie por unidad de sección para soltar el calor, Iz crece más despacio que la sección: de 2,5 a 25 mm² (diez veces más cobre) la corriente admisible se multiplica por cuatro, no por diez.

La norma que fija las intensidades admisibles en España es la que cita el REBT, la UNE 20460-5-523, cuya edición de 2004 resume la tabla A de la Guía Técnica de Aplicación de la ITC-BT-19 (GUÍA-BT-19, edición de febrero de 2009); la propia ITC-BT-19 trae una tabla 1 con los valores de la edición de 1994, que la guía dice que difieren hasta un 10 % y recomienda no usar. La serie se ha renumerado después como UNE-HD 60364-5-52, que es la que citan ya la GUÍA-BT-ANEXO 2 (edición de febrero de 2026) y las fichas de los fabricantes; sus valores difieren de la tabla A en algún amperio. Aquí uso la tabla A, que es pública.

## Los métodos de instalación de referencia

La norma no tabula cada forma posible de montar un cable: define unos **métodos de referencia**, ensayados o calculados, y asigna cada sistema real al método que se le parece térmicamente. La tabla B de la GUÍA-BT-19 hace la asignación. Los que importan en una vivienda o un local:

| Método | Qué es | Ejemplos de la tabla B |
|---|---|---|
| A1 | conductores aislados en tubo, en una pared **térmicamente aislante** | tubo empotrado en un tabique con aislante; molduras; marcos de puertas y ventanas |
| A2 | cable multiconductor en tubo, en pared térmicamente aislante | |
| B1 | conductores aislados en tubo **sobre o en obra de fábrica** | tubo empotrado en ladrillo o yeso; tubo sobre la pared; canales; falsos techos |
| B2 | cable multiconductor en tubo o canal en obra | |
| C | cable directamente sobre la pared, o sobre una bandeja no perforada | grapado a la pared; empotrado sin tubo |
| E | cable multiconductor al aire, separado de la pared, o en bandeja perforada | bandejas perforadas, de rejilla o de escalera |
| F | cables unipolares en contacto, al aire | como E, para unipolares |
| D | enterrado (directamente o en tubo) | tablas aparte |

![Seis pequeños dibujos en corte de cómo puede ir un circuito monofásico de dos conductores de 2,5 milímetros cuadrados, ordenados de peor a mejor refrigeración, cada uno con su intensidad admisible de la tabla A de la GUÍA-BT-19 para aislamiento de PVC. A2: un cable con cubierta dentro de un tubo dentro de una pared con aislante térmico, 16 amperios. A1: dos conductores aislados en un tubo dentro de una pared con aislante, 17,5 amperios. B2: un cable con cubierta en un tubo empotrado en ladrillo, 18,5 amperios. B1: dos conductores en un tubo empotrado en ladrillo, 21 amperios. C: un cable con cubierta grapado directamente a la pared, 23 amperios. E: un cable con cubierta sobre una bandeja perforada, al aire, 26 amperios. Debajo de cada dibujo, la resistencia térmica que implica la tabla, de 6,1 a 2,3 kelvin metro por vatio para el circuito.](figures/06-installation-methods.svg "El mismo conductor de 2,5 mm²: de 16 a 26 A según por dónde vaya")

La tabla A da la corriente para cada método, número de conductores cargados («2x» monofásico, «3x» trifásico) y aislamiento, a 40 °C de ambiente. Sus doce columnas son una simplificación: la norma tiene una tabla por método y la guía junta en la misma columna los casos que coinciden. Extraigo de ella lo que usa este libro, en un formato que se pueda programar:

```python
import math

# Tabla A de la GUÍA-BT-19: columnas 2 a 13 (cobre, al aire, 40 °C), en amperios
TABLA_A = {
    1.5: (11, 11.5, 13, 13.5, 15, 16, 16.5, 19, 20, 21, 24, None),
    2.5: (15, 16, 17.5, 18.5, 21, 22, 23, 26, 26.5, 29, 33, None),
    4: (20, 21, 23, 24, 27, 30, 31, 34, 36, 38, 45, None),
    6: (25, 27, 30, 32, 36, 37, 40, 44, 46, 49, 57, None),
    10: (34, 37, 40, 44, 50, 52, 54, 60, 65, 68, 76, None),
    16: (45, 49, 54, 59, 66, 70, 73, 81, 87, 91, 105, None),
    25: (59, 64, 70, 77, 84, 88, 95, 103, 110, 116, 123, 140),
}
# Columna de la tabla para (método, conductores cargados, aislamiento); Z1 cuenta como PVC
COLUMNA = {
    ("A1", 2, "PVC"): 4, ("A1", 3, "PVC"): 3, ("A1", 2, "XLPE"): 7, ("A1", 3, "XLPE"): 6,
    ("A2", 2, "PVC"): 3, ("A2", 3, "PVC"): 2, ("B2", 2, "PVC"): 5, ("B2", 3, "PVC"): 4,
    ("B1", 2, "PVC"): 6, ("B1", 3, "PVC"): 5, ("B1", 2, "XLPE"): 10, ("B1", 3, "XLPE"): 8,
    ("C", 2, "PVC"): 8, ("C", 3, "PVC"): 6, ("C", 2, "XLPE"): 11, ("C", 3, "XLPE"): 9,
    ("E", 2, "PVC"): 9, ("E", 3, "PVC"): 7, ("E", 2, "XLPE"): 12, ("E", 3, "XLPE"): 10,
}

def iz_tabla(seccion, metodo, cargados=2, aislamiento="PVC"):
    return TABLA_A[seccion][COLUMNA[(metodo, cargados, aislamiento)] - 2]

print(iz_tabla(2.5, "B1"), iz_tabla(2.5, "B1", 3), iz_tabla(2.5, "B1", 2, "XLPE"))  # => 21 18.5 26.5
print([iz_tabla(s, "B1") for s in (1.5, 2.5, 4, 6, 10, 16)])  # => [15, 21, 27, 36, 50, 66]
```

La segunda línea son las intensidades admisibles de los circuitos de una vivienda: conductores de cobre con aislamiento termoplástico (H07V-K o H07Z1-K), dos cargados, en tubo empotrado en obra. Compáralas con la tabla 1 de la ITC-BT-25: C1 (1,5 mm², 10 A), C2 (2,5 mm², 16 A), C4 (4 mm², 20 A), C3, C8 y C9 (6 mm², 25 A). La nota (5) de esa tabla lo dice: las secciones mínimas corresponden a «dos conductores y tierra con aislamiento de PVC bajo tubo empotrado en obra». Cada sección mínima de la ITC-BT-25 es la que, en ese montaje, admite más corriente que el automático del circuito, con un margen del 30–50 %. Si el montaje real es peor (un tabique con aislante, método A1: 13 A con 1,5 mm² y 17,5 A con 2,5 mm²), el margen se estrecha; el capítulo 16 comprobará la regla In ≤ Iz.

La tercera cifra de la primera línea responde a la pregunta del capítulo 5: con XLPE, el mismo conductor admite 26,5 A en lugar de 21, un 26 % más; en las demás secciones, entre un 26 y un 33 %.

## Lo que la tabla esconde: una resistencia térmica

Cada casilla de la tabla es, en el fondo, una resistencia térmica. Con la fórmula de Iz al revés, Rth = (θmáx − θa)/(n·Iz²·R'), puedes sacar cuánto le cuesta al calor salir en cada método:

```python
R20 = {1.5: 13.30, 2.5: 7.98, 4: 4.95, 6: 3.30, 10: 1.91, 16: 1.21, 25: 0.78}   # Ω/km, clase 5

def r_metro(s, theta):                     # Ω/m del conductor de cobre a θ °C
    return R20[s] / 1000 * (234.5 + theta) / (234.5 + 20)

for metodo in ("A2", "A1", "B2", "B1", "C", "E"):
    iz = iz_tabla(2.5, metodo)
    rth = (70 - 40) / (2 * iz ** 2 * r_metro(2.5, 70))
    print(f"{metodo:2} {iz:5} A  {rth:.2f} K·m/W")
```

```text
A2    16 A  6.14 K·m/W
A1  17.5 A  5.13 K·m/W
B2  18.5 A  4.59 K·m/W
B1    21 A  3.56 K·m/W
C     23 A  2.97 K·m/W
E     26 A  2.32 K·m/W
```

(He usado la resistencia máxima de la clase 5; la norma parte de sus propios datos de conductor, así que estos números son la resistencia térmica que **implica** la tabla para un cable real, no la que usó la norma, que no es pública.) Entre la peor y la mejor refrigeración hay un factor 2,6 en resistencia térmica, que en corriente es √2,6 = 1,6. Y la escala tiene sentido físico: el método A tiene la manta del aislante térmico; el B, una pared de obra que conduce el calor razonablemente; el C se ahorra el tubo y la capa de aire entre el conductor y el tubo; el E tiene aire por todos lados.

El dato de B1, unos 3,5 K·m/W, es el que el capítulo 5 usó para estimar la constante de tiempo térmica de un circuito empotrado.

## La temperatura ambiente

Las tablas españolas están a 40 °C de aire y 25 °C de terreno, más altas que las de la IEC (30 °C y 20 °C), porque el verano en buena parte de España se acerca a esos valores. Si el ambiente es otro, Iz cambia. Por la fórmula, a igualdad de todo lo demás:

**Iz(θa) / Iz(40 °C) = √[(θmáx − θa) / (θmáx − 40)]**

Es exactamente la forma de las tablas 13 (aire) y 6 (terreno, con 25 °C en lugar de 40) de la ITC-BT-07, que el BOE da con dos decimales:

```python
def factor_ambiente(theta_a, theta_max, theta_ref=40):
    return math.sqrt((theta_max - theta_a) / (theta_max - theta_ref))

tabla_13 = {90: {10: 1.27, 20: 1.18, 30: 1.10, 50: 0.90, 60: 0.77},
            70: {10: 1.41, 20: 1.29, 30: 1.15, 50: 0.81, 60: 0.58}}
for theta_max, fila in tabla_13.items():
    calculado = [round(factor_ambiente(t, theta_max), 2) for t in fila]
    print(theta_max, calculado, list(fila.values()))
```

```text
90 [1.26, 1.18, 1.1, 0.89, 0.77] [1.27, 1.18, 1.1, 0.9, 0.77]
70 [1.41, 1.29, 1.15, 0.82, 0.58] [1.41, 1.29, 1.15, 0.81, 0.58]
```

Coinciden salvo en la última cifra de tres valores (redondeos de la tabla). Lo importante es la asimetría: un termoplástico a 60 °C de ambiente ha gastado dos tercios de su margen y pierde el 42 % de su corriente; un termoestable, solo el 23 %. Por eso en locales calientes (salas de calderas, cubiertas al sol, el interior de un cuadro cargado) se prefieren los aislamientos de 90 °C.

![Gráfica del factor de corrección de la intensidad admisible frente a la temperatura ambiente, de 10 a 60 grados. Dos curvas calculadas con la raíz cuadrada del cociente de márgenes térmicos: la de los aislamientos de 70 grados (termoplásticos) va de 1,41 a 10 grados a 0,58 a 60 grados; la de 90 grados (termoestables), de 1,27 a 0,77, más plana. Las dos valen 1 a 40 grados, la referencia de las tablas españolas al aire. Sobre cada curva, los puntos de la tabla 13 de la ITC-BT-07, que caen encima. Una nota marca 30 grados, la referencia de las tablas de la IEC: a esa temperatura el factor es 1,15 para 70 grados y 1,10 para 90 grados.](figures/06-ambient-factor.svg "El factor de temperatura sale de la raíz del margen térmico que queda")

Un detalle útil cuando leas fichas de otros países o la norma IEC original: las tablas a 30 °C dan corrientes mayores, y para pasarlas a 40 °C hay que dividir por 1,15 (PVC) o 1,10 (XLPE). Es lo que hacen las fichas de Prysmian al revés: «para temperatura ambiente de 30 ºC multiplicar las intensidades por 1,1», dice la del RZ1-K, de XLPE. Una hoja de cálculo que mezcle una tabla de 30 °C con la costumbre española de 40 °C se equivoca un 10–15 % hacia el lado peligroso, y es un error típico en las memorias generadas con plantillas de otro país (o por una IA que ha leído más IEC que guías españolas).

## Agrupamiento

Un cable solo suelta su calor a un entorno frío. Si tiene vecinos que también se calientan, el entorno está más caliente y su resistencia térmica efectiva sube. La tabla E de la GUÍA-BT-19 da los factores de reducción por número de circuitos agrupados:

| Disposición | 1 | 2 | 3 | 4 | 6 | 9 |
|---|---|---|---|---|---|---|
| Empotrados o embutidos | 1,00 | 0,80 | 0,70 | 0,70 | 0,55 | 0,50 |
| Capa única sobre pared o suelo | 1,00 | 0,85 | 0,80 | 0,75 | 0,70 | 0,70 |
| Capa única en bandeja perforada | 1,00 | 0,90 | 0,80 | 0,75 | 0,75 | 0,70 |

con tres matices que la guía explica y que se olvidan con facilidad:

- Los factores **no se aplican** si los circuitos van juntos menos de 2 m, «por ejemplo en la salida de varios circuitos de un cuadro de mando y protección».
- Son para grupos de cables **cargados por igual**. Un cable que nunca lleve más del 30 % de su carga nominal puede no contarse (lo dice la GUÍA-BT-ANEXO 2).
- Los factores se **multiplican** con los de temperatura: un grupo de circuitos en un ambiente caliente pierde por las dos cosas.

En una vivienda el agrupamiento aparece donde menos se espera: en el tubo que sube del cuadro a la planta de arriba, por el que pasan cuatro circuitos durante cinco metros, o en un falso techo por el que van todos juntos. Con tres circuitos empotrados juntos, el conductor de 2,5 mm² del C2 se queda en:

```python
iz_c2 = iz_tabla(2.5, "B1") * 0.70
print(round(iz_c2, 1), iz_c2 >= 16)  # => 14.7 False
```

14,7 A: menos que los 16 A de su automático. El circuito puede llevar 16 A durante horas sin que nada dispare, y sus conductores pasarán de 70 °C (cuánto, lo calcula la avería del final). La ITC-BT-25 da secciones **mínimas**; el proyectista tiene que comprobar si el montaje real las respeta.

## Bajo tierra

Un cable enterrado suelta el calor al terreno, y el terreno es un conductor térmico mediocre que además depende de la humedad: la tabla C de la GUÍA-BT-19 da resistividades térmicas desde 0,4 K·m/W en terreno inundado hasta 3 K·m/W en piedra granítica. Las tablas de cables enterrados fijan unas condiciones de referencia (en la tabla D de la guía, para cables de 0,6/1 kV en tubo: 25 °C de terreno, 1,5 K·m/W, 0,70 m de profundidad) y los factores de corrección de la ITC-BT-07 (tablas 6 a 9) ajustan la temperatura del terreno, su resistividad, el agrupamiento y la profundidad.

```python
TABLA_D_CU_2_XLPE = {6: 58, 10: 77, 16: 100, 25: 130}   # A, tubo enterrado, 2 cargados
iz_di = TABLA_D_CU_2_XLPE[16] * factor_ambiente(30, 90, theta_ref=25)
print(round(factor_ambiente(30, 90, theta_ref=25), 2), round(iz_di))  # => 0.96 96
```

La derivación individual de la vivienda de referencia (capítulo 7) va en un tubo enterrado de 20 m entre la caja de protección y medida, en la linde de la parcela, y la casa: con cable RZ1-K de 16 mm² y el terreno a 30 °C en verano, admite 96 A, más del doble de los 40 A de su interruptor general. Ahí la sección no la decide el calentamiento, sino la caída de tensión.

Una advertencia que la propia tabla C lleva implícita: el terreno se seca alrededor de un cable caliente. Si un cable enterrado trabaja muy cargado durante mucho tiempo, el agua migra lejos de él, la resistividad térmica local sube y el cable se calienta más, en otra realimentación positiva. Es una de las razones por las que las distribuidoras dimensionan sus redes subterráneas con la resistividad de referencia de un terreno seco y con margen.

## Con el ordenador: el balance de calor de un cable al aire

Ahora al revés: en lugar de deducir la resistencia térmica de la tabla, la calculo desde la física y obtengo Iz para compararla con la tabla. El caso más limpio es un cable multiconductor al aire (método E): un RZ1-K de dos conductores sobre una bandeja perforada, con 40 °C de ambiente. El calor tiene tres obstáculos en serie:

1. **El aislamiento de cada conductor**, un tubo de XLPE: Ti = ρXLPE/(2π) · ln(d1/dc), con dc el diámetro del conductor y d1 el del conductor aislado (la resistencia térmica de un cilindro hueco, la misma forma que la de un cable coaxial en electricidad).
2. **El relleno y la cubierta**, que rodean a los dos conductores aislados: lo aproximo por otro cilindro hueco entre el diámetro 2·d1 que ocupan los dos conductores y el exterior D, con la potencia de los dos.
3. **La superficie**, que suelta el calor por convección natural y por radiación: q = h·π·D·(θs − θa), con h = hconv + hrad.

Para la convección natural del aire alrededor de un cilindro horizontal uso la correlación simplificada clásica hconv = 1,32·(Δθ/D)^0,25 W/(m²·K), y para la radiación, hrad = ε·σ·(Ts⁴ − Ta⁴)/(Ts − Ta) con una emisividad de 0,9, típica de una superficie plástica. La resistividad térmica del XLPE, 3,5 K·m/W, es la que se usa habitualmente en el cálculo de cables (la de la IEC 60287), y la tomo también para el relleno y la cubierta, a falta de un dato del fabricante: es una **suposición**. Los diámetros, de las fichas: el exterior del RZ1-K de dos conductores (Prysmian), el espesor de XLPE de 0,7 mm hasta 16 mm² (catálogo de Prysmian) y el diámetro del haz de hilos, deducido del conductor H07Z1-K de la misma sección (diámetro exterior menos dos espesores de aislamiento).

```python
SIGMA = 5.670e-8                                   # W/(m²·K⁴)
RHO_TERMICA = 3.5                                  # K·m/W: XLPE, y supuesta para la cubierta
EMISIVIDAD = 0.9
D_EXTERIOR = {1.5: 9.8, 2.5: 10.6, 4: 11.6, 6: 12.7, 10: 14.5, 16: 16.5}   # mm, RZ1-K 2x
D_CONDUCTOR = {1.5: 1.6, 2.5: 2.0, 4: 2.5, 6: 3.1, 10: 4.1, 16: 5.1}       # mm, haz de hilos
T_XLPE = 0.7                                       # mm de aislamiento

def h_superficie(ts, ta, d):
    conv = 1.32 * ((ts - ta) / d) ** 0.25
    rad = EMISIVIDAD * SIGMA * ((ts + 273.15) ** 4 - (ta + 273.15) ** 4) / (ts - ta)
    return conv + rad

def temperatura_superficie(q, ta, d):
    """Bisección: la superficie a la que h·π·D·(θs − θa) = q."""
    lo, hi = ta + 1e-6, ta + 300
    for _ in range(60):
        ts = (lo + hi) / 2
        if h_superficie(ts, ta, d) * math.pi * d * (ts - ta) > q:
            hi = ts
        else:
            lo = ts
    return ts

def temperatura_conductor(i, s, ta=40):
    d, dc = D_EXTERIOR[s] / 1000, D_CONDUCTOR[s] / 1000
    d1 = dc + 2 * T_XLPE / 1000
    t_ais = RHO_TERMICA / (2 * math.pi) * math.log(d1 / dc)
    t_cub = RHO_TERMICA / (2 * math.pi) * math.log(d / (2 * d1))
    theta = 90.0
    for _ in range(50):                            # la resistencia depende de la temperatura
        w = i ** 2 * r_metro(s, theta)             # W/m por conductor
        ts = temperatura_superficie(2 * w, ta, d)
        theta = ts + 2 * w * t_cub + w * t_ais
    return theta

def iz_calculada(s, theta_max=90, ta=40):
    lo, hi = 1.0, 300.0
    for _ in range(50):
        i = (lo + hi) / 2
        if temperatura_conductor(i, s, ta) > theta_max:
            hi = i
        else:
            lo = i
    return i

for s in D_EXTERIOR:
    calc, tabla = iz_calculada(s), iz_tabla(s, "E", 2, "XLPE")
    print(f"{s:>4} mm²: calculada {calc:5.1f} A, tabla {tabla:3} A, cociente {calc / tabla:.2f}")
```

```text
 1.5 mm²: calculada  25.7 A, tabla  24 A, cociente 1.07
 2.5 mm²: calculada  34.5 A, tabla  33 A, cociente 1.04
   4 mm²: calculada  45.8 A, tabla  45 A, cociente 1.02
   6 mm²: calculada  58.8 A, tabla  57 A, cociente 1.03
  10 mm²: calculada  82.7 A, tabla  76 A, cociente 1.09
  16 mm²: calculada 110.3 A, tabla 105 A, cociente 1.05
```

Un modelo de cuarenta líneas, con datos de catálogo y una suposición sobre la cubierta, se queda entre un 2 y un 9 % por encima de la tabla, siempre por encima. Que la tabla sea algo más conservadora es lo esperable: las normas de cálculo usan coeficientes de convección prudentes, no cuentan con que el cable esté perfectamente expuesto al aire y redondean hacia abajo. Y dice mucho de dónde está el calor:

```python
s, i = 2.5, 33
d, dc = D_EXTERIOR[s] / 1000, D_CONDUCTOR[s] / 1000
d1 = dc + 2 * T_XLPE / 1000
w = i ** 2 * r_metro(s, 90)
ts = temperatura_superficie(2 * w, 40, d)
salto_cubierta = 2 * w * RHO_TERMICA / (2 * math.pi) * math.log(d / (2 * d1))
salto_aislamiento = w * RHO_TERMICA / (2 * math.pi) * math.log(d1 / dc)
print(round(2 * w, 1), round(ts - 40, 1), round(salto_cubierta, 1), round(salto_aislamiento, 1))  # => 22.2 37.6 5.5 3.3
```

Con 33 A, el circuito suelta 22 W por metro. El conductor queda a unos 86 °C, 46 K por encima del aire: de ellos, 37,6 K se pierden entre la superficie y el aire, 5,5 en la cubierta y el relleno y 3,3 en el aislamiento del conductor. **La resistencia térmica que manda es la de la superficie**, no la del aislamiento. Eso explica por qué el entorno pesa tanto (A1 frente a E es casi un factor 3 en resistencia térmica), por qué el agrupamiento es grave (los vecinos calientan el aire en el que se apoya ese 80 % del salto) y por qué el sol directo sobre una canalización, que añade calor en la superficie, obliga a reducir la corriente: las fichas de Prysmian piden multiplicar por 0,85.

!!! nota "Lo que este modelo no hace"
    La norma de cálculo de cables (la IEC 60287, de pago) tiene fórmulas más finas para cada una de estas piezas: la geometría real de los conductores dentro de la cubierta, la convección según la disposición, las pérdidas en pantallas y armaduras, el efecto pelicular en secciones grandes. Para dimensionar se usa la tabla, no este programa. Pero el programa enseña lo que la tabla no dice: cuánto margen hay, de dónde sale y qué lo puede romper.

![Gráfica de la intensidad admisible frente a la sección, de 1,5 a 16 milímetros cuadrados, en escala logarítmica en los dos ejes, para un cable RZ1-K de dos conductores al aire a 40 grados. Una curva continua con los valores del balance de calor programado (25,7; 34,5; 45,8; 58,8; 82,7 y 110,3 amperios) y unos puntos con los de la tabla A de la GUÍA-BT-19, método E (24, 33, 45, 57, 76 y 105 amperios), siempre un poco por debajo de la curva. Un rótulo indica que el modelo da como mucho un 9 % más que la tabla y que la pendiente de la curva es 0,62: la corriente crece como la sección elevada a algo más de 0,6, de modo que diez veces más sección no dan diez veces más corriente, sino unas cuatro.](figures/06-model-vs-table.svg "El balance de calor programado frente a la tabla: entre un 2 y un 9 % por encima")

## Avería

**El desván.** Una vivienda unifamiliar con la bomba de calor de la calefacción (circuito C8: automático de 25 A, conductores H07Z1-K de 6 mm²) y el aire acondicionado (C9: también 25 A y 6 mm²). Las dos unidades exteriores están en la cubierta, y sus dos circuitos suben juntos por el desván, en un mismo tubo grapado a una viga durante ocho metros. En verano, el desván llega a 50 °C. En la revisión periódica, el técnico encuentra el tubo deformado y el aislamiento de los conductores amarillento y rígido en ese tramo, y perfecto en el resto. Ningún automático ha disparado nunca. Con las dos máquinas a plena potencia en una ola de calor (la bomba de calor también enfría, y las dos funcionan a la vez), cada circuito lleva unos 25 A durante horas. ¿Qué ha pasado?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

En el resto de la casa, el C8 y el C9 van cada uno en su tubo empotrado (B1, 2 conductores, PVC): 36 A, holgados frente a 25. En el desván se juntan dos cosas que la tabla de la ITC-BT-25 no puede prever: **dos circuitos en el mismo tubo** durante más de 2 m (factor 0,80) y **50 °C de ambiente** (factor 0,82 para 70 °C).

```python
iz_desvan = iz_tabla(6, "B1") * 0.80 * factor_ambiente(50, 70)
theta = 50 + (70 - 50) * (25 / iz_desvan) ** 2      # fórmula [17] de la GUÍA-BT-ANEXO 2
print(round(iz_desvan, 1), round(theta, 1))  # => 23.5 72.6
```

La intensidad admisible del tramo baja a 23,5 A, por debajo de la del automático. Con 25 A, el conductor trabaja a unos 73 °C, por encima de sus 70 °C. No hay incendio ni disparo, porque 25 A es justo la corriente asignada del automático, que no tiene por qué disparar nunca con ella: hay **envejecimiento acelerado** del aislamiento en el tramo caliente, que es lo que ha visto el técnico. (La fórmula de la guía, θ = θ0 + (θmáx − θ0)·(I/Imáx)², es la del régimen permanente con la raíz despejada; ignora la variación de R con la temperatura, una aproximación aceptable tan cerca del límite.)

La regla que se ha roto es In ≤ Iz (capítulo 16): la Iz que cuenta es la del **tramo más desfavorable** del recorrido, no la del tramo típico. Las soluciones, por orden de sencillez: separar los dos circuitos en tubos distintos (el factor 0,80 desaparece: 36 × 0,82 = 29,4 A ≥ 25), pasar a 10 mm² en el tramo… lo que obliga a hacerlo en todo el circuito, que debe tener sección uniforme, o usar conductores de XLPE, que a 50 °C conservan el 89 % y no el 82 %. Las decide y ejecuta la empresa instaladora; lo que el cálculo enseña es que la avería no estaba en ningún componente, sino en el montaje.
</details>

## Resumen

- La **intensidad admisible** Iz es la corriente que lleva el conductor a su temperatura máxima en régimen permanente: Iz = √[(θmáx − θa)/(n·R'·Rth)]. Depende del cable y **del sitio**.
- La tabla A de la GUÍA-BT-19 (UNE 20460-5-523:2004, la de referencia del REBT; hoy UNE-HD 60364-5-52) da Iz al aire a 40 °C por **método de instalación** (A1, A2, B1, B2, C, E, F), **conductores cargados** (2 en monofásico, 3 en trifásico) y **aislamiento** (PVC y Z1 iguales; XLPE entre un 26 y un 33 % más).
- Las secciones mínimas de la ITC-BT-25 corresponden al método B1 con PVC: 15, 21, 27 y 36 A para 1,5, 2,5, 4 y 6 mm².
- Cada casilla equivale a una **resistencia térmica**: para 2,5 mm² monofásico, de 6,1 K·m/W (A2) a 2,3 (E).
- El factor de **temperatura** es √[(θmáx − θa)/(θmáx − θref)]: el de las tablas 6 y 13 de la ITC-BT-07. Las tablas españolas están a 40 °C (aire) y 25 °C (terreno); las de la IEC, a 30 °C y 20 °C.
- El **agrupamiento** reduce Iz (0,70 con tres circuitos empotrados) salvo en tramos de menos de 2 m; se multiplica con el de temperatura.
- Un balance de calor programado con datos de catálogo reproduce la tabla con un 2–9 % de margen, y muestra que **la mayor parte del salto de temperatura está en la superficie** del cable: por eso manda el entorno.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un circuito trifásico equilibrado de cuatro conductores (tres fases y neutro) se calcula con «3x» y no con «4x»? ¿Cuándo dejaría de valer?</summary>

Porque en un sistema trifásico equilibrado las tres corrientes de fase suman cero y el neutro no lleva corriente: solo hay tres conductores que disipan I²R. El neutro está, pero no calienta.

Deja de valer cuando el neutro **sí** lleva corriente. Hay dos casos. El desequilibrio: si una fase lleva mucha más carga que las otras, el neutro lleva la diferencia, pero entonces alguna fase lleva menos, y el calor total suele quedar por debajo del caso equilibrado con la corriente de la fase más cargada. Y los **armónicos de orden tres** de las cargas electrónicas (fuentes de alimentación, drivers de LED), que en lugar de anularse en el neutro se **suman**: con muchas cargas de ese tipo, el neutro puede llevar más corriente que las fases. Entonces hay cuatro conductores cargados y las normas piden reducir la corriente admisible o dimensionar el neutro por su propia corriente. Lo verás en el capítulo 21. Por eso la ITC-BT-19 pide que en las instalaciones interiores el neutro tenga, salvo justificación, la misma sección que las fases.
</details>

<details class="ej" markdown="1">
<summary>2. Un local tiene un circuito trifásico de 10 mm² de cobre con XLPE en bandeja perforada (método E), junto a otros tres circuitos iguales en la misma bandeja, en capa única, y una sala que llega a 45 °C. ¿Cuál es su Iz? ¿Podría protegerse con un automático de 50 A?</summary>

Tabla A, método E, tres conductores cargados, XLPE: columna 10. Para 10 mm², 65 A. Factores: cuatro circuitos en capa única en bandeja perforada, 0,75 (tabla E); 45 °C con aislamiento de 90 °C, √(45/50) = 0,95.

```python
iz = iz_tabla(10, "E", 3, "XLPE") * 0.75 * factor_ambiente(45, 90)
print(iz_tabla(10, "E", 3, "XLPE"), round(iz, 1))  # => 65 46.2
```

46,2 A. Un automático de 50 A no cumple In ≤ Iz: haría falta uno de 40 A, si la carga lo permite, o subir a 16 mm² (87 A en la tabla; 87 × 0,75 × 0,95 = 62 A). Fíjate en que ninguno de los dos factores es grave por separado (un 25 % y un 5 %); juntos se llevan casi el 30 % de la corriente.
</details>

<details class="ej" markdown="1">
<summary>3. Una hoja de cálculo de una memoria técnica, hecha con una plantilla, da para 2,5 mm² de cobre con PVC en tubo empotrado 24 A. ¿De dónde puede salir ese número, y por qué es un problema?</summary>

24 A no está en la columna de B1 con dos conductores (21 A). Pero 21 × 1,15 = 24,2: es el valor a **30 °C** de ambiente, el de las tablas de la IEC. La norma IEC 60364-5-52, que es pública en su contenido a través de muchas fichas de fabricantes de otros países, da para ese caso 24 A a 30 °C; la plantilla la ha tomado sin pasar a la referencia española de 40 °C.

```python
print(round(21 * factor_ambiente(30, 70), 1))  # => 24.2
```

El problema no está en el número, sino en la mezcla: con 24 A, un automático de 20 A en 2,5 mm² parecería correcto, y en una pared a 40 °C no lo es (20 A con Iz = 21 A sí cumple, pero por un amperio, no por cuatro). Revisa siempre las condiciones de referencia de cualquier tabla que te llegue: temperatura ambiente, método, número de conductores cargados y aislamiento. Es lo primero que hay que comprobar en una hoja generada por IA o heredada de otro proyecto.
</details>
