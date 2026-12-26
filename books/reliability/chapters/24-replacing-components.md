# Sustituir componentes

Has encontrado el componente averiado y sabes desoldarlo sin destrozar la placa (capítulo 23). Falta lo que parece más fácil y es donde más reparaciones se estropean: **qué pones en su lugar**. El componente exacto puede estar agotado, descatalogado o costar diez veces más que hace cinco años; el «equivalente» que ofrece una tabla de cruces puede coincidir en las tres cifras de la portada y diferir en la cuarta, la que importaba; el que compraste barato puede no ser lo que dice su marcado. Y hay una trampa más sutil: un sustituto **mejor** que el original en un parámetro puede romper el circuito.

Este capítulo enseña a elegir el sustituto con la hoja de datos, partiendo de lo que el capítulo 2 de *Diseño de placas* explicó sobre leerla como un contrato. Verás por qué los parámetros que importan dependen de la **función** del componente (un MOSFET que conmuta frente a uno que trabaja en lineal; un condensador de bajo ESR frente a uno de uso general; un regulador y la ESR que necesita su condensador), con las pérdidas de tres candidatos reales calculadas en Python y la estabilidad de un regulador con cuatro condensadores distintos simulada en ngspice. Después, las **falsificaciones** (qué son, cómo se detectan y por qué ninguna prueba sola basta) y la **obsolescencia**: los avisos de cambio y de fin de vida que mandan los fabricantes, y cómo calcular cuántas piezas comprar en una última compra.

## El exacto, el equivalente y el «mejor»

El orden de preferencia es siempre el mismo:

1. **La misma referencia**, comprada a un distribuidor autorizado por el fabricante. Ojo con los sufijos: la referencia completa de un componente codifica el encapsulado, el acabado de las patillas (con plomo o sin él), el rango de temperatura, la forma de suministro (cinta, tubo, bandeja) y a veces la revisión. La tabla de pedido de la hoja (*ordering information*) dice qué significa cada letra. Un amplificador con sufijo de rango comercial (0 a 70 °C) no es el mismo componente que su versión industrial (−40 a 85 °C) aunque el resto del nombre coincida.
2. **La misma referencia de otro fabricante** (los genéricos que fabrican varios: el LM358, el 2N3904, el 1N4148). Coinciden en lo que garantiza la hoja, pero cada fabricante escribe la suya: compara las dos, porque los típicos, las curvas y algún máximo pueden variar.
3. **Un equivalente**: otro componente cuyos parámetros garantizados cubren lo que el circuito necesita. Es el caso que exige pensar, y el resto del capítulo trata de él.
4. **Un «mejor»**: un equivalente que supera al original en algo. Es el más peligroso, porque nadie desconfía de una mejora.

La pregunta que decide un equivalente no es «¿se parece al original?», sino «**¿garantiza lo que el circuito necesita?**». Para contestarla hace falta saber qué necesita el circuito de ese componente, y eso depende de lo que hace en él.

## Qué importa depende de la función

Un mismo componente puede hacer trabajos muy distintos, y cada trabajo pone en primer plano unos parámetros y deja otros en segundo. Unos cuantos ejemplos de lo que hay que comparar en la hoja según la función:

| Componente y función | Lo que hay que comparar | Lo que suele dar igual |
|---|---|---|
| MOSFET que conmuta | V_DS máxima, V_GS máxima, R_DS(on) **a la tensión de puerta que tienes**, carga de puerta Qg, encapsulado y resistencia térmica | la zona de operación segura en continua |
| MOSFET en lineal (regulador, carga electrónica) | zona de operación segura **con línea de continua**, resistencia térmica, intervalo de V_GS(th), capacidades (entran en el lazo) | R_DS(on) |
| Electrolítico en la salida de un convertidor | ESR e impedancia **a la frecuencia de conmutación**, corriente de rizado, temperatura y vida | la capacidad exacta (dentro de un margen) |
| Electrolítico de filtro de red de baja frecuencia o de reserva | capacidad, tensión, corriente de rizado a 100–120 Hz, vida | la ESR a 100 kHz |
| Condensador de salida de un regulador lineal | la **ventana de ESR** que pide la hoja del regulador, capacidad mínima | que sea «mejor» |
| Cerámico de temporización o de filtro | dieléctrico (C0G frente a X7R), variación con la tensión continua y la temperatura | la ESR |
| Diodo rectificador de red frente a Schottky | tensión inversa, corriente, tiempo de recuperación, fugas en caliente | la caída exacta |
| Resistencia de potencia o de pulso | potencia con su curva de reducción, tensión máxima, energía de pulso | la tolerancia |
| Regulador lineal | caída mínima, corriente de reposo, condensadores con los que es estable, protecciones | el encapsulado, si disipa poco |

La tabla no es completa ni puede serlo: es la costumbre de preguntar **qué hace aquí este componente** antes de abrir la hoja. Los capítulos 3, 5 y 14 de *Electrónica de potencia* explican de dónde sale cada uno de esos parámetros; aquí se trata de compararlos entre dos hojas.

## Un MOSFET que conmuta: tres candidatos para el buck

El buck de referencia (capítulo 12 de *Electrónica de potencia*, y la placa del capítulo 11 de *Diseño de placas*) lleva un IRF9540N de canal P en el lado alto, gobernado por el driver del capítulo 8 de *Potencia*, que mueve la puerta prácticamente entre la entrada (apagado) y masa (encendido): con 12 V de entrada, la puerta ve unos −12 V. Supón que el IRF9540N se ha quemado y que buscas un sustituto en un buscador paramétrico, filtrando por «canal P» y ordenando por R_DS(on). Tres candidatos, con los datos de sus hojas de Infineon:

| | IRF9540N | IRF5305 | IRLML6402 |
|---|---|---|---|
| V_DS máxima | −100 V | −55 V | −20 V |
| V_GS máxima | ±20 V | ±20 V | **±12 V** |
| R_DS(on) máxima | 0,117 Ω a −10 V | 0,060 Ω a −10 V | 0,065 Ω a −4,5 V |
| Qg máxima | 97 nC | 63 nC | 12 nC |
| V_GS(th) | −2,0 a −4,0 V | −2,0 a −4,0 V | −0,40 a −1,2 V |
| Encapsulado, R_θJA | TO-220, 62 °C/W | TO-220, 62 °C/W | SOT-23, 100 °C/W máx. |

Las fuentes: hojas de Infineon del IRF9540NPbF y del IRF5305PbF (revisión 2.1, julio de 2026) y del IRLML6402PbF (de International Rectifier, abril de 2014). Con el punto de trabajo del buck (1 A, ciclo de trabajo 0,43, rizado de 0,30 A, 100 kHz, puerta a 12 V), las dos pérdidas que se pueden comparar con datos garantizados son la de conducción, `I_rms² · R_DS(on)`, y la del driver al cargar la puerta, `Qg · V_puerta · f` (capítulo 14 de *Potencia*):

```python
from math import sqrt

CANDIDATOS = {   # V_DS, V_GS máx., R_DS(on) máx. (Ω), Qg máx. (C), R_θJA (°C/W)
    "IRF9540N": (100, 20, 0.117, 97e-9, 62),
    "IRF5305": (55, 20, 0.060, 63e-9, 62),
    "IRLML6402": (20, 12, 0.065, 12e-9, 100),
}


def perdidas(rds, qg, i=1.0, d=0.43, di=0.30, v_puerta=12.0, f=100e3):
    i_rms2 = d * (i**2 + di**2 / 12)
    return i_rms2 * rds, qg * v_puerta * f


for nombre, (_, _, rds, qg, _) in CANDIDATOS.items():
    cond, puerta = perdidas(rds, qg)
    print(f"{nombre:10} conducción {cond * 1000:5.1f} mW   puerta {puerta * 1000:5.1f} mW")
```

```text
IRF9540N   conducción  50.7 mW   puerta 116.4 mW
IRF5305    conducción  26.0 mW   puerta  75.6 mW
IRLML6402  conducción  28.2 mW   puerta  14.4 mW
```

Por pérdidas, el IRF5305 gana al original en todo: la mitad de conducción y un tercio menos de carga de puerta, en el mismo encapsulado y con la misma huella. El IRLML6402 parece todavía mejor, con una carga de puerta ocho veces menor. Y aquí es donde la búsqueda paramétrica engaña: ordena por lo que le pides y calla lo demás. Las comprobaciones que faltan son las de los **máximos absolutos** (capítulo 2 de *Diseño de placas*), con el peor caso del circuito, no el nominal:

```python
def problemas(nombre, v_entrada_max=14.0, pico=5.0):
    v_ds, v_gs, *_ = CANDIDATOS[nombre]
    fallos = []
    if v_entrada_max + pico > 0.8 * v_ds:          # derating del 80 % (capítulo 7)
        fallos.append(f"V_DS: {v_entrada_max + pico:.0f} V frente a {0.8 * v_ds:.0f} V")
    if v_entrada_max > v_gs:                       # la puerta ve toda la entrada
        fallos.append(f"V_GS: {v_entrada_max:.0f} V frente a ±{v_gs} V")
    return fallos


for nombre in CANDIDATOS:
    print(nombre, problemas(nombre))
```

```text
IRF9540N []
IRF5305 []
IRLML6402 ['V_DS: 19 V frente a 16 V', 'V_GS: 14 V frente a ±12 V']
```

Con 14 V de entrada (una fuente de 12 V con su tolerancia, o un coche) y unos voltios de pico al conmutar, el IRLML6402 queda fuera de su derating de tensión entre drenador y fuente y, sobre todo, **por encima de su V_GS máxima**: la puerta de un MOSFET es una capa de óxido de unos nanómetros, y pasarse de su tensión la perfora. Ni siquiera con 12 V justos sería un sustituto razonable: estaría en el límite absoluto, sin margen. El fallo típico es inmediato o casi (la puerta queda en corto con la fuente o con el drenador), pero también puede ser latente: un óxido dañado que aguanta días y falla después, como la ESD del capítulo 3. Por cierto, el IRLML6402 además está en SOT-23 y no cabría en la huella del TO-220; lo grave no es eso, sino que el buscador lo habría puesto el primero de la lista.

La lección es un orden de lectura: **primero los máximos absolutos contra el peor caso del circuito, después los parámetros que dan rendimiento**. Un candidato que no pasa la primera criba no merece la segunda.

![Gráfica de barras horizontales que compara los tres candidatos para el MOSFET del buck, con tres filas por cada uno y una línea vertical en el valor 1. La primera fila son sus pérdidas (conducción más driver de puerta) respecto a las del IRF9540N: el IRF9540N, 167 mW, vale 1; el IRF5305, 102 mW, un 61 %; el IRLML6402, 43 mW, un 26 %. Las otras dos filas son la tensión de drenador-fuente del circuito (19 V) respecto al 80 % de su máximo y la tensión de puerta (14 V) respecto a su máximo: el IRF9540N, 24 % y 70 %; el IRF5305, 43 % y 70 %; el IRLML6402, 119 % y 117 %, dos barras en amarillo que pasan de la línea del límite y van marcadas como fuera](figures/24-mosfet-candidates.svg "Los tres candidatos: el que menos pierde es el único que no aguanta las tensiones del circuito")

## El mismo MOSFET en lineal

Ahora el IRF9540N del regulador LDO discreto del capítulo 5 de *Electrónica de potencia*: ahí no conmuta, trabaja en **zona lineal**, como una resistencia variable que el LM358 ajusta para mantener 5 V en la salida. Las prioridades se dan la vuelta.

