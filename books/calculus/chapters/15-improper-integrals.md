# Integrales impropias

Un condensador que se descarga por una resistencia nunca llega a cero: su tensión, 5·e^(−t) V en el RC de referencia, se hace tan pequeña como quieras pero no se anula en ningún instante. ¿Cuánta energía suelta en total? Para responder hay que integrar la potencia «hasta el infinito». Lo mismo pasa con la transformada de Laplace del capítulo 7 de *Señales y control*, que es una integral de 0 a ∞; con la campana de Gauss de la estadística, que se extiende sin fin hacia los dos lados; o con un campo que crece sin límite cerca de una carga puntual. Las integrales de los capítulos 10 y 11 necesitaban un intervalo [a, b] finito y una función acotada en él. Este capítulo quita esas dos condiciones.

Una integral con un límite infinito, o con una función que se va al infinito en algún punto, se llama **impropia**. A veces da un número finito (**converge**) y a veces no (**diverge**), y la intuición falla a menudo: una función que tiende a cero no basta para que el área sea finita. Al terminar sabrás definir estas integrales como límites, decidir si convergen comparándolas con la familia 1/x^p, calcular la energía total de una descarga, comprobar con números el valor √π de la integral de Gauss y, sobre todo, calcularlas en el ordenador sin que el infinito o la singularidad te arruinen el resultado.

## Hasta el infinito: la integral como límite

Empieza con números. La corriente de descarga del RC de referencia es proporcional a e^(−t). Su integral desde 0 hasta un instante T tiene primitiva (capítulo 11): ∫₀^T e^(−t) dt = 1 − e^(−T). Mira qué pasa al alargar T:

```python
import math

for T in (1, 2, 5, 10, 30):
    print(T, f"{1 - math.exp(-T):.10f}")
print(f"{1 - math.exp(-30):.10f}")  # => 1.0000000000
```

```text
1 0.6321205588
2 0.8646647168
5 0.9932620530
10 0.9999546001
30 1.0000000000
```

El área crece con T, pero cada vez menos, y se acerca a 1. Eso es lo que significa la integral hasta el infinito: la **definición** es

∫ₐ^∞ f(x) dx = lim (T → ∞) ∫ₐ^T f(x) dx

si ese límite existe y es finito; entonces se dice que la integral **converge** y su valor es el límite. Si no existe (porque crece sin fin o porque oscila), la integral **diverge**. No se integra «hasta el infinito» de una vez: se integra hasta un número T, que es una integral normal, y luego se mira el límite (capítulo 4).

### Tender a cero no basta

Compara 1/x y 1/x² a partir de x = 1. Las dos tienden a cero. Sus integrales hasta T tienen primitiva: ln T para la primera y 1 − 1/T para la segunda.

```python
for T in (10, 1000, 10 ** 6, 10 ** 12):
    print(f"T = {T:.0e}: 1/x -> {math.log(T):6.2f}   1/x² -> {1 - 1 / T:.12f}")
print(round(math.log(10 ** 12), 2))  # => 27.63
```

```text
T = 1e+01: 1/x ->   2.30   1/x² -> 0.900000000000
T = 1e+03: 1/x ->   6.91   1/x² -> 0.999000000000
T = 1e+06: 1/x ->  13.82   1/x² -> 0.999999000000
T = 1e+12: 1/x ->  27.63   1/x² -> 0.999999999999
```

La de 1/x² converge a 1. La de 1/x **diverge**, aunque lo haga con una lentitud engañosa: hasta un billón solo vale 27,6, y un programa que integrase «hasta un número muy grande» daría un resultado razonable y falso. El logaritmo no tiene techo: para cualquier número que pienses, ln T lo supera si T es suficientemente grande. La diferencia está en la **velocidad** con que la función se acerca a cero: 1/x² se apaga lo bastante deprisa como para que el área de la cola, de T en adelante, sea 1/T y desaparezca; la de 1/x, de T en adelante, es siempre infinita.

![Gráfica de y = 1/x, en amarillo, y de y = 1/x², en azul, entre x = 1 y x = 10. Las dos empiezan en 1 en x = 1 y bajan hacia cero, pero 1/x² lo hace mucho más deprisa: en x = 5 vale 0,04, mientras que 1/x vale 0,2. El área bajo 1/x² está rellena de azul y un rótulo dice que hasta el infinito vale 1; el área entre las dos curvas, rellena de amarillo claro, lleva un rótulo que dice que el área bajo 1/x hasta T vale ln T, que crece sin límite.](figures/15-tails.svg "Las dos tienden a cero, pero solo el área bajo 1/x² es finita")

