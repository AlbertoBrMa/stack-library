# Exponencial, logaritmo y trigonometría

Tres familias de funciones explican casi todo lo que cambia en un circuito. La **exponencial** describe lo que crece o decrece en proporción a lo que hay: la carga que le queda a un condensador, la temperatura de un disipador que se enfría, la corriente de un diodo. El **logaritmo**, su inversa, mide en órdenes de magnitud y está detrás de los decibelios, de las escalas de los diagramas de Bode y del coste de una búsqueda binaria. El **seno** y el **coseno** describen todo lo que gira u oscila: la tensión de la red, una señal de audio, la posición de un motor.

En el capítulo 1 usaste e^(−t) sin saber qué era. Al terminar este sabrás de dónde sale el número e y por qué es la base «natural», por qué la carga de un condensador va justo así, cómo despejar un tiempo con un logaritmo, qué son los radianes y por qué el cálculo los exige, y las identidades trigonométricas que el resto del libro da por sabidas. Todo con la misma regla de siempre: primero los números, después la fórmula.

## Crecer en proporción a lo que hay

Vuelve al condensador del capítulo 1, ahora descargándose: cargado a 5 V, se conecta a una resistencia de 10 kΩ y nada más. La corriente que sale es v/R, y cuanta más tensión tiene, más deprisa se vacía. Como la corriente es C por el ritmo de cambio de la tensión, el ritmo al que **baja** la tensión es v/(R·C) = v/τ: con τ = 1 s, **pierde cada segundo una cantidad igual a la tensión que tiene**. Con 5 V, baja a 5 V/s; con 1 V, a 1 V/s.

No hay una fórmula a la vista, pero se puede simular como en el capítulo 1: en un paso corto Δt, la tensión baja aproximadamente v·Δt/τ, así que se multiplica por (1 − Δt/τ). Repite el paso hasta llegar a 1 s:

```python
import math


def descarga_a_pasos(dt, t_final=1.0, v0=5.0, tau=1.0):
    """Tensión tras t_final segundos, quitando en cada paso la fracción dt/tau de lo que queda."""
    v = v0
    for _ in range(round(t_final / dt)):
        v *= 1 - dt / tau
    return v


for dt in (0.5, 0.1, 0.01, 0.001, 0.0001):
    print(f"dt = {dt:<7} v(1) = {descarga_a_pasos(dt):.6f} V")
```

```text
dt = 0.5     v(1) = 1.250000 V
dt = 0.1     v(1) = 1.743392 V
dt = 0.01    v(1) = 1.830162 V
dt = 0.001   v(1) = 1.838477 V
dt = 0.0001  v(1) = 1.839305 V
```

Los valores se acercan a 1,8394 V. Lo que hace el bucle es multiplicar 5 por (1 − 1/n) n veces, con n = 1/Δt pasos: el resultado es 5·(1 − 1/n)ⁿ, y lo que interesa es a qué número tiende (1 − 1/n)ⁿ cuando n crece. Aquí tiende a 0,36788, la fracción de la tensión que queda tras una constante de tiempo.

Esta forma de cambiar, **un ritmo proporcional a lo que hay**, es la más corriente de la naturaleza: un condensador que se descarga, un disipador que se enfría (pierde calor en proporción a lo que está por encima del ambiente, capítulo 2 de *Electrónica de potencia*), una población que crece, unos intereses que se reinvierten. Cuando el ritmo es de subida en lugar de bajada, la cuenta es la misma con un signo más, (1 + 1/n)ⁿ, y de ahí sale el número más importante del cálculo.

## El número e

Un banco te paga un 100 % anual (un banco imaginario). Si te abona los intereses una vez al año, 1 € se convierte en 2 €. Si te los abona cada seis meses, al 50 % cada vez, el segundo semestre ya cobra intereses de los intereses: 1 · 1,5 · 1,5 = 2,25 €. Cada mes, al 1/12 cada vez: (1 + 1/12)¹² = 2,613 €. ¿Y si los abona cada segundo? ¿Te haces infinitamente rico?

```python
for n in (1, 2, 12, 365, 10_000, 1_000_000):
    print(f"{n:>9} abonos: {(1 + 1 / n) ** n:.10f}")
print(math.e)  # => 2.718281828459045
```

```text
        1 abonos: 2.0000000000
        2 abonos: 2.2500000000
       12 abonos: 2.6130352902
      365 abonos: 2.7145674820
    10000 abonos: 2.7181459268
  1000000 abonos: 2.7182804691
```

