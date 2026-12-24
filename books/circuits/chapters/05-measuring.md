# Medir: el multímetro y la placa de prototipos

Un circuito real no tiene `print`: para saber si una pila está gastada, si una resistencia es la que crees o por qué un montaje no hace nada, tienes que **medir**. Y medir bien es más sutil de lo que parece: el instrumento pasa a formar parte del circuito, tiene sus propias resistencias y sus propios errores, y conectado mal funde un fusible o da un número que no significa lo que crees.

En este capítulo abrirás (en concepto) un multímetro para entender por qué la tensión se mide en paralelo y la corriente en serie, qué significa «±(0,5 % + 2 dígitos)» y cuándo el voltímetro cambia lo que mide. Después verás la placa de prototipos por dentro y aprenderás a traducir un esquema a **netlist**, el formato de texto de SPICE con el que simularás cada circuito del libro antes de montarlo.

## Qué hay dentro de un multímetro

Un multímetro digital es **un solo instrumento con varios disfraces**. Su corazón es un conversor analógico-digital (ADC) que solo sabe medir una tensión pequeña. En el diseño clásico de 3½ dígitos, el de los multímetros baratos durante décadas, su fondo de escala es de **200 mV**: lee de 0 a 199,9 mV. Lo demás convierte cada magnitud en una tensión de ese tamaño:

- **Voltímetro**: un divisor de resistencias muy altas (capítulo 8) reduce la tensión de entrada: 20 V se dividen entre 100, 200 V entre 1000.
- **Amperímetro**: la corriente atraviesa una resistencia pequeña y conocida, la ***shunt***, y el conversor mide la tensión que cae en ella, proporcional a la corriente por la ley de Ohm (capítulo 3).
- **Óhmetro**: el multímetro inyecta una corriente pequeña y conocida y mide la tensión que aparece: R = V / I.

Los multímetros modernos tienen conversores de más cuentas (4000, 6000 o más) y eligen la escala solos (**autorrango**), pero el principio es el mismo.

## El voltímetro: en paralelo y casi invisible

La tensión es una **diferencia** entre dos puntos (capítulo 2): no «pasa» por ningún sitio. Para medirla, cada punta toca un extremo del componente: el voltímetro va **en paralelo**, asomado desde fuera, y el circuito sigue funcionando igual.

Casi igual: para medir, el voltímetro necesita que pase por él un poco de corriente. Uno ideal tendría resistencia infinita; uno real tiene una **resistencia de entrada** alta, del orden de **10 MΩ** en continua en los multímetros digitales habituales (búscala en el manual del tuyo como «impedancia de entrada»). Verás enseguida cuándo no basta.

Punta negra en `COM`, roja en `VΩ`, selector en `V⎓` (la alterna llega en el capítulo 19). Si la lectura sale negativa, has invertido las puntas: el multímetro mide «roja menos negra». Medir tensión es la operación más segura del multímetro.

## El amperímetro: en serie, con una *shunt*

La corriente sí pasa por los sitios: es carga por segundo **a través** de un cable. Para medirla, **toda** la corriente tiene que atravesar el instrumento: abres el circuito e intercalas el amperímetro en el hueco, **en serie**.

Dentro, el conversor de 200 mV mide la tensión en la *shunt*. Para que la escala de 20 mA llene justo el conversor, la *shunt* vale 0,2 V / 20 mA = 10 Ω, y cada escala lleva la suya:

```python
fondo_adc = 0.2  # voltios: fondo de escala del conversor clásico
escalas = (200e-6, 2e-3, 20e-3, 200e-3)  # 200 µA, 2 mA, 20 mA, 200 mA
shunts = [round(fondo_adc / e, 3) for e in escalas]
print(shunts)  # => [1000.0, 100.0, 10.0, 1.0]
```

La consecuencia: **el amperímetro no es un cable**. Añade una resistencia que antes no estaba y, a fondo de escala, le roba 200 mV al circuito (los fabricantes lo llaman *burden voltage*). Con una pila de 9 V y una resistencia de 1 kΩ, la corriente «de verdad» es de 9 mA, pero en la escala de 20 mA mides otra cosa:

```python
V, R = 9.0, 1000.0
r_shunt = 10.0  # escala de 20 mA
con_amperimetro = V / (R + r_shunt)
print(round(V / R * 1000, 3))  # => 9.0
print(round(con_amperimetro * 1000, 3))  # => 8.911
print(round(con_amperimetro * r_shunt, 3))  # => 0.089
```

Un 1 % menos, y 89 mV que se quedan en el instrumento. Con tensiones bajas o resistencias pequeñas el error crece, y en el capítulo 7 te hará creer que Kirchhoff falla. Las *shunts* reales dependen del modelo; muchos manuales dan la caída de tensión de cada escala. La escala alta (`10A` o `20A`) tiene su propio borne y una *shunt* de centésimas de ohmio.

## Por qué salta el fusible

El error clásico: dejas la punta roja en el borne de corriente y vas a medir la tensión de una pila. Has conectado la *shunt* de 1 Ω (escala de 200 mA) directamente entre sus bornes. Solo la limitan ella y la **resistencia interna** de la pila (capítulo 10), que es pequeña. Para varios valores posibles de esa resistencia interna:

```python
V = 9.0
r_shunt = 1.0  # escala de 200 mA
corrientes = [round(V / (r_shunt + r_int), 2) for r_int in (0.0, 1.0, 2.0)]
print(corrientes)  # => [9.0, 4.5, 3.0]
```

Entre 15 y 45 veces lo que admite la escala, y decenas de vatios (I²R, capítulo 4) en una resistencia diminuta. Para eso está el **fusible**, que se funde antes que la *shunt*. Si tu multímetro deja de medir corriente, mira primero el fusible y cámbialo por uno del mismo valor y tipo. Dos consejos:

- Al comprar, busca **fusible también en la escala de 10 A**; algunos modelos baratos no lo llevan.
- **Devuelve la punta roja a `VΩ`** al terminar de medir corriente. Casi todos los fusibles fundidos se deben a la medida *siguiente*.

!!! nota "Baterías de litio y cortocircuitos"
    Una alcalina en cortocircuito se calienta; una batería de litio puede dar decenas de amperios e incendiarse. Nunca midas corriente directamente en los bornes de una batería: el amperímetro va siempre en serie con una carga que limite la corriente.

## El óhmetro: sin tensión y fuera del circuito

El óhmetro inyecta su propia corriente y mide la tensión. De ahí sus dos reglas:

1. **Sin tensión.** La tensión de tu circuito se sumaría a la que espera ver, y el número no significaría nada. Desconecta la pila.
2. **Fuera del circuito**, o con un extremo suelto. Si hay otros componentes en paralelo, la corriente se reparte y mides la combinación (capítulo 8), siempre menor.

No toques los dos extremos con los dedos al medir valores altos: tu cuerpo queda en paralelo. Y `OL` (o un `1` a la izquierda) significa que el valor supera la escala o que el circuito está abierto.

## Precisión, resolución y dígitos

Un multímetro de «3½ dígitos» muestra hasta 1999 (2000 **cuentas**): tres dígitos completos y uno de cabeza que solo puede ser 0 o 1. La **resolución** es el último dígito: en la escala de 20 V, 0,01 V. Que muestre centésimas no significa que acierte las centésimas: eso es la **precisión**, que el manual da así:

```text
Escala 20 V CC: ±(0,5 % de la lectura + 2 dígitos)
```

«2 dígitos» son 2 unidades del último dígito, aquí 2 × 0,01 V. Si lees 9,00 V:

```python
lectura = 9.00
resolucion = 0.01  # escala de 20 V
error = 0.005 * lectura + 2 * resolucion
print(round(error, 3))  # => 0.065
print(round(lectura - error, 3), round(lectura + error, 3))  # => 8.935 9.065
```

