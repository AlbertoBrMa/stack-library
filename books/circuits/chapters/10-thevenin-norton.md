# Fuentes, Thévenin y Norton

Una pila de 1,5 V que lleva meses en un cajón da 1,45 V en el multímetro y, sin embargo, el mando a distancia no funciona con ella. Un divisor de tensión que da 2,88 V en vacío cae a 1,7 V en cuanto le conectas algo. Las dos cosas tienen la misma explicación: ninguna fuente real es una fuente ideal, y todo lo que alimenta a otra cosa se comporta como una fuente ideal **con una resistencia en serie**.

En este capítulo verás por qué no existen las fuentes ideales, medirás la **resistencia interna** de una pila, usarás la **superposición** para separar el efecto de cada fuente y reducirás cualquier circuito lineal, visto desde dos puntos, a una fuente y una resistencia: los equivalentes de **Thévenin** y **Norton**. Terminarás con la **máxima transferencia de potencia** y por qué casi nunca es lo que quieres.

## Fuentes ideales y por qué no existen

En los capítulos anteriores las pilas eran **fuentes de tensión ideales**: mantienen su tensión pase la corriente que pase. Es un modelo imposible: si cortocircuitas una fuente ideal de 1,5 V con un cable de resistencia cero, Ohm da una corriente infinita, y una potencia infinita.

Su pareja es la **fuente de corriente ideal**: mantiene su corriente sea cual sea la tensión necesaria. Tampoco existe: en circuito abierto, para mantener 1 mA necesitaría una tensión infinita. En SPICE se escribe con la letra `I` (la corriente entra por su primer nodo y sale por el segundo a través de la fuente). Hay circuitos con transistores que se le parecen dentro de un margen de tensiones (libro previsto *Electrónica analógica*).

Las dos son **aproximaciones de ingeniería** que valen mientras la carga no pida algo extremo. Se hacen realistas con una resistencia: en **serie** para la de tensión, en **paralelo** para la de corriente. Y lo interesante es que ese modelo no solo describe pilas: describe **cualquier** circuito lineal visto desde dos de sus puntos.

## La resistencia interna de una pila

Una pila produce su tensión con una reacción química, y las cargas tienen que atravesar el electrolito y los electrodos para salir. Ese camino se opone a la corriente: es la **resistencia interna** `r`. El modelo de la pila es una fuente ideal `E` (la **fuerza electromotriz**, lo que mide el multímetro en vacío) en serie con `r`:

![Esquema del modelo de una pila: dentro de un recuadro discontinuo, la pila, hay una fuente ideal E y, en serie con su positivo, la resistencia interna r. Fuera del recuadro quedan los bornes (+) y (−), y entre ellos una carga R. Al lado, la fórmula de la tensión en los bornes: V = E · R / (R + r).](figures/10-battery-model.svg "Una pila real: fuente ideal E con su resistencia interna r, y una carga R en los bornes")

Sin carga no pasa corriente, `r` no tiene caída y el voltímetro lee `E` (su entrada de unos 10 MΩ apenas pide corriente). Con una carga `R`, la corriente `I = E/(R + r)` produce una caída `I·r` dentro de la pila, y en los bornes queda `V = E − I·r`. Cuanto más corriente pides, menos tensión ves.

Energizer da para sus pilas alcalinas cilíndricas nuevas una resistencia interna de unos **150 a 300 mΩ** según el tamaño (boletín técnico *Battery Internal Resistance* y hoja de datos de la E91; medida con un pulso de 505 mA), como guía y no como valor exacto. Crece a medida que la pila se gasta, porque los productos de la reacción se acumulan en los electrodos, y con el frío.

¿Cómo se mide `r` sin abrir la pila? Con dos medidas: la tensión en vacío, que es `E`, y la tensión con una carga conocida `R`. Despejando de `V = E·R/(R + r)`:

```text
 r = R · (E/V − 1)
```

Con números inventados pero razonables para una pila nueva y para una que lleva años en un cajón:

```python
def r_interna(e, v, r_carga):
    """Resistencia interna a partir de la tensión en vacío y con carga."""
    return r_carga * (e / v - 1)

print(round(r_interna(1.55, 1.52, 10), 3))  # => 0.197
print(round(r_interna(1.45, 0.90, 10), 2))  # => 6.11
```

