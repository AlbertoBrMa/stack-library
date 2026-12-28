# Estabilidad de tensión y oscilaciones

Los capítulos 20 y 21 estudiaron si los generadores siguen en sincronismo después de una falta. Hay otras dos formas de perder un sistema sin falta ninguna. La **estabilidad de tensión**: la red no puede llevar cualquier potencia a cualquier sitio, y cerca de su límite la tensión se hunde, a veces empujada por los propios equipos que intentan corregirla. Y la **estabilidad de pequeña señal**: un equilibrio tranquilo en apariencia con modos de oscilación poco amortiguados (o amortiguados al revés) que crecen solos.

El 28 de abril de 2025 se vieron las dos caras. Según el informe final del panel de expertos de ENTSO-E (20 de marzo de 2026), en la media hora anterior al apagón hubo dos episodios de oscilación, y el fenómeno que acabó con el sistema fue una cascada de desconexiones por **sobretensión**: la tensión, no la frecuencia. El capítulo 11 dibujó las curvas PV y QV de un nudo; aquí verás de dónde sale la nariz, calcularás el margen de carga de la red de referencia con contingencias, simularás un cambiador de tomas que empuja al colapso, linealizarás un generador con su regulador de tensión y encontrarás los modos de oscilación de la red de 9 nudos.

## De dónde sale la nariz

El circuito más pequeño que tiene el fenómeno es una fuente `E` detrás de una reactancia `X` que alimenta una carga `P + jQ`. Con la tensión de la carga `V` como referencia, la corriente es `(P − jQ)/V` y `E = V + jX·(P − jQ)/V`. Multiplicando por `V` y tomando el módulo al cuadrado sale una ecuación bicuadrada:

```text
V⁴ − (E² − 2·Q·X)·V² + X²·(P² + Q²) = 0
```

Tiene dos soluciones para `V²` mientras el discriminante sea positivo, y ninguna cuando no lo es. Ese es todo el misterio de la nariz:

```python
import math

def tensiones(p, tan_phi, e=1.0, x=0.5):
    """Las dos tensiones posibles de una carga P + jP·tan φ al final de una reactancia X."""
    q = p * tan_phi
    a = e**2 / 2 - q * x
    disc = a**2 - x**2 * (p**2 + q**2)
    if disc < -1e-12:
        return None                      # no hay ningún punto de funcionamiento
    raiz = math.sqrt(max(disc, 0.0))     # en la nariz, cero salvo redondeo
    return math.sqrt(a + raiz), math.sqrt(a - raiz)

alta, baja = tensiones(0.5, 0.0)
print(round(alta, 4), round(baja, 4))  # => 0.9659 0.2588
```

Con media unidad de carga hay dos tensiones que cumplen las ecuaciones: 0,966 p.u., la normal, y 0,259 p.u., con mucha más corriente y la misma potencia. Igualando el discriminante a cero sale la potencia máxima, que con el factor de potencia de la carga queda en una fórmula corta: `Pmáx = E²·cos φ / (2X·(1 + sen φ))`, con `sen φ` negativo si la carga es capacitiva (o está sobrecompensada). En la nariz, el módulo de la impedancia de la carga es igual a `X`: es el teorema de máxima transferencia de potencia del capítulo 10 de *Circuitos*, con la diferencia de que aquí la carga no elige su impedancia sino su potencia.

```python
def p_max(cos_phi, e=1.0, x=0.5, capacitiva=False):
    sen = math.sqrt(1 - cos_phi**2) * (-1 if capacitiva else 1)
    return e**2 * cos_phi / (2 * x * (1 + sen))

casos = [(1.0, False), (0.95, False), (0.95, True)]
for cos_phi, cap in casos:
    pm = p_max(cos_phi, capacitiva=cap)
    tan_phi = math.tan(math.acos(cos_phi)) * (-1 if cap else 1)
    print(round(pm, 3), round(tensiones(pm, tan_phi)[0], 3), tensiones(1.01 * pm, tan_phi))
```

```text
1.0 0.707 None
0.724 0.617 None
1.381 0.853 None
```

![Curvas PV de una carga alimentada por una fuente de 1,0 p.u. a través de una reactancia de 0,5 p.u.: tensión de la carga, de 0 a 1,2 p.u., frente a su potencia activa, de 0 a 1,5 p.u. Tres curvas en forma de nariz tumbada, una por factor de potencia. Con 0,95 inductivo (amarilla), la nariz está en 0,724 p.u. de potencia y 0,617 p.u. de tensión. Con factor de potencia 1 (azul), en 1,0 p.u. de potencia y 0,707 de tensión. Con 0,95 capacitivo (gris), en 1,381 p.u. y 0,853 de tensión. La rama superior va en trazo continuo y la inferior, inestable, en discontinuo; un punto marca cada nariz.](figures/23-pv-two-node.svg "Cuanto más se compensa la reactiva, más lejos está la nariz y más alta es su tensión")

