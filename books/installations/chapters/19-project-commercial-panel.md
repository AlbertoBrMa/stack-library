# Proyecto: el cuadro del local comercial

Hasta aquí cada capítulo ha resuelto una pregunta suelta: cuánta corriente aguanta un cable (capítulo 6), cuánta tensión pierde (capítulo 7), cuánta corriente de cortocircuito hay en un punto (capítulo 8), cómo dispara un automático (capítulo 15), cuándo protege a su cable (capítulo 16), cuándo es selectivo con el de arriba (capítulo 17) y cuándo hace falta un protector contra sobretensiones (capítulo 18). En un proyecto de verdad todas esas preguntas se hacen a la vez y sobre los mismos números. En este vas a escribir el cálculo del cuadro general y del cuadro secundario del **local comercial de referencia**: la previsión de cargas, el calibre y la sección de cada circuito, las corrientes de cortocircuito y la selectividad entre las protecciones.

Repasa antes las tablas de intensidades admisibles del capítulo 6, la caída de tensión del 7, el bucle de falta del 8, el modelo de automático del 15 y `limite_selectividad` del 17. Como en todo el libro, esto es para entender y calcular: el proyecto de un local de pública concurrencia lo firma una persona técnica competente y lo ejecuta una empresa instaladora habilitada (ITC-BT-04 y ITC-BT-03).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA y sin mirar la solución hasta que tengas algo que funcione. Escribe la función de cada etapa, pásale las pruebas de esa etapa (comenta las demás) y no sigas hasta que estén en verde. Las pistas están plegadas: ábrelas de una en una y solo si te atascas. Lo valioso no es el programa, sino haber tenido que decidir en cada cuenta qué corriente, qué temperatura y qué límite se aplican, y por qué.

## El local

Una tienda de alimentación en la planta baja de un edificio de viviendas: 250 m² construidos, 230 m² útiles (sala de ventas 160 m², almacén y cámara 40 m², oficina 10 m², aseos y pasillo 20 m²). Con la ocupación de la ITC-BT-28 (una persona por cada 0,8 m² útiles, sin contar pasillos ni servicios) son 263 personas: más de 50, así que es un **local de pública concurrencia**. Eso trae cables no propagadores del incendio y de baja emisión de humos (RZ1-K y ES07Z1-K), cuadros fuera del alcance del público, alumbrado de seguridad en la sala, líneas separadas para sala, escaparate y almacén y, sobre todo, la regla de su apartado 4 d): el corte de una línea de alumbrado no puede dejar sin luz más de un tercio de las lámparas de la sala.

Se alimenta en trifásico a 400/230 V, esquema TT, desde la misma red del capítulo 3: la línea subterránea de 150 m de aluminio de 240 mm² hasta la caja de seccionamiento y una acometida de 8 m de 4×50 mm² de aluminio hasta la caja de protección y medida (CPM) de la fachada, con fusibles gG de 100 A. La potencia contratada es de 43,64 kW (63 A a 400 V), así que el interruptor general automático (IGA) es un C63 tetrapolar. La tierra del local es el anillo de cimentación del edificio: `RA` = 6,7 Ω.

Las cargas, con su potencia absorbida:

| Circuito | Receptor | Fases | P (kW) | cos φ | Longitud (m) |
|---|---|---|---|---|---|
| A1, A2, A3 | Alumbrado de la sala (un tercio cada uno) | 1F | 1,2 c/u | 0,95 | 30, 32, 34 |
| A4 | Almacén, oficina, aseos y pasillo | 1F | 0,8 | 0,95 | 25 |
| A5 | Escaparate y rótulo | 1F | 0,6 | 0,95 | 15 |
| A6 | Alumbrado de emergencia (aparatos autónomos) | 1F | 0,1 | 0,90 | 35 |
| T1, T2 | Tomas de la sala | 1F | 2,0 c/u | 0,90 | 25, 30 |
| T3 | Tomas de almacén y oficina | 1F | 2,0 | 0,90 | 20 |
| T4 | Caja, TPV y rack con SAI | 1F | 1,0 | 0,90 | 10 |
| R1, R2, R3 | Murales refrigerados enchufables | 1F | 1,5 c/u | 0,85 | 20, 22, 24 |
| W1 | Termo del aseo | 1F | 1,5 | 1,00 | 15 |
| C1 | Bomba de calor *rooftop* (en el CS1) | 3F | 15,0 | 0,92 | 15 |
| R4 | Unidad condensadora de la cámara (en el CS1) | 3F | 3,0 | 0,85 | 8 |
| M1 | Extractor con el motor de referencia (en el CS1) | 3F | 4,45 | 0,877 | 15 |

