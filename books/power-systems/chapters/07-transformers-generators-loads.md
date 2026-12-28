# Transformadores, generadores y cargas

Las líneas son la mitad de una red; la otra mitad son los elementos que se conectan a sus nudos. En la red de referencia hay dos transformadores elevadores, dos generadores y tres cargas, y cada uno llega al flujo de cargas como algo muy simple: una rama con una impedancia, un nudo con la tensión fijada, un consumo de potencia constante. Detrás de cada simplificación hay una decisión de modelado que cambia los resultados. Un transformador con la toma fuera de su posición central ya no es una impedancia simétrica. Un transformador estrella-triángulo gira 30° las tensiones, y si dos de grupos distintos se ponen en paralelo, circulan entre ellos cientos de megavatios sin que la carga lo pida. Un generador no puede dar toda la reactiva que el flujo le pida. Y una carga de «potencia constante» es una hipótesis que puede hacer que una red parezca más débil o más fuerte de lo que es.

Este capítulo cubre los tres elementos. Del transformador, cómo entra en la matriz de admitancias con su **relación de transformación no nominal** (las tomas) y con su **desfase**, retomando los grupos de conexión de *Máquinas eléctricas y accionamientos* (capítulo 8). Del generador, su **curva de capacidad** y los límites de reactiva que el flujo de cargas debe respetar, a partir del alternador del capítulo 17 de *Máquinas*. De las cargas, el modelo **ZIP** y cuánto se equivoca la hipótesis de potencia constante. Necesitas el sistema por unidad (capítulo 3), la matriz de admitancias (capítulo 4) y el transformador real y sus ensayos de *Máquinas* (capítulos 6 y 7).

## El transformador en el flujo de cargas

El circuito equivalente del transformador real (*Máquinas*, capítulo 6) tiene una rama serie, con la resistencia y la reactancia de dispersión de los dos devanados, y una rama en paralelo, la magnetizante, con las pérdidas en el hierro. En por unidad y con la relación nominal, el transformador ideal «desaparece» (capítulo 3) y queda una impedancia serie que sale de los datos de placa: la tensión de cortocircuito `vk` da el módulo y su parte resistiva `vkr`, la resistencia. La rama magnetizante, con una corriente de vacío de décimas de por ciento, apenas cuenta en un flujo de cargas; los transformadores de la red de referencia la toman como cero.

```python
import cmath
import math

S_BASE = 100.0                     # MVA

def z_trafo(vk, vkr, sn_mva):
    """Impedancia serie en p.u. de la base del sistema, a partir de los datos de placa."""
    r = vkr / 100
    x = math.sqrt((vk / 100) ** 2 - r**2)
    return complex(r, x) * S_BASE / sn_mva

Z_T1 = z_trafo(12, 0.3, 500)
Z_T3 = z_trafo(12, 0.3, 250)
print(round(Z_T1.real, 5), round(Z_T1.imag, 5))  # => 0.0006 0.02399
print(round(Z_T3.real, 5), round(Z_T3.imag, 5))  # => 0.0012 0.04798
```

El T3 tiene el doble de impedancia en la base del sistema que el T1 porque tiene la mitad de potencia con la misma `vk`. Con 0,048 p.u., es equivalente en reactancia a unos 58 km de línea de 220 kV (0,40 Ω/km son 0,00083 p.u. por km a 220 kV y 100 MVA). Los transformadores no son elementos menores de la red.

## Las tomas: una relación que no es la nominal

Casi todos los transformadores de potencia tienen **tomas**: salidas intermedias de uno de los devanados, normalmente el de alta (lleva menos corriente y sus espiras son más), que cambian el número de espiras activas en escalones de un 1 o un 1,5 %. Las de los transformadores de distribución se cambian con el transformador desconectado, un par de veces en su vida. Las de los transformadores de potencia de la red de transporte y de las subestaciones de distribución se cambian **en carga**, con un mecanismo que conmuta sin cortar la corriente (el *on-load tap changer*, OLTC), y las mueve un regulador automático que vigila la tensión del lado de baja. Son, con la excitación de los generadores, la herramienta principal para controlar la tensión (capítulo 11).

