# La previsión de cargas

Suma la potencia de todo lo que hay en una casa moderna: placa de inducción, horno, bomba de calor, aire acondicionado, lavadora, lavavajillas, secadora, termo, iluminación, el ordenador y la televisión. Salen fácilmente más de 20 kW. Y, sin embargo, la casa funciona con una instalación de 9,2 kW y un contrato de 5 o 6 kW. No es magia ni ahorro a costa de la seguridad: es que nunca está todo encendido a la vez, y eso se puede medir y, con cuidado, prever. Toda la instalación se dimensiona a partir de esa previsión: el IGA, la derivación individual, la línea general de un edificio, la acometida y hasta el transformador del barrio.

Este capítulo explica cómo lo hace el REBT. Primero, las palabras: potencia instalada, prevista, contratada y demandada. Después, la ITC-BT-10, con los grados de electrificación de una vivienda y los coeficientes de simultaneidad de un edificio, y la ITC-BT-25, con los circuitos mínimos y la fórmula con la que se calcula cada uno. Aplicado a la vivienda de referencia, a un bloque de pisos y al centro de transformación del capítulo 3, termina con una pregunta que se oye cada vez más: si todos los vecinos ponen bomba de calor y cargador del coche, ¿siguen valiendo estas tablas?

## Cuatro potencias que no son la misma

- **Potencia instalada**: la suma de las potencias asignadas de todos los receptores. En una vivienda grande, más de 20 kW. No sirve para dimensionar casi nada, porque nunca se usa entera.
- **Potencia prevista**: la que fija la ITC-BT-10 para dimensionar la instalación. En una vivienda es la «capacidad máxima de la instalación, definida ésta por la intensidad asignada del interruptor general automático» (apartado 2.2). Es la que figura en el certificado de instalación.
- **Potencia contratada**: la que paga el titular cada mes y vigila el contador (capítulo 3). La elige el usuario y puede ser menor que la prevista, nunca mayor: la ITC-BT-10 dice que la prevista se fija «independientemente de la potencia a contratar por cada usuario».
- **Potencia demandada**: la que de verdad se consume en cada instante. La que importa físicamente, y la única que no se conoce de antemano.

La previsión de cargas es el arte de elegir una potencia prevista que cubra la demandada máxima razonable sin pagar por un cable que nunca se va a llenar. El REBT lo resuelve con mínimos: no prohíbe prever más, prohíbe prever menos. La Guía Técnica de la ITC-BT-10 lo dice en su introducción: las previsiones de la instrucción «son los valores teóricos mínimos a considerar» y, si se conoce la demanda real de los usuarios y es mayor, hay que usarla.

## Los grados de electrificación

Para una vivienda, la ITC-BT-10 (en la redacción vigente desde el 30 de junio de 2015) define dos grados:

- **Electrificación básica**: la necesaria para los aparatos de uso común sin obras posteriores. Potencia prevista **no inferior a 5.750 W** a 230 V.
- **Electrificación elevada**: viviendas con más electrodomésticos que la básica, o con calefacción eléctrica, o con aire acondicionado, o con más de 160 m² útiles, o con recarga del vehículo eléctrico en viviendas unifamiliares, o con cualquier combinación. Potencia prevista **no inferior a 9.200 W**.

La Guía Técnica concreta la lista con condiciones que vienen de la ITC-BT-25: sistemas de automatización, secadora, más de 30 puntos de luz, más de 20 tomas de uso general o más de 6 tomas en baños y cocina. Y avisa de que, al estar la previsión atada al calibre del IGA, una básica solo puede ser de 5.750 W (25 A) o de 7.360 W (32 A).

Como la potencia prevista es la que deja pasar el IGA, y los IGA se fabrican en calibres discretos, en la práctica los escalones monofásicos son los de la tabla A de la Guía de la ITC-BT-25 (la misma que la tabla C de la Guía de la ITC-BT-10):

```python
CALIBRES_IGA = (25, 32, 40, 50, 63)    # A


def escalon(potencia_necesaria, u=230):
    """Primer calibre de IGA que cubre la potencia y la potencia prevista que le corresponde."""
    for calibre in CALIBRES_IGA:
        if calibre * u >= potencia_necesaria:
            return calibre, calibre * u
    raise ValueError("más de 14 490 W: suministro trifásico o varios suministros")


print([c * 230 for c in CALIBRES_IGA])  # => [5750, 7360, 9200, 11500, 14490]
print(escalon(5750))  # => (25, 5750)
print(escalon(8000))  # => (40, 9200)
print(escalon(9200))  # => (40, 9200)
```