La primera tiene unos 0,2 Ω; la segunda, más de 6 Ω. Esa es la respuesta a la pregunta del principio: la pila del cajón tiene casi la misma `E`, y el multímetro, que no pide corriente, no ve la diferencia; pero el mando pide pulsos de corriente al transmitir, y la caída en `r` le deja sin tensión. **Una pila gastada no se queda sin tensión: se queda con una resistencia interna enorme.**

!!! nota "Medir la resistencia interna con cuidado"
    Nunca midas la corriente de cortocircuito de una pila con el amperímetro: con 0,2 Ω de resistencia interna, una alcalina daría del orden de 7 A (1,5/0,2), el fusible del multímetro sufriría y la pila se calentaría. Con baterías de litio (las del móvil, las 18650) es peligroso de verdad: pueden dar corrientes aún mayores y calentarse hasta incendiarse. Para medir `r` basta una carga moderada durante unos segundos.

## Superposición

En el capítulo 9 resolviste un circuito con dos pilas. Otra forma de mirarlo es **calcular lo que hace cada pila por separado y sumar**: el principio de **superposición**, válido en cualquier circuito **lineal**. La razón es que las ecuaciones nodales son lineales: el vector de la derecha es una suma de contribuciones de cada fuente, y la solución de una suma es la suma de las soluciones.

Para «quitar» una fuente sin cambiar el resto del circuito:

- Una fuente de **tensión** apagada vale 0 V: se sustituye por un **cable** (cortocircuito).
- Una fuente de **corriente** apagada vale 0 A: se sustituye por un **circuito abierto** (se quita).

Con el circuito de la mesa del capítulo 9 (9 V a la izquierda con R1, 3 V a la derecha con R4, R2 y R5 a masa, R3 entre A y B):

```python
from fractions import Fraction

def nodos_ab(v1, v2, r1=1000, r2=1000, r3=2200, r4=1000, r5=1000):
    """Las dos ecuaciones nodales del circuito del capítulo 9, resueltas por Cramer."""
    g = [Fraction(1, r) for r in (r1, r2, r3, r4, r5)]
    a, b = g[0] + g[1] + g[2], -g[2]
    c, d = -g[2], g[2] + g[3] + g[4]
    i1, i2 = v1 * g[0], v2 * g[3]
    det = a * d - b * c
    return (i1 * d - b * i2) / det, (a * i2 - c * i1) / det

va9, _ = nodos_ab(9, 0)
va3, _ = nodos_ab(0, 3)
print(float(va9), float(va3), float(va9 + va3))  # => 3.796875 0.234375 4.03125
print(float(nodos_ab(9, 3)[0]))  # => 4.03125
print(round(float(nodos_ab(9, 3)[0]) ** 2, 2), round(float(va9**2 + va3**2), 2))  # => 16.25 14.47
```

(Para un sistema de 2×2 basta la **regla de Cramer**: cada incógnita es un cociente de «determinantes» de 2×2, `a·d − b·c`. Para más incógnitas, la eliminación gaussiana del capítulo 9 es mucho más eficiente.)

De los 4,03 V de VA, 3,80 los pone la pila de 9 V y 0,23 la de 3 V. ngspice lo confirma: la orden `alter` cambia el valor de una fuente entre dos análisis.

```spice
superposicion en el circuito del capitulo 9
V1 p9 0 9
V2 p3 0 3
R1 p9 A 1k
R2 A 0 1k
R3 A B 2.2k
R4 B p3 1k
R5 B 0 1k
.control
op
print v(A)  $ => 4,03125 V
alter V2 dc=0
op
print v(A)  $ => 3,796875 V
alter V2 dc=3
alter V1 dc=0
op
print v(A)  $ => 0,234375 V
.endc
.end
```

Cuidado: **la potencia no se superpone**, porque `V²/R` no es lineal. En R2, con las dos pilas, se disipan 16,25 mW; sumando las potencias de cada pila por separado saldrían 14,47 mW (la última línea del cálculo, en mW). Superpón tensiones y corrientes, y calcula la potencia al final.

