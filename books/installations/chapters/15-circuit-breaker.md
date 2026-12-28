# El interruptor automático por dentro

En el cuadro de tu casa hay una fila de aparatos blancos de 18 mm de ancho con una palanca y una inscripción como «C16 6000 3». Casi todo el mundo los llama «plomos» o «magnetotérmicos» y sabe que «saltan» cuando se enchufa demasiado. Lo que pocos saben es que dentro de esa caja hay dos detectores que funcionan con física distinta, uno lento y otro rápido, y una cámara que apaga en un par de milisegundos un arco de miles de amperios, y que las tres cifras de la inscripción dicen exactamente cuánto aguanta, cuándo dispara y cuánta energía deja pasar.

Este capítulo abre el **interruptor automático** (magnetotérmico): el bimetal que mide el calor, el disparador magnético que mide la corriente de pico, la cámara de corte y el arco, las curvas B, C y D de la UNE-EN 60898-1, el **poder de corte** y la energía `I²t` que deja pasar, y qué cambia en los automáticos de caja moldeada de la UNE-EN 60947-2. Lo necesitas para los capítulos 16 (coordinar la protección con el cable) y 17 (selectividad), y para el cuadro del local del capítulo 19. Las corrientes de cortocircuito en baja tensión son las del capítulo 8; el cortocircuito con su componente continua, el del capítulo 16 de *Sistemas eléctricos de potencia*.

!!! nota "Un libro para entender, no para tocar"
    Todo lo de este capítulo se calcula o se simula. Elegir, montar o cambiar un automático de un cuadro es trabajo de una empresa instaladora habilitada (capítulo 1); aquí no se abre ningún cuadro.

## Qué se le pide a un automático

La ITC-BT-22 del REBT dice que todo circuito estará protegido contra las sobreintensidades, y distingue dos: la **sobrecarga** (demasiados aparatos o un defecto de aislamiento de alta impedancia: corrientes de una a pocas veces la nominal, que calientan el cable despacio) y el **cortocircuito** (corrientes de cientos a miles de amperios, que lo calientan en milisegundos). Para las dos admite «un interruptor automático de corte omnipolar» o fusibles calibrados (los del capítulo 16).

Las dos amenazas piden respuestas opuestas. Contra la sobrecarga hay que ser **paciente**: un horno que arranca o un motor que acelera pasan unos segundos por encima de su corriente nominal sin hacer daño a nadie, y un cable admite un exceso moderado durante minutos porque tarda en calentarse. Contra el cortocircuito hay que ser **inmediato**: cada milisegundo de más son kilojulios en el cable, en la barra y en el propio aparato. Por eso el automático lleva dos disparadores, y por eso se llama magnetotérmico:

- un **disparador térmico**, un bimetal que se curva con el calor que la corriente produce en él, que imita el calentamiento del cable y dispara con un retardo que depende de la corriente (tiempo inverso);
- un **disparador magnético**, una bobina con un núcleo móvil que, por encima de un umbral, golpea el mecanismo en pocos milisegundos (sin retardo intencionado).

Los dos actúan sobre la misma **cerradura** mecánica: un muelle cargado que, al soltarse, separa los contactos. La cerradura es de **disparo libre**: si hay una falta, el automático abre aunque alguien sujete la palanca en posición de cerrado. Y el corte es **omnipolar** en el sentido del REBT: corta todos los conductores activos del circuito (en un 1P+N, la fase protegida y el neutro maniobrado a la vez).

Una tercera tarea, menos visible, es apagar el **arco**. Al separar dos contactos que llevan corriente, el aire entre ellos se ioniza y sigue conduciendo; sin una cámara que lo estire y lo enfríe, el arco duraría y quemaría los contactos. Lo verás en la sección de la cámara de corte.

## El disparador térmico: un bimetal que imita al cable

Un **bimetal** son dos láminas de metales con coeficientes de dilatación distintos, soldadas por toda su cara. Al calentarse, una se alarga más que la otra y la pareja se curva hacia el lado de la que menos dilata. En el automático, la corriente del circuito pasa por el bimetal (o por un calefactor pegado a él), así que su temperatura sube con la potencia `R·I²` que disipa. Cuando la curvatura llega a la palanca de la cerradura, el automático dispara.

