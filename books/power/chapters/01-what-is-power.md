# Qué es la electrónica de potencia

El cargador del portátil cabe en la mano, entrega 65 W y apenas se templa. Un regulador lineal que diera esos mismos 65 W bajando de 20 a 5 V tendría que deshacerse de casi 200 W de calor: necesitaría un disipador del tamaño de un libro y un ventilador. La diferencia entre los dos no está en los materiales, sino en una idea: en lugar de **frenar** la energía que sobra, el cargador la **conmuta**, abre y cierra un interruptor cientos de miles de veces por segundo y deja que una bobina y un condensador alisen el resultado.

Este libro trata de mover energía: de una pila a un motor, de un panel solar a una batería, de 12 V a 5 V, con las mínimas pérdidas posibles. Este capítulo plantea el problema (disipar frente a conmutar), pone las cifras que importan (rendimiento, pérdidas, calor), cuenta las normas de seguridad que cambian cuando las corrientes son de amperios y presenta `potencia.lib`, la biblioteca de modelos de componentes con la que se simula todo el libro. En la mesa medirás el rendimiento de un regulador lineal y sentirás (con un termopar, no con el dedo) adónde va la energía que falta.

## Mover energía, no información

En los libros anteriores, los circuitos manejaban **información**: el ATmega328P de *Electrónica digital y microcontroladores* consume unos miliamperios y lo que importa es qué bits salen por sus patillas; el amplificador de *Electrónica analógica* importa por la forma de la señal, no por los milivatios que gasta. En **electrónica de potencia** la protagonista es la energía misma: cuántos vatios llegan a la carga y cuántos se quedan por el camino.

Eso cambia las preguntas. La forma de onda en un convertidor es una cuadrada fea con picos, y da igual: lo que cuenta es que la tensión media de salida sea la correcta y que el rendimiento sea alto. Una resistencia de 10 mΩ, despreciable en un amplificador, con 10 A disipa 1 W y se nota. El calor deja de ser un detalle de la hoja de datos y pasa a decidir el tamaño, el precio y la vida del aparato.

Lo encuentras en todas partes: el cargador del móvil y del portátil, el regulador que baja los 5 V del USB a los 3,3 V de un microcontrolador, el controlador de un motor de dron o de patinete, el cargador de una batería de litio, el inversor de una placa solar, la fuente de un ordenador. Y lo que la IA te propone al pedirle «un circuito para mover un motor de 12 V con un Arduino» es casi siempre electrónica de potencia: MOSFET, diodos, disipadores, condensadores con una corriente de rizado que soportar. Saber revisar ese esquema es saber de dónde salen los vatios y adónde van.

## El rendimiento y las pérdidas

El **rendimiento** (o eficiencia) de un convertidor es la potencia que entrega dividida entre la que toma: `η = Psal / Pent`. Lo que falta, `Pent − Psal`, son las **pérdidas**, y las pérdidas se convierten en calor dentro del convertidor (el efecto Joule del capítulo 4 de *Circuitos*). Una cifra lo resume todo, pero conviene darle la vuelta: lo que importa para el diseño no es el rendimiento, sino **cuántos vatios de calor** hay que sacar.

```python
def perdidas(p_sal, eta):
    """Vatios que se convierten en calor para entregar p_sal con rendimiento eta."""
    return p_sal / eta - p_sal

for eta in (0.42, 0.80, 0.90, 0.95):
    print(f"η = {eta:.0%}: {perdidas(65, eta):5.1f} W de calor para entregar 65 W")
print(round(perdidas(65, 0.90) / perdidas(65, 0.95), 2))  # => 2.11
```

```text
η = 42%:  89.8 W de calor para entregar 65 W
η = 80%:  16.2 W de calor para entregar 65 W
η = 90%:   7.2 W de calor para entregar 65 W
η = 95%:   3.4 W de calor para entregar 65 W
```

Pasar del 90 % al 95 % parece un detalle de cinco puntos, pero **divide el calor por dos**: el disipador puede ser la mitad, o el cargador puede ser la mitad de grande con la misma temperatura. Por eso los fabricantes pelean por cada punto de rendimiento, y por eso esta disciplina se obsesiona con las pérdidas: cada capítulo del libro te enseña a calcular una de ellas.

En aparatos con batería, el rendimiento se convierte además en autonomía: con un 95 % en lugar de un 80 %, la misma batería dura un 19 % más (`0,95/0,80 = 1,19`), sin tocar nada más.

