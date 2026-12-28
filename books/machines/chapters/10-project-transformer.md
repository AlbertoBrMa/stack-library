# Proyecto de mesa: caracterizar un transformador a tensión reducida

En este proyecto vas a sacar el circuito equivalente de un transformador real, el de referencia de la parte II (230 V a 2 × 12 V, 6 VA), **sin conectarlo nunca a la red**. Medirás las resistencias de sus devanados, su relación de espiras y la polaridad, harás los ensayos de vacío y de cortocircuito del capítulo 7 a unos pocos voltios desde el generador de funciones, barrerás la frecuencia para separar la resistencia del devanado de su inductancia, y comprobarás con un ensayo en carga que el modelo predice lo que mides. Al final tendrás una tabla con los parámetros de **tu** transformador, comparada con la del libro.

Repasa antes el capítulo 6 (la tensión fija el flujo, circuito equivalente, polaridad), el capítulo 7 (ensayos, por unidad, por qué Xcc no se mide en un transformador pequeño) y, para las medidas con el osciloscopio, el capítulo 20 de *Circuitos*.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**: con el libro, la hoja de datos de tu transformador si la tienes, el osciloscopio y una libreta. Las pistas están plegadas; ábrelas solo cuando lleves un rato atascado. Y respeta estas normas, que no son negociables:

    - **El transformador no se conecta a la red en ningún momento**, ni «un segundo para ver si funciona». Si está montado en una placa con clavija o portafusibles de red, desmóntalo o usa otro.
    - **El generador se conecta siempre al devanado de 230 V**, el de muchas espiras. Así, en cualquier otro devanado aparece la tensión del generador dividida por 16: menos de medio voltio. Si lo conectas a un devanado de 12 V, el de 230 V se convierte en el secundario de un elevador y daría 16 veces la tensión del generador: con 7 V, más de 100 V. Por encima de 25 V en alterna, la ITC-BT-36 del Reglamento Electrotécnico para Baja Tensión ya exige protección contra los contactos directos en un circuito de muy baja tensión; aquí no hay ninguna.
    - **Nada de fuentes de continua en los devanados.** Una corriente continua magnetiza el núcleo, y al cortarla, la energía guardada sale como un pico de tensión que en el devanado de 230 V puede ser de cientos de voltios. El multímetro en ohmios no es peligroso (su corriente es de miliamperios o menos), una fuente de laboratorio sí.
    - Antes de cada etapa, **calcula** la tensión que esperas en cada devanado y anótala.

## Lo que necesitas

- El **transformador de referencia**: uno de red para circuito impreso, 230 V a 2 × 12 V, entre 4 y 10 VA. Cualquiera de esa familia vale; los números cambiarán, el método no.
- **Generador de funciones** con salida de 50 Ω y al menos 20 V de pico a pico en vacío (la mayoría dan 20 V pp en vacío, 10 V pp sobre 50 Ω).
- **Osciloscopio** de dos canales con funciones matemáticas (resta, multiplicación) y medidas de valor eficaz, media y desfase. Sondas en ×1 para las tensiones de milivoltios y ×10 para el resto.
- **Multímetro** con escala de 200 Ω o menos, para las resistencias de los devanados.
- Resistencias de medida: **100 Ω y 1 kΩ al 1 %**, de ¼ W. Para el ensayo en carga, **24 Ω** (dos de 47 Ω en paralelo valen: 23,5 Ω).
- Cables cortos y gruesos para cortocircuitar los secundarios, y una placa de prototipos o regletas.
- Un termómetro de ambiente, para anotar la temperatura a la que mides las resistencias.

## Las medidas esperadas

Todos los valores salen del modelo del transformador de referencia de los capítulos 6 y 7 (simulado más abajo, con el generador de 7,07 V eficaces y su resistencia interna de 50 Ω), no de una medida. El margen dice cuánto pueden variar entre transformadores de esta familia y por las tolerancias de los instrumentos; si te sales mucho, no es necesariamente una avería: es tu transformador, y es lo que quieres medir.

