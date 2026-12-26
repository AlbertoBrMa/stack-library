# Emisiones

La placa del ATmega328P no tiene radio, ni antena, ni nada que se parezca a un transmisor, y sin embargo emite: si acercas un receptor de radio mientras el SPI trabaja, oyes un zumbido; si la llevas a un laboratorio de compatibilidad electromagnética (**EMC**, *electromagnetic compatibility*), el analizador de espectro dibuja una fila de picos en múltiplos exactos de su reloj. Cualquier corriente que cambia deprisa crea campos que se alejan del circuito, y cualquier trozo de cobre o de cable con el tamaño adecuado los lanza al espacio. Para vender un aparato electrónico en Europa o en Estados Unidos hay que demostrar que esas emisiones están por debajo de unos límites, y la mayor parte de la batalla se gana o se pierde en el layout.

En este capítulo verás qué convierte una placa en una **antena involuntaria**, por qué hay dos mecanismos de emisión (el **modo diferencial**, los lazos de la placa, y el **modo común**, los cables) y por qué el segundo casi siempre manda aunque sus corrientes sean miles de veces menores. Calcularás con fórmulas publicadas cuánto campo radia un lazo y cuánto un cable, simularás un choque de modo común y verás qué mide de verdad un ensayo de emisiones. El capítulo 26 de *Electrónica de potencia* ya trató el espectro de una onda trapezoidal y el lazo caliente de un convertidor: aquí se usa lo que allí se dedujo y se generaliza a cualquier placa digital.

## Por qué una placa emite

Una antena necesita dos cosas: una corriente que cambie a una frecuencia alta y un conductor cuyo tamaño no sea despreciable frente a la **longitud de onda**, `λ = c/f`. Un conductor mucho más corto que `λ` radia muy poco; a partir de `λ/10`, más o menos, empieza a contar, y cerca de `λ/4` o `λ/2` resuena y radia con eficacia:

```python
C0 = 299_792_458                                  # velocidad de la luz en el vacío, m/s

for f in (8e6, 48e6, 100e6, 300e6):
    lam = C0 / f
    print(f"{f / 1e6:5.0f} MHz: λ = {lam:5.2f} m, λ/4 = {lam / 4:4.2f} m")
print(round(C0 / 4 / 1.0 / 1e6))  # => 75
```

```text
    8 MHz: λ = 37.47 m, λ/4 = 9.37 m
   48 MHz: λ =  6.25 m, λ/4 = 1.56 m
  100 MHz: λ =  3.00 m, λ/4 = 0.75 m
  300 MHz: λ =  1.00 m, λ/4 = 0.25 m
```

Un cable de un metro es un cuarto de onda a 75 MHz: justo en la banda donde las normas miden las emisiones radiadas. Una placa de 10 cm no llega a cuarto de onda hasta 750 MHz, pero los cables que salen de ella (el USB, la alimentación, un sensor con su manguera) tienen la longitud perfecta para radiar entre 30 y 300 MHz. Esa es la primera idea del capítulo: **en una placa pequeña, las antenas suelen ser los cables**.

La segunda es que las frecuencias altas existen aunque nada en el circuito funcione a 100 MHz. Una señal digital de 8 MHz (el SPI del ATmega a su velocidad máxima, la mitad del reloj de 16 MHz) es una onda casi cuadrada, y su espectro tiene **armónicos** en todos los múltiplos impares de 8 MHz. La envolvente del capítulo 26 de *Electrónica de potencia* dice cómo bajan: planos hasta `1/(π·t_on)`, −20 dB por década hasta `1/(π·t_r)` y −40 dB por década a partir de ahí. La hoja de datos del ATmega328P no da el tiempo de subida de sus salidas, así que lo tomo como **hipótesis**: 3 ns. La amplitud exacta de cada armónico de un trapecio de 5 V con un ciclo de trabajo del 50 %:

```python
import math

def sinc(x):
    return 1.0 if x == 0 else math.sin(x) / x

def armonico_dbuv(n, a=5.0, f=8e6, d=0.5, tr=3e-9):
    """Amplitud del armónico n de un trapecio de amplitud a, en dBµV."""
    c = 2 * a * d * abs(sinc(n * math.pi * d)) * abs(sinc(n * math.pi * tr * f))
    return round(20 * math.log10(c / 1e-6), 1)

print([armonico_dbuv(n) for n in (1, 3, 5, 7, 13)])  # => [130.0, 120.4, 115.9, 112.7, 106.3]
print(armonico_dbuv(2) < 0)  # => True
```

