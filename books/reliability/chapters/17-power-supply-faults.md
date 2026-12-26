# Fuentes de alimentación

Cuando un aparato «no hace nada», la mitad de las veces el culpable es su alimentación. Es la parte que más energía mueve, la que más se calienta, la que lleva los condensadores electrolíticos que envejecen y la primera que recibe los golpes de fuera: un cargador equivocado, un cortocircuito en la carga, un pico al enchufar. Y es también la parte que, si falla a medias, hace que todo lo demás falle de formas raras: un microcontrolador que se reinicia, un audio con zumbido, un motor que pierde fuerza. Por eso, en el método del capítulo 12, la alimentación se mide **antes que nada**.

Este capítulo recorre los fallos típicos de los convertidores CC-CC y de la salida de los adaptadores: el condensador de salida que se seca (y cómo cambia el rizado y el lazo de control), el regulador lineal que se protege por temperatura, el diodo en cortocircuito, la fuente que arranca «a hipos» y el adaptador USB que no da lo que debería. Cada uno con su física, su síntoma, la medida que lo confirma y la reparación. Los convertidores son el buck de referencia de *Electrónica de potencia* (capítulos 12, 14 y 19) y la placa del buck de *Diseño de placas* (capítulo 11). El lado de red de un adaptador se queda en teoría, como en el capítulo 27 de *Potencia*: veremos qué se nota desde fuera y por qué no se abre.

## Cinco síntomas, cinco familias de causas

Una fuente solo puede hacer cinco cosas mal, y cada una apunta a un grupo de causas distinto. Separarlas al principio ahorra horas:

1. **No sale nada.** Fusible abierto, entrada sin tensión, un cortocircuito que dispara la protección, el controlador sin arrancar (le falta su alimentación o su habilitación).
2. **Sale menos de lo debido, y baja más con carga.** Un regulador en limitación de corriente o en protección térmica, una entrada que se hunde (cable largo, adaptador flojo), una caída en un diodo o un MOSFET que se ha degradado.
3. **Sale el valor medio correcto, pero sucio.** Rizado excesivo (condensador de salida con ESR alta) o una oscilación del lazo de control. El multímetro no lo ve: promedia.
4. **Sale, se corta y vuelve a salir.** Una protección que rearranca: por corriente (el **hipo**, cada pocos milisegundos) o por temperatura (cada pocos segundos).
5. **Sale bien en la mesa y falla en el aparato.** La carga real pide algo que la de prueba no pedía: un pico de arranque, una capacidad grande, una corriente que la fuente no puede dar.

El orden de las medidas sale de esa lista: primero la tensión de entrada y la de salida en reposo, con el multímetro; después la salida **con la carga real**, también con el multímetro; después el osciloscopio en la salida, en alterna, para ver lo que el multímetro esconde; y por último la temperatura de los componentes, con el dedo prudente, una cámara térmica o espray de frío (capítulo 13).

![Escalera de diagnóstico de una fuente de alimentación. Arriba, el síntoma: el aparato no funciona o funciona mal, y se sospecha de la alimentación. Primer peldaño: ¿llega tensión a la entrada? Se mide con el multímetro en el conector; si no llega, la avería está antes: el adaptador, el cable o el fusible. Segundo peldaño: ¿la salida en vacío es correcta? Si no lo es, se sospecha del regulador, el diodo o el MOSFET, y de un cortocircuito en la carga, que se busca con la fuente con límite de corriente. Tercer peldaño: ¿la salida cae con la carga real? Si cae, se mira si está en limitación de corriente o en protección térmica, o si la entrada se hunde. Cuarto peldaño: ¿hay rizado u oscilación en el osciloscopio? Si los hay, se mide la ESR del condensador de salida y se mira si el lazo oscila. Quinto peldaño: ¿la salida se corta y vuelve? Si se corta cada pocos milisegundos es el hipo de la protección de corriente; si es cada varios segundos, la protección térmica. Si nada de eso aparece, la fuente está sana y la avería está en la carga.](figures/17-supply-ladder.svg "La escalera de una fuente: cada peldaño es una medida, de la más barata a la más fina")

## El condensador de salida que se seca

Un electrolítico de aluminio guarda su carga entre una lámina de aluminio oxidado y un electrolito líquido que empapa un papel. Ese electrolito se evapora poco a poco a través del tapón de goma, más deprisa cuanto más caliente está, y con él se va el contacto entre el papel y el óxido. El capítulo 3 cuenta el mecanismo y el 4 la regla de Arrhenius que lo acelera con la temperatura; aquí interesan las dos consecuencias eléctricas, que avanzan juntas: **la ESR sube y la capacidad baja**. Las hojas de datos de los fabricantes definen el final de la vida justamente así, como una caída de capacidad y una subida del factor de pérdidas por encima de ciertos límites, no como «se rompe».

En un convertidor conmutado, cada una de las dos tiene un síntoma distinto.

### La ESR alta: el rizado crece

El condensador de salida de un buck recibe la parte alterna de la corriente de la bobina: un triángulo de 0,30 A de pico a pico en el buck de referencia (capítulo 12 de *Potencia*). Ese triángulo, al pasar por la ESR, se convierte directamente en tensión; al pasar por la capacidad, en un rizado mucho menor, porque la capacidad lo integra. Las dos contribuciones, con los valores del buck de referencia:

```python
import math

DI = 0.30          # rizado de corriente de la bobina, A pico a pico
F = 100e3          # frecuencia de conmutación

def rizado_esr(esr, di=DI):
    return di * esr

def rizado_c(c, di=DI, f=F):
    return di / (8 * f * c)

print(round(rizado_c(100e-6) * 1000, 2))  # => 3.75
for esr in (0.024, 0.13, 0.5, 1.0):
    print(esr, round(rizado_esr(esr) * 1000))
```

```text
0.024 7
0.13 39
0.5 150
1.0 300
```

