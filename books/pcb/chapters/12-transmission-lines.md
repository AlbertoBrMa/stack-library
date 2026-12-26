# Cuándo una pista es una línea de transmisión

Hasta ahora el cobre de la placa ha sido un componente más, pero un componente **concentrado**: una pista tenía resistencia (capítulo 7), una vía tenía inductancia (capítulo 8), un plano de alimentación tenía una impedancia que dependía de la frecuencia (capítulo 10). En todos esos modelos, la tensión en los dos extremos de la pista cambiaba a la vez. Eso deja de ser verdad cuando el flanco de una señal es tan rápido que termina antes de que la onda haya llegado al otro extremo: la señal tarda en recorrer la pista, el receptor ve una cosa y el emisor otra, y lo que llega rebota.

Este capítulo explica a qué velocidad viaja una señal por una placa, por qué lo que decide si una pista es una **línea de transmisión** es el **tiempo de subida** del flanco y no la frecuencia, y cómo se calcula la **longitud crítica** a partir de la que hay que tratarla como tal. El capítulo 13 sigue con la impedancia y las terminaciones; el 14, con la diafonía.

## La señal tarda en llegar

Cuando el emisor de una pista sube su salida de 0 a 5 V, no «pone 5 V en la pista»: empieza a cargar la capacidad que hay entre el primer milímetro de pista y el plano de debajo. Para cargarla tiene que pasar corriente, y esa corriente tiene que atravesar la inductancia de ese milímetro, que la frena. Cargado el primer milímetro, le toca al siguiente. La tensión avanza por la pista como un **frente de onda**, y detrás del frente la pista ya está a 5 V; delante, todavía a 0.

![Corte lateral de una microstrip: una pista encima de un dieléctrico, con un plano de masa debajo, y un driver a la izquierda que la excita. Un frente de onda vertical, marcado con línea discontinua, avanza hacia la derecha a una velocidad v = c/√εeff. Entre el driver y el frente, la pista tiene cargas positivas y el plano cargas negativas: allí hay una tensión V entre pista y plano. Delante del frente, la pista todavía no tiene tensión. Una flecha sobre la pista indica la corriente I = V/Z0 hacia la derecha y otra bajo el plano la corriente de retorno hacia la izquierda, justo debajo de la pista; la corriente solo circula donde ya ha pasado el frente.](figures/12-wavefront.svg "El frente de onda avanza y arrastra consigo la corriente y su retorno")

Mientras el frente avanza, el emisor entrega una corriente constante: la que hace falta para cargar cada milímetro nuevo a la velocidad a la que avanza el frente. La relación entre esa tensión y esa corriente es la **impedancia característica** de la pista, `Z0`, y no depende de lo que haya al final, que el emisor todavía no conoce. El capítulo 13 la calcula; aquí basta con saber que en las placas habituales vale unas decenas de ohmios.

La corriente de retorno va por el plano, **justo debajo** de la pista, y avanza con el frente: es la idea del capítulo 9 vista en movimiento.

¿A qué velocidad avanza? A la de la luz en el material que rodea a la pista: `c/√ε`, con `c` la velocidad en el vacío y `ε` la permitividad relativa. En una **stripline** (la pista enterrada entre dos planos, capítulo 13), todo el campo está en el FR-4 y la permitividad es la del material. En una **microstrip** (la pista en una cara exterior, sobre un plano), parte del campo va por el aire y la permitividad que cuenta es una intermedia, la **efectiva** `εeff`. Para la pista de 50 Ω del apilado de referencia de cuatro capas (capítulo 8), el capítulo 13 calculará `εeff ≈ 3,18`:

```python
import math

C0 = 299_792_458  # m/s

def retardo_ps_mm(e_eff):
    """Retardo de propagación por milímetro de una línea con permitividad efectiva e_eff."""
    return math.sqrt(e_eff) / C0 * 1e12 / 1e3

print([round(retardo_ps_mm(e), 2) for e in (1.0, 3.18, 4.4)])  # => [3.34, 5.95, 7.0]
print(round(retardo_ps_mm(3.18) * 100), "ps en 10 cm")  # => 595 ps en 10 cm
```