El armónico 13 (104 MHz) sigue teniendo 106 dBµV: 0,2 V. Con un ciclo de trabajo exacto del 50 %, los armónicos pares se anulan (el segundo sale con un valor negativo en dBµV porque es cero salvo por el redondeo de la coma flotante); en la práctica, una pequeña asimetría entre la subida y la bajada los hace reaparecer. La cifra que importa: lo que hace radiar una señal no es su frecuencia, sino la velocidad de sus flancos.

![Gráfica del espectro de una señal de reloj de 8 MHz y 5 V con flancos de 3 ns. El eje horizontal es la frecuencia, en escala logarítmica de 1 a 1000 MHz; el vertical, la amplitud en dBµV de 40 a 140. Cada armónico impar es una línea vertical: 130 dBµV a 8 MHz, 120 a 24 MHz, 116 a 40 MHz y bajando poco a poco hasta unos 100 dBµV hacia 150 MHz; por encima de 200 MHz bajan más deprisa y forman lóbulos, con un hueco hacia 330 MHz. La envolvente, dibujada en trazo discontinuo, es plana hasta 5,1 MHz, cae 20 dB por década hasta 106 MHz, la esquina de los flancos, y 40 dB por década a partir de ahí. Una franja sombreada marca la banda de las emisiones radiadas, por encima de 30 MHz.](figures/17-clock-spectrum.svg "Los armónicos de un reloj de 8 MHz llegan con fuerza a la banda de las emisiones radiadas")

## Modo diferencial: los lazos de la placa

Toda corriente va y vuelve. La señal sale del ATmega por una pista y regresa por el plano de masa, justo debajo (capítulo 9): la ida y la vuelta forman un lazo, y un lazo con una corriente alterna es una pequeña antena magnética. Es la emisión de **modo diferencial**: la corriente de ida y la de vuelta son iguales y opuestas, y lo que radia es el área que encierran entre las dos.

Henry Ott, en su libro *Electromagnetic Compatibility Engineering*, da una fórmula para el campo máximo de un lazo pequeño (mucho menor que `λ`), medido a una distancia `r` sobre un suelo conductor como el de un laboratorio de ensayos: `E = 263·10⁻¹⁶ · f² · A · I / r`, en V/m, con `f` en hercios, `A` en m², `I` en amperios y `r` en metros. Es una estimación del peor caso, no un cálculo exacto, pero dice de qué depende:

```python
def e_lazo(f, area, i, r=3.0):
    """Campo (V/m) de un lazo pequeño a r metros, según la fórmula de Ott."""
    return 263e-16 * f**2 * area * i / r

def dbuv_m(e):
    return round(20 * math.log10(e / 1e-6), 1)

# El quinto armónico (40 MHz) de la señal anterior: 0,6 V sobre 50 Ω de línea, unos 12,5 mA
i5 = 10 ** (armonico_dbuv(5) / 20) * 1e-6 / 50
print(round(i5 * 1e3, 1))  # => 12.5
print(dbuv_m(e_lazo(40e6, 1e-4, i5)), dbuv_m(e_lazo(40e6, 10e-4, i5)))  # => 24.9 44.9
print(dbuv_m(e_lazo(80e6, 1e-4, i5)) - dbuv_m(e_lazo(40e6, 1e-4, i5)))  # => 12.0
```

El campo crece con el **área** (diez veces más área, 20 dB más) y con el **cuadrado de la frecuencia**: con la misma corriente, el doble de frecuencia da 12 dB más. En un espectro real la corriente de los armónicos altos baja, pero en la zona de −20 dB por década de la envolvente solo baja a la mitad al doblar la frecuencia: el campo de un lazo sigue subiendo 6 dB por octava. Un lazo de 1 cm², el de una pista de 5 cm a 2 mm de su retorno, se queda en unos 25 dBµV/m a 3 m; el mismo con 10 cm², porque el retorno da un rodeo, sube a 45. La forma de bajar el modo diferencial es la del capítulo 9: retorno justo debajo, plano continuo y sin ranuras, desacoplo pegado a las patillas (capítulo 10). Es la parte del problema que depende solo de la placa.

