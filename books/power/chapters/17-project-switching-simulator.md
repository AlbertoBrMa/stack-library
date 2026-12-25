# Proyecto: simulador de convertidor conmutado

En los capítulos 12 a 16 has usado ngspice como una caja negra: le das una netlist y te devuelve tensiones. En este proyecto vas a escribir, en Python y con la biblioteca estándar, un simulador del buck de referencia que hace lo mismo que ngspice hace con él, pero sabiendo tú cada línea. Integrará el **modelo conmutado** (el interruptor abriéndose y cerrándose cien mil veces por segundo, con el diodo y el modo discontinuo) y el **modelo promediado** (el mismo circuito visto a través del ciclo de trabajo, sin conmutación), y comparará los dos con una simulación de ngspice comprobada en este mismo capítulo.

El modelo promediado es la puerta de la parte IV: es el que permite diseñar el lazo de control con las herramientas de la respuesta en frecuencia. Escribirlo y ver con tus propios números que da la media del conmutado, y dónde deja de darla, es la mejor preparación para el capítulo 18.

Repasa el buck y sus dos estados (capítulo 12), el modo discontinuo (capítulo 12), la ESR del condensador (capítulo 14) y, si no recuerdas cómo se integra una ecuación diferencial paso a paso, el proyecto de simulador de transitorios del capítulo 17 de *Circuitos*, que usaba Euler implícito y el método trapezoidal; aquí usarás Runge-Kutta de cuarto orden, que es explícito y más preciso por paso, a cambio de necesitar pasos pequeños frente a las constantes de tiempo del circuito.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA. Las ecuaciones salen de dos leyes que ya conoces (`v = L·di/dt` en la bobina, `i = C·dv/dt` en el condensador) y de mirar qué está conectado en cada estado del interruptor. Si te atascas, despliega primero la pista de la etapa; la solución completa está al final, pero la gracia es que cuando tu simulador coincida con ngspice en el cuarto decimal sepas exactamente por qué.

## Qué vas a construir

Un módulo con cinco piezas: una clase con los parámetros del circuito, la función que calcula las derivadas del estado, el integrador conmutado, el promediado y una función que mide la salida en los últimos periodos. Al terminar podrás hacer esto:

```py
p = Buck(r=5.0, d=0.43)                      # el buck de referencia, simplificado
conmutado = simular_conmutado(p, t_fin=8e-3)
m = medir(conmutado, p, periodos=10)
print(f"{m['vsal']:.3f} V, rizado {m['rizado'] * 1e3:.1f} mV, ΔI {m['di']:.3f} A")
print(f"arranque: pico de {m['vpico']:.2f} V y {m['ilpico']:.2f} A")

promediado = simular_promediado(p, t_fin=8e-3)
print(f"promediado: {medir(promediado, p)['vsal']:.3f} V")

p50 = Buck(r=50.0)                            # poca carga: modo discontinuo
print(f"{medir(simular_conmutado(p50, t_fin=20e-3), p50)['vsal']:.3f} V")
```

```text
4.895 V, rizado 15.0 mV, ΔI 0.303 A
arranque: pico de 7.83 V y 4.89 A
promediado: 4.895 V
5.788 V
```

El circuito que simulas es el buck de referencia con dos simplificaciones, para que el modelo quepa en una página: el MOSFET es un interruptor ideal con 10 mΩ de resistencia (sin capacidades ni tiempos de conmutación) y la entrada es una fuente ideal de 12 V (sin condensador de entrada). El diodo, en cambio, es el DSS34 de `potencia.lib`, con su ecuación exponencial y su resistencia serie.

![Esquema eléctrico del buck que integra el simulador. Una fuente Vin de 12 V se conecta por el interruptor S, de 10 mΩ de resistencia, al nodo sw. Del nodo sw baja el diodo D (DSS34) a masa, con el cátodo en sw. De sw salen la bobina L de 100 µH y su resistencia DCR de 50 mΩ hasta el nodo vsal. De vsal bajan a masa, en una rama, la ESR de 50 mΩ en serie con el condensador C de 100 µF y, en otra, la carga R de 5 Ω. La corriente de la bobina, iL, y la tensión en el condensador ideal, vC (sin la ESR), están marcadas en azul: son las dos variables de estado.](figures/17-simulator-buck.svg "El circuito del simulador: dos variables de estado, la corriente de la bobina y la tensión del condensador sin su ESR")

