# Potencia activa y reactiva en la red

En el capítulo 1 viste dos patrones en el flujo de cargas de la red de referencia: los ángulos bajaban hacia las cargas y la tensión bajaba en el nudo que más reactiva consumía. No es casualidad. En una red de transporte, la potencia activa viaja de donde el ángulo de la tensión va adelantado a donde va retrasado, y la reactiva, de donde la tensión es más alta a donde es más baja. Son las dos reglas con las que piensa cualquier operador, y salen de una sola cuenta con dos nudos y una reactancia.

En el capítulo 24 de *Circuitos* viste la potencia activa, reactiva y aparente de una carga, y en el 4 de *Máquinas eléctricas y accionamientos*, la potencia trifásica. En el 17 de *Máquinas*, la curva potencia-ángulo de un alternador contra la red. Aquí lo llevas a la red: la potencia que pasa **por una línea** entre dos nudos con tensiones dadas. Al terminar sabrás por qué P va con el ángulo y Q con la tensión, cuándo deja de cumplirse (en las redes de distribución), cuánto cuesta transportar reactiva y por qué se compensa cerca de donde se consume.

## La potencia compleja y su convenio de signos

Con fasores eficaces, la **potencia compleja** que entra en un elemento por un par de bornes es S = V·I*, donde I* es el conjugado de la corriente. Su parte real es la potencia activa P y la imaginaria, la reactiva Q. El conjugado no es un adorno: hace que S dependa solo del desfase entre V e I, y no de la referencia de ángulos que hayas elegido.

```python
import cmath
import math

def potencia(v, i):
    """Potencia compleja S = V·I* (con V e I en las mismas unidades: V y A, o por unidad)."""
    return v * i.conjugate()

v = cmath.rect(230, 0)
i = cmath.rect(10, math.radians(-30))          # corriente retrasada 30°: carga inductiva
s = potencia(v, i)
print(round(s.real, 1), round(s.imag, 1))  # => 1991.9 1150.0
giro = cmath.rect(1, math.radians(77))          # otra referencia de ángulos: gira los dos fasores
print(round(abs(potencia(v * giro, i * giro) - s), 9))  # => 0.0
```

Una carga inductiva (corriente retrasada) **consume** reactiva: Q > 0 con el convenio de carga. Un condensador la **genera**: Q < 0. En redes de potencia se usan dos convenios a la vez, y casi todos los errores de signo vienen de mezclarlos:

- **Convenio de carga** (el de las cargas y el de pandapower en `res_load` y `res_line`): P y Q positivas son lo que el elemento **consume** o lo que **sale** de un nudo hacia una línea.
- **Convenio de generador** (el de los generadores, en `res_gen`): P y Q positivas son lo que el elemento **entrega** a la red.

En el capítulo 1, `res_gen` daba 122,88 Mvar para G1: G1 entrega reactiva, está sobreexcitado (capítulo 17 de *Máquinas*). Y la tabla `res_bus` da la potencia neta de cada nudo con convenio de carga, así que para G1 sale −307,78 MW.

En trifásica equilibrada, S = 3·Vf·If* = √3·U·I* (con U la tensión de línea y el ángulo de la de fase). En **por unidad** (capítulo 3) desaparecen el 3 y el √3 y queda S = V·I*, como en monofásica. Por eso este capítulo trabaja en por unidad: las fórmulas son las de un circuito de una fase y valen para la trifásica equilibrada.

## Dos nudos unidos por una reactancia

Toma dos nudos con tensiones V1 = V1∠δ1 y V2 = V2∠δ2, unidos por una línea que, de momento, es solo una reactancia X: en transporte, la reactancia de una línea es unas siete veces su resistencia, así que no es mala primera aproximación. La corriente de 1 a 2 es I = (V1 − V2)/(jX) y la potencia que sale del nudo 1 hacia la línea, S12 = V1·I*.

