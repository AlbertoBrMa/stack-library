# Proyecto final: la memoria técnica de la vivienda

La vivienda de referencia ha crecido por partes a lo largo del libro, y dos capítulos dejaron su decisión para el final: el 23 terminó con una previsión de 16.560 W que no cabe en monofásica, y el 12 con dos diferenciales que, en el caso pesimista, cargan el doble de la fuga que aconseja la guía. Este proyecto lo junta todo en un programa que escribe la **memoria técnica** de la vivienda con la fotovoltaica de 5 kWp, la batería de 10 kWh y el punto de recarga.

Antes de empezar repasa el proyecto del capítulo 9, del que este reutiliza la forma y varias funciones, y los capítulos 4, 7, 8, 12, 13, 22, 23 y 25. Donde la decisión es de proyecto y no del reglamento, el texto lo dice.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el objetivo es que cada número de la memoria salga de algo que entiendes. Una memoria técnica de diseño de verdad (la que pide la ITC-BT-04 a una vivienda unifamiliar de menos de 50 kW) la firma una empresa instaladora o un técnico titulado competente y se presenta en el impreso de cada comunidad autónoma; este programa calcula lo que irá en ella, no la sustituye. Y como en todo el libro, aquí no se abre ningún cuadro: los valores de las verificaciones son los que la instaladora debería encontrar.

## Qué vas a construir

Un conjunto de funciones que, a partir de un diccionario con los datos de la vivienda, devuelven otro con cada decisión de la memoria y el número que la justifica:

```py
m = memoria(VIVIENDA)

m["suministro"]           # (12880.0, 63, 100): previsión en W, IGA y fusibles de la CPM
m["di"]                   # (25, 1.0): sección de la derivación individual y su caída en %
m["icc_cuadro"]           # (2440, 1718): cortocircuito máximo y mínimo en el cuadro, en A
m["circuitos"]["C6"]      # Fila(caida=3.41, icc_min=217, defectos=())
m["circuitos"]["CFV"]     # el circuito del inversor, con las reglas de la ITC-BT-40
m["diferenciales"]        # [['C3', 'C1'], ['C4', 'C6'], ..., ['C13'], ['CFV']]
m["tierra"]               # True: RA · Ia ≤ 50 V incluso con el terreno seco
m["verificaciones"]["C6"] # 0.372: resistencia esperada del conductor de protección, en Ω
```

![Diagrama de bloques de arriba abajo con las etapas del programa, unidas por flechas. Arriba, los datos de la vivienda: cargas, circuitos, red, tierra, fugas, fotovoltaica y recarga. Debajo, seis cajas: 1, suministro: previsión con el coche entero, IGA y fusibles de la CPM; 2, derivación individual: sección por caída y cortocircuito en el cuadro; 3, circuitos: calentamiento, caída, magnético, I²t y poder de corte; 4, diferenciales, destacada en otro color: repartir las fugas, 9 mA por diferencial de 30 mA; 5, tierra y verificaciones: RA por Ia menor o igual que UL y lo que debería medir la instaladora; 6, memoria: un diccionario con cada decisión y su número.](figures/27-memoria-structure.svg "Las seis etapas del programa: cada una usa lo que decidieron las anteriores")

El orden importa: el suministro fija el IGA, el IGA la derivación individual, la derivación la impedancia en el cuadro y esa impedancia decide si disparan los magnéticos. Si cambias algo arriba, todo lo de debajo se recalcula solo.

## Las pruebas

Copia este bloque en tu fichero. `comprobar` recibe tus funciones y los datos de la vivienda, y lanza un `AssertionError` en la primera prueba que falle. Cada grupo corresponde a una etapa.

