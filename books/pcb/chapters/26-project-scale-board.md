# Proyecto final de mesa: la placa de la báscula

Este proyecto cierra el libro llevando a una placa de verdad la etapa analógica de la báscula del capítulo 28 de *Electrónica analógica*: la célula de carga de 1 kg, el ajuste de cero, el amplificador de instrumentación con dos MCP6002, el filtro y la entrada del ADC. Lo vas a diseñar de principio a fin en KiCad (esquema, colocación, rutado, ERC y DRC, ficheros de fabricación) y, si la fabricas, a montarla y ponerla en marcha con el método del capítulo 24 y las ayudas de prueba del capítulo 25. El diseño completo está en `books/pcb/designs/scale-board/` y pasa el comprobador de diseños del repositorio.

Repasa las masas de una placa mixta y la sensibilidad de la báscula a cada una (capítulo 20), el ancho y la resistencia de las pistas (capítulo 7), los ficheros de fabricación (capítulo 21), el montaje (capítulo 23), la puesta en marcha (capítulo 24) y los puntos de prueba y la derivación de calibración (capítulo 25). Del lado del circuito, el puente y el amplificador de instrumentación (capítulo 26 de *Electrónica analógica*) y el proyecto de la báscula (capítulo 28 del mismo libro).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: dibuja el esquema y coloca las piezas tú, y razona cada decisión antes de mirar la del diseño del libro. Todo va a 5 V de la placa del ATmega o de una fuente de laboratorio con límite de corriente; **el MCP6002 admite como mucho 6 V** (hoja de datos DS20001733L de Microchip). Fabricar la placa es opcional: las etapas de diseño y comprobación se hacen enteras en KiCad, y las medidas de la última etapa se pueden repetir con la báscula del capítulo 28 de *Electrónica analógica* en placa de prototipos. Los valores esperados salen de cálculos y simulaciones, no de medidas.

## Qué vas a construir

Una placa de dos capas de 60 × 40 mm con la etapa analógica de la báscula, que se une por un cable de cuatro hilos a la placa del ATmega328P del capítulo 16. La célula se atornilla a su soporte y se enchufa a la placa por una tira de cuatro pines; la placa lleva nueve puntos de prueba, un puente para la calibración por derivación y dos taladros para fijarla cerca de la célula.

![Diagrama de bloques. Dentro de un recuadro, la placa de la báscula de 60 por 40 mm. La célula, en J2, de 1000 Ω, entra en A1 y A2 (U1, ganancia 95, con RG = R4 de 1 kΩ); de ahí a A3 (U2, ganancia 8,2, con un polo de 8,8 Hz); de ahí a R13 y C13 (10 kΩ y 1 µF), y por J1 sale a la placa del ATmega328P del capítulo 16, a J4.7, que es ADC0. Debajo, tres bloques que alimentan a los de arriba: RV1 y R3, el ajuste de cero, entran en la célula; JP1 y R14, la derivación de 1 MΩ, entran en A1 y A2; A4 y el divisor dan REF = 0,495 V a A3. Junto a cada nudo, sus puntos de prueba: TP2 OUTP y TP3 OUTN a la salida de la célula, TP4 O1 y TP5 O2 sobre A1 y A2, TP7 O3 sobre A3, TP8 ADC sobre el filtro, TP6 REF bajo A4, y TP1 AVCC y TP9 GND. Debajo del recuadro: el cable de 4 hilos une J1.1 con J4.1 (+5 V), J1.3 con J4.7 (ADC0), J1.2 con J4.10 (GND) y J1.4 con J3.11 (GND, solo para C13).](figures/26-scale-blocks.svg "La placa de la báscula por bloques, con sus puntos de prueba y su unión con la placa del ATmega")

### Por qué una placa aparte

La pregunta obvia es por qué no meter el ATmega en la misma placa, como en el capítulo 20, que estudiaba precisamente una placa mixta con una zona analógica y una digital. Las razones para no repetir el microcontrolador aquí:

- **La placa del ATmega ya existe y está probada.** El capítulo 16 la diseñó y el 24 la puso en marcha. Volver a dibujar su USB-C, su CH340C, su cristal y su filtro de AVCC no enseña nada nuevo y añade todo lo que puede salir mal en una placa nueva.
- **La etapa analógica se prueba sola.** Con una fuente de laboratorio en J1 y el multímetro en los puntos de prueba, la placa se pone en marcha sin firmware y sin ordenador. Si el ATmega estuviera en la misma placa, cualquier fallo de la parte digital bloquearía la prueba de la analógica.
- **Se monta junto a la célula.** Los hilos de la célula llevan señales de milivoltios; cuanto más cortos, menos captan. La placa del ATmega, con su USB, puede quedar donde convenga.
- **Las corrientes digitales no pasan por la masa analógica.** El retorno del LED, del CH340C y del propio ATmega se queda en su placa. Por el cable solo circula la corriente de la báscula, unos 6 mA constantes.

