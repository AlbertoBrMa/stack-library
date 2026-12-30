# Series de Taylor

Un procesador sabe sumar, restar, multiplicar y dividir. No sabe calcular un seno ni una exponencial. Sin embargo, `math.sin(0.5)` devuelve 0,479425538604203 con 16 cifras correctas, y el microcontrolador de un variador de frecuencia calcula senos miles de veces por segundo. La pregunta de cómo se pasa de las cuatro operaciones a una función como sin x tiene una respuesta concreta: **con un polinomio**, que solo necesita sumas y productos, elegido para que se parezca a la función todo lo que haga falta. Y la otra cara de la misma idea es la que usas cada vez que escribes «sin θ ≈ θ para ángulos pequeños» o linealizas un transistor: quedarte con los primeros términos de ese polinomio porque los demás son despreciables.

En el capítulo 8 ya hiciste lo más sencillo: cambiar una curva por su recta tangente cerca de un punto. Aquí vas a dar el paso siguiente: polinomios de grado 2, 3… que copian cada vez más derivadas de la función (los **polinomios de Taylor**), una fórmula para saber **cuánto te equivocas** (el resto de Lagrange, con su demostración), lo que pasa cuando el grado no se acaba (las **series de Taylor**) y por qué algunas solo valen cerca del punto (el **radio de convergencia**). Al final tendrás las herramientas para el proyecto del capítulo 20, en el que programarás tu propio `math.exp` y `math.sin`.

## De la recta a la parábola

La recta tangente de e^x en x = 0 es 1 + x: tiene el mismo valor que la función en 0 (vale 1) y la misma pendiente (e⁰ = 1). Cerca de 0 se parece mucho, pero la exponencial se curva hacia arriba y la recta no. Si quieres una aproximación mejor, añade un término en x² que copie también la **curvatura**, es decir, la segunda derivada:

p(x) = 1 + x + c·x²

Su segunda derivada es 2c, y la de e^x en 0 vale 1. Para que coincidan, c = ½. Prueba con números:

```python
import math

for x in (0.1, 0.5, 1.0):
    recta = 1 + x
    parabola = 1 + x + x**2 / 2
    print(x, f"{math.exp(x) - recta:.2e}", f"{math.exp(x) - parabola:.2e}")
```

```text
0.1 5.17e-03 1.71e-04
0.5 1.49e-01 2.37e-02
1.0 7.18e-01 2.18e-01
```

Con x = 0,1, la recta se equivoca en 5·10⁻³ y la parábola en 2·10⁻⁴, treinta veces menos. Fíjate también en cómo crece el error: al pasar de x = 0,1 a 0,5 (cinco veces más lejos), el de la recta se multiplica por unos 29 (casi 5² = 25) y el de la parábola por unos 139 (casi 5³ = 125). El error de la recta se comporta como x² y el de la parábola como x³: cada grado más que copias, el error cae una potencia más deprisa cerca del punto.

## El polinomio de Taylor

La receta general: para aproximar f cerca de un punto a con un polinomio de grado n, exige que el polinomio y la función tengan en a el mismo valor y las mismas n primeras derivadas. Sale un único polinomio, y su fórmula se deduce en dos líneas. Escribe el polinomio en potencias de (x − a):

p(x) = c₀ + c₁(x − a) + c₂(x − a)² + c₃(x − a)³ + … + cₙ(x − a)ⁿ

En x = a todos los términos menos el primero valen 0, así que p(a) = c₀. Deriva una vez: p′(x) = c₁ + 2c₂(x − a) + 3c₃(x − a)² + …, y en a queda p′(a) = c₁. Deriva otra vez: p″(a) = 2c₂. Otra: p‴(a) = 3·2·c₃. En general, derivar k veces el término cₖ(x − a)ᵏ deja k·(k − 1)·…·1·cₖ = k!·cₖ, y todos los términos de grado mayor siguen teniendo un (x − a) que se anula en a. Por tanto p⁽ᵏ⁾(a) = k!·cₖ, y para que coincida con f⁽ᵏ⁾(a):

**cₖ = f⁽ᵏ⁾(a)/k!**

El **polinomio de Taylor** de grado n de f en a es

Tₙ(x) = f(a) + f′(a)(x − a) + f″(a)(x − a)²/2! + … + f⁽ⁿ⁾(a)(x − a)ⁿ/n!

Cuando a = 0 se le llama a veces polinomio de **Maclaurin**. El de grado 1 es la recta tangente del capítulo 8; el de grado 2, la parábola de la sección anterior. El factorial del denominador no es un adorno: es lo que deshace los factores que aparecen al derivar.

