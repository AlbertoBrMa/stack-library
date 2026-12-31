# Antenas en la práctica: impresas, plano de masa y adaptación en la placa

En un enlace de radio, la antena es el componente que menos se mira y el que más decide. Un módulo puede tener una etapa de salida perfecta y una sensibilidad de hoja de datos, y aun así perder 10 dB porque la antena está mal adaptada o porque la placa a su alrededor es ella misma una antena que radia en otra dirección. Este capítulo trata de la antena que pones en tu placa: la impresa en el circuito, la chip, el hilo soldado. Las antenas en sí (radiación, diagrama, ganancia) están en los capítulos 26 y 27 de *Electromagnetismo y ondas*; aquí, lo que cambia cuando la antena vive sobre una placa de 1,6 mm.

Repasa la impedancia de entrada y el coeficiente de reflexión de los capítulos 3 y 9 de este libro (la carta de Smith y los parámetros S), y la impedancia controlada de la pista del capítulo 13 de *Diseño de placas*.

## Lo que una antena pide de su entrada

Vista desde el conector, una antena es una impedancia. Un dipolo de media onda en el espacio libre tiene unos **73 + j42 Ω** en su centro, según el cálculo del capítulo 27 de *Electromagnetismo y ondas*; la parte real es la resistencia de radiación, la que se lleva la potencia hacia el aire, y la imaginaria, la reactancia, que hay que cancelar. El sistema de radio, en cambio, espera **50 Ω** (Z0 = 50 Ω en todo este libro). Si la antena no coincide con 50 Ω, parte de la potencia vuelve hacia el transmisor. El cociente que lo mide es el coeficiente de reflexión:

$$\Gamma = \frac{Z_L - Z_0}{Z_L + Z_0}$$

Con Γ se calculan la pérdida de retorno (en dB, `−20 log10 |Γ|`) y la relación de ondas estacionarias (ROE). La potencia que realmente entra en la antena es `1 − |Γ|²`.

```python
import math

z0 = 50
zl = 73 + 42.5j
gamma = (zl - z0) / (zl + z0)
print(round(abs(gamma), 3))  # => 0.371
print(round(-20 * math.log10(abs(gamma)), 1))  # => 8.6
print(round((1 + abs(gamma)) / (1 - abs(gamma)), 2))  # => 2.18
print(round(1 - abs(gamma) ** 2, 3))  # => 0.862
```

Con un dipolo ideal de 73 + j42,5 Ω conectado directamente a 50 Ω, solo entra en la antena el 86 % de la potencia, y el 14 % se refleja hacia el transmisor. Esa cifra no es una exageración: es lo que pasa cuando una antena no se adapta. La solución habitual es una **red de adaptación**, dos o tres componentes (una L o una π) entre el módulo y la antena, que transforma la impedancia de la antena en 50 Ω a la frecuencia de trabajo. La carta de Smith del capítulo 3 es la herramienta para diseñarla.

## La antena de cuarto de onda y el material

Una antena impresa es casi siempre un monopolo de **λ/4**: la mitad de un dipolo de λ/2, que se completa con su imagen en el plano de masa. Su longitud depende de la frecuencia y del material. En el espacio libre, λ a 868 MHz es 345 mm, y λ/4, unos 86 mm. Pero una pista sobre FR-4 no ve el espacio libre: la onda viaja más lenta por el dieléctrico, con una permitividad efectiva que, para una microstrip de 50 Ω como la del capítulo 12 de *Diseño de placas*, ronda 3,4. Entonces la longitud de onda en la pista es λ0 / √εeff.

```python
C0 = 299_792_458
f = 868e6
print(round(C0 / f * 1000, 1))  # => 345.4
eeff = 3.37
print(round(C0 / (f * eeff ** 0.5) / 4 * 1000, 1))  # => 47.0
```

