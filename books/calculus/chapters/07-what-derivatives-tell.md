# Lo que dice la derivada

Un panel solar da más o menos potencia según la tensión a la que lo obligues a trabajar, y el cargador tiene que encontrar la tensión que da el máximo. Un generador de señales entrega más o menos potencia según la carga. Un cable más grueso pierde menos energía, pero cuesta más. Una red neuronal se entrena buscando los pesos que hacen mínimo su error. Todos son el mismo problema: **encontrar el máximo o el mínimo de una función**, y la herramienta es la derivada. Donde una función suave alcanza su punto más alto, la tangente es horizontal: la derivada vale cero.

En este capítulo vas a convertir esa idea en un método con todas sus condiciones: qué dice el signo de la derivada, por qué f′ = 0 en un máximo (y por qué no basta), qué añade la segunda derivada y cómo encontrar el máximo de verdad en un intervalo, incluidos los extremos y las esquinas. En medio está el **teorema del valor medio**, el resultado que conecta lo que pasa en un punto con lo que pasa en un intervalo y sobre el que se apoya buena parte del cálculo. Lo aplicarás a tres problemas de ingeniería y, en la sección práctica, al punto de máxima potencia de un panel solar, donde no hay fórmula y el máximo se encuentra con la derivada y una búsqueda binaria.

## El signo de la derivada

Si la tangente en un punto sube, la función crece al pasar por él; si baja, decrece. Con números: la potencia que absorbe el condensador del RC de referencia mientras se carga es p(t) = v(t)·i(t) = 5·(1 − e^(−t))·0,5·e^(−t) mW. Al principio la tensión es cero y al final la corriente también, así que en medio tiene que haber un máximo. La derivada, por la regla del producto del capítulo 6, es

p′(t) = 2,5·(2e^(−2t) − e^(−t)) mW/s = 2,5·e^(−t)·(2e^(−t) − 1) mW/s

El factor 2,5·e^(−t) siempre es positivo, así que el signo lo decide 2e^(−t) − 1: positivo mientras e^(−t) > 1/2, es decir, t < ln 2 = 0,693 s, y negativo después. La potencia sube hasta t = ln 2 y baja desde ahí:

```python
import math


def p(t):
    return 5 * (1 - math.exp(-t)) * 0.5 * math.exp(-t)          # mW


def dp(t):
    return 2.5 * math.exp(-t) * (2 * math.exp(-t) - 1)           # mW/s


for t in (0.2, 0.5, math.log(2), 1.0, 2.0):
    print(round(t, 3), round(p(t), 4), "mW, pendiente", round(dp(t), 4))
print(round(p(math.log(2)), 4), round(dp(math.log(2)), 12))  # => 0.625 0.0
```

```text
0.2 0.371 mW, pendiente 1.3048
0.5 0.5966 mW, pendiente 0.3231
0.693 0.625 mW, pendiente 0.0
1.0 0.5814 mW, pendiente -0.243
2.0 0.2925 mW, pendiente -0.2468
```

El máximo es 0,625 mW, justo un cuarto de los 2,5 mW que daría la fuente en cortocircuito sobre R, y llega cuando la tensión del condensador es la mitad de la de la fuente: entonces la resistencia y el condensador se reparten la tensión a partes iguales. Es la máxima transferencia de potencia del capítulo 10 de *Circuitos*, que verás enseguida con derivadas.

La regla que has usado parece evidente, pero es un **teorema** y tiene hipótesis: **si f es derivable en un intervalo y f′ > 0 en todo él, f es creciente en ese intervalo** (y decreciente si f′ < 0). Ojo con el «en todo el intervalo»: la derivada positiva en un solo punto no basta para asegurar que la función crezca en un entorno de ese punto (hay contraejemplos raros que oscilan muy deprisa). La demostración necesita el teorema del valor medio, y la verás en su sección.

## Máximos y mínimos

Dos tipos de máximo, que conviene separar:

