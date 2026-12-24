# El transistor bipolar

En el capítulo 26 de *Circuitos* usaste el transistor bipolar como interruptor: cortado o saturado, con un β forzado de 10 para no depender de él. Para amplificar hay que trabajar justo en la zona intermedia que allí se evitaba, y entender de qué depende la corriente de colector, porque ahora ella es la señal.

Verás por qué dos uniones PN espalda con espalda no son dos diodos, de dónde sale β y por qué es tan poco fiable, las zonas de trabajo, las curvas características y el efecto Early. Terminarás con el modelo **Q2N3904** del libro, parámetro a parámetro y comparado con la hoja de datos: el que usarán los amplificadores de la parte II.

## Dos uniones que no son dos diodos

Un **NPN** es un sándwich: un **emisor** N muy dopado, una **base** P fina y poco dopada y un **colector** N, menos dopado que el emisor y más grande. Tiene dos uniones PN (capítulo 2): base-emisor y base-colector.

![Corte esquemático de un transistor NPN: tres regiones en fila. A la izquierda, el emisor (E), N++ (muy dopado); en el centro, la base (B), P, mucho más estrecha que las otras dos («fina»); a la derecha, el colector (C), N, la región más grande. Cada región tiene su terminal encima. La frontera emisor-base es la unión B-E, en directa en la zona activa, y la frontera base-colector es la unión B-C, en inversa.](figures/05-npn-structure.svg "Un NPN: emisor N++, base P fina y colector N, con sus dos uniones")

Con el polímetro en la escala de diodos ves dos diodos de unos 0,6–0,7 V. Pero dos 1N4148 unidos por el ánodo no son un transistor. Lo que lo hace es la geometría: **la base es mucho más fina que la distancia que recorre un electrón antes de recombinarse** con un hueco.

## La inyección: por qué casi toda la corriente llega al colector

En la **zona activa**, la unión base-emisor está en directa y la base-colector en inversa. Pasa esto:

1. La polarización directa baja la barrera base-emisor y el emisor, muy dopado, **inyecta** electrones en la base. Los huecos que la base devuelve al emisor son pocos, porque la base está mucho menos dopada.
2. En la base, que es P, esos electrones son **minoritarios** y avanzan por **difusión** (capítulo 2) hacia el colector, donde no hay ninguno.
3. Al llegar a la **zona de agotamiento** base-colector, el campo de la unión en inversa los arrastra al colector por **deriva**, vengan de donde vengan.
4. Unos pocos se recombinan por el camino. Esos huecos, más los que la base inyecta en el emisor, hay que reponerlos desde fuera: es la **corriente de base**.

Si una fracción α de la corriente de emisor llega al colector, I_C = α·I_E e I_B = (1 − α)·I_E, así que:

```text
β = I_C / I_B = α / (1 − α)
```

α depende de la anchura de la base y del dopado del emisor frente a ella. Dale valores:

```python
def beta(alfa):
    return alfa / (1 - alfa)

print(round(beta(0.995)))  # => 199
print(round(beta(0.996)))  # => 249
print(round(beta(0.996) / beta(0.995), 2))  # => 1.25
```

Una diferencia de una milésima en α, que sale de variaciones minúsculas en la anchura de la base durante la fabricación, cambia β un 25 %. Por eso β varía tanto de un ejemplar a otro: no es un descuido del fabricante, es aritmética.

## La corriente de colector la manda V_BE

«β·I_B» es cómodo, pero el mecanismo dice otra cosa: la corriente de colector es la de electrones inyectados por la unión base-emisor, que sigue la **ecuación de Shockley** (capítulo 2) con V_BE:

```text
I_C = I_S · (e^(V_BE / V_T) − 1)      V_T = kT/q ≈ 25,9 mV a 27 °C
```

I_S, la **corriente de saturación**, es proporcional al área del emisor: femtoamperios en un 2N3904. **El transistor es una fuente de corriente controlada por tensión**, exponencial: cada 60 mV más de V_BE multiplican I_C por diez. La corriente de base es un efecto secundario, y β, el cociente entre las dos.

