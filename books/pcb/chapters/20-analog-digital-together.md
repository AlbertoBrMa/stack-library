# Analógico y digital juntos

La báscula de *Electrónica analógica* (capítulos 26 a 28 de ese libro) se montó con dos placas: la etapa del puente y los operacionales en una placa perforada, y la placa del ATmega328P de *Electrónica digital* unida por cables. Pasarla a una sola placa de circuito impreso parece trivial: los mismos componentes, más cerca. Pero en esa placa conviven una señal de **5 µV por gramo** y un microcontrolador que conmuta decenas de miliamperios en nanosegundos, un conversor USB-serie y un LED, todos sobre el mismo cobre de masa. El consejo que se repite en foros y notas antiguas es separar la masa en dos, «analógica» y «digital», unidas en un punto. Casi siempre es un error.

Este capítulo calcula cuánto vale un microvoltio en la báscula, mide con ngspice cuánto error mete un milivoltio de masa según **dónde** caiga (la respuesta sorprende: en unos sitios casi nada, en otros medio gramo, y en un par de ellos se cancela solo), revisa lo que pide la hoja de datos del ATmega328P para el ADC y su referencia, y termina con la regla de layout que sustituye al plano partido: **un solo plano, particionado por zonas, con las corrientes digitales lejos de la zona analógica**. Se apoya en los retornos del capítulo 9 y el desacoplo del capítulo 10.

## Cuánto vale un microvoltio en la báscula

La cadena de la báscula, con las cifras del capítulo 28 de *Electrónica analógica*: una célula de 1 mV/V alimentada a 5 V da 5 mV con 1 kg; la etapa de instrumentación gana 95 y la diferencial, 8,2; el ADC de 10 bits con la referencia de 5 V da escalones de 4,9 mV, y el firmware suma 16 lecturas.

```python
V = 5.0
G1, G2 = 1 + 2 * 47e3 / 1e3, 82e3 / 10e3
CARGA = 100e3 / (100e3 + 500)                     # Rz carga la rama outp
S_ENT = V * 1e-3 / 1000 * (1 + CARGA) / 2        # V por gramo a la entrada
S_ADC = S_ENT * G1 * G2                           # V por gramo en la patilla del ADC
print(round(S_ENT * 1e6, 3), "µV/g a la entrada")  # => 4.988 µV/g a la entrada
print(round(S_ADC * 1e3, 3), "mV/g en el ADC")  # => 3.885 mV/g en el ADC
print(round(V / 1024 / S_ADC, 3), "g por escalón")  # => 1.257 g por escalón
print(round(5840 / 500, 1), "cuentas de la suma por gramo")  # => 11.7 cuentas de la suma por gramo
```

Cinco microvoltios por gramo a la entrada y casi 4 mV por gramo en la patilla del ADC. Las dos cifras importan, porque una perturbación de masa puede entrar antes o después de la ganancia de 779. La última línea es la escala que calibró el firmware del capítulo 28 de *Electrónica analógica* (5840 cuentas de la suma de 16 lecturas por 500 g): la báscula distingue algo menos de una décima de gramo en la suma, aunque muestre gramos enteros.

## La masa tiene resistencia

El capítulo 9 explicó que la masa no es un punto y por dónde vuelven las corrientes. En continua y a baja frecuencia, la corriente vuelve por el camino de menor resistencia, y cualquier corriente que pase por un trozo de cobre de masa crea una caída en él. Una pista de masa de 0,5 mm y 30 mm, y el mismo tramo de plano, con las referencias del libro (1,72·10⁻⁸ Ω·m y 35 µm de cobre):

```python
RHO, T_CU = 1.72e-8, 35e-6

def r_pista(largo, ancho, t=T_CU):
    return RHO * largo / (ancho * t)

r_fina = r_pista(30e-3, 0.5e-3)
r_plano = r_pista(30e-3, 20e-3)                   # un plano de 20 mm de ancho en ese tramo
print(round(r_fina * 1e3, 1), round(r_plano * 1e3, 2), "mΩ")  # => 29.5 0.74 mΩ
print(round(r_fina * 20e-3 * 1e3, 2), "mV con 20 mA")  # => 0.59 mV con 20 mA
```