Un 1 % más allá de la nariz no hay solución. Y, como avisó el capítulo 11, con la carga sobrecompensada la nariz está a 0,85 p.u.: se puede estar al borde del colapso con tensiones que no asustan a nadie.

## Por qué la rama de abajo no sirve

Las dos soluciones cumplen las ecuaciones, pero solo la de arriba es un punto en el que el sistema se pueda quedar. Piensa en una carga de potencia constante (un motor con su par, una calefacción con termostato, la fuente conmutada de un centro de datos): si la tensión baja, pide más corriente. En la rama de arriba, más corriente da más potencia y el sistema se corrige; en la de abajo da **menos** (la caída en `X` crece más deprisa que la corriente), la carga pide todavía más y la tensión se va. La pendiente `dV/dP` avisa de lo cerca que está la nariz:

```python
def pendiente(p, tan_phi=0.0, h=1e-7):
    return (tensiones(p + h, tan_phi)[0] - tensiones(p, tan_phi)[0]) / h

print([round(pendiente(f), 2) for f in (0.5, 0.9, 0.99, 0.999)])  # => [-0.15, -0.61, -2.32, -7.73]
```

Al 99,9 % de la carga máxima, la tensión es cincuenta veces más sensible que a la mitad. `dV/dP` es un elemento de la inversa del jacobiano del flujo de cargas (capítulo 9), y en la nariz el jacobiano es **singular**: por eso Newton deja de converger, y por eso los programas de estabilidad de tensión usan un **flujo de cargas de continuación**, que cambia de variable cerca de la nariz (el truco del capítulo 11: fijar la tensión y buscar la carga) para poder pasarla.

## El margen de carga de la red de referencia

En una red de verdad hay una nariz para cada **dirección** de crecimiento. Lo habitual es multiplicar todas las cargas por un **factor de carga** `λ`, con un reparto fijo del aumento entre los generadores (aquí, todo para G1, el nudo de referencia, como en el capítulo 9), y buscar el `λ` máximo por bisección sobre «converge o no converge»:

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

Q_G3 = 250 * math.sin(math.acos(0.85))    # reactiva máxima de G3 en su punto nominal

def cargada(lam, fuera=None, limites=False):
    net = red_referencia()
    net.load["p_mw"] *= lam
    net.load["q_mvar"] *= lam
    if fuera:
        net.line.loc[net.line.name == fuera, "in_service"] = False
    if limites:                          # G1 sin límite; G3, con el suyo
        net.gen["min_q_mvar"] = [-1e4, -Q_G3]
        net.gen["max_q_mvar"] = [1e4, Q_G3]
    try:
        pp.runpp(net, numba=False, enforce_q_lims=limites)
    except pp.LoadflowNotConverged:
        return None
    return net

def margen(fuera=None, limites=False, lo=0.5, hi=2.5):
    while hi - lo > 5e-5:
        medio = (lo + hi) / 2
        if cargada(medio, fuera, limites) is None:
            hi = medio
        else:
            lo = medio
    return lo

print(round(margen(), 2), round(margen(limites=True), 2), round(Q_G3, 1))  # => 2.17 1.74 131.7
```

Sin límites de reactiva, la red aguanta 2,17 veces su carga: el «no converge con 2,2» del capítulo 9 era esto. Con G3 limitada a sus 131,7 Mvar, solo 1,74 veces. Con el doble de carga y sin límites, G3 tendría que dar 367 Mvar, casi el triple de lo que puede: la activa se puede llevar lejos, pero cada Mvar que cruza una línea cargada se pierde en buena parte en su reactancia (`X·I²`, capítulo 2). Cuando un generador llega a su límite pasa de nudo PV a PQ (capítulo 9), su tensión deja de estar sujeta y la nariz se acerca de golpe. Ese es el mecanismo de casi todos los colapsos de tensión: una cadena de generadores que van llegando a su límite de excitación.

!!! nota "Converger no es lo mismo que tener solución"
    La bisección sobre la convergencia da un límite inferior del margen: cerca de la nariz el jacobiano está casi singular y Newton puede fallar un poco antes de que la solución deje de existir. Un estudio serio usa el flujo de continuación (por ejemplo, el `runcpf` de MATPOWER). El ejercicio 3 mide la diferencia en el caso de dos nudos.

## Las tomas que empeoran

El capítulo 11 programó el regulador de un cambiador de tomas: si la tensión de media se sale de su banda, espera un retardo y mueve una toma. Tras una contingencia grave, ese regulador se convierte en el motor del colapso. En los primeros segundos casi toda la carga se comporta como una impedancia (consume menos si la tensión baja), y eso alivia la red; al subir la tensión de media, la toma **restaura** el consumo, y si la red de transporte ya no puede llevarlo, lo que consigue es hundir su tensión.

En el modelo, la fuente `E` y la reactancia `X` alimentan un transformador ideal de relación `r` (la toma) con una carga de impedancia constante que consume `P0 + jQ0` a 1 p.u.; vista desde alta, su admitancia queda multiplicada por `r²`:

```python
E_RED, P0 = 1.1, 1.0
Q0 = P0 * math.tan(math.acos(0.95))