- **Máximo local** (o relativo) en a: f(a) es mayor o igual que f en todos los puntos **cercanos** a a. Es la cima de una colina, aunque haya montañas más altas lejos.
- **Máximo global** (o absoluto) en un conjunto: f(a) es mayor o igual que f en **todos** los puntos del conjunto.

Igual con los mínimos. Ambos tipos juntos se llaman **extremos**.

**Teorema (de Fermat)**: si f tiene un extremo local en un punto a del **interior** de un intervalo y f es **derivable** en a, entonces f′(a) = 0.

La demostración es corta y enseña por qué hacen falta las dos hipótesis. Supón un máximo local en a. Para h pequeño y positivo, f(a + h) ≤ f(a), así que el cociente (f(a + h) − f(a))/h es ≤ 0 (numerador negativo o cero, denominador positivo), y su límite por la derecha también: f′(a) ≤ 0. Para h pequeño y negativo, el numerador sigue siendo ≤ 0 pero el denominador es negativo: el cociente es ≥ 0, y el límite por la izquierda también: f′(a) ≥ 0. Como f es derivable, los dos límites laterales son el mismo número, f′(a), que es a la vez ≤ 0 y ≥ 0: es 0.

Los puntos donde f′ = 0 se llaman **puntos críticos** (o estacionarios). Tres avisos sobre el teorema:

- **f′ = 0 no basta**. x³ tiene derivada 3x², que vale 0 en x = 0, pero x³ no tiene ahí ni máximo ni mínimo: crece a los dos lados y la tangente horizontal solo es un rellano. El teorema dice «extremo ⟹ f′ = 0», no al revés.
- **Hace falta el interior**. En [0, 1], f(x) = x tiene su máximo en x = 1, con f′(1) = 1. En un extremo del intervalo, la demostración falla porque solo hay un lado.
- **Hace falta la derivabilidad**. |x| tiene un mínimo en 0, donde no es derivable (capítulo 5). Las esquinas son candidatas a extremo aunque allí no haya derivada que valga cero.

![Dos gráficas alineadas en el eje horizontal, de x = −2,2 a 2,2. Arriba, f(x) = x³ − 3x + 1, que sube hasta un máximo local en x = −1 (f = 3), baja hasta un mínimo local en x = 1 (f = −1) y vuelve a subir; en los dos extremos hay una tangente azul horizontal con el rótulo f′ = 0. En x = 0, con f = 1, una tangente amarilla inclinada marca el punto de inflexión, donde f″ = 0 y la curva pasa de doblarse hacia abajo a doblarse hacia arriba. Abajo, la derivada f′(x) = 3x² − 3, una parábola que corta el eje en x = −1 y x = 1, marcados con puntos azules: es positiva a la izquierda de −1 (f sube), negativa entre −1 y 1 (f baja) y positiva a la derecha de 1 (f sube).](figures/07-critical-points.svg "Los extremos están donde f′ cambia de signo; la inflexión, donde f′ es mínima")

### Cómo distinguir un máximo de un mínimo

Mira el signo de f′ a los dos lados del punto crítico. En la figura, f′ pasa de positiva a negativa en x = −1 (la función sube y luego baja: máximo) y de negativa a positiva en x = 1 (baja y luego sube: mínimo). Si no cambia de signo, como en x³, no hay extremo. Es el **criterio de la primera derivada**.

La alternativa es la segunda derivada. f″ es la pendiente de f′; si f″(a) > 0, f′ está creciendo al pasar por a, y si además f′(a) = 0, tiene que pasar de negativa a positiva: mínimo. Si f″(a) < 0, máximo. Es el **criterio de la segunda derivada**, más rápido de aplicar, con una limitación: si f″(a) = 0 no dice nada (x³, x⁴ y −x⁴ tienen f′ = f″ = 0 en 0, y son un rellano, un mínimo y un máximo).

### Concavidad e inflexión

