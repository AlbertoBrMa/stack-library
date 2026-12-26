# Inmunidad y ESD

El capítulo 17 miró hacia fuera: lo que la placa lanza al entorno. Este mira hacia dentro: lo que el entorno le hace a la placa. Una persona que ha caminado sobre una alfombra toca el conector USB y salta una chispa que no siente; el aparato se cuelga, o se resetea, o deja de funcionar para siempre una semana después. Es una **descarga electrostática** (**ESD**, *electrostatic discharge*), y es la amenaza externa más común para una placa pequeña. La capacidad de un aparato para seguir funcionando ante esas agresiones se llama **inmunidad**, y como las emisiones, se ensaya con normas y se gana o se pierde en el layout.

Verás qué es una descarga y cómo la reproduce la norma **IEC 61000-4-2**, construirás en ngspice un generador que cumple su forma de onda, entenderás cómo funciona un **diodo TVS** y por qué uno bien elegido puede no proteger nada si su masa está a un centímetro de más, y aplicarás todo a la placa del ATmega328P: el conector USB-C, las entradas y la patilla RESET. Al terminar sabrás por dónde tiene que ir la corriente de una descarga y por dónde no.

## Las agresiones que se ensayan

La familia IEC 61000-4 reúne los ensayos de inmunidad. Los más habituales para un aparato pequeño:

- **IEC 61000-4-2, descargas electrostáticas**: la chispa de una persona cargada. Nanosegundos, kilovoltios, decenas de amperios. Es el de este capítulo.
- **IEC 61000-4-3, campos de radiofrecuencia radiados**: una antena ilumina el aparato con una portadora modulada, como haría un teléfono o una emisora cercana.
- **IEC 61000-4-4, transitorios rápidos en ráfagas** (*EFT/burst*): ráfagas de impulsos de nanosegundos en los cables de alimentación y de señal, como las que produce un relé o un contactor al abrir una carga inductiva.
- **IEC 61000-4-5, ondas de choque** (*surge*): impulsos de microsegundos y mucha energía, como los que induce un rayo cercano en una línea larga.
- **IEC 61000-4-6, perturbaciones conducidas**: radiofrecuencia inyectada en los cables, que hacen de antena receptora (el modo común del capítulo 17, al revés).

Todas comparten el mecanismo de fondo: la agresión entra por un cable o por una superficie que se puede tocar, y lo que decide si la placa sobrevive es el camino que recorre su corriente antes de salir. La ESD es la más rápida y la que más enseña sobre ese camino.

## Qué es una descarga

Al andar, al levantarse de una silla o al quitarse un jersey, el cuerpo intercambia cargas con lo que roza y queda cargado respecto a su entorno. El cuerpo humano se comporta como un condensador de unas pocas decenas o centenas de picofaradios respecto al suelo; cargado a varios kilovoltios, guarda poca energía, pero cuando la mano se acerca a un metal unido a otro potencial, el aire se rompe y esa carga pasa en nanosegundos:

```python
c_cuerpo, v = 150e-12, 8000
energia = 0.5 * c_cuerpo * v**2
carga = c_cuerpo * v
print(round(energia * 1e3, 1), "mJ")  # => 4.8 mJ
print(round(carga * 1e6, 1), "µC")  # => 1.2 µC
print(round(v / 330, 1), "A")  # => 24.2 A
```

Cinco milijulios no calientan nada. Lo que hace daño es la **potencia** y la **velocidad**: más de veinte amperios en un nanosegundo. Esa corriente atraviesa uniones de silicio diseñadas para microamperios y óxidos de puerta de pocos nanómetros que se perforan con unas decenas de voltios. Y aunque no rompa nada, 24 amperios en un nanosegundo inducen tensión en cualquier inductancia por la que pasen (`L·di/dt`) y acoplan campo a todas las pistas vecinas: resetean, cuelgan o corrompen datos.

## El ensayo de la IEC 61000-4-2

