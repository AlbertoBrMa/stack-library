# Qué es el electromagnetismo

En *Circuitos* aprendiste a resolver cualquier red de resistencias, condensadores y bobinas con dos leyes (las de Kirchhoff) y una ecuación por componente (V = R·I, i = C·dv/dt, v = L·di/dt). Los demás libros de electrónica construyeron encima: transistores, microcontroladores, convertidores, placas, lazos de control. Todo eso funciona, y funciona muy bien, pero descansa sobre algo que nunca se ha explicado del todo: **por qué** existen las tensiones y las corrientes, de dónde salen las ecuaciones de cada componente y, sobre todo, **cuándo dejan de valer**. Porque dejan de valer: una pista de diez centímetros que lleva el reloj de un procesador no es un cable, un cable de USB radia, dos pistas vecinas se hablan sin estar conectadas, y un voltímetro puede marcar tensiones distintas entre los mismos dos puntos según por dónde pase el cable.

Este libro va a ese nivel de abajo: los **campos eléctrico y magnético** y las cuatro **ecuaciones de Maxwell** que los gobiernan. Al terminar este capítulo sabrás qué supone la teoría de circuitos y cuándo deja de cumplirse (la regla es comparar el tamaño del circuito con la longitud de onda), qué fenómenos deja fuera, qué es un campo y por qué la física lo necesita, qué dicen las cuatro ecuaciones en palabras y qué constantes las acompañan. Y verás con el simulador cómo un cable de un metro, que para *Circuitos* es un hilo sin más, quintuplica la tensión que le llega a 50 MHz.

## Lo que da por hecho la teoría de circuitos

La teoría de circuitos es un **modelo**, y como todo modelo tiene unas hipótesis. El capítulo 7 de *Circuitos* las llamó la disciplina de los elementos concentrados. Dichas con más precisión, son tres:

1. **Todo pasa a la vez en todo el circuito.** Si la tensión del generador cambia, la de la resistencia del otro extremo cambia en el mismo instante. Los cables no tienen retardo.
2. **Los campos están encerrados en los componentes.** El campo eléctrico de un condensador está entre sus placas; el magnético de una bobina, dentro de su núcleo. Fuera de los componentes, los cables solo conducen. Por eso basta con un número por componente (C, L) y se pueden dibujar como cajas con dos patas.
3. **No sale energía del circuito más que por las resistencias.** La potencia que entrega la fuente acaba en calor o guardada en los componentes; nada se escapa en forma de ondas.

Con esas hipótesis, las leyes de Kirchhoff salen de dos leyes de la física. La de corrientes (KCL), de la **conservación de la carga**: la carga no se crea ni se destruye, y si en un nudo no se acumula (porque no hay capacidad, que está toda en los condensadores), lo que entra sale. La de tensiones (KVL), de que el campo eléctrico fuera de las bobinas **no gira** (capítulo 3): su integral de línea alrededor de un camino cerrado es cero, así que la «tensión entre dos puntos» no depende del camino y las tensiones alrededor de una malla suman cero. Las dos son consecuencia de las ecuaciones de Maxwell cuando los campos cambian despacio. Los capítulos 11 (nudos) y 7 y 16 (mallas) lo deducen con cuidado, y el 18 y el 20 dicen hasta dónde vale; aquí basta con saber que Kirchhoff no es una ley fundamental, sino una **aproximación** de algo más general, y que la aproximación tiene un precio.

## Cuándo deja de valer: el circuito frente a la longitud de onda

¿Despacio comparado con qué? Cualquier cambio en un campo se propaga, y en el vacío lo hace a la velocidad de la luz, c ≈ 3·10⁸ m/s. En un cable o una placa va algo más despacio, a c/√εr, donde εr es la permitividad relativa del aislante que rodea a los conductores (capítulo 8). Una señal que se repite con frecuencia f recorre en un periodo una distancia λ = v/f, la **longitud de onda**. Si el circuito es mucho más pequeño que λ, la señal cambia tan poco mientras cruza el circuito que la hipótesis 1 se cumple de sobra. Si el circuito es una fracción apreciable de λ, no.