La segunda derivada tiene su propia lectura geométrica. Donde f″ > 0, la pendiente aumenta y la curva se dobla hacia arriba, como una taza: se dice que es **convexa** (o cóncava hacia arriba; los libros no se ponen de acuerdo en el nombre, así que fíjate siempre en el dibujo). Donde f″ < 0, se dobla hacia abajo, como una cúpula. El punto donde cambia de una a otra es un **punto de inflexión**: en la figura, x = 0, donde f″(x) = 6x cambia de signo. En la carga del RC, v″ = −5·e^(−t) < 0 siempre: la curva es una cúpula de principio a fin, sin inflexión.

La convexidad importa mucho al optimizar: una función convexa en un intervalo tiene como mucho un mínimo, y si encuentras un punto con f′ = 0, es el mínimo global. Por eso los problemas de optimización convexos (mínimos cuadrados lineales, muchos problemas de control) se resuelven de forma fiable, y los no convexos (el entrenamiento de una red neuronal) pueden quedarse atascados en un mínimo local. Lo verás en varias variables en el capítulo 22.

### El máximo en un intervalo cerrado

Que el máximo exista no está garantizado: f(x) = x en el intervalo abierto (0, 1) se acerca a 1 sin llegar nunca, y 1/x en (0, 1] crece sin límite. Pero hay un **teorema** que lo asegura en las condiciones buenas:

**Teorema de Weierstrass (de los valores extremos)**: una función **continua** en un intervalo **cerrado** [a, b] alcanza en él un máximo y un mínimo globales.

Su demostración necesita una propiedad fina de los números reales (la misma que hay debajo del teorema de Bolzano del capítulo 4) y no la voy a hacer; los dos contraejemplos de antes enseñan para qué sirve cada hipótesis. Con él y con Fermat sale el método para encontrar el máximo global de una función continua en [a, b]: **el máximo está en uno de estos sitios, y basta comparar los valores de f en todos ellos**:

1. Los puntos críticos del interior (f′ = 0).
2. Los puntos del interior donde f no es derivable (esquinas).
3. Los dos extremos, a y b.

```python
def f(x):
    return x ** 3 - 3 * x + 1


candidatos = [-1.0, 1.0, -2.0, 3.0]              # críticos y extremos de [−2, 3]
for x in candidatos:
    print(x, f(x))
print(max(candidatos, key=f), min(candidatos, key=f))  # => 3.0 1.0
```

```text
-1.0 3.0
1.0 -1.0
-2.0 -1.0
3.0 19.0
```

En [−2, 3], el máximo global no está en el máximo local x = −1 (f = 3) sino en el extremo x = 3 (f = 19); el mínimo global, −1, se alcanza a la vez en x = 1 y en x = −2 (`min` devuelve el primero de la lista con ese valor, 1,0). Olvidar los extremos del intervalo es el error más común al optimizar a mano.

## El teorema del valor medio

En una autovía con radar de tramo, la cámara de entrada y la de salida anotan la hora a la que pasas. Si recorres 10 km en 5 minutos, tu velocidad media ha sido de 120 km/h, y te multan aunque ninguna cámara te haya visto a esa velocidad. ¿Es justo? El cálculo dice que sí: **en algún instante del tramo ibas exactamente a 120 km/h**. Ese es el teorema del valor medio.

Primero, un caso particular. **Teorema de Rolle**: si f es continua en [a, b], derivable en (a, b) y f(a) = f(b), hay al menos un punto c entre a y b con f′(c) = 0. La demostración junta los dos teoremas anteriores: por Weierstrass, f alcanza un máximo y un mínimo en [a, b]. Si los dos están en los extremos, como f(a) = f(b), el máximo y el mínimo valen lo mismo y f es constante: f′ = 0 en todas partes. Si no, alguno está en un punto c del interior, y por Fermat f′(c) = 0.

**Teorema del valor medio** (de Lagrange): si f es continua en [a, b] y derivable en (a, b), hay al menos un punto c entre a y b con

f′(c) = (f(b) − f(a))/(b − a)

