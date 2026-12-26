# Elegir componentes

Hasta ahora, el buck de referencia ha vivido en el simulador con piezas de mentira: una bobina de 100 µH y 50 mΩ, un condensador de 100 µF y 50 mΩ, modelos de MOSFET y de diodo ajustados a valores típicos. En la mesa hay que comprar piezas con número de referencia, y cada una trae una hoja de datos con decenas de cifras, de las que solo unas pocas importan para este circuito. Este capítulo es el paso del esquema a la lista de materiales.

Vas a elegir, con hojas de datos reales, la bobina, el condensador de salida y el de entrada del buck de referencia, a comprobar el MOSFET y el diodo, y a calcular la eficiencia repartiendo las pérdidas componente a componente. Luego compararás esa cuenta con la simulación, que mide la potencia de cada pieza. Al terminar sabrás qué buscar en la hoja de una bobina (y qué dos corrientes distintas da), por qué el condensador de salida se elige por su ESR y no por su capacidad, por qué un cerámico de 22 µF a 12 V no tiene 22 µF y dónde se va cada milivatio de un convertidor.

## Las especificaciones de partida

Antes de abrir ningún catálogo, hay que escribir qué tiene que hacer el convertidor, con márgenes:

- **Entrada**: 12 V de una fuente de laboratorio. Para no diseñar al límite, supón que puede variar entre 10 y 14 V (un adaptador de pared barato, o una batería de plomo, se mueven en ese rango).
- **Salida**: 5 V y hasta 1 A, con un rizado de salida de menos de 50 mV pico a pico (un 1 %).
- **Frecuencia**: 100 kHz, la del ATmega con `ICR1 = 159` (capítulo 12).
- **Temperatura ambiente**: hasta 40 °C, dentro de una caja sin ventilación.

Con esto, las cuentas del capítulo 12 dan los esfuerzos de cada componente en el **peor caso**, que no siempre es el nominal: el rizado de corriente es máximo con la entrada máxima, y la corriente del MOSFET, con la mínima.

```python
vsal, i_sal, f, l = 5.0, 1.0, 100e3, 100e-6

def esfuerzos(vin):
    d = vsal / vin
    di = vsal * (1 - d) / (l * f)
    i_pico = i_sal + di / 2
    i_cin_rms = i_sal * (d * (1 - d)) ** 0.5
    return round(d, 3), round(di, 3), round(i_pico, 3), round(i_cin_rms, 3)

for vin in (10.0, 12.0, 14.0):
    print(vin, esfuerzos(vin))
```

```text
10.0 (0.5, 0.25, 1.125, 0.5)
12.0 (0.417, 0.292, 1.146, 0.493)
14.0 (0.357, 0.321, 1.161, 0.479)
```

El pico de corriente de la bobina, en el peor caso, es de 1,16 A; la corriente eficaz del condensador de entrada, de 0,5 A con 10 V de entrada (es máxima con `D = 0,5`).

## La bobina

Para la bobina hay que mirar cuatro cifras en la hoja de datos:

1. **Inductancia y tolerancia.** 100 µH, normalmente ±20 %. Con 80 µH, el rizado subiría a `0,32/0,8 = 0,40 A`: hay que comprobar que el diseño lo aguanta.
2. **Resistencia en continua (DCR)**, típica y máxima. Es la pérdida de conducción de la bobina: `I_rms² · DCR`.
3. **Corriente nominal** (*rated current*, `I_R` o `I_rms`): la que la calienta un número de grados determinado, normalmente 40 K, por sus propias pérdidas en el hilo. Es un límite **térmico**: se compara con la corriente eficaz.
4. **Corriente de saturación** (`I_sat`): aquella con la que la inductancia ha caído un porcentaje dado (10 %, 20 %, 30 %, según el fabricante) porque el núcleo se satura (capítulo 4). Es un límite **magnético**: se compara con el **pico**, y por encima la inductancia se desploma y la corriente se dispara.

Las dos corrientes miden cosas distintas y cada fabricante las define a su manera, así que hay que leer siempre la condición. Tres bobinas blindadas de 100 µH, según sus hojas de datos:

| Bobina | DCR | Corriente nominal | Saturación | Tamaño |
|---|---|---|---|---|
| Würth Elektronik 7447709101 (WE-PD, 1210) | 100 mΩ típ., 110 mΩ máx. | 2,5 A (ΔT = 40 K) | 3,1 A (−10 % de L) | 12 × 12 × 10 mm |
| Coilcraft MSS1278-104 | 135 mΩ típ., 150 mΩ máx. | 1,5 A (ΔT = 20 °C); 2,2 A (ΔT = 40 °C) | 2,88 A (−10 % de L) | 12,3 × 12,3 × 8 mm |
| Bourns SRR1260-101M | 180 mΩ máx. | 1,7 A (ΔT = 40 °C típ.) | 1,7 A típ. (−25 % de L) | 12,5 × 12,5 × 6 mm |

