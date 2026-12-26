# Proyecto de mesa: tolerancias de un circuito real

En el capítulo 6 todo pasaba dentro del ordenador: miles de circuitos con piezas sorteadas, histogramas y porcentajes de placas fuera de especificación. En este proyecto vas a comprobar si esas predicciones valen para algo con piezas de verdad. Montarás **cinco copias** de la misma etapa sencilla, un amplificador no inversor de ganancia 2 con un MCP6002 seguido de un filtro RC, con resistencias del 5 % y condensadores del 10 %; medirás en cada copia la ganancia en continua y el tiempo de subida, y compararás lo medido con tres predicciones de exigencia creciente: el Monte Carlo con las tolerancias de la hoja de datos, el Monte Carlo con la distribución de **tu** bolsa de resistencias, y el cálculo copia a copia con los valores que mediste de cada pieza.

La pregunta de fondo es cómo se compara un histograma simulado de miles de circuitos con cinco medidas. Con cinco muestras no se puede «ver» una distribución, pero sí se puede decir si son **compatibles** con ella, y detectar la copia que no lo es. Repasa el capítulo 6 entero (tolerancias, peor caso, Monte Carlo en Python y en ngspice), el capítulo 2 (estimar con pocos datos), el amplificador no inversor del capítulo 16 de *Electrónica analógica*, el circuito RC del capítulo 14 de *Circuitos* y el uso del osciloscopio del capítulo 20 de *Circuitos*.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el objetivo es que sepas decidir, con tus propios números, si una diferencia entre lo medido y lo simulado es una avería, un error de medida o simplemente lo que da el azar con cinco copias. Escribe primero tus predicciones y solo después mide: si ajustas el modelo mirando las medidas, la comparación ya no prueba nada.

    **Seguridad**: todo va a 5 V del USB o de una fuente de laboratorio con el límite de corriente en unos 50 mA. No hay nada caliente ni peligroso; lo único que puede romperse es el operacional si lo conectas al revés (la fuente con límite lo evita).

## Lo que necesitas

- **Las veinte resistencias de 10 kΩ al 5 %** que mediste en la sección «En la mesa» del capítulo 6, con su valor apuntado y etiquetadas. Si no lo hiciste, hazlo ahora: es la etapa 1. Usarás quince (R1, R2 y R3 de cada copia).
- **Cinco condensadores de 100 nF ±10 %** de película de poliéster (los «MKT», marcados con 104K o 0,1 K), de la misma bolsa. Si tu multímetro mide capacidad, mide cada uno y apúntalo; si no, los usarás con su tolerancia.
- **Tres MCP6002** (dos operacionales por chip: usarás cinco de los seis), con un condensador de 100 nF de desacoplo entre VDD y VSS junto a cada chip.
- Una placa de prototipos grande o dos, y cable rígido. Las cinco copias pueden estar montadas a la vez, una al lado de otra, o una detrás de otra si cambias las piezas con cuidado.
- **Dos resistencias más** para dar 1 V de entrada en continua desde los 5 V: 39 kΩ arriba y 10 kΩ abajo dan 1,02 V; el valor exacto da igual, porque medirás la entrada.
- Instrumentos: **multímetro**, **generador de funciones** y **osciloscopio** de dos canales (los de *Circuitos*). Apunta la precisión de tu multímetro en la escala de 2 V o 20 V en continua (algo como «±(0,5 % + 2 dígitos)») y la de la base de tiempos de tu osciloscopio.

![Esquema eléctrico de una copia de la etapa. La entrada ent, punto de prueba TP1, va a la entrada no inversora (+) del operacional X1, la mitad de un MCP6002 alimentado a 5 V. La salida de X1 es el punto TP2; de ella baja una resistencia R2 de 10 kΩ al 5 % hasta un nudo que vuelve a la entrada inversora (−), y de ese nudo baja R1, de 10 kΩ al 5 %, a masa. De TP2 sale también, hacia la derecha, R3 de 10 kΩ al 5 % hasta la salida sal, punto TP3, y de sal baja C1, de 100 nF al 10 %, a masa.](figures/11-tolerance-stage.svg "Una copia de la etapa: ganancia 1 + R2/R1 = 2 y un filtro RC con τ = R3·C1 = 1 ms")

La etapa es deliberadamente simple: tiene dos resultados que dependen de cuatro piezas pasivas y del operacional, y los dos se miden con los instrumentos de siempre. La ganancia en continua es G = 1 + R2/R1, con sensibilidad +0,5 a R2 y −0,5 a R1 (como el divisor del capítulo 6, pero al revés); el operacional entra solo con su tensión de offset. El filtro tiene una constante de tiempo τ = R3·C1, con sensibilidad 1 a cada una de las dos piezas, y su tiempo de subida del 10 al 90 % es τ·ln 9 ≈ 2,2·τ.

