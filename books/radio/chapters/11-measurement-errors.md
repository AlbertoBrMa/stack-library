# Errores de medida: calibración, cables y adaptadores

Conectas una antena a un VNA y el instrumento dice que la pérdida de retorno es de 15 dB. ¿Es esa la antena o es el instrumento? Un analizador de redes no mide el mundo tal cual es: lo mide a través de sus propios puentes, de sus cables y de sus conectores, que reflejan y atenúan y se desvían unos de otros. Todo eso forma parte del resultado, y si no lo quitas, la antena parece peor (o, a veces, mejor) de lo que es.

Este capítulo trata de los errores que aparecen al medir en radiofrecuencia y de cómo se tratan. Verás qué es la **calibración**, qué estándares usa (abierto, cortocircuito, carga y paso directo), qué errores elimina y cuáles no, y por qué los cables y adaptadores cambian el resultado. Después, la incertidumbre por desadaptación, con un ejemplo calculado, y una práctica de mesa para ver el efecto de la calibración con tus propios ojos. Es el capítulo que más te ahorra en el laboratorio.

## Un instrumento con su propio modelo de error

Un VNA tiene dentro un puente direccional, una fuente que no es perfecta y receptores con su propia respuesta. Cada una de esas imperfecciones deja una huella sistemática en la medida: siempre la misma para la misma configuración, aunque no sea correcta. Los errores sistemáticos son los que la calibración puede quitar. Los aleatorios (el ruido del receptor, la temperatura que cambia de hora en hora) no se quitan, pero se reducen con promedios.

Para un puerto, el modelo de error tiene tres términos: la **directividad** (cuánta señal reflejada se cuela en el receptor sin venir de la carga), la **adaptación de la fuente** (cuánta reflexión vuelve del puerto hacia la carga y se refleja otra vez) y el **seguimiento de la reflexión** (la diferencia de respuesta entre el canal de incidente y el de reflejada). Para dos puertos, el modelo tiene doce términos, porque hay que sumar la transmisión y su sentido inverso. Los fabricantes lo llaman de doce términos o de SOLT, según la forma de calibrar.

Ese modelo tiene que determinarse antes de medir, y para eso sirven los estándares de calibración.

## Los estándares: abierto, cortocircuito, carga y paso

Un **estándar de calibración** es un componente cuyo coeficiente de reflexión (y, en el caso del paso directo, su transmisión) se conoce con precisión. Se conectan uno a uno en el plano de medida, el VNA mide cada uno, y con esas medidas resuelve los términos del modelo.

- **Abierto** (*open*): reflexión de +1, como si el puerto no tuviera nada conectado (en la práctica, un circuito abierto con una pequeña capacidad de borde que el fabricante documenta).
- **Cortocircuito** (*short*): reflexión de −1.
- **Carga** (*load*): una carga de 50 Ω, con reflexión nula, que fija el punto de referencia en el valor de Z₀.
- **Paso** (*thru*): un conector directo entre los dos puertos, que fija la transmisión de referencia.

En la calibración SOLT (*short-open-load-thru*), los cuatro estándares se miden en cada puerto, y el instrumento calcula los doce términos. Con un puerto, bastan tres: abierto, cortocircuito y carga. Es importante que los estándares sean de la misma familia de conector que tu montaje, y que estén en buen estado: un conector gastado o un cortocircuito sucio cambian la calibración sin que se note.

El resultado de calibrar es un **plano de referencia**: el punto del cable donde el VNA considera que empieza la medida. Todo lo que hay entre el instrumento y ese plano queda restado. Si calibras en el extremo de un cable de un metro, el cable se elimina de la medida; si calibras en la punta de un adaptador, el adaptador también.

## Los cables y los adaptadores cuentan

Si no calibras, el cable entra en la medida. Un cable tiene dos efectos: atenúa la señal (en dB, que se suman con los de la ida y la vuelta) y refleja, porque su conector y cualquier desajuste en su impedancia crean una reflexión propia. Un cable de buena calidad puede tener pérdidas de unos pocos decibelios en el rango de los gigahercios, y un conector mal apretado o un adaptador de mala calidad, reflexiones de −20 dB o peores. Tu medida de la antena se mezcla con eso.

Los adaptadores (de SMA a BNC, o de un tipo de conector a otro) son el caso más traicionero. Cada uno tiene su propia desadaptación y su propia pérdida, y si lo pones entre el VNA y la antena sin calibrar, la reflexión del adaptador se suma a la de la antena. La regla es sencilla: **calibra en el extremo del cable que vas a usar** con el mismo adaptador que vas a usar, y si cambias de adaptador, vuelve a calibrar. Los pares de apriete de los conectores los da el fabricante, y un conector apretado de más también estropea la medida.

## La incertidumbre por desadaptación

Incluso con una calibración perfecta, la medida tiene incertidumbre. Una parte grande viene de la **desadaptación entre la fuente y la carga**: la reflexión de la carga vuelve a la fuente, se refleja otra vez y llega a la carga con una amplitud distinta. La incertidumbre máxima de la transmisión por desadaptación se escribe, en la forma habitual de las hojas de incertidumbre, como

±20 · log₁₀(1 ± |Γs| · |ΓL|)

con Γs el coeficiente de reflexión de la fuente y ΓL el de la carga. El signo más da el error por arriba y el menos, por abajo. Es la forma que encontrarás en la mayoría de las hojas de cálculo de incertidumbre; compruébala con la del fabricante de tu instrumento antes de usarla en un informe, porque cada fabricante puede definir los términos con matices.

