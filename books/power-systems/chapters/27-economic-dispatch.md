# Despacho económico y mercado

Hasta aquí, la pregunta de cada capítulo era técnica: si la red aguanta, si la tensión está en su sitio, si la protección dispara a tiempo. Pero la demanda de cada momento se puede cubrir con muchas combinaciones de centrales, y todas son técnicamente válidas. ¿Cuál se elige? La que cuesta menos, sin romper ningún límite. Ese problema, repartir la demanda entre los generadores al mínimo coste, es el **despacho económico**, y es tan antiguo como las redes con más de una central.

Al terminar el capítulo sabrás plantearlo con multiplicadores de Lagrange y resolverlo a mano, por qué la solución iguala los **costes incrementales** de todos los generadores, cómo cambian las cosas cuando cuentan las pérdidas y los límites de las líneas (el **flujo óptimo de cargas**, con sus precios distintos en cada nudo) y cómo encaja todo eso con el mercado eléctrico español, donde el reparto ya no lo decide un planificador central, sino una subasta. Los métodos los programas a la vista y los contrastas con el flujo óptimo de pandapower sobre la red de referencia; el flujo en continua y los factores de distribución vienen del capítulo 10.

## El coste de producir

El coste de una central térmica depende sobre todo del combustible, y el combustible que gasta por hora crece con la potencia algo más que en proporción, porque el rendimiento cambia con la carga. La aproximación clásica es una parábola:

C(P) = a + b·P + c·P²  (€/h, con P en MW)

El término a es lo que cuesta tenerla encendida; b y c dan la forma. Lo que decide el reparto no es el coste, sino su derivada, el **coste incremental**: dC/dP = b + 2c·P, en €/MWh. Es lo que cuesta producir **un megavatio hora más** en ese punto de funcionamiento.

Tres generadores de ejemplo, con datos inventados pero de órdenes de magnitud razonables, y una demanda de 800 MW:

| Generador | a (€/h) | b (€/MWh) | c (€/MW²h) | Mínimo (MW) | Máximo (MW) |
|---|---|---|---|---|---|
| G1 | 400 | 20 | 0,010 | 100 | 500 |
| G2 | 300 | 22 | 0,008 | 100 | 450 |
| G3 | 200 | 24 | 0,012 | 50 | 250 |

```python
import math

UNIDADES = [
    dict(nombre="G1", a=400, b=20, c=0.010, p_min=100, p_max=500),
    dict(nombre="G2", a=300, b=22, c=0.008, p_min=100, p_max=450),
    dict(nombre="G3", a=200, b=24, c=0.012, p_min=50, p_max=250),
]


def coste(potencias, unidades=UNIDADES):
    return sum(u["a"] + u["b"] * p + u["c"] * p * p for u, p in zip(unidades, potencias))


print(coste([400, 300, 100]), coste([300, 300, 200]))  # => 20340.0 20400.0
```

Dos repartos de los mismos 800 MW, 60 €/h de diferencia. Con tres generadores se puede probar a mano; con los cientos de una red real, no.

## Lagrange: igualar los costes incrementales

El problema es minimizar C1(P1) + C2(P2) + C3(P3) con la condición P1 + P2 + P3 = D. El método de los **multiplicadores de Lagrange** convierte un problema con una restricción de igualdad en uno sin ella: se añade la restricción multiplicada por una incógnita nueva, λ,

L = Σ Ci(Pi) − λ·(Σ Pi − D)

y se buscan los puntos donde todas las derivadas de L son cero. Derivar respecto a λ devuelve la restricción; derivar respecto a cada Pi da

dCi/dPi = λ  para todo i

**En el óptimo, todos los generadores producen con el mismo coste incremental.** El porqué se entiende sin cálculo: si G1 produjera su último megavatio a 25 €/MWh y G2 a 28, bajar un megavatio a G2 y subírselo a G1 ahorraría 3 €/h, así que ese reparto no era el óptimo. Solo cuando todos están iguales no queda ningún intercambio que ahorre.

Con costes cuadráticos, la condición se despeja: Pi = (λ − bi)/(2ci). Sumando y obligando a que la suma sea D sale λ directamente. Con los límites de potencia hay que tener cuidado: el generador que llega a su máximo (o su mínimo) se queda ahí y deja de cumplir la igualdad, y los demás se reparten el resto. La forma robusta de resolverlo es buscar λ por bisección: para cada λ, cada generador da lo que le toca recortado a sus límites, y se ajusta λ hasta que la suma sea la demanda:

```python
def reparto(lam, unidades=UNIDADES):
    return [min(max((lam - u["b"]) / (2 * u["c"]), u["p_min"]), u["p_max"]) for u in unidades]


def despacho(demanda, unidades=UNIDADES, lam_min=0.0, lam_max=200.0):
    """Despacho económico sin pérdidas: λ por bisección (la suma crece con λ)."""
    for _ in range(100):
        lam = (lam_min + lam_max) / 2
        if sum(reparto(lam, unidades)) < demanda:
            lam_min = lam
        else:
            lam_max = lam
    return lam, reparto(lam, unidades)


lam, ps = despacho(800)
print(round(lam, 3), [round(p, 1) for p in ps], round(coste(ps), 1))  # => 27.081 [354.1, 317.6, 128.4] 20306.8
print(round(coste(despacho(801)[1]) - coste(ps), 2))  # => 27.08
```

El óptimo cuesta 20 306,8 €/h, 33 €/h menos que el mejor de los dos repartos de antes, con λ = 27,08 €/MWh. La última línea enseña lo que **significa** λ: lo que cuesta servir un megavatio más de demanda. No es un artificio matemático, es un **precio**: el coste marginal del sistema. Esa interpretación, que vale para cualquier multiplicador de Lagrange (lo que mejora el óptimo si se relaja la restricción en una unidad), es la que conecta el despacho económico con el mercado.

![Gráfica de los costes incrementales de los tres generadores frente a su potencia, de 0 a 500 MW. G1 es una recta de 22 €/MWh en 100 MW a 30 €/MWh en 500 MW; G2, de 23,6 €/MWh en 100 MW a 29,2 €/MWh en 450 MW; G3, de 25,2 €/MWh en 50 MW a 30 €/MWh en 250 MW. Una línea horizontal en λ = 27,08 €/MWh corta las tres rectas en 354, 318 y 128 MW, que suman los 800 MW de la demanda. Con 1150 MW, la línea sube a λ = 29,45 y G2 ya está en su máximo de 450 MW, donde su recta termina.](figures/27-incremental-costs.svg "El despacho óptimo: una línea horizontal, λ, que corta los costes incrementales de todos los generadores")

Al subir la demanda, λ sube y los generadores van llegando a sus límites:

```python
for d in (400, 800, 1100, 1150):
    lam, ps = despacho(d)
    print(d, round(lam, 2), [round(p, 1) for p in ps])
print(despacho(400)[1][2], round(despacho(1150)[0], 2))  # => 50 29.45
```

```text
400 24.22 [211.1, 138.9, 50]
800 27.08 [354.1, 317.6, 128.4]
1100 29.03 [451.4, 439.2, 209.5]
1150 29.45 [472.7, 450, 227.3]
```

Con 400 MW, G3 está en su mínimo técnico (50 MW): su coste incremental, 25,2 €/MWh, es más alto que λ = 24,22, y si pudiera bajaría más. Con 1150 MW, G2 está en su máximo. Un generador en un límite ya no marca el precio; el precio lo marcan los que pueden moverse.

En la realidad faltan dos cosas que este modelo ignora. La primera son las decisiones de **arranque y parada** (la *programación de unidades*): un generador apagado no tiene coste incremental, tiene un coste de arranque, un mínimo técnico y unos tiempos mínimos encendido y apagado, y decidir cuáles se encienden cada hora del día siguiente es un problema entero mucho más difícil que este. La segunda es la **red**, con sus pérdidas y sus límites, que viene ahora.

## Con pérdidas: los factores de penalización

Un megavatio producido lejos de la carga no vale lo mismo que uno producido al lado: parte se pierde por el camino. Con pérdidas PL que dependen del reparto, la restricción es Σ Pi = D + PL(P), y el Lagrangiano da

dCi/dPi = λ·(1 − ∂PL/∂Pi)  →  Li·dCi/dPi = λ,  con Li = 1/(1 − ∂PL/∂Pi)

Li es el **factor de penalización** del generador i: si subir su producción aumenta las pérdidas (∂PL/∂Pi > 0), Li > 1 y su coste efectivo sube. La derivada se toma respecto al nudo de referencia, que es el que compensa: subir Pi es bajar la producción del slack lo mismo menos lo que cambien las pérdidas.

