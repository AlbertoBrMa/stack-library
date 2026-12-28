# Qué es un sistema eléctrico de potencia

Cuando enciendes el horno, en algún sitio de la Península una turbina tiene que empujar un poco más. No mañana ni dentro de una hora: en ese mismo instante, porque la red apenas guarda energía. Entre la turbina y tu horno hay un alternador de 20 kV, un transformador que sube a 400 kV, cientos de kilómetros de línea, varias subestaciones que vuelven a bajar la tensión y un centro de transformación en tu barrio. Todo eso, junto con las protecciones que lo vigilan y el centro de control que lo gobierna, es un **sistema eléctrico de potencia**: probablemente la máquina más grande que ha construido nadie, y una que funciona sin parar.

En los libros anteriores viste las piezas sueltas: los fasores y la potencia en alterna (capítulos 21 y 24 de *Circuitos*), el transformador real y el alternador síncrono (capítulos 6, 7 y 17 de *Máquinas eléctricas y accionamientos*), el inversor trifásico (capítulo 21 de *Máquinas*), el mismo que, con otro control, conecta una planta solar a la red. Este libro las junta. Al terminar este capítulo sabrás qué hace cada nivel de tensión y por qué existe, por qué generación y consumo tienen que coincidir en cada instante, qué hace el software que opera la red, cómo es la red española en cifras y cuál es la **red de referencia** que usaremos en medio libro, con su primer flujo de cargas calculado por pandapower.

## De la central al enchufe

Un sistema eléctrico se divide en cuatro tramos, cada uno con su tensión y su oficio.

![Esquema unifilar del camino de la energía, de izquierda a derecha. Un generador síncrono de una central produce a 20 kV y un transformador elevador lo sube a 400 kV, la red de transporte. En una subestación, un transformador baja a 132 kV, la distribución en alta tensión; en otra subestación, otro transformador baja a 20 kV, la media tensión, de la que cuelga una carga industrial. Al final, un centro de transformación baja a 400/230 V, la baja tensión, de la que cuelgan las viviendas. Debajo de cada tramo se rotula su nombre: generación, transporte, distribución en alta, media tensión y baja tensión.](figures/01-generation-to-socket.svg "Del alternador al enchufe: cada transformador cambia de tramo y de tensión")

- **Generación.** Los alternadores de las centrales térmicas, nucleares e hidráulicas producen a unos 10–25 kV: más tensión exigiría más aislamiento dentro de la máquina, donde no cabe. Los parques eólicos y fotovoltaicos producen a baja tensión, a través de inversores, y la suben a media tensión dentro del propio parque.
- **Transporte.** Un transformador elevador sube la tensión a 400 o 220 kV, los dos niveles de la red de transporte española. Es una red **mallada**: cada subestación está unida a varias, de modo que si una línea se cae la energía encuentra otro camino.
- **Distribución.** Las subestaciones de transformación bajan a la alta tensión de distribución (132, 66 o 45 kV, según la zona) y después a media tensión (20 o 15 kV). La media tensión se reparte en **alimentadores** que suelen explotarse en forma **radial**: una sola ruta desde la subestación hasta cada cliente, aunque haya cables de reserva para reconfigurar.
- **Baja tensión.** Un centro de transformación, en un local de un edificio o en una caseta, baja de 20 kV a 400/230 V. De allí salen los cables de la calle hasta las acometidas.

¿Por qué tantos escalones? En el capítulo 24 de *Circuitos* viste el argumento de las pérdidas: con la misma potencia, multiplicar la tensión por k divide la corriente por k y las pérdidas por k². Hay otro argumento, igual de importante: **lo que cabe por un conductor**. Un cable se calienta con la corriente, no con la potencia, así que su límite es una intensidad. La potencia trifásica que lleva es S = √3·U·I, con U la tensión entre fases: la misma corriente lleva más potencia cuanto más alta es la tensión.

```python
import math

def mva_por_ka(u_kv):
    """Potencia aparente trifásica (MVA) que lleva 1 kA a una tensión de línea dada (kV)."""
    return math.sqrt(3) * u_kv * 1.0

for u in (400, 220, 132, 20, 0.4):
    print(u, "kV:", round(mva_por_ka(u), 1), "MVA")
print(round(mva_por_ka(400), 1))  # => 692.8
print(round(mva_por_ka(20), 1))  # => 34.6
```

