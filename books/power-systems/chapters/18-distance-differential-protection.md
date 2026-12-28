# Protección de distancia y diferencial

La sobreintensidad del capítulo 17 funciona porque el alimentador es radial y la corriente de falta cae con la distancia: cada relé sabe que, si la corriente es grande, la falta está cerca. En la red de transporte eso deja de ser cierto. Las líneas forman mallas y una falta se alimenta por los dos extremos; la corriente que ve un relé depende de qué centrales estén acopladas esa hora, y una falta al final de una línea con la red fuerte puede dar más corriente que una al principio con la red débil. Además, a 220 o 400 kV, una falta tiene que despejarse en unas décimas de segundo para no comprometer la estabilidad (capítulo 20), y no hay tiempo para escalones de 0,3 s.

Las dos protecciones que resuelven eso miden otra cosa. La **protección de distancia** (21) divide la tensión entre la corriente y obtiene una impedancia proporcional a los kilómetros que hay hasta la falta, casi independiente de la red. La **diferencial** (87) compara la corriente que entra en un equipo con la que sale: si no coinciden, la falta está dentro. Las dos necesitan un **fasor**, la componente de 50 Hz sacada de muestras. Este capítulo empieza por ahí, sigue con la distancia sobre la línea L12 de la red de referencia, contrastada con pandapower, y termina con la diferencial de un transformador y la corriente de inserción. Necesitas las faltas y las componentes simétricas de los capítulos 13 a 15, la DFT del capítulo 5 de *Señales y control* y los grupos de conexión del capítulo 8 de *Máquinas eléctricas y accionamientos*.

## Estimar un fasor con un ciclo de muestras

Un relé digital muestrea la tensión y la corriente de cada fase a una frecuencia fija, aquí 1 kHz, 20 muestras por ciclo de 50 Hz (los relés de transporte usan más, pero la idea es la misma). Con las últimas `N = 20` muestras, la **DFT de un ciclo** da la componente de 50 Hz como un número complejo, igual que la transformada de Fourier del capítulo 5 de *Señales y control* restringida a una sola frecuencia:

`X = (√2/N) · Σ x[k] · e^(−j2πk/N)`

El factor `√2/N` hace que el módulo sea el valor eficaz. Con cada muestra nueva la ventana avanza: el fasor gira 18°, pero su módulo y el ángulo entre tensión y corriente no cambian. La DFT de un ciclo rechaza por completo la continua y todos los armónicos, que caen justo en los ceros de su respuesta. Lo que no rechaza es una continua **que decae**, la de la falta (capítulo 13): no es una constante dentro de la ventana, así que tiene componente de 50 Hz y el módulo estimado oscila.

```python
import cmath
import math

F = 50
N = 20
FS = F * N
W = 2 * math.pi * F


def fasor(ventana):
    """Fasor eficaz de 50 Hz de las N últimas muestras."""
    return sum(x * cmath.exp(-2j * math.pi * k / N) for k, x in enumerate(ventana)) * math.sqrt(2) / N


def senal_falta(muestras, tau, n0=20):
    """Corriente de 1 A eficaz con asimetría máxima a partir de la muestra n0 (carga de 0,1 A antes)."""
    x = []
    for n in range(muestras):
        if n < n0:
            x.append(0.1 * math.sqrt(2) * math.sin(W * n / FS))
        else:
            t = (n - n0) / FS
            x.append(math.sqrt(2) * (math.exp(-t / tau) - math.cos(W * t)))
    return x


def modulos(x):
    return [abs(fasor(x[n - N + 1:n + 1])) for n in range(N - 1, len(x))]


TAU = 0.05                  # s: X/R ≈ 15,7, una hipótesis de ejemplo
x = senal_falta(100, TAU)
m = modulos(x)[20:]         # desde que la ventana entera es de falta
print(round(max(m), 3), round(min(m), 3))  # => 1.094 0.923
```

Con la falta entera dentro de la ventana, el módulo estimado oscila entre 0,923 y 1,094 de la corriente real: un ±9 % que se repite cada ciclo y decae con la continua. Para un relé de distancia, un 9 % de más en la corriente es un 9 % de menos en la impedancia, y una falta fuera de su zona puede parecer dentro.

El remedio clásico es el **filtro mímico** (*mimic filter*): un filtro que, con una muestra anterior, imita la impedancia `R + jωL` de la red y anula la exponencial con la constante de tiempo `τ = L/R`. Si `y[n] = K·((1 + τn)·x[n] − τn·x[n−1])`, con `τn = τ·fs` la constante de tiempo en muestras, la exponencial `e^(−n/τn)` sale casi cero (es la derivada discreta de la exponencial más la exponencial misma). `K` ajusta la ganancia a 50 Hz a la unidad:

