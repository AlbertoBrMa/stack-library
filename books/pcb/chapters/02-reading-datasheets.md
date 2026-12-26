# Leer una hoja de datos

Casi todo número que acaba en una placa sale de una hoja de datos: la tensión que aguanta un condensador, la corriente que puede dar la patilla de un microcontrolador, la separación entre las patas de un regulador, el tamaño de la almohadilla donde se suelda, la temperatura a la que un chip se apaga solo. Los libros anteriores ya han citado muchas («según la hoja de datos de…»), pero casi siempre con el dato ya escogido. Escogerlo es la parte difícil. Una hoja de datos tiene decenas de páginas, mezcla lo que el fabricante garantiza con lo que suele pasar, esconde condiciones en las notas al pie y, a veces, se contradice.

Este capítulo enseña a leerla como un contrato. Distinguirás los **máximos absolutos** (lo que lo rompe) de las **condiciones recomendadas** (donde funciona) y de las **características eléctricas** (lo que garantiza, y en qué condiciones), aprenderás a diseñar con el peor caso y no con el típico, a desconfiar de las curvas y a buscar la letra pequeña. El ejemplo principal es la hoja del LM2940 de Texas Instruments, el regulador de la fuente regulada del capítulo 6 de *Electrónica de potencia* que será la primera placa de este libro (capítulo 6), con la ayuda de las del ATmega328P de Microchip y del diodo 1N4148 de onsemi. Todos los datos que se citan están tomados de esas hojas: la SNVS769J del LM2940 (revisión J, de diciembre de 2014), la DS40002061A del ATmega328P (de 2018) y la 1N914/D del 1N4148 (revisión 6, de septiembre de 2024).

## Una hoja de datos es un contrato

Un fabricante de semiconductores fabrica millones de chips que no son idénticos: el grueso de una capa, el dopado de una zona o el ancho de una puerta varían de una oblea a otra y de un lote a otro. Al final de la línea, cada chip pasa unas pruebas, y los que no las cumplen se tiran. La hoja de datos dice qué pruebas son esas, o qué ha demostrado el fabricante por diseño y caracterización: es lo que se compromete a que cumpla **cualquier** chip que te venda, no el que tienes en la mano.

De ahí sale la distinción más importante de la hoja:

- Un valor **mínimo** o **máximo** es una **garantía**: todos los chips lo cumplen, en las condiciones que dice la tabla. La propia hoja del ATmega328P lo explica en una nota de sus tablas de consumo: los valores máximos son «límites de prueba en producción».
- Un valor **típico** es una **descripción**: lo que suele pasar con un chip normal, a 25 °C. Nadie te lo garantiza. Puede ser la media o la mediana de una muestra, o el valor del diseño, y la hoja rara vez dice cuál.

Un circuito que funciona con el valor típico funcionará con la mayoría de los chips, en la mesa, a temperatura ambiente. Un circuito que funciona con los mínimos y los máximos funcionará con todos los chips, en todo el rango de temperatura que dice la tabla. La diferencia entre las dos cosas es la diferencia entre un prototipo y un producto.

![Diagrama de bloques de las secciones de la hoja de datos del LM2940, en el orden en que aparecen, cada una unida con la pregunta de diseño que responde. Características y descripción: qué hace y para qué sirve, en el lenguaje del márketing. Patillas y sus funciones: qué va a cada patilla. Máximos absolutos y ESD: qué lo rompe. Condiciones recomendadas: dónde funciona. Información térmica: cuánto se calienta. Características eléctricas: qué garantiza el fabricante y en qué condiciones. Curvas típicas: cómo se comporta un chip normal, sin garantía. Aplicación, alimentación y layout: cómo lo usa el fabricante, en su opinión. Encapsulado, huella y pedidos: qué dimensiones tiene y qué huella propone, al final del documento. Las secciones de garantía, de máximos absolutos a características eléctricas, están destacadas.](figures/02-datasheet-anatomy.svg "Las secciones de una hoja de datos, en el orden de la del LM2940, y la pregunta que responde cada una")

## Dónde está cada cosa

Las hojas de los fabricantes grandes siguen casi todas el mismo orden, y la del LM2940 es un buen ejemplo: la portada con las **características** (*features*) y una descripción, el historial de **revisiones**, las **patillas**, las **especificaciones** (máximos absolutos, ESD, condiciones recomendadas, información térmica, características eléctricas y curvas típicas), una descripción detallada del funcionamiento, la **aplicación** típica, las recomendaciones de alimentación y de **layout** y, al final, los **dibujos del encapsulado**, la huella de ejemplo y la lista de referencias que se pueden pedir.

La portada está escrita para vender, y hay que leerla con eso en mente. La del LM2940 promete un margen de entrada de 6 a 26 V y una caída de «típicamente 0,5 V con 1 A». Las dos cosas son verdad, pero la primera no es lo que garantiza la tabla de características (verás que pide algo más de 6 V) y la segunda es un típico. Las decisiones se toman con las tablas de las especificaciones, nunca con la portada.

