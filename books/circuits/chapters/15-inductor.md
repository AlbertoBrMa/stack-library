# El campo magnético y la bobina

El condensador guarda energía en un campo eléctrico y se resiste a los cambios de **tensión**. Su pareja, la **bobina** (o inductor), guarda energía en un campo magnético y se resiste a los cambios de **corriente**. Eso explica la chispa al desenchufar algo con motor, el transistor que se quema al apagar un relé sin protección o el zumbido de un transformador.

Verás lo justo del magnetismo, la ley v = L·di/dt, la energía que guarda una bobina, cómo son las reales y el pico de tensión al cortar su corriente, calculado y simulado. Cierran el capítulo la idea del transformador (el detalle es del capítulo 24) y el relé, que montarás con pilas.

## La corriente crea un campo magnético

En 1820, Hans Christian Ørsted vio que una brújula se movía al pasar corriente por un cable cercano. Fue la primera prueba de que **toda corriente crea un campo magnético**: alrededor de un cable recto, las líneas son círculos, más intensos cuanta más corriente.

Si enrollas el cable en espiral, los campos de cada vuelta se suman en el interior y forman un campo casi uniforme a lo largo del eje, como el de un imán de barra con su polo norte y su polo sur. Eso es una **bobina** o **solenoide**. Y si dentro pones un núcleo de hierro o de ferrita, el material se magnetiza y multiplica el campo cientos o miles de veces: tienes un **electroimán**, que atrae hierro mientras pasa corriente y lo suelta cuando se corta. En eso se basan el relé, el solenoide de una cerradura eléctrica, el altavoz y el motor.

![Los dos símbolos de la bobina: un cable con cuatro arcos seguidos (bobina) y el mismo símbolo con dos rayas paralelas encima (bobina con núcleo).](figures/15-inductor-symbols.svg "Símbolos de la bobina, sin núcleo y con núcleo")

El campo depende de **corriente × vueltas**: 100 vueltas con 0,1 A equivalen a 10 con 1 A. Por eso un relé pequeño lleva miles de vueltas de hilo finísimo.

## La inducción: Faraday y Lenz

En 1831, Michael Faraday descubrió lo inverso: un campo magnético **que cambia** crea una tensión en un circuito que lo atraviesa. Acercar un imán a una bobina da un pulso de tensión; dejarlo quieto, nada. Cuenta el **cambio** del flujo, no el campo. Así funcionan los alternadores y la carga inalámbrica del móvil.

La ley de **Lenz** dice el sentido de esa tensión: **se opone al cambio que la produce**. Ahora junta las dos cosas en una sola bobina. Si la corriente que circula por ella aumenta, su propio campo aumenta, y ese cambio induce en la misma bobina una tensión que se opone al aumento. Si la corriente disminuye, la tensión inducida intenta mantenerla. La bobina se comporta como una **inercia de la corriente**: no le importa cuánta corriente pasa, sino que se resiste a que cambie.

!!! nota "La analogía hidráulica, otra vez"
    La bobina es una **rueda de molino pesada** en la tubería: cuesta ponerla en marcha y cuesta pararla. Cerrar de golpe una válvula con el agua corriendo da un golpe de presión (el «golpe de ariete»), equivalente al pico de tensión al cortar la corriente de una bobina. Donde falla: la energía no está en el movimiento de los electrones, que van despacísimo (capítulo 2), sino en el campo magnético.

## Inductancia: v = L·di/dt

La medida de esa inercia es la **inductancia**, L, en **henrios** (H): una bobina tiene 1 H si, cuando su corriente cambia a un ritmo de 1 amperio por segundo, aparece en ella una tensión de 1 V.

```text
v = L · di/dt
```

Compárala con la del condensador, i = C·dv/dt (capítulo 14): son la misma ley con tensión y corriente intercambiadas. Por eso todo lo del condensador tiene su espejo:

| Condensador | Bobina |
|---|---|
| i = C·dv/dt | v = L·di/dt |
| su **tensión** no puede saltar | su **corriente** no puede saltar |
| en continua estable, circuito abierto | en continua estable, un cable (solo queda la resistencia del hilo) |
| energía ½CV² en el campo eléctrico | energía ½LI² en el campo magnético |

Con una tensión constante en una bobina ideal, la corriente sube en **línea recta**: di/dt = V/L. Compruébalo con ngspice, con 1 V aplicado a 1 mH durante 1 ms (como en el capítulo 13, `IC=0` da la corriente inicial y `uic` parte de ella; `i(L1)` es la corriente de la bobina):