![A la izquierda, esquema de dos nudos: el nudo 1 con tensión V1 con ángulo delta 1 y el nudo 2 con tensión V2 con ángulo delta 2, unidos por una reactancia jX; una flecha indica la potencia S12 igual a P12 más jQ12 que sale del nudo 1 hacia la línea. A la derecha, el diagrama fasorial: V2 horizontal, V1 adelantado un ángulo delta, y la caída jX por I que une la punta de V2 con la de V1; la corriente I, perpendicular a esa caída, va retrasada 90 grados respecto a ella.](figures/02-two-bus.svg "Dos nudos y una reactancia: la caída jX·I une las puntas de los dos fasores")

Desarrollando con δ = δ1 − δ2 (el ángulo de V1 respecto a V2) salen las dos fórmulas del capítulo:

**P12 = V1·V2·sen δ / X**

**Q12 = (V1² − V1·V2·cos δ) / X**

Compruébalas contra la cuenta compleja directa:

```python
def flujo(v1, v2, z):
    """Potencia compleja que sale del nudo 1 hacia el 2 por una impedancia serie z (p.u.)."""
    i = (v1 - v2) / z
    return v1 * i.conjugate()

def flujo_formulas(v1, v2, delta, x):
    """P12 y Q12 con las fórmulas de la línea sin resistencia."""
    p = v1 * v2 * math.sin(delta) / x
    q = (v1 ** 2 - v1 * v2 * math.cos(delta)) / x
    return complex(p, q)

V1, V2, DELTA, X = 1.0, 1.0, math.radians(10), 0.1
s12 = flujo(cmath.rect(V1, DELTA), cmath.rect(V2, 0), 1j * X)
print(round(s12.real, 4), round(s12.imag, 4))  # => 1.7365 0.1519
print(abs(s12 - flujo_formulas(V1, V2, DELTA, X)) < 1e-12)  # => True
s21 = flujo(cmath.rect(V2, 0), cmath.rect(V1, DELTA), 1j * X)
print(round(s21.real, 4), round(s21.imag, 4))  # => -1.7365 0.1519
```

Con las dos tensiones iguales en módulo y 10° de diferencia, pasan 1,74 p.u. de activa del nudo 1 al 2: lo que sale de 1 llega a 2 (P21 = −P12), porque la reactancia no consume activa. La reactiva no se comporta igual: **los dos extremos** dan 0,15 p.u. a la línea. Esos 0,30 p.u. son lo que consume la reactancia, X·I²: una línea cargada consume reactiva, y la tienen que poner los nudos de los dos lados.

## La curva potencia-ángulo

La fórmula de P es la misma curva potencia-ángulo del alternador contra la red (capítulo 17 de *Máquinas*): allí la reactancia era la síncrona de la máquina y aquí es la de la línea, pero la física es idéntica. Su máximo, con δ = 90°, es V1·V2/X: la **potencia máxima** que puede pasar por la línea con esas tensiones, por mucho que se pida. Pasar de 90° no da más potencia sino menos, y el sistema pierde el sincronismo (capítulo 20).

![Gráfica de la potencia activa P12 y la reactiva Q12 que salen del nudo 1, en por unidad, frente al ángulo delta entre 0 y 180 grados, con V1 igual a V2 igual a 1 por unidad y X igual a 0,1 por unidad. P12 es una senoide que sube desde cero, llega a su máximo de 10 por unidad a 90 grados y vuelve a cero a 180. Q12 empieza en cero, crece despacio al principio, vale 10 a 90 grados y 20 a 180. Una banda sombreada marca la zona de funcionamiento normal, por debajo de unos 30 grados, donde P crece casi en línea recta con el ángulo y Q es pequeña.](figures/02-power-angle.svg "P y Q frente al ángulo: en la zona de trabajo, P casi proporcional a δ y Q casi nula")

```python
p_max = V1 * V2 / X
print(p_max)  # => 10.0
for grados in (5, 10, 20, 30, 60, 90):
    s = flujo_formulas(V1, V2, math.radians(grados), X)
    print(grados, round(s.real, 3), round(s.imag, 3), round(s.real / p_max, 3))
```