La parte capacitiva, 3,75 mV, es pequeña con cualquier ESR realista. La resistiva manda: 7 mV con los 24 mΩ del polímero OS-CON de la placa del buck, 39 mV con los 130 mΩ que da Panasonic para un electrolítico FR de 100 µF nuevo a 20 °C (capítulo 14 de *Potencia*), y 300 mV si la ESR ha llegado a 1 Ω. La capacidad puede haber caído a la mitad y el rizado apenas lo nota; la ESR multiplicada por ocho lo multiplica por ocho.

La **forma** del rizado delata cuál de las dos manda, y eso se ve en el osciloscopio sin desoldar nada. Cuando manda la capacidad, la tensión es la integral de un triángulo: arcos de parábola, redondeados, con los máximos desplazados un cuarto de periodo respecto a los picos de corriente. Cuando manda la ESR, la tensión **copia** el triángulo de la corriente: rectas, picos afilados y en fase con los cambios del nodo de conmutación. Un rizado triangular y grande en la salida de un buck es la firma de una ESR alta.

![Dos gráficas del rizado de salida de un buck a lo largo de dos periodos de conmutación de 10 µs, con la misma corriente triangular de 0,30 A pico a pico en el condensador. Arriba, un condensador sano de 100 µF con 24 mΩ de ESR: el rizado es de unos 7 mV pico a pico, con forma redondeada, mezcla de parábola y triángulo. Abajo, el mismo condensador envejecido, con 1 Ω de ESR: el rizado es un triángulo de unos 300 mV pico a pico, con los vértices en los instantes en que el MOSFET se enciende y se apaga, a los 4,3 µs y a los 10 µs de cada periodo. Las escalas verticales son distintas: marcas cada 3 mV arriba y cada 90 mV abajo.](figures/17-ripple-shapes.svg "El rizado delata al condensador: redondeado cuando manda la capacidad, triangular cuando manda la ESR")

Lo comprueba la simulación de la placa del buck de *Diseño de placas*, que funciona en lazo abierto (el ciclo de trabajo lo fija el PWM de fuera). Los modelos son los de *Potencia*, en el mismo bloque de siempre:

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
Placa del buck en lazo abierto: condensador de salida sano y envejecido
.include potencia.lib
Vin vin 0 12
Cin vin 0 22u
Vg g 0 PULSE(12 0 0 20n 20n 4.3u 10u)
M1 sw g vin vin MIRF9540N
D1 0 sw DSS34
L1 sw l 100u
RL1 l sal 50m
C4 sal c 100u
RC4 c 0 24m
Rcarga sal 0 5
.control
tran 20n 8m 0 20n uic
meas tran vsal avg v(sal) from=7m to=8m
meas tran rizado pp v(sal) from=7.9m to=8m
print vsal  $ => 4,90 V
print rizado  $ => 7,3 mV ±5 %
alter RC4 1.024
tran 20n 8m 0 20n uic
meas tran vsal2 avg v(sal) from=7m to=8m
meas tran rizado2 pp v(sal) from=7.9m to=8m
print vsal2  $ => 4,90 V
print rizado2  $ => 256 mV ±3 %
.endc
.end
```

La media no se mueve, 4,90 V en los dos casos: el multímetro no ve la diferencia. El rizado pasa de 7,3 mV a 256 mV. No llega a los 300 mV de la cuenta porque la carga de 5 Ω está en paralelo con la ESR de 1 Ω y se lleva parte de la corriente alterna: `0,30 · (1 ‖ 5) = 0,25 V`. Un cuarto de voltio de rizado en una salida de 5 V es un 5 %: un microcontrolador lo aguanta, un ADC lo nota, un amplificador de audio lo convierte en un pitido.

La ESR alta tiene un segundo efecto, que se alimenta a sí mismo: el condensador **disipa** `I_rms² · ESR`. Con el triángulo de 0,30 A (unos 87 mA eficaces) y 1 Ω, son 7,5 mW, nada. Pero en el condensador de entrada, que recibe pulsos de un amperio, o en una fuente de más corriente, el calor sube la temperatura interna, la temperatura acelera la evaporación, la evaporación sube la ESR. Es la razón de que un electrolítico seco acabe hinchado: la cabeza tiene unas hendiduras que se abren por la presión del gas para que no reviente.

### El lazo de control: lo que cambia y lo que no

En una fuente con regulación (el buck en modo tensión del capítulo 19 de *Potencia*, con su compensador tipo III), el condensador de salida es parte del lazo: su capacidad y la bobina ponen el doble polo, y la ESR pone un cero en `1/(2π·ESR·C)`. El compensador se diseñó para unos valores concretos (100 µF y 50 mΩ) y el envejecimiento los mueve. ¿Hacia dónde se va el margen de fase? Con el modelo promediado y el compensador de *Potencia*, que se escribe en su propio archivo:

```spice
* archivo: lazo.lib
* Amplificador de error: 80 dB, GBW de 1 MHz, salida de 0,02 a 4,98 V.
.subckt AE inp inn out
G1 0 n1 inp inn 1m
R1 n1 0 10meg
C1 n1 0 159p
Bo out 0 V=max(0.02, min(4.98, v(n1)))
.ends AE
* Compensador tipo III entre la salida (sal), la entrada inversora (fb) y vc.
.subckt TIPO3 sal fb vc
R1 sal fb 10k
Rb fb 0 10k
R3 sal n3 470
C3 n3 fb 10n
R2 fb n2 4.7k
C1 n2 vc 22n
C2 fb vc 680p
.ends TIPO3
```

```spice
Margen de fase del buck en modo tension al envejecer el condensador
.include lazo.lib
Vin in 0 12
Vref ref 0 2.5
XA ref fb vc AE
Bd d 0 V=min(max(v(vc), 0), 0.9)
Bsw sw 0 V=v(d)*(v(in)-0.093*i(Vs)) - (1-v(d))*(0.317+0.053*i(Vs))
Vs sw s1 0
L1 s1 x 100u
RL x out 50m
C1 out c 100u
Resr c 0 50m
Rload out 0 5
Vinj top out dc 0 ac 1
XC top fb vc TIPO3
.control
foreach e 50m 500m 1
  alter Resr resistance=$e
  ac dec 200 10 1meg
  let t = -v(out)/v(top)
  let tdb = vdb(t)
  let fase = 180/pi*cph(t)
  meas ac fc when tdb=0 fall=last
  meas ac pfc find fase at=fc
  let const.fc_$e = fc
  let const.mf_$e = 180 + pfc
