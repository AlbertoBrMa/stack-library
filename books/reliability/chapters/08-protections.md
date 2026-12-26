# Protecciones

Una protección es una pieza que no hace nada mientras todo va bien y que, el día que algo va mal, se interpone o se sacrifica para que se rompa ella y no lo que hay detrás. Un fusible que se funde, una TVS que se traga un pico, un MOSFET que no deja pasar la corriente al revés. Cada una protege de **una** agresión concreta, tiene sus propios límites y, cuando se los pasas, falla a su manera. Diseñar protecciones es responder, para cada agresión, a una pregunta: **¿qué falla primero?** Si la respuesta es «el regulador» o «la pista», la protección no sirve, aunque esté en el esquema.

Ya conoces varias piezas sueltas: el diodo en serie contra la pila al revés (capítulo 25 de *Circuitos*), el MOSFET de canal P y el fusible rearmable de la entrada de un motor, junto con la TVS para las cargas inductivas (capítulo 10 de *Electrónica de potencia*), y la TVS de datos y el ensayo de ESD (capítulo 18 de *Diseño de placas*). Aquí no se repiten: se miran con los ojos de la fiabilidad. Qué rompe cada agresión si no hay protección, cuánto cuesta cada protección en pérdidas, cómo se lee su curva en la hoja de datos y, sobre todo, cómo se **coordinan**: cada protección tiene que actuar antes de que se rompa lo que protege, y su propio fallo tiene que recogerlo otra.

![Diagrama de bloques de las protecciones de una entrada de 12 V. De izquierda a derecha, en cadena con flechas: Entrada de 12 V; F1, fusible o PTC, que protege del cortocircuito y de la sobrecarga larga; Q1, MOSFET de canal P, que protege de la polaridad invertida; Limitador, eFuse o transistor, que protege de una carga que pide demasiado; y el Circuito. Del nodo entre Q1 y el limitador baja una TVS a masa, que protege de los picos cortos de sobretensión. Una flecha discontinua va de la TVS hasta F1: si la TVS muere en corto por una sobretensión mantenida, la corriente sube y abre F1, de modo que el fallo de una protección lo recoge otra.](figures/08-protection-chain.svg "Cada protección, contra una agresión; y el fallo de cada una, recogido por la siguiente")

## Qué protege de qué

Antes de elegir piezas, la lista de agresiones de una entrada de alimentación de baja tensión, con lo que se rompe si nada lo impide:

| Agresión | Qué se rompe sin protección | Protección | Cómo falla la protección |
|---|---|---|---|
| Polaridad invertida | diodos de cuerpo de los MOSFET, diodos de libre circulación, el sustrato de los chips | diodo en serie, MOSFET P, diodo en paralelo con fusible | el diodo se calienta; el MOSFET, si se pasa su V_GS |
| Pico corto de sobretensión | lo que tenga la tensión máxima más baja: reguladores, condensadores, puertas | TVS | en corto, si se pasa de energía |
| Sobretensión mantenida (adaptador equivocado) | igual, pero sin prisa | protección contra sobretensión activa, o fusible tras la TVS | la TVS muere: no es para esto |
| Cortocircuito aguas abajo | pistas, cables, conectores, la fuente | fusible o PTC | el fusible se abre (para eso está); el PTC, si se pasa de tensión |
| Sobrecarga moderada (motor bloqueado) | el driver, el motor | limitación de corriente, PTC | el elemento que limita se calienta |
| Descarga electrostática | las puertas de los chips, a veces de forma latente | TVS de datos, resistencias serie, el trazado | casi nunca falla: falla el diseño que la deja lejos |

La última columna es la que se suele olvidar, y de ella sale la regla de esta parte del libro: **una protección también es un componente que falla**, con su modo de fallo (capítulo 3) y su derating (capítulo 7).

## Polaridad invertida: qué se rompe sin protección