Las funciones del capítulo 3 tienen derivadas muy fáciles de escribir, y por eso sus polinomios de Taylor en 0 son de los más usados:

- **e^x**: todas las derivadas son e^x, que vale 1 en 0. Tₙ(x) = 1 + x + x²/2! + x³/3! + … + xⁿ/n!.
- **sin x**: las derivadas van en ciclo: sin, cos, −sin, −cos, sin… En 0 valen 0, 1, 0, −1, 0… Solo quedan las potencias impares, con signos alternos: x − x³/3! + x⁵/5! − x⁷/7! + …
- **cos x**: el mismo ciclo empezando en cos: 1 − x²/2! + x⁴/4! − x⁶/6! + …, solo potencias pares.

Que el seno solo tenga potencias impares no es casualidad: sin(−x) = −sin x (es una función **impar**), y un polinomio impar solo puede tener potencias impares. El coseno es par, y sus potencias también.

![Gráfica de la función seno entre x = −6 y x = 6, en negro grueso, junto a cuatro polinomios de Taylor en 0. El de grado 1, la recta y = x, en gris, se separa enseguida. El de grado 3, en amarillo, sigue al seno hasta x ≈ ±1,5 y luego se va hacia menos infinito por la derecha. El de grado 5, en azul discontinuo, aguanta hasta x ≈ ±2,5. El de grado 7, en azul, sigue al seno casi hasta x ≈ ±3,5. Todos coinciden con el seno cerca de 0 y cada grado más amplía la zona donde se parecen.](figures/18-taylor-sin.svg "El seno y sus polinomios de Taylor de grados 1, 3, 5 y 7: cada grado más copia el seno un poco más lejos")

La figura enseña lo esencial: todos los polinomios son buenos cerca de 0, y cuanto mayor es el grado, más lejos llega el parecido. Pero ninguno, por alto que sea su grado, puede seguir al seno para siempre: un polinomio acaba yéndose a ±∞ y el seno se queda entre −1 y 1.

## Cuánto te equivocas: el resto

Una aproximación sin cota del error no sirve para ingeniería. La diferencia entre la función y su polinomio se llama **resto**, Rₙ(x) = f(x) − Tₙ(x), y hay una fórmula exacta para él. La demostración es corta y solo usa el teorema fundamental del capítulo 11 y la integración por partes del capítulo 12, así que merece la pena hacerla.

Empieza por el teorema fundamental: f(x) = f(a) + ∫ de a a x de f′(t) dt. Es el polinomio de grado 0, f(a), más un resto en forma de integral. Ahora integra por partes la integral, con u = f′(t) y, como primitiva de dv = dt, en lugar de t elige v = −(x − t) (vale igual, porque su derivada respecto a t también es 1, y hace que v se anule en t = x):

∫ de a a x de f′(t) dt = [−f′(t)(x − t)] de a a x + ∫ de a a x de f″(t)(x − t) dt = f′(a)(x − a) + ∫ de a a x de f″(t)(x − t) dt

Ha aparecido el término de grado 1 de Taylor, y el resto es otra integral. Repite con la nueva integral, ahora con u = f″(t) y v = −(x − t)²/2:

∫ de a a x de f″(t)(x − t) dt = f″(a)(x − a)²/2 + ∫ de a a x de f‴(t)(x − t)²/2 dt

Cada vez sale el término siguiente del polinomio y queda una integral con una derivada más y una potencia más. Tras n pasos:

**Rₙ(x) = ∫ de a a x de f⁽ⁿ⁺¹⁾(t)·(x − t)ⁿ/n! dt**

Es el **teorema de Taylor con resto integral**. Hipótesis: que f tenga derivadas hasta la n + 1 y que la última sea continua entre a y x (para que las integrales existan y valga el teorema fundamental). Compruébalo con números en un caso: e^x en a = 0 con n = 3 y x = 1. El resto debería ser e − (1 + 1 + ½ + ⅙), y la fórmula dice que es ∫ de 0 a 1 de e^t(1 − t)³/6 dt, que se puede calcular con la regla del punto medio del capítulo 13:

```python
import math

pasos = 100_000
h = 1 / pasos
integral = sum(math.exp((k + 0.5) * h) * (1 - (k + 0.5) * h) ** 3 / 6 for k in range(pasos)) * h
resto = math.e - (1 + 1 + 1 / 2 + 1 / 6)
print(round(integral, 9), round(resto, 9))  # => 0.051615162 0.051615162
```