```python
def mimico(x, tau):
    tn = tau * FS
    k = 1 / abs((1 + tn) - tn * cmath.exp(-2j * math.pi / N))
    y, anterior = [], x[0]
    for v in x:
        y.append(k * ((1 + tn) * v - tn * anterior))
        anterior = v
    return y, k


y, k = mimico(x, TAU)
m = modulos(y)[20:]
print(round(max(m), 3), round(min(m), 3))  # => 1.0 0.994
y_mal, _ = mimico(x, TAU / 2)           # τ ajustada a la mitad de la real
m = modulos(y_mal)[20:]
print(round(max(m), 3), round(min(m), 3))  # => 1.006 0.995
print(round(k, 4), round(k * (1 + 2 * TAU * FS), 1))  # => 0.0632 6.4
```

Con el filtro, el error cae por debajo del 1 %, y sigue ahí aunque la constante de tiempo ajustada sea la mitad de la real: no hace falta conocer `τ` con precisión. El precio está en la última línea. La ganancia del filtro a la frecuencia de Nyquist, `K·(1 + 2τn)`, es 6,4: amplifica el ruido y los armónicos altos seis veces más que la fundamental, y por eso va siempre detrás de un filtro antisolapamiento analógico (capítulo 12 de *Señales y control*) y la DFT, que los rechaza después.

![Gráfica del módulo estimado de la corriente frente al tiempo, de 0 a 100 ms, con una falta de 1 A eficaz que empieza a los 20 ms tras una carga de 0,1 A. Las curvas empiezan a los 19 ms, cuando la ventana tiene sus 20 primeras muestras, en 0,1 A. Durante el ciclo siguiente suben mientras la ventana se llena de muestras de falta. Desde los 40 ms, la DFT sin filtrar oscila alrededor de 1 A con un periodo de 20 ms: 1,09 A en el primer máximo, 0,92 A en el primer mínimo, y cada vez menos según decae la continua. La DFT tras el filtro mímico se queda plana en 1,0 A desde los 40 ms. Una línea discontinua marca el valor real, 1 A.](figures/18-dft-mimic.svg "Módulo estimado con la DFT de un ciclo: la continua que decae lo hace oscilar un 9 %; el filtro mímico la quita")

Tras el salto, la estimación tarda **un ciclo entero** en llegar al valor nuevo, porque la ventana mezcla muestras de antes y de después: 20 ms de retardo mínimo. Los relés rápidos de transporte usan ventanas de medio ciclo, más ruidosas, o algoritmos en el dominio del tiempo.

## La impedancia que ve el relé

En una falta trifásica franca a una distancia `m` (en tanto por uno de la longitud) de un extremo de la línea, la tensión que queda en ese extremo es la caída en el trozo de línea hasta la falta: `V = m·ZL·I`. El relé divide los dos fasores y obtiene `Z = V/I = m·ZL`, que solo depende de dónde está la falta y de la impedancia de la línea, no de las centrales ni de la corriente. Para la línea L12 de la red de referencia (60 km con 0,06 + j0,40 Ω/km), `ZL = 3,6 + j24 Ω`, con un ángulo de 81,5°.

Para comprobarlo con pandapower, basta partir la línea L12 en dos con un nudo intermedio `F` a la distancia `m` de N1, provocar ahí la falta con `calc_sc` y pedir los resultados por ramas, que incluyen la tensión y la corriente en cada extremo:

```python
import logging
import warnings

warnings.filterwarnings("ignore")
import pandapower as pp
import pandapower.shortcircuit as sc

logging.getLogger("pandapower").setLevel(logging.ERROR)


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


LINEA = dict(r_ohm_per_km=0.06, x_ohm_per_km=0.40, c_nf_per_km=9.0, max_i_ka=1.0,
             r0_ohm_per_km=0.18, x0_ohm_per_km=1.20, c0_nf_per_km=5.0)
ZL = complex(0.06, 0.40) * 60


def fasor_pp(modulo, grados):
    return modulo * cmath.exp(1j * math.radians(grados))


def falta_en_l12(m, rf=0.0):
    """Falta trifásica a m·60 km de N1 en L12; devuelve Z vista desde N1 y las corrientes de los dos lados."""
    net = red_referencia()
    n2 = int(net.line.to_bus.at[0])
    f = pp.create_bus(net, 220, name="F")
    net.line.at[0, "to_bus"] = f
    net.line.at[0, "length_km"] = 60 * m
    resto = pp.create_line_from_parameters(net, f, n2, 60 * (1 - m), **LINEA)
    sc.calc_sc(net, bus=f, case="max", branch_results=True, r_fault_ohm=rf)
    r = net.res_line_sc.loc[0]
    v1 = fasor_pp(r.vm_from_pu * 220e3 / math.sqrt(3), r.va_from_degree)
    i1 = fasor_pp(r.ikss_from_ka * 1e3, r.ikss_from_degree)
    i2 = fasor_pp(net.res_line_sc.ikss_to_ka.at[resto] * 1e3, net.res_line_sc.ikss_to_degree.at[resto])
    return v1 / i1, i1, i2


for m in (0.2, 0.5, 0.8):
    z, i1, i2 = falta_en_l12(m)
    print(m, round(abs(z - m * ZL), 6), round(abs(i1)), round(abs(i2)))
```