```python
import math

gs = 0.2   # reflexión de la fuente
gl = 0.2   # reflexión de la carga
print(round(20 * math.log10(1 + gs * gl), 3))  # => 0.341
print(round(20 * math.log10(1 - gs * gl), 3))  # => -0.355
```

Con dos desadaptaciones de |Γ| = 0,2 (una ROE de 1,5 cada una), la transmisión puede estar a +0,34 dB o a −0,36 dB de lo que da la cuenta ideal. Son décimas de dB, pero una medida de filtro con una banda de rechazo de 40 dB y una incertidumbre de décimas está bien; una medida de adaptación con pérdidas de retorno de 15 dB, no tanto. Cuanto mejor adaptes la fuente y la carga, menor es el error, y la forma más eficaz de reducirlo es poner un atenuador de 6 o 10 dB entre la fuente y la carga, que amortigua las reflexiones dobles.

## El límite de la directividad

La directividad fija el mayor valor de pérdida de retorno que puedes medir. Si la directividad del puente es de −40 dB, la reflexión de un plano que no refleja nada aparece como un error de 0,01 en amplitud, y la pérdida de retorno máxima que puedes distinguir es de 40 dB. Más allá de eso, lo que ves es el instrumento.

```python
import math

directividad = 0.01  # −40 dB en amplitud
print(round(-20 * math.log10(directividad), 1))  # => 40.0
```

Por eso, cuando una antena o un filtro muestra una pérdida de retorno mayor de 30 o 40 dB, desconfía. Ese es el límite del instrumento, no del dispositivo.

## Recalibrar

La calibración se degrada. El cambio de temperatura, los cables que se mueven y los conectores que se usan cambian el modelo de error. Como regla práctica, recalibra cada vez que cambies de cable, de adaptador o de rango de frecuencias, y cada cierto tiempo de uso continuo, o cuando la temperatura del laboratorio cambie. El NanoVNA del capítulo 9 también se calibra con estándares de abierto, cortocircuito y carga, pero su menú y su incertidumbre son los de un instrumento sencillo: el procedimiento exacto depende de la versión y lo tienes que comprobar en su manual.

## Qué se mide en la mesa

Con un VNA (o un NanoVNA) y dos antenas de juguete, mide la pérdida de retorno de una antena en dos casos: sin calibrar, con el cable y el adaptador que tengas; y después con la calibración completa en el extremo del cable. Compara las dos curvas. Lo que deberías ver es que la curva sin calibrar tiene un suelo y que la calibrada baja más en la banda de la antena. La diferencia es la contribución del cable y del adaptador. Los valores que esperas son los de la calibración y la cuenta de este capítulo, no medidas del libro.

## Resumen

- La medida tiene errores sistemáticos (directividad, adaptación de la fuente y seguimiento) que la calibración resuelve con estándares de abierto, cortocircuito, carga y paso.
- El plano de referencia de la calibración decide qué parte del cable y del adaptador se elimina de la medida. Calibra en el extremo que vas a usar.
- La incertidumbre por desadaptación es ±20·log₁₀(1 ± |Γs|·|ΓL|). Con Γ = 0,2 en las dos puertas, da +0,34 y −0,36 dB.
- La directividad limita la pérdida de retorno máxima que puedes medir. Con −40 dB, no verás más de 40 dB de retorno.
- Recalibra al cambiar de cable, de adaptador o de rango, y cuando la temperatura cambie.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Incertidumbre con una carga mejor adaptada</summary>

La fuente tiene |Γs| = 0,05 y la carga, |ΓL| = 0,1. ¿Cuál es la incertidumbre por desadaptación, en dB?

Solución: el producto es 0,005, y 20·log₁₀(1 + 0,005) = 0,043 dB; 20·log₁₀(1 − 0,005) = −0,043 dB. La incertidumbre es de unas 0,04 dB, diez veces menor que en el ejemplo del texto. Comprobación con Python: `round(20 * math.log10(1 + 0.05 * 0.1), 3)` da 0,043.

</details>

<details class="ej" markdown="1">
<summary>2. Hasta dónde llega la medida</summary>

Un filtro tiene una banda de rechazo real de 60 dB, pero la directividad del VNA es de −45 dB. ¿Qué ves en la pantalla y qué puedes concluir?

Solución: el VNA no puede mostrar más allá de unos 45 dB de rechazo en la prueba de reflexión, y en la transmisión el límite lo marca el rango dinámico del receptor y la calibración de paso. Lo que ves es un suelo en torno a la cota del instrumento, no los 60 dB reales. La conclusión correcta es que el instrumento no puede confirmar el rechazo por encima de ese suelo, y que, para medirlo, necesitas un instrumento o un método con más rango (el capítulo 10 y su suelo de ruido lo explican).

</details>

<details class="ej" markdown="1">
<summary>3. Un adaptador que no estaba calibrado</summary>

Calibraste en el extremo de un cable de SMA y luego cambiaste a un adaptador SMA-BNC para conectar una antena con BNC. Explica qué pasa con la medida y qué haces.

Solución: el plano de referencia quedó en el extremo del cable SMA, así que el adaptador y su desadaptación entran en la medida sin restar. La medida de la antena sale con la reflexión y la pérdida del adaptador. Lo que haces es calibrar de nuevo con el adaptador puesto, en el extremo donde vas a conectar la antena. Así el plano de referencia pasa al extremo del adaptador.

</details>
