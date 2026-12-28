# La recarga del vehículo eléctrico

Un coche eléctrico enchufado en casa es, con diferencia, la carga más grande de la vivienda: 7,4 kW durante cuatro o cinco horas seguidas, casi lo mismo que toda la previsión de una vivienda con electrificación elevada. Y no es una carga cualquiera. Dentro del coche hay un cargador con un rectificador que puede fugar corriente continua a tierra, la corriente que pide la decide el propio coche según lo que le diga la estación, y suele coincidir con la cena, la calefacción y la hora punta de la red. Por eso el REBT le dedica una instrucción entera, la ITC-BT-52, y no la deja como un enchufe más.

Al terminar sabrás qué distingue los cuatro modos de carga, cómo se entienden estación y coche por un solo hilo, qué esquema toca en una unifamiliar, por qué la previsión cuenta el coche entero, cómo se dimensiona el C13 de la vivienda de referencia y su diferencial, y cómo la gestión dinámica evita subir la potencia contratada.

!!! nota "Calcular no es instalar"
    Como en todo el libro: aquí se calcula y se entiende. El punto de recarga lo instala una empresa instaladora habilitada, que firma la memoria técnica o el proyecto (capítulo 2). Nada de este capítulo te pide abrir el cuadro ni tocar una estación.

## Los cuatro modos de carga

La ITC-BT-52 (añadida al REBT por el Real Decreto 1053/2014; texto consolidado del BOE, BOE-A-2002-18099, consultado el 28 de diciembre de 2026) clasifica la recarga por **quién controla la corriente** y dónde está la protección de las personas. Sus definiciones, en el apartado 2:

| Modo | Conexión | Límite | Control piloto y protección |
|---|---|---|---|
| **1** | Toma de corriente normalizada, sin nada más | 16 A, 250 V monofásica o 480 V trifásica | Ninguno: solo conductores activos y de protección |
| **2** | Toma normalizada, con una caja de control en el cable | 32 A | Función de control piloto y diferencial en la caja del cable o en la clavija |
| **3** | Directa, a un **SAVE** (sistema de alimentación específico del vehículo eléctrico) fijo | La del SAVE | El control piloto se amplía al sistema de control del SAVE, conectado permanentemente a la instalación |
| **4** | Indirecta, a un SAVE con cargador externo (alterna → continua) | La del SAVE | Como el modo 3; la conversión está fuera del coche |

El modo 1 es «enchufar el coche a un enchufe»: nadie sabe qué hay al otro lado, ni el coche cuánta corriente aguanta la instalación ni la instalación si el cable está entero. El modo 2 es el cargador de emergencia que viene con muchos coches: la caja del cable limita la corriente y protege, pero la toma de la pared sigue siendo una toma doméstica. La ITC-BT-52 (apartado 6.3) es explícita con ella: una toma de la UNE 20315 (el «schuko») para recarga lleva un automático de 10 A, o de 16 A solo si el fabricante de la base garantiza que aguanta recargas diarias de ocho horas a 16 A.

En una vivienda, lo normal es el **modo 3**: un SAVE fijo en la pared (la «wallbox») con base o manguera del **tipo 2**, que la instrucción exige (apartado 5.4) para potencias de más de 3,7 kW y hasta 22 kW. El modo 4 es la carga rápida en continua de las estaciones de servicio; siempre necesita proyecto (ITC-BT-04, capítulo 2).

## El control piloto: el coche pide y la estación permite

¿Cómo sabe un SAVE que hay un coche enchufado, y cómo sabe el coche cuánta corriente puede pedir? Por un conductor más del conector, el de **control piloto** (CP), referido al de protección. Lo que sigue no sale del texto de la IEC 61851-1, que es de pago, sino de dos fuentes públicas que coinciden: la nota de aplicación de Typhoon HIL «Electric vehicle charging according to standard IEC62196 – mode 3» y el artículo «Understanding U.S. and European standards for electric-vehicle charging» de *Electronic Design*.

La estación pone en el hilo +12 V a través de una resistencia. Al enchufar, el coche conecta entre el piloto y tierra una resistencia (2,7 kΩ en la nota de aplicación, 2,74 kΩ en el artículo, detrás de un diodo), y la tensión cae: la estación sabe que hay un coche. Entonces empieza a generar una onda cuadrada de **1 kHz entre +12 y −12 V**, cuyo **ciclo de trabajo** dice cuánta corriente puede tomar el coche. Cuando el coche quiere cargar, añade en paralelo otra resistencia de 1,3 kΩ y la tensión cae otra vez: la estación cierra su contactor. El diodo del coche hace que el semiciclo negativo se quede en −12 V, y así la estación distingue un coche de verdad de un cortocircuito del piloto.

