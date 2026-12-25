# Realimentación negativa

El amplificador de la parte II tiene un defecto que ya has visto varias veces: su ganancia depende de cosas que no controlas. Cambia con la β del transistor, con la temperatura y con la corriente de reposo. Un operacional lo lleva al extremo: su ganancia en lazo abierto es enorme, cien mil veces o más, pero la hoja de datos solo garantiza un mínimo, y el valor real varía de un ejemplar a otro en un factor diez.

La solución es uno de los inventos más importantes de la electrónica: renunciar a casi toda esa ganancia a cambio de que la que queda dependa solo de dos resistencias. Es la **realimentación negativa**. Verás de dónde sale la fórmula, qué gana el circuito además de precisión (menos distorsión, mejores impedancias, más ancho de banda) y por qué el «cortocircuito virtual» de los operacionales es una consecuencia de todo esto y no una regla que haya que creerse. Acabarás con los tres montajes básicos del operacional, simulados con el MCP6002 a 5 V.

## El problema: una ganancia enorme e imprecisa

La hoja de datos del MCP6002 (Microchip, *DS20001733L*, tabla *DC Electrical Specifications*) da para su ganancia en lazo abierto **88 dB como mínimo y 112 dB típica**, sin máximo: entre 25.000 y 400.000 veces. Si lo usaras tal cual para amplificar 10 µV, la salida podría ser de 0,25 V o de 4 V según el ejemplar, y cambiaría con la temperatura y con la frecuencia: esa ganancia solo vale en continua, y a 1 kHz ya ha caído a unas mil veces (capítulo 17).

Con transistores discretos pasa lo mismo a menor escala. El emisor común con el emisor desacoplado tiene una ganancia g_m·R_C, y g_m = I_C/V_T sigue a la β (a través del punto de trabajo) y a la temperatura. Ya viste la cura en pequeño en el capítulo 9: dejar R_E sin desacoplar hace que la ganancia sea aproximadamente R_C/R_E, un cociente de resistencias, a costa de perder ganancia. Esa es la idea de este capítulo, generalizada.

## La idea de Black

El 2 de agosto de 1927, Harold Black, ingeniero de los laboratorios Bell, cruzaba el río Hudson en el transbordador de Lackawanna cuando se le ocurrió cómo hacer amplificadores estables para la telefonía de larga distancia, donde había que encadenar decenas de repetidores y cada uno sumaba su deriva y su distorsión. Lo publicó en 1934, en *Stabilized Feedback Amplifiers*. La idea, en un diagrama:

![Diagrama de bloques del lazo de realimentación. La entrada x llega con signo más a un sumador; su salida, e = x − β·y, entra en un amplificador A, grande e imprecisa, cuya salida es y. Desde la salida, una rama devuelve y a un bloque β, y la salida de β, β·y, entra con signo menos en el sumador.](figures/15-black-feedback.svg "La idea de Black: restar a la entrada una fracción β de la salida")

Un amplificador de ganancia A, grande e imprecisa, recibe la diferencia e = x − β·y entre la entrada y una fracción β de su propia salida. Si y = A·e, despejando:

```text
y = A·(x − β·y)   →   y/x = A / (1 + A·β)
```

El producto **A·β** es la **ganancia de lazo**: lo que se amplifica una señal que da una vuelta completa. Cuando es mucho mayor que 1, el 1 del denominador no pinta nada y la ganancia en lazo cerrado tiende a **1/β**, que no depende de A. Si β sale de un divisor de resistencias, la ganancia depende solo de su cociente. Con β = 1/11:

```python
def lazo_cerrado(a, beta):
    return a / (1 + a * beta)

beta = 1 / 11
print(round(lazo_cerrado(1e4, beta), 3))  # => 10.988
print(round(lazo_cerrado(1e5, beta), 4))  # => 10.9988
print(round(lazo_cerrado(1e6, beta), 5))  # => 10.99988

cambio = (lazo_cerrado(1e5, beta) - lazo_cerrado(5e4, beta)) / lazo_cerrado(1e5, beta)
print(f"{cambio:.4%}")  # => 0.0110%
```

Con A entre diez mil y un millón, un factor cien, la ganancia va de 10,988 a 10,99988: se queda en 11 con un error de aproximadamente 1/(A·β). Y si A cae a la mitad (por temperatura, por otro ejemplar, porque la señal se acerca a la saturación), la ganancia cambia un 0,011 %. Es la **desensibilización**: derivando la fórmula, un cambio relativo dA/A produce en la ganancia en lazo cerrado

