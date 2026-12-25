# Polarización

Un transistor solo amplifica bien en el **centro** de la zona activa, donde la señal puede subir y bajar sin llegar al corte ni a la saturación. Fijar ese punto con resistencias, la **polarización**, parece un trámite, y es donde fallan muchos amplificadores discretos. El capítulo 5 dejó el problema: la corriente depende exponencialmente de V_BE y proporcionalmente de β, que varía de 70 a 300 entre ejemplares del mismo 2N3904.

Verás por qué la polarización más obvia no sirve, cómo el **divisor con resistencia de emisor** hace la corriente casi independiente de β y de la temperatura, y cómo comprobarlo con números: sensibilidad, peor caso y Monte Carlo. Aquí nace el **amplificador de referencia** de la parte II, que los capítulos 9, 10, 11 y 14 analizan con estos mismos valores.

## El punto de trabajo y la recta de carga

En una etapa en emisor común, el transistor y su resistencia de colector R_C están en serie entre V_CC y masa. Sea cual sea el transistor, se cumple V_CE = V_CC − I_C·R_C (sin resistencia de emisor). Esa recta en el plano de las curvas de salida (capítulo 5) es la **recta de carga**: el transistor solo puede estar en algún punto de ella, y la corriente de base elige cuál.

La recta va de (0, V_CC/R_C), saturación, a (V_CC, 0), corte, y la señal mueve el punto Q arriba y abajo por ella. Si Q está cerca de V_CC, la señal choca enseguida con el **corte**; si está cerca de cero, con la **saturación** (V_CE ≈ 0,2 V). Para la máxima excursión simétrica, Q va hacia el centro, V_CE ≈ V_CC/2; un punto descentrado **recorta** la senoide por un solo lado (capítulo 9).

## Polarización por corriente de base fija

Lo más sencillo: una resistencia R_B de V_CC a la base. I_B ≈ (V_CC − 0,65)/R_B es fija, e I_C = β·I_B. Para centrar el colector de una etapa con V_CC = 9 V y R_C = 4,7 kΩ, hace falta I_C ≈ 4,5 V/4,7 kΩ ≈ 0,96 mA. Con el β del modelo del libro (unos 230):

```python
VCC, RC, VBE = 9.0, 4.7e3, 0.655

ic = (VCC / 2) / RC
rb = (VCC - VBE) / (ic / 230)
print(round(ic * 1e3, 3), round(rb / 1e6, 2))  # => 0.957 2.0
for beta in (100, 230, 300):
    i = beta * (VCC - VBE) / 2.2e6
    print(beta, f"I_C = {i*1e3:.2f} mA", f"V_C = {VCC - i*RC:.2f} V")
```

```text
100 I_C = 0.38 mA V_C = 7.22 V
230 I_C = 0.87 mA V_C = 4.90 V
300 I_C = 1.14 mA V_C = 3.65 V
```

Con R_B = 2,2 MΩ (E12), un ejemplar de β = 100 deja el colector a 7,2 V y uno de 300 lo baja a 3,7 V: el punto de trabajo lo decide el transistor que te toque, y en uno real se desplaza al calentarse, porque β sube con la temperatura. Es un circuito que una IA te propondrá a veces «con β = 200», y es mal diseño.

## El divisor con resistencia de emisor

La solución clásica tiene dos ideas:

1. **Fijar la tensión de base, no la corriente**, con un divisor R1–R2 bastante más «fuerte» que la corriente de base.
2. **Poner una resistencia en el emisor**, R_E. La tensión de base, menos una V_BE casi constante, queda aplicada sobre R_E, y eso fija I_E = (V_B − V_BE)/R_E, sin β en la fórmula.

Es el amplificador de referencia de esta parte:

![Esquema eléctrico del amplificador de referencia en continua. De +9 V a 0 V, el divisor R1 de 56 kΩ y R2 de 10 kΩ, con su punto medio en la base (b) del transistor Q1, un Q2N3904. La resistencia RC de 4,7 kΩ va de +9 V al colector (c) y la resistencia RE de 1 kΩ va del emisor (e) a 0 V.](figures/08-divider-bias.svg "El amplificador de referencia: divisor R1-R2 en la base, RC en el colector y RE en el emisor")

El cálculo a mano, con el **equivalente de Thévenin** de la base (capítulo 10 de *Circuitos*): el divisor visto desde la base es una fuente V_TH = V_CC·R2/(R1 + R2) con una resistencia R_TH = R1‖R2. La malla base-emisor da:

```text
V_TH = I_B·R_TH + V_BE + I_E·R_E      con I_B = I_E/(β + 1)

I_E = (V_TH − V_BE) / (R_E + R_TH/(β + 1))
```

Si R_TH/(β + 1) es pequeño frente a R_E, β desaparece. Con los valores de referencia, y V_BE recalculada con la ecuación de Shockley del capítulo 5 (dos o tres vueltas bastan):

```python
import math

VT, IS = 0.025865, 10e-15

def punto(r1=56e3, r2=10e3, rc=4.7e3, re=1e3, beta=230, vcc=9.0):
    vth = vcc * r2 / (r1 + r2)
    rth = r1 * r2 / (r1 + r2)
    vbe = 0.65
    for _ in range(20):
        ie = (vth - vbe) / (re + rth / (beta + 1))
        ic = ie * beta / (beta + 1)
        vbe = VT * math.log(ic / IS)
    return vth - rth * ic / beta, ie * re, vcc - ic * rc, ic

vb, ve, vc, ic = punto()
print(round(9 * 10 / 66, 4), round(56 * 10 / 66, 3))  # => 1.3636 8.485
print(round(vb, 3), round(ve, 3), round(vc, 3))  # => 1.338 0.693 5.758
print(round(ic * 1e3, 3))  # => 0.69
```

V_B = 1,34 V (25 mV menos que el divisor sin cargar, por la corriente de base en R_TH), V_E = 0,69 V, I_C = 0,69 mA y V_C = 5,76 V. No es el centro exacto (la excursión va de V_E + 0,2 V ≈ 0,9 V a 9 V), pero queda lejos de los dos extremos. Ahora, los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17, y la simulación:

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

```spice
Punto de trabajo del amplificador de referencia
.include modelos.lib
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RC vcc c 4.7k
RE e 0 1k
Q1 c b e Q2N3904
.control
op
let ic = (9 - v(c))/4.7k
let ib = (9 - v(b))/56k - v(b)/10k
let beta = ic/ib
print v(b)  $ => 1,338 V
print v(e)  $ => 0,693 V
print v(c)  $ => 5,756 V
print ic  $ => 0,690 mA
print beta  $ => 230
.endc
.end
```

Coinciden en 2 mV. Una regla habitual: que por el divisor pase al menos diez veces la corriente de base; aquí, 136 µA frente a 3 µA.

## Estabilidad frente a β y temperatura

¿Cuánto cambia I_C si cambia β? La **sensibilidad** relativa, (dI_C/I_C)/(dβ/β), sale de derivar la fórmula de I_E:

```text
S_β = (R_TH + R_E) / (R_TH + (β + 1)·R_E)
```

Para la polarización fija vale 1 (I_C ∝ β). Para el divisor de referencia:

```python
RTH, RE = 8485, 1000
for beta in (70, 230, 300):
    print(beta, round((RTH + RE) / (RTH + (beta + 1) * RE), 3))
print([round(punto(beta=b)[2], 2) for b in (70, 300)])  # => [6.02, 5.73]
```

```text
70 0.119
230 0.04
300 0.031
```

Un 10 % más de β mueve I_C un 0,4 %. Y de un extremo a otro de la hoja (β de 70 a 300), V_C va de 6,02 a 5,73 V: con la polarización fija, el mismo cambio movería el colector de punta a punta.

La temperatura actúa sobre todo por V_BE, que baja unos 1,8 mV/°C. Como V_B está fijada por el divisor, esa bajada aparece entera sobre R_E: I_E sube ΔV_BE/(R_E + R_TH/(β + 1)) ≈ 1,8 mV/1037 Ω ≈ 1,7 µA por grado, un 0,25 % por grado. ngspice cambia la temperatura de la simulación con `option temp`:

```spice
Punto de trabajo del amplificador de referencia a 0 y 60 grados
.include modelos.lib
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RC vcc c 4.7k
RE e 0 1k
Q1 c b e Q2N3904
.control
option temp=0
op
print v(e)  $ => 0,648 V
print v(c)  $ => 5,967 V
option temp=60
op
print v(e)  $ => 0,749 V
print v(c)  $ => 5,494 V
.endc
.end
```

De 0 a 60 °C, V_C baja medio voltio, lejos aún del corte y de la saturación. El modelo no cambia β con la temperatura (capítulo 5); un 2N3904 real se desplaza algo más, aunque con S_β ≈ 0,04 la diferencia es pequeña.

## Polarización por realimentación colector-base