Con 1 kΩ en la estación, que es el valor que reproduce los 8,8 V y 5,6 V de la nota de aplicación, el divisor se calcula así:

```python
R_ESTACION, R_CONECTADO, R_CARGA = 1000.0, 2700.0, 1300.0   # Ω (nota de aplicación de Typhoon HIL)


def tension_cp(estado, v=12.0):
    """Semiciclo positivo del piloto: A sin coche, B coche conectado, C coche pidiendo carga."""
    if estado == "A":
        return v
    r = R_CONECTADO if estado == "B" else R_CONECTADO * R_CARGA / (R_CONECTADO + R_CARGA)
    return v * r / (R_ESTACION + r)


print([round(tension_cp(e), 1) for e in "ABC"])  # => [12.0, 8.8, 5.6]
```

Con el diodo y 2,74 kΩ, el artículo da los valores redondos de 9 y 6 V; la estación no necesita precisión, porque compara con umbrales entre esos niveles.

La corriente máxima la marca el ciclo de trabajo. La nota de aplicación da la relación **Imax = 0,6 · D**, con D en tanto por ciento: con un 50 % el coche puede tomar 30 A. Y el cable dice lo suyo: entre el contacto de proximidad (PP) y tierra, dentro del conector, hay una resistencia que codifica la corriente que aguanta el cable (tabla 1 de la misma nota). El coche obedece al menor de todos los límites:

```python
CABLE_PP = {1500: 13, 680: 20, 220: 32, 100: 63}   # Ω en el conector → A que aguanta el cable


def corriente_maxima(ciclo):
    return 0.6 * ciclo


def ciclo_para(corriente):
    return round(corriente / 0.6, 1)


def limite_coche(ciclo, r_pp, cargador_coche):
    return min(corriente_maxima(ciclo), CABLE_PP[r_pp], cargador_coche)


print(corriente_maxima(50), ciclo_para(32), ciclo_para(16))  # => 30.0 53.3 26.7
print(limite_coche(ciclo_para(32), 680, 32))  # => 20
```

Con la estación ofreciendo 32 A pero un cable de 20 A (680 Ω), el coche se queda en 20 A. Aquí está la clave de todo lo que viene después: **la corriente de la recarga se ajusta con una señal, sin tocar el circuito de potencia**. Eso es lo que permite la gestión dinámica del final del capítulo.

![Gráfica de la tensión del hilo de control piloto frente al tiempo, de 0 a 6 ms, entre −14 y 14 V, con una línea de referencia en 0 V. Se distinguen tres tramos separados por líneas verticales discontinuas. En el estado A, sin coche, la tensión es una línea continua en +12 V. En el estado B, coche conectado, la estación genera una onda cuadrada de 1 kHz con un ciclo de trabajo del 53 %, que en el semiciclo positivo baja a 8,8 V por la resistencia del coche y en el negativo llega a −12 V. En el estado C, coche cargando, la misma onda tiene el semiciclo positivo en 5,6 V. Un rótulo indica que el 53 % de ciclo de trabajo equivale a 32 A.](figures/23-control-pilot.svg "El hilo de control piloto: la tensión dice en qué estado está el coche y el ciclo de trabajo, cuánta corriente puede pedir")

## Dónde se conecta: los esquemas de la ITC-BT-52

El apartado 3 de la instrucción da cuatro familias de esquemas de instalación, pensadas sobre todo para los garajes de los edificios:

| Esquema | Qué es | Dónde se usa |
|---|---|---|
| **1** (1a, 1b, 1c) | Colectivo o troncal, con un contador principal en el origen de la instalación de recarga | Garajes comunitarios: un circuito de recarga para varias plazas |
| **2** | Individual, con un contador común para la vivienda y la estación | Cada vecino desde su contador, con un circuito propio hasta su plaza |
| **3** (3a, 3b) | Individual, con un contador para cada estación | Un suministro aparte para el coche |
| **4** (4a, 4b) | Circuito o circuitos adicionales desde la instalación existente | **4a**: un circuito más del cuadro de la vivienda; 4b, desde los servicios generales del garaje |

Para la vivienda de referencia no hay que elegir: el apartado 3.1 dice que en las unifamiliares nuevas con aparcamiento «se instalará un circuito exclusivo para la recarga de vehículo eléctrico», que se llama **C13** en la nomenclatura de la ITC-BT-25 y que «seguirá el esquema de instalación 4a». Las instalaciones existentes a las que se añade una estación siguen lo mismo. La Guía Técnica de la ITC-BT-52 (edición de septiembre de 2024, revisión 2) añade que en las unifamiliares nuevas el C13 queda **totalmente instalado**, con el punto de recarga incluido, y no solo la preinstalación.

