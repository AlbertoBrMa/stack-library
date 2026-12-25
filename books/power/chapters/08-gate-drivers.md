# Drivers de puerta

El capítulo 7 dejó una conclusión incómoda: un MOSFET conmuta tan deprisa como se cargue su puerta, y para cargar decenas de nanoculombios en decenas de nanosegundos hacen falta amperios de pico. Un pin de microcontrolador da unos pocos miliamperios con garantías y 40 mA como máximo absoluto. Además, el pin da 5 V referidos a masa, y hay transistores (los de lado alto) cuya fuente no está en masa: están en la alimentación o, peor, en un nodo que salta de 0 a 12 V cien mil veces por segundo. El circuito que traduce la orden lógica del pin a la tensión y la corriente que necesita la puerta es el **driver de puerta**.

En este capítulo diseñarás el driver de lado alto que mueve el MIRF9540N del buck de referencia desde un pin de 5 V del ATmega, con tres transistores pequeños, y lo simularás con el buck completo: es el que usarán las partes III y IV y el proyecto del capítulo 11. Después verás por qué los convertidores serios usan dos MOSFET de canal N y cómo se consigue una tensión de puerta por encima de la alimentación con un condensador y un diodo (el **bootstrap**), y qué pasa si los dos transistores de un medio puente conducen a la vez.

## Lo que pide una puerta

Tres cosas, que se pueden calcular antes de dibujar nada:

1. **La tensión.** Suficiente para la R_DS(on) garantizada (5 V para el IRLZ44N, 10 V para el IRF9540N, según sus hojas de datos de Infineon) y nunca más de la máxima V_GS: ±16 V el IRLZ44N y ±20 V el IRF9540N.
2. **La corriente de pico.** La que haga durar la meseta de Miller lo que quieras: I = Q_gd/t (capítulo 7). Para mover 5 nC en 20 ns, 0,25 A.
3. **La potencia media.** Q_g · V_drv · f: la gasta el driver en cargar y descargar la puerta, aunque el MOSFET no se entere.

El pin del ATmega328P garantiza al menos 4,2 V con 20 mA a 5 V (hoja de Microchip DS40002061B, tabla 30-1, como viste en el capítulo 6 de *Electrónica digital*), lo que equivale a unos 40 Ω de resistencia de salida en el peor caso, y no debe pasar de 40 mA (máximo absoluto). Con esos 40 Ω, el ejercicio 2 del capítulo 7 calculó un apagado de 110 ns para el MIRLZ44N: suficiente para el PWM de un motor a 20 kHz, insuficiente para el buck de 100 kHz, y con un pico de corriente que se sale del máximo absoluto. Además, el pin solo da 5 V: el lado alto, ni pensarlo.

## El driver de lado bajo: un seguidor complementario

Cuando la fuente del MOSFET está en masa (lado bajo), basta con amplificar la corriente del pin. La forma clásica con piezas discretas es un **seguidor complementario** (*totem pole*): un NPN arriba y un PNP abajo, con las bases juntas y los emisores juntos en la puerta, alimentados desde una tensión V_drv. Es la etapa push-pull en clase B del capítulo 13 de *Electrónica analógica*, sin polarizar: aquí la distorsión de cruce no importa, porque la entrada salta de un extremo a otro.

- Con la entrada a V_drv, el NPN conduce y carga la puerta con una corriente de hasta β veces la de su base.
- Con la entrada a 0 V, el PNP conduce y la descarga.
- La salida queda una V_BE por debajo (o por encima) de la entrada: de unos 0,7 V a V_drv − 0,7 V.

Si el pin da 5 V y el MOSFET necesita 10 V, falta además **trasladar el nivel**. Ambas cosas juntas son exactamente lo que hace el driver de lado alto que viene ahora, solo que referido a la alimentación en lugar de a masa.

## El driver de lado alto del buck de referencia

El buck de referencia (capítulo 1) tiene un MOSFET de **canal P** arriba, el MIRF9540N, con la fuente en V_in = 12 V. Un canal P conduce cuando su puerta está **por debajo** de su fuente: para encenderlo hay que llevar la puerta hacia 0 V (V_GS ≈ −12 V, dentro de los ±20 V de la hoja) y para apagarlo, subirla hasta V_in (V_GS ≈ 0). Lo bueno del canal P es que basta con tensiones que ya existen en el circuito: 0 V y 12 V. Lo malo, que para la misma superficie de silicio conduce peor que uno N (93 mΩ frente a 15 mΩ en los modelos del libro): por eso solo se usa en convertidores pequeños.

El driver, con tres transistores del modelo común:

![Esquema eléctrico del driver de lado alto del capítulo 8. A la izquierda, el pin OC1A del ATmega (de 0 a 5 V) llega a la base de Q1, un 2N3904 con el emisor a masa, a través de R1 de 1 kΩ en paralelo con el condensador de aceleración Csp de 220 pF; de la base a masa hay una R1b de 10 kΩ. El colector de Q1 es el nudo n, que R2 de 1 kΩ sube a Vin de 12 V. El nudo n va a las bases unidas de Q2, un 2N3904 con el colector en Vin, y Q3, un 2N3906 con el colector a masa; sus emisores están unidos en el nudo g. De g, una resistencia Rgate de 4,7 Ω llega a la puerta del MOSFET de canal P M1, un MIRF9540N con la fuente en Vin y el drenador en el nodo sw del buck.](figures/08-high-side-driver.svg "El driver de lado alto: Q1 traslada el nivel y el seguidor Q2-Q3 da la corriente de la puerta")

Funciona así:

- **Pin a 1 (5 V).** Q1 se satura y tira del nudo n hasta unos 0,1 V. Q3 (el PNP) conduce y descarga la puerta del MIRF9540N hacia masa: el MOSFET se **enciende**. Es un driver **no inversor**: un 1 en el pin conecta la carga, igual que si el MOSFET fuera de lado bajo. Eso permite usar el PWM del Timer1 tal cual.
- **Pin a 0.** Q1 se corta; R2 sube el nudo n hacia 12 V, Q2 (el NPN) conduce y carga la puerta hasta unos 11,6 V (una V_BE por debajo de V_in): el MOSFET se **apaga**.

Los valores salen de unas cuentas cortas:

```python
v_in, v_pin, v_be = 12.0, 5.0, 0.7
r1, r1b, r2 = 1e3, 10e3, 1e3

i_base_q1 = (v_pin - v_be) / r1 - v_be / r1b
i_col_q1 = v_in / r2                  # Q1 saturado: casi toda Vin cae en R2
print(f"{i_base_q1 * 1000:.2f} mA")  # => 4.23 mA
print(f"β forzada = {i_col_q1 / i_base_q1:.1f}")  # => β forzada = 2.8

d = 0.43
p_r2 = v_in**2 / r2 * d               # R2 solo disipa con Q1 conduciendo
print(f"{p_r2 * 1000:.0f} mW")  # => 62 mW
i_pico_puerta = 250 * (v_in - 3.1 - v_be) / r2   # β de Q2 por su corriente de base
print(f"{i_pico_puerta:.1f} A")  # => 2.1 A
```

- **R1 = 1 kΩ** da 4,2 mA de base: el pin va holgado (lejos de los 20 mA de la condición de prueba) y Q1 queda muy saturado (β forzada de 2,8 frente a la β de 100 a 300 del 2N3904), así que tira del nudo n con decisión.
- **R1b = 10 kΩ** mantiene Q1 cortado mientras el ATmega arranca, con el pin aún en alta impedancia: sin ella, el MOSFET podría encenderse solo al conectar la fuente.
- **R2 = 1 kΩ** es un compromiso: más pequeña, el nudo n sube más deprisa y Q2 recibe más base, pero R2 disipa más (12 mA con Q1 conduciendo: 62 mW con D = 0,43; una de ¼ W va sobrada) y el ATmega tendría que dar más corriente para saturar Q1.
- **Rgate = 4,7 Ω** amortigua la oscilación entre la inductancia de las conexiones y la capacidad de la puerta, sin frenar mucho la conmutación.
- La corriente de pico que puede dar Q2 es β veces su corriente de base, unos 2 A en las cuentas (en la práctica, menos: la β cae con la corriente, que es justo lo que modela `IKF=80m`). Q3, en el encendido, absorbe lo que haga falta: su base la gobierna Q1 directamente.

### El condensador de aceleración