En el aire, en la microstrip y en la stripline: unos 6 ps por milímetro en la cara exterior y 7 en una capa interior. Una señal recorre unos 17 cm por nanosegundo en una microstrip; es la cifra que hay que tener en la cabeza durante toda esta parte del libro.

## El flanco manda, no la frecuencia

La pregunta habitual es «¿a qué frecuencia empieza una pista a comportarse como una línea de transmisión?», y está mal planteada. Una señal de 1 kHz que sale de un 74HC04 tiene flancos de unos nanosegundos, y durante esos nanosegundos la pista no sabe que la señal se repite cada milisegundo: solo ve una tensión que cambia muy deprisa. Todo lo que pasa en la línea pasa **durante el flanco**; entre flancos, la tensión está quieta y la pista es un trozo de cobre.

Por eso la magnitud que manda es el **tiempo de subida** `tr`, que se mide entre el 10 % y el 90 % de la excursión. Según la hoja de datos del SN74HC04 de Texas Instruments, a 4,5 V y con una carga de 50 pF, su tiempo de transición típico es de 8 ns y el máximo de 15 ns. La especificación USB 2.0 exige a un emisor *full speed* flancos de entre 4 y 20 ns (tabla 7-9), con 50 pF de carga. El ATmega328P es más incómodo: su hoja de datos de Microchip no da el tiempo de subida de sus salidas, porque depende de la carga. Cuando haga falta un valor, este libro usará **5 ns** como **hipótesis de trabajo**, y lo marcará así. Lo que sí da la hoja de datos es la tensión de salida con carga: a 5 V, al menos 4,2 V entregando 20 mA y como mucho 0,9 V absorbiéndolos, es decir, una resistencia de salida de unos 40 Ω como mucho.

Si quieres pensar en frecuencias, el espectro de una onda con flancos de `tr` tiene casi toda su energía por debajo de la llamada **frecuencia de rodilla**, `0,5/tr` (Howard Johnson y Martin Graham, *High-Speed Digital Design*, 1993). Y la relación clásica entre el ancho de banda de un sistema de primer orden y el tiempo de subida que deja pasar es `0,35/tr`:

```python
def f_rodilla_mhz(tr):
    return round(0.5 / tr / 1e6)

print([f_rodilla_mhz(tr) for tr in (1e-9, 4e-9, 5e-9, 8e-9)])  # => [500, 125, 100, 62]
print(round(0.35 / 5e-9 / 1e6), "MHz de ancho de banda para ver 5 ns")  # => 70 MHz de ancho de banda para ver 5 ns
```

Un reloj de 16 MHz y la TX de una UART a 9600 baudios salen del mismo puerto con los mismos flancos: para la integridad de la señal, las dos son igual de rápidas.

!!! nota "Un osciloscopio también tiene tiempo de subida"
    Un osciloscopio de 100 MHz tiene un tiempo de subida propio de unos 3,5 ns (`0,35/100 MHz`): un flanco de 5 ns se ve de unos 6 ns (los tiempos se suman, aproximadamente, como raíz de la suma de cuadrados) y un rebote de 1 ns no se ve. Por eso en la mesa trabajaremos con cables de metros.

## La longitud crítica

Imagina el emisor subiendo su salida en 5 ns por una pista que la señal recorre en 0,1 ns. Cuando el frente llega al final y rebota (porque una entrada CMOS es casi un circuito abierto, capítulo 13), el emisor está todavía al principio de su flanco: el reflejo vuelve, se suma al flanco que aún está subiendo, rebota otra vez en el emisor, y todo eso pasa decenas de veces antes de que el flanco termine. Los rebotes se funden con el flanco y no se distinguen: la pista se comporta como un **nudo**, un punto del esquema con una capacidad.