```python
def comprobar(suministro, seccion_di, icc_cuadro, circuito, repartir, tierra_ok, memoria,
              vivienda):
    cerca = lambda a, b, tol: abs(a - b) <= tol

    # Etapa 1: previsión y suministro
    assert suministro(9200) == (9200, 40, 63)
    assert suministro(9200, 3680) == (12880, 63, 100)
    assert suministro(5750, 2300) == (8050, 40, 63)
    try:
        suministro(9200, 7360)
    except ValueError:
        pass
    else:
        raise AssertionError("16.560 W no caben en monofásica: tiene que lanzar ValueError")

    # Etapa 2: derivación individual y cortocircuito en el cuadro
    s, caida = seccion_di(40)
    assert s == 16 and cerca(caida, 0.99, 0.005)
    s, caida = seccion_di(63)
    assert s == 25 and cerca(caida, 1.00, 0.005)
    assert seccion_di(25, 10)[0] == 6                       # la mínima de la ITC-BT-15
    maxima, minima = icc_cuadro(16)
    assert cerca(maxima, 2118, 1) and cerca(minima, 1477, 1)
    maxima, minima = icc_cuadro(25)
    assert cerca(maxima, 2440, 1) and cerca(minima, 1718, 1)

    # Etapa 3: circuitos
    f = circuito(10, 1.5, 28, 0.99, 16)                     # C6 con la DI de 16 mm²
    assert cerca(f.caida, 3.41, 0.005) and cerca(f.icc_min, 212, 1) and not f.defectos
    assert cerca(circuito(25, 6, 12, 0.99, 16).icc_min, 909, 1)
    assert tuple(circuito(16, 2.5, 30, 1.2, 16).defectos) == ("caída",)
    assert set(circuito(20, 1.5, 10, 0.99, 16).defectos) == {"calentamiento", "I²t"}
    assert set(circuito(10, 1.5, 82, 0.99, 16).defectos) == {"caída", "magnético"}
    generador = dict(i_cable=1.25 * 5000 / 230, i_caida=5000 / 230, limite=1.5,
                     compensable=False)
    assert tuple(circuito(25, 4, 15, 0, 16, **generador).defectos) == ("calentamiento",)
    assert not circuito(25, 6, 15, 0, 16, **generador).defectos

    # Etapa 4: diferenciales
    fugas = vivienda["fugas"]
    grupos = repartir(fugas)
    assert len(grupos) == 5 and sorted(sum(grupos, [])) == sorted(fugas)
    assert all(sum(fugas[c] for c in g) <= 9 + 1e-9 and len(g) <= 5 for g in grupos)
    assert not any({"C3", "C4"} <= set(g) or {"C1", "C6"} <= set(g) for g in grupos)
    assert len(repartir(fugas, limite=15)) == 3
    try:
        repartir({"C4": 10.0})
    except ValueError:
        pass
    else:
        raise AssertionError("un circuito que solo ya pasa del límite tiene que lanzar ValueError")

    # Etapa 5: tierra
    assert tierra_ok(10) and tierra_ok(30) and tierra_ok(1666)
    assert not tierra_ok(1700)
    assert tierra_ok(800, u_l=24) and not tierra_ok(801, u_l=24)

    # Etapa 6: la memoria
    m = memoria(vivienda)
    assert m["suministro"] == (12880, 63, 100) and m["di"][0] == 25
    assert set(m["circuitos"]) == set(vivienda["circuitos"]) | {"C13", "CFV"}
    assert all(not f.defectos for f in m["circuitos"].values())
    assert cerca(m["circuitos"]["C6"].icc_min, 217, 1)
    assert len(m["diferenciales"]) == 7 and ["C13"] in m["diferenciales"]
    assert m["tierra"] is True
    assert cerca(m["verificaciones"]["C6"], 0.372, 0.001)
    return "todas las pruebas superadas"
```

Los datos de la vivienda van en un diccionario, `VIVIENDA`, que copias tal cual: la previsión del capítulo 4, la longitud de la derivación individual, la resistencia de tierra en la época seca del capítulo 13, el inversor del capítulo 22, los circuitos del capítulo 7 (intensidad del automático, sección y longitud), el C13 y el circuito del inversor (CFV), y la fuga pesimista de cada circuito del capítulo 12:

```python
VIVIENDA = {
    "p_vivienda": 9200, "l_di": 20, "ra_seco": 30, "p_inversor": 5000,
    "circuitos": {"C1": (10, 1.5, 22), "C2": (16, 2.5, 24), "C3": (25, 6, 12),
                  "C4": (20, 4, 16), "C5": (16, 2.5, 18), "C6": (10, 1.5, 28),
                  "C7": (16, 4, 30), "C8": (25, 6, 24), "C9": (25, 6, 30),
                  "C10": (16, 2.5, 12)},
    "c13": (16, 2.5, 15), "cfv": (25, 6, 15),
    "fugas": {"C1": 0.0, "C2": 3.5, "C3": 7.0, "C4": 7.0, "C5": 4.25, "C6": 0.0,
              "C7": 4.75, "C8": 5.2, "C9": 4.4, "C10": 3.5},
}
```

## Etapa 1: la previsión y el suministro

Escribe `suministro(p_vivienda, p_recarga=0)`, que devuelve la previsión en vatios, el interruptor general (IGA) y el calibre de los fusibles de la caja de protección y medida (CPM), y lanza un `ValueError` si la previsión no cabe en monofásica.

Las reglas son tres. La previsión de un esquema 4a suma la recarga con un factor de simultaneidad de 1 (ITC-BT-52, apartado 4.3; capítulo 23). El IGA es el primer escalón monofásico de la GUÍA-BT-10 cuya potencia (230 V por su intensidad) llega a la previsión: 25, 32, 40, 50 o 63 A (capítulo 4). Y los fusibles salen de la norma NRZ103 de la distribuidora de la red de referencia (capítulo 3): 63 A hasta 9,20 kW, 100 A de 10,35 a 14,49 kW.