En la red de referencia hay dos generadores. Con unos costes de ejemplo para G1 (b = 40 €/MWh, c = 0,02) y G3 (b = 30, c = 0,05), el despacho sin pérdidas daría P1 = 250 y P3 = 200 MW (λ = 50 €/MWh, con la demanda de 450 MW). Con pérdidas, se calcula ∂PL/∂P3 con dos flujos de cargas (G3 un megavatio más arriba; G1, el slack, absorbe la diferencia) y se itera:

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


B1, C1, B3, C3 = 40.0, 0.02, 30.0, 0.05
DEMANDA = 450.0


def perdidas(p3):
    net = red_referencia()
    net.gen.loc[1, "p_mw"] = p3
    pp.runpp(net, numba=False)
    return net.res_line.pl_mw.sum() + net.res_trafo.pl_mw.sum(), net.res_gen.p_mw.iloc[0]


p3 = 200.0
for _ in range(5):
    pl, _p1 = perdidas(p3)
    dpl = perdidas(p3 + 1)[0] - pl          # ∂PL/∂P3, con G1 compensando
    l3 = 1 / (1 - dpl)
    # L3·(B3 + 2·C3·P3) = B1 + 2·C1·P1, con P1 = D + PL − P3
    p3 = (B1 + 2 * C1 * (DEMANDA + pl) - l3 * B3) / (2 * C1 + 2 * l3 * C3)
pl, p1 = perdidas(p3)
print(round(dpl, 4), round(l3, 4))  # => -0.0088 0.9913
print(round(p1, 2), round(p3, 2), round(pl, 2))  # => 251.86 205.16 7.03
```

El resultado sorprende al principio: ∂PL/∂P3 es **negativa**. Subir G3 reduce las pérdidas, porque G3 está en N3, más cerca de las cargas, y cada megavatio que produce es uno que G1 no tiene que mandar por las líneas desde N1. Su factor de penalización es 0,991 (menor que 1: una bonificación), y el despacho le da 5 MW más que sin pérdidas. G1 produce 251,9 MW, más que los 250 de antes aunque G3 también sube: entre los dos cubren la demanda y los 7 MW de pérdidas.

El flujo óptimo de pandapower (`runopp`) resuelve el problema completo: minimiza el coste con las ecuaciones del flujo de cargas en alterna como restricciones, los límites de tensión, de reactiva y de carga de las líneas, con un método de punto interior. Con los mismos costes:

```python
def red_con_costes():
    net = red_referencia()
    net.gen["min_p_mw"], net.gen["max_p_mw"] = [50, 50], [425, 212]
    net.gen["min_q_mvar"], net.gen["max_q_mvar"] = -200, 300
    net.gen["controllable"] = True
    net.load["controllable"] = False
    net.bus["min_vm_pu"], net.bus["max_vm_pu"] = 0.95, 1.05
    net.line["max_loading_percent"] = 100
    net.trafo["max_loading_percent"] = 100
    pp.create_poly_cost(net, 0, "gen", cp1_eur_per_mw=B1, cp2_eur_per_mw2=C1)
    pp.create_poly_cost(net, 1, "gen", cp1_eur_per_mw=B3, cp2_eur_per_mw2=C3)
    return net


opf = red_con_costes()
pp.runopp(opf, numba=False)
print(round(opf.res_gen.p_mw.iloc[0], 1), round(opf.res_gen.p_mw.iloc[1], 1))  # => 251.7 205.2
print(round(opf.res_gen.vm_pu.iloc[1], 3), round(opf.res_line.pl_mw.sum() + opf.res_trafo.pl_mw.sum(), 2))  # => 1.05 6.92
```

El reparto de activa coincide con el de los factores de penalización a una décima de megavatio. La diferencia está en lo que el método clásico no podía mover: el flujo óptimo sube la tensión de G3 de 1,04 a 1,05 p.u., el máximo que le hemos dejado, y con más tensión las corrientes bajan y las pérdidas caen de 7,03 a 6,92 MW. En un sistema real, ese tipo de ajuste de tensiones y reactiva para reducir pérdidas es justo lo que el control de tensión del operador busca (capítulo 11).

## Los límites de la red: el flujo óptimo en continua

Lo que hace que el despacho de una red no sea el de una barra única son los **límites térmicos** de las líneas. Si el despacho más barato carga una línea por encima de su límite, hay que cambiarlo, y el más barato que respeta el límite cuesta más. El flujo de cargas en continua del capítulo 10 hace el problema casi lineal: los flujos son una función lineal de las inyecciones, a través de los **factores de distribución** (PTDF).

En la red de referencia, el despacho sin pérdidas (250 y 200 MW) lleva 192,2 MW por L12, según el flujo en continua. Supón que L12 se limita al 50 % de su capacidad, 190,5 MW (por ejemplo, por un trabajo de mantenimiento en un circuito paralelo, o por un límite de temperatura en verano). La forma de descargarla es subir G3 y bajar G1, en la proporción que dice el PTDF de L12 respecto a la inyección en G3:

```python
ZB = 220**2 / 100                          # impedancia base en 220 kV, Ω
RAMAS = [("N1", "N2", 60), ("N1", "N3", 80), ("N2", "N4", 50), ("N3", "N4", 40),
         ("N3", "N5", 70), ("N4", "N5", 30)]