### Los dos extremos infinitos

Con los dos límites infinitos se parte la integral en un punto cualquiera c, y **cada mitad** tiene que converger por su cuenta:

∫₋∞^∞ f = ∫₋∞^c f + ∫_c^∞ f

La condición de «cada mitad por su cuenta» evita una trampa. La integral de f(x) = x entre −T y T es 0 para cualquier T, por simetría, así que el límite «simétrico» vale 0. Pero ∫₀^∞ x dx diverge, y ∫₋∞^∞ x dx también: si alargas un lado más deprisa que el otro, por ejemplo de −T a 2T, el resultado es 3T²/2 y crece sin fin. El límite simétrico tiene nombre propio, **valor principal de Cauchy**, y se usa en algunas fórmulas de señales, pero no es la integral impropia.

## La familia 1/x^p

Comparar con 1/x y 1/x² funciona tan bien que merece la pena tener toda la familia: ∫₁^∞ x^(−p) dx. Para p ≠ 1, la primitiva de x^(−p) es x^(1−p)/(1 − p), y entre 1 y T da (T^(1−p) − 1)/(1 − p). Si p > 1, el exponente 1 − p es negativo, T^(1−p) tiende a 0 y queda 1/(p − 1). Si p < 1, T^(1−p) crece sin límite. Y p = 1 es el logaritmo, que también diverge:

∫₁^∞ dx/x^p converge si y solo si p > 1, y entonces vale 1/(p − 1).

La frontera es exactamente p = 1: 1/x^1,01 converge (a 100), 1/x^0,99 diverge. El mismo umbral reaparece en las series del capítulo 17: Σ 1/n^p converge solo si p > 1, y no es casualidad (la suma y la integral se acotan una con otra).

```python
def cola(p, T):
    """∫ de 1 a T de x^(-p), con la primitiva."""
    return math.log(T) if p == 1 else (T ** (1 - p) - 1) / (1 - p)


print(round(cola(2, 1e9), 6), round(cola(3, 1e9), 6))  # => 1.0 0.5
print(round(cola(1.01, 1e9), 1), round(cola(1.01, 1e300), 1))  # => 18.7 99.9
print(round(cola(0.99, 1e9), 1), round(cola(0.99, 1e300), 1))  # => 23.0 99900.0
```

Las dos del medio enseñan lo traicioneras que son las integrales cerca de la frontera. Con p = 1,01, hasta 10⁹ el área solo ha llegado a 18,7 de los 100 que vale; hace falta llegar a 10³⁰⁰ para acercarse. Con p = 0,99, que diverge, hasta 10⁹ vale 23 y hasta 10³⁰⁰, casi cien mil: con T = 10⁹ las dos parecen iguales, y solo mucho más allá se ve que una se para y la otra no.

### La trompeta de Torricelli

Gira la curva y = 1/x, para x ≥ 1, alrededor del eje x: sale una trompeta infinitamente larga. Su volumen, por los discos del capítulo 14, es π·∫₁^∞ (1/x)² dx = π: **finito**. Pero su superficie es mayor que 2π·∫₁^∞ (1/x) dx (cada anillo de la superficie mide al menos 2π·y·dx), que diverge: **infinita**. Una trompeta que se podría llenar con π unidades de pintura, pero cuya superficie interior no se podría pintar con ninguna cantidad. La paradoja es solo aparente: pintar la superficie exige una capa de grosor fijo, y llenar el volumen no, porque cerca de la boca lejana la trompeta es más estrecha que cualquier grosor de capa.

## Funciones que explotan

La otra clase de integral impropia tiene un intervalo finito, pero la función se va al infinito en un punto. f(x) = 1/√x en (0, 1] crece sin límite al acercarse a 0. La definición vuelve a ser un límite, ahora acercándose al punto malo desde dentro:

∫₀¹ f(x) dx = lim (ε → 0⁺) ∫_ε¹ f(x) dx

Con la primitiva 2√x, ∫_ε¹ dx/√x = 2 − 2√ε, que tiende a **2**: la función es infinita en 0 y, sin embargo, el área es finita. Con 1/x, en cambio, ∫_ε¹ dx/x = −ln ε, que crece sin límite. La familia completa se comporta **al revés** que en el infinito:

∫₀¹ dx/x^p converge si y solo si p < 1, y entonces vale 1/(1 − p).

Tiene sentido: cerca de 0, una potencia más alta explota más deprisa (1/x² es mucho mayor que 1/√x en x = 0,001), mientras que en el infinito una potencia más alta se apaga más deprisa. 1/x se queda en la frontera de los dos lados y diverge en los dos.

```python
for eps in (1e-2, 1e-6, 1e-12):
    print(f"ε = {eps:.0e}: 1/√x -> {2 - 2 * math.sqrt(eps):.6f}   1/x -> {-math.log(eps):.2f}")
print(round(-math.log(1e-12), 2))  # => 27.63
```

```text
ε = 1e-02: 1/√x -> 1.800000   1/x -> 4.61
ε = 1e-06: 1/√x -> 1.998000   1/x -> 13.82
ε = 1e-12: 1/√x -> 1.999998   1/x -> 27.63
```

![Gráfica de y = 1/√x, en azul, y de y = 1/x, en amarillo, entre x = 0 y x = 1, con el eje vertical cortado en 10. Las dos crecen sin límite al acercarse a x = 0 y valen 1 en x = 1, pero 1/x sube mucho más deprisa: en x = 0,01, 1/√x vale 10 y 1/x vale 100. El área bajo 1/√x está rellena de azul, con un rótulo que dice que vale 2 aunque la curva no tenga techo; un rótulo junto a 1/x dice que su área, −ln ε desde ε hasta 1, es infinita.](figures/15-singularity.svg "Cerca de cero, 1/√x explota lo bastante despacio como para encerrar un área finita")

### La singularidad escondida

El peligro más común no es una singularidad en un extremo, sino una **en medio** que no ves. Calcula ∫₋₁¹ dx/x² aplicando la regla de Barrow (capítulo 11) sin pensar: la primitiva es −1/x, y −1/1 − (−1/(−1)) = −1 − 1 = **−2**. Una función siempre positiva con área negativa: algo va mal. El teorema fundamental exige que la función sea **continua en todo el intervalo**, y 1/x² explota en x = 0. Hay que partir en el punto malo, y cada mitad, ∫₀¹ dx/x², diverge (p = 2 no es menor que 1). La integral no vale −2: no existe.

```python
barrow = (-1 / 1) - (-1 / -1)
print(barrow)  # => -2.0
mitad = [1 / eps - 1 for eps in (1e-3, 1e-6)]          # ∫ de ε a 1 de 1/x², con la primitiva
print(mitad)  # => [999.0, 999999.0]
```

Antes de usar una primitiva, mira el denominador: si se anula dentro del intervalo, la integral es impropia aunque sus extremos sean números normales. El código generado por IA cae en esta trampa a menudo, porque aplica la fórmula de la primitiva sin comprobar sus hipótesis.

## Criterios de comparación

Casi nunca hay una primitiva con la que calcular el límite. Lo que sí suele poderse es **acotar**: si 0 ≤ f(x) ≤ g(x) desde a en adelante,

- si ∫ₐ^∞ g converge, ∫ₐ^∞ f también converge (y vale menos);
- si ∫ₐ^∞ f diverge, ∫ₐ^∞ g también diverge.

Es el **criterio de comparación**. Por qué funciona, en la primera mitad: como f ≥ 0, la integral hasta T solo puede crecer al alargar T, y como f ≤ g, nunca pasa del valor de ∫ g. Una cantidad que crece pero tiene un techo tiene límite; es una propiedad de los números reales (su **completitud**: no tienen «agujeros» en los que el límite pudiera faltar) que aquí se acepta sin demostrar. Lo mismo vale para las singularidades, cambiando la cola infinita por el tramo cerca del punto malo.

Algunos ejemplos, siempre comparando con la familia 1/x^p:

- (1 + sin x)/x² ≤ 2/x², que converge desde 1: converge.
- 1/√(x³ + 1) ≤ 1/x^(3/2), con p = 3/2 > 1: converge.
- (x + 1)/x² ≥ 1/x, que diverge: diverge.

Cuando la desigualdad no es fácil, se usa la **comparación en el límite**: si f y g son positivas y f/g tiende a un número L > 0 (ni 0 ni infinito), las dos integrales convergen o divergen juntas, porque lejos f se comporta como L·g. Por ejemplo, x/(x³ + 5) entre 1/x² tiende a 1: converge. Solo importa la potencia dominante.

### Convergencia sin valor absoluto

