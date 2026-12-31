# Componentes a alta frecuencia: parásitos y SMD

En los capítulos 3, 13 y 15 de *Circuitos* aprendiste que un condensador es un aislante entre dos placas y una bobina es una espira de hilo, y que con esos modelos sale casi todo. A 868 MHz, esos modelos dejan de servir. Un condensador de 100 nF que en continua y en 1 kHz se comporta como tal, a esa frecuencia puede ser una bobina; una resistencia de 50 Ω puede dejar pasar la señal como si fuera un cable de 10 pF. Lo que cambia no son las leyes, sino el **modelo** con el que las aplicas, porque el componente real tiene piezas que en baja frecuencia no se notan.

Este capítulo muestra cómo se modela un componente real a alta frecuencia: sus parásitos (resistencia, inductancia y capacidad no deseadas), la **autorresonancia** que los convierte en otra cosa al pasar cierta frecuencia, el **efecto pelicular** que sube la resistencia de los conductores, y el encapsulado SMD, que es lo que compras para montar un circuito de RF. Al final tendrás un modelo sencillo que explica por qué un condensador de desacoplo deja de desacoplar, y una regla para decidir cuándo el modelo ideal ya no vale.

## Un componente real es un circuito

Cualquier componente real tiene pequeñas piezas que no se ven en el símbolo. Un condensador tiene terminales metálicos y unas láminas enrolladas o apiladas: esas láminas y terminales tienen resistencia (ESR, *equivalent series resistance*) e inductancia propia (ESL, *equivalent series inductance*). Una resistencia de película tiene una espira helicoidal en su interior, que es inductiva, y una capacidad entre sus extremos. Una bobina tiene una capacidad entre espiras, que se nota por encima de cierta frecuencia.

El modelo habitual de un condensador real es, por tanto, esto:

Z(f) = R_ESR + j·(ω·L_ESL − 1/(ω·C))

donde ω = 2πf. El término 1/(ωC) baja al subir la frecuencia, como en el modelo ideal, pero el término ωL sube, y la suma tiene un mínimo. Ese mínimo es la **frecuencia de autorresonancia** (SRF, *self-resonant frequency*): por encima de ella, el componente se comporta como una bobina.

```python
from math import pi, sqrt

C = 100e-9   # 100 nF
L = 1e-9     # 1 nH de inductancia propia (ESL), valor ilustrativo
srf = 1 / (2 * pi * sqrt(L * C))
print(round(srf / 1e6, 1))  # => 15.9
```

Un condensador de 100 nF con 1 nH de inductancia propia tiene su autorresonancia en unos 16 MHz. A 868 MHz, por tanto, ya no es un condensador: es una bobina de algo más de 1 nH en serie con una resistencia. Y eso explica la frase del principio: un condensador de desacoplo grande no desacopla en RF, y por eso se pone un condensador pequeño en paralelo con él. Cada uno tiene su banda, y el conjunto cubre un intervalo ancho de frecuencias.

Los valores de ESL y ESR no son los mismos en todos los modelos: dependen del encapsulado, de la tecnología del dieléctrico y de la forma de los terminales. Para un diseño real, el número lo da el fabricante en sus curvas de impedancia o en sus modelos SPICE, y se comprueba con medida. El 1 nH de este ejemplo es ilustrativo, y así hay que tomarlo.

## La curva de impedancia

La forma de la impedancia en función de la frecuencia es la lección más útil del capítulo. Para un condensador como el de arriba, con ESR de 50 mΩ, la impedancia baja de forma capacitiva hasta la autorresonancia y luego sube de forma inductiva.

![Gráfica en escala logarítmica de la impedancia de un condensador de 100 nF con 1 nH de inductancia propia y 50 mΩ de resistencia serie, entre 100 kHz y 1 GHz. La curva baja con pendiente de −1 por década hasta el mínimo de unos 16 MHz, donde vale 50 mΩ, y luego sube con pendiente +1 hasta unos 6 Ω a 1 GHz.](figures/04-rf-capacitor-impedance.svg "Un condensador de 100 nF a alta frecuencia: se vuelve bobina por encima de su autorresonancia")

Esa curva explica tres cosas. La primera, que el valor de la capacidad no basta para decidir qué hace un condensador en RF: lo que importa es dónde está su mínimo. La segunda, que a una frecuencia dada un condensador puede tener una impedancia mucho mayor que la que dice su valor nominal si estás por encima de su SRF. La tercera, que el mínimo es bajo pero no cero: la ESR fija el mínimo, y por eso los condensadores de desacoplo de alta frecuencia se eligen también por su resistencia serie.

Para cuentas con la impedancia real de un componente, la función es fácil de escribir en Python:

```python
from math import pi

def z_condensador(f, c=100e-9, l=1e-9, r=0.05):
    w = 2 * pi * f
    return complex(r, w * l - 1 / (w * c))

print(round(abs(z_condensador(1e6)), 2))  # => 1.59
print(round(abs(z_condensador(16e6)), 2))  # => 0.05
print(round(abs(z_condensador(868e6)), 2))  # => 5.45
```