Falta **C_sp = 220 pF** en paralelo con R1, y la simulación explica por qué. Primero, el driver sin él, moviendo el buck de referencia con el pin en PWM de 100 kHz y un ciclo de trabajo del 43 %:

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
Buck de referencia con el driver de lado alto, sin condensador de aceleracion
.include potencia.lib
Vin vin 0 12
Vpin pin 0 pulse(0 5 0 10n 10n 4.3u 10u)
R1 pin b1 1k
R1b b1 0 10k
Q1 n b1 0 Q2N3904
R2 vin n 1k
Q2 vin n g Q2N3904
Q3 0 n g Q2N3906
Rgate g gp 4.7
M1 sw gp vin MIRF9540N
D1 0 sw DSS34
L1 sw x 100u
RL1 x sal 50m
Cout sal c1 100u
Resr c1 0 50m
Rcarga sal 0 5
Cin vin 0 22u
.control
tran 10n 3m 2.9m 10n
meas tran vsal avg v(sal) from=2.9m to=3m
meas tran tpin when v(pin)=2.5 fall=1 from=2.95m
meas tran tsw when v(sw)=6 fall=1 from=2.95m
let retardo_apagado = tsw - tpin
print vsal  $ => 5,42 V
print retardo_apagado  $ => 462 ns ±3 %
.endc
.end
```

El buck da **5,42 V** en lugar de los 4,95 V que da con una fuente de pulsos ideal (capítulo 1). La razón es el retardo de apagado: el MOSFET sigue conduciendo casi medio microsegundo después de que el pin baje, y el ciclo de trabajo efectivo pasa del 43 % al 47,6 %. El culpable es **Q1 saturado**: un bipolar en saturación tiene la base inundada de portadores (la carga almacenada, que en el modelo representa `TR=200n`), y no deja de conducir hasta que esa carga sale. Con 1 kΩ, sale despacio.

El condensador de aceleración lo arregla: en cada flanco del pin, C_sp mete o saca de golpe una carga de 220 pF · 4,3 V ≈ 0,95 nC en la base, que se lleva la carga almacenada sin esperar a R1. Con él, el mismo buck:

```spice
Buck de referencia con el driver de lado alto completo
.include potencia.lib
Vin vin 0 12
Vpin pin 0 pulse(0 5 0 10n 10n 4.3u 10u)
R1 pin b1 1k
Csp pin b1 220p
R1b b1 0 10k
Q1 n b1 0 Q2N3904
R2 vin n 1k
Q2 vin n g Q2N3904
Q3 0 n g Q2N3906
Rgate g gp 4.7
M1 sw gp vin MIRF9540N
D1 0 sw DSS34
L1 sw x 100u
RL1 x sal 50m
Cout sal c1 100u
Resr c1 0 50m
Rcarga sal 0 5
Cin vin 0 22u
.control
tran 10n 3m 2.9m 10n
meas tran vsal avg v(sal) from=2.9m to=3m
meas tran vg_on min v(gp) from=2.9m to=3m
meas tran vg_off max v(gp) from=2.9m to=3m
meas tran tpin_on when v(pin)=2.5 rise=1 from=2.95m
meas tran tsw_on when v(sw)=6 rise=1 from=2.95m
meas tran tpin_off when v(pin)=2.5 fall=1 from=2.95m
meas tran tsw_off when v(sw)=6 fall=1 from=2.95m
let retardo_encendido = tsw_on - tpin_on
let retardo_apagado = tsw_off - tpin_off
let vgs_on = vg_on - 12
print vsal  $ => 5,06 V
print vgs_on  $ => -11,89 V
print vg_off  $ => 11,64 V
print retardo_encendido  $ => 6 ns ±30 %
print retardo_apagado  $ => 155 ns ±3 %
.endc
.end
```

Con C_sp, el retardo de apagado baja a 155 ns y el de encendido a unos 6 ns. La puerta va de 11,6 V (apagado, V_GS = −0,4 V) a 0,1 V (encendido, V_GS = −11,9 V). El buck da 5,06 V: un 2 % más que con la fuente ideal, porque los 155 ns de retardo alargan cada pulso un 1,5 % del periodo. En las partes III y IV, las simulaciones sustituyen este driver por una fuente de pulsos ideal, como dice el capítulo 1; el lazo de control de la parte IV corrige ese 2 % sin enterarse.

Dos límites que hay que conocer:

- **V_in hasta unos 18 V.** La puerta encendida queda a 0,1 V, así que V_GS ≈ −V_in. Por encima de 20 V se pasaría del máximo del IRF9540N; con más tensión, hay que poner un Zener de unos 12 V entre fuente y puerta (y una resistencia que limite su corriente) o cambiar de driver.
- **Frecuencias de unos cientos de kilohercios como mucho.** El retardo de apagado de Q1, aun con C_sp, y la potencia de R2 lo limitan. Para más, un driver integrado.

## Lado alto con canal N: el bootstrap

Un MOSFET de canal N es mejor que uno P en todo menos en una cosa: para encenderlo en el lado alto, su puerta tiene que estar unos 10 V por **encima de su fuente**, y su fuente, con el transistor conduciendo, está a V_in. Hace falta una tensión de V_in + 10 V que no existe en el circuito. Hay varias formas de fabricarla (una bomba de carga, capítulo 16; un transformador de puerta; una fuente aislada), pero la más común en convertidores y puentes es el **bootstrap**: un condensador que viaja con el nodo de conmutación.

![Esquema eléctrico de un medio puente síncrono con bootstrap. Dos MOSFET de canal N MIRLZ44N en serie entre Vin de 12 V y masa: M1 arriba, con el drenador en Vin, y M2 abajo, con la fuente a masa; el punto medio es el nodo sw, del que sale la bobina L de 100 µH hacia la salida, con su condensador Cout de 100 µF y la carga de 5 Ω. El driver integrado tiene las patillas VCC (a 12 V), IN y COM (masa). La patilla LO mueve la puerta de M2 a través de una resistencia de 10 Ω. La patilla HO mueve la puerta de M1 a través de otra de 10 Ω, y la patilla VS va al nodo sw. Entre VB y VS está el condensador de bootstrap Cboot de 100 nF, y el diodo Dboot (1N4148) va de VCC a VB, con el cátodo en VB.](figures/08-bootstrap-half-bridge.svg "El medio puente síncrono: Cboot se carga por Dboot cuando M2 conduce y alimenta al driver de M1 cuando sw sube")

Funciona en dos tiempos:

1. **Con el MOSFET de abajo conduciendo**, el nodo sw está en masa. El condensador de bootstrap, conectado entre sw y la alimentación flotante del driver alto (VB), se carga a través del diodo hasta V_CC menos la caída del diodo: unos 11,5 V.
2. **Para encender el de arriba**, el driver conecta su puerta a VB. Al conducir, sw sube a 12 V y arrastra consigo el condensador, que no tiene por dónde descargarse: VB pasa a 12 + 11,5 = 23,5 V respecto de masa, y la puerta queda 11,5 V por encima de la fuente. El diodo, ahora en inversa, impide que esa tensión vuelva a la alimentación.

Las consecuencias de diseño:

- **El condensador tiene que dar toda la carga de la puerta** sin caer demasiado: con Q_g ≈ 32 nC a 10 V (la simulación del capítulo 7) y 100 nF, cae unos 0,3 V por ciclo. La regla habitual es que C_boot valga al menos diez veces la capacidad equivalente de la puerta.
- **El ciclo de trabajo no puede llegar al 100 %.** El condensador solo se recarga cuando conduce el de abajo, y mientras tanto lo vacían las fugas y el consumo del propio driver flotante. El IR2104, por ejemplo, da una corriente de reposo de la parte alta (I_QBS) de 30 µA típicos y 55 µA máximos (hoja de datos de International Rectifier, PD60046-S), y cualquier resistencia entre puerta y fuente se suma a ella.
- **El diodo tiene que ser rápido** y aguantar V_in (aquí basta un 1N4148; con cientos de voltios, uno ultrarrápido de alta tensión) y el nodo sw no debe bajar demasiado de masa, porque cargaría el condensador de más.

```python
c_boot = 100e-9
q_g = 32e-9               # MIRLZ44N hasta 10 V, simulado en el capítulo 7
v_boot = 12 - 0.6         # cargado por el 1N4148
print(f"{q_g / c_boot:.2f} V por ciclo")  # => 0.32 V por ciclo