Veinte miliamperios (el LED de PB5 y lo que consume la parte digital al transmitir; un orden de magnitud) por 3 cm de pista fina de masa son 0,6 mV. En la entrada de la báscula, eso son más de cien gramos. Pero no entra en la entrada: depende de qué tramo de masa recorra esa corriente y qué componente cuelgue a cada lado. La forma de saberlo es simularlo.

## Dónde cae la caída

La etapa de la báscula del capítulo 28 de *Electrónica analógica*, con los mismos modelos, pero con cada masa en su propio nudo: la del puente (`gb`), la del trimmer del ajuste de cero (`gt`), la del divisor de la referencia (`gr`), la de los operacionales (`go`) y la del condensador de la entrada del ADC (`gc`). La patilla GND del ADC es el nudo 0. Una fuente de 1 mV en cada masa, de una en una, dice cuántos gramos de error mete un milivoltio en ese punto. Primero, los modelos, idénticos a los de *Electrónica analógica*:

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

```spice
Etapa de la bascula con las masas separadas: 1 mV en cada una
.include modelos.lib
.param dgb=0 dgt=0 dgr=0 dgo=0 dgc=0
Vgb gb 0 {dgb}
Vgt gt 0 {dgt}
Vgr gr 0 {dgr}
Vgo go 0 {dgo}
Vgc gc 0 {dgc}
Vcc vcc 0 5
Ra vcc outn 1000
Rb outn gb 1000
Rc vcc outp 1000
Rd outp gb 1000
Rp1 vcc w 5k
Rp2 w gt 5k
Rz w outp 100k
X1 outp f1 vcc go o1 MCP6002
X2 outn f2 vcc go o2 MCP6002
R5 o1 f1 47k
RG f1 f2 1k
R6 o2 f2 47k
R7 o2 nm 10k
R9 nm o3 82k
C9 nm o3 220n
R8 o1 np 10k
R10 np ref 82k
C10 np ref 220n
X3 np nm vcc go o3 MCP6002
R11 vcc dr 91k
R12 dr gr 10k
C11 dr gr 1u
X4 dr ref vcc go ref MCP6002
R13 o3 adc 10k
C13 adc gc 1u
.nodeset v(o1)=2.5 v(o2)=2.5 v(o3)=0.5 v(adc)=0.5 v(ref)=0.5 v(f1)=2.5 v(f2)=2.5
+ v(dr)=0.5 v(np)=0.9 v(nm)=0.9 v(outp)=2.5 v(outn)=2.5 v(w)=2.5
.control
op
let const.base = v(adc)
alterparam dgb=1m
reset
op
let const.e_puente = (v(adc) - const.base)/3.885m
alterparam dgb=0
alterparam dgt=1m
reset
op
let const.e_trimmer = (v(adc) - const.base)/3.885m
alterparam dgt=0
alterparam dgr=1m
reset
op
let const.e_ref = (v(adc) - const.base)/3.885m
alterparam dgr=0
alterparam dgo=1m
reset
op
let const.e_op = (v(adc) - const.base)/3.885m
alterparam dgo=0
alterparam dgb=1m
alterparam dgt=1m
reset
op
let const.e_puente_trimmer = (v(adc) - const.base)/3.885m
alterparam dgr=1m
alterparam dgo=1m
alterparam dgc=1m
reset
op
let const.e_todo = (v(adc) - const.base)/3.885m
print const.e_puente  $ => -0,487 ±1 %
print const.e_trimmer  $ => 0,487 ±1 %
print const.e_ref  $ => 0,232 ±1 %
print const.e_op  $ => 0 ±0,001
print const.e_puente_trimmer  $ => 0 ±0,001
print const.e_todo  $ => 0,232 ±1 %
.endc
.end
```

Los resultados se guardan en `const.` porque cada `op` crea un plot nuevo y los `let` normales se perderían. Las cifras son gramos de error por milivoltio de masa:

| Masa desplazada 1 mV | Error (g) | Por qué |
|---|---|---|
| Solo la del puente | −0,49 | casi todo es modo común, pero Rz carga solo la rama `outp` y rompe la simetría |
| Solo la del trimmer | +0,49 | mueve el cursor y se inyecta en `outp` antes de la ganancia |
| Puente y trimmer juntas | 0 | los dos efectos se cancelan |
| Solo la del divisor de la referencia | +0,23 | `ref` sube 0,9 mV y pasa a la salida con ganancia 1 |
| Solo la de los operacionales | 0 | el modelo no tiene rechazo finito de la alimentación (un operacional real, algo) |
| Toda la zona analógica frente al ADC | +0,23 | lo que queda es la referencia, que cuelga de VCC |