```text
400 kV: 692.8 MVA
220 kV: 381.1 MVA
132 kV: 228.6 MVA
20 kV: 34.6 MVA
0.4 kV: 0.7 MVA
```

Un circuito de 400 kV con 1 kA mueve casi 700 MVA, lo que produce un grupo nuclear grande. A 20 kV, la misma corriente mueve 35 MVA, lo justo para un polígono industrial. Y a 400 V, 0,7 MVA: unas decenas de viviendas. Por eso la tensión baja a medida que la energía se reparte: cada tramo lleva la potencia de los que cuelgan de él.

Las pérdidas cuentan la misma historia. Con una línea de 100 km y 0,06 Ω/km por fase (los valores de la red de referencia de este libro), llevar 300 MW a distintas tensiones cuesta:

```python
def perdidas_linea(p_mw, u_kv, r_ohm):
    """Corriente (kA) y pérdidas (MW y %) al llevar p_mw con cos φ = 1 por una línea trifásica."""
    i_ka = p_mw / (math.sqrt(3) * u_kv)
    p_perd = 3 * i_ka ** 2 * r_ohm                    # kA² · Ω = MW
    return round(i_ka, 3), round(p_perd, 2), round(100 * p_perd / p_mw, 2)

print(perdidas_linea(300, 400, 6.0))  # => (0.433, 3.38, 1.13)
print(perdidas_linea(300, 220, 6.0))  # => (0.787, 11.16, 3.72)
print(perdidas_linea(300, 132, 6.0))  # => (1.312, 30.99, 10.33)
```

A 132 kV la línea pierde un 10 % y además supera 1 kA, el límite térmico del conductor de la red de referencia. En la práctica, cada nivel de tensión usa conductores distintos (más gruesos y en haces en 400 kV; el capítulo 5 lo cuenta), pero la lección se mantiene: **la tensión se elige por la potencia y la distancia**. Grandes flujos y cientos de kilómetros, 400 kV; repartir por una comarca, 132 o 66 kV; un barrio, 20 kV.

## Por qué todo pasa en el mismo instante

Una batería de móvil guarda la energía de unas horas de uso. La red, por sí misma, casi nada: los cables y los transformadores almacenan algo de energía en sus campos eléctricos y magnéticos, pero son milisegundos de consumo. Lo único grande que guarda energía en una red clásica son las **masas giratorias**: los rotores de los alternadores y las turbinas, que giran sincronizados a 3000 rpm (o a menos, con más polos) y llevan energía cinética.

El tamaño de esa reserva se mide con la **constante de inercia** H: los segundos que la máquina podría dar su potencia nominal solo con su energía cinética. Un valor habitual en un turbogenerador está entre 2 y 10 s (el capítulo 20 lo trata con detalle). Con números redondos:

```python
H = 5.0          # s: constante de inercia de un turbogenerador típico (dato orientativo)
S_N = 500.0      # MVA: potencia nominal

energia_mj = H * S_N
print(energia_mj)  # => 2500.0
# Si de repente la demanda supera a la turbina en 50 MW, el rotor pone la diferencia:
fraccion_perdida = 50 * 1.0 / energia_mj               # MJ perdidos en 1 s, sobre el total
velocidad = math.sqrt(1 - fraccion_perdida)             # E ∝ ω²
print(round(fraccion_perdida, 3), round(velocidad, 4))  # => 0.02 0.9899
```

Si una central de 50 MW se desconecta y nadie reacciona, la energía que falta sale de los rotores, que frenan: si este generador estuviera solo, en un segundo perdería un 2 % de su energía cinética, que es un 1 % de su velocidad (la energía va con el cuadrado de la velocidad). Con todas las máquinas de una red sincronizadas, la frenada es de todas a la vez, y se ve como una **bajada de la frecuencia**. Por eso la frecuencia es la señal de que la generación y la demanda no cuadran: si baja, falta generación; si sube, sobra. Los reguladores de las centrales la vigilan y corrigen en segundos (capítulo 22).

Esto tiene una consecuencia que cambia todo el diseño de la red: **la energía no se pide, se consume**. Nadie avisa al sistema antes de encender un horno. El operador prevé la demanda, programa la generación para cubrirla y mantiene reservas que responden solas a la frecuencia. La red funciona como una cuenta bancaria sin saldo: cada salida tiene que tener su entrada en el mismo instante.