```python
import math

C0 = 299_792_458.0                   # m/s, exacta por definición


def longitud_onda(f, er=1.0):
    return C0 / (f * er ** 0.5)


for nombre, f in (("red", 50.0), ("audio", 20e3), ("reloj", 16e6), ("FM", 100e6), ("wifi", 2.4e9)):
    print(f"{nombre:6} {f:12.4g} Hz  vacío {longitud_onda(f):12.4g} m  FR-4 {longitud_onda(f, 4.4):10.4g} m")
```

```text
red              50 Hz  vacío    5.996e+06 m  FR-4  2.858e+06 m
audio         2e+04 Hz  vacío    1.499e+04 m  FR-4       7146 m
reloj       1.6e+07 Hz  vacío        18.74 m  FR-4      8.933 m
FM            1e+08 Hz  vacío        2.998 m  FR-4      1.429 m
wifi        2.4e+09 Hz  vacío       0.1249 m  FR-4    0.05955 m
```

A 50 Hz, la longitud de onda son 6000 km: la red de un país entero es «pequeña» en este sentido, salvo las líneas de transporte más largas (*Sistemas eléctricos de potencia* las trata con su modelo distribuido). A 2,4 GHz, dentro de una placa de FR-4 (εr ≈ 4,4, la del prepreg del apilado de cuatro capas de *Diseño de placas*, capítulo 8; la de dos capas usa 4,5), son 6 cm: una pista de un par de centímetros ya es una fracción importante.

¿Cuánto es «mucho más pequeño»? No hay una frontera exacta, porque el error crece poco a poco. Lo que importa es el **desfase** que acumula la señal al cruzar el circuito: una distancia l es una fracción l/λ de periodo, es decir, 360°·l/λ. Con l = λ/10, la señal llega al otro extremo con 36° de retraso, y la tensión de los dos extremos ya difiere en un 60 % de su amplitud en algún momento de cada ciclo (2·sen 18° = 0,62). La regla práctica más citada, «tamaño menor que λ/10», es una regla de oficio, no una ley: hay aplicaciones que necesitan λ/20 y otras a las que les basta λ/4. Lo que sí es una ley es la tendencia: el error del modelo concentrado crece con el tamaño eléctrico l/λ.

![Gráfica en escala logarítmica en los dos ejes: la longitud de onda en el vacío, en metros, frente a la frecuencia, de 10 Hz a 10 GHz. Una recta azul que baja una década por cada década de frecuencia, desde 30.000 km a 10 Hz hasta 3 cm a 10 GHz. Tres líneas horizontales discontinuas marcan tamaños: una placa de 10 cm, un cable de 1 m y una línea eléctrica de 100 km. Cada una corta la recta de λ/10, en amarillo, paralela a la anterior y una década por debajo, en la frecuencia a partir de la cual ese objeto deja de ser «pequeño»: unos 300 MHz para la placa, 30 MHz para el cable y 300 Hz para la línea. A la izquierda de cada corte, el modelo de circuito vale; a la derecha, hay que pensar en ondas.](figures/01-lumped-wavelength.svg "La longitud de onda frente a la frecuencia: un objeto deja de ser «pequeño» cuando su tamaño se acerca a λ/10")

Hay una sutileza que *Diseño de placas* (capítulo 12) explica con cuidado: una señal digital no tiene una sola frecuencia. Lo que manda es lo rápido que es su flanco, porque el flanco contiene armónicos hasta frecuencias muy altas (capítulo 4 de *Señales y control*). Un reloj de 16 MHz con flancos de 5 ns se comporta como una señal de unos 100 MHz para la pista que lo lleva.

## Lo que se pierde: retardos, radiación y acoplamientos

Cuando el circuito deja de ser pequeño, o cuando los campos salen de los componentes, aparecen fenómenos que el modelo de circuitos no puede ni siquiera describir. Son cuatro, y cada uno tiene su parte del libro y su capítulo práctico en los demás:

- **Retardos y reflexiones.** La señal tarda en recorrer un cable, y cuando llega a un extremo que no está adaptado rebota. Un cable deja de ser un nudo del esquema y pasa a ser una **línea de transmisión**. Lo practicó *Diseño de placas* (capítulos 12 y 13); aquí lo deduciremos de los campos (capítulos 22 y 23).
- **Radiación.** Un conductor con corriente que cambia deprisa emite ondas: pierde energía hacia el espacio, que se lleva la onda. Es lo que hace una antena a propósito y lo que hacen sin querer una pista o el cable de un cargador. Las emisiones de *Diseño de placas* (capítulo 17) son exactamente esto, y los capítulos 26 y 27 lo calculan.
- **Acoplamientos.** El campo de un conductor llega a otro que no está conectado con él: la **diafonía** entre pistas vecinas (capítulo 14 de *Diseño de placas*), el zumbido de 50 Hz que se cuela en un preamplificador, la inducción de un transformador. En el esquema, se modelan con condensadores e inductancias mutuas «parásitas» que no son componentes; aquí verás de dónde salen (capítulos 8 y 17).
- **La tensión que depende del camino.** Si por dentro de un lazo pasa un flujo magnético que cambia, el campo eléctrico gira, y la integral de línea entre dos puntos depende del camino (capítulo 2). Dos voltímetros conectados a los mismos dos puntos, con los cables por lados distintos, marcan cosas distintas, y los dos tienen razón (capítulo 16).

La **compatibilidad electromagnética** (EMC), que es la disciplina de que un aparato no moleste a los demás ni se deje molestar, vive de estos cuatro fenómenos. Las reglas de diseño de *Diseño de placas* (capítulos 17 y 18) y de *Electrónica de potencia* (capítulo 26) funcionan; este libro explica por qué.

## Carga y campo

Todo empieza con la **carga eléctrica**, la propiedad de la materia que el capítulo 2 de *Circuitos* presentó: la hay positiva (protones) y negativa (electrones), cargas del mismo signo se repelen y de signo contrario se atraen. Dos propiedades suyas son leyes en el sentido más fuerte, comprobadas en todos los experimentos hechos:

- La carga está **cuantizada**: cualquier carga libre es un múltiplo entero de la **carga elemental**, e = 1,602176634·10⁻¹⁹ C (un valor exacto desde 2019, porque ahora define el culombio).
- La carga **se conserva**: en un sistema aislado, la carga total no cambia nunca. Pueden aparecer cargas, pero siempre a pares, una positiva y una negativa.

La fuerza entre dos cargas puntuales en reposo es la **ley de Coulomb** (capítulo 5): proporcional a cada carga y al inverso del cuadrado de la distancia, F = k·q1·q2/r², con k = 1/(4πε0) ≈ 9·10⁹ N·m²/C². Es una fuerza enorme comparada con la gravedad:

```python
E_CHARGE = 1.602176634e-19         # C, exacta
EPS0 = 8.8541878188e-12            # F/m, CODATA 2022
K = 1 / (4 * math.pi * EPS0)
G, M_E, M_P = 6.67430e-11, 9.1093837139e-31, 1.67262192595e-27   # CODATA 2022

print(f"{K * E_CHARGE ** 2 / (G * M_E * M_P):.3g}")  # => 2.27e+39
print(f"{K * 1e-9 * 1e-9 / 0.01 ** 2 * 1e6:.1f} µN")  # => 89.9 µN
```

Entre el electrón y el protón de un átomo de hidrógeno, la atracción eléctrica es 2·10³⁹ veces la gravitatoria, a cualquier distancia (las dos van con 1/r²). Si no lo notamos en la vida diaria es porque la materia es casi perfectamente neutra: hay tantas cargas positivas como negativas y sus fuerzas se cancelan. Basta descompensar un poco el equilibrio para que se note: dos cargas de 1 nC (unos 6·10⁹ electrones, una cantidad ridícula frente a los 10²³ de un gramo de materia) a 1 cm se empujan con 90 µN, el peso de 9 mg.

La ley de Coulomb describe una **acción a distancia**: una carga «sabe» dónde está la otra y la empuja. La física moderna lo cuenta de otra manera, en dos pasos. Primero, cada carga crea a su alrededor un **campo eléctrico** **E**, una magnitud vectorial definida en cada punto del espacio (con las herramientas del capítulo 2). Después, una carga q que está en un punto siente una fuerza q·**E** del campo que hay **allí**, sin saber nada de quién lo ha creado. El campo es, por definición, la fuerza por unidad de carga, y se mide en newtons por culombio, que es lo mismo que voltios por metro.