Las longitudes son las del recorrido del cable desde su cuadro hasta el receptor más alejado. Los circuitos del cuadro general (en la oficina) salen de él; C1, R4 y M1 cuelgan del **cuadro secundario CS1**, en el almacén, que se alimenta desde el general por una línea de 25 m. Los circuitos interiores son de ES07Z1-K en tubo (método B1, termoplástico como el PVC a efectos de la tabla, 70 °C); la derivación individual y la línea del CS1, de RZ1-K (XLPE, 90 °C).

## Qué vas a construir

Un módulo con siete funciones y sus datos. Así se usa al final:

```py
>>> corriente(1.2, 0.95, False)            # A1: monofásico, en A
5.49...
>>> carga_cs1([23.53, 5.09, 7.32])         # ITC-BT-47: 125 % del motor mayor
41.83...
>>> calibre(41.8)                          # primer calibre normalizado que no baja de IB
50
>>> seccion(10, 34, False, 3.0)            # A3: In, metros, trifásico, límite de caída (%)
2.5
>>> round(ik3_max([(25, 20)]))             # tramos de cobre (sección, metros) tras la CPM
4919
>>> round(ik1_min([(25, 20, 90), (2.5, 34, 70)]))   # ... con su temperatura, al final de A3
285
>>> limite_selectividad((63, "C"), (16, "C"), 2440)
315.0
```

![Esquema unifilar del local comercial. Arriba, la caja de protección y medida con fusibles gG de 100 A y el contador; baja la derivación individual RZ1-K de 4×25 + 16 mm² y 20 m hasta el IGA C63 tetrapolar, que alimenta la barra del cuadro general, en la oficina. De la barra salen: un protector contra sobretensiones de tipo 2 conectado a tierra; un diferencial S de 300 mA para el alumbrado, con A1, A2 y A3 con C10 y un diferencial de 30 mA cada uno (un tercio de la sala) y A4, A5 y A6 con C10 y un 30 mA común; un diferencial S de 300 mA para tomas y refrigeración, con T1 a T4 y R1 a R3 con C16, W1 con C10 y diferenciales de 30 mA por grupos; y un C50 tetrapolar seguido de un diferencial S de 300 mA y una línea RZ1-K 5G10 de 25 m hasta la barra del cuadro secundario CS1, en el almacén. Del CS1 salen tres motores: la bomba de calor C1 de 15 kW con un C32, la unidad condensadora R4 de 3 kW con un C10 y el extractor M1 de 4 kW con un guardamotor.](figures/19-shop-oneline.svg "El cuadro general y el secundario del local, tal como salen del proyecto")

## Las pruebas

Copia este bloque en tu fichero. Define una sola función, `comprobar`, que recibe tus funciones y lanza un `AssertionError` en la primera prueba que falle. Cada grupo corresponde a una etapa.

```python
def comprobar(corriente, carga_cs1, calibre, seccion, ik3_max, ik1_min, limite_selectividad):
    cerca = lambda a, b, tol: abs(a - b) <= tol

    # Etapa 1: corrientes de empleo
    assert cerca(corriente(1.2, 0.95, False), 5.492, 0.001)
    assert cerca(corriente(15, 0.92, True), 23.533, 0.001)
    assert cerca(corriente(4.45, 0.877, True), 7.324, 0.001)

    # Etapa 2: la línea del cuadro secundario
    motores = [corriente(15, 0.92, True), corriente(3, 0.85, True), corriente(4.45, 0.877, True)]
    assert cerca(carga_cs1(motores), 41.835, 0.001)
    assert cerca(carga_cs1([7.32, 5.09], [corriente(15, 0.92, True)]), 37.773, 0.001)
    assert calibre(41.835) == 50 and calibre(5.49) == 10 and calibre(63) == 63
    assert calibre(5.49, 16) == 16

    # Etapa 3: secciones
    assert seccion(63, 20, True, 1.5, aislamiento="XLPE") == 16
    assert seccion(50, 25, True, 5.0, aislamiento="XLPE") == 10
    assert seccion(10, 15, False, 3.0) == 1.5
    assert seccion(10, 34, False, 3.0) == 2.5
    assert seccion(16, 30, False, 5.0, minima=2.5) == 2.5
    assert seccion(32, 15, True, 5.0, previa=1.23) == 6
    assert seccion(63, 200, True, 1.5, aislamiento="XLPE") is None

    # Etapa 4: cortocircuito
    assert round(ik3_max([(25, 20)])) == 4919
    assert round(ik3_max([(25, 20), (10, 25)])) == 2644
    assert round(ik1_min([(25, 20, 90)])) == 1718
    assert round(ik1_min([(25, 20, 90), (2.5, 34, 70)])) == 285

    # Etapa 5: selectividad
    assert round(limite_selectividad((63, "C"), (16, "C"), 2440)) == 315
    assert round(limite_selectividad((63, "C"), (50, "C"), 4919)) == 73
    assert round(limite_selectividad((50, "C"), (10, "C"), 2644)) == 250
    assert limite_selectividad((63, "C"), (16, "C"), 300) is None
    return "todas las pruebas superadas"
```