## Disipar: el regulador lineal

La forma más sencilla de bajar 12 V a 5 V es poner algo en serie que **se coma** los 7 V que sobran. Un regulador lineal (capítulo 5) hace exactamente eso: un transistor en serie con la carga trabaja como una resistencia variable, y un lazo de realimentación la ajusta para que en la salida haya siempre 5 V. La corriente que sale es la misma que entra (salvo los pocos miliamperios que consume el propio regulador), así que:

```python
def lineal(v_ent, v_sal, i_sal, i_q=0.0):
    """Potencias de un regulador lineal: entrada, salida, calor y rendimiento."""
    p_ent = v_ent * (i_sal + i_q)
    p_sal = v_sal * i_sal
    return p_ent, p_sal, p_ent - p_sal, p_sal / p_ent

p_ent, p_sal, calor, eta = lineal(12, 5, 1.0)
print(p_ent, p_sal, calor)  # => 12.0 5.0 7.0
print(f"{eta:.1%}")  # => 41.7%
# El rendimiento de un lineal nunca pasa de v_sal / v_ent:
print(round(lineal(5.5, 5, 1.0)[3], 3), round(5 / 5.5, 3))  # => 0.909 0.909
```

Con 12 V de entrada, 5 V y 1 A de salida, el regulador convierte en calor **7 W**, más de lo que entrega. El rendimiento es, como mucho, `Vsal/Vent`: ninguna mejora del circuito lo cambia, porque la caída de 7 V por 1 A está en la propia definición del método. Cuando la entrada está muy cerca de la salida (5,5 V a 5 V), un lineal da un 91 % y es imbatible en sencillez y en ruido; cuando la diferencia es grande, es una estufa.

## Conmutar: el interruptor ideal no disipa

La salida del problema está en una propiedad de los interruptores. La potencia que disipa un componente es `P = V · I`, la tensión entre sus terminales por la corriente que lo atraviesa. Un interruptor **cerrado** ideal tiene corriente pero tensión cero; uno **abierto** tiene tensión pero corriente cero. En los dos estados, el producto es cero: **un interruptor ideal no disipa nada**, por mucha potencia que controle. El transistor del regulador lineal disipa precisamente porque está a medio camino, con tensión y corriente a la vez.

Si abres y cierras un interruptor entre 12 V y una carga, la carga recibe 12 V una parte del tiempo y 0 V el resto: es el PWM del capítulo 14 de *Electrónica digital*. La fracción del periodo que el interruptor está cerrado es el **ciclo de trabajo** `D`, y el valor **medio** de la tensión es `D · 12 V`:

```python
def media_pwm(v_alta, d):
    """Valor medio de una onda cuadrada entre 0 y v_alta con ciclo de trabajo d."""
    return v_alta * d

print(media_pwm(12, 5 / 12))  # => 5.0
print(round(media_pwm(12, 0.43), 2))  # => 5.16
```

Pero una carga que recibe 12 V a ratos no recibe «5 V»: un microcontrolador alimentado así se reiniciaría en cada flanco. Falta **filtrar**: quedarse con la media y quitar la cuadrada. Un filtro RC, como el DAC improvisado del capítulo 14 de *Electrónica digital*, lo haría disipando en la resistencia, que es justo lo que queremos evitar. La solución es un filtro **LC**: una bobina en serie y un condensador en paralelo, dos componentes que almacenan energía y la devuelven sin disiparla (idealmente). La bobina se opone a los cambios de corriente (capítulo 15 de *Circuitos*), así que la corriente que la cruza es casi continua; el condensador se opone a los cambios de tensión, así que la salida es casi continua.

Cuando el interruptor se abre, la corriente de la bobina no puede pararse de golpe (si lo intentas, aparece el pico de tensión del capítulo 15 de *Circuitos*): necesita un camino. Lo pone un **diodo** de masa al nodo de conmutación, que conduce mientras el interruptor está abierto. Con el interruptor (un MOSFET), el diodo, la bobina y el condensador tienes el convertidor reductor o **buck**, el protagonista de la parte III.

