# Qué es la electrónica y cómo usar esta serie

Llevas años programando sobre máquinas eléctricas sin necesitar saber qué pasa dentro: el cargador del móvil se calienta, el LED de una Raspberry Pi parpadea, el portátil anuncia «quedan 3 horas». En *Cómo funciona un ordenador* bajaste hasta el transistor visto como un interruptor (capítulo 6). Esta serie empieza justo debajo: qué es la corriente que pasa por ese interruptor, por qué hace falta una resistencia delante de un LED y cómo se encuentra el componente que ha fallado en una placa.

Este capítulo es el mapa: qué vas a poder construir y reparar (y cuánto falta para hacerlo como un profesional), cómo se trabaja cada capítulo, qué material necesitas, tu primera simulación con **ngspice** y las normas de seguridad de todo el libro.

## Electricidad y electrónica

Las dos palabras se usan casi como sinónimos, pero señalan oficios distintos.

La **electricidad**, en el sentido del electricista, es mover **energía**: llevarla hasta tu casa, repartirla por los enchufes y convertirla en calor, luz o movimiento. Sus preguntas son de potencia y seguridad: qué cable aguanta 16 A, qué protección necesita un baño.

La **electrónica** usa la electricidad para manejar **información** y para **controlar** la energía con precisión. Un circuito electrónico amplifica la señal de un micrófono, convierte una temperatura en un número o enciende un motor cuando un microcontrolador lo ordena. Su pieza característica es el componente que **controla una corriente con otra**: antes la válvula de vacío, hoy el **transistor**.

La frontera es borrosa y no importa mucho: las dos se apoyan en las mismas leyes, que ocupan casi todo este libro. Los diodos y transistores llegan en la parte V, cuando ya sepas medir y calcular lo que pasa a su alrededor.

## Qué vas a poder hacer, y cuánto cuesta de verdad

Al terminar este libro sabrás:

- Calcular, simular y **medir** circuitos de resistencias, condensadores y bobinas, en continua y en alterna.
- Leer un esquema sencillo, montarlo en una placa de prototipos y comprobar que hace lo que debe.
- Elegir una resistencia por su valor, su tolerancia y su potencia; alimentar un LED o gobernar un motor pequeño con un transistor.
- Diagnosticar averías sencillas: una resistencia abierta, una pila agotada que «marca bien», un cable que corta, un LED al revés.

Al terminar la serie deberías poder diseñar un dispositivo completo con un microcontrolador, sus sensores, su alimentación y su placa, y reparar con criterio buena parte de lo que se estropea en casa.

Pero conviene ser honesto con la escala. Un grado universitario de ingeniería en España suma **240 créditos ECTS**, y cada crédito equivale a entre 25 y 30 horas de trabajo del estudiante, contando clases, prácticas y estudio (Real Decreto 1125/2003):

```python
creditos = 240
for horas_por_credito in (25, 30):
    print(creditos * horas_por_credito)
# 6000 y 7200 horas; a 25 h por crédito, a jornada completa:
print(f"{240 * 25 / (40 * 46):.1f} años a 40 h/semana y 46 semanas/año")  # => 3.3 años a 40 h/semana y 46 semanas/año
```

Unas 6.000–7.200 horas, y eso solo lleva a la línea de salida: el oficio se aprende después, con años de práctica en una especialidad. Esta serie **no es un título ni lo sustituye**. Es un camino práctico que recorta mucho, porque ya sabes programar y porque se centra en **construir y reparar** en baja tensión. Calcula, por encima, uno o dos años de estudio constante para hacerlo con soltura.

## El mapa de la serie y de este libro

La serie «Electrónica» tiene siete libros, en este orden:

1. **Circuitos** (este): las leyes, la medida y los componentes pasivos.
2. **Electrónica digital y microcontroladores**: lógica, C en microcontroladores, interrupciones, ADC, I2C, SPI y UART.
3. **Electrónica analógica**: el transistor como amplificador, operacionales, etapas de sensor.
4. **Electrónica de potencia**: reguladores, conmutados, motores, baterías, la red de 230 V.
5. **Diseño de placas**: hojas de datos, masas, ruido, KiCad, fabricación y soldadura.
6. **Señales y control**: Fourier, Laplace, muestreo, realimentación y PID.
7. **Fiabilidad y reparación**: diagnóstico sistemático, tolerancias, normativa.

La reparación no espera al libro 7: cada capítulo práctico trae una **avería** que diagnosticar.

Este libro tiene cinco partes:

- **I. Qué es la electricidad** (1–6): carga, corriente, tensión, resistencia, potencia, el multímetro y una linterna de LED (capítulo 6).
- **II. Analizar circuitos de continua** (7–12): Kirchhoff, divisores, análisis nodal, Thévenin; tu propio simulador (capítulo 11) y un medidor de luz y temperatura (capítulo 12).
- **III. Condensadores, bobinas y el tiempo** (13–18): derivadas y ecuaciones diferenciales desde cero, un simulador de transitorios (capítulo 17) y un temporizador (capítulo 18).
- **IV. Corriente alterna** (19–24): senoides, osciloscopio, complejos, impedancia, filtros, resonancia y transformadores.
- **V. Diodos y transistores** (25–28): gobernar cargas, y el Bode de un filtro simulado y medido.

Las matemáticas oxidadas se explican en el capítulo que las necesita, con la intuición primero y Python para comprobar la fórmula.

## Cómo se trabaja cada capítulo

Casi todos los capítulos siguen el mismo ciclo, y conviene que sepas por qué:

1. **El porqué**: qué problema resuelve el concepto y qué pasa físicamente.
2. **La fórmula**, distinguiendo **ley física** (la conservación de la carga no tiene excepciones) de **aproximación de ingeniería** (un diodo «cae 0,7 V» solo más o menos).
3. **El cálculo comprobado** en Python: cuando una línea lleva `# => valor`, esa es su salida exacta.
4. **La simulación** en ngspice.
5. **En la mesa**: qué montar, qué medir y **qué deberías ver**, con un margen.
6. **Avería**: un circuito que no funciona; la solución, plegada, explica el razonamiento del diagnóstico.

Un aviso sobre los valores esperados, que es importante. **Nada de este libro se ha medido en un banco de trabajo**: los valores de cada práctica salen de un cálculo en Python o de una simulación, ambos comprobados automáticamente. Por eso el texto dice «deberías medir unos 2,9 V» y no «medí 2,9 V». Tus medidas no coincidirán al decimal, y cada práctica explica de dónde sale la diferencia: la **tolerancia** de las resistencias (una de 1 kΩ al 5 % puede valer entre 950 Ω y 1.050 Ω), la **resistencia interna** de la pila, la **precisión** del multímetro. Decidir si una diferencia es razonable o es una avería es la mitad del oficio.

## El material

No hace falta un laboratorio. Esto es lo que vas a usar en el libro, por orden de llegada.

**Un multímetro digital** (o polímetro). Es tu instrumento principal. Busca:

- **Tensión continua y alterna**, **resistencia**, **continuidad** con pitido y **prueba de diodo**.
- **Corriente en escalas de mA** y, aparte, una de **10 A**, cada una **con su fusible**. Sin fusible, el primer error midiendo corriente lo quema (capítulo 5).
- **Categoría de medida** (CAT II, CAT III, CAT IV, definidas en la norma IEC 61010-2-030): para qué entorno está diseñado frente a picos de tensión. Aquí no medirás la red, pero un aparato CAT III suele indicar entradas protegidas y construcción cuidada.
- **Autorrango**: elige la escala solo; cómodo, no imprescindible.
- ***True RMS***: mide bien la alterna no senoidal; el capítulo 19 explica cuándo importa.

**Una placa de prototipos** (*protoboard*) de 830 puntos y **cables** macho-macho (capítulo 5).

**Alimentación**: pilas AA con un **portapilas** de 2 o 3 pilas, una pila de 9 V con su broche y, opcionalmente, una **fuente de laboratorio** de hasta 12 V con **limitación de corriente**: si un montaje está mal, limita la corriente en lugar de quemar algo.

**Componentes**: un surtido de **resistencias** de 1/4 W de la serie E12 (de 10 Ω a 1 MΩ; capítulo 3), algunas de 1/2 W, un par de **potenciómetros**, **condensadores** cerámicos (de 100 pF a 1 µF) y electrolíticos (de 1 µF a 1.000 µF), **LED** de 5 mm de varios colores, **diodos** 1N4148 y 1N4007, unos cuantos **transistores** NPN de pequeña señal (2N2222 o BC547) y algún MOSFET de nivel lógico (capítulo 26), **pulsadores**, una LDR y un termistor NTC (capítulo 12), un relé pequeño de 5 V (capítulo 15) y un motor de juguete de 3–6 V (capítulo 27).

**Más adelante**, un **osciloscopio** y un **generador de señales**, no antes de la parte IV; el capítulo 20 explica una alternativa barata para audio: la **tarjeta de sonido del PC**. No hace falta soldar: todo se monta en la placa de prototipos (la soldadura llega en el libro previsto *Diseño de placas*).

## Tu primera simulación con ngspice

