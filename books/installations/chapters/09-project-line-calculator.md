# Proyecto: calculadora de líneas

Los capítulos 5 a 8 han dado tres criterios para elegir la sección de un cable: que no se caliente de más (capítulo 6), que no deje caer demasiado la tensión (capítulo 7) y que, en un cortocircuito, la protección llegue a dispararse y el conductor lo aguante (capítulo 8). Cada uno se calculó por separado, con su tabla y su fórmula. En este proyecto los juntas en un programa: una **calculadora de líneas** que, para un circuito, prueba las secciones normalizadas de menor a mayor y devuelve la primera que cumple los tres criterios, con el nombre del criterio que la ha decidido. Al final la aplicas a los diez circuitos de la vivienda de referencia y compruebas que reproduce las decisiones de los capítulos 7 y 8 (y en qué se aparta de ellas).

Repasa antes la tabla A y los factores del capítulo 6, las fórmulas de la caída de tensión del capítulo 7 y el bucle de la falta del capítulo 8. Todos los datos que necesitas están en esos capítulos; el enunciado de cada etapa te dice cuáles.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA y sin mirar la solución hasta tener algo que funcione, aunque sea feo. Escribe primero la función de cada etapa, pásale las pruebas de esa etapa (comenta las demás) y no sigas hasta que estén en verde. Las pistas están plegadas: ábrelas solo si te atascas, y de una en una. Lo que te llevas de este proyecto no es el programa, sino haber tenido que decidir qué temperatura, qué factor y qué corriente van en cada cuenta.

## Qué vas a construir

Un módulo con seis funciones y sus datos. Así se usará al final:

```py
>>> iz(2.5, "B1")                          # tabla A, 2 conductores cargados, PVC, 40 °C
21
>>> caida_pct(16, 30, 4)                   # C7: 16 A, 30 m, 4 mm², a 70 °C
2.19...
>>> icc_extremos(1.5, 28)                  # C6: Icc máx. en el cuadro, Icc mín. al final
(2117.9..., 212.09...)
>>> cortocircuito_ok(1.5, 82, 10)          # el C1 alargado del capítulo 8
False
>>> elegir_seccion(16, 30)                 # 16 A, 30 m, B1, 3 %, curva C
(4, 'caída')
>>> informe(VIVIENDA)["C3"]
(6, 'mínima', 0.91, 909)
```

![Diagrama de bloques de la calculadora. Arriba, una caja de datos con la tabla A de la GUÍA-BT-19, las resistividades de la GUÍA-BT-ANEXO 2, las resistencias de los conductores, el bucle hasta el cuadro del capítulo 8 y los límites de la clase 3 de los automáticos. De ella bajan flechas a tres cajas en fila, una por criterio: iz, calentamiento, que aplica la tabla con los factores de temperatura y agrupamiento; caida_pct, caída de tensión, con la fórmula en monofásico y trifásico; e icc_extremos con cortocircuito_ok, cortocircuito, con la Icc máxima en el origen, la mínima al final, el disparo magnético y la I²t. Las tres desembocan en elegir_seccion, que prueba las secciones de menor a mayor y devuelve la primera que cumple, con el criterio que la ha decidido; y de ella sale informe, que la aplica a los diez circuitos de la vivienda.](figures/09-calculator-structure.svg "La calculadora: tres criterios independientes y una función que los combina")

## Las pruebas

Copia este bloque en tu fichero. Define una sola función, `comprobar`, que recibe tus funciones y la tabla de la vivienda y lanza un `AssertionError` en la primera prueba que falle. Cada grupo de pruebas corresponde a una etapa.

