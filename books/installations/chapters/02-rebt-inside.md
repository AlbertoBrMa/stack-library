# El REBT por dentro

Casi todo lo que se discute sobre una instalación eléctrica en España acaba en una frase del tipo «lo dice la ITC-BT-25». A veces es verdad, a veces lo dice una guía que no obliga, a veces una norma UNE que el reglamento cita y que nadie ha leído, a veces la especificación particular de la distribuidora y a veces ninguna de ellas. Saber dónde está escrita cada cosa y con qué fuerza obliga es lo que separa a quien entiende una memoria técnica de quien la copia, y es imprescindible si vas a revisar un documento generado por una IA, que mezcla esas fuentes con total soltura.

Este capítulo desmonta el Reglamento electrotécnico para baja tensión: de qué ley cuelga, cómo se organizan sus 29 artículos y sus 52 instrucciones técnicas, cómo se lee una ITC, qué papel juegan las normas UNE, las Guías Técnicas de Aplicación y las especificaciones de las distribuidoras, cómo cambia con el tiempo y qué dice la ITC-BT-04 sobre cuándo hace falta un proyecto. Termina con la reforma que está en tramitación. El capítulo 1 explica para qué sirve todo esto; aquí se ve cómo está construido.

## De la Ley de Industria a la ITC

El REBT no está solo. Es la pieza intermedia de una cadena de textos con fuerza distinta:

![Diagrama de bloques de las fuentes que rigen una instalación de baja tensión, de arriba abajo. La Ley 21/1992 de Industria, artículo 12, habilita los reglamentos de seguridad industrial. Debajo, el Real Decreto 842/2002, que aprueba el Reglamento electrotécnico para baja tensión: 29 artículos y 52 instrucciones técnicas complementarias, obligatorios. De las ITC salen tres flechas: a las normas UNE, citadas por número y listadas con su edición en la ITC-BT-02, de pago; a las especificaciones particulares de las distribuidoras, aprobadas por la Administración y obligatorias en su ámbito (artículo 14), por ejemplo NRZ002 y NRZ103 de e-distribución; y a las Guías Técnicas de Aplicación del Ministerio, no vinculantes (artículo 29). A un lado, en gris y con borde discontinuo, el proyecto de reforma notificado a la Comisión Europea con la referencia TRIS 2025/0417/ES, sin publicar en el BOE.](figures/02-rebt-structure.svg "De la ley a la tabla: qué obliga y qué orienta")

- **La Ley 21/1992, de 16 de julio, de Industria** habilita al Gobierno a aprobar reglamentos de seguridad industrial (artículo 12.5) y establece cómo se comprueba su cumplimiento (artículo 12.3: documentación, ejecución por profesionales habilitados, inspecciones). El REBT cita esos artículos en cuanto puede.
- **El Real Decreto 842/2002, de 2 de agosto**, tiene un artículo único que aprueba el Reglamento y sus ITC «BT 01 a BT 51»; la ITC-BT-52, de la recarga del vehículo eléctrico, se añadió con el Real Decreto 1053/2014. El Reglamento propiamente dicho son 29 artículos de principios: objeto y campo de aplicación, clasificación de tensiones, tipos de suministro, acometidas e instalaciones de enlace, procedimiento de puesta en servicio, empresas instaladoras, inspecciones. Las **instrucciones técnicas complementarias** (ITC-BT) son las que contienen las cifras: secciones, distancias, tablas, sensibilidades. Las dos cosas obligan: el artículo 23 dice que sus prescripciones «tendrán la condición de mínimos obligatorios».
- **Las normas UNE** (la mayoría, traducciones de normas europeas EN y HD que vienen de la CEI/IEC) son documentos de pago de la Asociación Española de Normalización. El REBT las cita en el texto sin año y las lista con su edición en la ITC-BT-02 (artículo 26). La parte que el REBT cita se vuelve obligatoria por remisión.
- **Las especificaciones particulares de las distribuidoras** (artículo 14) concretan cómo se construyen las acometidas, las CGP, las centralizaciones y las derivaciones individuales en su red. Las aprueba la comunidad autónoma, o el Ministerio si se aplican en más de una, y se publican: el Ministerio de Industria mantiene una página con todas las vigentes y anuladas. Ya has visto dos de e-distribución en el capítulo 1 (NRZ103, de instalaciones de enlace) y verás su NRZ002, de redes de baja tensión, en el 3.
- **La Guía Técnica de Aplicación** del Ministerio (artículo 29) es, en palabras del propio Reglamento, «de carácter no vinculante». Interpreta cada ITC, trae ejemplos resueltos y, en sus anexos, los métodos de cálculo que usa media España: caídas de tensión (anexo 2), corrientes de cortocircuito (anexo 3) y verificaciones (anexo 4). Es gratuita y la vas a citar a menudo. Ojo con sus fechas: la mayoría son de septiembre de 2003, revisión 1, anteriores a cambios del Reglamento como el de 2014; la de la ITC-BT-17 es de 2020 y el anexo 2, de febrero de 2026.

