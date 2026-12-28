# El diferencial por dentro

Un interruptor diferencial de 40 A y 30 mA deja pasar sin inmutarse 40 A por cada uno de sus polos y, sin embargo, se dispara si entre la corriente que sale y la que vuelve faltan 30 mA: una parte en mil trescientas. No mide la corriente de la fase ni la del neutro; mide **su diferencia**, y lo hace sin electrónica, con un núcleo magnético, un bobinado y un imán. El capítulo 10 explicó por qué esos 30 mA salvan vidas y el 11, por qué en un esquema TT es el único aparato que protege contra los contactos indirectos. Este capítulo lo abre.

Vas a ver cómo un transformador toroidal suma corrientes, qué hace el relé polarizado, para qué sirve el botón de prueba, por qué un diferencial de tipo AC puede quedarse ciego ante la corriente de un cargador o de un inversor y qué añaden los tipos A, F y B, cómo funcionan los selectivos y por qué un diferencial que «salta solo» casi nunca está averiado. Es también el capítulo en el que más se nota la reforma del Reglamento en tramitación, que quiere retirar los de tipo AC.

## Sumar corrientes con un transformador

Por la primera ley de Kirchhoff, si un circuito monofásico no tiene fugas, la corriente que sale por la fase vuelve entera por el neutro: `iF + iN = 0` en cada instante, contando como positivas las que se alejan del cuadro. Si una parte se va a tierra (por el cuerpo de una persona, por un aislamiento húmedo, por un condensador de filtro), la suma deja de ser cero, y esa suma es la **corriente diferencial residual** IΔ. En un circuito trifásico vale lo mismo con cuatro conductores: la suma de las tres fases y el neutro.

El diferencial hace esa suma con un **transformador toroidal**: un anillo de material magnético por cuyo centro pasan todos los conductores activos del circuito, la fase y el neutro. Cada conductor es un devanado primario de una sola vuelta. El campo que crea la fase en el núcleo y el que crea el neutro, que lleva la corriente en sentido contrario, se anulan; el flujo del núcleo es proporcional a la suma de los amperios-vuelta, es decir, a IΔ. La carga, por grande que sea, no magnetiza el núcleo; solo lo hace la fuga. Es el mismo principio que el capítulo 9 de *Máquinas eléctricas y accionamientos* usa para el transformador de intensidad, con una diferencia: aquí el primario no es un conductor, sino una suma de conductores.

![Esquema interior de un interruptor diferencial. Arriba, los bornes de entrada L y N. Los dos conductores bajan por los contactos principales, dos interruptores accionados a la vez por el mecanismo de disparo, y atraviesan juntos un núcleo toroidal dibujado como un anillo. A un lado del anillo hay un devanado secundario de muchas espiras, cuyos extremos van al relé polarizado, una caja con un imán permanente que retiene una armadura contra un muelle. Una línea discontinua une el relé con el mecanismo que abre los contactos. El circuito de prueba une la fase, debajo del toroide, con el neutro, encima del toroide, a través de una resistencia y del pulsador T: al pulsarlo, una corriente pasa por fuera del toroide por uno solo de los conductores. Abajo, los bornes de salida hacia los circuitos.](figures/12-rcd-internals.svg "Dentro de un diferencial: toroide que suma la fase y el neutro, secundario, relé polarizado, mecanismo y circuito de prueba")

Alrededor del núcleo hay un **devanado secundario** de muchas espiras. Mientras IΔ es cero, el flujo no varía y el secundario no da tensión. Cuando aparece una fuga alterna, el flujo varía con ella e induce en el secundario una tensión y, si se cierra, una corriente, que es la que dispara el aparato. La energía disponible es diminuta: la que pueden dar 30 mA en un primario de una vuelta. Por eso el núcleo es de un material de permeabilidad muy alta (aleaciones de níquel o materiales nanocristalinos) y por eso el aparato que la recibe tiene que ser muy sensible.

## El relé polarizado

