# Pérdidas y calor

Un MOSFET no se rompe porque «le pase mucha corriente», ni un regulador porque «disipe muchos vatios». Se rompen porque su interior pasa de una temperatura, y la corriente y los vatios solo importan porque la suben. Toda la potencia que un circuito no entrega a su carga se convierte en calor dentro de algún componente, y ese calor tiene que salir: de la unión de silicio a la cápsula, de la cápsula al disipador, del disipador al aire. Si sale peor de lo que entra, la temperatura sube hasta que algo cede.

Este capítulo convierte ese camino en un circuito: los vatios son una corriente, las temperaturas son tensiones y cada obstáculo es una resistencia térmica. Con él calcularás la temperatura de la unión, elegirás un disipador, leerás las curvas térmicas de una hoja de datos (y su letra pequeña), entenderás por qué un componente aguanta pulsos mucho mayores que su potencia continua y por qué un MOSFET caliente se calienta todavía más. En la mesa usarás el diodo interno de un MOSFET como estufa y, a la vez, como termómetro de su propia unión.

## Adónde va la potencia

Las pérdidas de un circuito de potencia son de tres familias, y cada parte del libro las calcula con más detalle:

1. **Pérdidas de conducción**: las que hay mientras un componente conduce. En una resistencia, o en un MOSFET cerrado, `P = I²·R`. En un diodo, que cae una tensión casi fija, `P ≈ V_F·I`. Son las del regulador lineal del capítulo 1 y las del puente H de la parte II.
2. **Pérdidas de conmutación**: las de los instantes en que un interruptor pasa de abierto a cerrado o al revés, cuando tiene a la vez tensión y corriente. Crecen con la frecuencia (capítulo 7).
3. **Pérdidas fijas**: la corriente de reposo de un regulador o de un controlador, la energía para cargar la puerta de un MOSFET en cada ciclo, las pérdidas del núcleo de una bobina (capítulo 4). No dependen de la carga, y por eso hunden el rendimiento cuando la carga es pequeña.

Las de conducción son las más fáciles de calcular, y sorprenden por cómo crecen. Un IRLZ44N con 5 V en la puerta tiene, según su hoja de datos, 25 mΩ como mucho:

```python
def p_conduccion(i, r):
    return i ** 2 * r

for i in (1, 5, 10, 20):
    print(f"{i:2d} A: {p_conduccion(i, 0.025):5.2f} W")
print(p_conduccion(10, 0.025) / p_conduccion(5, 0.025))  # => 4.0
```

```text
 1 A:  0.03 W
 5 A:  0.62 W
10 A:  2.50 W
20 A: 10.00 W
```

Doblar la corriente **cuadruplica** las pérdidas. A 1 A el MOSFET ni se entera; a 10 A disipa 2,5 W, que en un TO-220 sin disipador ya son más de 150 °C de subida, como vas a calcular enseguida.

## La ley de Ohm del calor

El calor fluye de lo caliente a lo frío, y fluye más cuanto mayor es la diferencia de temperatura: exactamente como la corriente con la tensión. La constante de proporcionalidad es la **resistencia térmica** `Rθ`, en °C/W: cuántos grados de diferencia hacen falta para que pase un vatio. El capítulo 26 de *Circuitos* la usó en su forma más simple, unión-ambiente; en potencia se parte en tramos, uno por cada material que el calor atraviesa:

| Eléctrico | Térmico |
|---|---|
| corriente (A) | potencia que fluye (W) |
| tensión (V) | temperatura (°C) |
| resistencia (Ω) | resistencia térmica (°C/W) |
| capacidad (F) | capacidad térmica (J/°C) |
| masa (0 V) | 0 °C |

El calor nace en la **unión** (el silicio, a `Tj`), cruza el encapsulado hasta la **cápsula** (`Tc`, la lengüeta metálica de un TO-220), pasa por la pasta o el aislante al **disipador** (`Ts`, de *sink*) y del disipador al **aire** (`Ta`). Tres resistencias en serie, con la potencia como una fuente de corriente y el ambiente como una fuente de tensión:

![Esquema del circuito térmico equivalente. Una fuente de corriente P, en vatios, inyecta su corriente en el nudo Tj, la temperatura de la unión. De Tj a Tc, la temperatura de la cápsula, hay una resistencia RθJC (de la unión a la cápsula); de Tc a Ts, la temperatura del disipador, otra RθCS (la pasta o el aislante); de Ts a Ta, la temperatura del aire, otra RθSA (del disipador al aire). Ta es el positivo de una fuente de tensión, el ambiente, cuyo negativo va a la masa, que representa 0 °C, igual que el otro extremo de la fuente de corriente.](figures/02-thermal-ladder.svg "El camino del calor como un circuito: la potencia es una corriente y las temperaturas son tensiones")

La temperatura de la unión es la del aire más la potencia por la suma de las resistencias, igual que la tensión de un nudo:

```python
def t_union(p, *resistencias, t_amb=25.0):
    """Temperatura de la unión con la potencia p atravesando las resistencias en serie."""
    return t_amb + p * sum(resistencias)

# IRLZ44N con 4 W, pasta térmica y un disipador de 10 °C/W
print(round(t_union(4, 1.4, 0.5, 10), 1))  # => 72.6
# Las temperaturas intermedias salen igual que las tensiones de un divisor:
print(25 + 4 * 10.0, 25 + 4 * 10.5)  # => 65.0 67.0
```

Y como es un circuito, ngspice lo resuelve igual que uno eléctrico. Aquí, los «voltios» son grados y los «amperios», vatios:

```spice
Circuito termico: 4 W, pasta y disipador de 10 C/W
Ip 0 tj 4
Rjc tj tc 1.4
Rcs tc ts 0.5
Rsa ts ta 10
Vamb ta 0 25
.control
op
print v(tj)  $ => 72,6 V
print v(tc)  $ => 67,0 V
print v(ts)  $ => 65,0 V
.endc
.end
```

`Ip 0 tj 4` inyecta 4 «amperios» (vatios) en el nudo de la unión: 72,6 °C en la unión, 67 °C en la cápsula, 65 °C en el disipador. Esto ya te dice qué medir en la mesa y qué esperar: con un termopar en la lengüeta lees `Tc`, nunca `Tj`, y la diferencia es `P·RθJC`.

## Lo que dice la hoja de datos

La tabla «Thermal Resistance» de la hoja del IRLZ44N (Infineon) tiene tres filas: `RθJC` = 1,4 °C/W como máximo, de la unión a la cápsula; `RθCS` = 0,50 °C/W típico, de la cápsula al disipador «con superficie plana y engrasada»; y `RθJA` = 62 °C/W como máximo, de la unión al ambiente **sin disipador**. Las tres responden a preguntas distintas:

- **Sin disipador**, solo cuenta `RθJA`: el calor sale por la superficie del encapsulado y por las patillas. Con 1 W, la unión sube 62 °C.
- **Con disipador**, `RθJA` deja de servir: el camino es `RθJC + RθCS + RθSA`, y la resistencia del disipador la da su fabricante.

La primera línea de la hoja es más engañosa: «PD a TC = 25 °C: 110 W». Es la potencia que haría llegar la unión a su máximo, 175 °C, **si la cápsula se mantuviera a 25 °C**: `(175 − 25)/1,4 ≈ 107 W`, que la hoja redondea a 110 W. Mantener la cápsula a temperatura ambiente con 110 W dentro exige un disipador de resistencia nula, que no existe. La fila siguiente, «Linear Derating Factor: 0,71 W/°C», es la misma cuenta al revés (`1/1,4 = 0,71`): por cada grado que suba la cápsula, se pierden 0,71 W de potencia admisible. Es la **curva de *derating*** (reducción de la potencia admisible con la temperatura):

```python
TJ_MAX, R_JC = 175, 1.4

def p_max(t_capsula):
    """Potencia que lleva la unión a su máximo con la cápsula a esa temperatura."""
    return max(0.0, (TJ_MAX - t_capsula) / R_JC)

for tc in (25, 75, 125, 175):
    print(f"cápsula a {tc:3d} °C: {p_max(tc):5.1f} W")
# Sin disipador, a 25 °C de ambiente, el límite real es RθJA:
print(round((TJ_MAX - 25) / 62, 2))  # => 2.42
```

