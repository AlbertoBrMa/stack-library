# El MOSFET como interruptor rápido

En la parte I el MOSFET de potencia era un componente quieto: una R_DS(on) que calienta según I², una SOA que no hay que pisar y una resistencia térmica hasta el aire (capítulos 2 y 3). Un convertidor o un puente H no lo dejan quieto: lo abren y lo cierran decenas o cientos de miles de veces por segundo. Y en cada transición hay un instante en que el transistor tiene a la vez tensión **y** corriente, justo lo que la conmutación quería evitar (capítulo 1). Cuánto dura ese instante lo decide la puerta, y la puerta no es un interruptor ideal: es un condensador que hay que cargar y descargar, con una trampa en medio que se llama **meseta de Miller**.

Al terminar sabrás leer la carga de puerta de una hoja de datos, predecir con una regla de tres cuánto tarda un MOSFET en conmutar con un driver dado, separar las pérdidas de conducción de las de conmutación y decidir a qué frecuencia deja de compensar subir. Todo con el MIRLZ44N de `potencia.lib`, simulado, y con un montaje de mesa que se ve en el osciloscopio.

## Por qué la velocidad es potencia

Un interruptor ideal pasa de abierto a cerrado en un tiempo nulo: nunca tiene tensión y corriente a la vez, así que nunca disipa. Uno real tarda un tiempo t en cada transición, y durante ese tiempo la tensión baja mientras la corriente sube (o al revés). Si la tensión V y la corriente I se cruzan en rampa, la energía perdida en una transición es el área del producto v·i, que para rampas simétricas sale:

```text
E ≈ ½ · V · I · t
```

Con 12 V, 2 A y 100 ns, cada transición cuesta 1,2 µJ. Parece nada, pero se repite dos veces por periodo: a 100 kHz son 0,24 W, que es lo que disipa por conducción ese mismo transistor con 2 A y una R_DS(on) de 60 mΩ. **La potencia de conmutación crece con la frecuencia**, y por eso todo convertidor busca un compromiso: subir la frecuencia encoge bobinas y condensadores (capítulos 12 y 14), pero multiplica las transiciones. Reducir t es la única forma de subir la frecuencia sin pagarlo en calor, y t depende de lo deprisa que se cargue la puerta.

## La puerta es un condensador (no lineal)

Ya viste en el capítulo 6 de *Electrónica analógica* que un MOSFET tiene capacidades entre sus tres terminales: C_GS, C_GD y C_DS. En uno de potencia son grandes, porque el canal está repartido en miles de celdas en paralelo para conseguir pocos miliohmios. Las hojas no dan las tres, sino tres combinaciones medidas con una V_DS fija:

| Hoja | Qué mide | Combinación | IRLZ44N (V_DS = 25 V, típico) |
|---|---|---|---|
| C_iss | entrada, con la salida en corto | C_GS + C_GD | 1700 pF |
| C_oss | salida, con la entrada en corto | C_DS + C_GD | 400 pF |
| C_rss | transferencia inversa | C_GD | 150 pF |

Los valores son de la hoja de datos del IRLZ44N de Infineon (revisión 2.1, tabla *Dynamic Electrical Characteristics*). El dato importante es la nota al pie implícita: **están medidas a 25 V**. C_GD es muy no lineal: con V_DS grande la zona de agotamiento bajo la puerta es ancha y C_GD es pequeña; con V_DS cerca de cero crece un orden de magnitud. El modelo del libro lo imita con `Cgdmax=1.4n` y `Cgdmin=80p`: 1,4 nF con el transistor conduciendo y 80 pF con él abierto a decenas de voltios.

Por eso un número de capacidad no basta para calcular tiempos: habría que integrar una capacidad que cambia durante la propia conmutación. Los fabricantes dan otra cosa, más útil.

## La carga de puerta y la meseta de Miller

La **carga de puerta** es la carga total que hay que meter en la puerta para llevarla de 0 V a una tensión dada, en un circuito que conmuta de verdad. Se mide inyectando una corriente constante en la puerta y viendo cómo sube V_GS: como Q = I·t, el eje del tiempo es directamente un eje de carga. La curva tiene tres tramos, y el del medio es plano.