Si f cambia de signo, el criterio se aplica a |f|: si ∫ |f| converge, ∫ f también (se dice que converge **absolutamente**). Pero puede converger ∫ f aunque ∫ |f| diverja, gracias a que las partes positivas y negativas se cancelan. El ejemplo clásico es sin x/x desde 0: su valor es π/2 (la **integral de Dirichlet**; la demostración necesita herramientas de capítulos posteriores), mientras que ∫ |sin x|/x crece como un logaritmo. Con Simpson, se ve cómo se acerca a 1,5708 oscilando alrededor:

```python
def simpson(f, a, b, n=1000):
    """Regla de Simpson compuesta con n tramos (n par), la del capítulo 13."""
    h = (b - a) / n
    impares = sum(f(a + (2 * k - 1) * h) for k in range(1, n // 2 + 1))
    pares = sum(f(a + 2 * k * h) for k in range(1, n // 2))
    return (f(a) + f(b) + 4 * impares + 2 * pares) * h / 3


sinc = lambda x: math.sin(x) / x if x != 0 else 1.0        # el límite en 0 es 1 (capítulo 4)
for T in (10, 100, 1000):
    print(T, round(simpson(sinc, 0, T, 20_000), 4), round(simpson(lambda x: abs(sinc(x)), 0, T, 20_000), 2))
print(round(math.pi / 2, 4))  # => 1.5708
```

```text
10 1.6583 2.56
100 1.5622 4.05
1000 1.5702 5.51
```

La primera columna oscila y se acerca a π/2 con un error que baja como 1/T (el último trozo de onda sin cancelar, de amplitud 1/T). La segunda sube casi lo mismo, 1,49 y 1,46, cada vez que T se multiplica por diez: se acerca a (2/π)·ln 10 ≈ 1,466 (la media de |sin x| es 2/π, así que la integral se parece a la de (2/π)/x), el crecimiento logarítmico de una integral divergente.

## La energía total de una descarga RC

Ya tienes lo necesario para la pregunta del principio. En la descarga del RC de referencia desde 5 V, la corriente es i(t) = 0,5·e^(−t) mA y la potencia en la resistencia de 10 kΩ, p(t) = i²·R = 2,5·e^(−2t) mW. Las dos integrales hasta el infinito convergen (e^(−t) se apaga más deprisa que cualquier 1/t^p) y tienen primitiva:

- Carga total: ∫₀^∞ 0,5·e^(−t) dt = 0,5 mC, que es C·V = 100 µF · 5 V. Sale toda la carga que había.
- Energía total: ∫₀^∞ 2,5·e^(−2t) dt = 2,5/2 = 1,25 mJ, que es ½·C·V² = ½·100 µF·25 V² (capítulo 14). Sale toda la energía que había, ni más ni menos.

Una cantidad finita repartida en un tiempo infinito, pero muy concentrada al principio. La energía que queda por salir después de T segundos es la cola ∫_T^∞ = 1,25·e^(−2T) mJ, y de ahí sale cuánto hay que esperar para que solo quede una fracción dada:

```python
R, C, V0 = 10e3, 100e-6, 5.0
tau = R * C
cola_energia = lambda T: 0.5 * C * V0 ** 2 * math.exp(-2 * T / tau)
T99 = tau * math.log(100) / 2                          # cola = 1 % de la energía
print(round(T99, 3), round(cola_energia(T99) / cola_energia(0), 6))  # => 2.303 0.01
print(f"{cola_energia(5 * tau) / cola_energia(0):.2e}")  # => 4.54e-05
```

El 99 % de la energía sale en 2,3 τ, antes que el 99 % de la tensión (4,6 τ), porque la energía va con el cuadrado de la tensión y se apaga el doble de deprisa. Pasadas las famosas «5 τ», queda un 0,005 % de la energía. Esa forma de razonar, **acotar la cola**, es la que se usa para integrar en el ordenador.

## La integral de Gauss

La campana e^(−x²) es la forma de la distribución normal de la estadística, del ruido térmico y de un pulso gaussiano de un láser. Su integral en toda la recta,

∫₋∞^∞ e^(−x²) dx = √π ≈ 1,7724538509

es una de las más usadas de las matemáticas, y no se puede calcular con una primitiva, porque e^(−x²) **no tiene primitiva elemental** (capítulo 12). Converge por comparación: para |x| ≥ 1, x² ≥ |x| y e^(−x²) ≤ e^(−|x|), cuya integral converge.

