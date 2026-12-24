# Carga, corriente y tensión

Un cargador USB promete «5 V, 2 A». Un pin de un microcontrolador aguanta «unos mA». Una pila dice «1,5 V» y, aun así, una pila gastada sigue marcando casi 1,5 V en el multímetro. Para entender cualquiera de esas frases necesitas tres magnitudes: la **carga**, la **corriente** y la **tensión**. Todo lo demás del libro se construye sobre ellas.

Al terminar sabrás qué se mueve por un cable (y a qué velocidad), por qué la corriente «va» del positivo al negativo aunque los electrones vayan al revés, qué es un voltio, por qué una tensión siempre se mide **entre dos puntos** y qué es la masa. Y medirás tus primeras pilas sabiendo interpretar lo que ves.

## La carga eléctrica

Los átomos tienen un núcleo con **protones** (carga positiva) rodeado de **electrones** (carga negativa), tantos de unos como de otros en un átomo neutro. La **carga eléctrica** es la propiedad que hace que las partículas se atraigan (signos contrarios) o se repelan (mismo signo).

La unidad de carga es el **culombio** (C). Desde la redefinición del Sistema Internacional de 2019, la carga de un electrón tiene un valor **exacto** por definición: −1,602176634 × 10⁻¹⁹ C. Su opuesto, *e*, es la carga elemental. Un culombio es, por tanto, una cantidad enorme de electrones:

```python
E = 1.602176634e-19          # carga elemental, culombios (exacta desde 2019)

print(f"{1 / E:.3e} electrones en un culombio")  # => 6.242e+18 electrones en un culombio
```

Seis trillones: por eso se trabaja con culombios, no con electrones.

## Conductores, aislantes y semiconductores

En un metal como el cobre, cada átomo deja suelto uno de sus electrones exteriores, que no pertenece a ningún átomo concreto: hay un «mar» de **electrones libres** moviéndose al azar entre los iones fijos. Si algo los empuja a todos en la misma dirección, aparece una corriente. Eso es un **conductor**.

En un **aislante** (plástico, vidrio, aire seco) los electrones están ligados a sus átomos y hace falta muchísima energía para soltarlos: prácticamente no conduce. Entre los dos están los **semiconductores**, como el silicio: conducen poco, pero esa conducción se puede controlar añadiendo impurezas y con tensiones, y de ahí salen los diodos y los transistores (capítulo 25). En la parte I solo necesitas conductores (cables, resistencias) y aislantes (lo que los separa).

## La corriente: carga por segundo

La **corriente** o **intensidad** es la cantidad de carga que atraviesa una sección del conductor por unidad de tiempo:

I = Q / t

Su unidad es el **amperio** (A): un culombio por segundo. Un LED indicador funciona con unos pocos miliamperios; las hojas de datos de los LED de 5 mm suelen dar sus características a 20 mA. Por ese LED pasan, cada segundo, miles de billones de electrones:

```python
corriente = 0.020                       # 20 mA
print(f"{corriente / E:.2e} electrones por segundo")  # => 1.25e+17 electrones por segundo
```

La relación también funciona al revés: carga = corriente × tiempo. Por eso la capacidad de una pila se da en **miliamperios-hora** (mAh), que es una **carga**, no una energía (capítulo 4). Una pila AA alcalina como la Energizer E91 da, según las curvas de su hoja de datos, del orden de 2.500–3.000 mAh si se descarga despacio (a 25 mA). Pasado a culombios:

```python
mah = 2500
print(mah / 1000 * 3600, "C")  # => 9000.0 C
```

Un amperio durante una hora son 3.600 C, así que 2,5 Ah son 9.000 C.

## ¿A qué velocidad van los electrones?

Pulsas el interruptor y la luz se enciende al instante. ¿Salen los electrones disparados hacia la bombilla? La cuenta dice que no.

Si por un cable pasan I amperios, cada segundo atraviesa la sección una carga I. Esa carga son los electrones libres contenidos en un trozo de cable de longitud *v* (la velocidad media de avance, llamada **velocidad de deriva**). Si hay *n* electrones libres por metro cúbico y la sección es *A*:

I = n · A · v · e, así que v = I / (n · A · e)

Para el cobre, *n* se calcula con su densidad (8,96 g/cm³), su masa molar (63,546 g/mol) y un electrón libre por átomo:

