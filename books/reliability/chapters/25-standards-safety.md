# Normativa y seguridad

Todo aparato que se vende en la Unión Europea viaja con una mochila de normas: lo que tiene que cumplir para venderse, lo que no puede llevar dentro, quién responde si hace daño, qué pasa cuando se tira y, desde hace poco, qué derechos tiene quien quiere repararlo. Para alguien que repara, esa mochila tiene tres consecuencias prácticas. Le dice **qué puede esperar** de un aparato (una etiqueta que falta o un marcado CE mal dibujado son pistas de que algo más falta por dentro). Le dice **qué derechos tiene** el dueño del aparato frente al fabricante, que en algunos productos ya incluyen la reparación y las piezas. Y le recuerda **dónde está la frontera** de su trabajo: la red de 230 V, que este libro no abre, y el porqué.

Este capítulo recorre la normativa que afecta a un aparato electrónico de consumo en la Unión Europea y en España, con sus números y sus fechas: el marcado CE y sus tres directivas para electrónica (baja tensión, compatibilidad electromagnética, equipos radioeléctricos), el reglamento de seguridad general de los productos, las sustancias restringidas (RoHS), los residuos (RAEE), el reglamento de baterías, el derecho a reparar y el ecodiseño. Cada cifra y cada fecha se ha comprobado en el texto publicado en el Diario Oficial de la Unión Europea (en la versión que distribuye la Oficina de Publicaciones, la misma de EUR-Lex) o en el BOE, y se cita el artículo. Termina con la seguridad eléctrica, en teoría: el choque eléctrico, las clases de aislamiento y las distancias, y por qué el lado de red se deja a profesionales, siguiendo el capítulo 27 de *Electrónica de potencia*.

!!! nota "Esto no es asesoramiento jurídico"
    Este capítulo explica la normativa para entenderla, no para certificar un producto ni para un pleito. Las normas cambian (se modifican, se sustituyen, se publican actos delegados que añaden productos o requisitos), y lo que aquí se dice es lo que dicen los textos consultados a finales de 2026. Si vas a vender un aparato o a reclamar, ve al texto vigente en EUR-Lex o en el BOE, y para un producto que se comercializa, a un laboratorio o a un asesor.

## Directivas, reglamentos y normas armonizadas

Tres tipos de texto, que conviene distinguir porque obligan de forma distinta:

- Un **reglamento** de la Unión se aplica directamente en todos los Estados, tal cual, desde su fecha de aplicación: el (UE) 2023/988 de seguridad de los productos, el (UE) 2023/1542 de baterías.
- Una **directiva** fija objetivos que cada Estado tiene que **trasponer** a su derecho con una norma propia antes de una fecha. La Directiva 2014/35/UE de baja tensión, por ejemplo, se traspuso en España con el Real Decreto 187/2016. Lo que obliga a un fabricante o a un vendedor en España es el real decreto, que repite (y a veces concreta) la directiva.
- Una **norma armonizada** es una norma técnica europea (EN), elaborada por los organismos de normalización por encargo de la Comisión, cuya referencia se publica en el Diario Oficial. No es obligatoria, pero da **presunción de conformidad**: un aparato que la cumple se presume conforme con los requisitos que cubre (artículo 12 de la Directiva 2014/35/UE). La EN 62368-1 del capítulo 27 de *Potencia* es una de ellas. Así funciona el sistema: la directiva dice **qué** hay que conseguir («que no haya peligro de choque eléctrico»); la norma armonizada, **cómo** se demuestra (con qué distancias, con qué ensayos).

## El marcado CE

El marcado CE es la declaración del fabricante de que el producto cumple **toda** la legislación de armonización de la Unión que le afecta. El Reglamento (CE) n.º 765/2008, en su artículo 30, fija sus principios: solo lo coloca el fabricante o su representante autorizado; al colocarlo, el fabricante **asume la responsabilidad** de la conformidad; es el único marcado que certifica esa conformidad; y se prohíbe colocar marcados que puedan confundirse con él. Su anexo II da el dibujo, que debe respetar sus proporciones si se amplía o reduce, y una altura mínima de **5 mm** si la legislación específica no impone otra (la Directiva 2014/53/UE de equipos radioeléctricos admite menos de 5 mm en esos equipos si sigue siendo visible y legible).

Lo que el marcado CE **no** es:

- **No es un sello de calidad** ni una certificación de un laboratorio independiente. Para la mayoría de los aparatos electrónicos de consumo, el procedimiento de evaluación es el **control interno de la producción** (el «módulo A» del anexo III de la Directiva 2014/35/UE): es el propio fabricante quien evalúa, documenta y declara. Ningún organismo ha visto necesariamente ese aparato antes de que llegue a la tienda.
- **No dice qué normas se han aplicado.** Eso está en la **declaración UE de conformidad**, un documento que el fabricante firma y en el que enumera las directivas y reglamentos que cumple y las normas armonizadas que ha usado, y en la **documentación técnica**, que guarda para las autoridades. Según la Directiva 2014/35/UE (artículo 6), las dos se conservan **diez años** desde la introducción del aparato en el mercado.
- **No es una marca de origen.** Lo de que un CE con las letras juntas signifique «exportación china» es un mito sin base en ningún texto oficial que yo haya encontrado: un CE con las proporciones mal es, simplemente, un marcado mal dibujado, y una señal para mirar el resto con lupa.

Lo que sí da el sistema a quien repara es un **rastro**: el nombre y la dirección del fabricante tienen que estar en el aparato (o, si no es posible, en el embalaje o en un documento), y con ellos se puede pedir la declaración de conformidad, encontrar la hoja de datos o reclamar.

