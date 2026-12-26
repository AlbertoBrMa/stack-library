# Audio y analógica: fallos típicos

Los aparatos de audio tienen una ventaja enorme para quien repara: la avería **se oye**, y el oído es un instrumento muy fino. Un zumbido, un chasquido al girar el volumen, un sonido sin graves, una distorsión que solo aparece fuerte, un auricular mudo: cada síntoma apunta a una familia de causas, y casi todas son pocas y muy repetidas. El inconveniente es que el oído no da números. Este capítulo traduce cada síntoma a medidas de multímetro y osciloscopio, con valores esperados calculados o simulados, para que la reparación no dependa de «a mí me suena mejor».

Partimos de *Electrónica analógica*: el amplificador de auriculares de su capítulo 14 (que aquí se avería), los operacionales con una sola alimentación (capítulos 15 a 17), el ruido (capítulo 23) y los macromodelos de su biblioteca `modelos.lib`, que se usa idéntica. Todo es de baja tensión: pilas, USB o una fuente de laboratorio. Los equipos de audio conectados a la red (amplificadores de válvulas o de potencia, mesas de mezclas) quedan fuera de la mesa: dentro tienen tensiones peligrosas y condensadores que guardan carga apagados, y solo se tratan como teoría.

## Los síntomas y lo que significan

Antes de abrir nada, se escucha con atención y se responden cuatro preguntas, porque cada respuesta descarta media placa:

- **¿Pasa en los dos canales o en uno?** Un aparato estéreo lleva dentro su propia referencia: el canal sano. Todo lo que se mida en el malo (tensiones de continua, ganancia, ruido) se compara con el mismo punto del bueno. Si los dos fallan igual, la causa es común: alimentación, potenciómetro doble, entrada o masa.
- **¿Cambia con el volumen?** Un ruido que sube con el volumen entra antes del potenciómetro (en la fuente o en la entrada); uno que no cambia, después.
- **¿Cambia al mover algo?** Si cambia al girar un mando, es el mando; al mover un cable o un conector, es un contacto (capítulo 22); al acercar la mano o al cambiar la posición de los cables, es un acoplamiento o una masa.
- **¿Qué frecuencia tiene?** Un zumbido grave y limpio de 50 Hz es casi siempre un lazo de masa o un acoplamiento magnético; uno más áspero, de 100 Hz y con armónicos, es el rizado de una fuente rectificada en doble onda, que se oye cuando sus condensadores se secan (capítulo 17). Un soplido continuo es ruido térmico o de un semiconductor (capítulo 23 de *Analógica*); un chisporroteo irregular, un contacto o un componente que falla.

![Escalera de diagnóstico de un aparato de audio. Arriba, el síntoma: suena mal, con ruido o no suena. Primer peldaño: ¿falla un solo canal? Si sí, se compara con el canal sano punto a punto: la avería está en lo que no comparten. Segundo peldaño: ¿cambia al girar un mando? Si sí, el potenciómetro está sucio o gastado, o lleva continua. Tercer peldaño: ¿cambia al mover un cable? Si sí, es un contacto: el conector o el cable, capítulo 22. Cuarto peldaño: ¿zumba a 50 o a 100 Hz? Si sí, 50 Hz es un lazo de masa y 100 Hz el rizado de la fuente. Quinto peldaño: ¿faltan graves o hay recorte? Si sí, un condensador de acoplo seco o un punto de trabajo desplazado. Si no es nada de eso, se mide la respuesta con el generador, etapa a etapa.](figures/21-audio-ladder.svg "Del síntoma a la familia de causas: canal, mando, cable, frecuencia y forma de onda")

## El potenciómetro que rasca

Un potenciómetro es una pista resistiva (carbón en los baratos, cermet o plástico conductor en los buenos) y un cursor de láminas metálicas que roza sobre ella. Con los años, la pista se gasta justo en las posiciones más usadas, se ensucia de polvo y grasa, y las láminas pierden presión. El resultado es que, al girar, el contacto se interrumpe durante milisegundos o cambia de resistencia a saltos: es el **rascado**, ese chisporroteo que acompaña al mando.

Un potenciómetro de volumen sano rasca poco aunque esté gastado, porque por su cursor solo pasa la señal de audio: si el contacto se pierde un instante, la salida cae a cero y vuelve, un pequeño hueco en la música. El rascado fuerte, el que suena como un trueno, aparece cuando **por el potenciómetro pasa continua**. Con continua en la pista, cada pérdida de contacto es un escalón de tensión, y un escalón, amplificado, es un golpe seco en el altavoz. Esa continua viene casi siempre de un condensador de acoplo que ya no bloquea bien: un electrolítico con fuga, que deja pasar corriente desde la polarización de la etapa anterior. Las hojas de datos de los electrolíticos de uso general dan como fuga máxima, a la tensión nominal y tras unos minutos, el mayor de 0,01·C·V o 3 µA; uno viejo o que ha pasado años sin tensión puede dejar pasar bastante más:

```python
def escalon(fuga, r_pot=10e3, cursor=0.5, ganancia=11):
    """Golpe en la salida cuando el cursor pierde el contacto con continua en la pista."""
    v_pista = fuga * r_pot                 # la fuga cae a masa por el potenciómetro
    return round(v_pista * cursor * ganancia, 3)

fuga_nominal = max(0.01 * 10 * 16 * 1e-6, 3e-6)   # 10 µF y 16 V: 0,01·C·V en µA, o 3 µA
print(round(fuga_nominal * 1e6, 1))  # => 3.0
print(escalon(fuga_nominal))  # => 0.165
print(escalon(30e-6))  # => 1.65
```

Con la fuga máxima de un condensador nuevo, cada pérdida de contacto da un escalón de 0,165 V a la salida de un preamplificador de ganancia 11; con diez veces más fuga, 1,65 V, tanto como la señal entera. Por eso un potenciómetro que «rasca mucho» pide dos medidas antes que el limpiador: la **continua en el cursor** respecto a masa, con el multímetro (debería ser cero o casi, unos pocos milivoltios), y, si la hay, la fuga del condensador que lo alimenta. Cambiar el potenciómetro sin cambiar el condensador deja un potenciómetro nuevo que rascará pronto, porque la continua erosiona la pista en cada pérdida de contacto.

La reparación del potenciómetro en sí tiene tres niveles:

1. **Girarlo de tope a tope** veinte o treinta veces. Arrastra el polvo y a veces basta en uno que llevaba años sin moverse.
2. **Limpiador de contactos** específico, en aerosol, por la ranura del cuerpo, y girarlo de nuevo. Los limpiadores que dejan película lubricante están pensados para esto; un desengrasante agresivo o un aceite cualquiera disuelven la pista de carbón o la dejan pegajosa. Es inflamable: con el aparato desenchufado y lejos del soldador.
3. **Cambiarlo**. Si la pista está gastada (el rascado no desaparece y la resistencia entre cursor y un extremo salta al girar despacio), no tiene arreglo. El de recambio tiene que tener el mismo valor, la misma **ley** (lineal, «B», o logarítmica, «A», en la nomenclatura más extendida; la letra no es universal, así que se comprueba en la hoja o midiendo la resistencia a media vuelta) y el mismo eje y huella.

## El condensador de acoplo que se seca

Un electrolítico pierde capacidad con los años y el calor (capítulo 3): el electrolito se evapora poco a poco a través de la junta, y lo hace más deprisa cuanto más caliente está. En una fuente, eso sube el rizado (capítulo 17). En audio, donde el electrolítico suele estar **en serie** con la señal como condensador de acoplo, lo que cambia es la frecuencia de corte del filtro paso alto que forma con la impedancia que tiene detrás. Menos capacidad, corte más alto: **se pierden los graves**.