REACTANCIAS = [(a, b, 0.40 * km / ZB) for a, b, km in RAMAS] + [("G1", "N1", 0.12 * 100 / 500),
                                                              ("G3", "N3", 0.12 * 100 / 250)]
NUDOS = ["N1", "N2", "N3", "N4", "N5", "G3"]       # G1 es la referencia, con ángulo cero


def resolver(a, b):
    """Gauss con pivote parcial: el sistema B·θ = P del flujo en continua (capítulos 4 y 10)."""
    n = len(b)
    m = [fila[:] + [x] for fila, x in zip(a, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            for c in range(i, n + 1):
                m[r][c] -= f * m[i][c]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (m[i][n] - sum(m[i][c] * x[c] for c in range(i + 1, n))) / m[i][i]
    return x


def flujos_cc(inyecciones):
    """Flujos (MW) por rama con el flujo en continua; inyecciones en MW por nudo; G1 compensa."""
    idx = {n: k for k, n in enumerate(NUDOS)}
    b = [[0.0] * len(NUDOS) for _ in NUDOS]
    for i, j, x in REACTANCIAS:
        for u, v in ((i, j), (j, i)):
            if u in idx:
                b[idx[u]][idx[u]] += 1 / x
                if v in idx:
                    b[idx[u]][idx[v]] -= 1 / x
    theta = resolver(b, [inyecciones.get(n, 0.0) / 100 for n in NUDOS])
    ang = {"G1": 0.0, **{n: theta[idx[n]] for n in NUDOS}}
    return {(i, j): (ang[i] - ang[j]) / x * 100 for i, j, x in REACTANCIAS}


CARGAS = {"N2": -200.0, "N4": -150.0, "N5": -100.0}
L12 = ("N1", "N2")
ptdf = {n: flujos_cc({n: 1.0})[L12] for n in NUDOS}
f0 = flujos_cc({**CARGAS, "G3": 200.0})[L12]
print(round(f0, 2), round(ptdf["G3"], 4), round(ptdf["N2"], 4))  # => 192.16 -0.366 -0.7255
```

Cada megavatio más de G3 (con un megavatio menos en G1) quita 0,366 MW de L12. Para bajar de 192,16 a 190,53 MW hacen falta 4,46 MW más en G3. Como el coste es convexo y solo hay una variable libre (P3; P1 = D − P3 en continua, sin pérdidas), el óptimo con el límite es justo el punto donde la línea queda al límite. Y los **precios** cambian de nudo a nudo:

```python
limite = 0.5 * math.sqrt(3) * 220 * 1.0          # 50 % de 1 kA a 220 kV, MW
p3 = 200.0 + (f0 - limite) / -ptdf["G3"]
p1 = DEMANDA - p3
lam1, cm3 = B1 + 2 * C1 * p1, B3 + 2 * C3 * p3       # costes incrementales de G1 y G3
mu = (lam1 - cm3) / ptdf["G3"]                   # precio sombra de L12, €/MWh por MW
precios = {n: lam1 - mu * ptdf[n] for n in NUDOS}
print(round(p1, 2), round(p3, 2), round(mu, 3))  # => 245.54 204.46 1.705
print({n: round(v, 2) for n, v in precios.items()})  # => {'N1': 49.82, 'N2': 51.06, 'N3': 50.45, 'N4': 50.67, 'N5': 50.6, 'G3': 50.45}
```

Sin el límite, el precio sería 50 €/MWh en todos los nudos. Con L12 al límite, ya no hay un precio: G1 produce a 49,82 €/MWh (su coste incremental, bajado porque produce menos) y G3 a 50,45 (subido), y el megavatio más caro de servir es el de N2, a 51,06 €/MWh, porque la línea que lo alimenta desde el generador barato está llena. Son los **precios marginales nodales** (LMP, *locational marginal prices*): el coste de servir un megavatio más en cada nudo, con la red tal como está. La fórmula es la del multiplicador: el precio en el nudo de referencia, menos el precio sombra de la línea congestionada, μ, por lo que una inyección en ese nudo cargaría la línea.

pandapower da lo mismo con su flujo óptimo en continua, `rundcopp`, que devuelve los precios en `res_bus.lam_p`:

```python
dc = red_con_costes()
dc.line["max_loading_percent"] = 1000              # sin límite salvo en L12
dc.line.loc[0, "max_loading_percent"] = 50
dc.trafo["max_loading_percent"] = 1000
dc.bus["min_vm_pu"], dc.bus["max_vm_pu"] = 0.9, 1.1
pp.rundcopp(dc)
print(round(dc.res_gen.p_mw.iloc[1], 2), round(dc.res_line.p_from_mw.iloc[0], 2))  # => 204.46 190.53
nombres = dict(zip(dc.bus.index, dc.bus.name))
print(all(abs(dc.res_bus.lam_p[k] - precios[nombres[k]]) < 0.01 for k in dc.bus.index if nombres[k] in precios))  # => True
```

Los mismos 204,46 MW en G3, la línea exactamente en su límite y los mismos precios en todos los nudos.

![Esquema unifilar de la red de referencia con los precios marginales nodales del flujo óptimo en continua con la línea L12 limitada a 190,5 MW. El generador G1, barato, alimenta el nudo N1, con 49,82 €/MWh; el generador G3 alimenta N3, con 50,45 €/MWh. La línea L12, resaltada, va de N1 a N2 al límite, 190,5 MW. Los precios de los nudos de carga son 51,06 €/MWh en N2 (carga de 200 MW), 50,67 en N4 (150 MW) y 50,60 en N5 (100 MW). G1 produce 245,5 MW y G3, 204,5 MW.](figures/27-lmp-network.svg "Con una línea al límite, cada nudo tiene su precio: el más caro, el que la línea congestionada no deja alimentar desde el generador barato")

## El mercado eléctrico español

En la mayor parte del siglo XX, una compañía integrada (o un operador central) hacía el despacho económico con los costes que declaraban sus propias centrales. Desde 1998, en España la producción se vende en un **mercado**: cada generador oferta su energía a un precio, cada comprador oferta lo que quiere comprar, y una subasta decide. Todo lo de esta sección sale de las publicaciones de OMIE, REE, la CNMC y la agencia europea ACER, consultadas en diciembre de 2026.

**El mercado diario.** Lo gestiona **OMIE**, el operador del mercado ibérico. Cada día, a las 12:00, se cierra la recepción de ofertas para el día siguiente y se casa la sesión, acoplada con el resto de Europa (el acoplamiento único diario, SDAC) con un algoritmo común, **EUPHEMIA**, que maximiza el excedente económico total: el beneficio de compradores y vendedores más la renta de congestión de las interconexiones. En cada zona, el precio sale del cruce de la curva agregada de oferta (las ofertas de venta, ordenadas de menor a mayor precio) con la de demanda: es un **precio marginal**, el de la última oferta que hace falta para cubrir la demanda, y lo cobran todas las ofertas casadas, aunque hayan ofertado más barato. Desde el 1 de octubre de 2025, el mercado diario fija **96 precios cuartohorarios** en lugar de 24 horarios (nota de prensa de OMIE de ese día). Los precios están acotados por unos límites armonizados en toda Europa: la decisión 02/2026 de ACER fija como valores de referencia +4000 €/MWh y −500 €/MWh, con un mecanismo que sube el máximo en 500 €/MWh cuando los precios se acercan a él varias veces en un mes.

La idea es la del despacho económico. Si cada generador oferta su producción en bloques al coste incremental de cada bloque, la casación da el mismo reparto que la igualdad de costes incrementales, y el precio marginal **es** λ:

```python
def ofertas(unidades=UNIDADES, bloque=10.0):
    """Bloques de venta: el mínimo técnico a precio cero y el resto a su coste incremental."""
    lista = []
    for u in unidades:
        lista.append((0.0, u["p_min"], u["nombre"]))
        p = u["p_min"]
        while p < u["p_max"]:
            q = min(bloque, u["p_max"] - p)
            lista.append((u["b"] + 2 * u["c"] * (p + q / 2), q, u["nombre"]))
            p += q
    return sorted(lista)


def casar(demanda, lista):
    """Casación con demanda rígida: se aceptan ofertas por orden de precio hasta cubrirla."""
    acumulado, asignado, precio = 0.0, {}, 0.0
    for precio_oferta, q, nombre in lista:
        tomado = min(q, demanda - acumulado)
        if tomado <= 0:
            break
        asignado[nombre] = asignado.get(nombre, 0.0) + tomado
        acumulado += tomado
        precio = precio_oferta
    return precio, asignado


print(casar(800, ofertas()))  # => (27.04, {'G3': 130.0, 'G1': 350.0, 'G2': 320.0})
```

27,04 €/MWh frente a λ = 27,08, y el mismo reparto salvo la resolución de los bloques de 10 MW. El mercado no conoce las curvas de coste de nadie: solo ve ofertas. Que el resultado coincida con el despacho económico depende de que cada uno oferte a su coste marginal, que es lo que le conviene en un mercado competitivo con precio marginal (ofertar más caro solo arriesga quedarse fuera; el precio que cobra lo pone otro). Vigilar que eso pase, y no que alguien retire potencia para subir el precio, es parte del trabajo de supervisión de la **CNMC**.

![Gráfica de la casación del mercado con las ofertas de los tres generadores de ejemplo. La curva de oferta es una escalera creciente: 250 MW a precio cero (los mínimos técnicos de los tres) y después bloques de 10 MW con precios de 22 a 30 €/MWh, mezclados de G1, G2 y G3 en orden de precio. La demanda es una línea vertical en 800 MW. El cruce da el precio marginal, 27,04 €/MWh, marcado con una línea horizontal; todas las ofertas a la izquierda del cruce se casan y cobran ese precio. Un rótulo recuerda que la λ del despacho económico era 27,08 €/MWh.](figures/27-merit-order.svg "La casación: el precio lo pone la última oferta necesaria, y con ofertas a coste marginal coincide con λ")

**Después del diario.** El mercado diario reparte la energía como si la red fuera una barra única (con una sola zona de precio en España, como Portugal tiene la suya), sin mirar las líneas internas. Lo que no cabe en la red lo resuelve después el operador del sistema, **REE**, con el proceso de solución de **restricciones técnicas**: cambia el programa de algunos generadores y lo paga aparte. Es la versión zonal del problema de la sección anterior: en lugar de precios nodales, un precio único y un coste de redespacho. Detrás vienen los **mercados intradiarios** de OMIE, para corregir los programas cuando cambian las previsiones (tres subastas intradiarias europeas desde el 13 de junio de 2024, que sustituyeron a las seis del MIBEL, más la contratación continua), y los **servicios de ajuste** de REE: la reserva de regulación secundaria (aFRR) y terciaria (mFRR), que corrigen en tiempo real los desvíos de la frecuencia y de los programas (capítulo 22), y el servicio de **control de tensión**, regulado en el procedimiento de operación 7.4, cuya versión vigente aprobó la CNMC en junio de 2025.

**Los precios.** Según el informe anual de OMIE de 2025, el precio medio aritmético del mercado diario español fue de 63,03 €/MWh en 2024 y de 65,28 €/MWh en 2025. Con mucha fotovoltaica, que oferta a precios cercanos a cero porque su coste marginal lo es, el precio de las horas centrales de los días soleados cae mucho, a veces a cero o por debajo, y el de las horas sin sol lo marcan las centrales de gas. Es la casación de esta sección con una curva de oferta muy distinta de mañana y de noche.

## Con el ordenador

El despacho con límites de línea de la sección anterior tenía una sola variable libre. Con más generadores, el problema en continua es una **programación cuadrática**: coste cuadrático, restricciones lineales (el balance y los flujos por PTDF). pandapower lo resuelve con `rundcopp`; con lo que tienes, puedes comprobar sus resultados sin resolver el problema, verificando las **condiciones de optimalidad**: cada generador que no está en un límite tiene su coste incremental igual al precio de su nudo, y los precios de los nudos salen de un único λ y de los precios sombra de las líneas congestionadas.

Aprieta el límite de L12 del 50 % al 49,5 % y repite la cuenta:

```python
dc.line.loc[0, "max_loading_percent"] = 49.5
pp.rundcopp(dc)
p1, p3 = dc.res_gen.p_mw.iloc[0], dc.res_gen.p_mw.iloc[1]
lam = dc.res_bus.lam_p
g1_nudo, g3_nudo = dc.gen.bus.iloc[0], dc.gen.bus.iloc[1]
print(round(p3, 2), abs(B1 + 2 * C1 * p1 - lam[g1_nudo]) < 0.01, abs(B3 + 2 * C3 * p3 - lam[g3_nudo]) < 0.01)  # => 209.66 True True
print(round(dc.res_cost - 19250.0, 1))  # => 6.5
```

Medio punto menos de límite son 5,2 MW más en G3 (209,66 MW) y 6,5 €/h más de coste que el despacho sin límites (19 250 €/h); con el 50 %, la diferencia era de 1,4 €/h. El coste de una congestión crece rápido al apretarla, porque cada megavatio de redespacho sale más caro que el anterior. Prueba a bajar el límite al 49 %: G3 tendría que llegar a unos 215 MW para descargar la línea lo suficiente, más que su máximo de 212, y el problema no tiene solución (pandapower lanza `OPFNotConverged`). En una red real, ahí empezaría el deslastre de cargas o la búsqueda de otro remedio (otra topología, un desfasador). Y prueba el flujo óptimo en alterna, `runopp`, con el mismo límite: el reparto es parecido, pero los precios incluyen además el coste de las pérdidas, distinto en cada nudo aunque no haya congestión.

## Avería

Un compañero ha automatizado un estudio de despacho sobre una copia de la red de referencia en la que los generadores se crearon en otro orden: primero G3 y luego G1. Su script asigna los costes como siempre, `create_poly_cost(net, 0, "gen", cp1_eur_per_mw=40, cp2_eur_per_mw2=0.02)` para G1 y lo mismo con el índice 1 y los costes de G3, sin límites de carga en las líneas. El flujo óptimo en continua converge sin avisos y el informe dice:

| Resultado | Valor |
|---|---|
| Producción de G1 | 238,0 MW |
| Producción de G3 | 212,0 MW (su máximo) |
| Precio en todos los nudos | 53,80 €/MWh |
| Coste total (`res_cost`) | 19 351 €/h |

En el despacho de la sección «Los límites de la red», con la misma red sin congestión, G1 producía 250 MW, G3 200 MW, el precio era de 50 €/MWh y el coste de 19 250 €/h.

<details class="ej" markdown="1">
<summary>Solución</summary>

La pista está en las condiciones de optimalidad. G1 no está en ningún límite (238 MW, entre 50 y 425), así que su coste incremental tiene que ser igual al precio de su nudo. Con sus costes, 40 + 2·0,02·238 = 49,52 €/MWh, no 53,80. En cambio, 30 + 2·0,05·238 = 53,80 €/MWh exactamente: el optimizador ha usado para G1 el coste de G3. Y G3 está en su máximo con 40 + 2·0,02·212 = 48,48 €/MWh, por debajo del precio: con ese coste (el de G1), lógico que el optimizador lo empuje hasta el tope.

`create_poly_cost` asigna el coste al **índice** del elemento en la tabla `gen`, no a su nombre. Con los generadores creados en el otro orden, el índice 0 es G3 y el 1 es G1, y los costes han quedado cruzados. Las consecuencias: el despacho sobrecarga al generador caro, el coste que se informa (19 351 €/h) no es el de ningún reparto real, y el coste verdadero de ese despacho, con los costes bien puestos, es de 19 260 €/h, 10 €/h más que el óptimo. Un error de 10 €/h no se ve a ojo en un informe; un precio de 53,80 €/MWh frente a 50, sí, si alguien sabe qué esperar.

La corrección es buscar el índice por el nombre (`net.gen.index[net.gen.name == "G1"][0]`) y, sobre todo, comprobar siempre el resultado de un flujo óptimo con sus condiciones de optimalidad: cada generador fuera de sus límites tiene que producir con el coste incremental igual al precio de su nudo. Es la comprobación de una línea del apartado anterior, y detecta cualquier coste mal asignado, también en un script generado por IA que «funciona» porque converge.
</details>

## Resumen

- El despacho económico reparte la demanda entre los generadores al mínimo coste; con costes cuadráticos C = a + b·P + c·P², lo que importa es el coste incremental b + 2c·P.
- Con Lagrange, la condición de óptimo es que todos los generadores que no están en un límite tengan el mismo coste incremental, λ. λ es el coste de servir un megavatio más: el precio marginal del sistema.
- Con pérdidas, cada coste incremental se multiplica por un factor de penalización 1/(1 − ∂PL/∂Pi); un generador cerca de las cargas tiene factor menor que 1 y produce más.
- El flujo óptimo de cargas (en alterna, `runopp`; en continua, `rundcopp`) añade las ecuaciones de la red y sus límites; además de la activa, mueve tensiones y reactiva para reducir pérdidas.
- Con una línea congestionada, cada nudo tiene su precio marginal (LMP): el del nudo de referencia menos el precio sombra de la línea por el PTDF del nudo.
- En España, el mercado diario de OMIE casa ofertas con un precio marginal único por zona (cuartohorario desde el 1 de octubre de 2025, entre −500 y +4000 €/MWh de referencia en el SDAC); si cada uno oferta a su coste marginal, el resultado es el despacho económico. Las congestiones internas se resuelven después con las restricciones técnicas de REE.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con los tres generadores de ejemplo y 800 MW de demanda, ¿cuánto ahorra el sistema si G3 mejora su rendimiento y su b baja de 24 a 23 €/MWh? ¿Cambia mucho λ?</summary>

```python
mejor = [dict(u) for u in UNIDADES]
mejor[2]["b"] = 23
lam1, ps1 = despacho(800)
lam2, ps2 = despacho(800, mejor)
print(round(lam2, 3), round(ps2[2], 1), round(coste(ps1) - coste(ps2, mejor), 1))  # => 26.811 158.8 143.6
```

G3 pasa de 128,4 a 158,8 MW: con su recta más baja, el corte con la línea horizontal se desplaza a la derecha. λ baja solo 0,27 €/MWh, porque los otros dos se reparten el ajuste. El ahorro, 143,6 €/h, es más que el euro por megavatio hora que G3 se ahorra en sus 128,4 MW de antes, porque además el sistema reparte mejor: G1 y G2 bajan por la parte más cara de sus curvas. En un mercado, la mejora de G3 se traduce en más energía vendida y un precio algo más bajo para todos.
</details>

<details class="ej" markdown="1">
<summary>2. En el ejemplo de la congestión de L12, ¿cuánto pagan los consumidores y cuánto cobran los generadores si todos pagan y cobran al precio de su nudo? ¿Dónde va la diferencia?</summary>

Con los precios sin redondear:

```python
cargas = {"N2": 200.0, "N4": 150.0, "N5": 100.0}
p3 = 200.0 + (f0 - limite) / -ptdf["G3"]
paga = sum(q * precios[n] for n, q in cargas.items())
cobra = (DEMANDA - p3) * precios["N1"] + p3 * precios["G3"]
print(round(paga, 1), round(cobra, 1), round(paga - cobra, 1), round(mu * limite, 1))  # => 22872.1 22547.3 324.8 324.8
```

Los consumidores pagan 22 872 €/h y los generadores cobran 22 547 €/h (el nudo de G1 tiene el mismo precio que N1: en continua, el transformador sin pérdidas no separa precios). La diferencia, 324,8 €/h, es exactamente el precio sombra de L12 por su flujo, μ·190,53: la **renta de congestión**. No es casualidad: con flujo en continua, lo que recauda el operador del mercado es siempre la suma de μ·flujo de las líneas congestionadas. En los mercados nodales, esa renta se reparte entre quien tiene derechos sobre la capacidad de la línea; en el acoplamiento europeo, la de las interconexiones congestionadas va a los operadores de las redes de transporte de cada frontera, que la usan, entre otras cosas, para reforzarlas.
</details>

<details class="ej" markdown="1">
<summary>3. ¿Por qué, con mucha fotovoltaica, el precio del mercado diario puede ser cero o negativo en las horas centrales del día?</summary>

Porque el precio es marginal: lo pone la última oferta casada. La fotovoltaica oferta a un precio cercano a su coste marginal, que es casi cero (no paga combustible). Si a mediodía la fotovoltaica, la eólica, la hidráulica fluyente y los mínimos técnicos de las centrales que no pueden apagarse cubren toda la demanda (más lo que se exporta y se bombea), la última oferta necesaria es una de precio cero, y ese es el precio para todos. Puede bajar de cero si algunos vendedores prefieren pagar por producir a parar: una central que perdería más apagándose y volviendo a arrancar, o una instalación que cobra una prima por cada megavatio hora producido independiente del precio del mercado. El suelo de −500 €/MWh del SDAC acota hasta dónde. Es la casación de la sección «El mercado eléctrico español» con una curva de oferta con un escalón enorme a precio cero.
</details>