Coinciden en nueve cifras. Lo práctico es la **cota** que sale de la fórmula: si |f⁽ⁿ⁺¹⁾(t)| ≤ M para todo t entre a y x, entonces la integral es como mucho M·∫|x − t|ⁿ/n! dt, y esa integral vale |x − a|ⁿ⁺¹/(n + 1)!. Así que:

**|Rₙ(x)| ≤ M·|x − a|ⁿ⁺¹/(n + 1)!**

Hay otra forma del resto, la de **Lagrange**: existe un punto ξ entre a y x tal que Rₙ(x) = f⁽ⁿ⁺¹⁾(ξ)(x − a)ⁿ⁺¹/(n + 1)!. Es decir, el error es exactamente «el término siguiente», pero con la derivada evaluada en un punto desconocido en lugar de en a. Sale de la forma integral con el teorema del valor medio para integrales (que no demuestro aquí: dice que una integral de una continua por una función de signo fijo es el valor de la continua en algún punto por la integral de la otra). En la práctica no se conoce ξ, y lo que se usa es la cota.

La cota responde a preguntas de diseño. ¿Cuántos términos de la serie de e^x hacen falta para calcular e = e¹ con 16 cifras? Entre 0 y 1, la derivada n + 1 de e^x es e^t ≤ e < 3, así que el error es menor que 3/(n + 1)!. Hace falta que eso baje de 2⁻⁵² ≈ 2,2·10⁻¹⁶:

```python
import math


def exp_taylor(x, n):
    termino, total = 1.0, 1.0
    for k in range(1, n + 1):
        termino *= x / k                    # x^k/k! a partir del anterior
        total += termino
    return total


n = next(n for n in range(30) if 3 / math.factorial(n + 1) < 2**-52)
print(n)  # => 18
for grado in (5, 10, 15, 17, 18, 20):
    print(grado, f"{3 / math.factorial(grado + 1):.1e}", f"{abs(exp_taylor(1, grado) - math.e):.1e}")
```

```text
5 4.2e-03 1.6e-03
10 7.5e-08 2.7e-08
15 1.4e-13 5.0e-14
17 4.7e-16 4.4e-16
18 2.5e-17 4.4e-16
20 5.9e-20 4.4e-16
```

Hasta el grado 15, el error real va un poco por debajo de la cota, como debe. La cota pide grado 18 para garantizar el resultado, pero ya con el 17 el error real es de 4,4·10⁻¹⁶, una ulp de e, y de ahí no baja: ahí manda el **redondeo** de las sumas, no el truncamiento. Es el mismo compromiso que ya viste en la derivada numérica del capítulo 5: hay un punto a partir del cual hacer el método «más exacto» no mejora nada, porque el error que queda es el de la coma flotante.

![Gráfica en escala logarítmica del error al calcular e con el polinomio de Taylor de e^x en 0, frente al grado n, de 0 a 22. Los puntos azules del error real bajan en línea curva desde 1,7 con n = 0 hasta unos 4·10⁻¹⁶ con n = 17, y desde ahí se quedan planos. La línea gris discontinua de la cota de Lagrange, 3/(n + 1)!, va siempre algo por encima de los puntos y sigue bajando sin freno hasta cerca de 10⁻²². Una línea horizontal amarilla marca 2⁻⁵² ≈ 2,2·10⁻¹⁶, el épsilon de máquina: el error real se detiene justo encima de ella.](figures/18-exp-error.svg "Error del polinomio de Taylor de e^x en x = 1: la cota de Lagrange manda hasta que llega el redondeo")

## Series de Taylor: cuando el grado no se acaba

Si una función tiene derivadas de todos los órdenes, puedes seguir añadiendo términos sin parar. La **serie de Taylor** de f en a es la serie de potencias

Σ f⁽ᵏ⁾(a)(x − a)ᵏ/k!,  con k de 0 a ∞

y la pregunta es la del capítulo 17: ¿converge? Y si converge, ¿a f(x)? Con la cota del resto, para e^x la respuesta es sí, para todo x: el error es menor que e^|x|·|x|ⁿ⁺¹/(n + 1)!, y el factorial acaba ganando a cualquier potencia (el cociente entre un término y el anterior es |x|/(n + 1), que tiende a 0). Lo mismo pasa con sin x y cos x, cuyas derivadas están todas entre −1 y 1. Así que, **para todo x real**:

- e^x = 1 + x + x²/2! + x³/3! + … = Σ xᵏ/k!
- sin x = x − x³/3! + x⁵/5! − … = Σ (−1)ᵏ x²ᵏ⁺¹/(2k + 1)!
- cos x = 1 − x²/2! + x⁴/4! − … = Σ (−1)ᵏ x²ᵏ/(2k)!