```python
NA = 6.02214076e23                       # constante de Avogadro (exacta)
n = 8960 / 0.063546 * NA                 # átomos (= electrones libres) por m³
print(f"{n:.2e} electrones libres por m³")  # => 8.49e+28 electrones libres por m³

seccion = 1e-6                           # 1 mm² en m²
v = 1.0 / (n * seccion * E)              # 1 A por un cable de 1 mm²
print(f"{v * 1000:.3f} mm/s")  # => 0.074 mm/s
print(f"{1 / v / 3600:.1f} horas para avanzar un metro")  # => 3.8 horas para avanzar un metro
```

Menos de una décima de milímetro por segundo: un caracol va mucho más rápido. Lo que viaja deprisa es la **señal**: el empujón. El cable está **lleno** de electrones, y al cerrar el circuito el campo eléctrico se establece en todo él a una fracción importante de la velocidad de la luz (que depende del aislante). Todos empiezan a moverse casi a la vez, como el agua de una manguera llena: abres el grifo y sale agua al momento, aunque no sea la que acaba de entrar.

## El sentido convencional de la corriente

Benjamin Franklin, en el siglo XVIII, eligió llamar «positiva» a una de las dos clases de electricidad sin saber qué se movía. El electrón resultó tener carga negativa: en un cable, los electrones van del borne **negativo** de la pila al **positivo**, por fuera de ella. Pero la teoría ya estaba escrita con el otro criterio, y se mantuvo. El **sentido convencional** de la corriente es el que seguiría una carga positiva: **del positivo al negativo** por el circuito exterior. Es el que usan los esquemas, las fórmulas, las flechas de los símbolos (la del diodo y la del transistor) y los simuladores.

Para calcular da igual: cargas negativas hacia la izquierda o positivas hacia la derecha producen los mismos efectos. Solo importa dentro de un semiconductor (capítulo 25). En todo el libro, «corriente» significa sentido convencional.

## La tensión: energía por unidad de carga

Para que los electrones avancen hace falta algo que los empuje: una pila, un cargador, una dinamo. Lo que esas fuentes proporcionan es **energía** a las cargas, y la **tensión** mide cuánta energía gana (o pierde) cada culombio al ir de un punto a otro:

V = W / Q

Su unidad es el **voltio** (V): un julio por culombio. Una pila de 9 V entrega 9 julios a cada culombio que la atraviesa, y ese culombio los va soltando por el circuito (calor en una resistencia, luz en un LED) hasta volver al otro borne. En la calle se le llama **voltaje**; en este libro, como en la norma técnica, **tensión**. También verás **diferencia de potencial**: el **potencial** de un punto es la energía por unidad de carga que tiene allí, y la tensión es la diferencia entre dos potenciales.

```python
carga = 2.0          # culombios
tension = 9.0        # voltios
print(carga * tension, "J")  # => 18.0 J
```

La idea clave es que **la tensión siempre es entre dos puntos**. «Este cable tiene 5 V» es una abreviatura: quiere decir «5 V respecto a algún otro punto que hemos acordado». El multímetro lo deja claro: mide la tensión de la punta roja respecto a la negra, y si las inviertes, el signo cambia.

## La masa: el punto de referencia

Como las tensiones son diferencias, en cada circuito se elige un punto como **referencia** de 0 V y se dan las demás tensiones respecto a él. Ese punto es la **masa** (en inglés, *ground* o GND). En un circuito con pilas, suele ser el borne negativo; en un Arduino, el pin `GND`; en SPICE, el nodo `0`.

No confundas masa con **toma de tierra**: esta es una conexión física con el terreno (el cable verde y amarillo de tu casa) que protege a las personas cuando un aparato falla (capítulo 24). La masa de un circuito con pilas no toca la tierra: es solo el nodo elegido como cero.

Elegir otra referencia no cambia el circuito, solo los números con los que lo describes. Tres pilas de 1,5 V en serie:

![Esquema de tres pilas de 1,5 V en serie, apiladas con el positivo arriba: la pila A va del nodo 0 (masa, abajo) al nodo 1, la pila B del nodo 1 al nodo 2 y la pila C del nodo 2 al nodo 3. Una resistencia R1 de 10 kΩ une el nodo 3 con la masa, como en la netlist.](figures/02-three-cells.svg "Tres pilas de 1,5 V en serie: cada nodo está 1,5 V por encima del anterior")

```spice
Tres pilas en serie, con masa abajo
VA 1 0 1.5
VB 2 1 1.5
VC 3 2 1.5
R1 3 0 10k
.control
op
print v(3)  $ => 4,5 V
print v(2)  $ => 3 V
print v(3)-v(1)  $ => 3 V
.endc
.end
```

