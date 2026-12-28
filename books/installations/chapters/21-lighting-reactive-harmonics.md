# Iluminación, reactiva y armónicos

La iluminación de un local o una oficina parecía la carga más fácil de una instalación: resistiva, repartida, sin sorpresas. Con las lámparas de descarga dejó de serlo (reactancias, cebadores, factor de potencia de 0,5), y con el LED ha cambiado otra vez: cada luminaria es una pequeña fuente de alimentación conmutada, con un rectificador y un condensador a la entrada (capítulo 27 de *Electrónica de potencia*). Eso tiene tres consecuencias que se ven en el cuadro: al encender, todos los condensadores se cargan a la vez y el automático puede saltar sin que haya ningún defecto; las corrientes armónicas de tercer orden de las tres fases se suman en el neutro, que puede llevar más corriente que las fases; y el factor de potencia del conjunto, junto con el de los motores y compresores, acaba en la factura como energía reactiva.

Este capítulo recorre las tres. Empieza por lo que pide la ITC-BT-44 (escrita pensando en lámparas de descarga), simula el arranque y la corriente de neutro de un grupo de luminarias LED con ngspice, y termina con la compensación de reactiva del local comercial de referencia (capítulo 19): qué dice hoy la factura, cuántos kilovares hacen falta, dónde se ponen y qué tienen que ver con los armónicos. El capítulo 26 de *Sistemas eléctricos de potencia* explica los armónicos y la resonancia de los condensadores desde la red de media tensión; aquí se miran desde dentro de la instalación.

## Lo que pide la ITC-BT-44

La ITC-BT-44, «Receptores para alumbrado», no ha cambiado desde 2002 (texto consolidado del BOE, comprobado en diciembre de 2026), y el Ministerio no ha publicado Guía Técnica de Aplicación para ella. Lo que importa para dimensionar está en su apartado 3.1:

- Los circuitos tienen que estar previstos para «la carga debida a los propios receptores, a sus elementos asociados y a sus corrientes armónicas y de arranque». Es la regla general, y vale para cualquier tecnología.
- Para **lámparas de descarga**, la carga mínima prevista en voltamperios es **1,8 veces** la potencia en vatios de las lámparas, y en distribuciones monofásicas el neutro tiene la misma sección que la fase. Se admite otro coeficiente si el factor de potencia de cada receptor es igual o mayor que 0,9 y se conocen las cargas de los elementos asociados y las corrientes de arranque.
- Con lámparas de descarga, la **compensación del factor de potencia hasta 0,9** es obligatoria, y no se admite compensar en conjunto un grupo de receptores de carga variable salvo con un sistema automático que siga la carga.
- Los condensadores de los equipos de las lámparas llevan una resistencia que deja su tensión por debajo de 50 V a los 60 s de desconectarlos.

Un LED no es una lámpara de descarga, así que el 1,8 no le aplica al pie de la letra (la ITC-BT-09, de alumbrado exterior, usa el mismo 1,8 con la misma redacción). Lo que sí le aplica es la regla general: la línea tiene que llevar la corriente real del receptor, con sus armónicos y su arranque, y eso sale de la **hoja de datos del driver** (potencia, factor de potencia, corriente de arranque), no de la potencia de la lámpara. Si una memoria técnica dimensiona una línea de LED con 1,8, peca de prudente; si la dimensiona con la potencia en vatios y cos φ = 1, peca de lo contrario, como verás en el neutro. El resto de la ITC-BT-44 es de montaje: luminarias según la UNE-EN 60598, masas de clase I al conductor de protección, cuidado con el efecto estroboscópico junto a máquinas que giran, y alimentación a 24 V como máximo, o con transformador de separación, para lámparas portátiles en recintos conductores como calderas o depósitos.

## El driver, visto desde la red