La R_DS(on), que era lo primero en el buck, ahora solo importa para la caída mínima del regulador. Lo que importa es lo que la tabla de la sección anterior pone en la segunda fila:

- **La zona de operación segura con línea de continua.** En lineal, el transistor disipa `(V_ent − V_sal) · I` de forma continua: con 9 V de entrada, 5 V de salida y 0,5 A, 2 W. Los MOSFET modernos de conmutación, con muchas celdas pequeñas, pueden concentrar la corriente en un punto caliente en zona lineal (capítulo 3 de *Potencia*), y por eso un sustituto para lineal tiene que tener en su hoja una SOA con **línea de continua** o, al menos, curvas que cubran ese punto. Un MOSFET más moderno «con menos R_DS(on)» suele ser peor en esto, no mejor.
- **El intervalo de la tensión umbral.** El LM358 no llega a su alimentación: según el modelo del capítulo 5 de *Potencia*, su salida se queda 1,5 V por debajo. Para **apagar** el MOSFET de canal P, la puerta tiene que subir hasta casi la fuente, y lo más que consigue el LM358 es dejar la puerta a −1,5 V de la fuente. Con el IRF9540N, cuyo umbral está entre −2 y −4 V, eso basta para cortarlo. Con un MOSFET de umbral bajo, no:

```python
V_HI_LM358 = 1.5     # la salida del LM358 se queda 1,5 V por debajo de su alimentación

UMBRALES = {"IRF9540N": (-2.0, -4.0), "IRF5305": (-2.0, -4.0), "IRLML6402": (-0.40, -1.2)}

for nombre, (vth_min, vth_max) in UMBRALES.items():
    v_gs_apagado = -V_HI_LM358
    se_apaga = abs(v_gs_apagado) < abs(vth_min)   # hasta el ejemplar de umbral más bajo
    print(nombre, "se apaga" if se_apaga else "NO se apaga del todo")
```

```text
IRF9540N se apaga
IRF5305 se apaga
IRLML6402 NO se apaga del todo
```

Con el IRLML6402 en el LDO, el amplificador no puede cerrar el transistor: con poca carga, la salida sube por encima de 5 V y el regulador deja de regular, aunque con la carga nominal parezca funcionar. Es un fallo que en la mesa, con una carga de prueba, no se ve, y que aparece cuando el aparato pasa a reposo.

- **Las capacidades**, que forman parte del lazo de control: la del IRF5305 (1200 pF de entrada típicos) se parece a la del IRF9540N (1300 pF), pero un MOSFET con el triple de capacidad bajaría el polo que forma con la salida del amplificador y movería el margen de fase. En un regulador discreto, el sustituto se comprueba con un escalón de carga y el osciloscopio, como en la sección siguiente.

El mismo nombre de componente y la misma hoja, leída con preguntas distintas según el trabajo que hace.

## Condensadores: bajo ESR, uso general y la ventana del regulador

El condensador electrolítico seco es la avería más típica de una fuente vieja (capítulo 3). Y su sustitución, la que más fallos nuevos crea, por las dos direcciones en las que se puede equivocar: poner uno de uso general donde hacía falta uno de baja impedancia, o poner uno de muy baja ESR donde el circuito necesitaba algo de ESR.

**Uso general frente a baja impedancia.** Las hojas se escriben distinto, y eso ya dice mucho. La serie UR de Nichicon, de chip y de uso general, da su pérdida como tangente de pérdidas a **120 Hz** (0,16 como máximo para 25 V), una duración de **2000 horas a 85 °C**, y nada sobre la impedancia a alta frecuencia. La serie FR-A de Panasonic, de baja impedancia (capítulo 14 de *Potencia*), da la impedancia **a 100 kHz** (0,130 Ω máximo para 100 µF y 25 V, y 0,430 Ω a −10 °C), la corriente de rizado a 100 kHz y **5000 horas a 105 °C**. La tangente de pérdidas a 120 Hz se traduce en una ESR a esa frecuencia, `tan δ / (2π·f·C)`:

```python
from math import pi


def esr_desde_tan_delta(tan_delta, c, f=120.0):
    return tan_delta / (2 * pi * f * c)


print(round(esr_desde_tan_delta(0.16, 22e-6), 1), "Ω a 120 Hz")  # => 9.6 Ω a 120 Hz
```

Un electrolítico de uso general de 22 µF y 25 V puede tener hasta 9,6 Ω de ESR a 120 Hz según su hoja. A 100 kHz tendrá bastante menos, pero **la hoja no lo garantiza**, y lo que no garantiza la hoja no existe para el diseño. En la salida de un convertidor, donde el rizado de corriente pasa por la ESR y la calienta, un condensador sin impedancia garantizada a la frecuencia de conmutación es una apuesta. Y la vida cuenta dos veces: con la regla de que la vida se duplica por cada 10 °C menos (capítulo 4 de *Potencia*, una aproximación de los fabricantes), un condensador de 2000 h a 85 °C y uno de 5000 h a 105 °C, los dos trabajando a 65 °C:

```python
def vida_horas(vida_nominal, t_nominal, t_trabajo):
    return vida_nominal * 2 ** ((t_nominal - t_trabajo) / 10)


print(round(vida_horas(2000, 85, 65)), round(vida_horas(5000, 105, 65)))  # => 8000 80000
print(round(vida_horas(2000, 85, 65) / 8760, 1), "años encendido")  # => 0.9 años encendido
```

Ocho mil horas frente a ochenta mil: menos de un año encendido frente a nueve. Ponerle a una fuente que va a estar siempre encendida un electrolítico de 85 °C de uso general «porque tiene la misma capacidad y la misma tensión» es programar la siguiente avería.

