# Control de tensión y de potencia reactiva

En la red de referencia, el nudo N2 está a 0,970 p.u. con su carga normal. Es un valor aceptable, pero sin margen: el capítulo 10 vio que, si se abre la línea L12, N2 cae a 0,80 p.u. (y eso sin límites de reactiva en los generadores: con el de G3, la red colapsa), y el capítulo 9, que con un 40 % más de carga baja a 0,90 aunque todo esté en servicio. La frecuencia es la misma en toda la red y se controla con el equilibrio de potencia activa (capítulo 22); la tensión, en cambio, es distinta en cada nudo y depende sobre todo de la potencia **reactiva** que llega a él. Controlar las tensiones es, en la práctica, decidir dónde se produce y dónde se consume reactiva.

Este capítulo recorre las herramientas para hacerlo: la consigna de tensión de los generadores, las baterías de condensadores y las reactancias en derivación, los transformadores con tomas en carga y los compensadores electrónicos, el SVC y el STATCOM. Vas a dimensionar el condensador que lleva N2 a 1,00 p.u., programar el regulador de un cambiador de tomas sobre el alimentador de media tensión de referencia, comparar un SVC con un STATCOM tras la contingencia de L12, y dibujar las curvas **PV** y **QV** de N2, la introducción a la estabilidad de tensión que el capítulo 23 estudia a fondo. Necesitas el flujo de cargas de los capítulos 8 y 9 y la relación entre reactiva y caída de tensión del capítulo 2.

## Un flujo de cargas para experimentar

Los experimentos del capítulo cambian cosas en la red: añaden condensadores, convierten un nudo de carga en uno de tensión controlada, abren líneas. Para no arrastrar el jacobiano analítico del capítulo 9, aquí uso un Newton-Raphson genérico que calcula el jacobiano por diferencias finitas: más lento y con algo menos de precisión en cada paso, pero sirve para cualquier sistema de ecuaciones, y en una red de siete nudos el tiempo no importa. `ybus` admite susceptancias en derivación (positivas las capacitivas, en p.u. a 1 p.u. de tensión) y ramas fuera de servicio:

```python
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


def ybus(derivaciones=None, fuera=()):
    """Matriz de admitancias; `derivaciones`: susceptancia (p.u.) por nudo, + capacitiva."""
    zb = 220**2 / BASE
    Y = [[0j] * len(NUDOS) for _ in NUDOS]
    ramas = [(f"L{a[1]}{b[1]}", a, b, complex(0.06, 0.40) * km / zb,
              2 * math.pi * 50 * 9.0e-9 * km * zb) for a, b, km in LINEAS]
    for a, b, s in TRAFOS:
        zk, rk = 0.12 * BASE / s, 0.003 * BASE / s
        ramas.append((f"T{a[1]}", a, b, complex(rk, math.sqrt(zk**2 - rk**2)), 0.0))
    for nombre, a, b, z, bc in ramas:
        if nombre in fuera:
            continue
        i, k = POS[a], POS[b]
        Y[i][i] += 1 / z + 0.5j * bc
        Y[k][k] += 1 / z + 0.5j * bc
        Y[i][k] -= 1 / z
        Y[k][i] -= 1 / z
    for nudo, b in (derivaciones or {}).items():
        Y[POS[nudo]][POS[nudo]] += 1j * b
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
            for k in range(c, n + 1):
                M[r][k] -= f * M[c][k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (M[r][n] - sum(M[r][k] * x[k] for k in range(r + 1, n))) / M[r][r]
    return x


def newton(f, x, tol=1e-9, max_iter=30, h=1e-7):
    """Newton-Raphson genérico, con el jacobiano por diferencias finitas."""
    for _ in range(max_iter):
        fx = f(x)
        if max(abs(v) for v in fx) < tol:
            return x
        columnas = [[(a - b) / h for a, b in zip(f(x[:j] + [x[j] + h] + x[j + 1:]), fx)]
                    for j in range(len(x))]
        J = [list(fila) for fila in zip(*columnas)]
        x = [a + d for a, d in zip(x, resolver(J, [-v for v in fx]))]
    raise RuntimeError("no converge")


def flujo(Y, p=P_ESP, q=Q_ESP, tipo=TIPO, v_esp=V_ESP):
    """Flujo de cargas: devuelve módulos, ángulos y potencias inyectadas de cada nudo."""
    ang = [POS[k] for k in NUDOS if tipo.get(k) != "slack"]
    mod = [POS[k] for k in NUDOS if k not in tipo]

    def estado(x):
        V, th = [v_esp.get(k, 1.0) for k in NUDOS], [0.0] * len(NUDOS)
        for j, i in enumerate(ang):
            th[i] = x[j]
        for j, i in enumerate(mod):
            V[i] = x[len(ang) + j]
        return V, th

    def desajuste(x):
        P, Q = potencias(Y, *estado(x))
        return ([p.get(NUDOS[i], 0.0) - P[i] for i in ang]
                + [q.get(NUDOS[i], 0.0) - Q[i] for i in mod])

    V, th = estado(newton(desajuste, [0.0] * len(ang) + [1.0] * len(mod)))
    return V, th, *potencias(Y, V, th)


V, th, P, Q = flujo(ybus())
print([round(v, 4) for v in V])  # => [1.0225, 0.9696, 1.0011, 0.9736, 0.9728, 1.05, 1.04]
```