La norma (edición 2.0, de 2008) no intenta reproducir a una persona concreta, sino una descarga repetible. Su generador es, en esencia, un condensador que se carga a la tensión de ensayo y se descarga a través de una resistencia por una punta: según la propia norma, la capacidad de almacenamiento (con la distribuida) tiene un valor típico de **150 pF** y la resistencia de descarga, de **330 Ω**, que «representa la resistencia de una persona que sostiene un objeto metálico, como una llave o una herramienta». Pero la norma no especifica los componentes: especifica la **corriente** que el generador debe dar sobre un blanco de calibración de pocos ohmios. Su tabla 3, para la descarga por contacto:

| Nivel | Tensión (kV) | Primer pico (A, ±15 %) | Subida (ns, ±25 %) | A 30 ns (A, ±30 %) | A 60 ns (A, ±30 %) |
|---|---|---|---|---|---|
| 1 | 2 | 7,5 | 0,8 | 4 | 2 |
| 2 | 4 | 15 | 0,8 | 8 | 4 |
| 3 | 6 | 22,5 | 0,8 | 12 | 6 |
| 4 | 8 | 30 | 0,8 | 16 | 8 |

El tiempo de subida va del 10 al 90 % del primer pico, y los instantes de 30 y 60 ns se cuentan desde que la corriente llega al 10 % de ese pico. Hay dos formas de aplicar la descarga: **por contacto**, con la punta apoyada en el metal y el disparo dentro del generador (niveles de 2, 4, 6 y 8 kV), que es la preferida porque se repite bien; y **por aire**, acercando una punta redondeada hasta que salta la chispa, para superficies aislantes (niveles de 2, 4, 8 y 15 kV). Además de las descargas directas sobre lo que se puede tocar, se hacen descargas **indirectas** sobre unos planos metálicos junto al aparato, unidos a tierra por resistencias de 470 kΩ, que simulan una descarga sobre un objeto cercano.

En cada punto elegido se aplican al menos diez descargas en la polaridad más sensible, con un segundo de separación como valor inicial. Y el resultado no es «pasa» o «no pasa», sino una de cuatro clases que la norma recomienda: **a**, funcionamiento normal dentro de los límites; **b**, pérdida temporal de función de la que el aparato se recupera solo; **c**, pérdida temporal que necesita la intervención de alguien (pulsar reset, desenchufar); **d**, pérdida no recuperable por daño o pérdida de datos. La norma de producto, o el acuerdo con el cliente, dice qué clase se exige; para la ESD, lo habitual en aparatos de consumo es la **b**.

!!! nota "No lo hagas en tu mesa con el ordenador conectado"
    Un generador de ESD de verdad descarga kilovoltios en nanosegundos. Sobre una placa unida por USB a tu ordenador, la descarga busca tierra por el cable y por el ordenador: puedes romper el puerto USB del PC. Este capítulo explica el ensayo y lo simula; no te pide reproducirlo con una pistola de ESD a pulso, ni con el encendedor piezoeléctrico de una cocina, sobre un equipo conectado.

## Un generador de ESD en ngspice

Para simular protecciones hace falta una fuente que dé la corriente de la tabla. El circuito simplificado de la norma (150 pF y 330 Ω) da bien la parte lenta: con 8 kV, `8000/330` = 24 A al principio, que caen con `τ = 330·150p` ≈ 50 ns. Pero no da el primer pico de 30 A en 0,8 ns, que en un generador real sale de la capacidad de la propia punta y del cuerpo del generador, descargándose casi sin resistencia. Una rama rápida en paralelo lo reproduce. Los valores de la rama rápida (5 pF, 150 Ω y 200 nH) y la inductancia de la lenta (2 µH) **no son de la norma**: los he ajustado yo para que la corriente sobre el blanco de 2 Ω caiga dentro de las tolerancias del nivel 4. La comprobación:

```spice
Generador de ESD de 8 kV descargando en el blanco de 2 ohmios
C1 a 0 150p IC=8k
R1 a b 330
L1 b t 2u
C2 c 0 5p IC=8k
R2 c d 150
L2 d t 200n
Rblanco t 0 2
.control
tran 10p 120n 0 10p uic
let i = v(t)/2
meas tran ip max i
let i10 = 0.1*ip
let i90 = 0.9*ip
meas tran t10 when i=i10 rise=1
meas tran t90 when i=i90 rise=1
let subida = t90 - t10
let t30 = t10 + 30n
let t60 = t10 + 60n
meas tran i30 find i at=$&t30
meas tran i60 find i at=$&t60
print ip  $ => 29,4 A
print subida  $ => 0,862 ns
print i30  $ => 16,2 A
print i60  $ => 8,24 A
.endc
.end
```

