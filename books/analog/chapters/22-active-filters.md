# Filtros activos

El RC del capítulo 23 de *Circuitos* cae 20 dB por década; para cortar más rápido hace falta un segundo orden, y el pasivo, el RLC, pide una bobina que a 1 kHz es grande, cara y capta el zumbido de la red. Un operacional, dos resistencias y dos condensadores hacen lo mismo sin bobina, con ganancia si quieres y con una salida que no se deja cargar: las secciones se encadenan sin interferir (el efecto de carga del capítulo 1).

En este capítulo diseñarás filtros de segundo orden **calculándolos** en Python, los simularás con el MCP6002, verás qué sacrifica cada familia (Butterworth, Bessel, Chebyshev), qué pasa cuando el operacional se queda sin ganancia y cuánto mueven el corte las tolerancias. Los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17:

```spice
* archivo: modelos.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DZ5V1 D(IS=1n N=1.8 RS=1 CJO=200p VJ=0.75 M=0.33 BV=5.1 IBV=5m NBV=1.5)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
.model MBS170 NMOS(LEVEL=1 VTO=2.1 KP=0.07 LAMBDA=0.01 RD=0.1 RS=0.1 CGSO=200n CGDO=40n CBD=20p)
.model DCLAMP D(IS=1e-15 N=0.01)
* Operacional genérico: entradas inp inn, alimentación vcc vee, salida out.
.subckt OPAMP inp inn vcc vee out params: avol=100k gbw=1meg sr=0.5meg fp2=2meg vos=0 ib=0
+ rin=10meg rout=50 vhi=0.05 vlo=0.05 iq=0.5m
.param cc=1n gm={6.283185307*gbw*cc} imax={sr*cc} ro1={avol/gm}
Rin inp inn {rin}
Iinp inp 0 {ib}
Iinn inn 0 {ib}
Iq vcc vee {iq}
Bmid mid 0 V=(v(vcc)+v(vee))/2
Bg mid n1 I={imax}*tanh({gm}*(v(inp)-v(inn)+{vos})/{imax})
C1 n1 mid {cc}
R1 n1 mid {ro1}
Bhi rh 0 V=v(vcc)-{vhi}
Blo rl 0 V=v(vee)+{vlo}
Dh n1 rh DCLAMP
Dl rl n1 DCLAMP
E2 n2a 0 n1 0 1
R2 n2a n2 1k
C2 n2 0 {1/(6.283185307*1k*fp2)}
Eo no 0 n2 0 1
Ro no out {rout}
.ends OPAMP
* Valores típicos de las hojas de datos (un amplificador del encapsulado doble).
.subckt LM358 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=3m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

## Polos y factor Q

Un paso bajo de segundo orden tiene la función de transferencia del RLC del capítulo 16 de *Circuitos*:

```text
            ω0²
H(s) = ─────────────────        ω0: frecuencia natural; Q: factor de calidad
       s² + s·ω0/Q + ω0²
```

`ω0` coloca el filtro en frecuencia y `Q` decide la forma del codo: con Q = 0,7071, la respuesta más plana sin pico; por encima, un pico cerca de `f0` de `Q/√(1 − 1/(4Q²))` (1,25 dB con Q = 1, 6,3 dB con Q = 2) y más sobreoscilación en el escalón. Por encima de `f0`, todos caen a 40 dB por década. Un orden superior es una **cascada** de secciones de segundo orden, así que diseñar un filtro activo es saber fabricar una sección con una `f0` y una `Q` dadas.

## Sallen-Key paso bajo

La sección más usada es la **Sallen-Key** de ganancia unidad: el operacional como seguidor, dos resistencias en serie y dos condensadores, C2 a masa y C1 realimentado desde la salida.

![Esquema de la sección Sallen-Key paso bajo de ganancia unidad. La entrada in pasa por R1 al nodo x y por R2 de x al nodo p, la entrada + del operacional. C2 va de p a mid, la masa virtual. La salida out está unida a la entrada −, como un seguidor, y C1 va de out al nodo x.](figures/22-sallen-key-lowpass.svg "Sallen-Key paso bajo: el operacional es un seguidor y C1 realimenta el nodo x")

Cerca de `f0`, C1 devuelve al nodo `x` parte de la salida **en fase** y levanta la Q por encima del 0,5 que nunca supera un RC-RC pasivo. Del análisis nodal (capítulo 9 de *Circuitos*):

```text
ω0 = 1/√(R1·R2·C1·C2)          Q = √(R1·R2·C1·C2) / (C2·(R1 + R2))
```

Para diseñar, eliges `f0`, `Q` y los condensadores y despejas `R1 + R2 = 1/(ω0·Q·C2)` y `R1·R2 = 1/(ω0²·C1·C2)`: una suma y un producto, las raíces de una ecuación de segundo grado.

```python
import math, cmath