![Esquema eléctrico del buck de referencia del libro. Una fuente Vin de 12 V, con el condensador Cin de 22 µF en paralelo, alimenta la fuente del MOSFET de canal P M1 (modelo MIRF9540N); su puerta recibe una señal que alterna entre 12 V y 0 V a 100 kHz. El drenador de M1 es el nodo de conmutación sw. Del nodo sw baja el diodo Schottky D1 (DSS34) hasta masa, con el ánodo en masa y el cátodo en sw. De sw sale la bobina L de 100 µH, con 50 mΩ de resistencia de hilo, hasta el nodo de salida sal, donde están el condensador Cout de 100 µF, con 50 mΩ de resistencia serie, y la carga de 5 Ω, ambos a masa.](figures/01-reference-buck.svg "El buck de referencia del libro: el MOSFET conmuta, el diodo da paso a la corriente de la bobina cuando el MOSFET se abre y el filtro LC se queda con la media")

Este es el **buck de referencia** del libro, el que se analiza en la parte III, se controla en la IV y acaba cargando una batería en el capítulo 28: 12 V de entrada, 5 V y 1 A de salida, 100 kHz. El MOSFET es de canal P (de ahí que su puerta tenga que bajar a 0 V para que conduzca y volver a 12 V para que se abra); el capítulo 8 explica cómo se mueve esa puerta. Aquí la mueve una fuente de pulsos ideal. Simulado con los modelos del libro, que se presentan más abajo (el bloque `potencia.lib` es el primero del capítulo que lo usa):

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
Buck de referencia: 12 V a 5 V con D = 0,43
.include potencia.lib
Vin vin 0 12
Cin vin 0 22u
Vg g 0 PULSE(12 0 0 20n 20n 4.3u 10u)
M1 sw g vin vin MIRF9540N
D1 0 sw DSS34
L1 sw l 100u
RL1 l sal 50m
C1 sal c 100u
RC1 c 0 50m
Rcarga sal 0 5
.control
tran 20n 8m 0 20n uic
meas tran vsal avg v(sal) from=7m to=8m
meas tran rizado pp v(sal) from=7.9m to=8m
meas tran ient avg i(vin) from=7m to=8m
let ps = v(sal)*v(sal)/5
meas tran psal avg ps from=7m to=8m
let pent = -12*ient
let eta = psal/pent
print vsal  $ => 4,90 V
print rizado  $ => 15 mV ±10 %
print pent  $ => 5,11 W
print eta  $ => 0,941
.endc
.end
```

`Vg` es la puerta: baja a 0 V (MOSFET cerrado) durante 4,3 µs de cada 10 µs, un ciclo de trabajo del 43 %. La salida queda en 4,90 V, con 15 mV de rizado pico a pico, y el rendimiento es del **94 %**: para entregar 4,8 W toma 5,1 W y pierde unos 0,3 W, frente a los casi 7 W del lineal. La media ideal sería `0,43 · 12 = 5,16 V`; los 0,26 V que faltan se van en la caída del diodo durante la parte del ciclo en que conduce, en la resistencia del MOSFET y en la de la bobina, y son también la mayor parte de esas pérdidas. Calcularlas una a una es el trabajo de los capítulos 7 y 12.

!!! nota "Por qué no todo es conmutado"
    Conmutar tiene precio: más componentes, una bobina que ocupa sitio, un nodo de conmutación que salta 12 V cada pocos microsegundos y radia interferencias (capítulo 26), y una salida con rizado. Para bajar 5 V a 3,3 V con 50 mA, o para alimentar una etapa analógica sensible, el lineal sigue ganando. El capítulo 5 dice cuándo basta y cuándo no.

## Las magnitudes cambian: corrientes, calor y energía almacenada

En potencia, cosas que en los libros anteriores eran despreciables pasan a mandar:

- **Las resistencias pequeñas**. Un MOSFET de 20 mΩ, una pista, un cable, el contacto de una pinza de cocodrilo: con 5 A, 20 mΩ son 0,1 V de caída y 0,5 W de calor. El capítulo 4 de *Circuitos* calculó la caída en un cable USB; aquí aparece en cada conexión.
- **El calor y su tiempo**. Un componente no se quema por la potencia que disipa, sino por la temperatura que alcanza su interior, y esa temperatura tarda segundos o minutos en subir. El capítulo 2 lo convierte en un circuito que se puede calcular y simular.
- **La energía almacenada**. Una bobina con corriente guarda `½·L·I²`; un condensador cargado, `½·C·V²`. Pueden ser pocos milijulios, pero liberados en nanosegundos son kilovatios de pico:

```python
def energia_bobina(l, i):
    return 0.5 * l * i ** 2

def energia_condensador(c, v):
    return 0.5 * c * v ** 2