```text
cápsula a  25 °C: 107.1 W
cápsula a  75 °C:  71.4 W
cápsula a 125 °C:  35.7 W
cápsula a 175 °C:   0.0 W
```

Sin disipador, los «110 W» del IRLZ44N se quedan en 2,4 W, y eso con la unión a 175 °C. Las cifras grandes de la primera página de una hoja de datos son límites del silicio en condiciones de laboratorio; las que mandan en tu montaje están en la tabla térmica.

!!! nota "Lee las condiciones de la resistencia térmica"
    Para el mismo encapsulado TO-220, Infineon da 62 °C/W en el aire (IRLZ44N) y Texas Instruments da 23,9 °C/W para el LM7805 y 23,3 °C/W para el LM2940. No es que los chips de TI evacuen mejor el calor: las cifras de TI siguen la norma JEDEC JESD51, con el encapsulado sobre una placa de prueba con planos de cobre (y, en la hoja del LM2940, con un disipador de 21,7 °C/W, según una nota al pie), mientras que la de Infineon es la de un TO-220 solo. Antes de usar una `RθJA`, busca en qué condiciones se midió: tu montaje casi nunca es el de la hoja.

## Disipadores, pasta y aislantes

Un **disipador** es una pieza de aluminio con aletas que aumenta la superficie que toca el aire. Su fabricante da `RθSA`, normalmente con el disipador vertical, en aire quieto y para una subida de temperatura concreta (la resistencia baja algo cuando el disipador está más caliente, porque la convección mejora, y mucho con un ventilador). El diseño es la ley de Ohm despejada: ¿qué `RθSA` hace falta para no pasar de una temperatura de unión?

```python
def r_disipador_max(p, tj_max, t_amb, r_jc, r_cs):
    """Resistencia térmica máxima del disipador para no pasar de tj_max."""
    return (tj_max - t_amb) / p - r_jc - r_cs

# 4 W en un IRLZ44N, con margen: la unión a 110 °C como mucho y 40 °C dentro de la caja
print(round(r_disipador_max(4, 110, 40, 1.4, 0.5), 1))  # => 15.6
# Con un aislante de silicona en lugar de pasta (supón 2 °C/W):
print(round(r_disipador_max(4, 110, 40, 1.4, 2.0), 1))  # => 14.1
```

Cualquier disipador por debajo de 15,6 °C/W sirve; uno de 10 °C/W da margen. Fíjate en el ambiente: 40 °C, no 25, porque dentro de una caja cerrada el aire está más caliente que en la habitación. Y en el objetivo: 110 °C, no 175. Diseñar en el límite absoluto es diseñar para que falle (lo verás en el *derating*).

Entre la cápsula y el disipador hay dos superficies metálicas que, vistas al microscopio, solo se tocan en unos pocos puntos; el resto es aire, que aísla muy bien el calor. La **pasta térmica** rellena esos huecos: por eso la `RθCS` de la hoja es «con superficie engrasada». Sin pasta, esa resistencia puede multiplicarse varias veces. La pasta va en una capa fina, la justa para rellenar: una capa gruesa es peor, porque la pasta conduce el calor mucho peor que el metal.

En un TO-220, la lengüeta metálica está unida eléctricamente al drenador (en un MOSFET) o a la salida o la masa (en un regulador: mira su hoja). Si dos componentes comparten disipador, o el disipador toca la caja, hace falta un **aislante**: una lámina de mica con pasta, o una de silicona térmica, y un casquillo aislante para el tornillo. Todo aislante añade resistencia térmica, del orden de 1 a 2 °C/W según el material y el espesor; la hoja de datos del aislante da su cifra. Comprueba siempre con el óhmetro, antes de alimentar, que no hay continuidad entre la lengüeta y el disipador.

## El calor tarda: la capacidad térmica

Un disipador no se calienta al instante: antes de que suba un grado, hay que meterle una cantidad de energía que depende de su masa y su material. Es su **capacidad térmica**, `C = m·c`, en J/°C (con `c`, el calor específico: unos 0,90 J/(g·°C) para el aluminio y 0,385 para el cobre). Con una resistencia y una capacidad, el circuito térmico es un **RC** como los del capítulo 14 de *Circuitos*: la temperatura sube hacia su valor final con una constante de tiempo `τ = Rθ·C`.

