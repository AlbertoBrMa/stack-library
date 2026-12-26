# Conectores, cables y falsos contactos

Si se contaran las averías de un taller por su causa, los conectores y los cables ganarían con diferencia. Son la parte del aparato que se mueve, que se dobla, que recibe los tirones y que está al aire, y son también donde se encuentran dos metales distintos con una presión que el tiempo afloja. Lo peor es su síntoma: el **falso contacto**, que funciona en la mesa, falla en casa y vuelve a funcionar en cuanto alguien toca el conector para mirarlo. Es la avería que más horas cuesta por minuto de reparación, y casi siempre porque se busca con el método equivocado.

El capítulo 3 explicó por qué se degradan los contactos: los ciclos de inserción y la corrosión por rozamiento. Este capítulo va de **encontrarlos y repararlos**: cuánto vale la resistencia de un contacto sano según sus hojas de datos, qué pasa cuando sube, cómo se rompe un cable por dentro sin que se vea por fuera, y las tres técnicas que encuentran lo que el óhmetro no ve: medir mientras se mueve, medir la caída de tensión con la corriente de verdad y medir a cuatro hilos. Todo con baja tensión; los cables de red y sus enchufes no se abren en la mesa (capítulo 25).

## Lo que vale un contacto sano

Un contacto es dos piezas de metal apretadas por un muelle. Aunque parezcan planas, solo se tocan en unos pocos puntos microscópicos, y la corriente tiene que estrecharse para pasar por ellos: esa **resistencia de constricción**, más la de las películas de óxido o suciedad que haya en medio, es la resistencia del contacto. Depende de la fuerza del muelle, del acabado (oro, estaño, plata) y de lo limpias que estén las superficies, y las hojas de datos la dan como un máximo, nuevo y después de los ensayos de envejecimiento. Tres ejemplos reales, de conectores que aparecen en los aparatos de este libro:

| Conector | Resistencia de contacto | Ciclos de inserción | Corriente |
|---|---|---|---|
| JST PH, paso de 2 mm (catálogo de JST) | 10 mΩ máx. nuevo, 20 mΩ máx. tras los ensayos | no los da el catálogo | 2 A con hilo AWG 24 |
| Receptáculo USB-C de GCT (USB4106) | 40 mΩ máx. nuevo, 50 mΩ máx. tras los ensayos | 20 000 | 5 A entre los cuatro VBUS |
| Tira de pines de 2,54 mm Harwin M20 | (la hoja del producto no la da) | 300 dorado, 50 estañado | 3 A por contacto |

Tres lecciones de la tabla. La primera, que un contacto sano está en **decenas de miliohmios**, muy por debajo de lo que un multímetro normal puede medir con sus puntas (ya volveremos a esto). La segunda, que los **ciclos de inserción** van de decenas a decenas de miles según para qué se diseñó el conector: un USB-C está pensado para enchufarse varias veces al día durante años; una tira de pines estañada, para conectarse al montar y poco más. Y la tercera, que el acabado multiplica la vida: el mismo conector M20 aguanta seis veces más inserciones dorado que estañado.

```python
def años(ciclos, conexiones_al_dia):
    return round(ciclos / conexiones_al_dia / 365, 2)

print(años(20_000, 3))  # => 18.26
print(round(50 / 30.4, 1))  # => 1.6
print(round(300 / 30.4, 1))  # => 9.9
```

Un USB-C enchufado tres veces al día cumple sus 20 000 ciclos en 18 años; una tira de pines estañada en la que se conecta y desconecta un módulo cada día, en menos de dos **meses** (las dos últimas cuentas dividen los ciclos entre los 30,4 días de un mes medio: meses). Por eso las placas de desarrollo con tiras de pines baratas dan tantos falsos contactos al cabo de unas semanas de prácticas: no están hechas para eso. Pasados los ciclos de la hoja, el conector no deja de funcionar de golpe; lo que deja de estar garantizado es su resistencia de contacto, que empieza a subir y a variar.

## Qué pasa cuando la resistencia sube