El C13 puede ser monofásico o trifásico, con uno de los escalones de la tabla 1 de la instrucción:

| Tensión | Automático en el origen | Potencia instalada | Estaciones por circuito |
|---|---|---|---|
| 230 V | 10 / 16 / 20 / 32 / 40 A | 2.300 / 3.680 / 4.600 / 7.360 / 9.200 W | 1 |
| 230/400 V | 16 / 20 / 32 / 40 A | 11.085 / 13.856 / 22.170 / 27.713 W | de 1 a 3 / 4 / 6 / 8 |

Los C13 monofásicos no pueden pasar de 9.200 W, «para evitar desequilibrios en la red eléctrica». La estación de la vivienda, de 7,4 kW (32 A, modo 3), corresponde al escalón de 7.360 W.

## La previsión: un factor de simultaneidad de 1

En un garaje comunitario la ITC-BT-52 admite que no todos los coches carguen a la vez: con un **sistema de protección de la línea general de alimentación** (SPL), que baja la potencia de la recarga cuando la LGA se acerca a su límite, la recarga entra en la previsión del edificio multiplicada por 0,3 (apartado 4.1). En el esquema 4 no hay rebaja: «la previsión de cargas se realizará considerando un factor de simultaneidad de las cargas del vehículo eléctrico con el resto de circuitos de la instalación igual a 1,0» (apartado 4.3). La Guía lo remacha para la unifamiliar con esquema 4a: en las existentes, la potencia de la recarga se suma con factor 1.

En la vivienda de referencia la cuenta no deja sitio a la duda:

```python
import math

U0, U = 230.0, 400.0
ESCALONES_MONO = {25: 5750, 32: 7360, 40: 9200, 50: 11500, 63: 14490}   # A → W (GUÍA-BT-10)
p_vivienda, p_c13 = 9200, 7360
p_total = p_vivienda + 1.0 * p_c13
print(p_total, p_total > max(ESCALONES_MONO.values()))  # => 16560.0 True


def iga_trifasico(p, calibres=(16, 20, 25, 32, 40, 50, 63)):
    return next(i for i in calibres if math.sqrt(3) * U * i >= p)


i3 = iga_trifasico(p_total)
print(i3, round(math.sqrt(3) * U * i3))  # => 25 17321
print(p_vivienda + 3680, p_vivienda + 3680 <= ESCALONES_MONO[63])  # => 12880 True
```

Con la estación de 7,4 kW, la previsión sube a **16.560 W**, más que el escalón monofásico más alto (63 A, 14.490 W; capítulo 4). Hay tres salidas, y ninguna es gratis:

- **Pasar a trifásica**: un IGA de 25 A a 400 V da 17.321 W. Cambian la acometida, la caja de protección y medida y el contador, y obliga a repartir los circuitos entre fases.
- **Bajar el C13 a 16 A** (3.680 W): la previsión queda en 12.880 W, que cabe en monofásica con un IGA de 63 A. El coche tarda el doble en cargar.
- **Mantener la vivienda en 9.200 W y meter el coche dentro**, con un gestor que nunca deje pasar de 40 A. Es tentador, pero el apartado 4.3 no lo admite: el gestor limita la potencia que se **consume**, no la que la instalación tiene que poder **llevar**.

Incluso la salida monofásica cambia la instalación de enlace: según la norma NRZ103 de e-distribución (la de la red de referencia, capítulo 3), una CPM monofásica lleva fusibles de 63 A hasta 9,20 kW y de 100 A de 10,35 a 14,49 kW. La decisión para la vivienda la toma el capítulo 27, junto con el inversor del capítulo 22, porque el artículo 12.2 del RD 1699/2011 liga las dos cosas: si el consumo es trifásico, la generación de red interior también.

## El circuito C13

Este capítulo dimensiona la opción de 32 A, la estación de 7,4 kW tal cual; el capítulo 27 acaba eligiendo la de 16 A con gestión dinámica y rehace el circuito con ella. El circuito sale del cuadro general de la vivienda y va al garaje, a 15 m (el mismo recorrido que el del inversor del capítulo 22). Lo que pide la ITC-BT-52:

- **Sección y caída** (apartado 5, requisitos generales): cobre de al menos 2,5 mm² y una caída de tensión de como mucho el **5 %** «desde su origen hasta el punto de recarga». La ITC-BT-19 pide el 3 % en los circuitos interiores de una vivienda; el libro comprueba el 3 %, el más exigente, y el capítulo 27 lo discute.
- **Sobreintensidades** (6.3): protección omnipolar, **curva C**, según la ITC-BT-22, de cada punto de conexión.
- **Contactos indirectos** (6.1): conductor de protección siempre, toma de tierra, y un **diferencial de 30 mA por punto de conexión**, de clase A como mínimo, que puede estar en el cuadro o dentro del SAVE.

Con el automático de 32 A, el cable de 6 mm² en el método B1 (dos conductores de PVC bajo tubo empotrado) admite 36 A (tabla A de la GUÍA-BT-19, capítulo 6); falta ver la caída con la corriente del automático y la resistividad a 70 °C (capítulo 7), y que la falta más débil, al final del circuito, haga disparar el magnetotérmico (capítulo 8):

```python
RHO_70 = 0.021                                   # Ω·mm²/m (GUÍA-BT-ANEXO 2)
IZ_B1_PVC2 = {2.5: 21, 4: 27, 6: 36, 10: 50}     # A (GUÍA-BT-19, tabla A, columna 6)


def caida(largo, seccion, corriente):
    return 2 * largo * RHO_70 * corriente / seccion / U0 * 100


def seccion_c13(i_n, largo, limite=3.0):
    """Menor sección con Iz ≥ In y caída ≤ límite, con la caída que da."""
    for s in sorted(IZ_B1_PVC2):
        if IZ_B1_PVC2[s] >= i_n and caida(largo, s, i_n) <= limite:
            return s, round(caida(largo, s, i_n), 2)


print(seccion_c13(32, 15), seccion_c13(32, 35))  # => (6, 1.46) (10, 2.05)

def bucle_cobre(s, metros, theta, r20_km):
    """Fase + neutro de un tramo de cobre, en Ω, a theta °C (como en el capítulo 8)."""
    r = r20_km / 1000 * metros * (1 + 0.00393 * (theta - 20))
    return complex(2 * r, 2 * 0.1 / 1000 * metros)


z_cuadro = complex(0.08039, 0.03925) + bucle_cobre(16, 20, 90, 1.21)  # red mínima + DI
z_c13 = z_cuadro + bucle_cobre(6, 15, 70, 3.30)                       # + C13 6 mm²
icc_min = 0.95 * (400 / math.sqrt(3)) / abs(z_c13)
print(round(0.95 * (400 / math.sqrt(3)) / abs(z_cuadro)), round(icc_min))  # => 1477 829
```

El C13 a 15 m va en **6 mm²** con una caída del 1,46 %; si el garaje estuviera a 35 m, haría falta 10 mm². El mínimo sale con las hipótesis del capítulo 8 (red mínima, c = 0,95, derivación individual a 90 °C y circuito a 70 °C), que reproducen sus 1.477 A en el cuadro general: al final del C13, 829 A, que superan con mucho los 320 A que garantizan el disparo magnético de un C32 (10 · In, capítulo 15).

Un detalle que la ITC-BT-52 escribe a propósito (6.3): en modo 3, el automático del circuito puede ser **mayor** que la suma de lo que dan los puntos de conexión, porque la señal del piloto tiene tolerancia, la estación tiene su propio consumo y la temperatura del cuadro afecta al automático; la referencia es la documentación del fabricante de la estación. Si se sube a 40 A, el cable sube también: IB ≤ In ≤ Iz (capítulo 16) sigue mandando.

El cuadro de la vivienda con el C13 queda así:

![Esquema unifilar vertical de la vivienda con la recarga. Arriba, la red de baja tensión llega a la caja de protección y medida, con fusibles de 63 A, el protector contra sobretensiones transitorias que pide la Guía y el contador; a su salida, en la derivación individual, la sonda de corriente del gestor de carga. La DI baja al interruptor general automático y al embarrado del cuadro general de mando y protección. Del embarrado salen tres ramas: el diferencial ID1 de 40 A y 30 mA con los circuitos C1 a C5; el ID2 de 40 A y 30 mA con C6 a C10; y el circuito C13, con un magnetotérmico de 32 A curva C, un diferencial de 30 mA de tipo A (el RDC-DD de 6 mA de continua va dentro del SAVE) y un cable de 6 mm² y 15 m hasta el SAVE de 7,4 kW en modo 3. Una línea discontinua une la sonda con el SAVE: es la consigna del gestor de carga.](figures/23-ev-house-oneline.svg "La vivienda con el circuito C13: esquema 4a, con su diferencial exclusivo y la sonda del gestor en la derivación individual")