Lo interesante es que el bimetal se comporta como el cable que protege: los dos son cuerpos que reciben calor proporcional a `I²` y lo pierden hacia el ambiente en proporción a lo que están por encima de él. Es el mismo balance térmico del capítulo 6, con una constante de tiempo `τ` (capacidad térmica por resistencia térmica). Si el bimetal arranca a temperatura ambiente y le llega una corriente constante de `m` veces la nominal, su calentamiento sigue la exponencial de un circuito RC (capítulo 14 de *Circuitos*):

```text
ΔT(t) = ΔT∞ · m² · (1 − e^(−t/τ))        ΔT∞: calentamiento permanente con In
```

Si el mecanismo dispara cuando el calentamiento llega al que tendría en régimen permanente con `k·In`, el tiempo de disparo sale despejando la exponencial:

```text
t = τ · ln( m² / (m² − k²) )      (y no dispara nunca si m ≤ k)
```

Esa fórmula ya explica la forma de las curvas de los catálogos: una asíntota vertical en `k·In` (por debajo no dispara nunca) y, lejos de ella, `t ≈ τ·k²/m²`, es decir, `I²·t` constante, que es justo cómo se calienta un cable sin tiempo de enfriarse. Lo que fija la norma no es esta fórmula, sino unos **puntos de ensayo** que la curva tiene que cumplir, partiendo del aparato frío y a la temperatura de referencia de 30 °C. La UNE-EN 60898-1 (de pago; los valores, tal como los recogen la Guía Técnica de la ITC-BT-22 y la guía de automáticos modulares de Siemens de 2016) exige:

| Corriente de ensayo | Qué tiene que pasar | Tiempo |
|---|---|---|
| 1,13·In (corriente convencional de no disparo) | no disparar | 1 h (In ≤ 63 A; 2 h por encima) |
| 1,45·In (corriente convencional de disparo, `I2`) | disparar | antes de 1 h (2 h por encima de 63 A) |
| 2,55·In | disparar | entre 1 s y 60 s (In ≤ 32 A); entre 1 s y 120 s (In > 32 A) |

Un bimetal con `k = 1,30` y `τ = 100 s` cumple los tres. Es el modelo del libro, no el de ningún aparato concreto, pero tiene la física correcta:

```python
import math


def t_termico(m, k=1.30, tau=100.0, previo=0.0):
    """Tiempo (s) hasta el disparo térmico con m veces In.

    `previo` es la corriente (en veces In) que llevaba antes, ya en régimen: 0 en frío.
    """
    if m <= k:
        return math.inf
    return tau * math.log((m * m - previo**2) / (m * m - k * k))


print(t_termico(1.13))                       # => inf
print(t_termico(1.45) < 3600)                # => True
print(1 < t_termico(2.55) < 60)              # => True
print(round(t_termico(2.55), 1))             # => 30.1
print(round(t_termico(5), 2))                # => 7.0
```

El argumento `previo` responde a una pregunta práctica: ¿qué pasa si el circuito ya llevaba carga? Un bimetal caliente tiene menos camino hasta el disparo, así que dispara antes. Las curvas de los catálogos son **en frío**; con el circuito al 80 % durante horas, la misma sobrecarga dispara en algo más de la mitad de tiempo:

```python
print(round(t_termico(1.45) / 60, 1))                # => 2.7
print(round(t_termico(1.45, previo=0.8) / 60, 2))    # => 2.11
print(round(t_termico(2.55, previo=0.8), 1))         # => 19.7
```

Dos consecuencias que conviene recordar. Primera, el **1,45** de la tabla es la cifra que importa para el cable: es la `I2` que el capítulo 16 compara con 1,45 veces la intensidad admisible del conductor, y la razón de que un automático de la UNE-EN 60898-1 pueda tener la misma corriente nominal que el cable que protege. Segunda, el bimetal **mide temperatura**, también la del cuadro: si el cuadro está a 45 °C en lugar de 30 °C, el automático dispara antes (el fabricante da un factor de corrección con la temperatura), y si se montan muchos juntos y cargados, se calientan entre sí. Es la versión del cuadro de los factores de agrupamiento del capítulo 6.

## El disparador magnético y la elección de la curva

El disparador magnético es una bobina de pocas espiras, en serie con el circuito, con un núcleo móvil (el percutor) retenido por un muelle. La fuerza sobre el núcleo crece con el cuadrado de la corriente (capítulo 3 de *Máquinas eléctricas y accionamientos*), así que hay un valor por encima del cual el núcleo vence al muelle y golpea la cerradura, y además empuja directamente el contacto móvil para separarlo cuanto antes. La respuesta tarda unos pocos milisegundos y no tiene retardo intencionado: por eso esta parte de la curva se dibuja como un escalón casi vertical.