Un contacto que pasa de 20 mΩ a medio ohmio no da ningún síntoma en una señal lógica que lleva microamperios: la caída es despreciable. El mismo contacto, en un cable que lleva corriente, es otra cosa. La caída de tensión resta a lo que llega al aparato y la potencia se disipa en un punto diminuto que no está pensado para disiparla:

```python
def contacto(r, i):
    """Caída de tensión (V) y potencia (W) en un contacto de resistencia r con corriente i."""
    return round(r * i, 3), round(r * i * i, 3)

for r in (0.04, 0.2, 0.5):
    print(r, contacto(r, 3.0))
```

```text
0.04 (0.12, 0.36)
0.2 (0.6, 1.8)
0.5 (1.5, 4.5)
```

Con 3 A (un cargador USB-C a 5 V), un contacto al máximo de su hoja, 40 mΩ, cae 0,12 V y disipa 0,36 W, repartidos entre los cuatro pines de VBUS y sus cuatro de masa. Con medio ohmio, cae 1,5 V (el aparato ve 3,5 V y su cargador corta o baja la corriente, capítulo 17) y disipa 4,5 W en un volumen de milímetros cúbicos: el conector se calienta, el plástico se ablanda o se quema y el muelle, recocido por el calor, pierde fuerza, lo que sube aún más la resistencia. Es una realimentación positiva que termina en un conector derretido, y por eso los conectores ennegrecidos o deformados son una avería frecuente en cargadores, baterías de patinetes y conectores de alimentación de placas. Un conector que se ha calentado se cambia entero, las dos mitades: el muelle de la que parece sana también ha sufrido.

Entre el sano y el derretido está el **intermitente**, que es el caso difícil. Una capa de óxido o de suciedad en el contacto se comporta de forma no lineal: con poca tensión y poca corriente, como la de un óhmetro, puede medir ohmios o abierto; con más tensión, la película se rompe (se «perfora») y el contacto conduce bien. Al revés también pasa: un contacto que mide bien con el óhmetro puede fallar con la corriente real, si cada pico de corriente lo calienta y lo dilata. Y los micromovimientos hacen que el contacto cambie de un estado a otro: un golpe en la mesa, el calor de la tarde, el cable que se mueve. Por eso los falsos contactos se buscan **en las condiciones en que fallan**, no con el aparato quieto y desconectado.

![Escalera de diagnóstico de un fallo que parece un falso contacto. Arriba, el síntoma: el aparato falla a ratos o al moverlo. Primer peldaño: ¿cambia al doblar o presionar? Se prueba con el multímetro en modo de mínimos y máximos mientras se mueve cada zona. Si cambia, se localiza el punto dando golpecitos y doblando por tramos. Segundo peldaño: ¿cae tensión con la carga real? Se mide en milivoltios a cada lado de cada contacto, con la corriente de trabajo. Si cae, el contacto o el cable tienen resistencia: se compara con la hoja de datos. Tercer peldaño: ¿se calienta algún contacto? Con el dedo con cuidado o una cámara térmica, tras unos minutos de carga. Si se calienta, el contacto está mal y se cambian las dos mitades. Cuarto peldaño: ¿falla con frío, calor o golpes? Si sí, es una soldadura agrietada o un contacto que se abre con la dilatación: se prueba con aire frío o caliente y lupa. Si nada de eso aparece, el fallo no es un contacto: se vuelve al método general del capítulo 12.](figures/22-contact-ladder.svg "Los falsos contactos se buscan en las condiciones en que fallan: moviendo, con corriente y con temperatura")

## El cable que se rompe por dentro

Un cable flexible es un mazo de hilos finos de cobre (un conductor AWG 24 típico lleva siete u once hilos; los de auriculares, decenas de hilos finísimos, a veces trenzados con fibra textil). Cada vez que se dobla, los hilos exteriores de la curva se estiran y los interiores se comprimen; el cobre aguanta muchas flexiones suaves, pero con curvas cerradas repetidas acaba agrietándose por fatiga, igual que un clip que se dobla adelante y atrás. Los hilos se rompen de uno en uno, siempre en los mismos sitios: donde el cable deja de ser flexible y empieza algo rígido.