No: el resultado sube cada vez más despacio y se acerca a 2,718281828…, un número que se llama **e** (el nombre se lo dio Euler, que lo estudió a fondo en el siglo XVIII). Es irracional, como √2. Es el valor al que tiende (1 + 1/n)ⁿ cuando n crece sin límite, y el capítulo 4 te dará las herramientas para decir eso con precisión. La tensión que quedaba en el condensador, 0,36788, es 1/e: (1 − 1/n)ⁿ tiende a e^(−1).

Hay otra forma de calcular e, mucho más rápida, que el capítulo 18 explica: la suma 1 + 1 + 1/2 + 1/6 + 1/24 + …, donde cada término es 1 dividido entre el **factorial** de un número (k! = 1·2·3·…·k):

```python
print(sum(1 / math.factorial(k) for k in range(18)) == math.e)  # => True
```

Con 18 términos sale e con todas las cifras que caben en un `float`; con la fórmula de los abonos, un millón de ellos da solo seis cifras.

### La exponencial

Con intereses abonados de forma continua durante t años en lugar de uno, el capital se multiplica por (1 + 1/n)^(n·t), que tiende a e^t. Y con un tipo r en lugar del 100 %, por e^(r·t). La función

exp(x) = e^x

es la **exponencial** (en Python, `math.exp(x)`). Para x entero es una potencia normal, e·e·e…; para el resto de valores, sus valores salen de la suma del capítulo 18 o del límite de (1 + x/n)ⁿ, y cumplen las reglas de las potencias del capítulo 2:

- e^(a + b) = e^a · e^b, e^(a − b) = e^a / e^b, (e^a)^b = e^(a·b).
- e⁰ = 1 y e^(−x) = 1/e^x.
- e^x es siempre **positiva** y siempre **creciente**; crece sin límite hacia la derecha y se acerca a 0 hacia la izquierda sin tocarlo.

### Por qué e es la base natural

Lo que hace especial a e entre todas las bases posibles (2^x, 10^x…) es una propiedad que puedes comprobar ahora mismo con el ritmo medio del capítulo 1: **el ritmo de cambio de e^x es e^x**. En cada punto, la pendiente de la curva es igual a su altura.

```python
def ritmo(f, x, h=1e-6):
    return (f(x + h) - f(x - h)) / (2 * h)


for x in (0.0, 1.0, 2.0):
    print(x, round(ritmo(math.exp, x), 6), round(math.exp(x), 6), round(ritmo(lambda t: 2 ** t, x) / 2 ** x, 6))
print(round(math.log(2), 6))  # => 0.693147
```

```text
0.0 1.0 1.0 0.693147
1.0 2.718282 2.718282 0.693147
2.0 7.389056 7.389056 0.693147
```

Con base 2, el ritmo también es proporcional a la altura, pero con un factor 0,693147 (que resulta ser el logaritmo neperiano de 2, de la sección siguiente); con base 10, el factor sería 2,302585. Solo con base e el factor es exactamente 1. Por eso, cuando algo cambia a un ritmo proporcional a sí mismo, la solución se escribe con e sin constantes raras: el condensador, cuya tensión baja al ritmo v/τ, es v(t) = 5·e^(−t/τ). El capítulo 6 lo demuestra; el 25 resuelve ese tipo de ecuaciones.

![Gráfica de y = e^x con x de −2 a 2,2. La curva pasa por (0, 1), sube cada vez más deprisa y se acerca a cero por la izquierda sin tocarlo. En tres puntos, x = −1, x = 0 y x = 1, hay una recta tangente azul: la de x = 0 tiene pendiente 1 y corta el eje x en −1; la de x = 1, con pendiente e ≈ 2,72, corta el eje x en 0; la de x = −1, con pendiente 1/e ≈ 0,37, corta el eje x en −2. En cada punto la pendiente de la tangente es igual a la altura de la curva, y por eso cada tangente corta el eje horizontal exactamente una unidad a la izquierda de su punto.](figures/03-exp-tangents.svg "En cada punto, la pendiente de e^x es igual a su altura: cada tangente corta el eje una unidad a la izquierda")

### La constante de tiempo

Con la exponencial, la carga y la descarga del RC de referencia son:

- descarga desde 5 V: v(t) = 5·e^(−t/τ);
- carga desde 0 V: v(t) = 5·(1 − e^(−t/τ)).

La constante de tiempo τ tiene una lectura directa: en cada τ, lo que falta por recorrer se multiplica por 1/e ≈ 0,368. Tras una τ, la descarga ha bajado al 36,8 % y la carga ha llegado al 63,2 %; tras 5τ, falta menos de un 1 %, que es la regla práctica de «cargado en cinco constantes de tiempo».

```python
for n in (1, 2, 3, 5):
    queda = math.exp(-n)
    print(f"{n}τ: descarga al {queda:.1%}, carga al {1 - queda:.1%}")
```

