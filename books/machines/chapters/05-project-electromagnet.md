# Proyecto de mesa: la fuerza de un electroimán

Vas a construir un electroimán con dos núcleos de ferrita en U y una bobina de 1000 espiras que bobinarás tú, a alimentarlo a 12 V y a medir con una báscula de cocina cómo cae su fuerza al abrir el entrehierro, de medio milímetro a tres. La gracia está en que todos los números se pueden calcular antes de encender: la resistencia de la bobina sale de su geometría, la corriente de la ley de Ohm, la inductancia del circuito magnético y la fuerza de la coenergía. Si la medida se aparta del cálculo, algo del modelo o del montaje no es lo que crees, y averiguarlo es la mitad del proyecto.

Repasa la ley de Ampère, la reluctancia, el entrehierro y la saturación (capítulo 2), y la fuerza por trabajos virtuales, la corrección del borde y la medida de L(g) (capítulo 3). Si hiciste la práctica del capítulo 3, ten a mano tu predicción de la fuerza a partir de la inductancia medida: hoy la pones a prueba.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: cada cálculo cabe en unas pocas líneas de Python o en una calculadora, y el objetivo es que los hagas tú antes de medir. Las pistas están plegadas; ábrelas solo cuando te atasques. Seguridad: todo funciona con una fuente de laboratorio a 12 V con la corriente limitada a 0,5 A; nada se conecta a la red. La bobina disipa unos 2,5 W y se calienta: no la dejes encendida más de lo necesario y tócala solo con el dorso de la mano. La ferrita es una cerámica frágil: no dejes que la armadura choque contra el electroimán (los trozos que saltan cortan) y usa gafas al hacer la etapa 5. Al cortar la corriente de una bobina aparece un pico de tensión: el diodo de libre circulación no es opcional.

## Qué vas a construir

![Dibujo del banco de medida, de frente. Arriba, una pinza o soporte rígido y no magnético sujeta la U fija, una U 25/20/13 de ferrita N27 con las patas hacia abajo y una bobina de 1000 espiras en la pata izquierda, dibujada en corte. Debajo, separada un entrehierro g en cada pata, la armadura: la otra U, boca arriba, pegada con cinta a un taco de madera con lastre, que descansa sobre una báscula de cocina. Una línea discontinua con flechas marca el camino del flujo por las dos U, y una flecha gruesa hacia arriba sobre la armadura es la fuerza F. Una nota explica que la báscula marca F/g menos, porque la fuerza tira de la armadura hacia arriba.](figures/05-electromagnet.svg "El banco: el electroimán no toca la armadura; la báscula mide cuánto peso le «quita» la atracción")

El electroimán es la U de arriba, sujeta en el aire a una distancia fija de la armadura, que es la otra U pegada a un taco pesado sobre la báscula. Con la báscula tarada y la bobina apagada, al encenderla la armadura es atraída hacia arriba y la báscula marca un número **negativo**: los gramos-fuerza de la atracción (la mayoría de las básculas de cocina muestran negativos después de tarar; compruébalo con la tuya antes de empezar, levantando un poco una taza tarada). Nada toca nada: la fuerza que mides es la del entrehierro que has fijado, como en el modelo.

## Lo que necesitas