## Máximos absolutos: lo que lo rompe

La tabla de **máximos absolutos** (*absolute maximum ratings*) dice qué hay que no superar nunca, ni un instante, para que el chip no se dañe. Lo importante está en su nota, que todas las hojas repiten con palabras parecidas. La del LM2940 dice que son «límites por encima de los cuales el dispositivo puede dañarse», y que las condiciones recomendadas son aquellas en las que funciona, pero «sin que las especificaciones estén aseguradas». La del ATmega328P es más explícita: no implica funcionar en esas condiciones, y exponerlo a ellas durante mucho tiempo «puede afectar a su fiabilidad».

Es decir: **un máximo absoluto no es un punto de funcionamiento.** Que el ATmega328P aguante 6,0 V en su alimentación (su tabla lo llama «tensión máxima de funcionamiento», pero está en la tabla de máximos absolutos) no quiere decir que funcione bien a 6 V: sus características solo se especifican hasta 5,5 V. Diseñar a 6 V es diseñar sin red.

Lo que dicen las tres hojas del ejemplo:

- **LM2940** (versión LM2940-N): la entrada aguanta 60 V durante 100 ms como mucho (en la versión LM2940C, 45 V durante 1 ms); la potencia está «limitada internamente» (por su protección térmica); la unión, 150 °C como máximo; la soldadura por ola del TO-220, 260 °C durante 10 s; el almacenamiento, de −65 a 150 °C. Y, en otra tabla, aguanta descargas electrostáticas de ±2000 V con el modelo del cuerpo humano (HBM), el ensayo de manipulación que se explica en el capítulo 18.
- **ATmega328P**: cualquier patilla, salvo RESET, entre −0,5 V y VCC + 0,5 V; RESET, hasta 13 V (para poder programarlo en paralelo con 12 V); 40 mA por patilla de E/S; 200 mA por las patillas VCC y GND.
- **1N4148**: 100 V de tensión inversa repetitiva; 200 mA de corriente media rectificada y 300 mA en continua; picos no repetitivos de 1 A durante 1 s y de 4 A durante 1 µs; la unión, de −55 a 175 °C.

Fíjate en una ausencia: la tabla del LM2940 no da una tensión de entrada máxima *continua*, solo la de un transitorio de 100 ms. El máximo continuo hay que deducirlo de las condiciones recomendadas (26 V). Las tablas de máximos absolutos no siempre están completas, y lo que falta no está permitido.

### Los máximos absolutos de las patillas

El «−0,5 V a VCC + 0,5 V» del ATmega328P aparece, con esas cifras o parecidas, en casi todos los circuitos integrados CMOS, y tiene un significado físico: cada patilla tiene un diodo de protección hacia VCC y otro hacia GND (capítulo 2 de *Electrónica digital*). Medio voltio por fuera de los raíles es lo que hace falta para que esos diodos empiecen a conducir de verdad. Una señal que viene de otra placa alimentada antes que la tuya, o un pulsador con un cable largo que recibe una descarga, se salta ese límite con facilidad, y la corriente que entra por el diodo de protección puede alimentar todo el chip por la patilla equivocada. Es una de las razones de las resistencias en serie y los diodos TVS de los conectores (capítulo 18).

## Condiciones recomendadas: donde funciona

Las **condiciones recomendadas de funcionamiento** (*recommended operating conditions*) son el rango dentro del cual el fabricante dice que el chip funciona. En el LM2940: entrada de 6 a 26 V, y temperatura de −40 a 125 °C para el LM2940-N en TO-220 y de 0 a 125 °C para el LM2940C. Esa diferencia importa al comprar: la referencia LM2940CT-5.0 es la versión C (de 0 a 125 °C, según la lista de pedidos al final de la hoja) y la LM2940T-5.0 es la N (de −40 a 125 °C). Para un banco de laboratorio da igual; para algo que pase el invierno en un coche, no.

Entre las condiciones recomendadas y los máximos absolutos queda una franja en la que el chip no se rompe, pero tampoco promete nada. Y dentro de las condiciones recomendadas, las características eléctricas pueden exigir algo más: la tabla del LM2940 especifica su salida de 5 V con una entrada de **6,25 V** como mínimo, no de 6. Todo junto forma una escalera:

![Dos escalas horizontales de tensión con los límites de dos hojas de datos. Arriba, la entrada del LM2940-N: la tabla de características eléctricas se cumple de 6,25 a 26 V; las condiciones recomendadas van de 6 a 26 V; el máximo absoluto es de 60 V durante 100 ms como mucho; y por debajo de cero, la hoja garantiza que soporta −15 V en continua (inversión de polaridad, con 100 Ω de carga) y −50 V durante 100 ms. Abajo, la alimentación del ATmega328P: sus características se especifican de 1,8 a 5,5 V, con la frecuencia máxima según la tensión; el máximo absoluto es de 6,0 V; y cualquier patilla, salvo RESET, debe quedar entre −0,5 V y VCC + 0,5 V.](figures/02-limits-ladder.svg "La escalera de límites: lo que garantiza la tabla, dentro de lo recomendado, dentro de lo que no lo rompe")