Con la toma fuera del centro, la relación ya no es la de las tensiones nominales de la red a los dos lados, y el sistema por unidad no puede hacer desaparecer el transformador ideal. Queda un transformador ideal de relación `t:1` (en p.u.; `t` = 1,05 con la toma en +5 %) en serie con la admitancia `y = 1/z`. Si la toma está en el lado de alta, que es el nudo `i`, y el de baja es el `k`:

```text
corriente que entra por baja:    Ik = y·(Vk − Vi/t)
corriente que entra por alta:    Ii = −Ik/t   (el ideal conserva la potencia)
```

Reordenando en la forma `I = Y·V` sale el bloque 2 × 2 que el transformador aporta a la matriz de admitancias:

```text
| Ii |   |  y/t²   −y/t | | Vi |
| Ik | = | −y/t     y   | | Vk |
```

Con `t = 1` es el bloque de una impedancia serie cualquiera. Con `t ≠ 1`, los elementos de la diagonal ya no son iguales y el bloque no se puede dibujar como una sola impedancia. Sí se puede como un **π** con ramas en paralelo distintas a cada lado: `y/t` en serie, `y·(1 − t)/t²` en el lado de alta e `y·(t − 1)/t` en el de baja. Con `t > 1`, una de las dos ramas en paralelo es capacitiva y la otra inductiva: no son componentes físicos, sino la forma de representar con elementos pasivos el efecto de la relación no nominal.

![Esquema del modelo en π de un transformador con la toma en el lado de alta, entre el nudo i (alta) a la izquierda y el nudo k (baja) a la derecha. La caja en serie lleva la admitancia y/t. La rama en paralelo del lado de alta lleva y·(1 − t)/t², que con t mayor que 1 tiene signo contrario al de y (es capacitiva), y la del lado de baja lleva y·(t − 1)/t, del mismo signo que y (inductiva). Debajo, el bloque de la matriz de admitancias que aporta: y/t² y −y/t en la fila de i, −y/t e y en la fila de k.](figures/07-tap-pi.svg "El transformador con tomas como π: las ramas en paralelo representan la relación no nominal")

```python
def bloque_trafo(z, t=1.0, desfase_grados=0.0):
    """Bloque 2x2 (alta, baja) de la Ybus de un transformador con la toma t en alta."""
    y = 1 / z
    a = t * cmath.rect(1, math.radians(desfase_grados))
    return [[y / abs(a) ** 2, -y / a.conjugate()], [-y / a, y]]

def pi_de_trafo(z, t):
    y = 1 / z
    return y / t, y * (1 - t) / t**2, y * (t - 1) / t

serie, lado_alta, lado_baja = pi_de_trafo(Z_T3, 1.05)
print(round(lado_alta.imag, 3), round(lado_baja.imag, 3))  # => 0.945 -0.992
```

Con la toma en +5 %, la rama de alta del π equivalente del T3 es una susceptancia de +0,95 p.u. (capacitiva) y la de baja, de −0,99 p.u. (inductiva). El bloque de la función `bloque_trafo` ya admite una relación compleja, que es la siguiente sección.

La convención de signo de la toma es una fuente clásica de errores. Con la toma en el lado de alta, subir `t` es poner **más** espiras en alta para la misma tensión de red, así que en baja sale **menos** tensión. Para subir la tensión del lado de baja hay que bajar la toma de alta. El regulador del transformador lo hace solo; el que escribe el modelo tiene que saber en qué lado está la toma y qué signo tiene cada escalón (en pandapower, `tap_side` y el signo de `tap_step_percent`).

## El desfase: cuando la relación es compleja

Un transformador estrella-triángulo gira las tensiones un múltiplo de 30° (el índice horario de *Máquinas*, capítulo 8): el YNd11 de una central adelanta 30° la tensión del lado de baja respecto a la de alta. En la matriz de admitancias eso es una relación compleja, `a = t·e^(jθ)`, y el bloque cambia de una forma importante: `−y/a*` arriba a la derecha y `−y/a` abajo a la izquierda ya no son iguales. **La matriz de admitancias deja de ser simétrica.** Un programa de flujo de cargas que almacene solo media matriz para ahorrar memoria no puede representar transformadores con desfase.