## Las medidas esperadas

Las predicciones se escriben **antes** de medir. Primero, los valores nominales y el peor caso, con las tolerancias de las piezas y la tensión de offset del MCP6002, que su hoja de datos de Microchip (DS20001733L, la misma que citan los capítulos 26 y 27 de *Analógica*) limita a ±4,5 mV como máximo. La ganancia que vas a medir es la tensión de salida entre la de entrada, así que el offset entra como un error relativo de V_OS/V_ent:

```python
import math
import random
import statistics


def etapa(r1, r2, r3, c1, vos=0.0, vin=1.0):
    """Ganancia medida como V(sal)/V(ent), tiempo de subida del 10 al 90 % y frecuencia de corte."""
    ganancia = (1 + r2 / r1) * (vin + vos) / vin
    tau = r3 * c1
    return ganancia, tau * math.log(9), 1 / (2 * math.pi * tau)


g, tr, fc = etapa(10e3, 10e3, 10e3, 100e-9)
print(round(g, 3), round(1000 * tr, 3), round(fc, 1))  # => 2.0 2.197 159.2

g_min = etapa(10.5e3, 9.5e3, 10e3, 100e-9, vos=-4.5e-3)[0]
g_max = etapa(9.5e3, 10.5e3, 10e3, 100e-9, vos=4.5e-3)[0]
tr_min = etapa(10e3, 10e3, 9.5e3, 90e-9)[1]
tr_max = etapa(10e3, 10e3, 10.5e3, 110e-9)[1]
print(round(g_min, 3), round(g_max, 3))  # => 1.896 2.115
print(round(1000 * tr_min, 3), round(1000 * tr_max, 3))  # => 1.879 2.538
```

Con el peor caso, la ganancia puede ir de 1,896 a 2,115 (−5,2 % a +5,8 %) y el tiempo de subida de 1,88 a 2,54 ms (−14,5 % a +15,5 %). Ninguna copia correcta puede salirse de ahí. Ahora el Monte Carlo en ngspice con el circuito completo y el macromodelo del MCP6002 de *Analógica*: resistencias uniformes en ±5 %, el condensador uniforme en ±10 % y el offset uniforme en ±4,5 mV, metido como una fuente de tensión en serie con la entrada no inversora porque el macromodelo no lo tiene. El bloque `modelos.lib` es el mismo, byte a byte, que el de *Analógica*:

```spice
* archivo: modelos.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DZ5V1 D(IS=1n N=1.8 RS=1 CJO=200p VJ=0.75 M=0.33 BV=5.1 IBV=5m NBV=1.5)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
.model MBS170 NMOS(LEVEL=1 VTO=2.1 KP=0.07 LAMBDA=0.01 RD=0.1 RS=0.1 CGSO=200n CGDO=40n CBD=20p)
.model DCLAMP D(IS=1e-15 N=0.01)
* Operacional genérico: entradas inp inn, alimentación vcc vee, salida out.
.subckt OPAMP inp inn vcc vee out params: avol=100k gbw=1meg sr=0.5meg fp2=2meg vos=0 ib=0
+ rin=10meg rout=50 vhi=0.05 vlo=0.05 iq=0.5m
.param cc=1n gm={6.283185307*gbw*cc} imax={sr*cc} ro1={avol/gm}
Rin inp inn {rin}
Iinp inp 0 {ib}
Iinn inn 0 {ib}
Iq vcc vee {iq}
Bmid mid 0 V=(v(vcc)+v(vee))/2
Bg mid n1 I={imax}*tanh({gm}*(v(inp)-v(inn)+{vos})/{imax})
C1 n1 mid {cc}
R1 n1 mid {ro1}
Bhi rh 0 V=v(vcc)-{vhi}
Blo rl 0 V=v(vee)+{vlo}
Dh n1 rh DCLAMP
Dl rl n1 DCLAMP
E2 n2a 0 n1 0 1
R2 n2a n2 1k
C2 n2 0 {1/(6.283185307*1k*fp2)}
Eo no 0 n2 0 1
Ro no out {rout}
.ends OPAMP
* Valores típicos de las hojas de datos (un amplificador del encapsulado doble).
.subckt LM358 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=3m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

```spice
Monte Carlo de la etapa: resistencias al 5 %, condensador al 10 %, offset de ±4,5 mV
.include modelos.lib
Vcc vcc 0 5
Vin in 0 dc 1 ac 1
Vos in p dc 0
X1 p n vcc 0 o MCP6002
R1 n 0 10k
R2 o n 10k
R3 o f 10k
C1 f 0 100n
.control
set rndseed=11
let const.g = vector(500)
let const.fc = vector(500)
let const.k = 0
dowhile const.k < 500
  alter R1 = 10k*(1 + 0.05*sunif(0))
  alter R2 = 10k*(1 + 0.05*sunif(0))
  alter R3 = 10k*(1 + 0.05*sunif(0))
  alter C1 = 100n*(1 + 0.10*sunif(0))
  alter Vos dc = 4.5m*sunif(0)
  op
  let const.g[const.k] = v(f)/v(in)
  ac dec 100 10 2k
  meas ac f3 when vdb(f)=vdb(f)[0]-3.0103
  let const.fc[const.k] = f3
  let const.k = const.k + 1
  destroy