Muchos libros **definen** e^x, sin x y cos x con estas series, y deducen de ahí todas sus propiedades. En el capítulo 19 lo harás tú para meter números complejos en la exponencial.

Que la serie converja para todo x no quiere decir que sea una buena forma de calcular para todo x. Calcula sin 30 sumando la serie en coma flotante:

```python
import math


def sin_serie(x, terminos=60):
    termino, total, mayor = x, 0.0, 0.0
    for k in range(terminos):
        total += termino
        mayor = max(mayor, abs(termino))
        termino *= -x * x / ((2 * k + 2) * (2 * k + 3))
    return total, mayor


total, mayor = sin_serie(30.0)
print(f"{mayor:.2e}")  # => 7.76e+11
print(abs(total - math.sin(30.0)) > 1e-5)  # => True
total, mayor = sin_serie(0.5)
print(abs(total - math.sin(0.5)) < 1e-16)  # => True
```

El resultado tiene que estar entre −1 y 1, pero por el camino la serie pasa por términos de casi 8·10¹¹ (30²⁹/29!), que se cancelan unos con otros. Cada uno se redondea con un error relativo de 10⁻¹⁶, es decir, absoluto de 10⁻⁴, y esos errores sobreviven a la cancelación: el resultado solo tiene unas cuatro o cinco cifras buenas. Es la **cancelación catastrófica** del capítulo 4. Con x = 0,5, en cambio, los términos bajan desde el principio y la serie da el resultado con todas sus cifras.

La conclusión guía el capítulo 20: **una serie de Taylor se usa solo cerca de su centro**. Para calcular sin 30, primero se usa la periodicidad para llevar el argumento a un intervalo pequeño (30 − 10π ≈ −1,416) y luego se suma la serie. Eso se llama **reducción de argumento**, y es la mitad del trabajo de una biblioteca matemática.

## ln(1 + x) y el radio de convergencia

El logaritmo no se puede desarrollar en 0 (ln 0 no existe), así que se desarrolla ln(1 + x) alrededor de x = 0. Las derivadas se pueden calcular a mano, pero hay un camino más elegante que usa el capítulo 17. La derivada de ln(1 + t) es 1/(1 + t), y 1/(1 + t) es la suma de una geométrica de razón −t:

1/(1 + t) = 1 − t + t² − t³ + …,  si |t| < 1

Integra los dos lados entre 0 y x, término a término:

ln(1 + x) = x − x²/2 + x³/3 − x⁴/4 + … = Σ (−1)ᵏ⁺¹ xᵏ/k

Hay que justificar que se puede integrar una suma infinita término a término. Es un teorema que no demuestro aquí: **dentro de su intervalo de convergencia, una serie de potencias se puede derivar e integrar término a término**, y la serie resultante converge en el mismo intervalo (salvo, quizá, en los extremos). Con él, el razonamiento vale para |x| < 1. En x = 1 la serie es la armónica alternada del capítulo 17, que converge, y un teorema de Abel garantiza que su suma es el valor de la función: 1 − ½ + ⅓ − … = ln 2, la igualdad que quedó pendiente.

¿Y para x > 1? Prueba:

```python
import math


def ln1p_serie(x, n):
    return sum((-1) ** (k + 1) * x**k / k for k in range(1, n + 1))


for x in (0.5, 1.0, 1.5):
    print(x, [round(ln1p_serie(x, n), 4) for n in (5, 10, 20, 40)], round(math.log1p(x), 4))
```

```text
0.5 [0.4073, 0.4054, 0.4055, 0.4055] 0.4055
1.0 [0.7833, 0.6456, 0.6688, 0.6808] 0.6931
1.5 [1.7531, -2.4031, -96.8286, -164192.6411] 0.9163
```

Con x = 0,5 converge enseguida; con x = 1, despacísimo; con x = 1,5, la serie **diverge**, aunque ln 2,5 exista y la función sea perfectamente derivable ahí. El criterio del cociente del capítulo 17 lo explica: el cociente entre dos términos es |x|·k/(k + 1), que tiende a |x|. La serie converge si |x| < 1 y diverge si |x| > 1.