Antes de programarla, toca la decisión que el capítulo 23 dejó abierta. Con el SAVE de 7,4 kW la vivienda no cabe en monofásica; las salidas son pasar a trifásica o bajar la recarga:

```python
import math

print(9200 + 230 * 32, 9200 + 230 * 16)  # => 16560 12880
print(round(9200 + math.sqrt(3) * 400 * 16), round(math.sqrt(3) * 400 * 32))  # => 20285 22170
```

En trifásica, un SAVE monofásico de 7,4 kW pondría 32 A en una sola fase, más de lo que deja pasar un IGA de 25 A por fase, así que lo razonable sería un SAVE trifásico de 16 A (11 kW): la previsión sube a 20.285 W y el IGA a 32 A, que da 22.170 W. Además, el artículo 12.2 del RD 1699/2011 obliga a que la generación de un autoconsumo en red interior sea trifásica si el consumo lo es: el inversor monofásico del capítulo 22 ya no valdría. Y la acometida, la CPM y el contador de la red de referencia son monofásicos.

Esta memoria elige **seguir en monofásica con el C13 de 16 A** (3.680 W), y no el de 32 A y 6 mm² que dimensionó el capítulo 23 (y con el que verificó el 25): la previsión queda en 12.880 W, con un IGA de 63 A (en vez de 40 A) y fusibles de 100 A en la CPM (en vez de los 63 A del capítulo 3), y el inversor del capítulo 22 sigue siendo válido. El coche carga a 3,7 kW: unas ocho horas para los 30 kWh del capítulo 23, una noche. Con el modelo de gestión dinámica de ese capítulo y la corriente máxima en 16 A, sin gestión la derivación individual llegaría a 41,9 A en la cena (más de los 30 A contratados) y con gestión el coche termina a las 4:48 sin pasar de 29 A: la potencia contratada puede seguir en 6,9 kW. Las dos opciones son reglamentarias; la trifásica compra velocidad de carga con una instalación de enlace nueva y otro inversor. La memoria tiene que decir por qué se eligió una.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el inversor no suma a la previsión?</summary>

La previsión de la ITC-BT-10 es de consumo: dimensiona lo que la instalación tiene que poder **llevar** hacia dentro. El inversor inyecta hacia fuera como mucho 5.000/230 = 21,7 A, que pasan por la misma derivación individual y el mismo IGA en sentido contrario, muy por debajo de los 63 A. Lo que sí cambia con el inversor son los cables de su propio circuito (etapa 3) y la tensión en la acometida (capítulo 22).
</details>

<details class="ej" markdown="1">
<summary>Pista: el escalón y los fusibles en una sola pasada</summary>

Recorre los escalones de menor a mayor y quédate con el primero que llegue a la previsión; si ninguno llega, lanza la excepción. Con el IGA elegido, busca en la tabla de la NRZ103 el primer tramo cuyo tope (en vatios) cubra la potencia de ese IGA. Usa la potencia del IGA, no la previsión: la norma clasifica por la potencia que se puede contratar, que es la del escalón.
</details>

## Etapa 2: la derivación individual

Escribe `seccion_di(i_iga, longitud=20, limite=1.5)`, que devuelve la sección de la derivación individual y su caída de tensión en %, e `icc_cuadro(s_di)`, que devuelve la corriente de cortocircuito fase-neutro máxima y mínima en el cuadro general.

La sección sale con el mismo criterio que el capítulo 7: el método simplificado de la GUÍA-BT-ANEXO 2 con la conductividad del cobre a 90 °C (γ = 44 m/(Ω·mm²), la del XLPE del RZ1-K), la intensidad del IGA y una caída máxima del 1,5 % de 230 V (ITC-BT-15, un único usuario sin línea general de alimentación). La sección mínima es de 6 mm². Con 40 A sale la de 16 mm² del capítulo 7; con 63 A, ya no: la caída en 16 mm² sería del 1,56 %, y la derivación pasa a **25 mm²**, con un 1,00 %. Calienta poco: la tabla D de la GUÍA-BT-19 da 130 A para dos conductores de 25 mm² de XLPE en un tubo enterrado, 125 A con el terreno a 30 °C (capítulo 6).

El cortocircuito se calcula exactamente como en el capítulo 8: la impedancia de bucle de la red hasta la CPM del capítulo 3 (máxima y mínima), más el bucle de fase y neutro de la derivación individual, con la resistencia de los conductores de clase 5 corregida a 20 °C para el máximo y a 90 °C para el mínimo, y 0,1 Ω/km por conductor de reactancia. Con 16 mm² tienes que reproducir los 2.118 y 1.477 A del capítulo 8; con 25 mm² salen 2.440 y 1.718 A.

<details class="ej" markdown="1">
<summary>Pista: una derivación más gruesa sube las dos corrientes</summary>