```python
import math

C_ALUMINIO = 0.90                     # J/(g·°C)

def subida(t, delta_final, tau):
    """Subida de temperatura de un RC térmico t segundos después de aplicar la potencia."""
    return delta_final * (1 - math.exp(-t / tau))

c_disipador = 30 * C_ALUMINIO          # un disipador de 30 g
tau = 10 * c_disipador                 # con 10 °C/W
print(round(c_disipador, 1), "J/°C;", round(tau), "s")  # => 27.0 J/°C; 270 s
for minutos in (1, 5, 15):
    print(minutos, "min:", round(subida(60 * minutos, 4 * 10, tau), 1), "°C de subida")
```

```text
1 min: 8.0 °C de subida
5 min: 26.8 °C de subida
15 min: 38.6 °C de subida
```

Con 4 W, ese disipador tarda unos 4,5 minutos (una τ) en llegar al 63 % de su subida final de 40 °C, y más de un cuarto de hora en llegar casi del todo. Dos consecuencias prácticas: en la mesa, **espera** antes de medir una temperatura «final» (cinco constantes de tiempo, más de 20 minutos aquí); y un aparato que funciona bien durante una prueba de dos minutos puede quemarse a la media hora.

La simulación del mismo circuito con la capacidad del disipador en el nudo `ts`; `uic` arranca todo a 0 «V», así que las tensiones son subidas sobre el ambiente:

```spice
Calentamiento: 4 W con un disipador de 30 g y 10 C/W
Ip 0 tj 4
Rjc tj tc 1.4
Rcs tc ts 0.5
Rsa ts 0 10
Cs ts 0 27
.control
tran 1 1500 0 1 uic
meas tran t63 when v(ts)=25.28 rise=1
meas tran dtj5 find v(tj) at=300
print t63  $ => 270 s ±2 %
print dtj5  $ => 34,4 V
.endc
.end
```

A los 270 s el disipador ha subido el 63 % (25,3 de sus 40 °C de subida final) y a los cinco minutos la unión ya está 34,4 °C por encima del ambiente, con 7,6 °C más que el disipador: la diferencia `P·(RθJC + RθCS)` aparece desde el primer instante, porque la unión y la cápsula tienen una capacidad térmica mucho menor y se calientan en segundos.

## Pulsos: la impedancia térmica transitoria

Que el silicio y la cápsula tengan poca capacidad térmica tiene otra cara: la unión puede soportar **pulsos** de potencia muy superiores a su potencia continua, siempre que sean cortos. Durante un pulso de pocos milisegundos, el calor no ha tenido tiempo de llegar a la cápsula, y la subida de temperatura es mucho menor que `P·RθJC`.

La hoja de datos lo resume en la curva de **impedancia térmica transitoria** `ZθJC(t)` (en la del IRLZ44N, la figura 11): la subida de temperatura de la unión sobre la cápsula, por vatio, tras un pulso de duración `t`. Para tiempos largos tiende a `RθJC`; para tiempos cortos es mucho menor. Leída en la curva de pulso único: unos 0,1 °C/W a 100 µs, 0,4 °C/W a 1 ms, 1,0 °C/W a 10 ms y 1,4 °C/W hacia los 100 ms.

Esa curva se puede imitar con unas cuantas redes RC en serie (una red de **Foster**), cada una con su constante de tiempo. Tres bastan para seguir la curva de la figura 11 con un error de un 15 % o menos: 0,05 °C/W con τ = 30 µs, 0,3 °C/W con 0,5 ms y 1,05 °C/W con 10 ms. Con la cápsula mantenida a 25 °C (la condición de la curva) y un pulso de 100 W:

```spice
Impedancia termica del IRLZ44N: pulsos de 100 W con la capsula a 25 C
Ip 0 tj PULSE(0 100 0 1u 1u 10m 1)
R1 tj n1 0.05
C1 tj n1 600u
R2 n1 n2 0.3
C2 n1 n2 1.667m
R3 n2 tc 1.05
C3 n2 tc 9.524m
Vc tc 0 25
.control
tran 2u 12m 0 2u
meas tran tj1m find v(tj) at=1m
meas tran tj10m find v(tj) at=10m
print tj1m  $ => 65,9 V
print tj10m  $ => 126 V
.endc
.end
```