El esquema muestra solo cómo se engancha el C13. La instalación de enlace que dibuja (fusibles de 63 A, ID de 40 A) es todavía la de 9.200 W, y ya se ha visto que con la recarga de 32 A no basta: el capítulo 27 la rehace.

## El diferencial y la corriente continua

¿Por qué no basta un diferencial cualquiera? El cargador que va dentro del coche rectifica la red y, si se estropea su aislamiento por el lado de continua, la corriente de defecto que vuelve por tierra puede llevar **componente continua**. Un diferencial de tipo AC solo garantiza el disparo con corrientes alternas senoidales; uno de tipo A añade las continuas pulsantes (media onda) y aguanta una continua lisa superpuesta de hasta 6 mA (capítulo 12). Por encima de eso, la continua lisa magnetiza el núcleo del toroide, lo lleva hacia la saturación, y el diferencial deja de ver bien la alterna: puede no disparar con una falta que sí debería cortar. Y si la recarga comparte diferencial, el cegado deja sin protección también a otros circuitos.

Aquí conviene separar tres capas. **Lo que obliga el reglamento**: la ITC-BT-52 (6.1, comprobado en el BOE) pide un diferencial por punto de conexión, de 30 mA como máximo y «de clase A»; no dice nada de la continua lisa. **Lo que recomienda la Guía Técnica**, que no es vinculante: cuando la estación tiene una base o un conector de la serie EN 62196 (el tipo 2 del modo 3), cita la norma de instalación UNE-HD 60364-7-722, que pide medidas contra las fugas con componente continua salvo que ya las traiga la estación. Las dos opciones que recoge, por punto de conexión:

- un **diferencial de tipo B**, que detecta también la continua lisa, o
- un **diferencial de tipo A y un RDC-DD** (dispositivo de detección de corriente diferencial continua, IEC 62955) que desconecte la alimentación con más de **6 mA** de continua.

Y **lo que dice el fabricante del equipo**: muchos SAVE domésticos llevan el RDC-DD de 6 mA integrado, conforme a su norma de producto, y su manual indica qué diferencial poner aguas arriba. Si el SAVE lo trae, en el cuadro basta el tipo A de 30 mA que pide el reglamento; si no, tipo B. Por eso en el esquema el C13 tiene su propio diferencial y no cuelga de ID1 ni de ID2. Y por la misma razón, si esos dos diferenciales de la vivienda fueran de tipo AC, como en muchas instalaciones antiguas, el coche no debe colgar de ellos.

## Sobretensiones: temporales y transitorias

El apartado 6.4 pide proteger **todos los circuitos** de la instalación de recarga contra los dos tipos de sobretensión (capítulo 18):

- **Temporales**, de segundos o minutos: la típica es la rotura del neutro en una red trifásica con cargas monofásicas, que pone en una fase casi la tensión entre fases (el capítulo 26 la calcula). Los protectores tienen que estar previstos para hasta **440 V** entre fase y neutro y, en ese caso, la Guía remite a la UNE-EN 50550; pueden ir en el circuito de recarga, junto a la estación o dentro de ella.
- **Transitorias**, de microsegundos (rayos, maniobras): el protector va cerca del origen de la instalación. La Guía pide, en las viviendas unifamiliares, una caja de protección y medida que **incorpore un protector contra sobretensiones transitorias antes del contador**, y recomienda que sea de tipo 1; si la estación está lejos, puede hacer falta otro coordinado junto a ella.

La Guía pide además reservar en la caja de protección y medida un espacio para un **filtro PLC** después del contador: la electrónica de los cargadores puede meter ruido en la banda en la que los contadores de telegestión se comunican por la propia red, y estropear la lectura de los vecinos.

## La potencia contratada y la gestión dinámica

La previsión dimensiona la instalación; la **potencia contratada** es lo que pagas cada mes y lo que vigila el contador, que corta si te pasas (capítulo 3). La vivienda de referencia tiene 6,9 kW contratados (30 A), el ejemplo del capítulo 4. Si el coche se enchufa al llegar a casa, a las 19:00, y pide 32 A durante toda la cena, el contador corta. ¿Hay que contratar 14 kW para cargar un coche?

No, si el SAVE tiene **gestión dinámica de la potencia**: una sonda en la derivación individual (en el esquema, a la salida del contador) mide la corriente de toda la casa, y el SAVE baja el ciclo de trabajo del piloto para que la suma no pase de un límite, con un margen. Es un lazo de control como el antivertido del capítulo 22, con la señal al revés: aquí lo que se limita es lo que entra. Por debajo de un mínimo, la carga se pausa; el modelo usa 6 A, el mínimo habitual de estos equipos (compruébalo en la hoja de cada cargador).