```text
5 0.872 0.038 0.087
10 1.736 0.152 0.174
20 3.42 0.603 0.342
30 5.0 1.34 0.5
60 8.66 5.0 0.866
90 10.0 10.0 1.0
```

Las redes se explotan muy lejos del máximo. Una línea de transporte suele trabajar con pocos grados entre sus extremos; en la red de referencia, L12, la más cargada, tiene 5,8° (−3,90° en N1 frente a −9,68° en N2). Lejos del máximo hay dos ventajas: el sistema aguanta perturbaciones sin perder el sincronismo, y la reactiva que consume la línea es pequeña. Fíjate en la tabla: a 30°, la línea ya consume 1,34 p.u. de reactiva en cada extremo para pasar 5 p.u. de activa.

## Por qué P va con el ángulo y Q con la tensión

Con δ pequeño, sen δ ≈ δ y cos δ ≈ 1. Las dos fórmulas se simplifican:

**P12 ≈ V1·V2·δ / X**  y  **Q12 ≈ V1·(V1 − V2) / X**

La activa depende del **ángulo**, y la reactiva de la **diferencia de módulos**. Para verlo sin aproximaciones, calcula las derivadas (con una diferencia finita) en el punto de antes:

```python
def s_de(v1, delta, v2=1.0, x=0.1):
    return flujo(cmath.rect(v1, delta), cmath.rect(v2, 0), 1j * x)

h = 1e-6
s0 = s_de(1.0, DELTA)
dS_ddelta = (s_de(1.0, DELTA + h) - s0) / h
dS_dV = (s_de(1.0 + h, DELTA) - s0) / h
print(round(dS_ddelta.real, 2), round(dS_dV.real, 2))  # => 9.85 1.74
print(round(dS_ddelta.imag, 2), round(dS_dV.imag, 2))  # => 1.74 10.15
```

Un radián de ángulo mueve P casi diez unidades y Q menos de dos; una unidad de tensión mueve Q diez y P menos de dos. Las sensibilidades **cruzadas** (P con la tensión, Q con el ángulo) son unas seis veces menores que las **directas**. Este desacoplamiento tiene consecuencias por todo el libro:

- **Para mover potencia activa, se mueve el ángulo.** Un generador que quiere entregar más acelera un poco su rotor respecto a la red, su ángulo se adelanta y la potencia sale. Es la base del control de frecuencia (capítulo 22).
- **Para sostener la tensión, se mueve reactiva.** Si un nudo tiene la tensión baja, hay que inyectarle reactiva allí (un condensador, la excitación de un generador, un STATCOM) o consumir menos. Es el control de tensión del capítulo 11.
- **Los algoritmos lo aprovechan.** El jacobiano del flujo de cargas (capítulo 9) es casi diagonal por bloques, y el flujo de cargas desacoplado rápido y el flujo en continua (capítulo 10) se basan en ignorar las sensibilidades cruzadas.

La fórmula aproximada de la activa es, además, lineal en los ángulos si las tensiones se toman como 1: P12 ≈ (δ1 − δ2)/X. Es la ley de Ohm de la potencia activa, con el ángulo como «tensión» y la reactancia como «resistencia». Sobre ella se construye el flujo de cargas en continua (capítulo 10), que usan los mercados eléctricos (capítulo 27) por ser lineal.

## Cuando la línea tiene resistencia

En distribución, la aproximación de antes se rompe. Con una impedancia Z = R + jX, la caída de tensión de un nudo que inyecta S = P + jQ hacia otro es, en primera aproximación:

**ΔV ≈ (R·P + X·Q) / V**  (la parte en fase con la tensión, la que cambia el módulo)

**V·Δδ ≈ (X·P − R·Q) / V**  (la parte en cuadratura, la que cambia el ángulo)