## La referencia: ngspice

Primero, los números con los que se comparará tu simulador. La misma netlist que integrarás tú, con el interruptor `SWIDEAL` (10 mΩ) movido por una fuente de pulsos de 0 a 5 V con `D = 0,43`, sin condensador de entrada, arrancando con todo descargado (`uic`). Se mide el régimen permanente, el pico del arranque y el modo discontinuo con 50 Ω. Los modelos son los del capítulo 1:

```spice
* archivo: potencia.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model MIRLZ44N VDMOS(Vto=1.6 Kp=35 Lambda=0.003 Rd=7m Rs=5m Rg=2 Ksubthres=0.1
+ Cgdmax=1.4n Cgdmin=80p A=0.5 Cgs=1.5n Cjo=0.9n M=0.5 Vj=0.8 Is=2p N=1.05 Rb=6m Tt=60n BV=55 trd1=12m)
.model MIRF9540N VDMOS(pchan Vto=-3.1 Kp=8 Lambda=0.003 Rd=55m Rs=20m Rg=3 Ksubthres=0.1
+ Cgdmax=1n Cgdmin=100p A=0.5 Cgs=1.2n Cjo=0.7n M=0.5 Vj=0.8 Is=5p N=1.05 Rb=20m Tt=100n BV=100)
.model D1N4007 D(IS=7n N=1.9 RS=40m CJO=15p M=0.33 VJ=0.5 TT=4u BV=1000 IBV=5u)
.model DSS34 D(IS=5u N=1.1 RS=25m CJO=250p M=0.5 VJ=0.4 BV=40 IBV=0.5m)
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DSMAJ15A D(IS=1p N=1.2 RS=0.4 CJO=600p BV=16.7 IBV=1m NBV=1.3)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
* Interruptor ideal controlado por tensión: cerrado por encima de 2,5 V.
.model SWIDEAL SW(Ron=10m Roff=100meg Vt=2.5 Vh=0.1)
```

```spice
Buck simplificado para comparar con el simulador en Python
.include potencia.lib
Vin vin 0 12
Vg g 0 PULSE(0 5 0 1n 1n 4.3u 10u)
S1 vin sw g 0 SWIDEAL
D1 0 sw DSS34
L1 sw l 100u
RL1 l sal 50m
C1 sal c 100u
RC1 c 0 50m
Rcarga sal 0 5
.control
tran 10n 8m 0 10n uic
meas tran vsal avg v(sal) from=7m to=8m
meas tran rizado pp v(sal) from=7.9m to=8m
meas tran di pp i(L1) from=7.9m to=8m
meas tran vpico max v(sal) from=0 to=3m
meas tran ilpico max i(L1) from=0 to=3m
print vsal  $ => 4,897 V ±0,2 %
print rizado  $ => 15,02 mV ±2 %
print di  $ => 0,3030 A ±1 %
print vpico  $ => 7,835 V ±0,5 %
print ilpico  $ => 4,894 A ±0,5 %
alter Rcarga 50
tran 10n 20m 0 10n uic
meas tran vsal50 avg v(sal) from=19m to=20m
print vsal50  $ => 5,788 V ±0,3 %
.endc
.end
```

Fíjate en el arranque: con el condensador descargado, la salida sube hasta **7,83 V** y la corriente de la bobina hasta casi **4,9 A** antes de asentarse en 4,90 V. El filtro LC, con 5 Ω de carga, está poco amortiguado, y un buck que arranca de golpe con su ciclo de trabajo final da un latigazo del 60 % a lo que alimenta. Por eso los convertidores arrancan suavemente (capítulo 22), y tu simulador tiene que reproducir ese pico.

## Las pruebas