Es decir: hay un punto donde la tangente es paralela a la secante entre los extremos; donde la velocidad instantánea es igual a la media. La demostración es Rolle aplicado a la distancia vertical entre f y su secante, g(x) = f(x) − (f(a) + m·(x − a)), con m la pendiente de la secante: g(a) = g(b) = 0, así que hay un c con g′(c) = f′(c) − m = 0.

![Gráfica de la carga del RC de referencia, v(t) = 5·(1 − e⁻ᵗ), de 0 a 3 segundos. Una secante amarilla une los puntos de t = 0 (0 V) y t = 2 s (4,32 V), con pendiente media de 2,16 V/s. Una tangente azul, paralela a la secante, toca la curva en t = c = 0,839 s, marcado con una línea vertical discontinua hasta el eje.](figures/07-mean-value.svg "En algún punto entre 0 y 2 s, la pendiente instantánea coincide con la media")

En la carga del RC entre t = 0 y t = 2 s, la tensión sube de 0 a 4,32 V: 2,16 V/s de media. La pendiente instantánea es 5·e^(−t), que vale 2,16 cuando t = ln(5/2,16) = 0,839 s. El teorema no dice dónde está c, solo que existe; aquí se puede despejar, pero en general no.

```python
v = lambda t: 5 * (1 - math.exp(-t))
media = (v(2) - v(0)) / 2
c = math.log(5 / media)
print(round(media, 4), round(c, 4), round(5 * math.exp(-c), 4))  # => 2.1617 0.8386 2.1617
```

Las hipótesis importan. Con |x| en [−1, 1], la media es 0 y ninguna pendiente vale 0 (son −1 o 1): falla la derivabilidad en 0. Con un escalón, la media puede ser enorme y la pendiente es 0 en todas partes salvo en el salto: falla la continuidad.

### Tres consecuencias

El teorema parece una curiosidad, pero es la herramienta para pasar de información **local** (la derivada en cada punto) a información **global** (cómo se comporta la función en un intervalo). Tres consecuencias que el libro usa:

- **Derivada positiva implica creciente.** Si f′ > 0 en un intervalo y x₁ < x₂ están en él, f(x₂) − f(x₁) = f′(c)·(x₂ − x₁) para algún c entre ellos; los dos factores son positivos, así que f(x₂) > f(x₁). Es la demostración que faltaba en la primera sección.
- **Derivada nula implica constante.** Si f′ = 0 en todo un intervalo, f(x₂) − f(x₁) = 0·(x₂ − x₁) = 0: f vale lo mismo en todas partes. Por tanto, **dos funciones con la misma derivada en un intervalo se diferencian en una constante**. Es la razón de la constante de integración del capítulo 11.
- **Una cota de la derivada acota el cambio.** Si |f′| ≤ M en el intervalo, |f(x₂) − f(x₁)| ≤ M·|x₂ − x₁|. Con un ejemplo de software: math.sin tiene derivada cos, acotada por 1, así que un error de 10⁻¹⁰ en el argumento produce como mucho un error de 10⁻¹⁰ en el resultado. Es como se acotan los errores de muchos algoritmos numéricos, y lo verás en Newton (capítulo 8) y en Taylor (capítulo 18).

## Optimizar: el método

Con todo lo anterior, un problema de optimización se resuelve así:

1. **Escribe la función** que quieres maximizar o minimizar en términos de **una** variable. Si hay varias, usa las condiciones del problema para eliminar las demás.
2. **Fija el intervalo** de valores con sentido físico (una longitud no puede ser negativa, un ciclo de trabajo está entre 0 y 1).
3. **Encuentra los candidatos**: f′ = 0 en el interior, las esquinas y los extremos.
4. **Compara** los valores, o usa el signo de f′ o el de f″ para clasificar.
5. **Comprueba con números** que el resultado tiene sentido: un barrido o una búsqueda.

### La potencia máxima en una carga

Un generador de señales tiene una resistencia de salida r = 50 Ω (es el valor normalizado en instrumentación y radiofrecuencia) y una tensión en vacío de 10 V. ¿Qué carga R recibe más potencia? La corriente es 10/(50 + R) y la potencia en la carga, P = I²·R:

P(R) = V²·R/(r + R)²

Por la regla del cociente, con f = V²·R y g = (r + R)², g′ = 2(r + R):

P′(R) = V²·((r + R)² − R·2(r + R))/(r + R)⁴ = V²·(r − R)/(r + R)³

El único punto crítico con R > 0 es R = r, y el signo de P′ es el de r − R: positivo antes, negativo después. Es un máximo, y además global en (0, ∞), porque P crece hasta r y decrece desde ahí. La potencia máxima es P(r) = V²/(4r) = 100/200 = 0,5 W. El capítulo 10 de *Circuitos* llegó a lo mismo con un truco algebraico; con la derivada sale sin ingenio.

![Gráfica con el eje horizontal logarítmico, la resistencia de carga R de 2 Ω a 2000 Ω, y el vertical de 0 a 1. En azul, la potencia en la carga P(R) en vatios, una joroba simétrica en escala logarítmica con su máximo de 0,5 W en R = 50 Ω, marcado con un punto. En gris discontinuo, el rendimiento R/(R + r), que sube del 4 % con 2 Ω al 98 % con 2000 Ω y vale el 50 % justo en el máximo de potencia.](figures/07-power-transfer.svg "Máxima potencia con la carga adaptada, R = r, a costa de un rendimiento del 50 %")

La figura enseña lo que el capítulo 10 de *Circuitos* subraya: en el máximo de potencia, la mitad se pierde en la resistencia interna. En RF y en instrumentación se adapta la carga (por eso los cables, las sondas y los analizadores son de 50 Ω: además de la potencia, la adaptación evita reflexiones, como verás en el capítulo 13 de *Diseño de placas*); para alimentar algo, nunca.

### La caja de volumen máximo

De una chapa de 30 × 20 cm se recortan cuatro cuadrados iguales de lado x en las esquinas y se doblan los lados hacia arriba para formar una caja sin tapa. ¿Qué x da el volumen máximo? La base mide (30 − 2x) por (20 − 2x) y la altura es x, con x entre 0 y 10 cm (con 10 la base desaparece):

V(x) = x·(30 − 2x)·(20 − 2x) = 4x³ − 100x² + 600x

V′(x) = 12x² − 200x + 600, que se anula en x = (200 ± √(200² − 4·12·600))/24, es decir, x ≈ 3,924 o x ≈ 12,74. La segunda está fuera del intervalo. En los extremos, V(0) = V(10) = 0, así que el máximo global está en x ≈ 3,924 cm. Con V″(x) = 24x − 200, que vale −105,8 en ese punto, el criterio de la segunda derivada confirma que es un máximo:

```python
def volumen(x):
    return x * (30 - 2 * x) * (20 - 2 * x)


x = (200 - math.sqrt(200 ** 2 - 4 * 12 * 600)) / 24
print(round(x, 4), round(volumen(x), 2), round(24 * x - 200, 1))  # => 3.9237 1056.31 -105.8
barrido = max(range(1, 10000), key=lambda k: volumen(k / 1000)) / 1000
print(barrido, round(volumen(barrido), 2))  # => 3.924 1056.31
```

El barrido de micra en micra da lo mismo. Fíjate también en lo plana que es la cima: con x = 3,5 cm o x = 4,5 cm, el volumen baja menos de un 2 %. Es una propiedad general: cerca de un máximo la derivada es casi cero, así que un error en x cambia muy poco el resultado. Equivocarse un poco en el óptimo sale barato, y es la base del argumento de la tolerancia en muchos diseños.

### El coste de una red: la ley de Kelvin

Un tramo de cable de cobre lleva 100 A durante el equivalente a 4000 horas al año a plena carga. Un cable más grueso (sección S, en mm²) pierde menos energía por efecto Joule, pero cuesta más. ¿Qué sección hace mínimo el coste total al año? Con números redondos supuestos, solo para el ejemplo: la resistividad del cobre es 0,0172 Ω·mm²/m, la energía cuesta 0,15 €/kWh y el cable, repartida su compra entre los años de vida, cuesta 0,01 € por mm² y por metro al año.

