# Desacoplado rápido, flujo en continua y contingencias

Un flujo de cargas responde a una pregunta: con esta generación y este consumo, ¿qué tensiones y qué flujos hay? Pero el operador de una red de transporte necesita además la respuesta a otra, mucho más cara: **¿y si ahora mismo falla cualquier elemento?** Una línea que cae por un rayo, un transformador que dispara, un grupo que se desconecta. La red tiene que aguantar cualquiera de esos fallos sin sobrecargas ni tensiones fuera de margen: es el **criterio N-1**. En una red de miles de líneas, eso son miles de flujos de cargas cada pocos minutos, y por eso la operación vive de aproximaciones que cambian un poco de exactitud por mucha velocidad.

En este capítulo vas a programar tres. El **desacoplado rápido** aprovecha que la potencia activa depende sobre todo de los ángulos y la reactiva de las tensiones para resolver el flujo con dos matrices constantes. El **flujo en continua** va más lejos: olvida la reactiva y las pérdidas, y el problema se vuelve lineal. Y sobre él, los **factores de distribución**: el PTDF dice qué fracción de un intercambio de potencia pasa por cada línea, y el LODF, cómo se reparte el flujo de una línea cuando se abre. Con ellos harás el análisis N-1 de la red de referencia y descubrirás que el flujo en continua da por segura una contingencia que en alterna hunde la tensión de N2 hasta 0,80 p.u. Necesitas el Newton-Raphson del capítulo 9 y la idea de por qué P va con el ángulo y Q con la tensión (capítulo 2).

## Las piezas del capítulo 9

Los cálculos de este capítulo usan los datos de la red de referencia, la matriz de admitancias, las potencias y el solver de sistemas lineales del capítulo 9, compactados:

```python
import cmath
import math

BASE = 100.0
NUDOS = ["N1", "N2", "N3", "N4", "N5", "G1", "G3"]
POS = {k: i for i, k in enumerate(NUDOS)}
LINEAS = [("N1", "N2", 60), ("N1", "N3", 80), ("N2", "N4", 50),
          ("N3", "N4", 40), ("N3", "N5", 70), ("N4", "N5", 30)]
TRAFOS = [("G1", "N1", 500), ("G3", "N3", 250)]
TIPO = {"G1": "slack", "G3": "PV"}
P_ESP = {"N2": -2.0, "N4": -1.5, "N5": -1.0, "G3": 1.5}
Q_ESP = {"N2": -0.8, "N4": -0.5, "N5": -0.4}
V_ESP = {"G1": 1.05, "G3": 1.04}
S_MAX = math.sqrt(3) * 220 * 1.0                  # MVA: 1 kA a 220 kV, el límite de las líneas


def ramas():
    zb, lista = 220**2 / BASE, []
    for i, k, km in LINEAS:
        lista.append((f"L{i[1]}{k[1]}", i, k, complex(0.06, 0.40) * km / zb,
                      2 * math.pi * 50 * 9.0e-9 * km * zb))
    for i, k, s in TRAFOS:
        zk, rk = 0.12 * BASE / s, 0.003 * BASE / s
        lista.append((f"T{i[1]}", i, k, complex(rk, math.sqrt(zk**2 - rk**2)), 0.0))
    return lista


def ybus(lista):
    Y = [[0j] * len(NUDOS) for _ in NUDOS]
    for _, a, b, z, bc in lista:
        i, k = POS[a], POS[b]
        Y[i][i] += 1 / z + 0.5j * bc
        Y[k][k] += 1 / z + 0.5j * bc
        Y[i][k] -= 1 / z
        Y[k][i] -= 1 / z
    return Y


def potencias(Y, V, th):
    P, Q = [0.0] * len(V), [0.0] * len(V)
    for i in range(len(V)):
        for k in range(len(V)):
            if Y[i][k]:
                g, b, a = Y[i][k].real, Y[i][k].imag, th[i] - th[k]
                P[i] += V[i] * V[k] * (g * math.cos(a) + b * math.sin(a))
                Q[i] += V[i] * V[k] * (g * math.sin(a) - b * math.cos(a))
    return P, Q


def resolver(A, b):
    n = len(b)
    M = [fila[:] + [b[i]] for i, fila in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        for r in range(c + 1, n):
            f = M[r][c] / M[c][c]
            if f:
                for k in range(c, n + 1):
                    M[r][k] -= f * M[c][k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (M[r][n] - sum(M[r][k] * x[k] for k in range(r + 1, n))) / M[r][r]
    return x


RAMAS = ramas()
Y = ybus(RAMAS)
ANG = [POS[k] for k in NUDOS if TIPO.get(k) != "slack"]
MOD = [POS[k] for k in NUDOS if k not in TIPO]
print(len(RAMAS), len(ANG), len(MOD))  # => 8 6 5
```