```text
0.2 0.0 4537 867
0.5 0.0 3472 1166
0.8 0.0 2778 1447
```

La impedancia vista coincide con `m·ZL` hasta el micro-ohmio en los tres puntos, mientras la corriente desde N1 pasa de 4537 A a 2778 A. Un relé de sobreintensidad tendría que adivinar la distancia por la corriente; el de distancia la lee. En el relé real, con un transformador de tensión de 220 kV/110 V (relación 2000) y un TI de 1000/1 A, por ejemplo, los ohmios del relé son los primarios por `1000/2000 = 0,5`, y un error en una de las dos relaciones desplaza todas las zonas.

## Zonas y características

Un relé de distancia no se ajusta para el 100 % de la línea, porque los errores de los TI, del transformador de tensión y de los datos de la línea pueden hacer que una falta justo después de la barra remota parezca dentro. Se escalonan **zonas**, como en esta configuración de ejemplo para el relé de L12 en N1:

| Zona | Alcance | Retardo | Para qué |
|---|---|---|---|
| 1 | 80 % de L12 | ninguno | faltas seguras en la línea |
| 2 | 120 % de L12 | 0,4 s | el 20 % final y la barra N2 |
| 3 | L12 + 120 % de L24 | 1,0 s | respaldo de la línea siguiente |

Las faltas del 20 % final las ve sin retardo la zona 1 del otro extremo, y este, en zona 2. Para despejar toda la línea sin retardo, los relés se comunican (**teleprotección**): si el otro extremo ve la falta hacia delante, lo dice por fibra y este dispara también. La zona 2 tiene que quedarse corta de la zona 1 de la línea más corta que sale de N2, que aquí es L24 (50 km): 1,2 × 60 = 72 km, menos que 60 + 0,8 × 50 = 100 km.

![Diagrama de escalones de las zonas de distancia. Arriba, un esquema unifilar horizontal: la barra N1, con el TI y el relé 21 de la línea L12, la línea L12 de 60 km hasta la barra N2 y la línea L24 de 50 km hasta la barra N4. Debajo, una gráfica de tiempo frente a distancia desde N1: la zona 1 es un escalón a tiempo cero hasta 48 km (el 80 % de L12); la zona 2, un escalón a 0,4 s hasta 72 km, pasada la barra N2; la zona 3, un escalón a 1,0 s hasta 120 km, pasado el final de L24. En discontinua, el relé de L24 en N2 con su zona 1 de 40 km a tiempo cero a partir de N2.](figures/18-distance-zones.svg "Zonas escalonadas del relé de distancia de L12 en N1")

En el plano R-X, cada zona es una región. La más antigua es la **mho**: un círculo que pasa por el origen y cuyo diámetro es la impedancia de alcance, con el ángulo de la línea. Es direccional por construcción (las faltas detrás del relé dan una impedancia en el tercer cuadrante, fuera del círculo) y se comprueba con una línea: el punto `Z` está dentro si `|Z − Zr/2| ≤ |Zr|/2`. La **cuadrilateral** es un polígono con un alcance reactivo y otro resistivo que se ajustan por separado, y permite cubrir más resistencia de falta sin alargar el alcance a lo largo de la línea.

```python
def en_mho(z, alcance):
    return bool(abs(z - alcance / 2) <= abs(alcance) / 2)


def en_cuadrilateral(z, x_max, r_max, angulo=math.radians(81.5)):
    """Polígono: por debajo de x_max, encima de R, y entre la recta de la línea desplazada ±r_max."""
    r_linea = z.imag / math.tan(angulo)          # R de la línea a la altura de z
    return bool(0 <= z.imag <= x_max and -r_max <= z.real - r_linea <= r_max)


ZONAS = {1: 0.8 * ZL, 2: 1.2 * ZL, 3: ZL + 1.2 * complex(0.06, 0.40) * 50}
print({k: (round(v.real, 2), round(v.imag, 2)) for k, v in ZONAS.items()})  # => {1: (2.88, 19.2), 2: (4.32, 28.8), 3: (7.2, 48.0)}
```