Ahora alarga la pista hasta que la señal tarde 5 ns en recorrerla. El flanco termina mucho antes de que vuelva el primer reflejo, y el receptor ve escalones separados: primero la onda que llega, luego lo que rebota, luego el reflejo del reflejo. La pista ya es una **línea de transmisión**, y lo que ve el receptor depende de las impedancias de los dos extremos.

El paso de un régimen a otro es gradual, y la regla práctica más extendida, la de Johnson y Graham, pone la frontera donde el retardo de la pista es una sexta parte del tiempo de subida: por debajo, la pista se puede tratar como un nudo; por encima, hay que pensar en ella como línea. Otros autores usan `tr/4`, `tr/2` o `tr/10`; no hay una cifra mágica, porque lo que se decide es cuánto rebote se tolera. Con `tr/6` y la microstrip del apilado de referencia:

```python
TPD = retardo_ps_mm(3.18)

def longitud_critica_cm(tr_ns, tpd=TPD):
    """Longitud a partir de la cual el retardo de la pista supera tr/6."""
    return tr_ns * 1000 / (6 * tpd) / 10

print([round(longitud_critica_cm(tr), 1) for tr in (1, 4, 5, 8)])  # => [2.8, 11.2, 14.0, 22.4]
```

![Gráfica de la longitud crítica de una pista en centímetros frente al tiempo de subida del flanco en nanosegundos, de 0 a 10 ns, para la microstrip del apilado de referencia. Una recta azul, tr/6, sube desde el origen hasta unos 28 cm a 10 ns. Por debajo de la recta, en azul claro, la pista se comporta como un nudo; por encima, es una línea de transmisión. Cuatro puntos sobre la recta: lógica rápida de 1 ns a 2,8 cm; USB full speed con su flanco mínimo de 4 ns a 11,2 cm; el ATmega328P con la hipótesis de 5 ns a 14 cm, y el 74HC04 a 4,5 V con su flanco típico de 8 ns a 22,4 cm.](figures/12-critical-length.svg "Longitud crítica según la regla tr/6 en la microstrip del apilado de referencia")

Con la hipótesis de 5 ns, las pistas del ATmega no son líneas salvo que midan más de unos 14 cm; con lógica de 1 ns, casi cualquier pista lo es. La consecuencia más traicionera: si cambias un chip por otro de la misma familia con flancos más rápidos, una placa que funcionaba puede dejar de hacerlo sin haber tocado una pista.

## Lo que ve el receptor

Vamos a comprobarlo en ngspice. El emisor es el ATmega con las hipótesis de antes: una fuente de 5 V con flancos de 5 ns y 30 Ω en serie (algo menos de los 40 Ω que la hoja de datos garantiza como máximo). La pista es una línea de 50 Ω sin pérdidas, el elemento `T` de ngspice, con su impedancia y su retardo. El receptor es una entrada CMOS, que modelamos con 5 pF: la hoja de datos del ATmega328P no da la capacidad de sus entradas, y como referencia, la del SN74HC04 es de 3 pF típica y 10 pF como máximo. Cinco pistas a la vez, del retardo de `tr/50` al de `tr/1,5`:

```spice
Cinco pistas con la misma salida: el retardo frente al tiempo de subida
.subckt PISTA g b params: td=0.1n
Rs g a 30
T1 a 0 b 0 Z0=50 TD={td}
Cl b 0 5p
.ends PISTA
Vg g 0 pulse(0 5 1n 5n 5n 100n 200n)
X1 g b1 PISTA td=0.1n
X2 g b2 PISTA td=0.4n
X3 g b3 PISTA td=0.8n
X4 g b4 PISTA td=1.6n
X5 g b5 PISTA td=3.2n
.control
tran 10p 60n
meas tran m1 max v(b1)
meas tran m2 max v(b2)
meas tran m3 max v(b3)
meas tran m4 max v(b4)
meas tran m5 max v(b5)
let s1 = m1 - 5
let s2 = m2 - 5
let s3 = m3 - 5
let s4 = m4 - 5
let s5 = m5 - 5
print s1  $ => 0,031 V ±0,005
print s2  $ => 0,159 V ±2 %
print s3  $ => 0,308 V ±2 %
print s4  $ => 0,735 V ±2 %
print s5  $ => 1,263 V ±2 %
.endc
.end
```