El precio es que la señal del ADC y la masa cruzan un cable. Cuánto cuesta está calculado en las medidas esperadas: menos de una décima de gramo, frente a los 1,26 g de cada escalón del ADC. Y hay un detalle de la placa del capítulo 16 que condiciona el conector: su tira J4 saca +5 V (patilla 1), PC0/ADC0 (patilla 7) y GND (patilla 10), pero no AVCC, que está filtrada detrás de una bobina de 10 µH. La báscula se alimenta, por tanto, de +5 V, y el ADC mide con AVCC como referencia. En continua son la misma tensión salvo la caída en la bobina, que es constante y la calibración absorbe.

## Lo que necesitas

- La **lista de materiales** del diseño (etapa 5): dos MCP6002 en SOIC-8, resistencias de 0805 al 1 % (las de ganancia, de película metálica o de capa fina), condensadores de 0805 y de 1206, un trimmer multivuelta Bourns 3296W de 10 kΩ, tiras de pines de 2,54 mm (dos de cuatro y una de dos) y un puente extraíble.
- Para C9 y C10, **220 nF C0G** en 1206: por ejemplo, el GRM31C5C1H224JE02L de Murata, que los distribuidores dan como C0G de 220 nF y 50 V en 1206. En 0805 no encontré ninguno de ese valor en C0G con hoja de datos, y un X7R en el filtro de la báscula cambiaría su capacidad con la temperatura y con la tensión.
- La **célula de carga de 1 kg** del capítulo 28 de *Electrónica analógica* (1,0 mV/V, unos 1000 Ω), con su soporte.
- La **placa del ATmega328P** del capítulo 16, con el firmware de la báscula del capítulo 28 de *Electrónica analógica* (lee ADC0 con AVCC como referencia) y un cable de cuatro hilos con conectores Dupont hembra.
- Si la fabricas: el servicio de fabricación del capítulo 21, plantilla de pasta y lo necesario para soldar del capítulo 23.
- Fuente de laboratorio con límite de corriente, multímetro con escala de milivoltios y una masa de calibración de 500 g.
- KiCad 10 y el repositorio del libro, para regenerar y comprobar el diseño.

## Las medidas esperadas

Los valores de la etapa salen de los mismos cálculos que en *Electrónica analógica*; los de la placa (consumo, resistencia en frío, límite de la fuente) se añaden aquí. Los consumos de los operacionales, de la hoja de datos del MCP6002: 100 µA típicos y 170 µA máximos por amplificador a 5,5 V.

```python
def paralelo(*rs):
    return 1 / sum(1 / r for r in rs)

V = 5.0
G1, G2 = 1 + 2 * 47e3 / 1e3, 82e3 / 10e3
CARGA = 100e3 / (100e3 + 500)            # Rz carga la rama outp
S_OUT = V * 1e-3 / 1000 * (1 + CARGA) / 2 * G1 * G2    # V por gramo a la salida
print(round(S_OUT * 1e3, 3), "mV/g")  # => 3.885 mV/g
print(round(5 / 1024 / S_OUT, 3), "g por escalón del ADC")  # => 1.257 g por escalón del ADC
print(round(V * 10 / 101, 3), "V de REF")  # => 0.495 V de REF
print(round(1 / (2 * 3.141592653589793 * 82e3 * 220e-9), 2), "Hz, polo de A3")  # => 8.82 Hz, polo de A3

fijo = V / 10e3 + V / 101e3              # trimmer y divisor de REF
sin_tip, sin_max = fijo + 4 * 100e-6, fijo + 4 * 170e-6
celula = V / 1000
print(round(sin_tip * 1e3, 2), "a", round(sin_max * 1e3, 2), "mA sin célula")  # => 0.95 a 1.23 mA sin célula
print(round((sin_tip + celula) * 1e3, 2), "a", round((sin_max + celula) * 1e3, 2), "mA con célula")  # => 5.95 a 6.23 mA con célula
print(round(paralelo(10e3, 101e3) / 1e3, 2), "kΩ en frío sin célula")  # => 9.1 kΩ en frío sin célula
print(round(paralelo(1000, 10e3, 101e3)), "Ω en frío con célula")  # => 901 Ω en frío con célula
```

La simulación, con los modelos del libro, idénticos a los de *Electrónica analógica*:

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

La placa entera con el cable: el +5 V de la placa del ATmega (que es también, en continua, la referencia del ADC) llega por un hilo; la masa vuelve por otro; C13 tiene su propio hilo de masa (J1.4), y el bus de AVCC de la placa tiene su resistencia hasta la célula. Tres puntos de trabajo: sin resistencias de cable (como en *Electrónica analógica*), con JP1 cerrado y con el cable y el bus reales.

