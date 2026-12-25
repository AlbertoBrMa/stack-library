# Sensores y acondicionamiento

Una célula de carga de báscula de cocina da 5 mV con un kilo encima. El ADC del ATmega (capítulo 16 de *Electrónica digital*) tiene escalones de 4,9 mV: conectada directamente, la báscula entera cabría en **un escalón**. Un termopar da 41 µV por grado; un fotodiodo, una corriente; una NTC, una resistencia exponencial. El ADC quiere una tensión de 0 a 5 V, lo más ancha posible, desde una fuente de baja impedancia. **Acondicionar** es traducir la señal a eso sin estropearla.

Verás los casos típicos: el puente de Wheatstone con galgas y su amplificador de instrumentación (la base de la báscula del capítulo 28), la NTC linealizada, el termopar y el fotodiodo con transimpedancia. Al terminar sabrás calcular la etapa de cada uno y reconocer por qué una placa de sensor barata mide mal.

## La tarea: escalar y desplazar

Casi toda etapa de sensor **multiplica** (ganancia) y **suma** (desplazamiento) para que el rango del sensor, de V_min a V_max, ocupe casi todo el del ADC: para 0,5–4,5 V (con margen a los raíles), G = 4/(V_max − V_min), y el desplazamiento lleva V_min a 0,5 V. Sin ganancia, un escalón del ADC valdría 980 g de la célula; con ganancia 779, el kilo ocupa 3,9 V, unos 800 escalones de 1,25 g. La ganancia no inventa información: la saca del escalón antes de que el ADC la tire.

## El puente de Wheatstone

Una galga cambia su resistencia un 0,2 % como mucho: en un divisor, milivoltios encima de 2,5 V, y cualquier deriva de esos 2,5 V se confunde con la señal. El **puente de Wheatstone** los resta con otro divisor igual: su salida es la diferencia entre los dos puntos medios, cero en equilibrio.

![Esquema del puente de Wheatstone completo. Vexc alimenta dos ramas que van a masa. En la izquierda, R(1 − x) va de Vexc al nodo outp y R(1 + x) de outp a masa. En la derecha, R(1 + x) va de Vexc al nodo outn y R(1 − x) de outn a masa. La salida es la diferencia entre outp y outn.](figures/26-wheatstone-bridge.svg "Puente completo: dos galgas estiradas, R(1 + x), y dos comprimidas, R(1 − x)")

Con una sola resistencia activa (**cuarto de puente**), la salida es Vexc·x/(4 + 2x): casi lineal para x pequeña, pero no del todo. Con cuatro galgas, dos estiradas y dos comprimidas como en el dibujo (**puente completo**, lo que lleva una célula de carga), la salida es exactamente Vexc·x, cuatro veces más señal y sin error de linealidad del puente:

```python
import math

def cuarto(x, v=5.0):
    """Puente con una rama R(1+x) y las otras tres R."""
    return v * ((1 + x) / (2 + x) - 0.5)

print(round(100 * (cuarto(0.02) / (5.0 * 0.02 / 4) - 1), 2))  # => -0.99

GF = 2.0                      # factor de galga típico de una galga metálica
eps = 1000e-6                 # 1000 microdeformaciones: 1 mm por metro
print(round(GF * eps * 100, 2))  # => 0.2
print(round(cuarto(GF * eps) * 1e3, 3))  # => 2.498

def completo(x, v=5.0):
    return v * ((1 + x) / 2 - (1 - x) / 2)

print(round(completo(0.001) * 1e3, 3))  # => 5.0
```

Con x = 0,02 el cuarto de puente ya se queda un 1 % por debajo de la recta.

Lo que más importa en la práctica: la salida es **proporcional a la excitación**. Si el puente se alimenta con la referencia del ADC (AVCC), la lectura es (Vexc·x·G)/Vexc·1024 = x·G·1024: **no depende de la alimentación**. Es una medida **ratiométrica**, como el divisor de la NTC del capítulo 16 de *Electrónica digital*. La avería del final rompe esta regla.

## Galgas extensiométricas y células de carga

Una **galga extensiométrica** es una pista metálica en zigzag pegada a una pieza. Si la pieza se estira, la pista se alarga y se estrecha, y su resistencia sube: ΔR/R = GF·ε, con ε la deformación relativa y GF el **factor de galga**, alrededor de 2 en las metálicas. Con 1000 µε (1 mm por metro), 0,2 %: 2 Ω en una galga de 1000 Ω.