- **Pérdidas** por metro: I²·ρ/S = 10.000·0,0172/S = 172/S vatios; en 4000 h, 688/S kWh; a 0,15 €/kWh, **103,2/S €** al año.
- **Inversión** por metro: **0,01·S €** al año.

C(S) = 0,01·S + 103,2/S

C′(S) = 0,01 − 103,2/S², que se anula en S = √(103,2/0,01) ≈ 101,6 mm². C″(S) = 2·103,2/S³ > 0: es un mínimo, y como C es convexa para S > 0, es el mínimo global. En el óptimo, los dos términos valen lo mismo (1,016 € cada uno): el coste anual de las pérdidas es igual al de la inversión. Ese resultado, que la sección económica iguala los dos costes, se conoce como **ley de Kelvin**, y vale para cualquier coste con la forma a·S + b/S.

```python
def coste(s):
    return 0.01 * s + 103.2 / s


optimo = math.sqrt(103.2 / 0.01)
print(round(optimo, 1), round(coste(optimo), 3))  # => 101.6 2.032
for s in (70, 95, 120, 150):                     # secciones normalizadas
    print(s, round(coste(s), 3))
print(min((70, 95, 120, 150), key=coste))  # => 95
```

```text
70 2.174
95 2.036
120 2.06
150 2.188
```

Entre las secciones que se fabrican, 95 mm² es la más barata, y 120 mm² cuesta solo un 1 % más: otra cima plana. En una instalación real, la sección también tiene que cumplir el calentamiento y la caída de tensión (capítulos 6 y 7 de *Instalaciones eléctricas y protecciones*), y la económica solo se elige si es mayor que esas.

## Con el ordenador

Muchas veces la ecuación f′ = 0 no se puede despejar. El panel solar de 10 W del capítulo 28 de *Electrónica de potencia* sigue el modelo de un diodo: su corriente I a una tensión V cumple

I = I_sc − I₀·(e^((V + I·R_s)/A) − 1)

con I_sc = 0,61 A, R_s = 1,27 Ω, A = n·N_s·V_T (36 células en serie, n = 1,3, V_T a 25 °C) e I₀ elegida para que en vacío dé 21,6 V. I ni siquiera está despejada: para cada V hay que resolver la ecuación, y allí se hacía con una **bisección** (la búsqueda binaria del teorema de Bolzano, capítulo 4). La potencia es P(V) = V·I(V), y el máximo está donde dP/dV = 0, es decir, I + V·dI/dV = 0.

Para dI/dV no hace falta despejar nada: es la derivación implícita del capítulo 6. Derivando la ecuación respecto de V, con g = I₀·e^((V + I·R_s)/A)/A:

dI/dV = −g·(1 + R_s·dI/dV)  ⟹  dI/dV = −g/(1 + g·R_s)

Con eso, dP/dV se puede calcular en cualquier V. Es positiva con V = 0 (P crece al salir del cortocircuito) y negativa en vacío (P cae a cero), así que, por Bolzano, se anula en algún punto intermedio: otra bisección, esta vez sobre la derivada.

```python
ISC, VOC, NS, N, RS = 0.61, 21.6, 36, 1.3, 1.27      # el panel de Potencia 28
VT = 1.380649e-23 * 298.15 / 1.602176634e-19         # tensión térmica a 25 °C
A = N * NS * VT
I0 = ISC / (math.exp(VOC / A) - 1)


def biseccion(g, lo, hi, vueltas=60):
    """Un cero de g entre lo y hi, si g cambia de signo entre ellos (Bolzano)."""
    for _ in range(vueltas):
        medio = (lo + hi) / 2
        if (g(lo) > 0) == (g(medio) > 0):
            lo = medio
        else:
            hi = medio
    return (lo + hi) / 2


def corriente(v):
    return biseccion(lambda i: ISC - I0 * (math.exp((v + i * RS) / A) - 1) - i, 0.0, ISC)


def dp_dv(v):
    i = corriente(v)
    g = I0 * math.exp((v + i * RS) / A) / A
    return i + v * (-g / (1 + g * RS))


print(round(dp_dv(0.0), 3), round(dp_dv(VOC), 3))  # => 0.61 -8.761
v_mpp = biseccion(dp_dv, 0.0, VOC)
print(round(v_mpp, 3), "V,", round(v_mpp * corriente(v_mpp), 3), "W")  # => 17.617 V, 10.032 W
```