```spice
Placa de la bascula unida a la del ATmega por J1
.include modelos.lib
.param rcal=1e12 rw=1u rbus=1u
* Va: los +5 V de la placa del ATmega, también la referencia del ADC.
Va va 0 5
Rw1 va j1 {rw}
Rbus j1 vcc {rbus}
Rw2 g 0 {rw}
Rw4 gc 0 {rw}
Ra vcc outn 1000
Rb outn g 1000
Rc vcc outp 1000
Rd outp g 1000
Rcal outn g {rcal}
Rp1 vcc w 5k
Rp2 w g 5k
Rz w outp 100k
X1 outp f1 vcc g o1 MCP6002
X2 outn f2 vcc g o2 MCP6002
R5 o1 f1 47k
RG f1 f2 1k
R6 o2 f2 47k
R7 o2 nm 10k
R9 nm o3 82k
C9 nm o3 220n
R8 o1 np 10k
R10 np ref 82k
C10 np ref 220n
X3 np nm vcc g o3 MCP6002
R11 vcc dr 91k
R12 dr g 10k
C11 dr g 1u
X4 dr ref vcc g ref MCP6002
R13 o3 adc 10k
C13 adc gc 1u
.nodeset v(o1)=2.5 v(o2)=2.5 v(o3)=0.5 v(adc)=0.5 v(ref)=0.5 v(f1)=2.5 v(f2)=2.5
.control
op
let const.v0 = v(adc)
let consumo = -i(va)
print const.v0  $ => 0,4951 V
print consumo  $ => 5,95 mA
alterparam rcal=1meg
reset
op
let salto = v(adc) - const.v0
let gramos = salto/3.885m
let difcal = (v(outp) - v(outn))*1e3
let o12 = v(o1) - v(o2)
print salto  $ => 0,973 V
print gramos  $ => 250,5
print difcal  $ => 1,249
print o12  $ => 0,1187 V
alterparam rcal=1e12
alterparam rw=26.8m
alterparam rbus=78m
reset
op
let dcero = (v(adc) - const.v0)*1e3
print dcero  $ => 0,082 ±0,005
.endc
.end
```

El cable son 20 cm de AWG 26 por hilo (la cifra de 0,134 Ω/m del capítulo 20; mira la de tu cable) y el bus de AVCC, 78 mΩ, que salen de su recorrido en la etapa 3. Con todo eso, el cero se mueve 0,082 mV: 0,02 g. Y el resto del presupuesto del cable, con la deriva del cobre (0,393 % por grado, capítulo 7):

```python
r_hilo = 0.134 * 0.20                 # Ω, 20 cm de AWG 26 (hipótesis del capítulo 20)
r_bus = 158.2 * 0.491e-3              # Ω, 79,1 mm de pista de 0,5 mm (etapa 3)
i_total, i_celula = 5.95e-3, 5.5e-3   # la célula y el trimmer recorren todo el bus
perdida = 2 * r_hilo * i_total + r_bus * i_celula      # excitación que no llega a la célula
ppm = perdida / 5.0 * 1e6
print(round(r_bus * 1e3, 1), "mΩ de bus")  # => 77.7 mΩ de bus
print(round(perdida * 1e3, 2), "mV de excitación perdida")  # => 0.75 mV de excitación perdida
print(round(ppm), "ppm:", round(ppm * 1e-6 * 1000, 2), "g a 1 kg")  # => 149 ppm: 0.15 g a 1 kg
print(round(ppm * 0.00393 * 20 * 1e-6 * 1000, 3), "g si el cobre se calienta 20 °C")  # => 0.012 g si el cobre se calienta 20 °C
```

Una caída constante en el cable o en el bus es un error **fijo**: la tara quita el del cero y la calibración con la pesa, el de ganancia. Lo único que sobrevive es lo que **cambia**, aquí la deriva del cobre con la temperatura, del orden de una centésima de gramo. Por eso la placa aparte no le cuesta nada a la báscula.

La tabla de la puesta en marcha (etapa 6), con un margen razonable por tolerancias:

| Medida | Valor esperado | Margen | De dónde sale |
|---|---|---|---|
| Resistencia J1.1–J1.2 sin alimentar, sin célula | 9,1 kΩ (sube mientras carga 10,2 µF) | ±5 % | cálculo |
| La misma, con la célula | 901 Ω | ±15 % (célula) | cálculo |
| Consumo sin célula | 0,95 mA | hasta 1,23 mA | hoja del MCP6002 |
| Consumo con célula | 5,95 mA | hasta 6,23 mA | cálculo y simulación |
| TP6, REF | 0,495 V | 0,486 a 0,504 V | cálculo (capítulo 28 de *Analógica*) |
| TP8, ADC, báscula vacía y cero ajustado | 0,495 V | lo fija el ajuste | simulación |
| Salto con JP1, TP2–TP3 | 1,249 mV | ±2 % | simulación |
| Salto con JP1, TP4–TP5 | 0,1187 V | ±3 % | simulación |
| Salto con JP1, TP8 | 0,973 V (250 g) | ±4 % | simulación |
| TP8 con 500 g | 2,437 V | ±15 % (célula) | simulación del capítulo 28 de *Analógica* |