La generación que llega por inversores, como la fotovoltaica y casi toda la eólica moderna, no tiene masa girando sincronizada con la red: su inercia, vista desde la red, es la que le dé su control. Cuanta más generación por inversores hay, menos energía cinética guarda el sistema y más rápido cae la frecuencia ante una pérdida. Es uno de los grandes temas de hoy, y la parte VI del libro lo trata. El 28 de abril de 2025 la Península Ibérica se quedó sin suministro en pocos segundos; el capítulo 22 lo cuenta con el informe oficial, sin especular más allá de lo que dice.

## La red española en cifras

Red Eléctrica (del grupo Redeia) es en España el **transportista único** (dueña de casi toda la red de 400 y 220 kV) y el **operador del sistema**: decide en tiempo real qué centrales producen y cuánto, para que la red funcione con seguridad. Las **distribuidoras** son dueñas de la red desde la alta tensión de distribución hasta tu contador; las **comercializadoras** te venden la energía; y el mercado, gestionado por OMIE, fija el precio cada día (capítulo 27).

Las cifras del año 2025, de la nota de prensa de Red Eléctrica «El sistema eléctrico español en 2025» (11 de marzo de 2026), que resume su *Informe del sistema eléctrico español 2025*:

| Magnitud (España, 2025) | Valor |
|---|---|
| Demanda de energía eléctrica | 256.086 GWh (+2,8 % sobre 2024) |
| Demanda contando el autoconsumo | 269.753 GWh |
| Punta de demanda peninsular | 40.070 MW (15 de enero, 20:57) |
| Potencia de generación instalada | 142,5 GW (150,8 GW con autoconsumo) |
| Potencia de almacenamiento | 3.427 MW |
| Producción renovable | 55,5 % (56,6 % con autoconsumo) |
| Red de transporte | 46.155 km de circuito |
| Capacidad de transformación | 99.071 MVA |
| Saldo exportador | 12.794 GWh |

![Gráfica de barras horizontales con el reparto de la generación eléctrica en España en 2025, sin autoconsumo, según Red Eléctrica: eólica 21,6 %, nuclear 19 %, solar fotovoltaica 18,4 %, ciclo combinado 16,8 %, hidráulica 12,4 % y el resto de tecnologías, 11,8 %. Las barras renovables están en azul y las no renovables en gris; el resto, que mezcla de las dos, en amarillo.](figures/01-generation-mix-2025.svg "La generación de 2025 por tecnologías, sin autoconsumo (Red Eléctrica)")

Algunas cuentas con estas cifras ayudan a hacerse una idea:

```python
demanda_gwh = 256_086
punta_mw = 40_070
horas = 8760

potencia_media_mw = demanda_gwh * 1000 / horas
print(round(potencia_media_mw))  # => 29234
print(round(potencia_media_mw / punta_mw, 2))  # => 0.73
print(round(142.5e3 / punta_mw, 1))  # => 3.6
```

La demanda media es de unos 29 GW, el 73 % de la punta (aunque esa punta es solo la peninsular, sin las islas, así que el cociente es aproximado). Y hay 3,6 veces más potencia instalada que la punta peninsular. No es derroche: el sol no da potencia de noche, el viento va y viene, y una nuclear para a recargar. La potencia instalada de una tecnología renovable dice poco de lo que produce en un momento dado; por eso el operador piensa en **potencia firme** y en reservas, no en potencia instalada.

Otras dos cosas que conviene saber de la red española: la Península forma parte del área síncrona de Europa continental (gira a 50 Hz en sincronismo con Francia, Alemania o Polonia), pero unida al resto de Europa solo a través de Francia, con una capacidad de intercambio pequeña para su tamaño, lo que la hace una «casi isla» eléctrica; y los sistemas de Canarias, Ceuta y Melilla funcionan aislados, mientras que Baleares está unida a la Península por un enlace submarino.

## Operar el sistema: lo que hace el software

El operador no ve cables: ve datos. Miles de medidas (tensiones, flujos de potencia, posiciones de interruptores) llegan cada pocos segundos al centro de control desde las subestaciones por el **SCADA** (*Supervisory Control And Data Acquisition*). Encima corre el **EMS** (*Energy Management System*), un conjunto de programas que son, en buena parte, el temario de este libro:

1. **Estimación de estado.** Las medidas tienen errores y huecos. Con más medidas que incógnitas y el modelo de la red, un ajuste por mínimos cuadrados da el estado más probable: la tensión y el ángulo de cada nudo. Es un flujo de cargas al revés.
2. **Flujo de cargas** (capítulos 8–12): dadas la generación y la demanda, calcula tensiones y flujos. Es el cálculo más usado de la ingeniería eléctrica.
3. **Análisis de contingencias** (capítulo 10): repite el flujo de cargas quitando cada línea o grupo, de uno en uno, y avisa si alguna pérdida dejaría otra línea sobrecargada o una tensión fuera de límites. Es el **criterio N-1**: la red tiene que aguantar la pérdida de cualquier elemento sin consecuencias.
4. **Cortocircuitos y protecciones** (capítulos 13–19): con cuánta corriente se encontrará cada interruptor y si las protecciones dispararán en el orden correcto.
5. **Control de frecuencia y despacho** (capítulos 22 y 27): qué central sube cuánto para mantener la frecuencia y el intercambio con Francia en su sitio, al menor coste.

En España, la operación se hace desde el centro de control eléctrico de Red Eléctrica (CECOEL), y desde 2006 un centro específico, el CECRE, vigila y gobierna la generación renovable, que es mucha y cambia deprisa. Si alguna vez revisas un script de flujo de cargas o un estudio de acceso de una planta solar, estás tocando una pieza de esta cadena.

## El método de este libro

Cada algoritmo se programa **a la vista**, con la biblioteca estándar de Python (`cmath`, `math`), para que veas cada cuenta. Después se **contrasta** con una herramienta real: **pandapower**, una biblioteca libre de análisis de redes muy usada en investigación y en empresas de distribución, que hace flujos de cargas, cortocircuitos según la IEC 60909, estimación de estado y flujos óptimos. Es lo mismo que hace *Bases de datos* con PostgreSQL: entiendes el mecanismo escribiéndolo y compruebas que la herramienta de verdad dice lo mismo.

Todos los ejemplos de este libro usan pandapower 3.5 y se han probado con CPython 3.14 y 3.15. Al importarlo, filtramos sus avisos de versión, y al calcular un flujo pasamos `numba=False`, porque sin numba instalado lo avisaría por la salida.

Las cifras de este libro son de tres clases, y siempre se dice cuál es cuál: **modelos** (la red de referencia, inventada para el libro con valores realistas), **datos de norma** (de la IEC o de un reglamento, citados por número y contados desde fuentes públicas) y **datos de una red real** (de Red Eléctrica, ENTSO-E o el BOE, con la fuente y el año). Y todo está calculado o simulado: este libro no tiene prácticas de mesa.

## La red de referencia

Para la mayor parte del libro usaremos una red de transporte pequeña, con siete nudos: cinco a 220 kV (N1 a N5) y dos a 20 kV (G1 y G3), donde están los alternadores. Es lo bastante pequeña para calcularla a mano y lo bastante mallada para que pasen cosas interesantes: hay caminos paralelos, un nudo con la tensión un poco baja y una línea que lleva mucha más potencia que las demás.

![Esquema unifilar de la red de referencia. Arriba, el generador G1 de 500 MVA en el nudo G1 de 20 kV, unido por el transformador T1 de 500 MVA al nudo N1 de 220 kV; a la derecha, el generador G3 de 250 MVA en el nudo G3 de 20 kV, unido por el transformador T3 de 250 MVA al nudo N3. Las líneas de 220 kV son: L12 de N1 a N2, 60 km; L13 de N1 a N3, 80 km; L24 de N2 a N4, 50 km; L34 de N3 a N4, 40 km; L35 de N3 a N5, 70 km; y L45 de N4 a N5, 30 km. De N2 cuelga la carga C2 de 200 MW y 80 Mvar, de N4 la C4 de 150 MW y 50 Mvar y de N5 la C5 de 100 MW y 40 Mvar.](figures/01-reference-network.svg "La red de referencia del libro: siete nudos, dos generadores y tres cargas")

Los datos completos:

| Elemento | Datos |
|---|---|
| Líneas de 220 kV (todas por km) | r = 0,06 Ω/km, x = 0,40 Ω/km, c = 9,0 nF/km; intensidad máxima 1,0 kA |
| Longitudes | L12 60 km, L13 80 km, L24 50 km, L34 40 km, L35 70 km, L45 30 km |
| Transformadores 220/20 kV, YNd | T1 500 MVA, T3 250 MVA; vk = 12 %, vkr = 0,3 %; sin pérdidas en vacío |
| G1 | nudo de referencia (*slack*): 1,05 p.u. y 0°; 500 MVA; X″d = 0,20 p.u. |
| G3 | nudo PV: 150 MW y 1,04 p.u.; 250 MVA; X″d = 0,20 p.u. |
| Cargas (P y Q constantes) | C2 200 MW + 80 Mvar, C4 150 MW + 50 Mvar, C5 100 MW + 40 Mvar |