La vivienda de referencia es elevada por tres motivos a la vez: 165 m² útiles, calefacción con bomba de calor y aire acondicionado. Su potencia prevista es la mínima de la elevada, **9.200 W, con un IGA de 40 A**. ¿Por qué no más, si la potencia instalada pasa de 20 kW? Porque la simultaneidad dentro de una casa es baja, y porque cuando no lo es, se puede gestionar.

## La simultaneidad dentro de la vivienda

La ITC-BT-25 no pide sumar potencias: pide calcular la corriente prevista de cada circuito con una fórmula que lleva dentro dos correcciones:

`I = n · Ia · Fs · Fu`

con n el número de tomas o receptores, Ia la intensidad prevista por toma, Fs el **factor de simultaneidad** (fracción de receptores conectados a la vez) y Fu el **factor de utilización** (fracción media de su potencia máxima que usa cada uno). La tabla 1 de la ITC da los valores para cada tipo de circuito. Calcúlalos:

```python
TABLA1 = {   # circuito: (W por toma, Fs, Fu, máximo de tomas, automático en A), ITC-BT-25
    "C1": (200, 0.75, 0.5, 30, 10),
    "C2": (3450, 0.2, 0.25, 20, 16),
    "C3": (5400, 0.5, 0.75, 2, 25),
    "C4": (3450, 0.66, 0.75, 3, 20),
    "C5": (3450, 0.4, 0.5, 6, 16),
    "C10": (3450, 1, 0.75, 1, 16),
}

for nombre, (w, fs, fu, n, automatico) in TABLA1.items():
    corriente = n * w / 230 * fs * fu
    print(nombre, round(corriente, 2), automatico)
corrientes = {c: round(v[3] * v[0] / 230 * v[1] * v[2], 2) for c, v in TABLA1.items()}
print(corrientes["C1"], corrientes["C2"], corrientes["C3"])  # => 9.78 15.0 17.61
print(corrientes["C4"], corrientes["C5"], corrientes["C10"])  # => 22.28 18.0 11.25
```

Con todas sus tomas ocupadas, el circuito de iluminación (30 puntos de 200 W) prevé 9,8 A, y lo protege un automático de 10 A; el de tomas de uso general (20 bases de 16 A, que juntas podrían pedir 300 A), solo 15 A, con un automático de 16 A. Esa es la simultaneidad en acción: de 20 enchufes, la tabla supone que se usa un 20 %, y a una cuarta parte de su máximo.

Dos circuitos no cuadran. El C4 (lavadora, lavavajillas y termo) da 22,3 A con un automático de 20 A, y el C5 (baños y cocina), 18 A con uno de 16 A. La ITC no explica cómo se eligieron esos automáticos, así que no conviene leer la tabla 1 como un cálculo cerrado, sino como una convención de mínimos. En el C4, además, cada base va «combinada con fusibles o interruptores automáticos de 16 A» (columna del tipo de toma), y la nota (8) permite en su lugar un circuito independiente por aparato con su automático de 16 A: ningún aparato puede pedir más de 16 A, aunque los tres juntos sumen más que el circuito. En la vivienda de referencia, sin termo, el C4 tiene dos tomas y la fórmula da 14,85 A. La lección sirve fuera de este caso: la tabla manda como mínimo exigido, y el diseñador hace bien en no ponerse en el límite.

La simultaneidad también se ve entre circuitos. Sumar los automáticos de los diez circuitos de la vivienda de referencia da muchísimo más que el IGA:

```python
AUTOMATICOS = {"C1": 10, "C2": 16, "C3": 25, "C4": 20, "C5": 16,
               "C6": 10, "C7": 16, "C8": 25, "C9": 25, "C10": 16}
suma = sum(AUTOMATICOS.values())
print(suma)  # => 179
print(round(suma / 40, 1))  # => 4.5
```

179 A de automáticos detrás de un IGA de 40 A: 4,5 veces más. El IGA no está para proteger la suma de los circuitos, sino la derivación individual y el cuadro, dimensionados para la potencia prevista.

## Los circuitos de la vivienda de referencia