## La tensión es un asunto local

Inyecta 10 Mvar en N2 y mira qué pasa con las tensiones de todos los nudos; luego, lo mismo en N5:

```python
def efecto(nudo, mvar):
    q = dict(Q_ESP)
    q[nudo] = q.get(nudo, 0.0) + mvar / BASE
    V1 = flujo(ybus(), q=q)[0]
    return [round((a - b) * 100, 2) for a, b in zip(V1, V)]        # en % de la tensión base


print(efecto("N2", 10))  # => [0.17, 0.5, 0.21, 0.32, 0.29, 0.0, 0.0]
print(efecto("N5", 10))  # => [0.13, 0.29, 0.28, 0.4, 0.55, 0.0, 0.0]
```

Los 10 Mvar suben N2 un 0,50 %, sus vecinos N4 y N5 algo más de la mitad, y N1, que está pegado a un generador que sostiene su tensión, un tercio. G1 y G3 no se mueven: sus reguladores absorben el cambio dando menos reactiva. Cuanto más lejos y cuanto más «fuerte» (más cerca de un generador) sea un nudo, menos le afecta la reactiva inyectada en otro sitio. Es lo contrario que la potencia activa, que cambia la frecuencia de toda la red interconectada a la vez.

De ahí sale la regla de oro del control de tensión: **la reactiva se produce cerca de donde se consume**. Transportarla es caro por partida doble: cada megavar que viaja por una línea provoca una caída de tensión `≈ X·Q/V` (capítulo 2) y unas pérdidas `R·(P² + Q²)/V²` que paga la potencia activa.

## Los generadores: subir la consigna

La palanca más directa es la consigna del regulador de tensión de los generadores (capítulo 17 de *Máquinas eléctricas y accionamientos*). Sube la de G3, el más cercano a N2:

```python
for consigna in (1.04, 1.06, 1.08):
    V1, th1, P1, Q1 = flujo(ybus(), v_esp={**V_ESP, "G3": consigna})
    print(consigna, round(V1[1], 4), round(Q1[6] * BASE, 1), round(Q1[5] * BASE, 1))
```

```text
1.04 0.9696 85.6 122.9
1.06 0.9781 103.9 102.5
1.08 0.9865 122.9 82.2
```

Cuatro puntos más en G3 dan menos de dos en N2: G3 da 37 Mvar más, G1 da 41 menos, y lo que ganan los nudos de carga se queda en el camino. Además, la consigna tiene un techo: las tensiones de la central (20 kV) y de la subestación (N3, a 1,03 p.u. con la consigna de 1,08) tienen sus propios márgenes, y los equipos de la central también. Los generadores fijan el nivel general de tensión de la red; para un nudo concreto y alejado hace falta reactiva en ese nudo.

## Condensadores y reactancias en derivación

Una batería de condensadores conectada en derivación en una subestación inyecta reactiva justo donde hace falta. Su potencia nominal se da a la tensión nominal; a otra tensión, como es una susceptancia fija, da `Q = B·V²`. ¿Qué batería lleva N2 a 1,00 p.u.? La relación no es lineal, así que la busco por bisección:

```python
bajo, alto = 0.0, 2.0
for _ in range(40):
    b = (bajo + alto) / 2
    if flujo(ybus({"N2": b}))[0][1] < 1.0:
        bajo = b
    else:
        alto = b
V1, th1, P1, Q1 = flujo(ybus({"N2": b}))
print(round(b * BASE, 1), round(V1[1], 4))  # => 63.0 1.0
print(round(sum(P) * BASE, 2), round(sum(P1) * BASE, 2))  # => 7.78 6.99
print(round(Q[5] * BASE, 1), round(Q1[5] * BASE, 1))  # => 122.9 77.2
```

Una batería de 63 Mvar nominales (que, a 1,00 p.u., da justo 63) sube N2 de 0,970 a 1,000 p.u. y tiene un efecto secundario muy deseable: las pérdidas bajan de 7,78 a 6,99 MW, un 10 %, porque la reactiva de C2 ya no viaja desde G1, que pasa de 122,9 a 77,2 Mvar. (El capítulo 2 puso 80 Mvar, toda la reactiva de C2, y N2 pasaba de 1,00 p.u.: 1,009. Aquí la batería se dimensiona para llegar justo a 1,00, y bastan 63.) Si la energía cuesta 60 €/MWh, 0,79 MW durante 8760 horas son unos 415.000 € al año: ese cálculo, con el precio del año, es lo que justifica muchas baterías en las redes reales.

