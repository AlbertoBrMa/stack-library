# Control en modo corriente

El lazo del capítulo 19 funciona, pero cuesta: un compensador tipo III con seis componentes colocados con cuidado alrededor de un doble polo que se mueve con la carga y con la ESR, y nada que limite la corriente si la salida se cortocircuita. Casi todos los controladores integrados que encontrarás en una placa hacen otra cosa: miden también la **corriente de la bobina** y la controlan ciclo a ciclo, con un lazo interno rápido; el lazo de tensión, por fuera, solo decide cuánta corriente pedir.

Este capítulo explica ese **control en modo corriente de pico**: por qué la bobina «desaparece» de la planta y basta un tipo II, por qué aparece una **oscilación subarmónica** con ciclos de trabajo por encima del 50 % y cómo la cura la **compensación de pendiente**, y por qué la **limitación de corriente** sale casi gratis. Todo, con el buck de referencia y el mismo amplificador de error del capítulo 19.

## La idea: controlar la corriente, no el ciclo de trabajo

En modo tensión, el amplificador de error fija el ciclo de trabajo, y la corriente de la bobina es una consecuencia que el lazo no ve: tarda medio ciclo de la resonancia LC en reaccionar. En **modo corriente de pico**, cada periodo funciona así:

1. Un reloj de 100 kHz enciende el MOSFET al empezar el periodo (pone a 1 un biestable RS).
2. La corriente de la bobina sube con pendiente (Vin − Vout)/L, y un sensor la convierte en tensión: v_i = Ri·i_L.
3. Un comparador apaga el MOSFET (pone a 0 el biestable) en cuanto v_i alcanza la tensión de control vc.

![Esquema de bloques del modo corriente de pico. Un reloj de 100 kHz llega a la entrada S de un biestable RS. Su salida Q mueve, a través del driver, el MOSFET de canal P del buck, que va de Vin al nodo sw; del nodo sw salen el diodo Schottky a masa y la bobina hacia la salida. Un sensor de corriente con Ri = 0,5 V/A mide la corriente del MOSFET y da v_i; a v_i se le suma una rampa de compensación de pendiente que se reinicia con el reloj. La suma entra en la entrada positiva de un comparador; en la negativa está vc, la salida del amplificador de error del lazo de tensión, que compara la salida dividida con Vref. La salida del comparador va a la entrada R del biestable y apaga el MOSFET. Un bloque de enmascaramiento de 200 ns ignora el comparador al principio de cada periodo.](figures/20-peak-current-mode.svg "Modo corriente de pico: el reloj enciende, la corriente apaga; el lazo de tensión solo fija el pico")

El ciclo de trabajo deja de ser una orden: sale solo de lo que tarde la corriente en llegar al pico. Si la entrada sube, la corriente sube más deprisa y el MOSFET se apaga antes, en el mismo periodo, sin que el lazo de tensión se entere: es un *feedforward* natural de Vin. Y si vc tiene un máximo, la corriente también: un límite de corriente ciclo a ciclo.

Es la estructura de los controladores clásicos como el UC3843 y de casi todos los reguladores conmutados integrados modernos. En los capítulos 22 y 28 el ATmega no puede hacerlo así (su ADC tarda decenas de microsegundos y no puede apagar el MOSFET a mitad de periodo según una corriente), pero la protección del capítulo 22 usa la misma idea con el comparador analógico.

## Medir la corriente

Con el buck de referencia, la corriente del MOSFET es la de la bobina mientras conduce, y eso basta: el modo corriente de pico solo necesita la subida. Hay tres maneras habituales:

- Una **resistencia de *shunt*** en serie con el MOSFET y un amplificador. En el buck de referencia, con el MOSFET en el lado alto, el *shunt* va entre Vin y la fuente del MIRF9540N, y el amplificador tiene que medir milivoltios encima de 12 V (un amplificador de corriente de lado alto). Con 50 mΩ y ganancia 10, Ri = 0,5 V/A: 0,5 V por amperio, que es lo que usa este capítulo.
- La **caída en la Rds(on)** del propio MOSFET: sin pérdidas extra, pero con la tolerancia y la deriva térmica de la Rds(on) (capítulo 3).
- Un **transformador de corriente**: aislado y sin pérdidas, para corrientes grandes.

