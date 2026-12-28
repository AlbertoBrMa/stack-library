# De la red al cuadro

Entre las barras de baja tensión del centro de transformación y el interruptor general de tu cuadro hay una cadena de piezas que casi nadie mira: una línea enterrada bajo la acera, una caja en la fachada con fusibles y un contador, un cable que entra en casa. Cada una tiene su propia instrucción técnica, su dueño y su razón de ser, y cada una es una impedancia en serie que decide dos números que van a aparecer en todo el libro: cuánta tensión llega cuando la casa consume y cuánta corriente llega cuando algo se cortocircuita.

Este capítulo recorre esa cadena, la **instalación de enlace** y lo que tiene delante, siguiendo las ITC-BT-11 a 17 y las especificaciones de una distribuidora concreta, y fija la **red de BT de referencia** que usarán los capítulos de cálculo. Termina con la primera cuenta seria del libro: la corriente de cortocircuito en la caja de protección y medida de la vivienda, que es la que decide qué interruptores se pueden montar detrás. Necesitas la idea de impedancia de *Circuitos* (capítulo 22) y el cortocircuito de *Sistemas eléctricos de potencia* (capítulos 13 a 16).

## La red de BT que llega a tu calle

El REBT no dice qué cable lleva la red de una distribuidora: dice cómo tiene que ser una red subterránea (ITC-BT-07) y deja que cada distribuidora normalice sus materiales en sus especificaciones particulares (artículo 14). Para tener datos reales y públicos, este libro toma los de **e-distribución** (el grupo Endesa), en su especificación **NRZ002**, «Especificaciones particulares para instalaciones de distribución en baja tensión», edición 2.ª de octubre de 2020, aprobada por resolución de 29 de enero de 2021 y vigente en la página de especificaciones del Ministerio de Industria (consultada el 28 de diciembre de 2026). Otras distribuidoras usan materiales parecidos con otros códigos; los números concretos de este capítulo son los de esa norma.

Lo que dice la NRZ002 de las líneas subterráneas (LSBT):

- Cables unipolares de **aluminio** con aislamiento de polietileno reticulado (XLPE) y cubierta de poliolefina, tipo **XZ1 0,6/1 kV**, cuatro por circuito: tres fases y el neutro.
- En las líneas principales, **240 mm²** o 150 mm² de fase, con el neutro de 150 o 95 mm²; en el resto de líneas y acometidas, 50, 95, 150 o 240 mm².
- Los cables van en tubo enterrado a 0,70 m, con 90 °C como temperatura máxima del conductor en servicio y 250 °C durante un cortocircuito de hasta 5 s.
- Protección en el cuadro de BT del centro de transformación con fusibles gG de alto poder de corte, de **250 A** como máximo para el cable de 240 mm².

Con eso fijamos la **red de BT de referencia**: del centro de transformación de referencia (630 kVA, 20/0,42 kV, Dyn11, colgado del alimentador de 20 kV de *Sistemas eléctricos de potencia*) sale una LSBT de **3×240 + 1×150 mm² Al, de 150 m**, hasta una **caja de seccionamiento** frente a la parcela de la vivienda, y de ahí una **acometida monofásica de 2×50 mm² Al, de 8 m**, hasta la caja de protección y medida.

![Esquema unifilar de la red de BT de referencia, de arriba abajo. Transformador de 630 kVA 20/0,42 kV Dyn11 con el neutro de baja tensión a tierra. Barra de BT del centro de transformación, con 19,2 kA trifásicos y 20,1 kA fase-tierra máximos. Fusible gG de 250 A de la salida. Línea subterránea XZ1 de 3×240 + 1×150 mm² de aluminio y 150 m. Caja de seccionamiento. Acometida monofásica de 2×50 mm² de aluminio y 8 m. Caja de protección y medida con fusibles de 63 A y contador. Derivación individual de 20 m hasta el cuadro de la vivienda, con el IGA de 40 A. Al lado de cada punto, la corriente de cortocircuito fase-neutro máxima y mínima: barras del CT 20,1 y 17,6 kA, caja de seccionamiento 3,89 y 2,85 kA, caja de protección y medida 3,40 y 2,45 kA.](figures/03-reference-feeder.svg "La red de BT de referencia, del centro de transformación a la vivienda")