El mismo número con pandapower, que modela el condensador con `create_shunt`. Cuidado con el signo: en pandapower, `q_mvar` es la reactiva **consumida** a la tensión nominal, así que un condensador lleva el signo negativo (el convenio de consumidor de las cargas: `q_mvar` positivo es una reactancia).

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
pp.create_shunt(net, 1, q_mvar=-63.0, p_mw=0.0)                    # 63 Mvar capacitivos en N2
pp.runpp(net, numba=False)
print(round(net.res_bus.vm_pu[1], 4), round(net.res_shunt.q_mvar[0], 2))  # => 1.0 -63.0
print(round(net.res_line.pl_mw.sum() + net.res_trafo.pl_mw.sum(), 2))  # => 6.99
```

El problema contrario aparece de madrugada. Con poca carga, las líneas de alta tensión generan más reactiva por su capacidad de la que consumen por su inductancia (por debajo de su potencia natural, capítulo 6) y las tensiones suben. En la red de referencia sin ninguna carga y con G3 parado, aunque los generadores sigan con sus consignas:

```python
V0, _, _, Q0 = flujo(ybus(), p={"G3": 0.0}, q={})
print([round(v, 3) for v in V0[:5]], round(Q0[5] * BASE, 1), round(Q0[6] * BASE, 1))  # => [1.054, 1.058, 1.054, 1.058, 1.058] -18.6 -31.2
V0, _, _, Q0 = flujo(ybus({"N5": -0.3}), p={"G3": 0.0}, q={})
print(max(round(v, 3) for v in V0[:5]))  # => 1.051
```

Todos los nudos de 220 kV pasan de la consigna de G1 y los dos generadores **absorben** reactiva (18,6 y 31,2 Mvar) para contenerlo. Una **reactancia en derivación** de 30 Mvar en N5 (susceptancia negativa) deja la tensión máxima en 1,051 p.u. En redes con muchos cables subterráneos o líneas largas de 400 kV, las reactancias son tan importantes como los condensadores, y en muchas redes de transporte, también en la española, el problema de las horas valle son las **sobretensiones**: los operadores conectan reactancias, desconectan líneas poco cargadas y piden a los generadores que absorban reactiva.

Un condensador o una reactancia son baratos y robustos, pero tienen dos defectos. Son escalonados: se conectan y desconectan por escalones con un interruptor, y cada maniobra es un pequeño transitorio. Y su aportación cae con el cuadrado de la tensión, justo cuando más falta hace. Las dos cosas las arreglan los compensadores electrónicos, más adelante.

## Tomas en carga

Un transformador con **cambiador de tomas en carga** (OLTC, *on-load tap changer*) cambia el número de espiras de un devanado sin cortar la corriente, en escalones típicos del 1 al 1,5 %. No produce reactiva: cambia la relación de transformación, y con ella reparte de otra manera la tensión entre los dos lados. El capítulo 7 explica cómo entra en la matriz de admitancias como una relación no nominal. Donde más se nota es en distribución: el transformador de una subestación de 132/20 kV mantiene la barra de media tensión dentro de una banda aunque la tensión de la red de alta suba y baje durante el día.

El alimentador de media tensión de referencia lo tiene: tomas en el lado de alta, ±10 escalones del 1 %. Con pandapower:

```python
def alimentador(v_red=1.0, toma=0):
    net = pp.create_empty_network(sn_mva=100, f_hz=50)
    at = pp.create_bus(net, 132, name="AT")
    b = [pp.create_bus(net, 20, name=f"B{i}") for i in range(7)]
    pp.create_ext_grid(net, at, vm_pu=v_red, s_sc_max_mva=3000, s_sc_min_mva=2000,
                       rx_max=0.1, rx_min=0.1)
    pp.create_transformer_from_parameters(
        net, at, b[0], sn_mva=40, vn_hv_kv=132, vn_lv_kv=20, vk_percent=12, vkr_percent=0.4,
        pfe_kw=20, i0_percent=0.1, shift_degree=330, tap_side="hv", tap_neutral=0,
        tap_min=-10, tap_max=10, tap_step_percent=1, tap_pos=toma, tap_changer_type="Ratio")
    for i in range(6):
        pp.create_line_from_parameters(net, b[i], b[i + 1], 2, r_ohm_per_km=0.35,
                                       x_ohm_per_km=0.38, c_nf_per_km=10, max_i_ka=0.3)
    for i in range(1, 7):
        pp.create_load(net, b[i], p_mw=0.4, q_mvar=0.13)
    return net


