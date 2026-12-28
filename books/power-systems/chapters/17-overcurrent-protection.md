# Protección de sobreintensidad

Los capítulos 13 a 16 calculan cuánta corriente circula cuando algo se cortocircuita: miles de amperios que calientan los conductores con el cuadrado de la corriente, deforman las barras con fuerzas electrodinámicas y hunden la tensión de todos los clientes cercanos. Saber cuánto vale esa corriente no sirve de nada si nadie la corta. De eso se encargan las **protecciones**: un transformador de intensidad que mide, un relé que decide y un interruptor que abre. El problema difícil no es disparar, sino disparar **solo lo justo**: si un árbol toca la línea al final de un alimentador de 20 kV, tiene que abrir el interruptor más cercano a la falta, y no el de la subestación, que dejaría sin luz a todo el pueblo.

Este capítulo trata la protección más extendida de la media tensión, la de **sobreintensidad**: por qué el transformador de intensidad engaña al relé justo durante la falta, las curvas de tiempo inverso de la IEC 60255-151, cómo se coordinan tres relés en serie sobre el alimentador de referencia, qué aportan fusibles y reenganche, y por qué las faltas a tierra necesitan un relé propio. Necesitas las corrientes de cortocircuito de los capítulos 13 a 16 y el transformador de intensidad del capítulo 9 de *Máquinas eléctricas y accionamientos*.

## Qué se le pide a una protección

Una protección es una cadena de tres aparatos. El **transformador de intensidad** (TI) reduce la corriente de la línea a unos pocos amperios (5 A o 1 A nominales). El **relé** compara esa corriente con sus ajustes y, cuando toca, cierra un contacto. Ese contacto alimenta, desde la batería de la subestación, la bobina de disparo del **interruptor**, el único capaz de abrir un cortocircuito: separa sus contactos y apaga el arco en un paso por cero de la corriente. El **seccionador** solo abre sin carga, para dejar un tramo aislado y visible.

Cuatro exigencias, que tiran en direcciones opuestas, definen una buena protección:

- **Selectividad**: abrir solo el interruptor más cercano a la falta, el que deja sin servicio la menor parte de la red.
- **Sensibilidad**: ver la falta más débil que deba despejar, la de la corriente mínima (capítulo 16), sin confundirla con la carga.
- **Rapidez**: menos energía en el punto de falta, huecos de tensión más cortos y, en transporte, menos riesgo de perder la estabilidad (capítulo 20).
- **Fiabilidad**, con dos caras: disparar siempre que debe (obediencia) y nunca cuando no debe (seguridad).

La red se reparte en **zonas de protección**, cada una con su protección **principal**, que despeja sus faltas lo antes posible, y con la **de respaldo** de la zona de aguas arriba, que dispara más tarde si la principal o su interruptor fallan. Los relés se nombran con los números de la IEEE C37.2, que usan todos los fabricantes y que salen en este capítulo y en el siguiente: 50 es la sobreintensidad instantánea, 51 la temporizada, 50N y 51N sus versiones para faltas a tierra, 52 el interruptor, 79 el reenganchador, 21 la protección de distancia y 87 la diferencial.

## El transformador de intensidad durante una falta

El capítulo 9 de *Máquinas eléctricas y accionamientos* explica el TI en régimen permanente: su error es la corriente magnetizante, que crece con la carga conectada al secundario, y la clase de protección (5P20, por ejemplo) garantiza un error compuesto menor del 5 % hasta 20 veces la corriente nominal con la carga nominal. Lo que esa clase **no** garantiza es el comportamiento con la componente continua de la corriente de cortocircuito (capítulo 13), que es justo lo que llega en los primeros ciclos de una falta.

La razón es el flujo. La tensión del secundario es la corriente secundaria por la resistencia del circuito (devanado, cables, relé), y el flujo del núcleo es la integral de esa tensión. Una senoidal tiene integral acotada; una continua que decae con la constante de tiempo `τ = X/(ωR)` de la red, no: su integral sigue creciendo mientras dura. Con la asimetría máxima, el flujo que haría falta para no saturar es `1 + X/R` veces el de la corriente simétrica. En la barra B0 del alimentador de referencia, el capítulo 16 da Ik'' = 9,650 kA e ip = 25,756 kA; la fórmula del factor κ de la IEC 60909 se puede invertir para sacar el `R/X` que usa pandapower:

```python
import math

F = 50
W = 2 * math.pi * F
IK, IP = 9650.0, 25756.0                   # A, caso máximo en B0 (capítulo 16)
kappa = IP / (math.sqrt(2) * IK)
r_x = -math.log((kappa - 1.02) / 0.98) / 3  # de κ = 1,02 + 0,98·e^(−3R/X)
tau = 1 / (W * r_x)
print(round(kappa, 3))  # => 1.887
print(round(1 / r_x, 1))  # => 24.6
print(round(tau * 1000, 1))  # => 78.2
```