El caso más claro es el condensador de salida del amplificador de auriculares del capítulo 14 de *Analógica*: 470 µF en serie con los auriculares de 32 Ω, que pone el corte en unos 7 Hz. Con tan poca impedancia detrás, el condensador tiene que ser enorme, y un electrolítico enorme y caliente es de lo primero que envejece. La simulación es la de aquel capítulo, con la biblioteca de modelos del libro (idéntica en todos los capítulos que la usan) y una resistencia en serie con el condensador, `RESR`, para su resistencia serie equivalente:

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
Amplificador de auriculares: el condensador de salida se seca
.include modelos.lib
Vcc vcc 0 9
Vin ent 0 dc 0 ac 1
C1 ent b 10u
R1 vcc b 56k
R2 b 0 10k
Q1 c b e Q2N3904
RE e 0 1k
RG e x 680
CE x 0 100u
RC vcc b1 4.7k
RV b1 d1 330
D1 d1 d2 D1N4148
D2 d2 c D1N4148
Q2 vcc b1 e2 Q2N3904
RE2 e2 sal0 2.2
Q3 0 c e3 Q2N3906
RE3 sal0 e3 2.2
CO sal0 co 470u
RESR co sal 0.1
RL sal 0 32
.control
ac dec 50 5 100k
meas ac g1k find vdb(sal) at=1k
meas ac g50 find vdb(sal) at=50
meas ac fc when vdb(sal)=g1k-3 cross=1
let caida = g50 - g1k
print g1k  $ => 15,25
print fc  $ => 6,90 Hz
print caida  $ => -0,07 ±0,01
alter CO 47u
ac dec 50 5 100k
meas ac g1k find vdb(sal) at=1k
meas ac g50 find vdb(sal) at=50
meas ac fc when vdb(sal)=g1k-3 cross=1
let caida = g50 - g1k
print fc  $ => 57,2 Hz
print caida  $ => -3,62
alter CO 22u
ac dec 50 5 100k
meas ac g1k find vdb(sal) at=1k
meas ac g50 find vdb(sal) at=50
meas ac fc when vdb(sal)=g1k-3 cross=1
let caida = g50 - g1k
print fc  $ => 120,5 Hz
print caida  $ => -8,37
alter CO 470u
alter RESR 5
ac dec 50 5 100k
meas ac g1k find vdb(sal) at=1k
print g1k  $ => 14,55
.endc
.end
```

La ganancia en la banda es de 15,25 dB y, con el condensador sano, el corte está en 6,9 Hz: a 50 Hz no se pierde casi nada (0,07 dB). Con la décima parte de capacidad, 47 µF, el corte sube a 57 Hz y a 50 Hz falta 3,6 dB: el bombo y el bajo suenan claramente más flojos. Con 22 µF, el corte está en 120 Hz y a 50 Hz faltan 8,4 dB, casi un tercio de la tensión: el sonido es «de lata». La ESR, en cambio, importa poco aquí: 5 Ω en serie con 32 Ω quitan 0,7 dB en toda la banda, un cambio de volumen que el oído apenas nota.

Los cortes simulados encajan con un filtro de primer orden con una resistencia total de unos 59 Ω: los 32 Ω de los auriculares más unos 27 Ω de resistencia de salida de la etapa y de sus resistencias de emisor, vistos desde el condensador. Con esa cuenta se puede dibujar la respuesta para cualquier capacidad:

```python
import math

def r_total(fc, c):
    return 1 / (2 * math.pi * c * fc)

def caida(f, c, r=59.0):
    """dB que pierde un paso alto de primer orden a la frecuencia f."""
    fc = 1 / (2 * math.pi * r * c)
    return round(-10 * math.log10(1 + (fc / f) ** 2), 2)

print(round(r_total(57.2, 47e-6) - 32, 1))  # => 27.2
print(caida(50, 47e-6), caida(50, 22e-6))  # => -3.65 -8.46
```

El modelo de primer orden da casi lo mismo que la simulación a 50 Hz (−3,65 frente a −3,62 dB con 47 µF): el resto del circuito apenas pinta a esa frecuencia. Con 470 µF da un corte de 5,7 Hz en lugar de 6,9, porque por debajo de 10 Hz empiezan a contar los otros dos condensadores, C1 y CE, que el modelo simple no tiene.

![Gráfica de la ganancia relativa, en decibelios de 0 a menos 21, frente a la frecuencia de 10 Hz a 20 kHz en escala logarítmica, del amplificador de auriculares con tres condensadores de salida, según el modelo de primer orden con 59 ohmios en total. Con 470 µF (azul), la curva está plana en 0 dB en todo el rango, que solo cae algo más de 1 dB a 10 Hz. Con 47 µF (amarillo), cae 3 dB en 57 Hz y unos 15 dB a 10 Hz. Con 22 µF (gris), cae 3 dB en 123 Hz y unos 22 dB a 10 Hz, que queda fuera de la gráfica. Una línea vertical discontinua marca 50 Hz, el bombo de una canción, y otra horizontal los menos 3 dB.](figures/21-coupling-cap-bode.svg "Un condensador de acoplo que ha perdido capacidad sube el corte de graves")

Lo que confirma el diagnóstico:

- **Comparar con el otro canal**: con el generador a 50 Hz y a 1 kHz en la entrada y la misma amplitud, se mide la salida de los dos canales con el osciloscopio. Si a 1 kHz dan lo mismo y a 50 Hz uno da bastante menos, el condensador de acoplo de ese canal ha perdido capacidad.
- **Medir el condensador**: la capacidad, fuera del circuito, con un capacímetro o el modo de capacidad del multímetro (en el circuito, lo que hay en paralelo falsea la medida); la ESR, con un medidor de ESR, que sí suele funcionar en el circuito porque mide a 100 kHz con muy poca tensión. Un electrolítico abombado por arriba o con restos secos en la base se cambia sin medirlo.

El recambio: la misma capacidad o algo más (en un acoplo, más capacidad solo baja el corte), la misma tensión o más, preferiblemente de 105 °C y de larga vida si va cerca de algo que se calienta, y **la polaridad correcta**: el positivo hacia el lado con más continua (en este amplificador, hacia `sal0`, que está a unos 5 V). Un electrolítico montado al revés se calienta, pierde y puede reventar la válvula de seguridad de su cápsula; por eso el amplificador se prueba la primera vez con la carga de prueba, sin auriculares puestos, y mirando el condensador.

## El zumbido del lazo de masa

Un zumbido grave de 50 Hz que aparece al conectar dos aparatos entre sí, y desaparece al desconectar el cable de audio, es casi siempre un **lazo de masa**. La masa del cable de audio (la malla) une las masas de los dos aparatos, pero esas masas ya estaban unidas por otro camino: la toma de tierra de los dos enchufes de la red, la malla de otro cable o la masa del USB de un ordenador. Los dos caminos forman una espira. Por ella circula una corriente de 50 Hz, por dos razones: los dos puntos de tierra no están exactamente a la misma tensión (por las corrientes de fuga de otros aparatos que vuelven por el conductor de protección), y la espira abraza el campo magnético de los cables de la red y de los transformadores cercanos, que induce en ella una tensión (capítulo 15 de *Circuitos*).

Esa corriente pasa por la malla del cable de audio, que tiene resistencia, y la caída en la malla se suma a la señal: para el aparato que recibe, la referencia del emisor está desplazada en esa caída. Un orden de magnitud, con valores ilustrativos (no medidos):

```python
import math