## El equivalente de Thévenin

Ahora la idea central. Toma cualquier circuito de resistencias y fuentes, elige dos puntos (dos **terminales**) y olvídate de lo que hay dentro. El **teorema de Thévenin** dice que, visto desde esos terminales, **el circuito se comporta exactamente como una fuente ideal `Vth` en serie con una resistencia `Rth`**: cualquier carga verá la misma tensión y la misma corriente.

¿Por qué? Porque el circuito es lineal: si conectas a los terminales una fuente de prueba, por superposición la relación entre la tensión `V` de los terminales y la corriente `I` que sale es una recta, `V = Vth − Rth·I`. `Vth` es la tensión con `I = 0` (circuito abierto) y `Rth` la pendiente: cuánto baja la tensión por cada amperio que pides. Eso es una fuente con una resistencia en serie.

Hay tres formas de obtener los dos números:

1. **Vth = tensión en circuito abierto**: lo que mide el voltímetro entre los terminales sin nada conectado.
2. **Rth = resistencia vista con las fuentes apagadas**: cortocircuitas las fuentes de tensión, abres las de corriente y calculas la resistencia entre los terminales con las reglas de serie y paralelo.
3. **Rth = Vth / Icc**, donde `Icc` es la corriente de **cortocircuito** entre los terminales. O, si no puedes cortocircuitar, con la tensión en vacío y la tensión con una carga conocida, como con la pila.

Aplicado al divisor del capítulo 8 (9 V, 10 kΩ arriba y 4,7 kΩ abajo), visto desde el punto medio y masa:

![Dos esquemas, uno al lado del otro, con una flecha del primero al segundo. A la izquierda, el divisor: una pila de 9 V, una resistencia de 10 kΩ arriba hasta la salida y otra de 4,7 kΩ de la salida a masa. A la derecha, su equivalente de Thévenin: una fuente Vth de 2,878 V en serie con Rth de 3,197 kΩ hasta la salida, y la masa abajo.](figures/10-thevenin-divider.svg "El divisor de 10 kΩ y 4,7 kΩ y su equivalente de Thévenin visto desde la salida")

- `Vth`: en vacío es un divisor, `9·4,7/14,7 = 2,878 V`.
- `Rth`: con la pila cortocircuitada, las dos resistencias quedan en paralelo entre la salida y masa: `10·4,7/14,7 = 3,197 kΩ`.

```python
def paralelo(*rs):
    return 1 / sum(1 / r for r in rs)

vth, rth = 9 * 4.7 / 14.7, paralelo(10e3, 4.7e3)
print(round(vth, 3), round(rth, 1))  # => 2.878 3197.3
print(round(vth * 4.7e3 / (rth + 4.7e3), 3))  # => 1.713
print(round(vth / rth * 1000, 3))  # => 0.9
```

Con 4,7 kΩ, la salida cae a 1,71 V: el **efecto de carga** del capítulo 8, explicado de un vistazo. La salida del divisor es una fuente de 2,88 V detrás de 3,2 kΩ, y cualquier carga comparable la hunde. La corriente de cortocircuito, 0,9 mA, es la de 9 V por la resistencia de arriba.

ngspice puede calcular `Rth` directamente con la orden `tf` (*transfer function*), que da la ganancia en continua entre una fuente y una salida, la resistencia de entrada vista por la fuente y la **resistencia de salida** vista desde el nodo de salida, que es `Rth`:

```spice
thevenin del divisor 10k / 4,7k
V1 p 0 9
R1 p out 10k
R2 out 0 4.7k
.control
op
print v(out)  $ => 2,878 V
tf v(out) V1
print output_impedance_at_v(out)  $ => 3,197 k
print transfer_function  $ => 0,3197
.endc
.end
```

## El equivalente de Norton

El mismo circuito admite una segunda descripción: una **fuente de corriente ideal `In` en paralelo con una resistencia `Rn`**. Es el **equivalente de Norton**. La relación con el de Thévenin es inmediata:

```text
 In = Vth / Rth   (la corriente de cortocircuito)
 Rn = Rth         (la misma resistencia)
```