```python
def comprobar(iz, caida_pct, icc_extremos, cortocircuito_ok, elegir_seccion, informe, vivienda):
    cerca = lambda a, b, tol: abs(a - b) <= tol

    # Etapa 1: intensidad admisible
    assert iz(2.5, "B1") == 21
    assert iz(2.5, "B1", 3) == 18.5
    assert iz(10, "E", 3, "XLPE") == 65
    assert cerca(iz(6, "B1", ambiente=50, agrupamiento=0.8), 23.5, 0.05)
    assert cerca(iz(4, "B1", 2, "XLPE", ambiente=30), 36 * (60 / 50) ** 0.5, 0.01)
    try:
        iz(1.5, "D")
    except ValueError:
        pass
    else:
        raise AssertionError("un método sin datos tiene que lanzar ValueError")

    # Etapa 2: caída de tensión
    assert cerca(caida_pct(16, 30, 4), 2.19, 0.005)
    assert cerca(caida_pct(16, 30, 2.5), 3.51, 0.005)
    assert cerca(caida_pct(40, 20, 16, theta=90), 1.00, 0.005)
    assert cerca(caida_pct(21.65, 30, 2.5, theta=90, trifasica=True), 2.59, 0.005)
    assert cerca(caida_pct(80, 100, 16, cos_phi=0.8, x_km=0.08, trifasica=True), 3.80, 0.005)

    # Etapa 3: corrientes de cortocircuito
    maxima, minima = icc_extremos(1.5, 28)
    assert cerca(maxima, 2118, 1) and cerca(minima, 212, 1)
    assert cerca(icc_extremos(6, 12)[1], 909, 1)
    assert cerca(icc_extremos(1.5, 82)[1], 80, 1)

    # Etapa 4: protección contra cortocircuitos
    assert cortocircuito_ok(1.5, 28, 10)
    assert not cortocircuito_ok(1.5, 82, 10)          # el magnético no llega
    assert cortocircuito_ok(1.5, 82, 10, curva="B")   # con curva B, sí
    assert not cortocircuito_ok(1.5, 10, 20)          # I²t de un C20 > k²S² de 1,5 mm²
    assert not cortocircuito_ok(6, 40, 25, curva="D")

    # Etapa 5: elegir la sección
    assert elegir_seccion(10, 22) == (1.5, "mínima")
    assert elegir_seccion(16, 30) == (4, "caída")
    assert elegir_seccion(25, 40, limite_caida=5, minima=2.5) == (4, "calentamiento")
    assert elegir_seccion(25, 40, limite_caida=5, curva="D", minima=2.5) == (10, "cortocircuito")
    assert elegir_seccion(10, 82) == (6, "caída")

    # Etapa 6: la vivienda de referencia
    filas = informe(vivienda)
    assert set(filas) == set(vivienda)
    assert filas["C7"][:2] == (4, "caída") and filas["C6"][:2] == (2.5, "caída")
    assert filas["C3"] == (6, "mínima", 0.91, 909)
    assert all(motivo == "mínima" for nombre, (_, motivo, _, _) in filas.items()
               if nombre not in ("C6", "C7"))
    return "todas las pruebas superadas"
```

## Etapa 1: la intensidad admisible

Escribe `iz(seccion, metodo, cargados=2, aislamiento="PVC", ambiente=40, agrupamiento=1.0)`, que devuelve la intensidad admisible en amperios de un conductor de cobre al aire:

- El valor base sale de la tabla A de la GUÍA-BT-19 (capítulo 6): copia las filas de 1,5 a 25 mm² y el diccionario que da la columna para cada combinación de método (A1, B1, C, E), conductores cargados (2 o 3) y aislamiento (PVC o XLPE).
- Lo corriges por la temperatura ambiente con el factor de las tablas de la ITC-BT-07, √((θmáx − θa)/(θmáx − 40)), con θmáx = 70 °C para el PVC y 90 °C para el XLPE, y lo multiplicas por el factor de agrupamiento que te pasen.
- Si la combinación no está en tus datos, lanza un `ValueError` (o una excepción tuya que herede de él). No devuelvas un cero ni `None`: un valor por defecto en un cálculo de seguridad es la peor forma de equivocarse.

<details class="ej" markdown="1">
<summary>Pista: cómo guardar la tabla</summary>

La tabla tiene doce columnas y la mayoría de las combinaciones de método, conductores y aislamiento caen en una de ellas. Guarda cada fila como una tupla de doce valores (con `None` donde la tabla está vacía) y un diccionario aparte que traduzca `(método, cargados, aislamiento)` a un número de columna. Así la tabla se copia tal cual del documento y la parte que «interpreta» la tabla queda en un solo sitio, fácil de revisar. Recuerda que la columna 2 es la primera de datos.
</details>