```python
import math

NGSPICE = {"vsal": 4.897, "rizado": 0.01502, "di": 0.3030, "vpico": 7.835,
           "ilpico": 4.894, "vsal50": 5.788}


def cerca(valor, referencia, tolerancia_relativa):
    return abs(valor - referencia) <= tolerancia_relativa * abs(referencia)


def comprobar(Buck, derivadas, medir, simular_conmutado, simular_promediado):
    # Etapa 1: las ecuaciones del circuito en cada estado.
    p = Buck()
    dil, dvc, vsal = derivadas(p, 1.0, 5.0, True)
    assert cerca(vsal, 5.0, 1e-9), "vsal = (vC + ESR·iL)·R/(R + ESR)"
    assert cerca(dil, 69400.0, 1e-6), "encendido: (Vin − iL·Ron − iL·DCR − vsal)/L"
    assert abs(dvc) < 1e-6, "con iL = vsal/R, el condensador no cambia"
    dil, dvc, vsal = derivadas(p, 1.0, 5.0, False)
    assert cerca(dil, -54224.0, 1e-3), "apagado: el diodo cae unos 0,372 V con 1 A"
    dil, dvc, vsal = derivadas(p, 0.0, 5.0, False)
    assert dil == 0.0, "sin corriente y apagado, la bobina no tiene tensión (discontinuo)"
    assert cerca(dvc, -9901.0, 1e-3), "y la carga descarga el condensador"

    # Etapa 2: medir sobre unos datos conocidos.
    t = [k * 1e-7 for k in range(2001)]
    ils = [1 + 0.1 * math.sin(2 * math.pi * 1e5 * tk) for tk in t]
    vs = [5 + 0.01 * math.sin(2 * math.pi * 1e5 * tk) for tk in t]
    m = medir((t, ils, vs), p, periodos=10)
    assert cerca(m["vsal"], 5.0, 1e-4) and cerca(m["rizado"], 0.02, 1e-3)
    assert cerca(m["di"], 0.2, 1e-3) and cerca(m["il_min"], 0.9, 1e-3)
    assert cerca(m["vpico"], 5.01, 1e-4) and cerca(m["ilpico"], 1.1, 1e-4)

    # Etapa 3: el modelo conmutado en modo continuo, frente a ngspice.
    conmutado = simular_conmutado(p, t_fin=8e-3)
    m = medir(conmutado, p, periodos=10)
    assert cerca(m["vsal"], NGSPICE["vsal"], 0.002), m["vsal"]
    assert cerca(m["rizado"], NGSPICE["rizado"], 0.03), m["rizado"]
    assert cerca(m["di"], NGSPICE["di"], 0.01), m["di"]
    assert cerca(m["vpico"], NGSPICE["vpico"], 0.005), "el latigazo del arranque"
    assert cerca(m["ilpico"], NGSPICE["ilpico"], 0.005), "el pico de corriente del arranque"
    assert m["il_min"] > 0.8, "con 5 Ω, modo continuo"

    # Etapa 4: el diodo y el modo discontinuo.
    p50 = Buck(r=50.0)
    m50 = medir(simular_conmutado(p50, t_fin=20e-3), p50, periodos=10)
    assert m50["il_min"] == 0.0, "la corriente de la bobina se queda en cero"
    assert min(conmutado[1]) >= 0.0, "nunca negativa: el diodo no conduce al revés"
    assert cerca(m50["vsal"], NGSPICE["vsal50"], 0.003), m50["vsal"]

    # Etapa 5: el modelo promediado.
    promediado = simular_promediado(p, t_fin=8e-3, paso=1e-6)
    mp = medir(promediado, p, periodos=10)
    assert len(promediado[0]) < len(conmutado[0]) / 10, "pasos diez veces más largos"
    assert cerca(mp["vsal"], m["vsal"], 0.002), "da la media del conmutado"
    assert mp["rizado"] < 1e-4, "y no tiene rizado"
    assert cerca(mp["vpico"], m["vpico"], 0.01), "sigue el arranque"
    assert cerca(m["ilpico"] - mp["ilpico"], m["di"] / 2, 0.3), "salvo medio rizado"
    return "todas las pruebas superadas"
```