Una constante de tiempo de 78 ms y un X/R de 24,6: el flujo necesario con la asimetría completa es unas 25 veces el de régimen. Ningún TI razonable se diseña para eso; se acepta que sature y se comprueba **cuándo** satura y qué ve el relé mientras tanto. Toma un TI hipotético de 400/5 A, clase 5P20 y 30 VA, con 0,3 Ω de devanado secundario, cargado con 1,0 Ω en total (devanado, unos 100 m de cable de 2,5 mm² de ida y vuelta y el relé digital, que apenas consume). Su tensión límite es `20 · 5 A · (0,3 + 30/25) Ω = 150 V`, y de ahí sale el flujo de saturación. El modelo es el más simple que reproduce el fenómeno: rama magnetizante lineal hasta el codo y una inductancia de 2 mH, casi de aire, por encima, integrada con Euler en pasos de 20 µs.

```python
N = 80                                   # relación 400/5
R2 = 1.0                                 # Ω, todo el circuito secundario
LAMBDA_S = math.sqrt(2) * 150 / W        # V·s, flujo de pico a la tensión límite
LM, LS = LAMBDA_S / 1.0, 0.002           # H: 1 A magnetizante en el codo; 2 mH saturado


def i_magnetizante(lam):
    a = abs(lam)
    i = a / LM if a <= LAMBDA_S else LAMBDA_S / LM + (a - LAMBDA_S) / LS
    return math.copysign(i, lam)


def simular_ti(i_rms, tau, t_fin=0.1, dt=2e-5):
    """Corriente primaria con asimetría máxima; devuelve [(t, i1/N, i2)] y el instante de saturación."""
    lam, puntos, t_sat = 0.0, [], None
    for k in range(round(t_fin / dt)):
        t = k * dt
        i1 = math.sqrt(2) * i_rms * (math.exp(-t / tau) - math.cos(W * t))
        i2 = i1 / N - i_magnetizante(lam)
        lam += R2 * i2 * dt
        if t_sat is None and abs(lam) > LAMBDA_S:
            t_sat = t
        puntos.append((t, i1 / N, i2))
    return puntos, t_sat


def fundamental_rms(muestras, dt=2e-5):
    """Módulo eficaz de la componente de 50 Hz en un ciclo (la DFT del capítulo 18)."""
    s = sum(x * complex(math.cos(W * k * dt), -math.sin(W * k * dt)) for k, x in enumerate(muestras))
    return abs(s) * 2 / len(muestras) / math.sqrt(2)


puntos, t_sat = simular_ti(IK, tau)
print(round(t_sat * 1000, 1))  # => 6.9
ciclo = round(1 / F / 2e-5)
ideal = [round(fundamental_rms([p[1] for p in puntos[c * ciclo:(c + 1) * ciclo]]), 1) for c in range(5)]
real = [round(fundamental_rms([p[2] for p in puntos[c * ciclo:(c + 1) * ciclo]]), 1) for c in range(5)]
print(ideal)  # => [120.6, 120.5, 120.5, 120.5, 120.5]
print(real)  # => [101.0, 65.6, 74.2, 83.9, 92.7]
```

El TI satura a los 6,9 ms, antes de medio ciclo. La corriente secundaria ideal tiene una componente de 50 Hz de 120,6 A eficaces en cada ciclo; la real se queda en 101 A en el primero, cae a 65,6 A en el segundo (un 54 % de la verdadera) y se recupera poco a poco, a medida que la continua se extingue y el núcleo sale de la saturación.

![Gráfica de la corriente frente al tiempo durante los primeros 100 ms de un cortocircuito de 9,65 kA con asimetría máxima en la barra B0, vista desde el secundario de un TI de 400/5 A. La curva discontinua es la corriente primaria dividida por la relación (120,6 A eficaces): empieza en cero, sube hasta unos 320 A de pico en el primer ciclo porque la componente continua la desplaza hacia arriba, y sus picos bajan ciclo a ciclo, hasta unos 225 A a los 90 ms, según decae esa continua con 78 ms. La curva continua es la corriente secundaria real: sigue a la ideal hasta unos 250 A, a los 7 ms; ahí el núcleo satura y la corriente cae bruscamente, cruza el cero y baja hasta unos −95 A, mientras la ideal aún es positiva. En el segundo ciclo solo llega a 90 A de pico, en el tercero a 140 A, en el cuarto a 180 A y en el quinto a 205 A: cada ciclo satura más tarde y la forma de onda se parece más a la ideal.](figures/17-ct-saturation.svg "Un TI de 400/5 A 5P20 satura a los 7 ms con la asimetría máxima: el relé ve solo trozos de la corriente")

Un relé temporizado que tarda medio segundo apenas lo nota: para entonces el TI ya ha salido de la saturación. Un instantáneo ajustado cerca de la corriente de falta puede no arrancar en los primeros ciclos, y una diferencial (capítulo 18), que compara dos TI que saturan de forma distinta, ve una diferencia que no existe. Por eso hay clases de TI para régimen transitorio (TPX, TPY y TPZ de la IEC 61869-2) y los relés digitales detectan la saturación por la forma de onda. Con remanencia en el núcleo, la saturación llega aún antes.

## Las curvas de tiempo inverso

