# Respuesta en frecuencia del amplificador

Hasta aquí, el amplificador de referencia tenía una ganancia de 82 «a secas», porque el capítulo 9 la midió a 1 kHz y supuso que los condensadores eran cortocircuitos y el transistor, instantáneo. Ninguna de las dos cosas es verdad. Los condensadores de acoplo y de desacoplo dejan de ser cortocircuitos a frecuencias bajas, y el transistor tiene capacidades internas que se comen la señal a frecuencias altas. Entre las dos zonas queda la **banda pasante**, y su anchura es el **ancho de banda**.

Es el Bode del capítulo 23 de *Circuitos*, pero ahora con un transistor dentro. Al terminar sabrás qué condensador fija el corte bajo (y por qué casi siempre es el de emisor), cómo una capacidad de 1,85 pF se convierte en 156 pF por el **efecto Miller**, por qué el corte alto depende de la fuente que alimenta el amplificador, cómo lo cura el **cascodo** y por qué ganancia y ancho de banda se cambian uno por otro.

## Los polos bajos: tres condensadores

Cada condensador, junto con la resistencia que «ve» entre sus patas (con las fuentes de señal apagadas), forma un filtro paso alto con un polo en f = 1/(2π·R·C) (capítulo 14 de *Circuitos*). En el amplificador de referencia hay tres:

- **Cin** (10 µF) ve la resistencia de la fuente más la impedancia de entrada, R1‖R2‖r_π.
- **Cout** (10 µF) ve RC‖r_o más la carga.
- **CE** (100 µF) ve la resistencia que hay mirando al emisor: RE en paralelo con lo que se ve desde el emisor hacia el transistor, que es 1/g_m más la resistencia de la base dividida por β + 1 (el seguidor del capítulo 10, visto al revés).

Ese último manda, porque mirando al emisor la resistencia es diminuta. Con una fuente de 1 kΩ (la salida de una etapa anterior o un sensor):

```python
import math

VT = 1.380649e-23 * 300.15 / 1.602176634e-19
def par(*rs):
    return 1 / sum(1 / r for r in rs)

gm, beta, ro, rb = 0.69e-3 / VT, 230, 152e3, 10
rpi = beta / gm
RB = par(56e3, 10e3)
Rs = 1e3
re_vista = par(1e3, 1 / gm + (par(Rs, RB) + rb) / (beta + 1))
f_ce = 1 / (2 * math.pi * re_vista * 100e-6)
f_cin = 1 / (2 * math.pi * (Rs + par(RB, rpi)) * 10e-6)
f_cout = 1 / (2 * math.pi * (par(4.7e3, ro) + 10e3) * 10e-6)
print(round(re_vista, 1), round(f_ce, 1), round(f_cin, 2), round(f_cout, 2))  # => 39.8 40.0 3.02 1.09
```

CE ve solo 39,8 Ω y pone su polo en 40 Hz; Cin, en 3 Hz; Cout, en 1,1 Hz. Un polo a más de unas cuatro veces de los demás fija solo el corte: f_L ≈ 40 Hz (con polos cercanos, el corte queda algo por encima del mayor; sumarlos es una estimación conservadora). `rb` es la resistencia de base interna del modelo, 10 Ω (capítulo 5). Para bajar el corte hay que agrandar CE, y cuesta caro: 20 Hz piden 200 µF.

## Los polos altos: las capacidades del transistor

El híbrido-π completo lleva **C_π** entre base y emisor y **C_μ** entre base y colector, que salen del modelo del capítulo 5:

- C_π es la capacidad de la unión base-emisor en directa (CJE, que en directa crece) más la **capacidad de difusión**, la carga de los portadores que cruzan la base: TF·g_m. Con TF = 300 ps y g_m = 26,5 mS, la difusión aporta 8 pF. Crece con la corriente.
- C_μ es la capacidad de la zona de agotamiento de la unión base-colector, en inversa: CJC = 3,5 pF a 0 V, que con 4,4 V de inversa baja a menos de 2 pF.

La hoja de datos del 2N3904 (onsemi, 2N3903/D, *Small-Signal Characteristics*) garantiza C_obo ≤ 4 pF (es C_μ medida con 5 V) y una frecuencia de transición f_T ≥ 300 MHz a 10 mA. Los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17:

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