<details class="ej" markdown="1">
<summary>Pista: el factor de temperatura</summary>

No copies la tabla 13 de la ITC-BT-07: calcula el factor con la raíz. El capítulo 6 comprobó que la fórmula da la tabla con dos decimales. Fíjate en que para 40 °C el factor es exactamente 1 y que la prueba de 30 °C con XLPE espera √(60/50), no un 1,10 redondeado.
</details>

## Etapa 2: la caída de tensión

Escribe `caida_pct(i, longitud, seccion, theta=70, trifasica=False, cos_phi=1.0, x_km=0.0)`, la caída en porcentaje de un tramo de cobre:

- La resistencia de un conductor es ρ·L/S, con la resistividad de la GUÍA-BT-ANEXO 2 a la temperatura `theta`: 0,018, 0,021 y 0,023 Ω·mm²/m a 20, 70 y 90 °C. La reactancia, `x_km` en Ω/km por conductor.
- La caída de una fase es I·(R·cos φ + X·sen φ) (capítulo 7). En monofásico se multiplica por 2 (ida y vuelta) y se divide entre 230 V; en trifásico equilibrado, por √3 para pasar a tensión entre fases, y se divide entre 400 V.

<details class="ej" markdown="1">
<summary>Pista: por qué √3 y no 3 ni 2</summary>

En trifásico equilibrado el neutro no lleva corriente: la caída de cada fase es I·(R cos φ + X sen φ), y es una caída de tensión **simple** (fase-neutro). La tensión entre fases es √3 veces la simple, y su caída también, siempre que las tres fases caigan igual. Divides entre 400 V porque el porcentaje es sobre la tensión entre fases. Si te sale el doble o la mitad, revisa este paso: es el error más típico de las hojas de cálculo.
</details>

## Etapa 3: las corrientes de cortocircuito

Escribe `icc_extremos(seccion, longitud, aislamiento="PVC")`, que devuelve una tupla con la corriente de cortocircuito fase-neutro **máxima al principio** del circuito (en el cuadro) y la **mínima al final**. Datos del capítulo 8:

- Bucle hasta el cuadro general de la vivienda: 0,11180 + j0,04345 Ω para el máximo y 0,14211 + j0,04325 Ω para el mínimo (la red con la derivación individual de 16 mm² a 20 °C y a 90 °C).
- Resistencias máximas a 20 °C de los conductores (Ω/km): 13,30, 7,98, 4,95, 3,30, 1,91, 1,21 y 0,78 para 1,5 a 25 mm²; coeficiente 0,00393 por °C; reactancia, 0,1 Ω/km por conductor.
- Máximo: c = 1,10, conductores a 20 °C. Mínimo: c = 0,95 y el conductor del circuito a la temperatura máxima de servicio de su aislamiento. U0 = 400/√3 V.

<details class="ej" markdown="1">
<summary>Pista: qué se suma al bucle</summary>

El bucle de la falta al final del circuito es el del cuadro más la fase **y** el neutro del circuito: dos veces la resistencia de un conductor y dos veces su reactancia. Súmalo como número complejo y divide c·U0 entre el **módulo**. La máxima, en cambio, no necesita el circuito: es la del cuadro, porque es ahí donde el automático tiene que cortarla.
</details>

## Etapa 4: ¿protege el automático el cable en cortocircuito?

Escribe `cortocircuito_ok(seccion, longitud, i_n, curva="C", aislamiento="PVC")`, que es cierto si se cumplen las dos condiciones de la GUÍA-BT-22 que usa el capítulo 8:

- **Disparo magnético con la mínima**: Icc mín > Im, con Im = 5·In, 10·In o 20·In para las curvas B, C y D.
- **I²t con la máxima**: la energía que deja pasar el automático no supera la que aguanta el conductor, k²·S², con k = 115 para el PVC y 143 para el XLPE. Para la energía del automático usa los límites de la **clase 3** de 4.500 A (capítulo 15): curva B, 25.000, 32.000, 38.400 y 48.000 A²s para In ≤ 16, 20–32, 40 y 50–63 A; curva C, 28.000, 37.000, 45.000 y 55.000 A²s. Esos límites valen si la corriente máxima no pasa de 4,5 kA; si pasa, lanza un `ValueError`. Las curvas D no tienen clase: para ellas comprueba solo el magnético (y anótalo como limitación).