## P va con el ángulo, Q va con la tensión

El capítulo 2 lo vio en un vano: la potencia activa que pasa por una línea inductiva depende del seno de la diferencia de ángulos, y la reactiva, de la diferencia de módulos. En el jacobiano eso se lee en el tamaño de sus cuatro bloques. Mídelo en N2, en el punto de funcionamiento del capítulo 9, moviendo un poco su ángulo y su tensión:

```python
V0 = [1.0225, 0.9696, 1.0011, 0.9736, 0.9728, 1.05, 1.04]       # solución del capítulo 9
th0 = [math.radians(a) for a in (-3.904, -9.677, -7.228, -9.978, -10.126, 0.0, -3.320)]
h = 1e-6
P1, Q1 = potencias(Y, V0, th0)
P2, Q2 = potencias(Y, V0, [t + h * (i == 1) for i, t in enumerate(th0)])
P3, Q3 = potencias(Y, [v + h * (i == 1) for i, v in enumerate(V0)], th0)
dP_dth, dQ_dth = (P2[1] - P1[1]) / h, (Q2[1] - Q1[1]) / h
dP_dV, dQ_dV = (P3[1] - P1[1]) / h, (Q3[1] - Q1[1]) / h
print(round(dP_dth, 1), round(dP_dV, 1))  # => 41.5 4.2
print(round(dQ_dth, 1), round(dQ_dV, 1))  # => -8.1 41.2
```

Mover el ángulo de N2 un radián cambia su potencia activa en 41,5 p.u.; mover su tensión 1 p.u., solo 4,2. Con la reactiva pasa lo contrario. Los bloques H (∂P/∂θ) y L (∂Q/∂V) mandan; N y M son entre cinco y diez veces más pequeños. La razón es la relación entre la reactancia y la resistencia de las líneas: con `x/r` = 6,7 en la red de referencia (y más de 10 en 400 kV), los acoplamientos cruzados son pequeños. En una red de baja tensión, con `x/r` cercano a 1, no lo son, y lo que sigue funciona mucho peor.

## El desacoplado rápido

Si los bloques N y M son pequeños, puedes ignorarlos y resolver dos problemas más pequeños: los ángulos con las ecuaciones de P y las tensiones con las de Q. Stott y Alsaç (1974) dieron un paso más con tres aproximaciones que, cerca del funcionamiento normal, cambian poco el resultado: los cosenos de las diferencias de ángulo valen casi 1, `Gik·sin θik` es pequeño frente a `Bik`, y las tensiones están cerca de 1 p.u. Con ellas, H y L se convierten en **matrices constantes**:

- `B'`, para los ángulos: la matriz de susceptancias construida solo con `1/x` de cada rama, sin resistencias ni capacidades.
- `B''`, para las tensiones: la parte imaginaria de la matriz de admitancias, cambiada de signo, en los nudos PQ.

Y la iteración alterna una corrección de ángulos y una de módulos, cada una con el desajuste dividido por la tensión:

`B'·Δθ = ΔP/V` y `B''·ΔV = ΔQ/V`

Es la versión llamada **XB** (la que pandapower llama `fdxb`); la **BX** cambia qué matriz ignora la resistencia, y las dos convergen parecido en redes de transporte.

```python
def desacoplado_rapido(tol=1e-8, max_iter=50):
    n = len(NUDOS)
    bp = [[0.0] * n for _ in range(n)]
    for _, a, b, z, _bc in RAMAS:
        i, k, y = POS[a], POS[b], 1 / z.imag
        bp[i][i] += y
        bp[k][k] += y
        bp[i][k] -= y
        bp[k][i] -= y
    B1 = [[bp[i][k] for k in ANG] for i in ANG]                 # B'
    B2 = [[-Y[i][k].imag for k in MOD] for i in MOD]            # B''
    V, th = [V_ESP.get(k, 1.0) for k in NUDOS], [0.0] * n
    traza = []
    for it in range(max_iter):
        P, Q = potencias(Y, V, th)
        dP = [P_ESP.get(NUDOS[i], 0.0) - P[i] for i in ANG]
        dQ = [Q_ESP.get(NUDOS[i], 0.0) - Q[i] for i in MOD]
        traza.append(max(abs(x) for x in dP + dQ))
        if traza[-1] < tol:
            return V, th, it, traza
        for j, d in enumerate(resolver(B1, [dP[j] / V[i] for j, i in enumerate(ANG)])):
            th[ANG[j]] += d
        P, Q = potencias(Y, V, th)                               # Q con los ángulos nuevos
        dQ = [Q_ESP.get(NUDOS[i], 0.0) - Q[i] for i in MOD]
        for j, d in enumerate(resolver(B2, [dQ[j] / V[i] for j, i in enumerate(MOD)])):
            V[MOD[j]] += d
    raise RuntimeError("el desacoplado rápido no converge")


V_fd, th_fd, it_fd, traza_fd = desacoplado_rapido()
print(it_fd, round(V_fd[1], 4), round(math.degrees(th_fd[1]), 3))  # => 7 0.9696 -9.677
```