Ese umbral no es un número exacto, sino una franja, y la franja es lo que distingue las **curvas**. La Guía Técnica de la ITC-BT-22 recoge las tres de la UNE-EN 60898-1, con el umbral magnético `Im` en múltiplos de la corriente asignada:

| Curva | Umbral magnético | Uso que le da la Guía |
|---|---|---|
| B | de 3 a 5·In | circuitos sin transitorios (resistivos, cables largos) |
| C | de 5 a 10·In | carga mixta, el uso doméstico y análogo habitual |
| D | de 10 a 20·In | transitorios importantes: arranque de motores, transformadores |

Leído con cuidado: por debajo del límite inferior, el automático **no** puede disparar en menos de 0,1 s; por encima del superior, **tiene** que disparar en menos de 0,1 s; entre los dos, puede hacer cualquiera de las dos cosas. La figura dibuja las tres bandas para un automático de 16 A, con el bimetal del libro a los dos lados de la tolerancia.

![Gráfica tiempo-corriente en escala doble logarítmica: corriente de 10 A a 1000 A en el eje horizontal y tiempo de 0,005 s a 10 000 s en el vertical. Tres bandas sombreadas, una por curva de un automático de 16 A, comparten el tramo térmico: arranca en vertical algo por encima de 16 A, baja como una curva de tiempo inverso, queda por debajo de la marca de 1,45 In (23 A, disparo antes de una hora) y cruza el segmento de 2,55 In (41 A, entre 1 y 60 s). Cada banda cae después en vertical hasta el suelo de la gráfica en su franja magnética: la B entre 48 y 80 A, la C entre 80 y 160 A y la D entre 160 y 320 A. Una línea vertical discontinua marca 1,13 In (18 A), por debajo de la cual no dispara en una hora.](figures/15-trip-bands.svg "Las bandas de disparo de las curvas B, C y D para In = 16 A, con el bimetal del libro")

La curva se elige mirando dos cosas, una por cada lado de la franja. Por arriba, que la **corriente de arranque** del receptor no llegue al umbral bajo, o el automático saltará al encender. Por abajo, que la **corriente de cortocircuito mínima** al final del circuito supere el umbral alto, o el magnético no actuará y la falta la tendrá que despejar el bimetal en segundos (es la condición `Icc mín > Im` del capítulo 16). Una curva D tolera arranques bruscos, pero exige mucha más corriente de falta al final de la línea.

Un ejemplo con el motor de inducción de referencia de *Máquinas eléctricas y accionamientos* (400 V en estrella, 4 kW; el circuito equivalente de su capítulo 13): en arranque directo, con el deslizamiento a 1, su corriente de arranque es 46,3 A. Pero el disparador magnético responde al valor **instantáneo**, y al conectar un circuito inductivo la primera cresta lleva una componente continua, la misma del cortocircuito del capítulo 16 de *Sistemas eléctricos de potencia*: hasta `κ·√2` veces el valor eficaz, con el `κ` de la IEC 60909 sacado de la relación X/R del motor parado.

```python
U0 = 400 / math.sqrt(3)                       # V, fase-neutro (el motor va en estrella)
R1, R2, X1, X2, XM = 1.4, 1.1, 2.2, 2.2, 75.0  # Ω, motor de referencia de Máquinas
rotor = complex(R2, X2)                       # con s = 1, R2'/s = R2'
z_arranque = complex(R1, X1) + 1j * XM * rotor / (1j * XM + rotor)
i_arranque = U0 / abs(z_arranque)
x_r = z_arranque.imag / z_arranque.real
kappa = 1.02 + 0.98 * math.exp(-3 / x_r)      # IEC 60909
i_cresta = kappa * math.sqrt(2) * i_arranque
print(round(i_arranque, 1))                   # => 46.3
print(round(x_r, 2), round(kappa, 3))         # => 1.79 1.203
print(round(i_cresta, 1))                     # => 78.7
print(round(i_cresta / math.sqrt(2), 1))      # => 55.7
```