![Líneas de campo y rejilla de flechas de un dipolo: una carga positiva a la izquierda y una negativa del mismo valor a la derecha. Las líneas de campo salen de la carga positiva y entran en la negativa, curvándose: la del centro va recta de una a otra y las demás dan arcos cada vez más amplios, hacia arriba y hacia abajo. Las flechas azules de la rejilla, tangentes a las líneas, son más largas cerca de las cargas y apuntan siempre de la positiva hacia la negativa.](figures/01-dipole-field.svg "El campo de un dipolo: las líneas salen de la carga positiva y entran en la negativa; la flecha de cada punto es la fuerza que sentiría allí una carga positiva")

¿Para qué inventar un intermediario si los resultados de Coulomb son los mismos? Porque **no lo son** cuando las cargas se mueven. Si mueves una carga, la otra no se entera al instante: el cambio del campo viaja a la velocidad de la luz. Durante ese tiempo, la fuerza sobre la segunda carga no es la que diría Coulomb con las posiciones actuales, y la energía y el impulso que «faltan» están en el propio campo, entre las dos. El campo no es un truco de cálculo: **transporta energía**, y una onda de radio que viaja durante años desde una sonda espacial es campo sin cargas cerca. Esa energía en el campo es la que guarda un condensador entre sus placas (capítulo 7) y la que viaja por el aislante de un cable, no por el cobre (capítulo 18).

## El campo magnético y la fuerza de Lorentz

Las cargas en movimiento sienten además otra fuerza, que depende de su velocidad. La describe un segundo campo, la **densidad de flujo magnético** **B**, que se mide en teslas (T). La fuerza total sobre una carga q que se mueve con velocidad **v** es la **fuerza de Lorentz**:

**F** = q·(**E** + **v** × **B**)

La parte magnética es un producto vectorial (capítulo 2): perpendicular a la velocidad y al campo, y nula si la carga está quieta o se mueve a lo largo de **B**. Y los campos magnéticos los crean, a su vez, las cargas en movimiento: las corrientes y, en los imanes, el movimiento y el giro de los electrones de los átomos (capítulo 14). Un campo magnético que cambia crea un campo eléctrico, y uno eléctrico que cambia crea uno magnético: los dos campos son dos caras de una sola cosa, el **campo electromagnético**, y por eso se estudian juntos.

En los materiales aparecen otros dos campos que conviene presentar ya para no confundirlos. El **desplazamiento eléctrico** **D** y la **intensidad de campo magnético** **H** (en A/m, la que usó *Máquinas eléctricas y accionamientos* en su capítulo 2) son formas de contar por separado el efecto de las cargas y corrientes que pones tú y el de las que el material reorganiza por dentro. En el vacío son proporcionales a **E** y **B**: **D** = ε0·**E** y **B** = μ0·**H**. En un material sencillo, **D** = ε·**E** y **B** = μ·**H**, con la permitividad ε = εr·ε0 y la permeabilidad μ = μr·μ0. Estas dos relaciones **no son leyes**, sino **modelos** del material, y fallan: el ferrito se satura y tiene histéresis (μ no es constante), un condensador cerámico pierde capacidad con la tensión (ε depende de **E**). Los capítulos 8 y 14 los explican.

## Las cuatro ecuaciones dichas en palabras

Todo el electromagnetismo clásico cabe en cuatro ecuaciones, las de **Maxwell**, más la fuerza de Lorentz. Con las herramientas de los capítulos 2 y 3 se escriben en dos líneas cada una (capítulo 18); antes de esas herramientas, esto es lo que dicen:

1. **Ley de Gauss.** El flujo del campo eléctrico que sale de una superficie cerrada es proporcional a la carga que hay dentro. Las cargas son las fuentes del campo eléctrico: sus líneas nacen en las positivas y mueren en las negativas. De ella sale la ley de Coulomb (capítulo 6).
2. **Ley de Gauss del magnetismo.** El flujo del campo magnético que sale de cualquier superficie cerrada es cero. No existen «cargas magnéticas»: las líneas de **B** no empiezan ni acaban en ningún sitio, siempre se cierran. Si partes un imán, tienes dos imanes, cada uno con sus dos polos (capítulo 13).
3. **Ley de Faraday.** La circulación del campo eléctrico alrededor de un camino cerrado es menos el ritmo al que cambia el flujo magnético que lo atraviesa. Un campo magnético que cambia crea un campo eléctrico que gira: es el principio de los transformadores, los generadores y la inducción (capítulo 16).
4. **Ley de Ampère-Maxwell.** La circulación del campo magnético alrededor de un camino cerrado es proporcional a la corriente que lo atraviesa más el ritmo al que cambia el flujo eléctrico. Las corrientes crean campos magnéticos que las rodean, y también los crea un campo eléctrico que cambia (la **corriente de desplazamiento**, capítulo 18).