**SPICE** es un simulador de circuitos nacido en la Universidad de California en Berkeley en los años setenta, del que descienden casi todos los comerciales. **ngspice** es su heredero libre (este libro usa la versión 47): le das una descripción textual del circuito, la **netlist**, y calcula tensiones y corrientes.

El circuito más sencillo posible es una pila de 9 V conectada a una resistencia de 1 kΩ:

![Esquema del primer circuito: una pila de 9 V, con su borne positivo (la raya larga, marcada con +) arriba, unida por un cable al extremo superior de la resistencia R1 de 1 kΩ; ese cable es el nodo 1. El extremo inferior de R1 vuelve al borne negativo de la pila por el cable de abajo, el nodo 0, que está conectado a masa.](figures/01-first-circuit.svg "Una pila de 9 V y una resistencia de 1 kΩ entre el nodo 1 y la masa (nodo 0)")

Su netlist:

```spice
Primera simulación: una pila y una resistencia
V1 1 0 9
R1 1 0 1k
.control
op
print v(1)  $ => 9 V
print -i(V1)  $ => 9 mA
.endc
.end
```

Cómo se lee, de momento sin más detalle (el capítulo 5 presenta la notación completa):

- La **primera línea** es siempre un título; ngspice no la interpreta como circuito.
- Cada componente es una línea: su **nombre** (la primera letra dice el tipo: `V` fuente de tensión, `R` resistencia), los **dos nodos** a los que se conecta y su **valor**. `V1 1 0 9` es una fuente de 9 V con el polo positivo en el nodo `1` y el negativo en el `0`.
- El nodo `0` es la **masa**, la referencia contra la que se miden todas las tensiones (capítulo 2).
- Los valores admiten prefijos: `1k` son 1.000 Ω. Ojo: en SPICE, `m` es mili y **`meg`** es mega.
- Entre `.control` y `.endc` van las órdenes: `op` calcula el **punto de operación** (tensiones y corrientes en continua) y `print` muestra resultados. SPICE da negativa la corriente de una fuente que entrega energía (convenio que explica el capítulo 5): de ahí el `-i(V1)`.
- `.end` cierra la netlist.

Lo que va detrás de `$ =>` es el valor esperado: el comprobador del libro simula cada bloque y verifica que coincide. Si tienes ngspice instalado, guarda el bloque como `pila.cir` y ejecuta `ngspice -b pila.cir`; verás algo como:

```text
v(1) = 9.000000e+00
-i(v1) = 9.000000e-03
```

9 mA, es decir, 9 V divididos entre 1.000 Ω. Es la ley de Ohm, que llega en el capítulo 3.

Para las cuentas, Python basta como calculadora. Este libro usa solo la biblioteca estándar (`math`, `cmath`, `fractions`, `statistics`), sin numpy, para que cualquier ejemplo funcione en cualquier instalación:

```python
tension = 9.0          # voltios
resistencia = 1_000    # ohmios
corriente = tension / resistencia
print(f"{corriente * 1000:.1f} mA")  # => 9.0 mA
```

Simular no sustituye a montar: el simulador cree todo lo que le dices, y una pila ideal no tiene resistencia interna ni se agota. La simulación sirve para **saber qué esperar** antes de medir y reconocer enseguida cuándo la medida dice otra cosa.

## Seguridad: qué hace daño de verdad

La electricidad no daña por la tensión en sí, sino por la **corriente que atraviesa el cuerpo**, durante cuánto tiempo y por qué camino. La tensión importa porque es lo que empuja esa corriente a través de la resistencia del cuerpo.

La Nota Técnica de Prevención **NTP 400** del Instituto Nacional de Seguridad y Salud en el Trabajo (INSST), basada en la norma IEC 479-1 (hoy IEC 60479-1), da estos órdenes de magnitud para corriente alterna de 50 Hz:

- **0,5 mA**: umbral de **percepción** (en continua, 2 mA).
- **10 mA**: umbral de **no soltar**; por encima, los músculos se contraen y puedes no ser capaz de soltar lo que agarras.
- Por debajo de 100 mA ya puede producirse **fibrilación ventricular** si el contacto dura más de 500 ms.

La resistencia del cuerpo no es fija: depende sobre todo de la **piel** (seca, mojada, con un corte) y de la tensión. La misma NTP explica que la impedancia de la piel cae rápidamente a partir de unos 50 V, y usa valores del orden de 1.500–2.500 Ω entre mano y pies para los cálculos de seguridad. Haz la cuenta con la red de 230 V:

```python
for r_cuerpo in (1500, 2500):
    print(round(230 / r_cuerpo * 1000), "mA")
# 153 mA y 92 mA: muy por encima del umbral de no soltar
print(round(230 / 1500 * 1000) > 100)  # => True
```