La resistencia de los cables la da la propia NRZ002 (tablas 6 y 7), a 20 °C y a 90 °C, junto a la reactancia con los cables en triángulo dentro de un tubo. La subida con la temperatura es la de *Circuitos* (capítulo 3), con el coeficiente del aluminio que usa la norma, 0,00403 °C⁻¹:

```python
ALFA_AL = 0.00403            # 1/°C (NRZ002)
R20 = {50: 0.641, 95: 0.320, 150: 0.206, 240: 0.125}     # Ω/km (NRZ002, tabla 6)
X = {50: 0.095, 95: 0.089, 150: 0.087, 240: 0.085}       # Ω/km (NRZ002, tabla 7)


def r(seccion, temperatura):
    return R20[seccion] * (1 + ALFA_AL * (temperatura - 20))


print(round(r(240, 90), 4))  # => 0.1603
print(round(r(150, 90), 4))  # => 0.2641
print(round(r(240, 90) / X[240], 2))  # => 1.89
```

Los 0,160 Ω/km a 90 °C coinciden con los de la tabla. Fíjate en la última cifra: incluso en el cable más grueso de la red, la resistencia es casi el doble que la reactancia. En la media tensión de *Sistemas eléctricos de potencia* mandaba la reactancia; en baja tensión manda la resistencia, y por eso aquí la temperatura del cable pesa tanto en las caídas de tensión y en las corrientes de cortocircuito.

¿Cuánto puede llevar esa línea? La NRZ002 (tabla 9) da 336 A para el cable de 240 mm² en sus condiciones de referencia (cuatro cables en un tubo, 0,70 m de profundidad, terreno a 25 °C con resistividad térmica de 1 K·m/W), y 312 A si se protege con fusible gG de 250 A; el capítulo 6 explica de dónde salen esos números y cómo se corrigen. La potencia trifásica que deja pasar el fusible es `√3 · 400 V · 250 A ≈ 173 kW`, y el transformador de 630 kVA da unos 909 A en el lado de 400 V: con salidas de 250 A, el cuadro del centro de transformación alimenta tres o cuatro líneas como la nuestra. El capítulo 4 calcula cuántas viviendas caben en cada una.

## La acometida

La **acometida** (ITC-BT-11) es la parte de la red que alimenta la caja general de protección. Es de la distribuidora, que la construye y responde de ella (artículo 15 del REBT). Puede ser aérea posada sobre fachada, aérea tensada sobre postes, subterránea o mixta; en todos los casos, por terreno público salvo servidumbre, por el trazado más corto y, en general, una sola por edificio o finca.

Su sección se calcula por la carga prevista según la ITC-BT-10, la intensidad admisible y una caída de tensión que la propia distribuidora reparte en su red para que en la CGP se cumpla el ±7 % del Real Decreto 1955/2000 (capítulo 1). La NRZ002 da una tabla orientativa: 50 mm² de aluminio hasta 50 kW en una red trifásica de 400 V; 95 mm² hasta 75 kW; 150 mm² hasta 100 kW; 240 mm² hasta 180 kW. Y dice que las acometidas «serán siempre trifásicas», con una excepción en nota: las que van de la red a cajas de protección y medida monofásicas. Esa es la nuestra: dos conductores de 50 mm² de aluminio, fase y neutro.

## La caja general de protección y la caja de protección y medida

La **caja general de protección** (CGP, ITC-BT-13) aloja los fusibles que protegen la línea general de alimentación y marca el principio de la propiedad del usuario. Lo que exige la ITC:

- Cortacircuitos fusibles en todas las fases, con poder de corte al menos igual a la corriente de cortocircuito prevista en ese punto. El neutro no lleva fusible: es una conexión amovible, a la izquierda de las fases.
- Tipo aprobado en las especificaciones de la distribuidora; grado de protección IP43 e IK08 una vez instalada, y precintable.
- Preferentemente en la fachada, en un lugar de libre y permanente acceso; con acometida subterránea, siempre en un nicho con puerta (IK10), con su parte inferior a 30 cm del suelo como mínimo; si la fachada no da a la vía pública, en el límite entre la propiedad pública y la privada.

Cuando solo hay uno o dos usuarios alimentados desde el mismo sitio no hay línea general de alimentación, y la CGP y el contador se juntan en la **caja de protección y medida** (CPM, ITC-BT-13, apartado 2): mismas exigencias, sin montaje superficial, con el visor del contador entre 0,7 y 1,8 m de altura y grado IK09. La NRZ103 de e-distribución (edición 2.ª, septiembre de 2018) la admite para uno o dos usuarios hasta 63 A en conjunto (un suministro monofásico hasta 14,490 kW), y su tabla final fija los fusibles: para un monofásico de hasta 9,20 kW, **63 A**; de 10,35 a 14,49 kW, 100 A. Nuestra vivienda de 9,2 kW lleva fusibles de 63 A en su CPM.

## Los esquemas de enlace

La ITC-BT-12 dibuja cómo se combinan las piezas según cuántos usuarios haya y dónde estén los contadores. Los dos que vas a ver casi siempre:

![Dos esquemas unifilares de instalación de enlace, uno al lado del otro. A la izquierda, esquema 2.1 para un solo usuario: acometida, caja de protección y medida con su fusible y su contador, derivación individual y dispositivos generales de mando y protección con el IGA. A la derecha, esquema 2.2.2 para varios usuarios con los contadores centralizados en un lugar: acometida, caja general de protección con su fusible, línea general de alimentación, interruptor general de maniobra de la centralización, embarrado general, y tres derivaciones que bajan en paralelo, cada una con su fusible de seguridad, su contador, su derivación individual y su IGA en la vivienda.](figures/03-link-schemes.svg "Esquemas 2.1 y 2.2.2 de la ITC-BT-12: un usuario y contadores centralizados")

- **Esquema 2.1, un solo usuario**: la CGP y el equipo de medida coinciden en el mismo lugar, no hay línea general de alimentación y «el fusible de seguridad coincide con el fusible de la CGP». Es el de la vivienda unifamiliar. El 2.2.1 lo extiende a dos usuarios alimentados desde el mismo lugar.
- **Esquema 2.2.2, contadores centralizados en un lugar**: el normal en bloques de viviendas, edificios de oficinas y concentraciones de industrias. La CGP alimenta una **línea general de alimentación** (LGA) que llega a la **centralización de contadores**, y de ella sale una **derivación individual** (DI) por usuario. El 2.2.3 reparte los contadores en varios lugares (por plantas, por ejemplo).

## Línea general de alimentación y centralización de contadores

La **LGA** (ITC-BT-14) enlaza la CGP con la centralización. Cuatro conductores unipolares de cobre o aluminio, tres fases y neutro, de 0,6/1 kV, no propagadores del incendio y con emisión de humos y opacidad reducida; sección uniforme y sin empalmes; como mínimo 10 mm² de cobre o 16 mm² de aluminio. El neutro se dimensiona para el desequilibrio y los armónicos previsibles (capítulo 21), con aproximadamente la mitad de la sección de fase y sin bajar de los valores de su tabla 1. La caída de tensión máxima es del **0,5 %** si los contadores están totalmente centralizados y del **1 %** si están en varios lugares. Discurre por zonas comunes, y si sube por el edificio lo hace por un conducto de obra de al menos 30×30 cm, registrable y con cortafuegos cada tres plantas.