```python
import math

K, Q = 1.380649e-23, 1.602176634e-19
VT = K * (27 + 273.15) / Q
IS = 10e-15            # la del modelo del libro

def vbe(ic):
    return VT * math.log(ic / IS + 1)

print(round(VT * 1000, 2))  # => 25.86
print(round(vbe(1e-3), 4))  # => 0.6551
print(round((vbe(10e-3) - vbe(1e-3)) * 1000, 1))  # => 59.6
```

Esta es la visión que importa para amplificar: unos milivoltios en la base mueven la corriente de colector, y el capítulo 9 lo convertirá en la **transconductancia** g_m = I_C/V_T. También explica por qué el capítulo 8 no polariza fijando V_BE: 18 mV de error duplican la corriente.

## β no es una constante

β (h_FE en las hojas de datos) cambia con tres cosas:

- **La corriente de colector.** A corriente muy baja, parte de la corriente de base se pierde en recombinaciones dentro de la zona de agotamiento base-emisor: β cae. A corriente alta, los electrones inyectados son tantos que la base deja de estar «poco dopada» frente a ellos (**alta inyección**) y β vuelve a caer.
- **La temperatura.** En un transistor real, β sube al calentarse (mira las curvas típicas de la hoja de datos).
- **El ejemplar.** Por la aritmética de la sección anterior.

La hoja de datos lo dice con mínimos. En la de onsemi para el 2N3903/2N3904 (documento 2N3903/D, revisión 9 de agosto de 2021, tabla *On Characteristics*), con V_CE = 1 V: h_FE ≥ 40 a 0,1 mA, ≥ 70 a 1 mA, entre 100 y 300 a 10 mA, ≥ 60 a 50 mA y ≥ 30 a 100 mA. Un diseño que funcione con cualquier β de ese rango es robusto; uno que necesite β = 200 funcionará en tu mesa y fallará en la del vecino.

Primero, los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17. Este bloque los escribe en `modelos.lib` y los siguientes los incluyen:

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
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=2m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

Ahora β frente a I_C con el Q2N3904, en las condiciones de la hoja (V_CE = 1 V). Se barre V_BE y se calculan las dos corrientes; `-i(vce)` es la corriente que entra en el colector:

```spice
Beta frente a la corriente de colector del Q2N3904
.include modelos.lib
Vce c 0 1
Vbe b 0 0.6
Q1 c b 0 Q2N3904
.control
dc Vbe 0.4 0.95 0.5m
let ic = -i(vce)
let ib = -i(vbe)
let beta = ic/ib
meas dc vbe1m find v(b) when ic=1m
meas dc b10u find beta when ic=10u
meas dc b100u find beta when ic=100u
meas dc b1m find beta when ic=1m
meas dc b10m find beta when ic=10m
meas dc b50m find beta when ic=50m
print vbe1m  $ => 0,656 V
print b10u  $ => 167
print b100u  $ => 203
print b1m  $ => 224
print b10m  $ => 213
print b50m  $ => 150
.endc
.end
```

La forma es la que predice la física: 167 a 10 µA, un máximo de unos 224 hacia 1 mA y una caída clara por encima de 10 mA. Todo está por encima de los mínimos de la hoja: el modelo es un ejemplar **típico**, no el peor, y cuando un resultado dependa de β habrá que repetirlo con los extremos (el capítulo 8 lo hace con Monte Carlo).

## Las zonas de trabajo

Cada unión puede estar en directa o en inversa, así que hay cuatro combinaciones:

| Unión B-E | Unión B-C | Zona | Para qué |
|---|---|---|---|
| inversa | inversa | **corte** | interruptor abierto |
| directa | inversa | **activa** | amplificar: I_C la fija V_BE |
| directa | directa | **saturación** | interruptor cerrado |
| inversa | directa | **inversa** | casi nunca |

