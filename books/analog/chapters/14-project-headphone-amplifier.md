# Proyecto de mesa: amplificador de auriculares discreto

Este proyecto junta la parte II en un aparato que se oye: un amplificador de auriculares con una pila de 9 V, dos etapas y tres transistores. La primera etapa es el emisor común de referencia de los capítulos 8 a 11, con sus valores, que da la ganancia de tensión. La segunda es un push-pull en clase AB (capítulo 13) que da la corriente que unos auriculares de 32 Ω necesitan y que el emisor común solo no puede dar. Calcularás y simularás cada punto de trabajo, la ganancia, el ancho de banda, la máxima amplitud y la distorsión, ajustarás la corriente de reposo con un *trimmer* y conectarás el móvil.

Repasa la polarización (capítulo 8), la pequeña señal (capítulo 9), las impedancias de entrada y salida (capítulo 10), la respuesta en frecuencia (capítulo 11) y las etapas de salida (capítulo 13).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: cada número de la tabla se puede estimar a mano con lo que ya sabes, y la gracia es comprobar tus estimaciones en la mesa. Seguridad: solo una pila de 9 V. Respeta la polaridad de los tres electrolíticos. Empieza **siempre** con el *trimmer* a cero ohmios: al máximo, la corriente de reposo pasaría de 30 mA y los transistores de salida se calentarían cada vez más. Y **no te pongas los auriculares** hasta haber comprobado la salida con el osciloscopio y con el volumen del móvil al mínimo: al conectar la pila, la carga del condensador de salida da un golpe seco.

## Lo que necesitas

- Pila de 9 V con su clip y un interruptor.
- Transistores: dos 2N3904 y un 2N3906.
- Dos diodos 1N4148.
- Resistencias del 5 %: 56 kΩ, 10 kΩ, 4,7 kΩ, 1 kΩ, 680 Ω, dos de 2,2 Ω y una de 33 Ω de ½ W (carga de prueba; 33 Ω es el valor E12 más cercano a 32 Ω).
- *Trimmer* (potenciómetro de ajuste) de 1 kΩ.
- Electrolíticos: 10 µF (16 V o más), 100 µF (16 V) y 470 µF (16 V).
- Unos auriculares de 32 Ω o un altavoz pequeño de 8 Ω con una resistencia de 22 Ω y ½ W en serie, un conector hembra de 3,5 mm (o un cable con jack cortado) para la entrada y otro para los auriculares.
- Multímetro, generador de funciones y osciloscopio.

## El circuito

```text
  +9 V --+-----------+-------------------------+
         |           |                         | c
      [R1 56k]    [RC 4k7]                     |
         |           | b1 ---------------------|< Q2 (2N3904)
  C1 10µ |+       [RV 1k]                      | e2
 ent -||-+ b         | d1                   [RE2 2,2]
         |          D1 ▼                       |
         |           | d2                      +---- sal0 --||-- sal
         |          D2 ▼                       |       +  CO 470µ |
         |           | c                    [RE3 2,2]          [RL 32]
         |           +--------+                | e3              |
         |           | c      +----------------|< Q3 (2N3906)    |
         +---------|< Q1 (2N3904)              | c               |
         |           | e                       |                 |
      [R2 10k]       +------+                  |                 |
         |        [RE 1k] [RG 680]             |                 |
         |           |      | x                |                 |
         |           |   CE 100µ +             |                 |
  0 V ---+-----------+------+------------------+-----------------+
```

Q1 es el amplificador de referencia: R1, R2, RC = 4,7 kΩ, RE = 1 kΩ y C1 = 10 µF, con su punto de trabajo de los capítulos 8 y 9. Hay dos variantes, dichas:

1. **RG = 680 Ω en serie con el desacoplo de emisor**. Con el emisor desacoplado del todo, la ganancia sería de más de cien y una señal de móvil la recortaría; además, el emisor común sin realimentación distorsiona mucho con decenas de milivoltios (capítulo 9). Con RG, en alterna el emisor ve RE‖RG ≈ 405 Ω: la ganancia baja a unas diez veces y la distorsión con ella.
2. **La corriente de colector de Q1 pasa por el *trimmer* y los dos diodos**. Esa cadena es la polarización de la etapa AB: los diodos dan unos 1,2 V y el *trimmer* añade lo que falte para la corriente de reposo elegida. La carga de 10 kΩ del circuito de referencia no está: la sustituye la etapa de salida.

Q2 y Q3 forman el push-pull. Con una sola pila, la salida no está a 0 V sino a unos 5 V, así que la carga se acopla con el electrolítico de 470 µF, positivo hacia `sal0`.

## Las medidas esperadas

Primero, a mano, el punto de trabajo de Q1 con el Thévenin de la base (capítulo 8):

```python
vt = 0.02585
r1, r2, rc, re, rg = 56e3, 10e3, 4.7e3, 1e3, 680
vth = 9 * r2 / (r1 + r2)
rth = r1 * r2 / (r1 + r2)
beta, vbe = 230, 0.645
ie = (vth - vbe) / (re + rth / (beta + 1))
ic = ie * beta / (beta + 1)

print(round(ie * re, 3))  # => 0.693
print(round(9 - rc * ic, 2))  # => 5.76
re_ac = vt / ic + re * rg / (re + rg)
print(round(re_ac))  # => 442
r_entrada_salida = (beta + 1) * (32 + 2.2 + 2.6)
print(round(rc * r_entrada_salida / (rc + r_entrada_salida) / re_ac, 1))  # => 6.8
```

V_E = 0,69 V, I_C = 0,69 mA y la base de Q2 a 9 − 4,7 kΩ · 0,69 mA ≈ 5,76 V. La salida queda una V_BE más abajo, a unos 5,05 V. Para la ganancia, la resistencia de emisor en alterna es r_e + RE‖RG = 37,7 + 405 ≈ 442 Ω; la carga del colector es RC en paralelo con la entrada de la etapa de salida, que es β veces lo que hay en sus emisores (32 Ω de carga, 2,2 Ω y unos 2,6 Ω de r_e con 5 mA de reposo, repartidos entre los dos transistores), unos 8,5 kΩ. La ganancia hasta el colector es unas 6,8 veces; el seguidor pierde algo, porque su ganancia no es exactamente 1.

La simulación del circuito completo, con el *trimmer* en 330 Ω, la posición que da 5 mA de reposo con los modelos del libro. Los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17:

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

```spice
Amplificador de auriculares: punto de trabajo y respuesta en frecuencia
.include modelos.lib
Vcc vcc 0 9
Vin ent 0 dc 0 ac 1
C1 ent b 10u
R1 vcc b 56k
R2 b 0 10k
Q1 c b e Q2N3904
RE e 0 1k
RG e x 680
CE x 0 100u
RC vcc b1 4.7k
RV b1 d1 330
D1 d1 d2 D1N4148
D2 d2 c D1N4148
Q2 vcc b1 e2 Q2N3904
RE2 e2 sal0 2.2
Q3 0 c e3 Q2N3906
RE3 sal0 e3 2.2
CO sal0 sal 470u
RL sal 0 32
.control
op
let vre = v(e2) - v(e3)
let iq = @q2[ic]
let consumo = -i(vcc)
print v(b)  $ => 1,338 V
print v(e)  $ => 0,693 V
print v(b1)  $ => 5,78 V
print v(c)  $ => 4,36 V
print v(sal0)  $ => 5,07 V
print vre  $ => 21,7 mV
print iq  $ => 4,92 mA
print consumo  $ => 5,74 mA
ac dec 20 1 100meg
meas ac g1k find vdb(sal) at=1k
let g3 = g1k - 3
meas ac fbaja when vdb(sal)=g3 rise=1
meas ac falta when vdb(sal)=g3 fall=1
print g1k  $ => 15,26 dB ±0,05
print fbaja  $ => 6,92 Hz ±2 %
print falta  $ => 3,0 MHz ±3 %
.endc
.end
```