La **centralización de contadores** (ITC-BT-16) va en un armario si hay hasta 16 contadores y en un local propio si hay más, en la planta baja, el entresuelo o el primer sótano. Eléctricamente es una sucesión de unidades funcionales: interruptor general de maniobra (obligatorio con más de dos usuarios; de 160 A como mínimo para previsiones de hasta 90 kW y de 250 A hasta 150 kW), embarrado general con los **fusibles de seguridad** de cada derivación individual, medida, embarrado de protección y bornes de salida. Con contadores de telegestión, la derivación ya no necesita el hilo de mando para el cambio de tarifa.

## La derivación individual

La **derivación individual** (ITC-BT-15) va del embarrado o la CPM a los dispositivos generales de mando y protección del usuario, y es la pieza de la instalación de enlace que más se calcula, porque es larga, es de cada usuario y carga con toda su potencia:

- Fase, neutro y **conductor de protección** (y el hilo de mando, salvo contadores de telegestión), de cobre o aluminio, normalmente unipolares de 450/750 V, o de 0,6/1 kV si van enterrados o son multiconductores; no propagadores del incendio y de baja emisión de humos.
- **Sección mínima de 6 mm²** en fase, neutro y protección. Sin empalmes, sección uniforme. Totalmente independiente de las de otros usuarios: nada de neutro o protección comunes.
- Tubos de al menos 32 mm de diámetro exterior y con sección para ampliar la de los conductores un 100 %.
- **Caída de tensión máxima: 0,5 %** con contadores concentrados en más de un lugar, **1 %** con contadores totalmente concentrados y **1,5 %** en suministros de un único usuario sin LGA. La nuestra, de 20 m, tiene el 1,5 %.

Con el método simplificado de la Guía Técnica de Aplicación (anexo 2), la sección por caída de tensión en monofásico es `S = 2·P·L / (γ·e·U)`, con γ la conductividad del conductor a su temperatura de servicio: 48 m/(Ω·mm²) para cobre a 70 °C, la de un cable termoplástico, y 44 para cobre a 90 °C, la de uno de XLPE (tabla 3 del anexo).

```python
def seccion_caida(potencia, longitud, gamma, porcentaje, u=230.0):
    """Sección mínima en mm² de una línea monofásica por caída de tensión (Guía, anexo 2)."""
    e = porcentaje / 100 * u
    return 2 * potencia * longitud / (gamma * e * u)


print(round(seccion_caida(9200, 20, 48, 1.5), 2))  # => 9.66
print(round(seccion_caida(9200, 20, 44, 1.5), 2))  # => 10.54
```

Con un cable termoplástico (70 °C) bastan 10 mm²; con uno de XLPE, que puede trabajar más caliente y por tanto con más resistencia, el método pide 10,54 mm² y obliga a subir a 16 mm². No es una contradicción: el método simplificado supone el cable a su temperatura máxima, y el XLPE la tiene más alta. El capítulo 7 hace el cálculo bien, con la resistencia a la temperatura real que alcanza el cable con su corriente y con la reactancia, y elige la sección de la vivienda de referencia; aquí basta con ver que la elección del tipo de cable cambia la sección.

## Dispositivos generales de mando y protección

La instalación de enlace termina en el cuadro del usuario (ITC-BT-17), lo más cerca posible de la entrada de la derivación individual: en una vivienda, junto a la puerta de entrada, nunca en dormitorios ni baños, entre 1,4 y 2 m de altura. Como mínimo contiene:

- Un **interruptor general automático** (IGA) de corte omnipolar, con protección contra sobrecargas y cortocircuitos, independiente del interruptor de control de potencia, con **poder de corte de al menos 4.500 A** y, en cualquier caso, suficiente para la corriente de cortocircuito de ese punto.
- Un **interruptor diferencial** general, o uno por grupo de circuitos que los proteja a todos.
- Un automático por circuito interior.
- La protección contra sobretensiones, si la ITC-BT-23 la exige (capítulo 18).