El capítulo 10 de *Potencia* dice que, con la batería al revés, «algo se quema». Veamos qué y en cuánto tiempo. Toma la etapa de lado bajo de la planta térmica: la carga de 10 Ω, el IRLZ44N y el 1N4007 de libre circulación en antiparalelo con la carga. Conéctala al revés a una fuente que pueda dar mucha corriente, como una batería de plomo, con 0,1 Ω entre su resistencia interna y los cables. La simulación usa los modelos de *Potencia*, que el primer bloque escribe tal cual:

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
Etapa de lado bajo conectada al reves, sin proteccion
.include potencia.lib
Vbat bat 0 -12
Rint bat ent 0.1
Rl ent d 10
D1 d ent D1N4007
M1 d g 0 MIRLZ44N
Rg g 0 100k
.control
op
let i = i(Vbat)
let caida_d1 = v(ent) - v(d)
let caida_cuerpo = v(d)
print i  $ => 68,8 A
print caida_d1  $ => -3,87 V
print caida_cuerpo  $ => -1,26 V
.endc
.end
```

Con la tensión al revés, la masa del circuito queda 12 V por encima del «positivo». El diodo de cuerpo del IRLZ44N conduce de la fuente al drenador, y el 1N4007, que en marcha normal está en inversa, conduce del drenador al positivo. Los dos diodos en serie son un cortocircuito directo sobre la batería: 69 A, limitados solo por la resistencia de los cables. La carga ni se entera, porque la saltan los diodos.

¿Cuál cae primero? El IRLZ44N tiene una pastilla grande y su diodo de cuerpo aguanta corrientes de pico de centenares de amperios durante poco tiempo; el 1N4007 es un diodo de 1 A. La hoja de datos de Vishay (documento 88503, revisión del 29 de abril de 2020) da para la serie 1N4001-1N4007 una corriente de pico no repetitiva de 30 A durante un semiciclo de 8,3 ms y una **integral de fusión** I²t = 3,7 A²s para tiempos por debajo de 8,3 ms. La I²t es la energía, por cada ohmio, que la unión aguanta antes de fundirse cuando no le da tiempo a evacuar calor: cuanta más corriente, menos tiempo. Con 69 A:

```python
i_inversa = 68.8          # A, de la simulación
i2t_1n4007 = 3.7          # A²s, hoja de Vishay
t_diodo = i2t_1n4007 / i_inversa**2
print(round(1000 * t_diodo, 2))  # => 0.78
p_diodo = 3.87 * i_inversa
print(round(p_diodo))  # => 266
```

En **menos de un milisegundo** el 1N4007 pasa su I²t, disipando 266 W en una cápsula de medio vatio. Si muere abierto, el circuito sobrevive sin diodo de libre circulación, y el MOSFET caerá la primera vez que corte la carga inductiva (capítulo 10 de *Potencia*); si muere en corto, lo siguiente es el cable o la pista. Avería en dos tiempos: lo que ves roto no es lo primero que se rompió.

Con la fuente de laboratorio y el límite bien puesto no pasa nada de esto (capítulo 24 de *Diseño de placas*); pero en el campo hay baterías, y no tienen límite.

## Las tres protecciones contra la inversión

La figura muestra las tres soluciones habituales. Las dos primeras ya las conoces; la tercera es la que se usa cuando no se puede perder ni un milivoltio y se acepta cambiar un fusible.

![Tres esquemas eléctricos, uno encima de otro, entre una entrada con borne más y borne menos a la izquierda y una resistencia llamada circuito a la derecha. a) Diodo en serie: D1 en la línea positiva, con el ánodo hacia la entrada. b) MOSFET de canal P: Q1 en la línea positiva, con el drenador hacia la entrada y la fuente hacia el circuito; la puerta va a la línea negativa a través de Rg de 10 kΩ, y entre puerta y fuente hay un Zener DZ de 15 V con el cátodo en la fuente. c) Fusible F1 en la línea positiva y, después de él, un diodo D2 entre la línea positiva y la negativa, con el cátodo arriba: en marcha normal está en inversa; con la entrada al revés conduce y funde F1.](figures/08-reverse-protections.svg "Tres maneras de sobrevivir a la entrada al revés: bloquearla con un diodo o con un MOSFET, o cortocircuitarla a propósito y fundir el fusible")

El precio de cada una es su caída en marcha normal. El capítulo 10 de *Potencia* la midió con 1 A; aquí va con 0,5, 1 y 3 A, que es donde cambian las cosas:

```spice
Caida de las protecciones serie con 1 A y con 3 A
.include potencia.lib
V1 e1 0 12
D1 e1 s1 D1N4007
I1 s1 0 1
V2 e2 0 12
D2 e2 s2 DSS34
I2 s2 0 1
V3 e3 0 12
M3 e3 g3 s3 MIRF9540N
R3 g3 0 10k
I3 s3 0 1
.control
op
let rect_1a = v(e1) - v(s1)
let schottky_1a = v(e2) - v(s2)
let mos_1a = v(e3) - v(s3)
print rect_1a  $ => 0,963 V
print schottky_1a  $ => 0,372 V
print mos_1a  $ => 89,1 mV
alter I1 dc=3
alter I2 dc=3
alter I3 dc=3
op
let rect_3a = v(e1) - v(s1)
let schottky_3a = v(e2) - v(s2)
let mos_3a = v(e3) - v(s3)
print rect_3a  $ => 1,10 V
print schottky_3a  $ => 0,454 V
print mos_3a  $ => 0,268 V
.endc
.end
```

```python
caidas = {"1N4007": (0.963, 1.10), "Schottky": (0.372, 0.454), "MOSFET P": (0.0891, 0.268)}
for nombre, (a_1a, a_3a) in caidas.items():
    print(f"{nombre:9s} {a_1a * 1:5.2f} W con 1 A   {a_3a * 3:5.2f} W con 3 A")
print(round(1.10 * 3 / (0.268 * 3), 1))  # => 4.1
```

```text
1N4007     0.96 W con 1 A    3.30 W con 3 A
Schottky   0.37 W con 1 A    1.36 W con 3 A
MOSFET P   0.09 W con 1 A    0.80 W con 3 A
```

Tres lecturas:

- **El diodo de silicio no escala.** Con 3 A disipa 3,3 W: necesita un diodo de 3 A o más (el 1N4007 es de 1 A medio), y esos vatios calientan la placa (capítulo 19 de *Diseño de placas*). Además roba 1,1 V: de 5 V llegan 3,9.
- **El MOSFET gana por mucho a poca corriente y por menos a mucha.** Su caída es resistiva (I·R_DS(on)): crece con la corriente, mientras la del diodo crece con su logaritmo. Con 3 A sigue perdiendo cuatro veces menos que el rectificador, pero ya no 11 veces menos como con 1 A. Y R_DS(on) sube con la temperatura (capítulo 3 de *Potencia*).
- **El Schottky está en medio** y tiene un defecto que no sale en la tabla: su **fuga en inversa** crece muy deprisa con la temperatura.

La hoja de datos de los Schottky B120-B160 de Diodes Incorporated (DS13002, revisión 21-2) da una fuga máxima de 0,5 mA a su tensión nominal y 25 °C, y de 10 mA a 100 °C:

```python
import math