Siete iteraciones en lugar de las cuatro de Newton, y **la misma solución**: el desacoplado rápido cambia el camino, no el destino, porque comprueba la convergencia con las ecuaciones completas. Lo que aproxima es la dirección de cada paso, no las ecuaciones que hay que cumplir. Por eso su convergencia es lineal pero rápida:

```python
print(" ".join(f"{e:.0e}" for e in traza_fd))
```

```text
2e+00 9e-02 1e-02 7e-04 1e-05 1e-06 7e-08 6e-09
```

Cada iteración divide el error por diez o veinte. Y cada iteración es mucho más barata que la de Newton, porque `B'` y `B''` no cambian: se factorizan (LU, capítulo 4) **una sola vez**, y cada iteración solo hace dos sustituciones hacia delante y hacia atrás. Aquí `resolver` refactoriza cada vez por sencillez; un programa real no. Para analizar contingencias es aún mejor: abrir una línea cambia `B'` en un rango pequeño, y hay fórmulas para actualizar la factorización sin rehacerla.

pandapower tiene el mismo algoritmo, heredado de PYPOWER, y cuenta las mismas iteraciones:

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
pp.runpp(net, numba=False, algorithm="fdxb", init="flat")
print(net._ppc["iterations"], round(net.res_bus.vm_pu[1], 4))  # => 7 0.9696
```

## El flujo en continua

El desacoplado rápido sigue resolviendo las ecuaciones completas. El **flujo en continua** (*DC power flow*, aunque no tiene nada de corriente continua: se llama así porque las ecuaciones que quedan se parecen a las de un circuito resistivo) renuncia a eso a cambio de un problema lineal. Sus tres hipótesis:

1. Todas las tensiones valen 1 p.u.
2. Las resistencias son despreciables frente a las reactancias (no hay pérdidas).
3. Las diferencias de ángulo son pequeñas: `sin(θi − θk) ≈ θi − θk`.

Con ellas, la potencia activa que pasa por la rama de `i` a `k` es `Pik = (θi − θk)/xik`, y la inyección de cada nudo es la suma de lo que sale por sus ramas: `P = B'·θ`, con la misma `B'` de antes. Un sistema lineal, sin iteraciones. El nudo de referencia fija `θ = 0` y absorbe el desequilibrio, que ahora es exactamente la suma de las cargas menos la generación, porque no hay pérdidas.

```python
def flujo_dc(ramas, inyeccion, referencia="G1"):
    """Flujos (p.u.) de cada rama con las inyecciones dadas (p.u.); la referencia cuadra el balance."""
    resto = [k for k in NUDOS if k != referencia]
    idx = {k: i for i, k in enumerate(resto)}
    B = [[0.0] * len(resto) for _ in resto]
    for _, a, b, z, _bc in ramas:
        y = 1 / z.imag
        for u, v in ((a, b), (b, a)):
            if u in idx:
                B[idx[u]][idx[u]] += y
                if v in idx:
                    B[idx[u]][idx[v]] -= y
    theta = dict(zip(resto, resolver(B, [inyeccion.get(k, 0.0) for k in resto])))
    theta[referencia] = 0.0
    return {nombre: (theta[a] - theta[b]) / z.imag for nombre, a, b, z, _bc in ramas}