La ITC-BT-25 (apartado 2.3) enumera los circuitos mínimos. La electrificación básica tiene cinco: **C1** iluminación, **C2** tomas de uso general y frigorífico, **C3** cocina y horno, **C4** lavadora, lavavajillas y termo, **C5** tomas de baños y auxiliares de cocina. La elevada añade los que procedan: **C6** un segundo C1 por cada 30 puntos de luz, **C7** un segundo C2 por cada 20 tomas o si la superficie útil pasa de 160 m², **C8** calefacción eléctrica, **C9** aire acondicionado, **C10** secadora, **C11** automatización, **C12** circuitos adicionales de los tipos C3 o C4, o un C5 adicional si hay más de 6 tomas, y **C13** la recarga del vehículo eléctrico.

La vivienda de referencia tiene diez:

| Circuito | Uso | Automático | Sección mínima (Cu) | Por qué está |
|---|---|---|---|---|
| C1 | Iluminación | 10 A | 1,5 mm² | Básica |
| C2 | Tomas de uso general y frigorífico | 16 A | 2,5 mm² | Básica |
| C3 | Cocina y horno | 25 A | 6 mm² | Básica |
| C4 | Lavadora y lavavajillas (sin termo: el agua caliente la da la aerotermia) | 20 A | 4 mm² | Básica |
| C5 | Tomas de baños y cocina | 16 A | 2,5 mm² | Básica |
| C6 | Segundo de iluminación | 10 A | 1,5 mm² | 42 puntos de luz, más de 30 |
| C7 | Segundo de tomas | 16 A | 2,5 mm² | 165 m² útiles, más de 160 |
| C8 | Calefacción: bomba de calor aire-agua | 25 A | 6 mm² | Calefacción eléctrica |
| C9 | Aire acondicionado | 25 A | 6 mm² | Aire acondicionado |
| C10 | Secadora | 16 A | 2,5 mm² | Secadora independiente |

Las secciones son las mínimas de la tabla 1 para cobre con aislamiento de PVC bajo tubo empotrado; los capítulos 6 y 7 las comprueban por calentamiento y caída de tensión con las longitudes reales. Los circuitos C8 y C9 tienen además un límite de potencia: «La potencia máxima permisible por circuito será de 5.750 W» (nota 2 de la tabla 1).

Con diez circuitos hacen falta **al menos dos diferenciales**: la ITC-BT-25 pide «como mínimo, un interruptor diferencial [...] por cada cinco circuitos instalados», de 30 mA como máximo y con intensidad asignada no menor que la del IGA. El reparto de la vivienda de referencia pone los cinco circuitos básicos en el primero y los otros cinco en el segundo; el capítulo 12 discute si conviene uno más y de qué tipo, y el 17, cómo se coordinan.

![Esquema unifilar del cuadro general de mando y protección de la vivienda de referencia. Arriba entra la derivación individual de 20 m. Debajo, el interruptor general automático de 40 A. Del IGA bajan dos ramas, cada una con un interruptor diferencial de 40 A y 30 mA. Del primer diferencial cuelgan cinco automáticos: C1 iluminación 10 A, C2 tomas 16 A, C3 cocina y horno 25 A, C4 lavadora y lavavajillas 20 A y C5 baños y cocina 16 A. Del segundo, otros cinco: C6 iluminación 10 A, C7 tomas 16 A, C8 bomba de calor 25 A, C9 aire acondicionado 25 A y C10 secadora 16 A.](figures/04-house-panel.svg "El cuadro de la vivienda de referencia: IGA de 40 A, dos diferenciales y diez circuitos")

¿Bastan 9,2 kW para lo que hay en la casa? Toma unas potencias de ejemplo (no son de ningún aparato concreto): bomba de calor 2,6 kW eléctricos, aire acondicionado 2,2 kW, placa de inducción 7,4 kW, horno 3,0 kW, lavadora 2,0 kW, lavavajillas 1,9 kW, secadora 2,5 kW, frigorífico 0,15 kW e iluminación 0,5 kW. La potencia instalada pasa de 22 kW. Una tarde de invierno con la casa llena puede tener a la vez la bomba de calor, la placa con dos zonas (unos 3,5 kW), el lavavajillas, la iluminación, el frigorífico y medio kilovatio de enchufes: unos 9,2 kW, justo en el límite. La bomba de calor y el aire acondicionado no funcionan a la vez en ningún uso razonable, y la mayoría de las placas de inducción de 7,4 kW permiten limitar su potencia máxima. Es el tipo de razonamiento que la tabla de la ITC-BT-10 resume en un número, y la razón por la que una vivienda con todo eléctrico y coche eléctrico suele necesitar un sistema de gestión de cargas (capítulo 23) o pasar a trifásica (capítulo 27).

