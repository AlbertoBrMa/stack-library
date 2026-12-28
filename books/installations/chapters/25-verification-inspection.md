# Verificaciones e inspecciones

Todo lo calculado en este libro es una promesa: la sección aguanta, el automático dispara, la tierra baja de lo que hace falta, el diferencial corta a tiempo. Una instalación terminada puede no cumplirla por mil razones que ningún cálculo ve: un borne mal apretado, un conductor de protección que no llega a la última toma, un tubo con agua, un diferencial que salió defectuoso de fábrica. La única forma de saberlo es **medir**, y el REBT lo exige dos veces: la empresa instaladora verifica antes de poner la instalación en servicio, y un organismo de control inspecciona las que el reglamento considera de especial relevancia.

Este capítulo cuenta quién hace cada cosa (ITC-BT-05), qué se mide y con qué aparato, por qué cada ensayo tiene el umbral que tiene y qué valores habría que esperar en la vivienda de referencia, calculados con los datos de los capítulos anteriores. Al terminar sabrás leer un acta de verificación y distinguir un resultado que cumple de uno que esconde un defecto.

!!! nota "Explicado, no hecho"
    Estas medidas se hacen en instalaciones que, para varios ensayos, están **en tensión**, con aparatos específicos y por profesionales habilitados. Este capítulo las explica para que entiendas el porqué y sepas leer los resultados; no te pide hacer ninguna. Un megóhmetro aplica 500 V de continua, y un comprobador de diferenciales provoca a propósito una fuga a tierra.

## Quién verifica y quién inspecciona

La ITC-BT-05 (texto consolidado del REBT en el BOE, BOE-A-2002-18099, consultado el 28 de diciembre de 2026) separa dos papeles:

- **Verificaciones previas a la puesta en servicio** (apartados 2.1 y 3): las hace **la empresa instaladora** que ejecutó la instalación, «siguiendo la metodología de la norma UNE 20.460-6-61». Son las que acaban en el certificado de instalación (capítulo 1). Todas las instalaciones las tienen.
- **Inspecciones** (apartados 2.2 y 4): las hace un **organismo de control** acreditado (OCA), y solo en las instalaciones de la lista del apartado 4.1. Pueden ser iniciales, antes de la puesta en servicio, o periódicas.

La lista del 4.1 es corta y concreta: instalaciones industriales que precisen proyecto con más de 100 kW; locales de pública concurrencia; locales con riesgo de incendio o explosión de clase I (salvo aparcamientos de menos de 25 plazas); locales mojados de más de 25 kW; piscinas de más de 10 kW; quirófanos y salas de intervención; alumbrado exterior de más de 5 kW; y estaciones de recarga del vehículo eléctrico que requieran proyecto. Las periódicas (4.2) son **cada 5 años** para todas las que tuvieron inicial, y **cada 10 años** para las zonas comunes de edificios de viviendas de más de 100 kW.

```python
INICIAL = {          # ITC-BT-05, 4.1: tipo → umbral de potencia en kW (None: siempre)
    "industrial con proyecto": 100, "pública concurrencia": None,
    "riesgo de incendio clase I": None, "local mojado": 25, "piscina": 10,
    "quirófano": None, "alumbrado exterior": 5,
}


def inspecciones(tipo, kw, recarga_con_proyecto=False):
    """(¿inspección inicial?, periódicas) según la ITC-BT-05."""
    if recarga_con_proyecto:
        return True, "cada 5 años"
    if tipo not in INICIAL:
        return False, "ninguna"
    umbral = INICIAL[tipo]
    inicial = umbral is None or kw > umbral
    return inicial, "cada 5 años" if inicial else "ninguna"


print(inspecciones("vivienda", 16.6))  # => (False, 'ninguna')
print(inspecciones("pública concurrencia", 30))  # => (True, 'cada 5 años')
print(inspecciones("piscina", 6))  # => (False, 'ninguna')
```

La vivienda de referencia, incluso con el autoconsumo y la recarga, **no** pasa por un organismo de control: su seguridad depende de la verificación de la empresa instaladora y del certificado que firma. El local comercial de los capítulos 17 y 19 sí, porque es de pública concurrencia, y lo mismo una recarga exterior de más de 10 kW, que necesita proyecto (capítulo 2). Una vivienda puede acabar con OCA por otra vía (una piscina de más de 10 kW en la parcela), pero no por ser grande.

Cuando inspecciona, el organismo de control clasifica cada defecto (apartado 6) y califica la instalación (5.2):