La tensión verdadera está, con lo que garantiza el fabricante, entre 8,935 y 9,065 V. En la escala de 200 V (resolución 0,1 V), la misma fórmula da ±0,245 V: casi cuatro veces peor. Regla práctica: **usa la escala más baja que no se desborde** (el autorrango lo hace por ti). La precisión cambia de un modo a otro: la de corriente y la de resistencia suelen ser peores que la de tensión continua.

## El efecto de carga del voltímetro

El voltímetro es «casi» invisible, y ese «casi» importa en puntos de resistencia alta. Un divisor de tensión (capítulo 8) de dos resistencias de 1 MΩ entre 9 V y masa tiene el punto medio a 4,5 V. Al medirlo, los 10 MΩ del voltímetro quedan **en paralelo** con la resistencia de abajo:

```python
def paralelo(a, b):
    return a * b / (a + b)

def divisor(v, r_arriba, r_abajo):
    return v * r_abajo / (r_arriba + r_abajo)

r_volt = 10e6
print(divisor(9, 1e6, 1e6))  # => 4.5
print(round(divisor(9, 1e6, paralelo(1e6, r_volt)), 3))  # => 4.286
print(round(divisor(9, 10e3, paralelo(10e3, r_volt)), 4))  # => 4.4978
```

Marca 4,29 V, un 5 % menos, no por su precisión sino porque **ha cambiado el circuito al medirlo**. Con resistencias de 10 kΩ el efecto queda por debajo de la resolución. Regla: es despreciable si la resistencia de entrada del instrumento es cien veces mayor, o más, que la que «ve» el punto medido. Volverás a esto con los sensores (capítulo 12) y con el condensador (capítulo 13), que se descarga a través del propio voltímetro.

## Continuidad y prueba de diodo

- **Continuidad** (símbolo de un altavoz): pita si la resistencia entre las puntas está por debajo de un umbral de unas decenas de ohmios (depende del modelo). Sirve para seguir cables, encontrar uno roto por dentro o un cortocircuito entre alimentación y masa. Siempre **sin tensión**.
- **Prueba de diodo** (triángulo con una raya): hace pasar una corriente pequeña y muestra la tensión que cae. Con un LED rojo (capítulo 6) verás algo menos de 2 V en un sentido y `OL` en el otro, y muchos multímetros lo hacen brillar un poco: la forma más rápida de saber qué pata es cuál. Los diodos llegan en el capítulo 25.

## La placa de prototipos por dentro

La **placa de prototipos** (*protoboard*) permite montar sin soldar: por dentro, láminas metálicas con muelle unen grupos de agujeros. Lo que necesitas saber es **cuáles**:

![Esquema de una placa de prototipos vista desde arriba. Arriba, dos raíles horizontales, + y −, cada uno con una fila de agujeros unidos a lo largo: raíl, toda la fila unida. Debajo, las columnas numeradas 10 a 14 y las filas a, b, c, d y e: cada columna de cinco agujeros, de la a a la e, es una tira unida, un nodo (la columna 12 está resaltada en azul). Después, el canal central, y debajo las filas f, g, h, i y j, con otras tiras de cinco agujeros por columna, separadas de las de arriba (la columna 12 de abajo está resaltada en amarillo, distinta de la azul).](figures/05-breadboard.svg "Qué une la placa por dentro: los raíles a lo largo y cada columna de cinco agujeros, a un lado u otro del canal central")

- Cada **tira de cinco agujeros** es un **nodo**. Las f–j están separadas de las a–e por el **canal central**, donde un circuito integrado queda a caballo con una fila de patas a cada lado.
- Los **raíles** llevan la alimentación (`+`) y la masa (`-`) a lo largo. Trampa: en muchas placas largas **están cortados por la mitad**, y la mitad derecha se queda sin alimentación. Compruébalo con la continuidad.
- Una resistencia con **las dos patas en la misma tira** está cortocircuitada. Va siempre entre dos tiras distintas.

Sus contactos aguantan poca corriente (mira la hoja de la tuya), pero para este libro sobran.