Un driver de LED sin corrección del factor de potencia es un rectificador de onda completa con un condensador de filtro y, detrás, un convertidor que regula la corriente de los LED. La red solo ve el rectificador: el condensador se carga en un pico estrecho cerca del máximo de cada semiciclo y el resto del tiempo no pasa corriente. El capítulo 27 de *Electrónica de potencia* simula uno de 21,7 W con un factor de potencia de 0,405. Los drivers con corrección activa (PFC) tienen un convertidor elevador a la entrada que hace que la corriente siga a la tensión, con factores de potencia de 0,9 o más, y son los habituales en luminarias profesionales de cierta potencia; las bombillas y tubos LED de sustitución de pocos vatios, en cambio, suelen ser como el del capítulo 27 de *Electrónica de potencia*. La UNE-EN 61000-3-2 limita los armónicos que puede emitir cada aparato de alumbrado (clase C), con límites mucho más laxos para potencias pequeñas: por eso una bombilla de 9 W puede tener un factor de potencia de 0,5 y cumplir la norma.

### El encendido

Al encender, los condensadores de todos los drivers de un circuito están descargados y, durante un instante, son un cortocircuito detrás de los diodos. La corriente solo la limitan la resistencia interna de cada driver (un termistor NTC o una resistencia, con unos pocos ohmios), el cable y la red. El peor caso es cerrar el interruptor en el pico de la tensión. Un circuito de alumbrado de 1,5 mm² y 25 m (0,6 Ω de ida y vuelta) con 20 drivers como el del capítulo 27 de *Electrónica de potencia*, encendido a los 5 ms:

```spice
Encendido de 20 drivers LED en el pico de la tension
.model DREC D(IS=7n N=1.9 RS=10m CJO=60p M=0.33 VJ=0.5 BV=1600 IBV=5u)
.model INTERR SW(Ron=1m Roff=100meg Vt=0.5 Vh=0.1)
.subckt DRIVER f n
Rs f f1 2
D1 f1 p DREC
D2 n p DREC
D3 m f1 DREC
D4 m n DREC
Cb p m 47u
Rl p m 4.7k
Rm m n 1meg
.ends
.options method=gear
V1 l 0 sin(0 325.3 50)
Vmando ctl 0 pwl(0 0 4.999m 0 5m 1)
S1 l l2 ctl 0 INTERR
Rlinea l2 l3 0.6
Llinea l3 l4 20u
Vmed l4 f 0
X1 f 0 DRIVER m=20
.control
tran 2u 40m 0 2u
meas tran pico max i(Vmed) from=4m to=10m
let i2 = i(Vmed)*i(Vmed)
meas tran i2t integ i2 from=4.9m to=10m
meas tran t30 when i(Vmed)=30 fall=1 from=5m
let ms_sobre_30 = (t30 - 5m)*1000
print pico  $ => 414 A ±3 %
print i2t  $ => 66,6 ±3 %
print ms_sobre_30  $ => 1,42 ±3 %
.endc
.end
```

Más de 400 A de pico para un circuito que en régimen consume unos 2 A, y 1,4 ms por encima de 30 A, que es el umbral bajo del magnético de un automático de curva B de 10 A (3·In, capítulo 15). El I²t del pulso, 67 A²s, es pequeño para el cable (un 1,5 mm² de PVC aguanta (115·1,5)² ≈ 30.000 A²s, capítulo 16), pero el disparador magnético no mide I²t: ve una corriente de diez veces su umbral y puede abrir. De ahí el «salta el automático de las luces al encender, pero no siempre» (depende del instante de la onda), y de ahí que las hojas de datos de los drivers den la corriente de arranque (pico y duración) y, muchas veces, una tabla con el **número máximo de drivers por automático** de cada curva y calibre. Con curva C, de magnético más alto, el mismo circuito admite más drivers que con B. Las alternativas son repartir las luminarias en más circuitos, usar drivers con limitación activa del arranque o un limitador de corriente de arranque en la cabecera del circuito.

### El neutro

Los drivers sin PFC tienen la corriente concentrada en un pico por semiciclo, alrededor del máximo de la tensión. En un sistema trifásico, los máximos de las tres fases están separados 60° (contando los dos semiciclos), y si los pulsos son estrechos **no se solapan**. Por el neutro vuelve la suma de las tres corrientes: los pulsos de las tres fases, uno detrás de otro, sin cancelarse. Si no se solapan, el cuadrado de la corriente de neutro en cada instante es el de la fase que conduce en ese instante, y el valor eficaz sale inmediato:

I_N² = I_a² + I_b² + I_c² = 3·I_fase² → I_N = √3·I_fase ≈ 1,73·I_fase