fuga_25, fuga_100 = 0.5e-3, 10e-3       # A, a la tensión nominal (hoja DS13002)
factor = fuga_100 / fuga_25
k_doblar = 75 / math.log2(factor)       # grados por cada vez que se dobla
print(round(factor), round(k_doblar, 1))  # => 20 17.4
```

La fuga se dobla cada 17 °C. Un Schottky caliente que bloquea tensión disipa por su fuga, la fuga lo calienta más y la fuga crece: es la deriva térmica que el capítulo 2 de *Potencia* contó para los MOSFET. En una protección de entrada rara vez llega a tanto; en un Schottky que bloquea siempre, como el que separa dos fuentes en paralelo, sí.

### El MOSFET de canal P y su puerta

El MOSFET P funciona porque, con la entrada bien puesta, su V_GS es la tensión de entrada con signo menos: la puerta va a masa por Rg y la fuente está a la tensión de entrada. Eso tiene un límite que el capítulo 10 de *Potencia* señalaba de pasada: el IRF9540N admite ±20 V entre puerta y fuente. Con una entrada de 24 V, la puerta se rompe en el primer encendido. El Zener entre puerta y fuente lo evita; en la simulación hace de Zener la TVS de 16,7 V de la biblioteca, que es un Zener grande:

```spice
MOSFET P a 24 V, con y sin Zener de puerta
.include potencia.lib
V1 ent 0 24
M1 ent g sal MIRF9540N
Rg g 0 10k
Dz g sal DSMAJ15A
Rl sal 0 24
V2 ent2 0 24
M2 ent2 g2 sal2 MIRF9540N
Rg2 g2 0 10k
Rl2 sal2 0 24
.control
op
let vgs_con = v(g) - v(sal)
let vgs_sin = v(g2) - v(sal2)
let caida = v(ent) - v(sal)
print vgs_con  $ => -16,7 V
print vgs_sin  $ => -23,9 V
print caida  $ => 83,9 mV
.endc
.end
```

Sin Zener, −23,9 V: fuera de la hoja. Con él, −16,7 V, y el MOSFET sigue conduciendo igual de bien. Rg limita la corriente del Zener: (24 − 16,7)/10 kΩ, unos 0,7 mA, que se pierden siempre. Si la entrada puede llegar a 48 V, Rg tiene que disipar (48 − 16,7)²/10 kΩ ≈ 0,1 W: mira su potencia (capítulo 7).

Un detalle que la tabla de pérdidas no recoge: con la entrada bien puesta, el canal conduce **en los dos sentidos**. Si la entrada se corta y aguas abajo hay un condensador grande o una batería, la corriente vuelve hacia la entrada por el canal hasta que V_GS baja del umbral. A veces da igual; si la entrada alimenta otras cosas, no. Contra eso están los controladores de «diodo ideal», que vigilan la tensión entre drenador y fuente y apagan la puerta en cuanto la corriente se invierte.

### El diodo en paralelo y el fusible

La tercera solución no bloquea nada: con la entrada al revés, D2 conduce y hace un cortocircuito a propósito, y el fusible se funde. No pierde nada en marcha normal (el fusible tiene décimas de ohmio) y es la más barata. El precio: alguien tiene que cambiar el fusible, y el diodo tiene que sobrevivir hasta que el fusible se abra. Es una **carrera de I²t**, la misma de la sección anterior. Con el fusible rápido de 1 A de la serie 217 de Littelfuse (su I²t de fusión nominal es 1,07 A²s, como verás más abajo) y una batería que da 69 A:

```python
i2t_fusible = 1.07        # A²s, fusión nominal del 217 de 1 A
t_fusible = i2t_fusible / i_inversa**2
print(round(1000 * t_fusible, 2))  # => 0.23
print(round(i2t_1n4007 / i2t_fusible, 1))  # => 3.5
```

El fusible funde en 0,23 ms y el 1N4007 aguanta 0,78: gana el fusible, con un margen de 3,5 veces en I²t. Ese margen hace falta, porque 1,07 A²s es la I²t de **fusión**: después de fundirse el hilo hay un arco que sigue conduciendo un rato, y la I²t total de apertura es mayor y depende de la tensión. La regla de coordinación es comparar la I²t total del fusible con la que aguanta lo protegido, y si la hoja solo da la de fusión, dejar margen. Un diodo de 3 A (I²t mucho mayor) haría la carrera cómoda.

## La TVS: ruptura, bloqueo y fijación

Las sobretensiones cortas llegan por los cables: el pico de una carga inductiva que se corta en el mismo cable, la conexión en caliente de un adaptador con cable largo, una descarga. La TVS (capítulo 18 de *Diseño de placas*) es un diodo de avalancha de unión grande que, puesto entre la línea y masa, no hace nada hasta su tensión de ruptura y, por encima, conduce lo que haga falta para sujetar la tensión. Tres tensiones la definen; con la SMAJ15A de Littelfuse, que ya usó el capítulo 10 de *Potencia* y está en la biblioteca de modelos:

- **Tensión de trabajo** (*stand-off*, V_RWM), 15 V: hasta aquí garantiza que no conduce más que su fuga. Tiene que estar por encima de la tensión máxima **normal** de la línea, con su tolerancia.
- **Tensión de ruptura** (V_BR), entre 16,7 y 18,5 V con 1 mA: donde empieza a conducir. Es una banda, no un valor.
- **Tensión de fijación** (V_C), 24,4 V como máximo con su corriente de pico de 16,4 A: lo que verá tu circuito en el peor pico que la TVS admite. Es la cifra que importa para lo protegido, y es mucho mayor que la ruptura.

La potencia de pico, 400 W, va con un pulso normalizado de 10/1000 µs (sube en 10 µs y baja a la mitad en 1000 µs), y lo que de verdad limita es la **energía**: el calor que la unión absorbe antes de poder evacuarlo. Para un pulso que cae exponencialmente a la mitad en t₂, la energía es la potencia de pico por t₂/ln 2:

```python
p_pico, t2 = 400, 1000e-6            # W y s: pulso 10/1000 µs de la hoja
e_pulso = p_pico * t2 / math.log(2)
print(round(e_pulso, 3))  # => 0.577
print(round(24.4 * 16.4))  # => 400
```

Poco más de medio julio. Para pulsos de otra duración manda la curva de potencia de pico frente a duración de la hoja.

Ahora, un pico de verdad sobre una entrada de 12 V: la tensión de la fuente sube hasta 50 V en unas decenas de microsegundos, se queda una décima de milisegundo y cae con una constante de 1 ms; la fuente tiene 2 Ω de impedancia (cable y lo que haya detrás). Con la TVS y sin ella:

```spice
Pico de 50 V sobre la entrada de 12 V, con y sin TVS
.include potencia.lib
Vs fuente 0 exp(12 50 1m 10u 1.1m 1m)
Rs fuente ent 2
Dt 0 ent DSMAJ15A
Rl ent 0 12
Vs2 fuente2 0 exp(12 50 1m 10u 1.1m 1m)
Rs2 fuente2 ent2 2
Rl2 ent2 0 12
.control
tran 1u 6m
meas tran v_con max v(ent)
meas tran v_sin max v(ent2)
let it = (v(fuente) - v(ent)) / 2 - v(ent) / 12
meas tran it_max max it
let p = it * v(ent)
meas tran p_max max p
meas tran e_tvs integ p from=0 to=6m
print v_sin  $ => 42,9 V
print v_con  $ => 21,9 V
print it_max  $ => 12,2 A
print p_max  $ => 268 W
print e_tvs  $ => 0,167 J
.endc
.end
```

Sin TVS, el circuito ve 42,9 V; con ella, 21,9 V durante el pico, con 12,2 A y 268 W en la TVS, y 0,17 J en total, menos de un tercio del medio julio que admite. ¿Qué falla primero? Sin TVS, lo que tenga la tensión máxima más baja: un regulador de 20 V, un condensador de 16 V. Con ella, nada, si lo de detrás aguanta 22 V. Fíjate en que la TVS no deja la línea a 15 V ni a 16,7: **lo protegido tiene que aguantar la tensión de fijación**, no la de ruptura. Un regulador cuya tensión máxima de entrada sea 20 V no queda protegido por una TVS de 15 V de trabajo.

### Lo que una TVS no hace

Alguien conecta a tu aparato de 12 V el adaptador de 19 V de un portátil, de 3,42 A. No es un pico: es una sobretensión **mantenida**, y la TVS intenta sujetarla igual:

```spice
Adaptador de 19 V sobre la entrada de 12 V con TVS
.include potencia.lib
Vad a 0 19
Rad a ent 0.05
Dt 0 ent DSMAJ15A
Rl ent 0 12
Iad 0 ent2 3.42
Dt2 0 ent2 DSMAJ15A
Rl2 ent2 0 12
.control
op
let i_pide = (v(a) - v(ent)) / 0.05
let i_tvs = 3.42 - v(ent2) / 12
let p_tvs = i_tvs * v(ent2)
print i_pide  $ => 5,87 A
print i_tvs  $ => 1,94 A
print p_tvs  $ => 34,4 W
.endc
.end
```

Para bajar la línea a su tensión de fijación, la TVS pediría 5,9 A; el adaptador no los tiene, entra en su límite de 3,42 A, la carga se lleva 1,5 y la TVS el resto: 34 W **de forma continua**.

```python
p_tvs = 34.4
print(round(1000 * e_pulso / p_tvs))  # => 17
```

En 17 ms ha absorbido la energía de su pulso nominal, y la potencia no para. La TVS se calienta hasta romperse, y el modo de fallo habitual de un diodo de avalancha sobrecargado es el **cortocircuito**: la unión se funde y queda unida. A partir de ahí, la TVS rota es un corto sobre la entrada, y lo que pase depende de lo que haya delante: con un fusible, se abre; sin él, se calientan el conector y el adaptador. Por eso la TVS va **después** del fusible, como en la figura del principio: su fallo lo recoge el fusible. Contra la sobretensión mantenida hacen falta otras piezas: un circuito que abra la línea cuando la tensión pasa de un umbral (un MOSFET en serie mandado por un comparador, o un controlador de sobretensión integrado), o, más sencillo, un conector que no admita el adaptador equivocado.

## Fusibles: la I²t y la curva tiempo-corriente

Un fusible es un hilo calibrado que se funde con el calor de la corriente. Su hoja de datos da dos tipos de información, y conviene distinguirlas. La **tabla de apertura** es lo que garantiza; la **curva media** es lo que hace típicamente. La serie 217 de Littelfuse (fusibles rápidos de 5 × 20 mm según la IEC 60127-2, hoja 2) garantiza, para los calibres de 0,125 a 6,3 A, según la tabla de su catálogo:

| Corriente (múltiplo de la nominal) | Tiempo de apertura |
|---|---|
| 150 % | 60 minutos como mínimo |
| 210 % | 30 minutos como máximo |
| 275 % | entre 0,05 y 2 s |
| 400 % | entre 0,01 y 0,3 s |
| 1000 % | 0,02 s como máximo |

Para el de 1 A (0217001), la misma tabla da 0,096 Ω en frío y una I²t de fusión nominal de 1,07 A²s; la ficha del producto en la web de Littelfuse da 1,042 A²s, una diferencia sin importancia. La corriente de corte es de 35 A o diez veces la nominal, lo que sea mayor, a 250 V.

Lo primero que dice la tabla: **un fusible de 1 A no se funde con 1 A, ni con 1,5 A**. La nominal es lo que aguanta indefinidamente, y entre 1,5 y 2,1 veces la nominal el tiempo de apertura va de una hora a media. Un fusible protege contra cortocircuitos, no contra sobrecargas pequeñas.

Lo segundo: a corrientes altas, el hilo no tiene tiempo de perder calor y se funde cuando la I²t llega a su valor. La I²t de fusión permite estimar el tiempo, y la estimación cae dentro de las bandas de la tabla:

```python
def t_fusion(i):
    return i2t_fusible / i**2