def sk_paso_bajo(fc, Q, C1, C2):
    """Sallen-Key paso bajo de ganancia 1: R1 y R2 para fc (=f0) y Q con C1 (realimentación) y C2."""
    w0 = 2 * math.pi * fc
    suma = 1 / (w0 * Q * C2)                # R1 + R2
    producto = 1 / (w0**2 * C1 * C2)        # R1 · R2
    disc = suma**2 - 4 * producto
    if disc < 0:
        raise ValueError("C1/C2 demasiado pequeño para esa Q: hace falta C1 ≥ 4·Q²·C2")
    raiz = math.sqrt(disc)
    return (suma + raiz) / 2, (suma - raiz) / 2

def sk_f0_q(R1, R2, C1, C2):
    f0 = 1 / (2 * math.pi * math.sqrt(R1 * R2 * C1 * C2))
    return f0, math.sqrt(R1 * R2 * C1 * C2) / (C2 * (R1 + R2))

R1, R2 = sk_paso_bajo(1000, 1 / math.sqrt(2), 22e-9, 10e-9)
print(round(R1), round(R2))  # => 14647 7861
f0, Q = sk_f0_q(7.5e3, 15e3, 22e-9, 10e-9)
print(round(f0, 1), round(Q, 4))  # => 1011.7 0.6992
```

El discriminante da la regla práctica de la Sallen-Key de ganancia 1: **C1 ≥ 4·Q²·C2**; para Butterworth, el doble, de ahí la pareja 22 nF y 10 nF. Pasar a la serie E24 redondeando cada resistencia por su lado empeora a la vez `f0` y `Q`; probando todas las parejas E24 (es un bucle doble con `sk_f0_q`), la mejor es 7,5 kΩ y 15 kΩ: 1012 Hz y Q = 0,699. Con el MCP6002 a 5 V de alimentación única y la masa virtual a 2,5 V:

```spice
Sallen-Key paso bajo de 1 kHz con MCP6002 a 5 V
.include modelos.lib
Vcc vcc 0 5
Vmid mid 0 2.5
Vin in 0 dc 2.5 ac 1
R1 in x 7.5k
R2 x p 15k
C1 x out 22n
C2 p mid 10n
X1 p out vcc 0 out MCP6002
.control
ac dec 100 10 1meg
meas ac fc when vdb(out)=-3.0103
meas ac pico max vdb(out)
meas ac g10k find vdb(out) at=10k
meas ac g100k find vdb(out) at=100k
meas ac gmin min vdb(out) from=10k to=900k
print fc  $ => 1000,2 Hz
print pico  $ => 0 dB ±0,01
print g10k  $ => -39,82 dB ±0,1
print g100k  $ => -63,37 dB ±0,2
print gmin  $ => -66,14 dB ±0,2
.endc
.end
```

Corte a 1000 Hz (con Q algo menor que 0,707, la −3 dB cae un poco por debajo de `f0`), sin pico, y −39,8 dB una década más arriba. Lo que pasa por encima de 10 kHz lo explica una sección posterior.

## Paso alto y Sallen-Key con ganancia

Intercambiando resistencias y condensadores sale el **paso alto**. Con los dos condensadores iguales, `ω0 = 1/(C·√(Ra·Rb))` y `Q = ½·√(Rb/Ra)`, con `Rb` del nodo de entrada del operacional a masa y `Ra` del nodo intermedio a la salida. Butterworth pide `Rb = 2·Ra`: con 10 nF, 11 kΩ y 22 kΩ dan 1023 Hz y Q = 0,7071 exacta (solo depende del cociente).

La otra variante clásica es la de **componentes iguales**: R1 = R2 = R, C1 = C2 = C y el operacional como no inversor de ganancia `K = 1 + RF/RG`. Entonces `f0 = 1/(2π·R·C)` y `Q = 1/(3 − K)`. Cómoda, pero mira la fórmula: Butterworth pide K = 1,586; con K = 2,9, Q = 10, y con K = 3 el filtro **oscila** (es el puente de Wien del capítulo 20 disfrazado). La Q depende de una diferencia, y eso la hace sensible al cociente de dos resistencias. Lo verás en la avería.

## Realimentación múltiple: el paso banda

Para un paso banda se usa la **realimentación múltiple** (MFB): el operacional como inversor, con C1 del nodo `x` a la salida y R3 de la salida a la entrada inversora `n`.

![Esquema del paso banda de realimentación múltiple. La entrada in pasa por R1 al nodo x; R2 va de x a mid, la masa virtual, y C2 de x al nodo n, la entrada − del operacional. C1 va del nodo x a la salida out y R3 de out a n. La entrada + va a mid.](figures/22-mfb-bandpass.svg "Paso banda MFB: C1 y R3 son las dos realimentaciones desde la salida")

Con los condensadores iguales, para una frecuencia central `f0`, una Q y una ganancia G en el centro (invertida), las resistencias se despejan una detrás de otra:

```python
def mfb_paso_banda(f0, Q, G, C):
    """Realimentación múltiple paso banda con dos condensadores iguales: R1, R2 y R3."""
    w0 = 2 * math.pi * f0
    R3 = 2 * Q / (w0 * C)
    R1 = R3 / (2 * G)
    R2 = 1 / (w0**2 * C**2 * R3 - 1 / R1)
    return R1, R2, R3