Lo que no debe entrar nunca en ninguna zona es la **carga**. Con el flujo de cargas del capítulo 9, L12 lleva 214 MW desde N1; la impedancia que eso representa es `|V|²/S*`:

```python
net = red_referencia()
pp.runpp(net, numba=False)
v = net.res_bus.vm_pu.at[0] * 220e3
s = complex(net.res_line.p_from_mw.at[0], net.res_line.q_from_mvar.at[0]) * 1e6
z_carga = v**2 / s.conjugate()
print(round(z_carga.real, 1), round(z_carga.imag, 1))  # => 205.5 79.6
print([en_mho(z_carga, a) for a in ZONAS.values()])  # => [False, False, False]
```

Unos 220 Ω con 21° de ángulo (L12 lleva también la reactiva que G1 entrega), muy lejos del círculo de la zona 3, cuyo punto más alejado está a 48,5 Ω. Pero la carga se acerca al origen cuando la tensión baja y la corriente sube, que es lo que pasa en una red al borde del colapso de tensión (capítulo 23): una zona 3 larga que ve la carga como una falta dispara líneas sanas y empeora el problema. Ocurrió en el apagón del noreste de Estados Unidos y Canadá de 2003, según el informe final del grupo de trabajo conjunto de los dos gobiernos, y desde entonces se ha generalizado limitar los alcances resistivos con una «cuña» que recorta la zona de carga (la técnica ya existía; el informe pidió revisar las zonas 3 de las líneas de 230 kV o más).

## La resistencia de falta y la otra fuente

Las faltas reales no son francas: un arco tiene unos pocos ohmios; una falta a tierra a través de un árbol, más. Con una resistencia de falta `Rf`, la tensión en el relé es `V = m·ZL·I1 + Rf·(I1 + I2)`, donde `I2` es la corriente que llega a la falta desde el otro extremo. Dividiendo por `I1`:

`Z = m·ZL + Rf·(1 + I2/I1)`

La resistencia de falta aparece **multiplicada** por `1 + I2/I1`: el otro extremo, al alimentar la falta, la hace parecer mayor (efecto *infeed*). Con pandapower:

```python
for rf in (5, 10):
    z, i1, i2 = falta_en_l12(0.8, rf)
    print(rf, round(z.real, 2), round(z.imag, 2), round(abs(i2 / i1), 3), en_mho(z, ZONAS[1]), en_mho(z, ZONAS[2]))
```

```text
5 10.48 19.2 0.521 False True
10 18.09 19.2 0.521 False False
```

Con la falta al 80 %, 5 Ω de resistencia se ven como 7,6 Ω (5 × 1,521) y la impedancia sale del círculo de la zona 1; con 10 Ω, también del de la zona 2. La reactancia, en cambio, sigue en 19,2 Ω, porque en el cálculo de la IEC 60909 todas las fuentes tienen la misma tensión y fase, y `I2/I1` sale real: la resistencia se suma en horizontal. Por eso la cuadrilateral, que mira la reactancia y deja un alcance resistivo ancho, se impone en las faltas a tierra.

Con carga previa la cosa cambia. Si la línea exporta potencia, la fuente de N1 va adelantada un ángulo δ a la de N2, `I2/I1` deja de ser real y `Rf·(1 + I2/I1)` se inclina en el plano R-X. Un modelo de dos fuentes de 220 kV detrás de reactancias equivalentes (j20 Ω en N1 y j40 Ω en N2, hipótesis de ejemplo) lo enseña:

```python
U = 220e3 / math.sqrt(3)


def z_vista(m, rf, delta_grados, zs1=20j, zs2=40j):
    e1, e2 = U, U * cmath.exp(-1j * math.radians(delta_grados))
    za, zb = zs1 + m * ZL, zs2 + (1 - m) * ZL
    vf = (e1 / za + e2 / zb) / (1 / za + 1 / zb + 1 / rf)
    i1 = (e1 - vf) / za
    return (e1 - zs1 * i1) / i1


for delta in (0, 15, 30, -30):
    z = z_vista(0.8, 10, delta)
    print(delta, round(z.real, 1), round(z.imag, 1))
```

```text
0 21.6 18.7
15 20.2 16.7
30 18.6 15.3
-30 22.8 24.3
```

Ya sin carga la reactancia sale algo menor que 19,2 Ω (18,7 Ω), porque las fuentes del modelo son reactancias puras y la línea no, y `I2/I1` no es del todo real. En el extremo que exporta, con 30° de ángulo, baja a 15,3 Ω: la falta al 80 % parece estar al 64 %, y una falta resistiva cerca de la barra remota puede caer en la zona 1. Es el **sobrealcance** del extremo exportador. El que importa (−30°) ve 24,3 Ω, más que la línea entera: **subalcanza**. Los relés modernos inclinan la recta superior de la cuadrilateral según la corriente de carga previa para compensarlo.