DC = flujo_dc(RAMAS, P_ESP)
print({k: round(v * BASE, 1) for k, v in DC.items()})
```

```text
{'L12': 210.5, 'L13': 89.5, 'L24': 10.5, 'L34': 149.7, 'L35': 89.9, 'L45': 10.1, 'T1': 300.0, 'T3': 150.0}
```

G1 da exactamente 300 MW: los 450 de las cargas menos los 150 de G3, sin pérdidas. La comparación con el flujo en alterna:

| Línea | Alterna (MW, en el origen) | Continua (MW) | Diferencia |
|---|---|---|---|
| L12 | 214,2 | 210,5 | −1,7 % |
| L13 | 93,0 | 89,5 | −3,7 % |
| L24 | 10,4 | 10,5 | +0,9 % |
| L34 | 151,1 | 149,7 | −0,9 % |
| L35 | 90,7 | 89,9 | −1,0 % |
| L45 | 10,1 | 10,1 | +0,3 % |

![Gráfica de barras agrupadas con la potencia activa de cada línea de la red de referencia según el flujo en alterna (azul, medida en el nudo de origen) y en continua (amarillo). L12: 214,2 frente a 210,5 MW; L13: 93,0 frente a 89,5; L24: 10,4 frente a 10,5; L34: 151,1 frente a 149,7; L35: 90,7 frente a 89,9; L45: 10,1 frente a 10,1. Las barras de cada pareja tienen casi la misma altura; la diferencia mayor es la de L13, un 3,7 %.](figures/10-dc-vs-ac.svg "El flujo en continua acierta el reparto de la activa con un error de pocos puntos")

Los errores son de pocos puntos porcentuales y casi todos por defecto: el flujo en continua no tiene pérdidas, así que las líneas que llevan potencia desde G1 llevan un poco menos de la que llevan de verdad. Para decidir si una línea se sobrecarga, el error importa menos que lo que el método **no ve**: la reactiva, las tensiones, y la corriente, que es lo que calienta los conductores. Un flujo de 150 MW a 220 kV es una corriente de 394 A con factor de potencia 1 y tensión nominal; con 60 Mvar y la tensión al 95 %, es de 446 A. El flujo en continua compara megavatios con un límite en megavoltiamperios y se queda corto justo cuando la red está tensa. Lo verás enseguida.

pandapower lo tiene como `rundcpp`, con las mismas hipótesis:

```python
net = red_referencia()
pp.rundcpp(net, numba=False)
mios = [DC[f"L{a[1]}{b[1]}"] * BASE for a, b, _ in LINEAS]
print(max(abs(m - p) for m, p in zip(mios, net.res_line.p_from_mw)) < 1e-6)  # => True
```

## PTDF: por dónde pasa un intercambio

Un problema lineal tiene una propiedad que el flujo en alterna no tiene: la **superposición**. El flujo de cada línea es la suma de las contribuciones de cada inyección. Así que basta con calcular una vez cuánto se mueve el flujo de cada línea por cada megavatio inyectado en cada nudo (y retirado en el de referencia): es el **factor de distribución de transferencia de potencia**, el **PTDF** (*power transfer distribution factor*). Para un intercambio entre dos nudos cualesquiera, de `s` a `t`, el PTDF es la diferencia de las dos columnas.

```python
def ptdf(origen, destino):
    """Fracción de un intercambio de origen a destino que pasa por cada rama."""
    iny = {origen: 1.0}
    iny[destino] = iny.get(destino, 0.0) - 1.0
    return flujo_dc(RAMAS, iny)


G3_N2 = ptdf("G3", "N2")
print({k: round(v, 3) + 0.0 for k, v in G3_N2.items()})
```

```text
{'L12': 0.359, 'L13': -0.359, 'L24': -0.641, 'L34': 0.458, 'L35': 0.183, 'L45': -0.183, 'T1': 0.0, 'T3': 1.0}
```

Si G3 sube 100 MW y la carga de N2 sube otros 100, el 35,9 % de ese intercambio va por el norte (N3 → N1 → N2: el signo de L13 es negativo porque la línea está orientada de N1 a N3) y el 64,1 % por el sur, entrando en N2 por L24. El reparto lo deciden las reactancias de los caminos, como el de una corriente entre resistencias en paralelo: la potencia no va por donde se haya contratado, va por donde la física la lleva. Ese es el fondo de los **flujos en bucle** (*loop flows*) entre países europeos: un intercambio comercial de Francia a Italia carga líneas de Suiza y Alemania, y el cálculo de la capacidad de intercambio que se reparte entre los mercados se hace con matrices de PTDF.

![Unifilar de la red de referencia con los factores de distribución del intercambio de G3 a N2: el 100 % sale por el transformador T3 hacia N3; desde N3, el 35,9 % va por L13 hacia N1 y sigue por L12 hacia N2 (35,9 %); el 45,8 % baja por L34 hacia N4 y el 18,3 % por L35 hacia N5, que lo pasa a N4 por L45 (18,3 %); de N4 a N2, por L24, llega el 64,1 %. Las flechas indican el sentido del flujo adicional en cada línea; N3 y N2 están resaltados en azul.](figures/10-ptdf-transfer.svg "Un intercambio de G3 a N2 se reparte por todos los caminos según sus reactancias")

¿Cuánto se separa del flujo en alterna? Súbelo de verdad: 10 MW más en G3 y en la carga de N2, con pandapower, y divide el cambio de cada flujo por 10:

```python
base = red_referencia()
pp.runpp(base, numba=False)
mas = red_referencia()
mas.gen.at[1, "p_mw"] += 10
mas.load.at[0, "p_mw"] += 10
pp.runpp(mas, numba=False)
cambio = (mas.res_line.p_from_mw - base.res_line.p_from_mw) / 10
print([round(x, 3) for x in cambio])  # => [0.385, -0.364, -0.629, 0.456, 0.182, -0.179]
```

0,385 frente a 0,359 en L12; el resto, a menos de 0,015. El PTDF es una **linealización**: buena para intercambios moderados alrededor de un punto de funcionamiento, y por eso los operadores la recalculan sobre el estado real de la red. pandapower la calcula con `makePTDF`, una matriz con una fila por rama y una columna por nudo, sobre los datos internos del flujo en continua:

```python
from pandapower.pypower.makePTDF import makePTDF