## Modo común: los cables como antena

Ahora un cable de dos hilos, ida y vuelta, que sale de la placa. Si las corrientes de los dos hilos son iguales y opuestas, sus campos se cancelan casi del todo a distancia: es modo diferencial con un área minúscula. Pero si **los dos hilos** llevan además una pequeña corriente en el mismo sentido, esa corriente no vuelve por el cable: vuelve por el espacio, a través de la capacidad parásita entre el aparato, el suelo y lo que tenga alrededor. Es la corriente de **modo común**, y con ella el cable entero se comporta como una antena de hilo, alimentada en su base.

![Dos dibujos de una placa con un cable de dos hilos que sale por su borde derecho. Arriba, modo diferencial: la corriente sale por el hilo de señal hacia la derecha y vuelve por el hilo de retorno hacia la izquierda, con flechas opuestas de la misma longitud; sus campos se cancelan y solo radia el área pequeña entre los dos hilos. Abajo, modo común: los dos hilos llevan una corriente pequeña en el mismo sentido, hacia la derecha, que vuelve a la placa por el aire a través de la capacidad parásita con el entorno, dibujada como flechas discontinuas curvas; el cable entero hace de antena. Una fuente de ruido entre la masa de la placa y el punto donde sale el cable representa la tensión que empuja esa corriente.](figures/17-dm-cm.svg "Modo diferencial: ida y vuelta por el cable. Modo común: los dos hilos en el mismo sentido y la vuelta por el aire")

Ott da también la fórmula del peor caso para un cable corto con corriente de modo común: `E = 12,6·10⁻⁷ · f · L · I / r`, con `L` la longitud del cable. La comparación con el lazo es lo que hay que recordar de este capítulo. El límite de la FCC para equipos de clase B (los de uso doméstico; 47 CFR 15.109) entre 30 y 88 MHz es de 100 µV/m a 3 m. ¿Qué corriente lleva a ese campo en cada caso, a 48 MHz?

```python
def e_cable(f, largo, i, r=3.0):
    """Campo (V/m) de un cable corto con corriente de modo común, según Ott."""
    return 12.6e-7 * f * largo * i / r

limite = 100e-6                                   # FCC clase B, 30-88 MHz, a 3 m
i_dif = limite / e_lazo(48e6, 1e-4, 1.0)          # lazo de 1 cm²
i_cm = limite / e_cable(48e6, 1.0, 1.0)           # cable de 1 m
print(round(i_dif * 1e3, 1), "mA en el lazo")  # => 49.5 mA en el lazo
print(round(i_cm * 1e6, 2), "µA en el cable")  # => 4.96 µA en el cable
print(round(i_dif / i_cm))  # => 9981
```

Medio centenar de miliamperios en un lazo de 1 cm² frente a **cinco microamperios** en un cable de un metro: diez mil veces menos corriente para el mismo campo. Por eso el modo común manda casi siempre. Las fórmulas valen mientras el cable sea corto frente a la longitud de onda (por encima de unos 75 MHz, un metro ya resuena y el cálculo es solo orientativo), pero el orden de magnitud no cambia: unos pocos microamperios de modo común en un cable bastan para suspender un ensayo.

## De dónde sale la corriente de modo común

Nadie diseña un circuito para que mande corriente por los dos hilos a la vez. Aparece porque la masa no es un punto: entre el sitio por el que sale el cable y el resto de la placa hay cobre con inductancia, y por ese cobre pasan las corrientes de retorno de los flancos. Si la masa del conector «salta» unos milivoltios respecto a la masa del resto de la placa, el cable queda alimentado como una antena contra la propia placa, que hace de la otra mitad del dipolo.

¿Cuántos milivoltios? Hace falta un modelo de lo que ve esa tensión: la impedancia de modo común de un cable. Las normas de inmunidad conducida (IEC 61000-4-6) la representan con **150 Ω**, y es un valor razonable para una estimación:

```python
z_cm = 150.0
v_max = i_cm * z_cm
print(round(v_max * 1e3, 2), "mV")  # => 0.74 mV
# Una vía de masa (del orden de 1 nH) y un flanco de 20 mA en 3 ns:
print(round(1e-9 * 20e-3 / 3e-9 * 1e3, 1), "mV")  # => 6.7 mV
```

