# Baterías

Hasta aquí, la energía salía de una fuente de laboratorio que da la tensión que le pidas y la corriente que haga falta. Una batería no es eso: su tensión depende de cuánta carga le queda, de la corriente que le pides, de la temperatura y de su edad; tiene una resistencia interna que la calienta por dentro; y guarda tanta energía química en tan poco sitio que, si se suelta de golpe, quema. Casi todo lo que se enchufa a la red acaba, tarde o temprano, pasando por una batería, y casi todos los fallos raros de un aparato portátil («se apaga al encender la pantalla», «dice 30 % y se muere») salen de no entender cómo se comporta una celda.

Este capítulo mira por dentro las tres químicas que te vas a encontrar en la mesa: **NiMH** (las pilas recargables AA), **ion de litio** (las 18650 de los portátiles y las de los móviles) y **LiFePO4** (fosfato de hierro y litio, la del proyecto final). Al terminar sabrás leer sus curvas de descarga, medir su resistencia interna, construir un **modelo eléctrico** de una celda en Python y en ngspice que se usará en los dos capítulos siguientes y en el proyecto final, qué hace el chip de protección que llevan dentro las celdas «protegidas» y por qué una batería de litio se puede incendiar. La energía y los miliamperios-hora están en el capítulo 4 de *Circuitos*, y la fuente con resistencia interna (Thévenin) en su capítulo 10.

## Qué hay dentro de una celda

Una **celda** tiene dos electrodos sumergidos en un electrolito, separados por una lámina porosa (el **separador**) que deja pasar iones pero no electrones. Cada electrodo es un material que puede ceder o aceptar iones a cierta energía; la diferencia entre las dos energías es la **tensión** de la celda, y la fija la química, no el tamaño. Al descargar, los iones cruzan por dentro del electrolito y los electrones, que no pueden cruzar el separador, dan la vuelta por fuera: por tu circuito. Al cargar, una fuente externa empuja los dos flujos al revés.

En una celda de litio, los iones de litio se guardan entre las capas de grafito del negativo cuando está cargada y viajan al positivo (un óxido metálico o un fosfato) al descargar. La química del positivo da el nombre a la familia: **NCA** y **NMC** (níquel, cobalto y aluminio o manganeso) en las celdas de alta energía, como la Panasonic NCR18650B; **LFP** (LiFePO4) en las de alta seguridad y vida larga, como la A123 ANR26650M1-B. En una NiMH, lo que viaja son protones entre un hidróxido de níquel y una aleación que absorbe hidrógeno.

Tres números describen una celda:

- La **tensión nominal**: la media durante una descarga normal. 1,2 V para NiMH, 3,6–3,7 V para ion de litio, 3,2–3,3 V para LFP.
- La **capacidad**, en amperios-hora: la carga que da desde llena hasta su tensión de corte, a una corriente dada.
- La **corriente** relativa, en múltiplos de la capacidad: **1C** es la corriente que la vaciaría en una hora (2,5 A para una celda de 2,5 Ah), 0,5C la mitad, 2C el doble. Las hojas de datos dan casi todo en C porque así se comparan celdas de tamaños distintos.

Con los datos de las hojas de tres celdas concretas: la Eneloop BK-3MCC (Panasonic, NiMH AA: 1,2 V, 1900 mAh mínimos, unos 27 g), la NCR18650B (Panasonic, ion de litio: 3,6 V, 3350 mAh típicos, 48,5 g como máximo) y la ANR26650M1-B (A123, LFP: 3,3 V, 2,5 Ah nominales, 76 g):

```python
celdas = {
    "eneloop": (1.2, 1.9, 0.027),     # tensión nominal (V), capacidad (Ah), masa (kg)
    "ncr18650b": (3.6, 3.35, 0.0485),
    "a123": (3.3, 2.5, 0.076),
}

def energia(nombre):
    v, ah, kg = celdas[nombre]
    return round(v * ah, 2), round(v * ah / kg)    # Wh y Wh/kg

print(energia("eneloop"))  # => (2.28, 84)
print(energia("ncr18650b"))  # => (12.06, 249)
print(energia("a123"))  # => (8.25, 109)
```