**La ventana de ESR de un regulador.** El caso contrario lo explicó el capítulo 5 de *Potencia*: un regulador LDO con transistor de paso de canal P tiene una salida de alta impedancia que, con el condensador, forma un polo bajo; la ESR del condensador pone un cero que devuelve la fase. La hoja del LM2940 exige en la salida al menos 22 µF con una ESR **entre 0,1 y 1 Ω**, y avisa de que la ESR de un electrolítico de aluminio se multiplica por unas 30 al bajar de 25 a −40 °C. Hay una ventana, y se puede salir de ella por los dos lados.

Con el LDO discreto del capítulo 5 de *Potencia* (los mismos modelos, copiados de sus bloques `potencia.lib` y `lm358.lib`), un escalón de carga de 0,1 a 0,6 A y cuatro condensadores de 22 µF que solo se diferencian en su ESR: uno de uso general en frío (3 Ω, una hipótesis del orden de lo que da esa multiplicación por 30), el electrolítico de baja impedancia del capítulo 5 (0,34 Ω), uno de polímero (24 mΩ, del orden del OS-CON del capítulo 14 de *Potencia*) y un cerámico (5 mΩ):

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
* archivo: lm358.lib
* El operacional de Electrónica analógica (capítulo 17), copiado de su modelos.lib.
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
```

```spice
LDO discreto: cuatro sustitutos del condensador de salida
.include potencia.lib
.include lm358.lib
Vent vent 0 7
Rref vent ref 1k
Vtl ref 0 2.495
X1 fb ref vent 0 g LM358
M1 sal g vent vent MIRF9540N
R1 sal fb 10k
R2 fb 0 10k
Cout sal c 22u
Resr c 0 3
Rcarga sal 0 50
S1 sal x esc 0 SWIDEAL
Rx x 0 10
Vesc esc 0 PULSE(0 5 1m 1u 1u 1m 2m)
.control
tran 0.2u 2m 0 0.2u
meas tran osc_a pp v(sal) from=1.8m to=2m
meas tran baja_a min v(sal) from=1m to=1.3m
print osc_a  $ => 0,28 V ±5 %
print baja_a  $ => 4,07 V
alter Resr 0.34
tran 0.2u 2m 0 0.2u
meas tran osc_b pp v(sal) from=1.8m to=2m
meas tran baja_b min v(sal) from=1m to=1.3m
print osc_b  $ => 0 V ±1e-4
print baja_b  $ => 4,82 V
alter Resr 0.024
tran 0.2u 2m 0 0.2u
meas tran osc_c pp v(sal) from=1.8m to=2m
meas tran sube_c max v(sal) from=1m to=1.3m
print osc_c  $ => 0 V ±1e-4
print sube_c  $ => 5,02 V
alter Resr 0.005
tran 0.2u 2m 0 0.2u
meas tran osc_d pp v(sal) from=1.8m to=2m
print osc_d  $ => 0,54 V ±5 %
.endc
.end
```

Los cuatro, de un vistazo:

- **3 Ω** (el de uso general en una mañana fría): el escalón hunde la salida hasta 4,07 V y, después, **oscila** sin parar con 0,28 V de pico a pico. Demasiada ESR: el cero baja tanto que el lazo tiene ganancia de sobra donde ya no tiene fase.
- **0,34 Ω** (el original): baja a 4,82 V, se recupera y queda quieta.
- **24 mΩ** (el polímero, «mejor» en todo): estable en este circuito, pero con un rebote de 5,02 V al soltar la carga que antes no tenía: el margen de fase ha bajado. Y en un LM2940, cuya hoja pide al menos 0,1 Ω, estaría **fuera de especificación**: puede funcionar en tu banco y oscilar en otro ejemplar.
- **5 mΩ** (el cerámico): oscila con 0,54 V de pico a pico, como encontró el capítulo 5 de *Potencia*.

Barriendo más valores con el mismo circuito, la ventana de esta simulación va de unos 12 mΩ a unos 2 Ω: con 15 mΩ y con 2 Ω todavía se calma; con 9 mΩ y con 2,5 Ω ya oscila. Es más ancha que la del LM2940, porque el LDO discreto no es el LM2940; el principio es el mismo. Y fíjate en que un multímetro no ve ninguna de las dos oscilaciones: promedia y marca unos 4,98 V. Solo el osciloscopio las ve, y por eso un regulador reparado se prueba con un escalón de carga y el osciloscopio, no solo con el multímetro.

![Gráfica de barras horizontales con un eje logarítmico de ESR de 1 mΩ a 10 Ω. Arriba, dos franjas: la ventana que exige la hoja del LM2940, de 0,1 a 1 Ω, y la ventana estable del LDO discreto en la simulación, de unos 12 mΩ a unos 2 Ω. Debajo, una barra o un punto por condensador: el cerámico, en 5 mΩ, fuera de las dos ventanas; el polímero, en 24 mΩ, dentro de la simulada pero fuera de la del LM2940; el electrolítico de baja impedancia del capítulo 5 de Potencia, en 0,34 Ω, dentro de las dos; y el de uso general, cuya ESR va de un valor desconocido a temperatura ambiente hasta unos 3 Ω en frío, que sale por arriba de las dos.](figures/24-esr-window.svg "La ventana de ESR del regulador: el condensador «mejor» y el de uso general en frío se salen por lados opuestos")

## Leer la hoja para elegir el sustituto

Juntando lo anterior, un procedimiento para cualquier componente:

1. **Qué hace aquí.** Antes de abrir ninguna hoja: la función del componente en el circuito (capítulo 14, si no hay esquema) y el punto de trabajo real: tensiones, corrientes, frecuencia, temperatura del sitio donde está. Si no lo sabes, mídelo en un aparato igual que funcione o calcúlalo.
2. **La hoja del original**, si se puede leer el marcado (capítulo 14). Anota los parámetros que importan según la función, con sus condiciones de prueba (capítulo 2 de *Diseño de placas*): un R_DS(on) a −10 V no sirve si tu puerta tiene −4,5 V.
3. **Máximos absolutos del candidato contra el peor caso** del circuito, con el derating del capítulo 7. Es una criba: un candidato que no la pasa se descarta sin mirar nada más.
4. **Parámetros de rendimiento** del candidato contra los del original: los mínimos y máximos garantizados, no los típicos ni las curvas.
5. **Lo que el candidato hace de más** que podría estorbar: menos ESR, menos umbral, más velocidad (un diodo o un MOSFET más rápido hace flancos más bruscos y más interferencias, capítulo 17 de *Diseño de placas*), más ganancia, más ancho de banda (un operacional más rápido puede oscilar donde el lento era estable).
6. **Lo mecánico**: huella, altura, separación de las patillas, orientación, disipador.
7. **La prueba**: después de sustituirlo, se prueba en las condiciones que lo estresan: la carga máxima y la mínima, el escalón de carga, el frío y el calor si se puede. Y se apunta en el informe qué se puso y por qué (capítulo 26).

![Diagrama de flujo del procedimiento para elegir un sustituto, en siete pasos de arriba abajo. Uno: qué hace el componente aquí y en qué punto de trabajo. Dos: la hoja del original, con los parámetros que importan para esa función y sus condiciones de prueba. Tres: los máximos absolutos del candidato contra el peor caso del circuito, con derating; si no pasa, una flecha de vuelta lleva a buscar otro candidato. Cuatro: los parámetros garantizados de rendimiento. Cinco: lo que el candidato hace de más y podría estorbar, como menos ESR, umbral más bajo o flancos más rápidos. Seis: lo mecánico, huella, altura y disipador. Siete: la prueba en las condiciones que lo estresan y el informe; si falla, otra flecha de vuelta lleva a revisar los parámetros.](figures/24-substitute-flow.svg "Elegir un sustituto: primero la función, después los máximos contra el peor caso, y la prueba al final")

## Falsificaciones

Un componente falsificado es el que no es lo que dice ser. La industria distingue varios tipos, y cada uno se delata de una forma:

- **Remarcados**: un componente real, pero de otra referencia (más barata, más lenta, de rango comercial en lugar de industrial, o simplemente más pequeña), al que se le ha borrado el marcado y se le ha impreso el que se quiere vender. A veces se lija la superficie y se cubre con una capa de pintura negra (*blacktopping*) sobre la que se imprime el nuevo marcado.
- **Reciclados**: componentes desoldados de placas de chatarra, limpiados, con las patillas reestañadas o enderezadas y vendidos como nuevos. Funcionan, a veces, con la vida gastada y el daño de un desoldado sin cuidado (y de un ciclo térmico más, capítulo 23).
- **Rechazos y sobrantes**: piezas que no pasaron las pruebas del fabricante, o que se fabricaron de más y salieron del circuito autorizado.
- **Clones**: copias fabricadas por otro, a veces con un chip de otra arquitectura que imita la función, a veces con un dado más pequeño. Un MOSFET clon con un dado más pequeño tiene más R_DS(on) y menos capacidad térmica: aguanta la prueba de la mesa y se quema en el aparato.

### Cómo se detectan

El sector aeroespacial y de defensa tiene una familia de normas para esto, la SAE AS6171, que según la presentación del centro CALCE de la Universidad de Maryland agrupa los métodos en inspección visual externa, fluorescencia de rayos X, apertura del encapsulado, inspección radiológica (rayos X), microscopía acústica y pruebas eléctricas; y la misma presentación advierte que determinar que una pieza es sospechosa suele exigir **varias pruebas** y análisis forense, sobre todo con piezas antiguas u obsoletas. En el taller tienes acceso a la mitad de esa lista:

- **El precio y el origen.** El primer filtro no es técnico: un componente que se vende al 20 % del precio de los distribuidores autorizados, de un vendedor sin trazabilidad, es sospechoso antes de llegar a la mesa. Los distribuidores autorizados (los que figuran en la web del fabricante) compran al fabricante y garantizan la cadena; los demás, no necesariamente.
- **La inspección visual**, con lupa o microscopio, comparando con una pieza buena de origen conocido (la «pieza dorada»): la tipografía y la posición del marcado, el código de lote y de fecha (¿tiene sentido?, ¿es el mismo en toda la bobina, cosa rara en piezas reales de varios lotes?), la marca del pin 1 y las depresiones del molde, el acabado de las patillas (¿hay restos de estaño viejo, arañazos de haber estado soldadas?). Un marcado que se borra con un bastoncillo con disolvente, o una superficie que bajo el disolvente cambia de textura, delata un remarcado; esa prueba de disolvente forma parte de las inspecciones de la AS6171.
- **El peso y las dimensiones**, con una báscula de centésimas de gramo y un calibre, frente a la pieza dorada. Un encapsulado con un dado más pequeño o un marco de patillas distinto pesa distinto.
- **Las pruebas eléctricas**: la curva tensión-corriente de cada patilla con el trazador de curvas del capítulo 7 de *Electrónica analógica* (la «firma» de cada patilla contra masa o contra alimentación, la prueba de diodo del capítulo 15), y los parámetros que importan medidos en un montaje sencillo: la R_DS(on) con cuatro hilos, el umbral, la caída del diodo interno. Comparados con la pieza dorada y con la hoja.
- **Rayos X y apertura**: fuera del taller. Una radiografía muestra el tamaño del dado y los hilos de conexión; abrir el encapsulado con ácido muestra el dado y su marcado, que lleva el logotipo y la referencia del fabricante real. Son las pruebas que dan una respuesta firme, y las que hacen los laboratorios de análisis.

Las pruebas eléctricas tienen la ventaja de que se hacen sobre muchas piezas y se analizan con estadística. Un ejemplo con **datos de muestra** generados en Python con semilla fija (no son medidas): la R_DS(on) de 8 piezas doradas compradas a un distribuidor autorizado y de 10 piezas de un lote sospechoso, medidas a 25 °C, con −10 V de puerta y 1 A:

```python
import random
import statistics