- **A la salida del conector** o del alivio de tensión (la funda de goma que lo protege): la curva se concentra justo donde termina la parte rígida. Si el alivio de tensión es demasiado corto o demasiado duro, traslada la curva un centímetro más allá, pero no la suaviza.
- **A la entrada del aparato**, por la misma razón.
- **Donde el cable se pliega para guardarlo**, siempre en el mismo sitio.
- **En los cables de auriculares**, en la horquilla donde se separan los dos lados, y en los cables que van por una bisagra (el de la pantalla de un portátil, el flexible de una tapa).

Mientras quedan hilos sanos, el cable conduce, y la resistencia apenas cambia porque la zona rota es corta. Lo peligroso es que los últimos hilos llevan toda la corriente:

```python
import math

def densidad(i, hilos_sanos, d_hilo=0.2e-3):
    """Densidad de corriente (A/mm²) en los hilos que quedan de un conductor."""
    area = hilos_sanos * math.pi * (d_hilo / 2) ** 2 * 1e6
    return round(i / area, 1)

print(densidad(2.0, 7), densidad(2.0, 1))  # => 9.1 63.7
```

Con 2 A en un conductor de siete hilos de 0,2 mm (un AWG 24), la densidad de corriente es de 9 A/mm²: el cable se calienta un poco, como es normal. Cuando solo queda un hilo, son 64 A/mm² en un punto de un milímetro: ese hilo se calienta mucho, se oxida y acaba fundiéndose como un fusible. Antes de abrirse del todo, la zona rota pasa por una fase de chispas y conexiones intermitentes, con el aislante caliente: un cable de carga que «solo carga si lo pongo de una manera» es un cable que hay que tirar, no un cable que hay que colocar con cuidado. Y en los cables de baterías y de herramientas, ese punto caliente es un riesgo de incendio.

La reparación de un cable roto junto al conector es cortar el tramo dañado y volver a montar el conector, o cambiar el cable. Un empalme en medio del cable con soldadura y funda termorretráctil es aceptable en un cable de señal si se hace bien (los hilos retorcidos en paralelo o en línea, soldados sin exceso de estaño, para que no quede un tramo rígido largo, y la funda cubriendo y apretando), pero un empalme así crea dos nuevos puntos donde el cable pasa de flexible a rígido: necesita su propio alivio. En un cable de alimentación con corriente alta, mejor un cable nuevo.

## La soldadura agrietada en el conector

El conector que se enchufa y desenchufa transmite cada tirón a sus patillas y, por ellas, a sus soldaduras en la placa. Un conector de montaje superficial sin patillas de anclaje (o con ellas sin soldar, que pasa) aguanta los tirones solo con el estaño de sus pads, y el estaño se agrieta por fatiga. El resultado es una grieta circular alrededor de la patilla, el **anillo**, que se ve con lupa como una línea fina y oscura entre la patilla y el filete de estaño. Es la avería clásica de los conectores micro-USB de los móviles y de los jacks de alimentación de los portátiles, y también de los conectores de paso fino que se sueltan con los ciclos térmicos (capítulo 4).

El síntoma es un falso contacto que cambia al presionar el conector hacia un lado. Se distingue de un conector gastado porque **cambia al presionar el cuerpo del conector contra la placa**, sin mover el cable: si al empujar el conector con un palillo de plástico el aparato se apaga o se enciende, el problema está en sus soldaduras, no en sus contactos. La lupa (o el microscopio del capítulo 13) lo confirma.

La reparación es repasar la soldadura: quitar el estaño viejo con malla, limpiar con alcohol isopropílico, añadir flux y soldar de nuevo con estaño suficiente, incluidas las patillas de anclaje, que son las que deben llevar la fuerza (capítulo 23). Si los pads se han levantado de la placa (el tirón arrancó el cobre), la reparación es más delicada: puentes de hilo a la pista y resina para fijar el conector, o una placa nueva. El alcohol isopropílico es inflamable: se usa con el soldador apartado y en un sitio ventilado, y se deja evaporar antes de volver a soldar o de alimentar.

## Medir mientras se mueve