Las tres tienen el mismo problema al encender: la capacidad del diodo Schottky (los 250 pF del DSS34) y la de la propia unión del nodo de conmutación se cargan de golpe, y la corriente medida tiene un pico de decenas de nanosegundos que el comparador tomaría por el final del periodo. Por eso se **enmascara** el comparador durante los primeros 100–300 ns (*leading-edge blanking*) y se filtra la señal con un RC pequeño. El precio es un tiempo mínimo de conducción: el MOSFET no puede encenderse menos de lo que dura el enmascaramiento.

## La bobina desaparece de la planta

Si el lazo interno funciona, la corriente media de la bobina sigue a vc/Ri en cada periodo, sin la dinámica de la bobina: para el lazo de tensión, la bobina es una **fuente de corriente controlada**. La planta que ve el amplificador de error es entonces esa corriente cargando el condensador y la carga:

Gvc(s) = v̂out/v̂c ≈ (1/Ri) · Z_o(s), con Z_o = R ∥ (ESR + 1/sC)

Un **polo simple**, en 1/(2π·R·C) = 318 Hz con 5 Ω, y el cero de la ESR en 31,8 kHz. Nada de doble polo, nada de pico de resonancia, y la fase nunca baja de −90°. Un tipo II del capítulo 19 sobra: el integrador aporta −90°, el cero del compensador devuelve casi todo, y el margen sale cerca de 90°.

Hay una letra pequeña. El lazo interno no es perfecto: actúa una vez por periodo, muestreando la corriente, y ese muestreo añade a la planta un **doble polo a fsw/2** cuyo factor de calidad depende del ciclo de trabajo y de la rampa de compensación (el modelo de Ridley, de 1990). Lejos de fsw/2 apenas quita fase; cerca, puede tener un pico enorme. Antes de diseñar el lazo de tensión hay que entender ese pico, porque es el mismo fenómeno que la oscilación subarmónica.

## La oscilación subarmónica

Imagina que, en un periodo, la corriente de la bobina empieza un poco más alta de lo normal, un error Δi₀ en el valle. Con la pendiente de subida m1 fija, llega antes al pico: el MOSFET se apaga Δi₀/m1 antes. Durante ese tiempo extra de apagado, la corriente baja con la pendiente m2, así que el periodo siguiente empieza con un error:

Δi₁ = −(m2/m1)·Δi₀

Cambiado de signo y multiplicado por m2/m1. Si m2/m1 < 1, el error se reduce periodo a periodo; si m2/m1 > 1, crece, alternando de signo: un periodo largo, uno corto, uno largo… La corriente oscila a la mitad de la frecuencia de conmutación, la **oscilación subarmónica**. En régimen permanente, m2/m1 = D/(1 − D), así que la frontera es **D = 0,5**:

```python
L, VF = 100e-6, 0.37

def pendientes(vin, vout=5.0):
    """Subida con el MOSFET y bajada con el diodo, en A/µs."""
    return round((vin - vout) / L * 1e-6, 4), round((vout + VF) / L * 1e-6, 4)

def perturbacion(vin, ma=0.0, n=6, d0=0.01):
    """Error de la corriente en el valle, periodo a periodo (ma: rampa, en A/µs), en mA."""
    m1, m2 = pendientes(vin)
    factor = -(m2 - ma) / (m1 + ma)
    return round(factor, 3), [round(d0 * factor**k * 1000, 1) for k in range(n)]

print(pendientes(12), pendientes(8))  # => (0.07, 0.0537) (0.03, 0.0537)
print(perturbacion(12))  # => (-0.767, [10.0, -7.7, 5.9, -4.5, 3.5, -2.7])
print(perturbacion(8))  # => (-1.79, [10.0, -17.9, 32.0, -57.4, 102.7, -183.8])
```

Con 12 V a la entrada (D ≈ 0,43), un error de 10 mA se reduce un 23 % por periodo: estable, aunque tarda en apagarse. Con 8 V (D ≈ 0,67, una batería de plomo descargada o una fuente que se cae), cada periodo lo multiplica por −1,79: en seis periodos, 10 mA se han convertido en 184. En el circuito real no crece sin fin (el ciclo de trabajo se satura), pero la conmutación queda alternando entre periodos largos y cortos, con un rizado mayor y un zumbido audible a fsw/2 si fsw es baja.

Lo bonito es que no tiene nada que ver con el lazo de tensión: es inestabilidad del **lazo de corriente**, ciclo a ciclo. Y a D < 0,5 tampoco es inocua: con −0,767, el Q de Ridley vale 4,6 y el lazo de tensión vería un pico de 13 dB a 50 kHz.