## Edificios de viviendas

En un edificio, la ITC-BT-10 (apartado 3) suma cuatro cargas: el conjunto de viviendas, los servicios generales, los locales comerciales y oficinas, y los garajes.

La carga de las viviendas es la media aritmética de sus potencias previstas multiplicada por un **coeficiente de simultaneidad** que crece con el número de viviendas mucho más despacio que el propio número:

| n | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | n > 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Coef. | 1 | 2 | 3 | 3,8 | 4,6 | 5,4 | 6,2 | 7 | 7,8 | 8,5 | 9,2 | 9,9 | 10,6 | 11,3 | 11,9 | 12,5 | 13,1 | 13,7 | 14,3 | 14,8 | 15,3 | 15,3 + (n − 21)·0,5 |

(El texto consolidado del BOE muestra los valores de 19 y 21 viviendas como «14 3» y «15 3», sin la coma; la fórmula de n > 21, que empieza en 15,3, confirma que son 14,3 y 15,3.) Si el edificio está previsto para tarifa nocturna, la simultaneidad es 1: el coeficiente es el número de viviendas, porque la acumulación de calor nocturna hace que todos consuman a la vez.

![Gráfica del coeficiente de simultaneidad de la ITC-BT-10 dividido por el número de viviendas, en porcentaje, frente al número de viviendas de 1 a 100. Vale 100 % hasta 3 viviendas, baja al 85 % con 10, al 74 % con 20 y sigue bajando por la recta de n > 21 hasta el 55 % con 100 viviendas. Una línea discontinua horizontal marca el 50 %, al que tiende la recta para un número muy grande de viviendas.](figures/04-simultaneity.svg "Fracción de la potencia prevista de cada vivienda que la ITC-BT-10 suma en un edificio")

Dividido por n, el coeficiente es la fracción de su potencia prevista con la que cada vivienda «cuenta» en el edificio. Con 3 viviendas o menos, el 100 %; con 20, el 74 %; y para n grande tiende al 50 %, porque cada vivienda nueva añade solo 0,5. Es una ley de los grandes números escrita en una tabla: cuantas más viviendas, más probable es que sus picos no coincidan.

Las demás cargas no tienen simultaneidad (coeficiente 1):

- **Servicios generales**: ascensores, grupos de presión, centrales de calor y frío, alumbrado de portal, escalera y zonas comunes, todo sumado. La Guía da potencias típicas de ascensores tomadas de la NTE ITE-ITA (por ejemplo, 11,5 kW para el ITA-3, de 630 kg y 8 personas a 1 m/s) y de alumbrado por metro cuadrado (portal: 15 W/m² con incandescencia y 8 W/m² con fluorescencia; escalera: 7 y 4 W/m²), valores de 2003 que con LED quedan por encima de lo real.
- **Locales comerciales y oficinas**: 100 W/m² y planta como mínimo, con 3.450 W por local como mínimo.
- **Garajes**: 10 W/m² con ventilación natural y 20 W/m² con ventilación forzada, con un mínimo de 3.450 W.
- **Recarga del vehículo eléctrico** en aparcamientos colectivos de edificios nuevos: 3.680 W por el 10 % de las plazas, con el factor de simultaneidad que corresponda según el esquema de la ITC-BT-52 (apartado 5.2; capítulo 23).

La Guía resuelve un ejemplo que conviene reproducir para fijar el método: un edificio con 12 viviendas de 100 m² sin climatización (básicas, 5.750 W) y 2 áticos de 200 m² (elevadas por superficie, 9.200 W).

```python
SIMULTANEIDAD = (1, 2, 3, 3.8, 4.6, 5.4, 6.2, 7, 7.8, 8.5, 9.2, 9.9, 10.6, 11.3, 11.9,
                 12.5, 13.1, 13.7, 14.3, 14.8, 15.3)


def coeficiente(n):
    if n <= 21:
        return SIMULTANEIDAD[n - 1]
    return 15.3 + (n - 21) * 0.5


def carga_viviendas(potencias):
    media = sum(potencias) / len(potencias)
    return coeficiente(len(potencias)) * media


viviendas = [5750] * 12 + [9200] * 2
print(round(carga_viviendas(viviendas)))  # => 70544
print(coeficiente(30))  # => 19.8
```