```text
dG/G = (dA/A) · 1/(1 + A·β)
```

Todas las imperfecciones del amplificador se dividen por el mismo factor, 1 + Aβ, la **cantidad de realimentación**. Y se paga con lo mismo: la ganancia en lazo cerrado es la de lazo abierto dividida por ese factor. Black cambiaba ganancia, que era barata, por estabilidad, que no lo era.

## Menos distorsión, mejores impedancias

La distorsión es una ganancia que varía a lo largo del ciclo: un amplificador que se comprime tiene menos ganancia en los picos que en el cero. Con realimentación, esa variación se divide por 1 + Aβ, y la distorsión con ella. El cálculo anterior lo muestra: un amplificador cuya ganancia en los picos es la mitad que en el cero (una distorsión enorme) da, realimentado, una ganancia que varía un 0,011 %. Por eso los amplificadores de audio llevan realimentación global, y por eso el amplificador de auriculares del capítulo 14 podría bajar su 2 % de THD con ella.

Las impedancias también cambian, y el sentido depende de cómo se mide y cómo se devuelve la señal:

- Si la realimentación **mide la tensión de salida**, la resistencia de salida se divide por 1 + Aβ: si una carga intenta bajar la salida, e crece y el amplificador empuja más.
- Si la realimentación **se resta en serie con la entrada**, como en el no inversor, la impedancia de entrada se multiplica por 1 + Aβ: la tensión entre las entradas es diminuta y por la resistencia entre ellas apenas pasa corriente.

Los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17:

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

El macromodelo del MCP6002 tiene 50 Ω de resistencia de salida en lazo abierto (capítulo 17). Para medir la impedancia de salida de un seguidor, una fuente de 1 mA en alterna inyecta corriente en la salida y se mide la tensión que aparece:

```spice
Impedancia de salida de un seguidor
.include modelos.lib
Vdd vdd 0 5
Vref ref 0 2.5
X1 ref s vdd 0 s MCP6002
Iprueba 0 s dc 0 ac 1m
Rcarga s 0 1meg
.control
ac dec 50 10 1meg
meas ac z1k find vm(s) at=1k
meas ac z100k find vm(s) at=100k
let z1 = z1k/1m
let z2 = z100k/1m
print z1  $ => 0,050 Ω
print z2  $ => 5,0 Ω
.endc
.end
```

A 1 kHz, 0,05 Ω: los 50 Ω divididos por unas mil veces de ganancia de lazo. A 100 kHz, 5 Ω, porque la ganancia del operacional ya solo es de unas diez veces. La realimentación solo arregla las cosas mientras queda ganancia de lazo, y la ganancia de lazo baja con la frecuencia.

## El ancho de banda que se gana

La ganancia en lazo abierto de un operacional cae con la frecuencia de forma que el producto de ganancia por frecuencia es constante: es el **GBW** (*gain-bandwidth product*), 1 MHz típico en el MCP6002 (tabla *AC Electrical Specifications* de su hoja). Con realimentación, la ganancia en lazo cerrado vale 1/β mientras A·β ≫ 1, y empieza a caer cuando A(f) baja hasta 1/β, a la frecuencia GBW·β. El ancho de banda en lazo cerrado es **el GBW dividido por 1/β**, que se llama **ganancia de ruido**. Con ganancia 11 y 1 MHz, unos 91 kHz; con el seguidor, casi 1 MHz. Es el compromiso entre ganancia y ancho de banda del capítulo 11, pero ahora lo eliges con dos resistencias.

## El cortocircuito virtual, como consecuencia

En un operacional, la entrada de A es la diferencia entre sus patillas: e = v₊ − v₋ = y/A. Con 1,1 V de salida y A = 400.000, e = 2,75 µV. De ahí sale el **cortocircuito virtual**: con realimentación negativa y ganancia de lazo grande, las dos entradas están a la misma tensión con un error de microvoltios. No están unidas (no pasa corriente de una a otra): es el lazo el que ajusta la salida hasta que la diferencia es casi nula.