Tres lecciones salen de la tabla. La primera: el puente con el amplificador de instrumentación es muy robusto, porque una caída en su masa es casi todo **modo común**, que la etapa rechaza. Un milivoltio, que en modo diferencial serían 200 g, deja medio gramo: el 0,25 % que se cuela por la asimetría del ajuste de cero.

La segunda: **la masa del trimmer y la del puente tienen que ir al mismo punto**. Cada una por su lado mete medio gramo por milivoltio; juntas, nada. Es el principio de la masa en estrella aplicado bien: no a toda la placa, sino a los componentes cuyas referencias se comparan entre sí.

La tercera: lo que queda (0,23 g por milivoltio) es el divisor de la referencia `ref`, cuya parte de arriba va a VCC y la de abajo a la masa analógica. Ese divisor tiene que ir a la masa analógica en el mismo punto que la patilla GND del ADC; o, si se quiere ser fino, a esa patilla directamente.

![Gráfica de barras horizontales con el error de la báscula, en gramos, por cada milivoltio de desplazamiento de una masa. La masa del puente sola: −0,49 g. La del trimmer sola: +0,49 g. Puente y trimmer juntas: 0. La del divisor de la referencia: +0,23 g. La de los operacionales: 0. Toda la zona analógica frente al ADC: +0,23 g. Una línea vertical marca el cero y una nota recuerda que, en la entrada, un milivoltio diferencial serían 200 g.](figures/20-ground-sensitivity.svg "Gramos de error por milivoltio de masa, según dónde caiga")

## El ADC y su referencia

La hoja de datos del ATmega328P (DS40002061B, sección 24.6.2, «Analog Noise Canceling Techniques») da cuatro consejos para que el ADC mida con poco ruido: pistas analógicas cortas, sobre la masa analógica y lejos de las pistas digitales rápidas; **AVCC unida a VCC a través de una red LC** como la de su figura 24-9 (una bobina de 10 µH y un condensador de 100 nF); usar el modo de reducción de ruido del ADC para que la CPU esté parada mientras convierte; y no conmutar las patillas ADC[3:0] usadas como salidas digitales mientras hay una conversión en curso. Con la referencia AVCC, además, AREF lleva un condensador a masa (100 nF en la placa del libro).

Esa red LC tiene una trampa, la misma del filtro de entrada del capítulo 26 de *Electrónica de potencia*: una bobina y un condensador cerámico casi sin pérdidas resuenan. Con 10 µH (y 0,2 Ω de resistencia, una hipótesis para una bobina pequeña), 100 nF con los 30 mΩ de ESR de la referencia del libro, y la carga del puente de la báscula, que se alimenta de AVCC (unos 6 mA, 830 Ω):

```spice
Filtro LC de AVCC: el de la hoja de datos, sin y con amortiguamiento
Vr1 v1 0 ac 1
L1 v1 a1 10u
Rl1 a1 b1 0.2
C1 b1 e1 100n
Re1 e1 0 30m
Rcarga1 b1 0 830
Vr2 v2 0 ac 1
L2 v2 a2 10u
Rl2 a2 b2 0.2
C2 b2 e2 100n
Re2 e2 0 30m
Rd b2 d2 10
Cd d2 0 1u
Rcarga2 b2 0 830
.control
ac dec 200 1k 100meg
meas ac pico_sin max vdb(b1)
meas ac pico_con max vdb(b2)
meas ac a16_sin find vdb(b1) at=16meg
meas ac a16_con find vdb(b2) at=16meg
print pico_sin  $ => 28,9 ±0,3
print pico_con  $ => 1,65 ±0,1
print a16_sin  $ => -79,7 ±0,3
print a16_con  $ => -79,7 ±0,3
.endc
.end
```