```text
1τ: descarga al 36.8%, carga al 63.2%
2τ: descarga al 13.5%, carga al 86.5%
3τ: descarga al 5.0%, carga al 95.0%
5τ: descarga al 0.7%, carga al 99.3%
```

![Gráfica de la carga y la descarga del RC de referencia con el tiempo de 0 a 5 segundos, con marcas en cada constante de tiempo τ = 1 s. La curva azul de carga sube desde 0 hacia 5 V y en t = 1 s está en 3,16 V, el 63,2 %; la curva amarilla de descarga baja desde 5 V hacia cero y en t = 1 s está en 1,84 V, el 36,8 %. Hay guías discontinuas en esos dos puntos. Una recta discontinua gris sale de (0, 0) con la pendiente inicial de la carga, 5 V/s, y llega a 5 V justo en t = τ: si la carga siguiera al ritmo del principio, terminaría en una constante de tiempo. En t = 5 s la carga está al 99,3 %.](figures/03-rc-tau.svg "La constante de tiempo: en cada τ, lo que falta se multiplica por 1/e")

## El logaritmo

¿Cuánto tarda el condensador del RC de referencia en llegar a 4 V? Hay que despejar t en 4 = 5·(1 − e^(−t)), o sea e^(−t) = 0,2. Para despejar un exponente hace falta la función inversa de la exponencial: el **logaritmo neperiano** (o natural), ln. Por definición, ln y es el número al que hay que elevar e para obtener y:

ln y = x  significa  e^x = y

Como e^x solo da valores positivos, ln solo está definido para y > 0, y es la gráfica de e^x reflejada en la diagonal (capítulo 2). Con él, e^(−t) = 0,2 da −t = ln 0,2, y t = −ln 0,2 = ln 5 = 1,609 s. En general, el tiempo que tarda la carga en llegar a una tensión v es

t = −τ·ln(1 − v/5)

```python
def tiempo_hasta(v, tau=1.0, v_fuente=5.0):
    """Tiempo que tarda la carga del RC en llegar a v voltios."""
    return -tau * math.log(1 - v / v_fuente)


print(round(tiempo_hasta(4.0), 4), round(math.log(5), 4))  # => 1.6094 1.6094
print(round(tiempo_hasta(2.5), 4))  # => 0.6931
print(round(5 * (1 - math.exp(-tiempo_hasta(4.0))), 12))  # => 4.0
```

Llegar a la mitad tarda τ·ln 2 = 0,693 s: el **semiperiodo** de cualquier proceso exponencial (el tiempo que tarda una descarga en perder la mitad, sea cual sea el punto de partida).

Las reglas del logaritmo son las de las potencias leídas al revés. Si e^a·e^b = e^(a+b), el logaritmo de un producto es la suma de los logaritmos:

- ln(x·y) = ln x + ln y
- ln(x/y) = ln x − ln y
- ln(x^p) = p·ln x
- ln 1 = 0, ln e = 1, y ln x < 0 si 0 < x < 1.

La primera es la que hizo útiles los logaritmos durante más de tres siglos: convierte multiplicaciones en sumas, que se hacían a mano con tablas (y con reglas de cálculo, que son dos escalas logarítmicas que se deslizan).

### Otras bases

Igual que ln es la inversa de e^x, el logaritmo en base b es la inversa de b^x: log₁₀ 1000 = 3, porque 10³ = 1000; log₂ 1024 = 10. Todos son proporcionales entre sí, y cualquiera se calcula con ln:

log_b x = ln x / ln b

Python tiene `math.log` (neperiano), `math.log10`, `math.log2` y `math.log(x, b)`, que hace la división de arriba y por eso es menos exacto:

```python
print(math.log10(1000), math.log2(1024))  # => 3.0 10.0
print(math.log(1000, 10))  # => 2.9999999999999996
print(int(math.log(1000, 10)), int(math.log10(1000)))  # => 2 3
```

La tercera línea es un error real: si cuentas cifras con `int(math.log(n, 10)) + 1`, a 1000 le salen 3. Usa `math.log10` y `math.log2`, que están afinados para dar exactos los resultados enteros, o, para enteros grandes, `len(str(n))` y `n.bit_length()`.

El log₂ aparece cada vez que algo se divide por la mitad: una búsqueda binaria en un millón de elementos necesita unas log₂ 10⁶ ≈ 20 comparaciones (capítulos 2 y 9 de *Estructuras de datos y algoritmos*), y el capítulo 4 de este libro lo usa para saber cuántos pasos necesita la bisección.

## Órdenes de magnitud y escalas logarítmicas