Los 70.544 W coinciden con los de la Guía. Fíjate en que la media se hace antes de aplicar el coeficiente: no se aplica una simultaneidad a cada tipo de vivienda por separado.

## Locales, oficinas e industrias

Para edificios comerciales o de oficinas, la ITC-BT-10 (apartado 4) pide como mínimo 100 W/m² y planta, con 3.450 W por local; para concentraciones de industrias, 125 W/m² con 10.350 W por local; siempre con coeficiente 1. Y la frase clave: «la demanda de potencia determinará la carga a prever en estos casos que no podrá ser nunca inferior a los siguientes valores». Es decir, en un local se calcula la demanda real a partir de sus receptores, y los W/m² solo son un suelo.

El local comercial de referencia lo enseña. Sus 250 m² darían como mínimo 25 kW, pero su lista de receptores (iluminación, tomas, cámara frigorífica, murales refrigerados, una bomba de calor de 15 kW, el extractor con el motor de 4 kW de *Máquinas eléctricas y accionamientos*, termo y rótulo) suma unos 40 kW, y su potencia prevista se fija con un IGA de 63 A trifásico, 43,6 kW. En un local o una industria, la simultaneidad no la da una tabla: la decide el proyectista receptor a receptor, sabiendo qué funciona a la vez (el capítulo 19 lo hace con el cuadro del local). Y los motores tienen su propia regla, la de la ITC-BT-47, que pide dimensionar su línea al 125 % de su corriente (capítulo 20).

## De la previsión al centro de transformación

La previsión no solo dimensiona lo del usuario. La ITC-BT-10 (apartado 6) dice que la carga total prevista «será la que hay que considerar en el cálculo de los conductores de las acometidas y en el cálculo de las instalaciones de enlace», y la acometida es ya red de la distribuidora (capítulo 3), que dimensiona sus líneas y transformadores con criterios propios. Con la red del capítulo 3 se puede hacer la cuenta al revés: ¿cuántas viviendas elevadas caben en una salida del centro de transformación de referencia?

La salida está protegida con un fusible gG de 250 A: unos 173 kW trifásicos con factor de potencia 1. Hay que encontrar el mayor n con `coeficiente(n) · 9200 ≤ 173 kW`:

```python
import math

def viviendas_que_caben(potencia_disponible, potencia_vivienda=9200):
    n = 1
    while coeficiente(n + 1) * potencia_vivienda <= potencia_disponible:
        n += 1
    return n


salida = math.sqrt(3) * 400 * 250
print(round(salida))  # => 173205
print(viviendas_que_caben(salida))  # => 28
print(viviendas_que_caben(630e3 * 0.9))  # => 113
```

Una salida da para 28 viviendas elevadas, y el transformador entero (630 kVA con factor de potencia 0,9, unos 567 kW) para 113, siempre según la simultaneidad de la tabla. Sin ella (coeficiente igual a n), una salida alimentaría solo 18 viviendas a plena potencia prevista. El dimensionado de las redes de distribución vive de que la simultaneidad sea cierta.

## ¿Sigue valiendo la tabla?

La tabla 1 de la ITC-BT-10 es la misma desde 2002. Se pensó para viviendas cuyos grandes consumos (cocina, horno, lavadora, termo) son cortos y poco coincidentes. Dos cambios la ponen a prueba:

- **La bomba de calor**: en una ola de frío, todas las del barrio funcionan a la vez y durante horas. Su consumo es menor que el de las resistencias eléctricas a las que sustituye, pero su coincidencia es mucho mayor.
- **La recarga del coche**: si todos los vecinos enchufan al llegar a casa, entre las 19 y las 21 h, la simultaneidad tiende a 1 justo en la hora punta. Por eso la ITC-BT-52 no deja la recarga al coeficiente general: le da sus propios factores según el esquema de la instalación y premia los sistemas que gestionan la potencia (capítulo 23).

No hay un número oficial que sustituya a la tabla, y este libro no va a inventarlo. Lo que sí puedes hacer es leerla como lo que es: una hipótesis estadística, que hay que revisar con medidas cuando cambia el patrón de consumo. Las distribuidoras lo hacen con los datos horarios de los contadores de telegestión, y la reforma del REBT en tramitación (capítulo 2) toca precisamente el autoconsumo y la recarga.

## Con el ordenador