```python
b0 = bloque_trafo(Z_T3)
b30 = bloque_trafo(Z_T3, desfase_grados=30)
print(b0[0][1] == b0[1][0], b30[0][1] == b30[1][0])  # => True False
print(round(abs(b30[0][1]), 3), round(abs(b0[0][1]), 3))  # => 20.833 20.833
```

El módulo de los términos fuera de la diagonal no cambia: el desfase solo gira. ¿Por qué no cambia nada en la red de referencia, que modela los transformadores elevadores sin desfase? Porque cada generador está **solo** al otro lado de su transformador: el nudo G1 y el G3 no se unen por ningún otro camino que no pase por la red de 220 kV. Si las tensiones del lado de 20 kV giran 30°, giran con ellas las de los generadores, y como ningún otro elemento ve esos ángulos, los flujos son idénticos. Lo comprobarás con pandapower en «Con el ordenador».

La cosa cambia en cuanto hay un **bucle**: dos transformadores en paralelo, o dos caminos entre dos niveles de tensión que pasan por transformadores de grupos distintos. Entonces el desfase empuja una corriente que circula por el bucle aunque no haya carga. Con dos T3 en paralelo, uno Yy0 y otro YNd11, la diferencia de tensión que ve el bucle es la de dos fasores de 1 p.u. a 30°, y la impedancia del bucle es la de los dos transformadores en serie:

```python
dv = abs(1 - cmath.rect(1, math.radians(30)))
i_circula = dv / abs(2 * Z_T3)
print(round(dv, 4), round(i_circula, 2), "p.u.;", round(i_circula * S_BASE / 250 * 100), "% de cada trafo")  # => 0.5176 5.39 p.u.; 216 % de cada trafo
```

Más del doble de la corriente nominal de cada transformador, circulando de uno a otro, en vacío. Las protecciones lo dispararían en segundos. Es la razón por la que la primera condición para poner transformadores en paralelo es que tengan el mismo índice horario (*Máquinas*, capítulo 8).

Ese mismo efecto, controlado, es una herramienta: un **transformador desfasador** (PST, *phase-shifting transformer*) tiene un desfase ajustable de unos grados y se coloca en una línea para empujar o frenar el flujo de potencia activa por ella, que según el capítulo 2 va con la diferencia de ángulos. Se usan en interconexiones entre países y en corredores que se cargan más que sus paralelos.

## El generador: un nudo PV con límites

En el flujo de cargas, un generador fija dos cosas en su nudo: la potencia activa (la consigna de la turbina, que decide el despacho) y la tensión (la consigna de su regulador de tensión, el AVR). Es un **nudo PV**, y el flujo calcula la reactiva que el generador tiene que dar para mantener esa tensión. Un generador, el de referencia, fija además el ángulo y su potencia activa sale del balance (capítulo 8).

Pero la reactiva no puede ser cualquiera. El alternador de *Máquinas* (capítulo 17), con 500 MVA, 20 kV, factor de potencia nominal 0,85 y reactancia síncrona de 2,0 p.u., es justo el G1 de la red de referencia, así que sirve para dibujar sus límites. Hay cuatro, y juntos forman la **curva de capacidad** (o diagrama P-Q):