El log₁₀ de un número dice cuántas veces hay que multiplicar 10 para llegar a él: es su **orden de magnitud**. log₁₀ 47.000 = 4,67: entre 10⁴ y 10⁵, más cerca del segundo. En electrónica se manejan a la vez picofaradios y faradios, nanoamperios y amperios, hercios y gigahercios: doce órdenes de magnitud o más. Una escala lineal no sirve para dibujar eso; una **escala logarítmica**, en la que cada potencia de diez (cada **década**) ocupa la misma distancia, sí.

Las escalas logarítmicas tienen además dos propiedades que las hacen imprescindibles, y que el libro usará muchas veces:

- **En escala semilogarítmica** (eje vertical logarítmico, horizontal lineal), una exponencial es una **recta**. Si v = 5·e^(−t/τ), entonces ln v = ln 5 − t/τ: una recta en t con pendiente −1/τ. Para saber si algo decae exponencialmente, dibújalo así.
- **En escala log-log** (los dos ejes logarítmicos), una potencia es una recta. Si y = c·x^p, entonces log y = log c + p·log x: una recta de pendiente p. Es la forma de medir **el orden de un error**: si al dividir el paso de un método entre 10 el error se divide entre 100, la recta tiene pendiente 2 (capítulos 5 y 13).

![Dos gráficas, una encima de otra, de la descarga del RC de referencia, v = 5·e^(−t), con t de 0 a 5 s. Arriba, con el eje vertical lineal de 0 a 5 V: la curva baja deprisa y se aplasta contra el eje, de modo que a partir de 3 s no se distingue nada. Abajo, la misma descarga con el eje vertical logarítmico, de 0,01 a 10 V, con una marca en cada década: es una recta que baja una década cada ln 10 ≈ 2,3 segundos, y se lee igual de bien en t = 4 s, donde vale 0,09 V, que al principio.](figures/03-log-scale.svg "La misma descarga en escala lineal y en escala semilogarítmica: la exponencial se convierte en una recta")

### Decibelios

Los **decibelios** son el logaritmo convertido en unidad. Una razón de potencias P₂/P₁ en decibelios es

10·log₁₀(P₂/P₁) dB

y, como la potencia va con el cuadrado de la tensión (P = V²/R), la misma razón expresada con tensiones es 10·log₁₀((V₂/V₁)²) = **20**·log₁₀(V₂/V₁) dB. Ese 20 frente al 10 es la regla ln(x^p) = p·ln x, y la fuente de muchos errores. *Circuitos* los usa en sus filtros (capítulo 23); aquí basta con las equivalencias que salen de las reglas del logaritmo:

```python
def db_potencia(razon):
    return 10 * math.log10(razon)


def db_tension(razon):
    return 20 * math.log10(razon)


print(round(db_potencia(2), 2), round(db_tension(2), 2))  # => 3.01 6.02
print(round(db_tension(1 / math.sqrt(2)), 2))  # => -3.01
print(round(db_potencia(1000), 1), round(db_tension(1000), 1))  # => 30.0 60.0
print(round(db_potencia(2) + db_potencia(5), 6) == round(db_potencia(10), 6))  # => True
```

Doblar la potencia son 3 dB; doblar la tensión, 6 dB. Los «−3 dB» de la frecuencia de corte de un filtro son la tensión dividida entre √2, que es la potencia a la mitad. Y como el logaritmo de un producto es la suma, **las ganancias en decibelios se suman**: un amplificador de 20 dB seguido de un cable que pierde 6 dB da 14 dB, sin multiplicar nada. Cuando la referencia es fija, la unidad lo dice: dBm son decibelios respecto a 1 mW (0 dBm = 1 mW, 30 dBm = 1 W).

## Ángulos en radianes

Hasta ahora has medido los ángulos en grados, 360 en una vuelta: un número heredado de la astronomía antigua que no tiene nada que ver con la geometría. El cálculo usa otra medida, el **radián**: el ángulo que abarca un arco de longitud igual al radio. En general, un ángulo en radianes es la longitud del arco dividida entre el radio:

θ = longitud del arco / radio

Una vuelta completa es una circunferencia, 2π·r, entre r: **2π radianes = 360°**. Media vuelta, π; un ángulo recto, π/2. Es una razón entre dos longitudes, así que no tiene unidades (se escribe «rad» solo para que se sepa que no son grados). Para pasar de unos a otros, se multiplica por π/180 o por 180/π (`math.radians` y `math.degrees`).

¿Por qué molestarse? Porque con radianes, y solo con radianes, la longitud de un arco es directamente θ·r, y de eso se deduce que **para ángulos pequeños, sin θ ≈ θ**: un arco muy corto casi no se distingue de la cuerda, cuya altura es el seno. Con grados, sale un factor π/180 en todas partes:

```python
for x in (0.5, 0.1, 0.01, 0.001):
    print(x, round(math.sin(x) / x, 8), round(math.sin(math.radians(x)) / x, 8))
```

```text
0.5 0.95885108 0.01745307
0.1 0.99833417 0.01745328
0.01 0.99998333 0.01745329
0.001 0.99999983 0.01745329
```

Con el ángulo en radianes, sin x/x se acerca a 1: el seno de un ángulo pequeño es casi el propio ángulo. Con grados, se acerca a π/180 = 0,01745. Esa razón sin x/x es exactamente el primer límite del capítulo 4, y su consecuencia es que **la derivada del seno es el coseno** (capítulo 6) solo si x va en radianes. Todas las funciones de `math` trabajan en radianes.

## Seno y coseno como movimiento circular

En la ESO, el seno y el coseno se definían con un triángulo rectángulo: el seno es el cateto opuesto entre la hipotenusa; el coseno, el contiguo entre la hipotenusa. Esa definición solo sirve para ángulos entre 0 y 90°. La del cálculo es más general y más útil: toma la **circunferencia de radio 1** centrada en el origen y recorre un ángulo θ desde el eje x, en sentido contrario a las agujas del reloj. El punto al que llegas tiene coordenadas

(cos θ, sin θ)

(En los libros de texto de España el seno se escribe sen; este libro escribe sin, como Python y casi toda la literatura técnica. Son lo mismo.) El coseno es la sombra horizontal del punto y el seno la vertical. Para ángulos agudos coincide con el triángulo (la hipotenusa es el radio, 1), y para el resto sigue funcionando: con θ = π (media vuelta) el punto está en (−1, 0), así que cos π = −1 y sin π = 0; con un ángulo negativo, se gira en el sentido de las agujas del reloj.

Ahora haz que el punto **gire** a velocidad constante, ω radianes por segundo. En el instante t, el ángulo es ω·t, y la altura del punto es sin(ω·t). Al dibujar esa altura frente al tiempo sale la **senoidal**, la onda que describe la tensión de la red, el sonido de un diapasón y la fuerza electromotriz de un alternador (que es literalmente una espira que gira, capítulo 17 de *Máquinas eléctricas y accionamientos*).

![A la izquierda, la circunferencia de radio 1 con sus ejes. Un radio azul forma un ángulo θ de 1 radián con el eje x y termina en el punto (cos θ, sin θ); desde el punto bajan guías discontinuas a los dos ejes: el segmento horizontal amarillo sobre el eje x mide cos θ y el vertical azul mide sin θ. Un arco pequeño marca el ángulo θ junto al centro. A la derecha, sobre un eje de ángulos de 0 a 2π, la curva del seno: empieza en 0, sube hasta 1 en π/2, vuelve a 0 en π, baja hasta −1 en 3π/2 y vuelve a 0 en 2π. Una línea horizontal discontinua lleva la altura del punto de la circunferencia hasta el punto de la curva del seno en θ = 1, a la misma altura.](figures/03-unit-circle-sine.svg "El seno es la altura de un punto que gira en la circunferencia de radio 1; al girar, dibuja la senoidal")

La senoidal de referencia del libro, la tensión de la red, es v(t) = 325·sin(2π·50·t) V:

- **Amplitud** (o valor de pico): 325 V, el radio de la circunferencia.
- **Frecuencia**: f = 50 Hz, 50 vueltas por segundo. La **velocidad angular** es ω = 2π·f = 314,16 rad/s.
- **Periodo**: T = 1/f = 20 ms, lo que tarda una vuelta.
- **Fase**: si la onda no empieza en cero, se escribe sin(ω·t + φ); φ es el ángulo que lleva de adelanto. Los 230 V que se citan son su valor eficaz, 325/√2, que el capítulo 14 deduce con una integral.

```python
A, F = 325.0, 50.0
W = 2 * math.pi * F
red = lambda t: A * math.sin(W * t)
print(round(W, 2), 1 / F)  # => 314.16 0.02
print([round(red(t), 1) + 0.0 for t in (0, 0.005, 0.01, 0.015, 0.02)])  # => [0.0, 325.0, 0.0, -325.0, 0.0]
print(round(red(0.0025), 1), round(A / math.sqrt(2), 1))  # => 229.8 229.8
```

La última línea es una casualidad con explicación: a un octavo de periodo (2,5 ms, un ángulo de π/4) el seno vale √2/2 = 1/√2, así que la tensión instantánea coincide con el valor eficaz. El `+ 0.0` de la línea anterior convierte el −0.0 que da la coma flotante en un 0.0 limpio.

### Los valores que hay que saber