Esa corriente del secundario no mueve directamente los contactos; libera un **relé polarizado**. La guía técnica de diferenciales de ABB lo describe así: un imán permanente mantiene pegada una armadura contra la fuerza de un muelle, y el flujo que crea la corriente del secundario se **opone** al del imán. Cuando la fuga es suficiente, el flujo neto ya no sujeta la armadura, el muelle la arranca y golpea el mecanismo, que abre los contactos de todos los polos con la energía almacenada al rearmar la palanca. La corriente del secundario solo tiene que *quitar* sujeción, no hacer la fuerza; por eso basta tan poca energía.

Dos detalles de esa construcción se notan en el uso. El primero: el flujo del secundario solo se opone al del imán en un semiciclo; en el otro lo refuerza. El disparo ocurre en el semiciclo «bueno», y ABB da tiempos de actuación de 20 a 120 ms con la corriente asignada. El segundo: el relé toma la energía **de la propia fuga**, no de la red. Es un diferencial **independiente de la tensión**: funciona aunque se haya cortado el neutro o la tensión esté hundida, que es justo cuando una carcasa puede seguir en tensión sin que nada funcione en la casa. Hay diferenciales electrónicos, que amplifican la señal del secundario con un circuito alimentado por la red (dependientes de la tensión), pero, según la misma guía, las partes de la norma internacional que los cubren (IEC 61008-2-2 e IEC 61009-2-2) no se adoptaron como normas europeas: los diferenciales de uso doméstico que se venden en Europa son, en general, independientes de la tensión.

### El botón de prueba

El pulsador «T» cierra un circuito que une la fase, en un lado del toroide, con el neutro, en el otro, a través de una resistencia. La corriente de prueba atraviesa el núcleo por un solo conductor, así que para el toroide es una fuga, y el aparato tiene que disparar. La prueba recorre la cadena entera: toroide, secundario, relé, mecanismo y contactos. Los fabricantes recomiendan pulsarlo periódicamente (ABB lo dice en su guía; cada fabricante fija la periodicidad en las instrucciones del aparato) y, si no dispara o no se rearma, llamar a una empresa instaladora. Es la única comprobación que corresponde al usuario; medir su corriente y su tiempo de disparo es parte de las verificaciones del capítulo 25.

Lo que el botón **no** comprueba es la toma de tierra: el circuito de prueba no pasa por ella. Un diferencial que dispara al pulsar T puede estar protegiendo una instalación cuyas masas no llegan a tierra, como la lavadora del capítulo 10.

## Qué se le exige: sensibilidad y tiempo

La GUÍA-BT-24 recoge lo que piden las normas de producto (UNE-EN 61008-1 para los diferenciales sin protección contra sobreintensidades, UNE-EN 61009-1 para los que la llevan incorporada, UNE-EN 62423 para los tipos F y B y UNE-EN 60947-2 para los industriales):

- **Sensibilidades normalizadas** IΔn: 10, 30, 100, 300, 500 mA y 1 A (y más en los industriales).
- **Umbral de disparo**: entre 0,5 IΔn e IΔn. Uno de 30 mA dispara en algún punto entre 15 y 30 mA.
- **Tiempo máximo de corte** de uno de tipo general, según su norma de producto: 0,3 s con IΔn, 0,15 s con 2 IΔn y 0,04 s con 5 IΔn. Al verificar la instalación, la GUÍA-BT-ANEXO 4 es más exigente con IΔn y pide menos de 200 ms (capítulo 25).

La guía de ABB añade la tabla de los **selectivos** (tipo S), que llevan un retardo intencionado: con IΔn, cortan entre 0,13 y 0,5 s; con 2 IΔn, entre 0,06 y 0,2 s; con 5 IΔn, entre 0,05 y 0,15 s. Los números mínimos son tan importantes como los máximos: garantizan que el selectivo **no** dispare antes de que lo haga un diferencial general aguas abajo, que como mucho tarda 0,04 s con una fuga grande.

## Tipos AC, A, F y B: qué forma de onda ven

Todo lo anterior supone una fuga senoidal de 50 Hz. Pero la corriente que se escapa a tierra tiene la forma de la corriente del aparato que falla, y los aparatos modernos casi nunca consumen una senoide: rectifican, recortan, conmutan a decenas de kilohercios. La GUÍA-BT-24 clasifica los diferenciales por lo que garantizan:

- **Tipo AC**: corrientes diferenciales alternas senoidales.
- **Tipo A**: además, corrientes **continuas pulsantes** (media onda rectificada, o una senoide recortada por un control de fase), también con una continua alisada superpuesta de hasta **6 mA**.
- **Tipo F**: además de lo del A, corrientes **compuestas** de varias frecuencias, las de un convertidor electrónico alimentado entre fase y neutro (el variador de una lavadora, de una bomba de calor), y pulsantes con hasta **10 mA** de continua alisada.
- **Tipo B**: además de lo del F, senoides de hasta **1000 Hz**, alternas sobre una continua alisada, las rectificadas de dos o más fases y **la continua alisada pura**, de cualquier polaridad.

La guía de ABB da los márgenes de disparo de cada caso: con una senoide, entre 0,5 y 1 IΔn para todos los tipos; con continua pulsante, entre 0,35 y 1,4 IΔn (A, F y B); con continua alisada, entre 0,5 y 2 IΔn (solo B); y para el B, a 1000 Hz, hasta 14 IΔn, porque a esa frecuencia el cuerpo es menos sensible (capítulo 10).

![Cuatro gráficas de corriente diferencial frente al tiempo durante dos periodos de 50 Hz, una encima de otra. La primera, una senoide: la detectan los tipos AC, A, F y B. La segunda, media onda rectificada, positiva en un semiciclo y nula en el otro: la detectan A, F y B, pero no AC. La tercera, la misma media onda montada sobre una continua de 6 mA: A, F y B. La cuarta, una continua alisada, una recta horizontal: solo la detecta el tipo B.](figures/12-residual-waveforms.svg "Formas de la corriente diferencial y los tipos de diferencial que garantizan detectarlas")

### Por qué la continua ciega a un diferencial de tipo AC

El toroide es un transformador, y un transformador solo transmite **variaciones** de flujo. Con una fuga senoidal, el flujo recorre el ciclo de histéresis del núcleo de un extremo al otro y la variación es máxima. Con una media onda rectificada, la corriente solo va en un sentido: el flujo sube en un semiciclo y, en el otro, en vez de bajar hasta el extremo opuesto, vuelve solo hasta el magnetismo remanente del núcleo. En los materiales de alta permeabilidad, que tienen un ciclo muy «cuadrado», ese recorrido es mucho menor, y la tensión del secundario puede no bastar para soltar el relé. Los de tipo A usan núcleos de otro material, con poca remanencia, que transmiten igual los dos casos.

La continua alisada es peor: no induce nada, porque no varía, pero **desplaza el punto de trabajo** del núcleo hacia la saturación, donde la permeabilidad se desploma. Una fuga alterna que llegue después encuentra un núcleo que ya casi no se magnetiza más, y el diferencial puede no ver ni una fuga senoidal que normalmente detectaría. Por eso la norma limita la continua alisada que tienen que soportar el A (6 mA) y el F (10 mA): por encima, ni ellos garantizan el disparo. Solo el tipo B, que mide la continua con un sensor activo (y por eso necesita alimentación), la detecta como fuga.

¿De dónde salen esas corrientes en una casa? La GUÍA-BT-24 (anexo IV, tomado de la UNE-HD 60364-5-53) relaciona circuitos y tipos: un control de fase (un regulador de luz) da una fuga que ven todos los tipos; un rectificador monofásico o un puente de dos pulsos sin filtro, una continua pulsante que piden A, F o B; un rectificador monofásico **con condensador de filtro** (la entrada de casi todas las fuentes conmutadas), un puente entre fases o uno trifásico de seis pulsos, una continua alisada que solo ve el B. Un fallo de aislamiento **detrás** del rectificador de un cargador de coche, de un inversor fotovoltaico sin transformador o de un variador trifásico puede llevar a tierra continua alisada. Por eso la ITC-BT-52 pide diferenciales de clase A en la recarga del vehículo eléctrico, y la protección frente a la continua de un fallo en el propio equipo de recarga se discute en el capítulo 23; el capítulo 22 discute la del inversor.

### La reforma: adiós al tipo AC