## La compensación de pendiente

La cura es sumar a la corriente medida una **rampa** que crece con pendiente ma desde el principio de cada periodo (o, lo que es lo mismo, restársela a vc). El comparador dispara ahora cuando Ri·i_L + rampa llega a vc, y repitiendo la cuenta de antes:

Δi₁ = −(m2 − ma)/(m1 + ma) · Δi₀

Con ma ≥ m2/2, el factor es menor que 1 en módulo para cualquier ciclo de trabajo hasta 1. Con ma = m2, el factor es cero: el error desaparece en un solo periodo (*deadbeat*), a cambio de que el lazo de corriente se parezca cada vez más al modo tensión. El valor habitual es entre m2/2 y m2:

```python
m2 = pendientes(8)[1]
print(perturbacion(8, ma=m2 / 2))  # => (-0.472, [10.0, -4.7, 2.2, -1.1, 0.5, -0.2])
print(round(m2 / 2 * 0.5 * 10, 3))  # => 0.134
```

Con ma = m2/2 = 0,027 A/µs, el factor a 8 V baja a −0,47. Pasada a tensión con Ri = 0,5 V/A, la rampa sube 0,134 V en cada periodo de 10 µs. Como m2 = (Vout + VF)/L, la rampa depende de la tensión de salida y de la bobina, no de la entrada: por eso los reguladores integrados especifican un rango de valores de L para su rampa interna, y con una bobina mucho menor que la recomendada aparece el subarmónico.

En ngspice, el modulador de corriente de pico necesita un biestable de verdad. La extensión XSPICE de ngspice trae modelos digitales (`d_srlatch`, puentes `adc_bridge` y `dac_bridge` entre lo analógico y lo digital) que encajan bien con el reloj y el comparador; la puerta del MOSFET la da una fuente B (Vin cuando está apagado, 0 cuando conduce) en lugar del driver del capítulo 8. Los modelos del libro, primero, y el modulador:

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
* archivo: modulador.lib
* Modulador de corriente de pico: reloj de 100 kHz, comparador, biestable RS y puerta.
* vc: control; isen: corriente medida (Ri voltios por amperio); in: entrada; g: puerta del P.
* sa: altura de la rampa de compensación en cada periodo (V); 200 ns de enmascaramiento.
.subckt MODCP vc isen in g params: sa=0
Vclk clk 0 PULSE(0 1 0 5n 5n 50n 10u)
Vblk blk 0 PULSE(0 1 200n 5n 5n 9.7u 10u)
Vrmp rmp 0 PULSE(0 {sa} 0 9.99u 10n 0 10u)
Bsum sr 0 V=v(isen)+v(rmp)
Rf sr sf 1k
Cf sf 0 100p
Bcmp cmp 0 V=v(blk)*(0.5+0.5*tanh(200*(v(sf)-v(vc))))
Aad [clk cmp] [s r] puente
.model puente adc_bridge(in_low=0.5 in_high=0.5)
Auno uno pullup
.model pullup d_pullup
Acero cero pulldown
.model pulldown d_pulldown
Alat s r uno cero cero q qn biestable
.model biestable d_srlatch(rise_delay=5n fall_delay=5n)
Ada [qn] [apag] dac
.model dac dac_bridge(out_low=0 out_high=1 t_rise=20n t_fall=20n)
Bg gd 0 V=v(in)*v(apag)
Rg gd g 10
.ends MODCP
```

Dos detalles que cuestan una tarde descubrir: el `adc_bridge` necesita el mismo umbral alto y bajo (con una banda entre medias, el comparador pasa por el estado «desconocido» y el MOSFET acaba en zona lineal, como un regulador lineal), y la corriente se mide con una fuente de 0 V y una `H` (fuente de tensión controlada por corriente), no con `i(L1)` en una fuente B, que a ngspice le da problemas de paso de tiempo.

Con 8 V a la entrada, vc fija (lazo de tensión abierto) y sin rampa, cuatro periodos seguidos dan picos distintos; con la rampa de 0,134 V (y vc subida en la mitad de la rampa para que el pico medio sea parecido), iguales:

```spice
Modo corriente en lazo abierto con 8 V: sin rampa y con rampa
.include potencia.lib
.include modulador.lib
.param rampa=0
Vin in 0 8
Cin in 0 22u
Vvc vc 0 {0.55+0.5*rampa}
Hsen isen 0 Vis 0.5
XM vc isen in g MODCP sa={rampa}
M1 sw g in in MIRF9540N
D1 0 sw DSS34
L1 sw x 100u ic=1
Vis x xs 0
RL xs out 50m
C1 out c 100u ic=5
Resr c 0 50m
Rload out 0 5
.control
foreach r 0 0.134
  alterparam rampa=$r
  reset
  tran 10n 6m 0 10n uic
  meas tran pa max i(Vis) from=5.96m to=5.97m
  meas tran pb max i(Vis) from=5.97m to=5.98m
  meas tran pc max i(Vis) from=5.98m to=5.99m
  meas tran pd max i(Vis) from=5.99m to=6m
  let const.dif$r = (max(vecmax(pa), vecmax(pc)) - min(vecmin(pb), vecmin(pd)))*1000