![Dos diagramas fasoriales de la caída de tensión en una impedancia R más jX con la misma corriente I, en fase con la tensión del extremo receptor V2, es decir, transportando solo potencia activa. Arriba, una línea de transporte con R/X igual a 0,15: la caída R por I, corta y en la dirección de V2, y la caída jX por I, larga y perpendicular, llevan de la punta de V2 a la de V1; V1 queda girado respecto a V2 y apenas más largo, y una nota indica que la diferencia de módulos es 0,063 por unidad. Abajo, un alimentador de media tensión con R/X cercano a 0,9: la caída R por I es casi tan larga como la jX por I, y V1 queda bastante más largo que V2, con una diferencia de módulos de 0,247 por unidad: la potencia activa cambia el módulo de la tensión.](figures/02-drop-phasors.svg "La misma corriente, dos redes: con R ≪ X la caída gira el fasor; con R ≈ X también lo alarga")

El cociente R/X decide si la activa mueve la tensión. En la red de referencia de transporte, r/x = 0,06/0,40 = 0,15. En el alimentador de media tensión de referencia de este libro (capítulos 17 y 25–28: tramos aéreos de 0,35 + j0,38 Ω/km), R/X = 0,92. Y en los cables de baja tensión la resistencia suele superar a la reactancia. Para ver qué significa, calcula la tensión exacta del final de una línea que inyecta potencia hacia un nudo de tensión fija, con una iteración sencilla (es el método de Gauss-Seidel del capítulo 9, con un solo nudo):

```python
def tension_final(v1, s2, z, iteraciones=30):
    """Tensión del nudo 2 que inyecta s2 hacia el nudo 1 (tensión v1 fija) por una impedancia z."""
    v2 = v1
    for _ in range(iteraciones):
        v2 = v1 + z * (s2 / v2).conjugate()
    return v2

# Transporte: L12 de la red de referencia en p.u. (base 100 MVA y 220 kV: Zb = 484 Ω).
z_at = complex(0.06 * 60, 0.40 * 60) / 484
print(round(abs(tension_final(1.0, 1.0, z_at)), 4))  # => 1.0062
print(round(abs(tension_final(1.0, 1j, z_at)), 4))  # => 1.0473
# Media tensión: 12 km del alimentador de referencia (base 10 MVA y 20 kV: Zb = 40 Ω).
z_mt = complex(0.35 * 12, 0.38 * 12) / 40
print(round(abs(tension_final(1.0, 0.4, z_mt)), 4))  # => 1.0394
```

En transporte, inyectar 100 MW (1 p.u.) por L12 sube la tensión del extremo solo un 0,6 %; inyectar 100 Mvar la sube un 4,7 %. La regla «Q va con la tensión» se cumple. En media tensión, una planta fotovoltaica de 4 MW (0,4 p.u. en base 10 MVA) al final de 12 km de alimentador **sube la tensión casi un 4 %** sin inyectar nada de reactiva. Es el gran problema de la fotovoltaica distribuida y del autoconsumo: en las horas de sol, la tensión de los alimentadores rurales sube, a veces por encima de los límites, y ese es a menudo el factor que limita cuánta generación se puede conectar (la capacidad de acogida del capítulo 28).

La fórmula también dice cómo combatirlo: si la planta **absorbe** reactiva (Q < 0), el término X·Q resta al R·P.

```python
q_absorbida = -0.4 * math.tan(math.acos(0.95))      # cos φ = 0,95, absorbiendo reactiva
print(round(q_absorbida, 4))  # => -0.1315
print(round(abs(tension_final(1.0, complex(0.4, q_absorbida), z_mt)), 4))  # => 1.0247
print(round(z_mt.real * 0.4 + z_mt.imag * q_absorbida, 4))  # => 0.027
```

Con factor de potencia 0,95 absorbiendo, la subida baja del 3,9 % al 2,5 %, y la aproximación (R·P + X·Q)/V = 0,027 lo predice bien. Es lo que hacen las curvas Q(V) que exigen los códigos de red a los inversores (capítulo 25): absorber reactiva cuando la tensión sube. Con R/X cerca de 1 hace falta mucha reactiva para compensar poca activa, y esa reactiva carga el alimentador; la solución no es gratis.

## Transportar reactiva cuesta