ngspice da C_π y C_μ en el punto de trabajo. El amplificador alimentado desde una fuente de 1 kΩ y luego de 10 kΩ, con un barrido `ac` de 1 Hz a 1 GHz y los cortes a −3 dB medidos con `meas`:

```spice
Bode del amplificador de referencia con fuentes de 1 y 10 kOhm
.include modelos.lib
Vg g 0 dc 0 ac 1
Rs g in 1k
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RC vcc c 4.7k
RE e 0 1k
CE e 0 100u
Q1 c b e Q2N3904
Cin in b 10u
Cout c out 10u
RL out 0 10k
.control
op
print @q1[cpi]  $ => 14,9 pF
print @q1[cmu]  $ => 1,85 pF
ac dec 100 1 1g
let g = vdb(out)
meas ac gmid find g at=1k
let g3 = gmid - 3
meas ac flo when g=g3 rise=1
meas ac fhi when g=g3 fall=1
print gmid  $ => 36,5 dB
print flo  $ => 40,4 Hz
print fhi  $ => 1,10 MHz
alter Rs = 10k
ac dec 100 1 1g
let g = vdb(out)
meas ac gmid2 find g at=1k
let g3 = gmid2 - 3
meas ac fhi2 when g=g3 fall=1
print gmid2  $ => 28,0 dB
print fhi2  $ => 305 kHz
.endc
.end
```

Con 1 kΩ de fuente, banda pasante de 40 Hz a 1,1 MHz y 36,5 dB (menos que los 38,3 del capítulo 9 porque la fuente y los 4,4 kΩ de entrada forman un divisor). Con 10 kΩ, el corte alto cae a 305 kHz. ¿Por qué depende el corte alto de la fuente, si las capacidades son las mismas?

## El efecto Miller

Mira C_μ: une la base con el colector, y el colector se mueve 83 veces más que la base y en sentido contrario. Si la base sube 1 mV, el colector baja 83 mV: entre las patas de C_μ hay 84 mV de diferencia. La corriente que la fuente tiene que dar para cargar C_μ es la de un condensador 84 veces mayor conectado a masa. Es el **efecto Miller** (John Milton Miller lo describió en 1920 con válvulas): una capacidad entre la entrada y la salida de un amplificador inversor de ganancia A se ve desde la entrada como

```text
C_M = C_μ · (1 + |A|)
```

El polo de entrada lo forman C_π + C_M con la resistencia que hay en la base: la de la fuente (en paralelo con R1‖R2), más rb, todo en paralelo con r_π:

```python
cpi, cmu = 14.9e-12, 1.85e-12
av = gm * par(4.7e3, 10e3, ro)
cm = cmu * (1 + av)
print(round(av, 1), round(cm * 1e12))  # => 83.5 156
r1k, r10k = (par(par(Rs, RB) + rb, rpi) for Rs in (1e3, 10e3))
polo = lambda r: round(1 / (2 * math.pi * r * (cpi + cm)) / 1e3)
print(round(r1k), polo(r1k), round(r10k), polo(r10k))  # => 819 1135 3000 310
```

(Resistencia vista en la base, en ohmios, y el polo, en kilohercios, para cada fuente.)

Los 1,85 pF se ven como **156 pF**, diez veces C_π, y a mano salen 1,14 MHz y 310 kHz, frente a 1,10 MHz y 305 kHz en ngspice. El corte depende de la fuente porque es ella la que carga esos 171 pF.

Con una fuente de 50 Ω (el generador directo) el polo de entrada se iría a decenas de megahercios y empezarían a mandar otros (el de salida, con C_μ y las capacidades de la carga en el colector). El Miller no es un problema del transistor, sino de usarlo con **ganancia de tensión desde una fuente de impedancia alta**.

## El cascodo

Si el problema es que el colector de Q1 se mueve mucho, la cura es que no se mueva. Pon encima de Q1 un segundo transistor en **base común** (capítulo 10), con la base fija para la señal. El emisor de Q2 es una entrada de 1/g_m ≈ 38 Ω: la corriente de colector de Q1 entra por ahí sin apenas mover la tensión, y Q2 la entrega íntegra a RC. Q1 ve en su colector 38 Ω, así que su ganancia de tensión es de una vez (g_m·38 Ω ≈ 1) y su C_μ se multiplica por 2, no por 84. La ganancia total no cambia: la misma corriente g_m·v_in llega a la misma RC.