Primer pico de 29,4 A (la norma pide 30 ± 4,5), subida de 0,86 ns (0,8 ± 0,2), 16,2 A a 30 ns (16 ± 4,8) y 8,2 A a 60 ns (8 ± 2,4): un generador de nivel 4 aceptable para comparar layouts. `$&t30` sustituye en la orden el valor del vector `t30`, que no es una constante sino el resultado de una medida. El valle de la curva hacia los 4 ns es cosa de mi ajuste: la norma solo controla el primer pico, su subida y los dos instantes de 30 y 60 ns, y un generador real lo tiene mucho menos marcado.

![Gráfica de la corriente del generador de ESD simulado, de 8 kV, sobre el blanco de 2 Ω, durante los primeros 100 ns. La corriente sube en menos de un nanosegundo hasta un primer pico de 29,4 A, cae a unos 6 A hacia los 4 ns, vuelve a subir a unos 20 A hacia los 15 ns y luego decrece despacio: 16,2 A a 30 ns y 8,2 A a 60 ns. Cuatro marcas con barras de tolerancia señalan los valores de la norma para el nivel 4: 30 A ± 15 % en el primer pico, 16 A ± 30 % a 30 ns y 8 A ± 30 % a 60 ns; la curva pasa por dentro de las tres.](figures/18-esd-waveform.svg "El generador simulado dentro de las tolerancias del nivel 4 (8 kV por contacto)")

## El diodo TVS

Un **TVS** (*transient voltage suppressor*) es un diodo pensado para conducir en avalancha corrientes grandes durante poco tiempo. Por debajo de su **tensión de trabajo** (*standoff*, `VRM`) apenas deja pasar una fuga de nanoamperios; por encima de su **tensión de ruptura** (`VBR`) conduce, y la tensión en sus bornes sube poco con la corriente: es la **tensión de fijación** (*clamping*, `VCL`), que crece con la corriente a través de su **resistencia dinámica**. Se coloca entre la línea y masa: en funcionamiento normal es invisible y durante la descarga desvía la corriente a masa antes de que llegue al chip.

Para el USB de la placa del ATmega, un componente típico es el **USBLC6-2** de ST, que protege las dos líneas de datos y VBUS con una sola pieza. Según su hoja de datos (DS4260, revisión 7): cumple la IEC 61000-4-2 de nivel 4 (8 kV por contacto, 15 kV por aire), su ruptura entre VBUS y GND es de 6 V como mínimo (con 1 mA), su fuga con 5,25 V es de 150 nA como mucho, la tensión de fijación de una línea de datos es de 12 V como mucho con 1 A y de 17 V con 5 A (impulsos de 8/20 µs), y la capacidad de cada línea a masa es de 2,5 pF típicos y 3,5 pF como mucho. Esa capacidad pequeña es la razón de usar un TVS específico para datos: un TVS de potencia tiene centenares de picofaradios, que redondearían los flancos de una señal de USB.

El USBLC6-2 tiene una topología **de raíl a raíl**: cada línea de datos tiene un diodo hacia VBUS y otro hacia GND, y entre VBUS y GND hay un diodo de avalancha. Una descarga positiva en una línea pasa por el diodo de arriba y el de avalancha; una negativa, por el de abajo. La propia hoja de datos hace la cuenta para una descarga de 8 kV por contacto, aproximando la corriente como `8000/330` = 24 A y suponiendo resistencias dinámicas de 0,5 Ω, una ruptura de 6,1 V y una caída directa de 1,1 V:

```python
ip = 24.0
v_t, r_d = 1.1, 0.5                  # diodo directo: umbral y resistencia dinámica
v_br, r_tvs = 6.1, 0.5               # diodo de avalancha
v_cl_pos = (v_br + r_tvs * ip) + (v_t + r_d * ip)
v_cl_neg = -(v_t + r_d * ip)
print(round(v_cl_pos, 1), round(v_cl_neg, 1))  # => 31.2 -13.1
```