El artículo 23.3 añade una vía que se olvida a menudo: los mínimos se cubren aplicando las ITC «o» con «técnicas de seguridad equivalentes», que el diseñador justifica y aprueba la comunidad autónoma. Y el 24 prevé **excepciones** cuando cumplir es materialmente imposible, siempre con medidas alternativas que no rebajen la protección. Las dos vías existen, pero exigen un expediente: no son un atajo para saltarse una tabla.

## Cómo está organizado el REBT

Las 52 ITC tienen una lógica que conviene aprender de memoria, porque te dice dónde buscar:

```python
GRUPOS = {
    "generales y administrativas": range(1, 6),        # terminología, normas, instaladores, documentación, inspecciones
    "redes de distribución y alumbrado exterior": range(6, 10),
    "previsión de cargas e instalación de enlace": range(10, 18),
    "puesta a tierra": range(18, 19),
    "instalaciones interiores: prescripciones generales": range(19, 25),
    "viviendas": range(25, 28),
    "locales e instalaciones especiales": range(28, 43),
    "receptores": range(43, 52),
    "recarga del vehículo eléctrico": range(52, 53),
}


def grupo(n):
    return next(nombre for nombre, rango in GRUPOS.items() if n in rango)


print(sum(len(r) for r in GRUPOS.values()))  # => 52
print(grupo(25))  # => viviendas
print(grupo(18))  # => puesta a tierra
print(grupo(40))  # => locales e instalaciones especiales
print(grupo(47))  # => receptores
```

La ITC-BT-40 (instalaciones generadoras, donde caen las placas solares) está en el bloque de «fines especiales», y la de motores (ITC-BT-47) entre los receptores. La que más se consulta en una vivienda es la ITC-BT-25 (número de circuitos y sus características), pero no se entiende sin la 19 (prescripciones generales y las tablas de intensidades admisibles), la 22 (sobreintensidades), la 24 (contactos directos e indirectos) y la 26 (prescripciones de instalación en viviendas, que incluye la toma de tierra del edificio).

El artículo 2.5 da la regla para cuando dos ITC parecen decir cosas distintas: las prescripciones son generales unas y específicas otras, y «las específicas sustituirán, modificarán o complementarán a las generales». Un baño (ITC-BT-27) o una piscina (ITC-BT-31) añaden exigencias a la ITC-BT-24 para esos emplazamientos, no la contradicen.

## Cómo se lee una ITC

Todas tienen la misma forma: un índice numerado, un objeto, a veces definiciones, las prescripciones y las tablas. Tres hábitos ahorran muchos errores.

**Lee las notas de las tablas.** La tabla 1 de la ITC-BT-25 dice que el circuito C2 de tomas de uso general lleva conductores de 2,5 mm². Su nota (5) aclara que ese valor «corresponde a una instalación de dos conductores y tierra con aislamiento de PVC bajo tubo empotrado en obra, según tabla 1 de ITC-BT-19. Otras secciones pueden ser requeridas para otros tipos de cable o condiciones de instalación». Y el texto de la ITC añade que la sección está además «condicionada a que la caída de tensión sea como máximo el 3 %». La tabla es un mínimo para un caso concreto, no una sección que vale siempre; el capítulo 6 lo comprueba con números.