La 18650 de ion de litio guarda el triple de energía por kilo que la Eneloop; su hoja dice 243 Wh/kg (la cuenta da algo más porque usa la masa máxima y la capacidad típica). La LFP guarda menos de la mitad que la NCR por kilo, pero su hoja promete otra cosa: 50 A de descarga continua y 120 A durante 10 s, más de mil ciclos completos a 20 A, y 2,5 A de carga normal (1C) o 10 A hasta el 80 % en 12 minutos. La NCR18650B pide cargar a 0,5C como mucho y a 0,25C por debajo de 10 °C. Cada química es un compromiso distinto entre energía, potencia, vida y seguridad.

## Tres químicas, tres curvas

La **tensión en circuito abierto** (OCV, de *open-circuit voltage*) es la que tiene la celda en reposo, sin corriente y después de esperar a que se asiente. Depende del **estado de carga** (SoC, *state of charge*, de 0 a 1) y su forma es la firma de cada química:

- **NiMH**: llena, unos 1,4 V en vacío; al empezar a descargar cae enseguida a una meseta en torno a 1,2 V y, al final, se desploma. Según el manual de Energizer sobre NiMH, el corte habitual son 0,9 V por celda (el 75 % de los 1,2 V nominales), y conviene no pasar de ahí porque en una batería de varias celdas la más débil puede acabar **invertida**, con el otro electrodo descargándose y generando hidrógeno.
- **Ion de litio** (NCA o NMC): baja de forma continua, de 4,2 V llena a unos 3,3 V casi vacía, y se desploma al final. La pendiente es una suerte: la tensión dice bastante bien cuánto queda. La hoja de la NCR18650B carga a 4,20 V y hace sus curvas de descarga hasta 2,50 V.
- **LFP**: una meseta **casi plana** entre 3,2 y 3,35 V durante la mayor parte de la descarga, con subidas y bajadas bruscas en los extremos. A123 carga a 3,6 V y sus curvas de descarga llegan a 2,0 V.

![Gráfica de la tensión en circuito abierto frente al estado de carga, de 0 a 100 %, de las tres químicas del modelo del libro. La curva del ion de litio sube de 2,5 V vacía a 3,3 V en el primer 5 % y luego de forma continua hasta 4,2 V llena. La de LiFePO4 sube de 2,5 V a 3,15 V en el primer 10 %, queda casi plana entre 3,2 y 3,35 V hasta el 90 % y se empina en el último 5 % hasta 3,6 V. La de NiMH, mucho más abajo, sube de 1,0 V a 1,2 V en el primer 10 %, se mantiene entre 1,2 y 1,35 V y llega a 1,42 V llena.](figures/23-ocv-curves.svg "Tensión en vacío frente a estado de carga en el modelo del libro: la pendiente del ion de litio frente a la meseta del LiFePO4")

Las curvas de la figura son las del **modelo del libro**, con una forma típica de cada química; no están medidas en esas celdas concretas, cuyas hojas de datos dan curvas con corriente, no en vacío. En la LFP, el modelo pone el 100 % en 3,6 V, la tensión final de carga, para que un cargador CC/CV termine donde debe (capítulo 24); una LFP real, al reposar después de cargarla, baja hacia 3,4 V en unos minutos, una relajación lenta que este modelo sencillo no tiene. Sirven para entender las consecuencias, y la más importante es esta: en una LFP, la tensión casi no dice nada del estado de carga en la zona central.

```python
SOC = [0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1]
OCV = {
    "nimh": [1.00, 1.15, 1.20, 1.23, 1.25, 1.26, 1.27, 1.28, 1.29, 1.31, 1.34, 1.37, 1.42],
    "liion": [2.50, 3.30, 3.45, 3.55, 3.62, 3.68, 3.74, 3.82, 3.90, 3.98, 4.07, 4.12, 4.20],
    "lfp": [2.50, 3.00, 3.15, 3.22, 3.26, 3.28, 3.29, 3.30, 3.31, 3.32, 3.34, 3.37, 3.60],
}

def ocv(quimica, soc):
    """Interpola la tabla: la tensión en vacío para un estado de carga entre 0 y 1."""
    tabla = OCV[quimica]
    soc = min(max(soc, 0.0), 1.0)
    for i in range(len(SOC) - 1):
        if soc <= SOC[i + 1]:
            t = (soc - SOC[i]) / (SOC[i + 1] - SOC[i])
            return tabla[i] + t * (tabla[i + 1] - tabla[i])
    return tabla[-1]

def milivoltios_entre(quimica, a, b):
    return round((ocv(quimica, b) - ocv(quimica, a)) * 1000)

print(milivoltios_entre("liion", 0.3, 0.7))  # => 280
print(milivoltios_entre("lfp", 0.3, 0.7))  # => 50
```