Las tres líneas de salida cuentan la historia completa. A 1 MHz son unos 1,6 Ω, y manda el condensador. A 16 MHz la impedancia se reduce a la ESR, 0,05 Ω: es el mínimo. A 868 MHz vale unos 5,5 Ω, y ese valor sale de la bobina de 1 nH (2π · 868·10⁶ · 10⁻⁹ ≈ 5,45 Ω), no del condensador.

## Resistencias y bobinas a alta frecuencia

Una resistencia de 50 Ω de película de carbono o de capa metálica tiene, en su modelo de RF, una inductancia serie por su espira interna y una capacidad paralela entre sus extremos. A baja frecuencia son despreciables. A alta frecuencia, la capacidad en paralelo deriva corriente, y la inductancia serie cambia el valor efectivo. El resultado es que una resistencia que a 1 MHz se comporta como 50 Ω puede dar un módulo de impedancia distinto a 868 MHz, y, sobre todo, su desfase deja de ser nulo.

La bobina tiene el efecto contrario: su capacidad entre espiras la convierte en un circuito resonante. Por encima de su autorresonancia es un condensador. Si diseñas un filtro con bobinas de un valor de 10 nH, la frecuencia donde se comporta como bobina depende de esa capacidad propia, y ese límite se mira en la hoja de datos (su *SRF*) o se mide con un analizador de redes. Por eso las bobinas de RF se eligen con un valor de inductancia bajo respecto a su SRF, y por eso el filtro del capítulo 8 usa componentes pequeños con SRF alta.

Un dato de la mecánica del componente: un componente SMD tiene menos inductancia propia que uno con terminales de hilo, porque sus terminales son cortos y planos. Por eso en RF se usa casi siempre SMD, y por eso su tamaño cuenta en la práctica.

## SMD: el encapsulado que compras

Los componentes de montaje superficial (SMD) se nombran con un código de cuatro cifras que da sus dimensiones en centésimas de pulgada. El código **0402** es un componente de 1,0 mm por 0,5 mm; el **0603**, de 1,6 mm por 0,8 mm; el **0805**, de 2,0 mm por 1,25 mm. Son las tres medidas que aparecen en casi todos los diseños de RF de bajo coste, y su tamaño influye en la parásita: cuanto más corto es el componente y sus terminales, menor es la inductancia propia.

Para RF, el 0402 es la opción habitual porque tiene la menor inductancia de los tres. El precio es la dificultad de soldarlo a mano, que se explica en *Diseño de placas* (capítulo 23). Un 0603 es más cómodo y aguanta mejor la soldadura manual, pero su SRF es más baja. Ese es un compromiso que vas a encontrar en cada diseño: tamaño, facilidad de montaje y frecuencia útil van en contra unas de otras.

Otro dato del montaje, que el capítulo 5 de *Diseño de placas* ya trata (huellas y encapsulados): el propio pad y la pista que llega al componente añaden inductancia y capacidad. Un condensador de 100 pF que a 868 MHz se conecta con una pista larga deja de comportarse como el modelo del componente solo. La longitud de los terminales y las pistas es parte del circuito.

## El efecto pelicular

Hasta aquí los parásitos eran del componente. El **efecto pelicular** (*skin effect*) es un fenómeno del conductor. Una corriente alterna no se reparte por toda la sección de un hilo: se concentra en una capa exterior, cada vez más fina a medida que sube la frecuencia. El espesor de esa capa es la **profundidad de penetración**:

δ = √(2ρ / (ω · μ))

con ρ la resistividad del metal y μ la permeabilidad (en el cobre, la del vacío). Como la corriente usa solo esa capa, la resistencia efectiva del hilo sube con la frecuencia, aunque en continua no cambie.

```python
from math import pi, sqrt

RHO_CU = 1.72e-8        # Ω·m, cobre recocido a 20 °C (1/58 Ω·mm²/m)
MU0 = 4 * pi * 1e-7     # H/m, permeabilidad del vacío (aprox.)

def profundidad(f):
    w = 2 * pi * f
    return sqrt(2 * RHO_CU / (w * MU0))

print(round(profundidad(868e6) * 1e6, 2))  # => 2.24
print(round(profundidad(50) * 1e3, 2))  # => 9.33
```

A 868 MHz, la corriente del cobre queda en una capa de unas 2,2 µm en la superficie, mientras que a 50 Hz la capa tiene unos 9,3 mm, más que el radio de cualquier cable doméstico. Por eso en RF se usan pistas anchas, cables con el conductor plateado y antenas de tubo hueco, y por eso el coaxial tiene un conductor externo de malla o de tubo: la corriente va por la superficie. El cobre de una placa, de 35 µm de espesor, tiene de sobra para esa capa de 2 µm: la corriente de RF ocupa solo la superficie.