**Distingue «deberá» de «se recomienda» y de «podrá».** «La sección mínima será de 6 mm²» (ITC-BT-15) es una obligación. «Podrá simplificarse la instalación colocando en un único elemento la caja general de protección y el equipo de medida» (ITC-BT-13) es una posibilidad. Las guías usan mucho «se recomienda», que no obliga a nada.

**Sigue las remisiones hasta el final.** La ITC-BT-13 exige a la caja general de protección un grado de protección IP43 «según UNE 20.324». Esa norma ya no existe con ese número: la lista actual de la ITC-BT-02 (Resolución de 20 de marzo de 2025, BOE-A-2025-6773, en vigor desde el 4 de abril de 2025) la sustituye por la UNE-EN 60529, con la nota «La referencia original en el texto reglamentario es UNE 20324». La lista recoge unas 200 normas, cada una con la edición vigente y, a veces, la anterior, que se pudo seguir usando hasta el 1 de octubre de 2025 salvo que la lista fije para ella un plazo más largo. Si una memoria técnica cita normas, comprueba que son las de esa lista.

## Las versiones del REBT

Un reglamento de 2002 que regula cargadores de coches eléctricos y autoconsumo no puede ser el mismo texto que se publicó entonces, y no lo es. El BOE publica un **texto consolidado** que incorpora todas las modificaciones y, bajo cada artículo o ITC modificados, deja el rastro: qué norma lo cambió, cuándo se publicó y desde cuándo está en vigor, con un selector para leer cualquier redacción anterior. Es la única forma segura de citar: «la ITC-BT-10 en la redacción de 31/12/2014, en vigor desde el 30/06/2015».

![Línea de tiempo vertical, de 2002 a 2025, con las normas que han modificado el REBT, según el análisis del texto consolidado del BOE. 2002: Real Decreto 842/2002 (texto original, en vigor en 2003). 2004: sentencia del Tribunal Supremo que anula un inciso de la ITC-BT-03. 2010: Real Decreto 560/2010, empresas instaladoras con declaración responsable (artículos 18 a 22 e ITC-BT-03 y 04). 2014: Real Decreto 1053/2014, que añade la ITC-BT-52 y cambia las 02, 04, 05, 10, 16 y 25. 2019: Real Decreto 244/2019 de autoconsumo, ITC-BT-40. 2020: Resolución que actualiza la ITC-BT-02 y Real Decreto 542/2020 (artículo 14, ITC-BT-04 y 52). 2021: Real Decreto 298/2021 (ITC-BT-03). 2022: Real Decreto 450/2022 (ITC-BT-52). 2023: Real Decreto 145/2023 (artículo 25). 2025: Resolución de 20 de marzo que actualiza la ITC-BT-02 y Real Decreto 770/2025 (apéndice I.1 de la ITC-BT-03). Al final, unido con trazo discontinuo y en gris, el proyecto de reforma TRIS 2025/0417/ES, notificado en julio de 2025 y sin publicar a 28 de diciembre de 2026.](figures/02-rebt-timeline.svg "Las modificaciones del REBT según el texto consolidado del BOE")

El apartado de «Análisis» del BOE las lista todas. Con sus datos puedes contar qué partes del Reglamento se han movido más:

```python
MODIFICACIONES = [  # (año, norma, partes afectadas), del análisis del texto consolidado
    (2004, "STS 17/02/2004", ["ITC-BT-03"]),
    (2010, "RD 560/2010", ["art. 18", "art. 20", "art. 22", "ITC-BT-03", "ITC-BT-04"]),
    (2014, "RD 1053/2014", ["ITC-BT-02", "ITC-BT-04", "ITC-BT-05", "ITC-BT-10", "ITC-BT-16",
                            "ITC-BT-25", "ITC-BT-52"]),
    (2019, "RD 244/2019", ["ITC-BT-40"]),
    (2020, "Res. 09/01/2020", ["ITC-BT-02"]),
    (2020, "RD 542/2020", ["art. 14", "ITC-BT-04", "ITC-BT-52"]),
    (2021, "RD 298/2021", ["art. 2", "ITC-BT-03"]),
    (2022, "RD 450/2022", ["ITC-BT-52"]),
    (2023, "RD 145/2023", ["art. 25"]),
    (2025, "Res. 20/03/2025", ["ITC-BT-02"]),
    (2025, "RD 770/2025", ["ITC-BT-03"]),
]

cuenta = {}
for _, _, partes in MODIFICACIONES:
    for parte in partes:
        cuenta[parte] = cuenta.get(parte, 0) + 1
mas = sorted(cuenta.items(), key=lambda par: (-par[1], par[0]))[:4]
print(mas)  # => [('ITC-BT-03', 4), ('ITC-BT-02', 3), ('ITC-BT-04', 3), ('ITC-BT-52', 3)]
print(len(MODIFICACIONES))  # => 11
```

Las que más cambian son las administrativas (quién puede instalar, qué normas valen, qué documentación hace falta) y la del coche eléctrico. Las técnicas del núcleo, como la ITC-BT-19 o la 24, siguen con su texto de 2002, aunque las normas UNE a las que remiten sí se actualizan a través de la ITC-BT-02. Esa es la gracia del diseño, que explica el propio preámbulo del Real Decreto: las ITC citan las normas sin año, y basta con actualizar la lista para que el texto quede «automáticamente actualizado».

!!! nota "La reforma en tramitación"
    En julio de 2025, el Ministerio de Industria y Turismo notificó a la Comisión Europea un proyecto de real decreto que modifica el REBT y el reglamento de alta tensión, con la referencia **TRIS 2025/0417/ES** (recibido el 31/07/2025, periodo de statu quo hasta el 03/11/2025). Según la propia notificación, revisa las ITC-BT-01 a 07, 11 a 17, 23 y 40, añade una **ITC-BT-53 de instalaciones de corriente continua** y modifica la ITC-RAT-09 de alta tensión. La prensa especializada atribuye al borrador, entre otras cosas, la sustitución de los diferenciales de tipo AC por los de tipo A como mínimo y protecciones contra sobretensiones en todas las instalaciones nuevas. A 28 de diciembre de 2026 **no está publicado en el BOE**: el texto consolidado del REBT tiene como última modificación el Real Decreto 770/2025. Este libro sigue el texto vigente y, cuando un capítulo toca algo que la reforma cambiaría (diferenciales en el 12, sobretensiones en el 18, autoconsumo en el 22, recarga en el 23), lo cuenta como borrador. Cuando se publique, lo que mande será el real decreto, no lo que se haya dicho del borrador.

## La ITC-BT-04: proyecto o memoria

El capítulo 1 presentó la idea; aquí está la letra. La ITC-BT-04 (redacción vigente desde el 1 de julio de 2020) exige **proyecto**, firmado por técnico titulado competente, a las instalaciones nuevas de su apartado 3.1, donde P es la potencia prevista según la ITC-BT-10:

| Grupo | Instalaciones | Límite |
|---|---|---|
| a | Industrias en general | P > 20 kW |
| b | Locales húmedos, polvorientos o con riesgo de corrosión; bombas de extracción o elevación de agua | P > 10 kW |
| c | Locales mojados; generadores y convertidores; conductores aislados para caldeo (salvo en viviendas) | P > 10 kW |
| d | Temporales para maquinaria de obras; temporales en locales o emplazamientos abiertos | P > 50 kW |
| e | Edificios de viviendas, locales comerciales y oficinas que no sean de pública concurrencia | P > 100 kW por CGP |
| f | Viviendas unifamiliares | P > 50 kW |
| g | Aparcamientos con ventilación forzada | Cualquiera |
| h | Aparcamientos con ventilación natural | Más de 5 plazas |
| i | Locales de pública concurrencia | Sin límite |
| j | Líneas de BT con apoyos comunes con AT, máquinas de elevación, tensiones especiales, rótulos luminosos (salvo los de la ITC-BT-44), cercas eléctricas, redes de distribución | Sin límite |
| k | Alumbrado exterior | P > 5 kW |
| l | Locales con riesgo de incendio o explosión (salvo aparcamientos) | Sin límite |
| m | Quirófanos y salas de intervención | Sin límite |
| n | Piscinas y fuentes | P > 5 kW |
| z | Infraestructura de recarga del vehículo eléctrico; recarga en el exterior; estaciones con modo 4 | P > 50 kW; P > 10 kW; sin límite |