## Típico, mínimo y máximo

Las **características eléctricas** son el corazón de la hoja, y cada fila hay que leerla entera: el parámetro, sus **condiciones de prueba**, y el mínimo, el típico y el máximo. La cabecera de la tabla del LM2940 fija las condiciones por defecto: «salvo que se especifique otra cosa, VIN = VOUT + 5 V, IOUT = 1 A y COUT = 22 µF», y añade la regla más importante: los mínimos y máximos se aplican en todo el rango de temperatura recomendado, salvo que se indique otra cosa, y los típicos son a TA = TJ = 25 °C. Por eso muchas filas aparecen dos veces, una para todo el rango y otra con «TJ = 25 °C», más estrecha. Para la versión de 5 V:

| Parámetro | Condiciones | Mín. | Típ. | Máx. |
|---|---|---|---|---|
| Tensión de salida | 5 mA ≤ IOUT ≤ 1 A | 4,75 V | 5 V | 5,25 V |
| Tensión de salida | 5 mA ≤ IOUT ≤ 1 A, TJ = 25 °C | 4,85 V | 5 V | 5,15 V |
| Tensión de entrada | 5 mA ≤ IOUT ≤ 1 A | 6,25 V | | 26 V |
| Corriente de reposo | VIN = VOUT + 5 V, IOUT = 1 A | | 30 mA | 60 mA |
| Corriente de reposo | lo mismo, TJ = 25 °C | | 30 mA | 45 mA |
| Caída mínima | IOUT = 1 A | | 0,5 V | 1 V |
| Caída mínima | IOUT = 1 A, TJ = 25 °C | | 0,5 V | 0,8 V |

Otros fabricantes marcan en **negrita** los límites que valen en todo el rango de temperatura; TI, en esta hoja, lo hace con las filas repetidas. Sea cual sea el convenio, está explicado en la cabecera de la tabla o en una nota, y hay que buscarlo antes de leer un solo número.

Con esta tabla se pueden comprobar dos cosas que la portada no dice. La primera: la tensión de entrada mínima de 6,25 V no es un número caprichoso, sino la salida más alta posible más la caída más grande posible:

```python
v_sal_max, caida_max = 5.25, 1.0
print(v_sal_max + caida_max, "V")  # => 6.25 V
```

La segunda: el peor caso de la potencia que se queda en el regulador. El apartado de disipadores de la hoja da la fórmula, en la que IL es la corriente de la carga e IG la de reposo, que entra por la entrada y sale por masa: `PD = (VIN − VOUT)·IL + VIN·IG`. Con la entrada de 9 V de la fuente del libro y 1 A:

```python
def p_reg(v_in, v_out, i_l, i_g):
    """Potencia en el regulador, con la fórmula del apartado de disipadores de la hoja."""
    return (v_in - v_out) * i_l + v_in * i_g

print(round(p_reg(9.0, 5.0, 1.0, 0.030), 2), "W típicos")  # => 4.27 W típicos
print(round(p_reg(9.0, 4.75, 1.0, 0.060), 2), "W en el peor caso")  # => 4.79 W en el peor caso
```

Con los valores típicos, 4,27 W (el número del capítulo 6 de *Electrónica de potencia*, que hacía las cuentas a 25 °C). Con la salida más baja que admite la tabla y la corriente de reposo más alta, la del rango completo de temperatura, 4,79 W: un 12 % más. El disipador se elige con este segundo número. Tomar los peores valores de todos los parámetros a la vez es pesimista (es difícil que un chip tenga a la vez la salida más baja y el reposo más alto), pero es lo que se puede defender sin datos de la distribución, que la hoja no da.

### Las condiciones de prueba mandan

Un valor solo vale en sus condiciones. La regulación de carga del LM2940 (cuánto baja la salida al pasar de 50 mA a 1 A) es de 35 mV típicos y 50 como máximo a 25 °C, pero la carga mínima de la tabla de la tensión de salida es de 5 mA: por debajo de esa corriente, la hoja no promete nada. La corriente de reposo de 30 mA es con 5 V entre la entrada y la salida; la descripción de la portada explica que, cuando esa diferencia baja de unos 3 V (cerca de la caída mínima), la corriente de reposo sube. Y el condensador de salida no es un adorno de la tabla: todas las filas suponen COUT = 22 µF, y la hoja dedica un apartado entero a cuál debe ser (lo verás en la sección de las curvas).

En la hoja del 1N4148 pasa algo parecido, y es fácil equivocarse de fila. La tabla de características agrupa varios diodos (1N914, 1N916, 1N4148, 1N4448 y sus variantes), y cada fila de la tensión directa vale solo para algunos: para el **1N4148**, la única es «1,0 V como máximo con 10 mA». La fila de «0,62 a 0,72 V con 5 mA» es del 1N914B y del 1N4448, no del 1N4148. Si diseñas un limitador o un detector con el 1N4148 contando con 0,62 V como mínimo, estás usando una garantía que su hoja no da.