Datos de las hojas de datos de Würth Elektronik (7447709101, versión 004.001), Coilcraft (MSS1278, documento 322-1) y Bourns (serie SRR1260). Las tres sirven en cuanto a corriente nominal. En saturación, la Bourns se queda corta: con 1,16 A de pico está por debajo de su `I_sat`, pero esa cifra ya supone un 25 % de caída de inductancia, y en un cortocircuito o en el arranque el pico es mucho mayor. La Würth y la Coilcraft tienen más del doble de margen. Elegimos la **Würth 7447709101**: la menor DCR y la mayor corriente de saturación de las tres.

Fíjate en un detalle: la DCR de la Würth, 100 mΩ, es el doble de los 50 mΩ del modelo del buck de referencia. Ninguna de estas tres bobinas de 12 mm llega a 50 mΩ con 100 µH; haría falta un núcleo más grande. El buck de referencia es un diseño de libro, un poco optimista en eso, y aquí verás cuánto cuesta en rendimiento la bobina real.

¿Cuánto se calienta? La corriente nominal de la Würth, 2,5 A, la calienta 40 K. El calentamiento es proporcional a la potencia, y la potencia, al cuadrado de la corriente:

```python
i_rms = (1.0**2 + 0.292**2 / 12) ** 0.5      # continua más el diente de sierra
dcr_max = 0.110
print(round(i_rms, 4))  # => 1.0035
print(round(i_rms**2 * dcr_max, 3))  # => 0.111
print(round(40 * (i_rms / 2.5) ** 2, 1))  # => 6.4
```

Unos 0,11 W y unos 6 °C sobre el ambiente: nada. El diente de sierra apenas sube la corriente eficaz (0,35 %), porque el rizado es pequeño frente a la continua. Falta una pérdida que la hoja de datos no da: la del **núcleo** (histéresis y corrientes de Foucault, capítulo 4), que depende de la amplitud del rizado de flujo y de la frecuencia. Würth la calcula con una herramienta en línea de su web; con un rizado del 29 % a 100 kHz en una ferrita es pequeña frente a la del hilo, pero no tengo una cifra comprobada que darte, así que en la cuenta de pérdidas se queda fuera, dicho.

## El condensador de salida

El capítulo 12 dejó claro qué manda en el rizado de salida: la ESR. Con 0,29 A de rizado de corriente (0,32 A con 14 V), para menos de 50 mV:

```python
di_max, objetivo, f = 0.321, 0.050, 100e3
print(round(objetivo / di_max * 1e3))  # => 156
c_min = di_max / (8 * f * objetivo)
print(round(c_min * 1e6, 1))  # => 8.0
print(round(di_max / 12**0.5 * 1e3))  # => 93
```

La ESR tiene que ser menor de 156 mΩ (algo menos, para dejar sitio a la parte capacitiva) y la capacidad, solo por rizado, bastaría con 8 µF. La corriente eficaz por el condensador, 93 mA. Los 100 µF no los pide el rizado: los pide la **respuesta a un escalón de carga** (cuando la carga pasa de 0,5 a 1 A de golpe, el condensador la sostiene hasta que el lazo de control reacciona; capítulo 19) y la estabilidad del lazo. Dos candidatos de 100 µF, según sus hojas de datos:

| Condensador | Tipo | ESR o impedancia a 100 kHz | Corriente de rizado | Vida | Tamaño |
|---|---|---|---|---|---|
| Panasonic EEU-FR1E101 (25 V) | electrolítico de aluminio, baja impedancia | 0,130 Ω máx. a 20 °C; 0,430 Ω máx. a −10 °C | 455 mA (100 kHz, 105 °C) | 5000 h a 105 °C | ø6,3 × 11,2 mm |
| Panasonic OS-CON 16SVPT100M (16 V) | aluminio con polímero conductor | 24 mΩ máx. (100–300 kHz, 20 °C) | 2490 mA (100 kHz, 105 °C) | 20 000 h a 105 °C | ø6,3 × 6,4 mm |