for multiplo, (lo, hi) in [(2.75, (0.05, 2)), (4, (0.01, 0.3)), (10, (0, 0.02))]:
    t = t_fusion(multiplo * 1.0)
    print(multiplo, round(t, 4), lo <= t <= hi)
print(round(t_fusion(10) * 1000, 1))  # => 10.7
```

```text
2.75 0.1415 True
4 0.0669 True
10 0.0107 True
```

Con 2,75 A, la cuenta adiabática da 0,14 s, dentro de la banda pero ya no es exacta: a esos tiempos el hilo pierde calor y tarda algo más que lo que dice la I²t. La figura de la sección siguiente pone las bandas y la recta de la I²t sobre los mismos ejes.

### La carrera entre el fusible y el regulador

Un regulador lineal de 5 V (el AMS1117 del capítulo 5 de *Potencia*) alimentado de 12 V a través de un fusible de 1 A. Alguien cortocircuita la salida de 5 V. ¿Salta el fusible?

```python
i_limite = (0.9, 1.5)     # A: limitación de corriente del AMS1117 (capítulo 5 de Potencia)
print([f"{100 * i / 1.0:.0f} %" for i in i_limite])  # => ['90 %', '150 %']
print(round(12 * i_limite[1]))  # => 18
```

No. El regulador limita entre 0,9 y 1,5 A, y con 1,5 A (el 150 % del fusible) la tabla garantiza que el fusible aguanta **al menos una hora**. Mientras tanto, el regulador disipa 18 W y llega a su apagado térmico en segundos, se enfría, arranca y vuelve a apagarse. El fusible no protege al regulador de un corto en su salida: lo protegen sus propias protecciones. El fusible está para otra cosa: para el día en que el regulador **o el condensador de entrada** fallen en corto, y la entrada de 12 V quede cortocircuitada sin nada que limite.

## El PTC reajustable

El PTC de polímero (capítulo 10 de *Potencia*) hace el trabajo del fusible y vuelve a conducir cuando se enfría. Por dentro es un polímero cargado de partículas de carbono: frío, las partículas se tocan y conduce; al calentarse por la corriente, el polímero se dilata, las separa y la resistencia salta varios órdenes de magnitud. Es un interruptor térmico, y eso explica todo lo que lo diferencia de un fusible.

La serie MF-R de Bourns (hoja de la serie, revisión AR, de septiembre de 2026) da, para el MF-R050:

- I_hold = 0,50 A (lo que aguanta sin dispararse) e I_trip = 1,00 A (con lo que se dispara seguro), a 23 °C y en aire quieto. Entre las dos, puede pasar cualquier cosa.
- Tiempo de disparo de **4,0 s como máximo** con 2,5 A.
- Resistencia inicial entre 0,41 y 0,77 Ω y, una hora después de dispararse, hasta 1,17 Ω (R1max).
- 60 V y 40 A como máximo; disparado, disipa 0,75 W típicos.
- Y la tabla de derating térmico: a 60 °C de ambiente, I_hold baja a 0,32 A e I_trip a 0,64 A; a −40 °C suben a 0,78 y 1,56 A.

Cada cifra es una consecuencia del mecanismo:

```python
i_hold, i_trip = 0.50, 1.00
print(round(0.32 / i_hold, 2))  # => 0.64
r1_max, r_max = 1.17, 0.77
print(round(r1_max / r_max, 2))  # => 1.52
p_disparado, v = 0.75, 12
i_fuga = p_disparado / v
print(round(1000 * i_fuga, 1), round(v / i_fuga))  # => 62.5 192
```

- **Depende de la temperatura ambiente**: a 60 °C aguanta el 64 % de su corriente a 23 °C, porque necesita menos calor propio para llegar a la temperatura de disparo. Un PTC dentro de una caja caliente se dispara con la corriente normal del aparato.
- **No vuelve a ser el mismo**: tras dispararse, la resistencia puede quedar un 50 % por encima del máximo inicial durante horas. Si el circuito va justo de caída, un PTC recién disparado puede dejarlo por debajo de su tensión mínima.
- **Disparado no está abierto**: para mantenerse caliente necesita sus 0,75 W, que a 12 V son 62 mA a través de unos 190 Ω. Para un motor, eso es apagado; para un microcontrolador, puede bastar para que arranque a medias.
- **Es lento**: segundos donde el fusible tarda milisegundos. Para estimar el tiempo de disparo a otras corrientes, un modelo térmico de una constante de tiempo basta: el PTC se calienta con I²R y pierde calor en proporción a su exceso de temperatura, y se dispara al llegar a una temperatura fija. Eso da t = τ·ln(I²/(I² − I_c²)), donde I_c es la corriente que, en equilibrio, lo deja justo en la temperatura de disparo (entre I_hold e I_trip; tomo su media geométrica). Ajustando τ para que pase por el máximo de la hoja:

```python
i_c = math.sqrt(i_hold * i_trip)
tau = 4.0 / math.log(2.5**2 / (2.5**2 - i_c**2))