Sin amortiguar, el filtro **amplifica** 29 dB (veintiocho veces) el ruido de VCC alrededor de su resonancia, `1/(2π·√(LC))` ≈ 159 kHz. Una rama de 10 Ω en serie con 1 µF en paralelo con el condensador (la rama Rd-Cd del capítulo 26 de *Electrónica de potencia*, con una resistencia del orden de `√(L/C)` = 10 Ω) deja el pico en 1,7 dB y no cambia nada a 16 MHz, donde los dos filtros atenúan unos 80 dB en la simulación. En la realidad, menos: la bobina tiene una capacidad parásita que la cortocircuita a decenas de megahercios, y el condensador, su ESL. Una alternativa habitual es usar una **ferrita** en lugar de la bobina: a alta frecuencia es sobre todo una resistencia, y amortigua sola.

Que la célula cuelgue de AVCC no es un capricho: es lo que hace la medida **ratiométrica** (capítulo 26 de *Electrónica analógica*). La excitación del puente, el divisor de la referencia y la referencia del ADC salen de la misma tensión: si AVCC sube un 1 %, todo sube un 1 % y la lectura no cambia. La caída continua de la bobina con los 6 mA del puente (1,2 mV en 0,2 Ω) da igual por la misma razón. Lo que no se cancela es el ruido rápido que llegue a una parte de la cadena antes que a otra, y para eso está el filtro.

## El condensador de la entrada del ADC

El filtro R13-C13 de la báscula (10 kΩ y 1 µF) da al condensador de muestreo del ADC una fuente de baja impedancia y quita el ruido por encima de unos 16 Hz. Pero la pregunta de este capítulo es: ¿a qué masa va C13? El ADC mide la tensión entre su patilla de entrada y **su** patilla GND. Si entre la masa de la zona analógica y la patilla GND del ATmega hay ruido (las corrientes de la parte digital pasando por el tramo de plano que las une), un C13 unido a la masa analógica fija la entrada a esa masa, y el ADC ve todo el ruido entre las dos. Unido a la patilla GND del ADC, el condensador hace que la entrada siga a esa masa a alta frecuencia, y el ruido entre las dos masas queda filtrado. Con 10 mV de ruido a 1 MHz entre las dos:

```spice
Condensador del ADC: a la masa analogica o a la patilla de masa del ADC
* La salida o3 del amplificador, referida a la masa analogica (nudo 0).
Vo o3 0 dc 0.5
* Ruido entre la masa de la zona analogica y la patilla GND del ATmega.
Vn gadc 0 dc 0 ac 10m
R13a o3 adca 10k
C13a adca 0 1u
R13b o3 adcb 10k
C13b adcb gadc 1u
.control
ac dec 50 10 10meg
let va = mag(v(adca) - v(gadc))
let vb = mag(v(adcb) - v(gadc))
meas ac ruido_a find va at=1meg
meas ac ruido_b find vb at=1meg
print ruido_a  $ => 10,0 mV
print ruido_b  $ => 0,159 µV
.endc
.end
```

Los 10 mV enteros en un caso; 0,16 µV en el otro. Es la conexión Kelvin del capítulo 26 de *Electrónica de potencia* aplicada a la entrada de un ADC: el condensador de filtro se une a la referencia del que mide, no a «masa» en general. En el layout, C13 va pegado a las patillas ADC0 (23 en el TQFP-32) y GND (21), con su masa en la patilla 21, no en una vía cualquiera del plano. Y el ADC tiene que convertir algo que ya no cambie deprisa: un ruido de megahercios que llegue a la patilla no se ve en el osciloscopio de la báscula, pero el muestreo lo **replega** (*aliasing*) a frecuencias bajas, donde ningún promedio lo quita.

## Particionar sin cortar el plano

Con todo lo anterior, la regla de layout se entiende sola. Las corrientes que molestan son las digitales: los flancos del ATmega, del CH340C y del USB, y la corriente del LED. Mientras **no pasen por debajo de la zona analógica**, la masa de esa zona no tiene caídas que importen. Y como en alta frecuencia la corriente vuelve justo bajo su pista (capítulo 9), basta con que las pistas digitales no crucen la zona analógica para que sus retornos tampoco lo hagan. No hace falta cortar nada:

- **Un solo plano de masa**, continuo, en la cara de abajo (o en L2 de una placa de cuatro capas).
- **Zonas**: el conector de la célula, los operacionales, el divisor de la referencia y el trimmer en un lado de la placa; el USB-C, el CH340C, el cristal y el LED en el otro. El ATmega en la frontera, girado para que sus patillas analógicas (AVCC, 18; ADC6, 19; AREF, 20; GND, 21; ADC7, 22; ADC0 y ADC1, 23 y 24) miren a la zona analógica. Todas están en un mismo lado del TQFP, lo que lo pone fácil.
- **Ninguna pista digital por la zona analógica**, ni por la cara de arriba ni, en cuatro capas, por las interiores. Si una tiene que cruzar, que cruce por la frontera.
- **El punto de unión natural es el ATmega**: la patilla GND 21 (la del ADC) con su vía al plano es el centro de la estrella de la zona analógica. Allí llegan la masa del puente y del trimmer juntas, la del divisor de la referencia y la de C13.
- **El LED de PB5 está en la patilla 17, justo al lado de AVCC (18)**. Su pista sale hacia la zona digital y su resistencia y su masa, también. Si se puede, el LED va en otra patilla, lejos de la esquina analógica; si no, que no conmute mientras el ADC convierte (el consejo de la hoja de datos es para ADC[3:0], pero las corrientes de una patilla vecina también se notan).

![Vista desde arriba de la placa de la báscula, de unos 60 por 40 milímetros, dividida en dos zonas sobre un mismo plano de masa continuo, dibujado como fondo. A la izquierda, la zona analógica: el conector de la célula de carga J2, los dos MCP6002 U3 y U4, el trimmer de cero RV1, el divisor de la referencia y el filtro R13-C13. A la derecha, la zona digital: el conector USB-C J1, el CH340C U2, el cristal Y1 y el LED D1. El ATmega328P U1 está en la frontera, con su lado de las patillas analógicas mirando a la izquierda; su patilla GND 21 está marcada como el punto donde llegan juntas las masas del puente, del trimmer, del divisor de la referencia y de C13. Unas flechas muestran las corrientes de retorno de la parte digital, que se quedan en la mitad derecha, bajo sus pistas. Una línea discontinua marca la frontera entre zonas y una nota aclara que el plano no está cortado.](figures/20-scale-board.svg "Un solo plano y dos zonas: las corrientes digitales no pasan bajo la parte analógica")

¿Y el plano partido, con la masa analógica y la digital unidas en un punto? El capítulo 9 ya explicó su problema: cualquier señal que cruce la ranura (y en esta placa, la del ADC, la de SPI del ISP y la alimentación lo harían) pierde su retorno bajo la pista y forma un lazo que rodea la ranura. Tiene sentido en sistemas grandes, con convertidores de muchos bits y fuentes separadas, y aun ahí la tendencia actual es un plano único bien particionado. En una placa con un ATmega, nunca.

## Lo que hace el firmware

El layout reduce el ruido digital; el firmware puede evitar crearlo mientras se mide:

- **El modo de reducción de ruido del ADC** (sección 24.6 de la hoja de datos): la CPU se duerme, la conversión arranca sola y la interrupción del ADC la despierta. Mientras convierte, no hay actividad de la CPU ni de los periféricos de E/S que se paran en ese modo (el capítulo 26 de *Electrónica digital* lo usó para ahorrar energía).
- **No conmutar nada durante la medida**: ni el LED, ni la UART transmitiendo, ni el SPI. La báscula puede tomar sus 16 lecturas y luego enviar el resultado.
- **Promediar un periodo de red** (lo propuso el capítulo 28 de *Electrónica analógica*): quita el zumbido de 50 Hz, que no viene de la placa sino de los cables.

## En la mesa

Necesitas la báscula del capítulo 28 de *Electrónica analógica* funcionando, con el firmware que imprime la suma de 16 lecturas sin convertir a gramos, un transistor o MOSFET pequeño, una resistencia de carga de 47 Ω y 1 W (unos 100 mA a 5 V) y 30 cm de cable de AWG 26.

1. Programa una patilla digital libre para que encienda y apague la carga de 47 Ω cada dos segundos (con el transistor; la patilla sola no puede con 100 mA). Une la masa de la carga con el cable de 30 cm **al punto de masa de la zona analógica**, el que comparten la célula, el trimmer y el divisor de la referencia. Imprime la suma de 16 lecturas en cada mitad del ciclo.
2. Mueve ese cable de masa a la masa del conector USB, en el otro extremo, y repite.
3. Por último, sin la carga, conecta la masa del trimmer a un punto distinto de la del puente, unido por unos centímetros de cable, y repite el primer paso.