```spice
Tension constante en una bobina: la corriente sube en rampa
V1 1 0 PULSE(0 1 0 1n 1n 1 2)
L1 1 0 1m IC=0
.control
tran 1u 1m uic
meas tran i1ms find i(L1) at=1m
print i1ms  $ => 1 A
.endc
.end
```

1 V / 1 mH = 1000 A/s; en 1 ms, 1 A. Una bobina real tendría además la resistencia de su hilo, que acaba frenando la rampa (capítulo 16).

¿De qué depende L? Para un solenoide largo, de forma parecida a C = εA/d:

```text
L = μ0 · μr · N² · A / l        μ0 = 4π · 10⁻⁷ H/m
```

N es el número de vueltas (al **cuadrado**: el doble de vueltas da el doble de campo, y ese campo induce tensión en el doble de vueltas), A la sección, l la longitud y μr la permeabilidad relativa del núcleo (1 en el aire; cientos o miles en una ferrita).

```python
import math

MU0 = 4e-7 * math.pi

def solenoide(n, diametro, largo, ur=1.0):
    area = math.pi * (diametro / 2) ** 2
    return MU0 * ur * n**2 * area / largo

print(round(solenoide(100, 0.01, 0.02) * 1e6, 1), "uH")  # => 49.3 uH
print(round(solenoide(100, 0.01, 0.02, ur=1000) * 1e3, 1), "mH")  # => 49.3 mH
```

Cien vueltas en un tubo de 1 cm por 2 cm dan unos 50 µH en aire (la fórmula sobrestima un poco en bobinas cortas, donde el campo se escapa por los extremos); con un núcleo de μr = 1000, unos 50 mH. Los valores prácticos van de **nanohenrios** (una pista de una placa, un cable corto) a **henrios** (bobinas de relés y transformadores grandes).

## La energía almacenada: ½LI²

Establecer la corriente cuesta trabajo: mientras sube, la bobina opone una tensión y la fuente tiene que vencerla. El razonamiento es el del capítulo 13 con los papeles cambiados, y el resultado es:

```text
W = ½ · L · I²
```

Esa energía está en el campo magnético mientras la corriente circula, y **tiene que ir a alguna parte** cuando la corriente se corta. Esa frase es la clave de la siguiente sección. Para la bobina de un relé (la de la mesa: 4,5 V sobre 63 Ω, y supón 100 mH, un orden de magnitud razonable; las hojas de datos de los relés no suelen dar la inductancia):

```python
L_RELE, R_RELE, V = 0.1, 63.0, 4.5
i_rele = V / R_RELE
w = 0.5 * L_RELE * i_rele**2
print(round(i_rele * 1e3, 1), "mA")  # => 71.4 mA
print(round(w * 1e3, 3), "mJ")  # => 0.255 mJ
```

Muy poco, salvo que se suelte en un instante.

## Bobinas reales

Una bobina real se aleja del ideal de varias formas:

- **Resistencia del hilo.** Muchas vueltas de hilo fino suman ohmios: los 63 Ω de la bobina del relé son casi todo resistencia del hilo. En continua, una bobina es una resistencia.
- **Núcleo de aire** frente a **núcleo magnético** (ferrita, hierro en polvo, chapas de hierro). El aire es lineal y no se satura, pero da poca inductancia; el núcleo multiplica L a cambio de dos problemas: pierde energía en forma de calor (más cuanto mayor es la frecuencia) y se **satura**.
- **Saturación.** Un núcleo solo puede magnetizarse hasta cierto punto. Por encima de una corriente, la μr se desploma, la inductancia cae y la corriente se dispara, porque ya nada la frena. Las hojas de datos de las bobinas de potencia dan dos corrientes: la de **saturación** (a la que L ha caído un porcentaje que define cada fabricante) y la **térmica** (a la que el hilo se calienta demasiado). En una fuente conmutada, una bobina saturada es una avería clásica.
- **Capacidad parásita** entre vueltas: a frecuencias altas, la bobina deja de comportarse como bobina. Y al revés: todo cable tiene algo de inductancia, lo que hacía necesario el desacoplo del capítulo 13.

## El pico de tensión al cortar la corriente

Ahora el fenómeno que más averías causa. Una bobina con corriente I. Abres el interruptor. La corriente de la bobina **no puede saltar** a cero: la bobina generará la tensión que haga falta para mantenerla, según v = L·di/dt. Si el interruptor la corta en un microsegundo, di/dt es enorme y la tensión también:

```python
di_dt = i_rele / 1e-6                 # cortar 71,4 mA en 1 us
print(round(L_RELE * di_dt), "V")  # => 7143 V
```