def t_disparo(i):
    return tau * math.log(i * i / (i * i - i_c * i_c))

print(round(i_c, 3), round(tau, 1))  # => 0.707 48.0
print(round(t_disparo(1.0), 1), round(t_disparo(5.0), 2), round(t_disparo(40.0), 3))  # => 33.3 0.97 0.015
```

![Gráfica en escala logarítmica en los dos ejes: tiempo hasta abrir o dispararse, de 1 ms a 10 000 s, frente a la corriente, de 0,5 a 50 A. En azul, el fusible rápido de 1 A: una flecha hacia arriba en 1,5 A desde una hora (no abre en una hora), una marca en 2,1 A a 30 minutos con una flecha hacia abajo (abre antes), y tres barras verticales gruesas que son las bandas garantizadas por la hoja: de 0,05 a 2 s en 2,75 A, de 10 a 300 ms en 4 A y por debajo de 20 ms en 10 A; una recta discontinua azul, la I²t de 1,07 A²s, cruza las tres bandas y baja hasta 1 ms hacia los 33 A. En amarillo, el modelo del PTC de 0,5 A: una curva que empieza casi vertical por encima de 0,7 A, a unos 300 s, baja pasando por el punto de la hoja, 4,0 s como máximo en 2,5 A, marcado con un círculo, y sigue paralela a la recta del fusible, unas veinte veces por encima, hasta unos 10 ms en 50 A.](figures/08-fuse-ptc-curves.svg "El fusible rápido de 1 A frente al PTC de 0,5 A: con la misma corriente, el PTC tarda unas veinte veces más")

El modelo da 33 s con 1 A, 1 s con 5 A y 15 ms con 40 A, su corriente máxima. A corrientes altas se comporta como un fusible de I²t = τ·I_c² = 24 A²s, **más de veinte veces** la del fusible de 1 A. Para la carrera de la polaridad inversa, un PTC no sirve con un 1N4007: el diodo se funde mucho antes. Y como el modelo pasa por el **máximo** de la hoja, sus tiempos son una cota por arriba: la curva típica de Bourns cae algo más abajo.

Y la regla de la tensión, que el capítulo 10 de *Potencia* daba para el MF-R110: disparado, el PTC tiene toda la tensión de la fuente entre sus bornes. El MF-R050 admite 60 V; el MF-R110, solo 30. Por encima, el polímero puede arquear por dentro y quemarse.

## Limitar la corriente

El fusible y el PTC cortan; un **limitador** deja pasar la corriente hasta un valor y no más. El más sencillo usa un transistor que roba la puerta (o la base) al elemento de paso cuando la caída en una resistencia de sensado llega a unos 0,6 V. En el lado bajo, con el IRLZ44N como elemento de paso:

```spice
Limitador de corriente en el lado bajo: carga normal y en corto
.include potencia.lib
Vcc vcc 0 12
Rl vcc d 10
M1 d g s MIRLZ44N
Rg vcc g 10k
Rs s 0 0.33
Q1 g s 0 Q2N3904
.control
op
let i_normal = -i(Vcc)
print i_normal  $ => 1,16 A
alter Rl 10m
op
let i_corto = -i(Vcc)
let p_mos = (v(d) - v(s)) * i_corto
let p_rs = v(s) * i_corto
print i_corto  $ => 1,98 A
print p_mos  $ => 22,4 W
print p_rs  $ => 1,30 W
.endc
.end
```

Con la carga normal, 1,16 A: el limitador apenas se nota (roba unos 40 mA, porque el 2N3904 ya conduce un poco con 0,38 V). Con la carga en corto, la corriente se queda en 1,98 A, unos 0,65 V entre 0,33 Ω, en lugar de los cientos de amperios de la sección de la polaridad inversa. Ha protegido la fuente, las pistas y la carga. Pero mira dónde ha ido la energía: los 12 V que antes caían en la carga caen ahora en el MOSFET, **22 W**.

```python
p_mos = 22.4
print(round(25 + p_mos * 62))  # => 1414
print(round(25 + p_mos * (1.4 + 0.5 + 5)))  # => 180
```

Sin disipador (R_θJA = 62 °C/W, capítulo 2 de *Potencia*), no hay equilibrio posible. Con el disipador de 5 K/W de la planta térmica, la unión se iría a 180 °C, por encima de los 175 °C del IRLZ44N. Y hay algo peor: el IRLZ44N es un MOSFET de conmutación, y trabajando en zona lineal puede concentrar la corriente en un punto caliente y fallar **antes** de su límite térmico (capítulo 3 de *Potencia*). Para un limitador lineal se elige un MOSFET cuya SOA tenga línea de continua (capítulo 7). **El limitador ha cambiado de sitio el fallo**: ya no se queman los cables, se quema el limitador, solo que más despacio. Un limitador lineal protege contra un corto breve o contra una sobrecarga moderada (un motor que arranca), no contra un corto mantenido. Hay que añadirle tiempo:

- **Repliegue** (*foldback*): cuanto más baja la tensión de salida, menor el límite. En corto, el límite baja y la potencia en el elemento de paso también.
- **Temporizador**: si el limitador lleva más de unos milisegundos actuando, apaga del todo y espera, o reintenta cada cierto tiempo (*hiccup*).
- **Apagado térmico**: un sensor junto al elemento de paso.

Un **eFuse** es todo eso integrado: MOSFET de paso, sensado, limitación, temporizador, apagado térmico y, casi siempre, protección contra sobretensión y corriente inversa. Es la versión moderna de la cadena de la primera figura en un solo chip. Actúa en microsegundos y con un umbral preciso, pero es un chip con sus propios fallos: delante sigue haciendo falta un fusible para el día en que su MOSFET quede en corto.

## ESD: lo que añade la fiabilidad

El capítulo 18 de *Diseño de placas* explica la descarga, el ensayo de la IEC 61000-4-2, la TVS de datos y, sobre todo, que la inductancia de las pistas entre el conector, la TVS y el chip decide si la TVS actúa antes que los diodos internos del chip. No hace falta repetirlo; lo que la fiabilidad añade son dos cosas.

La primera, que una descarga que **no** rompe el chip puede dejarlo herido: una fuga mayor en una entrada, un óxido de puerta debilitado que falla meses después (el daño latente del capítulo 3). Por eso «lo he tocado y sigue funcionando» no demuestra nada, y por eso la protección de ESD se diseña para que el chip no reciba ni la descarga que aguantaría.

La segunda es la coordinación de siempre, a escala de nanosegundos: entre el conector y el chip hay dos protecciones en paralelo, la TVS de fuera y los diodos de dentro del chip, y se reparte la corriente la que antes conduce. Los diodos internos están dimensionados para las descargas de la fabricación y el montaje (el modelo de cuerpo humano de la hoja del chip), no para la descarga del ensayo de sistema; si la TVS queda lejos, ellos conducen primero. Una resistencia en serie de unos cientos de ohmios entre la TVS y la patilla (cuando la señal lo admite) hace la carrera cómoda, igual que el diodo de 3 A en la carrera del fusible.

## En la mesa

Comprueba el disparo de un PTC con la fuente de laboratorio. Necesitas un MF-R050 (o el PTC radial que tengas: busca su fila en la hoja), la fuente con límite de corriente, el multímetro, un cronómetro (el del móvil sirve) y unos cables cortos con pinzas.

1. **Resistencia en frío.** Con el multímetro, en su escala más baja, mide el PTC a temperatura ambiente. Resta la resistencia de las puntas juntas.
2. **Disparo con 2,5 A.** Ajusta la fuente a 5 V y el límite a 2,5 A con la salida en cortocircuito, apágala, conecta el PTC directamente a sus bornes y enciende a la vez que el cronómetro. La fuente entra en limitación (el PTC frío pide más de 2,5 A a 5 V); cuando el PTC se dispara, la corriente cae de golpe y la tensión salta a 5 V. Para el cronómetro en ese momento.
3. **Corriente disparado.** Deja la fuente encendida un minuto y anota la corriente: el PTC se mantiene caliente con su propia disipación.
4. **Resistencia tras el disparo.** Apaga, espera una hora y vuelve a medir la resistencia. Compárala con la del paso 1.
5. **Con 1 A.** Repite el paso 2 con el límite en 1 A: tardará mucho más. Con 0,4 A no debe dispararse en diez minutos.

!!! nota "Seguridad"
    Un PTC disparado está caliente de verdad (ese es su mecanismo): no lo toques hasta unos minutos después de apagar, y apóyalo lejos de plásticos. No pases nunca de su tensión máxima (60 V en el MF-R050). La fuente con límite hace que esto sea seguro: no lo pruebes con una batería.

```python
print(round(t_disparo(2.5), 1), round(2.5 * 0.77, 2))  # => 4.0 1.93
print(round(p_disparado / 5 * 1000))  # => 150
print(round(t_disparo(1.0)), 0.4 > i_c)  # => 33 False
```

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Resistencia en frío | entre 0,41 y 0,77 Ω (hoja) | lo que diga la hoja de tu PTC |
| Tiempo de disparo con 2,5 A | 4,0 s como máximo (hoja) | típicamente menos: de 1 a 4 s |
| Corriente disparado, a 5 V | unos 150 mA (0,75 W / 5 V) | de 100 a 250 mA, según la temperatura del aire |
| Resistencia una hora después | hasta 1,17 Ω (hoja) | por encima de la del paso 1 |
| Tiempo de disparo con 1 A | unos 33 s (modelo ajustado al máximo) | de 10 s a más de un minuto: estás en I_trip |
| Con 0,4 A | no se dispara | — |

Frío, el PTC solo pide 1,93 V para pasar 2,5 A, así que la fuente arranca en limitación. El tiempo con 2,5 A es un máximo de la hoja: si tu PTC tarda 2 s, está bien. El paso 5 enseña la zona gris entre I_hold e I_trip, donde el tiempo depende del aire y de los cables, que le roban calor.

## Avería

Un aparato de 12 V con la entrada protegida como en la primera figura (fusible rápido de 1 A, MOSFET P, SMAJ15A a masa) llega sin dar señales de vida. El dueño cuenta que «lo enchufó al cargador del portátil un momento, porque el conector entraba». El fusible está abierto. Pones uno nuevo y, con la fuente de laboratorio a 12 V y el límite en 0,5 A, la fuente entra en limitación inmediatamente con 0,2 V en la entrada. Desconectas la fuente y mides con el multímetro entre la entrada (después del fusible) y masa: 0,3 Ω en un sentido y 0,3 Ω en el otro.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El cargador del portátil es una sobretensión mantenida de 19 V: la TVS intentó sujetarla, disipó del orden de 34 W de forma continua (sección «Lo que una TVS no hace») y en unas decenas de milisegundos se fundió y quedó en **cortocircuito**. Con la TVS en corto, la corriente del cargador pasó por el fusible, que se abrió. La cadena de protecciones funcionó como estaba diseñada: el fallo de la TVS lo recogió el fusible, y nada de lo que hay detrás llegó a ver 19 V más de unos milisegundos.

Las medidas lo confirman: 0,3 Ω en los dos sentidos no es un diodo (en un sentido verías una caída de diodo con la prueba de diodos, en el otro un circuito abierto o la carga del aparato), es un corto. Para saber quién es, levanta una patilla de la TVS (o desuéldala) y repite: si el corto desaparece de la placa y lo tiene la TVS, ya está. Antes de dar el aparato por reparado, sustituye la TVS por otra igual, enciende con la fuente con límite bajo y comprueba la corriente de reposo: si es la de siempre, lo de detrás sobrevivió.

La lección de diseño: la TVS no protege contra el adaptador equivocado. Si es un riesgo real (y lo es si el conector es el mismo), hace falta una protección contra sobretensión que abra la línea, o un conector distinto. Y no cambies el fusible por uno «más gordo» para que no salte: era lo único que impedía que la TVS en corto calentara el conector y el cargador.
</details>

## Resumen

- Cada protección protege de una agresión concreta y falla a su manera; la pregunta de diseño es qué falla primero, y la respuesta tiene que ser la protección.
- Sin protección, la polaridad invertida hace un corto por el diodo de libre circulación y el diodo de cuerpo del MOSFET: 69 A con una batería, y el 1N4007 pasa su I²t en menos de 1 ms.
- Diodo en serie, Schottky o MOSFET P: el MOSFET pierde menos, pero su V_GS está limitada (Zener de puerta por encima de unos 18 V) y conduce en los dos sentidos. La fuga del Schottky se dobla cada 17 °C.
- La coordinación entre un fusible y lo que protege se hace con la I²t: el fusible tiene que fundirse con menos I²t que la que aguanta lo protegido, con margen para el arco.
- La TVS sujeta picos cortos: lo protegido tiene que aguantar la tensión de fijación (24,4 V en la SMAJ15A), no la de ruptura. Contra una sobretensión mantenida no sirve: muere en corto, y por eso va detrás del fusible.
- Un fusible de 1 A aguanta 1,5 A una hora: protege de cortocircuitos, no de sobrecargas pequeñas, y no protege a un regulador del corto en su salida.
- El PTC depende de la temperatura ambiente, tarda segundos, no queda abierto del todo y sale con más resistencia tras dispararse.
- Un limitador lineal cambia de sitio el fallo: en corto, el elemento de paso disipa casi toda la potencia. Necesita repliegue, temporizador o apagado térmico; un eFuse lo integra todo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un fusible de 1 A no protege a un diodo de 1 A en la protección por diodo en paralelo y fusible, si los dos son «de 1 A»?</summary>

Porque «de 1 A» no dice nada del comportamiento con 69 A durante un milisegundo, que es lo que pasa en la carrera. Lo que cuenta es la I²t: el 1N4007 aguanta 3,7 A²s y el fusible 217 de 1 A se funde con 1,07 A²s, así que en este caso el fusible gana con un margen de 3,5 veces. Pero si el fusible fuera lento (los lentos tienen mucha más I²t para el mismo calibre, justamente para aguantar picos de arranque) o de más calibre (la I²t crece mucho con el calibre: 5,88 A²s el de 2 A de la misma serie), el diodo se fundiría antes. Y como 1,07 es la I²t de fusión, sin el arco, el margen real es menor que 3,5. La regla: compara I²t con I²t, la total de apertura del fusible con la que soporta lo protegido, nunca corrientes nominales.
</details>

<details class="ej" markdown="1">
<summary>2. Un aparato consume 0,4 A de forma continua y va dentro de una caja que llega a 50 °C. ¿Sirve el MF-R050? ¿Cuál elegirías de la serie MF-R?</summary>

La tabla de derating de la hoja de Bourns da, a 50 °C, I_hold = 0,36 A para el MF-R050: menos que los 0,4 A del aparato. Se dispararía en marcha normal, quizá al cabo de muchos minutos, cuando la caja se haya calentado: la peor avería posible, intermitente y que solo pasa en verano. El siguiente de la serie, el MF-R075, tiene a 50 °C I_hold = 0,54 A e I_trip = 1,08 A: aguanta los 0,4 A con un 35 % de margen y se dispara seguro con 1,08 A. Comprueba también su tensión máxima (60 V) frente a la de tu fuente, y que su resistencia inicial (hasta 0,40 Ω, y algo más tras un disparo) no le quite demasiada tensión al aparato: 0,4 A por 0,6 Ω son 0,24 V. El ambiente de diseño es el de dentro de la caja, no el de la habitación.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el esquema de una placa generada con ayuda de una IA: la protección contra polaridad inversa es un IRF9540N con la puerta a masa por 10 kΩ, pero con la fuente hacia el conector y el drenador hacia el circuito. «Lo hemos probado y funciona». ¿Qué le dices?</summary>

Que funciona en marcha normal y que no protege nada, y que por eso nadie lo ha notado. Con la entrada bien puesta, la fuente está a 12 V y la puerta a 0 V: V_GS = −12 V y el canal conduce, igual que montado bien. Con la entrada al revés, el canal se apaga (V_GS = +12 V), pero el diodo de cuerpo del MOSFET P va del drenador a la fuente, es decir, del circuito hacia el conector, y conduce: el circuito recibe la tensión invertida menos una caída de diodo. La simulación lo enseña:

```spice
MOSFET P montado al reves: funciona, pero no protege
.include potencia.lib
Vbat ent 0 12
M1 sal g ent MIRF9540N
Rg g 0 10k
Rl sal 0 12
.control
op
let v_bien = v(sal)
print v_bien  $ => 11,9 V
alter Vbat dc=-12
op
let v_reves = v(sal)
print v_reves  $ => -11,3 V
.endc
.end
```

Para que proteja, el diodo de cuerpo tiene que quedar en inversa cuando la entrada está al revés: drenador hacia el conector y fuente hacia el circuito, como en la figura. La prueba que lo habría descubierto es la que falta en «lo hemos probado»: conectar la entrada al revés, con la fuente de laboratorio y el límite bajo, y medir la salida. Una protección que no se ha probado provocando el fallo del que protege no está probada.
</details>