end
print const.fc_50m  $ => 9,75 kHz
print const.mf_50m  $ => 64,0
print const.fc_500m  $ => 48,0 kHz
print const.mf_500m  $ => 58,3
print const.fc_1  $ => 69,5 kHz
print const.mf_1  $ => 41,5
alter Resr resistance=50m
foreach c 50u 20u 10u
  alter C1 capacitance=$c
  ac dec 200 10 1meg
  let t = -v(out)/v(top)
  let tdb = vdb(t)
  let fase = 180/pi*cph(t)
  meas ac fc when tdb=0 fall=last
  meas ac pfc find fase at=fc
  let const.mfc_$c = 180 + pfc
end
print const.mfc_50u  $ => 47,5
print const.mfc_20u  $ => 13,3
print const.mfc_10u  $ => -9,3 ±0,5
.endc
.end
```

El resultado tiene dos caras, y conviene no simplificarlo:

- **Si sube la ESR** (el electrolítico que se seca), el cero baja de 31,8 kHz a 3,2 kHz (con 0,5 Ω) y a 1,6 kHz (con 1 Ω), por debajo del cruce. La planta deja de caer y el cruce **sube**: de 9,75 kHz a 48 y 69,5 kHz. El margen baja algo, de 64° a 41,5°, pero el lazo no oscila. Lo que pasa es otra cosa: con el cruce tan cerca de la frecuencia de conmutación, el rizado de 100 kHz atraviesa el compensador casi sin atenuar y llega a la entrada del modulador. En la simulación conmutada de esta misma fuente (no se reproduce aquí: tarda), con 1 Ω de ESR la tensión de control lleva 0,64 V de rizado sobre una rampa de 1 V, pero el ciclo de trabajo sigue siendo el mismo en cada periodo. La salida es la de antes con 0,25 V de rizado triangular: el síntoma sigue siendo el rizado.
- **Si cae la capacidad sin que suba la ESR**, el margen se hunde: 47,5° con la mitad, 13° con 20 µF, y **negativo** con 10 µF. Eso no lo hace un electrolítico al envejecer (su ESR sube a la vez), pero sí otras cosas que se ven en la mesa: un condensador de polímero o cerámico que se queda solo porque su compañero en paralelo tiene una soldadura agrietada, un cerámico de clase 2 que a su tensión de trabajo tiene la mitad de lo que dice su serigrafía (capítulo 14 de *Potencia*), y sobre todo **una reparación mal hecha**: el electrolítico hinchado sustituido por «lo que había en el cajón». Es la avería de este capítulo.

La moraleja para el reparador: el condensador de salida de una fuente regulada **no se sustituye por otro que solo coincida en capacidad y tensión**. Hay que respetar el tipo (electrolítico, polímero, cerámico) y la ESR del original, o leer en la hoja del controlador qué margen de ESR admite: la del LM2940, por ejemplo, exige entre 0,1 y 1 Ω (capítulo 5 de *Potencia*).

### Confirmarlo y repararlo

Tres medidas, de menos a más invasiva:

1. **El rizado en el osciloscopio**, con la carga real, la sonda en alterna, el ancho de banda limitado a 20 MHz y el muelle de masa pegado al condensador (la pinza larga recoge los flancos del nodo de conmutación y enseña picos que no están en el circuito). Rizado grande y triangular: ESR.
2. **La ESR en placa**, con un medidor de ESR (capítulo 13). Mide con una alterna de unos 100 kHz y tan poca amplitud que no polariza los semiconductores de alrededor, así que se puede hacer sin desoldar. Se compara con la hoja de datos del condensador (su impedancia a 100 kHz) o con una placa gemela; diez veces más que el valor de la hoja es un condensador muerto.
3. **La inspección**: cabeza abombada, goma del fondo empujada hacia fuera, un residuo marrón seco junto a las patas (electrolito que se ha salido). Un condensador hinchado está muerto aunque mida bien hoy.

La reparación es cambiarlo por uno **igual o mejor en todo**: misma capacidad, igual o más tensión, misma familia (baja ESR para conmutadas), igual o mejor temperatura y vida, el mismo tamaño para que quepa. «Mejor» tiene un límite: una ESR diez veces menor puede quitarle al lazo el cero con el que contaba. Y antes de soldar el nuevo, conviene preguntarse por qué murió el viejo: si estaba pegado a un disipador o a un diodo caliente, el nuevo morirá igual de deprisa (capítulo 4).

## El regulador lineal que se apaga solo

Un regulador lineal (capítulo 5 de *Potencia*) convierte en calor la diferencia de tensión por la corriente: `P = (Vent − Vsal) · I`. Todos los integrados llevan una **protección térmica**: un sensor junto al transistor de paso que lo apaga cuando la unión pasa de unos 150 °C (el LM7805, por ejemplo), para que el silicio no se destruya. Esa protección convierte una avería de diseño (o de uso: un adaptador de más tensión, una carga que pide más) en un síntoma muy característico: **la salida funciona un rato y luego se va**.

Según el chip, la protección actúa de dos maneras. Unos cortan y rearrancan con histéresis: la salida se apaga, el chip se enfría unos grados y vuelve a encender, en ciclos de segundos. Otros reducen la corriente lo justo para quedarse en el límite: la salida cae y se queda baja mientras dure la sobrecarga. Las hojas de datos describen cuál es el suyo, y a veces ni eso.

El ciclo de los primeros sale de un modelo térmico de dos nudos (capítulo 2 de *Potencia*): la unión, con poca masa, unida por `R_jc` a la cápsula, con mucha más, que se enfría al ambiente por `R_ca`. Para un TO-220 sin disipador, la resistencia total de la unión al ambiente es del orden de 60 °C/W (la hoja del IRF9540N da 62 °C/W para su TO-220; la de tu regulador da la suya). Las capacidades térmicas del modelo son ilustrativas, del orden de las de una cápsula TO-220, y la histéresis, de 150 a 130 °C, también:

```python
def regulador(p, t_amb=25.0, r_jc=3.0, r_ca=59.0, c_j=0.05, c_c=1.5,
              corte=150.0, vuelve=130.0, t_fin=600.0, dt=0.01):
    """Instantes (s) en que la protección térmica corta o rearranca, con p vatios."""
    tj = tc = t_amb
    activo, cambios, t = True, [], 0.0
    while t < t_fin:
        q = p if activo else 0.0
        tj += dt * (q - (tj - tc) / r_jc) / c_j
        tc += dt * ((tj - tc) / r_jc - (tc - t_amb) / r_ca) / c_c
        if activo and tj >= corte:
            activo = False
            cambios.append(round(t, 1))
        elif not activo and tj <= vuelve:
            activo = True
            cambios.append(round(t, 1))
        t += dt
    return cambios