Datos de las hojas de Panasonic de la serie FR-A (septiembre de 2025) y de la serie SVPT (marzo de 2023). El electrolítico cumple a 20 °C: `0,321 · 0,130 ≈ 42 mV`, justo. Pero su impedancia se triplica en frío: a −10 °C, el rizado subiría a unos 140 mV. El electrolito líquido conduce peor cuanto más frío está; el polímero sólido varía mucho menos con la temperatura (capítulo 4), aunque la hoja del OS-CON no da su ESR a −10 °C: si tu aparato trabaja en frío, pide el dato al fabricante. El polímero da unos 8 mV en el peor caso, cabe en menos de la mitad de volumen y su corriente de rizado admisible es veinte veces mayor que la que necesitamos.

```python
di = 0.321
for nombre, esr in (("FR a 20 °C", 0.130), ("FR a -10 °C", 0.430), ("OS-CON", 0.024)):
    print(nombre, round(di * esr * 1e3, 1), "mV")
```

```text
FR a 20 °C 41.7 mV
FR a -10 °C 138.0 mV
OS-CON 7.7 mV
```

Elegimos el **OS-CON 16SVPT100M**, con 16 V de tensión nominal para 5 V de trabajo (un margen amplio). Si el presupuesto manda, el FR sirve en interiores. El modelo del buck de referencia, con 50 mΩ, queda entre los dos.

!!! nota "La ESR también mueve el lazo de control"
    La ESR y la capacidad forman un cero en la respuesta en frecuencia de la salida, en `1/(2π·ESR·C)`: 32 kHz con los 50 mΩ del modelo, 66 kHz con el polímero y 12 kHz con el electrolítico. Ese cero ayuda a estabilizar el control en modo tensión (capítulo 18), y cambiar de un condensador a otro sin revisar la compensación puede volver oscilante un convertidor que funcionaba. La ESR no es solo una pérdida.

¿Cuánto dura? La vida de un electrolítico se da a su temperatura máxima, y la regla empírica habitual es que se duplica por cada 10 °C por debajo (capítulo 4). El condensador de salida apenas se calienta por sí mismo (93 mA en 24 mΩ son 0,2 mW), así que su temperatura es la de su entorno: si está pegado al diodo, a 60 °C, el FR tendría `5000 · 2^4,5 ≈ 113 000` horas, unos trece años encendido sin parar. Los polímeros envejecen de otra manera; consulta la fórmula de vida de su fabricante.

## El condensador de entrada

El condensador de entrada lo tiene más difícil que el de salida. La corriente que toma el MOSFET son pulsos de 1 A durante `D·T` y nada el resto; la fuente, a través de sus cables, solo puede dar la media, 0,42 A. La diferencia la pone el condensador de entrada: 0,58 A de salida mientras el MOSFET conduce y 0,42 A de entrada mientras no. Su corriente eficaz, `I·√(D·(1 − D))`, es de casi 0,5 A, cinco veces la del condensador de salida, y la tensión de entrada se ondula:

```text
ΔVin ≈ Isal · D·(1 − D) / (f · Cin)
```

El buck de referencia lleva un cerámico de 22 µF. Elijamos uno concreto: el Murata GRM32ER71E226K, de 22 µF ±10 %, 25 V, X7R, en encapsulado 1210, según la ficha del fabricante. Pero los cerámicos de clase 2 (X5R, X7R) **pierden capacidad con la tensión continua** (capítulo 4). Los datos característicos de Murata para esta pieza (típicos, no garantizados, a 25 °C) dan:

| Tensión continua | Capacidad |
|---|---|
| 0 V | 23,8 µF |
| 5 V | 19,1 µF |
| 12 V | 9,2 µF |
| 25 V | 4,3 µF |

A 12 V quedan **9,2 µF**: el 42 % de lo que pone en la etiqueta. El rizado de entrada:

```python
i_sal, d, f = 1.0, 0.43, 100e3
for c in (22e-6, 9.2e-6):
    print(round(i_sal * d * (1 - d) / (f * c), 3))
```

```text
0.111
0.266
```

Con la capacidad real, 0,27 V pico a pico en lugar de 0,11 V. Y la fuente no está pegada a la placa: sus cables tienen inductancia (alrededor de 1 µH por metro de par de cables separados) y forman un circuito resonante con el condensador. Simulado con un cable de 1 µH y 50 mΩ entre la fuente y la placa, primero con los 22 µF nominales y luego con los 9,2 µF reales (los modelos `potencia.lib` del capítulo 1):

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