Por eso la NTP recoge como **tensiones de seguridad** 24 V para emplazamientos húmedos y 50 V para secos. Las prácticas de este libro usan **pilas, USB de 5 V o una fuente de laboratorio de hasta 12 V**, muy por debajo de esos valores: con la piel intacta, ni siquiera notarás 9 V entre los dedos.

!!! nota "Norma del libro: nada de red eléctrica"
    No abras ni midas aparatos conectados a la red de 230 V, ni la red misma, ni fuentes de alimentación abiertas (sus condensadores pueden seguir cargados después de desenchufarlas). Cuando el libro hable de la red (capítulos 19 y 24), es teoría. Trabajar con ella es materia del libro previsto *Electrónica de potencia*, con sus propias precauciones.

Que la baja tensión no electrocute no significa que no haga daño. Lo que sí puede hacerte daño en la mesa:

- **Cortocircuitar una batería**, sobre todo de **litio** (la de un móvil, una 18650, una batería de dron). En cortocircuito da corrientes enormes: el cable se pone al rojo y la batería puede incendiarse. Nada de litio suelto en la placa, y fuera anillos y relojes metálicos.
- **Condensadores electrolíticos** conectados al revés o por encima de su tensión nominal: se calientan y pueden reventar (capítulo 13). Usa gafas de protección cuando pruebes algo por primera vez.
- **Resistencias que disipan más de lo que aguantan**: se queman y queman los dedos (capítulo 4).
- **El multímetro en modo corriente conectado en paralelo** con una fuente: es casi un cortocircuito, y lo que salva al aparato (y a la pila) es el fusible (capítulo 5).
- **La tensión inductiva al cortar la corriente de una bobina**, un relé o un motor: puede ser de decenas o cientos de voltios durante un instante, aunque la pila sea de 9 V (capítulo 15).

Cada práctica recuerda la precaución que le toca.

## La lectura complementaria

Tres recursos clásicos encajan con esta serie; ninguno es obligatorio.

- **_Circuits and Electronics_ (6.002) del MIT**, en MIT OpenCourseWare (edición de primavera de 2007, del profesor Anant Agarwal: `ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007`). Gratuito, en inglés, con vídeos, problemas y exámenes. **No es para el primer día**: da por sabidas las ecuaciones diferenciales y algo de electromagnetismo. Al terminar la parte III (capítulo 18) estarás preparado para seguirlo como repaso y, sobre todo, para practicar con sus problemas.
- ***Practical Electronics for Inventors***, de Paul Scherz y Simon Monk. Consulta práctica: componentes, fórmulas y circuitos tipo. Úsalo como diccionario desde el principio.
- ***The Art of Electronics***, de Paul Horowitz y Winfield Hill. La referencia del diseño real. Es denso: sácale partido a partir de la parte V y, sobre todo, con el libro previsto *Electrónica analógica*.

## En la mesa: conocer el multímetro

1. Mira los **bornes** del multímetro. Casi todos tienen tres o cuatro: **COM** (común, la punta negra siempre aquí), **VΩ** (tensión, resistencia, continuidad y diodo: la roja aquí casi siempre), **mA** (o µA/mA) y **10 A**. Junto a los de corriente suele ir impreso el valor del fusible.
2. Con la punta roja en VΩ, pon el selector en **continuidad** (el símbolo de un altavoz o de ondas) y junta las puntas. Deberías oír un pitido y leer un valor cercano a 0 Ω: la resistencia de las propias puntas y sus cables, normalmente una fracción de ohmio.
3. Pasa a **resistencia** (Ω) con las puntas separadas. Leerás `OL` o un `1` a la izquierda de la pantalla: *over limit*, la resistencia del aire es mayor que la escala.
4. Mide una pila AA en **tensión continua** (el símbolo V con una línea recta y otra discontinua): roja en el polo positivo, negra en el negativo. Deberías leer algo cercano a 1,5 V (el capítulo 2 explica el valor exacto). Invierte las puntas: el mismo valor, negativo. El multímetro mide la tensión de la roja **respecto a** la negra.

## Avería: el multímetro que no pita

Juntas las puntas en modo continuidad y la pantalla sigue marcando `OL`, sin pitido. Pruebas a medir la pila y marca 0,00 V.

<details class="ej" markdown="1">
<summary>¿Qué está fallando y cómo lo averiguas?</summary>

Las dos medidas fallan igual: como si el circuito de las puntas estuviera **abierto**. Sigue el camino de la corriente, de lo más simple a lo más improbable:

1. **¿Están las puntas en los bornes correctos?** El error más común: la roja se quedó en el borne de **10 A** o de **mA** tras medir corriente. Desde ahí no se mide tensión ni continuidad. Muévela a VΩ.
2. **¿Están bien enchufadas?** Una clavija que no entra hasta el fondo hace mal contacto.
3. **¿Está roto un cable?** Se cortan por dentro cerca de la punta o la clavija, con el aislamiento intacto. Dóblalos con las puntas juntas: si el pitido aparece y desaparece, ahí está.

Si sigue igual, mira la pila interna del aparato (muchos avisan con un símbolo de batería). La lección vale para todo el libro: **antes de acusar a un componente, comprueba el instrumento y las conexiones**.
</details>

## Resumen

- La **electricidad** mueve energía; la **electrónica** usa la electricidad para manejar información y controlar energía, y su pieza característica es el transistor. Las leyes de base son las mismas.
- Un grado de ingeniería son **240 ECTS** (6.000–7.200 horas). Esta serie es un camino práctico para construir y reparar en baja tensión, no un título.
- Serie: Circuitos → Digital y microcontroladores → Analógica → Potencia → Diseño de placas → Señales y control → Fiabilidad y reparación. Este libro: continua, análisis, condensadores y bobinas, alterna, diodos y transistores como interruptor.
- Cada capítulo: teoría, Python y ngspice comprobados, **En la mesa** y **Avería**. Los valores esperados están **calculados o simulados, no medidos**.
- Material básico: multímetro con fusibles, escala de mA y de 10 A; placa de prototipos; pilas o fuente limitada de hasta 12 V; surtido de componentes. El osciloscopio (o la tarjeta de sonido) llega en el capítulo 20.
- Una **netlist** describe cada componente con nombre, nodos y valor; `0` es masa.
- Lo que daña es la **corriente por el cuerpo**: 0,5 mA se perciben, 10 mA impiden soltar, menos de 100 mA durante más de 500 ms pueden causar fibrilación (NTP 400). El libro no toca la red de 230 V.
- En baja tensión, los riesgos son otros: baterías de litio en cortocircuito, electrolíticos al revés, resistencias que se queman, el multímetro en modo corriente en paralelo y los picos inductivos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la NTP 400 da umbrales de corriente y no de tensión? ¿Por qué 9 V entre los dedos no se notan y 230 V sí pueden matar?</summary>

Porque lo que actúa sobre los nervios y el corazón es la **corriente**. La tensión es el «empuje», y la corriente que produce depende de la resistencia del camino, muy variable y dominada por la piel.

Con 9 V y la piel seca, la corriente queda muy por debajo del umbral de percepción (0,5 mA). Con 230 V la tensión es 25 veces mayor y, además, la impedancia de la piel cae bruscamente por encima de unos 50 V (NTP 400). Con 1.500–2.500 Ω salen entre 92 y 153 mA: muy por encima del umbral de no soltar y en la zona de fibrilación si el contacto dura más de medio segundo.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe la netlist de una pila de 4,5 V (tres AA) conectada a una resistencia de 470 Ω y calcula con Python la corriente que dará ngspice.</summary>

Mismo patrón que el ejemplo: una fuente entre el nodo 1 y masa, y la resistencia entre los mismos nodos.

```spice
Tres pilas AA y una resistencia de 470 ohmios
V1 1 0 4.5
R1 1 0 470
.control
op
print -i(V1)  $ => 9,57 mA
.endc
.end
```

```python
print(f"{4.5 / 470 * 1000:.2f} mA")  # => 9.57 mA
```

En la netlist el decimal va con **punto** (`4.5`). Si escribieras `470k` por error, la corriente sería mil veces menor: una estimación previa con Python caza ese fallo.
</details>

<details class="ej" markdown="1">
<summary>3. Un amigo quiere probar «si funciona» la batería de litio de un móvil viejo tocando sus dos terminales con un trozo de cable para ver si salta chispa. ¿Qué le dices?</summary>

Que no lo haga. Eso es un **cortocircuito**: la única resistencia del camino es la del cable y la interna de la batería, muy pequeñas, así que la corriente puede ser enorme. Toda esa energía se convierte en calor en el cable (que puede ponerse al rojo) y dentro de la batería, que puede hincharse o incendiarse. La chispa no dice nada útil.

Lo correcto es **medir su tensión en vacío** con el multímetro; y para saber si puede dar corriente, cargarla con una resistencia adecuada y ver cuánto baja la tensión (capítulo 10). Una batería de litio hinchada o golpeada no se prueba: se lleva a un punto limpio.
</details>