## Esquemas: símbolos, nodos y masa

Un **esquema** dice qué está conectado con qué, no dónde está cada pieza. Conviven dos convenios: el **IEC** (IEC 60617, habitual en Europa) dibuja la resistencia como un rectángulo y el **ANSI/IEEE** (IEEE 315, habitual en documentación estadounidense) como un zigzag. Las figuras de este libro usan el zigzag; estos son los símbolos básicos:

![Los símbolos de los esquemas: la resistencia R1 dibujada como un rectángulo (convenio IEC); la misma como un zigzag (convenio ANSI); la pila, dos rayas paralelas, la larga es el positivo, marcada con +; la unión de cables, un punto donde se tocan dos cables que se cruzan en T; y la masa (0 V), tres rayas horizontales cada vez más cortas al final de un cable.](figures/05-symbols.svg "Resistencia (IEC y ANSI), pila, unión de cables y masa")

- Un **nodo** es el conjunto de cables unidos entre sí: todos sus puntos están a la misma tensión (con cables ideales; el capítulo 7 dice cuándo no lo son).
- La **masa** es el nodo de referencia (capítulo 2). «El punto A está a 3 V» quiere decir respecto a masa: punta negra en masa, roja en A. Se dibujan varias masas sueltas, pero son el mismo nodo.

## De esquema a netlist

SPICE (capítulo 1) no entiende dibujos: entiende una **netlist**, una lista de componentes que dicen entre qué nodos están. Una pila de 9 V con una resistencia de 1 kΩ:

![Esquema de una pila de 9 V, con el positivo (la raya larga, marcada con +) arriba, en el nodo mas, unido por un cable al extremo superior de R1, de 1 kΩ. El extremo inferior de R1 vuelve por el cable de abajo al negativo de la pila, que es la masa, el nodo 0.](figures/05-first-netlist.svg "Una pila de 9 V y R1 de 1 kΩ entre el nodo mas y la masa (0)")

```spice
Primer circuito: una pila y una resistencia
V1 mas 0 9
R1 mas 0 1k
.control
op
print v(mas)  $ => 9 V
print -i(V1)  $ => 9 mA
.endc
.end
```

Es la notación de todo el libro:

- **La primera línea es el título.** Un componente escrito ahí desaparece sin avisar.
- **Cada componente**, una línea: la letra inicial da el tipo (`R`, `V` fuente de tensión, `I` de corriente; más adelante `C`, `L`, `D`…), luego el resto del nombre, los **dos nodos** y el valor. `V1 mas 0 9`: 9 V con el `+` en `mas` y el `-` en `0`.
- **Los nodos** llevan números o nombres. El **`0` es la masa**, obligatoria.
- **Prefijos**: `k`, `m` (mili), `u` (micro), `n`, `p` y **`meg`**. Las letras de detrás se ignoran (`1kohm` es `1k`) y mayúsculas y minúsculas son iguales.
- **`.control` … `.endc`**: órdenes para ngspice. `op` calcula el **punto de trabajo** en continua y `print` muestra resultados: `v(mas)` respecto a masa, `v(a)-v(b)` entre dos nodos.
- **`i(V1)`** es positiva cuando la corriente **entra por el `+`** de la fuente. Una pila que alimenta algo la saca por el `+`, así que imprimimos `-i(V1)`.
- **`.end`** cierra. Comentarios: líneas con `*`, o tras `$` o `;`. En el libro, `$ =>` tras un `print` es el valor que ngspice tiene que dar, y el comprobador lo verifica, como `# =>` en Python.

La trampa más famosa: **`M` no es mega, es mili**:

```spice
Cuidado: en SPICE, M es mili
V1 1 0 9
R1 1 0 1M
.control
op
print -i(V1)  $ => 9 kA
.endc
.end
```

Nueve mil amperios. Escribe siempre `1meg`.