### Con números

Integra con Simpson entre −T y T y mira cómo se acerca a √π. Para saber hasta dónde hace falta llegar, acota la cola: para x ≥ T, x² ≥ T·x, así que ∫_T^∞ e^(−x²) dx ≤ ∫_T^∞ e^(−T·x) dx = e^(−T²)/T. Las dos colas juntas suman menos de 2·e^(−T²)/T.

```python
gauss = lambda x: math.exp(-x * x)
for T in (1, 2, 3, 4, 5):
    error = math.sqrt(math.pi) - simpson(gauss, -T, T, 1000)
    print(T, f"{error:.2e}", f"{2 * math.exp(-T * T) / T:.2e}")
print(abs(simpson(gauss, -6, 6, 1000) - math.sqrt(math.pi)) < 1e-15)  # => True
```

```text
1 2.79e-01 7.36e-01
2 8.29e-03 1.83e-02
3 3.92e-05 8.23e-05
4 2.73e-08 5.63e-08
5 2.72e-12 5.56e-12
```

El error real es siempre menor que la cota, y del orden de la mitad: la cota es buena. Con T = 6 la cola es menor que 10⁻¹⁶ y el resultado coincide con √π en todas las cifras del `float` (Simpson con 1000 tramos tiene un error de truncamiento mucho menor que eso en una función tan suave).

### De dónde sale √π

La demostración clásica, que se suele atribuir a Poisson, tiene una idea brillante que se puede contar aunque los detalles lleguen en el capítulo 23: en lugar de calcular I = ∫ e^(−x²) dx, calcula I², que es el producto de dos integrales iguales con variables distintas:

I² = ∫ e^(−x²) dx · ∫ e^(−y²) dy = ∫∫ e^(−(x² + y²)) dx dy

Eso es el volumen bajo una campana con simetría de revolución sobre todo el plano. En coordenadas polares, x² + y² = r², y el elemento de área es r·dr·dθ (el **jacobiano** del capítulo 23: un anillo de radio r y grosor dr tiene más área cuanto más lejos está). Ese factor r es justo lo que hacía falta para que exista primitiva:

I² = ∫₀^(2π) ∫₀^∞ e^(−r²)·r dr dθ = 2π·[−e^(−r²)/2]₀^∞ = 2π·(1/2) = π

y como I > 0, I = √π. Lo que no tenía primitiva en una dimensión la tiene en dos.

### La función de error

La integral desde 0 hasta un x cualquiera tampoco tiene primitiva elemental, y es tan útil que se le ha dado nombre: la **función de error**,

erf(x) = (2/√π)·∫₀^x e^(−t²) dt

normalizada para que erf(∞) = 1. Python la trae en `math.erf`. Con ella se calculan las probabilidades de la distribución normal: la probabilidad de que una medida con ruido gaussiano caiga a menos de k desviaciones típicas de la media es erf(k/√2). De ahí la regla del 68–95–99,7, que verás en *Probabilidad y procesos aleatorios*:

```python
erf_simpson = lambda x: 2 / math.sqrt(math.pi) * simpson(gauss, 0, x, 1000)
print(abs(erf_simpson(1.5) - math.erf(1.5)) < 1e-13)  # => True
print([round(100 * math.erf(k / math.sqrt(2)), 2) for k in (1, 2, 3)])  # => [68.27, 95.45, 99.73]
```

## Cómo se calculan en el ordenador

Una regla como Simpson necesita un intervalo finito y valores finitos en todos sus nodos, incluidos los extremos. Una integral impropia rompe las dos cosas. Hay tres estrategias, y las bibliotecas serias combinan las tres.

### 1. Cortar la cola con una cota

Es lo que acabas de hacer con la campana: integrar hasta un T y **demostrar** que lo que queda es menor que la tolerancia. Funciona muy bien si conoces una cota de la cola, como e^(−T²)/T. Sin cota, «integrar hasta un número grande» es la trampa de 1/x: el resultado parece estable y no lo es.

### 2. Cambiar de variable para traer el infinito a un intervalo finito

Con x = t/(1 − t), cuando t va de 0 a 1, x va de 0 a ∞, y dx = dt/(1 − t)² (capítulo 12). La integral pasa a ser

∫₀^∞ f(x) dx = ∫₀¹ f(t/(1 − t))·dt/(1 − t)²