| Defecto | Qué es | Ejemplos de la ITC |
|---|---|---|
| **Muy grave** | Peligro inmediato para personas o bienes | Contactos directos en cualquier instalación; incumplimientos en pública concurrencia, riesgo de incendio, locales especiales, quirófanos |
| **Grave** | No es peligro inmediato, pero puede serlo si algo falla | Falta de continuidad o sección insuficiente de los conductores de protección, resistencia de tierra elevada, falta de aislamiento, protección inadecuada contra sobrecargas y cortocircuitos, falta de circuitos mínimos, ampliaciones sin tramitar |
| **Leve** | Desviación sin valor significativo para el uso | (y la acumulación de leves pasa a grave) |

Un solo muy grave da una calificación **negativa**: la instalación nueva no entra en servicio y, si ya está en servicio, el certificado va de inmediato a la comunidad autónoma. Un grave (o un leve repetido de una inspección anterior) da **condicionada**: la nueva no recibe energía hasta corregirlo; la que está en servicio tiene como mucho **6 meses**. Sin muy graves ni graves, **favorable**, con los leves anotados. Fíjate en que la lista de graves es, casi entera, la lista de lo que miden las verificaciones de este capítulo.

## El orden: primero mirar, luego medir sin tensión, luego con tensión

La Guía Técnica del Ministerio sobre verificación (GUÍA-BT-ANEXO 4, edición de septiembre de 2003, revisión 1) resume el método de la UNE 20460-6-61 en dos fases. Primero, la **verificación por examen**, sin medir nada y con la instalación sin tensión: que el material sea el del proyecto o la memoria, que esté bien elegido e instalado y sin daños, que existan las protecciones contra contactos directos e indirectos y estén calibradas, que haya barreras cortafuegos donde toque, que los circuitos y bornes estén identificados, que las conexiones estén bien ejecutadas y que el cuadro sea accesible.

Después, los **ensayos**. El orden no es caprichoso: cada medida da por buena la anterior, y las que se hacen con tensión necesitan que las protecciones ya se hayan comprobado sin ella.

![Diagrama de flujo de las verificaciones previas de una instalación de baja tensión. Arriba, la verificación por examen. Debajo, un grupo de ensayos sin tensión, en orden: continuidad de los conductores de protección, resistencia de la toma de tierra con el puente de medida abierto, resistencia de aislamiento y, si procede, rigidez dieléctrica. Después, un grupo de ensayos con tensión: corrientes de fuga, impedancia de bucle o tensión de contacto, disparo de los diferenciales y secuencia de fases en las trifásicas. Al final, el certificado de instalación de la empresa instaladora y, solo para las instalaciones de la lista del apartado 4.1 de la ITC-BT-05, la inspección inicial de un organismo de control.](figures/25-verification-flow.svg "Las verificaciones previas, en el orden de la Guía: examen, ensayos sin tensión y ensayos con tensión")

La lógica es de seguridad para quien verifica. Si el conductor de protección no es continuo, un defecto durante un ensayo con tensión pondría la masa a 230 V; por eso la continuidad va la primera. Si el aislamiento está mal, conectar la tensión puede provocar el cortocircuito; por eso se mide antes de conectar. Y los diferenciales se prueban al final, cuando ya se sabe que la tierra y los conductores de protección están en su sitio, porque la prueba consiste en provocar una fuga a tierra.

## Continuidad de los conductores de protección

**Qué pregunta responde**: ¿llega el conductor de protección, entero y con la sección debida, desde el borne de tierra del cuadro hasta cada masa y cada toma? El defecto que busca es el peor que puede tener una instalación TT: una masa sin conductor de protección no tiene protección contra contactos indirectos, porque el defecto no tiene por dónde volver y el diferencial no ve nada hasta que alguien la toca (capítulo 11).

**Cómo se mide** (GUÍA-BT-ANEXO 4, 2.1): con un ohmímetro que inyecta una corriente continua del orden de **200 mA**, con inversión de polaridad, desde una fuente de 4 a 24 V en vacío, entre el borne de tierra del cuadro y el contacto de tierra de cada toma o la masa de cada receptor fijo, con el circuito sin tensión. Los 200 mA y la inversión no son por capricho: con una corriente de unos pocos miliamperios, un contacto oxidado puede dar una lectura buena (la película de óxido se rompe con más corriente) y el cambio de polaridad elimina tensiones termoeléctricas de las uniones.