La ganancia es de 15,3 dB (5,8 veces), de 6,9 Hz a 3 MHz. El corte bajo lo pone sobre todo el condensador de salida con la carga: 1/(2π · 470 µF · (32 Ω + unos 15 Ω de resistencia de salida)) ≈ 7 Hz. El alto, muy por encima de lo audible, depende en la mesa de las capacidades de la placa de prototipos y de los cables, que el modelo no tiene: no esperes llegar a los 3 MHz, y quizá tu generador tampoco.

La distorsión con 0,2 V de pico a la entrada y la amplitud a la que recorta, con 0,6 V de pico (cambiando la amplitud de la fuente con `alter @vin[sin]`); la THD se calcula como en el capítulo 13:

```spice
Amplificador de auriculares: distorsion y recorte
.include modelos.lib
Vcc vcc 0 9
Vin ent 0 dc 0 sin(0 0.2 1k)
C1 ent b 10u
R1 vcc b 56k
R2 b 0 10k
Q1 c b e Q2N3904
RE e 0 1k
RG e x 680
CE x 0 100u
RC vcc b1 4.7k
RV b1 d1 330
D1 d1 d2 D1N4148
D2 d2 c D1N4148
Q2 vcc b1 e2 Q2N3904
RE2 e2 sal0 2.2
Q3 0 c e3 Q2N3906
RE3 sal0 e3 2.2
CO sal0 sal 470u
RL sal 0 32
.control
tran 1u 24.999m 20.999m 1u
linearize v(sal)
let w = 2*pi*1k*time
define arm(k) 2*sqrt(mean(v(sal)*sin(k*w))^2 + mean(v(sal)*cos(k*w))^2)
let thd = 100*sqrt(arm(2)^2 + arm(3)^2 + arm(4)^2 + arm(5)^2 + arm(6)^2 + arm(7)^2)/arm(1)
print arm(1)  $ => 1,062 V
print thd  $ => 2,33 ±3 %
alter @vin[sin] = [ 0 0.6 1k ]
tran 1u 24.999m 20.999m 1u
meas tran vmax max v(sal)
meas tran vmin min v(sal)
print vmax  $ => 1,68 V ±2 %
print vmin  $ => -2,47 V ±2 %
.endc
.end
```

Con 1,06 V de pico en 32 Ω (unos 18 mW, mucho para unos auriculares), la THD es del 2,3 %. Con una entrada de 0,6 V de pico, la salida se recorta en +1,68 V y −2,47 V: **la parte de arriba recorta primero**. Por qué, en la etapa 4.

Las resistencias del 5 % y la β de cada transistor mueven los valores. Un Monte Carlo con las fórmulas de antes, resistencias repartidas uniformemente en ±5 % y β entre 100 y 300 (el rango que garantiza la hoja del 2N3904, onsemi *2N3903/D*, a 10 mA), da el margen de los puntos de trabajo y de la ganancia (aplicando la variación relativa de la fórmula a los 15,26 dB simulados):

```python
import math
import random

def etapa(r1, r2, rc, re, rg, beta, beta_sal, vbe=0.645):
    vth = 9 * r2 / (r1 + r2)
    rth = r1 * r2 / (r1 + r2)
    ie = (vth - vbe) / (re + rth / (beta + 1))
    ic = ie * beta / (beta + 1)
    v_arriba = 9 - rc * ic
    r_ent = (beta_sal + 1) * (32 + 2.2 + 2.6)
    re_ac = 0.02585 / ic + re * rg / (re + rg)
    ganancia = (rc * r_ent / (rc + r_ent)) / re_ac
    return ie * re + vbe, ie * re, v_arriba, v_arriba - 0.71, ganancia

nominal = etapa(56e3, 10e3, 4.7e3, 1e3, 680, 230, 230)
random.seed(14)

def tol(x):
    return x * random.uniform(0.95, 1.05)

muestras = [etapa(tol(56e3), tol(10e3), tol(4.7e3), tol(1e3), tol(680),
                  random.uniform(100, 300), random.uniform(100, 300)) for _ in range(500)]

def rango(i):
    v = sorted(m[i] for m in muestras)
    return v[12], v[-13]   # sin el 2,5 % de cada extremo

for i, nombre in enumerate(["VB", "VE", "base de Q2", "salida"]):
    print(f"{nombre}: {rango(i)[0]:.2f} a {rango(i)[1]:.2f} V")
lo, hi = rango(4)
print(round(15.26 + 20 * math.log10(lo / nominal[4]), 1))  # => 12.2
print(round(15.26 + 20 * math.log10(hi / nominal[4]), 1))  # => 16.2
```