v_lazo = 0.05            # V a 50 Hz entre las dos tierras, ilustrativo
r_tierras = 0.4          # ohmios de los conductores de protección, ida y vuelta, ilustrativo
r_malla = 0.1            # ohmios de la malla de un cable de 2 m, ilustrativo
i_lazo = v_lazo / (r_tierras + r_malla)
zumbido = i_lazo * r_malla
senal = 0.316            # V eficaces: el nivel de línea doméstico de −10 dBV
print(round(i_lazo, 2), round(zumbido * 1e3, 1))  # => 0.1 10.0
print(round(20 * math.log10(senal / zumbido), 1))  # => 30.0
```

Diez milivoltios de zumbido frente a 316 mV de señal es una relación de solo 30 dB: el zumbido se oye perfectamente en cualquier pasaje tranquilo. Lo que cuenta es la **resistencia de la malla**: el zumbido es proporcional a ella, y por eso un cable largo y fino zumba más que uno corto y grueso, y una malla con algunos hilos rotos junto al conector (capítulo 22) puede convertir una instalación silenciosa en una que zumba.

Las soluciones, de la más sencilla a la más completa:

- **Acortar la espira**: alimentar los dos aparatos desde la misma regleta y llevar juntos los cables de audio y de alimentación, para que la espira abrace menos campo.
- **Romper el lazo en la señal, no en la tierra**: un aislador de masa (dos transformadores de audio, uno por canal) o una caja de inyección pasan la señal sin unir las masas. Con un ordenador que zumba al cargar, un adaptador de audio por USB alimentado por el propio portátil sin el cargador conectado confirma el diagnóstico.
- **Entradas balanceadas**: los equipos profesionales envían la señal por dos hilos en contrafase y la entrada resta los dos; la caída en la malla, que es igual en los dos hilos, se cancela según el rechazo en modo común de la entrada (capítulo 16 de *Analógica*).

Lo que **nunca** se hace es quitar la toma de tierra de un aparato conectado a la red (con un adaptador sin tierra o cortando el terminal) para que deje de zumbar. Esa tierra es la protección contra un fallo de aislamiento: sin ella, una carcasa metálica puede quedar a la tensión de la red sin que salte el diferencial (capítulo 25). El zumbido se arregla en el cable de audio, nunca en la tierra.

## El operacional que se queda pegado

Los preamplificadores modernos con una sola alimentación (pilas, USB, el 9 V de un pedal de guitarra) polarizan sus operacionales en la mitad de la tensión con un divisor y un condensador de desacoplo: es la masa virtual de media alimentación del capítulo 15 de *Analógica*. Toda la etapa trabaja alrededor de ese punto medio, y si el punto medio se mueve, la etapa se queda **pegada** a uno de los raíles: la señal sale recortada por la mitad o no sale.

La avería típica es que el condensador del punto medio, un electrolítico de 10 µF, desarrolle fuga: en paralelo con la resistencia de abajo del divisor, su fuga baja el punto medio. Un preamplificador no inversor de ganancia 11 con un LM358 (del modelo del libro) y 9 V, sano y con una fuga equivalente a 1 kΩ:

```spice
Preamplificador con LM358 a 9 V: el punto medio con fuga
.include modelos.lib
Vcc vcc 0 9
Vin ent 0 dc 0 sin(0 0.15 1k)
R1 vcc m 100k
R2 m 0 100k
Cm m 0 10u
Rfuga m 0 100meg
Rb m inp 100k
Cin ent inp 1u
X1 inp inn vcc 0 sal LM358
Rf sal inn 100k
Rg inn g 10k
Cg g 0 10u
.control
op
print v(m)  $ => 4,50 V
print v(sal)  $ => 4,50 V
tran 2u 50m 40m 2u
meas tran vmax max v(sal)
meas tran vmin min v(sal)
print vmax  $ => 6,15 V
print vmin  $ => 2,85 V
alter Rfuga 1k
op
print v(m)  $ => 88,3 mV
print v(sal)  $ => 91,4 mV
tran 2u 50m 40m 2u
meas tran vmax max v(sal)
meas tran vmin min v(sal)
print vmax  $ => 1,58 V
print vmin  $ => -1,85 mV ±0,01
.endc
.end
```

Sano, todo está en 4,5 V y la salida oscila entre 2,85 y 6,15 V: 1,65 V de pico, once veces la entrada. Con la fuga, el punto medio cae a 88 mV, la salida en reposo también, y de la señal solo sale la mitad positiva, hasta 1,58 V: la otra mitad querría bajar de 0 V y no puede. Se oye distorsionado y flojo, como un fuzz de guitarra barato.

El diagnóstico sale de una regla sencilla: **en una etapa con una sola alimentación, las dos entradas y la salida de cada operacional tienen que estar, en reposo, a la tensión del punto medio** (con la salida desplazada en el offset multiplicado por la ganancia en continua, unos milivoltios aquí, porque `Cg` hace que en continua la ganancia sea 1). Con el multímetro en continua y sin señal, se mide el punto medio y las tres patillas de cada operacional. Si el punto medio está bien y la salida de un operacional está en un raíl, el problema está en ese operacional o en su realimentación (una resistencia abierta o el condensador de la rama de ganancia en corto); si el punto medio está mal, todas las etapas que cuelgan de él fallan a la vez, en los dos canales, y el culpable es el divisor o su condensador.

Un detalle del offset: si en el diseño falta `Cg` (la rama de ganancia directamente a masa virtual por continua), la etapa amplifica también su offset de entrada, 11 veces aquí o 101 veces con una ganancia de 101. Con los 3 mV del modelo, una ganancia de 101 desplaza la salida 0,3 V del punto medio, y la señal empieza a recortar antes por un lado que por otro. No es una avería, pero distingue un recorte asimétrico de diseño de uno por un componente que ha cambiado.

## El ruido que antes no estaba

Un soplido de fondo que ha aparecido con el tiempo, o que tiene un solo canal, rara vez es el ruido térmico de las resistencias (el del capítulo 23 de *Analógica*, que es constante y está en el diseño): es un componente que se degrada. Los sospechosos, por orden:

- **Un transistor o un operacional de la primera etapa** dañado por una descarga o por los años, con un ruido muy superior al de su hoja de datos, a menudo con un chisporroteo irregular (ruido de ráfagas). Se confirma cambiándolo o cambiando los dos canales de lugar si son intercambiables.
- **Resistencias de carbón aglomerado**, en equipos antiguos, que suben de valor y de ruido con la humedad y los años.
- **Un electrolítico de acoplo con fuga** delante de una entrada de alta impedancia: la corriente de fuga es ruidosa.
- **El rizado o el ruido de la alimentación** que entra por un desacoplo seco: aquí suena más a zumbido o a pitido de conmutación que a soplido, y se ve con el osciloscopio en la alimentación de la etapa.

La medida es siempre comparativa: con la entrada en cortocircuito (o conectada a una resistencia igual a la impedancia de la fuente) y el volumen fijo, se mide la tensión de ruido a la salida de los dos canales con el osciloscopio en alterna (o con un multímetro de verdadero valor eficaz con ancho de banda suficiente), etapa a etapa, hasta encontrar dónde empieza la diferencia.

## Auriculares que solo suenan por un lado

Un jack de 3,5 mm estéreo tiene tres contactos: **punta** (canal izquierdo), **anillo** (canal derecho) y **manguito** (el común, la masa de los dos). Los auriculares con micrófono añaden un segundo anillo (TRRS), y aquí hay dos normas incompatibles: en la más extendida hoy (CTIA, la de casi todos los móviles actuales) el segundo anillo es la masa y el manguito el micrófono; en la antigua (OMTP), al revés. Con el multímetro, en unos auriculares sanos de 32 Ω:

| Entre | Esperado |
|---|---|
| Punta y común | unos 32 Ω (el auricular izquierdo) |
| Anillo y común | unos 32 Ω (el derecho) |
| Punta y anillo | unos 64 Ω (los dos en serie) |

Si un lado mide abierto, el hilo de ese canal está roto; casi siempre a pocos centímetros del jack o donde el cable entra en el auricular, que es donde se dobla (capítulo 22). La prueba es medir mientras se dobla el cable por esos puntos, con cuidado. Si los dos lados miden bien y uno no suena en un aparato concreto, el problema es el conector hembra del aparato: sus láminas pierden presión, o el jack no entra hasta el fondo por una funda del móvil, y el contacto del anillo queda tocando el del manguito.

El caso más curioso es cuando **se rompe el común**. Entonces los dos auriculares quedan en serie entre la punta y el anillo, y cada uno recibe la mitad de la **diferencia** entre los canales. Lo que está igual en los dos canales (la voz y el bajo, que en una mezcla suelen ir al centro) desaparece; lo que está a un lado, se oye a medias:

```python
def con_comun_roto(izquierdo, derecho):
    """Tensión en cada auricular cuando el común está abierto: los dos en serie entre L y R."""
    mitad = (izquierdo - derecho) / 2
    return round(mitad, 3), round(-mitad, 3)