Junta todo en una función que calcule la previsión de un edificio y la corriente de su línea general de alimentación, y aplícala a un bloque de 20 viviendas (16 básicas y 4 áticos elevados), con un ascensor de 11,5 kW, 150 m² de escalera y zonas comunes con 4 W/m² de alumbrado (la cifra de la Guía para escalera con fluorescencia), 2 locales de 80 y 25 m², y un garaje de 600 m² con ventilación forzada. Para la corriente, supón un factor de potencia de 0,9 (es una hipótesis; la ITC no lo fija):

```python
def prevision_edificio(viviendas, servicios_w, locales_m2, garaje_m2, garaje_forzado):
    p_viv = carga_viviendas(viviendas)
    p_loc = sum(max(100 * m2, 3450) for m2 in locales_m2)
    p_gar = max((20 if garaje_forzado else 10) * garaje_m2, 3450) if garaje_m2 else 0
    return p_viv, servicios_w, p_loc, p_gar


partes = prevision_edificio([5750] * 16 + [9200] * 4, 11500 + 150 * 4, [80, 25], 600, True)
total = sum(partes)
print([round(p) for p in partes])  # => [95312, 12100, 11450, 12000]
print(round(total))  # => 130862
print(round(total / (math.sqrt(3) * 400 * 0.9), 1))  # => 209.9
```

El edificio prevé unos 130 kW: casi 210 A en la LGA. Dos consecuencias que enlazan con capítulos anteriores. Por documentación, un edificio de viviendas necesita proyecto si pasa de 100 kW por caja general de protección (ITC-BT-04, grupo e, capítulo 2): este lo necesita. Y por la red, 130 kW caben en una salida de 173 kW, pero se comen tres cuartas partes de ella: la distribuidora querrá saberlo antes de la obra, como pide el artículo 12 del REBT a los titulares de edificaciones en proyecto. Prueba a convertir las 16 viviendas básicas en elevadas (todas con bomba de calor) y mira cuánto sube.

## Avería

Un edificio de 12 viviendas terminado en 2024 tiene todas sus viviendas con aerotermia y suelo radiante, y ninguna instalación de tarifa nocturna. La memoria técnica de la LGA, hecha a partir de una plantilla, toma las 12 viviendas como de electrificación básica. El primer invierno, en las tardes más frías, funden los fusibles de la CGP. Las viviendas no han dado ningún problema por separado.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Con calefacción eléctrica (y una bomba de calor lo es), cada vivienda es de electrificación elevada por la ITC-BT-10 (2.1.2) y su potencia prevista no puede ser inferior a 9.200 W. La plantilla usó 5.750 W:

```python
mal = carga_viviendas([5750] * 12)
bien = carga_viviendas([9200] * 12)
print(round(mal), round(bien))  # => 56925 91080
print(round(mal / (math.sqrt(3) * 400 * 0.9), 1))  # => 91.3
print(round(bien / (math.sqrt(3) * 400 * 0.9), 1))  # => 146.1
```

La LGA y los fusibles de la CGP se eligieron para unos 57 kW (91 A con factor de potencia 0,9) cuando la previsión correcta era de 91 kW (146 A): un 60 % más. Cada vivienda tiene su IGA de 40 A y su derivación individual bien dimensionados, por eso ninguna falla sola; lo que falla es el tramo común, cuando la simultaneidad real de las bombas de calor en una tarde fría se acerca a la que la tabla asigna a 12 viviendas elevadas. Los fusibles funden porque cumplen su función: protegen una LGA que no está dimensionada para esa carga.

La corrección la hacen una empresa instaladora y, si la previsión corregida lo exige, un proyecto (aquí 91 kW quedan por debajo de los 100 kW del grupo e de la ITC-BT-04, así que basta con memoria técnica): nueva previsión, nueva sección de la LGA por intensidad admisible y caída de tensión (0,5 % con contadores totalmente centralizados, ITC-BT-14) y fusibles de la CGP acordes, con la distribuidora, que tiene que comprobar si su acometida y su red admiten la nueva potencia. Poner fusibles más grandes sin cambiar la LGA dejaría el cable sin protección contra sobrecargas, que es exactamente el error que la parte IV del libro enseña a ver.
</details>

## Resumen