Para verlo, la simulación hace la prueba de la hoja de datos con la carga típica de un convertidor: una **carga inductiva fijada**. Una bobina grande, a la escala de una conmutación, es una fuente de corriente: aquí, 2 A desde la alimentación de 12 V hacia el drenador. Con el MOSFET abierto, esa corriente no tiene adónde ir salvo por el diodo Schottky que vuelve a la alimentación, así que el drenador queda fijado unos 0,4 V por encima de 12 V. Es exactamente lo que pasa en el buck de referencia y en el puente H.

![Esquema eléctrico de la prueba de carga de puerta. Una fuente Vdd de 12 V alimenta la línea superior. De ella baja una fuente de corriente IL de 2 A, que representa la bobina, hasta el drenador (D) del MOSFET M1, un MIRLZ44N con la fuente (S) a masa. En paralelo con la fuente de corriente, el diodo Schottky DL (DSS34) tiene el ánodo en el drenador y el cátodo en Vdd. La puerta (G) se alimenta de dos formas, según la prueba: una fuente de corriente Ig de 1 mA desde masa, para medir la carga de puerta, o un generador de 0 a 5 V a través de una resistencia Rg, para medir los tiempos de conmutación.](figures/07-clamped-inductive-test.svg "La carga inductiva fijada: la bobina como fuente de corriente de 2 A y el diodo que la recoge cuando el MOSFET se abre")

Primero, los modelos del libro (los presenta el capítulo 1):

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

La puerta se carga con 1 mA constante desde cero. Las medidas: el instante en que el drenador empieza a bajar (12 V), el instante en que termina (0,5 V), la V_GS en medio de la caída y la carga a 5 V y a 10 V:

```spice
Carga de puerta del MIRLZ44N con 2 A y 12 V
.include potencia.lib
Vdd vdd 0 12
IL vdd d 2
DL d vdd DSS34
M1 d g 0 MIRLZ44N
Ig 0 g pulse(0 1m 0 1n)
Rfuga g 0 100meg
.control
tran 2n 70u
meas tran t_ini when v(d)=12 fall=1
meas tran t_fin when v(d)=0.5 fall=1
meas tran v_meseta find v(g) when v(d)=6 fall=1
meas tran t5 when v(g)=5 rise=1
meas tran t10 when v(g)=10 rise=1
let q_gs = t_ini * 1m
let q_gd = (t_fin - t_ini) * 1m
let q_5v = t5 * 1m
let q_10v = t10 * 1m
print v_meseta  $ => 1,94 V
print q_gs  $ => 3,28 nC ±3 %
print q_gd  $ => 5,06 nC ±3 %
print q_5v  $ => 17,6 nC ±2 %
print q_10v  $ => 32,1 nC ±2 %
.endc
.end
```

Lo que pasa, tramo a tramo:

1. **Hasta el umbral y un poco más** (de 0 a 3,3 nC). La corriente carga sobre todo C_GS, y V_GS sube en línea recta. Pasado el umbral (1,6 V en el modelo) el canal empieza a conducir, pero mientras deje pasar menos de 2 A, la bobina obliga al resto a seguir por el diodo, y el drenador no se mueve de 12,4 V. Al llegar a la V_GS que deja pasar los 2 A completos, el diodo se queda sin corriente y se abre.
2. **La meseta** (de 3,3 a 8,3 nC). Ahora el drenador sí puede bajar, y al bajar arrastra la otra placa de C_GD: toda la corriente de la puerta se va en descargar C_GD, que además crece a medida que V_DS baja. V_GS se queda clavada en **1,94 V**, la tensión que hace pasar 2 A por el canal (con 25 A, como en la hoja, la meseta estaría más arriba). Es el **efecto Miller** que viste en los amplificadores (capítulo 11 de *Electrónica analógica*): una capacidad entre la entrada y una salida que se mueve en sentido contrario parece mucho mayor desde la entrada.
3. **Por encima de la meseta**. Con el drenador abajo, V_GS vuelve a subir, ahora más despacio que en el primer tramo porque C_GD es grande con V_DS pequeña. La carga de este tramo no acelera nada: solo baja la R_DS(on) de 21 a 15 mΩ (capítulo 1).