random.seed(24)
doradas = [random.gauss(0.093, 0.004) for _ in range(8)]      # Ω, típico del modelo del libro
lote = [random.gauss(0.093, 0.004) for _ in range(6)] + [random.gauss(0.170, 0.010) for _ in range(4)]

media, sigma = statistics.mean(doradas), statistics.stdev(doradas)
print(round(media * 1000, 1), round(sigma * 1000, 1))  # => 96.3 6.0
fuera = [round(r * 1000) for r in lote if abs(r - media) > 4 * sigma or r > 0.117]
print(fuera)  # => [175, 170, 145, 167]
```

Cuatro piezas del lote tienen una R_DS(on) de entre 145 y 175 mΩ: por encima del máximo garantizado (117 mΩ) y a más de cuatro desviaciones típicas de la media de las doradas. Las otras seis son indistinguibles de las buenas. Un lote mezclado, con piezas buenas y malas en la misma bobina, es una de las señales más claras de que algo raro ha pasado en la cadena, y es justo el caso en que probar dos piezas al azar no basta. Al revés, que todas las piezas pasen la prueba eléctrica no demuestra que sean auténticas: un clon bien hecho o un reciclado pasan; por eso la recomendación de varias pruebas.

## Obsolescencia

Los componentes dejan de fabricarse: el proceso de fabricación se cierra, la fábrica cambia de dueño, el mercado ya no compra suficiente. Para quien repara, es la razón de que la pieza exacta no exista; para quien fabrica, la de rediseñar una placa que funcionaba. La industria tiene dos tipos de aviso, con normas de JEDEC:

- **Aviso de cambio de producto** (PCN, *product change notification*): el componente sigue, pero algo cambia: la fábrica, el proceso, el material de las patillas, el encapsulado, una revisión del chip. La J-STD-046, en su edición de 2016, pide notificar a los clientes al menos 90 días antes del primer envío del producto cambiado (hoy existe una revisión A de la norma). Un PCN es una advertencia para quien repara: dos piezas con la misma referencia, de antes y después del cambio, pueden no comportarse igual en todo (una fábrica nueva da otros típicos, aunque cumpla los mismos máximos).
- **Aviso de fin de vida** (EOL, *end of life*, o PDN, *product discontinuance notice*): el componente se deja de fabricar. La JESD48C, de JEDEC, pide al proveedor que deje al menos **6 meses** desde el aviso para hacer los últimos pedidos (la última compra, LTB, *last time buy*) y **12 meses** para las últimas entregas.

Los fabricantes publican sus avisos en su web, y los distribuidores marcan el estado de cada referencia: activo, no recomendado para diseños nuevos (NRND), fin de vida, obsoleto. Antes de elegir un sustituto, mira ese estado: elegir uno que ya está en NRND es volver a tener el problema en dos años.

### Cuántas piezas comprar en una última compra

Imagina un taller que mantiene 500 aparatos iguales en servicio y que se entera de que un regulador concreto que llevan entra en fin de vida. ¿Cuántos compra en la última compra para cubrir los diez años de vida que les quedan? La estadística del capítulo 2 da la respuesta: si los fallos de ese componente son aleatorios con una tasa constante, el número de fallos en un periodo sigue una **distribución de Poisson** con media `n · λ · t`. Comprar la media no basta: la mitad de las veces faltarían piezas. Se compra el número que cubre los fallos con, por ejemplo, el 95 % de probabilidad. Con una tasa de **hipótesis** del 2 % al año para ese componente:

```python
from math import exp


