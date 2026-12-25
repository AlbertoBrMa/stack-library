# Comparadores y disparadores Schmitt

Hasta ahora el operacional trabajaba con realimentación negativa, en la zona lineal. Muchas veces no quieres una salida proporcional, sino una decisión: ¿la batería ha bajado de 3,3 V?, ¿ha anochecido?, ¿la corriente del motor ha pasado del límite? Para eso basta comparar dos tensiones y dar un 0 o un 1. Es lo que hace un **comparador**, y la primera tentación es usar un operacional sin realimentación, cuya ganancia de 100 dB lleva la salida a un raíl con una diferencia de microvoltios.

Funciona, a medias. Este capítulo explica por qué un operacional es un comparador mediocre, qué tienen de distinto los comparadores de verdad, y cómo la **realimentación positiva** crea la **histéresis** que evita que una señal lenta y ruidosa haga temblar la salida. Ya conoces la idea desde el lado digital: las entradas Schmitt del 74HC14 (capítulo 6 de *Electrónica digital*) y el termostato con histéresis en software (capítulo 18 de ese libro). Aquí se construye con componentes analógicos.

## Un operacional como comparador

Sin realimentación, la salida de un operacional se va al raíl positivo si la entrada no inversora está por encima de la inversora, y al negativo si está por debajo. Con 100 dB de ganancia, 50 µV de diferencia bastan para cruzar todo el rango de 5 V. Pero el operacional está diseñado para trabajar realimentado, y como comparador arrastra tres problemas:

1. **El *slew rate*.** La salida tiene que recorrer todo el rango a 0,3 V/µs (LM358) o 0,6 V/µs (MCP6002): varios microsegundos por flanco.
2. **La recuperación de la saturación.** Con la salida pegada a un raíl, los transistores internos se saturan y la compensación se carga al límite; al cambiar la entrada, tardan en salir de ahí. La hoja del LM358B da 10 µs típicos de recuperación de sobrecarga (tabla 5.5); la del LM358 a secas no lo da. El macromodelo del libro **no** representa esto (capítulo 17): en la simulación la recuperación es instantánea, así que los retardos reales son mayores que los simulados.
3. **Los niveles de salida.** El LM358 a 5 V no pasa de unos 3,5 V. Una entrada del ATmega328P a 5 V necesita 0,6·VCC = 3,0 V para garantizar un 1 (capítulo 6 de *Electrónica digital*): quedan 0,5 V de margen. Y si alimentas el LM358 a 9 V, su salida llega a 7,5 V y quema la entrada.

Los modelos del libro (capítulos 2, 5, 6 y 17) se escriben en el primer bloque:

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

Con un escalón de 100 mV alrededor de 2,5 V, el tiempo hasta que la salida llega a los 3 V que el ATmega necesita:

```spice
Operacionales como comparadores: retardo hasta el nivel logico
.include modelos.lib
Vcc vcc 0 5
Vref ref 0 2.5
Vin in 0 pulse(2.4 2.6 10u 10n 10n 50u 100u)
X1 in ref vcc 0 o1 LM358
X2 in ref vcc 0 o2 MCP6002
.control
tran 10n 100u
meas tran t1 trig v(in) val=2.5 rise=1 targ v(o1) val=3 rise=1
meas tran t2 trig v(in) val=2.5 rise=1 targ v(o2) val=3 rise=1
meas tran vh1 find v(o1) at=50u
print t1  $ => 11,2 us ±2 %
print t2  $ => 6,45 us ±2 %
print vh1  $ => 3,51 V
.endc
.end
```

11 µs el LM358 y 6,5 µs el MCP6002, casi todo *slew rate* (3 V a 0,3 V/µs son 10 µs), más la recuperación que el modelo no simula. Para un termostato, sobra; para detectar el paso por cero de una señal de 10 kHz o cortar la corriente de un motor antes de que se queme un transistor, no.

## Comparadores de verdad

Un **comparador** es un chip pensado para trabajar saturado: sin compensación interna (no necesita ser estable con realimentación negativa), con una salida que se recupera rápido y que encaja en niveles lógicos. El clásico es el **LM393**, primo del LM358. Su hoja (*LM393B, LM2903B, LM193, LM293, LM393 and LM2903 Dual Comparators*, TI, SLCS005AH, abril de 2025) da, a 5 V:

- Tiempo de respuesta típico de **1,3 µs** con un escalón de 100 mV y solo 5 mV de sobreexcitación, y de **0,3 µs** con un escalón de nivel TTL (tabla 5.11), con una resistencia de 5,1 kΩ a 5 V y 15 pF de carga. La **sobreexcitación** (*overdrive*) es cuánto pasa la entrada del umbral: cuanto más, más rápido responde.
- Offset de 2 mV típicos y 5 mV máximos, y entrada en modo común de 0 a VCC − 1,5 V, como el LM358 (tabla 5.8).
- Salida de **colector abierto**: un transistor NPN con el emisor a masa y el colector a la patilla. Puede tirar de la salida hacia masa (150 mV típicos y 400 mV máximos absorbiendo 4 mA), pero no hacia arriba: hace falta una resistencia de ***pull-up*** a la tensión que quieras.

El colector abierto es la gran ventaja: el comparador se alimenta a 9 V y el *pull-up* va a los 5 V (o los 3,3 V) del microcontrolador, y los niveles encajan solos, como el drenador abierto del capítulo 6 de *Electrónica digital*. Varias salidas pueden ir al mismo *pull-up* (cualquiera que se active tira a masa: un «Y» cableado). El precio es el flanco de subida, que lo da el *pull-up* cargando la capacidad de la línea:

```python
import math
def subida_us(r_pullup, c_linea, vcc=5.0, vih=3.0):
    """Tiempo desde 0 V hasta VIH cargando la línea por el pull-up."""
    return r_pullup * c_linea * math.log(vcc / (vcc - vih)) * 1e6

print(round(subida_us(5.1e3, 15e-12), 3))  # => 0.07
print(round(subida_us(10e3, 50e-12), 3))  # => 0.458
print(round(5.0 / 4.7e3 * 1e3, 2))  # => 1.06
```

Con 10 kΩ y 50 pF de cable y entrada, casi medio microsegundo. Y la corriente que el transistor absorbe en estado bajo es la del *pull-up*: con 4,7 kΩ, 1,06 mA, muy por debajo de los 4 mA de la tabla. Más rápidos aún son los comparadores con salida *push-pull* y tiempos de nanosegundos, pensados para relojes y comunicaciones.

!!! nota "La entrada de un comparador fuera de rango"
    La nota (2) de la tabla 5.8 del LM393 avisa: ninguna entrada puede bajar más de 0,3 V por debajo de masa, o la salida puede ser incorrecta y circular una corriente excesiva. Pero basta con que **una** de las dos esté en el rango de modo común para que la salida sea correcta, y las dos pueden subir hasta VCC sin daño. Comparar una señal con una referencia de 1 V funciona aunque la señal suba hasta la alimentación.

## Histéresis con realimentación positiva

Una señal lenta que cruza un umbral con un poco de ruido lo cruza varias veces: la salida rebota. El remedio es tener **dos umbrales**, uno para subir y otro para bajar: la **histéresis**. Con un comparador se consigue devolviendo parte de la salida a la entrada **no inversora**: realimentación positiva. Cuando la salida está alta, empuja el umbral hacia arriba; al cruzarlo, la salida cae y arrastra el umbral hacia abajo, alejándolo de la señal. El cambio se refuerza a sí mismo y es limpio.

El **Schmitt inversor** con alimentación única: la señal entra por la inversora; un divisor R1 (a 5 V) y R2 (a masa) fija el umbral en la no inversora, y R3 de la salida a la no inversora lo desplaza. Con el MCP6002, cuya salida va de 25 mV a 4,975 V:

![Esquema del Schmitt inversor con el MCP6002. R1 de 120 kΩ va de 5 V al nodo p y R2 de 100 kΩ de p a masa; p es la entrada + del operacional. La señal in entra por la entrada −. R3 de 1 MΩ va de la salida out al nodo p.](figures/19-schmitt-inverting.svg "Schmitt inversor: R1 y R2 fijan el umbral y R3 lo desplaza con la salida")

Los umbrales se calculan por superposición (capítulo 10 de *Circuitos*), con la misma función que usaste para el comparador del ATmega en el capítulo 17 de *Electrónica digital*:

```python
def paralelo(*rs):
    return 1 / sum(1 / r for r in rs)

def umbral(r1, r2, r3, salida, vcc=5.0):
    return (vcc * paralelo(r2, r3) / (r1 + paralelo(r2, r3))
            + salida * paralelo(r1, r2) / (r3 + paralelo(r1, r2)))

alto = umbral(120e3, 100e3, 1e6, 4.975)
bajo = umbral(120e3, 100e3, 1e6, 0.025)
print(round(alto, 3), round(bajo, 3), round(alto - bajo, 3))  # => 2.412 2.156 0.256
```

Con la salida alta (la señal por debajo), el umbral está en 2,41 V; cuando la señal lo pasa, la salida cae a 25 mV y el umbral baja a 2,16 V. Para que la salida vuelva a subir, la señal tiene que bajar de 2,16 V. La banda de 256 mV la fija sobre todo R3: más grande, menos histéresis. La simulación, con una rampa que sube de 1,5 a 3 V y vuelve:

```spice
Schmitt inversor con MCP6002 a 5 V: umbrales
.include modelos.lib
Vcc vcc 0 5
Vin in 0 pwl(0 1.5 10m 3 20m 1.5)
R1 vcc p 120k
R2 p 0 100k
R3 out p 1meg
X1 p in vcc 0 out MCP6002
.control
tran 2u 20m
meas tran tb when v(out)=2.5 fall=1
meas tran ts when v(out)=2.5 rise=1
meas tran vsup find v(in) at=tb
meas tran vinf find v(in) at=ts
print vsup  $ => 2,415 V ±0,01
print vinf  $ => 2,153 V ±0,01
.endc
.end
```

La salida cae con la entrada en 2,415 V y sube en 2,153 V: los umbrales calculados, con unos milivoltios de diferencia por lo que tarda la salida en cruzar la mitad del rango. Con un LM358 a 5 V, la salida alta sería de 3,5 V y el umbral superior bajaría: los umbrales dependen de los niveles reales de salida, otra razón para preferir una salida *rail-to-rail* o un comparador de colector abierto con *pull-up* (que da un nivel alto conocido).

Un detalle que la simulación enseña: un Schmitt tiene **dos estados estables** para una misma entrada entre los umbrales. Al arrancar, puede aparecer en cualquiera de los dos; el punto de trabajo inicial de ngspice también elige uno. Si el estado inicial importa (una alarma que no debe dispararse al encender), hay que forzarlo.

## El ruido y los rebotes

Lo que la histéresis arregla, simulado: un anochecer comprimido en un segundo (la tensión de una LDR baja de 2,6 a 2,0 V) con un rizado de 30 mV a 100 Hz encima, el parpadeo de una lámpara conectada a la red de 50 Hz, que da dos picos de luz por ciclo. Un comparador sin histéresis con el umbral en 2,28 V (el centro de la banda) frente al Schmitt de arriba; la netlist cuenta los cambios de la salida a partir de 2 ms, para dejar fuera el arranque:

```spice
Anochecer con parpadeo de 100 Hz: comparador simple frente a Schmitt
.include modelos.lib
Vcc vcc 0 5
Vrampa r 0 pwl(0 2.6 1 2.0)
Vrizo in r sin(0 0.03 100)
Vu u 0 2.28
X1 u in vcc 0 o1 MCP6002
R1 vcc p 120k
R2 p 0 100k
R3 o2 p 1meg
X2 p in vcc 0 o2 MCP6002
.control
tran 20u 1
linearize v(o1) v(o2)
let d1 = v(o1) > 2.5
let d2 = v(o2) > 2.5
let n = length(d1)
let c1 = 0
let c2 = 0
let i = 100
while i < n
  if d1[i] <> d1[i-1]
    let c1 = c1 + 1
  end
  if d2[i] <> d2[i-1]
    let c2 = c2 + 1
  end
  let i = i + 1
end
print c1  $ => 19
print c2  $ => 1
.endc
.end
```

Diecinueve cambios sin histéresis, uno con ella. La cuenta a mano explica el 19: la rampa baja 0,6 V/s, así que tarda 100 ms en atravesar la franja de ±30 mV del rizado alrededor del umbral; son diez ciclos de 100 Hz, con dos cruces por ciclo. La regla de diseño: **la histéresis tiene que ser mayor que el ruido de pico a pico** (aquí 60 mV frente a 256 mV), más el offset del comparador, pero no tanto que el sistema reaccione tarde. En un termostato, un grado de banda; en la LDR, la diferencia entre «anochece» y «es de noche».

## El comparador de ventana