Con armónicos se dice igual: los de orden 3, 9, 15… son homopolares (capítulo 26 de *Sistemas eléctricos de potencia*), están en fase en las tres fases y se suman en el neutro, mientras que la fundamental y los de orden 5, 7, 11… se cancelan. La simulación de tres grupos de 50 bombillas de unos 21 W, uno por fase, con un neutro común:

```spice
Tres grupos de bombillas LED sin PFC, uno por fase, con neutro comun
.model DREC D(IS=7n N=1.9 RS=10m CJO=60p M=0.33 VJ=0.5 BV=1600 IBV=5u)
.subckt LAMPARA f n
Rs f f1 2
D1 f1 p DREC
D2 n p DREC
D3 m f1 DREC
D4 m n DREC
Cb p m 47u
Rl p m 4.7k
Rm m n 1meg
.ends
.options method=gear
Va a 0 sin(0 325.3 50 0 0 0)
Vb b 0 sin(0 325.3 50 0 0 -120)
Vc c 0 sin(0 325.3 50 0 0 120)
Ra a fa 0.1
Rb b fb 0.1
Rc c fc 0.1
X1 fa nn LAMPARA m=50
X2 fb nn LAMPARA m=50
X3 fc nn LAMPARA m=50
Rn nn 0 0.1
.control
set nfreqs=10
tran 20u 1 0.8 20u
let ia = -i(Va)
let ineutro = v(nn)/0.1
let pa = (v(fa)-v(nn))*ia
meas tran i_fase rms ia from=0.9 to=1
meas tran i_neutro rms ineutro from=0.9 to=1
meas tran p_fase avg pa from=0.9 to=1
fourier 50 ia
let h = fourier11[1]
let i1 = h[1]/sqrt(2)
let i3 = h[3]/sqrt(2)
let relacion = i_neutro/i_fase
let fp = p_fase/(230*i_fase)
print p_fase  $ => 1058 W ±3 %
print i_fase  $ => 9,45 A ±3 %
print i1  $ => 4,69 A ±3 %
print i3  $ => 4,48 A ±3 %
print i_neutro  $ => 16,4 A ±3 %
print relacion  $ => 1,73 ±2 %
print fp  $ => 0,487 ±3 %
.endc
.end
```

Cada fase consume 1,06 kW con 9,45 A eficaces y un factor de potencia de 0,49 (no por desfase, sino por distorsión: la fundamental, 4,69 A, está casi en fase con la tensión). El tercer armónico vale 4,48 A, casi tanto como la fundamental. Y el neutro lleva **16,4 A, 1,73 veces la corriente de fase**, con las tres fases perfectamente equilibradas. Un neutro dimensionado con la regla clásica «con las fases equilibradas, el neutro no lleva nada» estaría al 173 % de lo que lleva cada fase.

![Dos gráficas apiladas de un ciclo de 20 ms. Arriba, la corriente de las tres fases de tres grupos de lámparas LED sin PFC: en cada fase, un pulso positivo estrecho de unos 34 A de pico, de algo más de 1,5 ms, justo antes del máximo de su tensión y otro negativo medio ciclo después; los pulsos de las fases a (azul), b (gris) y c (amarillo) se suceden cada 3,3 ms sin solaparse. Abajo, la corriente de neutro: los seis pulsos por ciclo de las tres fases seguidos, alternando de signo, con el mismo pico; su valor eficaz es 1,73 veces el de una fase.](figures/21-neutral-pulses.svg "Si los pulsos no se solapan, el neutro los lleva todos: √3 veces la corriente de fase")

El REBT lo tiene previsto. La ITC-BT-19 (apartado 2.2.2) pide, en instalaciones interiores, que el neutro tenga como mínimo la sección de las fases, «para tener en cuenta las corrientes armónicas debidas a cargas no lineales y posibles desequilibrios, salvo justificación por cálculo». La ITC-BT-44 lo pide igual en monofásico. Y la especificación particular NRZ103 de e-distribución (edición 2.ª, 2018) recomienda que el neutro de la línea general de alimentación tenga la misma sección que las fases por los desequilibrios y los armónicos. Lo que no está previsto es el caso inverso: un neutro de la misma sección que las fases, que lleva 1,73 veces su corriente, está protegido por automáticos que solo miden las fases. Con armónicos fuertes, la serie UNE-HD 60364 (de pago) da factores de reducción de la intensidad admisible y la posibilidad de dimensionar el cable por la corriente de neutro; en la práctica, los cuadros de oficinas con mucha carga electrónica se hacen con neutro sobredimensionado o con protección del neutro (los automáticos de cuatro polos con el polo de neutro protegido).

