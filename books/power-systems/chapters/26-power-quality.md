# Calidad de suministro

Los capítulos anteriores trataban la tensión como una senoide perfecta de 50 Hz cuyo único defecto podía ser estar un poco alta o un poco baja. La que llega a un enchufe o a la barra de una fábrica tiene más defectos: está deformada por los armónicos de miles de rectificadores, se hunde durante unas décimas de segundo cada vez que hay un cortocircuito en algún sitio de la zona, parpadea cuando un horno de arco o un aerogenerador cambian de potencia y, en trifásica, no tiene las tres fases iguales. A todo eso se le llama **calidad de suministro** (en rigor, calidad de la onda de tensión; la continuidad, cuántas interrupciones y cuánto duran, es la otra mitad del concepto).

Ninguno de esos defectos se ve en un flujo de cargas, que solo calcula el fasor de 50 Hz con las tres fases iguales. Al terminar el capítulo sabrás de dónde sale cada uno, cómo se mide, qué límites promete la red, por qué una batería de condensadores puede **multiplicar** los armónicos en lugar de reducirlos y cómo se calcula todo eso sobre el alimentador de referencia. Del lado de los equipos ya viste los armónicos de una fuente de red (capítulo 27 de *Electrónica de potencia*) y la descomposición de un sistema trifásico en componentes simétricas (capítulo 14 y capítulo 4 de *Máquinas eléctricas y accionamientos*); aquí lo miras desde la red.

## Qué promete la red

La norma europea que describe la tensión que puede esperar un usuario de una red de distribución es la **EN 50160** (*Características de la tensión suministrada por las redes generales de distribución*). No es un límite de emisión de los equipos, sino una descripción estadística de la tensión: casi todos sus valores son percentiles sobre una semana de medidas de 10 minutos. Las normas IEC y EN son de pago; los valores de la tabla salen de la guía pública de Leonardo Energy y el Copper Development Association (*Application Note: Standard EN 50160*, 2013), que reproduce la edición de 2010, y coinciden con el resumen del informe de calidad de suministro del CEER de 2016. La edición vigente es la EN 50160:2022 con su enmienda A1:2025; no he podido comprobar en una fuente pública si cambia alguno de estos valores.

| Fenómeno | Lo que dice la EN 50160 (edición de 2010) |
|---|---|
| Frecuencia (red interconectada) | 50 Hz ± 1 % el 99,5 % del año; entre 47 y 52 Hz siempre |
| Tensión en baja tensión | Un ± 10 % el 95 % de las medias de 10 min de cada semana; todas entre −15 % y +10 % |
| Tensión en media tensión | Uc ± 10 % el 99 % de las medias de 10 min; todas dentro de ± 15 % |
| Flicker | Plt ≤ 1 el 95 % del tiempo |
| Desequilibrio | componente inversa entre el 0 y el 2 % de la directa el 95 % de las medias de 10 min (hasta un 3 % en algunas zonas) |
| Armónicos | THD ≤ 8 % (hasta el orden 40); por armónico, por ejemplo, 5.º 6 %, 7.º 5 %, 11.º 3,5 %, 13.º 3 %, 3.º 5 % |
| Huecos | caída por debajo del 90 % (y por encima del 5 %) de 10 ms a 1 min; se cuentan, no se limitan |

En España, el Real Decreto 1955/2000, artículo 104, fija para los consumidores finales una variación máxima de la tensión de alimentación de **± 7 %** de la declarada, y remite a la UNE-EN 50160 para la frecuencia. Es el límite reglamentario que usan los estudios de acceso de las distribuidoras y el que usará el proyecto del capítulo 28.

## Armónicos: de dónde salen

Una carga lineal (una resistencia, un motor de inducción en régimen permanente) toma una corriente senoidal si la tensión es senoidal. Una carga con un rectificador, no: el puente de diodos solo conduce cuando la tensión de la red supera la del condensador, y la corriente sale a pulsos (capítulo 27 de *Electrónica de potencia*). Cualquier onda periódica es una suma de senoides de frecuencias múltiplas de la fundamental, sus **armónicos** (capítulo 4 de *Señales y control*), y se resume con la **distorsión armónica total**:

THD = √(I2² + I3² + I4² + …) / I1

En la industria, la carga no lineal típica es el **rectificador trifásico de seis pulsos** de un variador de velocidad o de una fuente de continua grande. Con una bobina grande en el lado de continua, cada fase conduce bloques de corriente constante de 120° positivos y 120° negativos. La DFT del capítulo 18, a la vista, saca sus armónicos de una muestra de 1440 puntos por ciclo (en el centro de cada intervalo, para no caer en los saltos):