print([round(r) for r in mfb_paso_banda(1000, 5, 1, 10e-9)])  # => [79577, 1624, 159155]
```

Con 82 kΩ, 1,6 kΩ y 160 kΩ:

```spice
Paso banda MFB: 1 kHz, Q = 5, con MCP6002 a 5 V
.include modelos.lib
Vcc vcc 0 5
Vmid mid 0 2.5
Vin in 0 dc 2.5 ac 1
R1 in x 82k
R2 x mid 1.6k
C1 x out 10n
C2 x n 10n
R3 n out 160k
X1 mid n vcc 0 out MCP6002
.control
ac dec 400 100 10k
meas ac gmax max vdb(out)
let g3 = gmax - 3.0103
meas ac fa when vdb(out)=g3 rise=1
meas ac fb when vdb(out)=g3 fall=1
let f0 = sqrt(fa*fb)
let q = f0/(fb - fa)
print gmax  $ => -0,215 dB ±0,02
print f0  $ => 999,3 Hz
print q  $ => 5,07 ±2 %
.endc
.end
```

Centro a 999 Hz, Q = 5,07 y −0,2 dB (por los 82 kΩ). El operacional necesita a `f0` una ganancia en lazo abierto muy superior a `2·Q²` (aquí 50); el MCP6002 tiene unas 1000.

## Butterworth, Bessel y Chebyshev

Para un orden dado, cada **familia** coloca los polos de una manera y optimiza una cosa a costa de otras: **Butterworth**, la amplitud más plana; **Bessel**, el retardo de grupo más constante (un pulso conserva su forma y casi no sobreoscila), a costa de caer más despacio; **Chebyshev**, la caída más rápida tras el corte, a costa de un rizado en la banda de paso (aquí 1 dB) y más sobreoscilación.

Los polos salen de fórmulas (Butterworth, Chebyshev) o de las raíces de un polinomio (Bessel de orden 2: `s² + 3s + 3`). De cada par complejo `p`, `ω0 = |p|` y `Q = |p|/(2·|Re p|)`; como cada familia se normaliza a su manera, se reescala para que todas corten a −3 dB en 1 kHz:

```python
def polo_a_f0_q(p):
    return abs(p), abs(p) / (2 * -p.real)