net = red_referencia()
pp.rundcpp(net, numba=False)
H = makePTDF(net._ppc["baseMVA"], net._ppc["bus"], net._ppc["branch"], 5)  # referencia: G1
mio = [ptdf("N2", "G1")[f"L{a[1]}{b[1]}"] for a, b, _ in LINEAS]
print(max(abs(a - b) for a, b in zip(mio, H[:6, 1])) < 1e-9)  # => True
```

## LODF: adónde va el flujo de una línea que se abre

Cuando una línea se abre, su flujo no desaparece: se reparte por las demás. El **factor de distribución por salida de línea**, el **LODF** (*line outage distribution factor*), dice qué fracción del flujo que llevaba la línea `k` antes de abrirse aparece en la línea `l` después.

El truco para calcularlo sin rehacer el flujo es simular la apertura con inyecciones. Abrir la línea `k`, de `a` a `b`, equivale a dejarla puesta e inyectar en sus extremos un intercambio `ΔP` de `a` a `b` tal que la propia línea lo absorba entero y no pase nada por ella hacia el resto de la red. Si la línea llevaba `Pk`, el intercambio necesario cumple `ΔP − PTDFk(a→b)·ΔP = Pk`, es decir, `ΔP = Pk/(1 − PTDFk(a→b))`. Y ese intercambio cambia el flujo de cualquier otra línea en `PTDFl(a→b)·ΔP`. De ahí:

`LODFl,k = PTDFl(a→b) / (1 − PTDFk(a→b))`

```python
def lodf(k):
    _, a, b, _, _ = next(r for r in RAMAS if r[0] == k)
    t = ptdf(a, b)
    return {l: (-1.0 if l == k else t[l] / (1 - t[k])) for l in t}


L12_FUERA = lodf("L12")
print({k: round(v, 3) for k, v in L12_FUERA.items() if k.startswith("L")})
despues = {l: DC[l] + L12_FUERA[l] * DC["L12"] for l in DC}
sin_l12 = flujo_dc([r for r in RAMAS if r[0] != "L12"], P_ESP)
print(max(abs(despues[l] - sin_l12[l]) for l in sin_l12) < 1e-12)  # => True
```

```text
{'L12': -1.0, 'L13': 1.0, 'L24': -1.0, 'L34': 0.714, 'L35': 0.286, 'L45': -0.286}
```

Con L12 abierta, todo su flujo pasa a L13 (factor 1: es el único otro camino que sale de N1) y llega a N2 por L24 en sentido contrario al de antes (−1); por el camino, el 71,4 % va por L34 y el 28,6 % rodea por N5. La comprobación rehace el flujo en continua sin la línea y da lo mismo, hasta el redondeo: dentro del flujo en continua, el LODF es exacto.

La fórmula se rompe en un caso: si `PTDFk(a→b)` vale 1, el denominador es cero. Eso pasa cuando todo intercambio entre los extremos de la rama tiene que pasar por ella, es decir, cuando la rama es el **único** camino: abrirla parte la red en dos. La sección de avería vuelve a esto.

## Análisis N-1

El criterio N-1 pide que, tras el fallo de cualquier elemento, la red siga dentro de sus límites sin perder consumo. En la Unión Europea lo define el Reglamento (UE) 2017/1485, por el que se establece una directriz sobre la gestión de la red de transporte de electricidad: tras una contingencia de su lista, los elementos que siguen en servicio tienen que poder asumir la nueva situación sin violar los límites de seguridad operativa. Cada operador lo concreta en sus procedimientos de operación (en España, los de Red Eléctrica): qué contingencias se estudian, qué sobrecargas temporales se admiten y qué márgenes de tensión. Aquí uso el criterio más simple: ninguna línea por encima del 100 % de su límite tras abrir cualquier otra.

Con los LODF, el análisis N-1 en continua de toda la red son unas multiplicaciones:

```python
def n1_continua(flujos):
    peor = {}
    for k in [n for n in flujos if n.startswith("L")]:
        f = lodf(k)
        carga = {l: abs(flujos[l] + f[l] * flujos[k]) * BASE / S_MAX * 100
                 for l in flujos if l.startswith("L") and l != k}
        linea = max(carga, key=carga.get)
        peor[k] = (linea, round(carga[linea], 1))
    return peor