```python
import cmath
import math


def bloque_120(theta):
    """Corriente de fase de un rectificador de seis pulsos ideal, en p.u. de la continua."""
    g = math.degrees(theta) % 360
    return 1.0 if 30 < g < 150 else (-1.0 if 210 < g < 330 else 0.0)


def armonicos(muestras, h_max):
    """Amplitud de cada armónico, del 1 al h_max, con una DFT de un periodo."""
    n = len(muestras)
    return [2 * abs(sum(x * cmath.exp(-2j * math.pi * h * k / n) for k, x in enumerate(muestras))) / n
            for h in range(1, h_max + 1)]


N = 1440
onda = [bloque_120(2 * math.pi * (k + 0.5) / N) for k in range(N)]
a = armonicos(onda, 40)
print([round(a[h - 1] / a[0], 4) for h in (2, 3, 5, 7, 11, 13)])  # => [0.0, 0.0, 0.2, 0.1429, 0.0909, 0.0769]
print(round(math.sqrt(sum(x * x for x in a[1:])) / a[0], 3))  # => 0.297
eficaz = math.sqrt(sum(x * x for x in onda) / N)
print(round(math.sqrt(eficaz**2 - (a[0] / math.sqrt(2)) ** 2) / (a[0] / math.sqrt(2)), 3))  # => 0.311
```

Tres cosas salen de ahí. No hay armónicos pares (la onda tiene simetría de media onda: la mitad negativa es la positiva invertida) ni múltiplos de 3. Los que hay son los de orden **h = 6k ± 1** (5, 7, 11, 13…) y valen **I1/h**. Y el THD hasta el orden 40 es del 29,7 %; contando todos (con el valor eficaz total), del 31,1 %. Un rectificador de **doce pulsos** (dos puentes alimentados con tensiones desfasadas 30° por un transformador de dos secundarios, Yy y Yd) cancela el 5.º y el 7.º, que en uno salen con el signo contrario que en el otro: le quedan los 12k ± 1, y el THD baja a la mitad. Es la misma idea que el grupo de conexión del capítulo 8 de *Máquinas*, usada a propósito.

![Dos gráficas apiladas. Arriba, un ciclo de la corriente de fase de un rectificador trifásico de seis pulsos ideal frente al ángulo, de 0° a 360°: cero de 0° a 30°, +1 de 30° a 150°, cero de 150° a 210°, −1 de 210° a 330° y cero hasta 360°, con la fundamental de amplitud 1,10 dibujada encima en trazo discontinuo. Abajo, su espectro en barras, del armónico 1 al 25, en tanto por ciento de la fundamental: 100 en el 1, 20 en el 5, 14,3 en el 7, 9,1 en el 11, 7,7 en el 13, 5,9 en el 17, 5,3 en el 19, 4,3 en el 23 y 4 en el 25; los pares y los múltiplos de 3 valen cero.](figures/26-six-pulse.svg "El rectificador de seis pulsos: bloques de 120° y armónicos 6k ± 1 de amplitud 1/h")

Hoy la mayor parte de la distorsión de una red de distribución no viene de grandes variadores, sino de millones de cargas pequeñas: fuentes de ordenadores y televisores, cargadores, iluminación LED, la electrónica de los electrodomésticos. Cada una cumple su límite de emisión (la IEC 61000-3-2, capítulo 27 de *Electrónica de potencia*), pero todas son del mismo tipo (rectificador monofásico con condensador), tienen los armónicos casi en fase y se suman. Los cargadores de coches eléctricos y los centros de datos son cargas electrónicas grandes que han cambiado la escala: un centro de datos de decenas de megavatios conectado a media o alta tensión es, para la red, un rectificador enorme, y su conexión se estudia como la de una fábrica con variadores.

## La secuencia de cada armónico

En un sistema trifásico equilibrado, la fase b va 120° detrás de la a. Su armónico h va entonces h·120° detrás del de la a, y según cuánto valga h·120° módulo 360°, la terna de armónicos es de una secuencia u otra (capítulo 14):

```python
A = cmath.exp(2j * math.pi / 3)          # el operador a


def secuencias(fa, fb, fc):
    """Componentes homopolar, directa e inversa de tres fasores (capítulo 14)."""
    return ((fa + fb + fc) / 3, (fa + A * fb + A * A * fc) / 3, (fa + A * A * fb + A * fc) / 3)


def secuencia_del_armonico(h):
    fases = [cmath.exp(-1j * h * k * 2 * math.pi / 3) for k in range(3)]
    s0, s1, s2 = secuencias(*fases)
    return ["homopolar", "directa", "inversa"][max(range(3), key=lambda i: abs((s0, s1, s2)[i]))]


print([secuencia_del_armonico(h) for h in (1, 3, 5, 7, 9, 11, 13)])  # => ['directa', 'homopolar', 'inversa', 'directa', 'homopolar', 'inversa', 'directa']
```