Tres cuartos de milivoltio entre la masa del conector y la de la placa bastan para que un cable de un metro alcance el límite; un solo flanco de 20 mA a través de un nanohenrio de vía da casi siete. Las reglas de layout contra el modo común salen de aquí:

- **Todos los conectores en el mismo borde**. Si un cable sale por la izquierda y otro por la derecha, cualquier diferencia de tensión de masa entre los dos bordes los alimenta como un dipolo, con la placa entera en medio. Con los dos en el mismo borde, la masa entre ellos es un trozo corto de plano y apenas hay diferencia.
- **Nada rápido cerca de los conectores**. El cristal, el SPI, el conversor USB-serie: en el lado opuesto al de los cables, para que sus corrientes de retorno no pasen por la masa del conector.
- **Plano de masa continuo hasta el conector**. Una ranura entre la zona digital y el conector obliga a las corrientes a rodearla y crea justo la diferencia de tensión que alimenta el cable (capítulo 9).
- **Filtrar en el conector**: un condensador de cada línea a la masa del conector, o un choque de modo común, para que lo que llega al cable ya no lleve los armónicos. Y la malla de un cable apantallado, a la masa o al chasis **en el conector**, en todo su perímetro, no con un cable suelto (un «rabito» de malla tiene inductancia y deja pasar el modo común).

## El choque de modo común

Un **choque de modo común** son dos bobinados en el mismo núcleo de ferrita, uno en cada hilo, enrollados de forma que las corrientes de modo diferencial (iguales y opuestas) crean flujos que se cancelan, y las de modo común (en el mismo sentido) los suman. Para la señal es casi un cable; para el modo común, una inductancia grande con pérdidas. Una ferrita de clip alrededor de un cable hace lo mismo con todos los hilos a la vez.

La simulación de un cable con una carga de 100 Ω en el otro extremo y los 150 Ω de modo común, con y sin un choque. El choque es un ejemplo, no un componente concreto: dos bobinados de 4,7 µH acoplados con `k = 0,99` y las pérdidas de la ferrita representadas con 1 kΩ en paralelo con cada uno. Cuatro copias del mismo circuito: con una señal diferencial de 1 V y con 10 mV de ruido de modo común, con y sin choque:

```spice
Choque de modo comun: deja pasar la señal y frena el modo comun
.subckt CABLE sb rb ra params: lc=1n k=0.5 rp=1meg
* sb y rb: señal y retorno en la placa; ra: el punto contra el que radia el cable.
L1 sb sc {lc}
L2 rb rc {lc}
K1 L1 L2 {k}
R1 sb sc {rp}
R2 rb rc {rp}
Rcarga sc rc 100
Rcm rc ra 150
.ends CABLE
Vd1 s1 0 ac 1
Xd1 s1 0 0 CABLE
Vd2 s2 0 ac 1
Xd2 s2 0 0 CABLE lc=4.7u k=0.99 rp=1k
Vc1 0 m1 ac 10m
Xc1 0 0 m1 CABLE
Vc2 0 m2 ac 10m
Xc2 0 0 m2 CABLE lc=4.7u k=0.99 rp=1k
.control
ac dec 100 100k 300meg
let idif_sin = mag(i(vd1))
let idif_con = mag(i(vd2))
let icm_sin = mag(i(vc1))
let icm_con = mag(i(vc2))
meas ac dif_sin find idif_sin at=10meg
meas ac dif_con find idif_con at=10meg
meas ac cm_sin find icm_sin at=48meg
meas ac cm_con find icm_con at=48meg
let mejora = 20*log10(cm_sin/cm_con)
print dif_sin  $ => 10,0 mA
print dif_con  $ => 9,98 mA
print cm_sin  $ => 66,7 µA
print cm_con  $ => 16,2 µA
print mejora  $ => 12,3 ±0,2
.endc
.end
```

La señal de 10 MHz no se entera del choque: 9,98 mA frente a 10 mA. La corriente de modo común a 48 MHz baja de 66,7 a 16,2 µA, 12,3 dB. Las dos cifras de modo común están muy por encima de los 5 µA del límite: 10 mV de ruido de masa son demasiados, y el choque ayuda pero no lo arregla. Esa es la lección práctica: un choque o una ferrita de clip ganan unos pocos decibelios cuando el problema ya está en el laboratorio; el layout que evita que la masa del conector salte gana decenas.