Treinta y un voltios en la línea durante la descarga, en el caso ideal. «Ideal» porque la hoja de datos avisa a continuación de que la cuenta no incluye las inductancias parásitas, y hace la segunda cuenta.

## La inductancia que se suma

Supón que el TVS está unido a la línea, a VBUS y a masa por pistas de 10 mm de largo y 0,5 mm de ancho. La hoja del USBLC6-2 estima unos 6 nH para cada una (es del orden de la regla de 1 nH por milímetro del capítulo 26 de *Electrónica de potencia*, para una pista sin un plano justo debajo) y una subida de 1 ns:

```python
l_pista = 6e-9
di_dt = ip / 1e-9                    # 24 A en 1 ns
v_l = l_pista * di_dt
print(round(v_l), "V por pista")  # => 144 V por pista
print(round(v_cl_pos + 2 * v_l, 1), "V")  # => 319.2 V
```

Ciento cuarenta y cuatro voltios por cada pista: el TVS fija 31 V entre sus patillas, pero el chip, que está al otro lado de esas pistas, ve **más de 300 V**. Un TVS mal colocado no protege. Lo que importa no es la tensión entre las patillas del TVS, sino la que hay entre la patilla del chip y su masa, y entre las dos están las inductancias del camino de la descarga.

La simulación con el generador de antes en tres placas. En todas, la descarga entra por la patilla del conector, recorre 1 nH hasta el TVS (modelado como un solo diodo equivalente que reproduce los 31,2 V de la cuenta anterior) y sigue por 6 nH de pista hasta el chip. La patilla del chip tiene sus propios diodos de protección a VCC y a masa: los modelo con una resistencia de 2 Ω, una **hipótesis** de orden de magnitud, porque las hojas de datos no dan ese dato. En la placa A, la masa del TVS va al plano con una vía pegada (0,5 nH); en la B, por una pista de 10 mm (6 nH); en la C, como la A y con 100 Ω en serie entre el TVS y el chip:

```spice
Descarga de 8 kV en un conector protegido por un TVS: tres placas
.subckt PISTOLA t
C1 a 0 150p IC=8k
R1 a b 330
L1 b t 2u
C2 c 0 5p IC=8k
R2 c d 150
L2 d t 200n
.ends PISTOLA
* TVS equivalente: 7,2 V de umbral y 1 ohmio de resistencia dinamica.
.model DTVS D(IS=1n N=1 RS=1 BV=7.2 IBV=1m)
* Diodos de proteccion de la patilla del chip (hipotesis: 2 ohmios).
.model DPIN D(IS=1f N=1 RS=2)
.subckt ENTRADA con params: lgnd=0.5n lic=6n rser=0.01
Lcon con tvs 1n
Dtvs g tvs DTVS
Lgnd g 0 {lgnd}
Rser tvs s {rser}
Lic s pin {lic}
Dalto pin vcc DPIN
Dbajo 0 pin DPIN
Vcc vcc 0 5
.ends ENTRADA
X1 c1 PISTOLA
Xa c1 ENTRADA
X2 c2 PISTOLA
Xb c2 ENTRADA lgnd=6n
X3 c3 PISTOLA
Xc c3 ENTRADA rser=100
.control
tran 10p 100n 0 10p uic
meas tran vtvs_a max v(xa.tvs)
meas tran vtvs_b max v(xb.tvs)
meas tran vtvs_c max v(xc.tvs)
meas tran chip_a max i(v.xa.vcc)
meas tran chip_b max i(v.xb.vcc)
meas tran chip_c max i(v.xc.vcc)
print vtvs_a  $ => 35,4 V ±3 %
print vtvs_b  $ => 136 V ±5 %
print vtvs_c  $ => 40,1 V ±3 %
print chip_a  $ => 7,00 A ±3 %
print chip_b  $ => 13,8 A ±3 %
print chip_c  $ => 0,335 A ±3 %
.endc
.end
```

`i(v.xa.vcc)` es la corriente que entra en la fuente de VCC desde la patilla del chip: la que atraviesa su diodo de protección superior. En la placa B, la línea sube a 136 V en el primer instante (la inductancia de la masa del TVS, que forma un divisor inductivo con la del generador) y el chip se lleva 13,8 A de pico. En la A, la línea no pasa de 35 V, pero el chip todavía se lleva 7 A: su diodo a VCC, con 2 Ω, compite con el TVS, que fija más arriba. En la C, la resistencia de 100 Ω deja al chip en un tercio de amperio, aunque la línea suba un poco más (40 V).