La regla: h = 3k + 1 es directa (1, 7, 13…), h = 3k − 1 es inversa (5, 11…) y h = 3k es homopolar (3, 9, 15…). Las consecuencias son las de cada secuencia:

- Los armónicos de **secuencia inversa** crean un campo que gira al revés en los motores: el 5.º frena y calienta, como el desequilibrio (capítulo 4 de *Máquinas*).
- Los **homopolares** (los «triplen») están en fase en las tres fases. No se cancelan en el neutro: **se suman**. Con cargas monofásicas iguales en las tres fases, el neutro de baja tensión lleva tres veces el tercer armónico de cada fase, y puede llevar más corriente que las fases aunque estas estén perfectamente equilibradas. Por eso, en edificios con muchas cargas electrónicas, el neutro se dimensiona con más sección que las fases.
- Un transformador con un devanado en triángulo, como el Dyn11 de los centros de transformación, deja circular las corrientes homopolares por el triángulo y **no las pasa** a la media tensión (capítulo 14): los armónicos triplen de la baja tensión se quedan en el transformador, que se calienta con ellos.

## De la corriente a la tensión

Los armónicos de corriente solo dañan a los demás cuando se convierten en armónicos de **tensión**, al pasar por la impedancia de la red. Para el armónico h, la reactancia de la red (casi toda la del transformador y la red aguas arriba) es h veces la de 50 Hz, así que Vh = Ih·h·X: con un rectificador de seis pulsos, Ih = I1/h y **cada armónico de tensión sale igual**, I1·X.

En el alimentador de referencia, la impedancia de la red de 132 kV referida a 20 kV es 20²/3000 = 0,133 Ω (R/X = 0,1) y la del transformador, 0,12·20²/40 = 1,2 Ω (con su vkr del 0,4 %). Entre las dos, unos 300 MVA de potencia de cortocircuito en B0 (sin el factor c ni las correcciones de la IEC 60909, que aquí no tocan: el capítulo 16 calcula 334 MVA con ellas). De B0 cuelga, en su propia salida, una fábrica con 5 MW de variadores de seis pulsos: unos 150 A de fundamental. Las cargas del alimentador de referencia, 2,4 MW, amortiguan un poco, como una resistencia en paralelo:

```python
VF = 20e3 / math.sqrt(3)                  # tensión de fase en B0, V
R_RED = 20**2 / 3000 * 0.1 / math.sqrt(1.01) + 0.004 * 20**2 / 40
X_RED = 20**2 / 3000 / math.sqrt(1.01) + math.sqrt(0.12**2 - 0.004**2) * 20**2 / 40
R_CARGAS = 20**2 / 2.4                    # 2,4 MW de cargas, Ω por fase


def z_b0(h, q_mvar=0.0, sintonia=0.0):
    """Impedancia armónica (Ω por fase) en B0: red, cargas y, si la hay, la batería de condensadores."""
    y = 1 / complex(R_RED, h * X_RED) + 1 / R_CARGAS
    if q_mvar:
        xc = 20**2 / q_mvar                   # reactancia de la batería a 50 Hz
        y += 1 / complex(0, sintonia * xc * h - xc / h)
    return 1 / y


def thd_tension(i1=150.0, ordenes=(5, 7, 11, 13), **bateria):
    vh = [i1 / h * abs(z_b0(h, **bateria)) / VF for h in ordenes]
    return [round(100 * v, 2) for v in vh], round(100 * math.sqrt(sum(v * v for v in vh)), 2)


print(round(20**2 / abs(complex(R_RED, X_RED))))  # => 300
print(thd_tension())  # => ([1.73, 1.73, 1.72, 1.72], 3.45)
```

Un 3,45 % de THD en la barra de media tensión, con cada armónico en un 1,7 %: dentro de la EN 50160, pero ya es un consumo considerable de su margen, y lo verán todos los clientes de esa barra. La relación que manda es la potencia de cortocircuito entre la de la carga distorsionante, 300/5 = 60. Por eso las distribuidoras piden un estudio de armónicos al conectar cargas electrónicas grandes, y por eso un centro de datos se conecta más arriba, donde la potencia de cortocircuito es mayor.

### La resonancia con los condensadores

Ahora la fábrica instala una **batería de condensadores** de 4 Mvar en B0 para mejorar su factor de potencia, algo que se hace a diario. A 50 Hz es un buen negocio: menos reactiva por la red, menos pérdidas y menos penalización en la factura. Para los armónicos es otra cosa: la reactancia del condensador baja con la frecuencia (Xc/h) y la de la red sube (h·X), y en algún armónico son iguales. A esa frecuencia, red y condensador forman un **circuito resonante paralelo** (capítulo 23 de *Circuitos*), que vista desde la carga es una impedancia enorme, limitada solo por las resistencias. El orden de la resonancia sale de igualar las dos reactancias:

h_r = √(Xc/X) = √(Scc/Qc) = √(300/4) ≈ 8,7

El 8,7 cae entre el 7.º y el 11.º, los dos armónicos que el rectificador inyecta con más fuerza:

```python
print(thd_tension(q_mvar=4))  # => ([2.59, 4.91, 2.8, 1.38], 6.36)
print(round(abs(z_b0(7, q_mvar=4)) / abs(z_b0(7)), 2))  # => 2.84
```

El séptimo pasa del 1,7 % al **4,9 %**, rozando el límite del 5 % de la EN 50160; el THD casi se duplica. La impedancia a 350 Hz se ha multiplicado por 2,84 y la batería, pensada para mejorar la red, la empeora para todos los de la barra. Con una batería de 6 Mvar, la resonancia caería en h = 7,1, encima del séptimo, y la distorsión se iría a valores que harían saltar protecciones.

![Esquema unifilar del alimentador de referencia con la fábrica. Arriba, la red de 132 kV y el transformador 132/20 kV de 40 MVA llegan a la barra B0. De B0 cuelgan, a la izquierda, una batería de condensadores de 4 Mvar y, a la derecha, la fábrica con 5 MW de variadores de seis pulsos, que inyecta los armónicos 5, 7, 11 y 13. Debajo de B0 sigue el alimentador, con los nudos B1 a B6 y una carga de 0,4 MW en cada uno, tramos de 2 km.](figures/26-feeder-capacitor.svg "La fábrica, su batería de condensadores y el alimentador comparten la barra B0")

La solución habitual es la **batería desintonizada**: una reactancia en serie con cada condensador, dimensionada para que el conjunto resuene en serie por debajo del primer armónico importante. Con una reactancia del 7 % de Xc, la resonancia serie cae en h = 1/√0,07 = 3,78 (189 Hz). Por encima de esa frecuencia, la rama es **inductiva**, así que ya no puede resonar en paralelo con la red en el 5.º ni en el 7.º. La resonancia paralela no desaparece: se va por debajo, a h ≈ 3,46, donde el rectificador de seis pulsos no inyecta nada:

```python
print(thd_tension(q_mvar=4, sintonia=0.07))  # => ([1.2, 1.36, 1.42, 1.43], 2.71)
```

Con la reactancia, el THD queda en el 2,7 %, por debajo incluso del caso sin batería: a esas frecuencias la rama inductiva desvía algo de corriente armónica. Un paso más es el **filtro sintonizado**, con la resonancia serie justo en el 5.º, que absorbe la mayor parte de ese armónico; hay que dimensionarlo para la corriente que absorbe, de toda la barra, no solo de la carga propia. Y el último paso es no generar los armónicos: rectificadores de 12 o 18 pulsos, o un rectificador activo (un inversor funcionando al revés, con el control del capítulo 25), que toma corriente senoidal.

## Huecos de tensión

Un **hueco** es una caída de la tensión por debajo del 90 % durante entre 10 ms y un minuto. Casi todos los produce un cortocircuito: mientras dura la falta, la corriente de cortocircuito cae en la impedancia de la red y la tensión de todos los nudos de alrededor baja, más cuanto más cerca de la falta. Duran lo que tarda la protección en despejarla (capítulo 17): unos 100 ms en la red de transporte, entre unas décimas y un segundo en la distribución.

La profundidad sale del divisor de tensión entre la impedancia de la fuente y la de la línea hasta la falta. Para un cortocircuito trifásico a d kilómetros de B0 en otro alimentador de la misma barra (con los mismos conductores que el de referencia), la tensión que ve B0, y con ella todos los clientes del alimentador de referencia, es:

```python
Z_KM = complex(0.35, 0.38)                # Ω/km de los tramos del alimentador
Z_FUENTE = complex(R_RED, X_RED)


def tension_residual(d_km):
    """Tensión en B0 (p.u.) durante una falta trifásica franca a d km por otra salida."""
    return abs(Z_KM * d_km / (Z_FUENTE + Z_KM * d_km))


print([round(tension_residual(d), 2) for d in (0.5, 1, 2, 4, 8, 12)])  # => [0.17, 0.29, 0.46, 0.65, 0.79, 0.85]
```

Una falta a 1 km deja B0 al 29 %; una a 4 km, al 65 %; incluso una al final de los 12 km de un alimentador como el de referencia deja la barra al 85 %. Cualquier falta trifásica en cualquier salida de la subestación es un hueco para todos los clientes de todas las demás salidas. pandapower calcula lo mismo en su cálculo de cortocircuito: con `branch_results=True` da la tensión en los extremos de cada línea durante la falta, referida a la tensión de la fuente equivalente de la IEC 60909, c·Un con c = 1,1 (capítulo 16):