```python
for i in (66.7e-6, 16.2e-6):
    print(dbuv_m(e_cable(48e6, 1.0, i)), "dBµV/m")
print(dbuv_m(limite))  # => 40.0
```

```text
62.6 dBµV/m
50.3 dBµV/m
```

## Qué mide un ensayo de emisiones

Un ensayo de emisiones no mide «la placa»: mide el aparato completo, con sus cables, en una configuración normalizada. En la Unión Europea, los equipos multimedia y de tecnologías de la información se ensayan según la **CISPR 32** (publicada como EN 55032); en Estados Unidos, según la parte 15 de las normas de la FCC (47 CFR 15). Las dos distinguen dos clases: la **A**, para entornos comerciales e industriales, con límites más altos, y la **B**, para uso doméstico, más estricta. Las dos miden dos cosas:

- **Emisiones conducidas**, de 150 kHz a 30 MHz: lo que sale por el cable de alimentación. Se mide con una **LISN** (red de estabilización de impedancia de línea; la FCC especifica una de 50 µH y 50 Ω en 15.107) que da al cable una impedancia conocida y separa el ruido hacia el analizador. A esas frecuencias, un cable de unos metros es demasiado corto para radiar bien, así que se mide la tensión.
- **Emisiones radiadas**, a partir de 30 MHz: el campo eléctrico a una distancia fija (3 o 10 m) con una antena, en una cámara semianecoica o en un campo abierto. El aparato gira sobre una mesa y la antena sube y baja (entre 1 y 4 m) en las dos polarizaciones, para encontrar el máximo. El límite superior de la banda depende de la frecuencia más alta que use el aparato: según la FCC (15.33), con relojes de hasta 108 MHz se mide hasta 1 GHz.

Las cifras de la FCC, que se pueden consultar libremente en el texto oficial, en las unidades de los analizadores, y el paso de 10 a 3 m (el campo baja con `1/r` en campo lejano):

| Banda (MHz) | Clase B a 3 m (µV/m) | Clase A a 10 m (µV/m) |
|---|---|---|
| 30–88 | 100 | 90 |
| 88–216 | 150 | 150 |
| 216–960 | 200 | 210 |
| > 960 | 500 | 300 |

```python
print([dbuv_m(e * 1e-6) for e in (100, 150, 200, 500)])  # => [40.0, 43.5, 46.0, 54.0]
print(round(20 * math.log10(10 / 3), 1), "dB")  # => 10.5 dB
```

Pasados a la misma distancia, la clase A permite unos 10 dB más que la B. Los límites de la CISPR 32 son del mismo orden, pero la norma es de pago y no los reproduzco aquí: si diseñas un producto, el laboratorio te dirá cuáles le aplican.

Dos detalles del analizador explican cosas que sorprenden la primera vez. El primero, el **ancho de banda de resolución**: entre 30 MHz y 1 GHz es de 120 kHz, así que el analizador suma toda la energía de esa ventana; un reloj con espectro ensanchado (*spread spectrum*, que modula ligeramente su frecuencia) reparte cada armónico en una banda más ancha y baja la lectura, sin bajar la energía total. El segundo, el **detector**: las normas usan el cuasipico y el promedio, que pesan menos un ruido que aparece a ráfagas que uno continuo. Un pico que el analizador de tu mesa muestra con el detector de pico puede quedar varios decibelios más abajo con el de la norma.

!!! nota "Pre-ensayo en tu mesa"
    Un laboratorio de EMC cuesta caro por hora. Antes de ir, una **sonda de campo cercano** (un lazo pequeño al final de un coaxial) sobre la placa encuentra los lazos que radian (capítulo 26 de *Electrónica de potencia*), y una **sonda de corriente** alrededor de cada cable mide su corriente de modo común, que con la fórmula de Ott da una estimación del campo. Ninguna de las dos da el resultado del ensayo, pero las dos comparan: si un cambio de layout baja la corriente de modo común 10 dB, el campo radiado también bajará del orden de 10 dB.

## Bajar las emisiones: el orden de las palancas