Las dos últimas, juntas, tienen una consecuencia que Maxwell vio en 1865: un campo eléctrico que cambia crea uno magnético que cambia, que crea uno eléctrico que cambia… y la perturbación se propaga sola, sin cargas ni corrientes, a una velocidad que sale de las constantes de las ecuaciones y que coincidía con la de la luz. La luz era una onda electromagnética (capítulo 20).

Conviene tener clara desde el principio la diferencia entre lo que es **ley** y lo que es **modelo** en este libro, porque cada vez que un resultado sea aproximado se dirá cuánto y por qué:

| Ley (vale siempre, en el electromagnetismo clásico) | Modelo o aproximación (vale en un rango) |
|---|---|
| Las cuatro ecuaciones de Maxwell | Teoría de circuitos (circuito ≪ λ, campos encerrados) |
| La fuerza de Lorentz | Cuasiestática: retardo despreciable (capítulos 16 a 18) |
| La conservación de la carga | Materiales lineales: **D** = ε·**E**, **B** = μ·**H**, **J** = σ·**E** |
| La cuantización de la carga | Conductor perfecto, dieléctrico sin pérdidas |
| | Campo lejano de una antena (capítulo 26) |

«En el electromagnetismo clásico» quiere decir sin efectos cuánticos: las ecuaciones de Maxwell describen la luz como onda, pero no los fotones ni por qué un LED emite un color concreto (*Circuitos*, capítulo 25, y *Electrónica analógica*, capítulo 2, dan la parte de semiconductores que hace falta). Para la electrónica que hacemos, de la red de 50 Hz a la wifi, son exactas a todos los efectos.

## Las constantes y el SI de 2019

Las ecuaciones llevan dos constantes, la **permitividad del vacío** ε0 y la **permeabilidad del vacío** μ0, y se combinan en dos números con significado físico: la velocidad de las ondas, c = 1/√(μ0·ε0), y la **impedancia del vacío**, η0 = √(μ0/ε0), el cociente entre los campos eléctrico y magnético de una onda en el vacío (capítulo 20).

Hasta 2019, μ0 valía **exactamente** 4π·10⁻⁷ H/m, porque el amperio se definía por la fuerza entre dos hilos y esa definición fijaba μ0. La redefinición del Sistema Internacional de 2019 cambió las reglas: ahora son exactas la velocidad de la luz c, la carga elemental e y la constante de Planck h, y el amperio se define como un flujo de cargas elementales por segundo. Con ese cambio, μ0 pasó a ser una magnitud **medida**, con su incertidumbre. Los valores de CODATA 2022, que publica el NIST y que usa todo el libro:

```python
MU0 = 1.25663706127e-6             # N/A², CODATA 2022 (incertidumbre relativa 1,6·10⁻¹⁰)

print(round(1 / math.sqrt(MU0 * EPS0)))  # => 299792458
print(round(math.sqrt(MU0 / EPS0), 3))  # => 376.73
print(f"{MU0 / (4e-7 * math.pi) - 1:.2e}")  # => -1.32e-10
```

La combinación 1/√(μ0·ε0) devuelve c (porque ε0 se calcula a partir de μ0 y de c, que es exacta), la impedancia del vacío sale de 376,73 Ω, y μ0 se queda por debajo del viejo 4π·10⁻⁷ en 1,3 partes en diez mil millones (−1,3·10⁻¹⁰), dentro de su propia incertidumbre de 1,6·10⁻¹⁰: hoy por hoy, 4π·10⁻⁷ sigue dentro del margen de la medida, aunque ya no es exacto por definición. (El valor anterior, el de CODATA 2018, se apartaba en +5,5·10⁻¹⁰: cada ajuste lo mueve un poco.) En ingeniería, esa diferencia no se nota en nada: ninguna bobina, ningún cable, ninguna antena se fabrica con una precisión de 10⁻¹⁰. Encontrarás 4π·10⁻⁷ en muchas hojas de datos y libros, también en otros de esta biblioteca, y está bien usado; este libro usa los valores de CODATA para ser coherente con el SI vigente.