sobre un intervalo finito. El extremo t = 1 sigue siendo delicado (ahí está el infinito), así que conviene una regla **abierta**, que no evalúe los extremos: la del punto medio, o la de Gauss del capítulo 13. Con f(x) = 1/(1 + x²), cuya integral desde 0 es π/2 (la primitiva es arctan), el integrando nuevo queda 1/((1 − t)² + t²), que es una función suave y acotada en [0, 1]:

```python
def punto_medio(f, a, b, n):
    h = (b - a) / n
    return h * sum(f(a + (k + 0.5) * h) for k in range(n))


def hasta_infinito(f, a, n):
    """∫ de a a ∞ de f, con x = a + t/(1 − t) y la regla del punto medio en [0, 1]."""
    return punto_medio(lambda t: f(a + t / (1 - t)) / (1 - t) ** 2, 0, 1, n)


lorentz = lambda x: 1 / (1 + x * x)
for n in (10, 100, 1000):
    print(n, f"{hasta_infinito(lorentz, 0, n) - math.pi / 2:.2e}")
print(abs(hasta_infinito(lambda x: math.exp(-x), 0, 1000) - 1) < 1e-7)  # => True
```

```text
10 1.67e-03
100 1.67e-05
1000 1.67e-07
```

El error baja cien veces por cada diez veces más puntos: el orden h² de la regla del punto medio, como si el infinito no existiera.

![Dos gráficas, una encima de otra. Arriba, en azul, f(x) = 1/(1 + x²) entre x = 0 y x = 10: vale 1 en 0 y baja hacia cero con una cola larga que sigue más allá del borde derecho; el área bajo ella, rellena de azul claro, vale π/2 de 0 a infinito. Abajo, en amarillo, la función que queda tras el cambio de variable x = t/(1 − t), 1/((1 − t)² + t²), entre t = 0 y t = 1: vale 1 en los dos extremos y sube hasta 2 en t = 0,5, una joroba suave y simétrica; el área bajo ella, rellena de amarillo claro, es la misma, π/2, pero en un intervalo finito.](figures/15-infinity-map.svg "El cambio x = t/(1 − t) comprime la cola infinita en el tramo junto a t = 1")

No siempre sale tan bien: si f se apaga despacio (como 1/x^1,5), el integrando nuevo explota cerca de t = 1, y el problema del infinito se convierte en el de una singularidad.

### 3. Quitar la singularidad con un cambio de variable

Para ∫₀¹ cos(x)/√x dx, Simpson ni siquiera arranca: evalúa f(0) y Python lanza `ZeroDivisionError`. Con la regla del punto medio sí arranca, pero converge muy despacio, porque cerca de 0 la función es enorme y ningún polinomio la imita. El remedio es un cambio de variable que se coma la raíz: con x = u², dx = 2u·du y √x = u, así que

∫₀¹ cos(x)/√x dx = ∫₀¹ 2·cos(u²) du

y el integrando nuevo es suave. Compara el error de las dos versiones:

```python
referencia = 2 * simpson(lambda u: math.cos(u * u), 0, 1, 1000)
for n in (10, 100, 1000, 10_000):
    directa = punto_medio(lambda x: math.cos(x) / math.sqrt(x), 0, 1, n)
    print(n, f"{directa - referencia:.1e}")
print(f"{2 * simpson(lambda u: math.cos(u * u), 0, 1, 10) - referencia:.1e}")  # => 6.0e-08
```

```text
10 -1.9e-01
100 -6.0e-02
1000 -1.9e-02
10000 -6.0e-03
```

Directamente, multiplicar por diez los puntos solo divide el error entre √10 ≈ 3,16: un orden h^0,5 desesperante (10.000 puntos para dos cifras). Con el cambio de variable, Simpson con **diez** tramos da siete cifras. Antes de tirar de fuerza bruta, mira si un cambio de variable quita el problema.

Las bibliotecas de integración (la QUADPACK de Fortran, que usa por debajo `scipy.integrate.quad`) hacen esto mismo de forma automática: llevan el infinito a [0, 1] con un cambio de variable, usan reglas de Gauss-Kronrod, que nunca evalúan los extremos, y reparten los puntos donde el error es mayor. Es lo que vas a programar en el proyecto del capítulo 16.

## Con el ordenador: la transformada de Laplace

La transformada de Laplace del capítulo 7 de *Señales y control* es una integral impropia:

F(s) = ∫₀^∞ f(t)·e^(−st) dt