<details class="ej" markdown="1">
<summary>Pista: por qué el límite de la clase es un valor seguro</summary>

La tabla de la clase 3 da la energía máxima que puede dejar pasar un automático de esa clase cortando una corriente igual a su poder de corte. Con corrientes menores deja pasar menos. Como en la vivienda la corriente máxima en el cuadro (2,12 kA) es menor que 4,5 kA, usar el límite de la tabla es una cota superior: si con ella cumple, con el aparato real cumple también. Al revés no: si no cumple con la cota, habría que mirar la curva de I²t del fabricante (capítulo 16) antes de descartar la sección. Tu calculadora descartará algunas secciones que un cálculo más fino aceptaría; es el precio de no tener datos del aparato.
</details>

## Etapa 5: elegir la sección

Escribe `elegir_seccion(i_n, longitud, metodo="B1", limite_caida=3.0, curva="C", minima=1.5, aislamiento="PVC", ambiente=40, agrupamiento=1.0)`. Recorre las secciones normalizadas de menor a mayor (1,5, 2,5, 4, 6, 10, 16 y 25 mm²), salta las que estén por debajo de `minima` (la de la tabla de la ITC-BT-25) y devuelve una tupla `(sección, motivo)` con la primera que cumple:

1. In ≤ Iz (con dos conductores cargados);
2. caída con la In y la longitud ≤ `limite_caida`, con la resistividad a la temperatura máxima del aislamiento;
3. `cortocircuito_ok`.

El motivo es el criterio que hizo descartar la **última** sección rechazada: `"calentamiento"`, `"caída"` o `"cortocircuito"`; si la primera sección probada ya cumple, el motivo es `"mínima"`. Si no cumple ninguna, lanza un `ValueError`.

<details class="ej" markdown="1">
<summary>Pista: por qué el motivo es el de la última sección rechazada</summary>

Lo que interesa saber es qué ha obligado a subir hasta la sección elegida. Si 2,5 mm² se descartó por caída y 4 mm² cumple, la sección la ha decidido la caída aunque 1,5 mm² se hubiera descartado antes por calentamiento. Con una sola variable que se sobrescribe en cada rechazo lo tienes. Y el orden de las comprobaciones importa poco para la sección elegida (tiene que cumplir las tres), pero sí para el motivo que se informa: prueba el calentamiento primero, que es el que no depende de la longitud.
</details>

## Etapa 6: el informe de la vivienda

Escribe `informe(circuitos)`, que recibe un diccionario `{nombre: (In, sección mínima, longitud)}` y devuelve `{nombre: (sección, motivo, caída en %, Icc mín. al final en A)}`, con la caída redondeada a dos decimales y la corriente a amperios. Pásale la vivienda de referencia, con las secciones mínimas de la ITC-BT-25 (no las que eligió el capítulo 7):

```py
VIVIENDA = {"C1": (10, 1.5, 22), "C2": (16, 2.5, 24), "C3": (25, 6, 12), "C4": (20, 4, 16),
            "C5": (16, 2.5, 18), "C6": (10, 1.5, 28), "C7": (16, 2.5, 30), "C8": (25, 6, 24),
            "C9": (25, 6, 30), "C10": (16, 2.5, 12)}
```

y compara con los capítulos 7 y 8. Todo debería coincidir salvo un circuito. ¿Cuál, y por qué? La figura muestra, con las secciones que elige la calculadora, qué fracción de su límite usa cada criterio: la caída y el calentamiento se reparten los circuitos, y el cortocircuito no se acerca en ninguno.

<details class="ej" markdown="1">
<summary>Pista: el circuito que no coincide</summary>

Tu calculadora aplica el 3 % a cada circuito, sin compensar con la derivación individual. El capítulo 7 aprovechó la compensación que permiten la ITC-BT-19 y la ITC-BT-25 en uno de ellos. Si quieres que la calculadora la tenga en cuenta, el límite de cada circuito pasa a ser 4,5 % menos la caída de la derivación; prueba qué cambia (y mira lo que ocurre con el C7, que el capítulo 7 subió a 4 mm² aunque compensando cumplía por seis milésimas).
</details>