La tabla tiene trampas que conviene ver una vez:

- Si una instalación cae en **varios grupos**, se aplica el más exigente (apartado 3.3). Una vivienda unifamiliar con piscina de 6 kW necesita proyecto por la piscina, aunque la vivienda tenga 9,2 kW.
- Las **ampliaciones** también pueden necesitarlo (apartado 3.2): las de los grupos b, c, g, i, j, l y m siempre; las que hacen pasar el umbral a una instalación que no lo superaba; y las que, en una o varias veces, superan el 50 % de la potencia del proyecto anterior.
- Hay una excepción explícita: no hace falta proyecto para la recarga que se instale en aparcamientos existentes de edificios de viviendas (grupos g y h), salvo que la nueva instalación caiga en el grupo z.
- Todo lo que no necesita proyecto necesita **memoria técnica de diseño** (apartado 4). No existe la instalación sin documentación.

Y la ITC-BT-05 decide aparte la **inspección inicial** por organismo de control, con otra lista que no coincide con la anterior (capítulo 1). Una piscina de 6 kW necesita proyecto (más de 5 kW) pero no inspección inicial (que empieza en 10 kW); una recarga exterior de 11 kW necesita las dos cosas, porque la ITC-BT-05 inspecciona las estaciones de recarga que requieren proyecto.

## Con el ordenador

Programa la decisión para los casos que más vas a ver. Es un buen ejercicio de lectura: cada `if` tiene que salir de una línea de la ITC, y los límites son estrictos («P > 50 kW»: 50 kW justos no necesitan proyecto).

```python
UMBRAL_PROYECTO = {          # kW; 0 = siempre (ITC-BT-04, 3.1)
    "industria": 20, "local mojado": 10, "generador": 10, "edificio de viviendas": 100,
    "vivienda unifamiliar": 50, "pública concurrencia": 0, "alumbrado exterior": 5,
    "piscina": 5, "recarga": 50, "recarga exterior": 10,
}
UMBRAL_INSPECCION = {        # kW (ITC-BT-05, 4.1); 0 = siempre
    "pública concurrencia": 0, "local mojado": 25, "piscina": 10, "alumbrado exterior": 5,
}


def documentacion(partes):
    """partes: lista de (tipo, kW). Devuelve (documento, inspección inicial)."""
    proyecto = any(kw > UMBRAL_PROYECTO[tipo] or UMBRAL_PROYECTO[tipo] == 0
                   for tipo, kw in partes)
    inspeccion = any(tipo in UMBRAL_INSPECCION and
                     (kw > UMBRAL_INSPECCION[tipo] or UMBRAL_INSPECCION[tipo] == 0)
                     for tipo, kw in partes)
    total = sum(kw for _, kw in partes)
    if proyecto and any(t == "industria" for t, _ in partes) and total > 100:
        inspeccion = True                       # industrial con proyecto de más de 100 kW
    if proyecto and any(t.startswith("recarga") for t, _ in partes):
        inspeccion = True                       # recarga que requiere proyecto
    return ("proyecto" if proyecto else "memoria técnica de diseño"), inspeccion


print(documentacion([("vivienda unifamiliar", 9.2)]))  # => ('memoria técnica de diseño', False)
print(documentacion([("vivienda unifamiliar", 50)]))  # => ('memoria técnica de diseño', False)
print(documentacion([("pública concurrencia", 43.6)]))  # => ('proyecto', True)
print(documentacion([("industria", 150)]))  # => ('proyecto', True)
print(documentacion([("vivienda unifamiliar", 9.2), ("piscina", 6)]))  # => ('proyecto', False)
```