Para el divisor, 0,9 mA en paralelo con 3,197 kΩ. En vacío, los 0,9 mA pasan por la resistencia y dan 2,878 V, la misma `Vth`; en cortocircuito, van todos por el cable: la misma `Icc`.

Pasar de uno a otro es la **transformación de fuente** que usaste en el capítulo 9: la pila con su resistencia en serie, `(9 − Vt)/100`, se convirtió en una corriente `9/100` entrando al nodo más una conductancia `1/100` hacia masa. Por eso el nodal es tan cómodo: se lleva bien con fuentes de corriente, y toda fuente de tensión con resistencia en serie se convierte en una.

Thévenin es más natural cuando la resistencia es pequeña frente a la carga (una pila: casi una fuente de tensión); Norton, cuando es grande (un fotodiodo, que da una corriente casi fija).

## Máxima transferencia de potencia

¿Qué carga saca más potencia de una fuente con resistencia `Rth`? Con una carga muy pequeña la tensión en ella es casi cero; con una muy grande no pasa corriente. En medio hay un máximo:

```text
 P(RL) = Vth² · RL / (Rth + RL)²
```

El máximo está en **RL = Rth**. Sin derivadas (llegan en el capítulo 14): divide arriba y abajo por `RL` y queda `P = Vth² / (RL + 2·Rth + Rth²/RL)`. Maximizar P es minimizar el denominador, y la suma `RL + Rth²/RL` es mínima cuando sus dos términos son iguales, `RL = Rth²/RL`, es decir, `RL = Rth`. Un barrido con valores de la serie E12 lo confirma para el divisor:

```python
def potencia(rl, vth=vth, rth=rth):
    return vth**2 * rl / (rth + rl) ** 2

cargas = (1e3, 2.2e3, 3.3e3, 4.7e3, 10e3)
print([round(potencia(rl) * 1000, 3) for rl in cargas])  # => [0.47, 0.625, 0.647, 0.624, 0.475]
print(round(vth**2 / (4 * rth) * 1000, 4))  # => 0.6474
```

Con 3,3 kΩ, el valor E12 más cercano a 3,197 kΩ, sale casi el máximo teórico, `Vth²/(4·Rth) = 0,647 mW`.

Ahora la parte que de verdad importa: en ese punto, **la mitad de la potencia se pierde dentro de la fuente**. La corriente es la misma en `Rth` y en `RL`, y si las dos resistencias son iguales, disipan lo mismo: el rendimiento es del 50 %. Por eso casi nunca diseñas para la máxima transferencia:

- Una pila o una fuente de alimentación se diseña para `RL` mucho mayor que `r`, para que casi toda la energía llegue a la carga. Una alcalina «adaptada» a 0,2 Ω estaría casi en cortocircuito; una de litio, en peligro.
- Un amplificador de audio tiene una resistencia de salida muy inferior a los 8 Ω del altavoz: así controla bien el cono y no desperdicia la mitad de la potencia.
- La adaptación sí se busca con señales débiles o cuando reflejar energía es un problema: antenas y cables de radiofrecuencia (los 50 Ω de un coaxial). Lo verás con la impedancia, en la parte IV.

## En la mesa

Dos prácticas. Material: una pila AA alcalina (mejor nueva) y otra vieja si tienes, un portapilas, una resistencia de 10 Ω de **1/2 W**, una pila de 9 V, resistencias de 10 kΩ y 4,7 kΩ (5 %), el multímetro.

**1. La resistencia interna de una pila AA.** Mide la tensión de la pila en vacío (`E`) en la escala de 2 V (o la que dé 1 mV de resolución). Conecta la resistencia de 10 Ω entre los bornes y mide de nuevo, rápido: con unos 150 mA, la resistencia disipa hasta 0,26 W (por eso de 1/2 W) y la pila se gasta. No la dejes conectada más de unos segundos. Calcula `r` con `r_interna`.

```python
def con_carga(e, r, carga=10):
    v = e * carga / (carga + r)
    return round(v, 3), round(1000 * (e - v))

print(con_carga(1.5, 0.15), con_carga(1.6, 0.3))  # => (1.478, 22) (1.553, 47)
print(round(1.6**2 / 10, 2))  # => 0.26
print(round(10 * 0.001 / 1.5 * 1000, 1))  # => 6.7
```