![Plano R-X a la misma escala en los dos ejes, con R de −25 a 50 Ω y X de −10 a 55 Ω. La impedancia de la línea L12 es un segmento desde el origen hasta 3,6 + j24 Ω, con un ángulo de 81,5°. Tres círculos mho pasan por el origen con el diámetro sobre esa dirección: la zona 1 hasta 2,88 + j19,2 Ω, la zona 2 hasta 4,32 + j28,8 Ω y la zona 3 hasta 7,2 + j48 Ω. Un cuadrilátero sombreado de zona 1 va de X = 0 a X = 19,2 Ω, con 20 Ω de alcance resistivo a cada lado de la recta de la línea. Tres puntos marcan faltas al 80 % de la línea: la franca, en 2,88 + j19,2 Ω, en el borde de la zona 1; con 10 Ω de resistencia de falta, en 18,1 + j19,2 Ω, fuera de los tres círculos y en el borde superior del cuadrilátero; y la misma falta vista desde el extremo que exporta con 30° de ángulo, en 18,6 + j15,3 Ω, dentro del cuadrilátero y más abajo. Una nota indica que la carga de L12, 205,5 + j79,6 Ω, queda fuera de la gráfica, a la derecha.](figures/18-rx-plane.svg "Las zonas en el plano R-X: los círculos mho no ven la falta resistiva; la cuadrilateral sí, y con carga la ve más cerca de lo que está")

## Faltas a tierra: la compensación homopolar

En una falta fase-tierra, la tensión de la fase en falta en el relé no es `m·Z1·Ia`. Con las componentes simétricas del capítulo 14, la caída en el trozo de línea es `m·(Z1·I1 + Z2·I2 + Z0·I0)`, y como en una línea `Z2 = Z1`:

`Va = m·Z1·(Ia + k0·3I0)`, con `k0 = (Z0 − Z1)/(3·Z1)`

Si el relé divide `Va` entre `Ia`, mide `m·Z1` multiplicado por un factor que depende del reparto entre `Ia` e `I0`, es decir, de la red. Si divide entre `Ia + k0·3I0`, mide `m·Z1` exactamente. Por eso los elementos de tierra del relé de distancia usan la **corriente compensada** con el factor `k0`, que es un ajuste más. Para L12, con `Z0 = 3·Z1` en esta red de referencia, `k0` es real y vale 2/3:

```python
Z1_KM, Z0_KM = complex(0.06, 0.40), complex(0.18, 1.20)
k0 = (Z0_KM - Z1_KM) / (3 * Z1_KM)
print(round(k0.real, 4), abs(round(k0.imag, 4)))  # => 0.6667 0.0
```

El relé tiene seis lazos de medida: tres fase-tierra (con la corriente compensada) y tres entre fases (con la tensión y la corriente compuestas, `Vab/(Ia − Ib)`), y en cada falta solo los lazos de las fases implicadas miden `m·Z1`; los demás ven impedancias mayores. La avería de este capítulo enseña qué pasa si `k0` está mal.

## La protección diferencial

La protección de distancia tiene alcance; la **diferencial** tiene fronteras. Aplica la primera ley de Kirchhoff a un equipo (un transformador, un generador, una barra, un cable corto): con TI a todos sus lados, la suma de las corrientes que entran tiene que ser cero salvo que haya una falta dentro. La **corriente diferencial** `Id = |I1 + I2|`, con las dos medidas hacia dentro, vale cero con carga y con faltas externas, y la corriente de falta con una interna. Es selectiva por definición y no necesita retardo.

El problema son los TI. Nunca son idénticos, y en una falta externa con mucha corriente, uno puede saturar y el otro no: el capítulo 17 ha visto un TI de protección dar el 54 % de la corriente real en el segundo ciclo. La diferencia aparente sería enorme. La solución es la **característica porcentual**: el relé exige que `Id` supere un porcentaje de la **corriente de frenado** `Ir = (|I1| + |I2|)/2`, que es grande precisamente en las faltas externas. Con una característica de ejemplo de dos pendientes (arranque mínimo 0,3 veces la nominal, pendiente del 30 % hasta 2 veces la nominal de frenado y del 80 % por encima):

```python
def umbral(ir):
    return max(0.3, 0.3 * ir) if ir <= 2 else 0.6 + 0.8 * (ir - 2)


def dispara_87(i1, i2):
    """Corrientes en múltiplos de la nominal, las dos medidas hacia dentro del equipo."""
    i_d, i_r = abs(i1 + i2), (abs(i1) + abs(i2)) / 2
    return round(i_d, 2), round(i_r, 2), i_d > umbral(i_r)


print(dispara_87(1.0, -0.95))  # => (0.05, 0.97, False)
print(dispara_87(10.0, -10.0 * 65.6 / 120.5))  # => (4.56, 7.72, False)
print(dispara_87(5.0, 1.0))  # => (6.0, 3.0, True)
print(dispara_87(6.0, 0.0))  # => (6.0, 3.0, True)
```