voz, guitarra = 0.2, 0.1                 # voz en el centro; guitarra solo a la izquierda
izquierdo, derecho = voz + guitarra, voz
print(round(izquierdo, 2), derecho)  # => 0.3 0.2
print(con_comun_roto(izquierdo, derecho))  # => (0.05, -0.05)
print(con_comun_roto(voz, voz)[0])  # => 0.0
```

La voz desaparece, la guitarra se oye a la mitad, en los dos lados y en contrafase (lo que suena «hueco», como dentro de la cabeza). Es el síntoma de un común roto, y también el de unos auriculares de una norma TRRS en un aparato de la otra, que deja el común sin conectar a la masa del aparato.

## En la mesa

Vas a reproducir dos averías del capítulo en el amplificador de auriculares del capítulo 14 de *Analógica*, con su pila de 9 V, la carga de prueba de 33 Ω y el generador de funciones a la entrada (50 mV de pico, para no recortar).

1. **El condensador seco.** Mide la amplitud de salida a 1 kHz y a 50 Hz con el condensador de salida de 470 µF. Cámbialo por uno de 47 µF (el mismo «condensador seco» de la simulación) y repite; después, por uno de 22 µF. Calcula la relación entre las dos amplitudes en cada caso.
2. **La ESR.** Vuelve a poner el de 470 µF y añade una resistencia de 4,7 Ω en serie con él (el valor E12 más cercano a los 5 Ω simulados). Mide la amplitud a 1 kHz: tiene que bajar poco.
3. **Los auriculares.** Con el multímetro, mide la resistencia de tus auriculares entre punta, anillo y común, y comprueba la tabla de la sección anterior. Si tienes unos viejos con un lado que va y viene, mide mientras doblas el cable junto al jack.

Lo esperado sale de la simulación del capítulo, pasada a relación de amplitudes:

```python
for caida in (-0.07, -3.62, -8.37):
    print(round(10 ** (caida / 20), 2))