Una línea pierde R·I², y la corriente depende de la potencia aparente, no solo de la activa: con la tensión V del extremo, I = |S|/V y las pérdidas son **R·(P² + Q²)/V²**. Cada megavar transportado ocupa sitio en el conductor y calienta la línea igual que un megavatio, sin llevar energía útil.

Con L12 de la red de referencia, que lleva 214,17 MW y 82,92 Mvar desde N1 (a 1,0225 p.u.), puedes separar lo que cuesta cada parte:

```python
R_L12 = 0.06 * 60                     # Ω
U_N1 = 220 * 1.0225                   # kV
P, Q = 214.17, 82.92                  # MW y Mvar que salen de N1 por L12
perd_total = R_L12 * (P ** 2 + Q ** 2) / U_N1 ** 2          # MW (kV² y Ω dan MW)
perd_sin_q = R_L12 * P ** 2 / U_N1 ** 2
print(round(perd_total, 2), round(perd_sin_q, 2))  # => 3.75 3.26
print(round(100 * (perd_total - perd_sin_q) / perd_total, 1))  # => 13.0
```

La cuenta aproximada da 3,75 MW (pandapower da 3,80 MW, porque la corriente no es la misma a lo largo de la línea: la capacidad toma parte en cada extremo, y la tensión no es la de N1 en toda la línea). El 13 % de esas pérdidas se debe a la reactiva. Y la reactiva no solo cuesta pérdidas: ocupa capacidad térmica, que es lo que limita cuánta activa puede pasar por una línea congestionada.

Una línea también **genera** reactiva: sus fases forman un condensador con las otras y con el suelo (capítulo 5), que entrega V²·B, con B = ωC la susceptancia total. Y la reactancia serie **consume** X·I², que crece con la carga. Hay una potencia en la que las dos se igualan, la **potencia natural** o SIL (*surge impedance loading*): con menos carga la línea genera reactiva neta y sube la tensión; con más, la consume y la hunde. Para L12:

```python
X_L12 = 0.40 * 60                                # Ω
B_L12 = 2 * math.pi * 50 * 9.0e-9 * 60           # S
q_generada = 220 ** 2 * B_L12                    # Mvar (con 220 kV en los dos extremos)

def q_consumida(p_mw):
    i_ka = p_mw / (math.sqrt(3) * 220)
    return 3 * X_L12 * i_ka ** 2                 # Mvar

zc = math.sqrt(0.40 / (2 * math.pi * 50 * 9.0e-9))
sil = 220 ** 2 / zc
print(round(q_generada, 2), round(zc), round(sil, 1))  # => 8.21 376 128.7
print(round(q_consumida(sil), 2), round(q_consumida(214), 2))  # => 8.21 22.71
```

L12, con 214 MW, está por encima de su potencia natural (129 MW) y consume unos 14,5 Mvar netos; una línea de 400 kV, con su SIL de unos cientos de megavatios, de noche y poco cargada, hace lo contrario: genera reactiva y sube la tensión, y el operador tiene que conectar reactancias o pedir a los generadores que absorban. El capítulo 6 deduce Zc y la SIL de las ecuaciones de la línea.

## Por qué la reactiva se compensa donde se consume

Si la reactiva viaja mal (consume capacidad, causa pérdidas y caídas de tensión en cada tramo), lo sensato es producirla **cerca de donde se consume**. Es lo que hacen las baterías de condensadores de las subestaciones y de las fábricas, y la razón de que las distribuidoras penalicen la energía reactiva en la factura de los grandes consumidores.

Con pandapower lo ves en la red de referencia: un condensador de 80 Mvar en N2, igual a la reactiva de C2. En pandapower, un `shunt` con `q_mvar` negativo genera reactiva (convenio de carga).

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

def resumen(net):
    pp.runpp(net, numba=False)
    perd = net.res_line.pl_mw.sum() + net.res_trafo.pl_mw.sum()
    return (round(float(net.res_bus.vm_pu.iloc[1]), 4),
            round(float(net.res_line.loading_percent.iloc[0]), 1),
            round(float(perd), 2), round(float(net.res_gen.q_mvar.sum()), 1))