Los senos y cosenos de unos pocos ángulos salen de dos triángulos, y conviene saberlos de memoria porque aparecen en todas partes (π/4 = 45° en el ejemplo de arriba; π/3 = 60° en la trifásica):

- **π/4 (45°)**: la diagonal de un cuadrado de lado a mide a·√2, y el ángulo con el lado es de 45°. sin(π/4) = cos(π/4) = a/(a·√2) = √2/2 ≈ 0,7071.
- **π/6 (30°) y π/3 (60°)**: parte un triángulo equilátero de lado 2 por la mitad. Queda un triángulo rectángulo con hipotenusa 2, un cateto de 1 y otro de √(4 − 1) = √3, con ángulos de 30° y 60°. sin(π/6) = 1/2, cos(π/6) = √3/2 ≈ 0,8660, y al revés para π/3.

```python
print(math.isclose(math.sin(math.pi / 4), math.sqrt(2) / 2))  # => True
print(math.isclose(math.sin(math.pi / 6), 0.5), math.isclose(math.cos(math.pi / 6), math.sqrt(3) / 2))  # => True True
```

La **tangente** es tan θ = sin θ / cos θ: la pendiente del radio que forma el ángulo θ (subida entre avance). No está definida donde cos θ = 0, en π/2 y sus múltiplos impares, donde el radio es vertical.

## Las identidades que se usarán

Una **identidad** es una igualdad que se cumple para cualquier valor de las variables. Las trigonométricas sirven para transformar una expresión en otra más fácil de derivar, de integrar o de interpretar. Estas son las que usa el libro:

1. **Pitágoras**: sin²θ + cos²θ = 1. El punto (cos θ, sin θ) está en la circunferencia de radio 1, y su distancia al origen al cuadrado es 1. (sin²θ significa (sin θ)².)
2. **Simetrías**: sin(−θ) = −sin θ (el seno es impar) y cos(−θ) = cos θ (el coseno es par): girar hacia abajo cambia el signo de la altura y no el de la sombra horizontal. Y cos θ = sin(θ + π/2): el coseno es el seno adelantado un cuarto de vuelta.
3. **Suma de ángulos**: sin(a + b) = sin a·cos b + cos a·sin b, y cos(a + b) = cos a·cos b − sin a·sin b. La demostración más corta usa los números complejos y la fórmula de Euler, y la verás en el capítulo 19, donde estas dos fórmulas salen de multiplicar dos números complejos; aquí, compruébala con números.
4. **Ángulo doble** (caso a = b de la anterior): sin 2θ = 2·sin θ·cos θ y cos 2θ = cos²θ − sin²θ = 1 − 2·sin²θ.
5. **El cuadrado del seno y del coseno**: despejando en la anterior, sin²θ = (1 − cos 2θ)/2 y cos²θ = (1 + cos 2θ)/2. Dice que el cuadrado de una senoidal es una constante, 1/2, más una senoidal del doble de frecuencia, y por eso su media es 1/2: de ahí sale el √2 del valor eficaz (capítulo 14) y la potencia media en alterna (capítulo 24 de *Circuitos*).
6. **Producto a suma**: sin a·sin b = (cos(a − b) − cos(a + b))/2. Al multiplicar dos senoidales de frecuencias f₁ y f₂ salen senoidales de f₁ − f₂ y f₁ + f₂: es el principio de un mezclador de radio y la cuenta que hay detrás de las series de Fourier (capítulo 4 de *Señales y control*).

Con ángulos al azar, ninguna identidad debería fallar más allá del redondeo:

```python
import random

azar = random.Random(2026)
angulos = [(azar.uniform(-10, 10), azar.uniform(-10, 10)) for _ in range(10_000)]
identidades = {
    "pitágoras": lambda a, b: math.sin(a) ** 2 + math.cos(a) ** 2 - 1,
    "suma": lambda a, b: math.sin(a + b) - (math.sin(a) * math.cos(b) + math.cos(a) * math.sin(b)),
    "cuadrado": lambda a, b: math.sin(a) ** 2 - (1 - math.cos(2 * a)) / 2,
    "producto": lambda a, b: math.sin(a) * math.sin(b) - (math.cos(a - b) - math.cos(a + b)) / 2,
}
for nombre, diferencia in identidades.items():
    print(nombre, max(abs(diferencia(a, b)) for a, b in angulos) < 1e-14)
```

```text
pitágoras True
suma True
cuadrado True
producto True
```

Diez mil comprobaciones no demuestran nada, pero una identidad mal recordada (un signo cambiado, un 2 que falta) falla en la primera.

### Las inversas trigonométricas