```

```text
0.99
0.66
0.38
```

| Medida | Esperado |
|---|---|
| Ganancia a 1 kHz, sano | 15,25 dB: 50 mV de pico dan unos 0,29 V |
| Amplitud a 50 Hz / amplitud a 1 kHz, 470 µF | 0,99 |
| Lo mismo con 47 µF | 0,66 |
| Lo mismo con 22 µF | 0,38 |
| Ganancia a 1 kHz con 5 Ω de ESR | 0,7 dB menos que sano |
| Auriculares de 32 Ω: punta–común, anillo–común, punta–anillo | unos 32, 32 y 64 Ω |

La carga de prueba es de 33 Ω y no de 32, y los condensadores tienen un ±20 % de tolerancia: espera diferencias de unas centésimas en las relaciones. Lo que tiene que verse claro es el orden de magnitud: con 22 µF, a 50 Hz sale algo más de un tercio de lo que sale a 1 kHz.

## Avería

Un altavoz portátil alimentado por USB, con un preamplificador estéreo igual al de la sección del operacional (dos LM358 a 9 V, cada canal con su propio divisor), no suena por el canal derecho; el izquierdo va bien. Sin señal, con el multímetro en continua respecto a masa:

| Punto | Izquierdo | Derecho |
|---|---|---|
| Punto medio del divisor | 4,50 V | 4,48 V |
| Entrada no inversora | 4,50 V | 4,45 V |
| Entrada inversora | 4,50 V | 0,69 V |
| Salida | 4,50 V | 7,50 V |

Con el osciloscopio, la salida del derecho es una línea recta en 7,5 V, haya señal o no.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El canal izquierdo da la referencia: todo a 4,5 V, como dice la regla de la etapa con una sola alimentación. En el derecho, el punto medio y la entrada no inversora están casi bien, así que el divisor y su condensador funcionan. La salida está pegada a 7,5 V, el máximo que da el LM358 con 9 V (su salida se queda a 1,5 V del positivo, capítulo 17 de *Analógica*), y la entrada inversora no sigue a la no inversora: el operacional está en saturación, sin realimentación eficaz.

La entrada inversora a 0,69 V da la pista. Con la salida a 7,5 V, el divisor de la realimentación, Rf de 100 kΩ y Rg de 10 kΩ, pondría la entrada inversora a 7,5 · 10/110 = 0,68 V si el extremo de abajo de Rg estuviera **a masa en continua**. Y eso es lo que pasa si `Cg`, el electrolítico que separa Rg de masa, está en cortocircuito (perforado): la etapa tiene entonces ganancia 11 también en continua, y 11 veces los 4,5 V del punto medio son 49,5 V, que el operacional no puede dar.

```spice
Averia del altavoz: Cg en cortocircuito
.include modelos.lib
Vcc vcc 0 9
Vin ent 0 dc 0 sin(0 0.15 1k)
R1 vcc m 100k
R2 m 0 100k
Cm m 0 10u
Rb m inp 100k
Cin ent inp 1u
X1 inp inn vcc 0 sal LM358
Rf sal inn 100k
Rg inn g 10k
Rcorto g 0 0.1
.control
op
print v(m)  $ => 4,48 V
print v(inp)  $ => 4,45 V
print v(inn)  $ => 0,686 V
print v(sal)  $ => 7,50 V
tran 2u 50m 40m 2u
meas tran vmin min v(sal)
print vmin  $ => 7,50 V
.endc
.end
```

La simulación reproduce las cuatro medidas, incluida la pequeña bajada del punto medio: con 3,8 V entre las entradas, la resistencia de entrada del modelo (10 MΩ) toma unos 0,4 µA que caen en Rb. La confirmación en la placa: sin alimentación, medir la resistencia entre la patilla de Rg que va a `Cg` y masa: unos pocos ohmios en lugar de un circuito abierto (tras la carga inicial del condensador). Se cambia `Cg` por uno igual, con la polaridad correcta (positivo hacia Rg, que en reposo está a 4,5 V), y la salida vuelve a 4,5 V. Un electrolítico pequeño que se perfora así suele haber sufrido una tensión inversa o un pico: merece la pena mirar si el del otro canal está montado al revés de este.
</details>

## Resumen

- En un aparato estéreo, el canal sano es la referencia de todas las medidas del malo. Si fallan los dos igual, la causa es común: alimentación, punto medio, potenciómetro doble o masa.
- El rascado fuerte de un potenciómetro suele delatar continua en su pista, casi siempre por un condensador de acoplo con fuga: con 30 µA de fuga en un potenciómetro de 10 kΩ, cada pérdida de contacto da un golpe de 1,65 V tras una ganancia de 11. Se mide la continua en el cursor antes de limpiar o cambiar.
- Un condensador de acoplo que pierde capacidad sube el corte de graves: en el amplificador de auriculares, de 6,9 Hz con 470 µF a 57 Hz con 47 µF (−3,6 dB a 50 Hz) y 120 Hz con 22 µF (−8,4 dB). La ESR importa mucho menos en un acoplo: 5 Ω quitan 0,7 dB.
- El zumbido de 50 Hz al unir dos aparatos es un lazo de masa: la corriente de la espira cae en la malla del cable. Se arregla acortando la espira, con un aislador o con entradas balanceadas; nunca quitando la tierra de protección. Un zumbido de 100 Hz con armónicos es rizado de la fuente.
- En una etapa de alimentación única, las entradas y la salida de cada operacional están en reposo a la tensión del punto medio. Una salida pegada a un raíl con el punto medio bien señala la realimentación; un punto medio caído, su divisor o su condensador.
- Un jack estéreo sano mide unos 32, 32 y 64 Ω (punta–común, anillo–común, punta–anillo) con auriculares de 32 Ω. Con el común roto, o con dos normas TRRS mezcladas, cada auricular recibe la mitad de la diferencia entre los canales: la voz del centro desaparece.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un amplificador suena sin graves por un canal. Mides la amplitud de salida de los dos canales con el generador: a 1 kHz, 1,00 V en los dos; a 100 Hz, 0,99 V en el izquierdo y 0,72 V en el derecho. Si el condensador de acoplo del derecho trabaja sobre una resistencia de 10 kΩ, ¿cuánta capacidad le queda?</summary>

A 100 Hz, el derecho da 0,72 del valor de la banda. Con un paso alto de primer orden, la relación es `1/√(1 + (fc/f)²)`, así que se despeja la frecuencia de corte y de ella la capacidad:

```python
import math