| Retardo de la pista | Longitud en la microstrip | Sobreoscilación en el receptor |
|---|---|---|
| 0,1 ns (`tr/50`) | 1,7 cm | 0,03 V |
| 0,4 ns (`tr/12`) | 6,7 cm | 0,16 V |
| 0,8 ns (`tr/6`) | 13,4 cm | 0,31 V |
| 1,6 ns (`tr/3`) | 27 cm | 0,74 V |
| 3,2 ns (`tr/1,6`) | 54 cm | 1,26 V |

La sobreoscilación crece con la longitud hasta que el retardo supera la mitad del flanco; a partir de ahí se queda en su máximo, 1,25 V, que se calcula sin simulador. El emisor lanza a la línea la tensión del divisor entre su resistencia y la impedancia de la pista, `5 · 50/(30 + 50)`; en el extremo abierto, la onda se refleja entera y la tensión se duplica:

```python
lanzada = 5 * 50 / (30 + 50)
print(lanzada, 2 * lanzada - 5)  # => 3.125 1.25
```

Un pico de 6,25 V supera el máximo absoluto de una entrada del ATmega328P (VCC + 0,5 V, según su hoja de datos): lo absorben los diodos de protección. En el flanco de bajada pasa lo simétrico, con un valle bajo 0 V.

![Dos gráficas de tensión frente al tiempo, de 0 a 60 ns, en el extremo de una pista excitada por un emisor de 5 V con 30 Ω de resistencia de salida y flancos de 5 ns, con la pista de 50 Ω y el extremo abierto. En línea discontinua gris, el flanco del emisor, que sube de 0 a 5 V en 5 ns. Arriba, en azul, una pista corta con un retardo de tr/10, unos 8 cm: la tensión sube casi a la vez que el flanco, con un pico mínimo, y se queda en 5 V. Abajo, en amarillo, una pista larga con un retardo igual a tr, unos 84 cm: la tensión no empieza a subir hasta los 5 ns, llega a 6,25 V, baja a unos 4,7 V a los 20 ns, sube a algo más de 5 V a los 30 ns y se va asentando en 5 V con escalones cada vez más pequeños.](figures/12-short-long.svg "La misma salida al final de una pista corta y de una larga, calculada con el diagrama de rebotes")

Los escalones de la pista larga duran el doble del retardo, lo que tarda un reflejo en ir y volver. En el emisor, una parte se refleja otra vez con el signo cambiado (30 Ω no son 50): es el **ringing**, que el capítulo 13 quita con una **terminación**.

## Una pista corta es un condensador

¿Y qué es una pista por debajo de la longitud crítica? Una línea de transmisión de impedancia `Z0` y retardo `td` tiene una capacidad total `td/Z0` y una inductancia total `td · Z0`. Por milímetro de la microstrip de 50 Ω del apilado de referencia:

```python
z0 = 50
print(round(TPD / z0, 3), "pF/mm")         # => 0.119 pF/mm
print(round(TPD * z0 / 1000, 3), "nH/mm")  # => 0.297 nH/mm
```

Unos 0,12 pF y 0,3 nH por milímetro. Una pista corta de 67 mm (`td` = 0,4 ns) tiene 8 pF y 20 nH, y por debajo de la longitud crítica se puede sustituir por esos dos componentes concentrados, o incluso solo por su capacidad, sumada a la del receptor. La simulación lo confirma: la misma salida contra la línea, contra una L y una C, y contra un único condensador de 13 pF (8 de la pista y 5 del receptor):