Para simular **instrumentos**: un voltímetro es una resistencia grande entre dos nodos, y un **amperímetro ideal** es una fuente de **0 V** en serie, que no altera nada y cuya `i(…)` es la corriente. Para el real, añade su *shunt*. El circuito de antes, con el multímetro en la escala de 20 mA entre el nodo 1 y la resistencia, y después el divisor de 1 MΩ con el voltímetro:

```spice
Amperimetro de 20 mA en serie con la resistencia
V1 1 0 9
Rshunt 1 2 10
Vamp 2 3 0
R1 3 0 1k
.control
op
print i(Vamp)  $ => 8.911 mA
print v(1)-v(2)  $ => 89.1 mV
.endc
.end
```

```spice
Divisor de 1 Mohm medido con un voltimetro de 10 Mohm
V1 1 0 9
R1 1 2 1meg
R2 2 0 1meg
Rvolt 2 0 10meg
.control
op
print v(2)  $ => 4.286 V
.endc
.end
```

## En la mesa

Una resistencia y una pila, para medir las tres magnitudes y comprobar Ohm con tus lecturas.

**Material**: pila de 9 V con broche, resistencia de 1 kΩ al 5 % (marrón, negro, rojo, oro; capítulo 3) de 1/4 W, placa y multímetro. Disipará unos 81 mW (capítulo 4), un tercio de su potencia nominal.

1. **Mide la resistencia suelta** (escala de 2 kΩ o autorrango). Esperas entre 950 y 1050 Ω por la tolerancia, más el error del instrumento. Es tu `R`.
2. **Mide la pila sin carga** en `V⎓`. Una alcalina nueva suele dar algo más de sus 9 V nominales.
3. **Monta**: pila a los raíles, la resistencia entre las tiras 10 y 15, un cable del raíl `+` a la tira 10 y otro de la tira 15 al raíl `-`.
4. **Mide la tensión en la resistencia** (negra en la 15, roja en la 10). Es tu `V`.
5. **Mide la corriente**: punta roja a `mA`, escala de 20 mA. Quita el cable de la tira 15 al raíl `-` y pon el multímetro en su lugar (roja en la 15, negra en el raíl). Es tu `I`.
6. **Comprueba**: esperas `V / (R + 10 Ω)`; con 9,00 V y 1000 Ω, 8,91 mA (si tu multímetro no es del diseño clásico, usa la caída de tensión de su manual). La diferencia debería quedar dentro de un 2–3 %, la suma de los errores de las escalas de tensión, corriente y resistencia de tu manual.
7. **Devuelve la punta roja a `VΩ`.**

## Avería

Alguien ha montado el mismo circuito y «no funciona». Con la pila conectada, mides:

```text
Pila, en sus bornes:                      9,30 V
Corriente (amperímetro en la tira 14):    0,00 mA
Tira 10 respecto al raíl -:               9,30 V
Tira 15 respecto al raíl -:               9,30 V
Tira 14 respecto al raíl -:               0,00 V
```

La resistencia mide 1000 Ω fuera de la placa. ¿Dónde está el fallo?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Corriente cero: el circuito está **abierto** en algún punto. Para encontrarlo, **sigue la tensión** desde el positivo: donde un punto ve 9,30 V y el siguiente 0 V, está el corte.

- La tira 10 está a 9,30 V: le llega el positivo.
- La 15 también: sin corriente, en la resistencia no cae tensión (V = I·R = 0) y su otro extremo queda al mismo potencial (los 10 MΩ del voltímetro apenas roban nada).
- La 14, donde está la punta del amperímetro, a 0 V: el amperímetro la une al raíl `-`, pero nada la une a la resistencia.

El hueco está entre la 15 y la 14: resistencia en una columna, amperímetro en la de al lado. Mueve la punta a la 15 y la corriente aparece. Otras causas con los mismos síntomas, que se localizan igual: un raíl cortado por la mitad, un cable roto por dentro (la continuidad lo delata) o una pata que no ha entrado en el muelle.
</details>

## Resumen