Ordenadas de más barata y eficaz a más cara y de último recurso:

1. **El retorno**: plano de masa continuo bajo todas las señales rápidas, sin ranuras y con las vías de cambio de capa acompañadas por una vía de masa (capítulos 8 y 9). Baja el modo diferencial y, sobre todo, evita las diferencias de tensión en la masa que alimentan el modo común.
2. **La colocación**: los conectores juntos en un borde, lo rápido lejos de ellos, el desacoplo pegado a cada patilla de alimentación (capítulo 10).
3. **Los flancos**: una resistencia en serie de unas decenas de ohmios a la salida de un reloj o de un bus rápido, que con la capacidad de la pista y de la entrada forma un paso bajo. No hace falta que un SPI de 8 MHz tenga flancos de 3 ns.
4. **El filtrado en los conectores**: condensadores a masa, ferritas, choques de modo común.
5. **El blindaje**: una caja metálica bien cerrada, con los cables apantallados unidos a ella en su perímetro. Funciona, pero es caro y cualquier ranura o cable mal unido lo anula.

La resistencia en serie del tercer punto, con números. Con 15 pF de carga (pista y entrada; una hipótesis de orden de magnitud), el tiempo de subida de un paso bajo RC es `2,2·R·C`, que se suma cuadráticamente al del propio pin:

```python
def tr_total(r, c=15e-12, tr_pin=3e-9):
    return math.hypot(tr_pin, 2.2 * r * c)

for r in (0, 33, 100):
    tr = tr_total(r)
    print(f"{r:3d} Ω: tr = {tr * 1e9:.1f} ns, esquina en {1 / (math.pi * tr) / 1e6:.0f} MHz")
```

```text
  0 Ω: tr = 3.0 ns, esquina en 106 MHz
 33 Ω: tr = 3.2 ns, esquina en 100 MHz
100 Ω: tr = 4.5 ns, esquina en 71 MHz
```

Por encima de la esquina, la envolvente cae 40 dB por década: con 100 Ω, a 300 MHz los armónicos bajan del orden de `40·log10(106/71)`, unos 7 dB, sin tocar nada más. A 8 MHz, un flanco de 4,5 ns es de sobra: el periodo es de 125 ns.

## En la mesa

Necesitas la placa con el ATmega328P de *Electrónica digital* (o cualquier placa con un microcontrolador a 5 V), un osciloscopio con FFT o un analizador de espectro barato, y una **sonda de lazo** casera: un trozo de cable coaxial de 50 Ω de un metro con un conector BNC en un extremo y, en el otro, el vivo doblado en una espira de 1 a 2 cm de diámetro y soldado a la malla. Un cable de un metro de largo, sin conectar en el otro extremo, hará de antena.

1. Programa una salida para que conmute a 1 MHz con un ciclo de trabajo del 50 % (con un temporizador en modo CTC, capítulo 14 de *Electrónica digital*). Con la FFT del osciloscopio en la propia patilla, mira los armónicos: impares fuertes, pares mucho más débiles.
2. Suelda en esa patilla un cable de un metro tendido junto a la placa, con el extremo libre. Pasa la sonda de lazo a lo largo del cable y por encima de la placa, y anota en qué sitio ves los armónicos más altos (a 30–100 MHz).
3. Conecta entre la masa de la placa y la masa del osciloscopio un cable de masa largo, y luego uno corto: la diferencia en los armónicos altos del cable es corriente de modo común que encuentra otro camino de vuelta.
4. Pon una resistencia de 330 Ω en serie con la patilla, junto a ella, y repite la medida del paso 2.

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Armónicos pares frente a impares en la patilla | mucho más bajos (con un 50 % exacto, cero) | `sinc(n·π·d)` con `d` = 0,5 |
| Caída del armónico n frente al fundamental (1 MHz, por debajo de la esquina) | unos `20·log10(n)` dB: 9,5 dB el 3.º, 14 dB el 5.º | envolvente de −20 dB por década |
| Cambio con 330 Ω en serie (con unos 15 pF de carga) | flanco de unos 11 ns: armónicos por encima de 30 MHz del orden de 10 dB más bajos | `2,2·R·C` y la envolvente de −40 dB/década |