Una variante de dos resistencias: R_B va del **colector** a la base, no de V_CC. Si I_C sube, V_C baja, y con ella la corriente que llega a la base: el circuito se corrige solo. Es una primera **realimentación negativa**, la idea del capítulo 15. La cuenta, con R_B = 1 MΩ y R_C = 4,7 kΩ:

```text
V_CC = (I_C + I_B)·R_C + I_B·R_B + V_BE   →   I_C ≈ (V_CC − V_BE) / (R_C + R_B/β)
```

```python
def ic_colector_base(beta):
    return (9 - 0.655) / (4.7e3 * (1 + 1 / beta) + 1e6 / beta)

print(round(ic_colector_base(100) * 1e3, 3), round(ic_colector_base(300) * 1e3, 3))  # => 0.566 1.037
print(round(ic_colector_base(300) / ic_colector_base(100), 2))  # => 1.83
```

Entre β = 100 y 300, un factor 1,8, frente al factor 3 de la polarización fija: mejor, pero lejos del divisor con R_E. Y la realimentación que estabiliza la continua también reduce la ganancia para la señal, salvo que se parta R_B con un condensador a masa en el medio.

## Polarizar un MOSFET

En el MOSFET el problema es aún peor: la hoja del BS170 da V_GS(th) entre 0,8 y 3 V (capítulo 6). Fijar V_GS, por ejemplo con un divisor directo a la puerta, da corrientes de cero a cientos de miliamperios según el ejemplar. La cura es la misma: un divisor para la tensión de puerta y una resistencia de **fuente** R_S. Como la puerta no consume corriente, el divisor puede ser de megaohmios. Con V_G = 4 V y R_S = 1 kΩ, resolviendo V_G = V_GS + I_D·R_S con la ley cuadrática (KP = 0,07 A/V²):

```python
import math

KP = 0.07

def id_con_rs(vg, rs, vt):
    a = KP / 2 * rs
    ov = (-1 + math.sqrt(1 + 4 * a * (vg - vt))) / (2 * a)
    return KP / 2 * ov ** 2

def id_vgs_fija(vgs, vt):
    return KP / 2 * max(0.0, vgs - vt) ** 2

print([round(id_con_rs(4.0, 1e3, vt) * 1e3, 2) for vt in (0.8, 2.1, 3.0)])  # => [2.91, 1.68, 0.84]
print([round(id_vgs_fija(2.6, vt) * 1e3, 1) for vt in (0.8, 2.1, 3.0)])  # => [113.4, 8.8, 0.0]
```

Con R_S, de un extremo al otro del umbral, la corriente varía un factor 3,5; con V_GS fija en 2,6 V, de 0 a 113 mA. La tensión que sobra la absorbe R_S, que es precisa, en lugar del dispositivo, que no lo es.

## Peor caso y Monte Carlo

Hasta aquí solo variaba β. Pero las cuatro resistencias también tienen su tolerancia, y en la mesa todo se mueve a la vez. Dos formas de acotarlo:

- **Peor caso**: probar todas las combinaciones de extremos (cada resistencia a ±5 %, β a 70 y a 300: 2⁵ = 32 casos). Es una garantía, y pesimista: que todo coincida en el peor extremo es muy improbable.
- **Monte Carlo**: sortear muchos circuitos, cada componente al azar dentro de su tolerancia, y mirar la distribución. Da lo **probable**.

En Python, con la función `punto`. Se supone una distribución uniforme dentro de la tolerancia (pesimista) y β uniforme entre 70 y 300, porque la hoja no da su distribución:

```python
import itertools
import random

ESQ = (0.95, 1.05)
vcs = [punto(56e3 * a, 10e3 * b, 4.7e3 * c, 1e3 * d, beta)[2]
       for a, b, c, d, beta in itertools.product(ESQ, ESQ, ESQ, ESQ, (70, 300))]
print(round(min(vcs), 2), round(max(vcs), 2))  # => 4.82 6.68

random.seed(1)
def tol():
    return 1 + random.uniform(-0.05, 0.05)

muestras = [punto(56e3 * tol(), 10e3 * tol(), 4.7e3 * tol(), 1e3 * tol(),
                   random.uniform(70, 300)) for _ in range(500)]

def percentiles(k):
    valores = sorted(m[k] for m in muestras)
    return round(valores[25], 3), round(valores[474], 3)

print(percentiles(2))  # => (5.389, 6.213)
print(percentiles(0))  # => (1.251, 1.407)
print(percentiles(1))  # => (0.609, 0.76)
```