base = red_referencia()
print(resumen(base))  # => (0.9696, 59.7, 7.78, 208.4)
compensada = red_referencia()
pp.create_shunt(compensada, bus=1, q_mvar=-80, p_mw=0, name="Condensador N2")
print(resumen(compensada))  # => (1.0085, 55.2, 6.85, 115.0)
```

El condensador sube N2 de 0,970 a 1,009 p.u., descarga L12 del 59,7 al 55,2 % y baja las pérdidas de 7,78 a 6,85 MW; los generadores dejan de producir 93 Mvar, más de los 80 nominales del condensador por dos razones: con la tensión más alta da algo más (su reactiva va con V²: 80 · 1,0085² ≈ 81 Mvar), y las líneas, con menos corriente, consumen menos reactiva en su reactancia. Ese es el negocio de la compensación: sin mover ni un megavatio de activa, la red queda más holgada, con mejor tensión y menos pérdidas. El capítulo 11 trata en serio dónde, cuánto y con qué compensar.

## Con el ordenador

Dos comprobaciones para fiarte de las fórmulas, y una para ver dónde dejan de valer.

Primero, una red de dos nudos en pandapower, con una línea sin resistencia ni capacidad de X = 0,1 p.u. La forma práctica de comprobar la fórmula es al revés de como la escribiste: fija N1 como nudo de referencia a 1,0 p.u. y 0°, y en N2 pon un generador que consuma la P12 que da la fórmula para 10° (potencia negativa) y mantenga la tensión a 1,0 p.u. Si la fórmula está bien, el ángulo de N2 tiene que salir −10°.

```python
dos = pp.create_empty_network(sn_mva=100, f_hz=50)
na = pp.create_bus(dos, 220)
nb = pp.create_bus(dos, 220)
x_ohm = 0.1 * 220 ** 2 / 100                        # X = 0,1 p.u. en ohmios
pp.create_line_from_parameters(dos, na, nb, 1, r_ohm_per_km=0, x_ohm_per_km=x_ohm,
                               c_nf_per_km=0, max_i_ka=2)