Por eso tiene condiciones, y son las que fallan en la mesa: hace falta **realimentación negativa** (con positiva, la salida huye: lo verás en la avería), **ganancia de lazo** (a alta frecuencia se acaba) y que la salida **no esté saturada** (con la salida en un raíl, el operacional ya no corrige y sus entradas quedan a tensiones distintas). Con esas condiciones, analizar un circuito con operacionales se reduce a dos reglas: las entradas no toman corriente y están a la misma tensión.

## Inversor, no inversor y seguidor a 5 V

Los tres montajes básicos salen de esas dos reglas:

- **No inversor**: la señal entra por v₊ y la salida vuelve a v₋ por un divisor R_f–R_g. Como v₋ = v₊, v_sal = v₊·(1 + R_f/R_g), con β = R_g/(R_g + R_f). Impedancia de entrada altísima.
- **Inversor**: v₊ fijo, la señal entra por R_1 a v₋ y R_f va de la salida a v₋. Como v₋ no se mueve, toda la corriente v_ent/R_1 pasa por R_f: v_sal = −v_ent·R_f/R_1. Impedancia de entrada R_1, porque v₋ es una «masa virtual». Su β es R_1/(R_1 + R_f): con ganancia −10, la ganancia de ruido es 11.
- **Seguidor**: el no inversor con R_f = 0 y sin R_g. Ganancia 1, β = 1, el máximo ancho de banda y el máximo aislamiento entre una fuente débil y una carga.

Con una sola alimentación de 5 V el operacional no puede sacar tensiones negativas, así que la señal se monta sobre una **masa virtual** de 2,5 V: un divisor de dos resistencias de 10 kΩ desacoplado con 10 µF, que en alterna es casi un cortocircuito a masa. La entrada se acopla con un condensador. En el no inversor, R_g va a la masa virtual y no a masa: así la ganancia en continua es 1 y la salida en reposo queda en 2,5 V. Los dos amplificadores del encapsulado, uno de cada tipo:

![Esquema de los dos amplificadores con el MCP6002 y de la masa virtual. No inversor X1: la entrada ent pasa por un condensador de 1 µF al nodo p1, que va a la entrada + de X1 y, por Rp de 100 kΩ, a ref; la salida s1 vuelve por Rf1 de 100 kΩ al nodo n1, la entrada − de X1, y de n1 sale Rg1 de 10 kΩ a ref. Inversor X2: la misma entrada ent pasa por un condensador de 1 µF y por R2 de 10 kΩ al nodo n2, la entrada − de X2; Rf2 de 100 kΩ va de la salida s2 a n2, y la entrada + de X2 va a ref. Masa virtual: Ra de 10 kΩ de +5 V al nodo ref y Rb de 10 kΩ de ref a masa, con Cr de 10 µF de ref a masa.](figures/15-ac-amplifiers.svg "No inversor (X1) e inversor (X2) sobre una masa virtual de 2,5 V")

```spice
Inversor y no inversor con el MCP6002 a 5 V
.include modelos.lib
Vdd vdd 0 5
Vin ent 0 dc 0 ac 1 sin(0 0.1 1k)
Ra vdd ref 10k
Rb ref 0 10k
Cr ref 0 10u
C1 ent p1 1u
Rp p1 ref 100k
Rg1 n1 ref 10k
Rf1 s1 n1 100k
X1 p1 n1 vdd 0 s1 MCP6002
C2 ent a2 1u
R2 a2 n2 10k
Rf2 s2 n2 100k
X2 ref n2 vdd 0 s2 MCP6002
.control
op
print v(s1)  $ => 2,500 V
print v(s2)  $ => 2,500 V
ac dec 50 1 10meg
meas ac g1 find vdb(s1) at=1k
meas ac g2 find vdb(s2) at=1k
let c1 = g1 - 3
let c2 = g2 - 3
meas ac f1 when vdb(s1)=c1 fall=last
meas ac f2 when vdb(s2)=c2 fall=last
print g1  $ => 20,83 dB ±0,05
print g2  $ => 20,00 dB ±0,05
print f1  $ => 94,9 kHz ±2 %
print f2  $ => 94,9 kHz ±2 %
tran 2u 105m 100m 2u
meas tran s1max max v(s1)
meas tran s2min min v(s2)
print s1max  $ => 3,600 V
print s2min  $ => 1,500 V
.endc
.end
```