El REBT vigente no prohíbe los de tipo AC en viviendas: la ITC-BT-24 (3.5) solo pide clase A «cuando se prevea que las corrientes diferenciales puedan ser no senoidales». La reforma en tramitación, notificada a la Comisión Europea como TRIS 2025/0417/ES, va más lejos: según la ficha de la notificación, su disposición transitoria séptima da **dos años para dejar de instalar diferenciales de tipo AC**, y el borrador que el Ministerio sometió a participación pública (versión de julio de 2023) pedía en la ITC-BT-17 que los diferenciales del cuadro fueran «al menos del tipo A». A fecha de este libro (diciembre de 2026) el real decreto no está publicado en el BOE, así que es un borrador y lo que acabe diciendo puede cambiar. Para la vivienda de referencia, este libro elige diferenciales de tipo A, que es lo que la reforma da por hecho.

## Diferenciales en serie: los selectivos

La ITC-BT-25 permite varios diferenciales en serie siempre que todos los circuitos queden protegidos por uno de 30 mA como máximo, y la ITC-BT-24 admite diferenciales temporizados (tipo S) aguas arriba de los generales, con un tiempo de funcionamiento de 1 s como mucho en los TT. La idea es la misma que la del relé de cabecera de un alimentador (capítulo 17 de *Sistemas eléctricos de potencia*): que ante una fuga en un circuito dispare solo su diferencial y no el de cabecera, que dejaría sin luz a toda la instalación.

Para que eso ocurra hacen falta dos condiciones, que el borrador de la reforma escribe así: que el tiempo de no actuación del de arriba sea mayor que el tiempo total de corte del de abajo (un tipo S de 300 mA no dispara antes de 0,13 s con su IΔn; uno general de 30 mA corta en 40 ms con una fuga grande), y que la sensibilidad del de arriba sea al menos el triple de la del de abajo, para que una fuga que no alcanza a disparar el de abajo tampoco dispare el de arriba. El capítulo 17 lo trata con el resto de la selectividad.

## Disparos intempestivos: las fugas que no son defectos

La queja más frecuente sobre un diferencial es que «salta solo». Casi nunca está averiado: está sumando corrientes que se van a tierra sin que haya ningún defecto, y la GUÍA-BT-24 (anexo III) les dedica un apartado entero. Son de tres clases:

- **Permanentes**: la conductancia de los aislamientos, las capacidades de los cables respecto a tierra y, sobre todo, los **condensadores de filtro** de los aparatos electrónicos. Las fuentes conmutadas llevan condensadores Y entre la fase o el neutro y la tierra para devolver las interferencias de alta frecuencia (capítulo 27 de *Electrónica de potencia*), y por ellos pasa siempre una pequeña corriente de 50 Hz.
- **Temporales**: al conectar circuitos con mucha capacidad a tierra, o por desequilibrios de tensión durante un cortocircuito en otra parte de la red.
- **Transitorias**: sobretensiones de maniobra y de rayo, que los protectores contra sobretensiones derivan a tierra (capítulo 18).

Un condensador Y de 4,7 nF (un valor de ejemplo) entre la fase y la tierra deja pasar `2π · 50 · 4,7 nF · 230 V`:

```python
import math

def fuga_condensador_ma(c_faradios, u=230, f=50):
    return 2 * math.pi * f * c_faradios * u * 1000

print(round(fuga_condensador_ma(4.7e-9), 2))  # => 0.34
```

Un tercio de miliamperio. Uno solo no molesta, pero se suman: todos los aparatos de los circuitos de un mismo diferencial, en la misma fase, suman sus fugas. La guía da valores típicos por aparato: de 0,5 a 2 mA para equipos informáticos, de 0,5 a 0,75 mA para electrodomésticos pequeños (menos de 1000 W), de 1 a 3,5 mA para los grandes y **hasta 2 mA por kilovatio** para la climatización. Y fija el criterio: la fuga acumulada aguas abajo de un diferencial no debería pasar del **30 % de IΔn**, 9 mA para uno de 30 mA (en el texto principal, la misma guía pide algo menos estricto, que no pase de IΔn/2). La razón es el margen: un diferencial de 30 mA puede disparar con solo 15 mA, y una fuga permanente de 12 mA deja apenas 3 mA para cualquier transitorio.

## Con el ordenador

### El toroide en ngspice