La cresta equivale a unos 56 A eficaces. Un automático C10 tiene la franja magnética entre 50 y 100 A: el arranque cae dentro, así que puede saltar unas veces sí y otras no, según el instante de la onda en que se cierre el contactor. Un C16 (80–160 A) o un D10 (100–200 A) no saltan. El capítulo 20 resuelve el motor de verdad: con un guardamotor, que separa la protección contra sobrecarga (ajustada a la corriente del motor, 7,32 A) de la de cortocircuito. Lo mismo pasa con fuentes conmutadas y drivers de LED, cuyo condensador de entrada pide en el encendido picos de decenas de amperios durante unos cientos de microsegundos: un circuito con muchas luminarias LED en un C10 puede saltar al encender todas a la vez (capítulo 21).

## Cortar un cortocircuito: los contactos, el arco y la cámara

Cuando el percutor golpea, los contactos empiezan a separarse en menos de un milisegundo. La corriente no se detiene: el gas entre los contactos se ioniza y forma un **arco**, una columna de plasma a miles de grados que conduce con una caída de tensión de unas decenas de voltios. El trabajo del automático es subir esa tensión de arco. Lo hace con una **cámara de corte** de placas metálicas paralelas (la «cámara de apagado»): el campo magnético del propio arco y su calor lo empujan por unos cuernos hacia las placas, donde se parte en una serie de arcos cortos. Cada arco corto tiene una caída casi fija en sus extremos (unos 20 a 30 V por par de placas), así que con diez o quince placas la tensión total del arco sube a varios cientos de voltios, a la vez que el arco se alarga y se enfría.

En corriente alterna, un arco se apaga solo en el paso por cero de la corriente si el medio se recupera antes de que vuelva la tensión. Los automáticos antiguos de gran tamaño trabajaban así, esperando al cero natural. Los modulares modernos son **limitadores**: la tensión de arco crece tan deprisa que supera a la de la red antes de que la corriente llegue a su cresta, y entonces la corriente no puede seguir subiendo y cae a cero en el primer semiciclo. La explicación es la ecuación de la malla, con la inductancia `L` y la resistencia `R` del bucle de falta y la tensión del arco `u_arco` restando:

```text
L · di/dt = u_red(t) − R·i − u_arco(t)
```

Mientras `u_arco` sea menor que la tensión de la red, la corriente sigue subiendo, aunque más despacio; en cuanto la supera, `di/dt` cambia de signo. La corriente presunta (la que circularía si el automático fuera un trozo de cable) es la del capítulo 8; la que pasa de verdad es mucho menor y dura menos de un semiciclo. Eso protege al cable, a las barras y al propio automático, y es la base de la selectividad energética y de la filiación del capítulo 17.

![Gráfica de corriente frente al tiempo en los primeros 10 ms de un cortocircuito de 6 kA eficaces presuntos a 230 V, con X/R igual a 1, que empieza en el pico de la tensión. La curva presunta, en gris discontinuo, sube hasta unos 6,3 kA de cresta y sigue como una senoide con una pequeña componente continua. La curva del automático de juguete, en azul continuo, sigue a la presunta hasta 1 ms, cuando los contactos se separan; con la tensión de arco subiendo a 500 V en 1 ms, la corriente llega a unos 3,7 kA de cresta y cae a cero hacia los 2,7 ms. Los rótulos dan los I²t: unos 178 000 A²s de la presunta en medio periodo y unos 16 800 A²s de la limitada.](figures/15-current-limiting.svg "Un automático limitador corta antes de la primera cresta: la corriente y el I²t que deja pasar son mucho menores que los presuntos")

La figura sale de un automático de juguete con números verosímiles: los contactos se separan 1 ms después de empezar la falta (unos 0,5 ms detectando y otros tantos de mecánica) y la tensión de arco sube linealmente a 500 V en otro milisegundo. Lo simulas tú en la sección «Con el ordenador».

## El poder de corte

Que un automático limite no significa que pueda con cualquier corriente. El **poder de corte** es la corriente de cortocircuito presunta más alta que el aparato corta sin destruirse, a su tensión asignada. La ITC-BT-22 lo dice así: en el origen de todo circuito habrá una protección «cuya capacidad de corte estará de acuerdo con la intensidad de cortocircuito que pueda presentarse en el punto de su conexión». Y la ITC-BT-17 fija un mínimo para el interruptor general automático de cualquier instalación: **4.500 A**.

En los automáticos modulares (UNE-EN 60898-1) el poder de corte se llama `Icn` y es el número en un recuadro de la inscripción («6000»). Los valores normalizados son 1.500, 3.000, 4.500, 6.000, 10.000, 15.000, 20.000 y 25.000 A. La norma define también un **poder de corte de servicio** `Ics`, que no se marca: después de cortar `Ics` tres veces (una abriendo, dos cerrando sobre la falta), el aparato tiene que seguir sirviendo; después de cortar `Icn` solo se exige que no haya provocado un incendio ni dejado el circuito cerrado. Según la guía de BEAMA, la relación es fija:

| Icn | Ics |
|---|---|
| hasta 6.000 A | igual a Icn |
| de 6.000 a 10.000 A | 0,75·Icn, y al menos 6.000 A |
| más de 10.000 A | 0,5·Icn, y al menos 7.500 A |

La Guía de la ITC-BT-22 pide `Icn` mayor que la corriente de cortocircuito máxima prevista en el punto de instalación, que es la **trifásica** en ese punto (capítulo 8). En un cuadro monofásico de vivienda, la mayor es la fase-neutro. Para la vivienda de referencia, el capítulo 8 calcula 3,40 kA fase-neutro máxima en la caja de protección y medida, y algo menos en el cuadro tras la derivación individual:

```python
ICS_SOBRE_ICN = ((6000, 1.0, 0), (10000, 0.75, 6000), (math.inf, 0.5, 7500))


def ics(icn):
    """Poder de corte de servicio (A) de un modular de la UNE-EN 60898-1."""
    for tope, factor, minimo in ICS_SOBRE_ICN:
        if icn <= tope:
            return round(max(factor * icn, minimo))


icc_max = 3400                                  # A, fase-neutro en la CPM (capítulo 8)
for icn in (4500, 6000, 10000):
    print(icn, ics(icn), icn >= icc_max)
```

```text
4500 4500 True
6000 6000 True
10000 7500.0 True
```

Los tres valen en ese punto; el de 4,5 kA lo justo para el mínimo del REBT. En el local comercial del capítulo 19, alimentado en trifásico desde la misma red, la corriente en el cuadro general pasa de 5 kA y un aparato de 4,5 kA ya no sirve por sí solo, salvo que otro aguas arriba lo acompañe (la **filiación** del capítulo 17, que la Guía de la ITC-BT-22 admite con el nombre de protección «serie o de acompañamiento»).

## La energía que deja pasar: I²t y la clase de limitación

Para el cable, lo que importa de un cortocircuito no es la corriente de cresta sino el calor, y el calor de un cortocircuito corto es `R·∫i²·dt`: la integral `I²t`, en A²s, que el fabricante llama **energía específica pasante** aunque sean amperios al cuadrado por segundo. El capítulo 16 la compara con lo que aguanta el conductor, `k²·S²`. Un automático limitador deja pasar una fracción pequeña de la `I²t` presunta, y la UNE-EN 60898-1 lo clasifica por eso: en su anexo ZA (europeo), los automáticos B y C de hasta 63 A se dividen en las **clases de limitación de energía** 1 y 3, y la clase 3, la más limitadora, se marca debajo del poder de corte (el «3» de «C16 6000 3»). La guía de BEAMA reproduce los límites de la clase 3:

| Poder de corte (A) | B, In ≤ 16 A | B, 20–32 A | B, 40 A | B, 50–63 A | C, In ≤ 16 A | C, 20–32 A | C, 40 A | C, 50–63 A |
|---|---|---|---|---|---|---|---|---|
| 3.000 | 15.000 | 18.000 | 21.600 | 28.000 | 17.000 | 20.000 | 24.000 | 30.000 |
| 4.500 | 25.000 | 32.000 | 38.400 | 48.000 | 28.000 | 37.000 | 45.000 | 55.000 |
| 6.000 | 35.000 | 45.000 | 54.000 | 65.000 | 40.000 | 52.000 | 63.000 | 75.000 |
| 10.000 | 70.000 | 90.000 | 108.000 | 135.000 | 80.000 | 100.000 | 120.000 | 145.000 |

Los valores son el máximo admitido, en A²s, cortando una corriente presunta igual al poder de corte; los fabricantes publican curvas de `I²t` real por debajo de ellos. La clase 1 no tiene límite. Las curvas D quedan fuera de la clasificación: para ellas hay que ir a los datos del fabricante.

Un adelanto del capítulo 16: un conductor de cobre aislado con PVC de 1,5 mm² aguanta `k²·S² = 115²·1,5²` A²s (el `k` de la tabla de la Guía de la ITC-BT-22) antes de llegar a su temperatura límite de cortocircuito.

```python
k_pvc_cu = 115
for s in (1.5, 2.5):
    print(s, round(k_pvc_cu**2 * s**2))
```