## El mapa del libro

El libro sube de lo más sencillo (cargas quietas) a lo más general (ondas y antenas), y en cada parte conecta con los libros anteriores:

- **I. Las herramientas** (capítulos 1 a 4): este capítulo, el cálculo vectorial con números (vectores, coordenadas, derivadas e integrales en el 2; gradiente, divergencia, rotacional y los teoremas en el 3) y un proyecto para programarlo.
- **II. Electrostática** (5 a 10): cargas quietas. Coulomb, Gauss, el potencial y lo que es de verdad la «tensión», conductores y dieléctricos, la capacidad, las ecuaciones de Laplace y Poisson, y un proyecto que calcula campos y capacidades de geometrías reales, como una microstrip.
- **III. Magnetostática** (11 a 15): corrientes que no cambian. La corriente en los materiales, Biot-Savart, Ampère, los materiales magnéticos, y un proyecto de mesa con unas bobinas de Helmholtz y una sonda Hall.
- **IV. Inducción y Maxwell** (16 a 19): Faraday, la inductancia, las cuatro ecuaciones completas, la energía que viaja por el campo, y un proyecto de transferencia de energía inalámbrica.
- **V. Ondas** (20 a 25): la ecuación de onda, las ondas en los materiales y el efecto pelicular, la reflexión, las líneas de transmisión desde los campos, guías y fibra, y un simulador de ondas.
- **VI. Radiación y antenas** (26 a 28): por qué radia una corriente, las antenas y los enlaces de radio, y un proyecto final que calcula la impedancia de un dipolo.

## Cómo se trabaja este libro

No hace falta haber estudiado física ni cálculo: los capítulos 2 y 3 ponen toda la matemática, y lo hacen primero con números, troceando los problemas en Python, y después con la notación. A partir de ahí, cuando un capítulo use una herramienta, la recordará en una frase. Los cálculos son programas cortos con la biblioteca estándar de Python, comprobados con CPython 3.14 y 3.15; los circuitos se simulan con ngspice, como en los demás libros de electrónica, y el firmware del proyecto de las bobinas, con simavr.

Las prácticas son de baja tensión (pilas, USB o una fuente de laboratorio de hasta 12 V) y **no emiten radio**: ninguna conecta un oscilador a una antena. Los valores que se esperan en la mesa están calculados o simulados, nunca presentados como medidos, y cada capítulo con práctica lleva una avería para diagnosticar.

## Con el ordenador: un cable de un metro

Toma un metro de cable coaxial RG-58: el de referencia del libro es el Belden 8240, con una impedancia característica nominal de 52 Ω y una velocidad de propagación del 66 % de c, según su hoja de datos (el capítulo 8 calcula su capacidad, y el 23, su impedancia y su velocidad). Conéctalo a un generador de resistencia interna 10 Ω y deja el otro extremo al aire, a la entrada de alta impedancia de un osciloscopio. Para *Circuitos*, el cable es un hilo: no circula corriente, no cae tensión en la resistencia interna y el osciloscopio ve la tensión del generador, a cualquier frecuencia.

La teoría de las líneas de transmisión (que *Diseño de placas* usa en su capítulo 12 y el capítulo 23 de este libro deduce de los campos) dice otra cosa. Con el extremo abierto, la tensión al final de una línea sin pérdidas de longitud l, alimentada por una fuente de resistencia Rs, es Vs/(cos βl + j·(Rs/Z0)·sen βl), donde βl = 2π·l/λ es el desfase que acumula la señal al recorrerla:

```python
import cmath

Z0, RS, VEL = 52.0, 10.0, 0.66
TD = 1.0 / (VEL * C0)               # retardo de 1 m de cable, s


def v_final(f):
    bl = 2 * math.pi * f * TD
    return 1 / (math.cos(bl) + 1j * RS / Z0 * math.sin(bl))


print(round(TD * 1e9, 3))  # => 5.054
print(round(1 / (4 * TD) / 1e6, 2))  # => 49.47
for f in (1e6, 10e6, 1 / (4 * TD), 100e6):
    v = v_final(f)
    print(f"{f / 1e6:7.2f} MHz  |V| = {abs(v):.3f}  fase {math.degrees(cmath.phase(v)):7.1f}°")
```

```text
   1.00 MHz  |V| = 1.000  fase    -0.4°
  10.00 MHz  |V| = 1.051  fase    -3.6°
  49.47 MHz  |V| = 5.200  fase   -90.0°
 100.00 MHz  |V| = 1.001  fase   179.6°
```

A 1 MHz (λ = 200 m en el cable, el metro es λ/200), el cable es un hilo: la tensión llega entera y casi en fase. A 10 MHz (λ/20), la tensión ya es un 5 % mayor que la del generador y está 3,6° desfasada. A 49,5 MHz, cuando el cable mide justo un cuarto de longitud de onda, el extremo abierto ve **5,2 veces** la tensión del generador: la onda rebota en el extremo abierto, vuelve, rebota en el generador y se suma en fase consigo misma, una resonancia. Hacia 100 MHz (λ/2) vuelve a llegar la amplitud entera, pero con media vuelta de desfase: el modelo de circuitos acierta el módulo por casualidad y falla la fase por 180°.

El simulador, con el modelo de línea de transmisión sin pérdidas de ngspice (el elemento `T`), da lo mismo:

```spice
Un metro de coaxial abierto alimentado por un generador de 10 ohmios
V1 g 0 AC 1
Rs g a 10
T1 a 0 b 0 Z0=52 TD=5.054n
Rl b 0 1meg
.control
ac lin 1 1meg 1meg
print mag(v(b))  $ => 1,000
ac lin 1 10meg 10meg
print mag(v(b))  $ => 1,051
ac lin 1 49.47meg 49.47meg
print mag(v(b))  $ => 5,20
.endc
.end
```

(La resistencia de 1 MΩ es la entrada del osciloscopio; sin ella, el nudo `b` no tendría camino de continua a masa y ngspice protestaría.) Un cable real tiene pérdidas que amortiguan la resonancia (el capítulo 23 las añade), pero el efecto es real y es la causa de muchas medidas «imposibles»: una sonda de osciloscopio con un cable de masa largo, o una pista sin terminar que lleva un flanco rápido, resuenan igual. La figura compara las dos predicciones en todo el rango.

![Gráfica del módulo de la tensión al final del cable, relativa a la del generador, frente a la frecuencia, de 0 a 200 MHz, con eje vertical de 0 a 6. Una línea horizontal amarilla en 1 es la predicción de la teoría de circuitos. La curva azul de la línea de transmisión empieza en 1, sube a un pico de 5,2 a 49,5 MHz, vuelve a 1 a 99 MHz y repite el pico a 148 MHz, con valles en 1 entre picos. Se marcan λ/4 y 3λ/4 en los picos.](figures/01-line-vs-lumped.svg "Tensión al final de un metro de coaxial abierto: la teoría de circuitos predice 1 a todas las frecuencias; la línea resuena cada vez que mide un número impar de cuartos de onda")

## Resumen