![Gráfica de ln(1 + x) entre x = −0,9 y x = 2, en negro grueso, junto a las sumas parciales de su serie de Taylor en 0 con 5, 10 y 20 términos, en amarillo, azul discontinuo y azul continuo. Una banda sombreada marca el intervalo de convergencia, de −1 a 1. Dentro de la banda, las tres sumas parciales se pegan a la curva, mejor cuanto más términos. A la derecha de x = 1, las tres se separan de la curva: la de 5 términos se dispara hacia arriba y las de 10 y 20, hacia abajo; la de 20 términos se sale de la gráfica antes de x = 1,3, y la de 10, hacia x = 1,5.](figures/18-ln-radius.svg "ln(1 + x) y su serie de Taylor: dentro del intervalo de convergencia, de −1 a 1, las sumas parciales se acercan a la curva; fuera, se disparan")

Es un comportamiento general. Toda serie de potencias Σ cₖ(x − a)ᵏ tiene un **radio de convergencia** R (que puede ser 0, un número o ∞): converge para |x − a| < R y diverge para |x − a| > R. En |x − a| = R, depende de cada serie. El criterio del cociente lo calcula: si |cₖ/cₖ₊₁| tiende a un límite, ese límite es R. Para e^x, el seno y el coseno, R = ∞; para ln(1 + x), R = 1.

¿De dónde sale ese 1? Lo raro es este ejemplo: 1/(1 + x²) es una función tranquila, derivable en toda la recta real, y su serie (la geométrica con razón −x²) es 1 − x² + x⁴ − …, que también tiene R = 1. En la recta real no pasa nada en x = ±1. La explicación es que el radio lo decide el obstáculo más cercano en el **plano complejo**: 1 + x² se anula en x = ±i, a distancia 1 del 0. Lo verás en el capítulo 19.

Un último aviso sobre las hipótesis. Que una función tenga derivadas de todos los órdenes **no basta** para que su serie de Taylor la represente. El contraejemplo clásico es f(x) = e^(−1/x²) (con f(0) = 0): es tan plana en 0 que todas sus derivadas valen 0 allí, así que su serie de Taylor en 0 es la serie nula, que converge para todo x… a 0, no a f. Con números se ve lo plana que es: f(0,1) = e⁻¹⁰⁰ ≈ 3,7·10⁻⁴⁴, y dividida entre 0,1¹⁰ todavía da 3,7·10⁻³⁴: f se pega a 0 más deprisa que cualquier potencia de x, y por eso ninguna potencia aparece en su serie. Las funciones que sí coinciden con su serie de Taylor cerca de cada punto se llaman **analíticas**; las del capítulo 3 lo son.

## Series que convergen deprisa

La serie de ln(1 + x) con x = 1 es inútil para calcular ln 2. Pero con un poco de álgebra se consigue una que converge muchísimo más rápido. Resta las series de ln(1 + y) y de ln(1 − y): los términos pares se cancelan y los impares se duplican.

ln((1 + y)/(1 − y)) = 2·(y + y³/3 + y⁵/5 + …)

Para ln 2, (1 + y)/(1 − y) = 2 da y = ⅓, y cada término es nueve veces menor que el anterior. La misma idea vale para π: la serie del arcotangente, arctan x = x − x³/3 + x⁵/5 − … (se deduce como la del logaritmo, integrando 1/(1 + t²)), con x = 1 da π/4 = 1 − ⅓ + ⅕ − …, que es tan lenta como la armónica alternada. John Machin encontró en 1706 una combinación que converge deprisa: π = 16·arctan(1/5) − 4·arctan(1/239).

```python
import math


def atan_serie(x, terminos):
    return sum((-1) ** k * x ** (2 * k + 1) / (2 * k + 1) for k in range(terminos))


print(abs(2 * sum((1 / 3) ** (2 * k + 1) / (2 * k + 1) for k in range(10)) - math.log(2)) < 1e-10)  # => True
print(abs(4 * atan_serie(1.0, 1000) - math.pi) > 9e-4)  # => True
print(abs(16 * atan_serie(1 / 5, 10) - 4 * atan_serie(1 / 239, 10) - math.pi) < 1e-14)  # => True
```

Diez términos de la serie con y = ⅓ dan ln 2 con diez cifras; mil términos de la serie de arctan 1 no llegan a tres cifras de π, y diez de la fórmula de Machin dan catorce. La fórmula de Machin la usarás en el capítulo 20 para calcular π con más precisión que un *double*. La moraleja es general: **la misma función admite series muy distintas**, y elegir bien el punto y la forma vale más que sumar más términos.

## Aproximaciones de ingeniería

Las aproximaciones que se usan a diario son polinomios de Taylor de grado 1 o 2, y el resto de Lagrange dice cuándo valen. Algunas, con el intervalo en el que el error relativo es menor del 1 % (calculado con la búsqueda binaria del capítulo 4):