## Las notas al pie y la letra pequeña

Las notas al pie son donde las hojas esconden las condiciones que no caben en la tabla, y a veces sus errores. Cuatro ejemplos de las hojas de este capítulo:

**Una contradicción en la hoja del LM2940.** La nota 3 de los máximos absolutos dice que la resistencia térmica de la unión al ambiente del TO-220 «en aire quieto y sin disipador» es de 23,3 °C/W. Pero la tabla de información térmica da los mismos 23,3 °C/W con una nota distinta: es para el encapsulado montado en vertical, «con un disipador», cuya resistencia al ambiente es de 21,7 °C/W. Y el apartado de disipadores repite «23,3 °C/W para el TO-220 (con un disipador de 21,7 °C/W)». Las cuentas dicen cuál es la buena: la tabla térmica da 1,1 °C/W de la unión a la cara inferior de la cápsula, y

```python
print(round(23.3 - 1.1 - 21.7, 1), "°C/W para la unión entre cápsula y disipador")  # => 0.5 °C/W para la unión entre cápsula y disipador
```

sobra medio grado por vatio, justo lo que la propia hoja atribuye a una lengüeta bien montada con pasta. Los 23,3 °C/W son **con disipador**; el «sin disipador» de la nota 3 es una errata. Un TO-220 al aire, sin disipador, tiene bastante más: si diseñas con 23,3 °C/W sin disipador, el regulador se calentará mucho más de lo calculado.

**Dos temperaturas máximas.** La tabla de máximos absolutos da 150 °C para la unión; el apartado de disipadores calcula con 125 °C, «la temperatura máxima admisible de la unión para piezas de grado comercial». No es una contradicción: 150 °C es lo que lo rompe; 125 °C es el final de las condiciones recomendadas, y es con lo que hay que diseñar.

**Los grupos de patillas del ATmega328P.** Cada patilla aguanta 40 mA según los máximos absolutos, pero las notas 3 y 4 de la tabla de características en continua añaden que la suma de las corrientes que absorben las patillas, por grupos, no debe pasar de 100 mA: C0–C5 con ADC6 y ADC7; B0–B5 con D5–D7 y las del cristal; y D0–D4 con RESET. (Para las corrientes que salen de las patillas, los grupos y el límite, 150 mA, son otros.) Ocho LED de 15 mA en el puerto D parecen caber en un puerto de 8 patillas de 40 mA, pero si además hay seis en el puerto B:

```python
GRUPOS_IOL = {"C0-C5, ADC6, ADC7": 100, "B0-B5, D5-D7, XTAL": 100, "D0-D4, RESET": 100}
leds = {"D0-D4, RESET": 5 * 15, "B0-B5, D5-D7, XTAL": 3 * 15 + 6 * 15}
for grupo, total in leds.items():
    ok = "bien" if total <= GRUPOS_IOL[grupo] else "MAL"
    print(f"{grupo}: {total} mA de {GRUPOS_IOL[grupo]}", ok)
```

```text
D0-D4, RESET: 75 mA de 100 bien
B0-B5, D5-D7, XTAL: 135 mA de 100 MAL
```

D5–D7 comparten grupo con el puerto B, no con D0–D4: el límite no va por puertos, va por cómo están repartidas las patillas de alimentación dentro del chip. Además, las mismas notas avisan de que, por encima de la corriente de prueba (20 mA a 5 V), la tensión de salida ya no está garantizada.

**Las unidades.** La tabla térmica del 1N4148 da su resistencia térmica de la unión al ambiente, 300, en «°C», cuando es en °C/W. Es una errata obvia, pero un recordatorio útil: las unidades de una hoja también hay que leerlas con sentido crítico. Y si copias una tabla de un PDF con un programa, comprueba los símbolos: al extraer el texto de esa misma hoja, la «µ» de «100 µA» sale como una «m», y «0,025 µA» de fuga se convierte en 0,025 mA, mil veces más. Ante la duda, mira la página tal como se imprime.

## Las curvas

Las **características típicas** (*typical characteristics*) son gráficas: la salida frente a la temperatura, la caída mínima frente a la corriente, la corriente de reposo frente a la entrada. Son muy útiles para entender cómo se comporta el chip y para estimar lo que pasará fuera de las condiciones de la tabla, pero tienen dos trampas:

1. **Son típicas.** Salvo que digan otra cosa, muestran un chip normal (o unos pocos) a 25 °C, y no garantizan nada. Si la curva de la caída mínima pasa por 0,4 V a 1 A y la tabla dice 0,5 típico y 1 como máximo, el número de diseño es el de la tabla.
2. **Tienen condiciones**, escritas en el título o en una esquina de la gráfica: la tensión de entrada, la carga, el condensador. Una curva de la corriente de reposo medida con 5 mA de carga no dice nada de lo que pasa con 1 A.