![Dos dibujos del marcado CE. A la izquierda, el correcto, construido con dos circunferencias del mismo diámetro, una para cada letra, colocadas una junto a otra sin solaparse: la C es un arco de la primera circunferencia y la E, un arco igual de la segunda con su trazo central más corto que los otros dos; una cota marca la altura mínima de 5 mm. A la derecha, un marcado mal dibujado, con las dos letras más juntas de lo que permite el dibujo, las circunferencias solapadas y el trazo central de la E tan largo como los otros. Una nota dice que el dibujo exacto, con su cuadrícula, está en el anexo II del Reglamento (CE) n.º 765/2008 y que el marcado debe respetar sus proporciones.](figures/25-ce-mark.svg "El marcado CE: dos letras construidas sobre dos circunferencias iguales, con proporciones fijas y al menos 5 mm de alto")

## Las tres directivas de un aparato electrónico

Para un aparato electrónico de consumo, el marcado CE suele declarar la conformidad con una combinación de tres directivas, más las de sustancias, residuos y ecodiseño de las secciones siguientes.

**Baja tensión, Directiva 2014/35/UE.** Se aplica, según su artículo 1, al material eléctrico destinado a utilizarse con una tensión nominal **entre 50 y 1000 V en corriente alterna y entre 75 y 1500 V en corriente continua** (con las excepciones de su anexo II). Sus disposiciones nacionales se aplican desde el **20 de abril de 2016**, cuando sustituyó a la Directiva 2006/95/CE. En España, el Real Decreto 187/2016, cuyo artículo 1 repite esos límites y cuyo artículo 6 obliga a que los datos de contacto del fabricante y las instrucciones y la información de seguridad figuren **como mínimo en castellano**. Fíjate en el límite inferior: un aparato de pilas, o de USB a 5 V, queda **fuera** de esta directiva. No por eso queda fuera de las obligaciones de seguridad: lo recoge el reglamento de seguridad general de la sección siguiente.

**Compatibilidad electromagnética, Directiva 2014/30/UE.** El aparato no debe generar perturbaciones que impidan funcionar a otros equipos y debe tener la inmunidad adecuada frente a las de su entorno: las emisiones y la inmunidad de los capítulos 17 y 18 de *Diseño de placas*. Se aplica desde el **20 de abril de 2016** (sustituyó a la 2004/108/CE) y no tiene límite de tensión: un juguete de pilas con un motor de escobillas que chisporrotea también está dentro. En España, el Real Decreto 186/2016.

**Equipos radioeléctricos, Directiva 2014/53/UE.** Todo aparato que emite o recibe ondas de radio a propósito (wifi, Bluetooth, un mando por radio, un receptor de radio). Se aplica desde el **13 de junio de 2016**. Su artículo 3 tiene una particularidad que importa: el equipo radioeléctrico debe cumplir los objetivos de seguridad de la directiva de baja tensión **«pero sin aplicar límites de tensión»**, y los de compatibilidad electromagnética. Un altavoz Bluetooth de 5 V tiene así obligaciones de seguridad eléctrica que un aparato de 5 V sin radio no tiene por esta vía. En España, el Real Decreto 188/2016. La misma directiva es la del **cargador común**: la Directiva (UE) 2022/2380 la modificó para exigir el receptáculo USB tipo C a teléfonos móviles, tabletas, cámaras digitales, auriculares, videoconsolas portátiles, altavoces portátiles, lectores de libros electrónicos, teclados, ratones, navegadores y auriculares internos desde el **28 de diciembre de 2024**, y a los ordenadores portátiles desde el **28 de abril de 2026**.

¿Qué directivas de esta sección tocan a un aparato? Depende de su tensión nominal y de si tiene radio, y la cuenta se puede escribir:

```python
def directivas_ce(tension_nominal, alterna, radio):
    """Directivas del marcado CE que tocan a un aparato, por tensión y por radio."""
    lista = ["2014/30/UE (CEM)"]
    if radio:
        lista.append("2014/53/UE (RED, con la seguridad sin límite de tensión)")
    elif (50 <= tension_nominal <= 1000) if alterna else (75 <= tension_nominal <= 1500):
        lista.append("2014/35/UE (baja tensión)")
    return lista


print(directivas_ce(230, alterna=True, radio=False))  # => ['2014/30/UE (CEM)', '2014/35/UE (baja tensión)']
print(directivas_ce(5, alterna=False, radio=False))  # => ['2014/30/UE (CEM)']
print(directivas_ce(5, alterna=False, radio=True))  # => ['2014/30/UE (CEM)', '2014/53/UE (RED, con la seguridad sin límite de tensión)']
print(directivas_ce(48, alterna=False, radio=False))  # => ['2014/30/UE (CEM)']
```

Un cargador de pared (230 V de entrada) entra en la de baja tensión por su entrada; una lámpara de USB a 5 V, solo en la de compatibilidad electromagnética (más el reglamento de seguridad general); un altavoz Bluetooth a 5 V, en la de equipos radioeléctricos, que arrastra los objetivos de seguridad. Y un equipo de 48 V de continua, por debajo de los 75 V, tampoco entra en la de baja tensión. La función es una simplificación (cada directiva tiene exclusiones, y la de equipos radioeléctricos absorbe a las otras dos para los equipos de radio), pero recoge la lógica.