![Esquema eléctrico de la entrada del buck con el cable de la fuente. La fuente de laboratorio de 12 V está unida a la placa por un cable modelado como una bobina Lcable de 1 µH en serie con una resistencia Rcable de 50 mΩ. En la placa, en el nodo vin, el condensador cerámico Cin de 22 µF nominales (9,2 µF reales a 12 V), con 5 mΩ de ESR, va a masa, y de vin sale la corriente pulsada del MOSFET hacia el resto del buck, representado como un bloque. La corriente del MOSFET (pulsos de 1 A) la da Cin; por el cable pasa solo la media, 0,43 A.](figures/14-input-loop.svg "La entrada del buck: los pulsos de corriente del MOSFET los da el condensador de entrada, y el cable de la fuente, con su inductancia, solo la media")

```spice
Buck de referencia: rizado de entrada con el cable de la fuente
.include potencia.lib
Vfuente f 0 12
Lcable f f1 1u
Rcable f1 vin 50m
Cin vin cn 22u
RCin cn 0 5m
Vg g 0 PULSE(12 0 0 20n 20n 4.3u 10u)
M1 sw g vin vin MIRF9540N
D1 0 sw DSS34
L1 sw l 100u
RL1 l sal 50m
C1 sal c 100u
RC1 c 0 50m
Rcarga sal 0 5
.control
tran 20n 8m 0 20n uic
meas tran rizado22 pp v(vin) from=7.9m to=8m
print rizado22  $ => 127 mV ±3 %
alter Cin 9.2u
tran 20n 8m 0 20n uic
meas tran rizado9 pp v(vin) from=7.9m to=8m
print rizado9  $ => 347 mV ±3 %
.endc
.end
```

127 mV con 22 µF y 347 mV con los 9,2 µF reales: algo más que la estimación, porque el cable y el condensador resuenan cerca de la frecuencia de conmutación (con 9,2 µF y 1 µH, a unos 52 kHz). Un rizado de entrada de un tercio de voltio no rompe nada en este circuito, pero se propaga por los cables a todo lo que cuelgue de la misma fuente, y radia (capítulo 26). La solución habitual: **dos cerámicos en paralelo**, o uno de 50 V (que a 12 V pierde menos capacidad), pegados al MOSFET y al diodo, y un electrolítico de 47–100 µF en la entrada de la placa que amortigüe la resonancia del cable con su ESR. La corriente eficaz no es problema para el cerámico: 0,5 A en sus pocos miliohmios son un milivatio.

## El MOSFET y el diodo

El MOSFET y el diodo los eligió el capítulo 1; aquí se comprueba que aguantan, con las cifras de sus hojas. Del **IRF9540N** (hoja de datos de Infineon, revisión 2.1): −100 V de tensión máxima (sobra: ve 12 V más picos), R_DS(on) de **0,117 Ω máximo** con −10 V de puerta a 25 °C, carga de puerta total de 97 nC máximo (medida con 80 V, más que nuestros 12 V), tiempos de subida y bajada típicos de 67 y 51 ns (con 50 V, 11 A y una resistencia de puerta de 5,1 Ω, otro punto de trabajo), y 62 °C/W de resistencia térmica de la unión al ambiente sin disipador, en TO-220. Del **SS34** (hoja de onsemi SS39/D, revisión 5): 40 V, 3 A de media, una caída de **0,5 V máximo con 3 A** a 25 °C y una corriente inversa de **0,5 mA máximo a 25 °C y 20 mA a 100 °C** con su tensión nominal. La hoja no da la caída con 1 A en una tabla, solo en una curva típica.

Ese último dato merece atención: la corriente de fugas de un Schottky crece muchísimo con la temperatura (se multiplica por 40 entre 25 y 100 °C, según la hoja), y mientras el MOSFET conduce, el diodo tiene 12 V en inversa. En el peor caso, y si se calienta mucho, la fuga es otra pérdida: hasta `12 V · 20 mA · 0,43 ≈ 0,1 W`, menos en realidad porque esos 20 mA se miden a 40 V. Es el precio de la caída baja del Schottky: barrera más baja, más fugas. Un diodo de 40 V en un circuito de 12 V es una buena elección; uno de 100 V tendría menos fugas y más caída.

## Repartir las pérdidas

Con todo elegido, las pérdidas de cada componente, primero con los valores **típicos** de los modelos del libro (para compararlas con la simulación) y luego con los **máximos** de las hojas y las piezas elegidas (para diseñar):