## Etapa 1: corrientes de empleo

Escribe `corriente(p_kw, cos_phi, trifasico)`, que da la corriente de empleo `IB` en amperios de una carga de `p_kw` kilovatios absorbidos: `P/(U0·cos φ)` en monofásico, con `U0` = 230 V, y `P/(√3·U·cos φ)` en trifásico, con `U` = 400 V.

La previsión del local no tiene mucho misterio: la ITC-BT-10 (apartado 3.3) pide para locales comerciales al menos 100 W/m² y planta con simultaneidad 1, 25 kW para sus 250 m², y la potencia instalada (40,55 kW) es mayor, así que manda la real. Lo que hay que mirar con cuidado son las corrientes de los motores.

<details class="ej" markdown="1">
<summary>Pista: ¿con qué potencia se calcula?</summary>

Con la **absorbida** de la red, no con la útil. El motor de referencia da 4 kW en el eje y absorbe 4,45 kW, porque su rendimiento es de 0,90 (capítulo 13 de *Máquinas eléctricas y accionamientos*). Si usas los 4 kW de la placa con su cos φ, te salen 6,6 A en lugar de 7,3 A. El capítulo 20 usa 7,46 A, la de la placa del motor con sus pérdidas en el hierro; la diferencia, un 2 %, no cambia ninguna decisión de este proyecto.
</details>

## Etapa 2: la línea del cuadro secundario

La línea que alimenta el CS1 lleva tres motores: los compresores de la bomba de calor y de la cámara y el extractor. La ITC-BT-47 (apartado 3.3) pide que los conductores que alimentan varios motores se dimensionen para el 125 % de la intensidad a plena carga del motor de mayor potencia más la del resto. Escribe `carga_cs1(motores, otras=())`, que reciba las corrientes de los motores y, opcionalmente, las de otras cargas, y aplique esa regla.

Luego escribe `calibre(ib, minimo=10)`, que devuelva el primer calibre normalizado de la serie (10, 16, 20, 25, 32, 40, 50, 63 A) que no sea menor que `ib` ni que `minimo`. El mínimo sirve para las tomas de corriente: una base de 16 A se protege con un automático de 16 A aunque el mural que se enchufa en ella consuma 8 A.

<details class="ej" markdown="1">
<summary>Pista: ¿cuál es el motor mayor?</summary>

Depende de qué cuentes como motor. Si la bomba de calor de 15 kW se toma como un solo motor, la línea pide 41,8 A y el automático de 40 A que parecía natural se queda corto; si el motor mayor es el extractor, 37,8 A. El capítulo 20 discute la duda: un *rooftop* con dos compresores de la mitad de potencia no tiene un motor de 15 kW, y el dato bueno es la intensidad máxima de funcionamiento del conjunto que da su fabricante. Sin esa hoja, el proyecto debe tomar el caso más desfavorable. Las pruebas comprueban los dos y la solución elige el peor: un C50.
</details>

## Etapa 3: secciones

Escribe `seccion(i_n, metros, trifasico, limite, minima=1.5, aislamiento="PVC", previa=0.0)`, que pruebe las secciones normalizadas (1,5, 2,5, 4, 6, 10, 16 y 25 mm²) de menor a mayor y devuelva la primera que cumpla tres condiciones: no ser menor que `minima`; que su intensidad admisible no sea menor que `i_n` (con la sobrecarga de un automático de la UNE-EN 60898-1 basta `In ≤ Iz`, capítulo 16), y que la caída de tensión con `i_n`, sumada a la `previa` de aguas arriba, no pase de `limite` (en %). Si ninguna cumple, `None`.

Las intensidades admisibles son las de la tabla A de la Guía Técnica de la ITC-BT-19 para el método B1 (cobre, 40 °C), las mismas del capítulo 6:

| Sección (mm²) | 1,5 | 2,5 | 4 | 6 | 10 | 16 | 25 |
|---|---|---|---|---|---|---|---|
| 2 conductores cargados, PVC (monofásico) | 15 | 21 | 27 | 36 | 50 | 66 | 84 |
| 3 conductores cargados, PVC (trifásico) | 13,5 | 18,5 | 24 | 32 | 44 | 59 | 77 |
| 3 conductores cargados, XLPE (trifásico) | 16,5 | 23 | 31 | 40 | 54 | 73 | 95 |