- **Corriente del estátor**: la potencia aparente no puede pasar de la nominal, `P² + Q² ≤ Sn²`. En el plano P-Q, una circunferencia de radio 500 MVA centrada en el origen.
- **Corriente de campo**: la fuerza electromotriz `E` es proporcional a la corriente de excitación, que tiene un máximo térmico. En el punto nominal (*Máquinas*, capítulo 17), `E` = 2,666 p.u. De las fórmulas de potencia del rotor liso, `P = E·V·sen δ/Xd` y `Q = (E·V·cos δ − V²)/Xd`, sale que con `E` fija el punto de trabajo recorre una circunferencia de radio `E·V/Xd` con el centro en `(0, −V²/Xd)`.
- **Potencia de la turbina**: un máximo de potencia activa, una recta vertical. Aquí, la nominal del alternador, `0,85 · 500 = 425 MW`.
- **Subexcitación**: con poca excitación, el ángulo de carga se acerca a 90° y la máquina a perder el sincronismo (*Máquinas*, capítulo 17). El límite teórico es la recta `Q = −V²/Xd`; el real deja un margen y lo vigila un limitador de mínima excitación.

```python
SN, XD, V = 500.0, 2.0, 1.0            # MVA, p.u. en su base, tensión en bornes
E_MAX = 2.666                          # la del punto nominal
P_TURBINA = 0.85 * SN

def q_max(p_mw):
    """Mayor reactiva (Mvar) con esa P: el menor de los límites de estátor y de campo."""
    p = p_mw / SN
    estator = math.sqrt(max(1 - p**2, 0))
    campo = math.sqrt(max((E_MAX * V / XD) ** 2 - p**2, 0)) - V**2 / XD
    return min(estator, campo) * SN

def q_min(p_mw):
    """Menor reactiva: la del estátor o la de estabilidad teórica (delta = 90°)."""
    p = p_mw / SN
    return max(-math.sqrt(max(1 - p**2, 0)), -V**2 / XD) * SN

print(round(q_max(425), 1), round(q_max(200), 1), round(q_max(0), 1))  # => 263.4 385.8 416.5
print(round(q_min(425), 1))  # => -250.0
```

A potencia nominal, el límite de la reactiva es el punto nominal (263,4 Mvar, el factor de potencia 0,85). Por debajo, manda siempre el campo: 385,8 Mvar a 200 MW (el estátor permitiría 458) y 416,5 en vacío, no 500. En este alternador, la circunferencia del estátor solo toca la zona permitida en el punto nominal: es lo que pasa cuando la máquina se diseña para que corriente de campo, corriente del estátor y turbina lleguen a su límite a la vez en el punto de placa. El G1 de la red de referencia trabaja a 307,78 MW y 122,88 Mvar, dentro de la curva y lejos de sus bordes.

![Curva de capacidad del generador G1 de 500 MVA, con la potencia reactiva en el eje horizontal, de −300 a 500 Mvar, y la potencia activa en el vertical, de 0 a 550 MW. La zona permitida está sombreada y la limitan: a la derecha, el arco del límite de corriente de campo, que corta el eje de reactiva en 416,5 Mvar y se une al del estátor en el punto nominal, 425 MW y 263,4 Mvar; arriba, la recta de la turbina en 425 MW; a la izquierda, la recta de estabilidad teórica en −250 Mvar. La circunferencia completa del estátor, de 500 MVA, se ve en gris discontinuo. El punto de trabajo del G1 en la red de referencia, 307,8 MW y 122,9 Mvar, está marcado con un punto, dentro de la zona.](figures/07-capability.svg "La curva de capacidad del G1: estátor, campo, turbina y estabilidad")

El flujo de cargas no sabe nada de esta curva a menos que se le den los límites de reactiva del generador. Si la reactiva que necesita el nudo PV para sostener su tensión se sale de ellos, el generador ya no puede mantenerla: se fija la reactiva en el límite, la tensión pasa a ser una incógnita y el nudo se convierte en **PQ**. El capítulo 9 programa ese cambio; aquí verás su efecto con pandapower.

Una observación para los que vienen de la electrónica de potencia: los inversores de los parques fotovoltaicos y eólicos tienen su propia «curva de capacidad», sin rotor ni campo. Su límite es casi solo la corriente de los semiconductores (una circunferencia), más los requisitos de reactiva que les exigen los códigos de red (capítulo 25).

## Las cargas: cuánto consumen cuando baja la tensión

Una carga de la red de referencia es «200 MW y 80 Mvar», pero esa cifra es la de la tensión nominal. Si la tensión baja un 3 %, como en N2, ¿consume lo mismo? Depende de qué haya detrás:

- Una **resistencia** (un calentador, un horno, una lámpara incandescente) es **impedancia constante**: su potencia va con `V²`.
- Algunas cargas se comportan como **corriente constante**: su potencia va con `V`. Es una aproximación de ciertas cargas mixtas.
- Un convertidor electrónico con su propio control (una fuente con PFC, un cargador de coche, el rectificador de un centro de datos, un motor con variador) toma la **potencia constante** que necesita su carga: si la tensión baja, pide más corriente.

El **modelo ZIP** mezcla las tres con unos pesos que suman 1:

```text
P(V) = P0 · (z·V² + i·V + p)        Q(V) = Q0 · (zq·V² + iq·V + pq)        con V en p.u.
```

Los motores de inducción, que son una parte grande de la carga industrial, tienen una potencia activa casi constante (la impone la carga mecánica) y una reactiva que crece mucho si la tensión baja, por la magnetización y el deslizamiento (*Máquinas*, capítulo 14). Los estudios de estabilidad los modelan aparte, con su dinámica.

```python
def zip_p(v, z=0.0, i=0.0):
    return z * v**2 + i * v + (1 - z - i)

for v in (0.90, 0.97, 1.05):
    print(v, round(zip_p(v), 3), round(zip_p(v, i=1), 3), round(zip_p(v, z=1), 4))
```

```text
0.9 1.0 0.9 0.81
0.97 1.0 0.97 0.9409
1.05 1.0 1.05 1.1025
```

A 0,97 p.u., una carga de impedancia constante consume un 5,9 % menos. Ese efecto es el que aprovecha la **reducción de tensión de conservación** (CVR): bajar un poco la tensión de la distribución reduce la demanda... pero solo la parte que se comporta como impedancia. La sensibilidad de la potencia a la tensión, `dP/dV` en p.u., es 2 para la impedancia, 1 para la corriente y 0 para la potencia constante.

![Gráfica de la potencia activa consumida por una carga, en por unidad de la nominal, frente a la tensión, de 0,8 a 1,1 por unidad. Tres rectas o curvas que pasan por el punto (1, 1): la de potencia constante, horizontal en 1; la de corriente constante, una recta de pendiente 1 que va de 0,8 a 1,1; y la de impedancia constante, una parábola, de 0,64 a 1,21. En 0,97 por unidad, la tensión de N2 en la red de referencia, marcados los tres valores: 1, 0,97 y 0,941.](figures/07-zip-loads.svg "Potencia frente a tensión de las tres componentes del modelo ZIP")

¿Qué modelo es el «bueno»? Ninguno, y eso es lo incómodo. La composición de la carga cambia con la hora, la estación y los años. La tendencia de las últimas décadas va hacia la potencia constante: las bombillas incandescentes se han cambiado por LED con su fuente, los motores con arranque directo por variadores, y los centros de datos y los cargadores de coches son, para la red, potencia constante pura. Para el flujo de cargas normal la diferencia es pequeña, como verás; para la **estabilidad de tensión** (capítulo 23) es decisiva: una carga de potencia constante pide más corriente cuando la tensión baja, lo que la hace bajar más, y ese bucle está detrás de los colapsos de tensión. El planteamiento con potencia constante (P, Q fijas) es el que usa la red de referencia y el del capítulo 8; es el caso conservador.

## Con el ordenador

El experimento tiene tres partes: comprobar contra pandapower el bloque de la matriz de admitancias de un transformador con tomas y desfase, ver que el desfase de los transformadores elevadores de la red de referencia no cambia sus flujos, y medir el efecto de los límites de reactiva y de las cargas ZIP. Primero el transformador, con un T3 entre dos nudos y la toma en +5 %:

```python
import warnings

warnings.filterwarnings("ignore")
import pandapower as pp

def trafo_suelto(tap_pos=0, desfase=0.0, tipo="Ratio"):
    net = pp.create_empty_network(sn_mva=100, f_hz=50)
    alta, baja = pp.create_bus(net, 220), pp.create_bus(net, 20)
    pp.create_ext_grid(net, alta, vm_pu=1.0)
    pp.create_transformer_from_parameters(
        net, alta, baja, sn_mva=250, vn_hv_kv=220, vn_lv_kv=20, vk_percent=12, vkr_percent=0.3,
        pfe_kw=0, i0_percent=0, shift_degree=desfase, tap_side="hv", tap_neutral=0, tap_min=-10,
        tap_max=10, tap_step_percent=1, tap_pos=tap_pos, tap_changer_type=tipo)
    pp.create_load(net, baja, p_mw=100, q_mvar=30)
    pp.runpp(net, numba=False)
    return net

net = trafo_suelto(tap_pos=5, desfase=10)
ybus_pp = net._ppc["internal"]["Ybus"].toarray()
mio = bloque_trafo(Z_T3, t=1.05, desfase_grados=10)
print(max(abs(ybus_pp[i][j] - mio[i][j]) for i in range(2) for j in range(2)) < 1e-9)  # => True
print(round(float(net.res_bus.va_degree[1]), 2))  # => -13.07
```

pandapower construye exactamente el bloque de este capítulo (con su convención: `shift_degree` es el retraso del lado de baja respecto al de alta, así que el ángulo de baja es el de alta menos 10° y menos la caída). Ahora el efecto de la toma en la tensión del lado de baja:

```python
for tap in (-5, 0, 5):
    print(tap, round(float(trafo_suelto(tap).res_bus.vm_pu[1]), 4))
```

```text
-5 1.0366
0 0.983
5 0.9343
```

Subir la toma de alta baja la tensión de baja, como se dijo. Segundo, la red de referencia con los transformadores elevadores YNd11 de verdad (en pandapower, `shift_degree=330`):

```python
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

sin, con = red_referencia(), red_referencia()
con.trafo["shift_degree"] = 330
for red in (sin, con):
    pp.runpp(red, numba=False)
print((sin.res_line.p_from_mw - con.res_line.p_from_mw).abs().max() < 1e-6)  # => True
print(round(float(sin.res_bus.va_degree[0]), 3), round(float(con.res_bus.va_degree[0]), 3))  # => -3.904 -33.904
```

Los flujos de todas las líneas coinciden hasta el micro-megavatio, y lo único que cambia es que todos los ángulos de 220 kV están 30° más atrás respecto al G1, que es la referencia. Ese es el sentido de «modelados sin desfase» en la red de referencia: una simplificación que no cambia nada mientras no haya bucles entre niveles de tensión. Si se pusieran en paralelo dos transformadores con grupos distintos, el flujo de pandapower daría la corriente de circulación de la sección anterior (y converge con dificultad: un resultado así es un aviso de que el modelo tiene un error, no un caso de estudio).

Tercero, los límites de reactiva. El G3 necesita 85,57 Mvar para sostener 1,04 p.u. Con un límite de 60 Mvar, `enforce_q_lims=True` lo convierte en nudo PQ:

```python
red = red_referencia()
red.gen["max_q_mvar"] = [1000.0, 60.0]
red.gen["min_q_mvar"] = [-1000.0, -60.0]
pp.runpp(red, numba=False, enforce_q_lims=True)
print(round(float(red.res_gen.q_mvar[1]), 2), round(float(red.res_bus.vm_pu[6]), 4))  # => 60.0 1.0107
print(round(float(red.res_bus.vm_pu[1]), 4))  # => 0.9571
```

El G3 se queda en sus 60 Mvar, su tensión cae a 1,0107 y la de N2, que ya era la más baja, baja de 0,9696 a 0,9571. Un estudio que no ponga los límites de reactiva da tensiones más optimistas de lo que la red puede sostener.

Por último, las cargas como impedancia constante en lugar de potencia constante:

```python
def con_cargas_z(porcentaje):
    red = red_referencia()
    red.load["const_z_p_percent"] = porcentaje
    red.load["const_z_q_percent"] = porcentaje
    pp.runpp(red, numba=False)
    return round(float(red.res_bus.vm_pu[1]), 4), round(float(red.res_load.p_mw.sum()), 2)

print(con_cargas_z(0), con_cargas_z(100))  # => (0.9696, 450.0) (0.975, 429.37)
```

Con las cargas como impedancia constante, N2 sube a 0,975 y las cargas consumen 429,4 MW en lugar de 450: la red alimenta un 4,6 % menos de lo que se le pidió, porque la tensión es algo más baja que la nominal en todos los nudos de carga. Para el despacho de la generación es una diferencia de 20 MW; para decidir si la tensión es aceptable, casi irrelevante. El sitio donde la elección importa es el capítulo 23.

## Avería

Un script de un estudio de tensiones, escrito con ayuda de una IA, recorre las tomas del transformador de una subestación de −5 a +5 para elegir la que deja la barra de 20 kV más cerca de 1,0 p.u. El informe dice que la tensión de 20 kV es 0,983 p.u. **con todas las tomas**, y concluye que «el regulador de tomas no tiene efecto con esta carga; hay que instalar condensadores». El script crea el transformador con `create_transformer_from_parameters`, con `tap_side`, `tap_neutral`, `tap_min`, `tap_max`, `tap_step_percent` y `tap_pos` bien puestos, y el flujo converge siempre. ¿Qué pasa?

<details class="ej" markdown="1">
<summary>Solución</summary>

Una toma de un 1 % por escalón tiene que mover la tensión, en el sentido de la sección de las tomas, del orden de un 1 % por escalón: con la toma en ±5, unos ±5 %. Que no se mueva nada no es física: es que el programa **no está usando** la toma. En pandapower 3, el tipo de cambiador de tomas (`tap_changer_type`) es un parámetro propio; si no se da, la toma se queda sin efecto aunque `tap_pos` cambie, y el flujo converge sin avisar:

```python
print([round(float(trafo_suelto(t, tipo=None).res_bus.vm_pu[1]), 4) for t in (-5, 0, 5)])  # => [0.983, 0.983, 0.983]
print([round(float(trafo_suelto(t).res_bus.vm_pu[1]), 4) for t in (-5, 0, 5)])  # => [1.0366, 0.983, 0.9343]
```

Con `tap_changer_type="Ratio"` (una toma que cambia el módulo de la relación), las tomas funcionan: la −3 o la −4 dejan la barra cerca de 1,0 p.u. sin instalar nada. El script se escribió, probablemente, con ejemplos de versiones anteriores de pandapower, en las que ese parámetro no existía.

La lección es doble. Para revisar código generado: un parámetro que no hace nada es sospechoso; cualquier barrido de un parámetro que da siempre el mismo resultado hay que comprobarlo con un caso extremo (la toma en ±10) antes de sacar una conclusión física. Y para el estudio: la conclusión «hay que instalar condensadores» habría costado dinero, y salía de un error de modelo, no de la red.
</details>

## Resumen

- En por unidad, un transformador con relación nominal es una impedancia serie que sale de `vk` y `vkr`; la rama magnetizante casi no cuenta en el flujo de cargas.
- Con la toma fuera del centro (`t ≠ 1`), su bloque en la Ybus es `[y/t², −y/t; −y/t, y]`, equivalente a un π con ramas en paralelo de signos opuestos. Subir la toma del lado de alta baja la tensión del lado de baja.
- Un desfase hace compleja la relación y **no simétrica** la Ybus. En una conexión radial (un generador detrás de su transformador) solo gira los ángulos; en un bucle hace circular corriente: dos transformadores de 30° de diferencia en paralelo llevarían más del doble de su nominal en vacío.
- El generador es un nudo PV con límites de reactiva, que salen de su **curva de capacidad**: estátor, campo, turbina y subexcitación. Si se alcanzan, el nudo pasa a PQ y las tensiones bajan.
- Las cargas reales dependen de la tensión: el modelo **ZIP** mezcla impedancia, corriente y potencia constantes. La tendencia es hacia la potencia constante (electrónica), la hipótesis más exigente para la estabilidad de tensión.
- pandapower reproduce el bloque del transformador con tomas y desfase; en la versión 3, las tomas solo actúan con `tap_changer_type`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un desfase en un transformador hace que la matriz de admitancias deje de ser simétrica, si una toma real (sin desfase) no lo hace?</summary>