| Etapa | Medida | Valor esperado | Margen razonable |
|---|---|---|---|
| 1 | Resistencia del devanado de 230 V | 612 Ω | 300 a 1.000 Ω |
| 1 | Resistencia de cada devanado de 12 V | 4,8 Ω | 2 a 8 Ω |
| 2 | Tensión en el devanado de 230 V, secundarios abiertos | 7,07 V | ±3 % (generador) |
| 2 | Tensión en cada secundario | 0,439 V | ±10 % |
| 2 | Relación medida V1/V2 | 16,08 | 15 a 20 |
| 3 | Corriente de vacío a 50 Hz (1 kΩ de medida) | 0,60 mA | 0,4 a 3 mA |
| 3 | Potencia de vacío a 50 Hz | 0,59 mW | muy variable |
| 4 | Tensión en el devanado en cortocircuito | 6,30 V | ±10 % |
| 4 | Corriente de cortocircuito | 5,16 mA | ±20 % |
| 4 | Rcc del ensayo | 1.219 Ω | ±3 % de la de continua |
| 5 | Secundarios en paralelo con 24 Ω: V2/V1 | 0,0519 | ±5 % de la predicción con tu Rcc |

```spice
Proyecto 10: ensayos del transformador de referencia desde el generador
* Transformador de referencia con sus dos secundarios
.subckt trafo p q s1 r1 s2 r2
Rp p a 612
Rfe a q 130k
L1 a q 36.6
L2 x1 r1 0.1435
R2a s1 x1 4.8
L3 x2 r2 0.1435
R2b s2 x2 4.8
K12 L1 L2 0.999
K13 L1 L3 0.999
K23 L2 L3 0.999
.ends
* Etapa 2: relacion, con los secundarios abiertos
Va ga 0 sin(0 10 50)
Rga ga pa 50
Xa pa 0 sa1 0 sa2 0 trafo
Rla sa1 0 1g
Rlb sa2 0 1g
* Etapa 4: cortocircuito de los dos secundarios, 100 ohmios de medida
Vc gc 0 sin(0 10 50)
Rgc gc gc1 50
Rsc gc1 pc 100
Xc pc 0 sc1 0 sc2 0 trafo
Rcc1 sc1 0 1m
Rcc2 sc2 0 1m
* Etapa 5: secundarios en paralelo con 24 ohmios
Vd gd 0 sin(0 10 50)
Rgd gd pd 50
Xd pd 0 sd 0 sd 0 trafo
Rld sd 0 24
.control
tran 20u 600m
meas tran v1a rms v(pa) from=500m to=600m
meas tran v2a rms v(sa1) from=500m to=600m
let icc_ = (v(gc1)-v(pc))/100
let pcc_ = v(pc)*icc_
meas tran vcc rms v(pc) from=500m to=600m
meas tran icc rms icc_ from=500m to=600m
meas tran pcc avg pcc_ from=500m to=600m
meas tran v1d rms v(pd) from=500m to=600m
meas tran v2d rms v(sd) from=500m to=600m
print v1a  $ => 7,067 V
print v2a  $ => 0,4394 V
print vcc  $ => 6,297 V
print icc  $ => 5,162 mA
print pcc  $ => 32,48 mW
print v1d  $ => 7,020 V
print v2d  $ => 0,3640 V
.endc
.end
```

La corriente y la potencia de vacío de la tabla salen de la simulación del capítulo 7 (la del transformador sano de su avería, con el mismo generador y 1 kΩ de medida). Las cuentas que convierten esas tensiones en las cifras de la tabla, en la solución.

## Etapa 1: las resistencias de los devanados

Con el transformador suelto y el multímetro en ohmios, identifica los devanados (la hoja de datos o la serigrafía de la carcasa dicen qué patillas son el primario y cada secundario; si no, el de muchos cientos de ohmios es el de 230 V) y mide la resistencia de cada uno. Anota la temperatura ambiente. Mide también entre el primario y cada secundario: tiene que salir circuito abierto (es un transformador de seguridad, con aislamiento doble entre ellos).

<details class="ej" markdown="1">
<summary>Pista: el multímetro marca 0,3 Ω en un devanado de 12 V que debería tener 5</summary>