Un cuarto de onda en la placa mide, pues, unos 47 mm a 868 MHz. Eso es más de la mitad de lo que mediría en el aire, y una antena de 47 mm no cabe en un módulo de 20 mm. Por eso las antenas impresas se doblan: un **meandro** (la pista va y viene en zigzag), una **F invertida** (PIFA), o un monopolo en espiral. Todas conservan la longitud eléctrica de λ/4 con menos espacio físico, a costa de un ancho de banda menor. A 433,92 MHz, el mismo cuarto de onda mide unos 94 mm en la placa, y eso ya no cabe en casi ninguna placa pequeña: la antena de 433 MHz suele ser un hilo soldado o una antena de chip diseñada para ello.

## El plano de masa: la mitad que falta

Un monopolo radia contra su imagen, y la imagen existe solo si hay un plano de masa debajo. Sin él, la antena no tiene con qué radiar y la placa entera (la línea de alimentación, el cable USB, la batería) se convierte en la antena, con un diagrama que cambia cada vez que tocas el cable. Por eso las hojas de datos de los módulos fijan un **plano de masa mínimo** bajo la antena y prohíben pistas y componentes en esa zona.

La figura muestra la disposición habitual: el plano de cobre ocupa la mitad inferior de la placa, la antena sobresale por el borde sin cobre a su alrededor, y la red de adaptación va entre el módulo y el punto de alimentación.

![Vista desde arriba de una placa rectangular con el módulo de radio a la izquierda, unido por una flecha a una red de adaptación en el centro. La mitad inferior de la placa es un plano de masa de cobre continuo. La antena impresa sale desde la red hacia la derecha, en la mitad superior, sin cobre debajo, y dibuja un meandro de tres picos que termina en el borde. El dibujo no tiene escala.](figures/21-board-antenna.svg "La antena impresa sobresale del plano de masa: sin cobre debajo, radia; con cobre, la placa se cierra sobre sí misma")

Tres reglas salen de esa figura y de la práctica:

1. **Nada de cobre bajo la antena.** Si el plano de masa cubre la zona de la antena, esta pierde casi toda su radiación y su impedancia cambia.
2. **El plano de masa debe ser continuo.** Los cortes que cruzan la placa obligan a la corriente a dar rodeos, y eso añade inductancia y radiación en sitios que no controlas. La regla del capítulo 9 de *Diseño de placas* para las masas sirve aquí.
3. **La antena lejos de las piezas metálicas.** La batería, el conector USB, las carcasas metálicas y los componentes grandes cambian la impedancia y el diagrama. Si no hay espacio, la antena se separa de ellos o se coloca en el borde.

## La antena de chip y el hilo

Una antena de chip (una pieza cerámica que se suelda como un condensador) ocupa menos espacio, pero su impedancia depende de la placa: cada diseño de placa cambia el punto de adaptación. La hoja de datos del fabricante da la **placa de referencia** con la que se midió; si tu placa es distinta, la adaptación real es otra. Lo mismo ocurre con un hilo soldado: un hilo de 86 mm para 868 MHz no sirve tal cual, y su longitud se ajusta con un analizador vectorial.

El **NanoVNA** del capítulo 9 es la herramienta para eso: se conecta a la antena o a un pequeño conector de prueba y mide el coeficiente de reflexión S11 en la banda. Lo que se espera ver es un mínimo de S11 (la pérdida de retorno más alta) cerca de la frecuencia de diseño, con una profundidad de unos 10 dB o más. Si el mínimo está lejos de 868 MHz, la antena es demasiado larga o demasiado corta: en la práctica, se recorta o se alarga el meandro y se vuelve a medir.

## Errores típicos

| Síntoma | Causa habitual |
|---|---|
| Alcance de la mitad de lo esperado | Desadaptación; la ROE medida es mucho mayor que 1,5 |
| El alcance cambia al tocar la placa | Antena sin plano de masa o con la masa cortada bajo ella |
| El alcance cambia al poner la caja | Piezas metálicas o la batería cerca de la antena |
| La antena «funciona» en la mesa y no en la carcasa | La carcasa cambia la impedancia; la mesa no es el entorno |
| Dos placas iguales, alcances distintos | Tolerancias de la red de adaptación o de la longitud de la antena |