e_l = energia_bobina(100e-6, 1.2)          # la bobina del buck, en su pico de corriente
e_c = energia_condensador(1000e-6, 24)     # un electrolítico de 1000 µF cargado a 24 V
print(round(e_l * 1e6), "µJ")  # => 72 µJ
print(round(e_c, 3), "J")  # => 0.288 J
print(round(e_c / 1e-6 / 1000), "kW si se descarga en 1 µs")  # => 288 kW si se descarga en 1 µs
```

Ese electrolítico, cortocircuitado con un destornillador, no te electrocuta (24 V no atraviesan la piel), pero suelta 0,29 J en el punto del cortocircuito: un chispazo que funde la punta del destornillador y salpica metal. Lo mismo pasa con una batería, sin el límite de energía: la batería sigue dando corriente hasta que algo se funde o arde.

## Seguridad en la mesa

Todo el libro trabaja con baja tensión: fuentes de laboratorio de hasta 24 V, USB, pilas, una celda LiFePO4 protegida y un panel solar pequeño. **Nada de este libro usa la red de 230 V**: el capítulo 27 explica cómo se pasa de la red a la placa, solo en teoría, y por qué una fuente de red no se abre. Con baja tensión no hay riesgo de electrocución, pero las corrientes de amperios traen los suyos:

1. **Usa una fuente de laboratorio con límite de corriente** y ajústalo siempre un poco por encima de lo que esperas. Es tu fusible inteligente: si hay un cortocircuito o un componente al revés, la fuente baja la tensión y no se quema nada. Una batería o un cargador de móvil no tienen ese límite.
2. **Las superficies calientes**. Un TO-220 que disipa 2 W sin disipador pasa de 100 °C; una resistencia de potencia trabajando a su potencia nominal puede pasar de 200 °C (mira la curva de subida de temperatura de su hoja de datos). Mide con el termopar del multímetro, nunca con el dedo, y no las apoyes sobre la protoboard, que se funde.
3. **Las baterías de litio**. Celdas siempre con protección, nunca en cortocircuito, nunca cargadas sin un cargador que controle la tensión y la corriente, y nunca perforadas, aplastadas ni calentadas. El capítulo 23 explica por qué se incendian y por qué el proyecto final usa LiFePO4.
4. **Los condensadores cargados y las bobinas**. Descarga los electrolíticos grandes con una resistencia (no con un destornillador) y respeta su polaridad y su tensión: un electrolítico al revés se calienta y puede abrirse. Al cortar la corriente de una bobina, un motor o un relé aparece un pico de tensión que destruye transistores (capítulo 10).
5. **La protoboard y los cables finos** no están pensados para amperios: sus contactos se calientan. A partir de medio amperio, mejor bornas, cables cortos y gruesos y soldadura. Comprueba la corriente máxima de tu protoboard y de tus cables en sus especificaciones.

## La biblioteca de modelos: potencia.lib

ngspice no sabe qué es un IRLZ44N. Sabe resolver las ecuaciones de un MOSFET genérico, o de un diodo genérico, con una lista de parámetros; un **modelo** es esa lista con números concretos. Como en *Electrónica analógica* (capítulo 1), este libro no usa los modelos de los fabricantes, que suelen ser cajas negras con licencias restrictivas, sino **modelos propios**, aproximados y ajustados a valores típicos de las hojas de datos. Están en `potencia.lib`, el bloque que has visto más arriba: cada capítulo que simula lo repite tal cual en su primer bloque ```` ```spice ```` y los circuitos lo cargan con `.include potencia.lib`.

| Modelo | Qué imita | Valores de la hoja de datos que reproduce |
|---|---|---|
| `MIRLZ44N` | MOSFET de canal N de nivel lógico, 55 V, en TO-220 (IRLZ44N) | R_DS(on) por debajo de los máximos de 22 mΩ a 10 V, 25 mΩ a 5 V y 35 mΩ a 4 V; V_GS(th) entre 1 y 2 V; C_iss de unos 1700 pF |
| `MIRF9540N` | MOSFET de canal P, −100 V, en TO-220 (IRF9540N) | R_DS(on) por debajo de 117 mΩ a −10 V; V_GS(th) entre −2 y −4 V |
| `DSS34` | diodo Schottky de 40 V y 3 A (SS34) | caída directa por debajo de 0,5 V a 3 A |
| `D1N4007` | diodo rectificador de 1000 V y 1 A (1N4007) | caída directa por debajo de 1,1 V a 1 A; 15 pF de capacidad; recuperación lenta |
| `D1N4148` | diodo de señal rápido (1N4148) | 1 V como mucho a 10 mA; 4 pF; recuperación de pocos nanosegundos |
| `DSMAJ15A` | diodo supresor de transitorios de 15 V (SMAJ15A) | ruptura a 16,7 V con 1 mA |
| `DLEDR`, `Q2N3904`, `Q2N3906` | LED rojo y bipolares de señal | los mismos de *Electrónica analógica* |
| `SWIDEAL` | interruptor ideal controlado por tensión | — |