for toma in (0, -2, 2):
    net = alimentador(toma=toma)
    pp.runpp(net, numba=False)
    print(toma, round(net.res_bus.vm_pu[1], 4), round(net.res_bus.vm_pu[7], 4))
```

```text
0 0.9973 0.977
-2 1.0177 0.9979
2 0.9776 0.9569
```

Fíjate en `tap_changer_type="Ratio"`: sin él, pandapower 3 ignora la posición de la toma sin avisar (el capítulo 7 lo cuenta). Con la toma en 0, la barra B0 queda a 0,997 y el final del alimentador, B6, a 0,977: los valores de referencia del libro. El signo pide atención: las tomas están en el lado de **alta**, así que una posición **negativa** quita espiras al primario, sube la relación de salida y **sube** la tensión de media. Dos escalones abajo suben todo el alimentador un 2 %.

El regulador que mueve las tomas (el relé de regulación de tensión, función 90 en la numeración ANSI) es un controlador discreto con dos ingredientes que lo hacen estable:

- Una **banda muerta**: no actúa mientras la tensión esté dentro de `consigna ± banda`. La banda tiene que ser mayor que medio escalón; si no, un escalón saca la tensión por el otro lado de la banda y el regulador oscila sin fin entre dos tomas.
- Un **retardo**: la tensión tiene que estar fuera de la banda durante un tiempo seguido antes de actuar. Así no reacciona a huecos breves ni al arranque de un motor, y si hay varios reguladores en cascada (en transporte, en distribución y en baja), se les dan retardos distintos para que no se peleen.

```python
def regular(v, toma, contador, consigna=1.0, banda=0.0075, retardo=2):
    """Un paso del regulador de tomas: devuelve la toma y el contador nuevos."""
    if abs(v - consigna) <= banda:
        return toma, 0
    contador += 1
    if contador < retardo:
        return toma, contador
    paso = -1 if v < consigna else 1                    # toma negativa = más tensión
    return max(-10, min(10, toma + paso)), 0


red = [1.0] * 2 + [0.965] * 10 + [1.02] * 12               # tensión de la red de 132 kV
toma, contador, tomas, barra = 0, 0, [], []
for v_red in red:
    net = alimentador(v_red, toma)
    pp.runpp(net, numba=False)
    v = net.res_bus.vm_pu[1]
    barra.append(round(float(v), 3))
    tomas.append(toma)
    toma, contador = regular(v, toma, contador)
print(tomas)  # => [0, 0, 0, 0, -1, -1, -2, -2, -3, -3, -4, -4, -4, -4, -3, -3, -2, -2, -1, -1, 0, 0, 1, 1]
print(barra[2:13])  # => [0.962, 0.962, 0.972, 0.972, 0.982, 0.982, 0.992, 0.992, 1.003, 1.003, 1.06]
```

La red de alta cae de golpe de 1,00 a 0,965 p.u., se queda ahí diez pasos y luego sube a 1,02. La barra de media cae a 0,962; el regulador espera dos pasos fuera de banda, baja una toma, vuelve a esperar, y así hasta la toma −4, que deja la barra en 1,003, dentro de la banda (0,9925 a 1,0075). Cuando la red sube a 1,02, la barra salta a 1,06 y el regulador deshace el camino al mismo ritmo, hasta la toma +1 y 1,007 p.u. Mientras tanto, durante unos cuantos pasos, los clientes han tenido tensiones fuera de banda: el regulador de tomas es lento por diseño. Cambia la banda a 0,002 (menos de medio escalón) y el retardo a 1 y verás el regulador saltar de una toma a otra sin parar: es el ejercicio 2.

Las tomas tienen una contrapartida que el capítulo 23 estudia: al subir la tensión de la carga, la carga consume más (si es de impedancia o de corriente constante, capítulo 7), y la red de alta tiene que llevar más potencia con menos tensión. En una red al límite, los cambiadores de tomas que «arreglan» la media tensión hunden la de alta. Varios colapsos de tensión históricos se desarrollaron así, en minutos, al ritmo de los retardos de los reguladores.

## SVC y STATCOM

Un condensador conmutado da un escalón; un compensador electrónico da cualquier valor, continuo y en milisegundos. Hay dos familias:

- El **SVC** (*static var compensator*) es una reactancia controlada por tiristores en paralelo con condensadores (fijos o conmutados por tiristores). Variando el ángulo de disparo de los tiristores (el instante de cada semiciclo en el que se les da la orden de conducir) cambia la susceptancia equivalente. Visto desde la red es una **susceptancia variable** entre un mínimo inductivo y un máximo capacitivo. En su límite capacitivo, es un condensador: `Q = Bmáx·V²`.
- El **STATCOM** (*static synchronous compensator*) es un inversor con transistores (como el del capítulo 21 de *Máquinas*) conectado a la red a través de una reactancia, con un condensador en el lado de continua y sin fuente de energía. Genera una tensión alterna en fase con la de la red; si es mayor que la de la red, inyecta reactiva, y si es menor, la absorbe. Visto desde la red es una **fuente de corriente reactiva**, y en su límite da su corriente máxima: `Q = Imáx·V`.

![Gráfica de la reactiva que puede dar un compensador de 100 Mvar frente a la tensión de su nudo, de 0 a 1,1 p.u. El SVC en su límite capacitivo da Q = 100·V² Mvar: una parábola que da 100 Mvar a 1 p.u., 64 a 0,8 y 25 a 0,5. El STATCOM en su límite de corriente da Q = 100·V Mvar: una recta que da 100 Mvar a 1 p.u., 80 a 0,8 y 50 a 0,5. Las dos curvas coinciden a 1 p.u. y se separan a medida que la tensión baja; una línea discontinua marca 0,8 p.u.](figures/11-svc-statcom.svg "Con tensión baja, el STATCOM sostiene más reactiva que el SVC del mismo tamaño")

La diferencia se nota justo en las emergencias. Repite la contingencia del capítulo 10 (L12 abierta, N2 a 0,80 p.u.) con tres compensadores en N2, con el mismo `flujo` sin límites de reactiva en G3: el condensador de 63 Mvar de antes, un SVC de 100 Mvar y un STATCOM de 100 Mvar, los dos en su límite:

```python
Y_sin_l12 = ybus(fuera=("L12",))
print(round(flujo(Y_sin_l12)[0][1], 3))  # => 0.797
for nombre, b in (("condensador 63 Mvar", 0.63), ("SVC 100 Mvar", 1.0)):
    v2 = flujo(ybus({"N2": b}, fuera=("L12",)))[0][1]
    print(nombre, round(v2, 3), round(b * v2**2 * BASE, 1))