pp.create_ext_grid(dos, na, vm_pu=1.0, va_degree=0)
p12 = flujo_formulas(1.0, 1.0, math.radians(10), 0.1)
pp.create_gen(dos, nb, p_mw=-100 * p12.real, vm_pu=1.0)     # consume P12 y fija |V2| = 1
pp.runpp(dos, numba=False)
print(round(dos.res_bus.va_degree.iloc[1], 4))  # => -10.0
print(round(dos.res_line.q_from_mvar.iloc[0], 2), round(dos.res_line.q_to_mvar.iloc[0], 2))  # => 15.19 15.19
```

El ángulo sale −10° exactos, y la reactiva que entra en la línea por cada extremo, 15,19 Mvar (0,1519 p.u.), como la fórmula. pandapower da `q_to_mvar` con el convenio de lo que sale del nudo hacia la línea: positiva en los dos lados, porque los dos extremos dan reactiva a la línea.

Segundo, la aproximación sobre la red de verdad. Con las tensiones del flujo de cargas del capítulo 1, aplica la fórmula sin resistencia a L12 y compárala con lo que da pandapower:

```python
base = red_referencia()
pp.runpp(base, numba=False)
vs = [cmath.rect(m, math.radians(g)) for m, g in zip(base.res_bus.vm_pu, base.res_bus.va_degree)]
x_pu = 0.40 * 60 / 484
delta = cmath.phase(vs[0]) - cmath.phase(vs[1])
p_aprox = 100 * abs(vs[0]) * abs(vs[1]) * math.sin(delta) / x_pu
q_aprox = 100 * abs(vs[0]) * (abs(vs[0]) - abs(vs[1])) / x_pu
print(round(math.degrees(delta), 2), round(p_aprox, 1), round(q_aprox, 1))  # => 5.77 201.1 109.2
print(round(base.res_line.p_from_mw.iloc[0], 1), round(base.res_line.q_from_mvar.iloc[0], 1))  # => 214.2 82.9
```

La activa se queda un 6 % corta (201 frente a 214 MW) y la reactiva se pasa un 32 % (109 frente a 83 Mvar). Las dos diferencias tienen la misma causa: la resistencia, que con r/x = 0,15 hace que la activa también tire de la tensión y la reactiva del ángulo (las fórmulas con R del apartado anterior); y en la reactiva, además, los 4,3 Mvar que genera la mitad de la capacidad de la línea en N1. Las fórmulas sin resistencia sirven para **razonar**: qué sube si cambio qué, por qué un nudo tiene la tensión baja. Para **calcular**, un flujo de cargas completo, que es lo que harás en los capítulos 8 y 9.

## Avería

Un script de análisis de medidas calcula la potencia de cada carga a partir de los fasores de tensión y corriente que da un analizador. Para un motor (carga inductiva) con V = 230∠0° V e I = 10∠−30° A, el script da P = 1991,9 W y Q = −1150 var, y la persona que lo revisa concluye que el motor «genera reactiva» y propone retirar el banco de condensadores del cuadro. ¿Qué está mal?

<details class="ej" markdown="1">
<summary>Solución</summary>

Un motor de inducción consume reactiva siempre (capítulo 13 de *Máquinas*): Q tiene que salir positiva con el convenio de carga. El script calcula S = V·I, **sin conjugar** la corriente:

```python
mal = v * i                      # sin conjugado
print(round(mal.real, 1), round(mal.imag, 1))  # => 1991.9 -1150.0
print(round(abs(potencia(v, i)), 1), round(abs(mal), 1))  # => 2300.0 2300.0
```

Con V a 0°, el producto sin conjugar da la misma P y la misma |S|, y solo el signo de Q cambia; por eso el error pasa desapercibido en las pruebas que solo miran la potencia activa o la aparente. Peor aún: con otra referencia de ángulos (por ejemplo, la tensión de otra fase), el producto sin conjugar daría también una P equivocada, porque V·I depende de la suma de los ángulos y no de su diferencia. La regla para revisar código de potencias: busca el `.conjugate()` (o `np.conj`) en la corriente, y prueba el código con una carga cuyo signo de Q conozcas y con la referencia de ángulos girada. Y no se retira el banco de condensadores.
</details>

## Resumen

- La potencia compleja es S = V·I*; con el convenio de carga, una carga inductiva consume reactiva (Q > 0). Los generadores usan el convenio contrario: comprueba siempre cuál usa cada tabla.
- Entre dos nudos unidos por una reactancia, **P12 = V1·V2·sen δ / X** y **Q12 = (V1² − V1·V2·cos δ)/X**. La activa máxima es V1·V2/X, con δ = 90°.
- Con δ pequeño, **P va con el ángulo y Q con la diferencia de módulos**: las sensibilidades cruzadas son mucho menores que las directas. Es la base del control de frecuencia y de tensión, y de los métodos desacoplados y del flujo en continua.
- Con resistencia, la caída de tensión es ΔV ≈ (R·P + X·Q)/V. En distribución (R/X cerca de 1 o mayor) la activa inyectada sube la tensión: es el límite de la fotovoltaica distribuida, que se combate absorbiendo reactiva.
- Transportar reactiva cuesta pérdidas (R·(P² + Q²)/V²) y capacidad. Una línea genera V²·B y consume X·I²; se igualan en la **potencia natural** (SIL), 129 MW para las líneas de 220 kV de la red de referencia.
- La reactiva se compensa cerca de donde se consume: 80 Mvar en N2 suben su tensión de 0,970 a 1,009 p.u. y bajan las pérdidas de 7,78 a 6,85 MW.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Dos nudos a 1,0 p.u. están unidos por una reactancia de 0,25 p.u. ¿Qué ángulo hace falta para pasar 1,5 p.u. de activa? ¿Cuánta reactiva consume la línea en total?</summary>

De P = V1·V2·sen δ / X: sen δ = P·X/(V1·V2) = 0,375.

```python
delta = math.asin(1.5 * 0.25 / (1.0 * 1.0))
print(round(math.degrees(delta), 2))  # => 22.02
s12 = flujo(cmath.rect(1.0, delta), 1.0, 0.25j)
s21 = flujo(1.0, cmath.rect(1.0, delta), 0.25j)
print(round(s12.real, 4), round((s12 + s21).imag, 4))  # => 1.5 0.5838
i = abs((cmath.rect(1.0, delta) - 1.0) / 0.25j)
print(round(0.25 * i ** 2, 4))  # => 0.5838
```

Hacen falta 22°, y la línea consume 0,584 p.u. de reactiva, repartidos a partes iguales entre los dos extremos porque sus tensiones son iguales. Es lo mismo que X·I²: la reactiva que «desaparece» en la línea es la que almacena su campo magnético en cada ciclo. Con 1,5 p.u. de activa, la línea consume casi un 40 % de esa cifra en reactiva: con reactancias grandes (líneas largas), la reactiva que piden crece deprisa con la carga.
</details>

<details class="ej" markdown="1">
<summary>2. En la red de referencia, ¿qué es más eficaz para subir la tensión de N2: reducir la activa de C2 en 40 MW o su reactiva en 40 Mvar? Compruébalo con pandapower y explícalo con las sensibilidades.</summary>

```python
def v_n2(dp, dq):
    net = red_referencia()
    net.load.loc[net.load.name == "C2", ["p_mw", "q_mvar"]] = [200 - dp, 80 - dq]
    pp.runpp(net, numba=False)
    return round(net.res_bus.vm_pu.iloc[1], 4)