En el local de referencia el problema no aparece: sus luminarias tienen drivers con PFC (cos φ = 0,95 en la tabla de cargas del capítulo 19) y una distorsión pequeña. Aparece en los edificios de oficinas renovados con tubos LED de sustitución y en los centros de datos y CPD con miles de fuentes de servidor, que es donde se descubrió.

## Reactiva: qué se paga y quién la paga

La energía reactiva no consume combustible, pero ocupa capacidad: la corriente reactiva calienta cables y transformadores y produce caída de tensión como la activa (capítulos 2 y 11 de *Sistemas eléctricos de potencia*). Por eso la red la cobra, y desde 2021 lo hace con la metodología de peajes de la Circular 3/2020 de la Comisión Nacional de los Mercados y la Competencia (CNMC). Lo que sigue está comprobado en su texto consolidado del BOE (última actualización de 5 de febrero de 2025) y en la resolución de la CNMC de 18 de diciembre de 2025, que fija los precios de 2026 (BOE de 22 de diciembre de 2025); la de 2027 estaba en consulta pública al escribir esto:

- **Quién**: todos los consumidores, **salvo los de baja tensión con potencia contratada igual o menor que 15 kW** en todos los periodos (artículo 9.5 de la Circular). Una vivienda no paga reactiva; el local de referencia, con 43,6 kW, sí.
- **Cuándo**: en todos los periodos horarios salvo el 6 (el valle), y solo cuando la reactiva supera el **33 % de la activa** del periodo de facturación; se paga **solo el exceso**. Un 33 % de reactiva sobre la activa es tg φ = 0,33, es decir, cos φ ≈ 0,95.
- **Cuánto** (anexo III de la resolución de 2026): 0,041554 €/kVArh si 0,80 ≤ cos φ < 0,95 y 0,062332 €/kVArh si cos φ < 0,80. Para la reactiva **capacitiva** existe un término en el periodo 6 con cos φ < 0,98, con precio de 0 €/kVArh.
- El cos φ se calcula con las energías del periodo: cos φ = Ea/√(Ea² + Er²), con la reactiva como saldo neto de los cuadrantes inductivo y capacitivo del contador.

Con la tabla de cargas del local del capítulo 19 se puede estimar su cos φ medio (como si todas las cargas trabajasen en la misma proporción, una simplificación) y lo que pagaría en un mes con 8000 kWh en los periodos 1 a 5:

```python
import math

CARGAS = {   # local comercial del capítulo 19: kW absorbidos y cos φ
    "alumbrado sala": (3.6, 0.95), "alumbrado resto": (0.8, 0.95), "emergencia": (0.1, 0.9),
    "tomas": (6.0, 0.9), "TPV y rack": (1.0, 0.9), "murales y vitrinas": (4.5, 0.85),
    "cámara": (3.0, 0.85), "rooftop": (15.0, 0.92), "extracción": (4.45, 0.877),
    "termo": (1.5, 1.0), "rótulo": (0.3, 0.95),
}


def tg(cos_phi):
    return math.tan(math.acos(cos_phi))


P = sum(p for p, _ in CARGAS.values())
Q = sum(p * tg(c) for p, c in CARGAS.values())
print(f"P = {P:.2f} kW, Q = {Q:.2f} kvar, cos φ = {P / math.hypot(P, Q):.3f}")  # => P = 40.25 kW, Q = 18.46 kvar, cos φ = 0.909

PRECIO_ENTRE_080_Y_095 = 0.041554    # €/kVArh, CNMC 2026
PRECIO_BAJO_080 = 0.062332


def factura_reactiva(ea_kwh, er_kvarh):
    cos_phi = ea_kwh / math.hypot(ea_kwh, er_kvarh)
    exceso = max(0.0, er_kvarh - 0.33 * ea_kwh)
    precio = PRECIO_ENTRE_080_Y_095 if cos_phi >= 0.80 else PRECIO_BAJO_080
    return exceso, exceso * precio if cos_phi < 0.95 else 0.0


EA = 8000
exceso, euros = factura_reactiva(EA, EA * Q / P)
print(f"exceso {exceso:.0f} kVArh, {euros:.2f} € al mes")  # => exceso 1029 kVArh, 42.76 € al mes
```