Con resistencias de pocos ohmios, la de las puntas del multímetro (unas décimas de ohmio) pesa. Junta las puntas, anota lo que marca y réstalo a cada medida, o usa la función de puesta a cero relativa del multímetro si la tiene. Si aun así sale mucho menos de lo esperado, mira si has medido entre dos patillas de devanados distintos que la placa une.
</details>

## Etapa 2: relación de espiras y polaridad

Todas las etapas usan el mismo montaje, cambiando la resistencia de medida y lo que se conecta a los secundarios:

![Esquema eléctrico del montaje de medida. El generador de funciones, una fuente senoidal de 7,07 V eficaces y 50 Hz con su resistencia interna de 50 Ω, alimenta el devanado de 230 V del transformador a través de una resistencia de medida Rmedida. El canal 2 del osciloscopio se conecta entre el generador y Rmedida, y el canal 1, entre Rmedida y el devanado; las masas de las sondas van a la masa del generador, en el extremo inferior del devanado. Los dos secundarios de 12 V quedan a la derecha, abiertos, en cortocircuito o con la carga de 24 Ω según la etapa. Una nota dice que la corriente es la diferencia entre CH2 y CH1 dividida por Rmedida, de 1 kΩ en vacío y 100 Ω en cortocircuito.](figures/10-bench-setup.svg "El montaje de todas las etapas: el generador siempre en el devanado de 230 V, con una resistencia de medida para ver la corriente")

En esta etapa no hay resistencia de medida (el generador va directo al devanado) y el canal 2 no va donde dice la figura, sino a un secundario. Generador en senoide de 50 Hz y amplitud máxima, conectado al devanado de 230 V. Canal 1 en ese devanado; canal 2 en un secundario, con la sonda en ×1 (son unos 440 mV). Mide los valores eficaces y el desfase; marca con un rotulador el extremo del secundario que va en fase con el extremo del primario conectado a la punta del canal 1. Repite con el otro secundario. Después ponlos en serie, punto con no punto, y comprueba que la tensión se suma.

La relación que mides, V1/V2 en vacío, no es exactamente la de espiras: la corriente de vacío cae un poco en R1. Con este transformador, la diferencia es de un 0,7 %.

<details class="ej" markdown="1">
<summary>Pista: el canal 2 sale con mucho ruido y una senoide deformada</summary>

Medio voltio es poco para una sonda en ×10 (el osciloscopio lo ve como 44 mV), y la masa de la sonda, si no es la misma que la del generador, se convierte en una antena de 50 Hz. Pon la sonda en ×1, une las dos masas de las sondas al mismo extremo del primario (el de la masa del generador) y conecta el otro extremo del secundario a ese mismo punto: el secundario está aislado, así que referirlo a esa masa no cambia nada y le quita el ruido. Activa el promediado del osciloscopio si aun así se ve borroso.
</details>

## Etapa 3: vacío y barrido de frecuencia

Intercala la resistencia de 1 kΩ entre el generador y el devanado de 230 V, con los secundarios abiertos. Canal 1 en el devanado, canal 2 en el extremo del generador de la resistencia; con la resta (canal 2 menos canal 1) y dividiendo por 1.000, tienes la corriente. Mide su valor eficaz, el desfase respecto a la tensión del devanado y la potencia media (el producto de las dos curvas con la función matemática).

Después **cambia la frecuencia**: 10, 20, 50, 100 y 200 Hz, con la misma amplitud del generador, y anota |Z| = V/I del devanado en cada una. A frecuencias bajas, la reactancia magnetizante baja y la resistencia del devanado manda; a frecuencias altas, manda la reactancia. Con el modelo:

![Gráfica en escala logarítmica de la impedancia del devanado de 230 V del transformador de referencia con los secundarios abiertos, frente a la frecuencia, de 5 Hz a 500 Hz, según el modelo lineal del libro. A 5 Hz vale 1,3 kΩ, poco más del doble de la resistencia del devanado, que ahí pesa mucho; luego sube con una pendiente de una década por década: 2,4 kΩ a 10 Hz, 11,5 kΩ a 50 Hz y 43,6 kΩ a 200 Hz, marcados con puntos. Por encima de 200 Hz se curva un poco hacia abajo, porque empieza a pesar la resistencia de pérdidas en el hierro de 130 kΩ en paralelo. Una línea discontinua horizontal marca los 612 Ω de la resistencia del devanado y otra, inclinada, la reactancia de la inductancia magnetizante de 36,6 H sola.](figures/10-winding-impedance.svg "Impedancia del devanado de 230 V en vacío: a frecuencia baja manda la resistencia, a frecuencia alta la inductancia magnetizante")

!!! nota "La inductancia magnetizante que midas será menor"
    Con 7 V en un devanado de 230 V a 50 Hz, el núcleo trabaja al 3 % de su flujo nominal (capítulo 6). A inducciones tan bajas, la permeabilidad de la chapa es mucho menor que en el punto de trabajo nominal (es la **permeabilidad inicial**, al pie de la curva de magnetización del capítulo 2), así que la Lm que midas puede ser varias veces menor que los 36,6 H del modelo, que representan el punto nominal. No es un error de medida: es la no linealidad del hierro, vista desde abajo. Al bajar la frecuencia, el flujo sube (V/f) y la Lm medida debería crecer un poco.

<details class="ej" markdown="1">
<summary>Pista: cómo sacar Lm y Rfe de una medida de vacío</summary>

Con V, I y el desfase φ entre ellos, la impedancia compleja del devanado es Z = (V/I)·(cos φ + j·sin φ). Réstale la resistencia R1 que mediste en continua: lo que queda es la rama magnetizante, Rfe en paralelo con jXm. Pásala a admitancia (1/Z): su parte real es 1/Rfe y su parte imaginaria, con signo menos, 1/Xm. Hazlo en Python con `complex`; el código de la solución lo hace con los valores del modelo. Con potencias de décimas de milivatio, Rfe sale con mucho error: lo importante de esta etapa es Lm.
</details>

## Etapa 4: ensayo de cortocircuito

Cambia la resistencia de medida por la de 100 Ω y cortocircuita **los dos** secundarios, cada uno con su cable corto. Mide como en la práctica del capítulo 7: tensión del devanado, corriente, potencia. Calcula Zcc y Rcc y compara Rcc con la que predicen tus resistencias de continua: R1 + a²·(R2a ∥ R2b).

<details class="ej" markdown="1">
<summary>Pista: Xcc sale imaginaria (la raíz de un número negativo)</summary>

Zcc y Rcc son casi iguales (el ángulo de Zcc es de unos 2°), y un error del 1 % en la potencia basta para que Rcc salga mayor que Zcc. Es lo que el capítulo 7 avisaba: en un transformador tan pequeño, Xcc no se mide con un ensayo a 50 Hz. Quédate con Rcc, que es lo que domina su comportamiento, y anota Xcc como «no medible».
</details>

## Etapa 5: ensayo en carga

Une los dos secundarios en paralelo, **punto con punto** (con la polaridad de la etapa 2: si los unes al revés, cortocircuitas uno con otro), y conéctales la carga de 24 Ω. Generador directo al devanado de 230 V, sin resistencia de medida. Mide V1 y V2 y calcula V2/V1. Ahora predícelo con tu modelo: la relación en vacío de la etapa 2 por el divisor de tensión entre la Rcc referida al secundario y la carga. Si las dos cifras coinciden en unos pocos por ciento, el modelo que has sacado sirve: con él podrías calcular la tensión de este transformador a 230 V con cualquier carga, sin haberlo enchufado nunca.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué un ensayo a 7 V predice lo que pasa a 230 V?</summary>

Porque la parte del modelo que decide la caída en carga, Rcc, es lineal: la resistencia del cobre no depende de la tensión. Lo único no lineal es la rama magnetizante, y en el circuito aproximado cuelga de la entrada, sin afectar a la caída. A 230 V, la corriente de vacío será mayor de lo que dice tu Lm de baja inducción (y deformada, capítulo 6), y las pérdidas en el hierro también; para eso necesitarías un ensayo de vacío a tensión nominal, que este libro deja en simulación.
</details>