En **saturación**, la unión base-colector también inyecta electrones en la base desde el otro lado, que cancelan parte de la corriente de colector: I_C deja de ser β·I_B y pasa a ser lo que permita el circuito externo, con V_CE en una o dos décimas. La frontera con la zona activa está hacia 0,2–0,3 V de V_CE. La zona **inversa** es el transistor con colector y emisor intercambiados: funciona, con un β pésimo (BR = 1 en el modelo), porque el colector está poco dopado.

## Las curvas características

La hoja de datos y los libros dibujan la **familia de curvas de salida**: I_C frente a V_CE, una curva por cada I_B. Con el modelo, para I_B = 4 µA y 8 µA:

```spice
Curvas de salida del Q2N3904 con dos corrientes de base
.include modelos.lib
Vce c 0 5
Ib 0 b 4u
Q1 c b 0 Q2N3904
.control
dc Vce 0 10 10m
let ic = -i(vce)
meas dc ic02 find ic at=0.2
meas dc ic1 find ic at=1
meas dc ic9 find ic at=9
let ro = 8/(ic9 - ic1)
print ic02  $ => 0,801 mA
print ic1  $ => 0,893 mA
print ic9  $ => 0,964 mA
print ro  $ => 112 kOhm
alter Ib dc=8u
dc Vce 0 10 10m
let ic = -i(vce)
meas dc ic1b find ic at=1
print ic1b  $ => 1,80 mA
.endc
.end
```

Tres cosas que ver:

- Por debajo de unos 0,3 V la curva cae a pico hacia cero: **saturación**.
- En la zona activa, la curva es casi horizontal: el colector se comporta como una **fuente de corriente**. Duplicar I_B duplica I_C (de 0,89 a 1,80 mA a 1 V).
- Casi, pero no del todo: de 1 a 9 V, la corriente sube de 0,893 a 0,964 mA.

## El efecto Early

Al aumentar V_CE, la zona de agotamiento base-colector se ensancha y se come parte de la base. Con una base efectiva más fina, el gradiente de electrones es mayor y se recombinan menos: más corriente de colector para la misma V_BE. Lo describió James Early en 1952. Si prolongas hacia la izquierda las rectas de la zona activa, se cortan en −V_A, la **tensión de Early** (VAF = 100 V en el modelo). La consecuencia es una **resistencia de salida** finita:

```text
r_o ≈ (V_A + V_CE) / I_C
```

Con V_CE = 5 V e I_C ≈ 0,93 mA salen unos 113 kΩ; la simulación da 112 kΩ. La hoja de datos lo da como **admitancia de salida** h_oe: entre 1 y 40 µS a 1 mA y 10 V (de 25 kΩ a 1 MΩ), y el modelo, con unos 9 µS, cae dentro. r_o limita la ganancia de una etapa (capítulo 9) y la calidad de una fuente de corriente (capítulo 12).

## Ebers-Moll y la idea de Gummel-Poon

El modelo más sencillo que cubre las cuatro zonas es el de **Ebers-Moll** (1954), en su forma de transporte: un diodo por unión y una fuente de corriente entre colector y emisor con los electrones que cruzan la base en un sentido menos los que la cruzan en el otro:

```text
I_T = I_S · (e^(V_BE/V_T) − e^(V_BC/V_T))        corriente que cruza la base
I_C = I_T − (I_S/β_R) · (e^(V_BC/V_T) − 1)
I_B = (I_S/β_F) · (e^(V_BE/V_T) − 1) + (I_S/β_R) · (e^(V_BC/V_T) − 1)
```

Con tres parámetros da las cuatro zonas. Por ejemplo, despejando, la V_CE de saturación con un β forzado de 10:

```python
import math

VT, BF, BR = 0.025865, 250, 1

def vce_sat(ic, ib):
    forzado = ic / ib
    return VT * math.log((1 + (forzado + 1) / BR) / (1 - forzado / BF))

ideal = vce_sat(10e-3, 1e-3)
ohmica = 10e-3 * 1 + 11e-3 * 0.2     # RC·I_C + RE·I_E del modelo
print(round(ideal * 1000, 1))  # => 65.3
print(round((ideal + ohmica) * 1000, 1))  # => 77.5
```