![Gráfica de barras horizontales con un eje logarítmico de tensión nominal de 1 V a 10 000 V. La Directiva 2014/35/UE de baja tensión cubre de 50 a 1000 V en alterna y de 75 a 1500 V en continua, dos barras. La de compatibilidad electromagnética, 2014/30/UE, cubre todo el eje, sin límite de tensión. La de equipos radioeléctricos, 2014/53/UE, también todo el eje, con sus objetivos de seguridad sin límite de tensión. El Reglamento (UE) 2023/988 de seguridad general de los productos cubre los productos de consumo de cualquier tensión, como red de seguridad. Unas marcas verticales señalan 5 V (USB y pilas), 20 V (cargadores USB rápidos), 48 V y 230 V.](figures/25-voltage-scope.svg "Qué tensión cubre cada texto: la de baja tensión empieza en 50 V de alterna y 75 V de continua; por debajo, la seguridad la recogen la de radio, si hay radio, y el reglamento de seguridad general")

Una nota sobre la marca del 20 V de la figura: la uso como referencia del orden de magnitud de los cargadores USB rápidos; la tensión exacta que negocia cada cargador la dice su etiqueta.

## Seguridad general de los productos

El **Reglamento (UE) 2023/988**, de seguridad general de los productos, se aplica desde el **13 de diciembre de 2024** y derogó la antigua Directiva 2001/95/CE. Es la red de seguridad para los productos de consumo: todo producto que se comercializa tiene que ser seguro, tenga o no una directiva específica, y para los que sí la tienen, el reglamento cubre los riesgos que la directiva específica no cubra. Una lámpara de USB a 5 V, fuera de la directiva de baja tensión, tiene que ser segura por este reglamento (sin sobrecalentarse, sin piezas pequeñas que pueda tragar un niño si es para niños, con su batería protegida).

Tres obligaciones que se ven desde fuera del aparato y que sirven al reparador como prueba de origen:

- El fabricante tiene que indicar **su nombre, su nombre comercial o marca registrada, su dirección postal y su correo electrónico**, en el producto o, si no es posible, en su envase o en un documento que lo acompañe (artículo 9, apartado 6). Lo mismo el importador.
- Un producto no puede introducirse en el mercado si no hay un **operador económico establecido en la Unión** responsable de él (artículo 16), cuyo nombre y datos de contacto tienen que figurar con el producto.
- Los mercados en línea tienen obligaciones propias, y las autoridades publican los productos peligrosos y sus retiradas en el portal **Safety Gate** de la Comisión.

Un aparato comprado por internet sin nombre ni dirección de ningún fabricante ni de ningún responsable en la Unión es, por eso, una mala señal antes de abrirlo.

## Lo que no puede llevar dentro: RoHS

La **Directiva 2011/65/UE** (RoHS) restringe sustancias peligrosas en los aparatos eléctricos y electrónicos. Su anexo II da la concentración máxima tolerada **en peso en materiales homogéneos**: plomo, mercurio, cromo hexavalente, polibromobifenilos (PBB) y polibromodifeniléteres (PBDE), **0,1 %**; cadmio, **0,01 %**. La Directiva Delegada (UE) 2015/863 añadió cuatro ftalatos (DEHP, BBP, DBP y DIBP, también al 0,1 %), con aplicación desde el **22 de julio de 2019**. Su anexo III enumera las exenciones (aplicaciones donde todavía no hay alternativa, con sus fechas), y en España la traspone el Real Decreto 219/2013. Es la razón de que los fabricantes suelden con SAC305 y no con estaño-plomo (capítulo 23 de *Diseño de placas*).

La frase que más se malinterpreta es «en materiales homogéneos». El límite no se calcula sobre el peso del aparato, sino sobre **cada material** que no se puede separar mecánicamente en otros: el estaño de una soldadura, el recubrimiento de una patilla, el plástico de un cable.

```python
def porcentaje(parte, total):
    return round(100 * parte / total, 3)


plomo_en_aleacion = 0.37          # Sn63Pb37
soldadura = 0.05                  # g de soldadura con plomo en una reparación
aparato = 200.0                   # g

print(porcentaje(soldadura * plomo_en_aleacion, aparato), "% del aparato")  # => 0.009 % del aparato
print(round(100 * plomo_en_aleacion), "% en el material homogéneo, frente a un límite de 0,1 %")  # => 37 % en el material homogéneo, frente a un límite de 0,1 %
```

Medio gramo de soldadura con plomo en un aparato de 200 g es un 0,009 % de su peso, pero el material homogéneo (la soldadura) tiene un 37 % de plomo: 370 veces el límite. Para un aparato que se vende, no hay cuenta que lo arregle. Para la reparación de un aparato propio, la directiva restringe lo que se **introduce en el mercado**, incluidas las piezas de repuesto (artículo 4, apartado 1), con excepciones para las piezas destinadas a reparar aparatos antiguos (apartado 4: por ejemplo, los introducidos en el mercado antes del 1 de julio de 2006). Si reparas con estaño-plomo un aparato que luego vas a vender, ten esto en cuenta; y, en cualquier caso, no mezcles aleaciones en la misma unión (capítulo 23).

## Cuando se tira: RAEE

La **Directiva 2012/19/UE**, de residuos de aparatos eléctricos y electrónicos (RAEE), organiza su recogida separada, su tratamiento y su reciclado, y hace pagar la gestión a quien los pone en el mercado (la responsabilidad ampliada del productor). Para el usuario y para el taller, tres cosas:

- El símbolo es el **contenedor de basura tachado** con un aspa (anexo IX): el aparato no va a la basura general.
- Los distribuidores, al vender un aparato nuevo, tienen que recoger gratis el viejo **uno por uno**, si es equivalente y hacía la misma función (artículo 5).
- Los puntos de venta con una zona de venta de aparatos de al menos **400 m²** tienen que recoger gratis los RAEE **muy pequeños** (ninguna dimensión exterior de más de **25 cm**), sin obligación de comprar nada. La directiva permite a los Estados no aplicarlo si demuestran que otro sistema es igual de eficaz; España lo aplica: el Real Decreto 110/2015, de 20 de febrero, sobre RAEE, lo recoge en su artículo 22, apartado 2.