La vivienda de referencia necesita memoria técnica y no tiene inspección; el local comercial de referencia, con 100 personas de ocupación, es de pública concurrencia y necesita proyecto e inspección inicial sea cual sea su potencia. La nave de 150 kW, proyecto e inspección. Este decisor es deliberadamente incompleto (le faltan los grupos b, d, g, h, j, l, m y los casos de ampliación): no lo uses para decidir nada real, úsalo para entender la estructura de la tabla. Amplíalo con el grupo h (aparcamientos con ventilación natural de más de 5 plazas) y comprueba un garaje comunitario de 30 plazas.

## Avería

Te pasan, para revisar, el resumen de una memoria técnica de diseño generada con un asistente de IA para una vivienda unifamiliar en una parcela: «Electrificación elevada, 9,2 kW. Piscina con depuradora y bomba de calor para el agua, 6 kW. Punto de recarga del coche en la entrada de la parcela, al aire libre, 11 kW trifásico. Documentación: memoria técnica de diseño. Inspección inicial: no procede (vivienda)». La empresa instaladora pregunta si puede tramitarlo así.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

No puede: la memoria aplica el grupo f (vivienda unifamiliar, proyecto a partir de 50 kW) e ignora los otros dos grupos en los que cae la instalación.

- **Piscina de 6 kW**: grupo n, «piscinas y fuentes, P > 5 kW» → proyecto.
- **Recarga al aire libre de 11 kW**: grupo z, «instalaciones de recarga situadas en el exterior, P > 10 kW» → proyecto.
- Con varios grupos, el más exigente (ITC-BT-04, 3.3): toda la instalación necesita **proyecto** firmado por técnico titulado competente, y su ejecución, dirección de obra (5.1).
- **Inspección inicial** (ITC-BT-05, 4.1): la piscina no llega (empieza en más de 10 kW), pero la letra h incluye «las estaciones de recarga para el vehículo eléctrico, que requieran la elaboración de proyecto para su ejecución». Esta la requiere, así que hay inspección por organismo de control antes de la puesta en servicio, y la instalación queda en el régimen de inspecciones periódicas cada 5 años (4.2).

```python
print(documentacion([("vivienda unifamiliar", 9.2), ("piscina", 6), ("recarga exterior", 11)]))
# ('proyecto', True)
```

Hay además un aviso de coherencia que la memoria no ve: con 9,2 + 6 + 11 kW de cargas, decir «9,2 kW» de potencia prevista solo es posible si la instalación limita la simultaneidad (la ITC-BT-52 lo permite con sistemas de gestión de la carga, capítulo 23); si no, la previsión, el IGA y la derivación individual están mal. Y un detalle de estilo que delata la generación automática: «inspección inicial: no procede (vivienda)» razona por el tipo de edificio cuando la ITC-BT-05 decide por lo que contiene. Cada línea de una memoria tiene que poder señalar el apartado que la justifica.
</details>

## Resumen

- La Ley 21/1992 de Industria habilita el REBT (RD 842/2002): 29 artículos de principios y 52 ITC-BT con las cifras, todo de obligado cumplimiento como mínimos (artículo 23). Las específicas complementan a las generales (artículo 2.5).
- Las normas UNE se citan sin año en las ITC y se listan con su edición en la ITC-BT-02, actualizada por resolución (la última, de 20 de marzo de 2025, con unas 200 normas y la correspondencia de las referencias antiguas). Las especificaciones particulares de las distribuidoras obligan en su ámbito; las Guías Técnicas del Ministerio orientan pero no obligan (artículo 29).
- Para leer una ITC: notas de las tablas, verbos («será», «podrá», «se recomienda») y remisiones seguidas hasta la norma vigente.
- Se cita del texto consolidado del BOE con su redacción y fecha de vigencia. La última modificación es el RD 770/2025; la reforma TRIS 2025/0417/ES (nueva ITC-BT-53 de corriente continua y cambios en 01–07, 11–17, 23 y 40) no está publicada a 28/12/2026.
- La ITC-BT-04 exige proyecto por tipo y potencia (vivienda unifamiliar > 50 kW, piscinas > 5 kW, recarga exterior > 10 kW, pública concurrencia siempre…), aplicando el grupo más exigente; todo lo demás, memoria técnica de diseño. La inspección inicial es una lista aparte (ITC-BT-05).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un técnico dice: «la Guía de la ITC-BT-10 dice que en electrificación básica solo hay dos valores posibles, 5.750 y 7.360 W, así que una vivienda básica de 8 kW es ilegal». ¿Tiene razón?</summary>