Entre el 30 % y el 70 %, la celda de ion de litio sube 280 mV y la LFP 50 mV. Con el ADC de 10 bits del ATmega y 5 V de referencia, un escalón son 4,9 mV: en la LFP, 10 escalones para el 40 % de la batería, y basta la caída en la resistencia interna con una corriente de un amperio para equivocarse en un 20 %. Por eso los indicadores de batería de LFP (y los buenos de cualquier química) no miden tensión: **cuentan carga**, integrando la corriente que entra y sale (*coulomb counting*), y usan la tensión solo para recalibrarse en los extremos, donde la curva se empina. Es la razón de que el indicador de algunos aparatos salte del 30 % al 0 %: confían en la tensión en una zona donde casi no se mueve.

## La resistencia interna

Si cargas una celda, su tensión en bornes baja. La primera razón es la de cualquier fuente real (capítulo 10 de *Circuitos*): una **resistencia interna** en serie, la de los electrodos, las conexiones y el electrolito. Las hojas la dan medida con alterna a 1 kHz: unos 25 mΩ para la Eneloop descargada (según su hoja) y 6 mΩ típicos para la ANR26650M1-B. El manual de Energizer da menos de 50 mΩ para una NiMH AA nueva y cargada, medida con pulsos. La hoja de la NCR18650B no la da.

La resistencia interna tiene tres consecuencias que vas a ver en la mesa: la tensión cae con la corriente, la celda se calienta por dentro con `I²·R`, y la potencia máxima que puede dar tiene un techo.

```python
def bajo_carga(v_vacio, r_interna, i):
    """Tensión en bornes y calor dentro de la celda."""
    return round(v_vacio - i * r_interna, 3), round(i**2 * r_interna, 2)

print(bajo_carga(1.25, 0.025, 2.0))  # => (1.2, 0.1)
print(bajo_carga(3.29, 0.006, 50))  # => (2.99, 15.0)
print(bajo_carga(3.29, 0.006, 120))  # => (2.57, 86.4)
```

Una AA a 2 A pierde solo 50 mV, porque 25 mΩ es poco para esa corriente. La A123 a sus 50 A continuos disipa 15 W dentro de un cilindro de 76 g: por eso las baterías de herramientas llevan sensores de temperatura y por eso las celdas de potencia tienen resistencias de milésimas de ohmio. El tercer número, 86 W durante los 10 s del pulso máximo, es la razón de que el pulso tenga límite de tiempo: la celda tiene masa térmica (capítulo 2) y la aguanta unos segundos, no minutos.

El valor a 1 kHz **subestima** la caída en continua. Si mides una celda con un escalón de corriente, la tensión baja de golpe (esa es la parte óhmica, la de 1 kHz) y luego sigue bajando despacio durante segundos o minutos. Esa segunda parte es la **polarización**: la reacción química no sigue al instante a la corriente, los iones tardan en difundirse por los electrodos y se forma un gradiente de concentración que se comporta como una resistencia en paralelo con un condensador muy grande. Cuando quitas la carga, la tensión sube de golpe lo mismo que bajó de golpe y luego se recupera despacio: la «pila que revive» si la dejas descansar.

Hay más: la resistencia sube con el frío (la química se frena; en invierno el móvil se apaga con un 20 %), con la edad (una celda vieja tiene la misma capacidad en vacío pero cae más con carga) y hacia los extremos del estado de carga.

## Un modelo eléctrico de la celda

Todo lo anterior cabe en un circuito pequeño, el **modelo de Thévenin de primer orden** que usan los gestores de baterías: una fuente de tensión que depende del estado de carga, `OCV(SoC)`, una resistencia en serie `R0` (la óhmica) y una red `R1` en paralelo con `C1` (la polarización, con su constante de tiempo `τ = R1·C1`). El estado de carga es la integral de la corriente dividida por la capacidad.

![Esquema eléctrico del modelo de una celda. Entre el borne negativo n y el nudo a hay una fuente de tensión controlada OCV(SoC), con el positivo hacia a. De a sale la red de polarización, R1 en paralelo con C1, hasta el nudo b; de b, la resistencia R0 llega al borne positivo p. Una nota indica que el estado de carga SoC es la integral de la corriente dividida por la capacidad, y que la tensión en bornes es OCV menos la caída en R0 menos la tensión en la red R1 C1.](figures/23-cell-model.svg "El modelo de primer orden: OCV según el estado de carga, R0 y una red R1 C1")