```python
def recogida_sin_compra(dimensiones_cm, superficie_tienda_m2):
    """¿Puede dejarse gratis y sin comprar nada en esa tienda (RD 110/2015, art. 22.2)?"""
    return max(dimensiones_cm) <= 25 and superficie_tienda_m2 >= 400


print(recogida_sin_compra((12, 6, 2), 600))  # => True
print(recogida_sin_compra((30, 20, 8), 600))  # => False
print(recogida_sin_compra((12, 6, 2), 150))  # => False
```

Un mando a distancia o un cargador se pueden dejar en una tienda grande de electrónica sin comprar nada; un microondas, no (se devuelve al comprar otro, o en un punto limpio municipal); y en una tienda pequeña, solo al comprar otro equivalente. Las pilas y las baterías tienen su propio circuito de recogida (y su reglamento, el de la sección siguiente): se sacan del aparato si se puede antes de entregarlo, y una batería de litio hinchada o dañada nunca va a la basura ni al contenedor de reciclaje doméstico sin más: se lleva a un punto de recogida, con los bornes tapados con cinta aislante.

## El reglamento de baterías

El **Reglamento (UE) 2023/1542**, relativo a las pilas y baterías y sus residuos, se aplica en general desde el **18 de febrero de 2024**, pero varias de sus obligaciones tienen fechas propias. La que más importa al reparador es la de su artículo 11, que se aplica desde el **18 de febrero de 2027**:

- Quien introduzca en el mercado productos con pilas o baterías **portátiles** incorporadas garantizará que sean **fácilmente extraíbles y sustituibles por el usuario final** en cualquier momento de la vida útil del producto. Se considera fácilmente extraíble la que se puede retirar con herramientas comercialmente disponibles, sin herramientas especializadas (salvo que se suministren gratis con el producto) ni herramientas protegidas por derechos, **ni energía térmica ni disolventes**. Es decir: nada de baterías pegadas que haya que despegar con calor.
- Con excepciones: los aparatos diseñados para usarse en entornos con salpicaduras, chorros o inmersión en agua y que tengan que poder lavarse, y ciertos productos sanitarios, pueden hacer que la batería solo la cambie un profesional independiente, y solo cuando sea necesario para la seguridad; y la obligación no se aplica cuando el producto necesita una conexión permanente con la batería por seguridad o, en los que recogen datos como función principal, por la integridad de los datos.
- Las baterías de los **medios de transporte ligeros** (patinetes, bicicletas eléctricas), y sus celdas, tienen que poder cambiarse por un profesional independiente.
- Las baterías tienen que estar disponibles como **pieza de recambio durante al menos cinco años** después de introducir en el mercado la última unidad del modelo, a un precio razonable y no discriminatorio, y el software no puede usarse para impedir cambiar una batería por otra compatible.

Además, desde la misma fecha todas las pilas y baterías llevarán un código QR que da acceso a su información (artículo 13). Un cálculo de fechas, para un modelo de aparato cuya última unidad sale al mercado en junio de 2028:

```python
from datetime import date

ART_11 = date(2027, 2, 18)


def baterias(fecha_ultima_unidad):
    sustituible = fecha_ultima_unidad >= ART_11
    recambio_hasta = fecha_ultima_unidad.replace(year=fecha_ultima_unidad.year + 5)
    return sustituible, recambio_hasta.isoformat()


print(baterias(date(2028, 6, 30)))  # => (True, '2033-06-30')
```

Ese modelo tiene que llevar la batería sustituible por el usuario y su batería tiene que poder comprarse como recambio hasta, al menos, el 30 de junio de 2033. Para el taller, es un cambio enorme: la avería más común de un aparato portátil (la batería degradada, capítulo 18) pasa a ser una sustitución de usuario en los productos nuevos. Y la regla de seguridad del libro no cambia: una batería hinchada o dañada no se carga ni se reutiliza; se recicla.

## El derecho a reparar

La **Directiva (UE) 2024/1799**, por la que se establecen normas comunes para promover la reparación de bienes, obliga a los Estados a aplicar sus disposiciones desde el **31 de julio de 2026** (artículo 22). Lo que establece:

- **Obligación de reparar del fabricante** (artículo 5): a petición del consumidor, el fabricante tiene que reparar los bienes para los que la legislación de la Unión enumerada en su anexo II establezca requisitos de reparabilidad, gratis o a un precio razonable y en un plazo razonable, salvo que la reparación sea imposible. El anexo II enumera, en la directiva publicada: lavadoras y lavadoras-secadoras domésticas, lavavajillas domésticos, aparatos de refrigeración, pantallas electrónicas, equipos de soldadura, aspiradoras, servidores y productos de almacenamiento de datos, teléfonos móviles, teléfonos inalámbricos y tabletas, secadoras de tambor domésticas y los bienes con baterías para medios de transporte ligeros. La Comisión puede añadir productos con actos delegados a medida que se aprueben nuevos requisitos de reparabilidad.
- **Piezas y herramientas** a un precio razonable que no disuada de reparar, y precios indicativos de las reparaciones típicas en una web de libre acceso.
- **Nada de trucos contra la reparación**: los fabricantes no pueden usar cláusulas contractuales ni técnicas de hardware o de software que impidan reparar esos bienes (salvo por factores legítimos y objetivos, como la propiedad intelectual), y en particular no pueden impedir que los **reparadores independientes** usen piezas originales o de segunda mano, compatibles o **hechas con impresión 3D**, si cumplen la ley; ni negarse a reparar porque otro ya lo haya intentado antes (artículo 5, apartados 6 y 7). El consumidor puede elegir cualquier reparador.
- Un **formulario europeo de información sobre la reparación** (artículo 4 y anexo I), voluntario para el reparador y gratuito: si lo da, con la naturaleza del defecto, el precio y el plazo, no puede cambiar esas condiciones durante **30 días naturales**.
- Una **plataforma europea en línea** de reparación, cuya interfaz común tiene que desarrollar la Comisión a más tardar el **31 de julio de 2027** (artículo 7).
- Y una modificación de la Directiva (UE) 2019/771 de garantías: si durante la garantía el consumidor elige la reparación en vez de la sustitución, el periodo de responsabilidad del vendedor **se amplía una vez en doce meses**.