Hay curvas que sí son especificaciones, y la hoja lo dice. La del LM2940 que fija la **ventana de ESR** del condensador de salida (su figura 27) es parte del requisito de estabilidad: el texto exige al menos 22 µF con una ESR de entre 100 mΩ y 1 Ω, en todo el rango de temperatura, y añade que la ESR de un electrolítico de aluminio puede multiplicarse por unas 30 al bajar de 25 a −40 °C. El electrolítico del capítulo 6 de *Electrónica de potencia*, con 0,30 Ω según su hoja, cae en el centro de la ventana a 25 °C, pero:

```python
esr_25 = 0.30
print(round(esr_25 * 30, 1), "Ω a -40 °C")  # => 9.0 Ω a -40 °C
```

A −40 °C se saldría de la ventana con mucho. Para un banco de laboratorio no importa; para un LM2940-N en un coche en invierno, sí, y la hoja propone la solución: poner un tántalo en paralelo, cuya ESR varía poco con la temperatura.

La otra curva-especificación del capítulo es la de la **frecuencia máxima** del ATmega328P frente a su alimentación (figura 29-1 de su hoja): 4 MHz a 1,8 V, 10 MHz a 2,7 V y 20 MHz de 4,5 a 5,5 V, con la precisión de que es recta entre esos puntos. Como el texto da los puntos y la forma, se puede convertir en una función sin leer nada a ojo en la gráfica:

```python
def f_max_mhz(vcc):
    """Frecuencia máxima del ATmega328P según su figura 29-1 (tramos rectos)."""
    puntos = [(1.8, 4.0), (2.7, 10.0), (4.5, 20.0), (5.5, 20.0)]
    if not puntos[0][0] <= vcc <= puntos[-1][0]:
        raise ValueError("fuera del margen de alimentación")
    for (v0, f0), (v1, f1) in zip(puntos, puntos[1:]):
        if vcc <= v1:
            return f0 + (f1 - f0) * (vcc - v0) / (v1 - v0)
    raise AssertionError

print(round(f_max_mhz(3.3), 2), "MHz")  # => 13.33 MHz
print(round(f_max_mhz(4.75), 2), "MHz")  # => 20.0 MHz
v16 = 2.7 + (16 - 10) / (20 - 10) * (4.5 - 2.7)
print(round(v16, 2), "V")  # => 3.78 V
```

Con 16 MHz, el cristal de la placa del capítulo 15, la alimentación no puede bajar de 3,78 V. Con la salida más baja del LM2940 (4,75 V) sobra margen; a 3,3 V, el chip solo está garantizado hasta 13,3 MHz.

![Gráfica de la frecuencia máxima de reloj del ATmega328P frente a su tensión de alimentación, redibujada con los puntos que da su hoja de datos. La línea sube recta de 4 MHz a 1,8 V hasta 10 MHz a 2,7 V, después recta hasta 20 MHz a 4,5 V, y sigue plana en 20 MHz hasta 5,5 V. La zona por debajo de la línea es la de funcionamiento seguro. Una línea discontinua horizontal a 16 MHz corta la curva en 3,78 V; a 3,3 V la curva da 13,3 MHz, por debajo de 16.](figures/02-speed-grade.svg "La frecuencia máxima del ATmega328P según su alimentación: con 16 MHz hacen falta al menos 3,78 V")

## Diseñar con la hoja: el disipador del LM2940

El apartado de disipadores de la hoja del LM2940 es un buen ejemplo de procedimiento de diseño escrito por el fabricante, y se puede seguir paso a paso con los números del peor caso:

1. La potencia, con la fórmula de antes: 4,79 W en el peor caso.
2. La subida de temperatura admisible: `TR = TJ(MAX) − TA(MAX)`, con 125 °C para la unión y la temperatura ambiente más alta que vaya a ver el circuito; por ejemplo, 40 °C dentro de una caja.
3. La resistencia térmica total admisible: `RθJA = TR/PD`.
4. La del disipador: `RθSA = RθJA − RθCS − RθJC`, con la hoja proponiendo 3 °C/W para `RθJC` y, si no se sabe cómo se va a montar, 2 °C/W para `RθCS`.

```python
T_J_MAX, T_A_MAX = 125.0, 40.0
R_JC, R_CS = 3.0, 2.0
p = p_reg(9.0, 4.75, 1.0, 0.060)
r_ja = (T_J_MAX - T_A_MAX) / p
r_sa = r_ja - R_CS - R_JC
print(round(r_ja, 1), round(r_sa, 1))  # => 17.7 12.7
```

Un disipador de 12,7 °C/W o menos. Y una nota más del procedimiento: si la `RθJA` admisible saliera de 23,3 °C/W o más, la hoja dice que no hace falta disipador, pero ya sabes que esos 23,3 °C/W son con uno de 21,7 °C/W. La hoja del regulador da un procedimiento; la hoja del disipador da su resistencia térmica, y esa se mide en unas condiciones (vertical, en aire quieto, con una subida concreta) que también hay que leer.