Una **célula de carga** de barra, la de las básculas de cocina, es un bloque de aluminio con cuatro galgas cableadas en puente completo. Se especifica en **mV/V**: milivoltios de salida por voltio de excitación a la carga nominal. Como referencia, la TAL220F de HT Sensor Technology (la familia de células de barra que venden las tiendas de electrónica para estos montajes) da en su hoja, para 1 a 3 kg, **1,0 ± 0,15 mV/V**, no linealidad de ±0,05 % del fondo de escala, fluencia de ±0,1 % en 30 minutos, resistencia de entrada de 1050 ± 100 Ω y de salida de 1000 ± 10 Ω, y excitación de 3 a 10 V; la SC616C de 1 kg de Sensor and Control da lo mismo en sensibilidad y no linealidad y un desequilibrio de cero de ±0,1 mV/V. Las dos hojas ponen los hilos rojo y negro (excitación) y verde y blanco (salida), pero no hay un estándar entre fabricantes: identifícalos con el óhmetro (unos 1000 Ω entre los de cada pareja, unos 750 Ω en cruz).

Con 5 V de excitación, la célula de 1 kg da 5 mV a plena carga: **5 µV por gramo**. Y los 5 V sobre 1000 Ω disipan 25 mW en las galgas, que se calientan (capítulo 27).

## El amplificador de instrumentación para el puente

La salida del puente son milivoltios sobre 2,5 V de modo común, con unos 500 Ω en cada rama. Un diferencial de un operacional (capítulo 16) cargaría al puente con sus resistencias de entrada, que se sumarían a esos 500 Ω y desequilibrarían el rechazo del modo común. El **amplificador de instrumentación de tres operacionales** (capítulo 16) entra por dos entradas no inversoras, que no cargan, amplifica solo la diferencia, y su diferencial final quita el modo común y suma la referencia.

![Esquema del amplificador de instrumentación del puente. outp entra por la entrada + de A1 y outn por la entrada + de A2. La entrada − de A1 es el nodo f1 y la de A2, el nodo f2; RG de 1 kΩ va de f1 a f2, R5 de 47 kΩ de la salida o1 a f1 y R6 de 47 kΩ de la salida o2 a f2. o1 pasa por R8 de 10 kΩ al nodo np, la entrada + de A3, y R10 de 82 kΩ va de np a ref. o2 pasa por R7 de 10 kΩ al nodo nm, la entrada − de A3, y R9 de 82 kΩ va de nm a la salida sal. La referencia: R11 de 91 kΩ de 5 V al nodo dr y R12 de 10 kΩ de dr a masa; dr entra en A4, montado como seguidor, que da ref, 0,495 V.](figures/26-bridge-amplifier.svg "Instrumentación de tres operacionales con la referencia de 0,495 V del seguidor A4")

La primera etapa tiene ganancia diferencial 1 + 2·R5/RG = 95 y ganancia 1 para el modo común; el diferencial, R9/R7 = 8,2. En total, 779: los 5 mV se convierten en 3,9 V sobre los 0,495 V de la referencia. Dos MCP6002 dan los cuatro operacionales. Los modelos del libro (capítulos 2, 5, 6 y 17), escritos en `modelos.lib`:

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

La etapa, con la célula como cuatro resistencias que se desequilibran 1 Ω por kilo:

```spice
Celula de carga de 1 kg y amplificador de instrumentacion de tres operacionales
.include modelos.lib
.param m=0
.param d={m/1000}
Vcc vcc 0 5
Ra vcc outn {1000+d}
Rb outn 0 {1000-d}
Rc vcc outp {1000-d}
Rd outp 0 {1000+d}
X1 outp f1 vcc 0 o1 MCP6002
X2 outn f2 vcc 0 o2 MCP6002
R5 o1 f1 47k
RG f1 f2 1k
R6 o2 f2 47k
R7 o2 nm 10k
R9 nm sal 82k
R8 o1 np 10k
R10 np ref 82k
X3 np nm vcc 0 sal MCP6002
R11 vcc dr 91k
R12 dr 0 10k
X4 dr ref vcc 0 ref MCP6002
.nodeset v(o1)=2.5 v(o2)=2.5 v(sal)=0.5 v(ref)=0.5 v(f1)=2.5 v(f2)=2.5
.control
op
let s0 = v(sal)
print v(ref)  $ => 0,495 V
print s0  $ => 0,495 V
alterparam m=1000
reset
op
let vd = v(outp) - v(outn)
let o1 = v(o1)
let o2 = v(o2)
let s1 = v(sal)
print vd  $ => 5,0 mV
print o1  $ => 2,7375 V
print o2  $ => 2,2625 V
print s1  $ => 4,390 V
.endc
.end
```