i_qbs_max = 55e-6         # IR2104, máximo
v_min = 10.0              # por debajo, la R_DS(on) deja de estar garantizada
t_max = (v_boot - v_min) * c_boot / i_qbs_max
print(f"{t_max * 1000:.1f} ms")  # => 2.5 ms
i_rgs = v_boot / 10e3     # con una resistencia de 10 kΩ entre puerta y fuente
print(f"{(v_boot - v_min) * c_boot / (i_qbs_max + i_rgs) * 1e6:.0f} µs")  # => 117 µs
```

Con el driver solo, el MOSFET de arriba aguanta encendido unos 2,5 ms; si alguien añade la típica resistencia de 10 kΩ entre puerta y fuente, apenas 0,12 ms. Por eso un puente H con bootstrap no puede dejar un lado alto encendido indefinidamente (por ejemplo, para un motor a plena tensión): o el firmware limita el ciclo de trabajo a algo menos del 100 %, o el driver lleva su propia bomba de carga.

## Tiempos muertos y shoot-through

En un **medio puente síncrono** el diodo de abajo del buck se cambia por otro MOSFET, que conduce cuando el de arriba no: la caída pasa de los 0,37 V del Schottky a I·R_DS(on), unos 20 mV con 1 A. Pero aparece un peligro nuevo. Si los dos MOSFET conducen a la vez, aunque sea unos nanosegundos, cortocircuitan la alimentación a través de dos resistencias de miliohmios: es el **shoot-through** (disparo cruzado). Y como el capítulo 7 mostró que el apagado es más lento que el encendido, si las dos órdenes cambian a la vez, el que se enciende llega antes de que el otro haya terminado de apagarse.

La solución es un **tiempo muerto**: entre que se ordena apagar uno y se ordena encender el otro, se espera un poco. Durante ese tiempo no conduce ningún canal y la corriente de la bobina sigue por el diodo de cuerpo del MOSFET de abajo. Los drivers de medio puente lo fijan por dentro (el IR2104 introduce 520 ns típicos, entre 400 y 650, según su hoja) y los microcontroladores con temporizadores para motores lo programan.

La simulación usa un driver flotante ideal: dos interruptores `SWIDEAL` alimentados por el condensador de bootstrap, que conectan la puerta de M1 a VB o a sw. Las dos órdenes, H y L, son pulsos con el tiempo muerto `tm` en cada transición:

```spice
Medio puente sincrono con bootstrap y 520 ns de tiempo muerto
.include potencia.lib
.param tm=520n
Vin vin 0 12
Vam vin vind 0
Vh h 0 pulse(0 5 0 5n 5n 4.3u 10u)
Vl l 0 pulse(0 12 {4.3u+tm} 5n 5n {5.7u-2*tm} 10u)
Dbt vin vb D1N4148
Cbt vb sw 100n
S1 vb gh1 h 0 SWIDEAL
S2 gh1 sw hn 0 SWIDEAL
Bn hn 0 V=5-v(h)
Rgh gh1 gh 10
Lpar vind dh 20n
M1 dh gh sw MIRLZ44N
Rgl l gl 10
M2 sw gl 0 MIRLZ44N
L1 sw x 100u
RL1 x sal 50m
Cout sal 0 100u
Rcarga sal 0 5
.control
tran 5n 2m 1.9m 5n
let vboot = v(vb) - v(sw)
meas tran vsal avg v(sal) from=1.9m to=2m
meas tran vboot_min min vboot from=1.9m to=2m
meas tran vboot_max max vboot from=1.9m to=2m
meas tran iin avg i(vam) from=1.9m to=2m
let rendimiento = 100 * vsal^2 / 5 / (12 * iin)
print vsal  $ => 5,00 V
print vboot_min  $ => 11,65 V
print vboot_max  $ => 12,02 V
print iin  $ => 0,473 A
print rendimiento  $ => 88,2 ±1 %
.endc
.end
```

El condensador de bootstrap oscila entre 11,65 y 12,02 V: cae unos 0,37 V al encender M1, lo que se esperaba de la carga de puerta. Que llegue a 12,02 V, por encima de los 12 V de la alimentación, tiene una explicación: durante el tiempo muerto, la corriente de la bobina pasa por el diodo de cuerpo de M2, sw baja a unos −0,8 V, y el condensador se carga respecto de ese nodo. Es el tercer punto de la lista del bootstrap, en directo.

Ahora sin tiempo muerto (`tm=0`), con todo lo demás igual:

```spice
Medio puente sincrono sin tiempo muerto
.include potencia.lib
.param tm=0
Vin vin 0 12
Vam vin vind 0
Vh h 0 pulse(0 5 0 5n 5n 4.3u 10u)
Vl l 0 pulse(0 12 {4.3u+tm} 5n 5n {5.7u-2*tm} 10u)
Dbt vin vb D1N4148
Cbt vb sw 100n
S1 vb gh1 h 0 SWIDEAL
S2 gh1 sw hn 0 SWIDEAL
Bn hn 0 V=5-v(h)
Rgh gh1 gh 10
Lpar vind dh 20n
M1 dh gh sw MIRLZ44N
Rgl l gl 10
M2 sw gl 0 MIRLZ44N
L1 sw x 100u
RL1 x sal 50m
Cout sal 0 100u
Rcarga sal 0 5
.control
tran 5n 2m 1.9m 5n
meas tran vsal avg v(sal) from=1.9m to=2m
meas tran iin avg i(vam) from=1.9m to=2m
meas tran ipico max i(vam) from=1.9m to=2m
let rendimiento = 100 * vsal^2 / 5 / (12 * iin)
print vsal  $ => 4,77 V
print iin  $ => 0,919 A
print ipico  $ => 35,9 A ±5 %
print rendimiento  $ => 41,2 ±1 %
.endc
.end
```

El consumo se duplica y el rendimiento baja del 88 % al 41 %: más de 6 W que se pierden en los dos transistores en forma de picos de corriente de **36 A** en cada flanco, limitados solo por las resistencias de los canales y los 20 nH de las conexiones. En la mesa, eso es un MOSFET que se calienta en segundos sin carga apenas, o que se rompe en el primer arranque.

¿Por qué no basta con 50 o 100 ns? Porque el modelo tarda unos 240 ns en descargar la puerta de M2 desde 12 V a través de 10 Ω hasta bajo el umbral: con un tiempo muerto menor, sigue habiendo solape. El tiempo muerto se elige con el apagado real del MOSFET (el de su hoja o el medido), con margen. Pero tampoco se puede alargar sin coste: durante el tiempo muerto conduce el diodo de cuerpo, que cae 0,8 V en lugar de 20 mV y, al bloquearse, necesita sacar su carga almacenada (la recuperación inversa del capítulo 3). En la simulación con 520 ns, el pico de corriente por M1 al encender todavía llega a unos 10 A por esa recuperación. Por eso los convertidores síncronos de buen rendimiento ajustan el tiempo muerto al mínimo seguro, o ponen un Schottky en paralelo con el MOSFET de abajo.

## Drivers integrados

Todo lo anterior existe en un chip de ocho patillas. El **IR2104** es un ejemplo clásico de driver de medio puente con bootstrap: según su hoja de datos (International Rectifier, PD60046-S), se alimenta con V_CC de 10 a 20 V, su parte alta flota hasta 600 V, da al menos 130 mA y absorbe al menos 270 mA de pico (210 y 360 mA típicos), mete 520 ns de tiempo muerto típico y tiene un bloqueo por subtensión que apaga las salidas si V_CC baja de unos 8,2 V (típico). Una sola entrada IN decide qué MOSFET conduce, y una entrada de habilitación apaga los dos: el shoot-through es imposible por diseño, haga lo que haga el firmware.

Lo que aporta un driver integrado frente al discreto: corrientes de amperios en los modelos modernos, retardos ajustados y simétricos, protección por subtensión (un MOSFET con 6 V en la puerta conduce mal y se calienta), traslado de nivel hasta cientos de voltios y, en muchos, protección contra el disparo cruzado. Lo que no hace es pensar por ti: el condensador de bootstrap, su diodo, las resistencias de puerta y el layout siguen siendo tuyos. El driver discreto de este capítulo tiene la ventaja de que se ve por dentro, se monta con tres transistores de cajón y basta para el buck de 100 kHz y el puente H del capítulo 11.

## En la mesa

Monta el driver de lado alto con un IRF9540N y una carga resistiva de 24 Ω y 10 W entre su drenador y masa, con la fuente de laboratorio a 12 V (límite de corriente en 1 A). La señal de entrada, del generador: una cuadrada de 100 kHz de **0 a 5 V** con el 43 % de ciclo de trabajo (o del ATmega con el Timer1 del buck de referencia, si ya lo tienes programado: OC1A, PB1). Usa los componentes del esquema: 2N3904 y 2N3906, R1 de 1 kΩ con C_sp de 220 pF (cerámico), R1b de 10 kΩ, R2 de 1 kΩ y R_gate de 4,7 Ω, todas de ¼ W.

!!! nota "Seguridad"
    La carga disipa 6 W con el MOSFET siempre encendido: quema. Con el 43 % de ciclo de trabajo, unos 2,6 W. Si al conectar la fuente la carga se calienta sin señal en la entrada, desconecta: el driver está encendiendo el MOSFET por su cuenta (revisa R1b y la orientación de Q1).

Simulado, con la resistencia de 50 Ω del generador:

```spice
En la mesa: driver de lado alto con IRF9540N y 24 ohmios
.include potencia.lib
Vin vin 0 12
Vgen gen 0 pulse(0 5 1u 10n 10n 4.3u 10u)
Rgen gen pin 50
R1 pin b1 1k
Csp pin b1 220p
R1b b1 0 10k
Q1 n b1 0 Q2N3904
R2 vin n 1k
Q2 vin n g Q2N3904
Q3 0 n g Q2N3906
Rgate g gp 4.7
M1 d gp vin MIRF9540N
Rl d 0 24
.control
tran 2n 40u
meas tran tpin_off when v(pin)=2.5 fall=1 from=30u
meas tran td_off when v(d)=6 fall=1 from=30u
meas tran vg_on min v(gp) from=30u to=40u
meas tran vg_off max v(gp) from=30u to=40u
meas tran vd_on avg v(d) from=33u to=34u
meas tran t3 when v(d)=10.8 fall=1 from=30u
meas tran t4 when v(d)=1.2 fall=1 from=30u
let retardo_apagado = td_off - tpin_off
let t_bajada = t4 - t3
print vg_on  $ => 0,13 V ±0,02
print vg_off  $ => 11,57 V
print vd_on  $ => 11,955 V
print retardo_apagado  $ => 156 ns ±3 %
print t_bajada  $ => 41,7 ns ±3 %
.endc
.end
```

Qué medir, con el osciloscopio (masa de las sondas en la masa común):

| Punto | Esperado (simulado) | Margen razonable |
|---|---|---|
| Nudo n, pin a 1 / a 0 | 0,1 V / casi 12 V | según la saturación de Q1 |
| Puerta del IRF9540N, encendido | 0,13 V | hasta 0,3 V |
| Puerta, apagado | 11,6 V | de 11,2 a 11,8 V (la V_BE de Q2) |
| Drenador, encendido | 11,96 V (0,5 A · 90 mΩ) | de 11,93 a 11,97 V (la hoja garantiza 117 mΩ máximos a −10 V) |
| Retardo del flanco de bajada del pin al del drenador | 156 ns | de 0,1 a 0,3 µs |
| Bajada del drenador (del 90 al 10 %) | 42 ns | de 30 a 100 ns: la sonda y los cables pesan |

Mide también la corriente media de la fuente con el multímetro: la carga se lleva 0,43 · 12²/24 ≈ 2,6 W (0,22 A), y R2 y Q1 unos 5 mA de media más. Si quitas C_sp, el retardo de apagado debería subir a casi medio microsegundo.

## Avería

Montas el driver en la placa del buck de referencia y la salida da **5,7 V** con un 43 % de ciclo de trabajo, cuando con el driver bien montado da 5,06 V. En el osciloscopio, el nodo sw sube en cuanto sube el pin, pero cuando el pin baja, sw sigue a 12 V durante **0,7 µs**; el nudo n sube en una rampa lenta, y la puerta del MIRF9540N detrás de él. C_sp está puesto y Q1 es un 2N3904 nuevo. R2 es una resistencia del 1 % de cinco bandas: marrón, negro, negro, rojo, marrón.

<details class="ej" markdown="1">
<summary>Solución</summary>

El síntoma señala el apagado, y el apagado depende de R2: es la que sube el nudo n y da base a Q2 para cargar la puerta. El encendido, que hace Q3 gobernado por Q1 sin pasar por R2, sigue rápido. En cinco bandas, las tres primeras son cifras y la cuarta el multiplicador: 1, 0, 0 y ×100, **10 kΩ**. La de 1 kΩ es marrón, negro, negro, **marrón**, marrón. Con 10 kΩ, el nudo n carga las capacidades de los tres transistores diez veces más despacio y Q2 recibe diez veces menos base. Simulado con 10 kΩ, el retardo de apagado pasa de 155 a 697 ns, el ciclo de trabajo efectivo del 44,6 % al 50 % y la salida a 5,70 V:

```spice
Averia: R2 de 10 kilohmios en el driver de lado alto
.include potencia.lib
Vin vin 0 12
Vpin pin 0 pulse(0 5 0 10n 10n 4.3u 10u)
R1 pin b1 1k
Csp pin b1 220p
R1b b1 0 10k
Q1 n b1 0 Q2N3904
R2 vin n 10k
Q2 vin n g Q2N3904
Q3 0 n g Q2N3906
Rgate g gp 4.7
M1 sw gp vin MIRF9540N
D1 0 sw DSS34
L1 sw x 100u
RL1 x sal 50m
Cout sal c1 100u
Resr c1 0 50m
Rcarga sal 0 5
Cin vin 0 22u
.control
tran 10n 3m 2.9m 10n
meas tran vsal avg v(sal) from=2.9m to=3m
meas tran tpin when v(pin)=2.5 fall=1 from=2.95m
meas tran tsw when v(sw)=6 fall=1 from=2.95m
let retardo_apagado = tsw - tpin
print vsal  $ => 5,70 V
print retardo_apagado  $ => 697 ns ±3 %
.endc
.end
```

Comprueba R2 con el óhmetro (en el circuito sin alimentar, mide entre V_in y el nudo n: verás 10 kΩ en paralelo con lo que haya, pero nunca 1 kΩ) y cámbiala. La lección: en un driver, la resistencia de tirón (*pull-up*) decide un flanco entero, y suele ser el más lento. Por eso los drivers integrados no la usan: tienen transistores activos en los dos sentidos.
</details>

## Resumen

- Un driver de puerta traduce la orden del pin a la **tensión** (dentro de la V_GS máxima) y la **corriente de pico** (Q_gd/t) que pide la puerta, y gasta Q_g·V·f.
- Lado bajo: basta un seguidor complementario NPN-PNP alimentado a la tensión de puerta.
- **El driver de lado alto del capítulo 8**: Q1 (2N3904, base por 1 kΩ ‖ 220 pF y 10 kΩ a masa) traslada el nivel; R2 = 1 kΩ sube el nudo n a V_in; el seguidor Q2-Q3 mueve la puerta del MIRF9540N por 4,7 Ω. No inversor; puerta entre 0,1 V y V_in − 0,4 V; 6 ns de retardo al encender y 155 ns al apagar; vale hasta unos 18 V.
- El condensador de aceleración saca la carga almacenada de un bipolar saturado: sin él, 460 ns de retardo y el buck da 5,4 V en vez de 5 V.
- **Bootstrap**: un condensador cargado por un diodo cuando conduce el MOSFET de abajo alimenta el driver del de arriba; impide el 100 % de ciclo de trabajo durante más de unos milisegundos.
- **Shoot-through**: los dos MOSFET de una rama conduciendo a la vez. Se evita con tiempo muerto, mayor que el apagado real; demasiado largo hace conducir el diodo de cuerpo y aparece su recuperación.
- Los drivers integrados (IR2104 y familia) traen bootstrap, tiempo muerto y protección por subtensión.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el driver de lado alto del capítulo 8 es más rápido al encender que al apagar el MIRF9540N, si el seguidor Q2-Q3 es simétrico?</summary>

Porque lo que no es simétrico es lo que hay delante. Para encender, Q1 se satura: su colector baja el nudo n con toda la corriente que le permite su base (4,2 mA multiplicados por β), y Q3 absorbe la corriente de la puerta. Para apagar, Q1 tiene que **dejar** de conducir, y un bipolar saturado tarda en hacerlo porque antes tiene que salir la carga almacenada en su base (con C_sp, mucho menos). Después, quien sube el nudo n es R2, una resistencia de 1 kΩ cargando las capacidades de tres transistores, y la base de Q2 recibe como mucho (12 − V_n)/1 kΩ. Además, el apagado del MOSFET dura más por la propia meseta (capítulo 7). Por eso el retardo de apagado (155 ns) es veinte veces el de encendido (6 ns), y por eso el capítulo 22 tendrá que contar con él.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula el tiempo muerto mínimo para un medio puente con dos MIRLZ44N cuya puerta baja se descarga desde 12 V a través de 10 Ω, si la capacidad de entrada equivalente es de unos 10 nF y el MOSFET deja de conducir con 1,5 V en la puerta.</summary>

La puerta se descarga como un RC: v(t) = 12 · e^(−t/RC). Con R = 10 + 2 Ω (la externa y la interna del modelo):

```python
import math
r, c = 12, 10e-9
t = r * c * math.log(12 / 1.5)
print(f"{t * 1e9:.0f} ns")  # => 250 ns
```

Unos 250 ns, en línea con los 240 ns que se ven en la simulación, y por eso 100 ns no bastaban. Con margen (variación entre ejemplares, temperatura, la tolerancia del tiempo muerto del driver, que en el IR2104 va de 400 a 650 ns), elegirías al menos 400 ns. Para acortarlo sin arriesgar, se puede acelerar el apagado con una resistencia de puerta menor solo en ese sentido (un diodo en paralelo con la de 10 Ω, con el cátodo hacia el driver) o bajar la tensión de puerta a 5 V (el IRLZ44N es de nivel lógico): menos carga que sacar.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero propone gobernar el lado alto de un puente H para un motor de 12 V con un IR2104 y dejar el lado alto encendido «al 100 %» cuando se pide velocidad máxima. ¿Qué pasará y cómo lo arreglarías en el firmware?</summary>

El condensador de bootstrap solo se recarga cuando conduce el MOSFET de abajo de su rama. Al 100 %, nunca se recarga y lo descargan la corriente de reposo de la parte alta del driver (hasta 55 µA en el IR2104) y cualquier resistencia entre puerta y fuente. Con 100 nF y unos 1,5 V de margen antes de que la R_DS(on) deje de estar garantizada, eso son 2,5 ms sin resistencia y unos 0,12 ms con 10 kΩ: el MOSFET pasaría poco a poco a la zona lineal, se calentaría y acabaría apagándose o rompiéndose. En el firmware: limitar el ciclo de trabajo a, por ejemplo, el 98 % (un pulso corto del de abajo en cada periodo basta para recargar), que en la práctica apenas cambia la velocidad. Si de verdad hace falta el 100 %, se elige un driver con bomba de carga interna o, en un motor pequeño, un canal P en el lado alto, como el driver de este capítulo.
</details>
