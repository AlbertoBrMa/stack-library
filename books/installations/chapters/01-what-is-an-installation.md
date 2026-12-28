# De la acometida al enchufe

*Sistemas eléctricos de potencia* termina en las barras de baja tensión de un centro de transformación: 400 V entre fases, 230 V entre fase y neutro y unos 20 kA disponibles si algo se cortocircuita en ese punto. De ahí al enchufe de tu cocina quedan unos cientos de metros de cable y una docena de aparatos, y es en ese tramo donde pasan casi todas las cosas que ves de la electricidad: el diferencial que salta cuando arranca la lavadora, el automático que corta si enchufas el horno y la placa a la vez, el cargador del coche que obliga a cambiar la potencia contratada, las placas del tejado que hacen girar el contador al revés. También es el tramo en el que la electricidad puede matar a alguien que no sabe nada de ella, y por eso está regulado con tanto detalle.

Este capítulo dibuja el mapa de ese tramo: qué es una instalación de baja tensión según el Reglamento, en qué partes se divide y de quién es cada una, qué se le exige, quién puede diseñarla, montarla e inspeccionarla, y cómo se recorre el libro sobre una vivienda y una red concretas. Necesitas la ley de Ohm y la potencia en alterna de *Circuitos* y la idea de red de distribución de los capítulos 1 y 2 de *Sistemas eléctricos de potencia*.

!!! nota "Este libro no habilita para nada"
    Este libro es para entender y calcular, no para ejecutar. Leerlo no te habilita para montar, modificar ni reparar ninguna instalación: eso corresponde por ley a una **empresa instaladora habilitada**, que firma un certificado y responde de él, y, por encima de los umbrales de la ITC-BT-04, a un **proyecto** de un técnico titulado competente. Nada de lo que sigue propone abrir un cuadro, medir en una instalación con tensión ni cambiar un aparato: las verificaciones se explican y se calculan sobre papel. Lo que sí vas a poder hacer es leer con criterio una memoria técnica, una factura de la luz, un presupuesto o una hoja de cálculo generada por una IA, y saber qué preguntar.

## Qué es una instalación de baja tensión

La norma que manda en todo el libro es el **Reglamento electrotécnico para baja tensión** (REBT), aprobado por el Real Decreto 842/2002, de 2 de agosto, con sus 52 **instrucciones técnicas complementarias** (ITC-BT-01 a ITC-BT-52). Todo lo que se cita de él está comprobado en el texto consolidado del BOE (BOE-A-2002-18099), consultado el 28 de diciembre de 2026; el capítulo 2 explica cómo está hecho y cómo se lee.

Su artículo 2 fija el campo de aplicación por la tensión nominal: hasta 1000 V en corriente alterna (valor eficaz) y hasta 1500 V en continua (valor medio). El artículo 4 divide ese campo en tres franjas, y el mismo artículo fija lo que usa todo el libro: 230 V entre fase y neutro y 400 V entre fases en las redes trifásicas de cuatro conductores, a 50 Hz.

```python
def franja(u, continua=False):
    """Clasificación del artículo 4 del REBT por la tensión nominal, en V."""
    limites = (75, 750, 1500) if continua else (50, 500, 1000)
    nombres = ("muy baja tensión", "tensión usual", "tensión especial")
    for limite, nombre in zip(limites, nombres):
        if u <= limite:
            return nombre
    return "fuera del REBT"


print(franja(230))  # => tensión usual
print(franja(400))  # => tensión usual
print(franja(690))  # => tensión especial
print(franja(48, continua=True))  # => muy baja tensión
print(franja(800, continua=True))  # => tensión especial
print(franja(20000))  # => fuera del REBT
```

Los 690 V son la tensión de algunos motores industriales grandes; los 48 V en continua, la de muchas baterías domésticas; los 800 V en continua, un orden de magnitud habitual en las cadenas de paneles de una instalación fotovoltaica grande. Los 20 kV de la media tensión quedan fuera: los regula el reglamento de alta tensión (Real Decreto 337/2014 para los centros de transformación), y el capítulo 24 cuenta el que alimenta nuestra calle.