En el bloque del transformador, los términos fuera de la diagonal son `−y/a*` (fila de alta) y `−y/a` (fila de baja). Con una toma real, `a = t` es un número real y `a* = a`: los dos términos son iguales y la matriz sigue siendo simétrica, aunque la diagonal ya no sea igual. Con desfase, `a = t·e^(jθ)` y `a*` tiene el ángulo cambiado de signo: los dos términos tienen el mismo módulo y ángulos distintos.

```python
b = bloque_trafo(Z_T3, t=1.05, desfase_grados=10)
print(round(math.degrees(cmath.phase(b[0][1]) - cmath.phase(b[1][0])), 1))  # => 20.0
```

La diferencia de ángulo es el doble del desfase. Físicamente: un transformador ideal con desfase conserva la potencia compleja, `Vi·Ii* = −Vk·Ik*`. La tensión gira `+θ` al pasar de un lado a otro y la corriente tiene que girar `+θ` también (no `−θ`), así que la relación entre corrientes no es la inversa conjugada de la de tensiones. Un cuadripolo así no es **recíproco**, como tampoco lo son un girador o un circulador en electrónica.
</details>

<details class="ej" markdown="1">
<summary>2. Con la curva de capacidad del G1, ¿cuánta potencia activa puede dar si la red le pide 350 Mvar? ¿Qué límite manda?</summary>

Hay que buscar la mayor P con `q_max(P) ≥ 350`. Como `q_max` baja al subir P, una bisección sirve:

```python
lo, hi = 0.0, P_TURBINA
for _ in range(60):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if q_max(mid) >= 350 else (lo, mid)
p = (lo + hi) / 2
estator = math.sqrt(1 - (p / SN) ** 2) * SN
print(round(p, 1), round(estator, 1))  # => 290.2 407.2
```

Con 350 Mvar, el G1 puede dar hasta 290,2 MW, y manda el límite de **campo**: el del estátor permitiría 407,2 Mvar a esa potencia. Lo que limita la reactiva que entrega este alternador es su excitación, no su corriente. La situación contraria, una noche con poca demanda y las líneas generando reactiva (capítulo 6), obliga al alternador a **absorberla**, y entonces manda el límite de subexcitación, que está más cerca: −250 Mvar frente a +416. Por eso, para controlar la tensión, las redes necesitan más herramientas que los generadores (capítulo 11).
</details>

<details class="ej" markdown="1">
<summary>3. Un centro de datos de 50 MW, potencia constante, se conecta a una barra cuya tensión baja de 1,00 a 0,95 p.u. en un hueco de tensión prolongado. ¿Cuánto cambia su corriente? ¿Y si fuese un horno de resistencias de 50 MW?</summary>

La corriente es `I = S/(√3·V)`. Con potencia constante, al bajar la tensión, la corriente sube en proporción inversa; con impedancia constante, la potencia baja con `V²` y la corriente baja con `V`:

```python
for v in (1.0, 0.95):
    i_pot = 1 / v                   # p.u. de la corriente nominal, potencia constante
    i_z = zip_p(v, z=1) / v         # impedancia constante
    print(v, round(i_pot, 4), round(i_z, 4))
```

```text
1.0 1.0 1.0
0.95 1.0526 0.95
```

El centro de datos pide un 5,3 % más de corriente; el horno, un 5 % menos. En la red, esa diferencia de signo lo es todo: la corriente de más agrava la caída de tensión que la provocó, en lugar de aliviarla. Es el bucle de la estabilidad de tensión del capítulo 23, y la razón por la que los operadores de red miran con atención las solicitudes de conexión de cargas grandes de electrónica: centros de datos, electrolizadores, estaciones de carga de camiones.
</details>