![Tres columnas de barras horizontales, una fila por circuito de la vivienda de referencia con la sección que elige la calculadora (C6 en 2,5 milímetros cuadrados y C7 en 4), que muestran qué fracción de su límite usa cada criterio. Primera columna, calentamiento, la intensidad del automático entre la admisible: de 0,48 en el C6 a 0,76 en C2, C5 y C10. Segunda columna, la caída de tensión entre el 3 %: de 0,30 en el C3 a 0,93 en el C2. Tercera columna, cortocircuito, diez veces la intensidad del automático entre la corriente mínima al final: de 0,27 en C3 y C10 a 0,44 en C2 y C9. Ninguna barra llega al final de su caja. La más llena de cada fila es el criterio más cercano a decidir la sección: la caída en C1, C2, C6, C7 y C9 y el calentamiento en C3, C4, C5, C8 y C10; el cortocircuito no está cerca en ninguno.](figures/09-house-report.svg "Cuánto se aprovecha cada criterio en los circuitos de la vivienda")

## Para ir más allá

- **Compensación**: añade a `informe` un parámetro con la caída de la derivación individual y aplica el límite de 4,5 % total; deja que el usuario elija, circuito a circuito, si compensa.
- **Trifásico**: generaliza `elegir_seccion` para tres conductores cargados y la caída trifásica, y pruébala con el local comercial del capítulo 19.
- **Derivación individual**: añade la tabla D de la GUÍA-BT-19 (cables enterrados bajo tubo) y el método simplificado con γ, y comprueba que sale la derivación de 16 mm² del capítulo 7.
- **El I²t real**: sustituye la cota de la clase 3 por una curva de I²t frente a la corriente presunta, como las de los catálogos, y mira qué secciones deja de rechazar.
- **Tramos distintos**: un circuito puede atravesar sitios distintos (empotrado en la casa, en tubo por el desván a 50 °C junto a otro circuito). Generaliza `iz` a una lista de tramos y quédate con el mínimo, y comprueba con la avería del capítulo 6 que el C8 de 6 mm² deja de cumplir.
- **Una salida legible**: haz que `informe` escriba una tabla en texto con las tres fracciones de la figura y marque, en cada circuito, el criterio que más cerca está de su límite. Es la tabla que querrías ver en una memoria técnica antes de firmarla.
- **La longitud máxima**: escribe la función inversa, que para una sección y un automático dé la longitud máxima que cumple los tres criterios, y compárala con la fórmula de la GUÍA-BT-22 del capítulo 16.

## Solución

<details class="ej" markdown="1">
<summary>La calculadora completa</summary>