Un relé de **tiempo definido** dispara cuando la corriente supera su ajuste y lo mantiene durante un tiempo fijo. Es fácil de entender, pero coordina mal en un alimentador largo: el relé de cabecera tiene que esperar lo mismo para una falta junto a la subestación, con 9,6 kA, que para una al final, con 1,3 kA, aunque la primera sea mucho más dañina. Un relé de **tiempo inverso** (IDMT, *inverse definite minimum time*) dispara antes cuanto mayor es la corriente, como un fusible o como el calentamiento de un conductor, que crece con el cuadrado de la corriente.

La IEC 60255-151 define esas curvas con una sola fórmula. Con `M = I/Is` (la corriente dividida por el **ajuste de arranque** `Is`) y el **multiplicador de tiempo** `TMS`, que desplaza la curva arriba o abajo sin cambiar su forma:

`t = TMS · k / (M^α − 1)`

Las tres curvas más usadas tienen estas constantes, que repiten los manuales de los fabricantes de relés (los de ABB y Schneider Electric, por ejemplo; la norma es de pago):

| Curva | k | α |
|---|---|---|
| Normal inversa (NI) | 0,14 | 0,02 |
| Muy inversa (VI) | 13,5 | 1 |
| Extremadamente inversa (EI) | 80 | 2 |

```python
CURVAS = {"NI": (0.14, 0.02), "VI": (13.5, 1.0), "EI": (80.0, 2.0)}


def t_iec(i, i_s, tms, curva="NI"):
    """Tiempo de disparo (s) de la IEC 60255-151; infinito si la corriente no supera el arranque."""
    k, alfa = CURVAS[curva]
    m = i / i_s
    return math.inf if m <= 1 else tms * k / (m**alfa - 1)


print([round(t_iec(2, 1, 1, c), 2) for c in CURVAS])  # => [10.03, 13.5, 26.67]
print([round(t_iec(10, 1, 1, c), 2) for c in CURVAS])  # => [2.97, 1.5, 0.81]
print(round(t_iec(20, 1, 1, "NI") / t_iec(2, 1, 1, "NI"), 3))  # => 0.226
print(round(t_iec(20, 1, 1, "EI") / t_iec(2, 1, 1, "EI"), 3))  # => 0.008
```

Con TMS = 1 y el doble del arranque, las tres tardan 10,03 s, 13,5 s y 26,67 s, los mismos valores que las tablas de los fabricantes. La diferencia está en la pendiente. Pasar de 2 a 20 veces el arranque divide el tiempo de la normal inversa por algo más de cuatro (0,226) y el de la extremadamente inversa por más de cien (0,008). Para M grande, la VI se comporta como `1/I` y la EI como `1/I²`, es decir, como un `I²·t` constante: la misma ley que la fusión de un fusible o el calentamiento de un cable, y por eso la EI es la que mejor se coordina con fusibles. La NI, casi plana, conviene cuando la corriente de falta cambia poco a lo largo de la zona (porque domina la impedancia de la fuente); la VI y la EI, cuando cae mucho con la distancia, como en este alimentador.

![Gráfica doble logarítmica del tiempo de disparo frente al múltiplo de la corriente de arranque, de 1 a 30 veces, con TMS = 1 y el tiempo de 0,1 a 1000 s. Tres curvas que bajan de izquierda a derecha: la normal inversa, la más plana, pasa por 73 s a 1,1 veces, 10 s a 2 veces y 2,3 s a 20 veces; la muy inversa, una recta de pendiente −1 para corrientes altas, por 135 s, 13,5 s y 0,71 s; la extremadamente inversa, de pendiente −2, por 381 s, 26,7 s y 0,2 s. Entre 3 y 5 veces el arranque se cruzan: por encima, la extremadamente inversa es la más rápida y la normal inversa la más lenta; por debajo, al revés.](figures/17-iec-curves.svg "Las tres curvas de la IEC 60255-151 con TMS = 1: misma fórmula, distinta pendiente")

Además del elemento temporizado (51), casi todos los relés de sobreintensidad llevan un **elemento instantáneo** (50): si la corriente supera un segundo ajuste, mucho más alto, disparan sin retardo intencionado. Sirve para despejar deprisa las faltas cercanas, las de corriente más alta, y obliga a ajustarlo con cuidado para que no alcance más allá de su zona.

## Coordinar el alimentador de referencia

El alimentador de 20 kV de referencia sale de la barra B0 de la subestación (transformador de 132/20 kV y 40 MVA) y recorre seis tramos aéreos de 2 km hasta B6. Tiene tres protecciones en serie: **R0**, en la llegada del transformador a la barra (protege la barra y respalda la salida); **R1**, en la cabecera del alimentador, y **R2**, un reenganchador a mitad de camino, en B3, que protege el tramo B3–B6.