La primera técnica es la más obvia y la más infrautilizada: provocar el fallo mientras se mide. El multímetro en continuidad pita cuando hay contacto, pero un corte de unos milisegundos pasa desapercibido al oído. Los multímetros con función de **mínimo y máximo** (MIN/MAX) registran el valor extremo que han visto mientras estaban en ese modo; con algunos, en el modo de captura de picos, se ven cortes de un milisegundo o menos. Con el multímetro midiendo resistencia o tensión en ese modo, se dobla el cable por tramos, se presiona el conector hacia cada lado y se dan golpecitos con el mango de un destornillador de plástico. Si el máximo salta, el fallo está en lo que se acaba de mover.

Con el osciloscopio es aún mejor: con una pequeña corriente por el cable (la fuente de laboratorio con una resistencia en serie) y la sonda en la tensión del cable, el disparo en modo de captura única con el nivel un poco por encima de lo normal recoge cualquier pico de resistencia, aunque dure microsegundos. En un cable de datos, el fallo intermitente puede ser tan corto que solo lo vea el osciloscopio, mientras el aparato reporta errores de comunicación.

Un truco para aislar zonas: ir sujetando el cable por tramos. Si al inmovilizar con la mano el último centímetro junto al conector los movimientos del resto ya no provocan el fallo, el fallo está en ese centímetro. Y el contrario: con el aparato fallando de forma intermitente, sujetar firmemente un tramo y ver si el fallo desaparece.

## La caída de tensión con la corriente real

La segunda técnica resuelve el problema de las películas que solo dan la cara con corriente o que se perforan con tensión: medir **con el aparato funcionando**, con su corriente de trabajo, la tensión a ambos lados de cada contacto. El multímetro en la escala de milivoltios de continua, con una punta a cada lado del contacto (en la patilla del conector macho y en la del hembra, o al principio y al final de un cable), mide directamente la caída `I·R` de ese tramo. Sabiendo la corriente, sale la resistencia; y aunque no se sepa con exactitud, la comparación entre contactos iguales del mismo conector es elocuente:

```python
corriente = 2.0                          # A, medidos con un amperímetro en línea
caidas_mv = {"VBUS": 48, "GND": 52, "VBUS del cable viejo": 310}
for nombre, mv in caidas_mv.items():
    print(nombre, round(mv / 1000 / corriente * 1000), "mΩ")
```

```text
VBUS 24 mΩ
GND 26 mΩ
VBUS del cable viejo 155 mΩ
```

Las caídas son de ejemplo, para mostrar la cuenta, no medidas: el contacto de VBUS de un cable sano cae unos 50 mV con 2 A (unos 25 mΩ, dentro de los 40 mΩ de la hoja de un receptáculo nuevo); uno que cae 310 mV tiene seis veces más resistencia y está para cambiar. La regla práctica: con la corriente de trabajo, **un contacto sano cae milivoltios o decenas de milivoltios, nunca centenares**. Esta es la medida que piden los capítulos 3 (los contactos de un relé), 18 (los muelles de un portapilas) y 19 (las escobillas de un motor): la misma idea, con cada corriente.

Dos detalles prácticos. Las puntas del multímetro tienen que tocar el metal de cada lado del contacto, no los cables que llegan a él: si no, se suma la caída de esos cables. Y conviene medir durante un rato, porque un contacto malo se calienta, su resistencia cambia y a veces solo falla después de unos minutos.

## La medida a cuatro hilos

La tercera técnica es la que mide resistencias pequeñas sin la corriente del aparato: la **medida a cuatro hilos** o de Kelvin. El problema que resuelve es que un óhmetro normal hace pasar su corriente por las puntas y mide la tensión por esas mismas puntas, así que mide también la resistencia de las puntas, de sus cables y de sus contactos con el objeto: unas décimas de ohmio que pueden cambiar en cada medida según cómo se apoyen. Con un contacto de 20 mΩ, la lectura es casi todo puntas:

```python
def lectura_dos_hilos(r, r_puntas=0.25):
    return round(r + r_puntas, 3)

def lectura_cuatro_hilos(v_mv, i):
    return round(v_mv / 1000 / i, 4)

print(lectura_dos_hilos(0.020))  # => 0.27
print(lectura_dos_hilos(0.150))  # => 0.4
print(lectura_cuatro_hilos(20.0, 1.0), lectura_cuatro_hilos(150.0, 1.0))  # => 0.02 0.15
```

Con dos hilos y 0,25 Ω de puntas (un valor típico, que hay que medir en cada multímetro uniendo las puntas), un contacto sano de 20 mΩ lee 0,27 Ω y uno degradado de 150 mΩ lee 0,40 Ω. Con la resolución de 0,1 Ω de un multímetro de 3½ dígitos en su escala más baja y la variación de las puntas, distinguirlos es una lotería. Algunos multímetros permiten restar la resistencia de las puntas (la función REL o de cero), lo que ayuda, pero la variación del apoyo sigue ahí.

A cuatro hilos, una fuente hace pasar una corriente conocida por dos cables (los de corriente), y un voltímetro mide la tensión con otros dos (los de tensión), apoyados **dentro** del tramo que se quiere medir. Como por los cables del voltímetro casi no pasa corriente, su resistencia no cae tensión, y lo que se mide es solo la caída en el tramo entre sus puntas. En la mesa no hace falta un miliohmímetro: basta la fuente de laboratorio limitada a 1 A, que hace de fuente de corriente sobre una resistencia pequeña, y el multímetro en milivoltios. Con 1 A, cada miliohmio es un milivoltio: 20 mΩ dan 20 mV, que el multímetro lee con soltura. Es lo mismo que hacen los miliohmímetros y los medidores de resistencia de contacto, con corrientes mucho más pequeñas o pulsadas para no calentar el contacto.

![Gráfica de la lectura frente a la resistencia real de un contacto, las dos en escala logarítmica de 1 miliohmio a 1 ohmio. La lectura a cuatro hilos (azul) es una recta de pendiente uno: lee lo que hay. La lectura a dos hilos con 0,25 ohmios de puntas (amarillo) es una línea casi horizontal en 0,25 ohmios para todas las resistencias por debajo de unos 50 miliohmios y solo empieza a subir hacia la recta azul por encima de 0,1 ohmios. Una banda gris marca los contactos sanos según las hojas de datos, de 10 a 50 miliohmios: en ella, la lectura a dos hilos no distingue nada.](figures/22-two-vs-four-wire.svg "A dos hilos, todos los contactos sanos miden lo mismo: la resistencia de las puntas")

Dos cuidados: la fuente se ajusta **antes** de conectarla, con su límite de corriente, y su tensión se deja baja (un par de voltios), para no forzar nada si el circuito se abre; y por el tramo medido pasa 1 A de verdad, así que no se mide así un contacto de señal delicado ni nada que no aguante esa corriente. Con una batería de por medio (los terminales de un portapilas), la medida se hace sin la batería: nunca se cortocircuita una celda para medir sus contactos (capítulo 18).

## Limpiar o cambiar

Encontrado el contacto malo, la pregunta es si se recupera. La regla es sencilla: **un contacto sucio se limpia; uno gastado, recalentado o sin fuerza en el muelle, se cambia**.

- **Limpiar** sirve cuando el problema es una película de óxido, polvo o suciedad sobre un contacto que conserva su acabado y su presión: un conector que estuvo años sin moverse, o en un ambiente húmedo. Se usa limpiador de contactos en aerosol (inflamable: con el aparato sin alimentación y sin el soldador cerca) y se conecta y desconecta varias veces para que el roce arrastre la película; después se deja evaporar. Una goma de borrar blanda sirve para contactos planos accesibles, como los de un portapilas. Lo que no se hace es lijar o rascar con un destornillador un contacto dorado o estañado: se elimina el acabado, se deja el metal base al aire y se oxidará pronto.
- **Cambiar** es lo que toca cuando el contacto se ha calentado (plástico deformado, metal oscurecido o azulado), cuando el muelle ha perdido presión (la clavija entra suelta), cuando el acabado se ha gastado (se ve el metal base, de otro color) o cuando, después de limpiarlo, la caída vuelve a subir en pocos días. Se cambian las dos mitades si se puede, y nunca se mezclan acabados: un macho dorado con una hembra estañada se corroe antes que dos estañados (por eso las hojas de datos recomiendan emparejar acabados).