**Qué esperar**. La ITC-BT-18 (3.4, tabla 2) pide para los conductores de protección la misma sección que la de fase hasta 16 mm², así que la resistencia esperada sale de la longitud de cada circuito y de la resistencia de su sección. Con las longitudes y secciones de la vivienda (capítulo 7), el C13 en la versión de 32 A y 6 mm² del capítulo 23 (este capítulo verifica la instalación tal como la dejó ese capítulo, con ID1, ID2 y el diferencial propio del C13; la memoria del capítulo 27 cambia luego el C13 a 16 A y 2,5 mm² y reparte los diferenciales de otra manera) y las resistencias máximas a 20 °C de los conductores de clase 5 (fichas de fabricante de la UNE-EN 60228, las mismas del capítulo 7):

```python
R20_KM = {1.5: 13.30, 2.5: 7.98, 4: 4.95, 6: 3.30, 10: 1.91, 16: 1.21}   # Ω/km
CIRCUITOS = {        # sección (mm²) y longitud hasta el punto más alejado (m), capítulos 7 y 23
    "C1": (1.5, 22), "C2": (2.5, 24), "C3": (6, 12), "C4": (4, 16), "C5": (2.5, 18),
    "C6": (1.5, 28), "C7": (4, 30), "C8": (6, 24), "C9": (6, 30), "C10": (2.5, 12),
    "C13": (6, 15),
}


def r_pe(circuito):
    seccion, largo = CIRCUITOS[circuito]
    return R20_KM[seccion] * largo / 1000


esperada = {c: round(r_pe(c), 3) for c in CIRCUITOS}
print(esperada["C6"], esperada["C9"], esperada["C13"])  # => 0.372 0.099 0.05
print(max(esperada, key=esperada.get))  # => C6
```

Ninguna pasa de 0,4 Ω. La ITC-BT-18 no fija un máximo para viviendas (sí para quirófanos: 0,2 Ω entre el embarrado de equipotencialidad y cada toma, según la ITC-BT-38), así que el criterio práctico es comparar con lo esperado: una lectura muy por encima delata un empalme flojo, una sección menor de la debida o un conductor que no es el que se cree. Lo que no se admite nunca es una lectura abierta.

## La resistencia de tierra

El capítulo 13 explicó el telurómetro, el método de caída de potencial y la regla del 62 %; aquí basta con lo que añade la verificación. La medida se hace con el **puente desmontable** del borne principal de tierra abierto, para medir solo el electrodo y no las tierras de los vecinos a través de las tuberías. La GUÍA-BT-ANEXO 4 (2.2) recuerda lo que pide la ITC-BT-18: medir al dar de alta la instalación y, después, una revisión al menos anual, **en la época más seca**, y poner al descubierto los electrodos al menos cada cinco años donde el terreno no favorezca su conservación.

Para la vivienda de referencia el valor esperado es **RA = 10 Ω**, que puede subir a unos 30 Ω en un verano muy seco (capítulo 13). El criterio de la ITC-BT-24 en TT es `RA · IΔn ≤ 50 V`: con diferenciales de 30 mA, cualquier tierra por debajo de 1.667 Ω cumple. ¿Por qué entonces importan 10 Ω frente a 30? Porque la tierra también es el camino de los protectores contra sobretensiones (capítulo 18) y la referencia de los receptores sensibles, y porque una medida que sube año tras año dice que el electrodo se está corroyendo, aunque siga cumpliendo.

## La resistencia de aislamiento

**Qué pregunta responde**: ¿hay algún camino de fuga entre los conductores activos, o entre ellos y tierra, que no debería existir? Humedad en una caja, un cable pelado por un clavo, un borne que toca la caja metálica. Es el defecto que, si se deja, acaba en un cortocircuito o en una fuga que dispara el diferencial cada vez que llueve.

**Cómo se mide** (GUÍA-BT-ANEXO 4, 2.3, que desarrolla la ITC-BT-19, 2.9): con un **megóhmetro**, un generador de corriente continua que aplica una tensión de ensayo con la instalación desconectada de la red. Primero, todos los conductores activos unidos entre sí frente a tierra; después, entre cada pareja de conductores activos, ya sin receptores. Los mínimos:

| Tensión nominal de la instalación | Tensión de ensayo (continua) | Resistencia mínima |
|---|---|---|
| MBTS y MBTP | 250 V | 0,25 MΩ |
| Hasta 500 V (la vivienda) | 500 V | 0,5 MΩ |
| Más de 500 V | 1.000 V | 1,0 MΩ |