```text
1.5 29756
2.5 82656
```

Con la tabla de la clase 3, un C10 de 6 kA puede dejar pasar hasta 40.000 A²s cortando 6 kA, más que los 29.756 A²s del cable de 1,5 mm². Con 4,5 kA, el límite baja a 28.000 A²s y el cable queda protegido por la marca de la clase sin mirar nada más. Las cifras reales del fabricante suelen quedar bastante por debajo; el capítulo 16 explica cómo se comprueba de verdad.

## Automáticos de caja moldeada: la UNE-EN 60947-2

Por encima de 63 A (o de 125 A, según la serie) y en los cuadros generales de instalaciones grandes, el automático modular deja paso al de **caja moldeada** (y, por encima de unos 1.600 A, al **de bastidor abierto**). Se rigen por otra norma, la UNE-EN 60947-2, escrita para personal cualificado, y eso se nota en cuatro diferencias:

- **Disparadores regulables.** En lugar de una curva fija, tienen ajustes: la corriente de sobrecarga `Ir` (por ejemplo, de 0,4 a 1 veces la nominal del aparato), el umbral de cortocircuito instantáneo `Ii` y, en los de relé electrónico, un escalón de **corto retardo** `Isd` con su tiempo `tsd`. La Guía de la ITC-BT-22 lo tiene en cuenta: en los regulables, la `In` de la condición del cable es el valor ajustado.
- **Otra `I2`.** La corriente convencional de disparo de la UNE-EN 60947-2 es 1,30·In, no 1,45·In (Guía de la ITC-BT-22). Para el cable, un aparato de caja moldeada protege algo mejor que un modular de la misma corriente.
- **Dos poderes de corte.** El **último**, `Icu`, es el que corta una vez (ensayo «O – t – CO»), y el **de servicio**, `Ics`, el que corta y sigue sirviendo (ensayo «O – t – CO – t – CO»), que se da como porcentaje de `Icu` y es al menos el 25 % (BEAMA). La Guía admite elegirlos por cualquiera de los dos: lo habitual es `Icu` mayor que la corriente máxima prevista; para circuitos críticos, `Ics`.
- **Categoría de selectividad.** Un aparato de **categoría A** no tiene retardo intencionado en cortocircuito; uno de **categoría B** puede aguantar una corriente de cortocircuito durante un tiempo corto (0,05 a 1 s) sin disparar ni dañarse, y declara esa **corriente admisible de corta duración** `Icw`. Es lo que permite la selectividad cronométrica del capítulo 17: el aparato de aguas arriba espera a que despeje el de aguas abajo.

En la práctica de un local o una pequeña industria, la frontera entre las dos normas tiene otra consecuencia: muchos modulares se certifican con las dos, y su poder de corte según la UNE-EN 60947-2 (`Icu` a 400 V) no coincide con el `Icn` de la UNE-EN 60898-1. Cuando compares un catálogo con un cálculo, comprueba de qué norma es la cifra.

## Con el ordenador

Simula el automático limitador de la figura: un bucle de falta de 230 V con una impedancia que da 6 kA presuntos (con X/R = 1), la falta empezando en el pico de la tensión y un arco que no existe hasta 1 ms, sube a 500 V en 1 ms y se opone siempre a la corriente. El `tanh(i)` hace de interruptor suave: con corriente apreciable vale ±1 y, cuando la corriente pasa por cero y la red ya no llega a 500 V, la deja en pocos miliamperios, como un arco apagado. Mide la cresta, el `I²t` de los primeros 10 ms y el instante en que la corriente baja de 1 A:

```spice
Automatico limitador frente a un cortocircuito presunto de 6 kA
* Red de 230 V eficaces que empieza en su pico (fase 90) y bucle con X/R = 1
Vred red 0 SIN(0 325.27 50 0 0 90)
Rcc red a 27.105m
Lcc a b 86.28u
Vmed b c 0
* Arco: nada hasta 1 ms, sube a 500 V en 1 ms y se opone a la corriente
Barco c 0 V = 500*min(1, max(0, (time-1m)/1m))*tanh(i(Vmed))
.control
tran 1u 10m 0 1u uic
meas tran ipico max i(Vmed)
let i2 = i(Vmed)*i(Vmed)
meas tran i2t integ i2 from=0 to=10m
meas tran tcorte when i(Vmed)=1 fall=1
print ipico  $ => 3,67 kA
print i2t  $ => 16,8 kA ±1 %
print tcorte  $ => 2,75 ms
.endc
.end
```