«Sacar y meter» el conector, que es lo que hace todo el mundo, funciona un rato porque el roce rompe la película de óxido. Pero no quita la causa: la película se vuelve a formar, y más deprisa si el contacto está gastado. Si un falso contacto se ha «arreglado» así, volverá; conviene medir la caída y decidir con el número.

Un caso aparte son los conectores con barniz o con restos de flux: un conector que se barnizó por dentro al proteger la placa (capítulo 23) o al que le ha llegado flux de una reparación cercana tiene una película aislante dentro. Se limpia con el disolvente adecuado o se cambia; y en una placa barnizada, los conectores se enmascaran antes de barnizar.

## En la mesa

Vas a medir resistencias de contacto a cuatro hilos con la fuente de laboratorio y el multímetro, y a comparar con la lectura del óhmetro.

1. **Las puntas.** Une las puntas del multímetro en la escala de ohmios más baja y anota lo que lee: es la resistencia de tus puntas (de dos a tres décimas en muchos multímetros).
2. **Un conector JST PH o una tira de pines.** Enchufa las dos mitades. Ajusta la fuente a 2 V con el límite en 1,00 A, conéctala con dos cables a un pin de cada mitad (por los extremos de los cables crimpados o de las patillas) y comprueba en su pantalla que da 1 A. Con el multímetro en milivoltios, apoya las puntas en el metal de cada mitad, lo más cerca posible del contacto: lo que lees en milivoltios son los miliohmios del contacto más un poco de metal.
3. **Lo mismo con el óhmetro** en ese contacto: compara.
4. **Un cable USB.** Con un medidor USB en línea y una carga de 1 o 2 A (una carga electrónica o la del capítulo 17), mide la tensión a la salida del adaptador y en el extremo del cable; la diferencia entre las dos, dividida por la corriente, es la resistencia del cable con sus contactos, ida y vuelta. Repite doblando el cable junto a cada conector con el medidor en el modo de mínimo, si lo tiene.

Lo esperado sale de las hojas de datos y del capítulo 17:

```python
i = 1.0
print(round(0.010 * i * 1000), round(0.020 * i * 1000))  # => 10 20
r_cable = 2 * 1.0 * 0.213 + 4 * 0.030    # AWG 28, 1 m ida y vuelta, cuatro contactos (capítulo 17)
print(round(r_cable, 3), round(2.0 * r_cable, 2))  # => 0.546 1.09
```

| Medida | Esperado |
|---|---|
| Contacto JST PH con 1 A, a cuatro hilos | 10 mV como máximo nuevo (20 mV tras envejecer, según la hoja) |
| El mismo contacto con el óhmetro | la resistencia de las puntas: la lectura no cambia con el contacto |
| Cable USB de 1 m con hilos AWG 28, con 2 A | unos 1,1 V de caída entre adaptador y aparato |
| Cable sano al doblarlo | la tensión no se mueve más que unas decenas de milivoltios |

Los 30 mΩ por contacto del cable USB son la cifra ilustrativa del capítulo 17, no la de una hoja concreta: la caída de tu cable dependerá sobre todo del calibre de sus conductores, que casi nunca se indica. En la tira de pines, la hoja del M20 no da la resistencia de contacto; mide varias iguales y compáralas entre sí, que es lo que interesa.

## Avería

Un patinete eléctrico de juguete (batería de 2S, 7,4 V nominales, con su cargador; nunca se abre la batería) va bien con la batería cargada pero se para en las cuestas, y el conector entre la batería y el controlador está algo tibio después de un paseo. Con la rueda frenada a mano y el motor tirando unos 4 A, mides con el multímetro en continua: 7,62 V en los bornes del lado de la batería del conector, 6,70 V en los del lado del controlador, y 7,90 V en esos mismos bornes con el patinete parado justo antes. El controlador corta por baja tensión por debajo de 6,8 V.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La caída en el conector, con 4 A, es de 7,62 − 6,70 = 0,92 V. Para dos contactos (positivo y negativo), eso son 0,23 Ω cada uno de media:

```python
caida = 7.62 - 6.70
r_total = caida / 4.0
print(round(caida, 2), round(r_total, 2), round(r_total / 2, 3))  # => 0.92 0.23 0.115
print(round(caida * 4.0, 2))  # => 3.68
```

Un conector de potencia sano tendría unos pocos miliohmios por contacto y caería unas decenas de milivoltios; este cae casi un voltio y disipa 3,7 W, que es lo que lo pone tibio (y lo que, si sigue, lo acabará derritiendo). La batería no es la culpable: de 7,90 V en reposo baja a 7,62 V con 4 A, unos 70 mΩ de resistencia interna para el pack (capítulo 18), razonable para un pack pequeño, y con carga sigue bien por encima de 6,8 V. El controlador ve 6,70 V y corta por baja tensión: en la cuesta, la corriente sube, la caída en el conector también, y el patinete se para aunque la batería esté bien.

La confirmación: medir la caída de cada contacto por separado (positivo y negativo) para ver si es uno solo, y mirar el conector abierto con buena luz: contactos oscurecidos o con marcas de calor, plástico deformado. La reparación es cambiar el conector, **las dos mitades**, por uno del mismo tipo o de más corriente, crimpado con la herramienta adecuada o soldado según su diseño, con la batería desconectada y sin cortocircuitar nunca sus cables (se trabaja un cable cada vez y se aísla el otro). Después, la caída con 4 A tiene que bajar a decenas de milivoltios. Si los cables junto al conector están endurecidos o descoloridos por el calor, se cortan hasta el tramo sano.
</details>

## Resumen

- Un contacto sano está en decenas de miliohmios: 10 mΩ máximo un JST PH nuevo, 40 mΩ un receptáculo USB-C de GCT. Los ciclos de inserción van de decenas a decenas de miles: una tira de pines estañada M20, 50; dorada, 300; el USB-C de GCT, 20 000.
- La resistencia de un contacto con corriente cae tensión y disipa `I²R` en un punto minúsculo: medio ohmio con 3 A son 1,5 V y 4,5 W. Un conector que se ha calentado se cambia entero.
- Los cables se rompen por fatiga donde lo flexible se encuentra con lo rígido: a la salida del conector o del alivio de tensión. Los últimos hilos sanos llevan toda la corriente y se calientan como un fusible: un cable que «carga si lo pones de una manera» se tira.
- Una soldadura agrietada en un conector se distingue de un contacto gastado porque el fallo cambia al empujar el cuerpo del conector, sin mover el cable. Se repasa con flux y estaño, anclajes incluidos.
- Los falsos contactos se buscan en las condiciones en que fallan: moviendo (multímetro en MIN/MAX u osciloscopio en captura única), con la corriente real (caída en milivoltios: un contacto sano cae milivoltios o decenas, nunca centenares) y con temperatura.
- La medida a cuatro hilos separa los cables de corriente de los de tensión y elimina las puntas: con la fuente de laboratorio a 1 A, cada miliohmio es un milivoltio. A dos hilos, todos los contactos sanos miden lo que miden las puntas.
- Un contacto sucio se limpia (limpiador de contactos, sin rascar el acabado); uno gastado, recalentado o sin presión se cambia, las dos mitades y sin mezclar acabados. «Sacar y meter» solo aplaza la avería.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un falso contacto puede medir bien con el óhmetro y fallar con el aparato funcionando? ¿Y al revés, medir mal con el óhmetro y funcionar bien?</summary>

Porque la resistencia de un contacto degradado no es una resistencia normal: depende de la tensión, de la corriente, de la temperatura y de los micromovimientos.

**Mide bien y falla funcionando**: el óhmetro mide con muy poca corriente y el contacto quieto. Con el aparato funcionando, la corriente real calienta el contacto, que se dilata y puede abrirse, o la vibración del aparato (un motor, un ventilador) produce los micromovimientos que lo abren a ratos. También pasa con una soldadura agrietada que, con la placa fría y quieta, mantiene sus dos mitades juntas, y con el calor se separa.