Cien vatios, casi la cifra de la primera página, durante 10 ms suben la unión de 25 a 126 °C: dentro del límite. Durante 1 ms, solo a 66 °C. Los mismos 100 W en continua la llevarían a `25 + 100·1,4 = 165 °C`, y eso con una cápsula a 25 °C imposible de conseguir. Es la razón de que la zona de operación segura de un MOSFET (el SOA del capítulo 3) tenga líneas distintas para pulsos de 100 µs, 1 ms y 10 ms, y de que el arranque de un motor, que pide varias veces su corriente nominal durante unos milisegundos, no queme el transistor que lo gobierna.

!!! nota "Pulsos repetidos"
    Para un tren de pulsos, la figura 11 tiene una familia de curvas según el ciclo de trabajo D: la temperatura media sube con la potencia media, y cada pulso añade su pico encima. Con el ciclo de trabajo de un PWM de 20 kHz, los pulsos son tan cortos (decenas de microsegundos) que la unión solo ve la potencia media.

## La resistencia que sube con la temperatura

La resistencia de un MOSFET conduciendo no es fija: sube con la temperatura de la unión, porque los portadores se mueven peor en un silicio más caliente. La figura 4 de la hoja del IRLZ44N da la R_DS(on) normalizada (a 25 °C vale 1): unas 1,5 veces a 100 °C y unas 2,2 veces a 175 °C. Se aproxima bien con un crecimiento exponencial de un 0,53 % por grado:

```python
K = math.log(2.2) / 150                    # 2,2 veces entre 25 y 175 °C

def rds(t_union, r25=0.025):
    return r25 * math.exp(K * (t_union - 25))

print(round(rds(100) / rds(25), 2))  # => 1.48
print(round(rds(125) * 1000, 1), "mΩ")  # => 42.3 mΩ
```

El modelo `MIRLZ44N` de `potencia.lib` sigue esta curva de forma aproximada (su `trd1` sube la resistencia de drenador con la temperatura), pero ngspice simula todo el circuito a una sola temperatura, sin calentarse a sí mismo: por eso las cuentas térmicas del libro se hacen en Python con la curva de la hoja. Y la dependencia importa, porque cierra un **lazo de realimentación positiva**: más temperatura, más resistencia, más pérdidas, más temperatura. Que el lazo converja o se dispare depende de la corriente y de lo bien que salga el calor:

```python
def temperatura_final(i, r_termica, t_amb=25.0, pasos=200):
    """Itera Tj = Ta + I²·R(Tj)·Rθ; devuelve None si se dispara."""
    tj = t_amb
    for _ in range(pasos):
        tj = t_amb + i ** 2 * rds(tj) * r_termica
        if tj > 400:
            return None
    return round(tj, 1)

print(temperatura_final(10, 12))  # => 61.3
print(temperatura_final(5, 62))  # => 75.5
print(temperatura_final(7, 62))  # => None
```

Con 10 A y un disipador (12 °C/W en total), la unión se estabiliza en 61 °C con 3 W. Sin disipador, con 5 A, en 76 °C. Con 7 A sin disipador **no hay equilibrio**: cada vuelta del lazo añade más calor del que sale, y la temperatura crece sin límite hasta que el MOSFET falla. La cuenta a 25 °C («7 A por 25 mΩ son 1,2 W, por 62 °C/W son 76 °C de subida: vale») habría dado por bueno un diseño que se destruye. Esto es la **deriva térmica** (*thermal runaway*), la misma que en los bipolares de la etapa de salida del capítulo 13 de *Electrónica analógica*, aunque por otro mecanismo.

Esta misma propiedad tiene una ventaja: varios MOSFET **en paralelo** conduciendo comparten la corriente solos. Si uno lleva más, se calienta más, su resistencia sube y la corriente se reparte hacia los demás. En un diodo pasa lo contrario: su caída de tensión **baja** con la temperatura (unos −2 mV/°C, capítulo 2 de *Electrónica analógica*), así que dos diodos en paralelo no se reparten bien la corriente, y el más caliente se queda con más. Vas a usar esa caída que baja con la temperatura como termómetro en la mesa.

## *Derating*: trabajar con margen