print(n1_continua(DC))
```

```text
{'L12': ('L13', 78.7), 'L13': ('L12', 78.7), 'L24': ('L12', 52.5), 'L34': ('L12', 68.8), 'L35': ('L12', 59.3), 'L45': ('L12', 54.8)}
```

Ninguna contingencia pasa del 79 %: según el flujo en continua, la red de referencia cumple el N-1 con holgura. Ahora hazlo en alterna, con pandapower, abriendo cada línea y resolviendo el flujo completo:

```python
def n1_alterna(net):
    resultado = {}
    for i in net.line.index:
        n = red_referencia()
        n.load["p_mw"], n.load["q_mvar"] = net.load["p_mw"], net.load["q_mvar"]
        n.line.at[i, "in_service"] = False
        pp.runpp(n, numba=False)
        carga = n.res_line.loading_percent.drop(i)
        resultado[n.line.name[i]] = (n.line.name[carga.idxmax()], round(float(carga.max()), 1),
                                     round(float(n.res_bus.vm_pu[:5].min()), 3))
    return resultado


print(n1_alterna(red_referencia()))
```

```text
{'L12': ('L34', 100.3, 0.797), 'L13': ('L12', 84.3, 0.958), 'L24': ('L12', 58.8, 0.961), 'L34': ('L12', 78.3, 0.925), 'L35': ('L34', 66.0, 0.94), 'L45': ('L12', 59.3, 0.968)}
```

El tercer número es la tensión mínima de los nudos de 220 kV tras la contingencia.

| Línea abierta | Peor línea (continua) | Carga en continua | Peor línea (alterna) | Carga en alterna | Tensión mínima (alterna) |
|---|---|---|---|---|---|
| L12 | L13 | 78,7 % | L34 | 100,3 % | 0,797 p.u. (N2) |
| L13 | L12 | 78,7 % | L12 | 84,3 % | 0,958 |
| L24 | L12 | 52,5 % | L12 | 58,8 % | 0,961 |
| L34 | L12 | 68,8 % | L12 | 78,3 % | 0,925 |
| L35 | L12 | 59,3 % | L34 | 66,0 % | 0,940 |
| L45 | L12 | 54,8 % | L12 | 59,3 % | 0,968 |

![Gráfica de barras agrupadas con la carga de la línea más cargada tras abrir cada una de las seis líneas, según el flujo en continua (amarillo) y en alterna (azul), con una línea discontinua en el 100 %. Abriendo L12: 78,7 % en continua frente a 100,3 % en alterna, la única barra que cruza el 100 %. Abriendo L13: 78,7 frente a 84,3. L24: 52,5 frente a 58,8. L34: 68,8 frente a 78,3. L35: 59,3 frente a 66,0. L45: 54,8 frente a 59,3. En todos los casos la alterna da más carga que la continua.](figures/10-n1-screening.svg "El flujo en continua subestima siempre la carga, y más cuanto peor es la contingencia")

El flujo en alterna da **siempre más carga** que el de continua, y la diferencia crece con la gravedad de la contingencia. Con L12 abierta, toda la potencia de N2 (200 MW y 80 Mvar) tiene que llegar por L24, que viene de N4, que se alimenta sobre todo por L34. La reactiva viaja con la activa por un camino largo, la tensión de N2 cae a 0,80 p.u., y con tensiones bajas la misma potencia necesita más corriente. L34 pasa del 100 % de su intensidad máxima, y una tensión de 0,80 p.u. es inaceptable en cualquier procedimiento de operación. Y aún es optimista: este cálculo no limita la reactiva de los generadores, y G3 da 238 Mvar para sostener su tensión. Con su límite de 131,7 Mvar (capítulo 9), la contingencia no tiene solución y la red colapsa; el capítulo 23 mide ese margen negativo. El flujo en continua, que no ve ni la reactiva ni las tensiones, dice que todo va bien.

Por eso el análisis de contingencias real se hace en dos pasos. Un **cribado** rápido, lineal, sobre todas las contingencias posibles (miles), que ordena cuáles podrían ser graves; y un flujo en **alterna** completo sobre las que pasan el cribado y un margen de seguridad generoso. El software de operación de un centro de control (el EMS, alimentado por el SCADA y por la estimación de estado) repite ese ciclo cada pocos minutos. El error de esta red es el peor posible para un cribado: la contingencia que más falla en alterna es la que el cribado da por buena. Un margen del 20 % (estudiar en alterna todo lo que pase del 80 % en continua) la habría dejado fuera por poco; los cribados reales añaden índices de tensión para no depender solo de la carga en megavatios.

## Con el ordenador

¿Cuánta carga admite N2 cumpliendo el N-1? Responde con los tres criterios: térmico en continua, térmico en alterna y, además, tensión mínima de 0,90 p.u. tras cualquier contingencia (un umbral que fijo para el experimento, no una cifra de un procedimiento). Sube C2 de 10 en 10 MW, con su factor de potencia (`Q = 0,4·P`) y el resto de cargas fijas:

```python
def n1_con_c2(p2):
    flujos = flujo_dc(RAMAS, {**P_ESP, "N2": -p2 / BASE})
    continua = max(c for _, c in n1_continua(flujos).values())
    net = red_referencia()
    net.load.at[0, "p_mw"], net.load.at[0, "q_mvar"] = p2, 0.4 * p2
    res = n1_alterna(net).values()
    return continua, max(c for _, c, _ in res), min(v for _, _, v in res)