## El dibujo del encapsulado y la huella recomendada

Al final de la hoja están los **dibujos mecánicos** del encapsulado, con todas sus cotas y tolerancias, y casi siempre una **huella de ejemplo** (*land pattern*) con el tamaño y la posición de las almohadillas que el fabricante recomienda, y a veces la abertura de la plantilla de pasta. Son las páginas que se usan para crear o comprobar una huella (capítulo 5), y tienen sus propias reglas de lectura:

- **Las unidades y el control.** El dibujo del TO-220 (NDG0003F) avisa de que sus cotas de control están en pulgadas y las de milímetros, entre corchetes, son solo de referencia. El del SOT-223 (DCY0004A) está en milímetros. Las cotas entre paréntesis son de referencia y no tienen tolerancia.
- **Qué dibujo corresponde a tu pieza.** El LM2940 en TO-220 tiene tres dibujos distintos al final de su hoja (NDE, NDG y NEB), y es la lista de pedidos la que dice cuál corresponde a cada referencia: la LM2940CT-5.0/NOPB usa el NDE; la LM2940CT-5.0/LF01, el NDG. Dos piezas con el mismo nombre comercial pueden tener patas de distinta forma.
- **La huella es un ejemplo, no una norma.** La propia hoja lo dice en una nota de la huella del SOT-223: «la publicación IPC-7351 puede tener diseños alternativos». La norma IPC-7351 calcula las almohadillas a partir de las cotas del encapsulado y de las tolerancias de fabricación y montaje; la huella de una biblioteca (la de KiCad, por ejemplo) puede salir de esa norma y no coincidir exactamente con la del fabricante. El capítulo 5 compara la huella del SOT-223 de esta hoja con la de KiCad, cota a cota.

## Revisiones, erratas y de dónde sacar la hoja

Una hoja de datos cambia con el tiempo, y el código que la identifica dice qué versión tienes. La del LM2940 es la **SNVS769J**: la letra final es la revisión, y la portada dice «marzo de 2000, revisada en diciembre de 2014». Su historial de revisiones lista qué cambió de la I a la J (se añadieron las secciones de patillas, ESD, aplicación y layout, se quitaron encapsulados obsoletos). Pero al final del mismo PDF, los dibujos mecánicos y la lista de pedidos se regeneran por separado y tienen fechas más recientes (el del SOT-223 es de 2026): la hoja que descargas hoy no es exactamente la de hace un año, aunque su letra no haya cambiado.

Los microcontroladores tienen, además, **erratas**: fallos conocidos del chip, que dependen de la revisión del silicio. La hoja del ATmega328P dedica un capítulo a las suyas: en la revisión K del chip, por ejemplo, el oscilador de cristal de «excursión completa» no está disponible, han cambiado algunos tiempos de la programación en paralelo y el identificador que se lee por debugWIRE es otro. Si un programador te dice que el chip «no es un ATmega328P» o un oscilador no arranca, mira las erratas antes que el soldador.

Tres costumbres que ahorran disgustos:

1. **Descarga la hoja de la web del fabricante**, no de un distribuidor ni de un agregador: pueden tener una revisión antigua, o la de otro fabricante del mismo número (un 1N4148 lo fabrican muchos, y sus hojas no son idénticas).
2. **Apunta la revisión** en tus notas de diseño (capítulo 4) junto a cada dato que uses.
3. **Lee la hoja entera** del componente principal al menos una vez, incluidas las secciones de aplicación y de layout. La del LM2940 dice en su apartado de layout lo que más importa para su placa: los condensadores de entrada y de salida, en la misma cara que el regulador y lo más cerca posible, con sus masas devueltas a la patilla de masa del regulador por pistas tan anchas y cortas como se pueda. El capítulo 6 lo aplica.

## En la mesa

Vas a comprobar una fila de una hoja de datos con un 1N4148: su tensión directa con tres corrientes. Necesitas tres diodos 1N4148, tres resistencias de 3,9 kΩ, 820 Ω y 390 Ω (de ±5 % o mejor), una fuente de 5 V (la de laboratorio, o un USB), una protoboard y el multímetro.

Monta los tres circuitos, cada uno con su diodo en directa en serie con su resistencia, y mide la tensión en cada diodo y la tensión de la fuente. Calcula la corriente de cada uno como `(V_fuente − V_F)/R`. Lo esperado sale de una simulación con el modelo del 1N4148 de *Electrónica analógica* (capítulo 2 de ese libro), ajustado a valores típicos:

```spice
1N4148 en directa con tres resistencias desde 5 V
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
V1 vcc 0 5
R1 vcc a1 3.9k
D1 a1 0 D1N4148
R2 vcc a2 820
D2 a2 0 D1N4148
R3 vcc a3 390
D3 a3 0 D1N4148
.control
op
let i1 = (5 - v(a1)) / 3.9k
let i3 = (5 - v(a3)) / 390
print v(a1)  $ => 623 mV
print v(a2)  $ => 695 mV
print v(a3)  $ => 732 mV
print i1  $ => 1,12 mA
print i3  $ => 10,9 mA
.endc
.end
```