El seno no tiene inversa en toda la recta: da el mismo valor una y otra vez, en cada vuelta. Como en el capítulo 2, se restringe el dominio a un tramo en el que sea creciente, [−π/2, π/2], y ahí su inversa es el **arcoseno**, asin: el ángulo de ese tramo cuyo seno es el número dado. Igual con el arcocoseno (en [0, π]) y la arcotangente (en (−π/2, π/2)).

Para saber el ángulo de un punto (x, y) del plano, la arcotangente de y/x no basta, porque (1, 1) y (−1, −1) dan la misma razón y están en lados opuestos. `math.atan2(y, x)` mira los dos signos y devuelve el ángulo correcto entre −π y π: es la función que se usa para calcular la fase de un fasor (capítulo 21 de *Circuitos*) o el rumbo de un vector.

```python
print(round(math.atan(-1 / -1), 4), round(math.atan2(-1, -1), 4))  # => 0.7854 -2.3562
print(round(math.degrees(math.atan2(-1, -1)), 1))  # => -135.0
```

## Con el ordenador: medir τ con un logaritmo

Tienes un osciloscopio sobre un condensador que se descarga y quieres saber su constante de tiempo y su tensión inicial. Las muestras llevan ruido. Ajustar una curva exponencial a puntos con ruido es un problema que el capítulo 26 resuelve en general; pero aquí hay un atajo: en escala semilogarítmica la exponencial es una recta, ln v = ln V₀ − t/τ. Si tomas el logaritmo de las muestras, basta con ajustar una **recta**, y la biblioteca estándar lo hace con `statistics.linear_regression` (que da la recta de mínimos cuadrados; de dónde sale, en el capítulo 22).

Las muestras se simulan: la descarga del RC de referencia, cada 0,1 s durante 5 s, con un ruido de 20 mV (la `random.Random(2026)` hace que el ruido sea siempre el mismo y el resultado se pueda comprobar).

```python
import statistics

ruido = random.Random(2026)
tiempos = [k * 0.1 for k in range(51)]
medidas = [5.0 * math.exp(-t) + ruido.gauss(0, 0.02) for t in tiempos]


def ajusta_exponencial(ts, vs, v_minima):
    """τ y V0 de la recta que mejor sigue a (t, ln v), con las muestras por encima de v_minima."""
    puntos = [(t, math.log(v)) for t, v in zip(ts, vs) if v > v_minima]
    pendiente, ordenada = statistics.linear_regression([t for t, _ in puntos], [y for _, y in puntos])
    return len(puntos), -1 / pendiente, math.exp(ordenada)


print(sum(v <= 0 for v in medidas))  # => 1
n, tau, v0 = ajusta_exponencial(tiempos, medidas, 0.0)
print(n, round(tau, 3), round(v0, 3))  # => 50 0.978 5.143
n, tau, v0 = ajusta_exponencial(tiempos, medidas, 0.5)
print(n, round(tau, 3), round(v0, 3))  # => 24 1.0 4.989
```

Una muestra sale negativa (al final, la descarga vale 34 mV y el ruido es de 20 mV), y el logaritmo de un negativo no existe: hay que quitarla o el programa falla con `ValueError`. Pero quitar solo esa no basta. Con todas las demás, el ajuste da τ = 0,978 s y V₀ = 5,14 V: un 2 % de error, mucho más de lo que el ruido justifica. El culpable es el logaritmo: cerca de cero estira el ruido. Un error de 20 mV sobre 5 V cambia el logaritmo en 0,004; sobre 50 mV, en 0,4, cien veces más, y esas muestras tiran de la recta. Quedándote con las muestras por encima de 0,5 V, el ajuste da τ = 1,000 s y V₀ = 4,989 V.

La lección es general: **transformar los datos para que salga una recta es un buen truco, pero la transformación también deforma el ruido**. El capítulo 26 lo resuelve sin transformar, ajustando la exponencial directamente.

## Resumen