En el peor caso, V_C va de 4,82 a 6,68 V; en el Monte Carlo, el 90 % central de los 500 circuitos queda entre 5,39 y 6,21 V. El colector no se acercará nunca a la saturación ni al corte, y lo que más pesa en la dispersión son el divisor y R_E, no β.

ngspice 47 no tiene `.step` (es una orden de LTspice: ngspice la rechaza como «unimplemented dot command»), pero su lenguaje de control tiene bucles. El peor caso, con `alter` para las resistencias y `altermod` para el BF del modelo (70 y 338 dan un β de 70 y 300 a esta corriente):

```spice
Peor caso del amplificador de referencia con bucles de control
.include modelos.lib
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RC vcc c 4.7k
RE e 0 1k
Q1 c b e Q2N3904
.control
let vcmin = 100
let vcmax = 0
foreach bf 70 338
  altermod Q2N3904 bf = $bf
  foreach k1 0.95 1.05
    foreach k2 0.95 1.05
      foreach kc 0.95 1.05
        foreach ke 0.95 1.05
          let r1v = 56k*$k1
          let r2v = 10k*$k2
          let rcv = 4.7k*$kc
          let rev = 1k*$ke
          alter R1 = r1v
          alter R2 = r2v
          alter RC = rcv
          alter RE = rev
          op
          if v(c) < vcmin
            let vcmin = v(c)
          end
          if v(c) > vcmax
            let vcmax = v(c)
          end
          destroy all
        end
      end
    end
  end
end
print vcmin  $ => 4,815 V
print vcmax  $ => 6,675 V
.endc
.end
```

`destroy all` borra los resultados de cada `op` para no acumular 32 juegos de vectores. Python, con una V_BE ideal, y ngspice, con el modelo completo, coinciden en milivoltios: con esta polarización, los detalles del transistor apenas importan.

## En la mesa

Monta el amplificador de referencia en la placa de prototipos con una pila de 9 V, sin condensadores todavía (los añadirá el capítulo 9). Mide con el polímetro, respecto a masa, V_B, V_E y V_C, y la tensión de la pila (si no está a 9 V, escala lo esperado). Mide también R1, R2, RC y RE antes de montarlas y apunta sus valores.

| Medida | Simulado | Margen (Monte Carlo, 90 %) | Peor caso |
|---|---|---|---|
| V_B | 1,338 V | 1,25–1,41 V | — |
| V_E | 0,693 V | 0,61–0,76 V | — |
| V_C | 5,756 V | 5,39–6,21 V | 4,82–6,68 V |

Con tus resistencias medidas, recalcula con `punto(...)`: deberías caer a pocos milivoltios de lo medido, y lo que quede es tu β y tu V_BE. No intentes sacar β de I_C/I_E: una diferencia del 1 % entre las dos es β = 100, al nivel de la tolerancia de las resistencias.

## Avería

Un lector monta el amplificador y no da señal. Mide: V_C = 9,0 V y V_E = 0 V. El transistor está cortado. ¿Qué componente falla? Ayúdale con una tercera medida, V_B, que puede dar tres resultados: 0 V, 1,36 V o 2,3 V. ¿Qué significa cada uno?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Con el transistor cortado no pasa corriente por R_C ni por R_E: por eso V_C = V_CC y V_E = 0. Lo que falta es saber por qué no conduce, y V_B lo dice:

- **V_B = 0 V**: a la base no llega tensión. R1 está abierta, mal insertada en la placa o es de un valor enorme (una banda leída mal), o la base está a masa por un cortocircuito.
- **V_B = 1,36 V**: el divisor está bien, pero da justo su tensión **sin carga**, 9·10/66 = 1,364 V, en lugar de los 1,338 V del circuito funcionando. Nadie le está pidiendo corriente: la base o el emisor del transistor no están conectados (una pata fuera de su fila de la placa, una soldadura fría o el transistor montado con las patas en otro orden). Para distinguirlo, mide en la propia pata del transistor y no en la resistencia.
- **V_B = 2,3 V** no es compatible con el síntoma: es lo que pasa con R2 abierta, pero entonces el transistor no se corta, **se satura**. La base, sin R2, recibe toda la corriente de R1, y la simulación da V_B = 2,34 V, V_E = 1,66 V y V_C = 1,74 V.