p = (12 - 5) * 0.5                 # 12 V a 5 V con medio amperio
ciclos = regulador(p)
print(p, ciclos[0])  # => 3.5 74.1
print([round(b - a, 1) for a, b in zip(ciclos[-3:], ciclos[-2:])])  # => [8.4, 9.6]
print(regulador(1.0))  # => []
```

Con 3,5 W, el regulador aguanta 74 s (lo que tarda en calentarse la cápsula) y luego entra en un ciclo de unos 8 s apagado y 10 s encendido. Con 1 W, la unión se queda en `25 + 62 = 87 °C` y no se protege nunca. Esa secuencia es la huella del fallo: el aparato funciona al encender, falla al cabo de un minuto o dos y luego va y viene cada pocos segundos; si lo dejas enfriar, vuelve a funcionar un minuto entero.

Cómo se confirma:

- **La tensión de salida con el multímetro**, durante varios minutos y con la carga real: cae o va y viene.
- **La cuenta de potencia**, que se hace con dos medidas y una multiplicación: tensión de entrada menos tensión de salida, por la corriente de la carga. Si sale más de un vatio en un TO-220 sin disipador, o más de unas décimas en un SOT-223 sobre poco cobre, no hace falta buscar más.
- **El frío**: una ráfaga de espray de frío (capítulo 13) sobre el regulador cuando la salida se ha ido la devuelve al instante. El calor de una pistola de aire a baja temperatura la quita antes.

Las causas, por orden de probabilidad en un aparato que antes funcionaba: un **adaptador de más tensión** que el original (12 V en lugar de 9 V suben la disipación un 75 % con un regulador de 5 V: `7/4`); una **carga que consume más** porque algo se ha degradado en ella (un motor con los rodamientos duros, capítulo 19; un condensador cerámico con fugas); un **disipador suelto** o sin pasta térmica después de una reparación; o un regulador **que oscila** (capítulo 5 de *Potencia*), que disipa de más sin que la carga pida nada. Las tres primeras se arreglan con el adaptador correcto, encontrando la carga que consume de más o devolviendo el disipador a su sitio. La cuarta, con el condensador de salida que pide la hoja.

## El diodo en cortocircuito

El diodo de un buck no síncrono (el SS34 de la placa del buck) recibe en cada periodo la tensión de entrada en inverso y, durante el resto, toda la corriente de la bobina. Cuando muere, casi siempre lo hace **en cortocircuito**: la unión se funde en un punto caliente y queda como un trozo de metal. Las causas habituales son un pico de tensión inversa por encima de su máximo (un adaptador defectuoso, un transitorio al conectar en caliente), un exceso de corriente media o una **fuga térmica** propia de los Schottky: su corriente inversa crece muy deprisa con la temperatura. La hoja del SS34 (onsemi, citada en el capítulo 14 de *Potencia*) da 0,5 mA como máximo a 25 °C y 20 mA a 100 °C con su tensión nominal, cuarenta veces más:

```python
i25, i100 = 0.5e-3, 20e-3
factor = i100 / i25
grados_por_duplicar = 75 / math.log2(factor)
print(round(factor), round(grados_por_duplicar, 1))  # => 40 14.1
```

La fuga se duplica cada 14 °C. Si el diodo está mal refrigerado (sin la isla de cobre que pide la hoja, capítulo 19 de *Diseño de placas*), la potencia de la fuga lo calienta, el calor sube la fuga y el ciclo se cierra sobre sí mismo. Un Schottky que se calienta **en reposo**, con el convertidor sin carga, está en ese camino.

Con el diodo en cortocircuito, el nodo de conmutación queda pegado a masa. Cada vez que el MOSFET conduce, cortocircuita la entrada a través del diodo, y lo que pase depende de lo que haya delante: si la fuente de entrada limita, la tensión se hunde y no sale nada; si no limita, el MOSFET muere también, normalmente en cortocircuito, y entonces la entrada queda unida a masa directamente. En la mesa se ve como una fuente con límite que entra en corriente constante en cuanto la conectas, con la tensión de entrada en unos cientos de milivoltios.

La medida es la del capítulo 15, con su trampa: en placa, la prueba de diodo del multímetro entre los extremos del diodo ve en paralelo la bobina y la carga. La bobina, de 100 µH y 50 mΩ, une el cátodo con la salida; si la salida tiene una carga o un consumidor conectado, el multímetro mide el diodo en paralelo con todo eso. Un diodo sano da unos 0,2–0,3 V en directo y nada en inverso; uno en cortocircuito, unos pocos milivoltios **en los dos sentidos**. Si la lectura es dudosa, se levanta una pata del diodo y se mide suelto. Y antes de soldar el diodo nuevo, se mide el MOSFET: si murió con él, el diodo nuevo morirá en el primer periodo.

Para localizar un cortocircuito en una placa más grande, donde no sabes qué componente es, sirven las técnicas del capítulo 24 de *Diseño de placas*: la fuente con límite a baja tensión inyectando la corriente y la caída de tensión en el cobre para seguir el camino, o la cámara térmica para ver qué se calienta.

## El arranque a hipos

Muchos controladores de fuentes conmutadas tienen una protección de sobrecorriente con **reintento**: si la corriente se queda en el límite más de cierto tiempo, el controlador se apaga, espera y vuelve a arrancar con su arranque suave. Si la causa sigue ahí, se repite. Es el **hipo** (*hiccup*): la salida da pulsos cortos separados por silencios, y la fuente, en vez de quemarse, disipa en promedio muy poco porque pasa casi todo el tiempo apagada. Se oye como un tic-tac en la bobina, y un LED de la salida parpadea débilmente.

Las causas típicas son tres: un **cortocircuito en la carga**, una carga que pide más corriente que el límite (un motor bloqueado) y una menos evidente, la **capacidad de carga excesiva**. Durante el arranque suave, la tensión de salida sube en una rampa de unos milisegundos, y para cargar un condensador C con una rampa de pendiente `dV/dt` hace falta una corriente `C · dV/dt`. Si alguien añade un condensador grande en la salida «para filtrar mejor», o la carga tiene mucha capacidad en su entrada, esa corriente supera el límite, la fuente pasa el arranque entero en limitación y la protección la toma por un cortocircuito.

Un modelo sencillo lo enseña. La fuente sigue una consigna que sube de 0 a 5 V en 2 ms, con su corriente limitada a 1,5 A; si pasa más de 1 ms seguido en el límite, se apaga 20 ms y vuelve a empezar. Son valores ilustrativos, del orden de los de muchos controladores; la hoja del tuyo da los suyos:

```python
def arrancar(c, r, i_lim=1.5, t_ss=2e-3, t_fallo=1e-3, t_espera=20e-3, t_fin=60e-3, dt=1e-6):
    """Tensión final y número de reintentos de una fuente con hipo, carga r y capacidad c."""
    v, t, t_inicio, t_en_limite, reintentos = 0.0, 0.0, 0.0, 0.0, 0
    while t < t_fin:
        i = 0.0
        if t >= t_inicio:
            ref = 5.0 * min(1.0, (t - t_inicio) / t_ss)
            i = min(max(v / r + c * (ref - v) / dt, 0.0), i_lim)
            t_en_limite = t_en_limite + dt if i == i_lim else 0.0
            if t_en_limite > t_fallo:            # demasiado tiempo en el límite: hipo
                t_inicio, t_en_limite = t + t_espera, 0.0
                reintentos += 1
        v = max(v + (i - v / r) * dt / c, 0.0)
        t += dt
    return round(v, 2), reintentos