end
print const.dif0  $ => 74 ±10 %
print const.dif0.134  $ => 0 ±1
.endc
.end
```

Sin rampa, los picos de cuatro periodos seguidos se separan 74 mA (1,10; 1,05; 1,03; 1,10 A): el lazo de corriente no repite. Con la rampa, la diferencia es inferior a 1 mA.

## El lazo de tensión, con un tipo II

Con el lazo interno estable, el de tensión se diseña sobre la planta de polo simple, con la corrección de Ridley para el muestreo. Su doble polo en fsw/2 tiene un factor de calidad Qp = 1/(π·(mc·(1 − D) − 0,5)), donde mc = 1 + Se/Sn compara la pendiente de la rampa con la de subida de la corriente medida:

```python
import cmath
import math

C, ESR, RI, FSW = 100e-6, 0.05, 0.5, 100e3

def planta(f, r=5.0, d=0.43, sa=0.134, vin=12.0, vout=5.0):
    """De vc a la salida: carga y condensador, con el doble polo de muestreo."""
    s = 2j * math.pi * f
    zo = 1 / (1 / r + 1 / (ESR + 1 / (s * C)))
    sn = (vin - vout) / L * RI * 1e-6          # subida de la corriente medida, V/µs
    mc = 1 + (sa / 10) / sn                     # la rampa: sa voltios en 10 µs
    qp = 1 / (math.pi * (mc * (1 - d) - 0.5))
    wn = math.pi * FSW
    return zo / RI / (1 + s / (wn * qp) + (s / wn) ** 2), round(qp, 2)

print(planta(1e3, sa=0)[1], planta(1e3)[1], planta(1e3, d=0.67, vin=8.0)[1])  # => 4.55 1.1 2.55
```

Sin rampa y con D = 0,43, Qp = 4,55: un pico de 13 dB en fsw/2, que se come el margen de ganancia. Con la rampa, 1,1: inofensivo. Con 8 V y la rampa, 2,55: el peor caso, aún estable.

El compensador es un tipo II: R1 = 10 kΩ (la mitad de arriba del divisor), R2 = 33 kΩ y C1 = 10 nF (el cero, en 482 Hz, cerca del polo de la carga) y C2 = 100 pF (el polo, en 48 kHz, cerca de fsw/2). Con la misma bisección del capítulo 19:

```python
def tipo2(f, r1=10e3, r2=33e3, c1=10e-9, c2=100e-12):
    s = 2j * math.pi * f
    return 1 / (1 / (r2 + 1 / (s * c1)) + s * c2) / r1

def cruce(r):
    lazo = lambda f: tipo2(f) * planta(f, r)[0]
    lo, hi = 1e3, 40e3
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if abs(lazo(mid)) > 1 else (lo, mid)
    return round(lo), round(180 + math.degrees(cmath.phase(lazo(lo))), 1)