El `uic` es importante: sin él, ngspice calcula antes un punto de trabajo en continua con la fuente en su pico y la bobina en cortocircuito, y arranca con 12 kA de corriente que no existen. Para comparar, la misma falta sin automático (la presunta):

```spice
Cortocircuito presunto de 6 kA sin automatico
Vred red 0 SIN(0 325.27 50 0 0 90)
Rcc red a 27.105m
Lcc a b 86.28u
Vmed b 0 0
.control
tran 1u 10m 0 1u uic
meas tran imax max i(Vmed)
meas tran imin min i(Vmed)
let i2 = i(Vmed)*i(Vmed)
meas tran i2t integ i2 from=0 to=10m
let cresta = max(abs(imax), abs(imin))
print cresta  $ => 6,26 kA
print i2t  $ => 178 kA ±1 %
.endc
.end
```

El automático de juguete deja pasar unos 16.800 A²s de los 178.000 presuntos de medio periodo, menos de una décima parte, y una cresta de 3,7 kA en lugar de 6,3 kA. La clase 3 de un C16 de 6 kA admite hasta 40.000 A²s: el juguete la cumpliría con holgura. Prueba a retrasar la separación de los contactos a 2 ms o a dejar el arco en 300 V (por debajo de la cresta de la red): con el segundo cambio la corriente ya no cae a cero en el primer semiciclo y el aparato deja de limitar; eso es lo que hace un automático antiguo «de corte en el cero».

## Avería

Un estudio sobre papel. En el local comercial de referencia (capítulo 19), el extractor M1 lleva el motor de 4 kW de *Máquinas eléctricas y accionamientos*, con arranque directo, y en la memoria técnica que prepara un ayudante (generada con una hoja de cálculo y revisada a medias) figura así: línea trifásica de cobre de 2,5 mm² y 18 m desde el cuadro secundario, protegida por un automático **C10** de 6 kA, «porque la corriente del motor es 7,32 A y el automático tiene que estar por encima». El encargado cuenta que, durante la prueba, el extractor arrancó bien cuatro veces y a la quinta saltó el automático, sin ningún defecto en el motor.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

No hay avería: el automático hace lo que su curva dice. La sección del disparador magnético calcula que la primera cresta del arranque directo del motor de referencia llega a 78,7 A (κ = 1,203 con X/R = 1,79), el equivalente de unos 56 A eficaces. La franja magnética de un C10 va de 50 a 100 A: dentro de ella, el aparato puede disparar o no, y lo hace según el instante de la onda en que el contactor cierra cada fase (de eso depende la componente continua). Por eso unas veces arranca y otras salta.

La solución no es «subir el automático» a ciegas. Un C16 o un D10 dejan el arranque fuera de su franja, pero entonces el bimetal ya no protege al motor (que se quema a 1,2 veces su corriente nominal mucho antes de que un aparato de 16 A dispare) y hay que comprobar que la corriente de cortocircuito mínima al final de la línea supera el umbral alto (160 A con C16, 200 A con D10; capítulo 16). La solución habitual es la del capítulo 20: un guardamotor, con su relé térmico ajustado a la corriente del motor y un magnético alto pensado para arranques, o un automático magnético más un relé térmico. Y la memoria tiene que decirlo; corregirla, o cambiar la protección del cuadro, es trabajo de la empresa instaladora.
</details>

## Resumen

- El automático magnetotérmico tiene dos disparadores sobre una misma cerradura de disparo libre: un bimetal, lento y de tiempo inverso, que imita el calentamiento del cable, y una bobina magnética, que dispara sin retardo por encima de un umbral.
- El bimetal se comporta como un cuerpo de primer orden: `t = τ·ln(m²/(m² − k²))`, con asíntota en `k·In` e `I²t` casi constante lejos de ella. La norma exige no disparar a 1,13·In en una hora, disparar a 1,45·In antes de una hora y a 2,55·In entre 1 y 60 s, siempre en frío y a 30 °C.
- Las curvas B, C y D de la UNE-EN 60898-1 difieren en la franja del magnético: 3–5, 5–10 y 10–20 veces In. Se elige para que el arranque del receptor quede por debajo y la falta mínima del circuito por encima.
- El corte lo hace la cámara de placas que trocea el arco y sube su tensión; si la tensión de arco supera pronto a la de la red, el automático limita: corta antes de la primera cresta y deja pasar una fracción pequeña de la `I²t` presunta.
- El poder de corte (`Icn` en la UNE-EN 60898-1, `Icu` e `Ics` en la UNE-EN 60947-2) tiene que superar la corriente de cortocircuito máxima del punto; el IGA, al menos 4.500 A (ITC-BT-17). La clase de limitación 3 acota la `I²t` que pasa.
- Los automáticos de caja moldeada tienen disparadores regulables, `I2 = 1,30·In` y, los de categoría B, un retardo de cortocircuito con su `Icw`, que es la base de la selectividad cronométrica.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con el bimetal del libro (k = 1,30, τ = 100 s), ¿cuánto tarda en disparar un automático de 16 A con 32 A, en frío y después de horas con 12 A? ¿Por qué la diferencia importa en un cuadro de un local en verano?</summary>