Los parámetros del libro para las tres químicas son **ilustrativos**: del orden de las hojas de datos (R0 cerca del valor a 1 kHz) y con una constante de tiempo de 30 s, pero no ajustados a medidas de esas celdas. Ajustar un modelo de verdad se hace con pulsos de corriente a varios estados de carga y temperaturas, como harás a pequeña escala en la mesa. El modelo en Python, con un paso de Euler (capítulo 17 de *Circuitos*):

```python
class Celda:
    def __init__(self, quimica, cap_ah, r0, r1, c1, soc=1.0):
        self.quimica, self.cap = quimica, cap_ah * 3600   # capacidad en culombios
        self.r0, self.r1, self.c1 = r0, r1, c1
        self.soc, self.v1 = soc, 0.0                      # v1: tensión de la red R1 C1

    def paso(self, i, dt):
        """Avanza dt segundos con corriente i (positiva = descarga) y da la tensión en bornes."""
        self.soc -= i * dt / self.cap
        self.v1 += dt * (i - self.v1 / self.r1) / self.c1
        return ocv(self.quimica, self.soc) - i * self.r0 - self.v1

def lfp(soc=1.0):
    return Celda("lfp", 2.5, r0=0.008, r1=0.006, c1=5000, soc=soc)

def liion(soc=1.0):
    return Celda("liion", 3.35, r0=0.035, r1=0.025, c1=1200, soc=soc)

def nimh(soc=1.0):
    return Celda("nimh", 1.9, r0=0.025, r1=0.020, c1=1500, soc=soc)
```

La prueba que define el modelo es un **pulso**: la celda LFP al 50 %, 10 A durante 10 s y 60 s de descanso.

```python
def pulso(celda, i, t_pulso, t_reposo, dt=0.01):
    v0 = celda.paso(0, dt)
    v_inst = celda.paso(i, dt)                  # justo al empezar el pulso
    for _ in range(round(t_pulso / dt) - 1):
        v_fin = celda.paso(i, dt)
    v_suelta = celda.paso(0, dt)                # justo al quitarlo
    for _ in range(round(t_reposo / dt) - 1):
        v_rep = celda.paso(0, dt)
    return [round(v * 1000) for v in (v0, v_inst, v_fin, v_suelta, v_rep)]

print(pulso(lfp(0.5), 10, 10, 60))  # => [3290, 3210, 3192, 3272, 3287]
```

Al empezar el pulso, la tensión cae 80 mV de golpe: `10 A · 8 mΩ`, la R0. Durante los 10 s cae otros 18 mV, que es la red R1 C1 cargándose hacia `10 A · 6 mΩ = 60 mV` con su τ de 30 s (en 10 s llega al 28 %) más lo poco que baja la OCV por los 28 mAh gastados. Al quitar la carga sube 80 mV de golpe (la misma R0) y luego se recupera despacio. De una medida así se sacan los parámetros: el salto instantáneo da R0, la curva lenta da R1 y τ.

El mismo modelo en ngspice es un subcircuito. El estado de carga es la tensión de un condensador de `capacidad · 3600` faradios que integra la corriente (1 V = llena), y la OCV una fuente `B` con la función `pwl` de ngspice, que interpola una tabla. Lo usarán los capítulos 24 y 28:

```spice
Pulso de 10 A en la celda LFP del modelo del libro
.subckt CELDA p n params: cap=2.5 soc0=1 r0=8m r1=6m c1=5k
* El estado de carga es la tension de Csoc (1 V = llena); i(Vs) > 0 al cargar.
Vs p c 0
Csoc soc 0 {cap*3600} IC={soc0}
Bsoc 0 soc I=i(Vs)
Rfuga soc 0 1e12
Bocv a n V=pwl(v(soc), 0,2.50, 0.05,3.00, 0.1,3.15, 0.2,3.22, 0.3,3.26, 0.4,3.28,
+ 0.5,3.29, 0.6,3.30, 0.7,3.31, 0.8,3.32, 0.9,3.34, 0.95,3.37, 1,3.60)
R0 c b {r0}
R1 b a {r1}
C1 b a {c1}
.ends CELDA
X1 bat 0 CELDA soc0=0.5
Icarga bat 0 pwl(0 0 1 0 1.001 10 11 10 11.001 0)
.control
tran 10m 71 uic
meas tran vinst find v(bat) at=1.01
meas tran vfin find v(bat) at=11
meas tran vrep find v(bat) at=71
print vinst  $ => 3,210 V
print vfin  $ => 3,192 V
print vrep  $ => 3,287 V
.endc
.end
```