| Aproximación | Término despreciado | Error < 1 % si |
|---|---|---|
| sin x ≈ x | x³/6 | \|x\| < 0,244 rad (14°) |
| tan x ≈ x | x³/3 | \|x\| < 0,173 rad (9,9°) |
| cos x ≈ 1 − x²/2 | x⁴/24 | \|x\| < 0,662 rad (38°) |
| e^x ≈ 1 + x | x²/2 | 0 ≤ x < 0,149 |
| ln(1 + x) ≈ x | x²/2 | 0 ≤ x < 0,020 |
| √(1 + x) ≈ 1 + x/2 | x²/8 | 0 ≤ x < 0,327 |

```python
import math


def frontera(cabe, lo=1e-6, hi=1.5):
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if cabe(m) else (lo, m)
    return lo


def rel(aprox, exacta):
    return abs(aprox - exacta) / abs(exacta)


print(round(frontera(lambda x: rel(x, math.sin(x)) < 0.01), 3))  # => 0.244
print(round(frontera(lambda x: rel(x, math.tan(x)) < 0.01), 3))  # => 0.173
print(round(frontera(lambda x: rel(1 - x * x / 2, math.cos(x)) < 0.01), 3))  # => 0.662
print(round(frontera(lambda x: rel(1 + x, math.exp(x)) < 0.01), 3))  # => 0.149
print(round(frontera(lambda x: rel(x, math.log1p(x)) < 0.01), 3))  # => 0.02
print(round(frontera(lambda x: rel(1 + x / 2, math.sqrt(1 + x)) < 0.01), 3))  # => 0.327
```

El resto da una regla rápida sin búsqueda: el error relativo de sin x ≈ x es más o menos x²/6, así que para un 1 % hace falta x² < 0,06, x < 0,245. La de ln(1 + x) ≈ x es la peor: su error relativo es x/2, de primer orden, porque el término despreciado es de grado 2 y el aproximado de grado 1. Las del seno y el coseno son buenas porque el término siguiente al que te quedas es de **dos** grados más (el de grado intermedio vale 0).

Una de estas aproximaciones está escondida en *Electrónica analógica* (capítulo 9). La corriente de un transistor depende de la tensión base-emisor como una exponencial, i = I·e^(v/V_T), con V_T ≈ 25,86 mV. Si a la polarización le sumas una señal pequeña v = V·cos ωt y llamas u = V/V_T, el polinomio de Taylor de grado 2 de la exponencial da:

e^(u·cos ωt) ≈ 1 + u·cos ωt + u²·cos²(ωt)/2 = 1 + u²/4 + u·cos ωt + (u²/4)·cos 2ωt

(usando cos²θ = (1 + cos 2θ)/2, del capítulo 3). La salida tiene la frecuencia de la señal con amplitud u y un **segundo armónico**, a 2ω, con amplitud u²/4. El cociente entre los dos es u/4 = V/(4·V_T): es la regla «el segundo armónico vale v_be/(4·V_T), un 1 % por milivoltio» de aquel capítulo. Compruébalo calculando los armónicos de la exponencial exacta con las sumas de Fourier del capítulo 4 de *Señales y control*:

```python
import math

VT = 0.02586
N = 256
for v in (0.001, 0.005, 0.010):
    u = v / VT
    muestras = [math.exp(u * math.cos(2 * math.pi * k / N)) for k in range(N)]
    a1 = 2 / N * sum(m * math.cos(2 * math.pi * k / N) for k, m in enumerate(muestras))
    a2 = 2 / N * sum(m * math.cos(4 * math.pi * k / N) for k, m in enumerate(muestras))
    print(f"{v * 1000:.0f} mV: exacto {a2 / a1:.2%}, Taylor {u / 4:.2%}")
```

```text
1 mV: exacto 0.97%, Taylor 0.97%
5 mV: exacto 4.83%, Taylor 4.83%
10 mV: exacto 9.61%, Taylor 9.67%
```

Con 1 y 5 mV la aproximación clava el resultado; con 10 mV empieza a notarse el término de grado 3 que se tiró. «Pequeña señal» no es una frase vaga: quiere decir que u = v/V_T es lo bastante pequeño para que los términos de grado 2 en adelante no importen, y el resto de Lagrange dice cuánto.

## Con el ordenador