La hoja del IRLZ44N da Q_g = 48 nC, Q_gs = 8,6 nC y Q_gd = 25 nC como **máximos**, con 25 A, 44 V y 5 V en la puerta. Los números simulados son menores porque la prueba es más suave (2 A y 12 V): Q_gd es proporcional a la tensión que barre el drenador, y Q_gs crece con la corriente que hay que alcanzar. Para calcular, lo prudente es escalar la Q_gd de la hoja a tu tensión o, mejor, simular con tu caso, y nunca confundir el Q_g total (que decide cuánta potencia gasta el driver) con el Q_gd (que decide cuánto dura la transición).

## Las cuatro etapas de una conmutación

Con un driver de verdad la puerta no recibe una corriente constante, sino una tensión V_drv a través de una resistencia R_G (la del driver, la que pongas en serie y la interna del MOSFET, `Rg=2` en el modelo). El encendido tiene cuatro etapas:

![Cronograma idealizado del encendido y el apagado de un MOSFET con carga inductiva fijada, con tres trazas una encima de otra frente al tiempo. Arriba, V_GS: en el encendido sube en curva hasta el umbral V_T (etapa 1, retardo), sigue subiendo mientras la corriente de drenador crece (etapa 2), se queda plana en la tensión de meseta V_pl mientras la tensión de drenador cae (etapa 3) y vuelve a subir hasta V_drv (etapa 4). En medio, I_D: vale cero en la etapa 1, sube en rampa hasta la corriente de la carga en la etapa 2 y se mantiene después. Abajo, V_DS: se mantiene en la tensión de alimentación durante las etapas 1 y 2, baja en rampa hasta casi cero en la etapa 3 y se queda abajo en la 4. Las zonas sombreadas de las etapas 2 y 3 marcan dónde hay a la vez tensión y corriente, que es donde se pierde la energía. El apagado, a la derecha, recorre las mismas etapas al revés: V_GS baja hasta la meseta, V_DS sube con la meseta, I_D cae a cero y V_GS termina de bajar.](figures/07-switching-stages.svg "Las etapas del encendido y del apagado: la energía se pierde en las sombreadas, la rampa de corriente y la meseta")

1. **Retardo**: la puerta sube de 0 a V_T. No pasa nada en el drenador. Dura unas constantes de tiempo R_G·C_iss.
2. **Subida de la corriente**: de V_T a V_pl, la corriente del canal sube de cero a la de la carga; la tensión sigue arriba (el diodo conduce lo que falta). Primera zona de pérdidas.
3. **Meseta**: V_GS fija en V_pl, la corriente de puerta es constante e igual a (V_drv − V_pl)/R_G, y toda se gasta en mover Q_gd. La tensión cae. Segunda zona de pérdidas, normalmente la mayor.
4. **Remate**: V_GS sube hasta V_drv. Sin pérdidas de conmutación.

El apagado es el mismo recorrido al revés, con una diferencia que importa: la corriente de puerta en la meseta es ahora V_pl/R_G, porque el driver tira hacia 0 V y la puerta está en V_pl. Con un MOSFET de nivel lógico, V_pl es pequeña (1,94 V aquí) y **el apagado es más lento que el encendido**. Esa asimetría es la razón de los drivers que absorben más corriente de la que dan (el capítulo 8 lo usa).

La meseta da una regla de tres que funciona sorprendentemente bien: t ≈ Q_gd · R_G / (corriente disponible). Con la Q_gd y la meseta simuladas:

```python
q_gd = 5.06e-9      # carga de la meseta, simulada con 2 A y 12 V
v_pl = 1.94         # tensión de meseta, simulada
v_drv = 5.0
r_interna = 2.0     # Rg del modelo

def tiempos(r_ext):
    r = r_ext + r_interna
    t_on = q_gd * r / (v_drv - v_pl)
    t_off = q_gd * r / v_pl
    return t_on, t_off

for r_ext in (10, 100):
    t_on, t_off = tiempos(r_ext)
    print(f"Rg {r_ext} Ω: encendido {t_on * 1e9:.0f} ns, apagado {t_off * 1e9:.0f} ns")

t_on, t_off = tiempos(10)
print(round(t_off / t_on, 2))  # => 1.58
```