Si `r` está entre los 0,15 y 0,3 Ω de Energizer y `E` entre 1,5 y 1,6 V, la caída al poner la carga debería estar entre **22 y 47 mV**. Es poca diferencia, y por eso esta medida es delicada:

- Cada milivoltio de error en la diferencia cambia `r` en unos 7 mΩ (un 3 % de 0,2 Ω). Como las dos lecturas están en la misma escala, el error de ganancia del multímetro casi se cancela al restar; lo que cuenta es la resolución de la última cifra.
- La resistencia de 10 Ω tiene un ±5 %, que pasa tal cual a `r`.
- Muelles, cables y contactos suman resistencia que el cálculo atribuye a la pila. Mide con las puntas directamente en los bornes.

Si sale bastante más de 0,3 Ω, no es un error: es una pila usada. Repite con la pila vieja y compara.

**2. El Thévenin del divisor.** Monta el divisor de 9 V con 10 kΩ arriba y 4,7 kΩ abajo y mide:

- `Vth`: la tensión de salida sin carga.
- `Icc`: el multímetro en la escala de mA (o 2 mA), **en serie** entre la salida y masa. Aquí sí puedes cortocircuitar, porque la resistencia de 10 kΩ limita la corriente a menos de 1 mA. (Con la pila sola, nunca.)
- La tensión con una carga de 4,7 kΩ.

```python
from itertools import product

def divisor(v, r1, r2, rl=None):
    vth, rth = v * r2 / (r1 + r2), paralelo(r1, r2)
    return vth, rth, (vth * rl / (rth + rl) if rl else None)

casos = [divisor(9, 10e3 * (1 + a), 4.7e3 * (1 + b), 4.7e3 * (1 + c))
         for a, b, c in product((-0.05, 0.05), repeat=3)]
def extremos(i, nd=3):
    return round(min(x[i] for x in casos), nd), round(max(x[i] for x in casos), nd)

print(extremos(0), extremos(1, 0), extremos(2))  # => (2.685, 3.077) (3037.0, 3357.0) (1.578, 1.856)
print(round(9 / 10.5e3 * 1000, 3), round(9 / 9.5e3 * 1000, 3))  # => 0.857 0.947
```

Con una pila de 9 V justos, deberías medir `Vth` entre 2,69 y 3,08 V (2,878 nominal), `Icc` entre 0,86 y 0,95 mA y entre 1,58 y 1,86 V con la carga (1,713 nominal). Si tu pila da otra tensión, multiplica por `V/9`. `Rth = Vth/Icc` con tus medidas debería salir cerca de 3,2 kΩ. El voltímetro (unos 10 MΩ frente a 3,2 kΩ: un 0,03 %) y la pequeña resistencia del amperímetro frente a 10 kΩ apenas alteran el resultado.

## Avería

Tienes una linterna de dos pilas AA que no enciende. Mides cada pila suelta: 1,46 V y 1,44 V, que parecen bien. Montas en la mesa una de ellas con la carga de 10 Ω de la práctica y mides: 0,62 V. La otra, con la misma carga, da 1,39 V. ¿Qué pasa y qué harías?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La medida en vacío no dice nada del estado de la pila: el voltímetro no pide corriente, así que no ve la resistencia interna. La medida con carga sí:

```python
print(round(r_interna(1.46, 0.62, 10), 1))  # => 13.5
print(round(r_interna(1.44, 1.39, 10), 2))  # => 0.36
```

La primera tiene unos 13,5 Ω: está agotada, aunque «tenga tensión». La segunda, 0,36 Ω: usada, pero sirve. En una linterna, que pide cientos de mA, la caída en 13,5 Ω se come casi toda la tensión, y en serie la pila mala limita la corriente de las dos.

El razonamiento general: **para saber si una fuente sirve, mídela con una carga parecida a la real.** Algunos multímetros tienen una prueba de pilas que mete una carga interna. Y cambia las dos a la vez: con una nueva y una vieja en serie, la vieja se agota del todo antes.
</details>

## Resumen