Que la hoja permita 175 °C no significa que sea buena idea llegar. La vida de casi todos los componentes se acorta con la temperatura: los mecanismos de envejecimiento (la difusión de impurezas, la degradación de las soldaduras por los ciclos de calentamiento, el secado del electrolito de un condensador del capítulo 4) se aceleran exponencialmente con ella. Por eso los diseños serios aplican ***derating***: trabajan muy por debajo de los máximos. Algunas reglas habituales en la industria, que cada empresa ajusta a su manera:

- La unión de un semiconductor, por debajo de 100–125 °C aunque la hoja permita 150 o 175 °C.
- Una resistencia, a la mitad de su potencia nominal (y mira la curva de *derating* de su hoja: casi siempre empieza a bajar la potencia admisible a partir de 70 °C de ambiente).
- Un condensador, a un 80 % de su tensión nominal o menos, y lo más frío posible.
- El ambiente, el del peor día y dentro de la caja, no el de tu mesa.

```python
# Una resistencia de 2 W que disipa 1,2 W: ¿cumple la regla de la mitad?
print(1.2 / 2 <= 0.5)  # => False
# El IRLZ44N del ejemplo del disipador, con 40 °C de ambiente y 10 °C/W:
print(round(t_union(4, 1.4, 0.5, 10, t_amb=40), 1))  # => 87.6
```

## En la mesa

Vas a calentar un IRLZ44N haciendo pasar 1 A por su **diodo interno** (el diodo que todo MOSFET de potencia lleva entre fuente y drenador: capítulo 3) y a medir su temperatura de dos maneras: con el termopar en la lengüeta y con la propia caída del diodo, que baja al calentarse. El diodo es la estufa más segura posible: la fuente en modo corriente fija la potencia en algo menos de 1 W, y no hay ninguna puerta que pueda quedarse a medias.

![Esquema eléctrico de la práctica. Una fuente de laboratorio en modo corriente, ajustada a 1 A, saca la corriente por su terminal inferior hacia la fuente S del IRLZ44N; la puerta G está unida a S. El drenador D vuelve al terminal superior de la fuente. Dentro del MOSFET, el diodo interno, dibujado aparte, tiene el ánodo en S y el cátodo en D, así que la corriente lo atraviesa de S a D. Un voltímetro mide la tensión directamente en las patillas D y S.](figures/02-body-diode-bench.svg "El diodo interno del IRLZ44N, alimentado con 1 A, como estufa y como termómetro")

Ajusta la fuente a 3 V y 1 A de límite y conéctala con el positivo a la fuente (S) y el negativo al drenador (D), con la puerta unida a S con un cable corto. La fuente entrará en modo corriente: dará 1 A y la tensión que haga falta, algo menos de 1 V. Mide la tensión **en las patillas** del MOSFET, no en las bornas de la fuente: así no cuentas la caída de los cables. Monta el MOSFET en el aire, sujeto con una pinza por las patillas, con el termopar pegado a la lengüeta con cinta de Kapton.

1. Anota la tensión en el primer segundo, con la unión aún fría.
2. Anota la tensión y la temperatura de la lengüeta cada minuto durante diez minutos.
3. Atornilla el MOSFET a un disipador con pasta térmica (mira la `RθSA` del tuyo en su catálogo) y repite.

El modelo da 0,74 V a 1 A y 25 °C, y una caída que baja 1,54 mV por grado (un barrido `dc temp`, como el del capítulo 2 de *Electrónica analógica*). Primero, la biblioteca de modelos del libro (capítulo 1):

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
Diodo interno del MIRLZ44N con 1 A, a 25 y a 75 C
.include potencia.lib
Ib d 0 1
M1 d 0 0 0 MIRLZ44N
.control
op
print -v(d)  $ => 0,741 V
dc temp 25 75 50
let coef = (v(d)[1] - v(d)[0]) / 50
print coef  $ => 1,54 m
.endc
.end
```

Con la caída bajando al calentarse, la potencia también baja: aquí el lazo es de realimentación **negativa** y siempre converge. La temperatura final se itera igual que la del MOSFET:

```python
def practica(r_termica, v25=0.741, coef=0.00154, i=1.0, t_amb=25.0):
    tj = t_amb
    for _ in range(100):
        p = i * (v25 - coef * (tj - t_amb))
        tj = t_amb + p * r_termica
    return round(tj, 1), round(p, 3), round(tj - p * 1.4, 1), round((v25 - p / i) * 1000)