¿Cuánto aguanta un chip? Muchas hojas de datos declaran una robustez de unos 2 kV en el **modelo del cuerpo humano** (*HBM*, 100 pF descargados a través de 1,5 kΩ), un ensayo de componentes pensado para sobrevivir a la manipulación en fábrica, no al uso. La hoja del ATmega328P no da la cifra; si la de tu chip dice 2 kV HBM, la corriente de pico de ese ensayo es:

```python
print(round(2000 / 1500, 2), "A")  # => 1.33 A
```

Poco más de un amperio, y con un flanco mucho más lento que el de la IEC 61000-4-2. Con esa vara de medir, la placa A sigue siendo dudosa, la B rompe el chip y la C lo protege con margen. La conclusión del capítulo cabe en tres reglas:

1. **El TVS, junto al conector**, para que la descarga se desvíe en cuanto entra, antes de recorrer la placa.
2. **Su masa, directa al plano** con una o varias vías pegadas a la patilla, sin pista. Y el plano, sin ranuras entre el TVS y el punto por el que la descarga sale de la placa (la malla del conector, el chasis o el cable de masa).
3. **Algo de impedancia entre el TVS y el chip**: la propia pista (sus nanohenrios ahora ayudan), una resistencia en serie donde la señal la admita, o una ferrita. La descarga tiene que encontrar el TVS mucho más fácil que el chip.

![Dos vistas desde arriba del mismo conector USB-C con su TVS y el conversor CH340C. En la mala, arriba, el TVS U2 está junto al chip, a 25 mm del conector; las líneas D+ y D− llegan primero al chip y la masa del TVS va por una pista larga hasta la patilla de masa del chip. Una flecha muestra la descarga entrando por el conector, recorriendo toda la línea y cruzando el chip antes de llegar al TVS. En la buena, abajo, el TVS está pegado al conector, las líneas pasan por debajo de sus patillas sin ramales, su masa baja al plano con dos vías junto a la patilla y la malla del conector va al plano con cuatro vías; la flecha de la descarga entra por el conector, baja por el TVS y sale por las vías al plano y a la malla, sin llegar al chip, que queda al final de 20 mm de pista.](figures/18-tvs-layout.svg "El TVS junto al conector y su masa directa al plano: la descarga sale antes de llegar al chip")

Un detalle del segundo dibujo: las líneas de datos pasan **por** las patillas del TVS, de la entrada a la salida, y no llegan a él con un ramal. Un ramal de unos milímetros hasta el TVS es una inductancia más en serie con él, la misma trampa que la masa larga. Los TVS para USB tienen las patillas dispuestas para eso: la línea entra por un lado del encapsulado y sale por el otro.

## Más allá del TVS: filtros en el conector

No todas las entradas necesitan un TVS. Una entrada lenta (un pulsador, un sensor de temperatura, un interruptor de fin de carrera) se protege bien con un **filtro RC** junto al conector: una resistencia en serie de 1 a 10 kΩ y un condensador a masa. El condensador absorbe la carga de una descarga pequeña o la desvía a masa; la resistencia limita la corriente que llega a los diodos de protección del chip. Con 100 nF y la carga de una descarga de 8 kV, la tensión que sube el condensador:

```python
print(round(carga / 100e-9, 1), "V")  # => 12.0 V
print(round(carga / 1e-9), "V")  # => 1200 V
```

Doce voltios en un condensador de 100 nF, que la resistencia en serie y los diodos del chip llevan sin problema; con 1 nF, 1200 V, y el condensador (si es de 50 V) puede romperse. Un condensador grande cerca del conector es una protección barata para entradas lentas, siempre que su masa vaya directa al plano, como la del TVS. Para líneas rápidas, el filtro tiene que dejar pasar la señal: ferritas de alta impedancia a cientos de megahercios y condensadores pequeños, o un TVS de baja capacidad.