- **Núcleos**: dos núcleos de ferrita **U 25/20/13** de material N27 de TDK, referencia **B67352A0001X127** (se venden sueltos, no en juegos). Según su hoja: le = 86 mm, Ae = Amin = 105 mm², AL = 2500 nH (+30/−20 %) con dos U juntas sin entrehierro, unos 46 g el juego; cada U mide 24,8 × 20 × 13 mm, con patas de 8,3 mm de ancho y un hueco de 8,2 mm entre ellas y 11 mm de profundidad.
- **Bobina**: unos 100 m de hilo de cobre esmaltado de **0,15 mm** (de diámetro de cobre) y un carrete que entre en una pata con holgura: un tubo de cartulina o una pieza impresa en 3D de 9,3 × 13,7 mm por dentro, 0,5 mm de pared, con dos pestañas que dejen 9 mm de longitud de bobinado (tiene que caber entera en los 11 mm de la pata, por debajo de las puntas). Cinta de Kapton o de papel para sujetar las capas.
- **Electrónica**: un diodo **1N4007**, un interruptor de palanca, cables con pinzas de cocodrilo.
- **Separadores no magnéticos** para fijar el entrehierro: láminas de plástico (poliéster de encuadernar, PVC de carpetas) o galgas de latón; mide cada una con el calibre o, mejor, con un micrómetro, y apila las que hagan falta para 0,5, 0,75, 1, 1,5, 2 y 3 mm. **Nada de acero**: comprueba cada separador con un imán (capítulo 3, avería).
- **Banco**: un soporte rígido que no sea de hierro (un sargento de madera, o un listón atornillado a dos tacos) para sujetar la U con la bobina; un taco de madera de unos 4 cm de alto (aleja la ferrita de la báscula) con algo de lastre encima (unos 2 kg: debe pesar más que la fuerza máxima, unos 0,7 kgf); cinta de doble cara.
- **Instrumentos**: fuente de laboratorio de 0–30 V con limitación de corriente; dos multímetros (uno como amperímetro en serie, otro como óhmetro y voltímetro); una báscula de cocina de 1 g de resolución (mejor de 0,1 g para los entrehierros grandes); un calibre; un termómetro de contacto o por infrarrojos si lo tienes. Para la etapa opcional, un dinamómetro de 10 N.

## Las medidas esperadas

Todos los valores salen de los cálculos de esta sección; ninguno está medido. Primero, la bobina. Su resistencia depende de la longitud media de una espira, que sale de la geometría del carrete y de lo que abulta el bobinado: con 9 mm de longitud de bobinado y un hilo de 0,15 mm que con su esmalte mide unos 0,17 mm, caben unas 52 espiras por capa y hacen falta 20 capas (la última, a medias), unos 3,4 mm de grosor. La resistividad del cobre recocido a 20 °C es la de la norma IEC 60028, 1/58 Ω·mm²/m:

```python
import math

RHO_20 = 1 / 58 * 1e-6                       # Ω·m: cobre recocido a 20 °C (IEC 60028)
ALFA_CU = 0.00393                            # 1/K: coeficiente de temperatura del cobre
N, D_HILO = 1000, 0.15e-3

espiras_capa = int(9.0 / 0.17)
grosor = math.ceil(N / espiras_capa) * 0.17 * 1e-3
print(espiras_capa, round(grosor * 1e3, 2))  # => 52 3.4
espira_media = 2 * ((9.3e-3 + 3.4e-3) + (13.7e-3 + 3.4e-3))   # con 3,4 mm de bobinado
r_bobina = N * espira_media * RHO_20 / (math.pi * D_HILO ** 2 / 4)
i_12 = 12 / r_bobina
print(round(espira_media * 1e3, 1), round(r_bobina, 1), round(i_12 * 1000), round(12 * i_12, 2))  # => 59.6 58.1 206 2.48
print(round(N * espira_media), "m de hilo")  # => 60 m de hilo
```

A mano, las capas no quedan perfectas y el bobinado abulta algo más, pero la espira media cambia poco: un milímetro más de grosor la alarga un 7 %. La bobina tiene unos **58 Ω**, pide **206 mA** a 12 V y disipa **2,5 W**. El margen: la espira media puede variar un ±8 % según lo apretado que bobines, y el diámetro del hilo tiene su tolerancia (unas milésimas de milímetro, que son un ±4 % de sección): da por buena una resistencia entre 52 y 64 Ω. Y **mide la tuya**: los cálculos de fuerza se rehacen con tu corriente real, que es la que manda.

```python
for r in (52.0, 64.0):
    print(r, round(12 / r * 1000), "mA;", f"fuerza {(12 / r / i_12) ** 2:.0%} de la nominal")
```

```text
52.0 231 mA; fuerza 125% de la nominal
64.0 188 mA; fuerza 83% de la nominal
```