![Esquema unifilar vertical del alimentador de referencia. Arriba, la red de 132 kV (Scc entre 2000 y 3000 MVA) alimenta el transformador de 132/20 kV y 40 MVA, Dyn11, con el neutro de 20 kV a tierra por una reactancia de 25,4 Ω. Debajo, un interruptor y un TI que alimenta el relé R0 (funciones 51 y 51N) llegan a la barra B0. De B0 sale el alimentador por otro interruptor con su TI y el relé R1 (50, 51 y 51N, destacado) y baja por los nudos B1 a B6, separados por tramos de 2 km, cada uno con una flecha de carga de 0,4 MW. Justo debajo de B3, a la salida hacia B4, hay un tercer interruptor, el reenganchador, con su TI y el relé R2 (51, 51N y 79). A la derecha de cada nudo, la corriente de falta trifásica máxima: 9,65 kA en B0, 5,75 en B1, 3,99 en B2, 3,03 en B3, 2,44 en B4, 2,04 en B5 y 1,75 kA en B6.](figures/17-feeder-relays.svg "Tres relés en serie sobre el alimentador de referencia")

Las corrientes de falta son las del capítulo 16, con el mismo modelo de pandapower (el neutro de 20 kV, a tierra por una reactancia de 25,4 Ω, como lo fija el capítulo 15):

```python
import warnings

warnings.filterwarnings("ignore")
import pandapower as pp
import pandapower.shortcircuit as sc


def alimentador(xn=25.4):
    net = pp.create_empty_network(sn_mva=10, f_hz=50)
    at = pp.create_bus(net, 132, name="AT", geodata=(-1, 0))
    b0 = pp.create_bus(net, 20, name="B0", geodata=(0, 0))
    pp.create_ext_grid(net, at, vm_pu=1.0, s_sc_max_mva=3000, rx_max=0.1, s_sc_min_mva=2000,
                       rx_min=0.1, x0x_max=1.0, r0x0_max=0.1, x0x_min=1.0, r0x0_min=0.1)
    pp.create_transformer_from_parameters(
        net, at, b0, sn_mva=40, vn_hv_kv=132, vn_lv_kv=20, vk_percent=12, vkr_percent=0.4,
        pfe_kw=20, i0_percent=0.1, shift_degree=330, vector_group="Dyn", tap_side="hv",
        tap_neutral=0, tap_min=-10, tap_max=10, tap_step_percent=1.0, tap_pos=0, vk0_percent=12,
        vkr0_percent=0.4, mag0_percent=100, mag0_rx=0, si0_hv_partial=0.9, xn_ohm=xn)
    anterior = b0
    for k in range(1, 7):
        bk = pp.create_bus(net, 20, name=f"B{k}", geodata=(k, 0))
        pp.create_line_from_parameters(
            net, anterior, bk, 2.0, r_ohm_per_km=0.35, x_ohm_per_km=0.38, c_nf_per_km=10,
            max_i_ka=0.3, r0_ohm_per_km=0.5, x0_ohm_per_km=1.5, c0_nf_per_km=5, endtemp_degree=80)
        pp.create_load(net, bk, p_mw=0.4, q_mvar=0.13, name=f"C{k}")
        anterior = bk
    return net


def faltas(net, caso, tipo):
    sc.calc_sc(net, case=caso, fault=tipo)
    return [round(i * 1000) for i in net.res_bus_sc.ikss_ka.iloc[1:]]   # A, de B0 a B6


net = alimentador()
I3MAX = faltas(net, "max", "3ph")
I2MIN = faltas(net, "min", "2ph")
I1MAX = faltas(net, "max", "1ph")
I1MIN = faltas(net, "min", "1ph")
print(I3MAX)  # => [9650, 5753, 3987, 3031, 2439, 2039, 1751]
print(I2MIN)  # => [7145, 4257, 2918, 2202, 1763, 1468, 1257]
print(I1MAX)  # => [476, 450, 427, 405, 386, 368, 352]
pp.runpp(net, numba=False)
print(round(net.res_line.i_ka.iloc[0] * 1000))  # => 74
```

La corriente de carga en la cabecera es de 74 A; la falta más débil que hay que ver es la bifásica del caso mínimo al final, 1257 A en B6, y la más fuerte, la trifásica máxima junto a la subestación, 9650 A. Las faltas a tierra se quedan en unos cientos de amperios, porque la reactancia del neutro las limita: se tratan aparte, al final.

### El ajuste de arranque

El arranque `Is` tiene que quedar por encima de la máxima corriente de carga que el tramo pueda llevar (con margen para las puntas y para la reposición del relé) y por debajo de la mínima corriente de falta que debe ver, con margen otra vez. Aquí se toman 1,2 veces la corriente máxima de cada elemento protegido: la de la línea (300 A) para R1, la del transformador (1155 A a 20 kV) para R0, y para R2, que protege un tramo que lleva la mitad de la carga, 200 A. Sus sensibilidades, la falta mínima de su zona dividida por el arranque:

```python
IS = {"R0": 1400, "R1": 360, "R2": 200}       # A primarios
print(round(I2MIN[6] / IS["R2"], 2))  # => 6.29
print(round(I2MIN[6] / IS["R1"], 2))  # => 3.49
print(round(I2MIN[6] / IS["R0"], 2), round(I2MIN[3] / IS["R0"], 2))  # => 0.9 1.57
```