```spice
Pista de 0,4 ns frente a sus modelos concentrados
Vg g 0 pulse(0 5 1n 5n 5n 100n 200n)
Rs1 g a1 30
T1 a1 0 b1 0 Z0=50 TD=0.4n
Cl1 b1 0 5p
Rs2 g a2 30
L2 a2 b2 20n
C2 b2 0 8p
Cl2 b2 0 5p
Rs3 g b3 30
Cl3 b3 0 13p
.control
tran 5p 40n
meas tran pico_linea max v(b1)
meas tran pico_lc max v(b2)
meas tran mitad_linea when v(b1)=2.5 rise=1
meas tran mitad_lc when v(b2)=2.5 rise=1
meas tran mitad_c when v(b3)=2.5 rise=1
print pico_linea  $ => 5,159 V
print pico_lc  $ => 5,230 V
print mitad_linea  $ => 3,89 ns
print mitad_lc  $ => 3,83 ns
print mitad_c  $ => 3,89 ns
.endc
.end
```

Los tres llegan a la mitad de la excursión a la vez, y la sobreoscilación de la línea (0,16 V) queda entre la del modelo LC (0,23 V) y la del condensador solo (ninguna). Por debajo de la longitud crítica, **la impedancia de la pista no importa**: importan su capacidad y su inductancia de lazo (capítulo 9). Por eso en casi todas las pistas de una placa con un microcontrolador de 16 MHz no tiene sentido calcular ninguna impedancia.

## Qué pistas de una placa son líneas

La pregunta se responde pista por pista con tres datos: el tiempo de subida de la señal, la longitud y la velocidad en su capa. Las pistas de un microcontrolador de 8 bits en una placa de pocos centímetros casi nunca lo son. Los **cables** casi siempre: un metro son unos 5 ns, y por eso los buses que salen de la placa (RS-485, CAN, USB) definen la impedancia del cable y su terminación (capítulo 14). USB *full speed*, con 4 ns, tiene una longitud crítica de unos 11 cm: las pistas hasta el CH340C de la placa del capítulo 15 miden mucho menos, pero el cable puede medir metros (la especificación limita su retardo a 26 ns). Y un reloj digital que recorre la placa hacia varios receptores es la primera pista que hay que vigilar: lleva flancos en cada ciclo y un rebote cerca del umbral cuenta como un flanco de más.

## En la mesa

Necesitas un generador de funciones con salida de 50 Ω (el del capítulo 20 de *Circuitos*), un osciloscopio de dos canales, dos cables coaxiales de 50 Ω con conectores BNC, uno de unos 2 m y otro de unos 20 cm, y una T de BNC. El coaxial habitual de laboratorio, con dieléctrico de polietileno macizo (εr ≈ 2,25), tiene un factor de velocidad de 1/√2,25 ≈ 0,66; si el tuyo es de espuma, será mayor y el retardo, menor.

1. Configura el generador con una onda cuadrada de 1 MHz, de 0 a 1 V **con la carga de 50 Ω** (mira el ajuste de carga del generador), y su tiempo de subida más corto. Busca ese tiempo en el manual del generador; la simulación usa 10 ns como hipótesis.
2. Pon la T en la salida del generador. Por un lado, el canal 1 del osciloscopio; por el otro, el cable de 2 m, cuyo extremo lejano va al canal 2 con otro cable o una sonda. El extremo lejano queda abierto (solo con la entrada de alta impedancia del osciloscopio).
3. Mide en el canal 1 la escalera: un primer escalón y, al cabo de un tiempo, el resto del flanco. Mide en el canal 2 cuándo llega el flanco respecto al canal 1.
4. Cambia el cable de 2 m por el de 20 cm y repite.

El retardo esperado y la simulación del montaje, con el osciloscopio como 10 MΩ y 12 pF (una sonda ×10 típica; usa la de tu sonda):

```python
print(round(2 / (0.66 * C0) * 1e9, 1), "ns en 2 m")    # => 10.1 ns en 2 m
print(round(0.2 / (0.66 * C0) * 1e9, 1), "ns en 20 cm")  # => 1.0 ns en 20 cm
```