print(v_n2(0, 0), v_n2(40, 0), v_n2(0, 40))  # => 0.9696 0.9744 0.9891
```

Quitar 40 MW sube N2 de 0,9696 a 0,9744 (0,48 puntos); quitar 40 Mvar la sube a 0,9891 (1,95 puntos), cuatro veces más. Es lo que dicen las sensibilidades: en transporte, con R/X = 0,15, la tensión depende sobre todo de la reactiva. La activa no es inútil (con r/x = 0,15, R·P sigue siendo una parte de la caída), pero cada megavar pesa unas cuatro veces más que cada megavatio en este nudo. Por eso, para corregir la tensión de N2, la solución es reactiva local (el condensador del texto), no recortar consumo.
</details>

<details class="ej" markdown="1">
<summary>3. Un vecino con 10 kW de autoconsumo al final de una línea de baja tensión de 300 m (cable con 0,2 Ω/km de resistencia y 0,08 Ω/km de reactancia por fase) se queja de que su inversor se desconecta a mediodía por sobretensión. Estima la subida de tensión con la fórmula aproximada, en trifásica a 400 V, y di qué haría falta para bajarla un 1 % con reactiva.</summary>

En trifásica, con U la tensión de línea, la subida relativa es ΔU/U ≈ (R·P + X·Q)/U², con R y X por fase y P y Q totales:

```python
R = 0.2 * 0.3
X = 0.08 * 0.3
U = 400.0
P = 10e3
subida = R * P / U ** 2
print(round(100 * subida, 2))  # => 0.38
q_para_1 = -(0.01 * U ** 2) / X
print(round(q_para_1 / 1e3, 1))  # => -66.7
```

El inversor de 10 kW, solo, sube la tensión un 0,38 %: no explica la desconexión. Lo que la explica es que la tensión ya llega alta a mediodía desde el transformador (la media tensión también sube con la fotovoltaica de otros, y el transformador de distribución tiene las tomas fijas) y que todos los tejados de la calle inyectan a la vez por el mismo cable. Y para bajar un 1 % con reactiva en este cable, con R/X = 2,5, haría falta absorber 67 kvar, casi siete veces la potencia del inversor: imposible. En baja tensión, la reactiva casi no controla la tensión; lo que ayuda es limitar la activa inyectada en los picos, un transformador con tomas en carga, o reforzar el cable. Es la versión doméstica del problema de la capacidad de acogida del capítulo 28.
</details>