Tres bobinas acopladas modelan el toroide: la fase y el neutro, de una vuelta cada una, y el secundario, de 600 vueltas, cerrado sobre la bobina del relé, representada por una resistencia de 1 kΩ. Con una inductancia por vuelta al cuadrado de 10 µH (un núcleo de alta permeabilidad; son valores de ejemplo, no de un aparato concreto), las de una vuelta tienen 10 µH y el secundario, `10 µH · 600² = 3,6 H`. El neutro se declara al revés (del nudo 0 hacia la carga) para que su corriente, que vuelve, cree el flujo contrario al de la fase. Una carga de 23 Ω (10 A) y una fuga a tierra de 7,67 kΩ (30 mA), que `alter` desconecta en el primer análisis:

```spice
Toroide de un diferencial: la carga no magnetiza, la fuga si
VRED f 0 ac 230
LFASE f a 10u
RCARGA a b 23
LNEUTRO 0 b 10u
RFUGA a 0 7.667k
LSEC s 0 3.6
RRELE s 0 1k
K1 LFASE LNEUTRO 0.999
K2 LFASE LSEC 0.999
K3 LNEUTRO LSEC 0.999
.control
alter RFUGA 1e12
ac lin 1 50 50
let vs_carga = mag(v(s))
let i_carga = mag(i(VRED))
print i_carga  $ => 10,0 A
print vs_carga  $ => 0 V ±0,001
alter RFUGA 7.667k
ac lin 1 50 50
let vs_fuga = mag(v(s))
print vs_fuga  $ => 37,4 mV
.endc
.end
```

Con 10 A de carga y sin fuga, el secundario no da nada (décimas de nanovoltio, el redondeo de la simulación): los amperios-vuelta de la fase y del neutro se anulan. Con la fuga de 30 mA da 37 mV, toda la señal de la que dispone el relé. La cifra se entiende con el transformador ideal: 30 mA en una vuelta son 50 µA en 600 vueltas, que se reparten entre la resistencia del relé y la propia inductancia del secundario (1131 Ω a 50 Hz). Y se ve por qué hace falta un relé que se suelte, no uno que empuje: 37 mV sobre 1 kΩ son poco más de un microvatio.

### El balance de fugas de la vivienda

La vivienda de referencia reparte sus diez circuitos entre dos diferenciales de 30 mA (capítulo 4): ID1 con C1 a C5 e ID2 con C6 a C10. Con los aparatos previstos y los márgenes de la GUÍA-BT-24 (el alumbrado LED se toma sin fuga, porque sus drivers suelen ser de clase II, sin conductor de protección), el balance pesimista y el optimista quedan así:

```python
# (aparato, fuga mínima, fuga máxima) en mA, con los márgenes de la GUÍA-BT-24, anexo III
INFORMATICA, PEQUENO, GRANDE = (0.5, 2.0), (0.5, 0.75), (1.0, 3.5)
CLIMA_POR_KW = 2.0                                        # mA/kW, «hasta»
ID1 = {"C2": [PEQUENO, PEQUENO, INFORMATICA],             # frigorífico, televisión, router
       "C3": [GRANDE, GRANDE],                            # horno y placa
       "C4": [GRANDE, GRANDE],                            # lavadora y lavavajillas
       "C5": [GRANDE, PEQUENO]}                           # microondas y cafetera
ID2 = {"C7": [INFORMATICA, INFORMATICA, PEQUENO],         # dos ordenadores e impresora
       "C8": [(0.0, CLIMA_POR_KW * 2.6)],                 # bomba de calor, 2,6 kW
       "C9": [(0.0, CLIMA_POR_KW * 2.2)],                 # aire acondicionado, 2,2 kW
       "C10": [GRANDE]}                                   # secadora


def balance(diferencial):
    aparatos = [a for circuito in diferencial.values() for a in circuito]
    return sum(a[0] for a in aparatos), sum(a[1] for a in aparatos)


LIMITE_MA = 0.3 * 30
for nombre, id_ in (("ID1", ID1), ("ID2", ID2)):
    minimo, maximo = balance(id_)
    print(nombre, round(minimo, 1), "a", round(maximo, 1), "mA; límite", LIMITE_MA)
print(balance(ID1))  # => (7.0, 21.75)
print(tuple(round(x, 2) for x in balance(ID2)))  # => (2.5, 17.85)
```