def tensiones_toma(x, r):
    """Tensión en alta (transporte) y en media (la que regula la toma)."""
    y = complex(P0, -Q0) * r * r
    v_alta = abs(E_RED / (1 + 1j * x * y))
    return v_alta, r * v_alta

def tomas(x_antes=0.3, x_despues=0.75, t_fin=200, retardo=30, paso_t=10):
    r, espera, serie = 1.05, 0, []
    for t in range(t_fin + 1):
        x = x_antes if t < 10 else x_despues      # en t = 10 s se pierde una línea
        v_alta, v_media = tensiones_toma(x, r)
        serie.append((t, r, v_alta, v_media))
        espera = espera + 1 if v_media < 0.98 else 0
        if espera >= retardo and r < 1.2 - 1e-9 and (espera - retardo) % paso_t == 0:
            r += 0.0125                            # una toma: 1,25 %
    return serie

serie = tomas()
for t in (9, 10, 40, 100, 200):
    _, r, va, vm = serie[t]
    print(t, round(r, 4), round(va, 3), round(vm, 3))
```

```text
9 1.05 0.951 0.998
10 1.05 0.725 0.761
40 1.0625 0.717 0.762
100 1.1375 0.672 0.764
200 1.2 0.635 0.762
```

![Tensiones de media (azul) y de alta (amarilla) frente al tiempo, de 0 a 200 segundos. Hasta los 10 segundos están en 0,998 y 0,951 p.u. Al perder una línea caen a 0,761 y 0,725. Desde los 40 segundos el cambiador sube una toma cada 10 segundos, de 1,05 a 1,20: la de media apenas se mueve, entre 0,761 y 0,764, y la de alta baja a escalones hasta 0,635. Una línea discontinua marca 0,98 p.u., el límite inferior de la banda del regulador, que la media nunca alcanza.](figures/23-tap-collapse.svg "Cada toma intenta subir la media tensión y lo que consigue es hundir la de transporte")

Tras perder la línea, la carga a 1 p.u. pide más de lo que cabe (con `E` = 1,1 y `X` = 0,75, la nariz está en 0,58 p.u.). El regulador sube tomas, pero la media apenas cambia, de 0,761 a 0,764 y de vuelta a 0,762: la carga equivalente ha pasado la nariz y cada toma la lleva más allá. La de transporte, en cambio, cae de 0,725 a 0,635 y arrastra a las demás cargas y a los generadores cercanos, que llegan a su límite de excitación. Así se desarrollaron varios colapsos históricos, al ritmo de los retardos de los reguladores; por eso hay esquemas que **bloquean las tomas** cuando la tensión de transporte cae por debajo de un umbral.

## Sobretensiones: el lado del que nadie se acordaba

El 28 de abril de 2025, a mediodía, con poca demanda neta, las líneas de 400 kV iban poco cargadas y generaban reactiva (por debajo de su potencia natural, capítulo 6). Lo que importa aquí es **quién regula**. Un generador síncrono con consigna de tensión es un nudo PV: absorbe la reactiva que haga falta para sujetar su tensión. Una planta que trabaja a **factor de potencia fijo** es un nudo PQ: no responde a la tensión. Si cambias unos por otros, la red pierde rigidez:

```python
def subida_v5(g3_regula, dq=50.0):
    """Cuánto sube N5 (en %) al inyectar dq Mvar en ese nudo."""
    tension = []
    for q in (0.0, dq):
        net = red_referencia()
        if not g3_regula:                # G3 a factor de potencia 1: deja de ser un nudo PV
            net.gen.loc[1, "in_service"] = False
            pp.create_sgen(net, net.gen.bus[1], p_mw=150, q_mvar=0)
        pp.create_sgen(net, 4, p_mw=0, q_mvar=q)
        pp.runpp(net, numba=False)
        tension.append(net.res_bus.vm_pu[4])
    return round(100 * (tension[1] - tension[0]), 2)