Todavía no conoces todos los términos de la tabla, y no pasa nada: el **por unidad** (p.u.) es el capítulo 3; los parámetros de las líneas, el 5; los transformadores (y por qué este, que en la realidad sería un YNd11, se modela sin desfase), el 7; los tipos de nudo, el 8; la reactancia subtransitoria X″d, el 13. Lo que importa ahora es la idea: G1 es el nudo de referencia, el que pone la potencia que falte para cuadrar el balance (incluidas las pérdidas, que no se conocen hasta resolver), y G3 produce una potencia fija y regula su tensión.

En pandapower, la red se construye con una función. Es la misma, letra por letra, en todos los capítulos que la usan:

```python
import warnings
warnings.filterwarnings("ignore")
import pandapower as pp

def red_referencia():
    net = pp.create_empty_network(sn_mva=100, f_hz=50)
    n = [pp.create_bus(net, 220, name=f"N{i}") for i in range(1, 6)]
    g1 = pp.create_bus(net, 20, name="G1")
    g3 = pp.create_bus(net, 20, name="G3")
    linea = dict(r_ohm_per_km=0.06, x_ohm_per_km=0.40, c_nf_per_km=9.0, max_i_ka=1.0,
                 r0_ohm_per_km=0.18, x0_ohm_per_km=1.20, c0_nf_per_km=5.0)
    for i, j, km in [(1, 2, 60), (1, 3, 80), (2, 4, 50), (3, 4, 40), (3, 5, 70), (4, 5, 30)]:
        pp.create_line_from_parameters(net, n[i - 1], n[j - 1], km, **linea, name=f"L{i}{j}")
    for lado_bt, lado_at, s in [(g1, n[0], 500), (g3, n[2], 250)]:
        pp.create_transformer_from_parameters(
            net, lado_at, lado_bt, sn_mva=s, vn_hv_kv=220, vn_lv_kv=20, vk_percent=12, vkr_percent=0.3,
            pfe_kw=0, i0_percent=0, shift_degree=0, vector_group="YNd", vk0_percent=12, vkr0_percent=0.3,
            mag0_percent=100, mag0_rx=0, si0_hv_partial=0.9)
    pp.create_gen(net, g1, p_mw=0, vm_pu=1.05, slack=True, sn_mva=500, vn_kv=20, xdss_pu=0.20,
                  rdss_ohm=0.011, cos_phi=0.85, name="G1")
    pp.create_gen(net, g3, p_mw=150, vm_pu=1.04, sn_mva=250, vn_kv=20, xdss_pu=0.20,
                  rdss_ohm=0.022, cos_phi=0.85, name="G3")
    for k, p, q in [(2, 200, 80), (4, 150, 50), (5, 100, 40)]:
        pp.create_load(net, n[k - 1], p_mw=p, q_mvar=q, name=f"C{k}")
    return net

net = red_referencia()
print(len(net.bus), len(net.line), len(net.trafo), len(net.gen), len(net.load))  # => 7 6 2 2 3
```

Los datos homopolares de las líneas y los transformadores (`r0`, `x0`, `vk0`…) no se usan hasta las faltas a tierra del capítulo 15; van aquí para que la función sea siempre la misma.

Un flujo de cargas es una llamada:

```python
pp.runpp(net, numba=False)
tensiones = [(nombre, round(v, 4), round(a, 2))
             for nombre, v, a in zip(net.bus.name, net.res_bus.vm_pu, net.res_bus.va_degree)]
for t in tensiones:
    print(t)
print(round(net.res_gen.p_mw.iloc[0], 2), round(net.res_gen.q_mvar.iloc[0], 2))  # => 307.78 122.88
print(round(net.res_line.pl_mw.sum() + net.res_trafo.pl_mw.sum(), 2))  # => 7.78
print(round(net.res_line.loading_percent.iloc[0], 1))  # => 59.7
```

```text
('N1', 1.0225, -3.9)
('N2', 0.9696, -9.68)
('N3', 1.0011, -7.23)
('N4', 0.9736, -9.98)
('N5', 0.9728, -10.13)
('G1', 1.05, 0.0)
('G3', 1.04, -3.32)
```