La fuerza va con el cuadrado de la corriente, así que el ±10 % de la resistencia es un −17/+25 % de fuerza. Después, la inductancia y la fuerza, con el modelo del capítulo 3 corregido por el borde (dos entrehierros en serie, la cara del polo agrandada g por cada lado) y la corriente de 206 mA:

```python
MU0 = 4e-7 * math.pi
AE, AL, A_ANCHO = 105e-6, 2500e-9, 8.3e-3
B_FONDO = AE / A_ANCHO

def inductancia(g):
    area = (A_ANCHO + g) * (B_FONDO + g)
    return N ** 2 / (1 / AL + 2 * g / (MU0 * area))

def fuerza(g, i=i_12, h=1e-8):
    return 0.5 * i ** 2 * (inductancia(g - h) - inductancia(g + h)) / (2 * h)

print(round(inductancia(0.0), 2), "H con el juego cerrado")  # => 2.5 H con el juego cerrado
for g_mm in (0.5, 0.75, 1.0, 1.5, 2.0, 3.0):
    f_g = fuerza(g_mm * 1e-3) / 9.81 * 1000            # gramos-fuerza
    print(f"{g_mm} mm: L = {inductancia(g_mm * 1e-3) * 1e3:.1f} mH,"
          f" F = {f_g:.0f} g (de {0.7 * f_g:.0f} a {1.25 * f_g:.0f})")
```

```text
0.5 mm: L = 137.4 mH, F = 510 g (de 357 a 638)
0.75 mm: L = 97.6 mH, F = 234 g (de 164 a 292)
1.0 mm: L = 77.3 mH, F = 133 g (de 93 a 167)
1.5 mm: L = 56.8 mH, F = 59 g (de 42 a 74)
2.0 mm: L = 46.5 mH, F = 33 g (de 23 a 41)
3.0 mm: L = 36.5 mH, F = 14 g (de 10 a 18)
```

El margen de −30/+25 % suma el de la corriente y el del modelo (la corrección del borde es aproximada, la dispersión no está y el AL tiene su tolerancia, aunque pesa poco con estos entrehierros, como viste en el capítulo 2). Con 0,5 mm, el núcleo trabaja a unos 0,25 T, todavía por debajo del codo de la N27; no bajes de 0,5 mm en el barrido principal: con menos, la saturación empieza a mandar.

Por último, el tiempo que tarda la corriente en establecerse y en extinguirse con el diodo, que importa para saber cuándo leer la báscula y por qué el diodo protege el interruptor. La simulación usa el núcleo saturable del capítulo 2 (curva de la N27 a 25 °C, la junta de 72.000 A/Wb) con 1 mm en cada pata, sin la corrección del borde:

```spice
Electroiman: encendido y apagado con diodo de libre circulacion, g = 1 mm
.model bob lcouple(num_turns=1000)
.model n27 core(mode=1 area=105e-6 length=0.086
+ H_array=[-1200 -449 -239 -152 -93 -60 -30 0 30 60 93 152 239 449 1200]
+ B_array=[-0.49 -0.48 -0.45 -0.40 -0.35 -0.25 -0.075 0 0.075 0.25 0.35 0.40 0.45 0.48 0.49])
.model D1N4007 D(IS=7n N=1.9 RS=40m CJO=15p M=0.33 VJ=0.5 TT=4u BV=1000 IBV=5u)
.model INTERR SW(Ron=10m Roff=100meg Vt=2.5 Vh=0.1)
Vf mas 0 12
* El interruptor se cierra en t = 1 ms y se abre 20 ms después
Vc ctl 0 PULSE(0 5 1m 1u 1u 20m 100m)
S1 mas y ctl 0 INTERR
Vi y y2 0
Rcu y2 z 58.15
a1 (z 0) (m1 0) bob
* Dos entrehierros de 1 mm (2g/(µ0·A)) y la junta
Rg m1 m2 15.158meg
Rj m2 m3 72k
a2 m3 0 n27
D1 0 y D1N4007
.control
tran 2u 40m uic
meas tran ifin find i(Vi) at=20.9m
meas tran t90 when i(Vi)=0.1857 rise=1
meas tran t10 when i(Vi)=0.02064 td=21m fall=1
meas tran vmin min v(y) from=21m to=40m
let subida = t90 - 1m
let bajada = t10 - 21m
print ifin  $ => 206,3 mA
print subida  $ => 2,57 ms
print bajada  $ => 2,07 ms
print vmin  $ => -0,852 V
.endc
.end
```