- **MOSFET, conducción**: `I_rms² · R_DS(on)`, con `I_rms = √(D·(I² + ΔI²/12))`, la corriente eficaz de un trozo de diente de sierra de duración `D·T`.
- **MOSFET, conmutación**: en cada transición, durante el tiempo de subida o de bajada, el MOSFET tiene a la vez tensión y corriente (capítulo 7). La estimación de primer orden: `½ · Vin · I · (t_r + t_f) · f`.
- **MOSFET, puerta**: el driver carga y descarga la puerta cada periodo, `Qg · Vg · f`. No se disipa en el MOSFET sino en el driver, pero sale de la misma fuente.
- **Diodo**: `Vf · I · (1 − D)`, más las fugas.
- **Bobina**: `I_rms² · DCR` (más el núcleo, que dejamos fuera).
- **Condensadores**: `I_rms² · ESR` de cada uno.

```python
from math import sqrt

def perdidas(i, d, di, rds, t_sw, vf, dcr, esr_sal, qg=0.0, vin=12.0, f=100e3):
    i_rms_m = sqrt(d * (i**2 + di**2 / 12))
    return {
        "MOSFET conducción": i_rms_m**2 * rds,
        "MOSFET conmutación": 0.5 * vin * i * t_sw * f,
        "puerta (driver)": qg * 10 * f,
        "diodo": vf * i * (1 - d),
        "bobina": (i**2 + di**2 / 12) * dcr,
        "condensador de salida": di**2 / 12 * esr_sal,
        "condensador de entrada": i**2 * d * (1 - d) * 0.005,
    }

# Típicos del modelo (para comparar con la simulación): 0,98 A, D = 0,43.
tipico = perdidas(0.98, 0.43, 0.30, rds=0.093, t_sw=0, vf=0.37, dcr=0.050, esr_sal=0.050)
print(round(tipico["MOSFET conducción"], 4))  # => 0.0387
print(round(tipico["diodo"], 3))  # => 0.207
print(round(tipico["bobina"], 4))  # => 0.0484
print(round(sum(tipico.values()), 3))  # => 0.295
```

Sin pérdidas de conmutación (que dependen del driver), la cuenta con los valores típicos da 0,30 W. La simulación mide la potencia media de cada componente multiplicando su tensión por su corriente, con fuentes de 0 V en serie para leer las corrientes:

```spice
Buck de referencia: reparto de perdidas
.include potencia.lib
Vin vin 0 12
Cin vin 0 22u
Vg g 0 PULSE(12 0 0 20n 20n 4.3u 10u)
Vm vin s 0
M1 sw g s s MIRF9540N
Vd 0 da 0
D1 da sw DSS34
L1 sw l 100u
RL1 l sal 50m
C1 sal c 100u
RC1 c 0 50m
Rcarga sal 0 5
.control
tran 10n 8m 0 10n uic
let pm = (v(s)-v(sw))*i(Vm)
let pd = -v(sw)*i(Vd)
let pl = i(L1)*i(L1)*0.05
let pc = v(c)*v(c)/0.05
let psal = v(sal)*v(sal)/5
let pent = -12*i(Vin)
meas tran pmos avg pm from=7m to=8m
meas tran pdiodo avg pd from=7m to=8m
meas tran pbobina avg pl from=7m to=8m
meas tran pcond avg pc from=7m to=8m
meas tran ps avg psal from=7m to=8m
meas tran pe avg pent from=7m to=8m
let perdidas = pe - ps
print pmos  $ => 47,7 mW ±3 %
print pdiodo  $ => 206 mW
print pbobina  $ => 48,5 mW
print pcond  $ => 0,37 mW ±3 %
print perdidas  $ => 300 mW ±2 %
.endc
.end
```

| Componente | Cuenta (típicos) | Simulación |
|---|---|---|
| Diodo | 207 mW | 206 mW |
| Bobina (DCR) | 48 mW | 48 mW |
| MOSFET | 39 mW (solo conducción) | 48 mW |
| Condensador de salida | 0,4 mW | 0,4 mW |
| **Total** | 295 mW | 300 mW |

La cuenta acierta en todo salvo en el MOSFET, y la diferencia, 9 mW, es la conmutación: con una puerta ideal que salta en 20 ns, el MOSFET del modelo pasa por la zona de tensión y corriente simultáneas muy deprisa. Con el driver real del capítulo 8 tardará más, y esa pérdida crecerá. El reparto es la lección: **el diodo es el 70 % de las pérdidas**. Si quisieras mejorar el rendimiento, el primer paso no sería un MOSFET mejor ni una bobina más gorda: sería un buck síncrono.

![Gráfico de barras horizontales con las pérdidas del buck de referencia simuladas, en milivatios: diodo 206, MOSFET 48, bobina 48, condensador de salida 0,4. La barra del diodo es más de cuatro veces más larga que cualquiera de las otras.](figures/14-loss-breakdown.svg "Reparto de las pérdidas del buck de referencia en la simulación: el diodo se lleva el 70 %")