Unos 43 € al mes, 500 € al año, por una reactiva que se puede generar en el propio local. Es poco para una fábrica y bastante para una tienda, y es lo que las empresas de «ahorro energético» ofrecen eliminar con una batería de condensadores. Si revisas una oferta así, o la respuesta de una IA que la calcula, la primera pregunta es la de arriba: ¿qué potencia contratada tiene el suministro? Por debajo de 15 kW en baja tensión, la reactiva no se paga y la batería no ahorra nada en la factura.

## La batería de condensadores

Un condensador consume reactiva capacitiva, que se resta de la inductiva de motores y compresores. La potencia necesaria para pasar de cos φ₁ a cos φ₂ con la misma activa es la diferencia de las reactivas, Qc = P·(tg φ₁ − tg φ₂):

```python
for objetivo in (0.95, 0.98):
    print(f"hasta {objetivo}: {P * (Q / P - tg(objetivo)):.1f} kvar")
print(f"con 10 kvar: {factura_reactiva(EA, EA * (Q - 10) / P)}")  # => con 10 kvar: (0.0, 0.0)
```

```text
hasta 0.95: 5.2 kvar
hasta 0.98: 10.3 kvar
```

Con unos 10 kvar el local deja de pagar reactiva con margen. Las decisiones que quedan son dónde y cómo:

![Esquema unifilar de una batería automática de condensadores conectada a las barras del cuadro general del local, a 400 V. De las barras baja una salida con interruptor automático de cabecera y, debajo, tres escalones en paralelo, cada uno con su contactor, una reactancia de desintonía del 7 % y un condensador trifásico, de 2,5, 2,5 y 5 kvar. Un regulador de reactiva mide la corriente con un transformador de intensidad en la acometida del cuadro y la tensión en las barras, y manda los contactores. Al lado, la carga del local: alumbrado, tomas, refrigeración, climatización y el motor M1.](figures/21-capacitor-bank.svg "Una batería automática: el regulador conecta escalones para seguir la carga")

- **Compensación individual**, un condensador en bornes de cada motor, conectado y desconectado con él. Compensa donde se consume y alivia también la línea del motor, pero tiene un límite: si el condensador da más reactiva que la que el motor pide en vacío, al desconectar el contactor el motor, que sigue girando por inercia, puede **autoexcitarse** con el condensador como un generador de inducción (capítulo 15 de *Máquinas*) y mantener tensión en sus bornes. La regla es no pasar de la reactiva de vacío:

```python
X1_MOTOR, XM_MOTOR = 2.2, 75.0
q_vacio = 3 * (400 / math.sqrt(3)) ** 2 / (X1_MOTOR + XM_MOTOR) / 1000
print(f"reactiva de vacío de M1: {q_vacio:.2f} kvar")  # => reactiva de vacío de M1: 2.07 kvar
```

  Para M1, un condensador de 1,5 a 2 kvar como mucho: un 20 % de los 10 kvar que necesita el local.

- **Compensación global automática** en el cuadro general: un **regulador de reactiva** mide el cos φ en la cabecera y conecta escalones con contactores (específicos para condensadores, que limitan el pico de conexión). Es lo que pide la ITC-BT-44 para compensar en conjunto cargas variables. Con escalones de 2,5, 2,5 y 5 kvar hay combinaciones de 2,5 en 2,5 kvar hasta 10. Una batería **fija** de 10 kvar sería más barata, pero por la noche, con solo las cámaras y las vitrinas, dejaría la instalación capacitiva: el término capacitivo del periodo 6 vale hoy 0 €, pero un exceso de capacitiva sube la tensión en la red y la distribuidora puede exigir corregirlo.

La ITC-BT-48 añade lo de los condensadores: se protegen si van a trabajar con más de 1,3 veces su corriente asignada, y la aparamenta de mando y protección tiene que soportar **de 1,5 a 1,8 veces** su intensidad nominal en permanente, «a fin de tener en cuenta los armónicos y las tolerancias sobre las capacidades». Además, un dispositivo de descarga automático o un aviso, porque un condensador desconectado conserva su carga. Para la batería de 10 kvar a 400 V:

```python
i_bateria = 10e3 / (math.sqrt(3) * 400)
print(f"{i_bateria:.1f} A; aparamenta para {1.5 * i_bateria:.1f} a {1.8 * i_bateria:.1f} A")  # => 14.4 A; aparamenta para 21.7 a 26.0 A
```

El 1,5–1,8 no es arbitrario. La reactancia del condensador baja con la frecuencia, así que un condensador es un sumidero de corrientes armónicas: con un 5 % de quinto armónico en la tensión, la corriente de quinto armónico del condensador es el 25 % de su fundamental, porque su admitancia a 250 Hz es cinco veces la de 50 Hz. Súmale la tolerancia de la capacidad, una tensión algo alta y, si está cerca de una resonancia, mucho más armónico, y el margen se gasta.

## Condensadores y armónicos en la misma barra

El capítulo 26 de *Sistemas eléctricos de potencia* calcula la resonancia paralelo entre una batería y la red en media tensión: el orden en el que resuenan es h = √(Scc/Qc). La misma cuenta en el cuadro general del local, con la potencia de cortocircuito del capítulo 20:

```python
S_CC_CGMP = 2.57e3            # kVA, cuadro general del local (capítulo 20)
print(f"h = {math.sqrt(S_CC_CGMP / 10):.1f}")  # => h = 16.0
print(f"con reactancia del 7 %: resonancia serie en h = {1 / math.sqrt(0.07):.2f} ({50 / math.sqrt(0.07):.0f} Hz)")  # => con reactancia del 7 %: resonancia serie en h = 3.78 (189 Hz)
```

Con 10 kvar y 2,57 MVA de cortocircuito, la resonancia cae en el armónico 16, donde un local con algún variador sin reactancia (capítulo 20) inyecta poco. Pero la potencia de cortocircuito baja si la red se debilita, la batería puede crecer con el negocio, y en un edificio con varios locales compensados en el mismo transformador los condensadores se suman: con 200 kvar de baterías repartidas en el lado de baja de un transformador de 630 kVA (unos 13 MVA de cortocircuito en sus barras), la resonancia baja a h ≈ 8, entre el 7.º y el 11.º. Por eso las baterías de los catálogos se ofrecen **desintonizadas**, con una reactancia del 7 % (o del 14 %) en serie con cada escalón, como las de la figura: la rama resuena en serie a 189 Hz y por encima de esa frecuencia es inductiva, así que no puede resonar con la red en el 5.º ni en el 7.º. Lo que cuesta es que el condensador trabaja con algo más de tensión que la de la red (la reactancia y el condensador están en oposición), y hay que elegirlo para ella.

## Con el ordenador

El regulador de la batería no ve el cos φ «medio» del local: ve el instante. Supón tres situaciones del día con la batería automática de escalones de 2,5 kvar (0, 2,5, 5, 7,5 o 10 kvar) y un regulador que conecta el número de escalones que deja el cos φ más cerca de 0,98 sin pasar a capacitivo. Calcula qué escalones conecta y el cos φ resultante.

```python
SITUACIONES = {   # kW y kvar instantáneos
    "mediodía de verano": (36.0, 16.5),
    "tarde de invierno": (22.0, 9.5),
    "noche (solo frío)": (5.0, 3.2),
}
for nombre, (p, q) in SITUACIONES.items():
    candidatos = [k * 2.5 for k in range(5) if q - k * 2.5 >= 0]
    qc = min(candidatos, key=lambda c: abs(p / math.hypot(p, q - c) - 0.98))
    print(f"{nombre:>20}: {qc:4.1f} kvar, cos φ {p / math.hypot(p, q):.3f} -> {p / math.hypot(p, q - qc):.3f}")
```

```text
  mediodía de verano: 10.0 kvar, cos φ 0.909 -> 0.984
   tarde de invierno:  5.0 kvar, cos φ 0.918 -> 0.980
   noche (solo frío):  2.5 kvar, cos φ 0.842 -> 0.990
```