Las cifras salen de las hojas de datos de Infineon (IRLZ44NPbF e IRF9540NPbF) y de Vishay (SS32–SS36, 1N4001–1N4007 y 1N4148); la del SMAJ15A, de la de Diodes Incorporated. Los **MOSFET** usan el modelo `VDMOS` de ngspice, pensado para MOSFET verticales de potencia (capítulo 3): `Vto` es la tensión umbral; `Kp` y `Lambda`, la ganancia del canal y su leve dependencia de V_DS; `Rd` y `Rs`, las resistencias del drenador y la fuente, que dominan la R_DS(on) cuando la puerta está bien cargada; `Rg`, la resistencia interna de la puerta; `Ksubthres`, cómo de suave es el paso por debajo del umbral. Las capacidades llevan su propio apartado: `Cgs` es fija y `Cgd` varía entre `Cgdmax` (con poca tensión entre drenador y puerta) y `Cgdmin` (con mucha), con `A` como forma de la transición; esa capacidad variable es la meseta de Miller del capítulo 7. `Is`, `N`, `Rb`, `Cjo`, `Vj`, `M` y `Tt` describen el **diodo interno** entre fuente y drenador, con su recuperación inversa, y `BV`, la tensión de ruptura.

Los **diodos** usan el modelo de diodo de *Electrónica analógica* (capítulo 2): `IS` y `N` fijan la curva exponencial, `RS` la resistencia serie que domina con corrientes de amperios, `CJO`, `VJ` y `M` la capacidad de la unión, `TT` el tiempo de tránsito que da la recuperación inversa (4 µs en el 1N4007, nada en el Schottky, que no la tiene: capítulo 3), y `BV` e `IBV` la ruptura. En el `DSMAJ15A`, `NBV` suaviza el codo de ruptura.

Una primera comprobación: la R_DS(on) de los dos MOSFET con 1 A, y la caída de los diodos de potencia y de señal (`I1 0 d 1` empuja 1 A hacia el drenador; la de canal P se mide con la corriente al revés):

```spice
Primera prueba de potencia.lib
.include potencia.lib
Vg g 0 10
I1 0 d 1
M1 d g 0 0 MIRLZ44N
Vgp gp 0 -10
I2 dp 0 1
M2 dp gp 0 0 MIRF9540N
I3 0 a 1
D3 a 0 DSS34
I4 0 b 1
D4 b 0 D1N4007
I5 0 c 10m
D5 c 0 D1N4148
I6 0 k 1m
D6 0 k DSMAJ15A
.control
op
print v(d)/1  $ => 15,4 m
print -v(dp)/1  $ => 93,2 m
print v(a)  $ => 0,372 V
print v(b)  $ => 0,963 V
print v(c)  $ => 0,727 V
print v(k)  $ => 16,7 V
.endc
.end
```

R_DS(on) de 15,4 mΩ y 93 mΩ, por debajo de los máximos de la hoja (22 y 117 mΩ): la hoja garantiza un **máximo** y el modelo imita una pieza **típica**. El Schottky cae 0,37 V con 1 A, frente a los 0,96 V del rectificador de silicio: la diferencia entre los dos, por la corriente media de un convertidor, es pérdida pura, y es la razón de que el buck de referencia use un Schottky.

Lo que los modelos **dejan fuera** importa tanto como lo que incluyen: el efecto de la temperatura en casi todo (solo la R_DS(on) del `MIRLZ44N` sube con el calor, con `trd1`, en torno a 1,5 veces de 25 a 100 °C, como la figura 4 de su hoja: capítulo 2), la corriente de fugas del Schottky, que crece mucho con el calor, las inductancias de las patillas y la dispersión entre ejemplares. El modelo del SMAJ15A rompe en 16,7 V con 1 mA, el mínimo de la hoja, y su resistencia serie lo lleva a unos 23,6 V con los 16,4 A del pulso de prueba, por debajo de los 24,4 V máximos que garantiza. Cuando un resultado dependa de algo que el modelo no tiene, el capítulo lo dirá.