17,617 V y 10,032 W, lo mismo que encontró el capítulo 28 de *Electrónica de potencia* barriendo la curva de 10 en 10 mV, pero con 60 evaluaciones de la derivada en lugar de 2200 de la potencia, y con una precisión que solo limita la coma flotante. Cada vuelta de la bisección divide el intervalo entre 2: tras 60 vueltas, 21,6 V/2⁶⁰ ≈ 2·10⁻¹⁷ V, por debajo de la resolución de un `float` a 17 V.

Hay una lección más. Un cargador con MPPT no conoce el modelo del panel: mide tensión y corriente y mueve la tensión de trabajo en el sentido en que sube la potencia (el algoritmo de perturbar y observar de *Potencia* 28). Es exactamente el criterio del signo de la derivada de la primera sección, con la derivada estimada por una diferencia de dos medidas: si la potencia subió al subir la tensión, dP/dV > 0 y hay que seguir subiendo.

## Resumen

- **Signo de f′**: si f′ > 0 en un intervalo, f crece en él; si f′ < 0, decrece (consecuencia del teorema del valor medio).
- **Fermat**: en un extremo local del interior donde f es derivable, f′ = 0. No basta (x³ en 0) y no cubre los extremos del intervalo ni las esquinas (|x|).
- **Clasificar**: f′ cambia de + a − en un máximo y de − a + en un mínimo; o f″ < 0 (máximo) y f″ > 0 (mínimo), sin conclusión si f″ = 0.
- **Concavidad**: f″ > 0 se dobla hacia arriba, f″ < 0 hacia abajo; el cambio es un punto de inflexión. En una función convexa, un punto crítico es el mínimo global.
- **Weierstrass**: continua en [a, b] alcanza máximo y mínimo. Se buscan entre los críticos, las esquinas y los extremos, comparando valores.
- **Rolle y valor medio**: hay un c con f′(c) = (f(b) − f(a))/(b − a) si f es continua en [a, b] y derivable en (a, b). Consecuencias: f′ = 0 en un intervalo implica constante (constante de integración) y |f′| ≤ M acota los cambios.
- **Máxima potencia** con R = r (rendimiento del 50 %); **caja** con x ≈ 3,92 cm; **ley de Kelvin**: el coste a·S + b/S es mínimo en S = √(b/a), con los dos términos iguales.
- Cerca de un máximo la función es plana: errores pequeños en la variable cuestan muy poco.
- Cuando f′ = 0 no se puede despejar, una **bisección sobre f′** encuentra el óptimo; con la derivación implícita, sin despejar ni siquiera la función.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. La función f(x) = x⁴ − 4x³ tiene dos puntos críticos. Encuéntralos y clasifícalos. ¿Qué dice el criterio de la segunda derivada en cada uno?</summary>

f′(x) = 4x³ − 12x² = 4x²·(x − 3), que se anula en x = 0 y en x = 3.

- En x = 3, f″(x) = 12x² − 24x vale 108 − 72 = 36 > 0: **mínimo** local, con f(3) = 81 − 108 = −27. Como f tiende a +∞ por los dos lados, es además el mínimo global.
- En x = 0, f″(0) = 0: el criterio de la segunda derivada no dice nada. El de la primera sí: f′ = 4x²·(x − 3) tiene el signo de x − 3 (porque 4x² ≥ 0), negativo a los dos lados de 0. La función baja antes y después: **no hay extremo**, es un rellano con tangente horizontal y además un punto de inflexión (f″ = 12x·(x − 2) cambia de signo en 0).