```python
import warnings
warnings.filterwarnings("ignore")
import pandapower as pp
import pandapower.shortcircuit as sc


def alimentador(xn_ohm=25.4):
    """El alimentador de referencia, con el neutro de 20 kV a tierra por 25,4 Ω (capítulo 15)."""
    net = pp.create_empty_network(sn_mva=10, f_hz=50)
    at = pp.create_bus(net, 132, name="AT")
    b = [pp.create_bus(net, 20, name=f"B{k}") for k in range(7)]
    pp.create_ext_grid(net, at, vm_pu=1.0, s_sc_max_mva=3000, rx_max=0.1, s_sc_min_mva=2000,
                       rx_min=0.1, x0x_max=1.0, r0x0_max=0.1, x0x_min=1.0, r0x0_min=0.1)
    pp.create_transformer_from_parameters(
        net, at, b[0], sn_mva=40, vn_hv_kv=132, vn_lv_kv=20, vk_percent=12, vkr_percent=0.4,
        pfe_kw=20, i0_percent=0.1, shift_degree=330, vector_group="Dyn", tap_side="hv",
        tap_changer_type="Ratio", tap_neutral=0, tap_min=-10, tap_max=10, tap_step_percent=1.0, tap_pos=0, vk0_percent=12,
        vkr0_percent=0.4, mag0_percent=100, mag0_rx=0, si0_hv_partial=0.9, xn_ohm=xn_ohm)
    for k in range(1, 7):
        pp.create_line_from_parameters(net, b[k - 1], b[k], 2.0, r_ohm_per_km=0.35,
                                       x_ohm_per_km=0.38, c_nf_per_km=10, max_i_ka=0.3,
                                       r0_ohm_per_km=0.5, x0_ohm_per_km=1.5, c0_nf_per_km=5,
                                       endtemp_degree=80)
        pp.create_load(net, b[k], p_mw=0.4, q_mvar=0.13, name=f"C{k}")
    return net


net = alimentador()
sc.calc_sc(net, case="max", bus=net.bus.index[net.bus.name == "B6"][0], branch_results=True)
v_b0 = net.res_line_sc.vm_from_pu.iloc[0] / 1.1
print(round(v_b0, 3), round(tension_residual(12), 3))  # => 0.855 0.853
```

La falta en B6 (12 km) deja B0 al 85,5 % según pandapower y al 85,3 % con la cuenta a la vista; la diferencia es la corrección KT que la IEC 60909 aplica a la impedancia del transformador (capítulo 16).

La EN 50160 no limita los huecos: los clasifica en una tabla por tensión residual (90–80 %, 80–70 %, 70–40 %, 40–5 % y menos del 5 %) y duración (de 10 a 200 ms, 200–500 ms, 0,5–1 s, 1–5 s y 5–60 s), y pide contarlos. Que una fábrica soporte los suyos es cosa de sus equipos: un variador que se desconecta con un hueco del 70 % durante 100 ms para la línea de producción, y por eso existen normas de inmunidad (la IEC 61000-4-11 y la -4-34 ensayan los equipos con huecos de profundidad y duración dadas) y equipos que los aguantan. Del lado de la generación, es exactamente lo que pide el perfil de huecos del capítulo 25.

Dos detalles más. Un cortocircuito monofásico en 20 kV, con el neutro a tierra por la reactancia de 25,4 Ω (capítulo 15), apenas da 500 A y no produce huecos importantes entre fases: hunde la fase en falta y sube las otras dos hacia la tensión compuesta. Y un hueco **atraviesa** los transformadores cambiando de forma: una falta fase-tierra en 132 kV llega a la media tensión a través del Dyn11 sin su componente homopolar, como un hueco en dos fases.

## Variaciones rápidas y flicker

Las cargas que cambian de potencia a saltos mueven la tensión a saltos. Con la aproximación del capítulo 2, el cambio de tensión al final de un alimentador por un cambio de potencia ΔP + jΔQ es

ΔV/V ≈ (R·ΔP + X·ΔQ) / V²

con R y X las de todo el camino desde la fuente. En media tensión, con R ≈ X, la potencia activa pesa tanto como la reactiva, al contrario que en la red de transporte (capítulo 2). Cuando los cambios se repiten varias veces por segundo, el ojo los ve como un parpadeo de la luz: el **flicker**. La IEC 61000-4-15 define un medidor (el *flickermeter*) que modela una lámpara de incandescencia, el ojo y el cerebro, y da el índice de severidad de corta duración Pst, cada 10 minutos, y el de larga duración Plt, cada dos horas; el medidor está escalado para que Pst = 1 sea el umbral a partir del cual el parpadeo se considera molesto. Los hornos de arco son el caso clásico; las soldadoras, los compresores que arrancan y paran, y la sombra de las palas sobre la torre de un aerogenerador, otros.