Carga con un 5 % de error entre TI: nada. Falta externa de 10 veces la nominal con un TI al 54 %: 4,56 de diferencial frente a un umbral de 5,18 con 7,72 de frenado; no dispara, aunque por poco, y por eso la segunda pendiente es tan empinada. Falta interna alimentada por los dos lados: dispara con holgura. La última línea es el problema de la sección siguiente: 6 veces la nominal entrando por un solo lado, sin salir por el otro. Para la diferencial es una falta interna de manual.

![Gráfica de la característica de la protección diferencial porcentual, con la corriente de frenado Ir de 0 a 10 veces la nominal en horizontal y la corriente diferencial Id de 0 a 10 en vertical. La frontera de disparo es una línea quebrada: horizontal en 0,3 hasta Ir = 1, sube con pendiente 0,3 hasta 0,6 en Ir = 2 y después con pendiente 0,8 hasta 7 en Ir = 10. La región de encima, sombreada, es la de disparo; la de debajo, la de bloqueo. Tres puntos: la carga con un 5 % de error entre TI en Ir = 0,97 e Id = 0,05, muy abajo; la falta externa con un TI saturado en Ir = 7,72 e Id = 4,56, justo debajo de la frontera; y en Ir = 3 e Id = 6, muy por encima, la falta interna, rodeada por un anillo amarillo porque la corriente de inserción del transformador cae en el mismo punto.](figures/18-differential.svg "La característica porcentual separa la carga y la falta externa de la interna, pero no la inserción del transformador")

## El transformador: relación, grupo y corriente de inserción

Aplicada a un transformador, la diferencial tiene que comparar corrientes que no son iguales ni con el equipo sano. Tres correcciones, que un relé digital hace con números:

- **Relación**: el transformador elevador T1 de la red de referencia (500 MVA, 220/20 kV) tiene 1312 A nominales en alta y 14 434 A en baja. Los TI normalizados no dan exactamente la misma corriente secundaria en los dos lados, y el relé multiplica cada lado por su factor. Si el transformador tiene tomas en carga (capítulo 11), la relación cambia con la toma y el relé ve una diferencial falsa de hasta el porcentaje de regulación: la primera pendiente tiene que cubrirlo.
- **Grupo de conexión**: en un YNd11, las corrientes de un lado van 30° desfasadas respecto al otro (capítulo 8 de *Máquinas eléctricas y accionamientos*). El relé gira las de un lado con la misma combinación de fases que hace el devanado en triángulo.
- **Corriente homopolar**: en una falta a tierra externa en la red de 220 kV, el neutro de la estrella de T1 aporta corriente homopolar que circula por el triángulo sin salir a la red de 20 kV (capítulo 14). El lado de alta la ve y el de baja no: el relé la resta (`Ia − I0`) antes de comparar.

La cuarta diferencia no se corrige: es física. Al conectar un transformador en vacío, el flujo del núcleo arranca de su valor remanente y no del que correspondería a la tensión en ese instante. Si el cierre coincide con el paso por cero de la tensión, el flujo tendría que llegar a dos veces el nominal más la remanencia, y el núcleo satura a fondo: la **corriente de inserción** (*inrush*), de varias veces la nominal, que entra por un solo lado y decae en segundos. Para la diferencial, es la última línea de arriba.

Lo que la distingue de una falta es su forma. La corriente de inserción son pulsos de un solo signo, uno por ciclo, y una onda así tiene mucho **segundo armónico**; una corriente de falta, casi ninguno. Los relés bloquean el disparo cuando el cociente entre el segundo armónico y la fundamental supera un umbral; según las notas de aplicación publicadas de SEL y de Florida Power & Light con GE, el ajuste tradicional está entre el 15 y el 20 %. Un transformador de juguete en p.u. (codo de saturación a 1,15 veces el flujo nominal con un 0,5 % de corriente magnetizante y 0,3 p.u. de reactancia saturada, hipótesis de ejemplo) cerrado en el paso por cero de la tensión enseña el límite de esa idea:

```python
def i_magnetizante(lam, codo=1.15, i_codo=0.005, l_aire=0.3):
    a = abs(lam)
    i = a * i_codo / codo if a <= codo else i_codo + (a - codo) / l_aire
    return math.copysign(i, lam)


def insercion(remanencia, ciclos=1, pasos=400, r=0.01):
    lam, dt, i = remanencia, 1 / F / pasos, []
    for k in range(ciclos * pasos):
        i.append(i_magnetizante(lam))
        lam += W * (math.sin(W * k * dt) - r * i[-1]) * dt
    return i


def segundo_armonico(x):
    n = len(x)
    h1, h2 = (abs(sum(v * cmath.exp(-2j * math.pi * h * k / n) for k, v in enumerate(x))) for h in (1, 2))
    return round(100 * h2 / h1, 1)


for rem in (0.0, 0.4, 0.8):
    i = insercion(rem)
    print(rem, round(max(i), 2), segundo_armonico(i))
```

```text
0.0 2.76 51.9
0.4 4.02 31.5
0.8 5.27 13.5
```

Sin remanencia, el primer ciclo lleva un 52 % de segundo armónico y el bloqueo funciona sin problema. Con un 80 % de remanencia a favor, el núcleo satura tanto que el pulso se ensancha, la onda se parece más a una senoidal desplazada y el segundo armónico cae al 13,5 %, por debajo de un ajuste del 15 %: la diferencial dispararía al conectar el transformador. Es lo que las notas de SEL llaman ultrasaturación, más frecuente con las chapas modernas de bajas pérdidas. Los remedios que proponen: bloqueo cruzado (si una fase ve segundo armónico, bloquea las tres), umbrales más bajos con otros criterios de respaldo, o insensibilizar la diferencial unos ciclos tras la conexión.

## Con el ordenador

Recorre la línea L12 con faltas trifásicas cada 10 % y resistencias de falta de 0, 5 y 10 Ω, y clasifica cada una por zonas con las mho de arriba y con una cuadrilateral de zona 1 de 20 Ω de alcance resistivo:

```python
def zona_mho(z):
    return next((k for k, a in ZONAS.items() if en_mho(z, a)), None)


filas = []
for rf in (0, 5, 10):
    zonas = []
    for paso in range(1, 10):
        z, _, _ = falta_en_l12(paso / 10, rf)
        zonas.append((zona_mho(z), en_cuadrilateral(z, ZONAS[1].imag, 20)))
    filas.append(zonas)
print([z for z, _ in filas[0]])  # => [1, 1, 1, 1, 1, 1, 1, 1, 2]
print([z for z, _ in filas[2]])  # => [3, 2, 2, 2, 2, 2, 3, 3, 3]
print([q for _, q in filas[2]])  # => [True, True, True, True, True, True, True, True, False]
```

Las faltas francas caen en zona 1 hasta el 80 % y en zona 2 al 90 %, como se diseñó. Con 10 Ω, ninguna mho de zona 1 ve nada: las faltas del 20 al 60 % esperan los 0,4 s de la zona 2, y las demás, el segundo de la zona 3. Cerca del relé, el círculo es tan estrecho que la resistencia lo desborda; cerca del final, se suma a una reactancia que ya está en el límite. La cuadrilateral de zona 1 ve las de 10 Ω hasta el 80 % y deja fuera la del 90 %, porque su alcance reactivo es el mismo que el de la mho. Repite el experimento con `case="min"` y con la central G3 fuera de servicio (`net.gen.at[1, "in_service"] = False`) para ver cómo cambia el *infeed*.

## Avería

Tras sustituir el relé de distancia de L12 en N1, una falta fase-tierra franca a 36 km de N1 (el 60 % de la línea) la despeja la zona 2, con 0,4 s de retardo, en vez de la zona 1. El registro del relé dice que midió `Z = 3,6 + j24,0 Ω`, la impedancia de la línea entera. Las faltas entre fases se despejan bien. El estudio de cortocircuito confirma que la corriente de falta en el relé era `Ia = 3·I0` (la otra fuente apenas aporta homopolar). ¿Qué ajuste está mal?

<details class="ej" markdown="1">
<summary>Solución</summary>

El factor de compensación homopolar. Con `Ia = 3I0`, la tensión en el relé es `Va = m·Z1·(Ia + k0·Ia) = m·Z1·Ia·(1 + k0)`. Si el relé nuevo tiene `k0 = 0` (o le falta el ajuste), divide `Va` entre `Ia` y mide `m·Z1·(1 + k0)`:

```python
m = 0.6
z_medida = m * ZL * (1 + k0)
print(round(z_medida.real, 2), round(z_medida.imag, 2))  # => 3.6 24.0
print(en_mho(z_medida, ZONAS[1]), en_mho(z_medida, ZONAS[2]))  # => False True
```