A veces la pregunta es si una tensión está **dentro** de un rango: la batería entre 3,0 y 4,2 V, la temperatura entre dos límites. El **comparador de ventana** usa dos comparadores: uno compara la señal con el límite superior (señal en la inversora) y otro con el inferior (señal en la no inversora). Con salidas de colector abierto unidas a un solo *pull-up*, la salida está alta solo si ninguno tira a masa, es decir, si la señal está entre los dos límites:

![Esquema del comparador de ventana con dos comparadores LM393. En el de arriba, el límite VH entra por la entrada + y la señal sig por la −; en el de abajo, sig entra por la + y el límite VL por la −. Las dos salidas, de colector abierto, están unidas en un mismo nodo, que una resistencia de pull-up lleva a 5 V y que es la salida «dentro», alta solo cuando la señal está en rango.](figures/19-window-comparator.svg "Comparador de ventana: la salida solo queda alta si ningún comparador tira a masa")

Los dos límites salen de un mismo divisor de tres resistencias desde la referencia, de modo que se mueven juntos si la referencia cambia. Cada comparador puede llevar su propia histéresis, que aquí importa todavía más: la señal pasa cerca de dos umbrales.

## En la mesa

Monta un interruptor crepuscular: la LDR de 5 V al nodo `in` y 10 kΩ de `in` a masa (con más luz, la LDR baja y `in` sube), el MCP6002 a 5 V (USB) con el Schmitt de arriba (R1 = 120 kΩ, R2 = 100 kΩ, R3 = 1 MΩ) y 100 nF de desacoplo. La salida del MCP6002 a la puerta de un BS170, y en su drenador un LED rojo con 330 Ω a 5 V; así el LED no carga la salida del operacional y no mueve los umbrales. De noche (`in` bajo) la salida está alta y el LED, encendido.

Lo esperado, de los cálculos de arriba y con resistencias del 5 % en el peor caso:

```python
import itertools
casos = [(umbral(120e3 * a, 100e3 * b, 1e6 * c, 4.975), umbral(120e3 * a, 100e3 * b, 1e6 * c, 0.025))
         for a, b, c in itertools.product((0.95, 1.05), repeat=3)]
print(round(min(x for x, _ in casos), 2), round(max(x for x, _ in casos), 2))  # => 2.29 2.54
print(round(min(y for _, y in casos), 2), round(max(y for _, y in casos), 2))  # => 2.03 2.28
print(round(min(x - y for x, y in casos), 3), round(max(x - y for x, y in casos), 3))  # => 0.233 0.281

def lux(v, r_fija=10e3, r10=12.6e3, gamma=0.7):
    """Luz que da la tensión v en el divisor, con la ley de la LDR de Circuitos."""
    r_ldr = r_fija * (5.0 - v) / v
    return 10 * (r_ldr / r10) ** (-1 / gamma)
print(round(lux(alto), 1), round(lux(bajo), 1))  # => 12.6 9.4
```

Umbral superior de 2,41 V (entre 2,29 y 2,54 V según las tolerancias) y umbral inferior de 2,16 V (entre 2,03 y 2,28 V); la histéresis, mucho más estable, entre 0,23 y 0,28 V. Mídelo con el multímetro en `in` mientras tapas la LDR poco a poco con la mano: anota la tensión justo cuando el LED se enciende y cuando se apaga. Con la LDR del proyecto 12 de *Circuitos* (unos 12,6 kΩ a 10 lux, con mucha dispersión entre ejemplares), esos umbrales corresponden a unos 12,6 y 9,4 lux: un anochecer avanzado, con márgenes muy anchos por la LDR.

## Avería

Tu interruptor crepuscular funciona de día y de noche, pero al anochecer, en la habitación con la lámpara del techo encendida, el LED parpadea durante unos segundos antes de quedarse fijo. Con el osciloscopio en `in`, ves una continua de unos 2,3 V con un rizado de unos 50 mV de pico a pico a 100 Hz. Al revisar el montaje, encuentras que R3 es de 10 MΩ: te equivocaste de color en la tercera banda.

<details class="ej" markdown="1">
<summary>¿Por qué parpadea y qué cambias?</summary>