Más de 7000 V es lo que «pediría» la bobina. No los alcanza, porque mucho antes pasa otra cosa: la corriente encuentra un camino. En un interruptor mecánico, el aire entre los contactos que se separan se rompe y salta un **arco**, la chispa que ves al desenchufar un aparato con motor, que con los años quema los contactos. En un transistor (capítulo 26), la tensión supera la máxima que aguanta y la unión entra en ruptura: el transistor se destruye o se degrada. Y si no hay ni eso, la energía va a la pequeña **capacidad parásita** de la bobina y el cableado. Si toda la energía ½LI² pasa a una capacidad de 100 pF, la tensión llega a lo que dice ½CV² = ½LI²:

```python
C_PAR = 100e-12
print(round(math.sqrt(2 * w / C_PAR)), "V")  # => 2259 V
```

La simulación lo confirma. El interruptor `S1` del capítulo 14 se abre en t = 1 ms, con la bobina del relé (100 mH y 63 Ω) alimentada a 4,5 V y 100 pF de capacidad parásita en el interruptor:

![Esquema: de +4,5 V baja la bobina del relé, dibujada dentro de un recuadro discontinuo como una inductancia Lb de 100 mH en serie con su resistencia Rb de 63 Ω, hasta el nodo d. Del nodo d bajan a 0 V el interruptor (abierto) y, en paralelo con él, la capacidad parásita de 100 pF.](figures/15-relay-spike.svg "La bobina del relé (100 mH y 63 Ω), el interruptor que se abre y la capacidad parásita de 100 pF")

```spice
Pico al abrir el circuito de una bobina de rele
V1 vcc 0 DC 4.5
Lb vcc a 100m IC=71.43m
Rb a d 63
S1 d 0 ctl 0 interruptor
Cp d 0 100p
Vctl ctl 0 PWL(0 1 1m 1 1.001m 0)
.model interruptor sw(vt=0.5 ron=0.01 roff=100meg)
.control
tran 1n 1.2m uic
meas tran vpico max v(d) from=1m to=1.2m
print vpico  $ => 2259 V ±1 %
.endc
.end
```

**Más de 2000 V en el interruptor, con pilas de 4,5 V.** Las cifras exactas dependen de la inductancia y de la capacidad parásita, que aquí son supuestas, pero el orden de magnitud es real: cientos o miles de voltios, suficientes para destruir cualquier transistor pequeño (un 2N2222 o un MOSFET de nivel lógico aguantan decenas de voltios; lo verás en el capítulo 26).

La solución es darle a la corriente un camino tranquilo: un **diodo de libre circulación** en paralelo con la bobina, colocado de forma que en funcionamiento normal no conduce y, al abrir, deja que la corriente siga circulando por la bobina y el diodo hasta que la resistencia del hilo disipe la energía. El diodo lo explica el capítulo 25; aquí basta un modelo aproximado de un diodo pequeño de silicio para ver el efecto:

```spice
El mismo rele con un diodo de libre circulacion
V1 vcc 0 DC 4.5
Lb vcc a 100m IC=71.43m
Rb a d 63
S1 d 0 ctl 0 interruptor
Cp d 0 100p
D1 d vcc dgen
Vctl ctl 0 PWL(0 1 1m 1 1.001m 0)
.model interruptor sw(vt=0.5 ron=0.01 roff=100meg)
.model dgen D(IS=4n N=1.9 RS=0.6)
.control
tran 1n 12m uic
meas tran vpico max v(d) from=1m to=12m
print vpico  $ => 5,4 V ±3 %
.endc
.end
```

El pico baja de más de 2000 V a unos 5,4 V: la alimentación más la caída del diodo. A cambio, el relé tarda algo más en soltar. Los capítulos 25 a 27 vuelven sobre esto con un transistor.

!!! nota "Seguridad: el pico inductivo"
    Si sujetas los dos terminales de la bobina de un relé, un motor o un solenoide mientras abres el circuito, puedes notar una descarga pequeña pero desagradable, aunque la alimentación sea de pilas. No toques los terminales de una bobina al desconectarla.

## Acoplamiento magnético: la idea del transformador

Si dos bobinas comparten el mismo núcleo, el campo de una atraviesa la otra. Una corriente **variable** en la primera (el **primario**) produce un flujo variable, y ese flujo induce tensión en la segunda (el **secundario**), sin ningún contacto eléctrico entre ellas. Eso es un **transformador**. Como las dos bobinas ven el mismo flujo y cada vuelta aporta la misma tensión, la relación de tensiones es la de **vueltas**: un secundario con diez veces menos vueltas da diez veces menos tensión. Y como la inductancia va con N², la relación de vueltas es la raíz del cociente de inductancias. En ngspice, el acoplamiento se declara con un elemento `K` y un coeficiente entre 0 y 1:

```spice
Transformador de 100 mH y 1 mH: relacion de vueltas 10
Vin in 0 SIN(0 10 1k)
Rp in 1 0.1
L1 1 0 100m
L2 2 0 1m
K1 L1 L2 0.9999
Rc 2 0 1k
.control
tran 1u 10m uic
meas tran vsec max v(2) from=5m to=10m
print vsec  $ => 1 V ±2 %
.endc
.end
```

10 V de pico en el primario, 1 V en el secundario. La clave es **variable**: con continua, el flujo no cambia y el secundario no da nada, y por eso la red eléctrica es alterna. El capítulo 24 trata pérdidas, zumbido y el aislamiento que protege a las personas en los adaptadores de red.

## El electroimán y el relé

Un **relé** es un interruptor que acciona un electroimán. Al pasar corriente por la bobina, el núcleo atrae una pieza móvil de hierro (la **armadura**), que empuja unos contactos: el común (**COM**) pasa del contacto normalmente cerrado (**NC**) al normalmente abierto (**NO**). Al cortar la corriente, un muelle lo devuelve. La gracia es el **aislamiento**: la bobina y los contactos son circuitos separados, y unos pocos milivatios en la bobina gobiernan una carga mucho mayor en los contactos.

Las hojas de datos dan los números que importan. Para un relé pequeño muy común, el Omron G5LE con bobina de 5 V en su versión de 400 mW, la hoja de datos de Omron especifica:

- **Corriente nominal**: 79,4 mA, y **resistencia de bobina**: 63 Ω (±10 %, a 23 °C).
- **Tensión de operación**: como mucho el 75 % de la nominal (3,75 V). Por encima de eso, el fabricante garantiza que conmuta.
- **Tensión de liberación**: como mínimo el 10 % de la nominal (0,5 V). Por debajo de eso, garantiza que suelta.

Esos 79,4 mA son la razón de que **un pin de un microcontrolador no pueda mover un relé directamente** (capítulo 26, con datos de hojas de datos reales): hace falta un transistor, con su diodo de libre circulación.

## En la mesa

Vas a hacer funcionar un relé directamente con pilas, sin transistor, y medir su bobina. Material: un relé de bobina de **5 V** (si es otro modelo, busca su hoja de datos y adapta los números), un portapilas de **3 pilas AA** (unos 4,5 V), otro de **2 pilas AA** (unos 3 V), el multímetro y cables.

1. **Resistencia de la bobina**: con el relé suelto, mide entre los terminales de la bobina (míralos en la hoja de datos o en el dibujo del propio relé). Para un G5LE de 5 V, deberías leer 63 Ω ±10 %, de 57 Ω a 69 Ω.
2. **Corriente**: pon el multímetro en serie, escala de 200 mA (capítulo 5: nunca en paralelo en esta escala), y conecta el portapilas de 3 AA. Deberías oír el clic y leer la corriente:

```python
for r in (57, 63, 69):
    print(r, round(4.5 / r * 1e3, 1), "mA")
```

```text
57 78.9 mA
63 71.4 mA
69 65.2 mA
```

Con pilas nuevas, que dan algo más de 1,5 V cada una, la corriente será proporcionalmente mayor.

3. **Contactos**: con el multímetro en continuidad, comprueba que COM y NC se tocan con la bobina sin alimentar, y COM y NO con la bobina alimentada.
4. **Tensión de operación**: prueba con el portapilas de 2 AA. Con 3 V estás por debajo de los 3,75 V garantizados, así que puede conmutar o no: la hoja de datos solo garantiza que conmuta a partir de 3,75 V, no que no conmute por debajo. Muchos relés conmutan con bastante menos; anota lo que hace el tuyo.

El pico de tensión al desconectar existe en tu montaje, pero solo lo has visto simulado: para verlo hace falta un osciloscopio (capítulo 20), y sin él no intentes «notarlo».

## Avería

Montas el relé con el portapilas de 3 AA y **no hace clic**. Mides:

- La bobina, fuera del circuito: 64 Ω.
- El portapilas, sin nada conectado: 4,3 V.
- La tensión en la bobina, con el relé conectado: 2,6 V.

<details class="ej" markdown="1">
<summary>¿Qué falla?</summary>