- El multímetro es un conversor que mide tensiones pequeñas (200 mV en el diseño clásico); voltímetro, amperímetro y óhmetro convierten cada magnitud en una tensión.
- **Tensión en paralelo** (resistencia de entrada de unos 10 MΩ); **corriente en serie**, abriendo el circuito, con una *shunt* que roba hasta 200 mV.
- Un amperímetro en paralelo es un cortocircuito: para eso está el **fusible**. Devuelve la punta roja a `VΩ`.
- **Resistencia**: sin tensión y fuera del circuito.
- **Precisión** no es resolución: ±(0,5 % + 2 dígitos) a 9,00 V son ±0,065 V.
- **Efecto de carga**: el voltímetro cambia el circuito si el punto medido no tiene una resistencia mucho menor que la suya.
- En la placa, cada tira de cinco agujeros es un nodo; los raíles pueden estar cortados.
- **Netlist**: título en la primera línea, `R1 a b 1k`, nodo `0` = masa, `meg` es mega y `M` mili, `op` y `print` en `.control`, `.end`. Un amperímetro es una fuente de 0 V.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con la punta roja en <code>mA</code> y el selector en tensión, mides una pila nueva y lees 0,00 V. Luego intercalas el multímetro en un circuito con un LED encendido y el LED se apaga. Explica las dos cosas.</summary>

Con la punta en `mA`, entre las puntas solo hay la *shunt*: el instrumento es un amperímetro, diga lo que diga el selector. En los bornes de la pila, eso es un cortocircuito y el fusible se ha fundido; por eso marca cero. Con el fusible fundido, el borne `mA` no conecta con nada: al intercalarlo, **abres** el circuito y el LED se apaga. Cambia el fusible por uno del mismo valor y tipo (uno mayor deja de proteger) y vigila la punta antes de cada medida.
</details>

<details class="ej" markdown="1">
<summary>2. Mides el punto medio de un divisor de dos resistencias de 4,7 MΩ alimentado con 9 V. ¿Qué lee un voltímetro de 10 MΩ? ¿Y uno de 1 MΩ? Compruébalo con Python y con ngspice.</summary>

El voltímetro queda en paralelo con la resistencia de abajo:

```python
r = 4.7e6
print(round(divisor(9, r, paralelo(r, 10e6)), 2))  # => 3.64
print(round(divisor(9, r, paralelo(r, 1e6)), 2))  # => 1.34
```

```spice
Divisor de 4,7 Mohm con un voltimetro de 10 Mohm
V1 1 0 9
R1 1 2 4.7meg
R2 2 0 4.7meg
Rvolt 2 0 10meg
.control
op
print v(2)  $ => 3.64 V
.endc
.end
```

En lugar de 4,5 V, 3,64 V y 1,34 V. La resistencia que ve el punto medido (las dos de 4,7 MΩ en paralelo, 2,35 MΩ, como verás en el capítulo 10) es comparable a la del instrumento, que pasa a ser parte del circuito. Haría falta un instrumento de gigaohmios o un divisor de resistencias menores.
</details>

<details class="ej" markdown="1">
<summary>3. Una pila de 1,5 V y una resistencia de 100 Ω deberían dar 15 mA, pero en la escala de 20 mA (<em>shunt</em> de 10 Ω) lees 13,6 mA. ¿Está mal la resistencia? Escribe la netlist.</summary>

No necesariamente: con tensiones bajas, la *shunt* pesa mucho.

```spice
Pila de 1,5 V, 100 ohm y amperimetro de 20 mA
V1 1 0 1.5
Rshunt 1 2 10
Vamp 2 3 0
R1 3 0 100
.control
op
print i(Vamp)  $ => 13.64 mA
print v(1)-v(2)  $ => 136 mV
.endc
.end
```

El amperímetro se queda con 136 mV de 1,5 V: un 9 % menos de corriente. Antes de culpar a la resistencia, mídela fuera del circuito. Y si quieres la corriente sin instrumento intercalado, mide con el **voltímetro** la tensión en la resistencia y divide entre su valor medido: medir corriente sin abrir el circuito es un truco que usarás mucho para reparar.
</details>