```python
import math

# --- Datos (capítulos 5 a 8) ---
SECCIONES = (1.5, 2.5, 4, 6, 10, 16, 25)
TABLA_A = {
    1.5: (11, 11.5, 13, 13.5, 15, 16, 16.5, 19, 20, 21, 24, None),
    2.5: (15, 16, 17.5, 18.5, 21, 22, 23, 26, 26.5, 29, 33, None),
    4: (20, 21, 23, 24, 27, 30, 31, 34, 36, 38, 45, None),
    6: (25, 27, 30, 32, 36, 37, 40, 44, 46, 49, 57, None),
    10: (34, 37, 40, 44, 50, 52, 54, 60, 65, 68, 76, None),
    16: (45, 49, 54, 59, 66, 70, 73, 81, 87, 91, 105, None),
    25: (59, 64, 70, 77, 84, 88, 95, 103, 110, 116, 123, 140),
}
COLUMNA = {
    ("A1", 2, "PVC"): 4, ("A1", 3, "PVC"): 3, ("A1", 2, "XLPE"): 7, ("A1", 3, "XLPE"): 6,
    ("B1", 2, "PVC"): 6, ("B1", 3, "PVC"): 5, ("B1", 2, "XLPE"): 10, ("B1", 3, "XLPE"): 8,
    ("C", 2, "PVC"): 8, ("C", 3, "PVC"): 6, ("C", 2, "XLPE"): 11, ("C", 3, "XLPE"): 9,
    ("E", 2, "PVC"): 9, ("E", 3, "PVC"): 7, ("E", 2, "XLPE"): 12, ("E", 3, "XLPE"): 10,
}
T_MAX = {"PVC": 70, "XLPE": 90}
K = {"PVC": 115, "XLPE": 143}
RHO = {20: 0.018, 70: 0.021, 90: 0.023}
R20 = {1.5: 13.30, 2.5: 7.98, 4: 4.95, 6: 3.30, 10: 1.91, 16: 1.21, 25: 0.78}
X_KM = 0.1
U0 = 400 / math.sqrt(3)
C = {"max": 1.10, "min": 0.95}
Z_CUADRO = {"max": complex(0.11180, 0.04345), "min": complex(0.14211, 0.04325)}
IM = {"B": 5, "C": 10, "D": 20}
I2T_CLASE3_4500 = {"B": ((16, 25000), (32, 32000), (40, 38400), (63, 48000)),
                   "C": ((16, 28000), (32, 37000), (40, 45000), (63, 55000))}


class SinDatos(ValueError):
    pass


# --- Etapa 1 ---
def iz(seccion, metodo, cargados=2, aislamiento="PVC", ambiente=40, agrupamiento=1.0):
    clave = (metodo, cargados, aislamiento)
    if clave not in COLUMNA or seccion not in TABLA_A:
        raise SinDatos(clave)
    valor = TABLA_A[seccion][COLUMNA[clave] - 2]
    if valor is None:
        raise SinDatos(clave)
    t = T_MAX[aislamiento]
    return valor * math.sqrt((t - ambiente) / (t - 40)) * agrupamiento


# --- Etapa 2 ---
def caida_pct(i, longitud, seccion, theta=70, trifasica=False, cos_phi=1.0, x_km=0.0):
    r = RHO[theta] * longitud / seccion
    x = x_km * longitud / 1000
    sen_phi = math.sqrt(1 - cos_phi**2)
    por_fase = i * (r * cos_phi + x * sen_phi)
    if trifasica:
        return math.sqrt(3) * por_fase / 400 * 100
    return 2 * por_fase / 230 * 100


# --- Etapa 3 ---
def bucle(z_origen, seccion, longitud, theta):
    r = R20[seccion] / 1000 * longitud * (1 + 0.00393 * (theta - 20))
    return z_origen + complex(2 * r, 2 * X_KM / 1000 * longitud)


def icc(z, caso):
    return C[caso] * U0 / abs(z)


def icc_extremos(seccion, longitud, aislamiento="PVC"):
    """(Icc máxima al principio, Icc mínima al final) de un circuito que sale del cuadro."""
    maxima = icc(Z_CUADRO["max"], "max")
    minima = icc(bucle(Z_CUADRO["min"], seccion, longitud, T_MAX[aislamiento]), "min")
    return maxima, minima


# --- Etapa 4 ---
def i2t_aparato(curva, i_n, icc_max, poder_corte=4500):
    if curva not in I2T_CLASE3_4500 or icc_max > poder_corte:
        raise SinDatos((curva, icc_max))
    for tope, valor in I2T_CLASE3_4500[curva]:
        if i_n <= tope:
            return valor
    raise SinDatos(i_n)


def cortocircuito_ok(seccion, longitud, i_n, curva="C", aislamiento="PVC"):
    maxima, minima = icc_extremos(seccion, longitud, aislamiento)
    magnetico = minima > IM[curva] * i_n
    if curva == "D":
        return magnetico
    return magnetico and i2t_aparato(curva, i_n, maxima) <= (K[aislamiento] * seccion) ** 2


# --- Etapa 5 ---
def elegir_seccion(i_n, longitud, metodo="B1", limite_caida=3.0, curva="C", minima=1.5,
                   aislamiento="PVC", ambiente=40, agrupamiento=1.0):
    motivo = "mínima"
    for s in SECCIONES:
        if s < minima:
            continue
        if iz(s, metodo, 2, aislamiento, ambiente, agrupamiento) < i_n:
            motivo = "calentamiento"
        elif caida_pct(i_n, longitud, s, T_MAX[aislamiento]) > limite_caida:
            motivo = "caída"
        elif not cortocircuito_ok(s, longitud, i_n, curva, aislamiento):
            motivo = "cortocircuito"
        else:
            return s, motivo
    raise SinDatos((i_n, longitud))


# --- Etapa 6 ---
def informe(circuitos):
    filas = {}
    for nombre, (i_n, minima, longitud) in circuitos.items():
        s, motivo = elegir_seccion(i_n, longitud, minima=minima)
        filas[nombre] = (s, motivo, round(caida_pct(i_n, longitud, s), 2),
                         round(icc_extremos(s, longitud)[1]))
    return filas


VIVIENDA = {"C1": (10, 1.5, 22), "C2": (16, 2.5, 24), "C3": (25, 6, 12), "C4": (20, 4, 16),
            "C5": (16, 2.5, 18), "C6": (10, 1.5, 28), "C7": (16, 2.5, 30), "C8": (25, 6, 24),
            "C9": (25, 6, 30), "C10": (16, 2.5, 12)}

print(comprobar(iz, caida_pct, icc_extremos, cortocircuito_ok, elegir_seccion, informe, VIVIENDA))  # => todas las pruebas superadas
```