Lee el resultado como lo leería un operador:

- **El balance cuadra con pérdidas.** Las cargas suman 450 MW. G3 da sus 150 MW fijos y G1, el nudo de referencia, 307,78 MW: los 300 que faltan más 7,78 MW de pérdidas en líneas y transformadores, un 1,7 % de lo transportado.
- **Los ángulos bajan hacia las cargas.** G1 está a 0° y N5, el nudo más alejado, a −10,1°. La potencia activa corre «cuesta abajo» en ángulo; el capítulo 2 explica por qué.
- **Las tensiones bajan hacia donde se consume reactiva.** N2, con la carga más grande (200 MW y 80 Mvar) alimentada sobre todo por L12 desde N1, está a 0,97 p.u. Es deliberado: en el capítulo 11 la subirás.
- **L12 es la línea cargada.** Lleva 214 MW desde N1, casi el 60 % de su límite térmico. Es el camino corto de G1 a la carga más grande.

## Mapa del libro

El libro sigue el orden en que un ingeniero se encuentra con la red:

1. **La red y sus herramientas** (capítulos 1–4): la potencia activa y reactiva entre dos nudos, el sistema por unidad y las matrices que describen una red entera.
2. **Los componentes** (5–7): de dónde salen los parámetros de una línea, sus modelos según la longitud, y los transformadores, generadores y cargas en por unidad.
3. **Flujo de cargas** (8–12): el problema, Gauss-Seidel y Newton-Raphson programados a la vista, el flujo en continua y las contingencias, el control de tensión y un proyecto: tu propio flujo de cargas completo.
4. **Faltas y protecciones** (13–19): el cortocircuito trifásico, las componentes simétricas, las faltas desequilibradas y el neutro, el método de la IEC 60909, las protecciones de sobreintensidad, distancia y diferencial, y un proyecto: un relé digital en el ATmega328P.
5. **Estabilidad y control** (20–24): la ecuación de oscilación y las áreas iguales, la estabilidad transitoria multimáquina en la red de 9 nudos del IEEE, el control de frecuencia, la estabilidad de tensión y un simulador de estabilidad.
6. **La red con renovables** (25–28): los inversores conectados a red, la calidad de suministro, el despacho económico y el mercado, y un proyecto final con fotovoltaica en un alimentador de media tensión.

## Con el ordenador

El primer experimento usa la red de referencia tal cual: ¿qué pasa si la carga C2 crece? Sube su potencia activa de 50 en 50 MW, con la misma reactiva, y apunta la tensión de N2, la carga de L12, la potencia de G1 y las pérdidas.

```python
def con_c2(p_mw):
    net = red_referencia()
    net.load.loc[net.load.name == "C2", "p_mw"] = p_mw
    pp.runpp(net, numba=False)
    perdidas = net.res_line.pl_mw.sum() + net.res_trafo.pl_mw.sum()
    return (round(float(net.res_bus.vm_pu.iloc[1]), 4),
            round(float(net.res_line.loading_percent.iloc[0]), 1),
            round(float(net.res_gen.p_mw.iloc[0]), 1), round(float(perdidas), 2))

for p in (200, 250, 300, 350, 400):
    print(p, con_c2(p))
print(con_c2(400)[1] > 100)  # => True
```

```text
200 (0.9696, 59.7, 307.8, 7.78)
250 (0.9628, 69.3, 359.9, 9.9)
300 (0.955, 79.4, 412.4, 12.43)
350 (0.9463, 89.7, 465.4, 15.4)
400 (0.9364, 100.4, 518.9, 18.86)
```

Tres cosas que mirar:

1. **Las pérdidas crecen más deprisa que la carga.** De 200 a 400 MW en C2 (la demanda total pasa de 450 a 650 MW, un 44 % más), las pérdidas pasan de 7,8 a 18,9 MW: casi dos veces y media. Es el I² de las pérdidas.
2. **Con 400 MW, L12 pasa del 100 % de su límite térmico.** El flujo de cargas no se queja: resuelve las ecuaciones y te da el resultado. Vigilar los límites es cosa tuya, o del análisis de contingencias del capítulo 10.
3. **G1 da 519 MW, más que sus 500 MVA nominales.** Tampoco se queja: el nudo de referencia pone lo que haga falta. En el capítulo 9 añadirás los límites de reactiva de los generadores; los de activa son cosa del despacho (capítulo 27).