R2 ve la falta mínima de B6 con 6,3 veces su arranque y R1, que debe respaldarla, con 3,5. R0 no la ve: 0,9 veces su arranque. La llegada del transformador respalda la barra y el principio de las salidas, no el final de un alimentador largo; ese respaldo, si se quiere, lo da el fallo de interruptor (una lógica que, si el interruptor de R1 no abre, dispara los de la barra) y no la sobreintensidad de R0.

### Los tiempos

El relé de aguas arriba tiene que esperar al de abajo más un **margen de coordinación** que cubra la apertura del interruptor de abajo, los errores de relés y TI y una seguridad. La guía de aplicación de GE Vernova (GET-8398), siguiendo la IEEE 242, da entre 0,3 y 0,4 s para relés en serie, y 0,25 s como aceptable entre relés digitales bien ajustados; aquí se usan 0,3 s. El primer punto donde hay que comprobarlo es la **corriente máxima que ven los dos**: una falta trifásica justo después de R2, que en el modelo es la falta en B3 (3031 A).

El reparto se hace de abajo arriba. R2 se ajusta muy rápido: TMS = 0,05, porque no tiene ningún relé aguas abajo con el que coordinar (los fusibles, más abajo, se tratan aparte). R1 tiene que tardar 0,3 s más que R2 a 3031 A. Su instantáneo (50) se ajusta a 1,3 veces la falta máxima en B3, para que nunca vea más allá de R2. Y R0 tiene que respetar a R1 en el peor punto, que es la corriente justo por debajo del instantáneo de R1, donde R1 aún dispara por su curva:

```python
CTI = 0.3                          # s, margen de coordinación


def tms_minimo(t_objetivo, i, i_s, curva="NI"):
    """TMS más pequeño, en pasos de 0,01, que da al menos t_objetivo con la corriente i."""
    return math.ceil(t_objetivo / t_iec(i, i_s, 1.0, curva) * 100) / 100


TMS = {"R2": 0.05}
t_r2 = t_iec(I3MAX[3], IS["R2"], TMS["R2"])
TMS["R1"] = tms_minimo(t_r2 + CTI, I3MAX[3], IS["R1"])
I50_R1 = round(1.3 * I3MAX[3])
t_r1 = t_iec(I50_R1, IS["R1"], TMS["R1"])
TMS["R0"] = tms_minimo(t_r1 + CTI, I50_R1, IS["R0"])
print(round(t_r2, 3), TMS["R1"], I50_R1)  # => 0.125 0.14 3940
print(round(t_r1, 3), TMS["R0"])  # => 0.4 0.11
print(round(t_iec(I3MAX[0], IS["R0"], TMS["R0"]), 3))  # => 0.391
```

R2 despeja la falta máxima de su zona en 0,125 s; R1, como respaldo, la despejaría en 0,45 s. El instantáneo de R1 queda en 3940 A: cubre la falta trifásica máxima hasta pasado B1 (5753 A) pero no llega a B2 (3987 A, por los pelos) ni, en el caso mínimo, más allá del primer tramo. R0 queda con TMS = 0,11 y despeja una falta en la propia barra B0 en 0,39 s.

![Curvas tiempo-corriente de los tres relés en papel doble logarítmico, con la corriente primaria de 100 A a 20 kA y el tiempo de 0,01 a 10 s. R2 (normal inversa, arranque 200 A, TMS 0,05) es la curva más baja y a la izquierda; R1 (normal inversa, arranque 360 A, TMS 0,14) queda por encima y cae verticalmente a 0,05 s en 3940 A, su instantáneo; R0 (normal inversa, arranque 1400 A, TMS 0,11) es la más alta y a la derecha. Unas líneas verticales discontinuas marcan las faltas trifásicas máximas en B3 (3031 A), B0 (9650 A) y la bifásica mínima en B6 (1257 A). A 3031 A, R2 tarda 0,125 s y R1 0,45 s; justo por debajo de 3940 A, R1 tarda 0,40 s y R0 0,70 s.](figures/17-coordination.svg "Coordinación de R0, R1 y R2: cada curva deja 0,3 s a la de abajo donde las dos ven la misma falta")

pandapower tiene un módulo `protection` con un relé de sobreintensidad (`OCRelay`) que, dados el interruptor, el arranque y el TMS, calcula el tiempo de disparo con la corriente de cortocircuito que cruza ese interruptor. Sirve para contrastar las cuentas de R1 y R2 con una falta en B4:

```python
import logging

import pandas as pd
from pandapower.protection.protection_devices.ocrelay import OCRelay
from pandapower.protection.run_protection import calculate_protection_times

logging.getLogger("pandapower").setLevel(logging.ERROR)
net = alimentador()
pp.create_switch(net, 1, 0, et="l")      # interruptor de R1: en B0, a la salida de la línea B0-B1
pp.create_switch(net, 4, 3, et="l")      # el de R2: en B3, a la salida de la línea B3-B4
ajustes = pd.DataFrame({"switch_id": [0, 1], "tms": [TMS["R1"], TMS["R2"]], "t_grade": [0.0, 0.0]})
arranques = pd.DataFrame({"switch_id": [0, 1], "I_s": [IS["R1"] / 1000, IS["R2"] / 1000]})
for interruptor in (0, 1):
    OCRelay(net, interruptor, "IDMT", ajustes, pickup_current_manual=arranques)
sc.calc_sc(net, bus=5, case="max", branch_results=True)     # falta en B4
tiempos = calculate_protection_times(net).trip_melt_time_s.tolist()
i_b4 = I3MAX[4]
print([round(t, 3) for t in tiempos])  # => [0.502, 0.136]
print(round(t_iec(i_b4, IS["R1"], TMS["R1"]), 3), round(t_iec(i_b4, IS["R2"], TMS["R2"]), 3))  # => 0.502 0.136
```

Con una falta en B4 (2439 A), pandapower y la fórmula dan lo mismo: 0,136 s para R2 y 0,502 s para R1. pandapower necesita las coordenadas de los nudos (`geodata`) aunque no dibuje nada, y por eso las lleva `alimentador()`.

## Fusibles

Los centros de transformación de 20 kV a 400 V que cuelgan de cada nudo no llevan interruptor ni relé, sino **fusibles** de media tensión: un hilo calibrado que se funde con el calor de la corriente (en los limitadores, la arena que lo rodea apaga el arco antes de que la corriente llegue a su pico). Lo que funde el hilo es la energía `I²·t`, así que su característica se parece a una EI; el fabricante da la curva de **prearco** y la de **despeje total**.

El despeje total del fusible tiene que quedar por debajo de la curva del relé de aguas arriba, con margen, en todo el rango de faltas que vea el fusible. Como el fusible no se ajusta (solo se elige su calibre), se adapta el relé, y por eso los relés que respaldan fusibles usan la EI. Además, el fusible no se repone y funde solo su fase: un transformador puede quedar alimentado a dos fases.

## Reenganche

La mayoría de las faltas de una línea aérea son **pasajeras**: una rama, un pájaro, el arco de un rayo que contornea un aislador. Si el interruptor abre, el arco se apaga; al volver a cerrar, la línea suele quedar sana. El **reenganchador** (79) automatiza eso: tras un disparo, espera un **tiempo muerto**, vuelve a cerrar y, si la falta sigue, dispara de nuevo; tras un número de intentos configurado, se queda abierto (**bloqueo**) y la falta pasa a ser permanente. En los cables subterráneos no se reengancha, porque una falta en un cable rompe su aislamiento y no se repara sola.

Con fusibles hay dos filosofías. Para **salvar el fusible** (*fuse saving*), el primer disparo del reenganchador es más rápido que el fusible, de modo que una falta pasajera se despeja sin fundirlo; los siguientes son lentos y dejan actuar al fusible. Con **fusible primero**, el reenganchador siempre espera: menos cortes breves para todos y más cortes largos para los del ramal. Elige la distribuidora, según lo que pesen los cortes breves en sus indicadores de calidad de servicio.

## Faltas a tierra: el 51N

Las faltas fase-tierra son las más frecuentes en una línea aérea y, en esta red, las más débiles: entre 318 y 476 A, porque la reactancia del neutro las limita (capítulo 15). El relé de fase de R1, con su arranque de 360 A, ni siquiera vería las del final. Hace falta un relé que mida otra cosa: la **corriente residual** `3·I0 = Ia + Ib + Ic`, que vale cero con carga equilibrada y con faltas entre fases, y que en una falta a tierra es la propia corriente de falta. Se obtiene sumando los secundarios de los tres TI de fase (la conexión de Holmgreen) o con un TI toroidal que abraza los tres conductores; en la llegada del transformador, R0 la mide con un TI en el neutro, junto a la reactancia.

Como no lleva carga, el arranque del **51N** puede ser muy bajo: lo limitan el desequilibrio de las cargas, la residual falsa que dan los errores de los TI y la corriente capacitiva que la línea aporta a las faltas de otras salidas. Aquí se ajustan 20 A en R2, 40 A en R1 y 60 A en R0, y se coordinan igual que los de fase, con la falta máxima en B3 para el par R2–R1 y en B0 para R1–R0:

```python
ISN = {"R0": 60, "R1": 40, "R2": 20}
TMSN = {"R2": 0.05}
TMSN["R1"] = tms_minimo(t_iec(I1MAX[3], ISN["R2"], 0.05) + CTI, I1MAX[3], ISN["R1"])
TMSN["R0"] = tms_minimo(t_iec(I1MAX[0], ISN["R1"], TMSN["R1"]) + CTI, I1MAX[0], ISN["R0"])
print(TMSN)  # => {'R2': 0.05, 'R1': 0.14, 'R0': 0.21}

for rf in (0, 50, 100, 200):
    sc.calc_sc(net, case="min", fault="1ph", r_fault_ohm=rf)
    print(rf, round(net.res_bus_sc.ikss_ka.iloc[7] * 1000))
```

```text
0 318
50 174
100 103
200 55
```