`alterparam` cambia `m` (los gramos) y `reset` rehace el circuito. Las salidas de la primera etapa se mueven ±0,24 V alrededor de 2,5 V, lejos de los raíles, y las entradas están dentro del rango en modo común del MCP6002 (de −0,3 V a VDD + 0,3 V, tabla de continua de su hoja de datos DS20001733L).

Hay un problema que la simulación no enseña, porque el MCP6002 del libro tiene `vos=0`: la hoja de datos garantiza una tensión de offset de **±4,5 mV** como máximo. Los offsets de A1 y A2 están en serie con la señal y se amplifican igual que ella:

```python
G1, G2 = 1 + 2 * 47e3 / 1e3, 82e3 / 10e3
G = G1 * G2
print(round(G1), round(G2, 1), round(G))  # => 95 8.2 779
vos = 4.5e-3                                # máximo garantizado de cada operacional
print(round(G * vos, 2), round(G * 2 * vos, 2))  # => 3.51 7.01
print(round(5e-3 / vos, 2))  # => 1.11
```

El offset de un solo operacional puede valer más que toda la señal de la célula, y desplazar la salida 3,5 V: un MCP6002 en el peor caso satura la etapa. Por eso existen los operacionales de precisión (offsets de microvoltios, por recorte o por autocero) y los ADC de báscula con amplificador integrado. Con el MCP6002, el capítulo 28 añade un **ajuste de cero** en el puente que compensa los offsets antes de amplificar, y el firmware quita lo que quede con la tara.

## La NTC linealizada

La NTC del capítulo 16 de *Electrónica digital* (10 kΩ a 25 °C, B = 3977) sigue la **ecuación β**: R(T) = R₂₅·exp(B·(1/T − 1/T₂₅)), con T en kelvin. Para más precisión, la ecuación de **Steinhart-Hart**, 1/T = a + b·ln R + c·(ln R)³, ajusta tres coeficientes a tres temperaturas medidas; de 0 a 50 °C, β basta.

En un divisor, la exponencial de la NTC y la forma del divisor se compensan en parte: la curva tiene forma de S. Si la inflexión cae en el centro del rango, la curva es casi recta alrededor; derivando dos veces, R = R(Tc)·(B − 2Tc)/(B + 2Tc). Una resistencia en paralelo con la NTC alimentada por corriente es lo mismo, por Thévenin.

```python
B, R25, T25 = 3977, 10e3, 298.15

def r_ntc(t_c):
    return R25 * math.exp(B * (1 / (t_c + 273.15) - 1 / T25))

def divisor(t_c, r_fija, v=5.0):
    return v * r_fija / (r_fija + r_ntc(t_c))    # NTC arriba: sube con la temperatura

def no_linealidad(r_fija, t0=0, t1=50):
    """Máxima separación, en °C, de la recta que une los extremos."""
    v0, v1 = divisor(t0, r_fija), divisor(t1, r_fija)
    pendiente = (v1 - v0) / (t1 - t0)
    peor = 0
    for i in range(101):
        t = t0 + (t1 - t0) * i / 100
        recta = v0 + pendiente * (t - t0)
        peor = max(peor, abs(divisor(t, r_fija) - recta) / pendiente)
    return peor

tc = T25
print(round(r_ntc(25) * (B - 2 * tc) / (B + 2 * tc)))  # => 7392
print(round(no_linealidad(10e3), 2), round(no_linealidad(7.5e3), 2))  # => 2.18 1.06
print([round(r_ntc(t)) for t in (0, 25, 37, 50)])  # => [33900, 10000, 5968, 3563]
print([round(divisor(t, 7.5e3), 3) for t in (0, 25, 37, 50)])  # => [0.906, 2.143, 2.784, 3.39]
```

Con 7,5 kΩ, el divisor se separa de la recta 1,06 °C como mucho entre 0 y 50 °C; con 10 kΩ, 2,18 °C. La pendiente es de unos 50 mV/°C, diez escalones del ADC por grado: no hace falta amplificar. Con un microcontrolador, una tabla corrige el grado que queda (capítulo 16 de *Electrónica digital*); la linealización sirve cuando la señal va a un circuito analógico o cuando quieres que baste una recta de dos puntos.

## El termopar

Un **termopar** son dos metales distintos unidos en un extremo. Por el **efecto Seebeck**, entre los extremos libres aparece una tensión que depende de la diferencia de temperatura entre esa unión y el punto donde los hilos llegan al circuito, la **unión fría**. El tipo K da 4,096 mV a 100 °C con la unión fría a 0 °C, según la tabla de referencia del NIST (ITS-90): unos 41 µV/°C de media.