Para los generadores, lo que más preocupa son los **cambios bruscos**: una planta fotovoltaica que se desconecta de golpe por una protección. La resolución de la CNMC de 27 de junio de 2024 sobre la capacidad de acceso pone como criterio que la conexión o desconexión brusca de una instalación no cambie la tensión del punto de conexión más de un ± 3 % en redes de menos de 36 kV (± 2,5 % por encima). Con 4 MW de fotovoltaica en B6, a plena carga:

```python
r_camino = R_RED + 6 * 2 * 0.35
print(round(100 * r_camino * 4 / 20**2, 2), "%")  # => 4.25 %
net = alimentador()
pp.runpp(net, numba=False)
v_sin = net.res_bus.vm_pu[net.bus.name == "B6"].iloc[0]
pp.create_sgen(net, net.bus.index[net.bus.name == "B6"][0], p_mw=4.0)
pp.runpp(net, numba=False)
v_con = net.res_bus.vm_pu[net.bus.name == "B6"].iloc[0]
print(round(v_sin, 4), round(v_con, 4), round(100 * (v_con - v_sin), 2))  # => 0.977 1.0185 4.15
```

La cuenta de una línea da un 4,25 %; el flujo de cargas, un 4,15 % (la tensión real no es exactamente 1 y la reactiva de las cargas también cambia un poco la caída). Las dos dicen lo mismo: **4 MW en B6 no pasan el criterio del 3 %**, aunque la tensión con la planta conectada (1,0185 p.u.) esté dentro de los límites. El criterio de las variaciones bruscas, y no el de la tensión en régimen permanente, es el que manda en este alimentador; el capítulo 28 lo usa para calcular su capacidad de acogida.

## Desequilibrio

Las redes de distribución están pensadas para cargas trifásicas equilibradas, pero buena parte del consumo es monofásico: las viviendas, conectadas a una fase cada una; los cargadores de coches domésticos, de 7,4 kW en una sola fase; y, a otra escala, la tracción ferroviaria de alta velocidad, que se alimenta en monofásica entre dos fases de la red de transporte. Una carga conectada entre dos fases toma corrientes iguales y opuestas en ellas, y cero en la tercera:

```python
s0, s1, s2 = secuencias(0.0, 1.0, -1.0)
print(round(abs(s0), 3), round(abs(s1), 3), round(abs(s2), 3))  # => 0.0 0.577 0.577
```

La mitad de su corriente es de **secuencia inversa**. Esa corriente inversa, al cruzar la impedancia inversa de la red (para un nudo de transporte, casi igual a la directa), crea una tensión inversa, y el **factor de desequilibrio** V2/V1 sale, en p.u., de una cuenta muy sencilla: la corriente inversa es S/Sbase y la impedancia, Sbase/Scc, así que **V2/V1 ≈ S/Scc**. Una carga de tracción de 30 MW conectada en un nudo de 220 kV con 3000 MVA de cortocircuito desequilibra la tensión un 1 %; en uno de 1000 MVA, un 3 %, por encima del 2 % de la EN 50160. Por eso las subestaciones de tracción se conectan a 400 o 220 kV, donde la potencia de cortocircuito es grande, y la práctica habitual es alternar las parejas de fases entre subestaciones sucesivas para que sus desequilibrios no se sumen.

En las redes de baja tensión pasa lo mismo a otra escala, con el agravante de que el neutro lleva la suma de las corrientes de las tres fases. El efecto principal del desequilibrio es en los motores de inducción: la tensión inversa crea un campo que gira al revés, y la impedancia inversa del motor es pequeña, del orden de la de arranque: en un motor con una corriente de arranque de seis veces la nominal, un 2 % de tensión inversa da un 12 % de corriente inversa, que calienta el rotor (capítulo 4 de *Máquinas*).

## Con el ordenador

Comprueba la resonancia con ngspice, sobre el equivalente por fase de B0: la red y el transformador como una R-L, las cargas del alimentador como una resistencia y, en tres copias del mismo circuito, sin batería, con la batería de 4 Mvar (31,83 µF por fase) y con la batería desintonizada al 7 % (22,28 mH en serie, con una resistencia de 0,14 Ω, una calidad de 50 a 50 Hz). Inyecta 1 A en cada barra y mide la tensión, que es la impedancia:

```spice
Impedancia armonica vista desde B0
.subckt red b0
Rs b0 n1 0.05327
Ls n1 0 4.240m
Rcarga b0 0 166.7
.ends
I1 0 sin AC 1
X1 sin red
I2 0 con AC 1
X2 con red
C2 con 0 31.831u
I3 0 des AC 1
X3 des red
C3 des m3 31.831u
L3 m3 r3 22.282m
R3 r3 0 0.14
.control
ac lin 1901 50 1000
meas ac z7sin find vm(sin) at=350
meas ac z7con find vm(con) at=350
meas ac z7des find vm(des) at=350
meas ac fres max_at vm(con) from=100 to=1000
meas ac zres max vm(con) from=100 to=1000
meas ac fserie min_at vm(des) from=100 to=300
print z7sin  $ => 9,31
print z7con  $ => 26,44
print z7des  $ => 7,34
print fres  $ => 433,5 Hz
print zres  $ => 156,3
print fserie  $ => 189 Hz
.endc
.end
```