Más sección es menos impedancia, y menos impedancia es más corriente de cortocircuito en todo lo que cuelga del cuadro. Para el máximo es una mala noticia pequeña: 2.440 A siguen lejos de los 4.500 A de poder de corte que la ITC-BT-17 exige al IGA y que tienen los automáticos de la vivienda. Para el mínimo es buena: los magnéticos del final de cada circuito tendrán más margen (etapa 3).
</details>

<details class="ej" markdown="1">
<summary>Pista: no mezcles las dos caídas</summary>

La sección de la derivación sale del método simplificado (γ = 44), y la caída que devuelve `seccion_di` también, porque es la que la memoria declara y la que se compensa con la de los circuitos. La de los circuitos, en la etapa 3, usa la resistividad a 70 °C (0,021 Ω·mm²/m) del capítulo 7. Son dos convenciones distintas para dos tramos distintos; lo importante es usar cada una donde toca y no recalcular la derivación con otra.
</details>

## Etapa 3: los circuitos

Escribe `circuito(i_n, s, longitud, caida_di, s_di, i_cable=None, i_caida=None, limite=3.0, compensable=True)`, que devuelve una tupla con nombre (`NamedTuple`) con la caída en %, la corriente de cortocircuito mínima al final del circuito y una tupla de **defectos**: vacía si el circuito cumple, o con las palabras `"calentamiento"`, `"caída"`, `"magnético"`, `"I²t"` y `"poder de corte"` de lo que falle.

Las comprobaciones son las del capítulo 9, con dos cambios:

- **Calentamiento**: la intensidad admisible del método B1 con dos conductores de PVC (capítulo 6) tiene que llegar a la del automático y, si se da, a `i_cable`.
- **Caída**: con la intensidad `i_caida` (por defecto, la del automático, como pide la ITC-BT-25) y la resistividad a 70 °C. Cumple si no pasa de `limite` o, si el circuito es `compensable`, si la suma con la de la derivación no pasa del 4,5 % (capítulo 7). Es lo que salva al C6, con un 3,41 %.
- **Magnético**: la corriente mínima al final, con el circuito a 70 °C, por encima de 10 veces la intensidad del automático (curva C).
- **I²t**: la energía que deja pasar un automático de clase 3 y 4,5 kA (28.000, 37.000, 45.000 o 55.000 A²s hasta 16, 32, 40 y 63 A) no puede pasar de k²S² con k = 115.
- **Poder de corte**: la corriente máxima en el cuadro, por debajo de 4.500 A.

Los argumentos opcionales sirven para el circuito del inversor, que se rige por la ITC-BT-40 (capítulo 22): el cable se dimensiona para el 125 % de la intensidad del generador (`i_cable`), la caída se calcula con la intensidad del generador (`i_caida`), su límite es del 1,5 % y no se compensa con nada. El C13 se comprueba como cualquier circuito: la ITC-BT-52 pide cobre de 2,5 mm² como mínimo, automático de curva C y una caída de como mucho el 5 % desde el origen del circuito; con el 3 % de los circuitos de vivienda va sobrado.

<details class="ej" markdown="1">
<summary>Pista: la tupla con nombre</summary>

`class Fila(NamedTuple)` con tres campos te da a la vez una tupla (se puede comparar y desempaquetar) y atributos legibles (`f.caida`). Redondea la caída a dos decimales y la corriente al amperio al construirla, para que la memoria sea legible, pero haz las comparaciones con los valores sin redondear: un circuito al 3,004 % no cumple el 3 % aunque se escriba 3,0.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué falla el 4 mm² del inversor?</summary>

Por calentamiento, no por caída: 5.000/230 = 21,74 A, el 125 % son 27,17 A, y el 4 mm² en B1 admite 27 A. La caída en 15 m es del 1,49 %, por debajo del 1,5 % por los pelos. Es justo lo que contó el capítulo 22, y la avería de ese capítulo mostró lo que pasa cuando el cable del inversor es largo y fino: la tensión sube hasta que el inversor se desconecta.
</details>

## Etapa 4: los diferenciales

Escribe `repartir(fugas, limite=9.0, maximo=5)`, que reparte los circuitos entre diferenciales de forma que la fuga permanente de cada uno no pase de `limite` (en mA) ni tenga más de `maximo` circuitos. Devuelve una lista de grupos, cada uno una lista de nombres de circuito, y lanza un `ValueError` si un circuito solo ya pasa del límite.

El capítulo 12 dejó dos números: con el reparto mínimo de la ITC-BT-25 (un diferencial por cada cinco circuitos, C1 a C5 y C6 a C10), el balance pesimista de la GUÍA-BT-24 da 21,75 mA en ID1 y 17,85 mA en ID2, cuando la guía aconseja no pasar del 30 % de IΔn: 9 mA en uno de 30 mA. El reparto mínimo cumple el reglamento, pero es el que acaba con un diferencial que salta al centrifugar la lavadora (la avería del capítulo 12).