En el caso favorable, los dos diferenciales están por debajo de los 9 mA; en el pesimista, los dos rondan el doble (21,8 y 17,9 mA). El reparto de la vivienda cumple el mínimo de la ITC-BT-25 (un diferencial por cada cinco circuitos), pero la GUÍA-BT-24 aconseja dar diferencial propio a los circuitos con aparatos de mucha fuga (lavadora, lavavajillas, horno, climatización) y repartir así la instalación «en partes lo suficientemente pequeñas». Es una decisión de proyecto que cuesta poco al hacerla y mucho cuando la usuaria ya está harta de bajar al cuadro. El capítulo 27, al cerrar la memoria técnica de la vivienda, es donde se toma; el 26 vuelve sobre los disparos intempestivos como caso de diagnóstico.

## Avería

En la vivienda de referencia, el diferencial ID1 salta de vez en cuando, siempre en el mismo momento: cuando la lavadora empieza a centrifugar, si a la vez están funcionando el lavavajillas y el horno. La empresa instaladora mide con una pinza de fugas (una pinza amperimétrica de mucha sensibilidad que abraza fase y neutro a la vez, como el toroide) la corriente diferencial permanente de cada circuito con todo en marcha: C2, 2,1 mA; C3, 4,2 mA; C4, 5,5 mA; C5, 0,8 mA. Comprueba el diferencial en el cuadro con su equipo: dispara a 21 mA y en 18 ms. ¿Está averiado el diferencial? ¿Y la lavadora?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Ninguno de los dos. El diferencial dispara a 21 mA, dentro de su margen de 15 a 30 mA, y en 18 ms, muy por debajo de los 300 ms que tiene como máximo: funciona bien. Lo que pasa es que su margen está casi consumido por fugas que no son defectos:

```python
fugas = {"C2": 2.1, "C3": 4.2, "C4": 5.5, "C5": 0.8}
permanente = sum(fugas.values())
print(round(permanente, 1))  # => 12.6
print(round(permanente / 30 * 100))  # => 42
print(round(21 - permanente, 1))  # => 8.4
```

Hay 12,6 mA de fuga permanente, el 42 % de IΔn, por encima del 30 % que aconseja la GUÍA-BT-24, y solo 8,4 mA de margen hasta el umbral real de este aparato. Al arrancar el centrifugado, el variador del motor de la lavadora y su filtro añaden una fuga de alta frecuencia y un transitorio que llenan ese margen. Ningún aparato tiene un defecto de aislamiento; el problema es de reparto. La solución, que decide y ejecuta una empresa instaladora, es la que da la propia guía: separar los circuitos de mucha fuga (C3 y C4) en otro diferencial, o dar a la lavadora uno propio, y elegirlo de tipo F o de alta inmunidad, que está pensado para los convertidores alimentados entre fase y neutro y para los transitorios. Lo que no se hace es poner uno de 300 mA «para que no salte»: dejaría la instalación sin protección contra contactos directos y en contra de la ITC-BT-25.
</details>

## Resumen

- El diferencial suma las corrientes de todos los conductores activos con un transformador toroidal: la carga no magnetiza el núcleo, la fuga sí. Un secundario de muchas espiras recoge la señal.
- El relé polarizado aprovecha esa señal mínima para soltar una armadura que sujeta un imán; el muelle y el mecanismo hacen la fuerza. Es independiente de la tensión: toma la energía de la fuga y funciona con el neutro cortado.
- El botón de prueba crea una fuga artificial que recorre toda la cadena, pero no comprueba la toma de tierra.
- Dispara entre 0,5 IΔn e IΔn y corta en 0,3, 0,15 o 0,04 s con 1, 2 o 5 IΔn; los selectivos (S) tienen tiempos mínimos de no actuación para ser selectivos con los generales.
- Tipo AC: solo senoides. A: también continua pulsante, con hasta 6 mA de continua alisada. F: también corrientes compuestas de convertidores entre fase y neutro, con hasta 10 mA. B: también hasta 1 kHz y continua alisada. La continua alisada desplaza el núcleo hacia la saturación y ciega a los que no son B.
- La reforma del REBT en tramitación (TRIS 2025/0417/ES) prevé dejar de instalar los de tipo AC; a diciembre de 2026 es un borrador.
- Los disparos intempestivos vienen de la suma de fugas permanentes (condensadores Y, climatización, informática), temporales y transitorias. La GUÍA-BT-24 pide al elegir el diferencial que la fuga en funcionamiento normal quede por debajo de IΔn/2 y, para evitar disparos intempestivos, aconseja (anexo III) no pasar del 30 % de IΔn y repartir los circuitos de mucha fuga.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un diferencial no ve una corriente que entra por una mano desde la fase y sale por la otra hacia el neutro, y sí ve la misma corriente si sale por los pies hacia el suelo?</summary>