Las cifras absolutas de la sonda casera no significan nada: su respuesta depende de la frecuencia y de la distancia. Lo que se compara son los cambios, en decibelios, de una medida a otra con la sonda en el mismo sitio.

```python
tr_330 = tr_total(330)
print(round(tr_330 * 1e9, 1), "ns")  # => 11.3 ns
print(round(40 * math.log10(tr_330 / 3e-9), 1), "dB")  # => 23.0 dB
print(round(20 * math.log10(3), 1), round(20 * math.log10(5), 1))  # => 9.5 14.0
```

Los 23 dB son la diferencia entre las dos envolventes muy por encima de las dos esquinas (de 106 y de 28 MHz); entre 30 y 100 MHz, donde la esquina nueva ya cae pero la vieja todavía no, la diferencia es menor, del orden de 10 dB. Por eso la tabla dice «del orden de 10 dB» en esa banda.

## Avería

Un registrador de datos con un ATmega328P, alimentado por USB y con un sensor al final de un cable de dos metros, suspende las emisiones radiadas en el laboratorio: un pico a 96 MHz, 6 dB por encima del límite. Las pruebas del laboratorio:

- Sin el cable del sensor (con el sensor sobre la placa), el pico baja 14 dB y el aparato pasa.
- Con una ferrita de clip en el cable del sensor, el pico baja 7 dB: pasa por 1 dB.
- El conector del sensor está en el borde opuesto al conector USB. Entre los dos pasa, por la capa de abajo, el plano de masa, interrumpido por una ranura larga donde va una pista de alimentación.
- El SPI que lee una memoria va a 8 MHz y cruza la ranura.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

96 MHz es un múltiplo de 16 MHz (el sexto armónico del reloj) y del SPI (el duodécimo de 8 MHz, un armónico par que existe porque el ciclo de trabajo no es perfecto). Lo decisivo es que el pico depende del **cable**: sin él baja 14 dB, y con una ferrita, que solo actúa sobre el modo común, baja 7. Es corriente de modo común en el cable del sensor.

¿Qué la alimenta? Los dos cables salen por bordes opuestos: entre sus masas está toda la placa, y la ranura obliga a la corriente de retorno del SPI a rodearla, creando una diferencia de tensión entre las dos mitades del plano. El cable USB y el del sensor forman un dipolo alimentado por esa diferencia, con la placa en medio. Con las cifras de la sección del modo común, basta menos de un milivoltio:

```python
limite_96 = 150e-6                                # FCC clase B, 88-216 MHz, a 3 m
i_96 = limite_96 / e_cable(96e6, 2.0, 1.0)
print(round(i_96 * 1e6, 2), "µA")  # => 1.86 µA
print(round(i_96 * z_cm * 1e3, 2), "mV")  # => 0.28 mV
```

Con el doble de frecuencia y un cable el doble de largo que en el ejemplo, el límite de esa banda (150 µV/m) se alcanza con menos de 2 µA, que 150 Ω de modo común convierten en menos de 0,3 mV de diferencia de masa. Y a 96 MHz, dos metros de cable están cerca de resonar (como media onda, a 75 MHz), así que la fórmula del cable corto se queda corta.

La ferrita lo deja pasar por 1 dB: un margen que cualquier variación de la producción se come. La solución es de layout: cerrar la ranura (llevar esa pista de alimentación por otra capa o como un puente de cobre ancho en la capa de arriba), que el SPI vuelva bajo su pista, y en la siguiente revisión poner los dos conectores en el mismo borde. La ferrita, si se deja, como margen añadido.
</details>

## Resumen