El **interruptor de control de potencia** (ICP) era el aparato de la distribuidora que cortaba si se pasaba de la potencia contratada. Con los contadores de telegestión esa función la hace el propio contador: la NRZ103 dice que, como el control de potencia en los contratos solo se aplica hasta 15 kW y puede hacerlo el contador, la distribuidora no pide ni el ICP ni su caja. Cuando «salta la luz» por pasarte de potencia en una casa con contador inteligente, el que abre es el contador, en la CPM, y se vuelve a conectar cuando la carga ha bajado (según el modelo, con un pulsador del propio contador o de forma automática); cuando salta el IGA, es por una sobrecarga o un cortocircuito de la instalación.

## La corriente de cortocircuito en la caja de protección y medida

El artículo 15.3 del REBT obliga a las distribuidoras a facilitar «los valores máximos previsibles de las potencias o corrientes de cortocircuito de sus redes», y la ITC-BT-13 y la 17 piden que fusibles e IGA corten esa corriente. ¿Cuánto vale en la vivienda de referencia?

Un cortocircuito entre fase y neutro en la CPM recorre un bucle: la fuente (el transformador y, detrás, la red de 20 y 132 kV), la fase de la LSBT y de la acometida hasta el punto de falta, y el neutro de vuelta. La impedancia de la fuente vista desde la barra de BT del centro de transformación la calcula pandapower con la red completa de *Sistemas eléctricos de potencia*, como en su capítulo 16: en el caso de red máxima, Z1 = 0,003809 + j0,012660 Ω y Z0 = 0,002860 + j0,011075 Ω. Para una falta fase-neutro con el neutro del transformador unido rígidamente a tierra, el bucle de la fuente es `(2·Z1 + Z0)/3` (componentes simétricas, capítulo 15 de ese libro), y a él se suman la fase y el neutro de cada tramo de cable:

```python
import math

U0 = 400 / math.sqrt(3)
FUENTE = {"max": (2 * complex(0.003809, 0.012660) + complex(0.002860, 0.011075)) / 3,
          "min": (2 * complex(0.003975, 0.012467) + complex(0.002800, 0.010844)) / 3}
C = {"max": 1.10, "min": 0.95}
TEMPERATURA = {"max": 20, "min": 90}


def bucle_red(m_lsbt, m_acometida, temperatura):
    """Fase + neutro de la LSBT (240/150) y de la acometida (50/50), en Ω."""
    lsbt = complex(r(240, temperatura) + r(150, temperatura), X[240] + X[150]) * m_lsbt / 1000
    acom = complex(2 * r(50, temperatura), 2 * X[50]) * m_acometida / 1000
    return lsbt + acom


def ik1(m_lsbt, m_acometida, caso):
    z = FUENTE[caso] + bucle_red(m_lsbt, m_acometida, TEMPERATURA[caso])
    return C[caso] * U0 / abs(z)


print(round(ik1(0, 0, "max")))  # => 20122
print(round(ik1(150, 8, "max")))  # => 3402
print(round(ik1(150, 8, "min")))  # => 2452
print(round(abs(FUENTE["max"] + bucle_red(150, 8, 20)), 5))  # => 0.07467
```

En barras del centro de transformación salen los 20,12 kA de pandapower: el cálculo a mano y el programa ven la misma fuente. En la CPM, tras 158 m de cable, quedan **3,40 kA** como máximo y **2,45 kA** como mínimo. La impedancia del bucle pasa de 0,0126 Ω a 0,0747 Ω: el cable pesa cinco veces más que todo lo que hay aguas arriba, transformador incluido. En baja tensión, la corriente de cortocircuito la deciden los metros de cable.

Las dos hipótesis siguen la IEC 60909 (capítulo 16 de *Sistemas eléctricos de potencia*) con una simplificación que el capítulo 8 refina:

- **Máxima**: red de 132 kV en su potencia de cortocircuito máxima, factor de tensión c = 1,10 y conductores fríos, a 20 °C. Es la que decide el poder de corte de los aparatos.
- **Mínima**: red en su potencia mínima, c = 0,95 (el que usa la NRZ002 «según la norma UNE 60909-0») y conductores a 90 °C, su temperatura máxima de servicio. Es la que decide si las protecciones llegan a disparar. La IEC calcula la resistencia a la temperatura que alcanza el conductor al final del cortocircuito, más alta; el capítulo 8 lo hace así y compara.

!!! nota "El factor cmin de pandapower"
    Si repites el cálculo mínimo con `calc_sc(..., case="min", lv_tol_percent=10)` de pandapower 3.5, en barras del centro de transformación obtienes 15,885 kA trifásicos y 16,691 kA fase-tierra, no 16,77 y 17,62 kA. La diferencia no está en la red sino en el factor de tensión: con una tolerancia del 10 % en baja tensión, pandapower usa cmin = 0,90 (lo fija su función `_add_c_to_ppc`), y la NRZ002 calcula con 0,95. Con la misma impedancia, 0,90/0,95 explica todo el 5,3 % de diferencia. Cuando compares un resultado tuyo con el de un programa, comprueba primero que usáis los mismos factores.

![Gráfica de la corriente de cortocircuito fase-neutro en la caja de protección y medida, en kA, frente a la longitud de la línea subterránea de 240 mm² entre el centro de transformación y la caja de seccionamiento, de 0 a 300 m, con la acometida de 8 m siempre incluida. Dos curvas decrecientes: la máxima, que empieza en 13,1 kA a 0 m y baja a 3,40 kA a 150 m y a 1,95 kA a 300 m, y la mínima, que empieza en 10,2 kA y baja a 2,45 kA a 150 m. Una línea horizontal discontinua marca 4,5 kA, el poder de corte mínimo del IGA, que la curva máxima cruza hacia los 101 m. Una línea vertical marca la vivienda de referencia a 150 m y otra, discontinua, los 277 m que protege el fusible gG de 250 A según la NRZ002.](figures/03-ik-distance.svg "Corriente de cortocircuito fase-neutro en la CPM según la distancia al centro de transformación")

## Con el ordenador

La curva de la figura responde a una pregunta práctica: **¿a partir de qué distancia del centro de transformación basta un IGA de 4,5 kA montado justo al lado de la CPM?** Como `ik1` baja de forma monótona con la longitud, se puede buscar por bisección:

```python
def distancia_para(corriente, m_acometida=8.0, caso="max"):
    """Metros de LSBT a partir de los que la corriente en la CPM baja de `corriente`, en A."""
    lo, hi = 0.0, 1000.0
    for _ in range(60):
        mitad = (lo + hi) / 2
        if ik1(mitad, m_acometida, caso) > corriente:
            lo = mitad
        else:
            hi = mitad
    return hi


print(round(distancia_para(4500)))  # => 101
print(round(distancia_para(6000)))  # => 63
print(round(distancia_para(10000)))  # => 17
```

A menos de 101 m del centro de transformación, un aparato de 4,5 kA en la CPM no podría cortar el cortocircuito máximo; a menos de 63 m, tampoco uno de 6 kA, y a menos de 17 m, ni uno de 10 kA. Pero el IGA no está en la CPM, sino al final de la derivación individual, que añade su propio bucle. Para 20 m de cobre de 10 mm² en fase y neutro (la sección más pequeña que admitía arriba el cable termoplástico: el peor caso, no la derivación de referencia, que el capítulo 7 fija en 16 mm²), a 20 °C (56 m/(Ω·mm²), la conductividad del cobre a 20 °C de la misma tabla de la Guía), y despreciando su reactancia, que en secciones tan pequeñas es mucho menor que la resistencia:

```python
def bucle_di(metros, seccion, gamma=56.0):
    return 2 * metros / (gamma * seccion)


for m_lsbt in (0, 15, 150):
    z = FUENTE["max"] + bucle_red(m_lsbt, 8, 20) + bucle_di(20, 10)
    print(m_lsbt, round(1.10 * U0 / abs(z)))
z = FUENTE["max"] + bucle_red(0, 8, 20) + bucle_di(20, 10)
print(round(1.10 * U0 / abs(z)))  # => 2945
z16 = FUENTE["max"] + bucle_red(0, 8, 20) + bucle_di(20, 16)
print(round(1.10 * U0 / abs(z16)))  # => 4236
```