## Avería

Otra persona hace el mismo proyecto con un transformador idéntico al tuyo. Sus resistencias de continua coinciden con las tuyas, la relación también, pero su ensayo de cortocircuito da 6,53 V, 3,60 mA y 23,4 mW, y su ensayo en carga da un V2/V1 casi igual al tuyo. ¿Qué ha hecho distinto?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Con sus números:

```python
import math, cmath

V, I, P = 6.533, 3.598e-3, 23.43e-3
print(round(V / I), round(P / I ** 2))  # => 1816 1810
a = 15.97
print(round(612 + a ** 2 * 4.8), round(612 + a ** 2 * 2.4))  # => 1836 1224
```

Su Rcc es de unos 1.810 Ω, casi exactamente R1 más **un solo** secundario referido (1.836 Ω), no los dos en paralelo (1.224 Ω). Solo ha cortocircuitado uno de los dos secundarios; el otro ha quedado abierto (o su cable no hace contacto). Como el ensayo en carga lo hizo con los dos en paralelo, ahí todo cuadra. Una simulación con un secundario abierto da exactamente esas medidas:

```spice
Cortocircuito con un solo secundario puenteado
.subckt trafo p q s1 r1 s2 r2
Rp p a 612
Rfe a q 130k
L1 a q 36.6
L2 x1 r1 0.1435
R2a s1 x1 4.8
L3 x2 r2 0.1435
R2b s2 x2 4.8
K12 L1 L2 0.999
K13 L1 L3 0.999
K23 L2 L3 0.999
.ends
Ve ge 0 sin(0 10 50)
Rge ge ge1 50
Rse ge1 pe 100
Xe pe 0 se1 0 se2 0 trafo
Rce1 se1 0 1m
Rce2 se2 0 1g
.control
tran 20u 600m
let ie_ = (v(ge1)-v(pe))/100
let pe_ = v(pe)*ie_
meas tran ve rms v(pe) from=500m to=600m
meas tran ie rms ie_ from=500m to=600m
meas tran pe avg pe_ from=500m to=600m
print ve  $ => 6,533 V
print ie  $ => 3,598 mA
print pe  $ => 23,43 mW
.endc
.end
```

La lección: antes de dar por buena una medida, compárala con la predicción de una medida independiente (aquí, las resistencias de continua de la etapa 1). Cuando no cuadran, el número que se desvía suele señalar qué conexión falta: 1.836 frente a 1.224 Ω no es un error aleatorio, es «un devanado en lugar de dos».
</details>

## Para ir más allá

- **El flujo nominal a tensión reducida.** El flujo depende de V/f (capítulo 6): con 7 V, a 1,5 Hz llegarías al flujo nominal. A esa frecuencia, R1 pesa tanto como la reactancia, así que la tensión que magnetiza no es la de bornes, sino la de bornes menos R1·i. Con el osciloscopio en modo XY y la integral de (v − R1·i) en el eje Y (con la función matemática, si tu osciloscopio integra, o con los datos exportados a Python) frente a i en el eje X, verás el lazo λ-i del núcleo: la curva de histéresis del capítulo 2, de tu propio transformador. El secundario seguirá dando la tensión del generador entre 16.
- **La corriente de conexión.** Con el generador en ráfagas (*burst*) de unos ciclos que empiecen en el cruce por cero, y la frecuencia baja que lleve el núcleo cerca del flujo nominal, puedes ver el primer pico de corriente mayor que los siguientes, como en la simulación del capítulo 6.
- **Comparar con la hoja de datos.** Si tu transformador tiene hoja, busca su tensión en vacío y su rendimiento o sus pérdidas, y compáralos con lo que predice tu modelo a 230 V (calculado, no medido).

## Solución

<details class="ej" markdown="1">
<summary>Cálculos, simulación y por qué sale cada valor</summary>

**Etapa 2.** El generador de 10 V de pico tiene 50 Ω de resistencia interna, y el devanado en vacío es una impedancia de unos 11,5 kΩ, así que en bornes quedan 7,07 V. En el secundario, la tensión inducida menos nada (no hay carga), dividida por la relación de espiras; la caída de la corriente de vacío en R1 hace que la relación medida sea algo mayor que la de espiras:

```python
v1a, v2a = 7.067, 0.4394
print(round(v1a / v2a, 2), round((v1a / v2a / a - 1) * 100, 1))  # => 16.08 0.7
```

**Etapa 3.** Con el modelo lineal, la impedancia del devanado en vacío es R1 + jXd1 + (Rfe ∥ jXm); el barrido de la figura y la comprobación del método de la pista:

```python
R1, Ld1, Lm, Rfe = 612.0, 36.6e-3, 36.5634, 130e3

def z_vacio(f):
    w = 2 * math.pi * f
    rama = 1 / (1 / Rfe + 1 / (1j * w * Lm))
    return complex(R1, w * Ld1) + rama

print([round(abs(z_vacio(f)) / 1000, 2) for f in (10, 20, 50, 100, 200)])  # => [2.39, 4.66, 11.52, 22.76, 43.57]

z = z_vacio(50)
y = 1 / (z - R1)
print(round(1 / y.real / 1000), round(-1 / y.imag / (2 * math.pi * 50), 2))  # => 130 36.6
```

El método recupera los 130 kΩ y los 36,6 H (la reactancia de dispersión, que no se puede separar en vacío, queda sumada a Xm: 36,5634 + 0,0366 H). Con tu medida, la Lm saldrá menor, por la permeabilidad inicial. La corriente de vacío de la tabla, 0,60 mA: 7,07 V del generador entre los 50 Ω, el kiloohmio de medida y los 11,5 kΩ del devanado, sumados como complejos, lo que da 6,95 V en el devanado.

```python
I0 = 7.07 / abs(50 + 1000 + z_vacio(50))
print(round(I0 * 1000, 3), round(I0 * abs(z_vacio(50)), 2))  # => 0.603 6.95
```

**Etapa 4.** Rcc y Zcc salen como en el capítulo 7:

```python
vcc, icc, pcc = 6.297, 5.162e-3, 32.48e-3
print(round(vcc / icc, 1), round(pcc / icc ** 2, 1))  # => 1219.9 1218.9
print(round(612 + a ** 2 * 2.4))  # => 1224
```

1.219 Ω frente a los 1.224 Ω de las resistencias de continua: la diferencia, un 0,4 %, es la corriente que se desvía por la rama magnetizante (que en cortocircuito tiene la mitad de la tensión). Por eso el margen de la tabla es de ±3 %: más allá, sospecha de una conexión.

**Etapa 5.** El modelo aproximado referido al secundario: una fuente con la tensión de vacío (V1 dividido por la relación medida en vacío) y Rcc/a² en serie, sobre la carga de 24 Ω. La predicción, con los valores del modelo, y lo que da la simulación completa:

```python
rcc2 = 1219 / a ** 2
v2_pred = 1 / 16.08 * 24 / (24 + rcc2)
print(round(rcc2, 3), round(v2_pred, 4), round(0.3640 / 7.020, 4))  # => 4.78 0.0519 0.0519
```

La predicción y la simulación coinciden en la tercera cifra (0,0519): el modelo aproximado basta. A 230 V, con este mismo modelo, los secundarios en paralelo darían 230 × 0,0519 ≈ 11,9 V con 24 Ω, la tensión nominal de la placa a plena carga: por eso el fabricante escribe «12 V» aunque en vacío dé más de 14.

**Detalles que merece la pena mirar.** La relación medida en vacío ya incluye la caída de la corriente de vacío en R1; usarla en la predicción de la etapa 5 compensa ese efecto. La carga de 24 Ω se ve desde el primario como 24 × 16² ≈ 6,1 kΩ, en paralelo con la rama magnetizante de 11,5 kΩ: con el generador directo, sin resistencia de medida, la tensión del devanado casi no baja (7,02 V frente a 7,07 V), y la que mides en bornes es la que vale para el cálculo. Y la medida de potencia por producto de curvas funciona igual a milivatios que a kilovatios: es lo que hace un analizador de potencia, con más bits.
</details>