print(subida_v5(True), subida_v5(False))  # => 2.68 5.13
```

Con G3 regulando su tensión, 50 Mvar en N5 la suben un 2,7 %; con G3 a factor de potencia fijo, casi el doble, un 5,1 %. La regla rápida `ΔV ≈ ΔQ / Scc` del capítulo 13 da el orden de magnitud: la potencia de cortocircuito de N5 es √3·220 kV·3,682 kA ≈ 1403 MVA, y 50/1403 son un 3,6 %. Quitar fuentes que regulan sube la sensibilidad de la tensión a todo lo que mueva la reactiva: el flujo por las líneas, un parque que cambia su producción, una reactancia que se maniobra.

El informe final de ENTSO-E (20 de marzo de 2026) describe esa fragilidad: según sus simulaciones, la tensión del sistema español era sensible a cualquier variación (intercambios, flujos entre transporte y distribución, generación). Entre los factores que señala: las renovables trabajaban a factor de potencia fijo; las reactancias en derivación se maniobraban a mano; la reactiva de varios generadores convencionales no siguió su consigna, porque el marco no especificaba un comportamiento dinámico; y la red de 400 kV española se opera con un rango de tensión más amplio que en otros países de la UE, con poco margen hasta unas protecciones de sobretensión que, en muchos casos, no se ajustaban a los requisitos. Desde las 12:32:57, cada disparo por sobretensión quitó absorción de reactiva y subió más la tensión, y el panel concluye que el plan de defensa, por diseño, no podía interrumpir esa cascada. Es la imagen especular del colapso por tensión baja: una realimentación positiva entre la tensión y quién la sostiene.

## Pequeña señal: linealizar la ecuación de oscilación

La segunda familia de problemas aparece sin ninguna perturbación grande. Alrededor de un punto de equilibrio, la ecuación de oscilación del capítulo 20 se puede linealizar: si el ángulo se separa `Δδ`, la potencia eléctrica cambia `Ks·Δδ`, con el **coeficiente de sincronización** `Ks = dPe/dδ = Pmáx·cos δ0`. Queda un oscilador de segundo orden:

```text
(2H/ωs)·Δδ'' + (D/ωs)·Δδ' + Ks·Δδ = 0     →     λ = −D/(4H) ± j·√(ωs·Ks/(2H) − (D/4H)²)
```

Con la máquina contra el nudo infinito del capítulo 20 (`H` = 4 s, 50 Hz, `E'` = 1,0668 p.u., 0,70 p.u. de reactancia total antes de la falta y 0,8 p.u. de potencia):

```python
WS, H = 2 * math.pi * 50, 4.0
PMAX = 1.0668 / 0.70
D0 = math.asin(0.8 / PMAX)
KS = PMAX * math.cos(D0)

def modo(d_amort):
    sigma = -d_amort / (4 * H)
    wd = math.sqrt(WS * KS / (2 * H) - sigma**2)
    return complex(sigma, wd)

lam0, lam3 = modo(0.0), modo(3.0)
print(round(KS, 3), round(lam0.imag / (2 * math.pi), 3), round(-lam3.real / abs(lam3), 3))  # => 1.297 1.136 0.026
```

El modo electromecánico de esta máquina está en 1,14 Hz, y el `D` = 3 que el capítulo 20 usó para amortiguar le da un **factor de amortiguamiento** `ζ` de solo 0,026 (la parte real cambiada de signo dividida por el módulo del autovalor, como en el capítulo 9 de *Señales y control*).

Las oscilaciones de 1 a 2 Hz de un generador contra el resto del sistema son **modos locales**, con poco amortiguamiento natural. Y hay un equipo que, sin querer, se lo puede quitar.

## El regulador de tensión resta amortiguamiento

El modelo clásico supone `E'` constante. En una máquina real, `E'` (proporcional al flujo del rotor) cambia con la corriente del estator con una constante de tiempo de segundos (`T'do`), y el regulador de tensión (AVR) la mueve a través de la tensión de excitación `Efd`. El modelo de un eje añade esas dos ecuaciones, con las reactancias `Xd` y `Xq` del capítulo 17 de *Máquinas eléctricas y accionamientos*; con `R` = 0 y una reactancia externa `Xe`:

```text
id = (E'q − Vb·cos δ) / (X'd + Xe)        iq = Vb·sen δ / (Xq + Xe)
Pe = E'q·iq + (Xq − X'd)·id·iq
T'do·dE'q/dt = Efd − E'q − (Xd − X'd)·id
TA·dEfd/dt  = −(Efd − Efd0) + KA·(1 − Vt + upss)
```

El regulador es una ganancia `KA` con un retraso `TA`; `upss` es la señal del estabilizador. Los parámetros son valores típicos de un turboalternador, no de una máquina concreta (`Xd` = 1,8, `Xq` = 1,7, `T'do` = 8 s, `TA` = 50 ms), con el punto de funcionamiento del capítulo 20.

```python
import cmath

P, XD1, XE, VB = 0.8, 0.30, 0.40, 1.0
XD, XQ, TD0, TA = 1.8, 1.7, 8.0, 0.05

vt = cmath.rect(1.0, math.asin(P * XE / 1.0))
i0 = (vt - VB) / (1j * XE)
delta0 = cmath.phase(vt + 1j * XQ * i0)               # posición del eje q
giro = cmath.exp(-1j * (delta0 - math.pi / 2))        # de la red a los ejes d-q del rotor
id0 = (i0 * giro).real
eqp0 = (vt * giro).imag + XD1 * id0
efd0 = eqp0 + (XD - XD1) * id0

def red_dq(d, eqp):
    i_d = (eqp - VB * math.cos(d)) / (XD1 + XE)
    i_q = VB * math.sin(d) / (XQ + XE)
    pe = eqp * i_q + (XQ - XD1) * i_d * i_q
    return i_d, pe, math.hypot(XQ * i_q, eqp - XD1 * i_d)

print(round(math.degrees(delta0), 2), [round(v, 4) for v in red_dq(delta0, eqp0)[1:]])  # => 66.69 [0.8, 1.0]
```