**Mide mal y funciona**: una película fina de óxido o de suciedad es casi aislante con los pocos milivoltios y microamperios que usan algunos óhmetros, pero con la tensión del circuito (unos voltios) se perfora y conduce. En una señal lógica de 5 V puede funcionar perfectamente un contacto que el óhmetro ve como ohmios o abierto. No significa que esté bien: la película sigue ahí y el contacto fallará con una señal más débil o con el tiempo.

La conclusión práctica es la del capítulo: medir en las condiciones de trabajo, con la caída de tensión y la corriente real, y moviendo.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres comprobar si los contactos de un portapilas de 3 AA están bien. ¿Cómo lo medirías a cuatro hilos con la fuente de laboratorio y el multímetro? ¿Qué esperas si cada contacto debería tener unos 20 mΩ y los muelles de una pila son 30 mΩ más?</summary>

Sin las pilas, se ponen en su lugar tres barras metálicas o tres pilas «falsas» hechas con un tubo de cobre o un tornillo largo del tamaño de una AA (o, más fácil, se mide contacto a contacto). La fuente, ajustada a 1 V con el límite en 1,00 A, se conecta a los dos cables del portapilas. Con el multímetro en milivoltios, las puntas se apoyan a cada lado de cada contacto: en el muelle y en la barra, o en la lámina y en la barra. Cada lectura en milivoltios son miliohmios.

```python
contactos = 6                           # dos por posición, tres posiciones
muelles = 3
r_esperada = contactos * 0.020 + muelles * 0.030
print(round(r_esperada, 2), round(r_esperada * 1.0, 2))  # => 0.21 0.21
```

En total, unos 0,21 Ω: 210 mV con 1 A entre los dos cables del portapilas, más lo que caiga en los propios cables. Con tres pilas de 1,5 V que dan 0,5 A a un juguete, eso son unos 0,1 V de pérdida, aceptable. Un contacto oxidado que mida 300 o 500 mV por sí solo con 1 A se limpia (goma de borrar o limpiador de contactos) y, si no baja, se cambia el portapilas. Los valores por contacto son ilustrativos; el capítulo 18 hace la cuenta de lo que unos muelles oxidados le hacen a una carga.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el diseño de una placa que alguien ha hecho con ayuda de una IA: una placa de sensores con una tira de pines estañada de 2,54 mm para conectar un módulo que se cambiará a diario durante unas pruebas de tres meses, y que lleva por dos de esos pines la alimentación de 2 A de unos LED. ¿Qué dos problemas ves y qué propondrías?</summary>

**Los ciclos.** Una tira estañada como la M20 está especificada para 50 ciclos de inserción; conectar y desconectar a diario durante tres meses son unos 90, casi el doble. A mitad de las pruebas, la resistencia de contacto empezará a subir y a variar, y aparecerán falsos contactos que se confundirán con fallos del módulo. Propuesta: una tira con contactos dorados (300 ciclos en la misma serie) o, mejor, un conector pensado para conectarse a menudo; o dejar el módulo fijo y cambiar otra cosa.

**La corriente.** 2 A por dos pines (ida y vuelta) entra en los 3 A por contacto de la hoja del M20, pero con el contacto gastado por los ciclos la resistencia subirá. Con 0,2 Ω por contacto, por ejemplo:

```python
r, i = 0.2, 2.0
print(round(2 * r * i, 2), round(r * i * i, 2))  # => 0.8 0.8
```

Serían 0,8 V de caída en la alimentación de los LED (que puede bastar para que una tira de 5 V se apague o cambie de color) y 0,8 W en cada pin, que calientan el plástico de la tira. Propuesta: repartir la alimentación entre varios pines en paralelo (cuatro para cada polo), llevarla por un conector aparte, de potencia y con sus ciclos adecuados, y comprobar la caída con la corriente real (la técnica de este capítulo) al principio y a mitad de las pruebas.
</details>