- Una fuente real de tensión es una ideal con una resistencia en serie; una de corriente, una ideal con una resistencia en paralelo.
- La **resistencia interna** de una pila (de 150 a 300 mΩ en una alcalina nueva, según Energizer) crece al gastarse: `r = R·(E/V − 1)`. Una pila gastada conserva la tensión en vacío y pierde la capacidad de dar corriente.
- **Superposición**: en un circuito lineal, la respuesta a varias fuentes es la suma de las respuestas a cada una (tensión apagada → cable, corriente apagada → abierto). La potencia no se superpone.
- **Thévenin**: cualquier circuito lineal visto desde dos terminales es `Vth` (tensión en vacío) con `Rth` en serie (resistencia con las fuentes apagadas, o `Vth/Icc`). **Norton**: `In = Vth/Rth` con `Rth` en paralelo.
- La **máxima transferencia de potencia** se da con `RL = Rth`, con un rendimiento del 50 %. Para alimentar algo quieres `RL ≫ Rth`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un circuito lineal da 5 V en vacío entre dos terminales y 4 V con una carga de 1 kΩ. ¿Cuánto vale su Thévenin? ¿Qué corriente daría en cortocircuito y qué tensión con 4 kΩ?</summary>

`Vth = 5 V`. Con 1 kΩ hay 4 V, así que pasan 4 mA y en `Rth` caen 5 − 4 = 1 V: `Rth = 1 V / 4 mA = 250 Ω` (la misma fórmula de la pila: `1000·(5/4 − 1)`).

```python
rth = 1000 * (5 / 4 - 1)
print(rth, 5 / rth * 1000, round(5 * 4000 / (rth + 4000), 3))  # => 250.0 20.0 4.706
```

En cortocircuito, `5/250 = 20 mA`; con 4 kΩ, 4,706 V. Con solo dos medidas has caracterizado el circuito para cualquier carga, sin saber qué hay dentro. Ese es el valor práctico del teorema.
</details>

<details class="ej" markdown="1">
<summary>2. En el circuito de dos pilas del capítulo 9, calcula el Thévenin visto desde el nodo B y masa, y compruébalo con <code>tf</code> de ngspice.</summary>

`Vth` es la tensión de B con el circuito tal cual (nada conectado de más): 1,96875 V. Para `Rth`, cortocircuita las dos pilas: R1 y R2 quedan en paralelo (500 Ω) desde A a masa, en serie con R3 (2,2 kΩ) hasta B, y desde B también hay R4 y R5 a masa (cada una 1 kΩ, que en paralelo dan 500 Ω):

```python
rth_b = paralelo(500 + 2200, 1000, 1000)
print(round(rth_b, 3))  # => 421.875
```

```spice
thevenin del circuito de dos pilas visto desde B
V1 p9 0 9
V2 p3 0 3
R1 p9 A 1k
R2 A 0 1k
R3 A B 2.2k
R4 B p3 1k
R5 B 0 1k
.control
op
print v(B)  $ => 1,96875 V
tf v(B) V2
print output_impedance_at_v(B)  $ => 421,875
.endc
.end
```

Cualquier cosa que conectes entre B y masa verá una fuente de 1,97 V detrás de 422 Ω. Por ejemplo, el voltímetro de 10 MΩ baja la lectura en un 0,004 %: inapreciable.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un cable USB fino tiene 0,5 Ω entre ida y vuelta, y el cargador da 5,1 V con una resistencia interna de 0,1 Ω. El móvil pide 2 A. ¿Qué tensión le llega? ¿Qué potencia se pierde por el camino?</summary>

Visto desde el conector del móvil, cargador y cable son un Thévenin de `Vth = 5,1 V` y `Rth = 0,1 + 0,5 = 0,6 Ω`. Si el móvil pide 2 A (lo modelamos como una carga de corriente fija):

```python
i, rth_usb = 2, 0.6
print(round(5.1 - i * rth_usb, 2), round(i**2 * rth_usb, 2))  # => 3.9 2.4
```

Le llegarían 3,9 V y se perderían 2,4 W en el cable y el cargador. En la práctica el móvil detecta que la tensión baja y **reduce la corriente** que pide: por eso carga más lento con un cable fino (capítulo 4). El Thévenin da el límite: 0,6 V menos por cada amperio.
</details>