La tensión de 230 V no llega exacta. El Real Decreto 1955/2000, que regula la distribución, obliga al distribuidor en su artículo 104.3 a que la variación de la tensión de alimentación no pase de ±7 % de la declarada. La instalación del usuario pierde además su parte por el camino, y el REBT reparte esa caída entre los tramos (lo verás en el capítulo 3 y lo calcularás en el 7). Cuánto queda en el último enchufe es la primera cuenta que vas a hacer «con el ordenador» al final del capítulo.

## El camino de la energía

Sigue la energía desde el centro de transformación de tu barrio hasta un enchufe. El REBT y sus ITC le ponen nombre a cada tramo, y esos nombres son los que vas a leer en cualquier memoria técnica.

![Diagrama de bloques del suministro a una vivienda, de izquierda a derecha y en dos filas. Fila de arriba, sobre una banda marcada «red de distribución, de la distribuidora»: centro de transformación de 630 kVA 20/0,42 kV, línea subterránea de baja tensión de 150 m de aluminio de 240 mm², caja de seccionamiento y acometida de 8 m. Fila de abajo, sobre una banda marcada «instalación de enlace, del usuario»: caja de protección y medida con fusibles de 63 A y el contador, derivación individual de 20 m y cuadro general de mando y protección con el interruptor general automático de 40 A y los diferenciales; a su derecha, sobre una banda «instalación interior», los circuitos C1 a C10 que acaban en los enchufes y puntos de luz. Una línea horizontal discontinua entre las dos filas, que la flecha de la acometida a la caja de protección y medida cruza, marca el límite de propiedad.](figures/01-supply-chain.svg "Del centro de transformación al enchufe: red de distribución, instalación de enlace e instalación interior")

- La **red de distribución** de baja tensión sale del cuadro de baja tensión del centro de transformación (CT) y recorre la calle, casi siempre enterrada en las ciudades y aérea en muchos pueblos. Es de la empresa distribuidora y la regulan las ITC-BT-06 (aéreas) y 07 (subterráneas) y las especificaciones particulares de cada distribuidora.
- La **acometida** es el tramo de esa red que alimenta la caja general de protección. El artículo 15 del REBT la define como «parte de la instalación de la red de distribución» y dice que es responsabilidad de la empresa suministradora. La regula la ITC-BT-11.
- La **instalación de enlace** va de la caja general de protección, incluida, a los dispositivos generales de mando y protección del usuario. La ITC-BT-12 enumera sus piezas: **caja general de protección (CGP)**, **línea general de alimentación (LGA)**, elementos para la ubicación de contadores, **derivación individual (DI)**, caja para el interruptor de control de potencia y **dispositivos generales de mando y protección**. Y dice algo que muchos propietarios no saben: estas instalaciones «quedarán de propiedad del usuario, que se responsabilizará de su conservación y mantenimiento». El artículo 15 lo remacha: la CGP «señala el principio de la propiedad de las instalaciones de los usuarios».
- La **instalación interior o receptora** empieza en el cuadro: los circuitos, las canalizaciones, las tomas y los puntos de luz (ITC-BT-19 a 27 para lo general y las viviendas, y de la 28 en adelante para locales e instalaciones especiales).

En una vivienda unifamiliar la instalación de enlace se simplifica: no hay línea general de alimentación, porque solo hay un usuario, y la CGP y el contador comparten envolvente en la **caja de protección y medida (CPM)**, en la fachada o en la valla de la parcela (ITC-BT-12, esquema 2.1, y ITC-BT-13, apartado 2). En un bloque de pisos aparecen la LGA, que sube a la centralización de contadores, y una derivación individual por vivienda. El capítulo 3 recorre las dos variantes pieza a pieza.

## Qué se le pide a una instalación

El artículo 1 del REBT resume su objeto en tres finalidades: preservar la seguridad de las personas y los bienes, asegurar el funcionamiento de la instalación sin perturbar otras, y contribuir a su fiabilidad técnica y eficiencia económica. El artículo 16 lo convierte en exigencias concretas para la instalación interior, y cada una es una parte de este libro:

| Lo que pide el REBT (art. 16 y art. 12) | Dónde se estudia |
|---|---|
| Ordenar las cargas previsibles y alcanzar el equilibrio entre conductores | Previsión de cargas (capítulo 4) |
| Que los conductores aguanten la corriente sin calentarse de más y sin caer demasiado la tensión | Parte II: secciones, caídas de tensión y cortocircuitos (capítulos 5 a 9) |
| Proteger a las personas de los contactos directos e indirectos | Parte III: la corriente en el cuerpo, esquemas de tierra, diferenciales, puesta a tierra y locales especiales (capítulos 10 a 14) |
| Impedir los efectos de las sobreintensidades y las sobretensiones | Parte IV: automáticos, fusibles, selectividad y sobretensiones (capítulos 15 a 19) |
| Subdividir la instalación para que una avería afecte a la mínima parte y se pueda localizar | Circuitos de la ITC-BT-25 (capítulo 4) y selectividad (capítulo 17) |
| Medidas proporcionadas a los receptores que se conectan | Parte V: motores, iluminación, autoconsumo, recarga del coche y el centro de transformación (capítulos 20 a 24) |
| Comprobar que todo lo anterior se cumple | Parte VI: verificaciones, diagnóstico y el proyecto final (capítulos 25 a 27) |

Fíjate en el orden: primero se calcula cuánta potencia se va a pedir, después se dimensionan los cables para esa potencia, y solo entonces se eligen las protecciones que defienden a esos cables y a las personas. Una protección no se elige por el aparato que se va a enchufar, sino por el cable que protege y por la corriente de falta que puede llegar a ese punto. Esa idea, que la parte IV desarrolla a fondo, es la que más a menudo falla en las instalaciones mal hechas y en las memorias escritas deprisa.

## La vivienda y la red de referencia

Igual que *Sistemas eléctricos de potencia* tenía su alimentador de 20 kV, este libro tiene unas instalaciones de referencia que reaparecen de capítulo en capítulo, para que cada cálculo nuevo se apoye en los anteriores:

- **El centro de transformación de referencia**: 630 kVA, 20/0,42 kV, grupo Dyn11, tensión de cortocircuito del 4 %, colgado del nudo B3 del alimentador de 20 kV de *Sistemas eléctricos de potencia*. En sus barras de baja tensión hay unos 19,2 kA de cortocircuito trifásico máximo y 20,1 kA fase-tierra (capítulos 3, 8 y 24).
- **La red de BT de referencia**: 150 m de línea subterránea de aluminio, tres conductores de 240 mm² y neutro de 150 mm², hasta una caja de seccionamiento frente a la parcela, y 8 m de acometida monofásica de 50 mm² hasta la caja de protección y medida. Sus datos salen de una norma particular pública de e-distribución (capítulo 3).
- **La vivienda unifamiliar de referencia**: dos plantas y unos 165 m² útiles, con calefacción por bomba de calor aire-agua (aerotermia) y aire acondicionado; electrificación elevada, suministro monofásico a 230 V, 9.200 W de potencia prevista, interruptor general automático (IGA) de 40 A, esquema TT con un anillo de tierra en la cimentación, derivación individual de 20 m y diez circuitos. Los capítulos 4, 7 a 9, 11 a 13 y 25 la calculan pieza a pieza; los 22 y 23 le añaden placas solares, batería y cargador del coche, y el 27 la convierte en una memoria técnica completa.
- **El local comercial de referencia**: una tienda de alimentación de 250 m² con suministro trifásico de unos 40 kW, refrigeración, climatización y el motor de inducción de referencia de *Máquinas eléctricas y accionamientos* moviendo un extractor (capítulos 17 y 19).

Las corrientes de esos suministros salen de dividir la potencia por la tensión: en monofásico `I = P/U`, y en trifásico equilibrado `I = P/(√3·U)`, con U la tensión entre fases. La ITC-BT-10 fija para una vivienda unifamiliar unos escalones de potencia que coinciden con calibres normalizados del interruptor general, y el resultado lo dice sin redondeos:

```python
import math

U_FN, U_FF = 230.0, 400.0

for potencia in (5750, 9200, 14490):
    print(potencia, round(potencia / U_FN, 1))
# 5750 W -> 25 A, 9200 W -> 40 A, 14490 W -> 63 A
print(round(9200 / U_FN, 1))  # => 40.0
print(round(14490 / U_FN, 1))  # => 63.0
print(round(43648 / (math.sqrt(3) * U_FF), 1))  # => 63.0
```

Los 14.490 W monofásicos son el máximo que la distribuidora está obligada a dar en monofásico si el cliente lo pide (ITC-BT-10, apartado 7), y los 43.648 W son la potencia trifásica que cabe por un IGA de 63 A, el del local comercial. El capítulo 4 explica de dónde sale cada escalón y por qué la potencia prevista de una vivienda no es la suma de lo que tiene enchufado.

## Quién puede hacer qué

Esta es la parte que más confunde a quien llega desde otro oficio, y la que más consecuencias tiene. El REBT no deja la seguridad en manos de la buena voluntad: el artículo 18, que desarrolla el 12.3 de la Ley 21/1992 de Industria, condiciona la puesta en servicio de toda instalación a un procedimiento con cinco pasos.

![Diagrama de bloques del procedimiento del artículo 18 del REBT. De arriba abajo: documentación técnica, que es un proyecto firmado por un técnico titulado competente por encima de los umbrales de la ITC-BT-04 o una memoria técnica de diseño en el resto; ejecución por una empresa instaladora habilitada, con dirección de obra del técnico si hubo proyecto; verificaciones previas de la empresa instaladora según la ITC-BT-05; inspección inicial por un organismo de control, solo en los casos de la ITC-BT-05; certificado de instalación emitido por la empresa instaladora; registro en el órgano competente de la comunidad autónoma, que diligencia el certificado; y la distribuidora, que conecta solo con el certificado diligenciado. A un lado, el titular, que encarga el trabajo, recibe las instrucciones de uso con el esquema unifilar y debe mantener la instalación sin modificarla por su cuenta.](figures/01-who-does-what.svg "El procedimiento del artículo 18: del papel a la conexión")

1. **Documentación técnica antes de ejecutar.** Según la ITC-BT-04, es un **proyecto**, redactado y firmado por un técnico titulado competente, en los casos que enumera con sus límites de potencia (en una vivienda unifamiliar, a partir de 50 kW; en un local de pública concurrencia, siempre), o una **memoria técnica de diseño** (MTD), en impreso de la comunidad autónoma, en todos los demás. La MTD la puede firmar la propia empresa instaladora o un técnico. El capítulo 2 recorre la tabla completa de la ITC-BT-04.
2. **Ejecución por una empresa instaladora.** El artículo 18.2 es tajante: «Las instalaciones eléctricas deberán ser realizadas únicamente por empresas instaladoras». Desde la reforma del Real Decreto 560/2010, el texto ya no habla de «instaladores autorizados»: una empresa instaladora en baja tensión es una persona física o jurídica que ha presentado una **declaración responsable** ante su comunidad autónoma, cuenta con al menos un instalador en baja tensión cualificado, los medios técnicos del apéndice I de la ITC-BT-03 (medidor de aislamiento, telurómetro, comprobador de diferenciales…) y un seguro de responsabilidad civil de al menos 600.000 € por siniestro en la categoría básica (IBTB) y 900.000 € en la especialista (IBTE). La especialista hace falta, entre otras cosas, para las redes de distribución, los locales con riesgo de incendio o explosión, los quirófanos y las instalaciones generadoras de 10 kW o más (ITC-BT-03, apartado 3.2). Si hubo proyecto, la obra la dirige un técnico titulado.
3. **Verificaciones previas.** Al acabar, la empresa instaladora mide y comprueba la instalación (ITC-BT-05, apartados 2.1 y 3): aislamiento, continuidad de los conductores de protección, resistencia de tierra, disparo de los diferenciales. El capítulo 25 explica qué se mide y qué resultado cabe esperar en la vivienda de referencia.
4. **Inspección inicial**, solo para las instalaciones de «especial relevancia» que lista la ITC-BT-05 en su apartado 4.1: industriales con proyecto de más de 100 kW, locales de pública concurrencia, locales con riesgo de incendio o explosión de clase I (salvo garajes de menos de 25 plazas), locales mojados de más de 25 kW, piscinas de más de 10 kW, quirófanos, alumbrado exterior de más de 5 kW y estaciones de recarga del vehículo eléctrico que necesiten proyecto. La hace un **organismo de control** (OCA) acreditado, que califica la instalación de favorable, condicionada o negativa según los defectos que encuentre. Esas mismas instalaciones pasan inspección periódica cada 5 años, y las zonas comunes de los edificios de viviendas de más de 100 kW, cada 10 (apartado 4.2). Una vivienda unifamiliar normal no tiene ni inicial ni periódica.
5. **Certificado de instalación y registro.** La empresa instaladora emite el **certificado de instalación**, firmado por un instalador de la empresa, que declara expresamente que la instalación cumple el REBT, las especificaciones particulares de la distribuidora y el proyecto o la MTD (ITC-BT-04, apartado 5.4). Es lo que se conoce como «boletín». Se presenta en la comunidad autónoma, que lo diligencia, y sin esa copia diligenciada la distribuidora no puede conectar la instalación a su red (artículo 18.3).