`comprobar` recibe tus cinco piezas. Las tolerancias frente a ngspice son estrechas (un 0,2 % en la tensión de salida) porque el circuito es exactamente el mismo: si tu simulador se aleja más, hay un error en una ecuación, no una diferencia de modelos.

## Etapa 1: el circuito en ecuaciones

Escribe una clase `Buck` (un `dataclass` viene bien) con los parámetros y sus valores por defecto: `vin = 12`, `l = 100e-6`, `dcr = 0.05`, `c = 100e-6`, `esr = 0.05`, `r = 5`, `f = 100e3`, `d = 0.43`, `ron = 0.01`, y los del diodo DSS34: `i_s = 5e-6`, `n = 1.1`, `rs = 0.025`.

Luego, `derivadas(p, il, vc, encendido)`, que devuelve `(diL/dt, dvC/dt, vsal)`. El estado del circuito son dos números: la corriente de la bobina `il` y la tensión del condensador **ideal** `vc`, sin la ESR. Con ellos se calcula todo lo demás:

1. La tensión de salida: el nudo `vsal` une la rama del condensador (`vc` más la caída en la ESR) con la carga. Por Kirchhoff, la corriente de la bobina se reparte entre las dos.
2. La tensión del nodo `sw`: con el interruptor cerrado, la entrada menos su caída; abierto, menos la caída del diodo, si conduce.
3. Las derivadas: la tensión en la bobina ideal dividida por `L`, y la corriente del condensador dividida por `C`.

<details class="ej" markdown="1">
<summary>Pista: la tensión de salida</summary>

La corriente de la bobina entra en el nudo de salida y se reparte: `iL = iC + vsal/R`. La rama del condensador cumple `vsal = vc + ESR·iC`. Sustituye `iC` de la primera en la segunda y despeja `vsal`: sale `vsal = (vc + ESR·iL)·R/(R + ESR)`. Es una ecuación algebraica, no diferencial: `vsal` no es un estado, se calcula en cada instante a partir de los dos estados. Por eso conviene que el estado sea `vc` y no `vsal`: la tensión de salida salta cuando la corriente de la bobina cambia de pendiente (por la ESR), y `vc` no.
</details>

<details class="ej" markdown="1">
<summary>Pista: el diodo</summary>

Con el interruptor abierto y `il > 0`, por el diodo pasa exactamente la corriente de la bobina (no hay otro camino). No hace falta resolver ninguna ecuación: con la corriente conocida, la caída del diodo es directa, `Vd = n·VT·ln(1 + i/Is) + i·Rs`, con `VT ≈ 25,85 mV`. Usa `math.log1p`, que es preciso con argumentos pequeños. El nodo `sw` está a `−Vd`.

Con el interruptor abierto e `il` cero (o negativa), el diodo no conduce y la bobina no tiene a dónde mandar corriente: su derivada es cero. El condensador sigue alimentando la carga. Ese caso es el modo discontinuo.
</details>

## Etapa 2: medir

Antes de simular, escribe la función con la que vas a mirar los resultados. Un resultado es una tupla `(t, il, vsal)` de tres listas de la misma longitud. `medir(resultado, p, periodos=10)` devuelve un diccionario con:

- `vsal`: la media de la tensión de salida en los últimos `periodos` periodos de conmutación;
- `rizado` y `di`: el valor pico a pico de la tensión y de la corriente en esos periodos;
- `il_min`: la corriente mínima en esos periodos;
- `vpico` e `ilpico`: los máximos de **toda** la simulación (para el arranque).

<details class="ej" markdown="1">
<summary>Pista: la media con pasos fijos</summary>

Con un paso de tiempo fijo, la media de las muestras es la media en el tiempo; no necesitas integrar. Busca el primer índice cuyo tiempo sea mayor o igual que `t_fin − periodos/f` y quédate con las muestras desde ahí. Si algún día usas pasos variables (como ngspice), tendrás que ponderar cada muestra por su duración: es lo que hace el `meas avg` de ngspice.
</details>