Un algoritmo sencillo que funciona: ordena los circuitos de mayor a menor fuga, empieza con el número mínimo de diferenciales que hacen falta (la fuga total entre el límite, redondeado hacia arriba, y nunca menos que el número de circuitos entre `maximo`) y mete cada circuito en el diferencial **menos cargado** donde quepa. Si alguno no cabe en ninguno, empieza otra vez con un diferencial más. En caso de empate entre dos diferenciales igual de cargados, elige el que tenga menos circuitos: así los dos de iluminación (C1 y C6, sin fuga) acaban en diferenciales distintos y un disparo nunca deja la casa entera a oscuras.

![Barras horizontales de la fuga permanente pesimista de cada diferencial frente a una caja de 9 miliamperios, el 30 % de 30. Arriba, el reparto del capítulo 12 con dos diferenciales: ID1, de C1 a C5, con 21,75 mA, e ID2, de C6 a C10, con 17,85 mA, las dos en amarillo y saliéndose de su caja. Abajo, el reparto de esta memoria con cinco diferenciales, todos dentro de su caja: ID1, con C1 y C3, 7 mA; ID2, con C4 y C6, 7 mA; ID3, con C8 y C10, 8,7 mA; ID4, con C2 y C7, 8,25 mA; ID5, con C5 y C9, 8,65 mA.](figures/27-rcd-leakage.svg "Repartir los circuitos por su fuga: de dos diferenciales al doble del límite a cinco por debajo")

Con las fugas pesimistas salen cinco diferenciales para C1 a C10, más el del C13 y el del inversor, que la ITC-BT-52 y la ITC-BT-40 piden propios: siete en total, todos de 30 mA y, como pide la ITC-BT-25, de intensidad asignada no menor que la del IGA (63 A). El tipo es otra decisión: **A** para los generales, como recomendó el capítulo 12; en el C13, A si el SAVE lleva la detección de 6 mA de continua y B si no (capítulo 23); en el inversor, A (ITC-BT-40, 4.3). Siete diferenciales son un cuadro más grande; a cambio, cada uno tiene margen y un disparo deja sin servicio dos circuitos, no cinco.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no meter cada circuito en el primero donde quepa?</summary>

Porque el «primero que cabe» llena los primeros diferenciales hasta el borde y deja los últimos vacíos: con un límite de 15 mA metería C3 y C4 juntos (14 mA), que es exactamente el reparto que el capítulo 12 desaconseja. Meter en el menos cargado reparte el margen. No siempre da el óptimo (es un problema de empaquetado, difícil en general), pero sí uno bueno y fácil de explicar.
</details>

<details class="ej" markdown="1">
<summary>Pista: las sumas de decimales</summary>

4,75 + 4,25 da 9,0 exacto en coma flotante, pero otras combinaciones no: compara con `limite + 1e-9`. Es el mismo problema que el capítulo 9 resolvía con tolerancias en las pruebas.
</details>

## Etapa 5: la tierra y lo que se debería medir

Escribe `tierra_ok(ra, i_a=0.030, u_l=50)`, la condición de los esquemas TT del capítulo 11: RA · Ia ≤ UL, con Ia la corriente que hace actuar al diferencial (30 mA) y UL la tensión de contacto límite (50 V; 24 V en locales mojados). La vivienda tiene RA = 10 Ω con el anillo del capítulo 13, y 30 Ω en el verano más seco: 0,9 V de tensión en las masas con una fuga de 30 mA. El límite está en 1.667 Ω: sobra margen, que es lo que protege de un electrodo que se degrada (capítulo 13).

En esta etapa decide también lo que no es un cálculo y la memoria tiene que recoger:

- **Sobretensiones.** La red de referencia es subterránea, situación natural: para el resto de la casa la ITC-BT-23 no obligaría a poner protector (capítulo 18). Pero la ITC-BT-52 (apartado 6.4) pide que **todos los circuitos** de la recarga estén protegidos contra sobretensiones temporales, previstas para hasta 440 V entre fase y neutro, y transitorias, estas cerca del origen de la instalación. Y la guía técnica de la ITC-BT-52 añade, para unifamiliares, una CPM con protector de transitorias antes del contador. La memoria pone en el cuadro general un protector de transitorias de tipo 2 con su respaldo y un relé de máxima tensión (UNE-EN 50550) que actúa sobre el IGA, y deja el de la CPM a lo que fije la distribuidora. Cubre de paso el neutro cortado del capítulo 18.
- **Verificaciones previas.** La memoria puede adelantar lo que la empresa instaladora debería medir (capítulo 25). Para la continuidad, la resistencia del conductor de protección a 20 °C, R20 · L: 0,372 Ω en el C6 (1,5 mm², 28 m), el más largo y fino. La resistencia de aislamiento, al menos 0,5 MΩ a 500 V. Los diferenciales no deben disparar con 15 mA y sí con 30 mA, dentro de los tiempos de la GUÍA-BT-ANEXO 4.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué 1.666 Ω cumple y 1.700 no?</summary>

