# Filtros de RF: dejar pasar una banda

Un receptor en 433 MHz tiene a su alrededor un montón de señales: la radio FM de tu casa, la red móvil, el wifi, y mil cosas que emiten sin querer. El mezclador del capítulo anterior convierte cualquiera de ellas en la frecuencia intermedia, si su frecuencia imagen cae allí. Lo que separa la señal que quieres de todas las demás es un **filtro**: un circuito que deja pasar una banda de frecuencias y atenúa el resto. Sin él, el receptor no sabe de qué canal está escuchando.

Este capítulo trata de los filtros que se usan en radiofrecuencia. Verás el filtro LC más sencillo, con su frecuencia central, su anchura de banda y su calidad Q; por qué la pérdida de inserción es el precio que pagas por la selectividad; y qué cambia cuando pasas a componentes cerámicos o a los resonadores de onda acústica (SAW y BAW). Al final, una práctica de mesa con un filtro LC y un generador de señal. Las cifras de los filtros comerciales son de sus hojas de datos, y aquí no se dan como medidas.

## Por qué un circuito LC filtra

Un condensador y una bobina en paralelo forman un circuito resonante. A la frecuencia de resonancia, la reactancia de la bobina y la del condensador se igualan en valor y se cancelan, y el circuito se comporta como una impedancia muy alta; lejos de esa frecuencia, la impedancia baja. Si lo pones en serie con la señal, lo que pasa es lo contrario o lo mismo según la topología, y en los dos casos hay una banda donde la señal pasa casi sin pérdidas y fuera de la cual se atenúa.

La frecuencia de resonancia de un LC, la que te dice dónde se centra el filtro, es

f₀ = 1 / (2π · √(L · C))

Puedes calcularla con la biblioteca estándar. Con una bobina de 10 nH y un condensador de 13,5 pF:

```python
import math

L = 10e-9      # henrios
C = 13.5e-12   # faradios
f0 = 1 / (2 * math.pi * math.sqrt(L * C))
print(round(f0 / 1e6, 1))  # => 433.2
```

El circuito de este ejemplo resuena a 433,2 MHz. Si quieres otro centro, cambias L o C, y la relación con la raíz cuadrada te dice cuánto: para bajar la frecuencia a la mitad tienes que multiplicar LC por 4. Los circuitos de capítulos anteriores ya se comportaban así (*Circuitos*, capítulo 23): aquí la novedad es la escala, porque a estas frecuencias las bobinas y condensadores reales dejan de ser ideales, como verás en el capítulo 4.

## Anchura de banda y calidad Q

Un filtro se describe con dos números. El primero es la frecuencia central f₀. El segundo, la **calidad Q**, dice cuán estrecha es la banda. La definición práctica es la que ya conoces de los circuitos resonantes: Q = f₀ / B, donde B es la anchura de banda a −3 dB (los puntos donde la potencia cae a la mitad, unos 3 dB por debajo del máximo).

Una Q alta da una banda estrecha, con mucha selectividad; una Q baja, una banda ancha. Con f₀ = 433 MHz:

```python
print(round(f0 / 10 / 1e6, 1))  # => 43.3
print(round(f0 / 60 / 1e6, 1))  # => 7.2
```

El primer caso (Q = 10) deja pasar 43 MHz, un filtro de preselección para toda la banda de 433 MHz. El segundo (Q = 60) deja pasar 7 MHz, que es lo que quieres para aislar un canal estrecho junto a otros canales. La forma de la curva es la de la figura, y la regla es la misma para los dos: cuanto más alta es Q, más empinadas son las flancos y más dejas fuera.

![Respuesta de un filtro paso banda de segundo orden centrado en 433 MHz, con dos calidades: una curva ancha con Q = 10 y otra estrecha con Q = 60; la estrecha cae mucho más deprisa fuera de la banda.](figures/08-filter-response.svg "Dos filtros de 433 MHz: la Q decide la anchura de la banda y la pendiente de los flancos")

La pendiente de los flancos es la que decide la **selectividad**: qué tan bien separas un canal del vecino. Un paso banda de segundo orden, como el de la figura, cae unos 6 dB por octava lejos de la banda; uno de cuarto orden, unos 12, porque se encadenan dos etapas. En la práctica, la selectividad se compra con más resonadores, y cada uno suma pérdidas.

## La pérdida de inserción

No hay filtro gratis. Cada componente real tiene pérdidas: la resistencia de la bobina, la tangente de pérdidas del condensador, la del dieléctrico del sustrato. Esas pérdidas son las que limitan la Q de los resonadores, y la **pérdida de inserción** (la atenuación del filtro a la frecuencia central, en dB) es el precio de esas pérdidas. Un filtro con pérdidas de 3 dB entrega la mitad de la potencia de la señal útil; eso no es un defecto de diseño, es el coste de la selectividad, y tiene que caber en el presupuesto de enlace (capítulo 2).

La cuenta exacta depende de la topología y de la calidad de los componentes, así que no hay una fórmula de bolsillo que dé la pérdida de un filtro LC real a partir de Q. Lo que puedes hacer es razonar: si la Q de la bobina es baja, la pérdida es alta, y la misma bobina en un filtro de banda estrecha pierde más que en uno de banda ancha, porque la energía almacenada es mayor en relación con la energía disipada. Por eso las bobinas de radiofrecuencia son de alta Q, de núcleo de aire o cerámica, y sus datos van en la hoja del fabricante.