Los dos modelos coinciden al milivoltio. El de ngspice tiene una ventaja: puedes ponerle delante cualquier circuito, un cargador o un convertidor, y ver la batería reaccionar.

## La corriente cambia la capacidad

La capacidad de la hoja es a una corriente concreta (0,5C para la A123, 0,2C para la Eneloop de la tabla de su hoja, con 380 mA). Con más corriente, la celda llega antes a la tensión de corte aunque le quede carga dentro: la caída en las resistencias adelanta el corte. Con el modelo de ion de litio, descargando hasta 2,5 V:

```python
def descargar(celda, i, v_corte, dt=1.0):
    """Ah entregados hasta que la tensión en bornes baja de v_corte."""
    t = 0.0
    while celda.paso(i, dt) > v_corte and celda.soc > -0.05:
        t += dt
    return round(i * t / 3600, 2)

print(descargar(liion(), 0.67, 2.5))  # => 3.34
print(descargar(liion(), 3.35, 2.5))  # => 3.31
print(descargar(liion(), 3.35, 3.0))  # => 3.2
```

Con un corte de 2,5 V, el modelo da casi toda la capacidad a 0,2C y a 1C (3,34 y 3,31 Ah): la caída de 0,2 V a 1C es poca frente a la bajada brusca del final. Con un corte más alto, 3,0 V (el de muchos aparatos, porque su regulador necesita margen), la misma celda a 1C se queda en 3,20 Ah: la resistencia interna se come casi un 5 %. Las curvas reales de la NCR18650B muestran el mismo efecto y otro que el modelo no tiene: con frío, la resistencia se multiplica y la capacidad útil cae mucho más. Un modelo serio hace R0, R1 y la OCV funciones de la temperatura.

## El chip de protección

Una celda de litio fuera de sus límites se estropea, y a veces de forma peligrosa: por encima de su tensión máxima, el positivo se degrada y el electrolito se descompone; muy descargada, el cobre del negativo empieza a disolverse; con demasiada corriente se calienta. Por eso toda batería de litio de un producto lleva un **circuito de protección** (la parte más básica de un BMS, *battery management system*), y las celdas sueltas que se venden «protegidas» lo llevan en una plaquita soldada en el polo negativo.

El clásico para una celda de ion de litio es el DW01A, con dos MOSFET de canal N en serie con el negativo, uno para cortar la descarga y otro para cortar la carga (en serie y enfrentados, para que sus diodos internos no dejen pasar corriente en el sentido que se quiere cortar). Según su hoja de datos (Fortune Semiconductor, versión DW01A-G):

| Protección | Umbral | Se recupera en |
|---|---|---|
| Sobrecarga | 4,30 V ± 50 mV | 4,10 V |
| Sobredescarga | 2,40 V ± 100 mV | 3,0 V |
| Sobrecorriente | 150 mV ± 30 mV entre los MOSFET y el negativo | al quitar la carga |

![Esquema de bloques de la protección de una celda de litio. La celda tiene su positivo unido directamente al terminal positivo del paquete, P+. Su negativo, B−, va al terminal negativo del paquete, P−, a través de dos MOSFET de canal N en serie y enfrentados: el de descarga, cuya puerta gobierna la salida OD del chip de protección, y el de carga, cuya puerta gobierna la salida OC. El chip mide la tensión de la celda entre B+ y B− y, con su entrada CS, la caída en los dos MOSFET para detectar la sobrecorriente.](figures/23-protection.svg "La protección de una celda: un chip que vigila la tensión y la corriente y dos MOSFET que cortan la carga o la descarga")

La sobrecorriente se detecta sin resistencia de medida: el chip mide la caída en los propios MOSFET. Con dos MOSFET de unos 25 mΩ en serie, 150 mV son unos 3 A, y el umbral real depende de la `R_DS(on)` de los MOSFET que haya elegido el fabricante del módulo y de su temperatura (capítulo 3): es una protección contra cortocircuitos y averías, no un limitador de precisión.