A mediodía, con la climatización a tope, la batería entera; por la noche, un solo escalón para la cámara y las vitrinas, con un cos φ propio de 0,84 (compresores a carga parcial). Una batería fija de 10 kvar dejaría la noche en −6,8 kvar: capacitiva, con un cos φ de 0,59. El escalón pequeño es lo que hace que la batería siga a la carga, como pide la ITC-BT-44 para compensar en conjunto.

![Dos triángulos de potencias del local a mediodía, dibujados a escala con la potencia activa horizontal y la reactiva vertical. A la izquierda, sin batería: P = 36 kW, Q = 16,5 kvar inductiva y S = 39,6 kVA, con un ángulo de 24,6° (cos φ 0,909). A la derecha, con 10 kvar de batería: la flecha de la batería, de 10 kvar, baja desde la punta de Q; queda Q = 6,5 kvar, S = 36,6 kVA y un ángulo de 10,2° (cos φ 0,984). La potencia aparente baja un 7,6 %.](figures/21-power-triangle.svg "Los 10 kvar no cambian la activa: bajan la reactiva y, con ella, la aparente y la corriente")

La corriente de la derivación individual baja en la misma proporción que la aparente, de 39,6 a 36,6 kVA: un 7,6 % menos de corriente y un 15 % menos de pérdidas en ella, que es el otro ahorro, el que no sale en la factura.

## Avería

Un edificio de oficinas de los años noventa se renueva: se cambian todos los fluorescentes por tubos LED de sustitución de 18 W sin PFC, unos 150 por planta, repartidos por igual entre las tres fases. Unos meses después, el mantenimiento detecta olor a quemado en el cuadro de una planta y encuentra el borne del neutro de la línea que la alimenta ennegrecido. La línea es de 4×16 mm² con neutro de 16 mm², protegida con un automático de cuatro polos de 63 A sin protección del neutro; la pinza marca 38 A en cada fase en hora punta. El instalador dice que «38 A en un cable de 16 mm² es muy poco». ¿Qué está pasando?

<details class="ej" markdown="1">
<summary>Solución</summary>

El instalador ha medido las fases, no el neutro. Con cargas como las de la simulación (pulsos que no se solapan), el neutro lleva hasta √3 veces la corriente de fase: hasta 1,73 × 38 = 66 A, por encima de los 63 A del automático, que no lo vigila porque su polo de neutro no tiene disparador. La corriente real de neutro estará algo por debajo si en la planta hay otras cargas lineales o drivers con PFC (que no aportan tercer armónico), pero con la mayor parte de la carga en tubos sin PFC el neutro trabaja por encima de lo que llevan las fases, y el punto débil es el borne: una conexión con un poco de resistencia de contacto, con 60 A eficaces de pulsos de pico alto, se calienta, se oxida, sube su resistencia y se calienta más.

La comprobación es medir el neutro con una pinza de verdadero valor eficaz (una pinza de valor medio, calibrada para senoidales, se equivoca mucho con pulsos) o, mejor, con un analizador de redes que dé el tercer armónico (capítulo 25). Las soluciones: tubos o luminarias con PFC (la solución en origen), un neutro de más sección, o protección del neutro con un automático que tenga el polo de neutro protegido, de forma que dispare antes de que el neutro se queme. El caso peor sería que el neutro se cortara: las tres fases quedarían con un neutro flotante y las bombillas de la fase menos cargada recibirían casi 400 V (el neutro cortado del capítulo 26). Este es exactamente el caso que la ITC-BT-19 cubre con «el neutro como mínimo igual a las fases, salvo justificación por cálculo»: el mínimo no basta con cargas así, y el cálculo que lo justifica tiene que contar con los armónicos.
</details>

## Resumen