La caída, como en el capítulo 7, despreciando la reactancia y con la corriente asignada del automático: `2·L·In·ρ/S` en monofásico (sobre 230 V) y `√3·L·In·ρ/S` en trifásico (sobre 400 V), con `ρ` = 0,021 Ω·mm²/m para el termoplástico (70 °C) y 1/44 para el XLPE (90 °C). Los límites: 1,5 % en la derivación individual de un único usuario (ITC-BT-15) y, desde el cuadro general, 3 % en alumbrado y 5 % en los demás usos (ITC-BT-19). Para los circuitos del CS1, la `previa` es la caída de la línea del CS1.

<details class="ej" markdown="1">
<summary>Pista: el orden de las comprobaciones</summary>

No hace falta calcular las tres cosas para todas las secciones: en cuanto una sección cumple las tres, es la respuesta, porque las secciones mayores solo pueden ir mejor en las tres. Por eso el bucle se recorre de menor a mayor y devuelve la primera. Y el `None` del final no es un adorno: una derivación de 200 m con 63 A no cabe en 25 mm² con un 1,5 %, y un programa de cálculo que devuelve la mayor de la tabla «porque es la que más se acerca» está escribiendo un error en una memoria.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿qué tabla para cada circuito?</summary>

Elígela dentro de la función con el número de conductores cargados y el aislamiento: un circuito monofásico tiene dos (fase y neutro); uno trifásico equilibrado, tres (el neutro, si lo hay, no lleva corriente). La tabla de XLPE monofásica no la necesitas en este proyecto: todas las líneas de RZ1-K son trifásicas.
</details>

## Etapa 4: cortocircuito

Ahora las corrientes de cortocircuito, con el método del capítulo 8. Los datos de la red hasta la CPM (capítulo 3) y de los conductores de cobre de clase 5:

```py
Z1_CPM = complex(0.003809, 0.012660) + complex(0.125, 0.085) * 0.150 + complex(0.641, 0.095) * 0.008
BUCLE_CPM_MIN = complex(0.08039, 0.03925)      # bucle fase-neutro mínimo en la CPM (90 °C), Ω
R20 = {1.5: 13.30, 2.5: 7.98, 4: 4.95, 6: 3.30, 10: 1.91, 16: 1.21, 25: 0.78}   # Ω/km
X_KM = 0.1                                     # Ω/km por conductor
```

Escribe `ik3_max(tramos)`, la corriente trifásica máxima (c = 1,10, conductores a 20 °C) al final de una lista de tramos de cobre `(sección, metros)` que siguen a la CPM: `c·U0/|Z1|`, con `U0` = 400/√3 = 230,94 V como en el capítulo 8, sumando a `Z1_CPM` la impedancia de un conductor de cada tramo. Y `ik1_min(tramos)`, la fase-neutro mínima (c = 0,95) con tramos `(sección, metros, temperatura)`: `c·U0/|Z|`, sumando al bucle de la CPM la fase **y** el neutro de cada tramo, con la resistencia corregida a su temperatura (α = 0,00393 1/°C).

Con ellas comprueba dos cosas en cada punto: que el poder de corte de los aparatos supere la máxima, y que la mínima al final de cada circuito haga actuar el magnético de su automático (más de 10·In en curva C, capítulo 16).

<details class="ej" markdown="1">
<summary>Pista: ¿qué temperatura para cada tramo?</summary>

En el máximo, todo a 20 °C: el cable frío tiene menos resistencia y da más corriente. En el mínimo, la del peor caso de servicio de cada cable: 90 °C para el RZ1-K (derivación y línea del CS1) y 70 °C para el ES07Z1-K de los circuitos, como en el capítulo 8. Fíjate en que la reactancia, aunque pequeña, cuenta: con `X_KM = 0` la trifásica en el cuadro sale un 4 % mayor.
</details>

<details class="ej" markdown="1">
<summary>Pista: los circuitos trifásicos sin neutro</summary>

C1, R4 y M1 no llevan neutro: su falta mínima no es fase-neutro sino entre dos fases, `c·U/|2·Z1|` con la secuencia directa mínima. La solución añade `ik2_min` para ellos; las pruebas no la piden, pero tu tabla final debería usarla.
</details>

## Etapa 5: selectividad