El parpadeo solo aparece al anochecer, que es cuando la tensión pasa cerca de los umbrales, y a la frecuencia de la luz de la lámpara: es el rebote de una señal ruidosa sobre un umbral sin histéresis suficiente. Con R3 = 10 MΩ, la histéresis cae a unos 27 mV (diez veces menos: la banda es casi proporcional a 1/R3 cuando R3 es mucho mayor que R1‖R2), menos que los 50 mV de pico a pico del rizado de 100 Hz que la LDR recibe de la lámpara, cuya luz oscila al doble de la frecuencia de la red. Cada vez que el rizado cruza la banda, la salida cambia: el LED parpadea a 100 Hz, que el ojo ve como un temblor, mientras la luz ambiente atraviesa la franja.

Arreglo: R3 = 1 MΩ (256 mV de histéresis, cinco veces el rizado). Si además quieres que no reaccione a una sombra pasajera, filtra la entrada: un condensador de 10 µF de `in` a masa forma con la LDR y los 10 kΩ un paso bajo de décimas de segundo, que se come el rizado de 100 Hz.
</details>

## Resumen

- Un operacional sin realimentación compara, pero mal: limitado por el ***slew rate***, la **recuperación de la saturación** (que el modelo del libro no simula) y unos niveles de salida que no siempre encajan con la lógica.
- Un **comparador** como el LM393 está hecho para trabajar saturado: 1,3 µs de respuesta típica con 5 mV de sobreexcitación, y salida de **colector abierto** que necesita *pull-up* y adapta niveles sola.
- La **histéresis** se crea con **realimentación positiva**: dos umbrales que se calculan por superposición. La banda tiene que superar el ruido de pico a pico más el offset.
- Sin histéresis, una señal lenta con ruido produce **rebotes**: en la simulación, 19 cambios frente a 1.
- Un Schmitt tiene dos estados estables: al arrancar puede estar en cualquiera.
- El **comparador de ventana** detecta si una tensión está entre dos límites con dos comparadores y un «Y» cableado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un comparador como el LM393 no se puede usar como amplificador con realimentación negativa, si por dentro es parecido a un operacional?</summary>

Porque no tiene compensación interna: su ganancia en lazo abierto no cae a 20 dB por década desde pocos hercios, así que con realimentación negativa la fase de la ganancia de lazo pasa de −180° con |T| > 1 y oscila (capítulo 18). Precisamente quitar esa compensación es lo que lo hace rápido: no hay un condensador que cargar al cambiar de estado, y la salida no está pensada para quedarse en zona lineal. Y al revés, un operacional sirve de comparador, pero lento.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña un Schmitt inversor con MCP6002 a 5 V con umbrales cerca de 3,0 y 2,0 V. Usa R2 = 100 kΩ y busca R1 y R3.</summary>

Con la salida en los raíles (aproximando 0 y 5 V), el centro de la banda lo fija el divisor y la anchura, R3. Por superposición, la banda vale aproximadamente 5 V · (R1‖R2)/(R3 + R1‖R2), y el centro, cerca del divisor R1-R2 con R3 en paralelo con uno u otro. Probando con la función `umbral` de arriba: R1 = 100 kΩ, R2 = 100 kΩ y R3 = 200 kΩ dan 3,0 y 2,0 V justos (5·66,7/(100 + 66,7) = 2,0 V con la salida a 0 y su simétrico con la salida a 5 V). Con los 25 mV de la salida, salen unos milivoltios hacia dentro. En la mesa, con el 5 %, espera varias decenas de milivoltios de dispersión en cada umbral.
</details>

<details class="ej" markdown="1">
<summary>3. El cargador de una batería de plomo de 12 V debe desconectar a 14,4 V y volver a conectar a 13,2 V. Una IA propone un comparador con un divisor de la batería y una referencia de 2,5 V, sin realimentación positiva, y «el firmware se encarga del resto». ¿Qué puede fallar?</summary>

Sin histéresis, en cuanto el cargador desconecta, la tensión de la batería cae unas décimas (deja de pasar la corriente de carga por su resistencia interna), cruza otra vez el umbral y el cargador vuelve a conectar: un relé o un MOSFET conmutando sin parar alrededor de 14,4 V. La banda de 1,2 V que pide el enunciado es exactamente la histéresis que falta. Se puede hacer con realimentación positiva en el comparador (y entonces funciona aunque el microcontrolador se cuelgue) o en el firmware con una máquina de estados con dos umbrales, como el termostato del capítulo 18 de *Electrónica digital*; lo que no vale es un único umbral en ninguno de los dos sitios.
</details>