Ebers-Moll no tiene efecto Early ni sabe que β cae en los extremos. **Gummel-Poon** (1970), el modelo de los bipolares en SPICE, lo amplía con VAF (Early), ISE y NE (recombinación a baja corriente), IKF (alta inyección), resistencias óhmicas y capacidades; sin esos parámetros, se reduce a Ebers-Moll. El simulador del capítulo 21 resuelve el bipolar con Ebers-Moll.

## El modelo Q2N3904 del libro, parámetro a parámetro

```text
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1
+ RB=10 RC=1 RE=0.2 CJE=4.5p CJC=3.5p TF=300p TR=200n)
```

| Parámetro | Valor | Qué hace |
|---|---|---|
| IS | 10 fA | corriente de saturación: fija V_BE ≈ 0,655 V a 1 mA |
| BF | 250 | β ideal en directa; el β real queda por debajo por ISE e IKF |
| VAF | 100 V | tensión de Early: r_o ≈ 112 kΩ a 1 mA |
| IKF | 80 mA | esquina de alta inyección: β cae por encima de unos 10 mA |
| ISE, NE | 20 fA, 1,5 | recombinación en la unión B-E: β cae a baja corriente |
| BR | 1 | β inverso |
| RB, RC, RE | 10, 1, 0,2 Ω | resistencias óhmicas de base, colector y emisor |
| CJE, CJC | 4,5 pF, 3,5 pF | capacidades de las uniones a 0 V (capítulo 2) |
| TF | 300 ps | tiempo de tránsito en directa: limita f_T |
| TR | 200 ns | tiempo de tránsito en inversa: tiempo de almacenamiento al salir de saturación |

No modela la ruptura ni la variación de β con la temperatura (XTB vale 0: en el modelo β no cambia al calentarse, aunque V_BE sí, unos −1,8 mV/°C). La saturación y la frecuencia de transición, comparadas con la hoja:

```spice
Saturacion y frecuencia de transicion del Q2N3904
.include modelos.lib
Ib 0 b 1m
Vcc vcc 0 10
Ic vcc c 10m
Q1 c b 0 Q2N3904
Vce2 c2 0 20
Ib2 0 b2 dc 43u ac 1
Q2 c2 b2 0 Q2N3904
.control
op
let vcesat10 = v(c)
let vbesat10 = v(b)
print vcesat10  $ => 81 mV ±2 %
print vbesat10  $ => 0,735 V
print -i(vce2)  $ => 11,0 mA
ac dec 50 1meg 1g
let h21 = mag(i(vce2))
meas ac ft when h21=1
print ft  $ => 492 MHz ±2 %
.endc
.end
```

`Ic` impone 10 mA de colector con 1 mA de base, las condiciones de V_CE(sat) en la hoja. `h21` es la ganancia de corriente en alterna con el colector a tensión fija; la frecuencia a la que vale 1 es f_T.

| Dato (onsemi 2N3903/D) | Hoja de datos | Modelo del libro |
|---|---|---|
| h_FE a 1 mA, V_CE = 1 V | ≥ 70 | 224 |
| h_FE a 10 mA, V_CE = 1 V | 100–300 | 213 |
| V_CE(sat) a 10 mA / 1 mA | ≤ 0,2 V | 0,081 V |
| V_BE(sat) a 10 mA / 1 mA | 0,65–0,85 V | 0,735 V |
| f_T a 10 mA, 20 V | ≥ 300 MHz | 492 MHz |
| h_oe a 1 mA, 10 V | 1–40 µS | unos 9 µS |
| C_obo (C-B a 5 V) | ≤ 4 pF | 1,8 pF (CJC a 5 V) |