def poisson_cuantil(media, prob):
    """Menor k con P(X ≤ k) ≥ prob, para X de Poisson con esa media."""
    k, termino = 0, exp(-media)
    acumulada = termino
    while acumulada < prob:
        k += 1
        termino *= media / k
        acumulada += termino
    return k


media = 500 * 0.02 * 10
print(media, poisson_cuantil(media, 0.95), poisson_cuantil(media, 0.99))  # => 100.0 117 124
```

Se esperan 100 fallos en diez años; para no quedarse corto con un 95 % de probabilidad hacen falta 117 piezas, y 124 para el 99 %. A eso hay que sumar las que se estropean en la propia reparación (un pad que no coopera, una pieza que se cae al suelo), las que se usan para diagnosticar por sustitución y las de las pruebas de recepción. Y hay dos supuestos que conviene revisar: que la tasa es constante (en la zona de desgaste de la bañera del capítulo 1, crece con los años y la cuenta se queda corta) y que las piezas almacenadas no envejecen (los componentes de plástico absorben humedad y necesitan horneado antes de soldarse, capítulo 23 de *Diseño de placas*; los electrolíticos almacenados mucho tiempo sin tensión pueden necesitar reformarse).

## En la mesa

Una práctica de sustitución con hoja de datos y una prueba de lote, sobre la placa del buck o el LDO discreto de *Electrónica de potencia*, o sobre cualquier placa de baja tensión que tengas.

1. **Ficha de sustitución.** Elige tres componentes de la placa: un MOSFET o un regulador, un electrolítico y un diodo. Para cada uno, escribe su función, su punto de trabajo (mide tensiones y corrientes si hace falta), los parámetros que importan según la tabla del capítulo y sus valores en la hoja del original. Busca dos candidatos para cada uno en la web de un distribuidor y pásalos por los siete pasos del procedimiento.
2. **Comparar dos lotes.** Si tienes cinco o más MOSFET iguales de dos orígenes distintos (por ejemplo, de un distribuidor autorizado y de un vendedor de una plataforma de comercio electrónico), mide en todos con el trazador de curvas del capítulo 7 de *Electrónica analógica* la curva del diodo interno entre fuente y drenador y la tensión de puerta a la que conducen 250 µA con la puerta unida al drenador (la condición de prueba del umbral en la hoja). Pésalos en una báscula de centésimas si la tienes, y míralos con lupa.
3. **Escalón de carga.** Si sustituyes el condensador de salida de un regulador (en el LDO discreto, o en un LM2940 montado en placa de prototipos con su hoja delante), prueba con un escalón de carga y el osciloscopio el original y el sustituto, como en la simulación.

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Umbral de un IRF9540N o un IRF5305 (puerta unida al drenador, 250 µA) | entre −2 y −4 V | intervalo garantizado de las hojas |
| Dispersión del umbral dentro de un lote auténtico | pequeña frente al intervalo de la hoja | las piezas de un lote salen del mismo proceso |
| Pieza de un lote con el umbral, la caída del diodo o la R_DS(on) fuera del intervalo de la hoja | sospechosa: no se monta | la hoja es una garantía |
| Peso de las piezas de un lote auténtico | iguales entre sí a la centésima de gramo | mismo encapsulado y mismo dado |
| LDO con su electrolítico original y escalón de 0,1 a 0,6 A | baja a unos 4,8 V y queda quieto | simulación del capítulo |
| El mismo con un cerámico de 5 mΩ | oscila, unos 0,5 V de pico a pico | simulación; un multímetro marca casi 5 V |

## Avería

Un termostato de garaje alimentado por un adaptador de 9 V, con un regulador de 5 V del tipo del LM2940 en la placa. Su electrolítico de salida se había secado (la placa se reiniciaba sola) y alguien lo cambió en otoño por un electrolítico de chip de uso general, de 22 µF y 25 V, de 85 °C, «el mismo valor y más tensión». Funcionó bien hasta que llegó el frío. Desde entonces, las mañanas de helada el termostato se reinicia en bucle; a mediodía funciona. Lo que mides una mañana fría (el garaje a −5 °C), con el osciloscopio en la salida del regulador:

- La media de la salida, con el multímetro: 4,97 V.
- En el osciloscopio: una oscilación de unos 0,3 V de pico a pico a decenas de kilohercios, superpuesta a los 5 V, que no estaba a mediodía.
- El regulador está templado; el microcontrolador se reinicia de vez en cuando.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El regulador **oscila** porque la ESR de su condensador de salida se ha salido de la ventana **por arriba**. La hoja del LM2940 pide entre 0,1 y 1 Ω, y avisa de que la ESR de un electrolítico de aluminio se multiplica por unas 30 entre 25 y −40 °C. El condensador de uso general no garantiza ninguna ESR a la frecuencia del lazo (su hoja solo da la tangente de pérdidas a 120 Hz, que equivale a hasta 9,6 Ω a esa frecuencia), y en frío, con su electrolito líquido más espeso, la ESR sube todavía más. La simulación del LDO discreto lo reproduce con 3 Ω: 0,28 V de pico a pico, sin parar. A mediodía, con el condensador templado, la ESR baja, vuelve a entrar en la ventana y el regulador se calma.

```python
print(round(0.1 * 30, 1), "Ω: un condensador justo en el borde de abajo a 25 °C, a −40 °C")  # => 3.0 Ω: un condensador justo en el borde de abajo a 25 °C, a −40 °C
```

El multímetro no ve nada (promedia, 4,97 V), y por eso el que hizo la reparación la dio por buena. La oscilación de 0,3 V, sumada al rizado y a los picos de consumo del microcontrolador, lleva la tensión por debajo del umbral de su detector de caída de tensión (capítulo 9) y lo reinicia.

La reparación: un electrolítico de **baja impedancia y 105 °C**, con la impedancia garantizada a 100 kHz y su valor en frío en la hoja (como la serie FR-A, que da 0,43 Ω a −10 °C para el de 100 µF), que quede dentro de la ventana en todo el rango de temperatura del garaje; o, como sugiere la misma hoja del LM2940 para el frío, un tántalo en paralelo. No un cerámico ni un polímero de pocos miliohmios: se saldría por abajo. La prueba: escalón de carga y osciloscopio a temperatura ambiente y, si se puede, con el condensador enfriado (un espray de frío, capítulo 13), comprobando que no aparece la oscilación. En el informe: causa raíz, sustituto inadecuado a una reparación anterior; parámetro olvidado, la ESR en frío.
</details>

## Resumen

- El orden de preferencia: la misma referencia completa (con sus sufijos) de un distribuidor autorizado, la misma de otro fabricante, un equivalente y, con mucho cuidado, un «mejor». La pregunta es si el sustituto garantiza lo que el circuito necesita, no si se parece.
- Lo que importa depende de la función. Un MOSFET que conmuta se compara por V_DS, V_GS máxima, R_DS(on) a tu tensión de puerta y Qg; uno en lineal, por su SOA con línea de continua, su umbral y sus capacidades.
- Para el buck de referencia, el IRF5305 pierde la mitad en conducción que el IRF9540N y es un buen sustituto; el IRLML6402, con las menores pérdidas, tiene una V_GS máxima de ±12 V que los 14 V del circuito superan. Primero los máximos absolutos contra el peor caso, luego el rendimiento.
- En el LDO discreto, un MOSFET de umbral bajo no se apaga con los 1,5 V que el LM358 no llega a dar: el regulador deja de regular con poca carga.
- Un electrolítico de uso general (2000 h a 85 °C, tan δ a 120 Hz) no garantiza la impedancia a alta frecuencia; a 65 °C dura 8000 h frente a las 80 000 de uno de 5000 h a 105 °C.
- La ESR del condensador de un regulador tiene una ventana: en la simulación del LDO discreto, de unos 12 mΩ a unos 2 Ω; en la hoja del LM2940, de 0,1 a 1 Ω. Un cerámico se sale por abajo y un electrolítico de uso general en frío por arriba. Solo el osciloscopio lo ve.
- Falsificaciones: remarcados, reciclados, rechazos y clones. Se detectan por el precio y el origen, la inspección visual y con disolvente, el peso, las pruebas eléctricas comparadas con una pieza dorada y, fuera del taller, rayos X y apertura. Ninguna prueba sola basta; un lote mezclado es una señal clara.
- Obsolescencia: un PCN avisa de un cambio (90 días antes según la J-STD-046 de 2016); un aviso de fin de vida da al menos 6 meses para la última compra y 12 para las entregas (JESD48C). La última compra se calcula con la distribución de Poisson: para 100 fallos esperados, 117 piezas cubren el 95 %.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una IA te propone sustituir un diodo 1N4007 de un rectificador de 50 Hz por un Schottky SS34 «porque tiene menos caída y es más moderno». El rectificador está detrás de un transformador que da 24 V eficaces. ¿Qué compruebas?</summary>

Primero los máximos absolutos contra el peor caso. En un rectificador con condensador, el diodo que no conduce ve en inversa hasta el pico de la tensión del transformador (en un puente) o el doble (en media onda con el condensador cargado al pico). Con 24 V eficaces y un 10 % de tolerancia de la red:

```python
from math import sqrt