```python
r_awg26 = 0.134 * 0.30                            # unos 0,13 Ω/m: mira la ficha de tu cable
caida = r_awg26 * 0.1                             # 100 mA
print(round(caida * 1e3, 1), "mV")  # => 4.0 mV
print(round(caida * 1e3 * 0.232, 2), "g")  # => 0.93 g
print(round(caida * 1e3 * 0.232 * 11.7), "cuentas de la suma")  # => 11 cuentas de la suma
```

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Salto de la suma al conmutar la carga, masa en la zona analógica | del orden de 10 cuentas (casi 1 g) | caída en el cable y 0,23 g/mV de la simulación |
| Ídem, masa en el conector USB | casi nada: la corriente ya no pasa por la masa analógica | ídem |
| Puente y trimmer en masas separadas | saltos que antes no había, de signo opuesto según qué cable lleve la corriente | ±0,49 g/mV de la simulación |

El salto exacto depende de por dónde vuelve de verdad la corriente en tu montaje, que con cables y placas perforadas nunca es solo el camino que dibujas. Lo que tiene que salir claro es la diferencia entre los dos puntos de masa de la carga.

## Avería

La báscula, ya en su placa de circuito impreso, funciona bien hasta que se le añade una pantalla LCD de caracteres con retroiluminación, alimentada desde la misma placa. Con la retroiluminación encendida, la lectura sin peso sube 2 g; al apagarla, vuelve a cero. Mides:

- La retroiluminación consume 60 mA.
- El conector de la pantalla está en la zona analógica, junto al de la célula, «porque era donde quedaba sitio en el borde».
- Entre el punto de masa de la zona analógica (la vía de la patilla GND 21) y la masa del conector USB, con la retroiluminación encendida, 8 mV; apagada, menos de 1 mV.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La corriente de la retroiluminación vuelve desde el conector de la pantalla, en la zona analógica, hasta el USB, en la otra punta: cruza toda la zona analógica por el plano y crea una caída entre ella y la parte digital. El ADC mide respecto a la patilla 21, que está en el borde de la zona analógica; pero el divisor de la referencia, unido al plano en otro punto de esa zona, queda desplazado respecto a ella:

```python
print(round(2 / 0.232, 1), "mV en la masa de la referencia")  # => 8.6 mV en la masa de la referencia
print(round(8.6e-3 / 60e-3 * 1e3, 1), "mΩ de plano")  # => 143.3 mΩ de plano
```

Dos gramos son unos 8,6 mV en la masa del divisor de la referencia, del orden de lo medido entre las dos masas: un camino de unos 140 mΩ, que es mucho para un plano entero y apunta a un tramo estrecho (un cuello entre zonas, o la masa de la pantalla llegando por una pista).

La solución es que la corriente de la pantalla no pase por la zona analógica: su conector, en la zona digital, junto al USB, y su masa, directa al plano allí. Si el conector no se puede mover, la masa de la pantalla vuelve por una pista propia hasta la zona digital, sin tocar el plano de la zona analógica. Y una mejora barata para la siguiente revisión: unir la masa del divisor de la referencia directamente a la patilla 21, junto a la de C13, para que la referencia y el ADC compartan masa pase lo que pase en el plano.
</details>

## Resumen

- En la báscula, un gramo son 5 µV a la entrada y 3,9 mV en el ADC. Una caída de masa entra antes o después de la ganancia de 779, y eso lo decide todo.
- La masa tiene resistencia: 30 mm de pista de 0,5 mm son 30 mΩ, y 20 mA en ellos, 0,6 mV. Un plano ancho, cuarenta veces menos.
- Según la simulación, un milivoltio en la masa del puente o del trimmer mete medio gramo (modo común rechazado, salvo la asimetría del ajuste de cero); en las dos juntas, nada; en la del divisor de la referencia, 0,23 g. Las masas de los componentes que se comparan entre sí van al mismo punto.
- La hoja del ATmega328P pide AVCC con una red LC (10 µH y 100 nF), AREF desacoplado, pistas analógicas cortas y lejos de lo digital, y el modo de reducción de ruido. El LC sin amortiguar amplifica 29 dB a 159 kHz: una rama RC lo arregla.
- El condensador de la entrada del ADC se une a la patilla GND del ADC: así filtra también el ruido entre masas.
- La regla de layout: un solo plano, dos zonas, el microcontrolador en la frontera con sus patillas analógicas hacia la zona analógica, ninguna pista digital por ella y los conectores de lo que consume corriente en la zona digital. Nada de planos partidos en una placa así.
- El firmware ayuda: convertir con la CPU dormida y sin conmutar nada durante la medida.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué una caída de 1 mV en la masa del puente apenas afecta a la báscula, si un gramo son 5 µV?</summary>