Un modelo de una noche de enero, minuto a minuto, con un perfil **sintético** de la casa (bomba de calor hasta las 23:00 y desde las 6:00, horno y placa en la cena, lavavajillas a las 22:00) y un coche que llega a las 19:00 y necesita 30 kWh:

```python
def casa_enero(h):
    """Consumo de la vivienda en kW una noche de enero (perfil sintético); h de 18 a 32 (= 8:00)."""
    p = 0.35                           # fondo: frigorífico, standby, luces
    if h < 23 or h >= 30:
        p += 2.6                       # bomba de calor
    if 20 <= h < 20.75:
        p += 3.0                       # horno
    if 20.75 <= h < 21.5:
        p += 2.0                       # placa de inducción
    if 22 <= h < 23.5:
        p += 1.9                       # lavavajillas
    return p


def noche(limite=None, llegada=19.0, energia=30.0, i_max=32.0, i_min=6.0, margen=1.0):
    """De 18:00 a 8:00: (kWh entregados, corriente máxima en la DI en A, hora de fin)."""
    entregada, pico, fin = 0.0, 0.0, None
    for minuto in range(14 * 60):
        h = 18 + minuto / 60
        i_casa = casa_enero(h) * 1000 / U0
        i_ve = 0.0
        if h >= llegada and entregada < energia:
            i_ve = i_max if limite is None else min(i_max, limite - margen - i_casa)
            if i_ve < i_min:
                i_ve = 0.0             # por debajo del mínimo del cargador, pausa
        entregada += i_ve * U0 / 1000 / 60
        if fin is None and entregada >= energia:
            fin = h
        pico = max(pico, i_casa + i_ve)
    return round(entregada, 1), round(pico, 1), fin


def reloj(h):
    minutos = round(h * 60) % (24 * 60)
    return f"{minutos // 60:02d}:{minutos % 60:02d}"


e, pico, fin = noche()
print(e, pico, reloj(fin))  # => 30.1 57.9 23:04
e, pico, fin = noche(limite=30)
print(e, pico, reloj(fin))  # => 30.1 29.0 02:31
```

Sin gestión, el coche termina a las 23:04, pero a las 20:00 la derivación individual lleva **57,9 A**: el contador corta con 30 A contratados y lo haría también con 40 A. Con gestión y el límite en los 30 A contratados, la corriente no pasa de 29 A (el límite menos el margen), y el coche termina a las 2:31. Durante la cena la carga se pausa sola, y nadie se entera.

![Gráfica de la corriente en la derivación individual frente a la hora, de las 18:00 a las 8:00, entre 0 y 60 A. Una línea horizontal marca el límite de 30 A de la potencia contratada. El área inferior, en amarillo, es la corriente de la casa: unos 13 A con la bomba de calor hasta las 23:00, con un pico de casi 26 A con el horno a las 20:00, y 1,5 A de madrugada. Encima, en azul, la corriente del coche con gestión: llena el hueco hasta 29 A desde las 19:00, desaparece durante la cena y termina a las 2:31. En trazo discontinuo, la corriente total sin gestión: la casa más 32 A desde las 19:00, con un pico de 57,9 A a las 20:00, muy por encima del límite, que termina a las 23:04.](figures/23-dynamic-load.svg "Una noche de enero: con gestión dinámica, el coche rellena lo que deja la casa sin pasar de la potencia contratada")

Fíjate en lo que el gestor **no** cambia. La derivación individual tiene que seguir pudiendo llevar la casa más el coche, porque si la sonda falla o se desconecta, el SAVE puede volver a pedir 32 A: por eso la ITC-BT-52 no deja que el gestor rebaje la previsión, y por eso un buen SAVE, como el antivertido del capítulo 22, se pone en su mínimo (o se para) cuando pierde la comunicación con la sonda.

## Con el ordenador

¿Qué es mejor, la gestión dinámica o programar el coche para que empiece a medianoche, cuando la casa ya casi no consume? Con el mismo modelo, las dos cosas y la combinación, con los 30 A contratados:

```python
for nombre, opciones in (("programado a las 0:00", {"llegada": 24.0}),
                         ("gestión desde las 19:00", {"limite": 30}),
                         ("programado y con gestión", {"llegada": 24.0, "limite": 30})):
    e, pico, fin = noche(**opciones)
    print(nombre, e, pico, reloj(fin))
```

```text
programado a las 0:00 30.1 33.5 04:04
gestión desde las 19:00 30.1 29.0 02:31
programado y con gestión 30.0 29.0 04:44
```