El eje q va a 66,7° del nudo infinito (el modelo clásico daba 31,7°, pero medía otra cosa: el ángulo de `E'`), y la comprobación devuelve los 0,8 p.u. y 1 p.u. de partida. Para linealizar no hace falta derivar a mano: la matriz de estado sale con diferencias centradas, y sus autovalores, con el polinomio característico (Faddeev-LeVerrier) y sus raíces (Durand-Kerner, que las busca todas a la vez).

```python
def jacobiana(f, x0, h=1e-6):
    columnas = []
    for j in range(len(x0)):
        xp, xm = list(x0), list(x0)
        xp[j] += h
        xm[j] -= h
        columnas.append([(a - b) / (2 * h) for a, b in zip(f(xp), f(xm))])
    return [list(fila) for fila in zip(*columnas)]

def polinomio(a):
    """Coeficientes [1, c1, …, cn] de det(λI − A)."""
    n = len(a)
    m = [[0.0] * n for _ in range(n)]
    c = [1.0]
    for k in range(1, n + 1):
        m = [[sum(a[i][l] * m[l][j] for l in range(n)) + (c[-1] if i == j else 0.0)
              for j in range(n)] for i in range(n)]
        c.append(-sum(sum(a[i][l] * m[l][i] for l in range(n)) for i in range(n)) / k)
    return c

def raices(c, vueltas=2000):
    n = len(c) - 1
    z = [10 * (0.4 + 0.9j) ** k for k in range(n)]
    for _ in range(vueltas):
        for i in range(n):
            valor = sum(coef * z[i] ** (n - k) for k, coef in enumerate(c))
            den = 1
            for j in range(n):
                if j != i:
                    den *= z[i] - z[j]
            z[i] -= valor / den
    return z
```

El modelo, con los dos estados del estabilizador ya puestos (un filtro paso alto, el *washout*, y un adelanto de fase), que con `k_pss` = 0 no hacen nada:

```python
def maquina(ka, k_pss=0.0, tw=2.0, t1=0.15, t2=0.03):
    def f(x):
        d, w, eqp, efd, xw, xl = x
        i_d, pe, v = red_dq(d, eqp)
        y = k_pss * w / WS - xw                   # washout: deja pasar las variaciones de velocidad
        u = t1 / t2 * y + xl                      # adelanto de fase
        return [w, WS / (2 * H) * (P - pe), (efd - eqp - (XD - XD1) * i_d) / TD0,
                (-(efd - efd0) + ka * (1.0 - v + u)) / TA, y / tw, ((1 - t1 / t2) * y - xl) / t2]
    return f, [delta0, 0.0, eqp0, efd0, 0.0, 0.0]

def modo_electromecanico(ka, k_pss=0.0):
    f, x0 = maquina(ka, k_pss)
    candidatos = [z for z in raices(polinomio(jacobiana(f, x0))) if z.imag > 0.1]
    return min(candidatos, key=lambda z: abs(z.imag - lam0.imag))

for ka in (0, 50, 100, 200):
    z = modo_electromecanico(ka)
    print(ka, round(z.real, 3), round(z.imag / (2 * math.pi), 2))
```

```text
0 -0.141 1.07
50 -0.047 1.06
100 0.048 1.06
200 0.115 1.08
```

Sin regulador (`KA` = 0), el flujo del rotor amortigua algo la oscilación de 1,07 Hz. Con un regulador rápido el amortiguamiento baja, y con `KA` = 100 la parte real pasa a positiva: la máquina oscila sola, cada vez más, sin que haya pasado nada. Es el resultado clásico de De Mello y Concordia (1969): el regulador rápido ayuda en la primera oscilación tras una falta, pero con la máquina cargada y una red externa débil su par eléctrico en fase con la velocidad tiene el signo cambiado.

## El estabilizador (PSS)

La solución no es quitar el regulador, sino añadirle par en fase con la velocidad. El **estabilizador del sistema de potencia** (PSS) toma la velocidad, le quita la componente lenta con un paso alto (para no tocar la tensión en régimen permanente), compensa con un adelanto de fase el retraso del regulador y del flujo del rotor, y la suma a la consigna de tensión:

```python
z = modo_electromecanico(200, k_pss=5.0)
print(round(z.real, 3), round(z.imag / (2 * math.pi), 2), round(-z.real / abs(z), 3))  # => -1.389 1.05 0.206
```

Con la misma ganancia `KA` = 200, el estabilizador lleva el modo de +0,115 a −1,389: un amortiguamiento del 20,6 %, cuando un criterio habitual en los estudios es un mínimo del 5 % para los modos electromecánicos.