Las ráfagas de transitorios rápidos de la IEC 61000-4-4 y las corrientes de radiofrecuencia de la 61000-4-6 llegan por los mismos cables y se paran con los mismos filtros: una ferrita y un condensador a masa en cada línea que sale de la caja, con la masa del condensador en el conector. La idea es la del capítulo 17 al revés: lo que entra en modo común por un cable tiene que encontrar su camino de vuelta antes de cruzar la placa.

## La patilla RESET del ATmega328P

La patilla RESET merece un apartado porque es especial. La nota de aplicación de Microchip AN2519 (*AVR Microcontroller Hardware Design Considerations*, DS00002519B) dice que la patilla RESET **no tiene diodo de protección interno hacia VCC**, para poder aplicarle los 12 V de la programación en alta tensión, y recomienda, si no se usa esa programación, añadir un diodo externo de RESET a VCC (o un zener a masa en entornos ruidosos), con los componentes cerca de la patilla. Su circuito recomendado es una resistencia de 4,7 kΩ a VCC y un condensador de 100 nF a masa; la referencia del libro usa 10 kΩ, que la misma nota pide como mínimo si se va a usar debugWIRE.

En la placa del libro hay un motivo más: el **auto-reset**. El condensador de 100 nF que une RESET con la salida DTR del CH340C hace que el chip se reinicie cuando el ordenador abre el puerto serie (DTR baja y arrastra RESET a 0 V a través del condensador). Pero cuando DTR vuelve a subir, el condensador empuja RESET **por encima** de VCC: 5 V de salto sobre los 5 V a los que estaba. Sin diodo interno a VCC, nada lo frena. La simulación, con una salida DTR de 100 Ω de resistencia interna (una hipótesis de orden de magnitud para una salida CMOS) y el modelo del 1N4148 de los libros anteriores:

```spice
Auto-reset por DTR: la patilla RESET con y sin diodo a VCC
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
Vcc vcc 0 5
Vdtr d0 0 pulse(5 0 1m 100n 100n 2m 10m)
Rdtr d0 dtr 100
C1 dtr r1 100n
R1 vcc r1 10k
C2 dtr r2 100n
R2 vcc r2 10k
D2 r2 vcc D1N4148
.control
tran 1u 6m 0 1u
meas tran bajo_sin min v(r1)
meas tran alto_sin max v(r1)
meas tran alto_con max v(r2)
meas tran t_reset when v(r1)=2.5 rise=1
let anchura = t_reset - 1m
print bajo_sin  $ => 0,098 V ±5 %
print alto_sin  $ => 9,03 V
print alto_con  $ => 5,80 V
print anchura  $ => 0,687 ms
.endc
.end
```

Sin diodo, RESET llega a 9 V cada vez que se cierra el puerto serie; con él, a 5,8 V. El impulso de reset dura unos 0,69 ms (`τ·ln 2` con 10 kΩ y 100 nF), de sobra. El mismo diodo protege RESET de una descarga que llegue por la tira de pines del conector ISP, que en la placa del libro se puede tocar. Esa es una diferencia con la placa de referencia del libro, que no lo lleva: conviene añadir un 1N4148 de RESET a VCC, junto a la patilla.

## Lo que el firmware puede hacer

La inmunidad no es solo hardware. El criterio **b** de la norma (perder la función un momento y recuperarse solo) se consigue muchas veces con el firmware:

- El **watchdog** (capítulo 26 de *Electrónica digital*) reinicia el chip si una descarga lo deja perdido en un bucle.
- El **detector de *brown-out*** evita que el chip siga ejecutando con una alimentación que se ha hundido un instante.
- Las entradas se leen varias veces y se filtran (el antirrebote de los pulsadores ya lo hace), y los registros de configuración que una descarga podría alterar se vuelven a escribir de vez en cuando.
- Las comunicaciones se diseñan para recuperarse: un mensaje con suma de comprobación que falla se repite.

Nada de eso sustituye al layout, pero convierte un cuelgue (criterio **c**) en un parpadeo (criterio **b**).

## En la mesa

Sin generador de ESD, dos prácticas seguras que muestran las dos ideas del capítulo: cómo conduce un TVS y para qué sirve el diodo de RESET.