print(cruce(5.0), cruce(20.0))  # => (10929, 83.7) (11026, 82.4)
```

Cruce a 10,9 kHz, como el del capítulo 19, con 84° de margen y tres componentes menos. Y el margen apenas depende de la carga: el polo de la planta se mueve con R, pero la ganancia por encima de él (1/(2π·Ri·C·f)) no depende de R, y el cruce está ahí.

## En lazo cerrado

El mismo amplificador de error del capítulo 19, con la salida limitada a 1 V antes del modulador: Ipico máxima = 1 V / 0,5 V/A = 2 A. Arranque suave de 1 ms y el escalón de carga de 0,5 a 1 A a los 3 ms:

```spice
Modo corriente en lazo cerrado: arranque y escalon de carga
.include potencia.lib
.include modulador.lib
.subckt AE inp inn out
G1 0 n1 inp inn 1m
R1 n1 0 10meg
C1 n1 0 159p
Bo out 0 V=max(0.02, min(4.98, v(n1)))
.ends AE
Vin in 0 12
Cin in 0 22u
Vref ref 0 PWL(0 0 1m 2.5)
XA ref fb vc AE
Bcl vcl 0 V=min(v(vc), 1)
Hsen isen 0 Vis 0.5
XM vcl isen in g MODCP sa=0.134
M1 sw g in in MIRF9540N
D1 0 sw DSS34
L1 sw x 100u
Vis x xs 0
RL xs out 50m
C1 out c 100u
Resr c 0 50m
Rload out 0 10
Rload2 out k 10
Sk k 0 ctl 0 SWIDEAL
Vctl ctl 0 PULSE(0 5 3m 1u 1u 10m 20m)
R1 out fb 10k
Rb fb 0 10k
R2 fb n2 33k
C1c n2 vc 10n
C2 fb vc 100p
.control
tran 10n 5m 0 10n uic
meas tran pico max v(out) from=0 to=2.5m
meas tran v0 avg v(out) from=2.8m to=3m
meas tran vmin min v(out) from=3m to=4m
meas tran trec when v(out)=4.95 rise=1 from=3m
let caida = (v0 - vmin)*1000
let recupera = (trec - 3m)*1e6
print pico  $ => 5,27 V ±1 %
print v0  $ => 5,000 V ±0,005
print caida  $ => 76 ±5 %
print recupera  $ => 114 ±10 %
.endc
.end
```

La caída, 76 mV, casi la del modo tensión: la fija sobre todo el cruce, y los dos cruzan hacia 10 kHz. La recuperación hasta el 1 % es más lenta, 114 µs frente a 35: el cero del compensador está muy abajo (482 Hz) y la última parte del error la corrige el integrador despacio. Subir el cero hacia 1–2 kHz acelera la cola a cambio de algo de margen; es un ajuste fino, sin el riesgo del tipo III de colocar mal un cero respecto a un doble polo.

## La limitación de corriente, casi gratis

Como vc fija el pico de corriente, limitar vc limita la corriente, en el mismo periodo. Con la salida cortocircuitada a los 3 ms (una resistencia de 50 mΩ en lugar de los 10 Ω del escalón), el amplificador de error se va a su máximo, el limitador deja vc en 1 V y la corriente no pasa de 2 A:

```spice
Cortocircuito en la salida con el limite de 2 A
.include potencia.lib
.include modulador.lib
.subckt AE inp inn out
G1 0 n1 inp inn 1m
R1 n1 0 10meg
C1 n1 0 159p
Bo out 0 V=max(0.02, min(4.98, v(n1)))
.ends AE
Vin in 0 12
Cin in 0 22u
Vref ref 0 PWL(0 0 1m 2.5)
XA ref fb vc AE
Bcl vcl 0 V=min(v(vc), 1)
Hsen isen 0 Vis 0.5
XM vcl isen in g MODCP sa=0.134
M1 sw g in in MIRF9540N
D1 0 sw DSS34
L1 sw x 100u
Vis x xs 0
RL xs out 50m
C1 out c 100u
Resr c 0 50m
Rload out 0 10
Rcorto out k 0.05
Sk k 0 ctl 0 SWIDEAL
Vctl ctl 0 PULSE(0 5 3m 1u 1u 10m 20m)
R1 out fb 10k
Rb fb 0 10k
R2 fb n2 33k
C1c n2 vc 10n
C2 fb vc 100p
.control
tran 10n 6m 0 10n uic
meas tran imax max i(Vis) from=3m to=6m
meas tran imedia avg i(Vis) from=5.8m to=6m
meas tran vcorto avg v(out) from=5.8m to=6m
print imax  $ => 2,01 A ±2 %
print imedia  $ => 1,98 A ±2 %
print vcorto  $ => 0,118 V ±5 %
.endc
.end
```

2,01 A de pico y 1,98 A de media, con la salida a 0,12 V. En modo tensión no hay nada parecido: el lazo de tensión ve la salida en cero, lleva el ciclo de trabajo a su máximo y la corriente sube hasta que algo se rompe o salta una protección aparte (el capítulo 22 la añade con el comparador del ATmega).

Pero el límite de pico no es perfecto en un cortocircuito duro. Con la salida a cero, la corriente apenas baja durante el apagado (m2 = (0 + VF)/L, casi nada), y el MOSFET no puede encenderse menos que el enmascaramiento: 200 ns a 0,12 A/µs suben 24 mA por periodo que el apagado no siempre devuelve. Con un enmascaramiento más largo, una bobina más pequeña o una entrada más alta, la corriente se escapa por encima del límite. Por eso muchos controladores añaden una **protección de segundo nivel**: bajar la frecuencia de conmutación cuando la salida cae (*frequency foldback*), o apagarse y reintentar al cabo de un tiempo (*hiccup*).

## Lo que cuesta

El modo corriente no es gratis:

- **Hay que medir la corriente**, con su *shunt* y sus pérdidas (50 mΩ a 1 A son 50 mW), o con la Rds(on) y su deriva.
- **Ruido.** El comparador decide con milivoltios en el instante más ruidoso del circuito, justo después de encender. El enmascaramiento y el filtro RC son obligatorios, y el *layout* del sensor importa (capítulo 26).
- **Tiempo mínimo de conducción.** Con ciclos de trabajo muy pequeños (48 V a 1 V), el enmascaramiento ya es más largo que el pulso que hace falta.
- **La rampa** depende de L y de Vout: un regulador integrado con rampa interna fija solo es estable con el rango de bobinas que dice su hoja.

A cambio, un compensador sencillo, rechazo natural de las variaciones de entrada, protección ciclo a ciclo y, como cada fase controla su corriente, la posibilidad de poner varias fases en paralelo que se reparten la carga (los reguladores de los procesadores de un PC tienen media docena).

## En la mesa

No hace falta montar un controlador de modo corriente para ver lo que lo hace funcionar: las pendientes de la corriente de la bobina. Con el buck del capítulo 14 movido por el ATmega a ciclo de trabajo fijo (Timer1 a 100 kHz, OCR1A = 68: d = 0,43), pon una resistencia de 0,1 Ω y 1 W entre el ánodo del Schottky y la masa: por ella pasa la corriente de la bobina mientras conduce el diodo, y en ella se ve, respecto a masa, como una tensión negativa (0,1 V por amperio). Con la masa de la sonda en la masa del circuito, en x1 y acoplamiento en continua, verás un tramo plano en cero (el MOSFET conduce) y una rampa descendente.

Calcula m2 = ΔV/(0,1 Ω · Δt) sobre la rampa: espera unos 54 mA/µs, es decir, 5,4 mV/µs en la pantalla (unos 31 mV en los 5,7 µs de apagado). Con m2 medida, la rampa de compensación mínima para Ri = 0,5 V/A sale de ma = m2/2. Después baja la entrada a 8 V subiendo el ciclo de trabajo hasta tener 5 V a la salida (OCR1A hacia 104): m2 no cambia, porque depende de la salida, pero el tramo de bajada se acorta. La pendiente de subida, (Vin − Vout)/L, la puedes deducir de que el triángulo es periódico: ΔI es la misma en las dos rampas.

Ojo con la resistencia del Schottky: la caída de 0,1 V a 1 A se suma a la del diodo y baja un poco la salida. Y **el MOSFET y el diodo se calientan** a 1 A: no los toques.

## Avería

En la mesa anterior, al subir la carga a 1,5 A (con 3,3 Ω), la rampa del Schottky deja de ser recta: empieza con una pendiente mucho más fuerte en la parte alta y se suaviza hacia el final, y el MOSFET se calienta más de lo esperado. Con 1 A era una recta limpia.

<details class="ej" markdown="1">
<summary>¿Qué le pasa a la bobina y qué haría un controlador de modo corriente?</summary>

La pendiente de bajada es (Vout + VF)/L: con Vout fija, solo cambia si cambia L. Una pendiente más fuerte en la parte alta de la corriente es una inductancia más pequeña con corriente alta: la bobina **se está saturando** (capítulo 4). Con 1,5 A de media y unos 0,3 A de rizado, el pico llega a 1,65 A, y si la corriente de saturación de tu bobina es de 1,5 A (o menos, en caliente), por encima la L se desploma. El pico real es aún mayor que el calculado, porque en la subida pasa lo mismo, y el MOSFET disipa más.

Un controlador de modo corriente de pico vería la corriente subir de golpe y apagaría el MOSFET al llegar al límite: la saturación no lo descontrola, siempre que el comparador sea más rápido que la subida. En modo tensión, con ciclo de trabajo fijo, la corriente se dispara sin que nada la frene. Arreglo: una bobina con corriente de saturación por encima del pico máximo (incluido el arranque y el límite de corriente) con margen, como pide el capítulo 14.
</details>

## Resumen

- En **modo corriente de pico**, un reloj enciende el MOSFET y un comparador lo apaga cuando la corriente medida (Ri·i_L) alcanza vc. El lazo de tensión solo fija el pico.
- Para el lazo de tensión, la bobina se convierte en una fuente de corriente: la planta tiene un **polo simple** (carga y condensador) y basta un **tipo II**. En el buck de referencia, R2 = 33 kΩ, C1 = 10 nF y C2 = 100 pF cruzan a 10,9 kHz con 84° de margen.
- Una perturbación del valle de corriente se multiplica por −m2/m1 cada periodo: con **D > 0,5**, crece y aparece la **oscilación subarmónica** a fsw/2. A D < 0,5 es estable, pero con un pico de Ridley en fsw/2.
- La **compensación de pendiente** suma una rampa de pendiente ma ≥ m2/2: el factor pasa a −(m2 − ma)/(m1 + ma). Con Ri = 0,5 V/A, 0,134 V por periodo.
- La corriente se mide con un *shunt* y un amplificador, con la Rds(on) o con un transformador, siempre con **enmascaramiento** del pico inicial y un tiempo mínimo de conducción como precio.
- Limitar vc limita la corriente **ciclo a ciclo**: en cortocircuito, 2 A en lugar de lo que dé la bobina. Para cortocircuitos duros, *foldback* o *hiccup*.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un regulador de modo corriente con rampa interna fija pide en su hoja «L entre 22 y 47 µH» para 3,3 V de salida. ¿Qué pasa si pones 10 µH? ¿Y 220 µH?</summary>

La rampa interna está calculada para que ma ≥ m2/2 con la bobina más pequeña del rango: m2 = (Vout + VF)/L es mayor cuanto menor es L. Con 10 µH, m2 es más del doble que con 22 µH y la rampa se queda corta: con ciclos de trabajo altos aparece el subarmónico, y aun con ciclos bajos el pico de Ridley en fsw/2 se come el margen. Con 220 µH, m2 es pequeña y la rampa resulta enorme en proporción: el lazo de corriente se comporta casi como modo tensión (mc grande), reaparece la dinámica del doble polo LC y el compensador interno, pensado para un polo simple, puede quedarse sin margen; además, la limitación de corriente depende de la rampa y se vuelve imprecisa. El rango de la hoja no es una sugerencia.
</details>

<details class="ej" markdown="1">
<summary>2. Con la función `perturbacion`, busca qué rampa hace falta para que una perturbación a 8 V se reduzca a menos del 1 % en dos periodos.</summary>

Reducirse al 1 % en dos periodos pide |factor|² ≤ 0,01, es decir, |factor| ≤ 0,1: (m2 − ma)/(m1 + ma) ≤ 0,1, con m1 = 0,03 y m2 = 0,0537 A/µs, da ma ≥ (m2 − 0,1·m1)/1,1 ≈ 0,046 A/µs, el 86 % de m2. Puedes comprobarlo con `perturbacion(8, ma=0.046)`: factor −0,101. Con ma = m2 sería exactamente cero (*deadbeat*). Cuanto más rampa, más rápido se apaga el error del lazo de corriente, pero más se parece la planta a la del modo tensión.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te dice que, como el modo corriente limita la corriente, puedes quitar el fusible de entrada de tu fuente. ¿Qué le contestas?</summary>

Que el límite de corriente del controlador protege contra un cortocircuito en la salida con el controlador funcionando, no contra un fallo del propio convertidor: si el MOSFET se pone en cortocircuito (su modo de fallo típico, capítulo 3), la entrada queda conectada a la bobina y la salida sin nada que lo limite, y el controlador no puede apagar un MOSFET que ya no conmuta. Tampoco cubre un condensador de entrada en cortocircuito ni un fallo del sensor de corriente. El fusible (o un fusible rearmable, capítulo 10) está para los fallos de lo que debería proteger. Además, en un cortocircuito duro el límite de pico puede escaparse (tiempo mínimo de conducción), como se ha visto.
</details>