En España, la norma que la traspone: en el momento de escribir esto no he podido confirmar en el BOE qué norma la ha traspuesto ni con qué detalles (las fuentes secundarias que he encontrado se contradicen), así que no lo doy por hecho; búscala en el BOE por «2024/1799» antes de reclamar con ella. La directiva no da derecho a que el fabricante repare cualquier aparato: solo los de su anexo II. Para todo lo demás, el derecho que tienes es el de siempre: elegir quién repara y, durante la garantía, la reparación o la sustitución.

## Ecodiseño

El **Reglamento (UE) 2024/1781**, de ecodiseño de productos sostenibles, publicado el 28 de junio de 2024, sustituye a la Directiva 2009/125/CE como marco: la Comisión fija con actos delegados, producto a producto, requisitos de durabilidad, reparabilidad, disponibilidad de piezas, contenido reciclado, eficiencia y la información que tiene que acompañar al producto (el **pasaporte digital del producto**). Por sí mismo no obliga a nada concreto a un aparato: lo hacen sus actos de producto.

Un ejemplo de esos requisitos ya en vigor, que es además uno de los actos del anexo II del derecho a reparar: el **Reglamento (UE) 2023/1670**, de diseño ecológico de teléfonos inteligentes, otros teléfonos móviles, teléfonos inalámbricos y tabletas. Desde el **20 de junio de 2025** (o un mes después de la introducción en el mercado si es posterior), los fabricantes tienen que poner a disposición de los reparadores profesionales una lista de piezas de recambio, y algunas también de los usuarios finales, **durante al menos siete años** después de dejar de introducir el modelo en el mercado, junto con la información de reparación; y garantizar que la batería alcanza **al menos 800 ciclos con un 80 % de capacidad restante**. Es la clase de requisito que convierte la reparación en una posibilidad real y no en un deseo.

![Lista cronológica con las fechas de aplicación de la normativa del capítulo. 20 de abril de 2016: directivas de baja tensión 2014/35/UE y de compatibilidad electromagnética 2014/30/UE. 13 de junio de 2016: equipos radioeléctricos 2014/53/UE. 22 de julio de 2019: los cuatro ftalatos de la Directiva Delegada 2015/863 en RoHS. 18 de febrero de 2024: aplicación general del reglamento de baterías 2023/1542. 13 de diciembre de 2024: reglamento de seguridad general de los productos 2023/988. 28 de diciembre de 2024: USB tipo C obligatorio en teléfonos y otros equipos pequeños, por la Directiva 2022/2380. 20 de junio de 2025: piezas de recambio y baterías de 800 ciclos en teléfonos y tabletas, Reglamento 2023/1670. 28 de abril de 2026: USB tipo C en ordenadores portátiles. 31 de julio de 2026: aplicación del derecho a reparar, Directiva 2024/1799. 18 de febrero de 2027: baterías portátiles extraíbles y sustituibles por el usuario, artículo 11 del reglamento de baterías. 31 de julio de 2027: plataforma europea de reparación.](figures/25-timeline.svg "Las fechas de aplicación: del marcado CE de 2016 a las baterías sustituibles de 2027")

## La seguridad eléctrica, en teoría

Todo lo anterior existe, en buena parte, por un riesgo que este libro deja fuera de la mesa: la red de 230 V. El capítulo 27 de *Electrónica de potencia* lo explicó en detalle; aquí, lo que necesita saber quien repara para reconocer el riesgo y decidir que no le toca.

**El choque eléctrico.** Lo que hace daño es la **corriente** que atraviesa el cuerpo, y la corriente la decide la tensión sobre la impedancia del cuerpo, que baja cuando sube la tensión (la piel deja de proteger por encima de unas decenas de voltios) y depende del camino, de la humedad y de la superficie de contacto. Una corriente de decenas de miliamperios por el pecho puede provocar fibrilación ventricular (capítulo 27 de *Potencia*). La red tiene 325 V de pico, y hasta un 10 % más; por eso la frontera de la directiva de baja tensión está en 50 V de alterna y 75 V de continua, y por eso la norma de seguridad de los equipos de audio, vídeo y tecnologías de la información (la EN 62368-1) considera que una superficie accesible de hasta 60 V de continua respecto a tierra es una fuente de energía de clase ES1, segura para todos (capítulo 27 de *Potencia*).

**Las clases de los equipos** frente a un fallo del aislamiento básico (clasificación de la IEC 61140, capítulo 27 de *Potencia*):

- **Clase I**: aislamiento básico y las partes metálicas accesibles unidas al conductor de protección (la toma de tierra). Si el aislamiento falla y una carcasa toca la fase, la corriente se va por tierra y dispara el diferencial o el fusible. Un aparato de clase I sin tierra (un enchufe con la toma de tierra rota, un adaptador sin tierra) ha perdido su protección.
- **Clase II**: **doble aislamiento** o aislamiento reforzado, sin tierra. Su símbolo, un cuadrado dentro de otro, está en casi todos los cargadores.
- **Clase III**: alimentado a muy baja tensión de seguridad, sin tensiones peligrosas dentro. Una lámpara de USB alimentada por un cargador de clase II es de clase III.