La corriente llega al 90 % de sus 206 mA en **2,6 ms** y, al abrir el interruptor, la bobina se descarga por el diodo y baja al 10 % en **2,1 ms**, con la tensión de la bobina clavada en −0,85 V (la caída del diodo). Sin diodo, esa corriente no tendría por dónde seguir y la tensión subiría hasta que algo se perforase: el arco en los contactos del interruptor o, si la bobina la gobierna un transistor, el transistor (capítulo 15 de *Circuitos*). Con la corrección del borde, L es un 20 % mayor y los dos tiempos también; en cualquier caso, unos milisegundos: la báscula, que tarda cerca de un segundo en estabilizarse, no lo nota.

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Resistencia de la bobina a 20 °C | 58 Ω | 52–64 Ω |
| Corriente a 12 V | 206 mA | 188–231 mA |
| Potencia en la bobina | 2,5 W | 2,2–2,8 W |
| Inductancia, juego cerrado (si tienes medidor LCR) | 2,5 H | 2,0–3,25 H (tolerancia del AL) |
| Inductancia con 1 mm en cada pata | 77 mH | ±25 % |
| Fuerza con 0,5 mm | 510 g | 357–638 g |
| Fuerza con 0,75 mm | 234 g | 164–292 g |
| Fuerza con 1 mm | 133 g | 93–167 g |
| Fuerza con 1,5 mm | 59 g | 42–74 g |
| Fuerza con 2 mm | 33 g | 23–41 g |
| Fuerza con 3 mm | 14 g | 10–18 g |
| Corriente al 90 %, con 1 mm | 2,6 ms (sin borde) | unos 3 ms con borde |

![Gráfica de la fuerza esperada, en gramos-fuerza y en escala logarítmica de 5 a 1000 g, frente al entrehierro en cada pata, de 0,5 a 3 mm. Una curva azul baja desde 510 g con 0,5 mm hasta 14 g con 3 mm, con puntos amarillos en 0,5, 0,75, 1, 1,5, 2 y 3 mm, y una banda sombreada a su alrededor que va del 70 % al 125 % del valor esperado.](figures/05-expected-force.svg "La fuerza esperada y su margen: los puntos son los entrehierros del barrido")

## Etapa 1: la bobina

Bobina las 1000 espiras sobre el carrete, en capas ordenadas, contándolas (un taladro a pocas revoluciones con el carrete en un tornillo y un cuentavueltas, o a mano con paciencia: 52 por capa, 19 capas y un poco). Deja dos colas de unos 15 cm, rasca el esmalte de los extremos con una cuchilla o quémalo con el soldador y estáñalos. Sujeta la última capa con cinta.

Mide la resistencia con el multímetro a temperatura ambiente, apunta la temperatura y compárala con la tabla. Mete el carrete en una pata de una U y comprueba que entra entero por debajo de las puntas: si sobresale, la armadura no podrá acercarse menos que lo que sobresalga.

<details class="ej" markdown="1">
<summary>Pista: la resistencia sale un 30 % más alta (o más baja)</summary>

Antes de sospechar del modelo, sospecha del número de espiras y del hilo. Un 30 % de diferencia no lo explican las tolerancias. Mide el diámetro del hilo sin esmalte (rasca un trozo y usa el micrómetro, o pesa un metro de hilo: el cobre tiene 8,9 g/cm³, así que un metro de 0,15 mm pesa unos 157 mg): un hilo de 0,13 mm tiene un 33 % más de resistencia por metro que uno de 0,15. Si el hilo es el correcto, cuenta las capas que has hecho. Y mide a la temperatura que apuntas: una bobina recién bobinada a mano está a la temperatura de la habitación, pero una que acabas de probar puede estar 20 °C por encima (un 8 % más de resistencia).
</details>