Dos consecuencias. La señal es aún más pequeña que la de la célula, y 4,5 mV de offset equivalen a más de 100 °C. Y el termopar **mide diferencias**: con la unión fría a 25 °C, a 100 °C leerás 4,096 − 1,000 = 3,096 mV (1,000 mV es el valor de 25 °C en la misma tabla). La **compensación de la unión fría** mide la temperatura de las bornas con otro sensor y suma la tensión correspondiente; es lo que hacen los chips de termopar y los multímetros con sonda K. A cambio, el termopar pasa de 1000 °C, donde ninguna NTC sobrevive.

## El fotodiodo y el amplificador de transimpedancia

Un fotodiodo como el BPW34 da una **corriente** proporcional a la luz: su hoja de datos (Vishay, documento 81521, características básicas) da 70 µA típicos de cortocircuito con 1000 lux y una capacidad de 70 pF a 0 V (25 pF con 3 V inversos). Se lee con un **amplificador de transimpedancia** (capítulo 16): el fotodiodo de la entrada inversora a masa, Rf de la salida a la inversora y la no inversora a masa. El cortocircuito virtual deja el fotodiodo a 0 V y toda la fotocorriente pasa por Rf: V = I·Rf. Con 47 kΩ, 1000 lux dan unos 3,3 V; la salida solo sube, así que basta la alimentación única.

El peligro son los 70 pF: con Rf forman un polo más en el lazo y el margen de fase se hunde (capítulo 18). La cura es un condensador Cf en paralelo con Rf; la estimación habitual es Cf ≈ √(C_d/(2π·Rf·GBW)) = √(70 pF/(2π · 47 kΩ · 1 MHz)) ≈ 15 pF. La simulación de un escalón pequeño de fotocorriente (de 10 a 11 µA, para que el *slew rate* no intervenga) con varios Cf:

```spice
Transimpedancia con fotodiodo de 70 pF: escalon de 1 uA
.include modelos.lib
.param cf=22p
Vcc vcc 0 5
Iph n 0 pulse(10u 11u 10u 10n 10n 200u 400u)
Cd n 0 70p
Rf n sal 47k
Cf n sal {cf}
X1 0 n vcc 0 sal MCP6002
.control
tran 5n 60u
meas tran vini find v(sal) at=9u
meas tran vfin find v(sal) at=55u
meas tran vmax max v(sal) from=10u to=55u
let sobre = 100*(vmax - vfin)/(vfin - vini)
print vini  $ => 470 mV
print sobre  $ => 4,1 ±0,5
alterparam cf=0.001p
reset
tran 5n 60u
meas tran vmax0 max v(sal) from=10u to=55u
meas tran vfin0 find v(sal) at=55u
let sobre0 = 100*(vmax0 - vfin0)/(vfin0 - 0.47)
print sobre0  $ => 85 ±3
.endc
.end
```

Sin Cf, la salida se pasa un 85 % del escalón; con 22 pF, un 4 %. Con los 15 pF de la estimación, un 15 %: el segundo polo del operacional se come margen y conviene el valor siguiente. El precio es el ancho de banda: 1/(2π·Rf·Cf) ≈ 150 kHz.

## Proteger las entradas

Un sensor está al final de un cable que recoge descargas y errores de conexión. La protección básica es la del capítulo 3: una resistencia en serie con la entrada (1 a 10 kΩ, sin error apreciable con los picoamperios del MCP6002) y diodos a los raíles detrás de ella si la señal puede salirse; el MCP6002 admite de VSS − 1,0 V a VDD + 1,0 V con la corriente limitada (sección 4.1.2 de su hoja de datos).

## En la mesa

Monta la NTC de 10 kΩ arriba y 7,5 kΩ abajo, con 5 V, y mide la salida en agua con hielo (0 °C; protege las patillas para que el agua no haga de resistencia en paralelo), al aire, entre los dedos y en agua caliente medida con un termómetro de cocina.

| Temperatura | R de la NTC (calculada) | Salida esperada |
|---|---|---|
| 0 °C | 33,9 kΩ | 0,91 V |
| 25 °C | 10,0 kΩ | 2,14 V |
| 37 °C | 5,97 kΩ | 2,78 V |
| 50 °C | 3,56 kΩ | 3,39 V |

Con la NTC y su B al 1 % (comprueba las de la tuya) y la resistencia al 5 %, espera unos ±50 mV, un grado, alrededor de cada valor. Los puntos del medio deben quedar a menos de un grado de la recta que une los extremos. Espera a que cada lectura se estabilice: unos segundos en agua, más de un minuto al aire.

## Avería