Con `k0 = 2/3`, el 60 % se ve como el 100 %: fuera de la zona 1 (80 %) y dentro de la 2. Las faltas entre fases no usan `k0` y por eso se despejan bien. Es un **subalcance** de los elementos de tierra en un 40 %: cualquier falta a tierra más allá del 48 % de la línea espera 0,4 s. Se corrige poniendo `k0 = 0,667∠0°` (o su equivalente `Z0/Z1 = 3` si el relé lo pide así). Conviene comprobarlo con una inyección de prueba de los seis lazos.
</details>

## Resumen

- Un relé digital estima fasores con la **DFT de un ciclo**; la continua que decae de la falta hace oscilar el módulo estimado (±9 % con τ = 50 ms). El **filtro mímico** la elimina aunque τ no se conozca bien, a cambio de amplificar el ruido alto.
- La **protección de distancia** mide `Z = V/I = m·ZL` con faltas francas, independiente de la red. Se ajusta por **zonas**: la 1 al 80 % sin retardo, la 2 al 120 % con retardo, la 3 como respaldo; la carga no puede entrar en ninguna.
- La **resistencia de falta** se ve multiplicada por `1 + I2/I1`. Sin carga previa se suma en R; con carga, inclina la impedancia y el extremo exportador sobrealcanza. La cuadrilateral cubre más resistencia que la mho.
- Los lazos de tierra usan la corriente compensada `Ia + k0·3I0`, con `k0 = (Z0 − Z1)/(3Z1)`; sin ella, el relé subalcanza.
- La **diferencial** compara corrientes que entran y salen de un equipo, con una característica porcentual que tolera errores de TI y saturación en faltas externas. En un transformador corrige relación, grupo y homopolar, y bloquea la **corriente de inserción** por su segundo armónico, que con mucha remanencia puede caer por debajo del umbral.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la zona 1 no se ajusta al 100 % de la línea, si así despejaría sin retardo todas sus faltas?</summary>

Porque una falta justo después de la barra remota, ya en otra línea, da una impedancia apenas mayor que `ZL`, y un error de unos pocos por ciento la haría parecer dentro. Y los hay: las relaciones del TI y del transformador de tensión, la estimación del fasor, los parámetros de la línea (calculados, no medidos: capítulo 5) y el sobrealcance del extremo exportador. Una zona 1 al 100 % dispararía sin retardo por faltas de la línea siguiente, que tienen que despejar sus propios relés: se perdería la selectividad. Con el 80 %, el margen del 20 % absorbe los errores, y el 20 % final se despeja en zona 2 o, con teleprotección, sin retardo por la orden del otro extremo.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula, con `falta_en_l12`, la resistencia de falta máxima que la zona 1 mho ve con una falta al 50 % de L12.</summary>

Basta con buscar el `rf` más alto que deja la impedancia dentro del círculo, por bisección:

```python
lo, hi = 0.0, 10.0
for _ in range(20):
    medio = (lo + hi) / 2
    z, _, _ = falta_en_l12(0.5, medio)
    lo, hi = (medio, hi) if en_mho(z, ZONAS[1]) else (lo, medio)
print(round(lo, 2))  # => 6.77
```

Unos 6,8 Ω. A la mitad de la línea, la impedancia franca es 1,8 + j12 Ω, y a esa altura el borde derecho del círculo de zona 1 (centro en 1,44 + j9,6 Ω, radio 9,71 Ω) está en R ≈ 10,9 Ω. La resistencia de falta se suma multiplicada por el *infeed*, `1 + |I2/I1| ≈ 1,34` en este punto, así que cabe `(10,9 − 1,8)/1,34 ≈ 6,8 Ω`. Más cerca del relé o del final del alcance, el círculo es más estrecho y cabe menos. Una falta a tierra a través de un apoyo puede tener decenas de ohmios: por eso la mho se complementa con una cuadrilateral o con elementos de tierra con alcance resistivo propio.
</details>

<details class="ej" markdown="1">
<summary>3. Un script de un compañero, generado con IA, calcula la corriente diferencial de un transformador YNd11 restando directamente las corrientes secundarias de los TI de los dos lados, ya escaladas por la relación. Con carga nominal le sale una diferencial del 52 % de la nominal. ¿Qué le falta?</summary>

La compensación del grupo de conexión. En un YNd11 las corrientes del lado de baja van desfasadas 30° respecto a las de alta. Dos fasores de igual módulo y desfasados 30° tienen una diferencia de `2·sen(15°) = 0,518` veces su módulo, que es el 52 % que sale. El relé (y el script) tienen que girar las corrientes de un lado antes de comparar, con la misma combinación que hace el triángulo (por ejemplo, `(Ia − Ib)/√3`), y, en el lado de la estrella con neutro a tierra, quitar la corriente homopolar, que la misma combinación ya elimina. Es un fallo típico al pasar fórmulas a código: `Id = |I1 + I2|` es correcta, pero supone las dos corrientes en la misma referencia.
</details>