v2 = 1.0                                                  # STATCOM: Q = Imáx·V, con Imáx = 1 p.u.
for _ in range(20):
    v2 = flujo(Y_sin_l12, q={**Q_ESP, "N2": Q_ESP["N2"] + 1.0 * v2})[0][1]
print("STATCOM 100 Mvar", round(v2, 3), round(1.0 * v2 * BASE, 1))
```

```text
condensador 63 Mvar 0.871 47.8
SVC 100 Mvar 0.918 84.2
STATCOM 100 Mvar 0.928 92.8
```

El condensador de 63 Mvar, que en operación normal daba 63, tras la contingencia da 47,8: su aportación cae con la tensión. El SVC de 100 Mvar se queda en 84,2 y el STATCOM en 92,8, y la tensión de N2 sale a 0,918 y 0,928 p.u. El STATCOM gana porque su límite es de corriente, no de susceptancia. Para el bucle de la última parte uso un punto fijo: supongo una tensión, calculo la reactiva que el STATCOM da con ella y vuelvo a resolver; converge en pocas vueltas porque la reactiva depende poco de la tensión.

Hoy, buena parte de la reactiva nueva no viene de SVC ni de STATCOM dedicados, sino de los inversores de las plantas fotovoltaicas y eólicas, que son en esencia STATCOM con una fuente de energía detrás. Los requisitos de conexión (capítulo 25) les piden capacidad de reactiva y control de tensión, y el capítulo 28 lo usa en un alimentador de media tensión.

## Curvas PV y QV

Hasta aquí, cada experimento era un punto de funcionamiento. Las dos curvas clásicas de la estabilidad de tensión muestran cómo cambia ese punto cuando se fuerza la red.

La **curva PV** dibuja la tensión de un nudo frente a la potencia que consume. Si subes la carga de N2 (con su factor de potencia), la tensión baja cada vez más deprisa hasta un punto a partir del cual no hay solución: la **nariz**. Ahí está la máxima potencia que la red puede llevar a ese nudo, y Newton-Raphson deja de converger (el capítulo 9 lo vio con todas las cargas a la vez). Para dibujar la curva entera, incluida la rama de abajo, hay un truco: en vez de fijar la carga y buscar la tensión, fija la tensión de N2 y busca la carga. El factor de carga `λ` ocupa el lugar de la incógnita `V2`:

```python
def curva_pv(Y, tensiones):
    ang = [POS[k] for k in NUDOS if k != "G1"]
    mod = [POS[k] for k in ("N1", "N3", "N4", "N5")]           # V2 ya no es incógnita
    filas_q = [POS[k] for k in ("N1", "N2", "N3", "N4", "N5")]
    x, puntos = [0.0] * 6 + [1.0] * 4 + [1.0], []
    for v2 in tensiones:
        def desajuste(x):
            V, th = [V_ESP.get(k, 1.0) for k in NUDOS], [0.0] * 7
            for j, i in enumerate(ang):
                th[i] = x[j]
            for j, i in enumerate(mod):
                V[i] = x[6 + j]
            V[1] = v2
            p, q = {**P_ESP, "N2": -2.0 * x[-1]}, {**Q_ESP, "N2": -0.8 * x[-1]}
            Pc, Qc = potencias(Y, V, th)
            return ([p.get(NUDOS[i], 0.0) - Pc[i] for i in ang]
                    + [q.get(NUDOS[i], 0.0) - Qc[i] for i in filas_q])
        x = newton(desajuste, x)                                 # arranca del punto anterior
        puntos.append((round(x[-1] * 200, 1), v2))
    return puntos