## Etapa 1: el esquema

El esquema es el de *Electrónica analógica* con lo que necesita una placa: conectores, puntos de prueba, la derivación de calibración, el desacoplo y dos taladros. Las referencias de la etapa (R5 a R13, C9 a C13) son las mismas que en aquel libro, para que puedas ir de uno a otro sin traducir; las dos que no tenían nombre allí son R3 (Rz, 100 kΩ) y R4 (RG, 1 kΩ). El diseño se genera con `tools/kicad` desde `build.py`; los componentes son tablas:

```py
PARTS = {
    "RV1": ("Device:R_Potentiometer_Trim", "10k", (50, 40), TRIMMER, ("AVCC", "W", "GND")),
    "JP1": ("Jumper:Jumper_2_Open", "CAL", (50, 75), HEADER2, ("OUTN", "CAL")),
    "J2": (CONN, "célula", (25, 60), HEADER4, ("AVCC", "OUTN", "OUTP", "GND")),
    "J1": (CONN, "ATmega", (222, 60), HEADER4, ("AVCC", "GND", "ADC", "GND")),
}
```

Lo que conviene decidir en esta etapa:

- **J2, la célula**: 1 E+ (rojo), 2 S− (blanco), 3 S+ (verde), 4 E− (negro). La excitación en los extremos y la señal en medio, para que S+ y S− vayan juntas.
- **J1, el cable**: 1 AVCC, 2 GND, 3 ADC, 4 GND. La señal del ADC entre dos masas: la 2 lleva la corriente de la placa y la 4 solo la de C13, que se une a la masa del ADC en la placa del ATmega (capítulo 20). En la placa del capítulo 16, la 4 va a la patilla 11 de J3, que también es GND.
- **Los puntos de prueba** TP1 a TP9 en los nudos del capítulo 25, con el nombre de la red como valor. Los de almohadilla se marcan fuera de la lista de materiales (no se compran: son cobre); el aro de masa, TP9, sí se compra.
- **La derivación**: R14 de 1 MΩ entre CAL y masa, y JP1 entre OUTN y CAL.
- **El desacoplo**: 100 nF junto a cada MCP6002 (C1 y C2) y 10 µF a la entrada (C3).
- **Dos PWR_FLAG**, en AVCC y en GND: la alimentación llega por un conector, y sin ellos el ERC avisa de que ninguna salida de alimentación la genera.

## Etapa 2: la colocación

La señal va de izquierda a derecha, en el orden del diagrama de bloques: la célula (J2) en el borde izquierdo, el ajuste de cero debajo, U1 con A1 y A2, U2 con el diferencial y la referencia, el filtro R13/C13 y J1 en el borde derecho. Cada resistencia de realimentación, junto a la patilla que la usa; C1 y C2, a un paso de la patilla 8 de cada chip. La colocación también es una tabla:

```py
PLACEMENT: dict[str, tuple[float, float, float]] = {
    "J2": (103.5, 110.5, 0), "RV1": (109.58, 134.5, 0), "R3": (107.04, 129.3, 90),
    "JP1": (112.0, 117.635, 0), "R14": (115.0, 121.5, 270), "U1": (124.0, 117.0, 0),
    # …
    "R13": (150.5, 108.0, 0), "C13": (152.5, 120.5, 270), "C3": (150.5, 104.0, 0),
    "J1": (156.5, 112.0, 0), "H1": (121.0, 136.0, 0), "H2": (156.0, 136.0, 0),
}
```

![Las dos caras de la placa de la báscula, de 60 por 40 mm. Arriba, la cara de los componentes, con el plano de masa en un tono claro y encima las pistas y almohadillas: el bus de AVCC recorre el borde de arriba desde J1, a la derecha, hasta la esquina izquierda, baja por el borde izquierdo hasta J2 y sigue por el de abajo hasta el trimmer, rotulado CERO. En el centro, U1 y U2 en SOIC-8 con sus resistencias alrededor; R13 y C13 junto a J1. Los puntos de prueba llevan su rótulo: GND arriba a la izquierda, OUTN, CAL, OUTP, O2, O1, AVCC, O3, REF y ADC. En la parte de abajo, la serigrafía con la distribución de J1 (1 AVCC, 2 GND, 3 ADC0, 4 GND) y de J2 (1 E+, 2 S−, 3 S+, 4 E−) y el título «Báscula: etapa analógica, v1»; dos taladros de M3 en las esquinas de abajo. Abajo, la cara inferior: casi toda plano de masa, con los agujeros de los conectores y del trimmer, las vías de masa y dos pistas cortas verticales, los saltos de AVCC.](figures/26-scale-board-layout.svg "Las dos caras de la placa de la báscula, leídas de su .kicad_pcb")