Programar a medianoche resuelve la cena, pero no basta: a las 0:00 la casa todavía tiene 1,5 A de fondo, y con el coche a 32 A son 33,5 A, por encima de los 30 A contratados. La gestión dinámica es la única de las tres que garantiza el límite pase lo que pase en la casa; programar la hora sirve para cargar en el periodo más barato de la tarifa, y lo sensato es combinar las dos.

Lo que ninguna de las tres cambia es la previsión: la DI, el IGA y la caja de protección y medida se dimensionan para los 16.560 W de la casa más el coche.

## Avería

**Salta la luz a la hora de la cena.** La vivienda de referencia, con 6,9 kW contratados (30 A) y un SAVE de 7,4 kW con gestión dinámica recién instalado. Las noches en que el coche se enchufa al llegar, a eso de las 20:00 el contador corta; con el coche desenchufado no pasa nunca. La aplicación del SAVE muestra que la gestión está activada, con un límite de 30 A, y que durante la cena el coche estaba cargando a 29 A. En la foto del cuadro que manda el instalador se ve la sonda: abraza el cable de salida del magnetotérmico del C13.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La sonda está en el sitio equivocado. Abrazando el cable del C13, mide la corriente del propio coche, no la de la casa: el gestor «cree» que la vivienda no consume nada y le deja al coche todo el límite.

```python
def pico_sonda_en_c13(limite=30, llegada=19.0, energia=30.0, i_max=32.0, margen=1.0):
    """El gestor solo ve la corriente del coche: la de la casa le es invisible."""
    entregada, pico = 0.0, 0.0
    for minuto in range(14 * 60):
        h = 18 + minuto / 60
        i_casa = casa_enero(h) * 1000 / U0
        cargando = h >= llegada and entregada < energia
        i_ve = min(i_max, limite - margen) if cargando else 0.0
        entregada += i_ve * U0 / 1000 / 60
        pico = max(pico, i_casa + i_ve)
    return round(pico, 1)


print(pico_sonda_en_c13())  # => 54.9
```

El coche carga a 29 A (el límite menos el margen, que el gestor sí aplica), pero la casa añade sus 26 A del horno y la bomba de calor: 54,9 A en la derivación individual, y el contador corta.

La sonda tiene que medir **todo** lo que pasa por el contador: en la derivación individual, a la salida del contador o antes del IGA, como en el unifilar del capítulo. Si la vivienda tuviera además el autoconsumo del capítulo 22, la sonda tendría que estar aguas arriba del punto donde entra el inversor, para medir el intercambio neto con la red; muchas instalaciones comparten una sola sonda entre el inversor y el SAVE.

Lo que no lo arregla: bajar el límite del gestor a 20 A (sigue sin ver la casa: 19 A del coche más 26 A de la casa son 45 A) o subir la potencia contratada para tapar el error (con 9,2 kW, 40 A, el contador seguiría cortando con 54,9 A).
</details>

## Resumen

- La ITC-BT-52 distingue cuatro modos de carga por quién controla la corriente: modo 1 (toma normal, sin control), 2 (caja de control en el cable), 3 (SAVE fijo con control piloto; el de las viviendas, con tipo 2 entre 3,7 y 22 kW) y 4 (cargador de continua externo, siempre con proyecto).
- El control piloto es un hilo con ±12 V a 1 kHz: la tensión del semiciclo positivo dice si hay coche (8,8–9 V) y si pide carga (5,6–6 V); el ciclo de trabajo, la corriente máxima (0,6 A por punto de ciclo según fuentes públicas: 53 % = 32 A). La resistencia del contacto PP dice lo que aguanta el cable.
- En una unifamiliar, el C13 sigue el esquema 4a, con uno de los escalones de la tabla 1 (monofásico hasta 9.200 W), y en las viviendas nuevas queda instalado del todo.
- En el esquema 4 la recarga se suma a la previsión con simultaneidad 1: la vivienda de referencia pasa de 9.200 a 16.560 W, más que los 14.490 W del mayor escalón monofásico. Trifásica, un C13 más pequeño o ambas cosas: lo decide el capítulo 27.
- El C13 de 32 A a 15 m va en 6 mm² (36 A en B1, caída del 1,46 %), con automático de curva C y diferencial propio de 30 mA de clase A; el reglamento no pide más; la Guía, siguiendo la UNE-HD 60364-7-722, recomienda tipo B o tipo A con RDC-DD de 6 mA de continua (que traen muchos SAVE).
- Protección contra sobretensiones temporales (hasta 440 V F-N) y transitorias (en la CPM de la unifamiliar, antes del contador), y espacio para un filtro PLC.
- La gestión dinámica ajusta el piloto para que la casa más el coche no pasen de la potencia contratada; no rebaja la previsión, porque si la sonda falla el coche vuelve a pedir su máximo. La sonda mide toda la DI, no el circuito del coche.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un vecino te dice que, como su SAVE nunca deja pasar de 40 A a toda la casa, su instalación nueva puede quedarse con la DI y el IGA de 40 A de una vivienda de 9.200 W más un C13 de 32 A. ¿Qué le contestas, con la ITC-BT-52 en la mano y con el porqué físico?</summary>