1. **La curva del TVS.** Con un USBLC6-2 en un adaptador de SOT-23-6 a DIP, una fuente de laboratorio y una resistencia de 1 kΩ en serie, aplica tensión creciente entre VBUS (patilla 5) y GND (patilla 2) y mide la tensión en el TVS y la corriente. Hasta 5 V no debería pasar nada medible; la ruptura aparece por encima de 6 V.
2. **El auto-reset.** En la placa con el ATmega328P y el CH340C, mide con el osciloscopio la patilla RESET (con el muelle de masa en una masa cercana) al abrir y cerrar el monitor serie desde el ordenador. Dispara en flanco de subida a 6 V. Luego suelda un 1N4148 de RESET a VCC (el cátodo a VCC) y repite.

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Corriente del TVS con 5 V | inmedible con un multímetro (≤ 150 nA) | hoja de datos del USBLC6-2 |
| Tensión del TVS con 1 mA | 6 V o más | hoja de datos (solo da el mínimo) |
| RESET al abrir el puerto | baja a casi 0 V durante unos 0,7 ms | simulación del auto-reset |
| RESET al cerrarlo, sin diodo / con diodo | unos 9 V / unos 5,8 V | ídem |

La tensión del pico sin diodo depende de la resistencia de salida real del CH340C, que su hoja de datos no da: si ves algo menos de 9 V, es eso. Lo que no cambia es que pase de 5 V sin el diodo y que el diodo la deje en 5,5–6 V.

## Avería

Una placa con un ATmega328P y un CH340C, alimentada por USB-C, se usa en una oficina con moqueta. En invierno, a veces, al tocar el conector USB con el cable puesto, el ordenador dice que el dispositivo se ha desconectado y ya no vuelve a aparecer hasta que se desenchufa el cable y se vuelve a enchufar; el ATmega sigue funcionando (el LED que parpadea no se detiene). En la placa:

- Hay un USBLC6-2 en las líneas D+ y D−, a 4 mm del conector, con las líneas pasando bajo sus patillas.
- Su patilla GND va por una pista de 0,3 mm y 22 mm de largo hasta la patilla de masa del CH340C, «porque así se cerraba el circuito del esquema».
- La malla metálica del conector USB-C está soldada a dos almohadillas sin conexión eléctrica.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El TVS está bien colocado respecto a las líneas, pero su masa está a 22 mm de pista del plano: del orden de 20 nH, más que los 6 nH de la placa B de la simulación. Durante la descarga, la tensión de la línea es la de fijación del TVS más la caída en esa inductancia:

```python
l_masa = 22e-9                        # unos 22 mm de pista estrecha, sin plano debajo
print(round(l_masa * di_dt), "V")  # => 528 V
```

Del orden de quinientos voltios entre la línea y el plano durante el primer nanosegundo: el CH340C recibe la descarga a través de sus diodos de protección, y su lógica USB se bloquea (o entra en *latch-up*, un cortocircuito interno parásito que solo se deshace quitando la alimentación). Es el criterio **c** de la norma: hace falta que alguien desenchufe. El ATmega sigue funcionando porque la descarga no pasa por él.

Además, la malla del conector no está unida a nada: la descarga que cae en la carcasa salta a la pista más cercana por el aire, sin camino previsto.

La solución es de layout: la patilla GND del TVS, directa al plano con dos vías pegadas a ella; la malla del conector, al plano de masa con varias vías en cada almohadilla (o a la masa de la caja, si la hay), para que la descarga que cae en el metal salga por ahí. Con eso, la placa A de la simulación. Y en el firmware no hay nada que hacer: el que se cuelga es el CH340C, no el ATmega.
</details>

## Resumen