Porque esa caída sube a la vez las dos salidas del puente, `outp` y `outn`: es una tensión de **modo común**, y el amplificador de instrumentación amplifica la diferencia entre sus dos entradas, no lo que tienen en común. Si el puente fuera perfectamente simétrico, el error sería cero (salvo el rechazo de modo común finito de un operacional real). La simulación da medio gramo por milivoltio porque el ajuste de cero, Rz de 100 kΩ, cuelga solo de `outp`: esa rama sube un 0,5 % menos que la otra, y ese 0,25 % de diferencia sí es una señal diferencial, que se amplifica 779 veces.

```python
dif = 1e-3 * ((1 / 1000) / (2 / 1000 + 1 / 100e3) - 0.5)   # outp sube menos que outn
print(round(dif * 1e6, 2), "µV diferenciales")  # => -2.49 µV diferenciales
print(round(dif / S_ENT, 2), "g")  # => -0.5 g
```

Con un trimmer cuya masa vaya al mismo punto que la del puente, su cursor sube lo mismo y compensa la asimetría: por eso las dos juntas dan cero.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña la rama de amortiguamiento del filtro de AVCC si sustituyes el condensador de 100 nF por uno de 1 µF.</summary>

La impedancia característica y la frecuencia de resonancia del nuevo filtro:

```python
import math

l, c = 10e-6, 1e-6
print(round(math.sqrt(l / c), 2), "Ω")  # => 3.16 Ω
print(round(1 / (2 * math.pi * math.sqrt(l * c))), "Hz")  # => 50329 Hz
```

Con 1 µF, la resonancia baja a 50 kHz y la impedancia característica a 3,2 Ω. La rama clásica lleva una resistencia del orden de esa impedancia, 3,3 Ω, en serie con un condensador varias veces mayor que el del filtro, de 4,7 a 10 µF. Como en el capítulo 26 de *Electrónica de potencia*, la regla es una resistencia del orden de `√(L/C)` y un condensador que no deje pasar continua por ella. Compruébalo con el análisis AC del capítulo: el pico debería quedar por debajo de 2 o 3 dB. Y recuerda que la hoja de datos solo pide un paso bajo, no esos valores exactos: una ferrita con su condensador, o una resistencia de unos ohmios, también lo son.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero propone, para la báscula en su placa, cortar el plano en dos («AGND» y «DGND») y unirlas con una resistencia de 0 Ω bajo el ATmega, como vio en un diseño de referencia. ¿Qué le contestas?</summary>

Que en esta placa no ganaría nada y podría perder mucho. El plano partido sirve para que las corrientes digitales no recorran la masa analógica, pero eso ya se consigue con zonas: si ninguna pista digital pasa por la zona analógica, sus corrientes de retorno, que en alta frecuencia van bajo su pista, tampoco pasan por ella; y en continua, si los conectores de lo que consume corriente están en la zona digital, la corriente no tiene por qué cruzar.

Lo que sí haría la ranura es estorbar: todas las pistas que la crucen (la alimentación de la zona analógica, las del ISP si van por allí, cualquier señal entre el ATmega y la etapa) tendrían que pasar por encima de la resistencia de 0 Ω o perder su retorno y formar un lazo alrededor de la ranura, con más emisiones (capítulo 17) y más sensibilidad a lo que entre de fuera (capítulo 18). Los diseños de referencia con planos partidos suelen venir de convertidores de muchos bits con varias fuentes, o de cuando se enseñaba así; en una placa pequeña con un microcontrolador, un plano único bien particionado mide igual o mejor.

Si aun así quiere comprobarlo, la prueba es la de la mesa del capítulo: medir el salto de la lectura con una carga conmutada en las dos versiones.
</details>