Tres decisiones que no son obvias:

- **El trimmer abajo a la izquierda**, lejos de U1, con su rótulo CERO y accesible con el destornillador con la placa atornillada. Su cursor va a R3 y de ahí a OUTP por una pista corta.
- **JP1 y R14 junto a la entrada de A2**, para que la derivación cuelgue de OUTN justo donde entra al chip, y su rótulo CAL al lado.
- **Los puntos de prueba en el borde de cada etapa**, donde la punta llega sin rozar componentes, y TP9, el aro de masa, junto a J2, para enganchar la pinza del multímetro.

## Etapa 3: el rutado

Las señales van por la cara de arriba con pistas de 0,3 mm; la cara de abajo es plano de masa entero, y la de arriba lleva otro plano de masa en lo que sobra, unido al de abajo por vías junto a cada almohadilla de masa. RG (R4) va **debajo** de U1, entre las patillas 2 y 6, para que el nudo de ganancia sea lo más corto posible; las redes de A3 rodean U2 por debajo.

**AVCC** es un bus de 0,5 mm que sale de J1, recorre el borde de arriba, baja por el izquierdo hasta J2 y sigue por el de abajo hasta el trimmer. La ruta la fija `route_supply`:

```py
def route_supply(pcb: Board) -> None:
    """AVCC desde J1 por los bordes; dos saltos cortos por la cara de abajo."""
    w = AVCC_WIDTH
    pcb.connect(("J1", "1"), ("TP1", "1"), width=w, through=[(158.6, 112.0), (158.6, BUS_Y)])
    pcb.connect(("TP1", "1"), ("J2", "1"), width=w, through=[(EDGE_X, BUS_Y), (EDGE_X, 110.5)])
    pcb.connect(("J2", "1"), ("RV1", "1"), width=w,
                through=[(EDGE_X, 110.5), (EDGE_X, LOW_Y), (109.58, LOW_Y)])
    # …
    for x, top, bottom, ref in ((127.05, 108.3, 110.7, "C1"), (145.05, 106.6, 109.4, "C2")):
        pcb.track([(x, BUS_Y), (x, top)], net="/AVCC", width=w)
        pcb.via((x, top), net="/AVCC")
        pcb.track([(x, top), (x, bottom)], net="/AVCC", width=w, layer="B.Cu")
        # …
```

El recorrido de J1 a J2, sumando los tramos de esa ruta, da la resistencia del bus que usaba la simulación:

```python
tramos = ((156.5, 112.0), (158.6, 112.0), (158.6, 102.5), (135.0, 102.5),
          (101.3, 102.5), (101.3, 110.5), (103.5, 110.5))
largo = sum(abs(x2 - x1) + abs(y2 - y1) for (x1, y1), (x2, y2) in zip(tramos, tramos[1:]))
cuadros = largo / 0.5
print(round(largo, 1), "mm,", round(cuadros, 1), "cuadros")  # => 79.1 mm, 158.2 cuadros
print(round(cuadros * 0.491, 1), "mΩ")  # => 77.7 mΩ
print(round(largo / 0.3 * 0.491, 1), "mΩ si fuera de 0,3 mm")  # => 129.5 mΩ si fuera de 0,3 mm
```

Dos tramos cortos de AVCC bajan a la cara de abajo: para llegar a C1 y C2 desde el bus hay que cruzar O2 y O3, que van por arriba. Son 2,4 y 2,8 mm sobre el plano de masa de abajo; el plano queda partido en esos milímetros, pero el retorno de ninguna señal sensible pasa por debajo (las corrientes de AVCC hacia los chips vuelven por las vías de masa de C1 y C2, a su lado).

Las dos masas que el capítulo 20 señaló como delicadas tienen pista propia:

```py
    # La masa del trimmer va a la del puente por su propia pista (capítulo 20).
    (("J2", "4"), ("RV1", "3"), ((103.5, 134.5),)),
    # …
    # C13 se une a la masa de J1, la que llega a la patilla GND del ADC (capítulo 20).
    (("C13", "2"), ("J1", "4"), ((152.5, 122.4), (156.5, 122.4))),
```

La del trimmer va directa a la del puente (E−, J2.4), porque una diferencia entre ellas mueve el cero 0,49 g por milivoltio con signos opuestos y, juntas, se cancelan. La de C13 va a J1.4, el hilo que solo lleva su corriente hasta la masa del ADC.

## Etapa 4: las comprobaciones