![Esquema eléctrico del cascodo. Abajo, Q1 en emisor común con la polarización de siempre: desde el terminal in, Cin de 10 µF llega a la base (b), con R1 de 56 kΩ a +9 V y R2 de 10 kΩ a masa; del emisor (e) bajan RE de 1 kΩ y, en paralelo, el electrolítico CE de 100 µF a masa. Encima, Q2 en base común: el colector de Q1 va al emisor de Q2 por el nudo x (unos 2,2 V). La base de Q2 (nudo bc, unos 2,8 V) está fijada por R3 de 47 kΩ a +9 V y R4 de 22 kΩ a masa, con el condensador CB de 10 µF a masa. El colector de Q2 (c) va a +9 V por RC de 4,7 kΩ y, por el electrolítico Cout de 10 µF, al terminal out, con RL de 10 kΩ a masa.](figures/11-cascode.svg "El cascodo: Q2 en base común encima de Q1 en emisor común")

```spice
Cascodo con la polarización de referencia, fuentes de 1 y 10 kOhm
.include modelos.lib
Vg g 0 dc 0 ac 1
Rs g in 1k
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RE e 0 1k
CE e 0 100u
Q1 x b e Q2N3904
R3 vcc bc 47k
R4 bc 0 22k
CB bc 0 10u
Q2 c bc x Q2N3904
RC vcc c 4.7k
Cin in b 10u
Cout c out 10u
RL out 0 10k
.control
op
print v(x)  $ => 2,18 V
print v(c)  $ => 5,78 V
ac dec 100 1 1g
let g = vdb(out)
meas ac gmid find g at=1k
let g3 = gmid - 3
meas ac fhi when g=g3 fall=1
print gmid  $ => 36,6 dB
print fhi  $ => 8,41 MHz
alter Rs = 10k
ac dec 100 1 1g
let g = vdb(out)
meas ac gmid2 find g at=1k
let g3 = gmid2 - 3
meas ac fhi2 when g=g3 fall=1
print fhi2  $ => 2,56 MHz
.endc
.end
```

La misma ganancia y el corte alto de 1,10 a 8,4 MHz con 1 kΩ, y de 305 kHz a 2,56 MHz con 10 kΩ: unas ocho veces más por un transistor y tres resistencias. El precio es tensión: Q1 trabaja con 1,5 V entre colector y emisor y queda menos margen para la excursión de salida.

## Ganancia por ancho de banda

Hay otra forma de ganar ancho de banda sin transistores: **bajar la ganancia**. Si dejas parte de RE sin desacoplar (capítulo 9), |A| baja, el Miller multiplica menos y el polo sube. El mismo amplificador con fuente de 1 kΩ y 0, 120 y 1000 Ω de RE sin desacoplar (la ganancia a 10 kHz, ya en la banda pasante):

```spice
Ganancia frente a ancho de banda con distintas RE sin desacoplar
.include modelos.lib
Vg g 0 dc 0 ac 1
Rs g in 1k
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RC vcc c 4.7k
RE1 e e2 1m
RE2 e2 0 1k
CE e2 0 100u
Q1 c b e Q2N3904
Cin in b 10u
Cout c out 10u
RL out 0 10k
.control
let const.k = 0
let const.a = vector(3)
let const.f = vector(3)
foreach re1 1m 120 1000
  alter RE1 = $re1
  alter RE2 = {1000.001 - $re1}
  ac dec 100 10 1g
  let g = vdb(out)
  meas ac gmid find g at=10k
  let g3 = gmid - 3
  meas ac fhi when g=g3 fall=1
  let const.a[const.k] = 10^(gmid/20)
  let const.f[const.k] = fhi
  let const.k = const.k + 1
end
setplot const
print a[0]  $ => 67,0
print f[0]  $ => 1,10 MHz
print a[1]  $ => 17,5
print f[1]  $ => 3,66 MHz
print a[2]  $ => 2,73
print f[2]  $ => 12,4 MHz
.endc
.end
```