end
setplot const
let g_media = mean(g)
let g_sigma = sqrt(mean((g - g_media)^2))
let fc_media = mean(fc)
let fc_sigma = sqrt(mean((fc - fc_media)^2))
print g_media  $ => 1,998 ±0,1 %
print g_sigma  $ => 0,0415 ±2 %
print fc_media  $ => 160,2 Hz ±0,2 %
print fc_sigma  $ => 9,88 Hz ±2 %
.endc
.end
```

La ganancia se mide en continua, en la salida del filtro (que en continua es la del operacional, porque C1 no deja pasar corriente), y el corte con un barrido de alterna. La media de la frecuencia de corte, 160,2 Hz, queda un poco por encima de los 159,2 nominales aunque las piezas estén centradas: f = 1/(2πRC) es una función convexa, y la media de 1/x es mayor que 1/media de x. Por eso conviene comparar tiempos de subida, que son proporcionales a R·C y no tienen ese sesgo.

El mismo Monte Carlo en Python, con 20 000 copias, da los percentiles del 2,5 % y el 97,5 % (la ventana donde debe caer el 95 % de las copias correctas) y comprueba el de ngspice:

```python
def montecarlo(n, semilla, tol_r=0.05, tol_c=0.10, vos=4.5e-3):
    azar = random.Random(semilla)

    def pieza(nominal, tol):
        return nominal * (1 + azar.uniform(-tol, tol))

    copias = []
    for _ in range(n):
        r1, r2, r3 = (pieza(10e3, tol_r) for _ in range(3))
        g, tr, _ = etapa(r1, r2, r3, pieza(100e-9, tol_c), vos=azar.uniform(-vos, vos))
        copias.append((g, 1000 * tr))
    return copias