Los mínimos valen para tramos de hasta 100 m de canalización. Si la instalación es más larga y se puede fraccionar en partes de unos 100 m (abriendo interruptores o quitando fusibles), cada parte debe cumplir; si no, el mínimo se divide por la longitud total en hectómetros. Con los circuitos que salen del cuadro, la vivienda se fracciona de forma natural:

```python
def aislamiento_minimo(longitud_m, u_nominal=230):
    """Mínimo en MΩ (GUÍA-BT-ANEXO 4, 2.3) para un tramo que no se puede fraccionar."""
    base = 0.5 if u_nominal <= 500 else 1.0
    return base if longitud_m <= 100 else round(base / (longitud_m / 100), 3)


total = sum(largo for _, largo in CIRCUITOS.values())
print(total, aislamiento_minimo(30), aislamiento_minimo(total))  # => 231 0.5 0.216
print(round(500 / 0.5e6 * 1000, 1), round(230 / 0.5e6 * 1000, 2))  # => 1.0 0.46
```

Medida circuito a circuito (el más largo, de 30 m), cada uno tiene que dar 0,5 MΩ; si se midiera la instalación entera de una vez, con 231 m de canalización, bastarían 0,216 MΩ. La segunda línea explica la elección del umbral: con 0,5 MΩ, el megóhmetro hace circular 1 mA a 500 V, y a la tensión de servicio la fuga sería de 0,46 mA, sesenta veces menos que la sensibilidad de un diferencial de 30 mA. No es un umbral para proteger a nadie: es un umbral para **detectar un defecto** cuando todavía es pequeño. Un circuito nuevo y seco suele dar cientos de megaohmios; uno que da décimas tiene algo, aunque cumpla.

Dos detalles de la guía que evitan errores. Si el circuito tiene electrónica (reguladores, fuentes, el SAVE del capítulo 23), fase y neutro se unen durante la medida para no aplicar 500 V entre ellos, que podrían romper la electrónica. Y si el aislamiento del conjunto sale bajo con todos los receptores conectados, se admite como correcto si cada receptor tiene el suyo (el de su norma o, en su defecto, 0,5 MΩ) y la instalación sin receptores cumple: el defecto está en un aparato, no en los cables.

La **rigidez dieléctrica** (GUÍA-BT-ANEXO 4, 2.5) es otra cosa: la instalación, sin receptores, tiene que aguantar durante un minuto una tensión alterna de `2U + 1000` V, con un mínimo de 1.500 V (1.500 V para la vivienda; 1.800 V para una red de 400 V), con una corriente de fuga que no supere la sensibilidad de los diferenciales. Es un ensayo destructivo si hay un punto débil, y por eso no se hace en locales con riesgo de incendio o explosión, ni en los materiales que ya ensayó el fabricante.

## Las corrientes de fuga

Con la instalación en servicio y los receptores conectados, la GUÍA-BT-ANEXO 4 (2.6) considera conveniente medir, en cada circuito protegido por un diferencial, la **corriente de fuga** con una pinza amperimétrica de al menos 1 mA de sensibilidad que abrace fase y neutro juntos: mide la suma, y lo que no vuelve por los activos se está yendo a tierra. El criterio: **menos de la mitad de la sensibilidad** del diferencial, 15 mA para uno de 30 mA.

Recuerda de dónde sale la mitad (capítulo 12): un diferencial de 30 mA puede disparar en cualquier punto entre 15 y 30 mA. Si la fuga permanente ya está en 15 mA, un diferencial que salga sensible dispara sin defecto. El capítulo 12 estimó las fugas de la vivienda con los márgenes de la GUÍA-BT-24 entre unos 9 mA en el caso favorable y unos 22 mA en el pesimista para cada diferencial: el pesimista ya no cumpliría el criterio de verificación, y la avería del capítulo 12 muestra en qué acaba.

La guía separa con cuidado **corriente de defecto** (una avería del aislamiento) de **corriente de fuga** (la que tienen todos los aparatos en funcionamiento normal, sobre todo por los condensadores de sus filtros). La pinza no las distingue: si un circuito fuga mucho, el paso siguiente es medir con los receptores desconectados uno a uno.

## Impedancia de bucle y tensión de contacto

En los esquemas TN e IT, quien despeja una falta a masa es el automático o el fusible, y hay que comprobar que la corriente de falta, `Icc = U0 / Zs`, lo hace disparar en el tiempo de la ITC-BT-24 (0,4 s a 230 V en TN). Por eso se mide la **impedancia de bucle** (GUÍA-BT-ANEXO 4, 2.7): el medidor conecta durante unos milisegundos una resistencia calibrada entre fase y protección, mide cuánto cae la tensión y divide.