- La teoría de circuitos es un **modelo**: supone que todo pasa a la vez, que los campos están encerrados en los componentes y que no se escapa energía. Kirchhoff sale de la conservación de la carga y de que el campo eléctrico no gire.
- El modelo vale mientras el circuito sea **mucho más pequeño que la longitud de onda**, λ = v/f, con v = c/√εr; el desfase al cruzarlo es 360°·l/λ. La regla λ/10 es de oficio, no una ley.
- Fuera de él aparecen retardos y reflexiones, radiación, acoplamientos y tensiones que dependen del camino: la base de la EMC.
- La carga está cuantizada y se conserva. Las cargas crean campos, y los campos ejercen fuerzas: **F** = q·(**E** + **v** × **B**). El campo transporta energía y sus cambios viajan a la velocidad de la luz.
- Las cuatro ecuaciones de Maxwell: las cargas son fuentes de **E**; **B** no tiene fuentes; un **B** que cambia hace girar a **E**; corrientes y un **E** que cambia hacen girar a **B**. Juntas predicen las ondas.
- **D** = ε·**E** y **B** = μ·**H** son modelos de los materiales, no leyes.
- Desde 2019, c y e son exactas y μ0 se mide (CODATA 2022: 1,25663706127·10⁻⁶ N/A²); difiere de 4π·10⁻⁷ en −1,3·10⁻¹⁰, sin consecuencias prácticas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un bus I2C de 400 kHz recorre 30 cm de pistas y un bus USB 2.0 de alta velocidad (480 Mbit/s, con armónicos útiles hasta unos 1,2 GHz) recorre 5 cm. ¿Cuál de los dos es «pequeño» para la teoría de circuitos? Usa la permitividad efectiva de una microstrip, unos 3,2.</summary>

La pregunta es el tamaño eléctrico l/λ con la frecuencia más alta que importa:

```python
for nombre, f, l in (("I2C", 400e3, 0.30), ("USB 2.0", 1.2e9, 0.05)):
    print(nombre, f"{l / longitud_onda(f, 3.2):.2g}")
```

```text
I2C 0.00072
USB 2.0 0.36
```

El I2C mide siete diezmilésimas de longitud de onda: es un nudo del esquema sin ninguna duda (aunque sus flancos, de cientos de nanosegundos, también hay que mirarlos; con los del I2C rápido, unos 300 ns como mucho, siguen siendo lentísimos para 30 cm). Los 5 cm de USB son un tercio de longitud de onda: una línea de transmisión, y por eso el USB de alta velocidad exige pares diferenciales de 90 Ω controlados (capítulo 14 de *Diseño de placas*). La longitud física no decide nada por sí sola: 30 cm son «pequeños» y 5 cm, «grandes».
</details>

<details class="ej" markdown="1">
<summary>2. ¿Cuántos electrones de más hay en una carga de 1 nC? Si un gramo de cobre tiene unos 2,7·10²³ electrones (29 por átomo), ¿qué fracción de ellos supone?</summary>

```python
n = 1e-9 / E_CHARGE
print(f"{n:.3g}", f"{n / 2.7e23:.2g}")  # => 6.24e+09 2.3e-14
```

Seis mil millones de electrones, que parecen muchos, son 2·10⁻¹⁴ de los que tiene un gramo de cobre: una parte en cuarenta billones. Y con eso dos esferitas a 1 cm se empujan con el peso de 9 mg. La materia es neutra con una precisión asombrosa, y cualquier desequilibrio diminuto produce fuerzas que se notan: es la electricidad estática que levanta un papel o que daña un chip (capítulo 18 de *Diseño de placas*). El número de electrones del cobre sale de 29 electrones por átomo, una masa atómica de 63,55 g/mol y el número de Avogadro: 29·6,022·10²³/63,55 ≈ 2,7·10²³.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: depuras una placa con un reloj de 25 MHz (flancos de 2 ns) y ves en el osciloscopio una oscilación de unos 120 MHz sobre cada flanco. La sonda tiene un cable de masa de 15 cm con pinza de cocodrilo. ¿Puede ser la sonda? ¿Por qué el modelo de circuitos no la ve?</summary>

El cable de masa y la punta forman un lazo de unos 15–20 cm que, con la capacidad de entrada de la sonda (unos pocos picofaradios), es un circuito resonante, y a 120 MHz la longitud de onda en el aire es de 2,5 m: el lazo es más de λ/20, ya no es un hilo ideal. Los flancos de 2 ns tienen energía hasta unos 0,5/2 ns = 250 MHz (*Diseño de placas*, capítulo 12), así que excitan esa resonancia. En el esquema que tienes en la cabeza, la sonda «toca» dos puntos y no tiene tamaño; en la realidad, su lazo tiene inductancia (capítulo 17) y su cable de masa no está al mismo potencial en sus dos extremos mientras pasa el flanco. La prueba es cambiar el cocodrilo por el resorte corto de masa que traen las sondas: si la oscilación desaparece o cambia de frecuencia, era la sonda. Es el ejemplo más cotidiano de que el tamaño eléctrico importa.
</details>