## Filtros cerámicos, SAW y BAW

Un filtro LC necesita bobinas, que son grandes y caras en comparación con las demás piezas de la placa. Hay tres familias que resuelven el problema de otra manera.

Los **filtros cerámicos** usan un resonador piezoeléctrico de cerámica: una pieza que vibra mecánicamente a una frecuencia fija según su tamaño. Son baratos, compactos y muy usados en las frecuencias intermedias de receptores de radio (10,7 MHz en FM, por ejemplo), pero su Q es más baja que la de un SAW y su banda, menos plana.

Los **filtros SAW** (*surface acoustic wave*) usan ondas acústicas que viajan por la superficie de un cristal piezoeléctrico. Las ondas se generan con electrodos interdigitados: la distancia entre dedos fija la frecuencia. Son el estándar en la preselección de RF de los teléfonos y en muchos módulos ISM, con Q muy alta y flancos empinados. Su limitación es la pérdida de inserción, mayor que la de un LC bien hecho en algunos casos, y la sensibilidad a la temperatura, que se compensa en el diseño.

Los **filtros BAW** (*bulk acoustic wave*) usan ondas que viajan a través del volumen de la película piezoeléctrica, lo que les permite frecuencias más altas y mejor tolerancia a la potencia. Aparecen en los móviles de gama alta, en bandas por encima de 2 GHz.

Las cifras concretas de Q, pérdida y rechazo de cada familia dependen del fabricante y del modelo. En este libro no las das por buenas sin la hoja de datos: lo que sí tienes que retener es la lógica de la elección. El cerámico y el SAW son componentes de una sola función, con su banda fija y su pérdida conocida; el LC se diseña a medida, pero necesita ajustes y tiene más variación de unidad a unidad.

## Qué se mide en la mesa

Monta un filtro LC con una bobina de 10 nH y un condensador de 13,5 pF (las tolerancias de los dos cambian la frecuencia, así que mide antes de calcular la cifra que te interesa). Conecta el generador a la entrada y el analizador a la salida, con una carga de 50 Ω en las dos puntas, y barre alrededor de la resonancia. Lo que tienes que ver es un pico de transmisión cerca de 433 MHz y la anchura de banda a −3 dB. Si la pérdida de inserción te parece alta, sospecha de las pérdidas de la bobina antes de sospechar del cálculo. Los valores que esperas son los de este capítulo, calculados, no medidos: el banco real te dirá cuánto te alejas.

## Resumen

- Un filtro deja pasar una banda y atenúa lo demás. La selectividad te permite separar un canal del vecino.
- Un LC resuena en f₀ = 1 / (2π√(LC)). Una bobina de 10 nH y 13,5 pF resuena a 433,2 MHz.
- La calidad Q = f₀ / B define la anchura de banda: Q = 10 da 43 MHz de banda, Q = 60 da 7 MHz.
- La pérdida de inserción es el coste de las pérdidas reales de los componentes. Las bobinas de alta Q la reducen.
- Los filtros cerámicos, SAW y BAW usan ondas mecánicas en lugar de bobinas. Sus cifras salen de la hoja de datos del modelo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Diseñar el centro</summary>

Quieres un LC que resuene a 868 MHz con una bobina de 10 nH. ¿Qué capacidad necesitas? Calcúlala y comprueba el resultado.

Solución: despejando, C = 1 / ((2πf₀)² · L). Con f₀ = 868 MHz y L = 10 nH, (2π · 868·10⁶)² = 2,976·10¹⁹, y C = 1 / (2,976·10¹⁹ · 10⁻⁸) = 3,36·10⁻¹² F, unos 3,4 pF. Puedes comprobarlo en Python sustituyendo C en la fórmula de f₀ del capítulo: debe salir 868 MHz.

</details>

<details class="ej" markdown="1">
<summary>2. Q para un canal de 25 kHz</summary>

Un receptor de canal estrecho quiere una banda de 25 kHz centrada en 433 MHz. ¿Qué Q necesita el filtro, y cuántas veces más alta que la del ejemplo de Q = 60?

Solución: Q = f₀ / B = 433·10⁶ / 25·10³ = 17 320. Es unas 290 veces la Q de ejemplo, lo que no se consigue con un LC de componentes discretos: esa Q es propia de resonadores de cristal o de cerámica muy especiales. Por eso los receptores de canal estrecho cambian la frecuencia a una FI baja y filtran allí, donde la Q necesaria es mucho más fácil.

</details>

<details class="ej" markdown="1">
<summary>3. Pérdida de inserción con bobinas de baja Q</summary>

Explica por qué una bobina de Q baja en un filtro de banda estrecha pierde más potencia que la misma bobina en uno de banda ancha, con el mismo f₀.

Solución: la Q de la bobina es la relación entre la energía que almacena y la que disipa por ciclo, Q = ωL/R. La Q del filtro se calcula con su anchura de banda: en el de banda estrecha, la Q pedida es alta y la bobina tiene que almacenar mucha energía frente a la que disipa. Si su Q interna es baja, la pérdida domina y la atenuación en la banda es grande. En el de banda ancha, la Q pedida es menor, la bobina pesa menos en el resultado y la pérdida de inserción es menor.

</details>