En la vivienda, en TT, quien protege es el diferencial y el criterio es `RA · Ia ≤ U` (2.8). Los medidores de bucle que dan la **tensión de contacto** no pueden aislar RA: miden el bucle entero, que en TT incluye la tierra del neutro en el centro de transformación (RB = 20 Ω, capítulo 11) y la red, y lo multiplican por la sensibilidad que se les programa. Como el bucle es mayor que RA, el resultado es **conservador**:

```python
RA, RB, I_DN = 10.0, 20.0, 0.030
zs_medida = RA + RB + 0.3          # tierra, neutro del CT y unos 0,3 Ω de red y cables (estimación)
print(round(zs_medida * I_DN, 2), round(50 / I_DN))  # => 0.91 1667
print(round((30 + RB) * I_DN, 2))  # => 1.5
```

Menos de 1 V de tensión de contacto calculada con 30 mA, 1,5 V con la tierra seca de 30 Ω: cuarenta veces por debajo de 50 V. La medida no dice que la vivienda esté protegida por su tierra; dice que, mientras el diferencial dispare, la tensión que puede aparecer en una masa con 30 mA de defecto es inofensiva. Por eso la otra mitad del ensayo, el diferencial, es imprescindible.

## El disparo de los diferenciales

El pulsador «T» del diferencial solo comprueba la mecánica (capítulo 12): no mide a cuánta corriente dispara ni cuánto tarda. El **comprobador de diferenciales** se enchufa en una toma aguas abajo, con la instalación en servicio, inyecta una corriente de fuga conocida entre fase y protección y mide el tiempo hasta el disparo. La GUÍA-BT-ANEXO 4 (2.8.b) da la batería de pruebas de un diferencial de tipo general:

| Corriente inyectada | Debe | Ángulos |
|---|---|---|
| 0,5 · IΔn | **No** disparar | 0° y 180° |
| IΔn | Disparar en menos de **200 ms** | 0° y 180° |
| 2 · IΔn | Disparar en menos de **150 ms** | 0° y 180° |
| 5 · IΔn | Disparar en menos de **40 ms** | 0° y 180° |

Los dos ángulos (la corriente empezando en el paso por cero de subida o de bajada de la tensión) no son redundantes: un relé polarizado con algo de magnetización remanente puede responder distinto a una semionda positiva que a una negativa, y el peor caso es el que cuenta. Los selectivos (tipo S) tienen sus propios límites, con un tiempo mínimo además del máximo (capítulo 12), y los de tipo A o B se prueban también con corriente rectificada o continua si el comprobador la genera.

!!! nota "200 ms en la guía, 300 ms en la norma del producto"
    El capítulo 12 dio, siguiendo la GUÍA-BT-24 y las normas de producto (UNE-EN 61008-1 y 61009-1), un tiempo máximo de **0,3 s** con IΔn. La GUÍA-BT-ANEXO 4 pide **200 ms** en la verificación. No es una contradicción del aparato, sino de documentos de fechas distintas: un diferencial que tarde 250 ms con IΔn cumple su norma de fabricación y no pasa el criterio de la guía de verificación. En la práctica los diferenciales de uso general disparan en unas decenas de milisegundos y la diferencia no se nota; si aparece, la empresa instaladora tiene que decidir y dejarlo escrito.

![Gráfica del tiempo de disparo de un diferencial frente a la corriente de prueba, expresada en múltiplos de su sensibilidad, de 0 a 5,5 veces y de 0 a 350 ms. Una franja sombreada a la izquierda, hasta 0,5 veces, es la zona en la que no debe disparar. Unas marcas horizontales en amarillo, sobre cada corriente de prueba, señalan los tiempos máximos de la guía de verificación: 200 ms con la sensibilidad, 150 ms con el doble y 40 ms con cinco veces; otra, discontinua, los 300 ms de la norma de producto con la sensibilidad. Los puntos de los tres diferenciales del acta del capítulo están todos por debajo de 35 ms; uno de ellos, el del circuito de recarga, aparece además dentro de la franja de no disparo, a la mitad de la sensibilidad, con 20 ms.](figures/25-rcd-test-limits.svg "Las pruebas del diferencial: la franja en la que no debe disparar y los tiempos máximos con 1, 2 y 5 veces su sensibilidad")

## Con el ordenador

