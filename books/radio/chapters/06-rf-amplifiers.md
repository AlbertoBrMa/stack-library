# Amplificadores de RF: polarización, ganancia y estabilidad

Un receptor recibe una señal de microvoltios, y el mezclador necesita un nivel de milivoltios para funcionar bien. Entre las dos cosas hay un amplificador, y en radiofrecuencia el amplificador tiene que cumplir tres exigencias a la vez: dar ganancia, añadir poco ruido (el capítulo 2 mostró que la primera etapa decide casi todo) y no oscilar. Las dos primeras son los objetivos de siempre. La última es la trampa: un amplificador con ganancia alta y realimentación parásita, sin querer, puede convertirse en un oscilador, y entonces ya no amplifica nada.

Este capítulo recorre el amplificador de RF de un transistor. Veremos cómo se polariza, cómo se calcula su ganancia en pequeña señal con el modelo que ya conoces de *Electrónica analógica*, y cómo se decide si es estable con el criterio de los parámetros S y el factor K de Rollett. Los ejemplos son cálculos en Python con valores ilustrativos; el capítulo 9 explica de dónde salen los parámetros S reales.

## Polarizar el transistor

Un amplificador de pequeña señal necesita un punto de trabajo: una corriente de colector (o de drenador) y una tensión fijas, sobre las que la señal alterna se superpone. Eso es la **polarización**, y en *Electrónica analógica* (capítulo 8) la estudiaste en baja frecuencia. A radiofrecuencia la idea es la misma, con dos diferencias: los condensadores de desacoplo tienen que ser de RF (capítulo 4 de este libro), y la red de polarización tiene que estar aislada de la señal para que no la cargue ni la derive.

El parámetro que decide la ganancia es la **transconductancia**, gm: cuánta corriente de salida produce un cambio de tensión en la entrada. Para un bipolar con corriente de colector I_C, a temperatura ambiente,

gm = I_C / V_T, con V_T = kT/q ≈ 25,85 mV a 300 K

Con más corriente, más gm, más ganancia y más consumo; y el compromiso se repite en cada diseño. Con 5 mA de colector:

```python
from math import log10

V_T = 0.02585  # V, a 300 K
I_C = 5e-3     # A

gm = I_C / V_T
print(round(gm, 3))  # => 0.193
print(round(gm * 100, 1))  # => 19.3
```

Un gm de 0,193 S significa que cada milivoltio de entrada produce 0,193 mA de corriente de salida. Si esa corriente se hace pasar por una carga de 100 Ω, la tensión de salida es de 19,3 veces la de entrada, es decir, 25,7 dB de ganancia. La fórmula es la de baja frecuencia de la etapa de emisor común, Av ≈ −gm · R_L, con el signo negativo de la inversión. Es el mismo cálculo que ya hiciste en *Electrónica analógica* (capítulo 9), y sigue valiendo mientras el transistor se comporte como un dispositivo de pequeña señal y la frecuencia no sea tan alta que su capacidad interna cambie la respuesta.

## Pequeña señal y frecuencia

A bajas frecuencias, el transistor se modela con gm, una resistencia de entrada r_π y una de salida r_o. A radiofrecuencia se añaden las **capacidades internas** del transistor (entre base y emisor, y entre base y colector), que cortocircuitan la señal a altas frecuencias y disminuyen la ganancia. Por encima de cierta frecuencia, la ganancia cae con −20 dB por década, y ese punto se mide con la frecuencia de transición f_T, la frecuencia en la que la ganancia de corriente vale uno.

Esa es la razón de que un transistor de radiofrecuencia no sea un transistor de propósito general: su f_T es alta y sus capacidades internas, pequeñas. La hoja de datos da la f_T, y la usas para decidir si el transistor sirve en tu banda: una f_T mucho mayor que la frecuencia de trabajo deja una ganancia útil. La regla no es exacta, pero orienta.

Para el análisis, en el libro seguimos la pequeña señal con parámetros S, que es el lenguaje de RF. Un amplificador se describe por cuatro números complejos (S11, S12, S21 y S22), que dicen cuánto reflejan y transmiten sus puertos. El capítulo 9 explica cómo se miden y cómo se leen, y aquí los usamos para la estabilidad.