## Etapa 2: el banco

Pega la U sin bobina (la armadura) con cinta de doble cara al taco de madera, boca arriba, y pon el lastre sobre el taco (no sobre la ferrita). Coloca el conjunto en el centro de la báscula. Sujeta la U con la bobina en el soporte, boca abajo, encima de la armadura y alineada con ella: las caras de las patas, unas sobre otras.

Para fijar un entrehierro: pon la pila de separadores sobre las dos patas de la armadura, baja el electroimán hasta que apoye en ellos sin apretar, aprieta el soporte y **retira los separadores** deslizándolos de lado con cuidado. Comprueba con el separador que el hueco se ha quedado igual en las dos patas (debe entrar sin holgura y sin forzar).

Conecta el circuito de la figura: fuente a 12 V con la corriente limitada a 0,5 A, interruptor, amperímetro y la bobina con el diodo en paralelo, con el cátodo (la raya) hacia el positivo, para que no conduzca mientras la bobina está alimentada.

![Esquema eléctrico de la conexión. Una fuente de 12 V, con la corriente limitada a 0,5 A como mucho, alimenta a través de un interruptor y de un amperímetro A la bobina, dibujada como una inductancia L en serie con su resistencia de 58 Ω. En paralelo con la bobina, un diodo 1N4007 con el cátodo hacia el positivo, que no conduce mientras la bobina está alimentada y le da camino a su corriente al abrir el interruptor.](figures/05-wiring.svg "La conexión: el diodo, con el cátodo hacia el positivo, da camino a la corriente de la bobina al abrir el interruptor")

<details class="ej" markdown="1">
<summary>Pista: al encender, la báscula marca algo aunque el entrehierro sea de 3 mm y la fuerza esperada de 14 g… y marca lo mismo con la bobina dada la vuelta</summary>

Comprueba que lo que ves es la fuerza magnética y no otra cosa: con el electroimán encendido y la armadura retirada (el taco solo), la báscula debe marcar cero. Si no lo hace, el campo de dispersión de la bobina está actuando sobre algo metálico de la báscula (su plato o su célula de carga), o los cables de la bobina tiran del montaje al moverse el interruptor. Sube el taco (más madera entre la ferrita y la báscula) y sujeta los cables al soporte, no a la báscula. Otra causa: el soporte cede un poco al encender y el entrehierro cambia; mira el hueco con una linterna detrás mientras enciendes.
</details>

## Etapa 3: la fuerza frente al entrehierro

Empieza por el entrehierro más grande (3 mm) y ve bajando: así la fuerza, que crece al bajar, nunca te pilla por sorpresa. Para cada entrehierro:

1. Con la bobina apagada, tara la báscula.
2. Enciende, espera a que la lectura se estabilice (un par de segundos) y anota la fuerza (el número negativo, con el signo cambiado) y la corriente.
3. Apaga. Comprueba que la báscula vuelve a cero; si no, algo se ha movido.

Repite cada medida tres veces y quédate con la media. No dejes la bobina encendida más de unos segundos por medida: la etapa de la avería explica por qué.

<details class="ej" markdown="1">
<summary>Pista: los entrehierros grandes salen muy por encima del cálculo y los pequeños, bien</summary>

En los entrehierros grandes la fuerza es pequeña (14 g con 3 mm), y cualquier fuerza parásita de unos pocos gramos pesa mucho en proporción: los cables que tiran, la atracción de la bobina sobre algo de hierro cercano (un tornillo del soporte, una mesa con estructura metálica) o un error en el grosor del entrehierro. Un error de 0,2 mm en un entrehierro de 3 mm es un 7 % de g y, como la fuerza va con 1/g², un 14 % de fuerza. Mide los separadores con el micrómetro, no con el valor de la etiqueta, y repite la medida de 3 mm al final para ver si es repetible.
</details>