La segunda parte enseña el límite real del 51N: la **resistencia de falta**. Una falta franca en B6 da 318 A, pero un conductor caído sobre terreno seco puede tener cientos de ohmios de resistencia de contacto; con 200 Ω la corriente baja a 55 A, que R2 aún ve (20 A de arranque) y R1, como respaldo, apenas (40 A). Las faltas muy resistivas, de unos pocos amperios, quedan por debajo de cualquier 51N y necesitan funciones específicas.

Las distribuidoras ponen además un límite por seguridad de las personas: las tensiones de paso y de contacto alrededor de los apoyos dependen de la corriente a tierra y de lo que dura. Las especificaciones de i-DE (MT 2.03.20, tabla 2) piden, para redes de hasta 20 kV, que el producto de la corriente de falta a tierra por el tiempo de despeje no pase de 400 A·s. Con estos ajustes, R1 despeja una falta franca a la salida de B0 (476 A) en 0,39 s, es decir, unos 184 A·s más lo que tarde el interruptor: dentro del límite con holgura.

## Con el ordenador

Un programa de protecciones recorre **todas** las faltas (cada nudo, cada tipo, caso máximo y mínimo), mira qué relés arrancan, cuál dispara primero y cuánto margen le deja el siguiente. Con los relés de fase:

```python
RELES = [  # nombre, primer nudo que ve (aguas abajo de él), arranque, TMS, instantáneo
    ("R2", 3, IS["R2"], TMS["R2"], math.inf),
    ("R1", 0, IS["R1"], TMS["R1"], I50_R1),
    ("R0", 0, IS["R0"], TMS["R0"], math.inf),
]
T50 = 0.05                         # s, el instantáneo: detección más orden de disparo


def tiempos(nudo, i):
    """Tiempo de cada relé que ve una falta en `nudo`, del más cercano al más lejano."""
    salida = []
    for nombre, desde, i_s, tms, i50 in RELES:
        if nudo >= desde:
            t = T50 if i >= i50 else t_iec(i, i_s, tms)
            salida.append((nombre, t))
    return salida


def peor_margen(corrientes):
    peor = (math.inf, None)
    for nudo, i in enumerate(corrientes):
        ts = [t for _, t in tiempos(nudo, i) if t < math.inf]
        for t_abajo, t_arriba in zip(ts, ts[1:]):
            peor = min(peor, (t_arriba - t_abajo, nudo))
    return round(peor[0], 3), peor[1]


print(peor_margen(I3MAX))  # => (0.325, 3)
print(peor_margen(I2MIN))  # => (0.389, 3)
print([(nombre, round(t, 3)) for nombre, t in tiempos(6, I2MIN[6])])  # => [('R2', 0.187), ('R1', 0.774), ('R0', inf)]
```

El peor margen con faltas trifásicas máximas es de 0,325 s, en B3, el punto donde se ajustó; con las bifásicas mínimas, 0,389 s, también en B3. La última línea enseña lo que ve un operador cuando hay una falta débil al final: R2 dispara en 0,19 s, R1 esperaría 0,77 s y R0 ni arranca. Si te sobra tiempo, añade el instantáneo de R1 con la falta en B2 y el caso mínimo, o las faltas a tierra con `ISN` y `TMSN`: el programa es el mismo con otras tablas.

## Avería

Un técnico pasa R2 a extremadamente inversa para coordinarla con los fusibles de B4 a B6, recalcula su TMS para que con 3031 A (falta máxima en B3) siga tardando unos 0,125 s, comprueba que el margen con R1 en ese punto sigue en 0,3 s y da el estudio por bueno. Meses después, una falta bifásica en B6 con la red en su potencia de cortocircuito mínima dispara R1 y deja sin servicio todo el alimentador. Los datos:

```python
tms_ei = tms_minimo(t_r2, I3MAX[3], IS["R2"], "EI")
print(tms_ei, round(t_iec(I3MAX[3], IS["R2"], tms_ei, "EI"), 3))  # => 0.36 0.126
print(round(t_iec(I2MIN[6], IS["R2"], tms_ei, "EI"), 3), round(t_iec(I2MIN[6], IS["R1"], TMS["R1"]), 3))  # => 0.748 0.774
```

¿Por qué falló la selectividad si el margen en B3 era correcto?

<details class="ej" markdown="1">
<summary>Solución</summary>

Las dos curvas ya no son de la misma familia. A 3031 A, R2 (EI) tarda 0,126 s y R1 (NI) 0,45 s: 0,32 s de margen. Pero la EI sube mucho más deprisa al bajar la corriente: con 1257 A, la falta bifásica mínima en B6, R2 tarda 0,748 s y R1 0,774 s. Solo 26 ms de margen, menos que lo que tarda el interruptor de R2 en abrir, así que los dos relés disparan y R1, que no se repone a tiempo, abre la cabecera.