## Etapa 3: el modelo conmutado

`simular_conmutado(p, t_fin, pasos_periodo=200)` integra desde todo descargado (`il = vc = 0`) hasta `t_fin` con un paso fijo `h = T/pasos_periodo`, y devuelve `(t, il, vsal)` con una muestra por paso, incluida la inicial.

El estado del interruptor cambia dos veces por periodo. Con 200 pasos por periodo y `D = 0,43`, el interruptor está cerrado los primeros 86 pasos de cada periodo y abierto los 114 siguientes: si haces coincidir los cambios con los bordes de los pasos, cada paso tiene un único estado y las ecuaciones dentro del paso son suaves. Integra cada paso con **Runge-Kutta de cuarto orden** (RK4), que evalúa las derivadas cuatro veces por paso y tiene un error que baja con la cuarta potencia del paso.

<details class="ej" markdown="1">
<summary>Pista: por qué hacer coincidir los cambios con los pasos</summary>

RK4 supone que las derivadas son suaves dentro del paso. Si el interruptor cambiara en mitad de un paso, las cuatro evaluaciones mezclarían dos circuitos distintos y el error sería del orden del paso, como en Euler, por bueno que sea el método. ngspice resuelve esto acortando el paso justo antes de cada flanco de la fuente de pulsos (lo verás si miras sus instantes de tiempo). Tú lo resuelves eligiendo `pasos_on = round(d · pasos_periodo)` y un paso que divide exactamente el periodo; el precio es que `D` queda redondeado a un múltiplo de `1/200`, lo que con 0,43 es exacto.
</details>

<details class="ej" markdown="1">
<summary>Pista: el arranque</summary>

Si el pico del arranque no coincide con el de ngspice pero el régimen permanente sí, lo más probable es que estés arrancando con otra condición inicial (ngspice, con `uic`, arranca con todo a cero) o que tu primer periodo no empiece con el interruptor cerrado, como la fuente de pulsos, que arranca en alto en `t = 0`.
</details>

## Etapa 4: el diodo y el modo discontinuo

Con 50 Ω de carga (0,12 A, por debajo de los 0,15 A de la frontera del capítulo 12), la corriente de la bobina llega a cero en cada periodo. Si tu `derivadas` ya contempla el caso `il <= 0` con el interruptor abierto, falta un detalle en el integrador: dentro de un paso, la corriente puede cruzar cero y quedar ligeramente negativa, porque RK4 no sabe que el diodo no conduce al revés. Corrígelo: al final de un paso con el interruptor abierto, si `il` es negativa, ponla a cero.

<details class="ej" markdown="1">
<summary>Pista: por qué basta con recortar</summary>

El error de recortar es que la corriente llegó a cero en algún instante dentro del paso, no justo al final, y durante el resto del paso la bobina debería haber estado parada. Con 200 pasos por periodo, ese error es como mucho de un paso cada periodo, y la carga que se pierde es diminuta. Un simulador más fino buscaría el instante exacto del cruce y partiría el paso en dos (es lo que hacen los simuladores de circuitos con sus «puntos de ruptura»). Comprueba el efecto: con 100 y 400 pasos por periodo, la salida en discontinuo apenas cambia.
</details>

## Etapa 5: el modelo promediado

El modelo conmutado es fiel, pero lento: para ver 8 ms necesita 160 000 pasos, y para diseñar un lazo de control (parte IV) querrás simular segundos y calcular respuestas en frecuencia. La idea del **modelo promediado**: si el filtro LC es mucho más lento que la conmutación, el circuito solo «ve» la media del nodo `sw` en cada periodo. Sustituye el interruptor y el diodo por una fuente que da esa media:

```text
vsw_media = D · (Vin − iL·Ron) − (1 − D) · Vd(iL)
```

con el resto de las ecuaciones igual. Ya no hay estados que conmutan, así que el paso puede ser mucho mayor: usa `paso = 1e-6` por defecto, diez veces el periodo de conmutación entre diez. `simular_promediado(p, t_fin, paso=1e-6)` devuelve `(t, il, vsal)` como el conmutado.