pico = 24 * sqrt(2) * 1.10
print(round(pico, 1), round(2 * pico, 1))  # => 37.3 74.7
```

El SS34 aguanta 40 V en inversa (capítulo 14 de *Potencia*): en un puente estaría a 37 V, por encima del 80 % de derating (32 V) y casi en su límite; en media onda, con 75 V, se rompería. El 1N4007 aguanta 1000 V. Además, la fuga del Schottky crece mucho con la temperatura (la hoja del SS34 da 0,5 mA máximo a 25 °C y 20 mA a 100 °C a su tensión nominal): en un rectificador que se calienta, son pérdidas y un riesgo de deriva térmica. La «menor caída» ahorra unas décimas de voltio a 50 Hz, donde la velocidad del Schottky no aporta nada. Es un «mejor» en lo que no importa y peor en lo que sí. Si de verdad quieres menos caída, un Schottky de 100 V o más, con su fuga en caliente comprobada; pero para un rectificador de 50 Hz, el 1N4007 es el componente correcto.
</details>

<details class="ej" markdown="1">
<summary>2. Compras diez reguladores LM2940 en una plataforma de comercio electrónico a una quinta parte del precio del distribuidor. Al recibirlos, ves que el código de fecha es el mismo en los diez y que el marcado se ve algo más grueso que en el que tienes de una placa vieja. ¿Qué pruebas harías antes de montarlos, y con qué criterio decidirías?</summary>

Los dos indicios (precio muy bajo de un origen sin trazabilidad, marcado distinto de la pieza de referencia) justifican tratarlos como sospechosos. Un código de fecha único en diez piezas no es raro por sí solo (pueden venir del mismo tubo), pero no ayuda.

Pruebas al alcance del taller, comparando con la pieza de la placa vieja como pieza dorada (o mejor, con una comprada a un distribuidor autorizado):

1. **Visual con lupa**: tipografía, posición del logotipo, marca del pin 1, acabado de las patillas (restos de soldadura vieja, arañazos), y la prueba de disolvente: un bastoncillo con acetona o alcohol frotado sobre el marcado. Si el marcado se borra o la superficie cambia de textura, hay un remarcado o una capa de pintura.
2. **Peso y dimensiones** con báscula de centésimas y calibre.
3. **Eléctricas**, con la hoja del LM2940 delante: la tensión de salida sin carga y con la carga nominal, la caída mínima con 1 A (en una fuente con límite de corriente, bajando la entrada hasta que la salida cae), la corriente de reposo y la estabilidad con su condensador dentro de la ventana de ESR. Todas las piezas, no dos.

El criterio: **cualquier** pieza fuera de los mínimos y máximos garantizados de la hoja, o claramente distinta de la dorada en peso o en marcado, descarta el lote entero, no solo esa pieza (un lote mezclado es la señal más clara de que algo va mal en la cadena). Si todas pasan, las pruebas no demuestran que sean auténticas, solo que cumplen lo medido; para una reparación propia puede bastar, para un aparato que vas a entregar a otro o que trabaja en condiciones duras (frío, calor, cargas al límite), es mejor el distribuidor autorizado.
</details>

<details class="ej" markdown="1">
<summary>3. Tu taller mantiene 200 cargadores iguales en un almacén logístico. El fabricante del MOSFET de su etapa de potencia publica un aviso de fin de vida, con la última compra en seis meses. En los últimos tres años se han cambiado 18 de esos MOSFET en los 200 cargadores, y quedan siete años de servicio. ¿Cuántos compras?</summary>

Primero la tasa, con los datos propios (capítulo 2): 18 fallos en 200 cargadores durante 3 años son `18 / (200 · 3) = 0,03` fallos por cargador y año, un 3 % anual. Con la tasa constante, la media de fallos en los siete años que quedan:

```python
media = 200 * (18 / (200 * 3)) * 7
print(round(media), poisson_cuantil(media, 0.95), poisson_cuantil(media, 0.99))  # => 42 53 58
```

Se esperan 42 fallos; 53 piezas cubren el 95 % de los casos y 58 el 99 %. A eso se suman unas pocas por las que se estropean al reparar y las de prueba: una cifra razonable está en torno a 60.

Dos matices que merece la pena discutir con quien paga. El primero: la tasa de 18 en 3 años es una estimación con pocos fallos, y su intervalo de confianza (capítulo 2) es ancho; si la tasa real fuera algo mayor, las 60 piezas se quedarían cortas. El segundo: si los cargadores ya están entrando en desgaste (los fallos de los últimos meses son más que los de los primeros), la tasa crece con el tiempo y la cuenta con tasa constante se queda corta; conviene mirar cuándo fueron los 18 fallos, no solo cuántos. Y la alternativa a la última compra existe: buscar ya un sustituto con el procedimiento del capítulo, probarlo en unos pocos cargadores y comprar menos piezas del viejo.
</details>