## Etapa 4: comparar con el modelo

Pon tus medidas en la tabla junto a las esperadas, recalculadas con tu corriente real (la fuerza esperada se multiplica por (I_medida/206 mA)²). Después, dos comprobaciones que no dependen de los valores absolutos:

- **La ley de 1/g²**. En un electroimán dominado por el entrehierro, F·g² debería ser casi constante. Con el modelo:

```python
for g_mm in (0.5, 1.0, 2.0, 3.0):
    print(g_mm, round(fuerza(g_mm * 1e-3) / 9.81 * 1000 * g_mm ** 2))
pend = math.log(fuerza(2e-3) / fuerza(1e-3)) / math.log(2)
print(round(pend, 2))  # => -2.01
```

```text
0.5 128
1.0 133
2.0 133
3.0 127
```

F·g² se mantiene en 127–133 g·mm², y la pendiente en un gráfico logarítmico es de −2,01. Calcula la tuya entre 1 y 2 mm: si sale cerca de −2, el electroimán se comporta como el modelo, aunque los valores absolutos estén desplazados (por la corriente o por la dispersión). Si sale mucho menos empinada (−1,5, por ejemplo), alguna fuerza parásita constante se está sumando, y pesa más en los entrehierros grandes.

- **La predicción del capítulo 3**. Si mediste L(g) con el generador, compara la fuerza que predijiste con ½·I²·ΔL/Δg con la que mides ahora. Es la comprobación más directa de la idea central del capítulo 3: la fuerza mecánica sale de cómo cambia una magnitud puramente eléctrica, la inductancia.

<details class="ej" markdown="1">
<summary>Pista: todas las fuerzas salen un 20 % por debajo, con la pendiente bien</summary>

Si la pendiente está bien y todo está desplazado lo mismo, la causa es algo que multiplica: la corriente (¿has recalculado con la tuya?), o el área efectiva del polo. Mira las caras de las patas: si las dos U no están bien alineadas (una desplazada un milímetro hacia un lado respecto a la otra), el área enfrentada es menor y la fuerza también. Con 1 mm de desalineación en el ancho de 8,3 mm, el área baja un 12 %. Otra causa es que la fuerza se mide sobre la armadura, y una parte del flujo de dispersión de la bobina se cierra sin pasar por ella; esa parte no tira. Un 10–20 % por debajo del modelo con la pendiente bien es un resultado razonable para un núcleo con una sola bobina en una pata.
</details>

## Etapa 5 (opcional): la fuerza de despegue

Con el entrehierro cerrado (la armadura pegada al electroimán, sin separadores), la fuerza ya no la decide el aire sino la saturación (capítulo 3): del orden de B_sat²·A/µ0. Mídela con el dinamómetro: con el electroimán sujeto boca abajo, cuelga la armadura de él (se queda pegada al encender), engancha el dinamómetro a la armadura con un hilo y tira hacia abajo muy despacio hasta que se despegue. La fuerza magnética es la lectura más el peso de la armadura. Con gafas, y con algo blando debajo.

```python
B_SAT, M_ARMADURA = 0.49, 0.023              # T a 25 °C (curva de la N27); kg, media U
f_sat = B_SAT ** 2 * AE / MU0
print(round(f_sat, 1), "N;", round(f_sat - M_ARMADURA * 9.81, 1), "N en el dinamómetro")  # => 20.1 N; 19.8 N en el dinamómetro
```

El límite teórico son unos 20 N. Lo que midas será menos, probablemente bastante menos: las caras de la ferrita no son espejos, y unas micras de aire en la junta, con una corriente que ya no sobra (206 mA son 206 amperios-vuelta, y con el núcleo saturado la reluctancia del hierro se dispara), bastan para quedarse lejos de la saturación completa. Si mides la fuerza de despegue con 3, 6, 9 y 12 V, verás que deja de crecer con el cuadrado de la tensión: es la saturación.

## Avería

Un compañero hace el barrido con la bobina encendida todo el rato, para ir más deprisa, y nota que las medidas «se van». Su bobina medía 58 Ω en frío. Repite la medida de 1 mm al principio y al cabo de diez minutos:

- al principio: 206 mA y 131 g;
- a los diez minutos: 183 mA y 104 g, y la bobina está caliente al tacto.

<details class="ej" markdown="1">
<summary>¿Qué está pasando, y cómo lo demuestran sus números?</summary>

La bobina se calienta con sus 2,5 W, la resistencia del cobre crece con la temperatura, la corriente baja (la fuente da tensión constante) y la fuerza, que va con el cuadrado de la corriente, baja todavía más:

```python
r_caliente = 12 / 0.183
subida = (r_caliente / r_bobina - 1) / ALFA_CU
print(round(r_caliente, 1), "ohm;", round(subida), "°C por encima")  # => 65.6 ohm; 32 °C por encima
print(round(131 * (0.183 / 0.206) ** 2))  # => 103
```

La resistencia ha pasado de 58 a 65,6 Ω, que con el coeficiente de temperatura del cobre (0,393 % por grado) son unos 32 °C de calentamiento. La fuerza esperada con la nueva corriente es de 103 g, justo lo que mide (104 g): el electroimán está bien, solo ha cambiado su corriente. Un 11 % menos de corriente es un 21 % menos de fuerza.

Hay dos curas. La sencilla: medir con la bobina fría, encendiéndola solo unos segundos por medida, como dice la etapa 3. La de ingeniero: alimentar la bobina con la fuente en **modo de corriente constante** (limitación a 206 mA y tensión de sobra, por ejemplo 18 V): la fuente sube la tensión según se calienta el cobre y la fmm, N·I, no cambia. Es lo que hacen los drivers de solenoides y de motores paso a paso: regular la corriente, no la tensión, porque la corriente es lo que hace la fuerza (el capítulo 25 de *Electrónica de potencia* lo hacía troceando con PWM). Y una lección de diagnóstico: cuando una medida deriva con el tiempo, mira qué se calienta.
</details>

## Para ir más allá

- **Fuerza frente a corriente.** Fija 1 mm y alimenta la bobina en modo de corriente constante con 50, 100, 150, 200 y 250 mA. La fuerza debe crecer con I² (una recta de pendiente 2 en logarítmico) mientras el núcleo no se sature; con 1 mm, el codo de la N27 queda hacia 650 mA.
- **El tiempo de cierre.** Con el electroimán y la armadura en un montaje vertical, mide con el osciloscopio la corriente (una resistencia de 1 Ω en serie) al cerrar el interruptor. Cuando la armadura se mueve, la inductancia cambia y aparece una muesca en la subida de la corriente (la fuerza contraelectromotriz del movimiento, e = i·dL/dt): marca el instante en que la armadura llega.
- **Peak and hold con el ATmega.** Gobierna la bobina con un MOSFET de lado bajo (capítulo 7 de *Electrónica de potencia*) y una PWM del ATmega a 24 V: un pico de corriente alta durante 50 ms para atraer la armadura desde 3 mm y una PWM con un ciclo de trabajo bajo para mantenerla pegada. Calcula antes, con el capítulo 3, qué corriente de mantenimiento basta con la armadura pegada.
- **Otro núcleo.** Repite con un núcleo de chapa (el de un transformador viejo de baja tensión, desmontado, o un relé grande) y compara la fuerza de despegue: el acero se satura al triple de B, y la fuerza máxima por superficie es casi diez veces mayor.

## Solución

<details class="ej" markdown="1">
<summary>Cálculos, simulación y por qué sale cada valor</summary>

**Resistencia de la bobina.** Es la longitud del hilo por la resistencia por metro. La longitud son 1000 espiras de 59,6 mm de media: el carrete por dentro (9,3 × 13,7 mm, la pata de 8,3 × 12,7 mm más la pared) más el grosor del bobinado en cada lado (3,4 mm). La resistencia por metro de un hilo de 0,15 mm es ρ/(π·d²/4) = 0,976 Ω/m a 20 °C. Total, 58,1 Ω. El número de espiras no cambia la fuerza a una tensión dada: la fmm es N·V/R y R crece con N, así que N·I = V·A_hilo/(ρ·espira media), que solo depende del hilo y del tamaño del carrete. El número de espiras decide la potencia (V²/R): con 500 espiras la fuerza sería la misma… y la bobina disiparía 5 W.