relacion = 0.72
fc = 100 * math.sqrt(1 / relacion**2 - 1)
c = 1 / (2 * math.pi * 10e3 * fc)
print(round(fc, 1), round(c * 1e6, 3))  # => 96.4 0.165
```

El corte está en 96 Hz y al condensador le quedan unos 0,17 µF. Si el original era de 1 µF (que con 10 kΩ pone el corte en 16 Hz, un valor de diseño típico), ha perdido más del 80 % de su capacidad. Un electrolítico pequeño tan degradado probablemente tiene también la ESR disparada, pero en un acoplo con 10 kΩ detrás eso no se nota: el síntoma lo da la capacidad. El canal izquierdo, a 100 Hz casi plano, confirma que el diseño es el mismo y que la diferencia es el componente.
</details>

<details class="ej" markdown="1">
<summary>2. Tu ordenador portátil zumba por los altavoces del escritorio solo cuando está conectado su cargador. Sin el cargador, silencio. ¿Qué pasa, qué no harías y qué harías?</summary>

Es un lazo de masa (o una corriente de fuga que lo usa). Con el cargador conectado, la masa del portátil queda unida a la red a través del cargador: por la tierra de protección si el cargador la tiene, o por los condensadores de filtro (los «Y») que unen el primario y el secundario de una fuente conmutada, que dejan pasar una pequeña corriente de 50 Hz aunque no haya tierra. Los altavoces, enchufados a la red por su lado, cierran el lazo por la malla del cable de audio, y esa corriente cae en la malla: zumbido. Sin el cargador, el portátil flota y no hay lazo.

Lo que no harías: quitar la tierra del cargador o de los altavoces con un adaptador sin toma de tierra. Esa tierra protege de un fallo de aislamiento (capítulo 25), y en muchos casos ni siquiera arreglaría el zumbido, porque la corriente de los condensadores Y sigue ahí.

Lo que harías, por orden: enchufar el cargador y los altavoces en la misma regleta (acorta la espira y quita la diferencia entre tierras); usar un aislador de masa de audio en el cable (transformadores, que pasan la señal sin unir las masas); o sacar el audio por una conexión digital (USB o Bluetooth a los altavoces, u óptica si la tienen), que no lleva la masa analógica de un aparato al otro.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para quitar el rascado del potenciómetro de volumen de un pedal de guitarra a 9 V, cambiarlo por uno nuevo del mismo valor «y listo». Midiendo, encuentras 1,2 V de continua en el cursor con el mando a la mitad. ¿Qué le responderías?</summary>

Que cambiar el potenciómetro no ataca la causa. Un potenciómetro de volumen no debería tener continua: está entre dos condensadores de acoplo precisamente para que solo vea la señal. 1,2 V en el cursor, a media vuelta, son unos 2,4 V en la pista: con 9 V y etapas polarizadas a 4,5 V, el condensador de acoplo que alimenta el potenciómetro está dejando pasar corriente. Con un potenciómetro de, digamos, 10 kΩ:

```python
v_pista = 1.2 / 0.5
fuga = v_pista / 10e3
print(round(fuga * 1e6))  # => 240
```

240 µA es una fuga enorme para un electrolítico de acoplo (la hoja de uno nuevo de 10 µF y 16 V permite 3 µA): está prácticamente perforado. Con esa continua, cada pérdida de contacto del cursor es un escalón de más de un voltio, que suena como un trueno, y además erosiona la pista: un potenciómetro nuevo rascaría en poco tiempo. Hay que cambiar el condensador (y comprobar su polaridad y la del otro lado del potenciómetro), medir que la continua en el cursor queda en unos milivoltios y solo entonces decidir si el potenciómetro viejo, ya sin continua y con limpiador, sirve todavía.
</details>