`v(3)` es la tensión del nodo 3 respecto a masa; `v(3)-v(1)`, entre los nodos 3 y 1. R1 solo cierra el circuito (SPICE se queja de nodos sin camino). Ahora las mismas pilas con la masa entre la pila B y la C: basta con renombrar los nodos para que el antiguo nodo 2 sea el `0` (y el antiguo `0`, un nodo `m`).

```spice
Las mismas pilas, con la masa en medio
VA 1 m 1.5
VB 0 1 1.5
VC 3 0 1.5
R1 3 m 10k
.control
op
print v(3)  $ => 1,5 V
print v(m)  $ => -3 V
print v(3)-v(m)  $ => 4,5 V
.endc
.end
```

La tensión entre los extremos sigue siendo 4,5 V, pero respecto a la nueva masa un extremo está a +1,5 V y el otro a −3 V. Las **fuentes simétricas** de ±12 V de un laboratorio usan justo este truco: dos fuentes en serie con la masa en medio.

## La analogía hidráulica, y dónde falla

La analogía más usada compara un circuito con agua por tuberías:

- La **tensión** es la **diferencia de presión** entre dos puntos.
- La **corriente** es el **caudal**: litros por segundo.
- Una **resistencia** es un **estrechamiento** de la tubería.
- La pila es una **bomba** que mantiene la diferencia de presión.

Funciona para lo que has visto: la presión solo tiene sentido como diferencia, la tubería está llena desde el principio y el caudal que entra en un tramo es el que sale (capítulo 7): lo que se gasta es la energía, no el agua. Pero falla en puntos importantes:

- **Un cable cortado no gotea.** Si rompes una tubería, el agua sale; si cortas un cable, la corriente simplemente se detiene. La electricidad necesita un **circuito cerrado**.
- **La energía no viaja dentro del cable.** Viaja por los campos eléctrico y magnético que rodean a los conductores; los electrones casi no se mueven, como has calculado. La analogía sugiere lo contrario.
- **Condensadores y bobinas** tienen análogos hidráulicos (una membrana elástica, una rueda de paletas con inercia), pero cada vez más forzados; y en alterna la analogía se rompe del todo.

Úsala para intuir, no para demostrar.

## Continua y alterna

En **corriente continua** la tensión y la corriente mantienen su sentido: una pila, un cargador USB, la batería de un portátil. En **corriente alterna** cambian de sentido periódicamente: la red de 230 V a 50 Hz cambia de sentido cien veces por segundo. Las partes I a III de este libro son de continua y de cambios en el tiempo; la alterna llega en la parte IV.

## Prefijos y órdenes de magnitud

Las magnitudes eléctricas abarcan muchos órdenes de magnitud, así que se escriben con los prefijos del SI: **mili** (m, 10⁻³), **micro** (µ, 10⁻⁶), **nano** (n, 10⁻⁹), **kilo** (k, 10³), **mega** (M, 10⁶). Mayúsculas y minúsculas importan: 1 mA es un miliamperio y 1 MΩ, un megaohmio. Una función que hace la conversión te servirá todo el libro:

```python
PREFIJOS = [(1e9, "G"), (1e6, "M"), (1e3, "k"), (1, ""),
            (1e-3, "m"), (1e-6, "µ"), (1e-9, "n"), (1e-12, "p")]

def con_prefijo(valor, unidad):
    for factor, prefijo in PREFIJOS:
        if abs(valor) >= factor:
            return f"{valor / factor:.3g} {prefijo}{unidad}"
    return f"{valor:.3g} {unidad}"

print(con_prefijo(0.0042, "A"))  # => 4.2 mA
print(con_prefijo(4700, "Ω"))  # => 4.7 kΩ
print(con_prefijo(2.2e-7, "F"))  # => 220 nF
```

Y estos son órdenes de magnitud reales que irán saliendo:

| Situación | Valor | De dónde sale |
|---|---|---|
| Pila AA alcalina | 1,5 V nominales | Hoja de datos (Energizer E91) |
| Batería de ion de litio (móvil) | unos 3,6–3,7 V nominales | Típico de la química |
| USB | 5 V; 500 mA (USB 2.0), 900 mA (USB 3.x), hasta 3 A (USB-C) | Especificaciones USB |
| Pin de un ATmega328P (Arduino Uno) | 40 mA como máximo absoluto | Hoja de datos de Microchip |
| Pin de un RP2040 (Raspberry Pi Pico) | 2, 4, 8 o 12 mA, configurable | Hoja de datos de Raspberry Pi |
| LED indicador | de 1 a 20 mA | Hojas de datos de LED |
| Red doméstica en Europa | 230 V, 50 Hz | Capítulo 19 |
| Rayo | picos de decenas de kA; la norma IEC 62305-1 considera hasta 200 kA | Norma de protección contra el rayo |

Los 40 mA del ATmega328P son un **máximo absoluto**: el límite a partir del cual el fabricante no garantiza que el chip sobreviva, no un valor de trabajo. Un motor de juguete pide cientos de mA al arrancar: por eso hace falta un transistor (capítulo 26).

## En la mesa: medir pilas

Necesitas el multímetro, una pila AA nueva, una pila AA usada (de un mando o un juguete que ya no funcionaba bien) y, opcionalmente, una resistencia de 22 Ω y 1/4 W con dos cables.

**Tensión en vacío.** Pon el multímetro en tensión continua (escala de 2 V o 20 V si no tiene autorrango), roja al polo positivo, negra al negativo. Mide las dos pilas.

Qué esperar: en la nueva, algo **por encima** de 1,5 V (la cifra nominal es un valor redondo; una alcalina recién estrenada suele estar unas centésimas por encima). En la usada, quizás 1,2–1,4 V, o casi 1,5 V si venía de un aparato que pedía mucha corriente. Que una pila «gastada» marque casi lo mismo que una nueva es la observación importante.

**Tensión con carga.** Ahora conecta la resistencia de 22 Ω entre los polos de la pila (con los cables, sin sujetarla con los dedos) y mide otra vez la tensión mientras está conectada. Pasará una corriente de unos 70 mA y la resistencia disipará unos 0,1 W, dentro de su potencia (capítulo 4). Desconéctala al terminar.

Una pila real se comporta como una fuente ideal con una pequeña **resistencia interna** en serie. Según la hoja de datos de la E91, la de una pila nueva es de 150 a 300 mΩ. Con 22 Ω de carga, la tensión baja muy poco:

```spice
Pila AA nueva con una carga de 22 ohmios
Vpila 1 0 1.5
Rint 1 2 0.3
Rcarga 2 0 22
.control
op
print v(2)  $ => 1,48 V
print -i(Vpila)  $ => 67,3 mA
.endc
.end
```

```python
for r_interna in (0.15, 0.30):           # hoja de datos E91: 150-300 mΩ, nueva
    caida = 1.5 * r_interna / (22 + r_interna)
    print(f"cae {caida * 1000:.0f} mV")
print(round(1.5 * 0.30 / 22.3 * 1000))  # => 20
```

Deberías ver que la pila nueva baja solo entre 10 y 20 mV al conectar la resistencia. Tu multímetro, con una precisión típica de ±(0,5 % + unos pocos dígitos) en continua (el capítulo 5 explica qué significa), apenas lo distingue.

La pila usada, en cambio, bajará mucho más. Al agotarse, la química de la pila aumenta su resistencia interna. Supón, solo como ilustración, que ha subido a 5 Ω:

```python
print(round(1.5 * 22 / (22 + 5), 2), "V")  # => 1.22 V
```

Marca casi 1,5 V en vacío porque el multímetro apenas pide corriente, y se hunde en cuanto le pides 70 mA. El capítulo 10 enseña a **medir** la resistencia interna con dos cargas y a calcularla.

## Avería: el mando que no enciende

Un mando a distancia con dos pilas AA no funciona. Mides cada pila por separado y las dos marcan bien: 1,55 V y 1,52 V. Pero al medir, con las pilas en el portapilas, entre los dos extremos del portapilas (donde el mando toma la alimentación), el multímetro marca **0,03 V**.

<details class="ej" markdown="1">
<summary>¿Qué ocurre?</summary>

Dos pilas en serie bien puestas suman sus tensiones: deberías leer unos 3,07 V. Leer la **diferencia** (1,55 − 1,52 = 0,03 V) solo tiene una explicación: una de las pilas está **al revés**, y su tensión se resta en lugar de sumarse. Es la misma idea de las tensiones entre nodos de la sección de la masa:

```spice
Dos pilas en serie, una al revés
VA 1 0 1.55
VB 1 2 1.52
R1 2 0 10k
.control
op
print v(2)  $ => 30 mV ±1
.endc
.end
```