El efecto pelicular es el origen de la resistencia que sube con la frecuencia en un inductor o en una línea, y es una de las causas de las pérdidas de la línea de transmisión (capítulo 23 de *Electromagnetismo y ondas*) que crecen con la raíz de la frecuencia. Lo que aquí importa es la regla práctica: un conductor de RF se diseña por su superficie, no por su sección.

## Cuándo el modelo ideal deja de servir

Todo lo anterior se resume en una regla: un componente se puede tratar como ideal mientras su tamaño eléctrico sea pequeño. A 868 MHz, la longitud de onda en el aire mide unos 35 cm, así que un componente de unos pocos milímetros es menor que λ/100. En ese sentido, el componente es «pequeño» y su efecto de propagación se puede ignorar. Lo que no se puede ignorar es su reactancia parásita cuando es comparable a la que quieres: esa es la regla práctica, y no el tamaño en sí.

Para saber si lo es, compara la reactancia del componente con la de su parásito a la frecuencia de trabajo: si la inductancia propia da una reactancia de la misma magnitud que la del componente (como en el ejemplo de los 5,5 Ω frente a los 1,6 Ω), el modelo ideal no vale.

## Resumen

- Un componente real es un **circuito**: un condensador tiene ESR y ESL, una resistencia tiene inductancia y capacidad parásitas, una bobina tiene capacidad entre espiras.
- La **autorresonancia** (SRF) es el mínimo de la impedancia: por encima de ella, el condensador se comporta como bobina y la bobina como condensador.
- Un condensador grande desacopla bien en baja frecuencia; para RF se usa uno pequeño en paralelo, porque su SRF es más alta.
- El **SMD** (0402, 0603, 0805) tiene menos parásitos que los componentes de terminales largos, y el 0402 es el preferido en RF.
- El **efecto pelicular** concentra la corriente en 2 µm de cobre a 868 MHz: los conductores de RF se diseñan por su superficie.
- Un componente se modela ideal solo mientras sus parásitos no pesen frente a la reactancia que importa.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Dónde está la autorresonancia de un condensador de 10 nF con 2 nH?</summary>

Calcula la frecuencia de autorresonancia de un condensador de 10 nF con 2 nH de inductancia propia y di si puede usarse como desacoplo a 868 MHz.

Solución: f = 1/(2π√(LC)) = 1/(2π√(2·10⁻⁹ · 10⁻⁸)) = 1/(2π · 4,47·10⁻⁹) ≈ 35,6 MHz. A 868 MHz está muy por encima de su SRF, así que se comporta como una bobina de 2 nH, con una reactancia de 2π · 868·10⁶ · 2·10⁻⁹ ≈ 10,9 Ω. Compruébalo con `print(round(1 / (2 * pi * sqrt(2e-9 * 10e-9)) / 1e6, 1))` tras importar `pi` y `sqrt`. No sirve como desacoplo a esa frecuencia; para 868 MHz necesitas un condensador de pocos picofaradios y SRF alta.

</details>

<details class="ej" markdown="1">
<summary>2. Profundidad de penetración en plata</summary>

La plata tiene una resistividad de unos 1,59·10⁻⁸ Ω·m, menor que la del cobre. Calcula la profundidad de penetración a 868 MHz y compárala con la del cobre. ¿Por qué no se usa plata en las placas?

Solución: δ = √(2ρ/(ωμ0)) con ρ = 1,59·10⁻⁸ en lugar de 1,72·10⁻⁸. La relación entre ambas es √(1,59/1,72) ≈ 0,96, así que la plata tiene una capa unos un 4 % más fina y, por tanto, una resistencia superficial un poco menor. La diferencia es pequeña frente al coste y a la facilidad de oxidación de la plata; por eso la placa de RF usa cobre con un acabado de oro o de estaño. Verifícalo con `print(round(sqrt(1.59 / 1.72), 3))`, que da 0.961.

</details>

<details class="ej" markdown="1">
<summary>3. Un condensador pequeño en el desacoplo</summary>

En la placa del módulo hay un condensador de 100 nF (0603, con 1 nH de ESL) en la línea de alimentación, y el diseñador quiere añadir uno de 100 pF para 868 MHz. Explica por qué el de 100 pF es el adecuado en esa banda y calcula su SRF, suponiendo 1 nH de ESL también.

Solución: f = 1/(2π√(1·10⁻⁹ · 100·10⁻¹²)) = 1/(2π · 3,16·10⁻¹⁰) ≈ 503 MHz. Con esos valores, el condensador de 100 pF tiene su SRF por debajo de 868 MHz, así que tampoco sirve a esa frecuencia: a 868 MHz ya es una bobina. Este ejercicio muestra un error habitual: la capacidad más pequeña no garantiza mejor desacoplo, solo desplaza la SRF hacia arriba. Lo que se hace en la práctica es un condensador de 1 a 10 pF con SRF alta (y ESL baja, con el encapsulado más pequeño) y, sobre todo, cuidar las pistas hasta el pad. Verifícalo con `print(round(1 / (2 * pi * sqrt(1e-9 * 100e-12)) / 1e6))`, que da 503.

</details>