```text
Rg 10 Ω: encendido 20 ns, apagado 31 ns
Rg 100 Ω: encendido 169 ns, apagado 266 ns
```

## Simular el encendido y el apagado

La comprobación, con el mismo circuito y la puerta movida por un pulso de 0 a 5 V a través de R_G. Las medidas: el tiempo que tarda V_DS en ir del 90 % al 10 % (y al revés) y la energía de cada transición, integrando v_DS·i_D solo mientras V_DS supera 0,3 V (así no se cuela la conducción, que se calcula aparte):

```spice
Encendido y apagado del MIRLZ44N con Rg de 10 y 100 ohmios
.include potencia.lib
Vdd vdd 0 12
IL vdd n 2
DL n vdd DSS34
Vam n d 0
M1 d g 0 MIRLZ44N
Vgg gg 0 pulse(0 5 1u 5n 5n 5u 10u)
Rg gg g 10
.control
foreach r 10 100
  alter Rg = $r
  tran 0.2n 9u
  let p = v(d)*i(vam)*(v(d) gt 0.3)
  meas tran t1 when v(d)=10.8 fall=1
  meas tran t2 when v(d)=1.2 fall=1
  meas tran t3 when v(d)=1.2 rise=1
  meas tran t4 when v(d)=10.8 rise=1
  meas tran e_on integ p from=1u to=3u
  meas tran e_off integ p from=6u to=9u
  let t_bajada = t2 - t1
  let t_subida = t4 - t3
  let e_total = e_on + e_off
  print t_bajada t_subida e_total
end
.endc
.end
```

```text
Rg = 10 Ω:   t_bajada = 16,0 ns    t_subida = 25,3 ns    e_total = 0,518 µJ
Rg = 100 Ω:  t_bajada = 134 ns     t_subida = 212 ns     e_total = 4,34 µJ
```

(Un `print` dentro de un `foreach` saca un valor por vuelta, así que no se puede anotar con un único valor; la tabla de arriba es la salida de ngspice, resumida. El bloque siguiente comprueba los de 10 Ω.)

```spice
Energia de conmutacion con Rg de 10 ohmios
.include potencia.lib
Vdd vdd 0 12
IL vdd n 2
DL n vdd DSS34
Vam n d 0
M1 d g 0 MIRLZ44N
Vgg gg 0 pulse(0 5 1u 5n 5n 5u 10u)
Rg gg g 10
.control
tran 0.2n 9u
let p = v(d)*i(vam)*(v(d) gt 0.3)
meas tran t1 when v(d)=10.8 fall=1
meas tran t2 when v(d)=1.2 fall=1
meas tran t3 when v(d)=1.2 rise=1
meas tran t4 when v(d)=10.8 rise=1
meas tran e_on integ p from=1u to=3u
meas tran e_off integ p from=6u to=9u
let t_bajada = t2 - t1
let t_subida = t4 - t3
print t_bajada  $ => 16,0 ns ±3 %
print t_subida  $ => 25,3 ns ±3 %
print e_on  $ => 211 nJ ±3 %
print e_off  $ => 307 nJ ±3 %
.endc
.end
```

La regla de tres daba 20 y 31 ns con 10 Ω y 169 y 266 ns con 100 Ω; la simulación, un 20 % menos en todos los casos. El sesgo es sistemático: la regla mide la meseta completa (de 12,4 a 0,5 V) y la simulación del 90 al 10 %. Para decidir un driver, un 20 % es más que suficiente, y la regla tiene la ventaja de que se hace con la hoja de datos en la mano.

Las energías también encajan con la fórmula del principio: ½ · 12 V · 2 A · 25 ns = 0,30 µJ para el apagado, frente a 0,31 µJ simulados. El encendido simulado (0,21 µJ) supera a ½ · 12 · 2 · 16 ns = 0,19 µJ porque, además, el canal descarga C_oss (la energía guardada en la capacidad de salida a 12 V) y la capacidad del diodo.

## Las pérdidas de conducción