Ahora el diseño, con los máximos de las hojas de datos y las piezas elegidas (Würth de 110 mΩ máximo, OS-CON de 24 mΩ), los tiempos de conmutación de la hoja del IRF9540N como estimación pesimista, la carga de puerta máxima y la caída máxima del SS34 (medida con 3 A: con 1 A será menor):

```python
peor = perdidas(1.0, 0.44, 0.29, rds=0.117, t_sw=(67 + 51) * 1e-9, vf=0.5,
                dcr=0.110, esr_sal=0.024, qg=97e-9)
for nombre, p in peor.items():
    print(f"{nombre}: {p * 1e3:.0f} mW")
total = sum(peor.values())
print(round(total, 2))  # => 0.61
print(round(5.0 / (5.0 + total), 3))  # => 0.891
```

```text
MOSFET conducción: 52 mW
MOSFET conmutación: 71 mW
puerta (driver): 97 mW
diodo: 280 mW
bobina: 111 mW
condensador de salida: 0 mW
condensador de entrada: 1 mW
```

Con todo en el peor caso, 0,61 W de pérdidas y un rendimiento del 89 %; con valores típicos, el 94 % de la simulación. El rendimiento real de tu montaje estará entre los dos, más cerca del típico. Para comparar con la simulación, cambia en la netlist la bobina y el condensador por los elegidos (`alter RL1 0.1` y `alter RC1 0.024`): el rendimiento baja del 94,1 % al 93,2 %, la salida queda en 4,86 V y el rizado baja a 7 mV.

```spice
Buck con la bobina y el condensador elegidos
.include potencia.lib
Vin vin 0 12
Cin vin 0 22u
Vg g 0 PULSE(12 0 0 20n 20n 4.3u 10u)
M1 sw g vin vin MIRF9540N
D1 0 sw DSS34
L1 sw l 100u
RL1 l sal 100m
C1 sal c 100u
RC1 c 0 24m
Rcarga sal 0 5
.control
tran 10n 8m 0 10n uic
meas tran vsal avg v(sal) from=7m to=8m
meas tran rizado pp v(sal) from=7.9m to=8m
meas tran ient avg i(vin) from=7m to=8m
let eta = vsal*vsal/5/(-12*ient)
print vsal  $ => 4,86 V
print rizado  $ => 7,3 mV ±5 %
print eta  $ => 0,932
.endc
.end
```

## ¿Hace falta disipador?

Con las pérdidas en la mano, la temperatura de cada semiconductor sale de su resistencia térmica (capítulo 2): `Tj = Ta + P · RθJA`. Con 40 °C de ambiente y las pérdidas pesimistas:

```python
ta = 40.0
mosfet = 0.052 + 0.071        # conducción y conmutación; la puerta se disipa en el driver
diodo = 0.280 + 0.05          # caída y algo de fugas en caliente
print(round(ta + mosfet * 62))  # => 48
print(round(ta + diodo * 55))  # => 58
```

El MOSFET, en TO-220 y sin disipador, sube a unos 48 °C; el SS34, con su resistencia térmica de 55 °C/W sobre una isla de cobre de 14 × 14 mm (la condición de la hoja de onsemi), a unos 58 °C. Ninguno necesita disipador. Pero fíjate en que la cifra del diodo **depende del cobre de la placa**: en una placa de prototipos, con el diodo colgando de sus patas, su resistencia térmica sería mucho mayor. El disipador del diodo de un buck es la placa.

## En la mesa

Monta el buck con las piezas elegidas: la Würth 7447709101, el OS-CON 16SVPT100M (o el FR si es lo que tienes), dos GRM32ER71E226K en paralelo en la entrada, pegados al MOSFET, y un electrolítico de 100 µF y 25 V en los bornes de entrada de la placa. Gobierna la puerta como en el capítulo 12, con `D = 0,43`.

Para medir el rendimiento hacen falta cuatro medidas con buena precisión: tensión y corriente de entrada, tensión y corriente de salida. Mide las tensiones **en los bornes de la placa**, no en la fuente (los cables caen decenas de milivoltios con un amperio), y las corrientes con dos multímetros en serie o con la lectura de la fuente si te fías de ella. Valores esperados (simulados con la bobina y el condensador elegidos): 4,86 V en la salida, 0,97 A en la carga de 5 Ω, unos 0,42 A de entrada, un rendimiento del 93 %. Un error del 1 % en cada medida da un error de casi un 2 % en el rendimiento: si mides el 91 % o el 95 %, está dentro de lo razonable.