```spice
Generador de 50 ohmios y dos metros de coaxial abierto
Vg g 0 pulse(0 2 0 10n 10n 500n 1u)
Rg g a 50
T1 a 0 b 0 Z0=50 TD=10.1n
Rsonda b 0 10meg
Csonda b 0 12p
.control
tran 0.1n 100n
meas tran meseta find v(a) at=16n
meas tran final find v(b) at=40n
meas tran llega when v(b)=1 rise=1
meas tran sale when v(a)=0.5 rise=1
let retardo = llega - sale
print meseta  $ => 1 V
print final  $ => 2 V
print retardo  $ => 10,7 ns ±2 %
.endc
.end
```

La fuente vale 2 V en vacío porque así es un generador ajustado a «1 V sobre 50 Ω»: por dentro, 2 V detrás de 50 Ω.

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Primer escalón en la entrada del cable (2 m) | 1 V, la mitad del final | divisor de 50 Ω entre generador y línea |
| Duración del escalón | unos 20 ns (dos veces el retardo) menos el flanco | cálculo del retardo |
| Tensión final en los dos extremos | 2 V | el reflejo del extremo abierto |
| Retraso del canal 2 respecto al 1 | unos 10,7 ns (10,1 del cable y el resto de la sonda) | simulación |
| Con el cable de 20 cm | sin escalón visible: el reflejo vuelve en 2 ns, dentro del flanco | cálculo y simulación |

![Gráfica de tensión frente al tiempo, de 0 a 60 ns, del montaje con el generador de 50 Ω y el coaxial abierto. En azul, la entrada del cable de 2 m: sube a 1 V en los 10 ns del flanco, se queda en 1 V hasta los 20 ns y entonces sube a 2 V, adonde llega a los 30 ns. En amarillo, el extremo abierto: no se mueve hasta los 10 ns y entonces sube directamente de 0 a 2 V en otros 10 ns. En gris discontinuo, la entrada con un cable de 20 cm: sube de 0 a 2 V casi como el flanco, con solo un cambio de pendiente, sin escalón.](figures/12-coax-staircase.svg "Lo que se ve en los dos extremos del coaxial abierto: la escalera en la entrada y el doble en el extremo")

Con el cable corto, del reflejo solo queda un cambio de pendiente: el cable se comporta como un nudo. Con el largo, la escalera mide el retardo; es el principio del **reflectómetro en el dominio del tiempo** (TDR), que localiza defectos por el tiempo hasta su reflejo (capítulo 13).

## Avería

Montas la práctica anterior y te encuentras con esto:

- El generador marca 1 V de amplitud, pero el canal 2 (el extremo abierto) mide 2 V.
- El canal 1, en la entrada del cable, sube primero a 1 V y unos 20 ns después a 2 V.
- Quitas el cable y conectas el generador directamente al osciloscopio con un latiguillo corto: el osciloscopio mide 2 V.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

No hay ninguna avería: el generador está configurado para una **carga de 50 Ω** y el osciloscopio es una carga de alta impedancia. Por dentro, el generador es una fuente de 2 V con 50 Ω en serie; la amplitud que muestra en pantalla es la que habría sobre una carga de 50 Ω, la mitad. Sin carga, la tensión es la de la fuente, 2 V:

```python
v_fuente, r_gen = 2.0, 50
for carga in (50, 1e6):
    print(round(v_fuente * carga / (carga + r_gen), 3))
# 1.0 con 50 Ω · 2.0 con el osciloscopio
print(round(v_fuente * 1e6 / (1e6 + r_gen), 3))  # => 2.0
```

La escalera del canal 1 es el mismo fenómeno visto en el tiempo: mientras la onda va por el cable, el generador ve los 50 Ω de la línea y su salida es 1 V; cuando vuelve el reflejo del extremo abierto, ve el circuito abierto y su salida es 2 V. Para que el generador marque la amplitud real, cambia su ajuste de carga a «alta impedancia» (*High Z*), o pon una resistencia de 50 Ω en el extremo del cable: entonces el extremo no refleja nada, la escalera desaparece y los dos canales miden 1 V. Esa resistencia es una terminación, y es el tema del capítulo 13.
</details>

## Resumen