sin = curva_pv(ybus(), [1.0 - 0.01 * k for k in range(61)])
con = curva_pv(ybus({"N2": 0.63}), [1.04 - 0.01 * k for k in range(65)])
print(max(sin), max(con))  # => (652.6, 0.61) (671.2, 0.63)
```

![Curvas PV del nudo N2: su tensión en p.u. frente a su carga en MW, de 0 a 700 MW, con factor de potencia constante. Sin compensación (curva azul), la tensión baja desde 1,0 p.u. con 99 MW, pasa por 0,970 con los 200 MW actuales y llega a la nariz en 653 MW y 0,61 p.u.; por debajo continúa la rama inferior, inestable, que vuelve hacia cargas menores con tensiones más bajas. Con el condensador de 63 Mvar (curva amarilla), toda la curva está más arriba, pasa por 1,0 p.u. con 200 MW y la nariz está en 671 MW y 0,63 p.u. Un punto marca el funcionamiento actual en cada curva.](figures/11-pv-nose.svg "El condensador sube toda la curva, pero mueve muy poco la nariz")

La curva enseña dos cosas que los números sueltos no. La primera: con 200 MW, N2 está a menos de un tercio de su límite de 653 MW; el **margen de carga** es grande (en esta red, a costa de tensiones inaceptables mucho antes: 0,90 p.u. llega hacia los 380 MW). La segunda, más sutil: el condensador sube 3 puntos la tensión con la carga actual, pero solo mueve la nariz un 3 %, de 653 a 671 MW, y la sube de 0,61 a 0,63 p.u. Con mucha compensación en derivación, la nariz se acerca a tensiones normales y la tensión deja de avisar: el sistema puede estar a punto de colapsar con 0,95 p.u. en los nudos. Por eso los operadores no vigilan solo las tensiones, sino también los márgenes.

La **curva QV** responde a la pregunta complementaria: con la carga fija, ¿cuánta reactiva hay que inyectar en N2 para tener cada tensión? Se calcula poniendo en N2 un compensador ficticio sin límites, es decir, convirtiéndolo en nudo PV con consigna `V` y leyendo su reactiva:

```python
def curva_qv(p2, tensiones):
    puntos = []
    for v in tensiones:
        V1, _, _, Q1 = flujo(ybus(), p={**P_ESP, "N2": -p2 / BASE},
                             q={**Q_ESP, "N2": -0.4 * p2 / BASE},
                             tipo={**TIPO, "N2": "PV"}, v_esp={**V_ESP, "N2": v})
        puntos.append((v, round((Q1[1] + 0.4 * p2 / BASE) * BASE, 1)))
    return puntos


malla = [round(0.4 + 0.05 * k, 2) for k in range(15)]
for p2 in (200, 400, 600):
    curva = curva_qv(p2, malla)
    print(p2, min(curva, key=lambda t: t[1]))
```

```text
200 (0.55, -442.7)
400 (0.55, -279.6)
600 (0.6, -65.5)
```

![Curvas QV del nudo N2 para tres cargas, 200, 400 y 600 MW: la reactiva que habría que inyectar en N2 (en Mvar) frente a la tensión que se quiere en N2, de 0,4 a 1,1 p.u. Las tres curvas tienen forma de U: a la derecha, cuanto más tensión, más reactiva; el fondo de la U está hacia 0,55–0,6 p.u. Con 200 MW, el fondo está en −443 Mvar; con 400 MW, en −280; con 600 MW, en −66. La línea horizontal de cero reactiva corta la curva de 200 MW en 0,970 p.u., el punto de funcionamiento actual. La distancia vertical entre el fondo y el cero es el margen de reactiva.](figures/11-qv-margin.svg "El fondo de la U es el margen de reactiva: cuánto puede perder el nudo antes del colapso")

Donde la curva corta el eje de reactiva cero está el punto de funcionamiento sin compensación (0,970 p.u. con 200 MW). El **fondo** de la U es el margen: si el nudo perdiera más de 443 Mvar de reactiva (porque cae un generador cercano o una línea que la traía), la curva quedaría entera por encima del cero y no habría punto de funcionamiento. Con 600 MW, ese margen es de solo 66 Mvar. A la izquierda del fondo, la pendiente se invierte: inyectar reactiva **baja** la tensión, el control de tensión funciona al revés y cualquier regulador empeora las cosas. Es la rama inestable, la misma que la rama inferior de la curva PV.

## Con el ordenador

El capítulo 10 dejó un problema: tras abrir L12, N2 cae a 0,797 p.u., muy por debajo de los 0,90 que se fijaron como criterio. ¿Qué condensador fijo en N2 hace falta para cumplirlo? Y con ese condensador conectado, ¿qué tensión tiene N2 en operación normal, con todas las líneas en servicio?

```python
bajo, alto = 0.0, 2.0
for _ in range(40):
    b = (bajo + alto) / 2
    if flujo(ybus({"N2": b}, fuera=("L12",)))[0][1] < 0.90:
        bajo = b
    else:
        alto = b