ngspice confirma los números de Python: 9,31 Ω sin batería, 26,4 Ω con ella y 7,34 Ω desintonizada a 350 Hz; la resonancia paralela en 433,5 Hz (h = 8,67), con un pico de 156 Ω, más de doce veces la impedancia sin batería a esa frecuencia; y la resonancia serie de la rama desintonizada en 189 Hz. Prueba a cambiar la batería a 6 Mvar (47,75 µF) y mira dónde cae la resonancia y cuánto vale la impedancia a 350 Hz; después sube la carga del alimentador (baja `Rcarga`) y mira cómo amortigua el pico: las cargas resistivas son el mejor amortiguador que tiene una red, y de madrugada, con poca carga, las resonancias son más agudas.

![Gráfica de la impedancia armónica vista desde la barra B0, en ohmios y en escala logarítmica, frente al orden del armónico de 1 a 20 (de 50 a 1000 Hz). Sin batería, la impedancia crece en línea recta con la frecuencia, de 1,3 Ω a 50 Hz a unos 26 Ω en el armónico 20. Con la batería de 4 Mvar, sube hasta un pico de 156 Ω en el armónico 8,67 (433,5 Hz) y después baja, por debajo de la curva sin batería. Con la batería desintonizada al 7 %, tiene un pico de unos 60 Ω en el armónico 3,46, un mínimo en el 3,78 (189 Hz) y, por encima, queda algo por debajo de la curva sin batería. Unas marcas verticales señalan los armónicos 5, 7, 11 y 13 del rectificador.](figures/26-resonance.svg "La batería de condensadores crea una resonancia paralela con la red; la reactancia de desintonía la lleva por debajo del 5.º armónico")

## Avería

Seis meses después de instalar la batería de 4 Mvar de la fábrica, sus fusibles se funden cada pocas semanas. El analizador de redes que instala la distribuidora en B0 mide, con la fábrica a plena producción:

| Medida en B0 | Valor |
|---|---|
| THD de tensión | 6,4 % |
| 5.º / 7.º / 11.º / 13.º | 2,6 % / 4,9 % / 2,8 % / 1,4 % |
| Corriente de la batería | 1,12 veces la nominal |
| Factor de potencia de la fábrica | 0,98 |

Con la batería desconectada, el THD baja al 3,5 % y los fusibles dejan de fundirse. El proveedor de la batería dice que está bien dimensionada para 4 Mvar a 20 kV.

<details class="ej" markdown="1">
<summary>Solución</summary>

La batería está bien para 50 Hz; el problema es la resonancia paralela con la red en h = √(300/4) ≈ 8,7, entre el 7.º y el 11.º: amplifica el 7.º casi tres veces y el 11.º algo menos. La corriente de cada armónico en el condensador es Vh/(Xc/h) = h·Vh/Xc, así que los armónicos de tensión, que ya son grandes, pesan h veces más en su corriente:

```python
xc = 20**2 / 4
vh, _ = thd_tension(q_mvar=4)
i_armonicos = [h * v / 100 * VF / xc for h, v in zip((5, 7, 11, 13), vh)]
i_50 = VF / xc
print(round(math.sqrt(i_50**2 + sum(i * i for i in i_armonicos)) / i_50, 2))  # => 1.12
```

Un 12 % más de corriente eficaz, y con ella un 25 % más de calentamiento, más el valor de pico de la tensión, más alto por los armónicos: los fusibles y el propio condensador sufren. La solución es una batería desintonizada (reactancias del 7 %, resonancia en 189 Hz), que da prácticamente la misma compensación a 50 Hz y deja el THD en el 2,7 %. Lo que no se debe hacer es cambiar los fusibles por otros más grandes: el condensador seguiría sobrecargado y la tensión de toda la barra, distorsionada.
</details>

## Resumen