**Las distancias.** El aislamiento no es solo el plástico: es también el aire entre dos conductores (la **distancia de aislamiento**, que protege de la ruptura del aire con los picos de tensión) y la superficie del aislante entre ellos (la **distancia de fuga**, que protege de la corriente que con los años carboniza una superficie sucia o húmeda). Sus valores salen de las tablas de la IEC 60664-1 y de la norma del equipo, según la tensión, la categoría de sobretensión, el grado de contaminación, el material y la altitud (capítulo 27 de *Potencia*), y para un aislamiento reforzado entre la red y una salida accesible son de **varios milímetros**. Por eso las placas de las fuentes de red tienen ranuras fresadas bajo los optoacopladores y una franja sin cobre que las divide en dos.

**Por qué el lado de red se deja a profesionales.** Las razones del capítulo 27 de *Potencia*, desde el punto de vista de este capítulo:

- El condensador de entrada de una fuente de red guarda unos 320 V de continua **después de desenchufar**, a veces durante minutos.
- Todo el primario está a potencial de red, y una sonda de osciloscopio con su masa a tierra enganchada en él cortocircuita la red.
- La seguridad depende de **detalles que la reparación puede deshacer sin que se note**: una distancia de fuga que un puente de estaño o un residuo de flux acortan (capítulo 23), un condensador Y sustituido por uno que no es de seguridad, una cinta aislante del transformador que se movió al abrirlo, un tornillo de más. Un aparato de red reparado sin los medios y la formación adecuados puede funcionar perfectamente **y haber perdido su aislamiento**, y eso no lo detecta ninguna prueba de funcionamiento: hace falta un ensayo de rigidez dieléctrica y de corriente de fuga con el equipo adecuado.
- Y la responsabilidad: según el artículo 13 del Reglamento (UE) 2023/988, quien, sin ser el fabricante, **modifica sustancialmente** un producto pasa a tener la consideración de fabricante, con sus obligaciones, en lo que respecta a la parte afectada o a todo el producto; y una modificación que altera el producto de una manera no prevista en su evaluación de riesgos y que puede comprometer su seguridad es, según el propio reglamento, una modificación sustancial. Para el trabajo profesional con instalaciones eléctricas, en España hay además una reglamentación específica de baja tensión con sus profesionales habilitados que este libro no cubre.

La regla del libro se mantiene: **los aparatos que se enchufan directamente a la red no se abren**. Se diagnostica desde fuera (¿sale tensión del cargador?, ¿se calienta?, ¿huele a quemado?), y si fallan, se sustituyen o se llevan a un servicio técnico.

![Tres dibujos esquemáticos de un aparato conectado a la red, uno por clase. Clase I: las partes activas, rodeadas de aislamiento básico, dentro de una carcasa metálica unida al conductor de protección de la toma de tierra; si el aislamiento falla, la corriente va a tierra y salta el diferencial. Clase II: las partes activas rodeadas de dos capas de aislamiento, básico y suplementario (o uno reforzado), dentro de una carcasa sin tierra, con el símbolo del doble cuadrado. Clase III: un aparato alimentado a muy baja tensión de seguridad desde una fuente de clase II, sin tensiones peligrosas dentro; la barrera de aislamiento está en la fuente, no en el aparato.](figures/25-insulation-classes.svg "Las tres clases: tierra de protección, doble aislamiento y muy baja tensión de seguridad")

## En la mesa

Una práctica de lectura, sin abrir nada: identificar qué normativa afecta a tres aparatos de casa, leer su marcado y buscar su documentación. Elige un cargador USB de pared (no se abre: solo se lee la etiqueta), un aparato de pilas o de USB sin radio (una lámpara, un juguete) y uno con radio (un altavoz Bluetooth, un mando por radio).

Para cada uno, apunta en una tabla:

1. **El marcado CE**: ¿está?, ¿mide al menos 5 mm (o, en un equipo de radio pequeño, es visible y legible)?, ¿respeta las proporciones del dibujo?
2. **El fabricante**: nombre, dirección postal y correo electrónico, en el aparato, el envase o la documentación. ¿Hay un responsable establecido en la Unión?
3. **Identificación**: modelo, número de serie o lote.
4. **Otros símbolos**: contenedor tachado, doble cuadrado de clase II, y los valores de entrada y salida (tensión, corriente o potencia).
5. **Instrucciones**: ¿hay información de seguridad en castellano?
6. **Qué directivas le tocan**, con la función del capítulo, y búscale la declaración UE de conformidad en la web del fabricante: ¿cita esas directivas?, ¿qué normas armonizadas enumera?

Lo que debería salir, con la función del capítulo:

```python
aparatos = {
    "cargador USB de pared": (230, True, False),
    "lámpara de USB sin radio": (5, False, False),
    "altavoz Bluetooth de USB": (5, False, True),
}
for nombre, (v, ac, radio) in aparatos.items():
    print(f"{nombre}: {', '.join(d.split(' ')[0] for d in directivas_ce(v, ac, radio))}")
```

```text
cargador USB de pared: 2014/30/UE, 2014/35/UE
lámpara de USB sin radio: 2014/30/UE
altavoz Bluetooth de USB: 2014/30/UE, 2014/53/UE
```