- La **inmunidad** es la capacidad de seguir funcionando ante agresiones externas; la familia IEC 61000-4 las ensaya: ESD (-4-2), campos radiados (-4-3), ráfagas (-4-4), ondas de choque (-4-5) y perturbaciones conducidas (-4-6).
- La **IEC 61000-4-2** usa un generador de unos 150 pF y 330 Ω, pero lo que especifica es la corriente sobre un blanco: con 8 kV por contacto (nivel 4), 30 A de primer pico en 0,8 ns, 16 A a 30 ns y 8 A a 60 ns. Descargas por contacto (2–8 kV) y por aire (2–15 kV), directas e indirectas; resultado en cuatro clases, de **a** (normal) a **d** (daño).
- Un **TVS** desvía la descarga a masa fijando la tensión; el USBLC6-2 fija unos 31 V con 24 A según su propia hoja de datos, sin contar el layout.
- La inductancia del camino se suma: con `di/dt` de 24 A/ns, cada nanohenrio son 24 V. Una masa de TVS de 10 mm de pista añade más de 100 V.
- Reglas: TVS junto al conector, su masa directa al plano con vías, las líneas pasando por sus patillas sin ramales, y algo de impedancia entre el TVS y el chip. La malla del conector, unida al plano o al chasis.
- Las entradas lentas se protegen con un RC junto al conector; el condensador, grande y con la masa directa.
- La patilla RESET del ATmega328P no tiene diodo interno a VCC (AN2519): un diodo externo protege de las descargas y del salto por encima de VCC del auto-reset.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la IEC 61000-4-2 especifica la corriente sobre un blanco y no los componentes del generador?</summary>

Porque dos generadores con los mismos 150 pF y 330 Ω pueden dar descargas muy distintas: el primer pico, el que más daño hace, depende de la geometría de la punta, del cuerpo del generador, del cable de retorno y de sus capacidades e inductancias parásitas, que no aparecen en el esquema simplificado. Si la norma fijara los componentes, cada fabricante de generadores daría una forma de onda distinta y un aparato podría pasar en un laboratorio y suspender en otro. Fijando la corriente sobre un blanco normalizado, con sus tolerancias, se asegura que todos los generadores agreden igual. Es lo que hace el ajuste de la rama rápida de la simulación del capítulo: los valores son inventados, pero la corriente cumple, y eso es lo que importa.
</details>

<details class="ej" markdown="1">
<summary>2. Un TVS fija 12 V con 1 A y 17 V con 5 A. Estima su resistencia dinámica y la tensión que fijaría con los 30 A del primer pico de 8 kV, sin layout.</summary>

La resistencia dinámica es la pendiente entre los dos puntos de la hoja de datos:

```python
r_din = (17 - 12) / (5 - 1)
v_0 = 12 - r_din * 1
print(r_din, v_0)  # => 1.25 10.75
print(round(v_0 + r_din * 30, 1), "V")  # => 48.2 V
```

1,25 Ω y unos 48 V con 30 A. Es una extrapolación con cuidado: los puntos de la hoja son con impulsos de 8/20 µs, mucho más largos que una ESD, y el TVS se calienta durante el impulso, lo que sube la resistencia aparente; con una ESD de nanosegundos, la resistencia puede ser algo menor. Por eso muchos fabricantes dan también medidas con impulsos de línea de transmisión (*TLP*) de 100 ns, más parecidos a una ESD. En cualquier caso, a esos 48 V hay que sumar `L·di/dt` del layout, que con unos pocos nanohenrios ya es mayor.
</details>

<details class="ej" markdown="1">
<summary>3. En la revisión de una placa ves que el TVS de un conector RS-485 está junto al transceptor, en el centro de la placa, a 6 cm del conector, «para proteger mejor el chip». ¿Qué le dices al diseñador?</summary>

Que así la descarga recorre 6 cm de placa antes de encontrar el TVS. En ese recorrido acopla campo a todas las pistas que tiene al lado (24 A en un nanosegundo inducen tensión en cualquier lazo vecino), y la corriente de la descarga vuelve hacia el conector por el plano de masa, atravesando media placa: la masa de todo lo que hay en medio salta. Proteger «mejor el chip» con el TVS a su lado sí reduce la inductancia entre los dos, pero eso es justo lo que no interesa: la inductancia entre el TVS y el chip ayuda, porque frena la corriente que va hacia el chip.

El TVS va junto al conector, con su masa directa al plano (o al chasis) en ese mismo punto, para que la descarga entre y salga sin cruzar la placa. Entre el TVS y el transceptor, los 6 cm de pista y, si el transceptor lo admite, una resistencia pequeña en serie o una ferrita. Muchos transceptores RS-485 traen además protección interna contra ESD; la del TVS se suma, no la sustituye.
</details>