![Plano complejo con la parte real del autovalor en horizontal, de −1,6 a 0,4 s⁻¹, y la imaginaria en vertical, de 6 a 7 rad/s. Cuatro puntos azules unidos muestran el modo electromecánico al subir la ganancia del regulador: KA = 0 en −0,141, KA = 50 en −0,047, KA = 100 en +0,048 y KA = 200 en +0,115, ya a la derecha del eje imaginario, en la zona inestable sombreada. Un punto amarillo en −1,389 marca KA = 200 con el estabilizador. Una recta discontinua desde el origen marca un amortiguamiento del 5 %.](figures/23-avr-pss-eigenvalues.svg "El regulador de tensión empuja el modo hacia la derecha; el estabilizador lo trae de vuelta")

El estabilizador no hace nada en régimen permanente: actúa sobre oscilaciones. Su ausencia aparece en el informe de ENTSO-E: el 28 de abril había grandes grupos sin estabilizador en servicio, y el amortiguamiento de los instalados fue insuficiente.

## Modos locales e interárea: la red de 9 nudos

Con varias máquinas, linealizar las potencias del capítulo 21 da una matriz de coeficientes de sincronización `Sij = ∂Pe,i/∂δj`, y `n` máquinas tienen `n − 1` modos de oscilación (falta el giro de todos los ángulos a la vez, que no cambia nada). Con la matriz reducida publicada para la red de Anderson y Fouad (capítulo 21), los ángulos relativos a G1 dan un sistema de 2×2 que se resuelve con la fórmula de segundo grado, y cada vector propio da la **forma del modo**, quién oscila contra quién:

```python
YR = [[0.8455 - 2.9883j, 0.2871 + 1.5129j, 0.2096 + 1.2256j],
      [0.2871 + 1.5129j, 0.4200 - 2.7239j, 0.2133 + 1.0879j],
      [0.2096 + 1.2256j, 0.2133 + 1.0879j, 0.2770 - 2.3681j]]
EM = [1.0566, 1.0502, 1.0170]
DELTA = [math.radians(a) for a in (2.27, 19.73, 13.17)]
H9, W60 = [23.64, 6.40, 3.01], 2 * math.pi * 60

s = [[0.0] * 3 for _ in range(3)]
for i in range(3):
    for j in range(3):
        if i != j:
            dij = DELTA[i] - DELTA[j]
            s[i][j] = EM[i] * EM[j] * (YR[i][j].real * math.sin(dij) - YR[i][j].imag * math.cos(dij))
    s[i][i] = -sum(s[i][j] for j in range(3) if j != i)

a = [[-W60 / (2 * H9[i]) * s[i][j] for j in range(3)] for i in range(3)]
b = [[a[k][m] - a[0][m] for m in (1, 2)] for k in (1, 2)]
traza, det = b[0][0] + b[1][1], b[0][0] * b[1][1] - b[0][1] * b[1][0]
raiz = math.sqrt(traza**2 / 4 - det)
w2 = [-(traza / 2 + raiz), -(traza / 2 - raiz)]          # ω² de cada modo

for w in w2:                     # forma del modo: el vector propio, normalizado

    x1, x2 = 1.0, (-w - b[0][0]) / b[0][1]
    d1 = -(a[0][1] * x1 + a[0][2] * x2) / w   # primera fila de a (suma cero), con μ = −ω²
    forma = [d1, d1 + x1, d1 + x2]
    mayor = max(forma, key=abs)
    print(round(math.sqrt(w) / (2 * math.pi), 2), [round(v / mayor, 2) for v in forma])
```

```text
1.38 [-0.38, 1.0, 0.57]
2.13 [-0.04, -0.31, 1.0]
```

![Dos diagramas de barras con la amplitud relativa del ángulo de cada generador en cada modo. Modo de 1,38 Hz: G1 −0,38, G2 1,00 y G3 0,57. Modo de 2,13 Hz: G1 −0,04, G2 −0,31 y G3 1,00.](figures/23-nine-bus-modes.svg "Los dos modos de la red de 9 nudos: G2 y G3 juntos contra G1, y G3 contra G2")

En el modo de 1,38 Hz, G2 y G3 oscilan juntos contra G1, que se mueve menos porque tiene casi cuatro veces más inercia: el mismo reparto de la pérdida de sincronismo del capítulo 21. En el de 2,13 Hz, G3, la más ligera, oscila contra G2.