<details class="ej" markdown="1">
<summary>Pista: qué ve y qué no ve el promediado</summary>

El promediado da la media del conmutado: la misma salida en régimen permanente y el mismo arranque visto «de lejos». No ve el rizado, porque lo ha promediado: su corriente es la línea central del diente de sierra, así que su pico de arranque es medio rizado menor que el del conmutado. Y, tal como está escrito, solo vale en **modo continuo**: en discontinuo, la fracción del periodo en que conduce el diodo ya no es `1 − D`, y el modelo tiene que cambiar (lo verás en «Para ir más allá»).
</details>

## Para ir más allá

- **El promediado en discontinuo.** En discontinuo, el diodo conduce una fracción `D2` del periodo que depende de la corriente: la corriente de la bobina sube durante `D·T`, baja durante `D2·T` y vale cero el resto. Escribe el modelo promediado con `D2` calculado en cada paso a partir del pico de corriente y compáralo con el conmutado a 50 Ω.
- **Arranque suave.** Haz que `D` suba en rampa de 0 a 0,43 durante 2 ms y comprueba que el pico del arranque desaparece. Es lo que hará el firmware del capítulo 22.
- **El buck real.** Añade el condensador de entrada y una resistencia de fuente de 0,1 Ω (un estado más), o las caídas del MOSFET de canal P del capítulo 1 en lugar del interruptor ideal, y compara con la simulación del capítulo 12.
- **Respuesta en frecuencia.** Con el modelo promediado, aplica un escalón pequeño en `D` (de 0,43 a 0,44) y mide la respuesta de la salida: verás la oscilación amortiguada del doble polo LC a unos 1,6 kHz, la protagonista del capítulo 18.
- **Rendimiento.** Integra las pérdidas de cada componente (el diodo, el interruptor, la DCR, la ESR) a lo largo de la simulación y compara su reparto con el del capítulo 14.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
import math
from dataclasses import dataclass

VT = 0.02585   # tensión térmica a unos 27 °C, la temperatura de ngspice


@dataclass
class Buck:
    vin: float = 12.0
    l: float = 100e-6
    dcr: float = 0.050
    c: float = 100e-6
    esr: float = 0.050
    r: float = 5.0
    f: float = 100e3
    d: float = 0.43
    ron: float = 0.010
    i_s: float = 5e-6      # el diodo DSS34 de potencia.lib
    n: float = 1.1
    rs: float = 0.025


def caida_diodo(p, i):
    return p.n * VT * math.log1p(i / p.i_s) + i * p.rs


def tension_salida(p, il, vc):
    return (vc + p.esr * il) * p.r / (p.r + p.esr)


def derivadas(p, il, vc, encendido):
    vsal = tension_salida(p, il, vc)
    if encendido:
        vsw = p.vin - il * p.ron
    elif il > 0:
        vsw = -caida_diodo(p, il)
    else:                                   # discontinuo: bobina parada
        return 0.0, -vsal / (p.r * p.c), vsal
    dil = (vsw - il * p.dcr - vsal) / p.l
    dvc = (il - vsal / p.r) / p.c
    return dil, dvc, vsal


def rk4(f, estado, h):
    k1 = f(estado)
    k2 = f([x + h / 2 * k for x, k in zip(estado, k1)])
    k3 = f([x + h / 2 * k for x, k in zip(estado, k2)])
    k4 = f([x + h * k for x, k in zip(estado, k3)])
    return [x + h / 6 * (a + 2 * b + 2 * c + e)
            for x, a, b, c, e in zip(estado, k1, k2, k3, k4)]


def simular_conmutado(p, t_fin, pasos_periodo=200):
    h = 1 / (p.f * pasos_periodo)
    pasos_on = round(p.d * pasos_periodo)
    il = vc = 0.0
    t, ils, vsals = [0.0], [0.0], [0.0]
    for k in range(round(t_fin / h)):
        encendido = k % pasos_periodo < pasos_on
        il, vc = rk4(lambda e: derivadas(p, e[0], e[1], encendido)[:2], [il, vc], h)
        if not encendido and il < 0:        # el diodo no conduce al revés
            il = 0.0
        t.append((k + 1) * h)
        ils.append(il)
        vsals.append(tension_salida(p, il, vc))
    return t, ils, vsals