Con el diseño generado, el ERC del esquema y el DRC de la placa con paridad con el esquema. Las órdenes y su salida real con KiCad 10.0.9:

```bash
kicad-cli sch erc -o erc.rpt scale-board.kicad_sch
kicad-cli pcb drc --schematic-parity -o drc.rpt scale-board.kicad_pcb
```

```text
Encontradas 0 infracciones
Informe de ERC guardado a erc.rpt
Encontradas 0 infracciones
Se encontraron 0 elementos no conectados
Se encontraron 0 problemas de paridad con el esquema
Informe de DRC guardado a drc.rpt
```

Los informes dicen además qué comprobaciones están desactivadas en el proyecto, y conviene leerlas para saber qué **no** se ha comprobado. El del DRC:

```text
** Found 0 DRC violations **

** Found 0 unconnected pads **

** Found 0 Footprint errors **

** Ignored checks **
    - Footprint has no courtyard defined
    - Track endpoint not centered on via
    - Tuning profile track geometries
    - Footprint doesn't match symbol's footprint filters
    - Footprint component type doesn't match footprint pads
```

En el repositorio, todo esto lo hace el comprobador de diseños, que además exporta los Gerber y los taladros y compara lo versionado con lo que genera `build.py`:

```bash
python3.14 tools/check_designs_kicad.py --check books/pcb/designs/scale-board
```

```text
== scale-board: OK
```

Las incidencias que fueron saliendo mientras se diseñaba (y que ya no salen) son las típicas: un patio de C13 que pisaba los de R12 y C11, el aro de masa demasiado cerca del bus de AVCC, un taladro de fijación que rozaba a R3, referencias de serigrafía encima de almohadillas (de ahí que pasaran a F.Fab) y la paridad de los puntos de prueba, cuya huella estaba excluida de la lista de materiales y su símbolo no.

## Etapa 5: la salida a fabricación

Los mismos ficheros que en el capítulo 21: Gerber, taladros, posiciones y lista de materiales.

```bash
kicad-cli pcb export gerbers -o fab/ scale-board.kicad_pcb
kicad-cli pcb export drill -o fab/ scale-board.kicad_pcb
kicad-cli pcb export pos --format csv --units mm --side front -o pos.csv scale-board.kicad_pcb
kicad-cli sch export bom --group-by Value,Footprint -o bom.csv scale-board.kicad_sch
```

La cabecera del fichero de taladros resume los agujeros: 12 vías de 0,4 mm, 3 agujeros de 0,8 mm (el trimmer), 11 de 1,0 mm (J1, J2, JP1 y el aro de masa) y 2 sin metalizar de 3,2 mm (los taladros de fijación):

```text
M48
; DRILL file KiCad 10.0.9 date 2026-12-26T15:02:44
; FORMAT={-:-/ absolute / metric / decimal}
; #@! TF.CreationDate,2026-12-26T15:02:44+01:00
; #@! TF.GenerationSoftware,Kicad,Pcbnew,10.0.9
; #@! TF.FileFunction,MixedPlating,1,2
FMAT,2
METRIC
; #@! TA.AperFunction,Plated,PTH,ViaDrill
T1C0.400
; #@! TA.AperFunction,Plated,PTH,ComponentDrill
T2C0.800
; #@! TA.AperFunction,Plated,PTH,ComponentDrill
T3C1.000
; #@! TA.AperFunction,NonPlated,NPTH,ComponentDrill
T4C3.200
%
```

La lista de materiales, agrupada por valor y huella:

```text
"Refs","Value","Footprint","Qty","DNP"
"C1,C2","100n","Capacitor_SMD:C_0805_2012Metric","2",""
"C3","10u","Capacitor_SMD:C_1206_3216Metric","1",""
"C9,C10","220n","Capacitor_SMD:C_1206_3216Metric","2",""
"C11,C13","1u","Capacitor_SMD:C_0805_2012Metric","2",""
"J1","ATmega","Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical","1",""
"J2","célula","Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical","1",""
"JP1","CAL","Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical","1",""
"R3","100k","Resistor_SMD:R_0805_2012Metric","1",""
"R4","1k","Resistor_SMD:R_0805_2012Metric","1",""
"R5,R6","47k","Resistor_SMD:R_0805_2012Metric","2",""
"R7,R8,R12,R13","10k","Resistor_SMD:R_0805_2012Metric","4",""
"R9,R10","82k","Resistor_SMD:R_0805_2012Metric","2",""
"R11","91k","Resistor_SMD:R_0805_2012Metric","1",""
"R14","1M","Resistor_SMD:R_0805_2012Metric","1",""
"RV1","10k","Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical","1",""
"TP9","GND","TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm","1",""
"U1,U2","MCP6002","Package_SO:SOIC-8_3.9x4.9mm_P1.27mm","2",""
```