Después, toca (con cuidado y un dedo mojado primero) o mide con un termopar el diodo, el MOSFET y la bobina tras diez minutos. El diodo debe ser el más caliente.

## Avería

Un compañero ha montado el buck con una bobina de 100 µH «de las pequeñas», de tambor, sin blindar, que tenía en un cajón. La salida da 4,67 V en lugar de 4,90 V, el rendimiento ha bajado al 89 % y la bobina está caliente. Con una resistencia de 0,1 Ω en serie con la bobina, el osciloscopio muestra que la corriente ya no es un diente de sierra: sube despacio y, al final de cada encendido, se dispara en punta hasta unos 1,5 A. La hoja de esa bobina, cuando la encuentras, dice 0,3 Ω de DCR y menos de 1 A de corriente de saturación.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La forma de la corriente lo dice: la pendiente de subida es `(Vin − Vsal)/L`, y si la pendiente **aumenta** a medida que sube la corriente, es que la inductancia **disminuye**. El núcleo se satura cerca del pico (más de 1 A, por encima de lo que aguanta), la inductancia se desploma y la corriente se dispara. Además, la DCR de 0,3 Ω, seis veces la del modelo, se come tensión y calienta la bobina.

Simulado con una bobina saturable propia del capítulo: un subcircuito que integra la tensión en bornes para obtener el flujo (`v(phi)`, en weber) y calcula la corriente con una curva que se dispara al acercarse a la saturación. Con estos parámetros, la inductancia ha caído más de un 20 % hacia 0,9 A:

```spice
Buck con una bobina que se satura
.include potencia.lib
.subckt LSAT a b params: l0=100u isat=0.9 dcr=0.3
* Bobina controlada por flujo: v(phi) es la integral de la tension en bornes.
Bv phi 0 I=-v(a,m)
Cphi phi 0 1 ic=0
Rphi phi 0 1e9
Bi a m I=(v(phi)/{l0})*(1+pow(abs(v(phi))/({l0}*{isat}),6))
Rdcr m b {dcr}
.ends LSAT
Vin vin 0 12
Cin vin 0 22u
Vg g 0 PULSE(12 0 0 20n 20n 4.3u 10u)
M1 sw g vin vin MIRF9540N
D1 0 sw DSS34
Vl sw swl 0
X1 swl sal LSAT
C1 sal c 100u
RC1 c 0 50m
Rcarga sal 0 5
.control
tran 20n 8m 0 20n uic
meas tran vsal avg v(sal) from=7m to=8m
meas tran ipico max i(Vl) from=7.9m to=8m
meas tran ipp pp i(Vl) from=7.9m to=8m
meas tran ient avg i(vin) from=7m to=8m
let eta = vsal*vsal/5/(-12*ient)
print vsal  $ => 4,67 V
print ipico  $ => 1,52 A ±3 %
print ipp  $ => 0,93 A ±3 %
print eta  $ => 0,893
.endc
.end
```

El rizado de corriente se ha triplicado (0,93 A frente a 0,30 A) y el pico ha pasado de 1,13 A a 1,52 A: el MOSFET y el diodo conmutan más corriente y se calientan más, la corriente eficaz de la bobina sube y, con su DCR, la bobina se calienta, lo que baja aún más su corriente de saturación (la de las ferritas cae con la temperatura): un círculo vicioso. Con un lazo de control con limitación de corriente (capítulo 20), el convertidor lo notaría como una sobrecarga.

La solución es la bobina correcta: una blindada con una corriente de saturación de al menos 1,5–2 veces el pico. Para reconocer una bobina saturada en la mesa, sin hoja de datos, la pista es esa: la corriente en punta de flecha al final de cada encendido.
</details>

## Resumen