- La calidad de la onda de tensión abarca la frecuencia, el nivel de tensión, los armónicos, los huecos, el flicker y el desequilibrio. La EN 50160 describe estadísticamente lo que puede esperarse (THD ≤ 8 %, desequilibrio ≤ 2 %, Plt ≤ 1…); en España, el RD 1955/2000 limita la variación de la tensión a ± 7 %.
- Un rectificador de seis pulsos toma armónicos de orden 6k ± 1 de amplitud I1/h, con un THD del 31 %; uno de doce pulsos cancela el 5.º y el 7.º.
- Los armónicos 3k + 1 son de secuencia directa, los 3k − 1 inversa y los 3k homopolar: los homopolares se suman en el neutro y quedan atrapados en los triángulos de los transformadores.
- Un armónico de corriente se convierte en uno de tensión en la impedancia de la red, h veces la de 50 Hz: lo que importa es el cociente entre la potencia de cortocircuito y la de la carga distorsionante.
- Una batería de condensadores resuena en paralelo con la red en h_r = √(Scc/Qc) y puede multiplicar la distorsión; la reactancia de desintonía (típicamente del 7 %, h = 3,78) lo evita.
- Los huecos los producen los cortocircuitos: su profundidad sale del divisor entre la impedancia de la fuente y la de la falta, y su duración, del tiempo de despeje.
- Los cambios de potencia mueven la tensión en ΔV/V ≈ (R·ΔP + X·ΔQ)/V²; la CNMC limita la variación por conexión o desconexión brusca a ± 3 % en redes de menos de 36 kV, y en el alimentador de referencia 4 MW en B6 no lo cumplen.
- Una carga entre dos fases es mitad secuencia inversa, y desequilibra la tensión en V2/V1 ≈ S/Scc.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tres fuentes de ordenador iguales, una en cada fase de una instalación de 400/230 V, toman cada una 2 A de tercer armónico. ¿Cuánto tercer armónico lleva el neutro? ¿Y si las tres cargas fueran resistencias?</summary>

El tercer armónico es homopolar: en las tres fases está en fase, porque 3·120° = 360°. En el neutro se suman las tres corrientes, así que lleva 3·2 = 6 A de 150 Hz, aunque las fases estén perfectamente equilibradas a 50 Hz (sus fundamentales sí se cancelan). Con resistencias, la corriente sería senoidal, sin tercer armónico, y el neutro de una carga equilibrada no llevaría nada. Por eso, en instalaciones con muchas cargas electrónicas monofásicas, el neutro puede ir más cargado que las fases y se dimensiona con sección mayor.
</details>

<details class="ej" markdown="1">
<summary>2. En la barra B0 (300 MVA de cortocircuito), ¿qué tamaño de batería sin desintonizar pondría la resonancia justo en el 5.º armónico? ¿Y cuál habría que evitar a toda costa con la fábrica de la sección de armónicos?</summary>

De h_r = √(Scc/Qc), Qc = Scc/h_r² = 300/25 = 12 Mvar para el 5.º; para el 7.º, 300/49 = 6,1 Mvar; para el 11.º, 2,5 Mvar; para el 13.º, 1,8 Mvar. Con una carga de seis pulsos, hay que evitar baterías cercanas a cualquiera de esos valores. Con la función del capítulo:

```python
print(thd_tension(q_mvar=6.1)[0][1] > 20)  # => True
```

Con 6,1 Mvar, el séptimo pasa del 20 % (en la realidad, las resistencias que crecen con la frecuencia y otras cargas lo amortiguarían algo, pero las protecciones de la batería dispararían antes). Ojo: la potencia de cortocircuito cambia con la topología (otro transformador en paralelo, la red de 132 kV en su caso mínimo, 2000 MVA), así que la resonancia se mueve, y una batería que estaba lejos de un armónico puede acercarse a él con la red en otra configuración. Por eso el estudio se hace en todos los casos de explotación y la desintonía es la opción segura.
</details>

<details class="ej" markdown="1">
<summary>3. Un script de calidad de suministro generado por una IA calcula el hueco en B0 por una falta a 2 km como `abs(Z_FUENTE) / abs(Z_FUENTE + Z_KM * 2)` y obtiene un hueco al 60 %. ¿Qué ha calculado en realidad?</summary>

Ha calculado la caída de tensión en la impedancia de la **fuente**, no la tensión que queda en B0. Durante la falta, la tensión de la red (1 p.u.) se reparte entre la impedancia de la fuente y la de la línea hasta la falta; la tensión en B0 es la caída en la de la línea:

```python
print(round(abs(Z_FUENTE) / abs(Z_FUENTE + Z_KM * 2), 2), round(tension_residual(2), 2))  # => 0.6 0.46
```

El hueco real es al 46 %, bastante más profundo: en la tabla de la EN 50160 pasa de la fila 70–40 % a la 40–5 % no por poco, sino porque el script mide otra cosa. Fíjate en que 0,60 + 0,46 no suma 1: son módulos de fasores con ángulos distintos (la fuente es casi una reactancia pura y la línea tiene R ≈ X), y por eso «uno menos la caída» tampoco habría dado la respuesta correcta. Cuando revises un cálculo así, comprueba dos casos límite: con la falta en la propia barra (d = 0), la tensión residual tiene que ser 0; con la falta muy lejos, tiene que tender a 1.
</details>