El **titular** también tiene obligaciones. Recibe, junto al certificado, unas instrucciones de uso y mantenimiento que incluyen como mínimo un esquema unifilar y un croquis del trazado (artículo 19), y el artículo 20 le pide mantener la instalación en buen estado, «absteniéndose de intervenir en las mismas para modificarlas»: si hay que modificarla, lo hace una empresa instaladora. Para el Reglamento, incluso mantener y reparar es actividad de la empresa instaladora (la ITC-BT-03, apartado 2.1, la define como quien «realiza, mantiene o repara» las instalaciones); y añadir un circuito para el aire acondicionado, cambiar el diferencial por otro de distinto tipo o subir el calibre del automático porque «salta mucho» son modificaciones en toda regla, con su documentación y su certificado.

!!! nota "La IA, el tutorial y la memoria técnica"
    Un asistente de IA te puede redactar en un minuto una memoria técnica con muy buena pinta: tablas de circuitos, secciones, caídas de tensión. Lo que no puede es firmarla ni responder de ella, y con frecuencia mezcla ediciones del Reglamento, copia tablas de otros países o aplica la tabla de un sistema de instalación que no es el tuyo. Leer este libro te sirve para revisarla como revisarías un *pull request*: comprobando cada número contra su fuente. La firma la pone otro, y su firma significa que lo ha comprobado él.

## Con el ordenador

¿Cuánta tensión llega al último enchufe de la vivienda en el peor caso que el reglamento permite? Junta tres límites: el distribuidor puede entregarte hasta un 7 % menos de 230 V en la caja de protección y medida (RD 1955/2000, art. 104.3); la derivación individual de un único usuario sin LGA puede caer hasta el 1,5 % (ITC-BT-15, apartado 3), y cada circuito interior de una vivienda hasta el 3 % (ITC-BT-25, apartado 3). Las caídas del REBT se expresan en porcentaje de la tensión nominal, así que se restan en voltios:

```python
U_N = 230.0
u_cpm = U_N * (1 - 0.07)
caida_di = 0.015 * U_N
caida_interior = 0.03 * U_N
u_enchufe = u_cpm - caida_di - caida_interior
print(round(u_cpm, 1))  # => 213.9
print(round(caida_di + caida_interior, 2))  # => 10.35
print(round(u_enchufe, 2))  # => 203.55
print(round(100 * (1 - u_enchufe / U_N), 1))  # => 11.5
```

En el peor caso legal, el último enchufe ve 203,6 V, un 11,5 % por debajo de los 230 V nominales. Para una carga resistiva, como un calefactor o el horno, la potencia va con el cuadrado de la tensión (*Circuitos*, capítulo 4):

```python
fraccion = (u_enchufe / U_N) ** 2
print(round(100 * fraccion, 1))  # => 78.3
print(round(2000 * fraccion))  # => 1566
```

Un calefactor de 2000 W da 1566 W. No es una avería: es lo que el reparto de caídas del reglamento admite cuando se acumulan los tres límites, y por eso los fabricantes diseñan los aparatos para una banda de tensión y no para un valor exacto. Es también la razón de que el capítulo 7 no se conforme con cumplir cada límite por separado: los compensa entre la derivación individual y los circuitos, como permite la propia ITC-BT-25, y calcula la tensión real con la resistencia del cable a su temperatura.