El inversor de *Máquinas eléctricas y accionamientos* (capítulo 21) genera su senoide con una tabla de 256 valores de 8 bits. Si en lugar de una tabla quieres calcular sin x en un microcontrolador con un polinomio, en coma fija Q15 (16 bits con signo, resolución 2⁻¹⁵ ≈ 3,05·10⁻⁵, la del capítulo 16 de *Señales y control*), ¿qué grado necesitas? La simetría del seno permite calcular solo en [0, π/2] (el resto sale cambiando el signo o reflejando). Allí, el polinomio de grado impar d es también el de grado d + 1 (el término par vale 0), así que la cota de su error es la del resto de grado d + 1: (π/2)^(d+2)/(d + 2)!, porque todas las derivadas del seno están entre −1 y 1. Elige el grado con la cota y compruébalo midiendo el error en mil puntos:

```python
import math


def sin_taylor(x, grado):
    termino, total, k = x, 0.0, 1
    while k <= grado:
        total += termino
        termino *= -x * x / ((k + 1) * (k + 2))
        k += 2
    return total


Q15 = 2**-15
for grado in (5, 7, 9):
    cota = (math.pi / 2) ** (grado + 2) / math.factorial(grado + 2)
    xs = [math.pi / 2 * k / 1000 for k in range(1001)]
    medido = max(abs(sin_taylor(x, grado) - math.sin(x)) for x in xs)
    print(grado, f"cota {cota:.1e}", f"medido {medido:.1e}", cota < Q15, medido <= cota)
```

```text
5 cota 4.7e-03 medido 4.5e-03 False True
7 cota 1.6e-04 medido 1.6e-04 False True
9 cota 3.6e-06 medido 3.5e-06 True True
```

Hay que leerlo con calma. Con grado 5 la cota es de 4,7·10⁻³, muy por encima del paso de Q15; con grado 7, 1,6·10⁻⁴, todavía cinco veces por encima; con grado 9, 3,6·10⁻⁶, por debajo. El error medido queda en todos los casos un poco por debajo de la cota, y casi la toca: en x = π/2 la derivada que acota vale exactamente ±1, así que la cota es casi exacta en el extremo. Evaluado con el esquema de Horner en z = x², el polinomio de grado 9 cuesta seis multiplicaciones y cuatro sumas por muestra. Si además reduces el intervalo a [0, π/4] y calculas el coseno en la otra mitad (sin x = cos(π/2 − x)), con grado 7 para el seno y 6 para el coseno basta; esa reducción a π/4 es la que usarás en el capítulo 20.

## Resumen

- El **polinomio de Taylor** de grado n de f en a copia el valor y las n primeras derivadas: Tₙ(x) = Σ f⁽ᵏ⁾(a)(x − a)ᵏ/k!, con k de 0 a n. El de grado 1 es la recta tangente.
- **Resto**: Rₙ(x) = ∫ de a a x de f⁽ⁿ⁺¹⁾(t)(x − t)ⁿ/n! dt (deducido con el teorema fundamental y la integración por partes). Cota: |Rₙ| ≤ M·|x − a|ⁿ⁺¹/(n + 1)!, con M el máximo de |f⁽ⁿ⁺¹⁾| entre a y x. Forma de Lagrange: el término siguiente con la derivada en un punto desconocido.
- e^x = Σ xᵏ/k!, sin x = Σ (−1)ᵏx²ᵏ⁺¹/(2k + 1)!, cos x = Σ (−1)ᵏx²ᵏ/(2k)!, para todo x. ln(1 + x) = Σ (−1)ᵏ⁺¹xᵏ/k solo para −1 < x ≤ 1.
- Toda serie de potencias tiene un **radio de convergencia**; el criterio del cociente lo calcula. Lo decide la singularidad más cercana, que puede estar en el plano complejo.
- Tener todas las derivadas no basta: e^(−1/x²) tiene serie de Taylor nula en 0.
- Una serie se usa **cerca de su centro**: lejos, los términos grandes se cancelan y la coma flotante pierde cifras. De ahí la **reducción de argumento**. La misma función admite series que convergen mucho más deprisa (ln((1 + y)/(1 − y)), Machin).
- Las aproximaciones de ingeniería (sin x ≈ x, e^x ≈ 1 + x, pequeña señal) son Taylor de grado 1 o 2, y el término despreciado mide su error.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Escribe el polinomio de Taylor de grado 2 de f(x) = √x en a = 4 y úsalo para estimar √4,1 sin calculadora. ¿Qué dice la cota del resto sobre el error?</summary>

f(x) = x^(1/2), f′(x) = ½·x^(−1/2), f″(x) = −¼·x^(−3/2), f‴(x) = ⅜·x^(−5/2). En a = 4: f(4) = 2, f′(4) = ¼, f″(4) = −1/32. El polinomio:

T₂(x) = 2 + (x − 4)/4 − (x − 4)²/64

Con x = 4,1: 2 + 0,025 − 0,01/64 = 2,025 − 0,00015625 = 2,02484375.

La cota: entre 4 y 4,1, |f‴(t)| = ⅜·t^(−5/2) es máxima en t = 4, donde vale ⅜/32 = 3/256. El error es menor que (3/256)·0,1³/3! = 1,95·10⁻⁶. El valor real, 2,024845673…, está a 1,9·10⁻⁶: la cota casi se alcanza, porque la derivada tercera cambia poco en un intervalo tan corto.

```python
import math

t2 = 2 + 0.1 / 4 - 0.1**2 / 64
cota = (3 / 256) * 0.1**3 / 6
print(t2, abs(math.sqrt(4.1) - t2) < cota)  # => 2.02484375 True
```
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la serie de Taylor de e^(−x²) en 0 sin derivar (sustituyendo en la de e^x) e intégrala término a término para calcular ∫ de 0 a 1 de e^(−x²) dx con 10 cifras. ¿Cuántos términos necesitas?</summary>

Sustituye x por −x² en e^x = Σ xᵏ/k!: e^(−x²) = Σ (−1)ᵏx²ᵏ/k!. Como la serie de e^x converge para todo x, esta también. Integrando término a término de 0 a 1:

∫ de 0 a 1 de e^(−x²) dx = Σ (−1)ᵏ/(k!·(2k + 1)) = 1 − ⅓ + 1/10 − 1/42 + …

Es una serie alternada con términos decrecientes, así que el error es menor que el primer término que no sumes (capítulo 17). Busca el primer k con 1/(k!·(2k + 1)) < 10⁻¹⁰:

```python
import math

k = next(k for k in range(30) if 1 / (math.factorial(k) * (2 * k + 1)) < 1e-10)
print(k)  # => 12
serie = sum((-1) ** j / (math.factorial(j) * (2 * j + 1)) for j in range(k))
exacto = math.sqrt(math.pi) / 2 * math.erf(1)
print(round(serie, 10), abs(serie - exacto) < 1e-10)  # => 0.7468241327 True
```

El término de k = 12 ya es menor que 10⁻¹⁰, así que basta con los 12 anteriores (k de 0 a 11). El valor de referencia sale de la función de error, erf, que vale (2/√π)·∫ de 0 a x de e^(−t²) dt. Es la integral sin primitiva elemental del capítulo 12: no se puede escribir con funciones conocidas, pero su serie se integra sin problemas. Así se calculaban las tablas de la distribución normal.
</details>

<details class="ej" markdown="1">
<summary>3. Durante los primeros instantes de la carga del RC de referencia, v(t) = 5·(1 − e^(−t)) V con t en segundos, se suele decir que el condensador «se carga con corriente constante» y que v ≈ 5t. ¿Hasta qué instante el error relativo de esa aproximación es menor del 1 %? Razónalo con Taylor y compruébalo.</summary>

Desarrolla e^(−t) = 1 − t + t²/2 − …: v(t) = 5·(t − t²/2 + t³/6 − …). La aproximación v ≈ 5t se queda con el primer término y tira −5t²/2, así que el error relativo es, más o menos, (5t²/2)/(5t) = t/2. Para que sea menor que 0,01, t < 0,02 s: los primeros **20 ms**, el 2 % de la constante de tiempo.

El razonamiento físico es el mismo: mientras v es pequeña, la corriente (5 − v)/R apenas cambia respecto a su valor inicial de 0,5 mA, y el condensador se carga como con una fuente de corriente. La aproximación estima un poco por encima (se olvida de que la corriente ya está bajando). La búsqueda numérica lo confirma:

```python
import math


def error_relativo(t):
    v = 5 * (1 - math.exp(-t))
    return (5 * t - v) / v


lo, hi = 1e-6, 1.0
for _ in range(60):
    m = (lo + hi) / 2
    lo, hi = (m, hi) if error_relativo(m) < 0.01 else (lo, m)
print(round(lo, 4))  # => 0.0199
```

El límite exacto, 19,9 ms, sale un poco por debajo de 20 ms porque el error se divide entre v, que es algo menor que 5t: el error relativo exacto queda un poco por encima de t/2. Es la estimación que se usa para medir capacidades con un microcontrolador: cargar con una resistencia y medir el tiempo que tarda en subir una tensión pequeña, donde la carga es casi lineal.
</details>