## Resumen

- Una antena es una impedancia: su coeficiente de reflexión frente a 50 Ω decide qué parte de la potencia entra en ella. Con |Γ| = 0,371, el 14 % de la potencia se refleja y vuelve al transmisor.
- Un monopolo de λ/4 mide unos 47 mm a 868 MHz sobre FR-4, porque la onda es más lenta en el dieléctrico que en el aire.
- Una antena impresa necesita un plano de masa continuo debajo, y ninguna pista ni cobre bajo ella.
- La red de adaptación (L o π) se diseña con la carta de Smith y se ajusta con medidas de S11.
- Las antenas de chip y los hilos dependen de la placa; la hoja de datos da la referencia, no tu placa.

## Ejercicios

1. **Comprensión.** Un hilo de 433,92 MHz se hace de λ/4 en el aire. ¿Cuánto mide en el espacio libre, y cuánto en la pista de un sustrato con εeff = 3,37?

<details class="ej" markdown="1">
<summary>Solución</summary>

En el aire, λ = 299 792 458 / 433,92·10⁶ = 0,691 m, así que λ/4 = 172,8 mm. En el sustrato, la longitud de onda se reduce en √3,37 = 1,836, y λ/4 es 94,1 mm. La diferencia no es un detalle: un hilo de 173 mm en el aire se convierte en uno de 94 mm sobre la placa, y si lo cortas con la longitud del aire, quedará desadaptado. La cifra de 94 mm es también la que hay que verificar con el analizador vectorial, porque el εeff real de tu sustrato no es exacto.

</details>

2. **Práctico.** Mides con el analizador una antena de 25 − j10 Ω. ¿Cuál es su pérdida de retorno y qué porcentaje de la potencia entra en ella?

<details class="ej" markdown="1">
<summary>Solución</summary>

Con Z_L = 25 − j10 Ω y Z0 = 50 Ω, Γ = (−25 − j10)/(75 − j10). Su módulo es 0,356, así que la pérdida de retorno es −20 log10(0,356) = 8,97 dB, y la ROE, (1 + 0,356)/(1 − 0,356) = 2,10. La potencia que entra es 1 − 0,356² = 0,873, es decir, un 87 % de la potencia, o un 13 % perdido en la reflexión. Son cifras aceptables para un prototipo, pero una pérdida de retorno de 9 dB no suele bastar para un enlace de 1 km con el margen del capítulo 24.

</details>

3. **Conectado con un caso real.** Una antena con ROE de 2 se conecta a un módulo que, por hoja de datos, da 14 dBm. ¿Cuánto de esa potencia se pierde en la desadaptación?

<details class="ej" markdown="1">
<summary>Solución</summary>

Una ROE de 2 corresponde a |Γ| = (2 − 1)/(2 + 1) = 1/3. La potencia que entra es 1 − (1/3)² = 0,889, así que se pierde un 11 %, que en decibelios son −10 log10(0,889) = 0,51 dB. Dicho así parece poco, pero en el presupuesto del capítulo 24 cada décima de dB cuenta, y un cable o un conector mal hecho puede sumar otro tanto. El dato importante es que la pérdida por desadaptación no se recupera subiendo la potencia de salida, porque la normativa fija el máximo (capítulo 22).

</details>

## Referencias

- Coeficiente de reflexión y ROE: fórmulas estándar de líneas de transmisión, con la impedancia de 50 Ω de este libro.
- Dipolo de media onda, 73,1 + j42,5 Ω: capítulo 27 y 28 de *Electromagnetismo y ondas*, cálculo propio de ese libro.
- Permitividad efectiva de 3,37 para la microstrip del apilado de 2 capas de *Diseño de placas*: cálculo del capítulo 12 de ese libro, no medido aquí.
- Longitudes de antenas de placa en el sustrato: cálculo de esta tanda; ninguna cifra de hoja de datos de antena de chip se ha comprobado.