## Estabilidad: el peligro de la realimentación

Un amplificador puede oscilar. Lo que sale vuelve a la entrada por algún camino parásito (una pista que pasa cerca, la capacidad entre el colector y la base, una masa mal hecha), y si ese camino tiene la fase adecuada y la ganancia de lazo llega a uno, el amplificador se pone a oscilar aunque nadie lo quisiera. Ya viste el criterio de Barkhausen en el capítulo 5; aquí el problema es el mismo, pero no querido.

La forma de comprobarlo es el **factor de estabilidad K** de Rollett, que se calcula con los parámetros S:

Δ = S11 · S22 − S12 · S21

K = (1 − |S11|² − |S22|² + |Δ|²) / (2 · |S12 · S21|)

El amplificador es **incondicionalmente estable** si K > 1 y, a la vez, |Δ| < 1. Son dos condiciones, no una: K > 1 por sí solo no basta, porque puede cumplirse con un |Δ| grande. Si no se cumplen, hay frecuencias y cargas (las de la fuente o la carga) para las que el amplificador puede oscilar, y hay que estabilizarlo antes de usarlo.

Un amplificador de ejemplo, con valores ilustrativos (no son los de ningún transistor real), a la frecuencia de trabajo:

```python
from cmath import rect
from math import radians, sqrt

S11 = rect(0.6, radians(-150))
S12 = rect(0.05, radians(80))
S21 = rect(3.0, radians(60))
S22 = rect(0.5, radians(-30))

delta = S11 * S22 - S12 * S21
k = (1 - abs(S11) ** 2 - abs(S22) ** 2 + abs(delta) ** 2) / (2 * abs(S12 * S21))
print(round(abs(delta), 3))  # => 0.209
print(round(k, 3))  # => 1.445
```

Con K = 1,445 y |Δ| = 0,209, las dos condiciones se cumplen: el amplificador es incondicionalmente estable a esa frecuencia. Lo que comprueba el criterio es que, con cualquier fuente y cualquier carga pasiva de 50 Ω, no hay oscilación posible a esa frecuencia. Si K hubiera dado 0,8, no podrías decir lo mismo, y tendrías que estudiar los círculos de estabilidad, o añadir una resistencia de amortiguamiento, o cambiar el transistor.

Un detalle que conviene tener presente: K se calcula para una frecuencia, así que hay que repetir el cálculo en todo el rango de frecuencias donde el amplificador tiene ganancia, incluidas las bajas. Un amplificador estable en su banda puede oscilar en frecuencias donde también tiene ganancia y donde la realimentación parásita tiene la fase adecuada. Por eso la comprobación de estabilidad es una barrida, y no un cálculo en una sola frecuencia.

## Ganancia máxima

Si el amplificador es estable, se puede calcular la ganancia máxima que se puede obtener con adaptación perfecta en ambos puertos. Esa es la **ganancia máxima disponible** (MAG), y tiene una fórmula que solo vale con K > 1:

MAG = |S21| / |S12| · (K − √(K² − 1))

```python
from cmath import rect
from math import radians, sqrt, log10

S12 = rect(0.05, radians(80))
S21 = rect(3.0, radians(60))
K = 1.445

mag = abs(S21) / abs(S12) * (K - sqrt(K ** 2 - 1))
print(round(10 * log10(mag), 1))  # => 13.8
```

Los 13,8 dB de MAG son lo que el transistor puede dar en el mejor caso, con redes de adaptación ideales en ambos puertos. En un diseño real, la ganancia que obtienes con las redes de adaptación que pones es menor, y la diferencia son las pérdidas de esas redes y el desajuste que no has podido eliminar. Es lo que se llama ganancia de transducción, que depende de la fuente y la carga. La MAG te dice el techo; la ganancia real, lo que queda después de adaptar, que el capítulo 3 explicó con la carta de Smith.

## Linealidad: cuándo la ganancia deja de ser ganancia

Hasta aquí todo es pequeña señal. Cuando la entrada crece, el transistor entra en saturación o en corte por uno de sus extremos y la ganancia baja. El punto en el que la ganancia cae 1 dB respecto a su valor lineal es la **compresión de 1 dB**, y es la potencia máxima de entrada que el amplificador puede manejar sin distorsionar. En un receptor, la compresión limita la señal fuerte que puede convivir con una débil; en un transmisor, define cuánta potencia se puede entregar limpia.