Lo que **no** dice y tienes que añadir antes de pedir: la tolerancia (1 % en todas las resistencias; si puedes, 0,1 % en R4, R5, R6 y R7 a R10, que fijan la ganancia), el dieléctrico de los condensadores (C0G en C9 y C10; X7R vale en el resto) y el modelo exacto del trimmer y del MCP6002 (el sufijo `-I/SN` es el de SOIC-8). Los puntos de prueba de almohadilla no aparecen, como debe ser. Revisa los Gerber en un visor antes de enviarlos (capítulo 21) y guarda el esquema en PDF y el plano de montaje de F.Fab con la versión de la serigrafía (capítulo 25).

## Etapa 6: montaje y medidas

Monta la placa como en el capítulo 23: primero los SOIC, luego los pasivos de 0805 y 1206, y al final los de agujero pasante (trimmer, tiras de pines y el aro de masa). Antes de soldar el trimmer, ponlo a media vuelta. Luego, la puesta en marcha del capítulo 24, adaptada:

1. **En frío, sin célula**: resistencia entre J1.1 y J1.2. Tiene que subir mientras el óhmetro carga los 10,2 µF de C1, C2 y C3 y acabar cerca de 9,1 kΩ. Si da cero o unos pocos ohmios, hay un cortocircuito: búscalo como en el capítulo 24 antes de alimentar. Con la célula enchufada en J2, unos 900 Ω.
2. **Fuente de laboratorio a 5 V en J1, sin la placa del ATmega**, con límite de corriente de unos 20 mA, tres veces el máximo esperado. Sin célula, 0,95 mA típicos (hasta 1,23); con célula, 5,95 mA (hasta 6,23). Si la fuente entra en límite, apaga y vuelve al paso 1.
3. **Las tensiones de la cadena**, en los puntos de prueba con la pinza negra en TP9: AVCC 5,00 V, REF entre 0,486 y 0,504 V, OUTP y OUTN cerca de 2,50 V. Gira el trimmer hasta que TP8 marque unos 0,495 V con la báscula vacía.
4. **La derivación**: cierra JP1 y mide los saltos de la tabla en TP2–TP3, TP4–TP5 y TP8. Si alguno no sale, el fallo está entre ese punto de prueba y el anterior (la avería del capítulo 25).
5. **Con la placa del ATmega**: une las placas con el cable (J1.1 a J4.1, J1.2 a J4.10, J1.3 a J4.7 y J1.4 a J3.11), alimenta la del ATmega por USB y carga el firmware. Lee el ADC con la báscula vacía y con JP1 cerrado (las cuentas esperadas, abajo). Abre JP1, haz la tara, calibra con la pesa de 500 g (TP8 tiene que subir a unos 2,44 V) y comprueba con otro peso conocido.

El límite de la fuente del paso 2 y las cuentas del ADC del paso 5:

```python
i_max = 6.23e-3
print(round(3 * i_max * 1e3), "mA de límite")  # => 19 mA de límite

def cuenta(v, vref=5.0):
    return int(v * 1024 / vref)

print(cuenta(0.4951), cuenta(0.4951 + 0.9730))  # => 101 300
print(round((300 - 101) * 1.257), "g")  # => 250 g
```

Con JP1 cerrado, 199 escalones más: unos 250 g.

## Avería

Una placa recién montada pasa los pasos 1 a 4 sin problemas: el consumo es de 5,9 mA, REF da 0,496 V y con JP1 cerrado los saltos son 1,25 mV, 0,119 V y 0,97 V, los de la tabla. Pero el ajuste de cero ha quedado casi en un extremo del trimmer y, al poner peso, la báscula marca **negativo**: con 100 g, TP8 baja de 0,495 a unos 0,11 V; con 500 g, se queda pegada a 0 V. Entre TP2 y TP3, con los 100 g, se miden −0,5 mV. ¿Dónde está el fallo, y por qué la derivación no lo ha detectado?

<details class="ej" markdown="1">
<summary>Solución</summary>

Los números de la báscula al revés:

```python
s_out, v0 = 3.885e-3, 0.4951
print(round(v0 - 100 * s_out, 3), "V con 100 g al revés")  # => 0.107 V con 100 g al revés
print(round(v0 - 500 * s_out, 3), "V con 500 g: por debajo de 0, satura")  # => -1.447 V con 500 g: por debajo de 0, satura
print(round(-100 * 5e-6 * 1e3, 2), "mV entre S+ y S- con 100 g")  # => -0.5 mV entre S+ y S- con 100 g
```

La cadena amplifica bien (la derivación lo demuestra etapa por etapa), pero la señal de la célula llega con el signo cambiado: **los hilos verde y blanco están cruzados en J2**, S+ en la patilla 2 y S− en la 3. El ajuste de cero en un extremo es la otra pista: el desequilibrio de la célula, que el trimmer compensa, también ha cambiado de signo.