1.666 · 0,030 = 49,98 V ≤ 50 V; 1.700 · 0,030 = 51 V. La condición es un producto, no una tabla: escribe la desigualdad tal cual y deja que Python haga la cuenta. El límite de los locales mojados, 800 Ω con 24 V, es la misma fórmula con otro UL.
</details>

## Etapa 6: la memoria

Escribe `memoria(v)`, que junta todo en un diccionario con las claves de «Qué vas a construir»: el suministro con el C13 de la vivienda (230 V por su intensidad), la derivación individual con el IGA resultante, el cortocircuito en el cuadro, una fila por circuito (los diez, el C13 y el CFV), los diferenciales (los grupos de `repartir` más `["C13"]` y `["CFV"]`), la tierra en la época seca y las resistencias esperadas del conductor de protección de cada circuito.

![Esquema unifilar final de la vivienda. Arriba, la red, la caja de protección y medida con fusibles de 100 A y protector de transitorias antes del contador, el contador bidireccional y la derivación individual de 2 por 25 más 25 mm² y 20 m, con la sonda del gestor. Debajo, el interruptor general de 63 A y el embarrado del cuadro general de mando y protección. Del embarrado salen cinco diferenciales: ID1 con C1 de 10 A y C3 de 25 A; ID2 con C4 de 20 A y C6 de 10 A; ID3 con C8 de 25 A y C10 de 16 A; ID4 con C2 de 16 A y C7 de 16 A; ID5 con C5 de 16 A y C9 de 25 A; los cinco, de 63 A, 30 mA y tipo A. A su derecha, el protector de sobretensiones transitorias y temporales con su automático de respaldo. Luego, el C13 con automático de 16 A, diferencial de 30 mA tipo A y cable de 2,5 mm² y 15 m hasta el SAVE de 3,7 kW; y el circuito del inversor, CFV, con automático de 25 A, diferencial de 30 mA tipo A y cable de 6 mm² y 15 m hasta el inversor de 5 kW con la batería de 10 kWh. En trazo discontinuo, el protector, el SAVE y el inversor van a la tierra de las masas, de 10 ohmios, 30 en seco.](figures/27-final-oneline.svg "El unifilar que sale de la memoria: siete diferenciales, IGA de 63 A y derivación de 25 mm²")

Con la memoria calculada, mira la tabla de circuitos con los ojos del capítulo 8: todas las corrientes mínimas han subido un poco (217 A al final del C6, frente a 212), porque la derivación de 25 mm² tiene menos impedancia. Y ningún circuito tiene defectos, tampoco el C6, que vive de la compensación con la derivación (1,00 + 3,41 = 4,41 % ≤ 4,5 %).

Falta una línea que no sale del programa, y que el capítulo 17 enseñó a no olvidar: la selectividad del IGA de 63 A con los fusibles gG de 100 A de la CPM. Con las cifras de la norma (la energía de prearco mínima del fusible frente a la clase 3 del automático) no está garantizada; la respuesta firme la da la tabla fusible-automático del fabricante del IGA. La memoria tiene que decir qué tabla se ha consultado.

<details class="ej" markdown="1">
<summary>Pista: cada función recibe lo que necesita</summary>

`memoria` no debe recalcular nada por su cuenta: llama a `suministro`, pasa su IGA a `seccion_di`, pasa la sección y la caída de la derivación a cada `circuito`, y así sucesivamente. Si algún número de la memoria no sale de una de las funciones probadas, es un número sin probar.
</details>

## Para ir más allá

- **La variante trifásica.** Escribe `suministro_trifasico` con los escalones a 400 V, un SAVE de 11 kW y el reparto de los circuitos monofásicos entre fases: el IGA por fase tiene que aguantar la fase más cargada, no un tercio de la previsión.
- **La potencia contratada.** Copia el modelo de una noche de enero del capítulo 23 y busca la potencia contratada más baja con la que el coche termina antes de las 7:00 con gestión dinámica, para corrientes máximas de 10, 16 y 32 A.
- **El bucle y la tensión de contacto.** Añade a las verificaciones la impedancia de bucle esperada al final de cada circuito y la tensión de contacto con el defecto franco (capítulo 25), y comprueba que el diferencial, no el magnético, es el que protege en TT.
- **Un reparto mejor.** El algoritmo de la etapa 4 no siempre encuentra el mejor reparto. Con el límite de 15 mA, prueba todos los repartos posibles en tres diferenciales (son muchos, pero no tantos) y busca el que deja menos fuga en el más cargado.

## Solución

<details class="ej" markdown="1">
<summary>La memoria completa</summary>