Fíjate en el umbral de sobrecarga: **4,30 V**, por encima de los 4,20 V de carga. El chip es la **última línea**: el que limita la tensión es el cargador (capítulo 24), y la protección solo salta si el cargador falla. Con la sobredescarga pasa lo mismo: 2,40 V es tarde para la salud de la celda; el aparato debería apagarse antes, por su cuenta. Y estos umbrales son para ion de litio: en una LFP, que se carga a 3,6 V, un chip que corta a 4,30 V no protege de nada. Las celdas LFP necesitan chips con sus propios umbrales o, como en el proyecto del capítulo 28, que el microcontrolador vigile.

## Por qué se incendian

Una celda de ion de litio guarda su energía en dos materiales reactivos separados por una lámina de plástico de unas micras empapada en un disolvente orgánico inflamable. Mientras el separador aísla y la temperatura es razonable, no pasa nada. El peligro es la **fuga térmica** (*thermal runaway*): algo calienta la celda; por encima de cierta temperatura empiezan reacciones que desprenden calor por sí mismas (la capa protectora del negativo se descompone, el electrolito reacciona con los electrodos); ese calor acelera las reacciones, que dan más calor. Si el separador se funde, los electrodos se tocan y toda la energía almacenada se libera en segundos; en los positivos de óxido metálico, además, se libera oxígeno, así que el fuego no necesita aire. Una celda en fuga térmica calienta a sus vecinas y el fallo se propaga por la batería.

Lo que lo dispara, casi siempre:

- **Cortocircuito externo**: una celda suelta en un bolsillo con monedas, un cable pelado. La resistencia interna se lleva toda la energía. Es lo que protege el chip de la sección anterior, y la razón de que las celdas sueltas viajen con tapas.
- **Sobrecarga**: un cargador sin control o mal configurado (un cargador de ion de litio a 4,2 V sobre una LFP no; al revés sí, y ese error se comete).
- **Cargar con frío**: por debajo de unos grados, el litio no entra en el grafito a tiempo y se deposita como metal sobre el negativo (*lithium plating*). Esos depósitos crecen en forma de agujas (dendritas) que pueden atravesar el separador. Es la razón de que la NCR18650B limite la carga a 0 °C–45 °C y a 0,25C por debajo de 10 °C.
- **Daño mecánico**: un golpe, una abolladura, una celda pinchada, o una hinchada (el gas de la descomposición del electrolito la deforma por dentro).
- **Defectos de fabricación**: una partícula metálica que acaba atravesando el separador tras cientos de ciclos. Es el origen de las retiradas masivas de móviles y portátiles, y no se puede evitar desde fuera; se mitiga con celdas de fabricantes serios.

El LiFePO4 es más seguro por química: su positivo es un fosfato muy estable que no libera oxígeno con facilidad, y la fuga térmica empieza a una temperatura más alta y es menos violenta. Más seguro no es inofensivo: el electrolito es igual de inflamable y un cortocircuito de una A123, que puede dar 120 A, funde cables. La NiMH no tiene fuga térmica de ese tipo, pero en sobrecarga desprende hidrógeno y oxígeno (el manual de Energizer pide que el compartimento de las pilas no sea hermético) y en cortocircuito da corrientes capaces de quemar.

Las normas de este libro para las baterías, que son las del capítulo 1 aplicadas a la química:

- Celdas de litio **siempre protegidas** o, en el proyecto, con protección en el circuito y un fusible junto al polo positivo.
- **Nunca** cortocircuitar una celda, ni «para ver si tiene chispa». Para saber si una celda está viva, se mide su tensión en vacío y, con una carga adecuada, su caída.
- **Nunca** cargar litio sin un cargador hecho para esa química y esa tensión, ni dejarlo cargando sin vigilancia, ni sobre algo inflamable. Una bandeja metálica o una superficie de cerámica en la mesa no cuesta nada.
- Una celda hinchada, golpeada, con el envoltorio roto o que se calienta sola no se prueba ni se carga: se tapa, se aparta y se lleva a un punto limpio.
- Las celdas no se sueldan directamente (el calor daña el interior): se usan portapilas o celdas con lengüetas.

## En la mesa