La derivación no lo ve porque prueba **la placa**, no la célula: R14 cuelga de la red OUTN de la placa, llegue por la patilla 2 el hilo que llegue. Al cerrar JP1, OUTN baja igual con los hilos cruzados que sin cruzar, y el salto sale positivo y del tamaño correcto. La prueba con peso es la que mira la célula. Cambia los hilos de patilla (verde a la 3, blanco a la 2), vuelve a ajustar el cero y repite la tara y la calibración. La serigrafía de J2 (1 E+, 2 S−, 3 S+, 4 E−) está para esto: compárala con los colores de la hoja de tu célula antes de crimpar los conectores.
</details>

## Para ir más allá

- **Una versión con el ADC en la placa**: un ADC de 24 bits para células de carga, junto al amplificador, con SPI hacia el ATmega. El cable ya no lleva una señal analógica, sino digital, y la placa se convierte en un sensor. El rutado del SPI, lejos de las entradas, es un buen ejercicio del capítulo 20.
- **Protección de las entradas**: la célula y su cable son lo que el usuario toca. Un diodo TVS de baja capacidad en cada línea de J2, con su masa junto al conector (capítulo 18), y una resistencia en serie de unos cientos de ohmios antes de cada entrada del MCP6002.
- **Excitación con detección remota** (*sense*): las células de seis hilos llevan dos hilos más para medir la excitación en la propia célula. Cambia J2 por uno de seis pines y lleva esos dos hilos a una entrada del ADC, para corregir en firmware la caída del cable.
- **Fabricarla y medir de verdad**: compara cada valor de la tabla con tu placa y apunta las diferencias. Y mide cuántos gramos se mueve el cero al tocar el cable o al calentar la placa con la mano.

## Solución

<details class="ej" markdown="1">
<summary>Las decisiones del diseño y de dónde sale cada valor</summary>

**El circuito** es el de *Electrónica analógica* sin cambios: los mismos modelos y la misma simulación dan los mismos 0,4951 V con la báscula vacía y los mismos 5,95 mA. La respuesta en frecuencia tampoco cambia (57,83 dB de ganancia y 7,18 Hz de corte en aquel capítulo): una placa bien hecha no tiene por qué alterar un circuito de unos hercios.

**La placa aparte** cuesta, según la simulación con el cable y el bus, 0,082 mV en el cero (0,02 g, que la tara quita) y unas 150 ppm de ganancia (0,15 g a 1 kg, que la calibración quita). Lo que queda es la deriva del cobre, una centésima de gramo para 20 °C. Ninguno de esos números se acerca a los 1,26 g de un escalón del ADC.

**Las masas**: un plano en cada cara, unidos por vías junto a cada almohadilla de masa, como en el capítulo 20. La masa del trimmer va por pista propia hasta la del puente, porque una diferencia entre ellas mueve el cero 0,49 g/mV y juntas se cancelan; la de C13, por su propio hilo hasta la masa del ADC. Los saltos de AVCC por la cara de abajo cortan el plano unos milímetros donde no pasa ningún retorno sensible.

**AVCC**: 0,5 mm porque por el bus pasan 6 mA y el ancho no lo pide la corriente, sino la caída: con 0,3 mm serían 0,13 Ω, todavía despreciable, pero con 0,5 mm queda margen para la deriva. El bus rodea la placa para no cruzar la zona de los amplificadores.

**Las ayudas de prueba** son las del capítulo 25: un punto de prueba en cada etapa con su rótulo, el aro de masa junto a la célula, la derivación de 1 MΩ (250,45 g en la simulación frente a 249,9 g en la cuenta a mano del capítulo 25: la diferencia es la red del ajuste de cero, que también carga el puente), las referencias en F.Fab, la distribución de los conectores y la versión en la serigrafía.

**Los componentes**: SOIC-8 y 0805 porque se sueldan y se cambian con el soldador; 1206 en C9 y C10 porque es el tamaño en el que hay C0G de 220 nF con hoja de datos; tiras de pines para la célula y el cable, para cambiar una u otro sin soldar.

**Las medidas esperadas**: el consumo, de la hoja del MCP6002 (100 µA típicos y 170 µA máximos por amplificador a 5,5 V; a 5 V algo menos) y de las resistencias del trimmer, del divisor y de la célula; la resistencia en frío, de esas mismas resistencias en paralelo, sin contar los operacionales; los saltos de la derivación y los valores con peso, de las simulaciones de este capítulo y del 28 de *Electrónica analógica*. Los márgenes de los saltos salen de las tolerancias de R14 y de las resistencias de ganancia al 1 %; el de los valores con peso, de la sensibilidad de la célula (±15 %), que la calibración corrige.
</details>