Prueba a cambiar los porcentajes por los de un bloque de pisos con contadores centralizados en un solo lugar (LGA 0,5 % y DI 1 %, ITC-BT-14 y 15) y comprueba cuánto mejora el último enchufe.

## Avería

Una vivienda unifamiliar construida en 2005, con electrificación básica, tiene un IGA de 25 A y una derivación individual de 6 mm² de cobre y 15 m desde la caja de protección y medida. Sus dueños instalan una bomba de calor aire-agua y piden a su comercializadora subir la potencia contratada de 5,75 kW a 9,2 kW. La respuesta llega por correo: para dar de alta esa potencia hace falta un certificado de instalación nuevo. «Si el contador es inteligente y el cable aguanta 40 A, ¿por qué no basta con cambiar el contrato?»

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La potencia que se puede contratar está limitada por lo que admite la instalación, y lo que admite la instalación es lo que dice su certificado. La ITC-BT-10 (apartado 2.2) define la potencia prevista de una vivienda como «la capacidad máxima de la instalación, definida ésta por la intensidad asignada del interruptor general automático», y la especificación particular de la distribuidora lo aplica al pie de la letra: en la NRZ103 de e-distribución (apartado 10.2), el valor del IGA «vendrá determinado por la potencia máxima admisible de la instalación (potencia prevista o instalada), reflejada en el CIE». Con un IGA de 25 A, el certificado dice 5.750 W, y subir de ahí es una modificación de la instalación, no del contrato.

Además, no es verdad que el cable «aguante» sin más. La derivación individual no solo tiene que soportar la corriente: tiene que mantener la caída de tensión por debajo del 1,5 % (un único usuario sin LGA). Con el método simplificado de la Guía Técnica de Aplicación (anexo 2, fórmula de la sección para monofásico y conductividad del cobre a 70 °C, 48 m/(Ω·mm²)):

```python
GAMMA_CU_70 = 48.0          # m/(Ω·mm²), cobre a 70 °C (Guía, anexo 2, tabla 3)
e = 0.015 * 230             # V, 1,5 %
for potencia in (5750, 9200):
    seccion = 2 * potencia * 15 / (GAMMA_CU_70 * e * 230)
    print(potencia, round(seccion, 2))
print(round(2 * 9200 * 15 / (GAMMA_CU_70 * e * 230), 2))  # => 7.25
```

Para 5.750 W bastaban 4,53 mm² y los 6 mm² cumplían. Para 9.200 W hacen falta 7,25 mm², así que la sección normalizada siguiente es 10 mm²: hay que cambiar la derivación individual, además del IGA (a 40 A) y de añadir el circuito C8 de la calefacción con su diferencial, porque la vivienda pasa a electrificación elevada. Todo eso lo hace una empresa instaladora, que emite el certificado nuevo con la potencia máxima admisible de 9.200 W. La solución correcta no es subir el calibre del IGA para que «no salte»: eso dejaría un cable de 6 mm² protegido por un automático de 40 A y una caída de tensión fuera de reglamento, justo lo que el certificado existe para impedir.
</details>

## Resumen

- El REBT (Real Decreto 842/2002 y sus 52 ITC-BT) regula las instalaciones de hasta 1000 V en alterna y 1500 V en continua; la distribución es a 230/400 V y 50 Hz, con ±7 % de tolerancia en la tensión de suministro (RD 1955/2000, art. 104.3).
- Del centro de transformación al enchufe: red de distribución y acometida (de la distribuidora), instalación de enlace (de la CGP a los dispositivos generales de mando y protección, propiedad del usuario) e instalación interior. En una unifamiliar, la CGP y el contador van juntos en la caja de protección y medida.
- El REBT pide prever las cargas, dimensionar los conductores, proteger a las personas y a la instalación y subdividirla; cada exigencia es una parte del libro, y las protecciones se eligen por el cable y la corriente de falta, no por el aparato.
- Antes de ejecutar hay proyecto (técnico titulado, por encima de los umbrales de la ITC-BT-04) o memoria técnica de diseño; ejecuta y verifica una empresa instaladora habilitada por declaración responsable; un organismo de control inspecciona solo los casos de la ITC-BT-05; el certificado de instalación, diligenciado por la comunidad autónoma, es requisito para conectar.
- El titular mantiene la instalación pero no la modifica: cambiar un IGA, añadir un circuito o subir potencia por encima de lo certificado pasa por una empresa instaladora.
- En el peor caso legal, el último enchufe de una vivienda ve unos 203,6 V (−11,5 %), y una carga resistiva da el 78 % de su potencia.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Dónde empieza la propiedad del usuario en una vivienda unifamiliar con caja de protección y medida, y en un bloque de pisos? ¿Por qué importa saberlo?</summary>