print(round(b * BASE, 1), round(flujo(ybus({"N2": b}))[0][1], 3))  # => 86.3 1.012
```

Hacen falta 86 Mvar nominales. Con ellos, en operación normal, N2 sube a 1,012 p.u.: dentro de márgenes, pero sobrecompensado y con la tensión de N2 por encima de la de los nudos vecinos. La solución práctica es dividir la batería en escalones (por ejemplo, uno de 63 Mvar siempre conectado y otro de 23 Mvar que se conecta solo tras la contingencia, por un automatismo que vigila la tensión) o un STATCOM, que da lo que haga falta en cada momento. Compara con el ejercicio 3 del capítulo 10: la línea nueva resolvía la sobrecarga; la reactiva resuelve la tensión. Las dos cosas juntas son las que se estudian en un plan de refuerzo.

Ojo con un detalle que cambia la respuesta: `flujo` no limita la reactiva de G3, y tras la contingencia G3 tendría que dar mucho más que sus 131,7 Mvar (capítulo 9). Repetido con pandapower y `enforce_q_lims=True`, sin batería la contingencia no tiene solución (la red colapsa, capítulo 23), por debajo de unos 84 Mvar tampoco, con 86 Mvar N2 se queda en 0,797 p.u. y el criterio de 0,90 pide unos 105 Mvar (con los que N2 sube a 1,021 en operación normal). Un estudio de contingencias que no respete los límites de los generadores es optimista justo en los casos que importan.

## Avería

Alguien prepara con pandapower el estudio del condensador de N2 para el informe de un plan de inversiones. Añade la batería con `pp.create_shunt(net, 1, q_mvar=63.0)`, ejecuta el flujo y obtiene: N2 a 0,941 p.u. (antes, 0,970), pérdidas de 8,94 MW (antes, 7,78), G1 dando 166,1 Mvar y G3 111,5 Mvar (antes, 122,9 y 85,6), y la batería con 55,8 Mvar. Concluye que «el condensador empeora la red porque provoca una resonancia» y propone descartarlo.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

No hay ninguna resonancia en un flujo de cargas a 50 Hz: es un cálculo de régimen permanente. Las pistas apuntan a otra cosa: la tensión de N2 **baja**, los dos generadores dan **más** reactiva y las pérdidas suben. La red tiene que suministrar más reactiva que antes, así que la batería la está **consumiendo**. Y los 55,8 Mvar son 63·0,941²: una susceptancia fija a una tensión baja, con el signo cambiado.

En `create_shunt`, `q_mvar` sigue el convenio de consumidor, como las cargas: positivo es una reactancia que absorbe reactiva. El estudio ha conectado una reactancia de 63 Mvar en el nudo que ya estaba bajo. Con `q_mvar=-63.0`, como en este capítulo, N2 sube a 1,000 p.u. y las pérdidas bajan a 6,99 MW. Es el mismo error de convenio que la avería del capítulo 9, en otra pieza de software, y se caza igual: con el balance de reactiva (si los generadores dan más después de «añadir» un condensador, el condensador está al revés) y con un caso de prueba cuyo signo conozcas. Las tomas de pandapower tienen su propia trampa silenciosa (`tap_changer_type`), que el capítulo 7 cuenta como avería.
</details>

## Resumen

- La tensión de cada nudo depende sobre todo de la reactiva que le llega, y su efecto es **local**: la reactiva se produce cerca de donde se consume, porque transportarla cuesta caída de tensión y pérdidas.
- La consigna de los **generadores** fija el nivel general; para un nudo alejado hace falta reactiva en ese nudo. Una batería de **63 Mvar** lleva N2 de 0,970 a 1,000 p.u. y baja las pérdidas de la red de referencia un 10 %.
- Los **condensadores** y las **reactancias** en derivación son baratos pero escalonados, y su reactiva cae con `V²`. En pandapower, un condensador es un `create_shunt` con `q_mvar` **negativo**. Con poca carga, las líneas generan reactiva y hacen falta reactancias.
- Los **cambiadores de tomas** reparten la tensión entre los dos lados sin producir reactiva. Su regulador necesita una banda muerta mayor que medio escalón y un retardo.
- El **SVC** es una susceptancia variable (`Q ∝ V²` en su límite); el **STATCOM**, una fuente de corriente reactiva (`Q ∝ V`): con la tensión hundida, el STATCOM da más.
- La **curva PV** da el margen de carga hasta la nariz; la **curva QV**, el margen de reactiva hasta el fondo de la U. La compensación en derivación sube la tensión pero mueve poco la nariz, y acerca el colapso a tensiones de aspecto normal.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una batería de 63 Mvar a 220 kV, ¿cuánta reactiva da a 0,8 p.u.? ¿Y qué capacidad tiene por fase, si está en estrella?</summary>

Como es una susceptancia fija, `Q = Qn·V²`: 63·0,8² = 40,3 Mvar, un 36 % menos justo cuando la tensión está baja. La capacidad por fase sale de `Qn = U²·ω·C` (con `U` la tensión entre fases, porque en estrella cada fase ve `U/√3` y hay tres):

```python
C = 63e6 / ((220e3) ** 2 * 2 * math.pi * 50)
print(round(63 * 0.8**2, 1), round(C * 1e6, 2))  # => 40.3 4.14
```

4,14 µF por fase: un condensador pequeño para un circuito electrónico, pero a 127 kV por fase. En la práctica, una batería así se monta con muchos condensadores unitarios en serie y paralelo dentro de un bastidor, con fusibles o protecciones de desequilibrio que detectan un elemento perforado.
</details>

<details class="ej" markdown="1">
<summary>2. Repite la simulación del regulador de tomas con `banda=0.002` y `retardo=1`. ¿Qué pasa en los tramos en que la red está quieta? ¿Cuál es la banda mínima con escalones del 1 %?</summary>

```python
toma, contador, tomas = 0, 0, []
for v_red in red:
    net = alimentador(v_red, toma)
    pp.runpp(net, numba=False)
    tomas.append(toma)
    toma, contador = regular(net.res_bus.vm_pu[1], toma, contador, banda=0.002, retardo=1)