Vas a medir la resistencia interna de una pila NiMH AA, la química más benigna, con el método del pulso. Necesitas una Eneloop (o cualquier NiMH AA) **cargada** y en reposo de una hora, una resistencia de 2,2 Ω y 5 W (se calienta: no la toques durante la prueba), un pulsador o un interruptor y el multímetro. Mide la tensión **en los bornes de la propia pila** con puntas aparte (medida a cuatro hilos): si mides en el portapilas, la resistencia de sus muelles se suma a la de la pila y puede ser mayor que ella.

1. Anota la tensión en vacío.
2. Cierra el circuito con la resistencia y lee la tensión en cuanto se estabilice la lectura del multímetro (en un segundo o dos) y otra vez a los 10 s.
3. Abre el circuito y lee la tensión al instante y al cabo de un minuto.

Lo que dice el modelo del libro para una NiMH con R0 = 25 mΩ al 90 % de carga:

```python
def prueba_mesa(celda, r_carga, t_on, t_off, dt=0.01):
    v0 = celda.paso(0, dt)
    i = v0 / (r_carga + celda.r0)                     # primera aproximación
    v_on = []
    for _ in range(round(t_on / dt)):
        v = celda.paso(i, dt)
        i = v / r_carga                               # la corriente sigue a la tensión
        v_on.append(v)
    v_off = celda.paso(0, dt)
    for _ in range(round(t_off / dt)):
        v_fin = celda.paso(0, dt)
    return [round(x * 1000) for x in (v0, v_on[100], v_on[-1], v_off, v_fin)], round(i, 3)

print(prueba_mesa(nimh(0.9), 2.2, 10, 60))  # => ([1340, 1325, 1321, 1336, 1339], 0.601)
```

Unos 600 mA, una caída inmediata de unos 15 mV y otros 4 mV en los 10 s siguientes. La R0 sale de la caída al soltar, que es la más limpia: `ΔV / I`. Espera valores de 20 a 50 mΩ en una pila nueva (25 mΩ a 1 kHz según la hoja de la Eneloop; menos de 50 mΩ según el manual de Energizer), y más en una vieja. La resolución de tu multímetro manda: con milivoltios enteros, la medida tiene un error de un 10 % o más. Una pila buena y una agotada pueden tener la misma tensión en vacío; la resistencia interna las distingue.

## Avería

Una linterna con cuatro NiMH AA en serie da poca luz y se apaga a los diez minutos, con pilas recién cargadas en un cargador que las carga de cuatro en cuatro. Mides cada pila, primero en vacío y luego con la linterna encendida, que consume 1 A:

| Pila | En vacío | Con 1 A |
|---|---|---|
| 1 | 1,38 V | 1,33 V |
| 2 | 1,37 V | 1,32 V |
| 3 | 1,38 V | 1,32 V |
| 4 | 1,30 V | 0,55 V |

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La resistencia interna de cada pila es la caída dividida por la corriente:

```python
vacio = [1.38, 1.37, 1.38, 1.30]
carga = [1.33, 1.32, 1.32, 0.55]
print([round((a - b) / 1.0 * 1000) for a, b in zip(vacio, carga)])  # => [50, 50, 60, 750]
```

Las tres primeras tienen unos 50 mΩ, lo razonable con sus contactos; la cuarta, 750 mΩ: quince veces más. Está **degradada** (vieja, o descargada a fondo y invertida alguna vez), y su tensión en vacío, solo un poco más baja, no lo delataba. En serie, la corriente es la misma para las cuatro, y la mala pierde 0,75 V que se convierten en calor dentro de ella; cuando se agote antes que las demás, las otras tres seguirán empujando corriente a través de ella y la **invertirán**, que es lo que el manual de Energizer pide evitar porque genera gas y la daña para siempre.

El cargador de cuatro en cuatro (en serie) no lo ve: carga las cuatro con la misma corriente y no sabe que una no admite carga. La solución es sacar la pila mala y, en el futuro, cargar con un cargador que trate cada pila por separado. Es el mismo problema que en una batería de litio de varias celdas en serie, y la razón del balanceo del capítulo 24.
</details>

## Resumen