Otra medida de la linealidad, el punto de intercepción de tercer orden (IP3), la estudia el capítulo 7 con los mezcladores, que son los bloques donde más se nota. Por ahora basta con saber que un amplificador lineal tiene una ganancia que no depende de la entrada, y que esa propiedad se pierde a un nivel que se mide.

## Resumen

- La **polarización** fija el punto de trabajo; la **transconductancia** gm = I_C / V_T decide la ganancia, y −gm · R_L es la de un emisor común en pequeña señal.
- La **frecuencia de transición** f_T y las capacidades internas limitan la ganancia útil en RF: un transistor de RF se elige por su f_T.
- Un amplificador puede **oscilar** por realimentación parásita. El criterio de Rollett pide K > 1 y |Δ| < 1 para ser incondicionalmente estable, con Δ = S11·S22 − S12·S21.
- Una comprobación de estabilidad es una **barrida** en frecuencia, no un cálculo en un punto.
- La **ganancia máxima disponible** MAG = |S21|/|S12| · (K − √(K²−1)) es el techo de la ganancia cuando el amplificador es estable.
- La **compresión de 1 dB** marca el nivel de entrada a partir del cual la ganancia deja de ser lineal.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Polarizar para 20 dB</summary>

Quieres una ganancia de tensión de 20 dB en un emisor común con una carga de 200 Ω, a temperatura ambiente. ¿Qué corriente de colector necesitas?

Solución: 20 dB son una relación de 10 en tensión. Como Av = gm · R_L, gm = 10 / 200 = 0,05 S. Con gm = I_C / V_T, I_C = 0,05 · 0,02585 ≈ 1,29 mA. Compruébalo con `print(round(0.05 * 0.02585 * 1000, 2))`, que da 1.29. Fíjate en que el resultado depende solo de la corriente y de la temperatura, no de la β del transistor, que en este modelo no entra: esa es la ventaja de trabajar con gm.

</details>

<details class="ej" markdown="1">
<summary>2. Un amplificador con K menor que uno</summary>

Un amplificador tiene K = 0,85 y |Δ| = 0,4 a 2,4 GHz. ¿Es estable? Explica qué harías y qué ocurriría si, en cambio, K fuera 1,2 pero |Δ| = 1,3.

Solución: no es incondicionalmente estable, porque K < 1. Hay cargas pasivas para las que puede oscilar, así que hay que estabilizarlo: añadir una resistencia de amortiguamiento en la entrada o la salida, o un cambio de transistor, y repetir la comprobación. En el segundo caso, K = 1,2 > 1 pero |Δ| = 1,3 > 1: tampoco es incondicionalmente estable. La condición K > 1 sola no basta, y ese es el error típico que el criterio de dos condiciones evita.

</details>

<details class="ej" markdown="1">
<summary>3. ¿Cuánto cuesta la realimentación parásita?</summary>

Un amplificador estable a 868 MHz tiene una realimentación parásita de la salida a la entrada de −30 dB (es decir, |S12| = 0,0316) y |S21| de 3. Calcula la ganancia máxima disponible si K = 1,5. Luego explica qué pasaría con la MAG si la realimentación fuera de −20 dB.

Solución: MAG = |S21|/|S12| · (K − √(K² − 1)) = 3 / 0,0316 · (1,5 − √1,25) ≈ 94,9 · 0,382 ≈ 36,3, es decir, unos 15,6 dB. Con −20 dB de realimentación, |S12| = 0,1, y la MAG baja a 3/0,1 · 0,382 ≈ 11,5, unos 10,6 dB, porque el factor |S21|/|S12| es el que domina. La realimentación parásita cuesta ganancia y estabilidad a la vez: por eso el layout de la placa separa la entrada de la salida (capítulo 14 de *Diseño de placas*, sobre diafonía). Compruébalo con `print(round(10 * log10(3 / 10 ** (-30 / 20) * (1.5 - sqrt(1.5 ** 2 - 1))), 1))` tras importar `log10` y `sqrt`, que da 15.6.

</details>