La última etapa no es nueva: `limite_selectividad` es la del capítulo 17, con las bandas del capítulo 15. Escríbela otra vez sin mirarla (es un buen examen de si la entendiste) y úsala para clasificar cada pareja del local: el IGA con cada circuito del cuadro general, el IGA con la cabecera del CS1 y la cabecera del CS1 con sus circuitos. Para cada pareja, la corriente máxima es la de cortocircuito en el punto del aparato de abajo: 2.440 A fase-neutro en el cuadro general para los circuitos monofásicos, 4.919 A trifásicos para la línea del CS1 y 2.644 A en el CS1.

Termina con los diferenciales: un S de 300 mA a la cabecera de cada grupo y 30 mA en los circuitos del público, con `selectivos_rcd` del capítulo 17.

<details class="ej" markdown="1">
<summary>Pista: qué hacer con un resultado parcial</summary>

Casi todo va a salir parcial, y está bien que salga: es lo que enseñó el capítulo 17 con automáticos modulares de curva C. Lo que el proyecto tiene que hacer no es esconderlo, sino escribirlo con su número (selectividad hasta 315 A) y decidir si importa. Una falta franca en una toma de la sala a pocos metros del cuadro puede apagar la tienda; una sobrecarga, no. Si importa, las salidas son las del capítulo 17: otra curva, otra gama o la tabla del fabricante.
</details>

## Para ir más allá

- **El informe completo**: escribe una función que recorra la tabla de cargas y devuelva, por circuito, `IB`, `In`, sección, caída, corriente mínima al final y su margen sobre el magnético. Es la tabla de la solución.
- **El reparto entre fases**: asigna los circuitos monofásicos a L1, L2 y L3 para que las corrientes de fase del cuadro general queden lo más parecidas posible, y calcula la corriente de neutro con los fasores. Repite con las cargas de la noche del capítulo 18 y mira cuánto baja la tensión de la fase ligera si se corta el neutro.
- **La I²t**: añade a la etapa 4 la comprobación de la `I²t` del capítulo 16 con los límites de la clase 3 a 6 kA y mira qué circuitos obligan a pedir la curva del fabricante.
- **La selectividad con el fusible de la CPM**: con el modelo de fusible gG del capítulo 16, busca las corrientes a las que el gG de 100 A puede fundir antes de que dispare el IGA (la figura de abajo las enseña).
- **La longitud máxima protegida**: invierte `ik1_min` para dar, por circuito, la longitud a la que la corriente mínima baja a 10·In, y compárala con la fórmula de la Guía del capítulo 16.

![Gráfica tiempo-corriente en escala doble logarítmica, corriente de 10 A a 10 000 A y tiempo de 0,005 s a 10 000 s. Tres bandas de disparo rellenas, de izquierda a derecha: un automático C16 de tomas, gris; la cabecera del CS1, C50, amarilla, y el IGA C63, azul. Las bandas del C50 y del C63 se solapan casi por completo: en la zona térmica, desde unos 73 A, y en la magnética, entre 315 y 500 A. Una curva negra, la de fusión del fusible gG de 100 A de la CPM, baja desde unos 140 A y cruza la banda del IGA entre unos 425 y 625 A, alrededor de 1 a 3 s. Dos líneas verticales discontinuas marcan las corrientes de cortocircuito del cuadro general: 2440 A fase-neutro y 4919 A trifásica.](figures/19-shop-selectivity.svg "La cadena de protecciones del local: la selectividad entre el IGA, la cabecera del CS1 y los circuitos es parcial")

## Solución

<details class="ej" markdown="1">
<summary>El cálculo completo</summary>