```python
for n in (500, 1000, 2000):
    r = n * espira_media * RHO_20 / (math.pi * D_HILO ** 2 / 4)
    print(n, round(r, 1), round(n * 12 / r), round(12 ** 2 / r, 2))
```

```text
500 29.1 206 4.95
1000 58.1 206 2.48
2000 116.3 206 1.24
```

(Con más espiras, el bobinado sería más grueso y la espira media más larga, así que la fmm bajaría un poco; la tabla mantiene la espira media para ver el efecto puro.)

**Inductancia.** Es el circuito magnético del capítulo 2: L = N²/(1/AL + 2g/(µ0·A_borde)). Con 1 mm, la reluctancia del entrehierro corregido es unas 31 veces la del hierro, así que L depende casi solo de g y del área efectiva: 77 mH con la corrección, 64 mH sin ella. La medida con el generador da un valor algo mayor por la dispersión.

**Fuerza.** F = ½·I²·dL/dg (capítulo 3). En la forma ideal es F = B²·A/µ0, con B = µ0·N·I/(2g) si el hierro no cuenta: la fuerza va con (N·I)² y con 1/g², y por eso F·g² es casi constante. El hierro y el borde la tuercen un poco en los extremos: con 0,5 mm, el hierro ya es el 5 % de la reluctancia (F·g² baja a 128), y con 3 mm el borde aumenta el flujo, pero lo reparte en más área y con menos variación al mover la armadura (127). El margen de −30/+25 % suma la incertidumbre de la corriente (±10 %, que son −17/+25 % de fuerza) y la del modelo.

**Tiempos.** La corriente sube con la constante de tiempo L/R: con 64 mH (sin borde; la curva de la N27 a 0,13 T tiene mucha permeabilidad, así que el hierro casi no cuenta) y 58 Ω, 1,1 ms, y el 90 % llega en 2,3 constantes de tiempo: 2,5 ms, casi los 2,57 que da la simulación. Al abrir, la corriente recircula por el diodo y la resistencia de la bobina con la misma constante de tiempo; el diodo resta sus 0,85 V a la tensión que mantiene la corriente, así que la bajada es algo más rápida (2,07 ms al 10 %).

**Saturación.** Con 0,5 mm, B = µ0·N·I/(2g + le/µe) ≈ 0,25 T, lejos del codo. El codo (0,4 T) llega hacia 0,3 mm. Por debajo, la fuerza deja de crecer como 1/g² y se acerca al límite de B_sat²·A/µ0 ≈ 20 N, que es lo que mide la etapa 5.

**Calor.** 2,5 W en una bobina pequeña sin disipador la calientan decenas de grados en unos minutos (la avería: 32 °C en diez minutos). La resistencia sube un 0,393 % por grado y la fuerza a tensión constante baja el doble en proporción. Medir con la bobina fría o alimentarla con corriente constante evita la deriva.

### Detalles que merece la pena mirar

- La fuerza a una tensión dada no depende del número de espiras, sino del hilo y del tamaño de la bobina; el número de espiras decide cuánto calor cuesta.
- La pendiente −2 de la fuerza frente al entrehierro en logarítmico es la firma de un circuito magnético dominado por el aire, y se comprueba sin necesidad de acertar los valores absolutos.
- La báscula mide sin contacto la fuerza de un entrehierro fijo, que es lo que calcula el modelo. El método del dinamómetro mide la fuerza en el instante del despegue, con la armadura apoyada en los separadores, y da lo mismo si los separadores son de verdad no magnéticos.
- El diodo de libre circulación no cambia la fuerza; protege el interruptor y alarga un poco el tiempo de liberación de la armadura, porque mantiene la corriente unos milisegundos después de abrir.
</details>