- La tensión de una celda la fija su química: 1,2 V NiMH, 3,6–3,7 V ion de litio, 3,2–3,3 V LFP. La capacidad (Ah) es carga; la energía (Wh) es capacidad por tensión. La corriente se expresa en C, múltiplos de la capacidad.
- Cada química tiene su curva de tensión en vacío: el ion de litio baja de forma continua (de 4,2 a unos 3,3 V antes del desplome final), la LFP es casi plana en el centro (difícil saber la carga por la tensión) y la NiMH tiene una meseta en torno a 1,2 V.
- La resistencia interna tiene una parte instantánea (la de 1 kHz de las hojas) y una de polarización que tarda segundos. Hace caer la tensión, calienta la celda y adelanta el corte a corrientes altas.
- El modelo de primer orden (OCV según el estado de carga, R0 y una red R1 C1, con el estado de carga integrando la corriente) reproduce los pulsos y las descargas; el del libro existe en Python y como subcircuito de ngspice.
- Las baterías de litio llevan un chip de protección con MOSFET en el negativo que corta en sobrecarga, sobredescarga y sobrecorriente; es la última línea, no el control normal, y sus umbrales dependen de la química.
- La fuga térmica es una reacción que se alimenta de su propio calor; la disparan el cortocircuito, la sobrecarga, la carga en frío, los golpes y los defectos internos. El LFP es más estable, no inofensivo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un fabricante anuncia una batería externa de «20000 mAh» que solo carga tu móvil tres veces, aunque la batería del móvil es de 5000 mAh. ¿Miente?</summary>

No necesariamente: los mAh de la batería externa son de sus celdas de ion de litio, a 3,6–3,7 V, mientras que el móvil se carga por USB a 5 V o más, a través de un convertidor elevador, y la batería del móvil vuelve a estar a unos 3,8 V después de otro convertidor. Lo que se conserva es la energía, no la carga:

```python
wh_banco = 20.0 * 3.7               # 74 Wh en las celdas
wh_movil = 5.0 * 3.85               # 19,25 Wh en el móvil
rendimiento = 0.85 * 0.90           # elevador del banco y cargador del móvil (supuestos)
print(round(wh_banco * rendimiento / wh_movil, 1))  # => 2.9
```

Con rendimientos razonables de los dos convertidores, salen unas tres cargas. La comparación honesta es en vatios-hora; los mAh solo se comparan entre baterías de la misma tensión (capítulo 4 de *Circuitos*).
</details>

<details class="ej" markdown="1">
<summary>2. Con el modelo LFP del capítulo, ¿cuánto marcaría un indicador que estima la carga por la tensión, si la celda está al 50 % y da 5 A?</summary>

Con 5 A, la tensión en bornes baja `5 · (R0 + R1)` una vez asentada la polarización, unos 70 mV. El indicador busca en la tabla de tensión en vacío qué estado de carga tiene esa tensión:

```python
celda = lfp(0.5)
for _ in range(1200):                 # 2 minutos a 5 A, con dt = 0,1 s
    v = celda.paso(5, 0.1)
def soc_por_tension(v):
    s = 0.0
    while ocv("lfp", s) < v:
        s += 0.001
    return round(s, 2)
print(round(celda.soc, 2), round(v, 3), soc_por_tension(v))  # => 0.43 3.214 0.19
```

Le quedaba el 43 % y el indicador diría el 19 %: la caída en la resistencia interna, de unos 70 mV, equivale a casi un 25 % de la carga en la meseta de la LFP. Al quitar la carga, el indicador volvería a subir. Por eso con LFP se cuenta carga y la tensión solo se usa en reposo y cerca de los extremos.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero quiere alimentar un proyecto con una celda 18650 de ion de litio «sin protección, que es más barata», con su propio regulador. ¿Qué le preguntas antes de aceptar?</summary>

Tres cosas, una por cada protección que esa celda no tiene. **Sobredescarga**: ¿qué apaga el circuito cuando la celda baja de unos 3,0 V? Un regulador lineal o un ATmega siguen consumiendo hasta vaciarla del todo, y una celda dejada a cero se estropea y no debe volver a cargarse. **Sobrecorriente**: ¿qué pasa si un cable se pela o un condensador falla en cortocircuito? Sin protección, solo la resistencia interna y la de los cables limitan la corriente, decenas de amperios en una 18650. Un fusible junto al positivo es lo mínimo. **Sobrecarga**: ¿cómo se carga? Si la respuesta no es un cargador CC/CV a 4,20 V para una celda (capítulo 24), no.

Si las tres respuestas son buenas, puede funcionar: el propio circuito hace de protección. Pero la protección de la celda existe para cuando el resto falla, y una plaquita con un DW01A y dos MOSFET cuesta menos que el riesgo de no tenerla.
</details>