```text
VB: 1.25 a 1.41 V
VE: 0.60 a 0.77 V
base de Q2: 5.31 a 6.23 V
salida: 4.60 a 5.52 V
```

| Medida | Valor esperado (simulado) | Margen razonable |
|---|---|---|
| V_B (base de Q1) | 1,34 V | 1,25–1,41 V |
| V_E (emisor de Q1) | 0,69 V | 0,60–0,77 V |
| Base de Q2 (`b1`) | 5,78 V | 5,3–6,2 V |
| Salida en reposo (`sal0`) | 5,07 V | 4,6–5,5 V |
| Tensión entre `e2` y `e3` | 21,7 mV | la ajustas tú: 20–24 mV |
| Corriente de reposo | 4,9 mA | 4,5–5,5 mA, tras el ajuste |
| Consumo total | 5,7 mA | 5,2–6,4 mA |
| Ganancia a 1 kHz con 33 Ω | 15,3 dB (5,8 veces) | 12–16 dB |
| Corte bajo (−3 dB) | 6,9 Hz | 5,5–9 Hz (los electrolíticos tienen tolerancias amplias; ±20 % es habitual) |
| Corte alto (−3 dB) | 3 MHz en simulación | por encima de 100 kHz; lo limitan la placa y los cables |
| Recorte positivo | +1,68 V de pico | 1,2–1,7 V (baja con β; con β ≈ 120 la simulación da 1,16 V) |
| THD con 1,06 V de pico | 2,3 % | del orden de 2–3 %; depende de los transistores |

## Etapa 1: el preamplificador

Monta Q1 con R1, R2, RE, RG, CE y C1, y la cadena RC–*trimmer*–D1–D2 hasta su colector, sin los transistores de salida. Pon el *trimmer* a cero (mide con el óhmetro antes de montarlo: tiene que marcar unos pocos ohmios entre el cursor y el extremo que uses). Conecta la pila y mide V_B, V_E, `b1` y `c`.

Sin la etapa de salida, `b1` y la base de Q1 ya deben estar en su sitio (unos 1,34 V, 0,69 V y 5,78 V). `c` queda unos 1,2 V por debajo de `b1`: los dos diodos.

<details class="ej" markdown="1">
<summary>Pista: si V_E es mucho menor que 0,6 V</summary>

Con V_E baja, I_C es baja. Mira V_B: si también es baja, el divisor está mal (¿56 kΩ o 560 kΩ? ¿10 kΩ en su sitio?). Si V_B está bien pero V_E es casi 0, el transistor no conduce: patillas cambiadas (el orden E-B-C cambia entre fabricantes) o un emisor sin conectar. Calcula siempre I_C = V_E/RE antes de seguir: todo lo demás depende de ella.
</details>

## Etapa 2: la etapa de salida y la corriente de reposo

Añade Q2, Q3, RE2, RE3, el condensador de salida y la carga de prueba de 33 Ω. Con el *trimmer* a cero, conecta la pila y mide la tensión entre `e2` y `e3`: será de muy pocos milivoltios (con el *trimmer* a cero, la simulación da 0,13 mA de reposo). Gira el *trimmer* despacio hasta que esa tensión sea de 22 mV: por las dos resistencias de 2,2 Ω pasan entonces 22 mV/4,4 Ω = 5 mA. Mide la salida en reposo (`sal0`) y el consumo con el multímetro en serie con la pila.