32 A son 2 veces In; 12 A, 0,75 veces:

```python
print(round(t_termico(2.0), 1))                  # => 54.9
print(round(t_termico(2.0, previo=0.75), 1))     # => 39.7
```

En frío tarda unos 55 s; con el circuito ya caliente, unos 40 s, un 28 % menos, porque el bimetal arranca más cerca de su temperatura de disparo. En un cuadro a 40 °C pasa algo parecido aunque el circuito vaya poco cargado: el bimetal no distingue el calor del cuadro del de la corriente. Por eso los catálogos dan factores de corrección con la temperatura ambiente, y en un cuadro cerrado y lleno, al sol o junto a una máquina, los automáticos «saltan antes» sin que haya ninguna avería. No es un fallo de la protección: el cable que comparte esa temperatura también aguanta menos.
</details>

<details class="ej" markdown="1">
<summary>2. Un circuito de iluminación con 30 luminarias LED de 40 W tiene un C10. El fabricante del driver declara un pico de arranque de 25 A durante 200 µs por luminaria. ¿Puede saltar el automático al encender? ¿Qué te dice la curva y qué no te dice?</summary>

Si todas encienden en el mismo instante, el pico sería 30·25 = 750 A, muy por encima de la franja magnética del C10 (50–100 A en valor eficaz, del orden de 71–141 A de cresta). Puede saltar:

```python
luminarias, pico = 30, 25.0
total = luminarias * pico
print(total, total > 10 * 10 * math.sqrt(2))     # => 750.0 True
```

Lo que la curva no dice es cómo responde el magnético a un impulso de 200 µs: las franjas de la norma se ensayan con corriente alterna de 50 Hz, y un pulso muy corto puede no tener energía suficiente para mover el percutor. Por eso los fabricantes de drivers publican cuántas luminarias admite cada automático (por ejemplo, «n por cada B16 o C16»), y esa tabla, no la cuenta de arriba, es la que vale. Las soluciones son repartir las luminarias en más circuitos, usar limitadores de corriente de arranque o elegir otra curva comprobando la falta mínima (capítulos 16 y 21).
</details>

<details class="ej" markdown="1">
<summary>3. Una hoja de cálculo generada con IA propone para el cuadro general de un local comercial, donde el capítulo 8 da 4,9 kA trifásicos, automáticos modulares «de 4,5 kA, que es lo que pide el REBT». ¿Qué está mal y qué preguntas harías?</summary>

Mezcla dos cosas. Los 4.500 A de la ITC-BT-17 son un **mínimo** para el IGA, no un valor que valga siempre: la ITC-BT-22 y su Guía exigen que el poder de corte supere la corriente de cortocircuito máxima **en el punto de instalación**. Con 4,9 kA, un aparato de 4,5 kA no la corta con garantía y puede destruirse.

Las preguntas: ¿la cifra de 4,5 kA es `Icn` (UNE-EN 60898-1) o `Icu` (UNE-EN 60947-2), y a qué tensión? ¿Hay un aparato aguas arriba con poder de corte suficiente y una tabla de filiación del fabricante que garantice esa pareja hasta 4,9 kA (capítulo 17)? ¿Se ha comprobado la `I²t` que dejan pasar contra la `k²·S²` de los cables (capítulo 16)? Sin filiación documentada, la respuesta es elegir aparatos de 6 kA o 10 kA (con su `Ics` de 6 o 7,5 kA), que en modulares cuesta muy poco más. Y si la hoja no dice de dónde salen los 4,9 kA, la primera pregunta es esa: el capítulo 8 enseña que el valor depende de la red, la acometida y la derivación individual, no de una cifra típica.
</details>