print(arrancar(100e-6, 5))  # => (5.0, 0)
print(arrancar(470e-6, 5))  # => (0.01, 3)
print(arrancar(100e-6, 0.2))  # => (0.0, 3)
print(round(470e-6 * 5 / 2e-3 + 5 / 5, 3))  # => 2.175
```

Con 100 µF y la carga de 1 A, la fuente arranca sin problemas. Con 470 µF, la rampa pide `470 µF · 2,5 V/ms ≈ 1,18 A` para el condensador más la corriente de la carga, que crece con la tensión: al final de la rampa harían falta 2,175 A, más que el límite. La fuente no llega nunca a 5 V: hace tres intentos en 60 ms y sigue así indefinidamente. El cortocircuito de 0,2 Ω da el mismo síntoma desde fuera.

![Gráfica de la tensión de salida de una fuente durante 60 ms, con dos curvas. La primera, con 100 µF de salida y 1 A de carga, sube en rampa de 0 a 5 V en los primeros 2 ms y se queda en 5 V. La segunda, con 470 µF, sube más despacio porque la corriente está limitada a 1,5 A, llega a unos 3,7 V, cae hacia cero al apagarse la fuente (el condensador se descarga en la carga en unos milisegundos) y repite el intento a los 21 ms y a los 42 ms: tres dientes iguales separados por silencios de 20 ms.](figures/17-hiccup.svg "El hipo: con demasiada capacidad en la salida, cada arranque suave acaba en el límite de corriente y la fuente vuelve a empezar")

Cómo se distingue en la mesa:

- **El osciloscopio en la salida**, en continua y con una base de tiempos de 10 ms por división: dientes repetidos. El periodo es el de reintento del controlador, de milisegundos a decenas de milisegundos; el de la protección térmica, de segundos.
- **Desconectar la carga**: si la fuente arranca en vacío, la culpa es de la carga (cortocircuito, consumo, capacidad). Si sigue con hipo en vacío, la avería está dentro de la fuente: su propio condensador de salida en cortocircuito, el diodo, una realimentación abierta.
- **Medir la capacidad de entrada de la carga**, si la carga es sospechosa: un capacímetro en sus bornes, sin alimentar, con los condensadores descargados.

El arreglo depende de la causa: quitar el cortocircuito, reducir la capacidad añadida o alargar el arranque suave si el controlador lo permite (muchos lo fijan con un condensador en una patilla SS: más capacidad, rampa más lenta, menos corriente de carga).

## El adaptador USB que no da lo que debería

Un adaptador USB es una fuente con un contrato: da 5 V y una corriente máxima, y con USB-C y USB Power Delivery, otras tensiones si las negocia. El capítulo 24 de *Potencia* explica el contrato (las resistencias Rp y Rd en las líneas CC, los 0,42, 0,94 y 1,69 V que anuncian cada corriente, el reparto de BC 1.2 con D+ y D− unidos). Aquí interesan los fallos, que casi nunca son del adaptador.

**El aparato no carga con un cargador USB-C, pero sí con un cable USB-A a USB-C.** Un puerto USB-C no da tensión hasta que ve una Rd de 5,1 kΩ en la línea CC: así sabe que hay un aparato conectado y no un cable suelto que pueda tocar algo. Si el aparato no tiene las dos Rd (un módulo barato que ahorró dos resistencias, o una Rd con la soldadura abierta), el adaptador USB-C no da nada; un adaptador USB-A, que da 5 V siempre, sí. Se comprueba con el multímetro en continuidad o en resistencia, sin alimentar: entre cada patilla CC del conector del aparato y masa tiene que haber 5,1 kΩ. En la placa del ATmega de *Diseño de placas* están en el esquema; si una placa no responde al cable C a C, es lo primero que se mide.

**Carga lento o se desconecta con un cable largo.** La corriente pasa dos veces por el cable, por VBUS y por la masa, y cada conductor tiene su resistencia. Los conductores de alimentación de los cables baratos son finos; con la resistencia del cobre por calibre (AWG 28: unos 0,213 Ω por metro; AWG 24: 0,084 Ω; AWG 20: 0,033 Ω, valores de las tablas de hilo de cobre a 20 °C) y unos 30 mΩ por contacto (dos por conector, ilustrativo: la hoja del conector da el suyo, capítulo 22):

```python
OHM_POR_METRO = {"AWG 28": 0.213, "AWG 24": 0.084, "AWG 20": 0.033}