- La ITC-BT-44 pide que los circuitos de alumbrado lleven la carga de los receptores con sus armónicos y su arranque; el 1,8 y la compensación hasta 0,9 son para lámparas de descarga. Con LED, la corriente real sale de la hoja de datos del driver.
- Al encender, los condensadores de los drivers piden un pico de centenares de amperios durante un milisegundo: el magnético de un automático de curva B puede disparar. Las hojas de datos dan el número máximo de drivers por automático.
- Con drivers sin PFC, el tercer armónico es casi tan grande como la fundamental y se suma en el neutro: con pulsos que no se solapan, I_N = √3·I_fase. El REBT pide neutro igual a las fases como mínimo; con estas cargas puede no bastar.
- La reactiva se paga en suministros de más de 15 kW, en los periodos 1 a 5, solo por encima del 33 % de la activa (cos φ < 0,95), a 0,041554 o 0,062332 €/kVArh en 2026 según el cos φ. El local de referencia pagaría unos 43 € al mes con 8000 kWh.
- Qc = P·(tg φ₁ − tg φ₂). Compensación individual limitada por la autoexcitación del motor; global con regulador y escalones para seguir la carga sin quedar capacitiva. La aparamenta de la batería, para 1,5 a 1,8 veces su corriente (ITC-BT-48).
- Batería y red resuenan en h = √(Scc/Qc): con baterías grandes o redes débiles, la batería se desintoniza con una reactancia del 7 % (189 Hz).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica con tus palabras por qué, con tres fases perfectamente equilibradas, el neutro de un grupo de bombillas LED sin PFC puede llevar más corriente que cada fase, cuando con lámparas incandescentes no lleva nada.</summary>

Con cargas lineales, la corriente de cada fase es una senoidal desfasada 120° de las otras dos, y tres senoidales iguales desfasadas 120° suman cero en cada instante: el neutro no lleva nada. Con los drivers sin PFC, cada fase solo conduce en un pulso estrecho cerca del máximo de su tensión, y los máximos de las tres fases están en instantes distintos. En cada instante conduce, como mucho, una fase, así que no hay nada que se cancele: el neutro lleva, uno detrás de otro, los pulsos de las tres. Su valor cuadrático medio es la suma de los de las tres fases, y su valor eficaz, √3 veces el de una. En términos de armónicos: la fundamental y los armónicos 5, 7, 11… de las tres fases sí se cancelan, pero los 3, 9, 15… están en fase en las tres y se suman, y en estas corrientes el tercer armónico es casi tan grande como la fundamental.
</details>

<details class="ej" markdown="1">
<summary>2. Una vivienda con 6,9 kW contratados tiene una bomba de calor con un cos φ de 0,85. Un comercial le ofrece una batería de condensadores «para ahorrar en la factura». ¿Le ahorra algo?</summary>

No en el término de reactiva: el artículo 9.5 de la Circular 3/2020 excluye a los suministros de baja tensión con potencia contratada igual o menor que 15 kW en todos los periodos, así que la vivienda no paga reactiva. La batería solo bajaría un poco la corriente de su derivación individual y sus pérdidas (unos vatios), y la potencia contratada se controla con el contador sobre la potencia activa, así que tampoco permitiría contratar menos. Además, la ITC-BT-25 no prevé ese circuito y la batería habría que instalarla, con su protección y su descarga, por una empresa instaladora. Es dinero tirado.
</details>

<details class="ej" markdown="1">
<summary>3. El CPD de una oficina tiene un SAI trifásico que alimenta 30 kW de servidores. El fabricante del SAI da, para su rectificador de entrada, un factor de potencia de 0,99 y una distorsión de corriente del 3 %. El de un SAI más barato, con rectificador de diodos, da 0,7 y un 35 % de distorsión, con predominio del 5.º y el 7.º. ¿Qué cambia para la instalación entre uno y otro? ¿Lleva más corriente el neutro?</summary>

```python
p_sai = 30e3
for nombre, fp in (("rectificador activo", 0.99), ("rectificador de diodos", 0.7)):
    print(f"{nombre}: {p_sai / (math.sqrt(3) * 400 * fp):.1f} A por fase")
```

```text
rectificador activo: 43.7 A por fase
rectificador de diodos: 61.9 A por fase
```

Con el rectificador de diodos, la línea del SAI lleva un 42 % más de corriente para la misma potencia: más sección, un automático mayor y más pérdidas. Sus armónicos 5.º y 7.º son de secuencia inversa y directa: se cancelan en el neutro, así que el neutro no lleva más corriente (un rectificador trifásico sin neutro no tiene tercer armónico). Lo que hacen es calentar el transformador y distorsionar la tensión del cuadro, y pueden resonar con una batería de condensadores de la misma barra, que tendría que ir desintonizada. El problema del neutro aparece aguas abajo, en las regletas monofásicas de los servidores, cuyas fuentes tienen PFC casi todas hoy; si no lo tuvieran, sería el caso de la Avería.
</details>