- Potencia instalada (suma de receptores), prevista (la de la ITC-BT-10, definida por el IGA), contratada (la que vigila el contador) y demandada (la real) son cuatro cosas distintas; se dimensiona con la prevista, que es un mínimo.
- Vivienda: básica, ≥ 5.750 W; elevada (calefacción o aire acondicionado eléctricos, más de 160 m² útiles, recarga del VE en unifamiliar, más electrodomésticos), ≥ 9.200 W. Escalones monofásicos: 25, 32, 40, 50 y 63 A (5.750 a 14.490 W).
- La ITC-BT-25 calcula cada circuito con `I = n·Ia·Fs·Fu` y fija circuitos mínimos C1 a C13, con un diferencial por cada cinco circuitos. En C4 y C5 la fórmula da más que el automático de la tabla: la tabla es una convención de mínimos.
- La vivienda de referencia: elevada, 9.200 W, IGA de 40 A, diez circuitos (C1 a C10) y dos diferenciales; 179 A de automáticos detrás de un IGA de 40 A.
- Edificios: viviendas con el coeficiente de la tabla 1 sobre la media de sus previsiones (tiende al 50 % por vivienda), más servicios generales, locales (100 W/m², mínimo 3.450 W), garajes (10 o 20 W/m²) y recarga (ITC-BT-52), sin simultaneidad. En locales e industrias manda la demanda real.
- Una salida de 250 A del CT de referencia da para 28 viviendas elevadas y el transformador para 113, gracias a la simultaneidad, que las bombas de calor y la recarga del coche ponen a prueba.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la ITC-BT-10 manda hacer la media de las potencias de las viviendas antes de aplicar el coeficiente, en lugar de aplicar un coeficiente a las básicas y otro a las elevadas?</summary>

Porque el coeficiente describe la coincidencia entre viviendas, no entre tipos de vivienda. Con 12 básicas y 2 elevadas, hay 14 viviendas cuyos picos pueden coincidir o no, y la probabilidad de coincidencia depende de cuántas son, 14, no de cómo se clasifiquen. Aplicar el coeficiente de 12 a las básicas (9,9) y el de 2 a las elevadas (2) daría 9,9·5.750 + 2·9.200 = 75.325 W, más que los 70.544 W del método de la ITC: se estaría contando dos veces la parte de la curva en la que la simultaneidad es alta (las primeras viviendas de cada grupo cuentan casi enteras). La media reparte la potencia y el coeficiente reparte la coincidencia, que es lo que mide.
</details>

<details class="ej" markdown="1">
<summary>2. Repite el cálculo de las viviendas que caben en una salida si todas fueran básicas, y si estuvieran en tarifa nocturna.</summary>

```python
print(viviendas_que_caben(salida, 5750))  # => 50
print(int(salida // 9200), int(salida // 5750))  # => 18 30
```

Con 5.750 W por vivienda caben 50 en lugar de 28: el coeficiente crece solo 0,5 por vivienda por encima de 21, así que bajar la potencia por vivienda deja entrar muchas más. Con tarifa nocturna la simultaneidad es 1 y el coeficiente es n: caben 18 elevadas o 30 básicas, porque todas se suman enteras. Es el efecto de un incentivo tarifario que hace coincidir los consumos: lo mismo que puede pasar con la recarga de coches eléctricos si todos responden a la misma señal de precio a la misma hora (capítulo 23).
</details>

<details class="ej" markdown="1">
<summary>3. Una hoja de cálculo generada por IA para una vivienda unifamiliar de 140 m² con aire acondicionado y placa de inducción dice: «Electrificación básica, 5.750 W, IGA 25 A, circuitos C1 a C5». ¿Qué falla?</summary>

El aire acondicionado la hace elevada por sí solo (ITC-BT-10, 2.1.2: «con previsión de utilización de sistemas [...] de acondicionamiento de aire»), da igual que tenga menos de 160 m². Por tanto: potencia prevista de al menos 9.200 W e IGA de 40 A; un circuito C9 para el aire acondicionado (25 A, 6 mm²), además de los cinco básicos (ITC-BT-25, 2.3.2), y con seis circuitos, dos diferenciales como mínimo. Y la derivación individual tiene que dimensionarse para los 9.200 W, no para 5.750 (capítulo 7). El error delata una plantilla que decide el grado por la superficie, cuando la ITC lo decide por la superficie o por cualquiera de las otras condiciones. La placa de inducción, en cambio, no cambia el grado: va en el C3, aunque conviene limitar su potencia a lo que admite un circuito de 25 A.
</details>