Porque lo que mide es la suma de las corrientes de los conductores que atraviesan su toroide. Si la persona está entre fase y neutro, la corriente sale por la fase y vuelve por el neutro, los dos dentro del toroide: la suma es cero, igual que con una bombilla, y para el diferencial la persona es una carga. Si la corriente sale por los pies al suelo, vuelve a la fuente por la tierra y RB, por fuera del toroide: falta en el neutro y la suma es la corriente de la persona. Por eso el diferencial protege de los contactos entre una parte activa y tierra (directos o indirectos), pero no de los contactos entre dos conductores activos sin paso a tierra, de los que solo protegen el aislamiento y las envolventes.
</details>

<details class="ej" markdown="1">
<summary>2. Un taller tiene 40 ordenadores alimentados desde un único circuito protegido por un diferencial de 30 mA, repartidos por igual entre las tres fases de una línea trifásica. Cada ordenador tiene una fuga de 1,5 mA. ¿Cuánta corriente diferencial ve el diferencial? ¿Y si todos estuvieran en la misma fase?</summary>

La fuga de un condensador Y va adelantada 90° respecto a la tensión de su fase, el mismo ángulo en las tres, así que las fugas de fases distintas se suman como fasores desfasados 120° entre sí. Con un reparto de 14, 13 y 13 ordenadores:

```python
import cmath

fuga = 1.5
por_fase = (14, 13, 13)
suma = sum(n * fuga * cmath.exp(1j * 2 * math.pi * k / 3) for k, n in enumerate(por_fase))
print(round(abs(suma), 1))  # => 1.5
print(40 * fuga)  # => 60.0
```

Con el reparto trifásico, las fugas casi se anulan: el diferencial ve 1,5 mA, la de un solo ordenador, el que descompensa el reparto. Con todos en la misma fase vería 60 mA, el doble de su sensibilidad: saltaría nada más encenderlos. Es lo que dice la GUÍA-BT-24: las fugas de la misma fase se suman; las de fases equilibradas tienden a anularse. Con una salvedad, que la guía también anota: las fugas de alta frecuencia de los convertidores no están sincronizadas entre fases y no se anulan.
</details>

<details class="ej" markdown="1">
<summary>3. En la memoria técnica de una vivienda con placas solares y un punto de recarga, un asistente de IA ha escrito: «Todos los diferenciales serán de tipo AC, 30 mA, por ser los más habituales y económicos». ¿Qué objetarías?</summary>

Tres cosas. La primera, técnica: el inversor y el cargador tienen etapas de rectificación y de continua; un defecto detrás de ellas puede llevar a tierra continua pulsante o alisada, que un tipo AC no garantiza detectar y que, si es alisada, puede incluso cegarlo ante otras fugas. La ITC-BT-52 pide para la recarga, como mínimo, clase A, y el capítulo 23 explica qué se hace con la continua alisada; el capítulo 22 discute el diferencial del inversor. La segunda: la ITC-BT-24 ya pide clase A cuando se prevean corrientes diferenciales no senoidales, que es el caso. La tercera, de futuro: la reforma en tramitación prevé dejar de instalar los de tipo AC; aunque a diciembre de 2026 sea un borrador, proyectar hoy una instalación nueva con un tipo que el reglamento va a retirar no tiene sentido. Lo razonable es tipo A en los circuitos generales y lo que pidan la ITC-BT-52, el capítulo 23 y el fabricante del inversor en los suyos.
</details>