def tension_en_aparato(i, metros, calibre, v_fuente=5.0, r_contacto=0.030):
    r_total = 2 * metros * OHM_POR_METRO[calibre] + 4 * r_contacto
    return round(v_fuente - i * r_total, 2)

print(tension_en_aparato(2.0, 1.0, "AWG 28"))  # => 3.91
print(tension_en_aparato(2.0, 1.0, "AWG 24"))  # => 4.42
print(tension_en_aparato(2.0, 0.3, "AWG 20"))  # => 4.72
```

Con 2 A, un metro de cable con conductores AWG 28 deja al aparato en 3,9 V: por debajo de lo que necesita su cargador para cargar a plena corriente, que detecta la caída y baja la corriente (los chips cargadores modernos tienen un lazo que reduce la corriente para no hundir la entrada). Un cable corto y grueso deja 4,7 V. Se mide con un medidor USB en línea (un pequeño voltímetro y amperímetro con un conector a cada lado) **en el extremo del aparato**, con carga: la tensión en el adaptador no dice nada del cable.

**El adaptador de 20 V da solo 5 V.** Las tensiones por encima de 5 V se negocian con mensajes digitales por la línea CC (Power Delivery). Si el aparato no habla PD, o el cable no deja pasar la corriente pedida (más de 3 A necesita un cable con un chip de identificación, el *e-marker*), el adaptador se queda en 5 V, que es lo que debe hacer. No es una avería, sino el comportamiento seguro por defecto. Los medidores USB más completos leen la negociación y dicen qué se ofreció y qué se aceptó.

## El lado de red: lo que se ve desde fuera

El adaptador en sí (el bloque que se enchufa a la pared) tiene dentro una fuente conmutada aislada: fusible, filtro, puente de diodos, un electrolítico de 400 V, un flyback con su transformador, el optoacoplador de la realimentación y los condensadores de salida (capítulo 27 de *Potencia*). En este libro **no se abre**, por las razones de ese capítulo: el electrolítico del primario guarda unos 325 V después de desenchufar, todo lo que hay antes del transformador está a potencial de red, y el aislamiento depende de distancias y cintas que una apertura puede estropear sin que se note. Un adaptador averiado se sustituye por uno homologado con las mismas características.

Pero sí se puede **diagnosticar desde fuera**, midiendo en su salida (que es baja tensión y está aislada), y saber así si la avería está en el adaptador o en el aparato:

- **Salida a cero**, con y sin carga: el fusible interno, el arranque del controlador o un cortocircuito en el secundario. Se sustituye.
- **Salida correcta en vacío que se hunde con carga**: los condensadores de salida secos o el adaptador por debajo de lo que pide el aparato (lee su etiqueta: tensión y corriente).
- **Rizado de 100 Hz en la salida con carga**, visto con el osciloscopio: el electrolítico del primario ha perdido capacidad. La tensión rectificada cae tanto entre picos de la red que, en los valles, el controlador ya no puede mantener la salida. 100 Hz (el doble de la red) es su firma.
- **Hipo con un tic-tac audible**, con o sin carga: la protección del controlador actúa, por un cortocircuito en el secundario o por condensadores de salida en cortocircuito.
- **Silbido** que cambia con la carga: a menudo es el transformador o una bobina vibrando con la conmutación en modo ráfaga, a frecuencias audibles, cuando la carga es pequeña. Molesta, pero no siempre es una avería; si es nuevo y va acompañado de calor, sí.
- **Carcasa deformada, olor a quemado, calor excesivo, cable con el aislamiento roto**: se desenchufa y no se vuelve a usar.

Las medidas en la salida se hacen con una carga conocida (una resistencia de potencia adecuada, como las de la sección siguiente) y el aparato desconectado, para no confundir sus fallos con los del adaptador.

## En la mesa

Vas a ver los dos síntomas del condensador envejecido en la placa del buck de *Diseño de placas* (capítulo 11), funcionando en lazo abierto con el PWM al 43 % y 100 kHz del capítulo 12 de *Potencia* (un generador de funciones o el ATmega con el Timer1, `TOP = 159`). Material: la placa montada, la fuente de laboratorio a 12 V con el límite en 1 A, una carga de 5 Ω (dos resistencias de 10 Ω y 5 W en paralelo, que se calientan: móntalas al aire y no las toques), una resistencia de 1 Ω y 1 W, el osciloscopio y el multímetro.

1. Con la placa tal cual (C4, el polímero OS-CON de 100 µF), mide la salida con el multímetro y el rizado con el osciloscopio en alterna, 20 MHz de ancho de banda y el muelle de masa sobre C4 (entre TP2 y TP3).
2. Desconecta la alimentación. Desuelda una pata de C4 y suelda en serie la resistencia de 1 Ω (un electrolítico «envejecido» de laboratorio, con su ESR de 1 Ω hecha a propósito). Repite las medidas.
3. Mira la forma: con C4 directo, el rizado es pequeño y redondeado; con la resistencia, un triángulo nítido con los vértices en los flancos del nodo SW.
4. Mide la ESR de C4 suelto y de C4 con su resistencia con el medidor de ESR, si tienes uno: la diferencia es el ohmio.
5. Devuelve C4 a su sitio.

| Medida | Esperado (simulado) | Margen razonable |
|---|---|---|
| Salida media, C4 directo | 4,90 V | ±0,1 V (el ciclo de trabajo real) |
| Rizado, C4 directo | 7,3 mV pico a pico | hasta el doble (la ESR real y la sonda) |
| Salida media, con 1 Ω en serie | 4,90 V | igual que antes |
| Rizado, con 1 Ω en serie | 256 mV pico a pico, triangular | ±10 % (la tolerancia de la resistencia y de la bobina) |

La medida más instructiva es la primera fila de cada caso: el multímetro marca lo mismo con un condensador sano y con uno muerto.

## Avería

Te traen un aparato con la placa del buck en lazo cerrado (el buck en modo tensión del capítulo 19 de *Potencia*, con su compensador tipo III). Funcionaba, hasta que el condensador de salida de 100 µF se hinchó; el dueño lo cambió por «uno mejor», un cerámico de 10 µF y 16 V que tenía a mano, con 5 mΩ de ESR. Ahora el multímetro marca 5,00 V en la salida, pero el microcontrolador que alimenta se reinicia de vez en cuando y la bobina emite un pitido agudo. En el osciloscopio, la salida es una onda de casi un voltio de pico a pico a unos 20 kHz.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Una oscilación mantenida, con la media correcta, en una fuente regulada a la que se le ha cambiado el condensador de salida: el lazo se ha quedado sin margen. El compensador tipo III contaba con 100 µF (el doble polo a 1,6 kHz, donde están sus dos ceros) y con el cero de una ESR de 50 mΩ (a 31,8 kHz, donde está uno de sus polos). Con 10 µF, el doble polo sube a unos 5 kHz y su caída de 180° de fase llega donde el compensador ya no la compensa; con 5 mΩ, el cero de la ESR se va a 3,2 MHz y no ayuda. Con el modelo promediado, el margen sale negativo:

```spice
Lazo del buck con el condensador cambiado por un ceramico de 10 uF
.include lazo.lib
Vin in 0 12
Vref ref 0 2.5
XA ref fb vc AE
Bd d 0 V=min(max(v(vc), 0), 0.9)
Bsw sw 0 V=v(d)*(v(in)-0.093*i(Vs)) - (1-v(d))*(0.317+0.053*i(Vs))
Vs sw s1 0
L1 s1 x 100u
RL x out 50m
C1 out c 10u
Resr c 0 5m
Rload out 0 5
Vinj top out dc 0 ac 1
XC top fb vc TIPO3
.control
ac dec 200 10 1meg
let t = -v(out)/v(top)
let tdb = vdb(t)
let fase = 180/pi*cph(t)
meas ac fc when tdb=0 fall=last
meas ac pfc find fase at=fc
let mf = 180 + pfc
print fc  $ => 42,2 kHz
print mf  $ => -16,2 ±0,5
.endc
.end
```

Y la simulación conmutada (el mismo circuito con el MOSFET, el diodo y el modulador del capítulo 19 de *Potencia*) lo confirma con los números del osciloscopio:

```spice
Buck conmutado en lazo cerrado con un ceramico de 10 uF en la salida
.include potencia.lib
.include lazo.lib
Vin in 0 12
Cin in 0 22u
Vref ref 0 PWL(0 0 1m 2.5)
XA ref fb vc AE
Vramp ramp 0 PULSE(0 1 0 9.98u 10n 10n 10u)
Bg g 0 V=6-6*tanh(2000*(min(v(vc),0.9)-v(ramp)))
M1 sw g in in MIRF9540N
D1 0 sw DSS34
L1 sw x 100u
RL x out 50m
C1 out c 10u
Resr c 0 5m
Rload out 0 5
XC out fb vc TIPO3
.control
tran 10n 4m 0 10n uic
meas tran vavg avg v(out) from=3m to=4m
meas tran vpp pp v(out) from=3m to=4m
meas tran ta when v(out)=5 rise=1 from=3m
meas tran tb when v(out)=5 rise=5 from=3m
let fosc = 4/(tb - ta)
print vavg  $ => 5,00 V ±1 %
print vpp  $ => 0,87 V ±5 %
print fosc  $ => 21 kHz ±5 %
.endc
.end
```

0,87 V de pico a pico a 21 kHz, con la media en 5,00 V: el multímetro no se entera, el microcontrolador sí (cada valle baja a 4,6 V y se acerca al umbral de su *brown-out*), y la bobina canta porque 21 kHz está en el borde de lo audible y su núcleo vibra con la corriente que va y viene.

La reparación es poner un condensador del tipo que pide el diseño: un electrolítico de baja ESR de 100 µF (el FR de Panasonic del capítulo 14 de *Potencia* tiene 130 mΩ a 20 °C, un cero a 12 kHz que el lazo tolera; repite la primera simulación de margen con esos valores para comprobarlo) o un polímero de 100 µF. Después, la prueba que lo cierra: la salida limpia en el osciloscopio y un escalón de carga sin rizos que se apaguen despacio (capítulo 19 de *Potencia*).
</details>

## Resumen

- Una fuente falla de cinco maneras: no da nada, da poco, da sucio, se corta y vuelve, o falla solo con la carga real. Se mide en ese orden: entrada, salida en vacío, salida con carga, osciloscopio y temperatura.
- El electrolítico que se seca sube su ESR y pierde capacidad. En un buck, el rizado lo pone la ESR: 7 mV con el polímero de la placa del buck, 256 mV con 1 Ω. La media no cambia, así que el multímetro no lo ve; el osciloscopio sí, y la forma triangular delata a la ESR.
- En una fuente regulada, la ESR alta sube el cruce del lazo hacia la frecuencia de conmutación (de 9,75 a 69,5 kHz con 1 Ω) con menos margen, pero el síntoma sigue siendo el rizado. La capacidad baja sin ESR (un cerámico puesto «porque es mejor») puede dejar el lazo sin margen: con 10 µF y 5 mΩ, −16° y una oscilación de 0,87 V a 21 kHz. El condensador de salida se sustituye respetando su tipo y su ESR.
- Un regulador lineal disipa `(Vent − Vsal)·I`; si se pasa, su protección térmica lo apaga y lo rearranca en ciclos de segundos (8 y 10 s en el modelo con 3,5 W), después de un primer minuto de calentamiento. El espray de frío lo confirma.
- Un diodo de conmutación muere en cortocircuito; en placa se mide en paralelo con la bobina y la carga, y antes de cambiarlo se comprueba el MOSFET. La fuga de un Schottky se duplica cada 14 °C (SS34).
- El hipo es una protección de corriente que reintenta: dientes de milisegundos en la salida. Lo provoca un cortocircuito, una carga excesiva o demasiada capacidad en la salida (470 µF pedían 2,175 A al final de un arranque de 2 ms).
- USB-C no da tensión sin las Rd de 5,1 kΩ; un cable fino de un metro deja 3,9 V con 2 A; sin PD ni cable adecuado, un adaptador se queda en 5 V a propósito.
- Un adaptador de red no se abre: se diagnostica por su salida (cero, caída con carga, rizado de 100 Hz, hipo) y se sustituye.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En la salida de un buck ves un rizado de 120 mV pico a pico con forma de arcos redondeados, no triangular. El condensador es un electrolítico de 100 µF. ¿Es la ESR? ¿Qué más puede ser?</summary>

La forma redondeada dice que manda la parte capacitiva, no la resistiva. Con 0,30 A de rizado de corriente, 120 mV capacitivos pedirían una capacidad de `0,30 / (8 · 100 kHz · 0,12) ≈ 3 µF`: el condensador habría perdido el 97 % de su capacidad sin que su ESR subiera, lo que no hace un electrolítico al envejecer (las dos cosas avanzan juntas).

```python
print(round(0.30 / (8 * 100e3 * 0.120) * 1e6, 1))  # => 3.1
```

Lo más probable es que el condensador **no esté conectado**: una soldadura agrietada en una pata o una pista abierta. El rizado que ves lo filtran entonces la capacidad de la carga y los cerámicos pequeños que haya cerca. Se comprueba midiendo el rizado justo en las patas del condensador y en su almohadilla: si en la pata es distinto que en la almohadilla, la soldadura está abierta. Otra posibilidad: que el rizado no venga del convertidor sino de su entrada (un electrolítico de entrada seco deja pasar el rizado de un adaptador), y entonces su frecuencia no sería la de conmutación. Mide siempre la frecuencia antes de culpar a un componente.
</details>

<details class="ej" markdown="1">
<summary>2. Un aparato alimentado con un regulador de 5 V en TO-220 sin disipador funcionaba con su adaptador de 9 V y 0,5 A de consumo. El dueño perdió el adaptador y usa uno de 15 V. Calcula la temperatura de la unión en cada caso con 62 °C/W y 25 °C de ambiente, y di qué hará el aparato.</summary>

```python
for v_ent in (9, 15):
    p = (v_ent - 5) * 0.5
    print(v_ent, p, round(25 + p * 62))