Los **modos interárea** son la versión continental del primero: grupos enteros de centrales oscilando contra otros grupos a través de interconexiones largas. Con inercias enormes y acoplamientos débiles, `√(ωs·Ks/2H)` sale entre 0,1 y 0,8 Hz; según el informe de ENTSO-E, la Península Ibérica participa históricamente en modos continentales de 0,15 a 0,2 Hz. El 28 de abril hubo dos episodios: entre las 12:03 y las 12:08, una oscilación de 0,63 Hz que el panel clasifica como **forzada** e impulsada por un convertidor (una planta con inversores cerca del nudo de mayor amplitud), no un modo natural del sistema; y entre las 12:19 y las 12:22, una oscilación interárea de 0,2 Hz, el modo Este-Centro-Oeste de Europa continental. Entre las condiciones que la facilitaron, el panel cita un ángulo de transporte de unos 80° entre Carmona y Santa Llogaia, líneas fuera de servicio, la falta de estabilizadores en algunos grupos grandes y el amortiguamiento insuficiente de los instaladosLas medidas de operación que amortiguaron ese segundo episodio (reducir la exportación a Francia, acoplar líneas internas en el sur de España y cambiar el modo de funcionamiento del enlace de corriente continua con Francia) funcionaron, pero por su naturaleza subieron la tensión del sistema ibérico. A las 12:32:00, la red de 400 kV estaba por debajo de 420 kV y sin oscilaciones apreciables; un minuto después, el sistema había caído.

## Con el ordenador

Calcula el margen de carga de la red de referencia con cada línea fuera de servicio, sin límites de reactiva y con el límite de G3, como porcentaje de carga adicional sobre la actual. Antes de ejecutarlo, apuesta cuál es la contingencia peor.

```python
tabla = {}
for linea in ("L12", "L13", "L24", "L34", "L35", "L45"):
    tabla[linea] = [round(100 * (margen(linea, lim) - 1)) for lim in (False, True)]
print(tabla)
```

```text
{'L12': [19, -9], 'L13': [68, 36], 'L24': [114, 64], 'L34': [73, 51], 'L35': [95, 60], 'L45': [116, 73]}
```

La peor es L12, la que lleva 214 MW de N1 a N2 (capítulo 10): sin ella, la red solo admite un 19 % más de carga, y con G3 limitada el margen es **negativo**: con la carga actual no hay punto de funcionamiento. El capítulo 10 vio N2 a 0,80 p.u. con L12 abierta, pero sin límites; ese caso pide a G3 238 Mvar, casi el doble de lo que puede dar. Un estudio N-1 que no respete los límites de los generadores da por segura una contingencia que en realidad colapsa la red.

## Avería

Un compañero ha programado Newton-Raphson para el circuito de dos nudos (`E` = 1, `X` = 0,5, 0,5 p.u. con factor de potencia 1) y le sale una tensión de 0,259 p.u. con casi 2 p.u. de corriente. Su código converge:

```python
def desajuste(p, v, th):
    """Potencia que entrega la red en el nudo de la carga, más lo que consume la carga."""
    vc = cmath.rect(v, th)
    s = vc * ((vc - 1) / 0.5j).conjugate()             # E = 1∠0, X = 0,5
    return s.real + p, s.imag

def newton_dos_nudos(p, v, th, vueltas=30, h=1e-7):
    for _ in range(vueltas):
        f1, f2 = desajuste(p, v, th)
        a11, a21 = [(g - f) / h for g, f in zip(desajuste(p, v + h, th), (f1, f2))]
        a12, a22 = [(g - f) / h for g, f in zip(desajuste(p, v, th + h), (f1, f2))]
        det = a11 * a22 - a12 * a21
        v, th = v - (a22 * f1 - a12 * f2) / det, th - (a11 * f2 - a21 * f1) / det
    error = sum(abs(e) for e in desajuste(p, v, th))
    return round(v, 4), round(abs((cmath.rect(v, th) - 1) / 0.5j), 3), error < 1e-9

print(newton_dos_nudos(0.5, 0.3, -1.0))  # => (0.2588, 1.932, True)
```

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El código está bien y la solución también cumple las ecuaciones: es la **rama de abajo** de la curva PV, la segunda raíz de la bicuadrada. Newton converge a la solución más cercana al punto de arranque, y el compañero arrancó con 0,3 p.u. y −57°. Desde el arranque plano (1 p.u. y 0°) llega a la buena:

```python
print(newton_dos_nudos(0.5, 1.0, 0.0))  # => (0.9659, 0.518, True)
```

La de abajo da la misma potencia con casi cuatro veces más corriente, en un punto inestable. Se reconoce por una tensión muy baja con carga moderada y un ángulo grande (75° frente a 15°). En una red grande, un flujo de cargas mal inicializado (o reiniciado desde un caso muy cargado) puede acabar en una solución de tensiones bajas que no existe en la práctica: por eso se arranca desde el perfil plano o desde un caso base sano.
</details>

## Resumen