<details class="ej" markdown="1">
<summary>Pista: por qué 5 mA</summary>

La resistencia de salida de un push-pull cerca del cruce es, para cada transistor, r_e = V_T/I_q más su resistencia de emisor (capítulo 13). Con 0,13 mA, r_e ≈ 200 Ω por transistor: frente a 32 Ω, la salida casi no da señal mientras sea pequeña, que es justo el volumen normal de escucha. Con 5 mA, r_e ≈ 5 Ω. Más corriente apenas mejora (la distorsión ya la domina el preamplificador) y gasta pila: a 5 mA cada transistor de salida disipa unos 20–25 mW, nada.
</details>

<details class="ej" markdown="1">
<summary>Pista: si la tensión entre e2 y e3 no deja de subir</summary>

Es la deriva térmica del capítulo 13. Espera un minuto tras cada ajuste; si sigue subiendo sola, pon los diodos en contacto con las cápsulas de Q2 y Q3 (un poco de cinta o una gota de silicona) para que se calienten a la vez. Si la tensión es de cientos de milivoltios con el *trimmer* casi a cero, revisa la orientación de los diodos y de los transistores.
</details>

## Etapa 3: ganancia y ancho de banda

Generador a 1 kHz, 0,1 V de pico (200 mV pico a pico), sin continua, en la entrada. Canal 1 en la entrada, canal 2 en `sal` (después del condensador). La simulación da 0,56 V de pico: 5,6 veces, algo menos que en pequeña señal, porque con 0,1 V ya hay algo de distorsión. Baja la frecuencia hasta que la salida caiga al 71 %, y súbela después hasta donde llegue tu generador.

<details class="ej" markdown="1">
<summary>Pista: si la ganancia sale de solo unas 2 veces</summary>

Comprueba la corriente de reposo. Con el *trimmer* a cero, la simulación da solo 2,2 veces de ganancia (6,7 dB), porque la etapa de salida, con una r_e de cientos de ohmios, forma un divisor con la carga. Si la ganancia sale de unas cien veces, RG está en cortocircuito y el emisor queda desacoplado del todo.
</details>

## Etapa 4: máxima amplitud y distorsión

Sube la amplitud del generador mientras miras la salida. Hacia 0,3 V de pico de entrada verás que la parte de arriba de la senoidal se empieza a aplanar en unos +1,7 V, mientras la de abajo aún tiene margen. Si tu osciloscopio tiene FFT, mira los armónicos con 0,2 V de entrada: el segundo es el mayor.

<details class="ej" markdown="1">
<summary>Pista: por qué recorta antes arriba</summary>

Para que la salida suba, Q2 necesita corriente de base, y la única fuente de esa corriente es RC, desde los 9 V. Con 1,7 V de pico sobre 33 Ω pasan unos 50 mA, y con una β de unos 160 a esa corriente hacen falta 0,3 mA de base: 1,5 V de caída en RC. La base de Q2 no puede subir más de lo que deja esa caída, aunque Q1 deje de conducir del todo. Hacia abajo no hay ese problema: Q1 absorbe la corriente de base de Q3 sin dificultad. Por eso el recorte positivo depende tanto de la β de Q2. La cura clásica es el *bootstrap* (en «Para ir más allá»).
</details>

## Etapa 5: escuchar

Quita la carga de prueba y conecta un auricular (punta y manguito del jack: 32 Ω). Con los dos en serie (punta y anillo, sin el manguito) tendrás 64 Ω, que también vale y casi no cambia nada. Une el canal izquierdo del móvil (punta) a C1 y su masa (manguito) a la masa del circuito, con el volumen del móvil al mínimo. Súbelo poco a poco. Si usas el altavoz de 8 Ω, ponle 22 Ω en serie: el conjunto se parece a la carga para la que está diseñado y la resistencia limita la corriente.

## Avería