def modulo(w, secciones):
    """|H(jw)| de una cascada de secciones paso bajo (w0, Q) de ganancia 1."""
    s, h = 1j * w, 1
    for w0, q in secciones:
        h *= w0**2 / (s**2 + s * w0 / q + w0**2)
    return abs(h)

def corte(secciones):
    """Frecuencia normalizada de -3 dB, por bisección."""
    lo, hi = 0.01, 100.0
    for _ in range(100):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if modulo(mid, secciones) > 1 / math.sqrt(2) else (lo, mid)
    return lo

def butterworth(n):
    return [polo_a_f0_q(cmath.exp(1j * math.pi * (2 * k + n + 1) / (2 * n))) for k in range(n // 2)]

def chebyshev(n, rizado_db):
    a = math.asinh(1 / math.sqrt(10 ** (rizado_db / 10) - 1)) / n
    angulos = [math.pi * (2 * k + 1) / (2 * n) for k in range(n // 2)]
    return [polo_a_f0_q(complex(-math.sinh(a) * math.sin(t), math.cosh(a) * math.cos(t)))
            for t in angulos]

familias = {"Butterworth": butterworth(2), "Chebyshev": chebyshev(2, 1.0),
            "Bessel": [polo_a_f0_q(complex(-1.5, math.sqrt(3) / 2))]}
for nombre, secc in familias.items():
    w0, q = secc[0]
    print(nombre, round(q, 4), round(1000 * w0 / corte(secc)))
```

```text
Butterworth 0.7071 1000
Chebyshev 0.9565 803
Bessel 0.5774 1272
```

Con `sk_paso_bajo` (Chebyshev con C1 = 47 nF, porque su Q pide `C1 ≥ 3,66·C2`) salen las resistencias de los tres, que se simulan con el operacional genérico del libro a ±5 V para comparar solo la forma:

```spice
Tres filtros de segundo orden de 1 kHz: Butterworth, Bessel y Chebyshev de 1 dB
.include modelos.lib
Vcc vcc 0 5
Vee vee 0 -5
Vin in 0 dc 0 ac 1 PULSE(0 1 0.1m 1u 1u 10m 20m)
R1b in xb 14.65k
R2b xb pb 7.86k
C1b xb ob 22n
C2b pb 0 10n
X1 pb ob vcc vee ob OPAMP
R1s in xs 17.64k
R2s xs ps 4.035k
C1s xs os 22n
C2s ps 0 10n
X2 ps os vcc vee os OPAMP
R1c in xc 15.24k
R2c xc pc 5.487k
C1c xc oc 47n
C2c pc 0 10n
X3 pc oc vcc vee oc OPAMP
.control
tran 1u 3m
meas tran mb max v(ob)
meas tran ms max v(os)
meas tran mc max v(oc)
let sob_butter = (mb - 1)*100
let sob_bessel = (ms - 1)*100
let sob_cheby = (mc - 1)*100
print sob_butter  $ => 4,35 ±2 %
print sob_bessel  $ => 0,45 ±0,02
print sob_cheby  $ => 14,62 ±2 %
ac dec 100 10 100k
meas ac fc_butter when vdb(ob)=-3.0103
meas ac a2k_butter find vdb(ob) at=2k
meas ac a2k_bessel find vdb(os) at=2k
meas ac a2k_cheby find vdb(oc) at=2k
meas ac pico_cheby max vdb(oc)
print fc_butter  $ => 999,9 Hz
print a2k_butter  $ => -12,32 dB ±0,05
print a2k_bessel  $ => -9,83 dB ±0,05
print a2k_cheby  $ => -15,32 dB ±0,05
print pico_cheby  $ => 1,007 dB ±0,02
.endc
.end
```

Los tres cortan en 1 kHz. A 2 kHz, el Bessel atenúa 9,8 dB, el Butterworth 12,3 y el Chebyshev 15,3. En el escalón, el Bessel sobreoscila un 0,45 %, el Butterworth un 4,3 % y el Chebyshev un 14,6 %, lo que da `e^(−π/√(4Q²−1))` para un segundo orden. El Chebyshev, además, sube 1 dB sobre la ganancia de continua: su rizado. Para audio, Butterworth o Chebyshev; para un sensor cuya lectura no debe pasarse al estabilizarse (una báscula), Bessel.

Para un orden mayor, la misma maquinaria da las Q de cada sección:

```python
print([round(q, 4) for _, q in butterworth(4)])  # => [1.3066, 0.5412]
print(round(20 * math.log10(modulo(2, butterworth(4))), 1))  # => -24.1
```

Un Butterworth de orden 4 son dos secciones con la misma `f0` y Q de 0,54 y 1,31, y a una octava atenúa 24,1 dB. Pon primero la de Q baja: la de Q alta amplifica cerca de `f0` y podría recortar en la primera con señales grandes.

## Cuando el operacional se queda corto

El primer filtro da −63,4 dB a 100 kHz, cuando un segundo orden ideal daría unos −80 dB; con un operacional genérico de 100 MHz en su lugar, ngspice da −79,8 dB. Y a partir de unos 60 kHz (−66 dB) la atenuación **empeora**. A 100 kHz el MCP6002 solo tiene una ganancia de lazo abierto de unas 10 veces, y la impedancia de salida de un seguidor es `rout/(1 + A)`, unos 50 Ω/11 ≈ 4,5 Ω en el macromodelo. C1 ya es casi un cortocircuito (72 Ω), así que la señal entra por R1 (7,5 kΩ), atraviesa C1 y llega a una salida que ya no es una fuente ideal: el divisor 4,5 Ω/7,5 kΩ da unos −64 dB.

Si el filtro tiene que quitar algo de muy alta frecuencia (la conmutación de un convertidor, un reloj), pon detrás un RC pasivo que se ocupe de eso. Y en filtros de Q alta cerca del GBW, la Q real se aparta de la diseñada: simúlalo. El macromodelo tiene una `rout` fija; la impedancia de salida de un MCP6002 real cambia con la frecuencia y la carga, así que tómalo como orden de magnitud.

## Tolerancias: Monte Carlo

Con resistencias al 1 % y condensadores al 5 % (o al 10 %), ¿cuánto se mueve el corte? Un Monte Carlo en Python, sorteando cada componente dentro de su tolerancia con semilla fija:

```python
import random, statistics

def montecarlo(tol_r, tol_c, n=500, semilla=1):
    azar = random.Random(semilla)
    def toma(nominal, tol):
        return nominal * (1 + azar.uniform(-tol, tol))
    cortes, qs = [], []
    for _ in range(n):
        f0, q = sk_f0_q(toma(7.5e3, tol_r), toma(15e3, tol_r), toma(22e-9, tol_c), toma(10e-9, tol_c))
        cortes.append(f0 * corte([(1.0, q)]))
        qs.append(q)
    return cortes, qs

cortes, qs = montecarlo(0.01, 0.05)
print(round(statistics.stdev(cortes)), round(min(qs), 3), round(max(qs), 3))  # => 30 0.666 0.734
cortes, qs = montecarlo(0.01, 0.10)
print(round(statistics.stdev(cortes)), round(min(cortes)), round(max(cortes)))  # => 59 901 1113
```

Mandan los condensadores: σ = 30 Hz con un 5 % y 59 Hz con un 10 % (cortes de 901 a 1113 Hz). La Q apenas cambia, porque depende de cocientes. En ngspice, con el circuito completo y 40 ejecuciones (`alter` cambia un componente, `sunif(0)` da un número entre −1 y 1, `rndseed` fija la semilla):

```spice
Monte Carlo del Sallen-Key de 1 kHz: resistencias al 1 %, condensadores al 5 %
.include modelos.lib
Vcc vcc 0 5
Vmid mid 0 2.5
Vin in 0 dc 2.5 ac 1
R1 in x 7.5k
R2 x p 15k
C1 x out 22n
C2 p mid 10n
X1 p out vcc 0 out MCP6002
.control
set rndseed=1
let fc = vector(40)
let k = 0
dowhile k < 40
  alter R1 = 7.5k*(1 + 0.01*sunif(0))
  alter R2 = 15k*(1 + 0.01*sunif(0))
  alter C1 = 22n*(1 + 0.05*sunif(0))
  alter C2 = 10n*(1 + 0.05*sunif(0))
  ac dec 50 300 3k
  meas ac f3 when vdb(out)=-3.0103
  let const.fc[const.k] = f3
  let const.k = const.k + 1
  destroy
end
setplot const
let media = mean(fc)
let sigma = sqrt(mean((fc - media)^2))
print media  $ => 1002,9 Hz
print sigma  $ => 31,1 Hz ±3 %
.endc
.end
```

σ = 31 Hz, lo mismo que el cálculo; el de ngspice incluye además el operacional. Y el tipo de condensador pesa más que su tolerancia: los cerámicos **C0G** (NP0) apenas cambian con la temperatura (0 ± 30 ppm/°C) ni con la tensión, y son los de los filtros; los **X7R** varían hasta ±15 % entre −55 y 125 °C y pierden capacidad con tensión continua (cuánto, en la curva del fabricante). Para valores grandes, film.

## En la mesa

Monta el Sallen-Key de 1 kHz con el MCP6002 a 5 V: R1 = 7,5 kΩ, R2 = 15 kΩ (1 %), C1 = 22 nF, C2 = 10 nF (C0G o film), y la masa virtual con dos resistencias de 10 kΩ y un electrolítico de 10 µF (el negativo a masa). Del generador, una senoide de 1 V pico a pico con 2,5 V de offset. Mide entrada y salida con el osciloscopio a varias frecuencias, como en el proyecto del capítulo 28 de *Circuitos*.

Lo esperado, de la simulación y del Monte Carlo: 1 V pico a pico a 100 Hz; 0,71 V en el corte, que con condensadores al 5 % caerá entre unos 950 y 1060 Hz; unos 10 mV a 10 kHz (−40 dB); y ningún pico. La salida va retrasada −90° hacia `f0` (un cuarto de periodo). A 100 kHz no esperes los −80 dB de la teoría: la simulación da −63 dB, y el ruido del osciloscopio y las capacidades de la placa se notarán antes.

## Avería

Para tener ganancia, montas la variante de componentes iguales: R1 = R2 = 16 kΩ, C1 = C2 = 10 nF (`f0` = 995 Hz), RF = 6,8 kΩ de la salida a la entrada inversora y RG = 10 kΩ de ella a la masa virtual: K = 1,68 y Q = 0,76. Esperabas 1,68 veces (4,5 dB) en la banda de paso y ningún pico. Mides 2,5 veces (7,9 dB) a 100 Hz y 4,6 veces (13,3 dB) a 1 kHz.

<details class="ej" markdown="1">
<summary>¿Qué está mal?</summary>

La ganancia de la banda de paso es `K = 1 + RF/RG` y no depende de R ni de C, así que 2,47 en vez de 1,68 señala a las resistencias de ganancia: `1 + 10/6,8 = 2,47`. RF y RG están **intercambiadas**. Con K = 2,47, `Q = 1/(3 − 2,47) = 1,89`, que da un pico de 5,8 dB sobre la banda de paso:

```spice
Sallen-Key de componentes iguales: bien (K = 1,68) y con RF y RG intercambiadas (K = 2,47)
.include modelos.lib
Vcc vcc 0 5
Vmid mid 0 2.5
Vin in 0 dc 2.5 ac 1
R1a in xa 16k
R2a xa pa 16k
C1a xa oa 10n
C2a pa mid 10n
RFa oa na 6.8k
RGa na mid 10k
X1 pa na vcc 0 oa MCP6002
R1b in xb 16k
R2b xb pb 16k
C1b xb ob 10n
C2b pb mid 10n
RFb ob nb 10k
RGb nb mid 6.8k
X2 pb nb vcc 0 ob MCP6002
.control
ac dec 200 10 100k
meas ac bien100 find vdb(oa) at=100
meas ac mal100 find vdb(ob) at=100
meas ac malpico max vdb(ob)
meas ac mal1k find vdb(ob) at=1k
let pico = malpico - mal100
print bien100  $ => 4,517 dB ±0,02
print mal100  $ => 7,932 dB ±0,02
print pico  $ => 5,787 dB ±0,05
print mal1k  $ => 13,33 dB ±0,05
.endc
.end
```

Un error pequeño en el cociente de dos resistencias se convierte en un error grande en la Q, porque depende de `3 − K`. Si no necesitas ganancia, la Sallen-Key de ganancia 1 es más robusta; si la necesitas, ponla en una etapa aparte.
</details>

## Resumen

- Un filtro activo hace un segundo orden sin bobinas y con salida de baja impedancia; cada sección se define por `f0` y `Q`, y los órdenes superiores son cascadas.
- **Sallen-Key** de ganancia 1: se diseña resolviendo una suma y un producto, y exige `C1 ≥ 4Q²·C2`. La de componentes iguales, `Q = 1/(3 − K)`, es sensible y con K = 3 oscila.
- **MFB** para el paso banda; el operacional necesita a `f0` una ganancia muy superior a `2Q²`.
- **Butterworth** (plano), **Bessel** (retardo constante, 0,45 % de sobreoscilación) y **Chebyshev** (más pendiente, rizado y 14,6 % de sobreoscilación con 1 dB).
- A alta frecuencia, la impedancia de salida del operacional deja pasar la señal: −63 dB a 100 kHz con el MCP6002 donde la teoría da −80.
- El corte depende sobre todo de los condensadores; la Q, de cocientes. En los filtros, C0G o film.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un RC-RC pasivo nunca pasa de Q = 0,5, y qué hace C1 en la Sallen-Key para superarlo?</summary>

Con solo resistencias y condensadores, todos los polos son reales y negativos: exponenciales que decaen, sin resonancia posible. Dos polos reales dan como mucho Q = 0,5 (polos iguales). Para tener polos complejos hay que inyectar energía con la fase adecuada: C1 lleva al nodo intermedio una copia de la salida, que el operacional da sin cargar la red, y cerca de `f0` esa copia refuerza la señal sin llegar a oscilar. Cuanto mayor es C1 frente a C2, mayor la Q posible: `C1 ≥ 4Q²·C2`.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña un Butterworth de orden 4 a 1 kHz con dos Sallen-Key de ganancia 1 y C2 = 10 nF. ¿Qué C1 y qué resistencias?</summary>

Las Q son 1,3066 y 0,5412 (`butterworth(4)`), con `f0` = 1 kHz en las dos. La condición `C1 ≥ 4Q²·C2` pide C1 ≥ 6,83·C2 en la primera (100 nF) y vale 22 nF en la segunda. `sk_paso_bajo(1000, 1.3066, 100e-9, 10e-9)` da 9,52 kΩ y 2,66 kΩ, y `sk_paso_bajo(1000, 0.5412, 22e-9, 10e-9)`, 24,8 kΩ y 4,65 kΩ. Primero la de Q baja y detrás la de Q alta; afina las parejas E24 con la búsqueda de la sección de la Sallen-Key. A 2 kHz debe atenuar unos 24 dB. Pásale un Monte Carlo: la sección de Q = 1,31 es la más sensible.
</details>

<details class="ej" markdown="1">
<summary>3. Un antialias Sallen-Key de 100 Hz con dos cerámicos X7R de 1 µF en 0603 corta a 125 Hz en el banco y se mueve al calentarse. Las resistencias están bien. ¿Qué pasa?</summary>

El corte va como `1/√(C1·C2)`: un 25 % más de frecuencia es un 36 % menos de producto de capacidades. Es lo típico de un X7R de mucha capacidad en un encapsulado pequeño con tensión continua encima (en alimentación única, unos voltios): pierde una parte importante de su capacidad, como muestra la curva de *DC bias* del fabricante. Y el X7R varía hasta ±15 % con la temperatura: la deriva. Solución: film de 1 µF, o subir las resistencias diez veces y usar 100 nF C0G, si el ruido de resistencias más altas (capítulo 23) lo permite.
</details>