Incluso con la vivienda pegada al centro de transformación, los 20 m de derivación individual dejan la corriente en el cuadro en 2,95 kA, por debajo de 4,5 kA; con la derivación de referencia, de 16 mm², 4,24 kA, todavía por debajo (con los 150 m de red de la vivienda de referencia, el capítulo 8 calcula 2118 A). Es la razón de que el REBT pueda fijar 4.500 A como mínimo general para el IGA de una vivienda: la derivación individual limita la corriente. Y es también la razón de que ese mínimo no valga siempre: prueba con un cuadro a 2 m de la CPM.

## Avería

Una cafetería ocupa los bajos de un edificio de oficinas a 15 m del centro de transformación de referencia, en la misma calle. Tiene suministro trifásico con su CGP en la fachada, la centralización de contadores en el portal, y su cuadro general en la barra, a **3 m** de la centralización, con una derivación individual de 4×16 mm² de cobre. La memoria técnica justifica el IGA de 4,5 kA con una sola frase: «poder de corte de 4.500 A según ITC-BT-17». En una inspección, el organismo de control pide la corriente de cortocircuito en el cuadro.

Para no complicar el bucle con el reparto entre fases, estima la falta fase-neutro con la misma red de referencia: 15 m de LSBT, 8 m de acometida (aquí trifásica de 50 mm², con fase y neutro de 50 mm²) y 3 m de derivación individual de 16 mm².

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

```python
z = FUENTE["max"] + bucle_red(15, 8, 20) + bucle_di(3, 16)
print(round(1.10 * U0 / abs(z)))  # => 8425
```

Unos 8,4 kA fase-neutro en el cuadro, casi el doble de lo que puede cortar el IGA. Si un cortocircuito franco ocurre justo en el cuadro, el IGA no está garantizado para cortarlo: puede soldar sus contactos o reventar, y la falta solo se despejaría por los fusibles de la CGP o de la centralización, con el cuadro ya dañado. La frase de la memoria confunde un mínimo («de 4.500 A como mínimo») con un valor suficiente; la misma ITC-BT-17 dice a continuación que el poder de corte será suficiente «para la intensidad de cortocircuito que pueda producirse en el punto de su instalación». Además, en un suministro trifásico la falta trifásica puede ser mayor que la fase-neutro, y el capítulo 8 la calcula.

Hay dos soluciones correctas, y las dos las decide y documenta quien firma: un IGA con poder de corte asignado de al menos 10 kA, o la **filiación** (protección de acompañamiento) con un aparato aguas arriba que limite la corriente, si el fabricante la garantiza en sus tablas para esa combinación (capítulo 17). La que no vale es la de la memoria: citar el mínimo del reglamento sin calcular el punto.
</details>

## Resumen

- La red de BT de referencia, con datos de la NRZ002 de e-distribución: LSBT XZ1 0,6/1 kV de 3×240 + 1×150 mm² Al, 150 m, protegida con gG 250 A en el CT de 630 kVA; acometida monofásica de 2×50 mm² Al, 8 m; CPM con fusibles de 63 A. En BT la resistencia del cable supera a su reactancia (0,160 frente a 0,085 Ω/km en el de 240 mm² a 90 °C).
- La acometida (ITC-BT-11) es de la distribuidora; desde la CGP o la CPM (ITC-BT-13), todo es del usuario: LGA (ITC-BT-14: mínimo 10 mm² Cu o 16 mm² Al, caída 0,5 o 1 %), centralización de contadores (ITC-BT-16), derivación individual (ITC-BT-15: mínimo 6 mm², caída 0,5, 1 o 1,5 %) y cuadro (ITC-BT-17).
- Esquemas de la ITC-BT-12: 2.1 para un usuario (CPM, sin LGA) y 2.2.2 para contadores centralizados (CGP, LGA, centralización, una DI por usuario).
- El IGA tiene al menos 4,5 kA de poder de corte y, siempre, el suficiente para la corriente de cortocircuito del punto; con contadores de telegestión, el control de potencia lo hace el contador.
- En la CPM de la vivienda de referencia: Ik1 máxima 3,40 kA y mínima 2,45 kA, con un bucle de 0,0747 Ω en el que el cable pesa cinco veces más que la fuente. La derivación individual limita la corriente en el cuadro, pero un cuadro pegado a la CGP cerca del CT puede ver más de 8 kA.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la CGP lleva fusibles en las fases y no en el neutro, y por qué el neutro es una «conexión amovible»?</summary>