```python
import math
from typing import NamedTuple

# --- Datos (capítulos 3, 4, 6, 7, 8, 9 y 12) ---
U0 = 230.0                                     # tensión de las caídas (capítulo 7)
U0_ICC = 400 / math.sqrt(3)                    # tensión fase-neutro de la IEC 60909 (capítulo 8)
ESCALONES = (25, 32, 40, 50, 63)               # IGA monofásicos (GUÍA-BT-10)
FUSIBLES_CPM = ((9200, 63), (14490, 100))      # NRZ103: hasta 9,20 kW y hasta 14,49 kW
GAMMA_90 = 44                                  # m/(Ω·mm²), cobre a 90 °C (GUÍA-BT-ANEXO 2)
RHO_70 = 0.021                                 # Ω·mm²/m, cobre a 70 °C
SECCIONES_DI = (6, 10, 16, 25, 35)
IZ_B1 = {1.5: 15, 2.5: 21, 4: 27, 6: 36, 10: 50}        # B1, 2 cargados, PVC (capítulo 6)
R20 = {1.5: 13.30, 2.5: 7.98, 4: 4.95, 6: 3.30, 10: 1.91, 16: 1.21, 25: 0.78, 35: 0.554}
X_KM = 0.1
Z_CPM = {"max": complex(0.06340, 0.03945), "min": complex(0.08039, 0.03925)}
C = {"max": 1.10, "min": 0.95}
THETA_DI = {"max": 20, "min": 90}
I2T_C = ((16, 28000), (32, 37000), (40, 45000), (63, 55000))   # A²s, clase 3, 4,5 kA
K_PVC = 115
PODER_CORTE = 4500


class NoCabe(ValueError):
    pass


# --- Etapa 1 ---
def suministro(p_vivienda, p_recarga=0.0):
    p = p_vivienda + 1.0 * p_recarga           # ITC-BT-52, 4.3: simultaneidad 1
    for iga in ESCALONES:
        if U0 * iga >= p:
            fusible = next(f for tope, f in FUSIBLES_CPM if U0 * iga <= tope)
            return p, iga, fusible
    raise NoCabe(f"{p} W no caben en monofásica")


# --- Etapa 2 ---
def seccion_di(i_iga, longitud=20, limite=1.5):
    e = limite / 100 * U0                      # caída admisible en voltios
    s = next(s for s in SECCIONES_DI if 2 * longitud * i_iga / (GAMMA_90 * e) <= s)
    return s, round(2 * longitud * i_iga / (GAMMA_90 * s) / U0 * 100, 2)


def tramo(s, metros, theta):
    r = R20[s] / 1000 * metros * (1 + 0.00393 * (theta - 20))
    return complex(2 * r, 2 * X_KM / 1000 * metros)


def z_cuadro(s_di, l_di=20):
    return {caso: Z_CPM[caso] + tramo(s_di, l_di, THETA_DI[caso]) for caso in C}


def icc(z, caso):
    return C[caso] * U0_ICC / abs(z)


def icc_cuadro(s_di):
    z = z_cuadro(s_di)
    return icc(z["max"], "max"), icc(z["min"], "min")


# --- Etapa 3 ---
class Fila(NamedTuple):
    caida: float
    icc_min: float
    defectos: tuple


def i2t(i_n):
    return next(v for tope, v in I2T_C if i_n <= tope)


def circuito(i_n, s, longitud, caida_di, s_di, i_cable=None, i_caida=None,
             limite=3.0, compensable=True):
    i_cable = i_n if i_cable is None else i_cable
    i_caida = i_n if i_caida is None else i_caida
    caida = 2 * longitud * RHO_70 * i_caida / s / U0 * 100
    i_max, _ = icc_cuadro(s_di)
    i_min = icc(z_cuadro(s_di)["min"] + tramo(s, longitud, 70), "min")
    defectos = []
    if IZ_B1[s] < max(i_n, i_cable):
        defectos.append("calentamiento")
    if caida > limite and not (compensable and caida_di + caida <= 4.5):
        defectos.append("caída")
    if i_min <= 10 * i_n:
        defectos.append("magnético")
    if i2t(i_n) > (K_PVC * s) ** 2:
        defectos.append("I²t")
    if i_max > PODER_CORTE:
        defectos.append("poder de corte")
    return Fila(round(caida, 2), round(i_min), tuple(defectos))


# --- Etapa 4 ---
def repartir(fugas, limite=9.0, maximo=5):
    if max(fugas.values()) > limite:
        raise NoCabe("un circuito solo ya pasa del límite")
    orden = sorted(fugas, key=lambda c: -fugas[c])
    k = max(math.ceil(sum(fugas.values()) / limite), math.ceil(len(fugas) / maximo))
    while True:
        grupos, carga = [[] for _ in range(k)], [0.0] * k
        for c in orden:
            libres = sorted(range(k), key=lambda g: (carga[g], len(grupos[g])))
            g = next((g for g in libres if carga[g] + fugas[c] <= limite + 1e-9
                      and len(grupos[g]) < maximo), None)
            if g is None:
                break
            grupos[g].append(c)
            carga[g] += fugas[c]
        else:
            return grupos
        k += 1


# --- Etapa 5 ---
def tierra_ok(ra, i_a=0.030, u_l=50):
    return ra * i_a <= u_l


def continuidad(s, longitud):
    """Resistencia esperada del conductor de protección a 20 °C, en Ω (capítulo 25)."""
    return R20[s] * longitud / 1000


# --- Etapa 6 ---
def memoria(v):
    i_c13, s_c13, l_c13 = v["c13"]
    p, iga, fusible = suministro(v["p_vivienda"], U0 * i_c13)
    s_di, caida_di = seccion_di(iga, v["l_di"])
    filas = {n: circuito(i_n, s, l, caida_di, s_di)
             for n, (i_n, s, l) in v["circuitos"].items()}
    filas["C13"] = circuito(i_c13, s_c13, l_c13, caida_di, s_di)
    i_g = v["p_inversor"] / U0
    i_n, s, l = v["cfv"]
    filas["CFV"] = circuito(i_n, s, l, caida_di, s_di, i_cable=1.25 * i_g, i_caida=i_g,
                            limite=1.5, compensable=False)
    todos = {**v["circuitos"], "C13": v["c13"], "CFV": v["cfv"]}
    return {"suministro": (p, iga, fusible), "di": (s_di, caida_di),
            "icc_cuadro": tuple(round(x) for x in icc_cuadro(s_di)), "circuitos": filas,
            "diferenciales": repartir(v["fugas"]) + [["C13"], ["CFV"]],
            "tierra": tierra_ok(v["ra_seco"]),
            "verificaciones": {n: round(continuidad(s, l), 3) for n, (_, s, l) in todos.items()}}


print(comprobar(suministro, seccion_di, icc_cuadro, circuito, repartir, tierra_ok, memoria, VIVIENDA))  # => todas las pruebas superadas
```