Para la descarga v(t) = 5·e^(−t), la tabla da F(s) = 5/(s + 1). Con el cambio de variable de la sección anterior se puede calcular para cualquier f, aunque no esté en la tabla, y ver de dónde sale la **región de convergencia**: la integral solo existe si f(t)·e^(−st) se apaga lo bastante deprisa.

```python
def laplace(f, s, n=2000):
    return hasta_infinito(lambda t: f(t) * math.exp(-s * t), 0, n)


descarga = lambda t: 5 * math.exp(-t)
print([round(laplace(descarga, s), 6) for s in (0, 1, 4)])  # => [5.0, 2.5, 1.0]
print([round(5 / (s + 1), 6) for s in (0, 1, 4)])  # => [5.0, 2.5, 1.0]
print(round(laplace(math.sin, 1), 6), round(1 / (1 ** 2 + 1), 6))  # => 0.5 0.5
```

Coinciden en seis cifras con la tabla, también para sin t, cuya transformada es 1/(s² + 1), aunque sin t no se apague nunca: lo apaga el factor e^(−st), y |sin t·e^(−st)| ≤ e^(−st), que converge por comparación si s > 0. F(0) = 5 tiene un significado físico: es ∫₀^∞ v(t) dt, el «área» total de la descarga, 5 V·s.

¿Y si s = −2? Entonces f(t)·e^(−st) = 5·e^(t), que crece sin límite, y la integral diverge. El programa no lo sabe y devuelve un número:

```python
print([f"{laplace(descarga, -2, n):.1e}" for n in (10, 20, 40)])  # => ['3.6e+10', '3.5e+19', '1.6e+37']
crece = [punto_medio(lambda t: 5 * math.exp(t), 0, T, 1000) for T in (10, 20)]
print([f"{v:.2e}" for v in crece])  # => ['1.10e+05', '2.43e+09']
```

El número se dispara al añadir puntos (con 1000, `math.exp` se desborda y Python lanza `OverflowError`), y la integral hasta T crece como e^T: diverge, y la fórmula 5/(s + 1) = −5 que daría la tabla no es el valor de ninguna integral. Por eso la transformada de la descarga solo vale para s > −1: es la región de convergencia de *Señales y control*, y sale directamente del criterio de comparación con e^(−(s+1)t).

## Resumen

- Una integral es **impropia** si un límite es infinito o la función se va al infinito en algún punto del intervalo. Se define como un límite de integrales normales: converge si el límite existe y es finito; si no, diverge.
- Que la función tienda a cero no basta: ∫₁^∞ 1/x diverge (como ln T, muy despacio) y ∫₁^∞ 1/x² converge a 1.
- La familia de referencia: ∫₁^∞ dx/x^p converge si y solo si p > 1; ∫₀¹ dx/x^p, si y solo si p < 1.
- Con los dos límites infinitos, cada mitad tiene que converger por su cuenta (el límite simétrico es el valor principal de Cauchy, otra cosa).
- Una singularidad en medio del intervalo invalida la regla de Barrow: ∫₋₁¹ dx/x² no vale −2, diverge.
- **Comparación**: con f y g positivas, si f ≤ g y ∫ g converge, ∫ f converge; si f/g tiende a L > 0, se comportan igual. La convergencia absoluta implica la convergencia, pero no al revés (sin x/x).
- La descarga del RC suelta en un tiempo infinito una carga finita, C·V, y una energía finita, ½·C·V²; el 99 % de la energía sale en 2,3 τ.
- ∫₋∞^∞ e^(−x²) dx = √π, sin primitiva elemental; se demuestra pasando a dos dimensiones y polares. Su versión hasta x es erf.
- En el ordenador: corta la cola con una cota demostrada, lleva el infinito a un intervalo finito con x = t/(1 − t) y una regla abierta, y quita las singularidades con un cambio de variable. «Integrar hasta un número grande» sin cota no es un método.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin calcular su valor, decide si convergen: (a) ∫₁^∞ dx/(x² + √x); (b) ∫₀¹ dx/(x + x²); (c) ∫₀^∞ x²·e^(−x) dx; (d) ∫₀¹ ln x dx.</summary>

(a) **Converge.** Para x ≥ 1, x² + √x ≥ x², así que el integrando es menor que 1/x², cuya integral desde 1 converge (p = 2 > 1).

(b) **Diverge.** Cerca de 0, x + x² ≈ x: el cociente entre 1/(x + x²) y 1/x es 1/(1 + x), que tiende a 1 cuando x → 0. Por comparación en el límite, se comporta como ∫₀¹ dx/x, que diverge (p = 1 no es menor que 1).