## El mapa del libro y cómo se trabaja

Este es el cuarto libro de la serie de electrónica, después de *Circuitos*, *Electrónica digital y microcontroladores* y *Electrónica analógica*, y los cita cuando un concepto ya se explicó allí. Tiene cinco partes:

1. **Los cimientos** (capítulos 1–6): pérdidas y calor, los semiconductores de potencia, bobinas y condensadores de potencia y los reguladores lineales, hasta una fuente regulada con disipador.
2. **Conmutar** (7–11): el MOSFET como interruptor rápido, los drivers de puerta, el puente H y los motores de continua, las cargas inductivas y las protecciones, hasta un puente H gobernado por el ATmega.
3. **Convertidores de continua** (12–17): buck, boost y buck-boost, cómo se eligen sus componentes, los convertidores aislados y las bombas de carga, y un simulador de convertidores en Python.
4. **Controlar un convertidor** (18–22): el modelo promediado, el control en modo tensión y en modo corriente, y el control digital con el ATmega, hasta un buck de 12 a 5 V controlado por firmware.
5. **Energía en el mundo real** (23–28): baterías, cargadores, motores paso a paso y *brushless*, interferencias y *layout*, la red eléctrica (solo teoría) y un cargador solar con MPPT.

Cada circuito pasa, como en los libros anteriores, por cuatro fases: **cálculo** a mano (en Python cuando hay números), **simulación** con ngspice y `potencia.lib`, **la mesa** (montar, medir y comparar con lo esperado) y **la avería** (un síntoma con sus medidas, para razonar de la medida a la causa). Ningún valor de este libro se ha medido: están calculados o simulados, y cada práctica dice cuánto puede apartarse tu medida. El firmware del ATmega328P se escribe en C con avr-gcc, sin Arduino, como en *Electrónica digital*, y se prueba en el simulador simavr.

El material básico, además del multímetro (mejor con termopar tipo K), el osciloscopio y el generador de los libros anteriores: una **fuente de laboratorio regulable** de hasta 24 V y al menos 3 A con límite de corriente; MOSFET IRLZ44N e IRF9540N; diodos SS34, 1N4007, 1N4148 y SMAJ15A; reguladores LM7805, LM317, LM2940 y MCP1700; resistencias de potencia (de 5 y 10 W) de unos pocos ohmios a 47 Ω; disipadores para TO-220 con pasta térmica, aislantes y tornillería; bobinas de potencia de 100 µH; electrolíticos y cerámicos variados; la placa con el ATmega328P y el operacional LM358 de los libros anteriores. Cada parte añade lo suyo (un motor de continua, una celda LiFePO4 con su protección, un panel solar pequeño) y lo dice al empezar.

## En la mesa

Vas a medir el rendimiento de un regulador lineal de 12 V a 5 V y comprobar adónde va la potencia que falta. El LM7805 es un regulador lineal de salida fija de 5 V; en TO-220, sus patillas son 1 entrada, 2 masa y 3 salida. Su hoja de datos (Texas Instruments, familia LM340/LM7805) mide todas sus características con 0,22 µF en la entrada y 0,1 µF en la salida, así que móntalos tal cual, pegados a sus patillas.

![Esquema eléctrico de la práctica. La fuente de laboratorio de 12 V alimenta, a través de un amperímetro A en serie, el nudo ent. En ent hay un voltímetro V1 a masa y un condensador de 0,22 µF a masa, y ent va a la patilla 1 (IN) del LM7805. Su patilla 2 (GND) va a masa. Su patilla 3 (OUT) es el nudo sal, con un voltímetro V2 a masa, un condensador de 0,1 µF a masa y la carga de 47 Ω y 2 W a masa.](figures/01-linear-bench.svg "La práctica: un LM7805 de 12 a 5 V, con la corriente de entrada medida en serie y las dos tensiones")

Ajusta la fuente a 12 V con un límite de 200 mA, monta el circuito con el LM7805 en el aire (sin apoyar en la protoboard) y una carga de 47 Ω y 2 W o más. Mide V1, V2 y la corriente de entrada; calcula las potencias. Deja el circuito diez minutos y mide la temperatura de la lengüeta metálica con el termopar, sujeto con un poco de cinta de Kapton o con una pinza.