def resumen(xs):
    xs = sorted(xs)
    n = len(xs)
    return (round(statistics.mean(xs), 3), round(statistics.pstdev(xs), 3),
            round(xs[n // 40], 3), round(xs[-(n // 40) - 1], 3))


copias = montecarlo(20_000, semilla=11)
print(resumen([g for g, _ in copias]))  # => (2.001, 0.041, 1.925, 2.081)
print(resumen([t for _, t in copias]))  # => (2.197, 0.143, 1.943, 2.465)
```

Media, desviación típica, percentil 2,5 y percentil 97,5. La ganancia de Python y la de ngspice coinciden (σ = 0,041 frente a 0,0415): el macromodelo no añade nada apreciable en continua, como cabía esperar de un operacional con 400 000 de ganancia en lazo abierto. La tabla de lo que esperas:

| Medida | Nominal | Peor caso | 95 % de las copias (Monte Carlo, hoja de datos) | Desviación típica |
|---|---|---|---|---|
| Ganancia en continua, V(TP3)/V(TP1) | 2,000 | 1,896 a 2,115 | 1,925 a 2,081 | 0,041 |
| Tiempo de subida del 10 al 90 % en TP3 | 2,197 ms | 1,879 a 2,538 ms | 1,943 a 2,465 ms | 0,143 ms |
| Frecuencia de corte (−3 dB) | 159,2 Hz | 137,8 a 186,1 Hz | — | 9,9 Hz |
| Amplitud en TP2 con la cuadrada de 0 a 1 V | 0 a 2,00 V | 0 a 1,90 / 2,12 V | — | — |

A esta tabla le faltan tus instrumentos. Si tu multímetro tiene un ±0,5 % de lectura en continua y mides con él la entrada y la salida, el cociente puede llevar un error de hasta un ±1 % por el instrumento (mucho menos si el error es de ganancia y el mismo en las dos escalas, porque se cancela en el cociente; la hoja de tu multímetro no te lo dirá). Y si lees el tiempo de subida con los cursores, la resolución de la pantalla suma lo suyo. Más adelante verás cómo meterlos en la comparación.

## Etapa 1: medir las piezas

Si ya mediste las veinte resistencias en el capítulo 6, comprueba solo tres al azar para confirmar que tus apuntes y tu multímetro siguen de acuerdo. Si no, mídelas ahora como allí: puntas en cortocircuito primero, sin tocar las patillas con los dedos, la misma escala para todas. Mide también los cinco condensadores si tu multímetro tiene escala de capacidad.

Con los valores medidos, calcula dos cosas: la distribución de tu lote (media y desviación típica del error relativo) y, sobre todo, **ninguna resistencia fuera de su 5 %**. Una pieza de 4,7 kΩ o de 100 kΩ en una bolsa de 10 kΩ pasa más a menudo de lo que parece, y es exactamente la avería que el Monte Carlo no puede predecir: no es tolerancia, es un error.

<details class="ej" markdown="1">
<summary>Pista: por qué medir las piezas antes de montarlas, si el objetivo es comparar con la estadística</summary>

Porque así tienes una tercera predicción, mucho más fina que las otras dos: con los valores reales de R1, R2 y R3 de cada copia, la ganancia y el τ de esa copia se calculan casi exactos, y lo único que queda sin conocer es el offset del operacional, el condensador (si no lo mediste) y el error de medida. Si una copia se aparta de su propia predicción, el problema está en el montaje o en la medida, no en las tolerancias. Es la misma lógica que el diagnóstico de la parte III de este libro: cuanto más sabes de antes, más pequeña es la diferencia que puedes detectar.
</details>

## Etapa 2: montar las cinco copias

Monta las cinco copias con piezas elegidas **al azar** de la bolsa (baraja las etiquetas, o tira un dado): si escoges tú, sin querer pondrás las «bonitas». Apunta qué R1, R2, R3 y C1 lleva cada copia. Cada MCP6002 lleva su 100 nF de desacoplo junto a las patillas de alimentación, y la mitad que no uses del tercer chip se conecta como seguidor con la entrada a masa, para que no se quede con las entradas al aire, donde puede oscilar o irse a un raíl sin control.

Antes de medir nada, alimenta con la fuente limitada a 50 mA: el consumo de los tres chips debe estar por debajo de 1 mA (unos 100 µA típicos por operacional, según la tabla del capítulo 17 de *Analógica*). Si la fuente se va al límite, hay algo al revés.

<details class="ej" markdown="1">
<summary>Pista: por qué importa elegir al azar</summary>

Porque el Monte Carlo supone que cada copia recibe piezas independientes y sorteadas. Si eliges, aunque sea mirando las bandas de color, introduces una correlación que no está en el modelo: por ejemplo, poner juntas las dos resistencias más parecidas como R1 y R2 hace que la ganancia salga casi exacta en esa copia, y tus cinco copias saldrían más concentradas de lo que predice la estadística. Es el mismo problema que las resistencias del mismo rollo del capítulo 6: la independencia es una suposición, y aquí la garantizas tú sorteando.
</details>

## Etapa 3: la ganancia en continua

Conecta la entrada de las cinco copias al divisor de 39 kΩ y 10 kΩ (las cinco entradas en paralelo: los MCP6002 no cargan, su corriente de entrada es de picoamperios). Mide con el multímetro, **en la misma escala**, la tensión de entrada en TP1 y la de salida en TP3 de cada copia, y calcula G = V(TP3)/V(TP1). Usa la misma escala para entrada y salida si tu multímetro lo permite (la de 20 V, por ejemplo): así el error de ganancia del propio instrumento se cancela en el cociente.

Espera unos segundos tras conectar: C1 tarda unos 5τ = 5 ms en cargarse, nada para un multímetro, pero si mides justo al conectar la entrada verás la carga.

<details class="ej" markdown="1">
<summary>Pista: la salida de una copia marca 4,97 V con la entrada a 1 V</summary>

El operacional está saturado contra el raíl de 5 V: la realimentación no está cerrada. Lo más probable es que R2 no llegue a la entrada inversora (un salto mal puesto en la placa, una patilla doblada) o que R1 esté conectada a 5 V en lugar de a masa. Sin realimentación, el operacional multiplica la diferencia entre sus entradas por cientos de miles y se va al raíl. Comprueba con el multímetro que la entrada inversora (patilla 2 o 6) está a la misma tensión que la no inversora: en un operacional con la realimentación bien cerrada, las dos entradas están a la misma tensión. Si difieren en voltios, el lazo está abierto.
</details>

## Etapa 4: el tiempo de subida

Quita el divisor y conecta el generador a las cinco entradas: onda cuadrada de 0 a 1 V (1 V pico a pico con 0,5 V de desviación de continua) y 50 Hz, para que cada semiperiodo, de 10 ms, dure unas 4,5 constantes de tiempo y la salida llegue a su valor final. Comprueba con el canal 1 del osciloscopio en TP1 que la cuadrada va de 0 a 1 V y no de −0,5 a +0,5 (el MCP6002 a 5 V no puede sacar tensiones negativas).

Con el canal 2 en TP3 de cada copia, mide el tiempo de subida del 10 al 90 %. Si tu osciloscopio tiene la medida automática *rise time*, úsala; si no, con los cursores: pon uno al 10 % (0,2 V si la salida va de 0 a 2 V) y otro al 90 % (1,8 V), en el flanco de subida, con la base de tiempos en 500 µs por división o menos para tener resolución.

<details class="ej" markdown="1">
<summary>Pista: la medida automática da 2,4 ms en una copia y 1,9 ms si la repites</summary>

Las medidas automáticas usan los niveles del 10 y el 90 % calculados sobre la parte alta y la baja de la señal que ven en la pantalla. Si la pantalla no muestra el flanco entero (o muestra varios), si el ruido es grande respecto a la señal o si el disparo es inestable, los niveles saltan. Muestra un solo flanco de subida que ocupe buena parte de la pantalla, dispara en el flanco de la entrada (canal 1) y activa el promediado si lo tienes: el ruido aleatorio baja y el flanco se queda quieto. Repite cada medida tres veces y apunta la media; la diferencia entre las tres te da una idea de la incertidumbre de tu lectura.
</details>

## Etapa 5: comparar con la estadística

Tienes ahora cinco ganancias y cinco tiempos de subida. Tres comparaciones, de más tosca a más fina.

**Uno: cada copia contra la ventana del 95 %.** Si las cinco son correctas, la probabilidad de que las cinco caigan dentro de su ventana del 95 % es 0,95⁵ ≈ 0,77. Que una se salga un poco no demuestra nada; que una se salga del **peor caso** demuestra que esa copia tiene algo que no es tolerancia.

**Dos: el conjunto contra la distribución.** La media de cinco copias tiene una desviación típica √5 veces menor que la de una copia, y la desviación típica de la muestra tiene su propia dispersión, grande con cinco datos. En lugar de buscar fórmulas, se simula: se sacan muchas veces cinco copias del Monte Carlo y se mira dónde caen su media y su desviación típica.

**Tres: cada copia contra su propia predicción**, calculada con las resistencias que mediste. La diferencia que queda tiene que caber en el offset del operacional, el condensador (si no lo mediste) y el error de tus instrumentos.

Este programa hace las tres cosas. Los datos que trae son **de muestra**, generados con semilla fija para que el código se pueda comprobar: las resistencias son las veinte de muestra del capítulo 6 (generadas igual), repartidas al azar entre las copias; los condensadores y los offsets, al azar dentro de sus tolerancias; y se añade un poco de ruido de medida (un 0,1 % en la ganancia y un 1 % en el tiempo de subida). Sustitúyelos por los tuyos:

```python
azar_lote = random.Random(2026)            # las veinte resistencias de muestra del capítulo 6
lote = [round(10_000 * (1 + azar_lote.gauss(0.004, 0.006))) for _ in range(20)]

azar_m = random.Random(1111)
elegidas = azar_m.sample(lote, 15)         # quince de la bolsa, al azar
piezas = [elegidas[3 * k:3 * k + 3] for k in range(5)]   # (R1, R2, R3) de cada copia
medidas = []                               # (G = V(TP3)/V(TP1), tiempo de subida en ms)
for r in piezas:
    c1 = 100e-9 * (1 + azar_m.uniform(-0.10, 0.10))
    g, tr, _ = etapa(*r, c1, vos=azar_m.uniform(-4.5e-3, 4.5e-3))
    medidas.append((round(g * (1 + azar_m.gauss(0, 0.001)), 3),
                    round(1000 * tr * (1 + azar_m.gauss(0, 0.01)), 2)))
print(medidas)  # => [(2.019, 2.26), (2.002, 2.01), (2.001, 2.02), (1.997, 2.38), (2.013, 2.11)]

g_ventana = (1.925, 2.081)
t_ventana = (1.943, 2.465)
dentro = [g_ventana[0] <= g <= g_ventana[1] and t_ventana[0] <= t <= t_ventana[1]
          for g, t in medidas]
print(dentro)  # => [True, True, True, True, True]
```

Las cinco copias de la muestra caen dentro de sus dos ventanas, lo más probable con cinco copias sanas (un 77 %, para cada magnitud). Ahora, el conjunto:

```python
def muestras_de_cinco(copias, veces, semilla):
    """Media y desviación típica de `veces` grupos de cinco copias sacados del Monte Carlo."""
    azar = random.Random(semilla)
    medias, sigmas = [], []
    for _ in range(veces):
        grupo = azar.sample(copias, 5)
        medias.append(statistics.mean(grupo))
        sigmas.append(statistics.stdev(grupo))
    return sorted(medias), sorted(sigmas)


for nombre, k in (("ganancia", 0), ("subida", 1)):
    simuladas = [c[k] for c in copias]
    medias, sigmas = muestras_de_cinco(simuladas, 5000, semilla=5)
    mia = [m[k] for m in medidas]
    print(nombre,
          round(statistics.mean(mia), 3), (round(medias[125], 3), round(medias[-126], 3)),
          round(statistics.stdev(mia), 3), (round(sigmas[125], 3), round(sigmas[-126], 3)))
```

```text
ganancia 2.006 (1.965, 2.037) 0.009 (0.015, 0.065)
subida 2.156 (2.074, 2.32) 0.16 (0.055, 0.22)
```

Cada línea da la media de tus cinco copias con la ventana del 95 % de las medias de cinco copias simuladas, y la desviación típica de tus cinco con su propia ventana del 95 %. La media de la ganancia y la del tiempo de subida caen dentro, y también la dispersión del tiempo de subida. Pero la **dispersión de la ganancia** de la muestra, 0,009, está por debajo de lo que permite la hoja de datos (0,015 como mínimo en el 95 % de los grupos de cinco). No es un error: es lo que dijo el capítulo 6 con estas resistencias, que salen mucho más centradas que su 5 %. La hoja de datos promete un límite, y el Monte Carlo con la hoja de datos predice la dispersión de un lote que no es el tuyo.

## Etapa 6: el Monte Carlo con tus piezas

La conclusión de la etapa 5 sugiere el paso siguiente: usar en el Monte Carlo la distribución de **tu** bolsa, no la de la hoja. La forma más honrada de hacerlo sin suponer ninguna forma (uniforme, normal…) es el ***bootstrap***: sortear, con reemplazo, entre los veinte errores relativos que mediste. Cada copia simulada recibe tres resistencias sacadas de tu propia bolsa:

```python
errores_lote = [r / 10_000 - 1 for r in lote]   # los veinte errores relativos medidos


def montecarlo_lote(n, semilla):
    azar = random.Random(semilla)
    resultado = []
    for _ in range(n):
        r1, r2, r3 = (10e3 * (1 + azar.choice(errores_lote)) for _ in range(3))
        c1 = 100e-9 * (1 + azar.uniform(-0.10, 0.10))
        g, tr, _ = etapa(r1, r2, r3, c1, vos=azar.uniform(-4.5e-3, 4.5e-3))
        resultado.append((g, 1000 * tr))
    return resultado


lote = montecarlo_lote(20_000, semilla=12)
print(resumen([g for g, _ in lote]))  # => (2.0, 0.01, 1.98, 2.02)
print(resumen([t for _, t in lote]))  # => (2.205, 0.127, 1.994, 2.417)
medias, sigmas = muestras_de_cinco([g for g, _ in lote], 5000, semilla=5)
print((round(sigmas[125], 4), round(sigmas[-126], 4)))  # => (0.0037, 0.0166)
```

Con tu lote, la ganancia se concentra en 2,00 ± 0,02 (el 95 %), la mitad de su desviación típica la pone ya el offset del operacional, y la dispersión esperada de cinco copias va de 0,0037 a 0,0166: la de la muestra, 0,009, encaja. El tiempo de subida apenas cambia, porque lo manda el condensador del 10 %, que no mediste, y que sigue con la distribución de la hoja. Con los condensadores medidos, también se estrecharía.

![Dos histogramas uno encima del otro, de la ganancia en continua de la etapa entre 1,90 y 2,12. Arriba, en gris, el Monte Carlo con las tolerancias de la hoja de datos: una distribución ancha, con forma de tejado, de 1,90 a 2,11, más alta en el centro. Abajo, en azul, el Monte Carlo con el lote medido: un pico estrecho, casi todo entre 1,98 y 2,02. En los dos, cinco puntos amarillos sobre el eje marcan las cinco copias de muestra, todas entre 1,997 y 2,019, y dos líneas discontinuas marcan el peor caso, 1,896 y 2,115.](figures/11-gain-histograms.svg "La ganancia según la hoja de datos y según tu bolsa de resistencias, con las cinco copias de muestra")

## Etapa 7: cada copia contra su predicción

Por último, la comparación más fina: con las tres resistencias medidas de cada copia, calcula su ganancia esperada y réstala de la medida. Lo que quede es el offset, el error del multímetro y cualquier fallo de montaje:

```python
for (r1, r2, r3), (g_medida, _) in zip(piezas, medidas):
    esperada = etapa(r1, r2, r3, 100e-9)[0]
    print(f"esperada {esperada:.4f}   medida {g_medida:.3f}   diferencia {100 * (g_medida / esperada - 1):+.2f} %")
```

```text
esperada 2.0096   medida 2.019   diferencia +0.47 %
esperada 2.0037   medida 2.002   diferencia -0.08 %
esperada 2.0035   medida 2.001   diferencia -0.12 %
esperada 2.0039   medida 1.997   diferencia -0.35 %
esperada 2.0065   medida 2.013   diferencia +0.32 %
```

Todas las diferencias caben en lo que pueden aportar el offset (±4,5 mV sobre 1,02 V, un ±0,44 %) y el ruido de medida de la muestra (σ = 0,1 %); la primera, +0,47 %, está en el borde, que es donde cae una copia con un offset cercano a su máximo. Con medidas reales es aquí donde aparece lo interesante: una diferencia sistemática del mismo signo en las cinco copias apunta al multímetro (un error de ganancia distinto en dos escalas) o a la tensión de entrada medida en otro punto; una sola copia muy separada, a esa copia.

## Avería

Montas las cinco copias y la cuarta da una ganancia de 3,13 con 1,02 V de entrada (3,19 V en TP3). Su tiempo de subida es normal, 2,2 ms. Las otras cuatro están entre 1,99 y 2,01. Un compañero opina que «con resistencias del 5 % ya se sabe, alguna sale mala», y propone cambiar la tolerancia del Monte Carlo al 10 % para que la cuarta copia entre en la ventana.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La cuarta copia está fuera del **peor caso** (2,115), no solo de la ventana estadística: ninguna combinación de piezas dentro de su tolerancia puede dar 3,13. Por tanto no es tolerancia, y cambiar el modelo para que la medida entre sería ajustar la teoría a un error. Para una ganancia de 3,13 hace falta R2/R1 = 2,13, que es justo 10 kΩ/4,7 kΩ: la R1 de esa copia es de **4,7 kΩ** (bandas amarillo, violeta, rojo, que con mala luz se confunden con marrón, negro, naranja). El tiempo de subida normal lo confirma: R3 y C1 están bien, y lo malo está en la red de realimentación.

```python
print(round(etapa(4.7e3, 10e3, 10e3, 100e-9)[0], 3))  # => 3.128
```

Si mediste las piezas en la etapa 1, esa resistencia no debería haber llegado a la placa; si la etapa 1 la midió bien, alguien la cambió al montar. Se comprueba sin desmontar midiendo R1 en la placa con el circuito sin alimentar (en paralelo con R1 solo está la entrada del operacional, de gigaohmios, así que la medida es fiable; el capítulo 15 explica cuándo no lo es). La lección es la de la parte III: una medida fuera del peor caso es una avería, una medida dentro es, como mucho, una pista.
</details>

## Para ir más allá

- **Mide los condensadores** (con un multímetro con escala de capacidad o un medidor LCR) y repite las etapas 6 y 7 para el tiempo de subida: la ventana del bootstrap se estrechará como la de la ganancia, y la comparación copia a copia quedará limitada por tu osciloscopio.
- **Cambia los condensadores de película por cerámicos X7R de 100 nF** y repite la etapa 4 con la cuadrada de 0 a 1 V y con otra de 0 a 2 V a la entrada (y la ganancia, entonces, hasta 4 V): a estas tensiones bajas apenas cambiará, pero calentando un poco la placa con un secador lo verás moverse (capítulo 7).
- **Calienta una copia** con un secador de pelo a distancia y mide cómo se mueve la ganancia: con resistencias de carbono de −500 a +350 ppm/°C, 30 °C pueden moverla algunas décimas de por ciento. Compara con lo que predice el cálculo de deriva del capítulo 6.
- **Más copias**: con veinte copias, el histograma ya tiene forma. O monta la misma copia veinte veces con piezas distintas de la bolsa, cambiando solo R1 y R2: es la manera barata de ver el histograma de la ganancia.

## Solución

<details class="ej" markdown="1">
<summary>Cálculos, simulación y por qué cada valor</summary>

**La ganancia.** G = 1 + R2/R1 es un cociente: si las dos resistencias se equivocan en el mismo sentido, se compensa. Su sensibilidad a cada una es ±R2/(R1 + R2) = ±0,5. Con resistencias uniformes en ±5 %, la desviación típica de cada una es 5 %/√3 = 2,89 %, y la de G sale √2 · 0,5 · 2,89 % ≈ 2,04 % de 2, unas 0,041, como dieron Python y ngspice. El offset del MCP6002 aporta V_OS/V_ent: con ±4,5 mV uniformes y 1 V de entrada, una σ de 0,26 %, poco al lado de las resistencias. Por eso la entrada es de 1 V y no de 0,1 V: con 0,1 V, el offset pesaría diez veces más y pasaría a mandar.

```python
s_g = math.sqrt(2) * 0.5 * 0.05 / math.sqrt(3)
s_vos = 4.5e-3 / math.sqrt(3)
print(round(2 * math.sqrt(s_g**2 + s_vos**2), 4))  # => 0.0412
```

**El tiempo de subida.** τ = R3·C1, con sensibilidad 1 a cada pieza. El condensador al 10 % manda: su σ es 5,77 %, frente al 2,89 % de R3. En cuadratura, 6,45 % de 2,197 ms, unos 0,142 ms (el Monte Carlo dio 0,143). Y el 10–90 % de una exponencial es τ·(ln 0,9 − ln 0,1) = τ·ln 9: no depende de la amplitud, por eso da igual que la ganancia de la copia sea 1,95 o 2,05.

```python
s_tau = math.sqrt((0.05 / math.sqrt(3))**2 + (0.10 / math.sqrt(3))**2)
print(round(100 * s_tau, 2), round(2.197 * s_tau, 3))  # => 6.45 0.142
```

**El peor caso** de la ganancia junta R1 al −5 %, R2 al +5 % y el offset a +4,5 mV (y al revés): 1,896 a 2,115. No es simétrico porque G no es lineal en R1. El del tiempo de subida, R3 y C1 en el mismo extremo: −14,5 % y +15,5 %.

**Por qué la frecuencia de corte media sale 160,2 Hz y no 159,2.** f = 1/(2πτ) es convexa en τ; para una variable con media μ y desviación relativa σ, la media de 1/x es aproximadamente (1/μ)·(1 + σ²): 1 + 0,0645² = 1,0042, y 159,2·1,0042 = 159,8 Hz. La simulación con 500 copias da 160,2 ± 0,4 (el error típico de una media de 500 es 9,9/√500 ≈ 0,44 Hz), compatible.

**Por qué la ventana del 95 % de la ganancia con la hoja no tiene forma de campana.** Es la suma de dos variables uniformes (las dos resistencias, a través del cociente) más una uniforme pequeña: casi un triángulo, con un tejado suave. El 95 % (1,925 a 2,081) queda casi donde lo pondría una normal con σ = 0,041 (±1,96σ = ±0,080), pero las colas se acaban de golpe en el peor caso, mientras que las de una normal seguirían: para fracciones muy pequeñas, suponer normalidad aquí sería pesimista.

**Por qué la comparación de la dispersión es la prueba más dura y la más útil.** La media de cinco copias casi siempre caerá en su ventana, porque las tolerancias están centradas. La dispersión es lo que distingue «resistencias al 5 % de verdad» de «resistencias del 1 % vendidas como 5 %». Con cinco datos, la desviación típica de la muestra varía mucho (en la ganancia, su ventana del 95 % va de algo más de un tercio a una vez y media la verdadera), y aun así basta para rechazar la distribución de la hoja de datos cuando tus resistencias están tan centradas como las de la muestra.

**Lo que no se ha simulado**: la deriva del offset con la temperatura, la corriente de polarización (picoamperios en un MCP6002: nada sobre 10 kΩ), la resistencia de las pistas de la placa de prototipos (unos pocos miliohmios), la carga del multímetro (10 MΩ en paralelo con C1, nada) y la impedancia de salida del generador (50 Ω en serie con una entrada de gigaohmios, nada). Si alguna de tus medidas se separa de su predicción en más de lo que explican el offset y el instrumento, revisa esa lista antes de dudar de la estadística.
</details>