No del todo. La ITC-BT-10 dice que la potencia prevista en una vivienda nueva «no será inferior a 5 750 W» y, en elevada, «no será inferior a 9 200 W», y que se corresponde con la capacidad máxima de la instalación definida por la intensidad del IGA. La Guía (no vinculante) deduce de ahí que, como los calibres normalizados del IGA son 25, 32, 40… A, en la práctica los valores de una básica son 5.750 W (25 A) y 7.360 W (32 A). No prohíbe nada: explica una consecuencia de que los interruptores se fabrican en calibres discretos. Una vivienda que necesite 8 kW tendrá un IGA de 40 A (9.200 W), y entonces ya está en el escalón de la elevada por potencia, con lo que la ITC-BT-25 le pedirá sus circuitos. Lo útil del ejercicio es distinguir lo que dice el texto que obliga de la interpretación de la guía.
</details>

<details class="ej" markdown="1">
<summary>2. Amplía `documentacion` para tener en cuenta el apartado 3.2.c de la ITC-BT-04 (ampliaciones que superan el 50 % de la potencia del proyecto anterior) y aplícalo a un taller con proyecto de 30 kW que amplía 10 kW y luego otros 8 kW.</summary>

Basta con llevar la cuenta de lo ampliado desde el último proyecto y compararlo con la mitad de su potencia:

```python
def ampliacion_necesita_proyecto(potencia_proyecto, ampliaciones):
    """ITC-BT-04, 3.2.c: en una o varias ampliaciones, más del 50 % de la potencia prevista."""
    return sum(ampliaciones) > 0.5 * potencia_proyecto


print(ampliacion_necesita_proyecto(30, [10]))  # => False
print(ampliacion_necesita_proyecto(30, [10, 8]))  # => True
```

La primera ampliación (10 kW, un 33 %) se documenta con memoria técnica; la segunda lleva el acumulado a 18 kW, un 60 %, y obliga a un proyecto nuevo. Es la regla que evita trocear una ampliación grande en varias pequeñas para no hacer proyecto. Ojo: el taller ya era del grupo a con 30 kW (más de 20 kW), así que además cualquier modificación de importancia (más del 50 % de la potencia instalada, artículo 2.2 del REBT) necesitaría proyecto por el apartado 3.2.a.
</details>

<details class="ej" markdown="1">
<summary>3. Una memoria técnica cita «UNE 20460-5-523» para las intensidades admisibles de una línea general de alimentación. ¿Está bien citada? ¿Dónde lo compruebas?</summary>

La cita viene del propio texto de la ITC-BT-14, que dice que «la intensidad máxima admisible a considerar será la fijada en la UNE 20.460-5-523». Que la ITC la cite así no significa que sea la norma vigente: hay que ir a la lista de la ITC-BT-02 actualizada (Resolución de 20 de marzo de 2025) y buscarla. No está: la lista vigente ya no recoge la UNE 20460-5-523, y la norma de canalizaciones que sí recoge, con las tablas de intensidades admisibles en su anexo, es la UNE-HD 60364-5-52, edición de 2022 con su modificación A12 de 2023 (la edición de 2014 figura como la anterior). La resolución tampoco trae una nota de correspondencia para esa referencia, como sí hace con otras («La referencia original en el texto reglamentario es…»), así que la conclusión la tienes que sacar tú y dejarla escrita.

Una memoria rigurosa cita la referencia del texto reglamentario y la norma vigente con la que la aplica, con su edición; una que solo copia la referencia de 2002 probablemente ha sacado las tablas de un documento antiguo, y conviene comprobar que los valores que usa son los de la edición vigente. El capítulo 6 trabaja con las tablas de la Guía de la ITC-BT-19 y de un fabricante, y dice de cuál sale cada valor.
</details>