Un acta de verificación de la vivienda, **inventada para el ejercicio** (no son medidas reales de ninguna instalación): la resistencia de tierra, la continuidad del conductor de protección y el aislamiento de cada circuito, la fuga de cada diferencial y sus tiempos de disparo. El programa compara cada lectura con lo que se espera y con los criterios de la guía, y clasifica lo que encuentra. El criterio para la continuidad, una lectura de más de 1,5 veces la esperada más 0,05 Ω (por las puntas y los contactos), es del libro: la reglamentación no da un número para viviendas.

```python
ESCALONES = {0.5: None, 1: 0.200, 2: 0.150, 5: 0.040}   # s; None: no debe disparar
ACTA = {
    "tierra": 12.4,
    "continuidad": {"C1": 0.31, "C2": 0.20, "C3": 0.05, "C4": 0.09, "C5": 0.16, "C6": 0.39,
                    "C7": 0.16, "C8": 0.09, "C9": 0.41, "C10": 0.11, "C13": 0.06},
    "aislamiento": {"C1": 250, "C2": 180, "C3": 300, "C4": 120, "C5": 90, "C6": 250,
                    "C7": 200, "C8": 0.32, "C9": 150, "C10": 300, "C13": 400},   # MΩ
    "fugas": {"ID1": 6.1, "ID2": 17.5, "ID-C13": 1.2},                            # mA
    "disparo": {"ID1": {0.5: None, 1: 0.024, 2: 0.016, 5: 0.011},
                "ID2": {0.5: None, 1: 0.031, 2: 0.019, 5: 0.012},
                "ID-C13": {0.5: 0.020, 1: 0.022, 2: 0.015, 5: 0.010}},           # s
}


def disparo_correcto(multiplo, tiempo):
    limite = ESCALONES[multiplo]
    if limite is None:
        return tiempo is None
    return tiempo is not None and tiempo < limite


def revisar(acta, i_dn=0.030, u_limite=50):
    hallazgos = []
    if acta["tierra"] * i_dn > u_limite:
        hallazgos.append(("tierra", "grave"))
    for c, r in acta["continuidad"].items():
        if r > 1.5 * esperada[c] + 0.05:
            hallazgos.append((f"continuidad {c}", "grave"))
    for c, megaohmios in acta["aislamiento"].items():
        if megaohmios < aislamiento_minimo(CIRCUITOS[c][1]):
            hallazgos.append((f"aislamiento {c}", "grave"))
    for d, ma in acta["fugas"].items():
        if ma >= i_dn * 1000 / 2:
            hallazgos.append((f"fugas {d}", "a revisar"))
    for d, tiempos in acta["disparo"].items():
        for multiplo, t in tiempos.items():
            if not disparo_correcto(multiplo, t):
                hallazgos.append((f"diferencial {d} con {multiplo}·IΔn", "a revisar"))
    return hallazgos


for prueba, clase in revisar(ACTA):
    print(prueba, "→", clase)
```

```text
continuidad C9 → grave
aislamiento C8 → grave
fugas ID2 → a revisar
diferencial ID-C13 con 0.5·IΔn → a revisar
```

Cuatro hallazgos en un acta que, a primera vista, «está casi toda bien»:

- **C8, 0,32 MΩ**. Es el circuito de la unidad exterior de la bomba de calor: lo primero es medir con la máquina desconectada. Si los cables dan cientos de megaohmios sin ella, el defecto es del aparato (la guía lo admite si la máquina cumple su norma); si no, hay humedad en la caja de conexiones de fuera o en el tubo. Es «falta de aislamiento», defecto grave.
- **C9, 0,41 Ω** de continuidad donde se esperaban 0,10: es la avería de este capítulo.
- **ID2, 17,5 mA** de fuga con todo conectado: cumple el reglamento pero no el criterio de la guía, y es candidato a disparos intempestivos (capítulo 26). La salida típica es repartir circuitos o subir a un diferencial superinmunizado.
- **El diferencial del C13 dispara con 15 mA**, la mitad de su sensibilidad, cuando no debería. Está dentro de su norma de producto (el umbral puede estar entre 0,5 y 1 vez IΔn), pero en el límite: con el RDC-DD del SAVE y las fugas del cargador, es un candidato a disparos sin defecto. Se repite la prueba con los dos ángulos y, si se confirma, se cambia.

El programa marca «a revisar» lo que la ITC-BT-05 no clasifica por sí misma; la clasificación final de un organismo de control es suya, y en esta vivienda, que no tiene inspección, la decisión es de la empresa instaladora, que no puede firmar el certificado con los dos graves abiertos.