| Aparato | Lo esperado en el marcado | Lo esperado en la declaración |
|---|---|---|
| Cargador USB de pared | CE, doble cuadrado (clase II), contenedor tachado, entrada 100–240 V y salida en V y A o W, fabricante con dirección | baja tensión y CEM; RoHS; normas armonizadas como la EN 62368-1 |
| Lámpara o juguete de pilas o USB sin radio | CE, contenedor tachado, fabricante con dirección | CEM y RoHS (más la de juguetes si es un juguete); la seguridad, por el reglamento 2023/988 |
| Altavoz Bluetooth | CE (puede medir menos de 5 mm si sigue siendo legible), contenedor tachado, fabricante con dirección | equipos radioeléctricos (que incluye seguridad y CEM) y RoHS; desde el 28 de diciembre de 2024, receptáculo USB tipo C si se carga por cable |

Algunas declaraciones citan también la directiva de ecodiseño o el reglamento de baterías. Si en alguno de tus aparatos falta el fabricante, el marcado tiene proporciones raras o la declaración no aparece por ningún sitio, apúntalo: es lo que analiza la avería.

## Avería

No es una avería de circuito, sino de documentación: un caso de identificar un producto que probablemente no cumple. Un amigo te enseña un cargador USB de pared de 20 W comprado por muy poco dinero en una plataforma de comercio electrónico. Lo usa a diario y dice que «se calienta un poco». Sin abrirlo (es un aparato de red), observas:

- El marcado CE tiene las dos letras tan juntas que se tocan, y el trazo central de la E es tan largo como los otros dos.
- No hay nombre ni dirección de ningún fabricante, importador ni responsable en la Unión: solo un nombre comercial genérico y «Made in» con un país.
- No aparece el símbolo de doble aislamiento (doble cuadrado). Sí el contenedor tachado.
- Pesa bastante menos que el cargador de 20 W de una marca conocida que tienes al lado (lo pesas en la báscula de cocina).
- Instrucciones: ninguna; la caja solo tiene dibujos.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Ninguna de las observaciones demuestra por sí sola que el cargador sea peligroso, pero juntas dibujan un producto que **no cumple** varias obligaciones verificables desde fuera, y que por tanto no ofrece ninguna garantía de cumplir las que no se ven:

- **Marcado CE**: no respeta las proporciones del dibujo del anexo II del Reglamento (CE) n.º 765/2008. Además, el propio marcado es una declaración del fabricante, y aquí no hay fabricante identificable que la asuma.
- **Identificación**: falta el nombre y la dirección postal y de correo del fabricante (artículo 9.6 del Reglamento (UE) 2023/988; artículo 6.6 de la Directiva 2014/35/UE y del Real Decreto 187/2016) y no hay operador responsable en la Unión (artículo 16 del Reglamento 2023/988).
- **Instrucciones**: el Real Decreto 187/2016 exige instrucciones e información de seguridad como mínimo en castellano.
- **Clase II**: un cargador de pared con la salida accesible necesita doble aislamiento o aislamiento reforzado entre la red y la salida (capítulo 27 de *Potencia*); que no lleve el símbolo no prueba que no lo tenga, pero quien no se ha molestado en poner su dirección difícilmente ha pasado un ensayo de rigidez dieléctrica.
- **Peso**: un cargador mucho más ligero que uno equivalente suele haber ahorrado en el transformador (aislamiento entre devanados, separadores), en el filtro y en los condensadores Y de seguridad, que es justo lo que la EN 62368-1 exige y no se ve. Y el calor puede ser señal de un diseño al límite.

La recomendación: **dejar de usarlo** (sobre todo para cargar de noche o sin vigilancia), **no abrirlo** para «comprobar» (es un aparato de red, y abrirlo no permitiría verificar el aislamiento sin equipos de ensayo), llevarlo a un punto de recogida de RAEE (el contenedor tachado sí lo lleva, y mide menos de 25 cm: una tienda grande de electrónica lo recoge gratis) y, si se quiere, notificarlo a la plataforma donde se compró y a las autoridades de consumo; los productos peligrosos detectados se publican en el portal Safety Gate. Y sustituirlo por un cargador con fabricante identificable, marcado CE correcto, símbolo de clase II e instrucciones en castellano.
</details>

## Resumen

- Un reglamento se aplica directamente; una directiva se traspone (la 2014/35/UE, con el Real Decreto 187/2016); una norma armonizada da presunción de conformidad.
- El marcado CE es la declaración del fabricante de que cumple toda la legislación aplicable, con su responsabilidad (Reglamento (CE) n.º 765/2008, artículo 30). No es un sello de calidad: en la mayoría de los aparatos de consumo lo pone el propio fabricante con un control interno. Altura mínima de 5 mm y proporciones fijas. La declaración UE de conformidad y la documentación técnica se guardan diez años.
- Baja tensión (2014/35/UE, desde el 20 de abril de 2016): de 50 a 1000 V en alterna y de 75 a 1500 V en continua. CEM (2014/30/UE, misma fecha): sin límite de tensión. Equipos radioeléctricos (2014/53/UE, desde el 13 de junio de 2016): con los objetivos de seguridad sin límite de tensión, y el USB tipo C obligatorio desde el 28 de diciembre de 2024 (portátiles, desde el 28 de abril de 2026).
- El Reglamento (UE) 2023/988 (desde el 13 de diciembre de 2024) es la red de seguridad de los productos de consumo: nombre, dirección postal y correo del fabricante en el producto y un responsable en la Unión.
- RoHS (2011/65/UE): 0,1 % de plomo, mercurio, cromo hexavalente, PBB, PBDE y cuatro ftalatos, y 0,01 % de cadmio, en cada material homogéneo, no en el aparato.
- RAEE (2012/19/UE; RD 110/2015): contenedor tachado, devolución uno por uno y recogida gratis sin compra de lo que mide menos de 25 cm en tiendas de al menos 400 m².
- Baterías (2023/1542): desde el 18 de febrero de 2027, las portátiles tienen que ser extraíbles y sustituibles por el usuario sin calor ni disolventes, con recambio durante cinco años tras la última unidad.
- Derecho a reparar (2024/1799, desde el 31 de julio de 2026): obligación de reparar del fabricante para los productos de su anexo II, piezas a precio razonable, nada de trucos contra los reparadores independientes, formulario europeo de 30 días y doce meses más de garantía si se elige reparar. Ecodiseño (2024/1781 y, para móviles y tabletas, 2023/1670: siete años de piezas y 800 ciclos al 80 %).
- La seguridad eléctrica: la corriente por el cuerpo es lo que mata; clases I, II y III; distancias de aislamiento y de fuga de varios milímetros en la red. Los aparatos de red no se abren: una reparación puede deshacer el aislamiento sin que ninguna prueba de funcionamiento lo detecte.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero diseña una tira de LED de 24 V de continua alimentada por una fuente de pared, y dice que «como está por debajo de los 75 V, no tiene que cumplir nada de seguridad». ¿Qué le contestas?</summary>