- Lo que cambia a un ritmo **proporcional a lo que hay** sigue una exponencial: la descarga de un condensador, el enfriamiento de un disipador, el interés compuesto.
- **e** = 2,71828… es el valor al que tiende (1 + 1/n)ⁿ; también es la suma de 1/k!. La exponencial e^x cumple las reglas de las potencias y su **ritmo de cambio es ella misma**; con otra base sale un factor (ln 2 para 2^x).
- En cada **constante de tiempo** τ, lo que falta se multiplica por 1/e: 63,2 % de carga en τ, 99,3 % en 5τ; la mitad en τ·ln 2.
- El **logaritmo** neperiano es la inversa de e^x, solo existe para x > 0 y convierte productos en sumas. log_b x = ln x/ln b; usa `math.log10` y `math.log2`.
- En escala **semilogarítmica** una exponencial es una recta; en escala **log-log**, una potencia, con pendiente igual al exponente.
- Los **decibelios** son 10·log₁₀ de una razón de potencias o 20·log₁₀ de una de tensiones; 3 dB es doble potencia, 6 dB doble tensión, y las ganancias en dB se suman.
- Un **radián** es arco entre radio; 2π rad = 360°. Solo en radianes sin x ≈ x para x pequeño, y por eso el cálculo los exige.
- **Seno y coseno** son las coordenadas de un punto que gira en la circunferencia de radio 1; la senoidal tiene amplitud, frecuencia (ω = 2πf) y fase.
- Identidades: sin² + cos² = 1, suma de ángulos, ángulo doble, sin²θ = (1 − cos 2θ)/2 y producto a suma. `atan2` da el ángulo de un punto en su cuadrante.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin calculadora: si una descarga RC baja al 50 % en 3 ms, ¿cuánto vale τ y cuánto tarda en bajar al 25 % y al 1 %?</summary>

Bajar a la mitad tarda τ·ln 2, así que τ = 3 ms/ln 2 ≈ 3/0,693 = 4,33 ms. Bajar al 25 % es bajar a la mitad dos veces: 6 ms, sin calcular nada más. Para el 1 %, e^(−t/τ) = 0,01 da t = τ·ln 100 = 2·τ·ln 10 ≈ 2 · 4,33 · 2,303 = 19,9 ms, o, contado en semiperiodos, log₂ 100 = 6,64 veces 3 ms.

```python
tau_ms = 3 / math.log(2)
print(round(tau_ms, 2), round(tau_ms * math.log(4), 2), round(tau_ms * math.log(100), 2))  # => 4.33 6.0 19.93
print(round(3 * math.log2(100), 2))  # => 19.93
```

Las dos formas de contar coinciden porque son la misma cuenta en dos bases: t = τ·ln(1/fracción) = T½·log₂(1/fracción), con T½ = τ·ln 2.
</details>

<details class="ej" markdown="1">
<summary>2. Un amplificador de micrófono tiene 40 dB de ganancia de tensión y le sigue un filtro que atenúa 3 dB a la frecuencia de interés y un cable que pierde 0,5 dB. Si a la entrada hay 5 mV, ¿cuánta tensión llega al final? ¿Y cuánta potencia gana la señal, como factor?</summary>

Los decibelios se suman: 40 − 3 − 0,5 = 36,5 dB. Para volver a un factor de tensión se deshace el logaritmo: 10^(36,5/20).

```python
total_db = 40 - 3 - 0.5
factor_tension = 10 ** (total_db / 20)
print(round(factor_tension, 2), round(5e-3 * factor_tension, 4))  # => 66.83 0.3342
print(round(10 ** (total_db / 10)))  # => 4467
```

La tensión se multiplica por 66,8 (llegan 0,334 V) y la potencia, por su cuadrado, 4467: los mismos 36,5 dB leídos con el 20 o con el 10. Hacerlo con factores pediría multiplicar 100 · 0,708 · 0,944; con decibelios, sumar. Es la razón de que las hojas de datos de radio y audio vayan en dB.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: en una red trifásica, las tres tensiones de fase tienen 325 V de pico y están desfasadas 120° (2π/3 rad) entre sí. ¿Cuánto vale el pico de la tensión entre dos fases, v_a − v_b? Calcúlalo con una identidad y compruébalo muestreando un periodo.</summary>

v_a − v_b = 325·(sin(ωt) − sin(ωt − 2π/3)). La identidad sin a − sin b = 2·cos((a + b)/2)·sin((a − b)/2) (que sale de la suma de ángulos escribiendo a = m + d y b = m − d) da

v_a − v_b = 2·325·sin(π/3)·cos(ωt − π/3) = 325·√3·cos(ωt − π/3),

porque sin(π/3) = √3/2. Es otra senoidal de la misma frecuencia, con pico 325·√3 = 562,9 V.

```python
fase = lambda t, desfase: 325 * math.sin(W * t - desfase)
muestras = [fase(k / 20000, 0) - fase(k / 20000, 2 * math.pi / 3) for k in range(400)]
print(round(max(muestras), 1), round(325 * math.sqrt(3), 1))  # => 562.9 562.9
print(round(325 * math.sqrt(3) / math.sqrt(2)))  # => 398
```

Su valor eficaz es 562,9/√2 = 398 V: los «400 V» de la trifásica son 230·√3, un número que sale de la geometría de un triángulo equilátero (las tres fases son tres radios separados un tercio de vuelta, y la distancia entre las puntas de dos es √3 veces el radio). Es el mismo √3 de las conexiones en estrella y en triángulo (capítulo 4 de *Máquinas eléctricas y accionamientos*).
</details>