</details>

Y la memoria de la vivienda, impresa:

```python
m = memoria(VIVIENDA)
print(m["suministro"], m["di"], m["icc_cuadro"])  # => (12880.0, 63, 100) (25, 1.0) (2440, 1718)
print(m["diferenciales"][:5])  # => [['C3', 'C1'], ['C4', 'C6'], ['C8', 'C10'], ['C7', 'C2'], ['C9', 'C5']]
print(m["circuitos"]["C13"], m["circuitos"]["CFV"].caida)  # => Fila(caida=1.75, icc_min=536, defectos=()) 0.99
print(min(f.icc_min for f in m["circuitos"].values()), max(m["verificaciones"].values()))  # => 217 0.372
```

Detalles que merece la pena mirar:

- **La derivación individual cambia, y no por un criterio nuevo.** Con el IGA de 40 A, `seccion_di` reproduce los 16 mm² del capítulo 7; con el de 63 A que trae la recarga, el mismo método da 25 mm². No se ha recalculado nada con otra regla: ha cambiado el dato de entrada.
- **Una decisión cambia media instalación.** Pasar de 9.200 a 12.880 W de previsión mueve el IGA (40 → 63 A), los fusibles de la CPM (63 → 100 A), la sección de la derivación (16 → 25 mm²), la intensidad asignada de los diferenciales (40 → 63 A) y todas las corrientes de cortocircuito. Las secciones de los circuitos no cambian.
- **El C13 de 2,5 mm².** El capítulo 23 lo calculó en 6 mm² para 32 A; con 16 A basta el mínimo de la ITC-BT-52, con un 1,75 % de caída y 536 A de cortocircuito mínimo, más de tres veces los 160 A del magnético. Dejar 6 mm² «por si acaso» es legítimo, si la memoria dice que es por eso.
- **Siete diferenciales salen de un criterio prudente.** El balance de fugas es el pesimista de la GUÍA-BT-24 (el máximo de cada horquilla) y el límite es el 30 % de IΔn. Con el criterio del texto principal de la guía (IΔn/2, 15 mA) bastarían tres para C1 a C10, como comprueban las pruebas. La memoria tiene que decir cuál ha usado.
- **Los diferenciales no están en serie.** Cuelgan todos del IGA, que es un magnetotérmico: no hay problema de selectividad entre diferenciales (capítulo 17). Si se pusiera un diferencial general en cabecera, tendría que ser selectivo (tipo S) y con una IΔn de más del doble (capítulo 17).
- **Lo que el programa no sabe.** La selectividad con los fusibles de la CPM, si el SAVE detecta la continua, la clase 3 de los automáticos: salen de hojas de datos que no están en `VIVIENDA`. Un programa honrado devuelve lo que sabe y deja escrito lo que falta.