| Medida | Simulado (modelo típico) | Lo que garantiza la hoja del 1N4148 |
|---|---|---|
| V_F con unos 1,1 mA | 0,62 V | nada |
| V_F con unos 5,3 mA | 0,70 V | nada (la fila de 5 mA es de otros diodos) |
| V_F con unos 11 mA | 0,73 V | 1,0 V como máximo con 10 mA |

Lo interesante es la última columna. Tu medida debería quedar cerca de la simulación (unas decenas de milivoltios arriba o abajo, según el diodo y su fabricante, y algo menos si el diodo está caliente: la tensión directa baja unos 2 mV por grado), y **muy** por debajo del máximo garantizado. Esa distancia entre lo típico y lo garantizado es normal: el fabricante deja margen para todos sus lotes y para todo el rango de temperatura, y es lo que te protege si diseñas con el máximo.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no basta con medir un diodo?</summary>

Porque mides **un** diodo, de un lote, a una temperatura. La hoja habla de todos. Si mides 0,70 V con 5 mA y diseñas un circuito que necesita que el diodo caiga menos de 0,72 V, funcionará con ese diodo y quizá con todos los de esa bolsa, pero la hoja no promete nada a 5 mA para el 1N4148, y el próximo lote, de otro fabricante, puede caer 0,75 V. Medir sirve para comprobar que el componente es lo que dice ser y que el modelo es razonable; diseñar se hace con la hoja.
</details>

## Avería

Un compañero ha diseñado una placa con un ATmega328P con un cristal de 16 MHz y, para ahorrarse un regulador, lo alimenta a 3,3 V desde el mismo regulador que alimenta un sensor. En la mesa funciona perfectamente. Monta diez placas y dos de ellas se cuelgan de vez en cuando, sobre todo al empezar el día, cuando el taller está frío, o cuando un relé de la placa conmuta. Ha comprobado las soldaduras, el cristal y los condensadores de carga, y ha cambiado el programa del cuelgue por uno que solo hace parpadear un LED: también se cuelga, aunque menos. ¿Qué pasa?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El chip trabaja fuera de su zona de funcionamiento seguro. Según la figura de frecuencia máxima de la hoja del ATmega328P, a 3,3 V solo está garantizado hasta 13,3 MHz, y para 16 MHz necesita 3,78 V como mínimo (la cuenta de la sección de las curvas). Que funcione en la mesa no contradice la hoja: la mayoría de los chips funcionan bastante por encima de la frecuencia garantizada a temperatura ambiente, porque la garantía cubre el peor chip del peor lote en el peor extremo de temperatura. Pero «la mayoría» no es «todos», y ocho de diez placas funcionando es justo lo que cabe esperar de un diseño que depende del típico. El frío y las caídas de tensión cuando conmuta el relé lo empujan aún más fuera.

Las soluciones correctas son dos: alimentar el ATmega a 5 V (con 16 MHz, hasta 20 MHz garantizados en todo el rango de 4,5 a 5,5 V) y adaptar los niveles del sensor si es de 3,3 V, o seguir a 3,3 V con un cristal de 8 MHz (garantizado hasta 13,3 MHz a esa tensión) y ajustar el programa al nuevo reloj. Y una tercera precaución, independiente: configurar el detector de caída de tensión (*brown-out*) en un umbral compatible con la frecuencia, para que el chip se mantenga en reset en lugar de ejecutar instrucciones al azar cuando la alimentación baja (capítulo 26 de *Electrónica digital*).
</details>

## Resumen

- Una hoja de datos es un **contrato**: los mínimos y máximos son garantías para todos los chips en las condiciones de la tabla; los típicos describen un chip normal a 25 °C y no garantizan nada.
- Los **máximos absolutos** dicen lo que lo rompe, no dónde funciona. Las **condiciones recomendadas** dicen dónde funciona, y las **características eléctricas**, qué cumple y en qué condiciones; entre todos forman una escalera de límites.
- Cada fila de las características se lee con sus condiciones de prueba y con el convenio de temperatura de la tabla (filas repetidas a 25 °C, o límites en negrita). En una hoja que agrupa varios componentes, comprueba que la fila es del tuyo.
- Se diseña con el **peor caso**: en el LM2940 con 9 V de entrada y 1 A, 4,79 W en lugar de 4,27; la entrada mínima de 6,25 V sale de la salida máxima más la caída máxima.
- Las **notas al pie** guardan condiciones y, a veces, errores: el «sin disipador» de la nota de la `RθJA` del LM2940 contradice su tabla térmica; los grupos de patillas del ATmega328P limitan la corriente total a 100 mA por grupo.
- Las **curvas** son típicas y tienen condiciones; algunas son especificaciones (la ventana de ESR del LM2940, la frecuencia máxima del ATmega328P frente a su tensión).
- Los **dibujos del encapsulado** y la huella de ejemplo están al final; la lista de pedidos dice qué dibujo es el de tu referencia. La huella del fabricante es un ejemplo y puede no coincidir con la de IPC-7351.
- Descarga la hoja del fabricante, apunta su **revisión** y mira las **erratas** del silicio.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: «la hoja del ATmega328P admite 6 V en VCC, así que puedo alimentarlo directamente con cuatro pilas alcalinas de 1,5 V». Explica qué está confundiendo y qué tensión puede llegar a tener ese paquete de pilas.</summary>