print(tomas)  # => [0, -1, 0, -1, -2, -3, -4, -3, -4, -3, -4, -3, -4, -3, -2, -1, 0, 1, 2, 1, 2, 1, 2, 1]
```

Con la red quieta, el regulador no para: entre 0 y −1 al principio, entre −3 y −4 con la red a 0,965 (la barra va de 0,992 a 1,003 y vuelta) y entre +1 y +2 al final. Un escalón del 1 % mueve la barra más que el ancho de la banda (±0,2 %), así que cada movimiento la saca por el otro lado. Es la **caza** (*hunting*), que desgasta los contactos del cambiador y mete escalones de tensión en todos los clientes. La banda total tiene que ser mayor que un escalón, es decir, `banda > escalón/2`; en la práctica se deja algo más (aquí, 0,75 %) porque el escalón real en el secundario depende de la carga y de la tensión. El retardo de un solo paso, además, hace que la toma siga al primer cambio de la red sin esperar a ver si dura.
</details>

<details class="ej" markdown="1">
<summary>3. Se quiere conectar en N5 un centro de datos de 100 MW con factor de potencia 1 (sus fuentes de alimentación tienen corrección del factor de potencia). ¿Cómo quedan las tensiones? ¿Cuánto se reduce el margen de carga de N2? ¿Dónde pondrías la compensación?</summary>

```python
p_cpd = {**P_ESP, "N5": P_ESP["N5"] - 1.0}
V1 = flujo(ybus(), p=p_cpd)[0]
print([round(v, 3) for v in V1[:5]])  # => [1.017, 0.958, 0.991, 0.96, 0.957]
```

N5 baja de 0,973 a 0,957 y N2, que no ha cambiado su carga, de 0,970 a 0,958: aunque el centro de datos no consuma reactiva, su potencia activa recorre las mismas líneas, aumenta las diferencias de ángulo y la reactiva que consumen las propias líneas (`X·I²`). Toda la red pierde tensión. Para la nariz de N2, repite `curva_pv` con `p_cpd` en lugar de `P_ESP` dentro de la función: el límite de N2 baja de 653 a 607 MW, porque la red ya lleva 100 MW más hacia la misma zona.

La compensación iría primero en N5, donde está la carga nueva y la caída mayor, y la reactiva es local. Pero la carga es de potencia activa: la reactiva sostiene las tensiones, no quita los flujos. Si el estudio N-1 del capítulo 10, repetido con el centro de datos, sobrecargara alguna línea, haría falta un refuerzo de la red o limitar la potencia contratada. Es lo que pasa hoy con muchas solicitudes de acceso de centros de datos y de electrolizadores: lo que falta en muchos nudos no es energía, es capacidad de red.
</details>