- Diseña con el peor caso de cada esfuerzo: el rizado y el pico de la bobina, con la entrada máxima; la corriente eficaz del condensador de entrada, con `D = 0,5`.
- Una bobina tiene dos corrientes: la **nominal** (térmica, se compara con la corriente eficaz) y la de **saturación** (magnética, se compara con el pico, con margen). Lee siempre la condición de cada una.
- La Würth 7447709101 (100 mΩ típicos, 2,5 A, 3,1 A de saturación) sirve para el buck de referencia; su DCR es el doble de la del modelo.
- El condensador de salida se elige por la ESR, en frío y en caliente: el electrolítico FR cumple a 20 °C con 42 mV, pero a −10 °C daría 140 mV; el polímero OS-CON da 8 mV en el peor caso.
- Un cerámico X7R de 22 µF y 25 V tiene unos 9,2 µF a 12 V: pon dos, o uno de más tensión, y un electrolítico que amortigüe la resonancia con el cable.
- Las pérdidas del buck de referencia se reparten así en la simulación: diodo 206 mW, MOSFET 48 mW, bobina 48 mW. La cuenta a mano coincide salvo en la conmutación, que depende del driver.
- Con los máximos de las hojas, el rendimiento es del 89 %; con los típicos, del 93–94 %. Ninguna pieza necesita disipador, pero el diodo necesita cobre en la placa.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En la hoja de una bobina lees «I_R = 2 A, I_sat = 1,2 A». ¿Sirve para un buck con 1 A de carga y 0,3 A de rizado? ¿Y otra con «I_R = 1,2 A, I_sat = 2 A»?</summary>

La primera, no: el pico es `1 + 0,3/2 = 1,15 A`, prácticamente en su corriente de saturación. La inductancia ya habría caído el porcentaje que defina la hoja (10, 20 o 30 %), el rizado crecería y en cualquier transitorio (arranque, escalón de carga, cortocircuito) el núcleo se saturaría del todo. Que aguante 2 A térmicamente da igual: el problema es magnético.

La segunda, sí, con poco margen térmico: la corriente eficaz es de 1,004 A frente a 1,2 A nominales, así que se calentará algo menos de `(1,004/1,2)² ≈ 70 %` de los grados que defina su corriente nominal (si son 40 K, unos 28 K). Con 40 °C de ambiente, la bobina quedaría cerca de 70 °C: aceptable, pero no en una caja cerrada al sol. Su saturación, con 2 A, deja un margen de 1,7 veces sobre el pico.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Cuánto mejoraría el rendimiento del buck de referencia si el diodo se sustituye por un MOSFET de canal N de 20 mΩ (buck síncrono)? ¿Qué pérdidas nuevas aparecen?</summary>

El diodo pierde `0,37 V · 0,98 A · 0,57 ≈ 0,207 W`. Un MOSFET de 20 mΩ que conduce durante `(1 − D)·T` pierde `I_rms² · R`:

```python
i, d, di = 0.98, 0.43, 0.30
i_rms2 = (1 - d) * (i**2 + di**2 / 12)
p_mos = i_rms2 * 0.020
print(round(p_mos * 1e3, 1))  # => 11.0
print(round((0.207 - p_mos) * 1e3))  # => 196
```

Unos 11 mW frente a 207 mW: se ahorran casi 0,2 W y el rendimiento pasaría del 94 % a casi el 98 %. A cambio: un segundo driver (el MOSFET inferior también hay que moverlo), los **tiempos muertos** (capítulo 8) durante los que conduce el diodo interno del MOSFET, con su caída y su recuperación inversa, y la carga de puerta del segundo MOSFET. Y el riesgo de *shoot-through* si los dos MOSFET conducen a la vez. Por eso los bucks síncronos casi siempre son integrados, con los tiempos muertos ajustados de fábrica.
</details>

<details class="ej" markdown="1">
<summary>3. La lista de materiales que te propone una IA para el buck de referencia lleva un condensador de salida «100 µF, 6,3 V, X5R, 1206» por ser pequeño y tener una ESR muy baja. ¿Qué compruebas?</summary>

Dos cosas. La primera, el **efecto de la tensión continua**: un X5R de 6,3 V trabajando a 5 V está al 80 % de su tensión nominal, y los cerámicos de clase 2 en encapsulados pequeños pierden con frecuencia más de la mitad de su capacidad en esas condiciones. Hay que mirar la curva de capacidad frente a tensión continua del fabricante (como la de Murata de la sección del condensador de entrada); con un 70 % de pérdida, quedarían unos 30 µF. El rizado seguiría siendo pequeño (`0,3/(8 · 100 kHz · 30 µF) ≈ 12 mV`, más una ESR de pocos miliohmios), así que por rizado podría valer.

La segunda, el **lazo de control**: con una ESR de pocos miliohmios, el cero de la ESR se va a varios megahercios y deja de ayudar a la estabilidad. Un buck en modo tensión compensado para un electrolítico (con su cero a 32 kHz) puede oscilar con cerámicos. Habría que recalcular la compensación (capítulos 18 y 19) o usar control en modo corriente (capítulo 20), que se lleva mejor con cerámicos. Y el margen de tensión de 6,3 V para 5 V es escaso: mejor 10 V o 16 V.
</details>