Con el MOSFET cerrado, la pérdida es la del capítulo 2: P = I²_rms · R_DS(on). En un convertidor o un puente H con ciclo de trabajo D y una corriente casi constante I, I²_rms = D·I², así que:

```text
P_cond = D · I² · R_DS(on)
```

Tres cosas que hay que mirar en la hoja antes de usar la R_DS(on):

- **A qué V_GS está garantizada.** El IRLZ44N da 22 mΩ máximos con 10 V, 25 mΩ con 5 V y 35 mΩ con 4 V. Si tu driver da 5 V, el dato es el de 5 V, no el grande de la portada.
- **Que es un máximo a 25 °C.** La R_DS(on) crece con la temperatura de la unión (la hoja la da en una gráfica normalizada); el cálculo térmico se hace con la de la temperatura de trabajo, que se itera como en el capítulo 2.
- **Que con poca V_GS no hay garantía ninguna.** Por debajo de la última fila de la tabla, la hoja no promete nada: el umbral está entre 1 y 2 V, y con 3 V un ejemplar puede conducir bien y otro calentarse.

## Pérdidas de conmutación y frecuencia

Juntando las dos con las energías simuladas, para el MIRLZ44N con 2 A, 12 V y D = 0,5, con un driver de 10 Ω y con uno de 100 Ω:

```python
i, d = 2.0, 0.5
r_on = 0.021                 # MIRLZ44N con 5 V, simulado
e_sw = {10: 0.518e-6, 100: 4.34e-6}   # J por periodo (encendido + apagado), simulado
q_g = 17.6e-9                # carga de puerta hasta 5 V, simulada

p_cond = d * i**2 * r_on
print(f"{p_cond * 1000:.0f} mW")  # => 42 mW
for f in (20e3, 100e3, 500e3):
    p10 = e_sw[10] * f
    p100 = e_sw[100] * f
    p_drv = q_g * 5.0 * f
    print(f"{f / 1e3:>4.0f} kHz: conmutación {p10 * 1000:5.1f} mW con 10 Ω, "
          f"{p100 * 1000:6.1f} mW con 100 Ω; driver {p_drv * 1000:4.1f} mW")

f_igual = p_cond / e_sw[100]
print(f"{f_igual / 1e3:.1f} kHz")  # => 9.7 kHz
```

```text
42 mW
  20 kHz: conmutación  10.4 mW con 10 Ω,   86.8 mW con 100 Ω; driver  1.8 mW
 100 kHz: conmutación  51.8 mW con 10 Ω,  434.0 mW con 100 Ω; driver  8.8 mW
 500 kHz: conmutación 259.0 mW con 10 Ω, 2170.0 mW con 100 Ω; driver 44.0 mW
```

Con 100 Ω en la puerta, las pérdidas de conmutación igualan a las de conducción a menos de 10 kHz, y a 100 kHz las multiplican por diez: el transistor, que por R_DS(on) podría ir sin disipador, necesitaría uno. Con 10 Ω, a 100 kHz las dos pérdidas se parecen y a 20 kHz manda la conducción. La lección es general:

- A frecuencia baja manda la **conducción**: interesa un MOSFET de R_DS(on) pequeña, aunque sea grande (más Q_g).
- A frecuencia alta manda la **conmutación**: interesa uno con poca Q_gd, aunque su R_DS(on) sea mayor, y un driver fuerte.
- La **potencia del driver** (Q_g·V_drv·f) no la disipa el MOSFET sino las resistencias de la puerta y el driver. Es pequeña, pero a 500 kHz ya son 44 mW, que un pin de microcontrolador no debería absorber (capítulo 8).

La figura de mérito que usan los fabricantes para comparar MOSFET en convertidores es justo el producto R_DS(on)·Q_gd: cuanto menor, mejor compromiso entre las dos pérdidas.

## La inductancia que no está en el esquema

La simulación anterior tiene un fallo de optimismo: las conexiones no tienen inductancia. En la realidad, el lazo que forman el MOSFET, el diodo y el condensador de entrada tiene decenas de nanohenrios (la propia hoja del IRLZ44N da 4,5 nH de drenador y 7,5 nH de fuente solo dentro de la cápsula, más lo que pongan las pistas). Al apagar, la corriente de ese lazo tiene que cambiar en pocas decenas de nanosegundos, y una inductancia que ve un di/dt grande responde con L·di/dt. Con 100 nH (unos 10 cm de cable en una placa de prototipos) en serie con el drenador:

```spice
Apagado con 100 nH de inductancia parasita
.include potencia.lib
Vdd vdd 0 12
IL vdd n 2
DL n vdd DSS34
Ls n n2 100n
Vam n2 d 0
M1 d g 0 MIRLZ44N
Vgg gg 0 pulse(0 5 1u 5n 5n 5u 10u)
Rg gg g 10
.control
tran 0.2n 9u
meas tran vpico max v(d) from=5u to=9u
print vpico  $ => 28,9 V ±3 %
.endc
.end
```

El drenador sube hasta **casi 29 V** con una alimentación de 12 V: más del doble, y luego oscila con la C_oss. Con 24 V de alimentación y más corriente, el pico se acercaría a los 55 V del IRLZ44N. Por eso los convertidores reales se diseñan para que el lazo de conmutación sea minúsculo (capítulo 26), y por eso existen los *snubbers* y los supresores del capítulo 10. Apagar más despacio también reduce el pico, pero a costa de pérdidas: el clásico tira y afloja de la potencia.

## En la mesa

La meseta de Miller se ve con un osciloscopio de dos canales y un montaje sencillo. Material: un IRLZ44N, una resistencia de potencia de 24 Ω y 10 W (o dos de 47 Ω y 5 W en paralelo) como carga, resistencias de 100 Ω y 10 kΩ (¼ W), la fuente de laboratorio a 12 V con el límite de corriente en 1 A y el generador de funciones.

Montaje: la carga de 24 Ω de +12 V al drenador; la fuente del MOSFET a masa; el generador (salida de 50 Ω) a la puerta por la resistencia de 100 Ω, y la de 10 kΩ de la puerta a masa, para que el MOSFET no quede flotando si se suelta el cable. Ajusta el generador a una cuadrada de 20 kHz, de **0 a 5 V** (cuidado: muchos generadores, con «5 Vpp» y desplazamiento cero, dan de −2,5 a +2,5 V; pon el desplazamiento en 2,5 V o usa el modo de nivel alto y bajo). Canal 1 en la puerta, canal 2 en el drenador, las dos masas de las sondas en la fuente del MOSFET.

!!! nota "Seguridad"
    La resistencia de carga disipa 3 W con el 50 % de ciclo de trabajo y 6 W si el MOSFET se queda conduciendo: **quema**. Móntala separada de la placa y no la toques hasta un rato después de apagar.

La carga es resistiva, no inductiva, así que la meseta sale un poco distinta de la de 2 A: la corriente que hay que alcanzar es 0,5 A y la tensión del drenador baja mientras la corriente sube (no por etapas separadas). Simulado, con la resistencia de 50 Ω del generador incluida:

```spice
En la mesa: IRLZ44N con 24 ohmios y el generador por 100 ohmios
.include potencia.lib
Vdd vdd 0 12
Rl vdd d 24
M1 d g 0 MIRLZ44N
Vgen gen 0 pulse(0 5 1u 10n 10n 24u 50u)
Rgen gen gg 50
Rg gg g 100
Rpd g 0 10k
.control
tran 2n 40u
meas tran v_meseta find v(g) when v(d)=6 fall=1
meas tran t1 when v(d)=10.8 fall=1
meas tran t2 when v(d)=1.2 fall=1
meas tran t3 when v(d)=1.2 rise=1
meas tran t4 when v(d)=10.8 rise=1
meas tran v_on avg v(d) from=15u to=20u
let t_bajada = t2 - t1
let t_subida = t4 - t3
print v_meseta  $ => 1,74 V
print t_bajada  $ => 188 ns ±3 %
print t_subida  $ => 381 ns ±3 %
print v_on  $ => 10,2 mV ±3 %
.endc
.end
```

Qué esperar en la pantalla:

- En la puerta, el escalón de 0 a 5 V no es limpio: sube en curva hasta unos 1,7 V, se queda plano **unas décimas de microsegundo** y luego sigue hasta 5 V. Al bajar, el escalón plano es más largo. Esa es la meseta: su tensión (1,74 V simulada, de 1,5 a 2,5 V según el ejemplar, porque depende del umbral, que la hoja da entre 1 y 2 V) y su duración.
- En el drenador, la caída de 12 V a casi cero dura unos 190 ns y la subida unos 380 ns. Coinciden en el tiempo con la meseta de la puerta.
- Con el MOSFET conduciendo, el drenador queda en unos 10 mV (0,5 A · 20 mΩ): en la escala de 5 V/división no se distingue de cero.

Cambia la resistencia de 100 Ω por un puente (solo la del generador, 50 Ω) y mira cómo se acortan los dos tiempos; mide la temperatura del MOSFET con el dedo **antes** y después (no debería notarse en ningún caso: 0,5 A es poco para un TO-220).

## Avería

Un compañero ha montado lo mismo para regular la luz de una tira LED de 12 V con el generador y te dice que «el PWM no hace nada»: gire como gire el ciclo de trabajo, la tira luce al máximo. Has medido con el osciloscopio: la puerta sube y baja entre 0 y unos 3 V, en curvas lentas que no llegan a aplanarse; el drenador nunca pasa de **1,1 V**, con el generador a 20 kHz y el 50 %. La fuente, el MOSFET y la carga están bien.

<details class="ej" markdown="1">
<summary>Solución</summary>

El drenador debería subir a 12 V en cada semiperiodo apagado y no pasa de 1,1 V: **el MOSFET nunca llega a apagarse**. La puerta tampoco tiene la forma de antes (subida rápida, meseta, remate): sube y baja en curvas lentas, sin llegar a los 5 V. Eso apunta a una constante de tiempo de puerta enorme: una resistencia de puerta mucho mayor que 100 Ω. La causa típica es el código de colores: 100 Ω es marrón, negro, **marrón**; 10 kΩ es marrón, negro, **naranja**. Con 10 kΩ, la corriente de puerta en la meseta de apagado es 1,7 V / 10 kΩ = 0,17 mA, y mover los 5 nC de la meseta tardaría 30 µs, más que los 25 µs que dura el semiperiodo. El transistor se queda en la meseta, a medio camino, y el ciclo siguiente lo vuelve a encender antes de que el drenador suba.

Simulado con 10 kΩ:

```spice
Averia: 10 kilohmios en la puerta
.include potencia.lib
Vdd vdd 0 12
Rl vdd d 24
M1 d g 0 MIRLZ44N
Vgen gen 0 pulse(0 5 1u 10n 10n 24u 50u)
Rgen gen gg 50
Rg gg g 10k
.control
tran 10n 1.05m
meas tran vd_max max v(d) from=1m to=1.05m
print vd_max  $ => 1,09 V ±3 %
.endc
.end
```

Comprobación: mide la resistencia con el óhmetro (o lee bien los colores) y cámbiala por la de 100 Ω. La moraleja va más allá del despiste: una resistencia de puerta de kilohmios convierte el interruptor en una resistencia variable, y si la corriente fuera de amperios en lugar de medio, el MOSFET se quemaría trabajando en su zona lineal, fuera de la SOA de conmutación (capítulo 3).
</details>

## Resumen

- En cada transición, el MOSFET tiene a la vez tensión y corriente: pierde E ≈ ½·V·I·t, dos veces por periodo. Las pérdidas de conmutación crecen con la frecuencia.
- La puerta es un condensador no lineal. Las hojas dan C_iss, C_oss y C_rss a una V_DS fija; para calcular tiempos es mejor la **carga de puerta**.
- La curva de carga tiene una **meseta de Miller**: V_GS se queda fija en la tensión que hace pasar la corriente de la carga mientras toda la corriente de puerta descarga C_GD. Su carga, Q_gd, decide la duración de la transición; Q_g total decide la potencia del driver.
- t ≈ Q_gd · R_G / (V_drv − V_pl) al encender y Q_gd · R_G / V_pl al apagar: con MOSFET de nivel lógico, el apagado es más lento.
- Pérdidas totales: conducción D·I²·R_DS(on) (con la R_DS(on) a tu V_GS y a tu temperatura) más conmutación (E_on + E_off)·f. A baja frecuencia manda la primera; a alta, la segunda.
- La inductancia del lazo de conmutación produce picos de L·di/dt al apagar: 29 V con 12 V y solo 100 nH en la simulación.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. La hoja del IRLZ44N da Q_gd = 25 nC con 44 V y 25 A. ¿Por qué la simulación da solo 5 nC con 12 V y 2 A, y qué valor usarías para un circuito de 24 V?</summary>