- Una placa emite porque tiene corrientes que cambian deprisa y conductores (pistas, lazos, sobre todo cables) con un tamaño comparable a la longitud de onda: un metro de cable es un cuarto de onda a 75 MHz.
- Lo que crea las frecuencias altas son los flancos, no la frecuencia de la señal: una señal de 8 MHz con flancos de 3 ns tiene más de 100 dBµV de armónicos a 100 MHz.
- El **modo diferencial** radia por el área del lazo de ida y vuelta: crece con el área y con `f²`. Se baja con el retorno justo debajo y el desacoplo pegado.
- El **modo común** radia por los cables, con corrientes que van en el mismo sentido por todos los hilos y vuelven por el aire. Para el mismo campo hacen falta unas diez mil veces menos corriente que en un lazo de 1 cm²: unos 5 µA en un metro de cable a 48 MHz alcanzan el límite de clase B de la FCC.
- Esa corriente la empuja la diferencia de tensión entre la masa del conector y la del resto de la placa: menos de un milivoltio basta. Conectores juntos, lo rápido lejos de ellos, plano continuo y filtrado en el conector.
- Un choque de modo común deja pasar la señal y frena el modo común; en la simulación gana 12 dB, útil como margen pero no como solución.
- Los ensayos (CISPR 32/EN 55032, FCC parte 15) miden conducidas de 150 kHz a 30 MHz con una LISN y radiadas desde 30 MHz con una antena a 3 o 10 m, con clases A y B.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una placa pasa las emisiones radiadas con su cable USB de 1 m y suspende con uno de 2 m. ¿Por qué, si la placa es la misma?</summary>

Porque lo que radia es el cable, no la placa: casi seguro es modo común. Según la fórmula de Ott, el campo de un cable corto es proporcional a su longitud, así que con la misma corriente de modo común, el doble de cable da el doble de campo, 6 dB más. Y además, la frecuencia a la que el cable resuena como cuarto de onda baja de 75 a 37 MHz: los armónicos que antes caían lejos de la resonancia ahora pueden caer cerca, y una antena resonante radia mucho mejor que lo que predice la fórmula del cable corto.

```python
print(round(20 * math.log10(2), 1), round(C0 / 4 / 2.0 / 1e6, 1))  # => 6.0 37.5
```

La placa no es inocente: alimenta el cable con la diferencia de tensión de su masa. El arreglo duradero está en ella (conectores, plano, filtrado en el conector); una ferrita en el cable es el parche.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula cuántos decibelios gana un lazo de modo diferencial al pasar de una placa de dos capas, con el retorno a 1,5 mm, a una de cuatro, con el plano a 0,2 mm, para una pista de 4 cm.</summary>

El área del lazo es la longitud por la separación entre la pista y su retorno (las referencias del libro: 1,53 mm de dieléctrico en la de dos capas y 0,20 mm de prepreg hasta el plano en la de cuatro, capítulo 8):

```python
a2 = 0.04 * 1.53e-3
a4 = 0.04 * 0.20e-3
print(round(a2 * 1e4, 3), round(a4 * 1e4, 3), "cm²")  # => 0.612 0.08 cm²
print(round(20 * math.log10(a2 / a4), 1), "dB")  # => 17.7 dB
```

Unos 18 dB menos de campo de modo diferencial con la misma corriente, solo por acercar el retorno. Es una de las razones por las que una placa de cuatro capas pasa los ensayos con más facilidad. Pero el modo común no depende de esa área, sino de las diferencias de tensión en la masa y de los cables: la placa de cuatro capas ayuda también ahí (un plano entero tiene menos inductancia), pero no corrige unos conectores mal colocados.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas una placa diseñada con ayuda de una IA: un ESP32 en el centro, el USB en el borde izquierdo y un conector para una tira de LED en el derecho; un plano de masa con una ranura para que pasen las pistas de la tira. ¿Qué te preocupa de cara a las emisiones?</summary>

Tres cosas, por orden:

1. **Los conectores en bordes opuestos.** El cable USB y el de la tira forman un dipolo con la placa en medio; cualquier diferencia de tensión de masa entre los dos bordes los alimenta en modo común. Si se puede, los dos en el mismo borde.
2. **La ranura del plano.** Las corrientes de retorno de lo que la cruce tienen que rodearla: lazos grandes (modo diferencial) y, sobre todo, diferencias de tensión entre las dos mitades de la masa (modo común). Las pistas de la tira pueden ir por la capa de arriba sin cortar el plano de abajo.
3. **La tira de LED** lleva datos con flancos rápidos y, en muchas tiras, corrientes conmutadas de varios amperios por un cable que puede medir metros: una antena larga con su propia fuente. Una resistencia en serie en la línea de datos, junto al conector, y un condensador de desacoplo en la entrada de alimentación de la tira, con la masa en el mismo punto del conector.

El esquema puede estar perfecto y la placa suspender igual: ninguna de estas tres cosas aparece en el esquema, y una herramienta que coloca y enruta sin saber por dónde vuelven las corrientes no las va a ver.
</details>