Lo esperado, con la tolerancia de la tensión de salida (±4 % para el LM7805, según su hoja), la de la carga (±5 %) y la corriente de reposo del regulador, que la hoja limita a 8 mA a 25 °C (no da un valor típico: el cálculo nominal usa 4 mA):

```python
import itertools

def practica(v_sal, r_carga, i_q, v_ent=12.0):
    i_carga = v_sal / r_carga
    p_ent = v_ent * (i_carga + i_q)
    p_sal = v_sal * i_carga
    return i_carga + i_q, p_ent, p_sal, p_ent - p_sal, p_sal / p_ent

i_ent, p_ent, p_sal, p_reg, eta = practica(5.0, 47, 0.004)
print(round(i_ent * 1000, 1), "mA")  # => 110.4 mA
print(round(p_sal, 3), round(p_reg, 3), f"{eta:.1%}")  # => 0.532 0.793 40.2%
casos = [practica(v, r, iq) for v, r, iq in itertools.product((4.8, 5.2), (44.65, 49.35), (0.0, 0.008))]
print(f"{min(c[4] for c in casos):.1%} a {max(c[4] for c in casos):.1%}")  # => 37.0% a 43.3%
print(f"{min(c[3] for c in casos):.2f} a {max(c[3] for c in casos):.2f} W")  # => 0.70 a 0.89 W
```

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| V2 (salida) | 5,0 V | 4,8–5,2 V |
| Corriente de entrada | 110 mA | 97–125 mA |
| Rendimiento | 40 % | 37–43 % |
| Potencia en el regulador | 0,79 W | 0,70–0,89 W |
| Temperatura de la lengüeta (25 °C de ambiente) | entre 45 y 75 °C | depende de cómo esté montado: mira abajo |

El margen de la corriente sale de los mismos casos. La temperatura es la medida menos precisa, y a propósito: la hoja de TI da para el TO-220 una resistencia térmica unión-ambiente de 23,9 °C/W, pero medida con el encapsulado sobre una placa de prueba normalizada que le ayuda a evacuar calor; Infineon da 62 °C/W para un TO-220 en el aire (el del IRLZ44N). Con 0,79 W, eso es una subida de entre 19 y 49 °C. Tu montaje, en el aire y sujeto por las patillas, estará más cerca de la segunda cifra. El capítulo 2 explica de dónde salen estas resistencias térmicas y por qué hay que leer las condiciones de la letra pequeña.

Si tienes un **módulo buck** comercial de 12 a 5 V, repite las medidas con la misma carga: su rendimiento, que viene en las curvas de su hoja de datos, será mucho mayor que el 40 %, y apenas se templará.

## Avería

Un compañero ha cambiado la carga por una resistencia de 10 Ω y 10 W para «probar con medio amperio», sin disipador. Durante unos segundos la salida da 5 V; luego empieza a caer, oscila entre 0 y varios voltios cada pocos segundos, y la corriente de la fuente sube y baja con ella. La lengüeta está tan caliente que la gota de agua que deja caer chisporrotea. El LM7805 no está roto: si lo deja enfriar, vuelve a funcionar un rato.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Es la **protección térmica** del regulador. Con 10 Ω, la carga pide 0,5 A, y el LM7805 tiene que comerse los 7 V que sobran:

```python
p_reg = (12 - 5) * 0.5 + 12 * 0.008
print(round(p_reg, 2), "W")  # => 3.6 W
for r_ja in (23.9, 62):
    print(r_ja, "°C/W:", round(25 + p_reg * r_ja), "°C en la unión")
```

```text
23.9 °C/W: 111 °C en la unión
62 °C/W: 248 °C en la unión
```

Con el TO-220 en el aire, la unión querría llegar a casi 250 °C. Antes, al pasar de 150 °C, la hoja de datos dice que el regulador entra en **apagado térmico**: corta la salida, se enfría unos grados, vuelve a conducir y vuelve a calentarse. De ahí la oscilación lenta, que sigue el ritmo del calor y no el de ninguna señal eléctrica. La gota que chisporrotea dice que la lengüeta pasa de 100 °C.

El regulador se protege a sí mismo (su hoja lo llama «esencialmente indestructible»), pero vivir rozando los 150 °C no le alarga la vida, y la carga recibe una alimentación que se corta: un microcontrolador se reiniciaría sin parar. Las curas, en orden: **un disipador** calculado (capítulo 2), una tensión de entrada más baja (con 8 V, el regulador disiparía 1,5 W en lugar de 3,5 W) o, mejor, **un convertidor conmutado**, que con un 90 % de rendimiento perdería unos 0,3 W.
</details>