Un compañero ha montado el amplificador y suena distorsionado en cuanto sube un poco el volumen. En el osciloscopio, con 0,6 V de pico a la entrada, la parte de arriba de la salida se aplana en +1,05 V y la de abajo llega a −2,1 V. Para conseguir 22 mV entre `e2` y `e3` tuvo que girar el *trimmer* hasta unos 920 Ω. Mides en reposo: V_B = 0,96 V, V_E = 0,34 V, base de Q2 = 7,43 V, salida = 6,72 V.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Todo apunta a la corriente de Q1. V_E = 0,34 V da I_C = 0,34 mA, la mitad de lo previsto, y V_B también es baja: Q1 está bien, el problema es la tensión que le da el divisor. Con menos corriente por RC, la base de Q2 sube a 7,43 V y la salida a 6,72 V: el punto de trabajo está **descentrado hacia la pila**. Queda menos sitio arriba, y RC tiene que dar la corriente de base de Q2 con menos tensión disponible: recorta en +1,05 V en lugar de +1,68 V. El *trimmer* lo confirma: la caída que hace falta en él es la misma, pero con la mitad de corriente hace falta casi el triple de resistencia.

¿Qué divisor da 0,96 V? 9 · 10/(10 + R1) ≈ 0,96 + la caída por la corriente de base da R1 ≈ 82 kΩ (gris, rojo, naranja) en lugar de 56 kΩ (verde, azul, naranja). La simulación con R1 = 82 kΩ y el *trimmer* en 920 Ω reproduce las medidas:

```spice
Averia: R1 de 82k en lugar de 56k
.include modelos.lib
Vcc vcc 0 9
Vin ent 0 dc 0 sin(0 0.6 1k)
C1 ent b 10u
R1 vcc b 82k
R2 b 0 10k
Q1 c b e Q2N3904
RE e 0 1k
RG e x 680
CE x 0 100u
RC vcc b1 4.7k
RV b1 d1 920
D1 d1 d2 D1N4148
D2 d2 c D1N4148
Q2 vcc b1 e2 Q2N3904
RE2 e2 sal0 2.2
Q3 0 c e3 Q2N3906
RE3 sal0 e3 2.2
CO sal0 sal 470u
RL sal 0 32
.control
op
let vre = v(e2) - v(e3)
print v(b)  $ => 0,965 V
print v(e)  $ => 0,339 V
print v(b1)  $ => 7,43 V
print v(sal0)  $ => 6,72 V
print vre  $ => 21,7 mV ±3 %
tran 1u 24.999m 20.999m 1u
meas tran vmax max v(sal)
meas tran vmin min v(sal)
print vmax  $ => 1,05 V ±2 %
print vmin  $ => -2,11 V ±2 %
.endc
.end
```

La lección: **ante un recorte asimétrico, mide primero el punto de trabajo**, no la señal. Y la corriente de reposo ajustada «bien» escondía el problema: el *trimmer* compensó el error de la primera etapa sin arreglarlo.
</details>

## Para ir más allá

- **Bootstrap**: parte RC en dos resistencias de 2,2 kΩ y une su punto medio a la salida con un electrolítico de 100 µF. En alterna, la tensión en la resistencia de arriba sigue a la salida y la corriente de base de Q2 ya no se agota al subir. Simúlalo y mide cuánto sube el recorte positivo.
- **Realimentación global**: une la salida (`sal0`, a través de un condensador) con el emisor de Q1 mediante una resistencia. Es la realimentación negativa del capítulo 15: la ganancia queda fijada por resistencias y la distorsión baja. Calcula cuánta ganancia de lazo te queda.
- **Multiplicador de V_BE**: cambia el *trimmer* y los diodos por un 2N3904 con un divisor entre colector y base (capítulo 13), pegado a Q2 y Q3.
- **Estéreo y volumen**: dos copias del circuito y un potenciómetro doble de 10 kΩ logarítmico a la entrada.

## Solución

<details class="ej" markdown="1">
<summary>Cálculos, simulación y el porqué de cada valor</summary>