for p2 in (110, 120, 190, 200):
    print(p2, n1_con_c2(p2))
```

```text
110 (61.9, 70.4, 0.907)
120 (63.7, 73.2, 0.898)
190 (76.9, 96.3, 0.813)
200 (78.7, 100.3, 0.797)
```

En continua, C2 puede subir hasta unos 280 MW: con L12 abierta, toda la potencia de G1 sale por L13, y L13 llega a sus 381 MVA cuando G1 da 381 MW. En alterna, el límite térmico está en unos 199 MW: los 200 MW actuales ya lo pasan por poco. Y con la tensión, el límite cae a unos 118 MW: la red de referencia, tal como está, **no cumple** ese criterio de tensión con la carga que tiene. El capítulo 11 lo arregla con reactiva en N2; el ejercicio 3 de este capítulo mide cuánto ayuda una línea nueva.

## Avería

Un script de análisis N-1 que alguien ha montado sobre `makeLODF` de pandapower empieza a dar resultados absurdos en cuanto añades los transformadores a la lista de contingencias: la columna de T3 sale llena de `nan` y una casilla de T1 vale `inf`. El script ordena las contingencias por la carga máxima, `nan` se cuela en la ordenación de cualquier manera y el informe dice que la contingencia más grave es la de un transformador con una carga de «inf %».

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El denominador del LODF es `1 − PTDFk(a→b)`, y para los dos transformadores vale cero. T3 es el **único** camino entre G3 y el resto de la red: cualquier intercambio de N3 a G3 tiene que pasar entero por él (`ptdf("N3", "G3")["T3"]` da exactamente 1). Abrir una rama así no redistribuye su flujo: **parte la red en dos islas**, y en el modelo en continua la isla de G3 se queda sin nudo de referencia. La fórmula divide por cero porque la pregunta no tiene respuesta en ese modelo: `numpy` devuelve `nan` (0/0) o `inf` (algo/0) en vez de dar un error.

La salida de T3 es una contingencia real, pero de otro tipo: es la **pérdida de un generador**. Se estudia quitando los 150 MW de G3 y repartiéndolos entre los generadores que quedan según su regulación primaria (capítulo 22); aquí, G1 como referencia los cubriría todos. Un análisis N-1 correcto separa las contingencias de ramas que mallan (LODF) de las de ramas radiales (pérdida de generación o de carga, o isla), y comprueba siempre `nan` e `inf` antes de ordenar: en Python, `max` y `sorted` con `nan` dan resultados que dependen del orden de los datos.
</details>

## Resumen

- En redes de transporte, la potencia activa depende sobre todo de los ángulos y la reactiva de los módulos: los bloques ∂P/∂θ y ∂Q/∂V del jacobiano son cinco a diez veces mayores que los cruzados.
- El **desacoplado rápido** resuelve ángulos y módulos por separado con dos matrices constantes, `B'` y `B''`, que se factorizan una sola vez. Converge linealmente (7 iteraciones en la red de referencia, las mismas que el `fdxb` de pandapower) y a la **misma** solución que Newton.
- El **flujo en continua** supone tensiones de 1 p.u., sin pérdidas y ángulos pequeños: `P = B'·θ`, un sistema lineal. Acierta la activa con errores de pocos puntos, pero no ve la reactiva, las tensiones ni la corriente.
- El **PTDF** es la fracción de un intercambio que pasa por cada línea; el **LODF**, la fracción del flujo de una línea abierta que pasa a cada otra: `LODF = PTDF(a→b)/(1 − PTDFk(a→b))`. Las ramas radiales dan denominador cero: su salida es una isla, no una redistribución.
- El **análisis N-1** comprueba la red tras el fallo de cada elemento. El cribado lineal es rápido pero optimista: en la red de referencia, la salida de L12 da un 78,7 % en continua y un 100,3 % con N2 a 0,80 p.u. en alterna (sin límites de reactiva; con el de G3, ni siquiera hay solución). Las contingencias críticas se confirman siempre en alterna.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. El flujo en continua de la red de referencia dice que G1 genera 300 MW; el de alterna, 307,8 MW. ¿De dónde salen los 7,8 MW? ¿Se podría corregir el flujo en continua para tenerlos en cuenta?</summary>