- La potencia que cabe por una reactancia tiene un máximo, la **nariz** de la curva PV, donde el jacobiano es singular; con dos nudos, `Pmáx = E²·cos φ / (2X·(1 + sen φ))`.
- La rama inferior es inestable con cargas de potencia constante; con mucha compensación, la nariz llega a tensiones de aspecto normal.
- Los **límites de reactiva** reducen mucho el **margen de carga** (de 2,17 a 1,74 en la red de referencia); un N-1 sin ellos puede dar por buena una contingencia que colapsa la red.
- Los **cambiadores de tomas** restauran la carga; pasada la nariz, cada toma hunde la tensión de transporte sin subir la de media. Por eso se bloquean en emergencia.
- La **sobretensión** también desestabiliza: sin generadores que regulen tensión (factor de potencia fijo), la tensión es más sensible a la reactiva (`ΔV ≈ ΔQ/Scc`). El 28 de abril de 2025 fue una cascada de disparos por sobretensión.
- Linealizando la ecuación de oscilación salen los **modos electromecánicos**: `ωn = √(ωs·Ks/2H)`, de 1 a 2 Hz los locales y de 0,1 a 0,8 Hz los interárea.
- Un **regulador de tensión** rápido puede volver negativo el amortiguamiento; el **estabilizador (PSS)** añade par en fase con la velocidad y lo recupera.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con el circuito de dos nudos (`E` = 1, `X` = 0,5), una carga de factor de potencia 0,95 inductivo consume 0,6 p.u. Le conectas un condensador que compensa toda su reactiva. ¿Cuánto sube su tensión y cuánto sube el margen hasta la nariz? ¿Qué dice eso de la tensión como indicador de seguridad?</summary>

Sin compensar, la nariz está en 0,724 p.u.; con factor de potencia 1, en 1,0. La tensión con 0,6 p.u.:

```python
t = math.tan(math.acos(0.95))
v_sin, v_con = tensiones(0.6, t)[0], tensiones(0.6, 0.0)[0]
print(round(v_sin, 3), round(v_con, 3), round(0.724 / 0.6 - 1, 3), round(1.0 / 0.6 - 1, 3))  # => 0.806 0.949 0.207 0.667
```

La tensión sube de 0,806 a 0,949 p.u. y el margen pasa del 21 % al 67 %: compensar la reactiva de la carga es la mejor medida que hay contra el colapso por tensión baja. Pero con la carga compensada al 90 % de su nueva nariz (0,9 p.u.) la tensión es de 0,85, más alta que la del caso sin compensar al 83 % de la suya: si solo se vigilan tensiones, la compensación esconde lo cerca que está el límite. Por eso se calculan y vigilan márgenes.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Qué amortiguamiento `D` habría que poner en el modelo clásico de la máquina contra el nudo infinito para que el modo electromecánico tenga un amortiguamiento del 5 %? ¿Y con el doble de inercia?</summary>

De `λ = −D/(4H) ± j·ωd`, el amortiguamiento es `ζ = (D/4H)/ωn`, con `ωn = √(ωs·Ks/2H)`, así que `D = 4H·ζ·ωn`:

```python
def d_para(zeta, h):
    wn = math.sqrt(WS * KS / (2 * h))
    return 4 * h * zeta * wn

print(round(d_para(0.05, 4.0), 2), round(d_para(0.05, 8.0), 2))  # => 5.71 8.07
```

Con `H` = 4 s hacen falta 5,71 p.u., casi el doble de los 3 que usó el capítulo 20 (que daban un 2,6 %, como viste). Con el doble de inercia, la frecuencia baja en `√2` y hace falta `√2` veces más `D`: una máquina más pesada oscila más despacio, pero cuesta más frenarla. Los modos interárea mueven inercias enormes, y por eso cuesta tanto amortiguarlos.
</details>

<details class="ej" markdown="1">
<summary>3. Un script generado con IA calcula el margen de carga de una red subiendo la carga hasta que Newton-Raphson no converge en un número fijo de iteraciones, y presenta el último valor que convergió como «la potencia máxima». Mídelo en el caso de dos nudos con factor de potencia 1, donde la nariz exacta es 1,0 p.u., con 5 y con 10 iteraciones como límite. ¿Cuánto se equivoca?</summary>

Con el Newton de la avería, comprobando si converge en `vueltas` iteraciones desde el arranque plano:

```python
def converge(p, vueltas):
    try:
        return newton_dos_nudos(p, 1.0, 0.0, vueltas)[2]
    except (ZeroDivisionError, OverflowError):
        return False

def ultimo(vueltas):
    lo, hi = 0.5, 1.0
    for _ in range(30):
        medio = (lo + hi) / 2
        lo, hi = (medio, hi) if converge(medio, vueltas) else (lo, medio)
    return lo

print(round(ultimo(5), 3), round(ultimo(10), 3))  # => 0.887 1.0
```

Con 5 iteraciones, el script diría que la red aguanta 0,887 p.u.: un 11 % menos de lo que aguanta. Con 10 acierta en las tres cifras. Cerca de la nariz el jacobiano es casi singular y Newton pierde su convergencia cuadrática: con un límite corto, confunde «converge despacio» con «no hay solución». En una red grande, además, la falta de convergencia puede venir de un dato mal, un mal arranque o un límite que oscila entre PV y PQ. «No converge» es un síntoma, no una prueba de que no haya solución; un flujo de continuación sigue la curva hasta la nariz y la rodea.
</details>