**Punto de trabajo de Q1.** El Thévenin de la base: 1,364 V con 8,48 kΩ. Con β = 230 y V_BE = 0,645 V, I_E = (1,364 − 0,645)/(1 kΩ + 8,48 kΩ/231) = 0,693 mA. Es el mismo punto del capítulo 8, porque ni RG (en serie con un condensador) ni la cadena de diodos (en serie con RC) cambian la continua de la base y el emisor. Solo cambia V_CE: los diodos y el *trimmer* se llevan 1,4 V que antes tenía el transistor, que queda con 4,36 − 0,69 ≈ 3,7 V, todavía en zona activa con margen.

**Salida en reposo.** La base de Q2 está a 9 − 4,7 kΩ · 0,69 mA = 5,78 V, y la salida una V_BE (con 5 mA, unos 0,7 V) más abajo: 5,07 V. Lo ideal sería 4,5 V (la mitad de la pila). El descentrado es otra razón de que arriba recorte antes.

**Corriente de reposo.** La fija la tensión entre las bases de Q2 y Q3: dos diodos con 0,69 mA (unos 0,6 V cada uno) más la caída en el *trimmer*. Dos uniones base-emisor con 5 mA necesitan algo más de 0,7 V cada una, más 22 mV en las resistencias de emisor: faltan unos 230 mV, que con 0,69 mA son unos 330 Ω. En la mesa la posición será otra, porque los diodos y los transistores reales no son los del modelo: por eso se ajusta midiendo.

**Ganancia.** Ganancia del emisor común: R_carga/(r_e + RE‖RG), con R_carga = RC en paralelo con la entrada de la etapa de salida. La fórmula da 6,8 veces hasta el colector y la simulación, 5,8 hasta la carga: el seguidor pierde un 15 % entre su resistencia de salida (unos 15 Ω frente a 32) y la de la cadena de polarización entre las dos bases. La ganancia depende de β a través de la entrada de la etapa de salida, y por eso su margen es asimétrico.

**Ancho de banda.** Tres condensadores ponen polos bajos: C1 con la entrada de unos 8 kΩ (unos 2 Hz), CE con RG y lo que ve el emisor (otros 2 Hz) y CO con la carga y la resistencia de salida (unos 7 Hz), que domina. El polo alto sale de la capacidad colector-base de Q1 multiplicada por el efecto Miller (capítulo 11): con una ganancia de unas 7, unos 28 pF frente a la resistencia de la fuente, que en simulación es cero; por eso el corte simulado está tan alto.

**Distorsión.** A 0,2 V de pico, la corriente de Q1 varía un 60 % alrededor de su reposo: la exponencial del transistor (capítulo 9), aunque frenada por los 405 Ω de emisor, deforma más un semiciclo que otro, y por eso domina el segundo armónico. La etapa de salida, con 5 mA de reposo, aporta poco. La THD baja con la amplitud: con 0,02 V de entrada la misma simulación da un 0,14 %.

**Recorte.** Arriba, por la corriente de base que tiene que dar RC (etapa 4): con β más baja recorta antes, de ahí el margen de 1,2–1,7 V. Abajo, cuando Q1 se acerca a la saturación con su emisor subiendo con la señal.

Detalles que merece la pena mirar:

- **La cadena de polarización hace dos trabajos**: es la carga de Q1 y fija la corriente de reposo. Cualquier cambio en I_C de Q1 cambia las dos cosas, como en la avería.
- **El condensador de salida es enorme por la carga baja**: con 32 Ω, 470 µF dan 10 Hz; con 10 µF el corte estaría en 500 Hz y los graves desaparecerían (la avería del capítulo 11, en otra etapa).
- **El golpe al encender** es la carga de CO desde 0 hasta 5 V a través de los auriculares: un pico de corriente que se oye. Los amplificadores comerciales lo evitan con un relé que conecta la salida unos segundos después, o con alimentación simétrica y sin condensador.
</details>