La lección vale para cualquier herramienta de cálculo de redes: **un flujo de cargas que converge no es una red que funciona**. Te dice dónde quedarían las tensiones y los flujos; si eso es aceptable lo decides comparando con los límites.

## Avería

Un compañero te pasa un script, generado con ayuda de una IA, que construye la red de referencia con pandapower. Funciona y converge, pero algo no cuadra. Estos son sus resultados:

| Nudo | N1 | N2 | N3 | N4 | N5 |
|---|---|---|---|---|---|
| Tensión (p.u.) | 1,0159 | 1,0150 | 1,0155 | 1,0150 | 1,0150 |

Las pérdidas totales son 1,01 MW, y la carga de L12 es del 58 %. ¿Qué está mal?

<details class="ej" markdown="1">
<summary>Solución</summary>

Las tensiones de los cinco nudos de 220 kV son prácticamente iguales: no hay caída en las líneas. Y las pérdidas (1,01 MW) son casi todas de los transformadores. Las líneas parecen no tener impedancia, pero sí llevan corriente (L12 va al 58 %, como antes). La explicación: el script creó las líneas con **1 km de longitud**, en vez de 60, 80, 50… pandapower multiplica `r_ohm_per_km` y `x_ohm_per_km` por `length_km`, así que cada línea quedó con 0,06 + j0,40 Ω: nada a 220 kV.

```python
mala = red_referencia()
mala.line.length_km = 1.0
pp.runpp(mala, numba=False)
print([round(v, 4) for v in mala.res_bus.vm_pu.iloc[:5]])  # => [1.0159, 1.015, 1.0155, 1.015, 1.015]
print(round(mala.res_line.pl_mw.sum() + mala.res_trafo.pl_mw.sum(), 2))  # => 1.01
```

Es un error típico de los scripts generados: pasar la impedancia **total** de la línea en el parámetro **por kilómetro** (o al revés), o dejar la longitud por defecto. Las pistas para detectarlo, sin mirar el código: tensiones demasiado planas y pérdidas demasiado pequeñas para la potencia que se transporta. La lección general: ante un resultado, pregúntate si su orden de magnitud es razonable. Una red de 220 kV con cientos de megavatios tiene caídas de tensión de unos pocos por ciento y pérdidas del 1–3 %.
</details>

## Resumen

- Un sistema eléctrico tiene cuatro tramos: **generación** (10–25 kV en bornes del alternador), **transporte** (400 y 220 kV en España, red mallada), **distribución** (132/66/45 kV y luego 20/15 kV, explotada en radial) y **baja tensión** (400/230 V).
- La tensión se elige por la potencia y la distancia: un conductor está limitado por la corriente y la potencia que lleva es √3·U·I; además, las pérdidas caen con el cuadrado de la tensión.
- La red casi no almacena energía: generación y demanda coinciden en cada instante, y la diferencia la ponen los rotores, que frenan o aceleran. Por eso **la frecuencia** indica el desequilibrio.
- España en 2025 (Red Eléctrica): 256.086 GWh de demanda, punta peninsular de 40.070 MW, 142,5 GW instalados, 55,5 % de producción renovable y 46.155 km de circuito de transporte.
- El operador trabaja con software: SCADA, estimación de estado, flujo de cargas, análisis de contingencias (N-1), cortocircuitos y control de frecuencia.
- La **red de referencia** tiene siete nudos, dos generadores y tres cargas; su flujo de cargas da 7,78 MW de pérdidas, N2 a 0,97 p.u. y L12 al 60 %.
- Un flujo de cargas que converge no comprueba límites: eso es trabajo del ingeniero.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un parque fotovoltaico de 40 MW se conecta a 20 kV o a 132 kV. ¿Qué corriente lleva en cada caso con factor de potencia 1? ¿Cuál de los dos te parece razonable, si un alimentador aéreo de media tensión típico aguanta unos 300 A?</summary>

La corriente es I = P/(√3·U):

```python
for u in (20, 132):
    print(u, round(40 / (math.sqrt(3) * u) * 1000))
print(round(40 / (math.sqrt(3) * 20) * 1000))  # => 1155
print(round(40 / (math.sqrt(3) * 132) * 1000))  # => 175
```