En reposo, las dos salidas en 2,5 V. A 1 kHz, 20,83 dB (11 veces) y 20,00 dB (10 veces). Con 0,1 V de pico, el no inversor sube a 3,6 V (2,5 + 1,1) en el mismo instante en que el inversor baja a 1,5 V (2,5 − 1,0): están en contrafase. Y los dos cortan en 94,9 kHz: la misma ganancia de ruido da el mismo ancho de banda aunque la ganancia de señal sea distinta. El corte sale algo por encima de los 91 kHz de la cuenta porque el modelo tiene un segundo polo que retoca la curva (capítulo 17).

## Realimentación positiva

Si la fracción de salida se suma en lugar de restarse, la fórmula pasa a A/(1 − Aβ), y con Aβ > 1 deja de describir nada estable: cualquier desviación se amplifica, vuelve con el mismo signo y se amplifica más, hasta que la salida choca con un raíl. Si se busca, es útil: los comparadores con histéresis (capítulo 19) y los osciladores (capítulo 20) la usan. En un amplificador es un error de montaje.

## En la mesa

Monta el no inversor de ganancia 11 con medio MCP6002 a 5 V: la masa virtual (dos resistencias de 10 kΩ y un electrolítico de 10 µF, positivo hacia el divisor), el condensador de entrada de 1 µF (cerámico o de película), R_p = 100 kΩ, R_g = 10 kΩ y R_f = 100 kΩ, y 100 nF entre las patillas 8 y 4 del chip. **No lo alimentes con más de 6 V**: es el máximo de funcionamiento de su hoja (7 V entre patillas, el máximo absoluto).

1. Sin señal, mide la masa virtual y la salida.
2. Senoidal de 1 kHz y 0,1 V de pico a la entrada; mide el pico de la salida en el osciloscopio, acoplado en alterna.
3. Sube la frecuencia hasta que la salida caiga al 71 %.

La ganancia depende solo de R_f/R_g. En el peor caso, con resistencias del 5 % y del 1 %:

```python
def ganancia(rf, rg):
    return 1 + rf / rg

for t in (0.05, 0.01):
    g_max = ganancia(100e3 * (1 + t), 10e3 * (1 - t))
    g_min = ganancia(100e3 * (1 - t), 10e3 * (1 + t))
    print(f"{t:.0%}: {g_min:.2f} a {g_max:.2f}")
```

```text
5%: 10.05 a 12.05
1%: 10.80 a 11.20
```

| Medida | Valor simulado | Margen razonable |
|---|---|---|
| Masa virtual y salida en reposo | 2,50 V | 2,4–2,6 V (tolerancia del divisor; el offset del chip, ±4,5 mV como mucho según la hoja, apenas suma) |
| Ganancia a 1 kHz | 11 (20,8 dB) | 10,05–12,05 con resistencias del 5 % |
| Pico de salida con 0,1 V de entrada | 1,10 V | 1,00–1,21 V |
| Corte a −3 dB | 95 kHz | del orden de 70–120 kHz |

El corte es el valor menos fiable: la hoja da el GBW de 1 MHz como típico, sin mínimo ni máximo.

## Avería

Un compañero ha montado el mismo no inversor. Con señal o sin ella, la salida está a 0,02 V. La masa virtual está a 2,50 V, la patilla 3 a 2,27 V y la patilla 2 a 2,50 V. Las resistencias y el condensador tienen el valor correcto.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Con la salida en un raíl, el cortocircuito virtual no se cumple: que las entradas estén a tensiones distintas es la consecuencia, no la causa. La pista está en cuál es cuál. La patilla 3 (no inversora) está a 2,27 V, la tensión de un divisor de 100 kΩ y 10 kΩ entre una salida a 0 V y la masa virtual (2,5 · 100/110): es la que está unida a R_f–R_g. La 2 (inversora) está a 2,50 V, unida a la señal y a R_p. Las entradas están **cambiadas** y la realimentación es **positiva**.

El montaje tiene un equilibrio en 2,5 V (el análisis `op` de ngspice lo encuentra), pero inestable: cualquier desviación se amplifica en la misma dirección hasta que la salida choca con un raíl, y la propia realimentación la sujeta allí. La simulación con las entradas cambiadas:

```spice
Averia: realimentacion a la entrada no inversora
.include modelos.lib
Vdd vdd 0 5
Vin ent 0 dc 0 sin(0 0.1 1k)
Ra vdd ref 10k
Rb ref 0 10k
Cr ref 0 10u
C1 ent p1 1u
Rp p1 ref 100k
Rg1 n1 ref 10k
Rf1 s1 n1 100k
X1 n1 p1 vdd 0 s1 MCP6002
.control
op
print v(s1)  $ => 2,500 V
tran 2u 20m 0 2u
meas tran smax max v(s1) from=5m to=20m
print smax  $ => 19 mV ±5
.endc
.end
```