En los dos casos empieza en la caja general de protección, incluida: el artículo 15 del REBT dice que la CGP «señala el principio de la propiedad de las instalaciones de los usuarios», y la ITC-BT-12 que las instalaciones de enlace, que empiezan en ella, «quedarán de propiedad del usuario». En la unifamiliar, la CGP está dentro de la caja de protección y medida, así que desde ella (fusibles incluidos) todo es del propietario. En un bloque, la CGP, la línea general de alimentación y la centralización de contadores son de la comunidad de propietarios, y cada derivación individual, de su vivienda.

Importa porque el propietario responde de su conservación: si se quema la LGA de un bloque, la reparación la paga la comunidad, no la distribuidora, y la hace una empresa instaladora. Lo que sí sigue siendo de la distribuidora es la acometida y la red, y el contador puede ser suyo en alquiler; los precintos de la CGP y del equipo de medida no se tocan, porque la ITC-BT-13 solo deja actuar sobre las conexiones con la LGA «previa comunicación a la empresa suministradora».
</details>

<details class="ej" markdown="1">
<summary>2. Repite el cálculo de la tensión en el último enchufe para un piso de un bloque con contadores centralizados en un solo lugar. ¿Cuánto da?</summary>

Con contadores totalmente centralizados, la LGA puede caer un 0,5 % (ITC-BT-14) y la derivación individual un 1 % (ITC-BT-15); el circuito interior sigue en el 3 %:

```python
u_bloque = 230 * 0.93 - (0.005 + 0.01 + 0.03) * 230
print(round(u_bloque, 2))  # => 203.55
```

Sale exactamente lo mismo, 203,55 V: el reglamento reparte el mismo 1,5 % entre la LGA y la DI que en la unifamiliar se queda entero la DI. No es casualidad: el reparto está pensado para que el presupuesto total de caída desde la CGP sea el mismo en los dos esquemas. Con contadores centralizados en más de un lugar (LGA 1 % y DI 0,5 %), vuelve a sumar 1,5 %.
</details>

<details class="ej" markdown="1">
<summary>3. Una hoja de cálculo generada por una IA para la reforma de un piso dice: «el propietario puede cambiar el diferencial de tipo AC por uno de tipo A él mismo, al ser una sustitución por un aparato mejor». ¿Qué le responderías?</summary>

Que no. El artículo 20 del REBT obliga al titular a abstenerse de intervenir en la instalación para modificarla, y el 18.2 reserva la ejecución a las empresas instaladoras. Cambiar un diferencial es trabajar dentro del cuadro, con riesgo de contacto directo con partes en tensión aguas arriba del aparato (el IGA y los bornes de entrada siguen alimentados aunque abras los automáticos), y el diferencial nuevo tiene que ser compatible con el resto: intensidad asignada no menor que la del IGA (ITC-BT-25, apartado 2.1), sensibilidad de 30 mA, selectividad con otros diferenciales en serie y poder de corte o de cortocircuito suficiente para la corriente de falta de ese punto. Que el tipo A sea mejor que el AC para las cargas electrónicas actuales es cierto (capítulo 12), y es una buena mejora que pedir a una empresa instaladora, que la documentará. Una hoja de cálculo que confunde «mejor aparato» con «cambio sin consecuencias» es exactamente el tipo de error que este libro te enseña a ver.
</details>