print(practica(62))  # => (66.9, 0.676, 66.0, 65)
print(practica(1.4 + 0.5 + 20))  # => (40.7, 0.717, 39.7, 24)
```

Cada tupla da la temperatura de la unión, la potencia, la temperatura de la lengüeta (que está `P·RθJC` por debajo de la unión) y cuántos milivoltios ha bajado la caída. La segunda supone un disipador de 20 °C/W; con el tuyo, cambia la cifra.

| Medida | Valor esperado (25 °C de ambiente) | Margen razonable |
|---|---|---|
| Caída en frío a 1 A | 0,74 V | 0,65–0,85 V: el modelo imita un ejemplar típico y la hoja solo da un máximo, 1,3 V a 25 A |
| Potencia | 0,68–0,74 W | la caída por 1 A |
| Lengüeta, sin disipador, tras 10 min | 66 °C | 55–75 °C: el montaje en el aire y las patillas cambian `RθJA` |
| Caída de la tensión al calentarse | unos 65 mV | 1,5–2 mV por grado de subida de la unión |
| Lengüeta, con disipador de 20 °C/W | 40 °C (la caída baja unos 24 mV) | depende del disipador y de la pasta |

Comprueba el termómetro interno: divide los milivoltios que ha bajado la caída por los grados que ha subido la lengüeta. Debería salir cerca de 1,5 mV/°C, con la lengüeta un grado por debajo de la unión. Y mide la constante de tiempo: el minuto en que la lengüeta llega al 63 % de su subida final. Para un TO-220 solo será de pocos minutos; con el disipador, mucho más (la capacidad térmica del aluminio se suma).

!!! nota "Cuidado"
    Sin disipador, la lengüeta pasa de 60 °C: no la toques ni la apoyes en la protoboard. Si la temperatura sigue subiendo por encima de 90 °C, algo no es como en el cálculo: corta la fuente.

## Avería

Con el disipador montado, un compañero mide tras diez minutos 58 °C en la lengüeta del MOSFET y solo 31 °C en el disipador, junto al tornillo. La caída del diodo ha bajado unos 50 mV. El disipador es de 20 °C/W según su catálogo y el tornillo está apretado.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La temperatura del disipador es la que corresponde a su resistencia: 31 °C es una subida de 6 °C, y con unos 0,7 W, `6/0,7 ≈ 9 °C/W`; incluso menos de los 20 °C/W del catálogo, porque el disipador aún se está calentando o porque el catálogo es conservador. Lo raro es el salto entre la lengüeta y el disipador:

```python
p = 0.70
print(round((58 - 31) / p, 1), "°C/W entre cápsula y disipador")  # => 38.6 °C/W entre cápsula y disipador
print(round(0.5 * p, 2), "°C con pasta, como dice la hoja")  # => 0.35 °C con pasta, como dice la hoja
```

Entre la cápsula y el disipador hay casi 39 °C/W, cuando con pasta deberían ser unas décimas. Casi todo el calor está saliendo por el aire alrededor del MOSFET y no por el disipador: no hay contacto térmico. Las causas habituales: falta la pasta, hay un aislante de mica seco (sin pasta en sus dos caras), la cara de plástico del TO-220 está contra el disipador en lugar de la metálica, o hay una rebaba o un resto de suciedad que separa las superficies aunque el tornillo esté apretado. La caída del diodo confirma la temperatura de la unión: 50 mV a unos 1,54 mV/°C son unos 32 °C de subida, la de la lengüeta.

Desmonta, limpia las dos superficies, pon una capa fina de pasta y vuelve a atornillar. La diferencia entre lengüeta y disipador debería quedarse en uno o dos grados.
</details>

## Resumen

- Toda pérdida es calor. Hay pérdidas de conducción (`I²·R`, `V_F·I`), de conmutación y fijas. Las de conducción crecen con el cuadrado de la corriente.
- El calor se calcula como un circuito: la potencia es una corriente, las temperaturas son tensiones, las resistencias térmicas (°C/W) van en serie. `Tj = Ta + P·(RθJC + RθCS + RθSA)`.
- `RθJA` solo vale sin disipador, y en las condiciones en que se midió (lee la norma: JEDEC con placa, o el encapsulado solo). La «potencia máxima» de la primera página supone la cápsula a 25 °C: es un límite del silicio, no de tu montaje.
- Un disipador se elige despejando `RθSA`. La pasta rellena el aire entre superficies; un aislante añade 1–2 °C/W.
- La capacidad térmica hace que la temperatura suba con una constante de tiempo `Rθ·C` de minutos: espera antes de medir. Por la misma razón, la unión aguanta pulsos cortos mucho mayores que su potencia continua (curva `ZθJC`).
- La R_DS(on) de un MOSFET sube con la temperatura (unas 1,5 veces a 100 °C): eso puede disparar la temperatura sin límite, pero también reparte la corriente entre MOSFET en paralelo. La caída de un diodo baja con la temperatura.
- *Derating*: trabajar lejos de los máximos alarga la vida del aparato.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un regulador en TO-220 tiene RθJC = 3 °C/W. Con 2,5 W, mides 70 °C en su lengüeta. ¿A qué temperatura está la unión? ¿Y si la hoja da RθJA = 50 °C/W y tienes 25 °C de ambiente, estaba montado con disipador?</summary>

La unión está `P·RθJC` por encima de la cápsula: `70 + 2,5 · 3 = 77,5 °C`.

Sin disipador, la unión estaría a `25 + 2,5 · 50 = 150 °C`, y la cápsula casi igual (la diferencia, 7,5 °C). Medir 70 °C en la lengüeta quiere decir que el calor sale por un camino de `(77,5 − 25)/2,5 = 21 °C/W` en total: tiene disipador (o está atornillado a algo que lo hace de disipador), de unos `21 − 3 − 0,5 ≈ 17,5 °C/W` si la pasta es buena.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes que disipar 6 W en un IRLZ44N, dentro de una caja con 45 °C de aire, sin que la unión pase de 115 °C. Hay que aislarlo eléctricamente del disipador con una lámina de silicona de 1,5 °C/W. ¿Qué disipador necesitas? Si solo tienes uno de 12 °C/W, ¿cuánta potencia puede disipar?</summary>

```python
print(round((115 - 45) / 6 - 1.4 - 1.5, 2))  # => 8.77
print(round((115 - 45) / (1.4 + 1.5 + 12), 2))  # => 4.7
```

Hace falta un disipador de 8,8 °C/W o menos. Con el de 12 °C/W, la potencia máxima es de 4,7 W. Si la potencia no se puede reducir, las salidas son un disipador mayor, un ventilador (que puede dividir la `RθSA` por dos o por tres) o un MOSFET con menos R_DS(on), que es casi siempre lo más barato: la potencia de conducción baja en proporción.
</details>

<details class="ej" markdown="1">
<summary>3. En el banco de pruebas, el controlador de un motor de 12 V aguanta media hora sin problemas con el motor girando en vacío. En la máquina real, con el motor frenado por la carga, el MOSFET falla al cabo de unos minutos aunque «en el arranque ya pasaba más corriente y no se quemaba». Explícalo.</summary>

Hay tres efectos térmicos juntos:

1. **El arranque es un pulso.** Dura milisegundos, y durante ese tiempo la impedancia térmica es una fracción de `RθJC` (curva `ZθJC`): la unión apenas se entera, aunque la corriente sea varias veces la nominal.
2. **La carga sostenida es continua.** Con el motor frenado, la corriente alta se mantiene, la potencia media sube con el cuadrado de la corriente y la temperatura busca el equilibrio de las resistencias térmicas, con constantes de tiempo de minutos: por eso falla «al cabo de unos minutos», no al instante.
3. **La R_DS(on) sube con la temperatura.** Al calentarse, el MOSFET pierde más, y si la refrigeración no basta, el lazo no converge.

La prueba en vacío no ejercitaba ninguno de los tres. El diseño se tiene que comprobar con la corriente del peor caso sostenido (el motor bloqueado, si puede pasar), el ambiente del peor caso y la R_DS(on) caliente. Y conviene una protección por corriente o por temperatura (capítulo 10).
</details>