```

```text
9 2.0 149
15 5.0 335
```

Con 9 V, 2 W y 149 °C: ya al borde de la protección térmica de unos 150 °C; funcionaba, pero en verano o dentro de una caja se habría protegido. Con 15 V, 5 W: la unión querría llegar a 335 °C, así que la protección actúa mucho antes, en cuanto se calienta la cápsula, y el aparato funcionará un rato corto y luego se cortará y volverá cada pocos segundos (el modelo del capítulo, con 5 W, lo calcula si cambias la potencia). No se rompe, porque la protección hace su trabajo, pero vive en el límite y el regulador envejece deprisa.

La reparación no es un disipador más grande sino el adaptador correcto, de 9 V. Y el aparato ya tenía poco margen con el original: si el diseño es tuyo, un disipador pequeño (o un regulador conmutado) habría sido buena idea desde el principio (capítulo 7).
</details>

<details class="ej" markdown="1">
<summary>3. Una tira de LED de 5 V con un controlador de 2 A arranca bien conectada a un adaptador de 5 V y 3 A, pero no con otro de 5 V y 2,4 A: este hace tic-tac y el LED de su salida parpadea. Con la tira desconectada, el de 2,4 A da 5,05 V estables. Explica qué pasa y cómo lo comprobarías sin abrir nada.</summary>

En vacío, el adaptador está sano: el problema aparece con la carga, y el tic-tac con parpadeo es el **hipo** de su protección de sobrecorriente. La tira consume 2 A en régimen, por debajo de los 2,4 A, así que la culpa es del **arranque**: la tira y su controlador tienen un condensador de entrada (a menudo cientos de microfaradios o más) que, al conectar, se carga con un pico de corriente. Si el pico supera el límite del adaptador durante más tiempo del que su protección tolera, el adaptador se apaga y reintenta, y cada reintento vuelve a encontrarse el condensador medio descargado. El de 3 A tiene más margen y pasa el pico.

Para comprobarlo sin abrir: mide con un capacímetro, sin alimentar, la capacidad entre los bornes de entrada de la tira (con sus condensadores descargados); y mira la salida del adaptador con el osciloscopio en continua, 10 ms por división, al conectar la tira: dientes repetidos confirman el hipo. Una comprobación más: conecta primero el adaptador a la tira y luego enchufa el adaptador a la red (la tensión sube con su propio arranque suave, más despacio que al conectar en caliente). Si así arranca, el problema es el pico de conexión.

La solución práctica es el adaptador de 3 A, el que pide el fabricante de la tira. Un limitador de corriente de entrada (un termistor NTC o un arranque suave en la tira) sería la solución de diseño, no la de reparación.
</details>