```python
import math

# --- Datos ---
U0, UL = 230.0, 400.0
UF = UL / math.sqrt(3)                   # 230,94 V: tensión de fase para el cortocircuito
CALIBRES = (10, 16, 20, 25, 32, 40, 50, 63)
SECCIONES = (1.5, 2.5, 4, 6, 10, 16, 25)
IZ = {                                   # Guía BT-19, tabla A, método B1, cobre, 40 °C
    "2PVC": {1.5: 15, 2.5: 21, 4: 27, 6: 36, 10: 50, 16: 66, 25: 84},
    "3PVC": {1.5: 13.5, 2.5: 18.5, 4: 24, 6: 32, 10: 44, 16: 59, 25: 77},
    "3XLPE": {1.5: 16.5, 2.5: 23, 4: 31, 6: 40, 10: 54, 16: 73, 25: 95},
}
RHO = {"PVC": 0.021, "XLPE": 1 / 44}     # Ω·mm²/m a 70 y 90 °C (capítulo 7)
R20 = {1.5: 13.30, 2.5: 7.98, 4: 4.95, 6: 3.30, 10: 1.91, 16: 1.21, 25: 0.78}   # Ω/km
X_KM = 0.1
FA = 1 + 0.00403 * 70                    # aluminio de 20 a 90 °C
Z1_CPM = complex(0.003809, 0.012660) + complex(0.125, 0.085) * 0.150 + complex(0.641, 0.095) * 0.008
Z1_CPM_MIN = (complex(0.003975, 0.012467) + complex(0.125 * FA, 0.085) * 0.150
              + complex(0.641 * FA, 0.095) * 0.008)
BUCLE_CPM_MIN = complex(0.08039, 0.03925)


# --- Etapa 1 ---
def corriente(p_kw, cos_phi, trifasico):
    if trifasico:
        return p_kw * 1000 / (math.sqrt(3) * UL * cos_phi)
    return p_kw * 1000 / (U0 * cos_phi)


# --- Etapa 2 ---
def carga_cs1(motores, otras=()):
    mayor = max(motores)
    return 1.25 * mayor + sum(motores) - mayor + sum(otras)


def calibre(ib, minimo=10):
    return next(c for c in CALIBRES if c >= max(ib, minimo))


# --- Etapa 3 ---
def caida(i_n, s, metros, trifasico, aislamiento="PVC"):
    k, u = (math.sqrt(3), UL) if trifasico else (2.0, U0)
    return k * metros * i_n * RHO[aislamiento] / s / u * 100


def seccion(i_n, metros, trifasico, limite, minima=1.5, aislamiento="PVC", previa=0.0):
    tabla = IZ[("3" if trifasico else "2") + aislamiento]
    for s in SECCIONES:
        if (s >= minima and i_n <= tabla[s]
                and previa + caida(i_n, s, metros, trifasico, aislamiento) <= limite):
            return s
    return None


# --- Etapa 4 ---
def tramo(s, metros, theta=20):
    r = R20[s] / 1000 * metros * (1 + 0.00393 * (theta - 20))
    return complex(r, X_KM / 1000 * metros)


def ik3_max(tramos):
    return 1.10 * UF / abs(Z1_CPM + sum(tramo(s, m) for s, m in tramos))


def ik1_min(tramos):
    return 0.95 * UF / abs(BUCLE_CPM_MIN + sum(2 * tramo(s, m, th) for s, m, th in tramos))


def ik2_min(tramos):
    return 0.95 * UL / abs(2 * (Z1_CPM_MIN + sum(tramo(s, m, th) for s, m, th in tramos)))


# --- Etapa 5 (capítulos 15 y 17) ---
BANDA = {"rapido": (1.15, 60.0), "lento": (1.40, 140.0)}
MAGNETICO = {"B": (3, 5), "C": (5, 10), "D": (10, 20)}


def t_disparo(i, i_n, curva, borde):
    m = i / i_n
    bajo, alto = MAGNETICO[curva]
    if m >= (bajo if borde == "rapido" else alto):
        return 0.01
    k, tau = BANDA[borde]
    return math.inf if m <= k else tau * math.log(m * m / (m * m - k * k))


def antes_arriba(i, arriba, abajo):
    t1 = t_disparo(i, arriba[0], arriba[1], "rapido")
    return t1 < math.inf and t1 <= t_disparo(i, abajo[0], abajo[1], "lento")


def limite_selectividad(arriba, abajo, i_max, pasos=400):
    anterior = abajo[0]
    for n in range(1, pasos + 1):
        i = abajo[0] * (i_max / abajo[0]) ** (n / pasos)
        if antes_arriba(i, arriba, abajo):
            lo, hi = anterior, i
            for _ in range(60):
                medio = (lo + hi) / 2
                lo, hi = (lo, medio) if antes_arriba(medio, arriba, abajo) else (medio, hi)
            return hi
        anterior = i
    return None


print(comprobar(corriente, carga_cs1, calibre, seccion, ik3_max, ik1_min, limite_selectividad))  # => todas las pruebas superadas
```

Con las funciones, el informe del local. La derivación y la línea del CS1 primero:

```python
ib_cs1 = carga_cs1([corriente(15, 0.92, True), corriente(3, 0.85, True), corriente(4.45, 0.877, True)])
caida_cs1 = caida(50, 10, 25, True, "XLPE")
print(round(ib_cs1, 1), calibre(ib_cs1), seccion(50, 25, True, 5.0, aislamiento="XLPE"))   # => 41.8 50 10
print(seccion(63, 20, True, 1.5, aislamiento="XLPE"), round(caida(63, 25, 20, True, "XLPE"), 2))   # => 16 0.5
print(round(ik3_max([(25, 20)])), round(ik3_max([(25, 20), (10, 25)])))   # => 4919 2644
```

Y los circuitos:

```python
CIRCUITOS = [   # nombre, P (kW), cos φ, trifásico, metros, tipo
    ("A1", 1.2, 0.95, False, 30, "alumbrado"), ("A2", 1.2, 0.95, False, 32, "alumbrado"),
    ("A3", 1.2, 0.95, False, 34, "alumbrado"), ("A4", 0.8, 0.95, False, 25, "alumbrado"),
    ("A5", 0.6, 0.95, False, 15, "alumbrado"), ("A6", 0.1, 0.90, False, 35, "alumbrado"),
    ("T1", 2.0, 0.90, False, 25, "tomas"), ("T2", 2.0, 0.90, False, 30, "tomas"),
    ("T3", 2.0, 0.90, False, 20, "tomas"), ("T4", 1.0, 0.90, False, 10, "tomas"),
    ("R1", 1.5, 0.85, False, 20, "tomas"), ("R2", 1.5, 0.85, False, 22, "tomas"),
    ("R3", 1.5, 0.85, False, 24, "tomas"), ("W1", 1.5, 1.00, False, 15, "fuerza"),
    ("C1", 15.0, 0.92, True, 15, "motor"), ("R4", 3.0, 0.85, True, 8, "motor"),
    ("M1", 4.45, 0.877, True, 15, "motor"),
]
REGLAS = {"alumbrado": (10, 1.5, 3.0), "tomas": (16, 2.5, 5.0), "fuerza": (10, 1.5, 5.0),
          "motor": (10, 1.5, 5.0)}     # In mínima, sección mínima, caída máxima (%)

for nombre, p, cos_phi, tri, metros, tipo in CIRCUITOS:
    motor = tipo == "motor"
    ib = corriente(p, cos_phi, tri) * (1.25 if motor else 1)
    in_min, s_min, limite = REGLAS[tipo]
    i_n = calibre(ib, in_min)
    previa = caida_cs1 if motor else 0.0
    s = seccion(i_n, metros, tri, limite, s_min, previa=previa)
    tramos = [(25, 20, 90)] + ([(10, 25, 90)] if motor else []) + [(s, metros, 70)]
    icc = ik2_min(tramos) if tri else ik1_min(tramos)
    du = previa + caida(i_n, s, metros, tri)
    print(f"{nombre}  IB {ib:5.2f} A  In {i_n:2d} A  {s:>3} mm²  {du:4.2f} %  "
          f"Icc mín {icc:5.0f} A ({icc / i_n:4.1f}·In)")
```

```text
A1  IB  5.49 A  In 10 A  2.5 mm²  2.19 %  Icc mín   316 A (31.6·In)
A2  IB  5.49 A  In 10 A  2.5 mm²  2.34 %  Icc mín   299 A (29.9·In)
A3  IB  5.49 A  In 10 A  2.5 mm²  2.48 %  Icc mín   285 A (28.5·In)
A4  IB  3.66 A  In 10 A  2.5 mm²  1.83 %  Icc mín   366 A (36.6·In)
A5  IB  2.75 A  In 10 A  1.5 mm²  1.83 %  Icc mín   366 A (36.6·In)
A6  IB  0.48 A  In 10 A  2.5 mm²  2.56 %  Icc mín   278 A (27.8·In)
T1  IB  9.66 A  In 16 A  2.5 mm²  2.92 %  Icc mín   366 A (22.9·In)
T2  IB  9.66 A  In 16 A  2.5 mm²  3.51 %  Icc mín   316 A (19.7·In)
T3  IB  9.66 A  In 16 A  2.5 mm²  2.34 %  Icc mín   435 A (27.2·In)
T4  IB  4.83 A  In 16 A  2.5 mm²  1.17 %  Icc mín   698 A (43.6·In)
R1  IB  7.67 A  In 16 A  2.5 mm²  2.34 %  Icc mín   435 A (27.2·In)
R2  IB  7.67 A  In 16 A  2.5 mm²  2.57 %  Icc mín   404 A (25.3·In)
R3  IB  7.67 A  In 16 A  2.5 mm²  2.80 %  Icc mín   378 A (23.6·In)
W1  IB  6.52 A  In 10 A  1.5 mm²  1.83 %  Icc mín   366 A (36.6·In)
C1  IB 29.42 A  In 32 A    6 mm²  1.96 %  Icc mín  1070 A (33.5·In)
R4  IB  6.37 A  In 10 A  1.5 mm²  1.72 %  Icc mín   777 A (77.7·In)
M1  IB  9.15 A  In 10 A  1.5 mm²  2.14 %  Icc mín   534 A (53.4·In)
```

Por último, la selectividad de cada escalón:

```python
parejas = [("IGA C63 / circuito C16", (63, "C"), (16, "C"), 2440),
           ("IGA C63 / CS1 C50", (63, "C"), (50, "C"), 4919),
           ("CS1 C50 / C1 C32", (50, "C"), (32, "C"), 2644),
           ("CS1 C50 / R4 C10", (50, "C"), (10, "C"), 2644)]
for nombre, arriba, abajo, ik in parejas:
    limite = limite_selectividad(arriba, abajo, ik)
    print(nombre, "total" if limite is None else f"parcial hasta {limite:.0f} A")
```

```text
IGA C63 / circuito C16 parcial hasta 315 A
IGA C63 / CS1 C50 parcial hasta 73 A
CS1 C50 / C1 C32 parcial hasta 66 A
CS1 C50 / R4 C10 parcial hasta 250 A
```

</details>

Detalles que merece la pena mirar:

- **La derivación individual.** El cálculo da 16 mm² (73 A de intensidad admisible, 0,78 % de caída con 63 A). El proyecto pone **25 mm²** por una decisión que no sale de ninguna fórmula: la derivación va empotrada desde la fachada hasta la oficina y no se puede cambiar sin obra, y la sección siguiente deja la caída en un 0,5 % (más margen para los circuitos largos, que pueden compensar con ella según la ITC-BT-19) y el cuadro preparado para un IGA de otra gama. Con 25 mm², el cuadro general ve 4.919 A trifásicos (los del capítulo 8): más que los 4,5 kA mínimos de la ITC-BT-17, así que los aparatos del cuadro general son de 6 kA.
- **La cabecera del CS1 es un C50, no un C40.** Con la bomba de calor tomada como un solo motor de 15 kW, la regla del 125 % da 41,8 A. Un C40 cumpliría con la hoja del fabricante en la mano (el capítulo 20), pero sin ella el proyecto toma el caso peor. La línea sube a 10 mm² de RZ1-K (54 A) y su caída es del 1,23 %, que los circuitos del CS1 heredan.
- **Cinco de los seis circuitos de alumbrado suben a 2,5 mm²** por caída: con 1,5 mm² y 25 m o más, un C10 deja caer más del 3 %. Y los de la sala son tres, uno por fase, cada uno con su diferencial de 30 mA: si compartieran diferencial, un defecto en uno apagaría los tres, y la regla del tercio de la ITC-BT-28 dejaría de cumplirse en la práctica.
- **T2 tiene un 3,51 % de caída**: cumple el 5 % de «otros usos», pero si sus tomas alimentaran alumbrado (una tira LED de escaparate enchufada) no cumpliría el 3 %. La tabla no sabe qué se enchufa; quien proyecta, sí.
- **El cortocircuito mínimo sobra en todos los circuitos** (más de 19 veces `In`): en un local con circuitos cortos y automáticos de curva C, el magnético siempre ve la falta. Lo que habría que mirar es la `I²t` de los circuitos de 1,5 mm² con automáticos de 6 kA (capítulo 16).
- **Toda la selectividad entre automáticos es parcial**, y la peor es la del IGA con la cabecera del CS1: hasta 73 A, en plena zona térmica, porque 63/50 es una relación de 1,26. Una sobrecarga de la línea del CS1 puede disparar el IGA antes que su cabecera. En la práctica la línea no se sobrecarga (su carga máxima es de 42 A), pero el número tiene que estar en la memoria. Para mejorarla habría que cambiar de familia (un interruptor de caja moldeada con ajustes, o la tabla del fabricante de una pareja concreta), no de curva.
- **El fusible de la CPM y el IGA** se cruzan entre unos 425 y 625 A con los modelos del libro (la figura): una falta de esa corriente en el cuadro general puede fundir el fusible precintado antes de que dispare el IGA. Por encima, el capítulo 17 estimó que el IGA limitador deja pasar menos `I²t` que el prearco del fusible, pero con poco margen. Es exactamente la pareja para la que hay que pedir la tabla fusible-automático del fabricante.
- **Diferenciales**: S de 300 mA en la cabecera de cada grupo y 30 mA en los circuitos del público. Con `RA` = 6,7 Ω, el S de 300 mA cumple de sobra la condición `RA·IΔn ≤ 50 V` de la ITC-BT-24 (2 V) y corta en menos de 1 s. La línea del CS1 lleva su S de 300 mA en el cuadro general; para los equipos con variador (el *rooftop* lo lleva), el tipo del diferencial (A, F o B) lo fija su fabricante (capítulo 12). Y el protector de tipo 2 va justo debajo del IGA, antes de los diferenciales, con otro tipo 2 en el CS1 (capítulo 18).