El producto ganancia por ancho de banda vale 74, 64 y 34 MHz: no es constante del todo, porque con poca ganancia mandan otros polos, pero mientras un polo dominante fije el corte, **dividir la ganancia multiplica el ancho de banda en proporción parecida**. En el operacional (capítulo 15) la regla será casi exacta, y su número, el **GBW**, sale en la primera página de cada hoja de datos.

## En la mesa

Barre la frecuencia del amplificador de referencia con el atenuador 1:100 del capítulo 9 (generador a 1 V pico a pico), midiendo sobre la carga de 10 kΩ en pasos de 1, 2, 5 desde 10 Hz, y busca dónde la salida cae al 71 % (−3 dB) del valor a 1 kHz. El corte alto depende de cómo mires: una sonda en ×1 son, con su cable, del orden de 100 pF, y en ×10 unos 10–15 pF (mira la tuya; capítulo 20 de *Circuitos*), colgados de una salida de 3,1 kΩ. La simulación del montaje con las dos sondas:

```spice
En la mesa: barrido con el atenuador y la sonda del osciloscopio
.include modelos.lib
Vgen g0 0 dc 0 ac 1
Rgen g0 g 50
Ra g in 10k
Rb in 0 100
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RC vcc c 4.7k
RE e 0 1k
CE e 0 100u
Q1 c b e Q2N3904
Cin in b 10u
Cout c out 10u
RL out 0 10k
Csonda out 0 15p
.control
ac dec 100 1 1g
let g = vdb(out) - vdb(in)
meas ac gmid find g at=1k
let g3 = gmid - 3
meas ac flo when g=g3 rise=1
meas ac fhi when g=g3 fall=1
print gmid  $ => 38,3 dB
print flo  $ => 44,4 Hz
print fhi  $ => 2,93 MHz
alter Csonda = 100p
ac dec 100 1 1g
let g = vdb(out) - vdb(in)
meas ac gmid2 find g at=1k
let g3 = gmid2 - 3
meas ac fhi2 when g=g3 fall=1
print fhi2  $ => 496 kHz
.endc
.end
```

Espera el corte bajo hacia 44 Hz (con las tolerancias de los electrolíticos, que suelen ser de ±20 %, entre unos 37 y 55 Hz: f_L es inversamente proporcional a CE). El alto saldrá en unos 2,9 MHz con la sonda en ×10 y en unos 0,5 MHz en ×1: lo que mides es la sonda, no el transistor. Si tu generador no llega a esas frecuencias, basta con ver que en ×1 la caída empieza mucho antes. **El instrumento forma parte del circuito**.

## Avería

Un compañero ha montado un amplificador para una guitarra con el circuito de referencia y dice que «suena flojo de graves». Con el generador y el atenuador, la ganancia a 1 kHz es de 37,6 dB, casi la esperada; a 100 Hz, 26 dB; a 50 Hz, 20 dB. Las tensiones de continua son las del capítulo 8.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La continua está bien y la ganancia a 1 kHz también: no hay nada roto en la polarización ni en el transistor. El problema es solo de frecuencias bajas, así que es un condensador de acoplo o de desacoplo demasiado pequeño.

Una caída de 12 dB a 100 Hz y de solo 0,6 dB a 1 kHz es un polo hacia 380 Hz. ¿De qué condensador? Las medidas de ganancia no lo distinguen (un CE de 10 µF daría un polo parecido, hacia 430 Hz), pero el osciloscopio sí, a 100 Hz: si el culpable es CE, el emisor tiene señal; si es Cin, la base tiene bastante menos señal que el nodo `in`, porque el condensador se come la diferencia. Con 100 nF en Cin, 1/(2π·(50 Ω + 4,4 kΩ)·100 nF) ≈ 368 Hz, y la simulación da exactamente los síntomas:

```spice
Avería: condensador de entrada de 100 nF
.include modelos.lib
Vg g 0 dc 0 ac 1
Rs g in 50
Vcc vcc 0 9
R1 vcc b 56k
R2 b 0 10k
RC vcc c 4.7k
RE e 0 1k
CE e 0 100u
Q1 c b e Q2N3904
Cin in b 100n
Cout c out 10u
RL out 0 10k
.control
ac dec 100 1 1g
let g = vdb(out)
meas ac g1k find g at=1k
meas ac g100 find g at=100
meas ac g50 find g at=50
meas ac gmax max g
let g3 = gmax - 3
meas ac flo when g=g3 rise=1
print g1k  $ => 37,6 dB
print g100  $ => 26,1 dB
print g50  $ => 19,8 dB
print flo  $ => 382 Hz
.endc
.end
```

Un 100 nF cerámico lleva «104» impreso: es fácil cogerlo de la caja equivocada. Y aunque se arregle Cin, este circuito no es buena entrada para una guitarra: una pastilla tiene varios kilohmios de resistencia y bastante más impedancia a frecuencias altas, y los 4,4 kΩ de entrada se comerían buena parte de la señal y de los agudos. Delante hace falta una entrada de impedancia alta (un operacional como seguidor, capítulo 15).
</details>

## Resumen

- Por abajo, cada condensador forma un polo con la resistencia que ve. El de emisor ve 1/g_m más la base dividida por β + 1 (unos 40 Ω) y casi siempre fija el corte: 40 Hz en el circuito de referencia.
- Por arriba mandan C_π (unión base-emisor y difusión, 14,9 pF) y C_μ (unión base-colector, 1,85 pF).
- **Efecto Miller**: C_μ se ve desde la base multiplicada por 1 + |A| (156 pF). El corte alto depende de la impedancia de la fuente: 1,1 MHz con 1 kΩ, 305 kHz con 10 kΩ.
- El **cascodo** (base común encima del emisor común) sujeta el colector de Q1 y elimina el Miller: la misma ganancia con 8 veces más ancho de banda.
- Bajar la ganancia con realimentación sube el ancho de banda en proporción parecida: la idea del **GBW** de los operacionales.
- En la mesa, la sonda del osciloscopio forma un polo con la impedancia de salida: con ×1 mides la sonda, no el amplificador.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el efecto Miller no afecta al seguidor de emisor ni a la base común?</summary>

El Miller necesita una capacidad entre la entrada y una salida que se mueva mucho y en contra. En el seguidor, la que une entrada y salida es C_π, y el emisor se mueve casi igual que la base: C_π se ve reducida por (1 − A), con A ≈ 1. C_μ va al colector, fijo a la alimentación: se ve tal cual. En la base común, la entrada es el emisor y la base está a masa: C_μ une el colector con masa (carga la salida, pero sin multiplicarse) y C_π une la entrada con masa. Ninguna une entrada y salida.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres que el amplificador de referencia, con una fuente de 1 kΩ, corte por abajo en 20 Hz en vez de 40 Hz sin cambiar la polarización. ¿Qué cambias y cuánto?</summary>

El polo que manda es el de CE, que ve 39,8 Ω. Para bajarlo a la mitad hay que doblar CE: 200 µF (o 220 µF, el valor comercial), que deja f ≈ 1/(2π·39,8·220 µF) ≈ 18 Hz. Los otros dos polos (3 y 1,1 Hz) siguen lejos. La alternativa, si sobra ganancia, es dejar 120 Ω de RE sin desacoplar: CE ve 880 Ω en paralelo con unos 162 Ω (120 más los 41,7 de 1/g_m y la base), unos 137 Ω, y con los mismos 100 µF el polo baja a unos 12 Hz, con la ganancia reducida a unas 20 veces.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone un amplificador de 10 MHz para un fotodiodo con este mismo emisor común y una resistencia de 100 kΩ que convierte la corriente del fotodiodo en tensión en la base. ¿Llegará a 10 MHz?</summary>

No, ni de lejos. La fuente que ve la base es de unos 100 kΩ en paralelo con R1‖R2 y r_π, unos 4 kΩ, y la capacidad de entrada es C_π más la de Miller (unos 171 pF) más la del propio fotodiodo (decenas de picofaradios): el polo queda hacia 200 kHz. Para un fotodiodo rápido, la entrada tiene que ser de baja impedancia: una base común (37 Ω de entrada, sin Miller), un cascodo o, más habitual, un amplificador de transimpedancia con operacional rápido (capítulo 16), que mantiene la tensión del fotodiodo casi fija y así anula su capacidad.
</details>