Que confunde el ámbito de una directiva con la ausencia de obligaciones. Es cierto que la tira, a 24 V de continua, queda fuera de la Directiva 2014/35/UE de baja tensión, cuyo ámbito empieza en 75 V de continua:

```python
print(directivas_ce(24, alterna=False, radio=False))  # => ['2014/30/UE (CEM)']
```

Pero sigue teniendo que cumplir la de compatibilidad electromagnética (la tira tiene, casi seguro, un controlador que conmuta los LED con PWM, que es una fuente de emisiones), RoHS y, si es un producto de consumo, el Reglamento (UE) 2023/988 de seguridad general de los productos, que exige que sea **segura** sin importar la tensión: que no se sobrecaliente, que no provoque un incendio si se enrolla sobre sí misma encendida, que sus materiales sean adecuados. Si llevara un mando por radio o wifi, entraría en la de equipos radioeléctricos, con los objetivos de seguridad sin límite de tensión.

Y la **fuente de pared**, con 230 V de entrada, sí está dentro de la de baja tensión: si la vende con la tira, el conjunto la arrastra. Lo práctico es usar una fuente ya conforme, con su marcado y su declaración, y diseñar la parte de 24 V pensando en la temperatura y la protección contra cortocircuitos (capítulo 8).
</details>

<details class="ej" markdown="1">
<summary>2. Un taller de reparación quiere anunciar que «gracias al derecho a reparar, cualquier fabricante tiene que vendernos piezas de cualquier aparato». ¿Es correcto?</summary>

No, y conviene corregirlo antes de que le cueste un disgusto. La Directiva (UE) 2024/1799 obliga al fabricante a reparar (y a ofrecer piezas y herramientas a precio razonable) **solo** para los bienes a los que se aplican los actos de su anexo II, que en la directiva publicada son: lavadoras y lavadoras-secadoras domésticas, lavavajillas, aparatos de refrigeración, pantallas electrónicas, equipos de soldadura, aspiradoras, servidores y almacenamiento de datos, teléfonos móviles, inalámbricos y tabletas, secadoras de tambor y bienes con baterías de medios de transporte ligeros. La Comisión puede añadir productos con actos delegados cuando se aprueben nuevos requisitos de reparabilidad, así que la lista hay que mirarla actualizada.

Para esos productos, además, la obligación de piezas viene a menudo de su reglamento de ecodiseño, que puede limitar algunas piezas a reparadores profesionales: el Reglamento (UE) 2023/1670 de móviles y tabletas, por ejemplo, distingue piezas para reparadores profesionales y piezas también para usuarios finales, durante al menos siete años después de dejar de vender el modelo. Lo que la directiva sí garantiza en general es que el fabricante no puede impedir que los reparadores independientes usen piezas compatibles, de segunda mano o impresas en 3D en esos productos, ni negarse a reparar porque otro haya intervenido antes. Y, en España, el taller debería comprobar en el BOE la norma que traspone la directiva y lo que añada.
</details>

<details class="ej" markdown="1">
<summary>3. En 2028 compras un ratón inalámbrico recargable cuya batería va pegada al chasis con adhesivo, y el fabricante dice que solo su servicio técnico puede cambiarla. ¿Cumple el reglamento de baterías?</summary>

Probablemente no. Desde el 18 de febrero de 2027, el artículo 11 del Reglamento (UE) 2023/1542 exige que las baterías portátiles incorporadas en un producto sean **fácilmente extraíbles y sustituibles por el usuario final** en cualquier momento de su vida útil, y define fácilmente extraíble como retirable con herramientas comercialmente disponibles, sin herramientas especializadas (salvo que vengan gratis con el producto) ni protegidas por derechos, **ni energía térmica ni disolventes**. Una batería pegada que hay que despegar con calor o con disolvente no cumple esa definición.

Las excepciones que permiten que solo la cambie un profesional independiente (no necesariamente el servicio técnico del fabricante) son los aparatos para entornos con salpicaduras, chorros o inmersión que tengan que poder lavarse, y ciertos productos sanitarios, y solo cuando sea necesario para la seguridad; y la obligación no se aplica cuando hace falta una conexión permanente con la batería por seguridad o, en productos cuya función principal es recoger datos, por la integridad de los datos. Un ratón no parece encajar en ninguna. Además, la batería tiene que estar disponible como recambio durante al menos cinco años desde la última unidad del modelo y el software no puede impedir el cambio por otra compatible. Lo que no cambia es la regla de seguridad: si al cambiarla la vieja está hinchada, no se perfora ni se dobla al sacarla, y va a un punto de recogida.
</details>