La bobina está bien (64 Ω, dentro del margen; una bobina abierta daría «OL» o infinito). El problema está en la **alimentación**: en vacío da 4,3 V, pero con carga cae a 2,6 V, por debajo de los 3,75 V garantizados para que el relé conmute.

Una caída así es la resistencia interna del capítulo 10. Calcúlala: la corriente por la bobina es 2,6 V / 64 Ω, y la diferencia de tensión cae dentro de las pilas o en sus contactos:

```python
i = 2.6 / 64
print(round(i * 1e3, 1), "mA", round((4.3 - 2.6) / i, 1), "ohm")  # => 40.6 mA 41.8 ohm
```

Unos 42 Ω de resistencia interna en total: muchísimo para tres pilas alcalinas sanas. Dos causas posibles, que se separan midiendo **con el relé conectado**: la tensión de cada pila (una pila gastada da tensión en vacío, pero se hunde con 40 mA) y la caída en los muelles del portapilas (un muelle oxidado puede tener ohmios de resistencia de contacto: mide entre el muelle y la pila). Cambia las pilas o limpia los contactos, y comprueba que con carga la bobina recibe más de 3,75 V.

Es el mismo diagnóstico que el de la pila «de 1,5 V que no enciende nada» del capítulo 10: **la tensión en vacío no dice nada; mide con carga**.
</details>

## Resumen

- Toda **corriente crea un campo magnético** (Ørsted); una bobina lo concentra y un núcleo magnético lo multiplica: el **electroimán**.
- Un campo magnético **que cambia** induce una tensión (Faraday), que **se opone al cambio** (Lenz). La bobina es la inercia de la corriente.
- **v = L·di/dt**: la corriente de una bobina no puede saltar; en continua estable, la bobina es un cable con la resistencia de su hilo. L crece con N².
- La energía es **½LI²**, y al cortar la corriente tiene que ir a alguna parte.
- Las bobinas reales tienen **resistencia**, pérdidas en el núcleo, **saturación** y capacidad parásita.
- Cortar de golpe la corriente de una bobina produce un **pico de cientos o miles de voltios**: arcos en los contactos y transistores destruidos. Un **diodo de libre circulación** lo evita.
- Dos bobinas acopladas forman un **transformador**, que solo funciona con corriente variable.
- Un **relé** es un interruptor movido por un electroimán. Su hoja de datos da la corriente, la resistencia y las tensiones de operación y de liberación. Mide la alimentación **con carga**.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Justo al conectar una bobina ideal a una pila a través de una resistencia, ¿cuánta corriente pasa? ¿Y mucho después? Compáralo con el condensador.</summary>

Justo al conectar, la corriente de la bobina no puede saltar: sigue en **cero**. Toda la tensión de la pila aparece en la bobina, que «frena» el cambio. Mucho después, la corriente es constante, di/dt = 0, la bobina tiene 0 V (es un cable) y la corriente es **V/R**. Es justo lo contrario del condensador, que al principio parece un cable y al final un circuito abierto. Entre medias, la corriente sube con una exponencial de constante de tiempo L/R, como verás en el capítulo 16.
</details>

<details class="ej" markdown="1">
<summary>2. Una bobina de 10 mH lleva 0,5 A y la corriente se corta en 10 µs. ¿Qué tensión aparece? ¿Y si el corte dura 1 ms?</summary>

v = L·di/dt, con el cambio supuesto uniforme:

```python
for t_corte in (10e-6, 1e-3):
    print(round(10e-3 * 0.5 / t_corte, 1), "V")
```

```text
500.0 V
5.0 V
```

500 V con un corte rápido, 5 V con uno cien veces más lento: la tensión depende de **la rapidez** del cambio. Por eso los transistores, que cortan muy deprisa, sufren más que un interruptor lento.
</details>

<details class="ej" markdown="1">
<summary>3. Alguien quiere mover un relé de 5 V con 79,4 mA de bobina directamente desde un pin de un microcontrolador «porque el pin da 5 V». ¿Qué dos problemas tiene la idea?</summary>

Primero, la **corriente**: el pin da la tensión, pero solo unos pocos miliamperios o decenas, lejos de 79,4 mA. Si se le pide más, su tensión se hunde (capítulo 10), el relé no conmuta y el pin puede dañarse.

Segundo, el **pico inductivo**: al apagar el pin, la bobina genera una tensión que puede destruir esa salida o el chip.

La solución estándar es un transistor como interruptor (capítulo 26) y un diodo de libre circulación en la bobina (capítulo 25). Es un error típico en montajes copiados o generados sin revisar.
</details>