```python
f = lambda x: x ** 4 - 4 * x ** 3
print([round(f(x), 4) for x in (-0.1, 0.0, 0.1)], f(3))  # => [0.0041, 0.0, -0.0039] -27
```

Los valores alrededor de 0 bajan de 0,0041 a 0 y a −0,0039: la función decrece al pasar por el punto crítico. Es el caso que obliga a recordar que f′ = 0 solo es un candidato.
</details>

<details class="ej" markdown="1">
<summary>2. En el capítulo 5, el error de la derivada hacia delante se modelaba como E(h) = a·h + b/h, con a = |f″|/2 y b = 2ε·|f|. Encuentra el paso h que lo hace mínimo y el error en ese paso.</summary>

E′(h) = a − b/h², que se anula en h* = √(b/a). E″(h) = 2b/h³ > 0 para h > 0: es un mínimo, y global porque E es convexa en h > 0 (es la misma forma que la ley de Kelvin). Sustituyendo a y b:

h* = √(2ε·|f|/(|f″|/2)) = 2·√(ε·|f|/|f″|)

que es la fórmula que el capítulo 5 adelantó. El error en el óptimo es E(h*) = a·h* + b/h* = 2·√(a·b) (los dos términos valen lo mismo, √(a·b), como en Kelvin), es decir, 2·√(ε·|f|·|f″|): proporcional a √ε. Con |f| y |f″| de tamaño 1, unos 3·10⁻⁸; de ahí las «unas 8 cifras buenas» de la diferencia hacia delante.

```python
import sys

eps = sys.float_info.epsilon
a, b = 1.0, 2 * eps                    # |f″|/2 y 2ε|f| con |f| = 1 y |f″| = 2
h = math.sqrt(b / a)
print(f"{h:.2e} {a * h + b / h:.2e}")  # => 2.11e-08 4.21e-08
```

Para la centrada, E(h) = c·h² + b/h con c = |f‴|/6 y b = ε·|f|: E′(h) = 2c·h − b/h² = 0 da h* = ∛(b/(2c)) = ∛(3ε·|f|/|f‴|), la otra fórmula del capítulo 5.
</details>

<details class="ej" markdown="1">
<summary>3. En el RC de referencia, ¿en qué instante es máxima la potencia que se disipa en la resistencia durante la carga? ¿Y la que absorbe el condensador? Compara las dos.</summary>

En la resistencia, p_R = i²·R = (0,5·10⁻³·e^(−t))²·10⁴ = 2,5·e^(−2t) mW. Su derivada, −5·e^(−2t), es siempre negativa: p_R decrece desde el principio. En [0, ∞) no hay punto crítico, y el máximo global está en el **extremo** t = 0, con 2,5 mW. Es el caso del método en el que el máximo no tiene f′ = 0.

En el condensador, como viste en la primera sección, el máximo está en t = ln 2 ≈ 0,693 s, con 0,625 mW, el instante en que v = 2,5 V.

```python
pR = lambda t: 2.5 * math.exp(-2 * t)
pC = lambda t: 2.5 * (1 - math.exp(-t)) * math.exp(-t)
print(pR(0.0), round(pC(math.log(2)), 4), round(pR(math.log(2)), 4))  # => 2.5 0.625 0.625
```

En t = ln 2 las dos potencias valen lo mismo, 0,625 mW: la tensión se reparte a partes iguales y la corriente es la misma, así que la resistencia y el condensador están adaptados en ese instante, como el generador y su carga de 50 Ω. La suma de las dos es la potencia que da la fuente, 5 V·i = 2,5·e^(−t) mW, que también decrece desde el principio. Al integrar estas potencias (capítulo 14) verás que al final de la carga la resistencia ha disipado exactamente la misma energía que se ha quedado en el condensador, ½·C·V² = 1,25 mJ: el rendimiento de cargar un condensador desde una fuente de tensión es del 50 %, sea cual sea R.
</details>