## Avería

**Una continuidad que «casi» cumple.** En el acta anterior, el conductor de protección del C9 (aire acondicionado, 6 mm², 30 m hasta la unidad exterior) da 0,41 Ω entre el borne de tierra del cuadro y la masa de la unidad exterior; se esperaban 0,10 Ω. Quien verificó la anotó como correcta, «porque es menos de 1 Ω». En la caja de registro junto a la máquina se ve que el circuito llega en una manguera de tres conductores.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Lo primero es preguntar qué conductor daría esa resistencia:

```python
def seccion_compatible(r_medida, largo, margen=0.05):
    """Secciones cuya resistencia en ese largo explica la lectura, con el margen de las puntas."""
    return [s for s, r_km in R20_KM.items() if abs(r_km * largo / 1000 - r_medida) <= margen]


print(seccion_compatible(0.41, 30))  # => [1.5]
print(round(R20_KM[1.5] * 30 / 1000, 3), round(R20_KM[6] * 30 / 1000, 3))  # => 0.399 0.099
```

La lectura encaja con 30 m de **1,5 mm²**: la manguera de tres conductores que llega a la máquina lleva la fase y el neutro de 6 mm², pero el conductor de protección es otro, de 1,5 mm², tirado aparte o empalmado en la caja de registro. Una conexión floja daría una lectura parecida, pero inestable de una medida a otra; esta es estable y coincide con una sección concreta.

¿Es grave? Por el reglamento, sí: la tabla 2 de la ITC-BT-18 (3.4) pide Sp = S hasta 16 mm², y la ITC-BT-05 cita expresamente la «sección insuficiente de los conductores de protección» como defecto grave. La misma ITC-BT-18 admite justificar una sección menor **por cálculo** (UNE 20460-5-54, 543.1.1), y en TT el cálculo sale holgado: la corriente de un defecto a masa la limitan RA y RB a unos 7,7 A (capítulo 11), que un conductor de 1,5 mm² aguanta sin problemas incluso de forma permanente. Pero esa justificación tiene que estar en la memoria técnica de diseño, y no estaba: quien diseñó puso 6 mm² y quien instaló puso otra cosa.

El error real fue de quien verificó: comparó con un número redondo («menos de 1 Ω») en lugar de con lo esperado para ese circuito. La lectura no dice «está bien»; dice «hay 30 m de un conductor que no es el del proyecto». La solución es tender el conductor de protección de 6 mm² con el circuito (o justificar por cálculo la sección y documentarlo) y repetir la medida.
</details>

## Resumen

- La ITC-BT-05 separa las **verificaciones previas**, que hace siempre la empresa instaladora con el método de la UNE 20460-6-61, de las **inspecciones** de un organismo de control, solo para las instalaciones del apartado 4.1 (pública concurrencia, piscinas de más de 10 kW, recargas con proyecto…), con periódicas cada 5 años, o cada 10 en zonas comunes de más de 100 kW. La vivienda de referencia no tiene inspección.
- Un defecto muy grave da calificación negativa; uno grave, condicionada (6 meses como mucho si ya está en servicio); la lista de graves coincide con lo que miden las verificaciones.
- Orden de la GUÍA-BT-ANEXO 4: examen; sin tensión, continuidad de los conductores de protección (≈200 mA), tierra (puente abierto), aislamiento (500 V, ≥ 0,5 MΩ por tramo de 100 m) y rigidez (2U + 1000 V, mínimo 1.500 V); con tensión, fugas (< IΔn/2), bucle o tensión de contacto y diferenciales.
- Lo esperado en la vivienda: conductores de protección de 0,05 a 0,37 Ω según el circuito; RA = 10 Ω (30 Ω en seco); aislamiento de cientos de megaohmios en cables nuevos; tensión de contacto calculada de menos de 1 V con 30 mA.
- El diferencial se prueba con 0,5 · IΔn (no dispara) y con 1, 2 y 5 · IΔn (menos de 200, 150 y 40 ms según la guía; la norma de producto admite 300 ms con IΔn), a 0° y 180°.
- Cada lectura se compara con lo que se espera de **ese** circuito, no con un número redondo: una resistencia baja pero cuatro veces mayor de la prevista es una sección o una conexión equivocada.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el aislamiento se mide con 500 V de continua y no con 230 V de alterna, si la instalación trabaja a 230 V? ¿Y por qué se unen fase y neutro en los circuitos con electrónica?</summary>