```spice
Amplificador de referencia con R2 abierta y con R1 abierta
.include modelos.lib
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 1e12
RC vcc c 4.7k
RE e 0 1k
Q1 c b e Q2N3904
.control
op
print v(b)  $ => 2,336 V
print v(c)  $ => 1,738 V
alter R2 = 10k
alter R1 = 1e12
op
print v(b)  $ => 0 V ±0,001
print v(c)  $ => 9 V ±0,001
.endc
.end
```

«Cortado» no señala a R2, sino a lo contrario. Con tres medidas de continua y la cuenta del divisor se localiza la avería sin desmontar nada.
</details>

## Resumen

- El punto de trabajo es el punto de la recta de carga en el que se queda el transistor sin señal; centrado, permite la máxima excursión simétrica.
- La polarización por corriente de base fija hace I_C proporcional a β: con β de 100 a 300, el colector va de casi el corte a la mitad. No se usa.
- El divisor con resistencia de emisor fija V_B y, con ella, I_E = (V_B − V_BE)/R_E. El cálculo con Thévenin de la base: I_E = (V_TH − V_BE)/(R_E + R_TH/(β + 1)).
- El amplificador de referencia (56 k, 10 k, 4,7 k, 1 k a 9 V): V_B = 1,34 V, V_E = 0,69 V, V_C = 5,76 V, I_C = 0,69 mA.
- Sensibilidad a β: S_β = (R_TH + R_E)/(R_TH + (β + 1)·R_E), 0,04 en el circuito de referencia. La temperatura actúa por V_BE: unos 1,7 µA por grado.
- La realimentación colector-base mejora la fija, pero queda lejos del divisor. En el MOSFET, el divisor con resistencia de fuente es aún más necesario, por la dispersión del umbral.
- Peor caso (todas las esquinas) garantiza; Monte Carlo dice lo probable. ngspice 47 no tiene `.step`, pero sí bucles en `.control`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la resistencia de emisor hace que I_C casi no dependa de β? Explícalo sin fórmulas.</summary>

Porque la tensión de base la fija el divisor y la del emisor va unos 0,65 V por debajo, casi sin importar la corriente (60 mV por década). Así que la tensión en R_E está fijada, y con ella la corriente de emisor, por la ley de Ohm. Si el transistor tuviera más β, pediría menos corriente de base, pero la corriente de emisor sería la misma, porque la impone R_E. β solo interviene a través de la corriente de base que «roba» al divisor, y con un divisor que conduce cuarenta veces esa corriente, el efecto es pequeño.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres el colector del amplificador de referencia más centrado, hacia 4,5 V, cambiando solo R2. ¿Qué valor necesitas y qué valor E12 usarías?</summary>

Con V_C = 4,5 V, I_C = 4,5/4,7 kΩ ≈ 0,957 mA, y por la función `punto` se busca la R2 que la da:

```python
def buscar_r2(objetivo, bajo=5e3, alto=20e3):
    for _ in range(60):
        medio = (bajo + alto) / 2
        if punto(r2=medio)[2] > objetivo:
            bajo = medio
        else:
            alto = medio
    return medio

r2 = buscar_r2(4.5)
print(round(r2))  # => 12651
print(round(punto(r2=12e3)[2], 2), round(punto(r2=15e3)[2], 2))  # => 4.8 3.47
```

Hacen falta unos 12,7 kΩ; con E12, 12 kΩ da V_C = 4,80 V (15 kΩ ya lo baja a 3,47 V). La búsqueda es una bisección: como V_C baja al subir R2, si con el valor medio V_C queda por encima del objetivo, hay que subir R2. Con 12 kΩ el colector queda más centrado a costa de un 30 % más de corriente de reposo. El libro mantiene 10 kΩ porque los capítulos siguientes usan esos valores.
</details>

<details class="ej" markdown="1">
<summary>3. En la placa de un sensor barato, un 2N3904 está polarizado con una sola resistencia de 1,5 MΩ a la base desde 5 V y R_C = 2,2 kΩ. En verano la lectura se desvía. ¿Qué le pasa y cómo lo arreglarías?</summary>

Es polarización fija: I_C = β·(5 − 0,65)/1,5 MΩ ≈ β·2,9 µA, de 0,67 mA (V_C ≈ 3,5 V) con β = 230 a 0,87 mA (3,1 V) con 300. El β real sube con la temperatura: en verano, la corriente sube y el colector baja, y con ellos la ganancia (proporcional a I_C, capítulo 9). El arreglo es el divisor con resistencia de emisor: base hacia 1,2 V y R_E de 680 Ω (unos 0,8 mA), desacoplada con un condensador si hace falta ganancia.
</details>