La salida queda en 19 mV y no se mueve ni con la señal. A qué raíl va depende de la primera perturbación (en la mesa, de la tensión de offset). El arreglo: patilla 2 (inversora del amplificador A del MCP6002) al divisor, patilla 3 (no inversora) a la señal.
</details>

## Resumen

- Sin realimentación, la ganancia es grande pero imprecisa: el MCP6002 garantiza 88 dB como mínimo, 112 dB típica, sin máximo.
- Con realimentación negativa, la ganancia es A/(1 + Aβ), que tiende a 1/β cuando la **ganancia de lazo** Aβ ≫ 1.
- Las imperfecciones (variación de A, distorsión, resistencia de salida) se dividen por 1 + Aβ, y se paga con la misma cantidad de ganancia.
- Realimentar en serie con la entrada sube la impedancia de entrada; medir la tensión de salida baja la de salida, solo mientras quede ganancia de lazo.
- El ancho de banda en lazo cerrado es el GBW dividido por la ganancia de ruido, 1/β.
- El **cortocircuito virtual** es una consecuencia: v₊ − v₋ = v_sal/A, siempre que haya realimentación negativa, ganancia de lazo y la salida no esté saturada.
- Con alimentación única, la señal se monta sobre una masa virtual de media alimentación.
- La realimentación positiva lleva la salida a un raíl.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un operacional tiene A = 200.000 en continua y |A| = 100 a 10 kHz. Montado como no inversor de ganancia 101, ¿cuánto vale la ganancia en continua y a 10 kHz?</summary>

β = 1/101. En continua, Aβ ≈ 1.980 y la ganancia es 200.000/1.981 ≈ 100,96, un 0,05 % por debajo de 101. A 10 kHz, |A|β ≈ 0,99: ya no es mucho mayor que 1. Ahí A es complejo (con un polo dominante, su fase es de −90°), así que 1 + Aβ = 1 − j·0,99 y su módulo es √(1 + 0,99²) ≈ 1,41: la ganancia es 100/1,41 ≈ 71, el 70 % de 101. Esa frecuencia es justo el corte: GBW/101 = 1 MHz/101 ≈ 9,9 kHz. La fórmula es la misma; lo que cambia es la ganancia de lazo. La fase del lazo es el tema del capítulo 18.
</details>

<details class="ej" markdown="1">
<summary>2. Necesitas amplificar 100 veces la señal de un sensor hasta 20 kHz con un MCP6002. ¿Basta una etapa?</summary>

Una etapa de ganancia 100 corta en GBW/100 = 10 kHz, y el GBW de la hoja solo es típico: no llega. Dos etapas de ganancia 10 cortan en unos 100 kHz cada una; en cascada, dos polos iguales dan −3 dB a un 64 % de la frecuencia de cada uno, unos 64 kHz, de sobra para 20 kHz. Y caben en un solo MCP6002, que lleva dos amplificadores. Repartir la ganancia en etapas es la forma normal de conseguir a la vez ganancia y ancho de banda.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone amplificar 10 veces un micrófono con un LM358 a 5 V de alimentación única: la señal directa (sin condensador) a la patilla no inversora, R<sub>f</sub> = 90 kΩ de la salida a la inversora y R<sub>g</sub> = 10 kΩ de la inversora a masa. ¿Qué falla?</summary>

La señal del micrófono es alterna alrededor de 0 V y el circuito no tiene masa virtual: en reposo la salida está en 0 V, y en los semiciclos negativos tendría que bajar de 0 V, cosa imposible con una alimentación única. Media señal desaparece. Además, cualquier continua de la entrada sale multiplicada por 10.

El arreglo es el de este capítulo: condensador de entrada, polarización de la entrada no inversora a una masa virtual de 2,5 V y R_g a la masa virtual (o a masa a través de un condensador). Y con el LM358 a 5 V queda otro problema: su salida no sube a menos de unos 1,5 V del positivo (capítulo 17), así que desde 2,5 V solo tiene 1 V de excursión hacia arriba. El MCP6002, con salida de raíl a raíl, aprovecha casi los 5 V.
</details>