</details>

Detalles que merece la pena mirar:

- **Los datos están separados del cálculo.** La tabla A y su diccionario de columnas son literalmente las del capítulo 6; si cambiara la norma (la UNE-HD 60364-5-52 tiene valores algo distintos), se cambian esas líneas y nada más. Igual con los límites de la clase 3: si tienes la curva del fabricante, sustituyes `i2t_aparato` y el resto no se entera.
- **Cada función lanza un error cuando no sabe.** Un método que no está en la tabla, una corriente de cortocircuito por encima del poder de corte para el que valen los límites de la clase 3, una sección que no llega: en lugar de devolver un número inventado, el programa se para. Un cálculo de seguridad que devuelve 0 o `None` en silencio acaba en una memoria aprobada con un hueco.
- **Las pruebas usan tolerancias pequeñas, no redondeos.** Comprobar `round(x, 2) == 2.19` falla por un problema de redondeo en el último decimal y oculta errores de un 0,4 %; `abs(x - 2.19) <= 0.005` dice exactamente lo que se exige. En las corrientes de cortocircuito la tolerancia es de un amperio: suficiente para detectar un factor c o una temperatura equivocados, que mueven el resultado un 5 % o más.
- **Una temperatura distinta para cada cosa.** La caída se calcula con la resistividad a 70 °C (PVC), el máximo de cortocircuito con los conductores a 20 °C y el mínimo a 70 °C. No hay una «resistencia del cable»: hay una por pregunta, y confundirlas es el error del ejercicio 3 del capítulo 7 y del 3 del capítulo 8.
- **El informe reproduce los capítulos 7 y 8, salvo el C6.** Con el 3 % estricto, el C6 sube a 2,5 mm² (2,05 % de caída); el capítulo 7 lo dejó en 1,5 mm² compensando con la derivación individual. Las dos soluciones son reglamentarias; la calculadora toma la conservadora porque no sabe nada de la derivación. El C7 sale en 4 mm² por caída, como en el capítulo 7.
- **Casi todo lo decide la sección mínima.** En una vivienda, las secciones mínimas de la ITC-BT-25 tienen margen en calentamiento y en cortocircuito; solo la caída de tensión de los circuitos largos obliga a subir. En un local con curvas D o en una nave con líneas largas, el cortocircuito empieza a mandar: es la prueba de la etapa 5 con un D25 a 40 m, que pide 10 mm² cuando por caída bastaban 4.
- **La I²t es la condición que menos margen deja en 1,5 mm².** Un C10 o un C16 de clase 3 y 4,5 kA dejan pasar como mucho 28.000 A²s, y un conductor de 1,5 mm² con PVC aguanta 29.756: un 6 % de margen. Con un C20 (37.000 A²s), ya no. Por eso la tabla de la ITC-BT-25 pone los circuitos de 1,5 mm² con automáticos de 10 A, y por eso conviene que la marca de la clase 3 esté en los automáticos.