(c) **Converge.** x²·e^(−x) es menor que 1/x² para x grande, porque x⁴·e^(−x) tiende a 0 (la exponencial gana a cualquier potencia, capítulo 4). Desde ese punto, comparación con p = 2; el tramo anterior es una integral normal. Su valor es 2 = 2! (por partes dos veces, capítulo 12): en general, ∫₀^∞ xⁿ·e^(−x) dx = n!, la **función gamma**.

(d) **Converge.** ln x se va a −∞ en 0, pero muy despacio: |ln x| ≤ 1/√x cerca de 0 (porque √x·ln x tiende a 0), y ∫₀¹ dx/√x converge. Con la primitiva x·ln x − x, el límite da −1.

```python
print(round(hasta_infinito(lambda x: x * x * math.exp(-x), 0, 4000), 6), math.factorial(2))  # => 2.0 2
print(round(2 * simpson(lambda u: u * math.log(u * u) if u > 0 else 0.0, 0, 1, 1000), 6))  # => -1.0
```

La segunda línea usa el cambio x = u², que convierte ln x en 2u·ln(u²), una función que tiende a 0 en u = 0 y que Simpson integra sin problema.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula ∫₁^∞ sin(x)/x² dx con un error menor que 10⁻⁶ usando una cota de la cola. ¿Hasta dónde tienes que integrar?</summary>

La integral converge absolutamente, porque |sin x/x²| ≤ 1/x². Esa misma comparación da la cota de la cola: |∫_T^∞ sin x/x² dx| ≤ ∫_T^∞ dx/x² = 1/T. Para que sea menor que 10⁻⁶ hace falta T = 10⁶, que con Simpson son muchos tramos (la función oscila: unos 160.000 periodos).

Se puede hacer mejor integrando por partes la cola: ∫_T^∞ sin x/x² dx = cos T/T² − 2·∫_T^∞ cos x/x³ dx, y el resto está acotado por 2·∫_T^∞ dx/x³ = 1/T². Así, con T = 1000, la cola es cos(1000)/10⁶ con un error menor que 10⁻⁶:

```python
f = lambda x: math.sin(x) / x ** 2
T = 1000
aprox = simpson(f, 1, T, 200_000) + math.cos(T) / T ** 2
referencia = simpson(f, 1, 10 * T, 2_000_000) + math.cos(10 * T) / (10 * T) ** 2    # cola < 10⁻⁸
print(abs(aprox - referencia) < 1e-6, round(aprox, 5))  # => True 0.50407
```

La referencia hace lo mismo hasta 10⁴, con una cola menor que 10⁻⁸, y las dos coinciden en más de las seis cifras pedidas. La cota simple 1/T obliga a llegar a un millón; con una integración por partes, a mil. Mejorar la cota suele ahorrar más trabajo que añadir puntos.
</details>

<details class="ej" markdown="1">
<summary>3. Un modelo de un componente da su tasa de fallos como λ(t) = 0,001/√t fallos por hora, que se dispara cerca de t = 0 (la mortalidad infantil de los componentes). ¿Es finito el número esperado de fallos en las primeras 100 horas? ¿Y en un tiempo infinito?</summary>

El número esperado de fallos acumulados es la integral de la tasa, ∫₀^T λ(t) dt. En las primeras 100 horas la integral es impropia en 0 (la tasa explota), pero 1/√t tiene p = 1/2 < 1, así que **converge**: 0,001·2·√100 = 0,02 fallos. Que la tasa sea infinita en el instante 0 no significa que el componente falle seguro al encenderlo.

En un tiempo infinito, ∫₁^∞ dt/√t diverge (p = 1/2 no es mayor que 1): el número esperado crece como √T sin límite. Con este modelo, todo componente acaba fallando, pero cada vez más despacio.

```python
fallos = lambda T: 0.001 * 2 * math.sqrt(T)                # primitiva de 0,001/√t
print(round(fallos(100), 6), round(2 * simpson(lambda u: 0.001, 0, 10, 10), 6))  # => 0.02 0.02
```

La comprobación usa el cambio t = u², que convierte 0,001/√t·dt en 0,002·du, constante. Es un caso de la distribución de Weibull con parámetro de forma 1/2, la que usa *Fiabilidad y reparación* para la mortalidad infantil.
</details>