## Resumen

- La electrónica de potencia mueve energía, no información: lo que importa es cuántos vatios llegan a la carga y cuántos se convierten en calor por el camino.
- El rendimiento `η = Psal/Pent` engaña: lo que dimensiona un aparato son las pérdidas. Pasar del 90 % al 95 % divide el calor por dos.
- Un regulador lineal frena la energía que sobra: su rendimiento nunca pasa de `Vsal/Vent`. De 12 a 5 V con 1 A, convierte 7 W en calor.
- Un interruptor ideal no disipa (tensión o corriente son cero). Conmutando y filtrando con una bobina y un condensador se obtiene la media sin pérdidas: es el buck, que en simulación baja 12 V a 4,9 V con un 94 % de rendimiento.
- En potencia mandan las resistencias de miliohmios, la temperatura y su tiempo, y la energía almacenada en condensadores, bobinas y baterías.
- Seguridad: fuente con límite de corriente, nada de 230 V, cuidado con las superficies calientes, las baterías de litio y los condensadores cargados.
- `potencia.lib` es la biblioteca de modelos del libro, ajustada a valores típicos de las hojas de datos de Infineon, Vishay y Diodes. Imita piezas típicas (por debajo de los máximos garantizados) y deja fuera la temperatura, las fugas y las inductancias parásitas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un cargador USB entrega 10 W con un rendimiento del 85 %. El fabricante saca una versión del 92 %. ¿Cuántos vatios de calor se ahorran? ¿En qué proporción baja la subida de temperatura si la caja no cambia?</summary>

Pérdidas con el 85 %: `10/0,85 − 10 = 1,76 W`. Con el 92 %: `10/0,92 − 10 = 0,87 W`. Se ahorran 0,89 W, y las pérdidas bajan a la mitad (0,87/1,76 ≈ 0,49).

Con la misma caja, la subida de temperatura es proporcional a la potencia que hay que evacuar (es la «ley de Ohm» térmica del capítulo 2): si con el 85 % subía 30 °C sobre el ambiente, con el 92 % subirá unos 15 °C. Siete puntos de rendimiento son la diferencia entre un cargador que quema al tacto y uno templado.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres alimentar un ATmega328P (unos 15 mA a 3,3 V) desde una batería de litio, que va de 4,2 V cargada a 3,5 V casi vacía. Calcula el rendimiento de un regulador lineal en los dos extremos. ¿Merece la pena un convertidor conmutado?</summary>

Con la batería cargada, `η ≤ 3,3/4,2 = 79 %`; casi vacía, `3,3/3,5 = 94 %`. De media, más del 85 %, y con 15 mA las pérdidas son de unos 13 mW en el peor caso (`0,9 V · 15 mA`).

Un convertidor conmutado pequeño tiene rendimientos de ese orden con cargas tan ligeras, porque sus propias pérdidas fijas (la carga de la puerta, la corriente de reposo del control) pesan mucho cuando la potencia es pequeña. Aquí gana el lineal: más barato, sin ruido de conmutación y sin bobina. La condición es que su caída mínima (el *dropout* del capítulo 5) sea menor que 3,5 − 3,3 = 0,2 V, y su corriente de reposo, de pocos microamperios: es el terreno del MCP1700, con 1,6 µA de reposo típicos según su hoja de datos.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone alimentar una tira de LED de 12 V y 2 A desde una fuente de 24 V «con un LM7812 y un disipador pequeño». ¿Qué le contestas, con números?</summary>

El LM7812 tendría que disipar `(24 − 12) · 2 = 24 W`, más su corriente de reposo. Para no pasar de, por ejemplo, 125 °C en la unión con 25 °C de ambiente, la resistencia térmica total unión-ambiente tendría que ser `(125 − 25)/24 ≈ 4,2 °C/W`. Restando la de la unión a la cápsula y la de la pasta térmica (capítulo 2), el disipador necesitaría menos de unos 2 °C/W: un disipador grande con aletas, no uno «pequeño». Y además la hoja de la familia LM7805 especifica 1,5 A de salida, no 2 A.

El rendimiento sería del 50 %: 24 W de calor para entregar 24 W de luz. Lo razonable es un **convertidor buck** de 24 a 12 V (capítulo 12), que con un 90 % perdería unos 2,7 W, o directamente una fuente de 12 V.
</details>