def derivadas_promediadas(p, il, vc):
    vsal = tension_salida(p, il, vc)
    vsw = p.d * (p.vin - il * p.ron) - (1 - p.d) * caida_diodo(p, max(il, 0.0))
    return (vsw - il * p.dcr - vsal) / p.l, (il - vsal / p.r) / p.c


def simular_promediado(p, t_fin, paso=1e-6):
    il = vc = 0.0
    t, ils, vsals = [0.0], [0.0], [0.0]
    for k in range(round(t_fin / paso)):
        il, vc = rk4(lambda e: derivadas_promediadas(p, e[0], e[1]), [il, vc], paso)
        t.append((k + 1) * paso)
        ils.append(il)
        vsals.append(tension_salida(p, il, vc))
    return t, ils, vsals


def medir(resultado, p, periodos=10):
    t, ils, vsals = resultado
    desde = t[-1] - periodos / p.f
    i0 = next(k for k, tk in enumerate(t) if tk >= desde - 1e-12)
    v, i = vsals[i0:], ils[i0:]
    return {"vsal": sum(v) / len(v), "rizado": max(v) - min(v),
            "di": max(i) - min(i), "il_min": min(i),
            "vpico": max(vsals), "ilpico": max(ils)}


p = Buck()
m = medir(simular_conmutado(p, 8e-3), p)
print(round(m["vsal"], 3), round(m["rizado"] * 1e3, 1), round(m["di"], 3))  # => 4.895 15.0 0.303
print(round(m["vpico"], 2), round(m["ilpico"], 2))  # => 7.83 4.89
print(comprobar(Buck, derivadas, medir, simular_conmutado, simular_promediado))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **La coincidencia con ngspice.** 4,895 V frente a 4,897 V, 15,0 mV de rizado en los dos, 0,303 A de rizado de corriente en los dos, 7,83 V de pico de arranque en los dos, y 5,788 V en discontinuo en los dos. La diferencia de 2 mV en la salida viene de lo que tu simulador no tiene: la capacidad de unión del diodo (250 pF en el modelo), que se carga y descarga en cada conmutación y roba un poco de carga. Dos simuladores escritos de forma independiente que coinciden así se validan el uno al otro.
- **`vc` como estado, no `vsal`.** Con la ESR, la tensión de salida da un salto cada vez que la corriente de la bobina cambia de pendiente; el condensador ideal no. Elegir como estados las magnitudes que no pueden saltar (la corriente de la bobina y la tensión del condensador ideal) es la regla general de los modelos de estado, y la razón por la que la ESR aparece en la ecuación algebraica de `vsal` y no en las derivadas.
- **El diodo sin ecuaciones implícitas.** ngspice resuelve el diodo por Newton-Raphson en cada paso, porque en general no sabe qué corriente lo atraviesa. Aquí sí lo sabes: es la de la bobina. Mirar el circuito antes de programar ahorra un solucionador entero.
- **Recortar en cero.** El `if not encendido and il < 0` es todo el modo discontinuo del integrador. Sin él, la corriente bajaría de cero y el diodo conduciría al revés: tendrías un buck síncrono, que en discontinuo daría `D·Vin` en lugar de 5,79 V.
- **El precio de la velocidad.** El promediado usa 8000 pasos donde el conmutado usa 160 000, y da la misma media y el mismo arranque visto de lejos. A cambio, ha perdido el rizado y solo vale en continuo. Es el modelo con el que la parte IV diseña el control: para el lazo, que es lento, el rizado no importa; para elegir los componentes, sí. Cada modelo para su pregunta.
- **RK4 con `zip`.** El integrador genérico funciona con cualquier número de estados. Si añades el condensador de entrada (etapa de «Para ir más allá»), solo cambian las derivadas.
</details>