- Una señal recorre una pista a `c/√εeff`: unos 6 ps/mm en una microstrip del apilado de referencia (`εeff ≈ 3,18`) y unos 7 ps/mm en una capa interior. La corriente de retorno avanza con el frente, por el plano y justo debajo de la pista.
- Lo que decide si una pista es una línea de transmisión es el **tiempo de subida** del flanco, no la frecuencia de la señal: una UART a 9600 baudios tiene los mismos flancos que un reloj de 16 MHz. La frecuencia de rodilla, `0,5/tr`, resume el contenido espectral del flanco.
- Regla práctica: la pista es un **nudo** si su retardo es menor que `tr/6`, y una **línea** si es mayor. Con flancos de 5 ns, unos 14 cm en una microstrip; con 1 ns, menos de 3 cm.
- Los datos de tiempo de subida salen de las hojas de datos (8 ns típicos en el 74HC04 a 4,5 V; de 4 a 20 ns en un emisor USB *full speed*). La del ATmega328P no lo da: este libro usa 5 ns como hipótesis.
- En una línea con el extremo abierto y un emisor de baja impedancia, el receptor ve una sobreoscilación que crece con la longitud hasta un máximo que se calcula con el divisor de impedancias y la duplicación en el extremo, y luego un *ringing* con escalones de dos veces el retardo.
- Por debajo de la longitud crítica, una pista es una capacidad (unos 0,12 pF/mm en la microstrip de 50 Ω) y una inductancia (unos 0,3 nH/mm), y su impedancia no importa.
- Cambiar un chip por otro con flancos más rápidos puede convertir en líneas de transmisión pistas que antes no lo eran.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que su placa «no es de alta velocidad» porque su bus SPI va a 1 MHz. Las pistas de SCK miden 25 cm y el microcontrolador tiene flancos de 2 ns. ¿Tiene razón?</summary>

No: importan los flancos. Con 2 ns:

```python
print(round(longitud_critica_cm(2), 1), "cm")  # => 5.6 cm
```

Unos 5,6 cm, y la pista mide 25: es una línea de transmisión, con sobreoscilación y *ringing* si el emisor tiene menos resistencia que la pista. En SCK es peligroso: un rebote que cruce el umbral cuenta como un flanco de reloj de más y desplaza toda la trama. La solución del capítulo 13 es una resistencia en serie junto al emisor.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Cuál es la longitud crítica para el mismo flanco de 5 ns en una placa de dos capas, con la pista sobre el plano de la otra cara (εeff ≈ 3,37 para una pista de 50 Ω, según el capítulo 13)? ¿Y en una capa interior de FR-4?</summary>

Basta con cambiar la velocidad:

```python
for e in (3.37, 4.4):
    print(round(longitud_critica_cm(5, retardo_ps_mm(e)), 1))
# 13.6 en dos capas · 11.9 en una capa interior
print(round(longitud_critica_cm(5, retardo_ps_mm(4.4)), 1))  # => 11.9
```

Unos 13,6 cm en dos capas y 11,9 cm en una capa interior: la velocidad depende de la raíz de la permitividad, y la longitud crítica la decide sobre todo el flanco. Lo que sí cambia mucho entre dos y cuatro capas es la anchura para una impedancia dada (capítulo 13).
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un esquema que tiene, en cada salida de reloj de un chip, una resistencia de 33 Ω en serie «porque lo pone la nota de aplicación». La placa es pequeña y las pistas no pasan de 3 cm. ¿Sobran?</summary>

Depende del flanco: búscalo en la hoja de datos. Con flancos de 0,5 ns:

```python
print(round(longitud_critica_cm(0.5) * 10), "mm")  # => 14 mm
```

Unos 14 mm, y las pistas miden 30: son líneas y la resistencia (una **terminación serie**, capítulo 13) sirve justo para eso. Con flancos de 5 ns, la longitud crítica sería de 14 cm y apenas afectaría a las reflexiones, aunque suaviza los flancos y baja las emisiones (capítulo 17). Al revisar un diseño, propio o generado por una herramienta, no quites una resistencia de un reloj sin hacer esta cuenta.
</details>