Que el apartado 4.3 de la ITC-BT-52 dice lo contrario: en el esquema 4, la previsión se hace con un factor de simultaneidad de 1,0 entre la recarga y el resto de la instalación, así que la DI y el IGA se dimensionan para 9.200 + 7.360 = 16.560 W. La rebaja al 0,3 con un sistema de control existe, pero en los garajes colectivos con SPL del esquema 1, no en una vivienda con el esquema 4a.

El porqué físico: el gestor es un lazo de control que depende de una sonda, de un cable de comunicación y de un programa. Si cualquiera de los tres falla, el coche vuelve a pedir su corriente máxima y la DI lleva lo que lleve la casa más 32 A: hasta 58 A en el perfil del capítulo. La protección del cable no puede depender de que un aparato de control funcione bien; por eso el gestor sirve para no pagar más potencia contratada (el contador corta antes de que pase nada), pero no para tener cables más pequeños.
</details>

<details class="ej" markdown="1">
<summary>2. Con las funciones del capítulo: ¿qué ciclo de trabajo tiene que poner una estación para limitar el coche a 16 A? Y si el C13 de un garaje a 35 m del cuadro fuera de 16 A, ¿qué sección necesita con el criterio del 3 % y con el 5 % de la ITC-BT-52? ¿Y uno de 32 A con el 5 %?</summary>

```python
print(ciclo_para(16))  # => 26.7
print(seccion_c13(16, 35), seccion_c13(16, 35, limite=5.0))  # => (4, 2.56) (2.5, 4.09)
print(seccion_c13(32, 35, limite=5.0))  # => (6, 3.41)
```

Un 26,7 % de ciclo de trabajo da 16 A (0,6 · 26,7). Con 16 A a 35 m, el 2,5 mm² aguanta la corriente (21 A en B1), pero su caída es del 4,09 %: cumple el 5 % de la ITC-BT-52, no el 3 % de los circuitos interiores de vivienda, que obliga a 4 mm² (2,56 %). Con 32 A, el 6 mm² se queda en el 3,41 %, que vale con el 5 % y no con el 3 %, para el que hace falta el 10 mm² del capítulo.

Qué límite aplicar es una decisión del proyectista que tiene que quedar escrita en la memoria: el 5 % es el de la instrucción específica de la recarga, el 3 % el general de la vivienda.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas la memoria técnica de una vivienda existente generada con un asistente de IA: «Se añade una toma para recarga del vehículo en el garaje, conectada al circuito C2 existente (16 A, 2,5 mm²) y protegida por el diferencial general de 40 A, 30 mA, tipo AC. Recarga en modo 2 con el cargador del vehículo a 16 A». Señala los problemas.</summary>

Tres, con el apartado de cada uno:

- **Circuito dedicado.** La ITC-BT-52 (apartado 3.1) pide un circuito exclusivo, el C13, también en las instalaciones existentes a las que se añade la recarga, y la Guía insiste en que no alimente ningún otro equipo salvo los auxiliares de la propia estación. Colgarlo del C2 suma la recarga a todas las tomas de uso general.
- **La toma y su automático.** Una toma de la UNE 20315 para modo 2 va con automático de **10 A**, o de 16 A solo si el fabricante de la base garantiza recargas de ocho horas a 16 A (6.3). «A 16 A» en una toma cualquiera es justo lo que la instrucción quiere evitar: los contactos de una toma doméstica se calientan con su corriente máxima durante horas.
- **El diferencial.** Tiene que ser propio del punto de conexión, de 30 mA y de clase A como mínimo (6.1). Un tipo AC compartido con el resto de la casa puede quedar cegado por una fuga con continua del cargador del coche, y entonces no protege a nadie en ninguno de sus circuitos.

Además, hay que rehacer la previsión: la recarga se suma con simultaneidad 1 (Guía, 4.3, instalaciones existentes con esquema 4a); con 3.680 W más, la vivienda puede necesitar otro escalón de IGA y de derivación individual.
</details>