Son las pérdidas por efecto Joule en las resistencias de las líneas y los transformadores, que el flujo en continua elimina con su segunda hipótesis. Como todo el desequilibrio va al nudo de referencia, G1 genera solo lo que consumen las cargas menos lo que da G3: 300 MW.

Se puede corregir en dos pasos: con los flujos en continua, estimar las pérdidas de cada rama como `r·P²` (en p.u., con la tensión a 1 p.u.), repartir cada una como una carga ficticia mitad en cada extremo, y volver a resolver. En la red de referencia:

```python
perdidas = {}
for nombre, a, b, z, _ in RAMAS:
    pl = z.real * DC[nombre] ** 2
    perdidas[a] = perdidas.get(a, 0.0) - pl / 2
    perdidas[b] = perdidas.get(b, 0.0) - pl / 2
corregida = {k: P_ESP.get(k, 0.0) + perdidas.get(k, 0.0) for k in NUDOS}
print(round(-sum(corregida[k] for k in NUDOS if k != "G1") * BASE, 1))  # => 306.5
```

La estimación da 306,5 MW para G1, a 1,3 MW del valor real: le falta la parte de las pérdidas que provoca la corriente reactiva, que el flujo en continua no conoce. Es lo que hacen los flujos en continua «con pérdidas» que usan los mercados y los estudios de planificación.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula el PTDF de un intercambio de G3 a N5 y súmale el de G3 a N2. ¿Coincide con algún otro? ¿Por qué el PTDF de L12 para un intercambio de N1 a G1 es cero?</summary>

```python
a, b, c = ptdf("G3", "N5"), ptdf("G3", "N2"), ptdf("N5", "N2")
print(all(abs(a[l] + c[l] - b[l]) < 1e-12 for l in a))  # => True
print(round(ptdf("N1", "G1")["L12"], 12) + 0.0)  # => 0.0
```

Por superposición, ir de G3 a N2 es lo mismo que ir de G3 a N5 y luego de N5 a N2: `PTDF(G3→N2) = PTDF(G3→N5) + PTDF(N5→N2)`. Es una propiedad de cualquier modelo lineal, y la razón de que baste con una columna por nudo (frente al de referencia) para conocer todos los intercambios.

Un intercambio de N1 a G1 solo pasa por T1: N1 y G1 están unidos por un único camino y el resto de la red no participa, porque no hay ningún bucle que incluya L12 y una diferencia de potencia entre N1 y G1. Es el mismo motivo por el que el LODF de T1 no existe: T1 es una rama radial.
</details>

<details class="ej" markdown="1">
<summary>3. El problema de la red de referencia es que N2 depende de L12 y L24. Una solución de planificación es una línea nueva de N2 a N3, de 70 km, igual que las demás. Repite el análisis N-1 en alterna con ella. ¿Arregla el problema? Relaciónalo con las colas de acceso de las renovables.</summary>

Con pandapower, añadiendo la línea a una copia de la red y abriendo cada una de las siete:

```python
def con_l23():
    net = red_referencia()
    pp.create_line_from_parameters(net, 1, 2, 70, r_ohm_per_km=0.06, x_ohm_per_km=0.40,
                                   c_nf_per_km=9.0, max_i_ka=1.0, name="L23")
    return net


peor_carga, peor_tension = 0.0, 2.0
for i in con_l23().line.index:
    net = con_l23()
    net.line.at[i, "in_service"] = False
    pp.runpp(net, numba=False)
    peor_carga = max(peor_carga, net.res_line.loading_percent.max())
    peor_tension = min(peor_tension, net.res_bus.vm_pu[:5].min())
print(round(peor_carga, 1), round(peor_tension, 3))  # => 84.6 0.907
```

La peor contingencia sigue siendo la salida de L12, pero ahora N2 recibe por dos caminos: L13 queda al 84,6 % y N2 a 0,907 p.u. (antes, 100,3 % y 0,797). Cumple los dos criterios del experimento, el de tensión por poco: la línea resuelve la sobrecarga, y la tensión pide además reactiva cerca de N2 (capítulo 11). Así se planifica una red de transporte: se buscan las contingencias que fallan y se prueban refuerzos, solos y combinados.

La relación con las colas de acceso: cuando un promotor pide conectar una planta, el operador estudia si la red la soporta **en N-1**, con su producción sumada al resto. Una red que ya va justa, como la de N2, no admite más generación o consumo en ese nudo sin un refuerzo, y el refuerzo tarda años. Los PTDF dicen enseguida qué líneas cargaría cada solicitud, y por eso las solicitudes de una zona compiten por la misma capacidad, aunque estén en nudos distintos.
</details>