Q_gd es la carga que hay que sacar de C_GD mientras el drenador barre de la tensión de alimentación a casi cero. Si C_GD fuera constante, sería C_GD · ΔV, proporcional a la tensión: de 44 V a 12 V, la carga bajaría a la cuarta parte, unos 7 nC. Como C_GD crece mucho a tensión baja, la parte final del barrido (de unos pocos voltios a cero) pesa más que la inicial, y la relación no es exactamente proporcional; además, la hoja da un **máximo**, no un típico. Para 24 V, una estimación prudente es escalar la hoja: 25 nC · 24/44 ≈ 14 nC, y comprobarlo simulando la prueba de carga con 24 V. El valor de 5 nC de 12 V subestimaría el tiempo de conmutación a 24 V casi a la mitad.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres mover el MIRLZ44N directamente desde un pin de 5 V de un microcontrolador, que equivale a unos 40 Ω de resistencia de salida. ¿Cuánto tardaría el apagado con 2 A y 12 V, y qué pérdida de conmutación tendría a 20 kHz y a 100 kHz?</summary>

Con la regla de tres de la meseta y las energías proporcionales al tiempo (la energía de cada transición es ½·V·I·t):

```python
q_gd, v_pl, v_drv = 5.06e-9, 1.94, 5.0
r = 40 + 2
t_on = q_gd * r / (v_drv - v_pl)
t_off = q_gd * r / v_pl
e = 0.5 * 12 * 2 * (t_on + t_off)
print(f"{t_on * 1e9:.0f} ns y {t_off * 1e9:.0f} ns")  # => 69 ns y 110 ns
for f in (20e3, 100e3):
    print(f"{e * f * 1000:.0f} mW")
```

```text
43 mW
215 mW
```

A 20 kHz, 43 mW: aceptable, del orden de la conducción. A 100 kHz, más de 0,2 W solo de conmutación, y los picos de corriente del pin (unos 75 mA al cargar la puerta de 0 a la meseta) superarían los 40 mA del máximo absoluto del ATmega328P (capítulo 6 de *Electrónica digital*). Para PWM de motor a 20 kHz con poca corriente, el pin directo vale con una resistencia en serie que limite el pico; para un convertidor a 100 kHz hace falta un driver (capítulo 8).
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el esquema de una placa generada con ayuda de una IA: un buck síncrono a 500 kHz con un IRLZ44N y una resistencia de puerta de 47 Ω «para reducir interferencias». ¿Qué le dirías?</summary>

Que la resistencia hace lo que promete (flancos más lentos, menos di/dt y dv/dt, menos interferencias y menos pico por la inductancia parásita), pero a un precio que a 500 kHz es inaceptable. Con 47 + 2 Ω, la meseta de apagado tarda unos 5,06 nC · 49 Ω / 1,94 V ≈ 128 ns y la de encendido unos 81 ns: más de 200 ns por periodo de 2 µs, un 10 % del periodo con el transistor a medio camino. Con 2 A y 12 V, ½ · 12 · 2 · 209 ns ≈ 2,5 µJ por periodo, unos 1,25 W a 500 kHz, frente a unos 42 mW de conducción con D = 0,5. Además, el IRLZ44N tiene una Q_g grande para esa frecuencia: un MOSFET pensado para convertidores (menos R_DS(on)·Q_gd) y un driver de verdad, con una resistencia de puerta de pocos ohmios y un buen layout para controlar las interferencias (capítulo 26), es la respuesta correcta. Si quiere frenar solo el encendido (que es el que más interferencias genera en un buck síncrono), la solución clásica es una resistencia en serie con un diodo en paralelo que la salta en el apagado.
</details>