El último valor sale de la capacidad de una unión (capítulo 2), CJC/(1 + V/VJC)^MJC, con VJC = 0,75 V y MJC = 0,33 por defecto. Todo cae dentro de lo garantizado: el modelo es un transistor plausible, de los buenos. Un ejemplar concreto puede tener la mitad de β, y el diseño tiene que soportarlo.

## El PNP

El **PNP** (Q2N3906, el complementario del 2N3904) tiene los dopados al revés: inyecta huecos y todas las tensiones y corrientes cambian de signo. Se usa con el emisor hacia el positivo, conduce con la base unos 0,65 V **por debajo** del emisor y la corriente sale por el colector:

```spice
El PNP Q2N3906 en zona activa
.include modelos.lib
Vec e 0 5
Ib2 b 0 5u
Q2 0 b e Q2N3906
.control
op
let ic = -i(vec)
let veb = v(e) - v(b)
print ic  $ => 0,979 mA
print veb  $ => 0,653 V
.endc
.end
```

β ≈ 196. Los huecos se mueven peor que los electrones, y un PNP suele ser algo más lento que su NPN complementario (la hoja del 2N3906 de Fairchild, hoy onsemi, *2N3906 / MMBT3906 / PZT3906* revisión 1.2.2, garantiza f_T ≥ 250 MHz frente a 300). El par complementario volverá en las etapas de salida del capítulo 13.

## En la mesa

Vas a medir el β de tus 2N3904 con dos resistencias y el polímetro:

![Esquema eléctrico para medir β. De +9 V bajan dos resistencias: RB de 470 kΩ hasta la base (nudo b) del transistor Q1, un 2N3904, y RC de 1 kΩ hasta su colector (nudo c). El emisor va directo a 0 V.](figures/05-beta-measurement.svg "Medida de β con RB en la base y RC en el colector")

Mide V_CE y las tensiones en RB y RC: I_B = V_RB/470 kΩ, I_C = V_RC/1 kΩ y β = I_C/I_B. I_B ≈ (9 − 0,65)/470 kΩ es casi igual para cualquier transistor; lo que cambia con β es I_C:

```python
IB = (9 - 0.65) / 470e3
print(round(IB * 1e6, 1))  # => 17.8
print(round(9 - 100 * IB * 1e3, 2), round(9 - 300 * IB * 1e3, 2))  # => 7.22 3.67
```

Con β = 100, V_CE = 7,22 V; con β = 300, 3,67 V. Con el modelo:

```spice
Medida de beta con dos resistencias
.include modelos.lib
Vcc vcc 0 9
RB vcc b 470k
RC vcc c 1k
Q1 c b 0 Q2N3904
.control
op
let ib = (9 - v(b))/470k
let ic = (9 - v(c))/1k
let beta = ic/ib
print v(c)  $ => 4,89 V
print ib  $ => 17,7 uA
print beta  $ => 233
.endc
.end
```

La simulación da β = 233 (algo más que en la tabla de V_CE = 1 V, por el efecto Early). En la mesa, espera un β de entre unos 100 y 300 (la hoja garantiza 70 a 1 mA y 100 a 10 mA) y V_CE entre 7,2 y 3,7 V. Mide RB antes de montarla: un 5 % de error en RB es un 5 % en β. Luego calienta el transistor con los dedos medio minuto: V_RC subirá, por el aumento de β con la temperatura que el modelo no tiene. Mide varios ejemplares de la misma bolsa y verás la dispersión.

## Avería

Un compañero ha montado el circuito de medida de β, pero dice que su transistor «no amplifica»: le sale β = 50, por debajo del mínimo de la hoja. Sus medidas: V_CE = 0,12 V, V_BE = 0,72 V, 8,28 V en la resistencia de base y 8,88 V en la de colector. La resistencia de base tiene las bandas amarillo, violeta y naranja.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La pista es V_CE = 0,12 V: está **saturado**, y en saturación I_C/I_B no es β. Amarillo, violeta y naranja es 47 kΩ, no 470 kΩ: I_B ≈ 176 µA, y β·I_B pediría unos 40 mA, pero la resistencia de colector no deja pasar más de 9 mA. I_C/I_B ≈ 50 es solo el **β forzado** del capítulo 26 de *Circuitos*. La simulación con 47 kΩ da el mismo cuadro:

```spice
Medida de beta con la resistencia de base equivocada
.include modelos.lib
Vcc vcc 0 9
RB vcc b 47k
RC vcc c 1k
Q1 c b 0 Q2N3904
.control
op
let cociente = ((9 - v(c))/1k)/((9 - v(b))/47k)
print v(c)  $ => 0,123 V ±2 %
print v(b)  $ => 0,719 V
print cociente  $ => 50,4
.endc
.end
```

El transistor está bien. Antes de calcular β, comprueba que V_CE está claramente por encima de 0,3 V.
</details>

## Resumen

- Un bipolar son dos uniones PN con una base mucho más fina que la distancia de recombinación: el emisor inyecta electrones, cruzan la base por difusión y la unión base-colector se los lleva.
- β = α/(1 − α) varía con I_C (cae en los extremos), con la temperatura y de un ejemplar a otro. La hoja da mínimos: diseña para ellos.
- I_C la manda V_BE de forma exponencial (60 mV por década). El transistor es una fuente de corriente controlada por tensión.
- Zonas: corte, activa (amplificar), saturación (interruptor cerrado, I_C ya no es β·I_B) e inversa.
- El efecto Early (V_A) inclina las curvas de salida y da una resistencia de salida r_o ≈ (V_A + V_CE)/I_C.
- Ebers-Moll describe las cuatro zonas; Gummel-Poon (SPICE) añade Early, la caída de β, resistencias y capacidades.
- El Q2N3904 del libro es un ejemplar típico (β ≈ 224 a 1 mA, f_T ≈ 490 MHz) dentro de lo que garantiza la hoja; su β no cambia con la temperatura.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Si duplicas la corriente de base de un transistor en zona activa, ¿por qué se duplica (casi) la de colector? ¿Y si ya estaba saturado?</summary>

En zona activa, I_C e I_B son proporcionales a e^(V_BE/V_T): I_C son los electrones que cruzan la base e I_B, una fracción casi fija que se pierde. Duplicar I_B exige subir V_BE en V_T·ln 2 ≈ 18 mV, y eso duplica también I_C. «Casi», porque β cambia algo con la corriente y con V_CE (efecto Early).

Saturado, I_C la fija el circuito externo: más corriente de base solo satura más el transistor y alarga el tiempo de salida de saturación.
</details>

<details class="ej" markdown="1">
<summary>2. Con los datos de la tabla de β del modelo, ¿qué V_BE hace falta para 10 µA y para 10 mA? Compruébalo con la ecuación de Shockley.</summary>

Con I_S = 10 fA y V_T = 25,86 mV:

```python
import math

VT, IS = 0.025865, 10e-15
print(round(VT * math.log(10e-6 / IS + 1), 3))  # => 0.536
print(round(VT * math.log(10e-3 / IS + 1), 3))  # => 0.715
```

Tres décadas son 179 mV. La simulación del Q2N3904 da 0,536 y 0,720 V: a 10 mA se notan las resistencias óhmicas y la alta inyección, que hacen crecer V_BE más de 60 mV por década.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone polarizar un sensor con un 2N3904 y una resistencia de base de 1 MΩ desde 9 V, «para tener 2 mA de colector con β = 250». ¿Qué le dices?</summary>

I_B = (9 − 0,65)/1 MΩ ≈ 8,4 µA da 2,1 mA solo si β = 250. La hoja garantiza h_FE ≥ 70 a 1 mA y hasta 300 a 10 mA: con β = 100 serían 0,84 mA, con 300, 2,5 mA, y β además sube con la temperatura. Un punto de trabajo proporcional a β depende del ejemplar: la solución es el divisor con resistencia de emisor del capítulo 8, que hace la corriente casi independiente de β.
</details>