Por tres razones. La primera: con continua no hay corriente capacitiva. Un cable tiene capacidad entre sus conductores y respecto a tierra; con alterna, esa capacidad deja pasar una corriente que no es fuga del aislamiento y que taparía la que se quiere medir. Con continua, una vez cargada la capacidad (unos segundos), solo queda la corriente resistiva, que es justo la del defecto.

La segunda: una tensión mayor que la de servicio fuerza los defectos incipientes. Un aislamiento húmedo o dañado puede conducir poco a 230 V y bastante más a 500 V; el ensayo quiere ver el defecto antes de que la instalación lo encuentre por sí sola.

La tercera, el orden de magnitud: con 0,5 MΩ y 500 V circula 1 mA, una corriente que el aparato mide con comodidad y que no hace daño a nadie.

Fase y neutro se unen en los circuitos con electrónica para que entre ellos no haya diferencia de tensión: un regulador o una fuente conmutada tiene componentes entre fase y neutro (condensadores, varistores, semiconductores) que no están pensados para 500 V de continua. Unidos, el ensayo mide el aislamiento del conjunto frente a tierra sin pasar por la electrónica.
</details>

<details class="ej" markdown="1">
<summary>2. Un local de pública concurrencia tiene 240 m de canalización en un circuito de alumbrado que no se puede fraccionar. ¿Qué resistencia de aislamiento mínima tiene que dar? Si el megóhmetro mide 0,30 MΩ, ¿cumple? ¿Y si se pudiera dividir en tres tramos de 80 m y cada uno diera 0,30 MΩ?</summary>

```python
print(aislamiento_minimo(240))  # => 0.208
print(0.30 >= aislamiento_minimo(240), 0.30 >= aislamiento_minimo(80))  # => True False
```

Sin fraccionar, el mínimo es 0,5 MΩ / 2,4 hm = 0,208 MΩ, y 0,30 MΩ cumple. Si se pudiera dividir en tramos de 80 m, cada tramo tendría que dar 0,5 MΩ, y 0,30 MΩ por tramo no cumpliría.

La aparente paradoja se explica porque las resistencias de aislamiento de los tramos están **en paralelo**: tres tramos de 0,30 MΩ dan, vistos a la vez, 0,10 MΩ, que tampoco cumpliría el mínimo de 0,208 MΩ para 240 m. La regla de dividir por la longitud reconoce que una canalización larga tiene más superficie de aislamiento y, por tanto, más fuga total aunque cada metro sea igual de bueno. Medido por tramos, el defecto se localiza mejor: por eso la guía prefiere fraccionar.

Como es un local de pública concurrencia, la instalación tiene además inspección inicial de un organismo de control (ITC-BT-05, 4.1), que repetirá o revisará estas medidas.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el acta de verificación de una reforma generada con un asistente de IA: «Tierra: 85 Ω, cumple (máximo 1667 Ω con 30 mA). Aislamiento de toda la instalación: 2 MΩ. Diferenciales: probados con el pulsador, correctos. Continuidad: correcta». ¿Qué falta y qué preguntarías?</summary>

- **Tierra, 85 Ω.** Cumple `RA · IΔn ≤ 50 V`, pero es muy alta para un edificio con anillo en la cimentación (la vivienda de referencia da 10 Ω). Preguntaría si se midió con el puente abierto, en qué época, con qué separación de picas y si se movió la sonda (capítulo 13), y qué electrodo tiene la casa. Una tierra que se aleja tanto de lo esperado puede estar desconectada en parte o corroída, y la ITC-BT-05 lista los «valores elevados de resistencia de tierra en relación con las medidas de seguridad adoptadas» como defecto grave: si alguna parte de la instalación dependiera de diferenciales de más sensibilidad (300 mA: 167 Ω), estaría cerca.
- **Aislamiento de «toda la instalación».** Falta por circuito y entre conductores activos, y la tensión de ensayo. Un valor global puede esconder un circuito malo detrás de otros buenos (están en paralelo).
- **Diferenciales con el pulsador.** No es una verificación: el pulsador comprueba la mecánica, no la corriente de disparo ni el tiempo. Faltan las pruebas con el comprobador a 0,5, 1, 2 y 5 veces IΔn, con los dos ángulos.
- **Continuidad «correcta».** Sin valores por circuito no se puede comparar con lo esperado; la avería de este capítulo era una continuidad «correcta» que escondía una sección equivocada.

Y falta todo lo que va con tensión: fugas por diferencial y tensión de contacto. Un acta así no permite firmar un certificado con conocimiento de causa.
</details>