El error es de método: con curvas de pendiente distinta, comprobar el margen solo en la corriente máxima no basta, porque las curvas pueden acercarse o cruzarse en el otro extremo. Hay que comprobarlo en todo el rango que ven los dos relés, como hace `peor_margen` con las corrientes mínimas. Las soluciones: pasar R1 también a EI (y recalcular R0), subir el TMS de R1 a costa de despejar más despacio las faltas de su zona, o mantener R2 en NI y elegir los fusibles para que coordinen con esa curva.
</details>

## Resumen

- Una protección es TI, relé e interruptor, y se le pide selectividad, sensibilidad, rapidez y fiabilidad, zona a zona, con respaldo aguas arriba.
- La componente continua satura el TI: en B0 (X/R = 24,6), un TI de 400/5 A 5P20 satura a los 7 ms y en el segundo ciclo el relé ve la mitad de la componente de 50 Hz.
- Las curvas de la IEC 60255-151 son `t = TMS·k/(M^α − 1)`: normal inversa (0,14; 0,02), muy inversa (13,5; 1) y extremadamente inversa (80; 2). La EI se comporta como un `I²·t` constante y coordina con fusibles.
- Se coordina de abajo arriba: arranque entre la carga y la falta mínima; TMS que deje unos 0,3 s al relé de abajo; instantáneo por encima de la falta máxima al final de la zona. El margen se comprueba en todo el rango de corrientes: curvas de pendiente distinta se cruzan.
- El reenganche aprovecha que la mayoría de las faltas en líneas aéreas son pasajeras; con fusibles permite salvarlos o dejarlos actuar primero.
- Las faltas a tierra, limitadas por el neutro a unos cientos de amperios y aún menos con resistencia de falta, necesitan un 51N sobre la corriente residual `3·I0`, con arranques de decenas de amperios.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el instantáneo de R1 se ajusta con la falta máxima en B3 y no con la de B6, que es donde termina el alimentador?</summary>

Porque la zona de R1 termina donde empieza la de R2, en B3. Si el instantáneo de R1 viera una falta más allá de B3, dispararía a la vez que R2 (o antes) y dejaría sin servicio a los clientes de B1 a B3 por una falta que R2 debía despejar solo. El ajuste tiene que quedar por encima de la corriente más alta que pueda circular por R1 con una falta en la zona de R2, que es la trifásica máxima justo después de R2: 3031 A. El factor 1,3 cubre los errores del TI y del relé y la componente continua, que un relé que no la filtre bien (capítulo 18) puede confundir con más corriente. Con 1,3 × 3031 = 3940 A, el instantáneo cubre algo más del primer tramo con la red fuerte y menos con la débil; el resto lo despeja la curva temporizada.
</details>

<details class="ej" markdown="1">
<summary>2. Ajusta R1 con la curva muy inversa (mismo arranque, mismo margen de 0,3 s sobre R2 en NI a 3031 A). ¿Qué TMS sale y cuánto tarda R1 con la falta bifásica mínima en B6?</summary>

```python
tms_vi = tms_minimo(t_r2 + CTI, I3MAX[3], IS["R1"], "VI")
print(tms_vi)  # => 0.24
print(round(t_iec(I2MIN[6], IS["R1"], tms_vi, "VI"), 3), round(t_iec(I2MIN[6], IS["R2"], TMS["R2"]), 3))  # => 1.3 0.187
```

Con VI, R1 necesita TMS = 0,24 para tardar al menos 0,425 s a 3031 A. La pendiente más pronunciada le hace más lento con las faltas débiles: con 1257 A tarda 1,3 s, frente a los 0,77 s con NI. La selectividad con R2 mejora (más de un segundo de margen) pero el respaldo es más lento: si R2 falla, la falta del final dura casi el doble. No hay una curva mejor en abstracto; la VI conviene cuando el relé de abajo también es VI o EI, porque las curvas se mantienen paralelas en todo el rango.
</details>

<details class="ej" markdown="1">
<summary>3. Se conecta en B6 una planta fotovoltaica de 4 MW cuyos inversores, ante una falta, aportan como mucho 1,1 veces su corriente nominal. ¿Cuánta corriente añade a una falta en B4 y qué le pasa a R2?</summary>

La corriente nominal de 4 MW a 20 kV es `4e6/(√3·20e3) = 115 A`; con 1,1 veces, unos 127 A (el capítulo 25 explica por qué un inversor limita su corriente de falta). Una falta en B4 la recibe por los dos lados: unos 2,4 kA desde la subestación, a través de R1 y R2, y 127 A desde B6, que no cruzan ningún relé. R2 ve casi la misma corriente y su tiempo apenas cambia; lo nuevo es que, cuando R2 abre, la planta sigue alimentando la falta en isla hasta que su protección de tensión o frecuencia la desconecta, y el reenganche puede cerrar sobre una isla desincronizada. Por eso la protección de interconexión de la planta tiene que desconectarla antes de que el reenganchador vuelva a cerrar; el capítulo 25 cuenta qué piden los requisitos de conexión. Con generadores síncronos, que aportan varias veces su corriente nominal, el efecto es mayor: pueden «cegar» al relé de cabecera o hacerle disparar por faltas en otra salida. El capítulo 28 lo calcula.
</details>