Una báscula portátil con tres pilas AA alimenta directamente el ATmega, el puente y el amplificador. Para que «no dependa de las pilas», usa la **referencia interna de 1,1 V** del ADC, con la ganancia reducida para que el kilo quepa en ella. Calibrada con pilas nuevas, 500 g leen 500 g; un mes después, 438 g. Mides:

- Pilas nuevas: 4,80 V en la alimentación, 2,40 V en el punto medio del puente.
- Un mes después: 4,20 V en la alimentación, 2,10 V en el punto medio del puente.
- La salida del amplificador con los 500 g ha bajado en la misma proporción que la alimentación.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La salida del puente es proporcional a su excitación, y las tres medidas han bajado en la misma proporción (4,20/4,80 = 0,875). Con la referencia de 1,1 V, que no se mueve, el ADC lee esa caída entera:

```python
v_nueva, v_vieja = 4.80, 4.20
print(round(500 * v_vieja / v_nueva, 1))  # => 437.5
```

Con AVCC como referencia, la salida y la referencia bajarían las dos un 12,5 % y el cociente, que es lo que da el ADC, no cambiaría.

«Una referencia estable es mejor» vale para medir una tensión absoluta, y es justo lo contrario para un puente: la referencia tiene que moverse con la excitación. La solución es volver a AVCC (con la ganancia de antes), con el puente alimentado de la misma tensión: la pila deja de importar hasta que baje tanto que el operacional no dé para más. Los ADC de báscula usan la propia excitación del puente como referencia.
</details>

## Resumen

- Acondicionar es escalar y desplazar la señal para que ocupe el rango del ADC (0,5–4,5 V), desde una fuente de baja impedancia.
- El puente de Wheatstone deja solo el desequilibrio; el puente completo de una célula es lineal y da cuatro veces más señal que el cuarto de puente.
- Galga: ΔR/R = GF·ε, GF ≈ 2. Una célula de 1 kg a 1 mV/V con 5 V da 5 µV por gramo.
- Alimentar el puente con la referencia del ADC hace la medida **ratiométrica**.
- El amplificador de instrumentación de tres operacionales no carga al puente (aquí, 95 × 8,2 = 779). Con el MCP6002, los ±4,5 mV de offset máximo saturan esa ganancia: hay que ajustar el cero.
- NTC en divisor: R = R(Tc)·(B − 2Tc)/(B + 2Tc) la linealiza (7,5 kΩ: 1,1 °C de error de 0 a 50 °C).
- El termopar mide diferencias (41 µV/°C en el tipo K): necesita compensar la unión fría.
- Fotodiodo: transimpedancia con un Cf que compense su capacidad (22 pF con 70 pF y 47 kΩ).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la salida del puente completo es exactamente lineal y la del cuarto de puente no?</summary>

En el cuarto de puente, la resistencia que cambia está en un divisor cuya corriente también cambia: x aparece en el denominador, x/(4 + 2x). En el puente completo, cada divisor tiene una resistencia que sube y otra que baja lo mismo: la suma es siempre 2R, la corriente de cada rama no cambia y cada punto medio varía linealmente con x. Por eso las células cablean sus galgas con deformaciones opuestas: ganan señal y linealidad; la no linealidad que queda (el 0,05 % de la ficha) es mecánica.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña la ganancia para un termopar K que mida de 0 a 250 °C en el ADC del ATmega</summary>

Con 41 µV/°C, unos 10,2 mV a 250 °C; la tabla del NIST da 10,153 mV, porque la pendiente no es constante. Para 4 V, G ≈ 390: una primera etapa de 95 y un diferencial de 39 kΩ/10 kΩ dan 371 y unos 3,8 V. Pero el offset del MCP6002 (más de 100 °C) obliga a ajustar el cero o a usar un operacional de precisión, y el ATmega tiene que medir la temperatura de las bornas (una NTC en otro canal) para compensar la unión fría.
</details>

<details class="ej" markdown="1">
<summary>3. Una placa de sensor de luz barata lleva un fotodiodo con 1 MΩ a masa, directo al ADC. ¿Qué mide mal?</summary>

En cuanto la tensión sobre 1 MΩ llega a unos cientos de milivoltios (bastan décimas de microamperio), el fotodiodo se polariza en directa, desvía corriente por su unión y la respuesta se vuelve logarítmica (350 mV en circuito abierto, según la hoja de datos del BPW34). Además, 1 MΩ con 70 pF son 70 µs, y una fuente de 1 MΩ es demasiado alta para el ADC (capítulo 24). La transimpedancia deja el diodo a 0 V (respuesta lineal) y entrega la señal desde la salida del operacional.
</details>