A 20 kV harían falta 1155 A, casi cuatro veces lo que aguanta un alimentador típico: habría que tender cuatro circuitos, con sus pérdidas (que van con I²). A 132 kV basta con 175 A en una sola línea. Por eso los parques grandes construyen su propia subestación elevadora y se conectan a la alta tensión o al transporte, y por eso la media tensión es para instalaciones de unos pocos megavatios. Es también una de las razones de las «colas de acceso»: los puntos de la red con capacidad para evacuar decenas de megavatios son pocos.
</details>

<details class="ej" markdown="1">
<summary>2. Con la red de referencia, quita la línea L12 (en pandapower, `net.line.loc[0, "in_service"] = False`) y calcula el flujo de cargas. ¿Qué línea se carga más y cuánto baja la tensión de N2? ¿Cumple la red el criterio N-1 para esta contingencia?</summary>

Sin L12, la energía para C2 tiene que dar la vuelta por N1 → N3 → N4 → N2:

```python
sin_l12 = red_referencia()
sin_l12.line.loc[0, "in_service"] = False
pp.runpp(sin_l12, numba=False)
carga = dict(zip(sin_l12.line.name, sin_l12.res_line.loading_percent.round(1)))
print(carga)
print(round(sin_l12.res_bus.vm_pu.iloc[1], 3))  # => 0.797
print(max(carga, key=carga.get))  # => L34
print(carga["L34"] > 100)  # => True
```

El camino largo es mucho peor que el corto: L34 pasa del 100 % de su límite térmico (lleva lo de C2 y casi todo lo de C4), L13 se queda en el 90 % y N2 cae a 0,80 p.u. Y eso, con G3 dando 238 Mvar para sostener su tensión: pandapower no limita la reactiva de los generadores si no se le pide. Con el límite de G3 que usa el capítulo 9 (131,7 Mvar), esta contingencia no tiene solución: la red se queda sin punto de funcionamiento, colapsa (capítulo 23). Una tensión de 0,80 p.u. en transporte es inaceptable: los motores de las cargas no arrancarían y las protecciones de mínima tensión empezarían a disparar. La red **no** cumple el N-1 para la pérdida de L12, ni por carga ni por tensión. Si repites el cálculo quitando cada línea, verás que es la única contingencia tan grave (la siguiente, L34, deja N4 en 0,925 p.u.): L12 es el eslabón débil de la red de referencia. Es exactamente el tipo de conclusión que saca el análisis de contingencias del capítulo 10, y la solución sería una línea más hacia N2 o compensación de reactiva en N2 (capítulo 11).
</details>

<details class="ej" markdown="1">
<summary>3. Un centro de datos de 300 MW pide conexión en N5. Súmalo a C5 (con factor de potencia 0,98 inductivo) y mira qué pasa en la red de referencia. ¿Qué le dirías al promotor?</summary>

Con cos φ = 0,98, la reactiva es P·tan(acos 0,98) ≈ 0,203·P, unos 61 Mvar:

```python
q_cd = 300 * math.tan(math.acos(0.98))
print(round(q_cd, 1))  # => 60.9
cd = red_referencia()
cd.load.loc[cd.load.name == "C5", ["p_mw", "q_mvar"]] = [100 + 300, 40 + q_cd]
pp.runpp(cd, numba=False)
print([round(v, 3) for v in cd.res_bus.vm_pu.iloc[:5]])  # => [0.984, 0.893, 0.934, 0.883, 0.863]
print(round(cd.res_line.loading_percent.iloc[0], 1))  # => 105.0
print(round(cd.res_gen.p_mw.iloc[0], 1), round(cd.res_gen.q_mvar.iloc[1], 1))  # => 635.6 231.6
```

La red resuelve, pero el resultado es inaceptable por todas partes: N5 cae a 0,86 p.u., L12 pasa del 100 % (curiosamente, no es una línea que llegue a N5: la potencia se reparte por toda la malla), G1 tiene que dar 636 MW con sus 500 MVA nominales y G3, para sostener su tensión, entrega 232 Mvar, más de lo que su curva de capacidad le permite con 150 MW (capítulo 7). La respuesta al promotor es la de un estudio de acceso real: con la red actual no hay capacidad para 300 MW en N5 sin refuerzos (nuevas líneas, compensación de reactiva) y sin generación adicional cerca. Los nuevos consumos digitales son una de las causas del crecimiento de la demanda que cita Red Eléctrica, y los estudios de acceso se hacen exactamente así: flujo de cargas con la nueva carga, en situación normal y con contingencias.
</details>