(`VB 1 2` tiene el positivo en el nodo 1, el que comparte con el positivo de VA: está invertida respecto a VA.)

El razonamiento es lo que importa: **cada pieza por separado está bien, pero el conjunto no**. Hay que medir donde el circuito toma lo que necesita y comparar con lo esperado; aquí, el número exacto (la resta de las dos tensiones) señala la causa. Gira la pila: en los portapilas, el muelle va siempre contra el polo **negativo**.
</details>

## Resumen

- La **carga** se mide en culombios; un electrón lleva −1,602176634 × 10⁻¹⁹ C (valor exacto desde 2019). Un culombio son unos 6,24 × 10¹⁸ electrones.
- En un **conductor** hay electrones libres; en un **aislante**, no; un **semiconductor** conduce de forma controlable.
- La **corriente** es carga por segundo (1 A = 1 C/s). Los **mAh** de una pila son carga, no energía.
- Los electrones avanzan despacísimo (décimas de mm/s en un cable de cobre normal); lo que viaja casi a la velocidad de la luz es la señal, porque el cable ya está lleno de electrones.
- El **sentido convencional** de la corriente va del positivo al negativo por fuera de la fuente, al revés que los electrones. Para calcular da igual; todo el libro usa el convencional.
- La **tensión** es energía por unidad de carga (1 V = 1 J/C) y **siempre es entre dos puntos**. La **masa** es el punto que eliges como 0 V; no es la toma de tierra.
- La analogía hidráulica (tensión = presión, corriente = caudal) sirve para intuir, pero falla: un cable cortado no gotea, la energía viaja por los campos y en alterna se rompe.
- Una pila real es una fuente ideal con una **resistencia interna** en serie: una pila gastada puede marcar casi su tensión nominal en vacío y hundirse con carga.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un amigo dice que, al encender la luz, «los electrones salen del interruptor y llegan a la bombilla en un instante». ¿Qué parte es cierta y qué parte no?</summary>

Es cierto que la luz se enciende casi al instante, pero no porque los electrones viajen deprisa. El cable ya está lleno de electrones libres; al cerrar el interruptor, el campo eléctrico se establece en todo el circuito casi a la velocidad de la luz y **todos** empiezan a desplazarse a la vez, también los que ya están dentro del filamento. Su velocidad de avance es de décimas de milímetro por segundo (lo has calculado: 0,074 mm/s para 1 A en 1 mm²). Además, en la red de casa la corriente es alterna: los electrones van y vienen 50 veces por segundo y en la práctica no llegan a ninguna parte.
</details>

<details class="ej" markdown="1">
<summary>2. Un circuito tiene la masa en el negativo de una pila de 9 V. Si mueves la masa al positivo, ¿qué tensión marca ahora el negativo? Compruébalo con ngspice.</summary>

La tensión entre bornes sigue siendo 9 V; solo cambia la referencia. Con la masa en el positivo, el negativo está 9 V **por debajo**: −9 V.

```spice
Pila de 9 V con la masa en el positivo
V1 0 n 9
R1 0 n 1k
.control
op
print v(n)  $ => -9 V
.endc
.end
```

`V1 0 n 9` pone el positivo en el nodo `0` (la masa) y el negativo en `n`. En la mesa ocurre lo mismo: si pones la punta negra en el positivo y la roja en el negativo, el multímetro marca −9 V. La tensión de un punto no existe sola: siempre es «respecto a».
</details>

<details class="ej" markdown="1">
<summary>3. Quieres alimentar desde un pin de un Arduino Uno (ATmega328P) un zumbador que, según su hoja de datos, consume 30 mA a 5 V. ¿Es buena idea? ¿Y desde un pin de una Raspberry Pi Pico (RP2040)?</summary>

Con el ATmega328P, 30 mA está por debajo del máximo absoluto de 40 mA, pero muy cerca: el máximo absoluto no es un valor de trabajo, y la hoja de datos limita además la corriente total del chip. Funcionaría sin margen; lo prudente es un transistor (capítulo 26).

Con el RP2040 está claramente fuera: sus salidas se configuran para 2, 4, 8 o 12 mA, y a 3,3 V, no a 5 V. La tensión del pin caería y el zumbador no funcionaría bien. Aquí el transistor no es opcional. Los números de una hoja de datos se comparan **antes** de conectar, no después de oler a quemado.
</details>