Si el neutro llevara un fusible y se fundiera, la instalación quedaría con fases sin neutro: en una instalación trifásica con cargas monofásicas, los receptores de fases distintas quedarían en serie entre dos fases, a 400 V repartidos según sus impedancias, y los de menos consumo recibirían más de 230 V (es la avería del neutro cortado que calcula el capítulo 26). Por eso el neutro nunca se protege solo: o no se corta, o se corta a la vez que las fases y se cierra antes que ellas. La conexión amovible (una pletina que se quita con herramienta) permite seccionar el neutro a propósito para trabajar o medir aislamientos, pero no se abre sola por una sobrecorriente. En la LGA y la DI, la protección del neutro la deciden la ITC-BT-14 y la 22 en función de su sección y de los armónicos (capítulo 21).
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la corriente de cortocircuito fase-neutro máxima en la caja de seccionamiento si la línea fuera de 150 mm² con neutro de 95 mm² en lugar de 240/150. ¿Cuánto cambia?</summary>

Basta con cambiar las secciones en el bucle de la línea:

```python
lsbt_150 = complex(r(150, 20) + r(95, 20), X[150] + X[95]) * 0.150
print(round(1.10 * U0 / abs(FUENTE["max"] + lsbt_150)))  # => 2793
print(round(1.10 * U0 / abs(FUENTE["max"] + bucle_red(150, 0, 20))))  # => 3891
```

De 3,89 kA a 2,79 kA: un 28 % menos, porque la resistencia del bucle pasa de 0,331 a 0,526 Ω/km (fase más neutro). Una red más delgada da menos corriente de cortocircuito, lo que alivia el poder de corte de los aparatos pero complica lo contrario: que la falta mínima, al final de las líneas, sea suficiente para fundir los fusibles de cabecera en menos de 5 s. Por eso la NRZ002 limita la longitud protegida de cada sección con cada fusible (su tabla 17: 277 m para el 240/150 con gG 250 A y transformador de 630 kVA).
</details>

<details class="ej" markdown="1">
<summary>3. Un vecino te enseña la factura: «potencia contratada 4,6 kW». Su casa tiene un IGA de 40 A. ¿Qué limita realmente su consumo, y qué pasa si enciende horno, placa y secadora a la vez?</summary>

La potencia contratada la vigila el contador de telegestión: 4,6 kW a 230 V son 20 A, y si el consumo se mantiene por encima (con el margen y el retardo que aplique el contador), el contador abre el suministro y lo rearma cuando la carga baja. El IGA de 40 A, en cambio, protege la instalación: define la potencia máxima admisible (9.200 W) para la que están dimensionados la derivación individual y el cuadro, y solo dispara por encima de eso o ante un cortocircuito. Con horno (unos 3 kW), placa (hasta 7 kW) y secadora (2,5 kW), la demanda supera tanto la contratada como los 9,2 kW, así que primero cortará el contador y, si no lo hiciera, el IGA. La solución no es subir el IGA, sino contratar más potencia, hasta los 9,2 kW que admite la instalación, o repartir los consumos en el tiempo (capítulo 4).
</details>