Está leyendo la tabla de **máximos absolutos** como si fuera de funcionamiento. Los 6,0 V son el límite que el chip no debe superar nunca para no dañarse, y la propia nota de la tabla dice que funcionar ahí no está implícito y que exponerlo mucho tiempo puede afectar a su fiabilidad. Las características del ATmega328P se especifican de 1,8 a 5,5 V: por encima de 5,5 V nada está garantizado, ni siquiera que lea bien sus entradas.

Y el paquete de pilas no da exactamente 6 V. Una alcalina nueva, en vacío, suele estar algo por encima de su tensión nominal de 1,5 V (mira la hoja de datos de la pila que uses: muchas dan valores de en torno a 1,6 V recién fabricadas), así que cuatro nuevas pueden pasar de 6 V, por encima incluso del máximo absoluto. Con el uso, la tensión baja y acaba por debajo de 5 V. La solución es un regulador (un LDO de 5 V con una caída pequeña, o mejor uno de 3,3 V con el reloj adecuado) o usar tres pilas en lugar de cuatro, comprobando la frecuencia máxima en todo el margen de tensión de las pilas, desde nuevas hasta descargadas.
</details>

<details class="ej" markdown="1">
<summary>2. Con la hoja del LM2940, calcula la potencia típica y la del peor caso si la fuente del libro se alimentara a 12 V en lugar de 9 V, con 1 A de carga. ¿Qué resistencia térmica debería tener el disipador para una temperatura ambiente máxima de 40 °C?</summary>

Se reutilizan las funciones del capítulo, con 12 V de entrada:

```python
p_t = p_reg(12.0, 5.0, 1.0, 0.030)
p_w = p_reg(12.0, 4.75, 1.0, 0.060)
print(round(p_t, 2), round(p_w, 2), "W")  # => 7.36 7.97 W
r_sa_12 = (T_J_MAX - T_A_MAX) / p_w - R_CS - R_JC
print(round(r_sa_12, 2), "°C/W")  # => 5.66 °C/W
```

La potencia típica sube a 7,36 W y la del peor caso, a casi 8 W. Con 40 °C de ambiente y 125 °C en la unión, el disipador tiene que tener 5,7 °C/W o menos, con los 2 °C/W prudentes para el montaje que propone la hoja si no se conoce. Si se monta con pasta y bien apretado y se toma 0,5 °C/W, el requisito se relaja a unos 7,2 °C/W. En cualquier caso, es un disipador bastante más grande que el de 9 V, y la potencia se ha casi duplicado para dar la misma salida: el rendimiento de un regulador lineal empeora con cada voltio de entrada (capítulo 1 de *Electrónica de potencia*).
</details>

<details class="ej" markdown="1">
<summary>3. Vas a conectar la salida de un sensor alimentado a 5 V a una patilla de un microcontrolador alimentado a 3,3 V, cuya hoja da para las patillas un máximo absoluto de −0,5 V a VCC + 0,5 V. ¿Qué pasa cuando el sensor da 5 V? ¿Y si el sensor se enciende antes que el microcontrolador?</summary>

Con VCC = 3,3 V, la patilla admite como mucho 3,8 V. Con 5 V a la entrada, el diodo de protección de la patilla hacia VCC conduce: la patilla se queda en unos 3,3 V más la caída del diodo, y por el diodo entra una corriente que solo limita la resistencia de salida del sensor. Aunque el chip no se rompa enseguida, se está saltando un máximo absoluto, y esa corriente entra en el raíl de 3,3 V: si el resto del circuito consume poco, puede subir la tensión de VCC por encima de lo que da el regulador.

Si el sensor se enciende antes, el caso es peor: con el microcontrolador sin alimentar, VCC está a 0 V y el límite de la patilla es de solo 0,5 V. Los 5 V del sensor alimentan el microcontrolador **a través del diodo de protección**, que no está pensado para eso: el chip puede arrancar a medias, con una tensión indefinida, o calentarse esa patilla. Es el fenómeno de la alimentación parásita, y es habitual en placas con varias alimentaciones que no se encienden a la vez.

Soluciones: un adaptador de niveles; un divisor resistivo que baje los 5 V a unos 3,3 V (y que, además, limite la corriente si el microcontrolador está apagado); o, si la hoja del microcontrolador lo permite expresamente, una patilla «tolerante a 5 V», cuyo máximo absoluto no depende de VCC. En todos los casos, la respuesta sale de la tabla de máximos absolutos y de sus notas, no de que «en la mesa funcionó».
</details>
