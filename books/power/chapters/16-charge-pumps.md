# Bombas de carga

Los convertidores de los capítulos 12 a 15 guardan energía en una bobina. Funcionan muy bien, pero la bobina es grande, cara, radia y es la pieza que más cuesta elegir. Para muchas tareas pequeñas hay una alternativa sin bobina: mover **carga** de un condensador a otro con interruptores. Así se saca una tensión negativa de −5 V para un operacional desde los 5 V de la placa, se dobla una tensión para la puerta de un MOSFET de lado alto, se generan los ±10 V de un puerto RS-232 desde 5 V, o se divide entre dos la tensión de una batería de dos celdas para cargar un móvil a toda velocidad.

Son las **bombas de carga** (*charge pumps*) o convertidores de **condensadores conmutados**. En este capítulo vas a ver cómo funcionan, por qué tienen una pérdida que no depende de lo buenos que sean los interruptores, qué es su resistencia de salida y cómo se calcula con la hoja de datos del clásico ICL7660, y, sobre todo, dónde ganan a un convertidor con bobina y dónde pierden sin remedio.

## Mover carga con condensadores

El circuito más sencillo es el **inversor**: un condensador «volante» (C1) que se carga a la tensión de entrada y luego se conecta al revés sobre el condensador de salida (C2).

![Esquema eléctrico del inversor de condensadores conmutados. Una fuente Vin de 5 V llega por el interruptor S1 (fase φ1) al nodo p, la placa superior del condensador volante C1 de 10 µF; la placa inferior es el nodo n. El interruptor S2 (fase φ1) une n con masa. El interruptor S3 (fase φ2) une p con masa por un camino que rodea el circuito por arriba y por la derecha. El interruptor S4 (fase φ2) une n con la salida sal, que queda a unos −Vin, donde están el condensador de salida C2 de 10 µF y la carga, ambos a masa. En la fase φ1, S1 y S2 cargan C1 a Vin; en la fase φ2, S3 y S4 lo ponen al revés sobre C2.](figures/16-inverter.svg "El inversor de condensadores conmutados: en una fase el condensador volante se carga a la entrada; en la otra se conecta al revés sobre la salida")

- **Fase φ1**: S1 y S2 cerrados. C1 queda entre la entrada y masa y se carga a `Vin`, con `p` positivo.
- **Fase φ2**: S3 y S4 cerrados. Ahora `p` está a masa, así que `n` está `Vin` voltios **por debajo** de masa, y S4 lo conecta a la salida. C1 le pasa carga a C2, que se va cargando a `−Vin`.

Las fases se alternan con un oscilador, nunca con los cuatro interruptores cerrados a la vez. Si se cambian las conexiones, la misma idea da un **doblador**: en φ2, la placa negativa de C1 se conecta a `Vin` en lugar de a masa, y la positiva queda a `2·Vin`, que se pasa a la salida. Con más condensadores y más interruptores salen relaciones de 3, 1/2, 3/2, 2/3... siempre cocientes de números enteros pequeños, fijados por la topología.

No hay bobina, no hay balance voltios-segundo: aquí el principio es el **balance de carga**. En régimen permanente, la carga que C1 recoge de la entrada en φ1 es la misma que entrega a la salida en φ2, y esa carga por periodo, multiplicada por la frecuencia, es la corriente de salida: `Isal = q·f`.

## La pérdida que no depende de la resistencia

Antes de ver cuánto pierde una bomba de carga, un experimento mental que sorprende: dos condensadores iguales de 10 µF, uno cargado a 5 V y otro descargado. Los unes con un cable. La carga se reparte y los dos quedan a 2,5 V. ¿Cuánta energía queda?

```python
c, v0 = 10e-6, 5.0
e_antes = 0.5 * c * v0**2
q = c * v0                      # la carga se conserva
v_final = q / (2 * c)
e_despues = 2 * 0.5 * c * v_final**2
print(round(e_antes * 1e6, 1), round(e_despues * 1e6, 1))  # => 125.0 62.5
print(round(v_final, 2))  # => 2.5
```

La mitad de la energía ha desaparecido. Se ha disipado en la resistencia del cable, sea la que sea: con una resistencia grande, la corriente es pequeña y dura mucho; con una pequeña, es grande y dura poco, pero la energía perdida es la misma, `½·C_eq·ΔV²`, donde `ΔV` es la diferencia de tensión inicial (con un cable superconductor, la energía se iría como radiación electromagnética, pero se iría). **Conectar dos condensadores a tensiones distintas siempre pierde energía**, y la pérdida es proporcional al cuadrado de la diferencia.

Una bomba de carga hace eso mismo cien mil veces por segundo. Cuando C1 (a `Vin`) se conecta a C2 (algo por debajo, porque la carga lo ha descargado un poco), la diferencia de tensión se pierde en calor. Con una cuenta de energía sobre un periodo sale un resultado muy limpio: **el rendimiento de una bomba de carga ideal es `Vsal / (M·Vin)`**, donde `M` es su relación natural (−1 en el inversor, 2 en el doblador). Es exactamente el rendimiento de un regulador lineal que bajara de `M·Vin` a `Vsal`. Una bomba de carga es muy eficiente **si la salida está cerca de su relación natural**, y tan mala como un lineal si no.

## La resistencia de salida

Si la salida baja cuando la carga pide corriente, la bomba se comporta como una fuente ideal de `M·Vin` con una resistencia en serie, la **resistencia de salida**, `R_sal`: `Vsal = M·Vin − Isal·R_sal`. De esa resistencia salen las caídas de tensión y las pérdidas. Tiene dos límites:

- **Conmutación lenta** (*slow switching limit*, SSL): con interruptores perfectos y frecuencia baja, cada fase dura mucho más que la constante de tiempo `R·C`, los condensadores se igualan del todo y se pierde la energía del reparto de carga. Si C1 tiene que entregar `Isal/f` de carga en cada periodo, su tensión baja `ΔV = Isal/(f·C1)`, y la bomba se comporta como una resistencia `R_SSL = 1/(f·C1)`. Sorprendentemente, no depende de los interruptores.
- **Conmutación rápida** (*fast switching limit*, FSL): con frecuencia muy alta, los condensadores apenas cambian de tensión en cada fase y la corriente por los interruptores es casi constante. Lo que pierde es su resistencia: en cada fase la corriente pasa por dos interruptores y, con fases del 50 %, vale el doble de la de salida. Sumando las dos fases, `R_FSL = 4·R_fase = 8·R_on` con cuatro interruptores iguales.

En medio, las dos se combinan. Una aproximación habitual es `R_sal ≈ √(R_SSL² + R_FSL²)`; la hoja del ICL7660 de Renesas (FN3072) usa la suma, que es algo pesimista. Para el ICL7660, la hoja da un oscilador de 10 kHz típico, lo que hace que cada condensador se bombee a `f_bomba = 5 kHz`, recomienda condensadores de 10 µF y estima `R_sal ≈ 2·23 + 1/(f_bomba·C1) + 4·ESR_C1 + ESR_C2`, es decir, unos 46 Ω de interruptores más 20 Ω de conmutación lenta y lo que aporten las ESR:

```python
from math import sqrt

f_bomba, c1, r_on = 5e3, 10e-6, 5.75    # 8 · 5,75 = 46 Ω, los interruptores de la hoja
r_ssl = 1 / (f_bomba * c1)
r_fsl = 8 * r_on
print(round(r_ssl), round(r_fsl))  # => 20 46
print(round(r_ssl + r_fsl))  # => 66
print(round(sqrt(r_ssl**2 + r_fsl**2), 1))  # => 50.2
```

La suma de la hoja da 66 Ω y la aproximación cuadrática, 50 Ω; la hoja da como valor medido **55 Ω típico y 100 Ω máximo**, con 5 V de alimentación y 20 mA de salida a 25 °C (y hasta 120 Ω entre 0 y 70 °C). Para comprobar el modelo, el inversor de la figura simulado con interruptores ideales (`SWIDEAL` de `potencia.lib`, capítulo 1) y una resistencia de 5,75 Ω en serie con cada uno, para que sumen los 46 Ω de la hoja, con una carga de 1 kΩ:

```spice
* archivo: potencia.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model MIRLZ44N VDMOS(Vto=1.6 Kp=35 Lambda=0.003 Rd=7m Rs=5m Rg=2 Ksubthres=0.1
+ Cgdmax=1.4n Cgdmin=80p A=0.5 Cgs=1.5n Cjo=0.9n M=0.5 Vj=0.8 Is=2p N=1.05 Rb=6m Tt=60n BV=55 trd1=12m)
.model MIRF9540N VDMOS(pchan Vto=-3.1 Kp=8 Lambda=0.003 Rd=55m Rs=20m Rg=3 Ksubthres=0.1
+ Cgdmax=1n Cgdmin=100p A=0.5 Cgs=1.2n Cjo=0.7n M=0.5 Vj=0.8 Is=5p N=1.05 Rb=20m Tt=100n BV=100)
.model D1N4007 D(IS=7n N=1.9 RS=40m CJO=15p M=0.33 VJ=0.5 TT=4u BV=1000 IBV=5u)
.model DSS34 D(IS=5u N=1.1 RS=25m CJO=250p M=0.5 VJ=0.4 BV=40 IBV=0.5m)
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DSMAJ15A D(IS=1p N=1.2 RS=0.4 CJO=600p BV=16.7 IBV=1m NBV=1.3)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
* Interruptor ideal controlado por tensión: cerrado por encima de 2,5 V.
.model SWIDEAL SW(Ron=10m Roff=100meg Vt=2.5 Vh=0.1)
```

```spice
Inversor de condensadores conmutados a 5 kHz
.include potencia.lib
Vin vin 0 5
V1 f1 0 PULSE(0 5 0 100n 100n 99.8u 200u)
V2 f2 0 PULSE(5 0 0 100n 100n 99.8u 200u)
S1 vin a f1 0 SWIDEAL
R1 a p 5.75
S2 n b f1 0 SWIDEAL
R2 b 0 5.75
S3 p c f2 0 SWIDEAL
R3 c 0 5.75
S4 n d f2 0 SWIDEAL
R4 d sal 5.75
C1 p n 10u
C2 sal 0 10u
Rcarga sal 0 1k
.control
tran 0.5u 100m 0 0.5u uic
meas tran vsal avg v(sal) from=90m to=100m
meas tran rizado pp v(sal) from=99m to=100m
meas tran ient avg i(Vin) from=90m to=100m
let rsal = (-5 - vsal)/(vsal/1k)
let eta = (vsal*vsal/1k)/(-5*ient)
print vsal  $ => -4,759 V
print rizado  $ => 47,5 mV ±3 %
print rsal  $ => 50,6 Ohm
print eta  $ => 0,9518
.endc
.end
```

La salida queda en −4,76 V con 4,76 mA de carga: una resistencia de salida de 50,6 Ω, como la aproximación cuadrática. Y el rendimiento, 0,9518, coincide con `4,759/5 = 0,9518` hasta el cuarto decimal: el rendimiento de la bomba de carga ideal es la relación entre la salida y su tensión natural, tal como decía la cuenta de energía. Las fases del oscilador no se solapan (hay 200 ns de tiempo muerto entre ellas, como en un puente), porque cerrar S1 y S3 a la vez pondría la entrada en cortocircuito.

El rizado, 47,5 mV, sale de que C2 alimenta solo la carga durante la fase en que C1 está cargándose: `Isal·(T/2)/C2 = 4,76 mA · 100 µs / 10 µF ≈ 48 mV`. Más frecuencia o más C2, menos rizado.

!!! nota "Más frecuencia no siempre ayuda"
    Subir la frecuencia baja `R_SSL`, pero no `R_FSL`: por encima de cierta frecuencia, la resistencia de salida la ponen los interruptores y solo se gana en rizado, mientras las pérdidas de conmutación (cargar las puertas de los MOSFET internos, capítulo 7) siguen subiendo. El punto óptimo está donde las dos resistencias son parecidas. El ICL7660 tiene una patilla para bajar su frecuencia con un condensador externo (y así su consumo propio) cuando la carga es pequeña; su hoja avisa de que entonces hay que subir C1 y C2 de 10 µF a 100 µF.

## El doblador y sus parientes

El doblador, con los mismos componentes y los interruptores reordenados, se comporta igual: sale `2·Vin` menos la caída en la misma resistencia de salida. Simulado con los mismos valores:

```spice
Doblador de condensadores conmutados a 5 kHz
.include potencia.lib
Vin vin 0 5
V1 f1 0 PULSE(0 5 0 100n 100n 99.8u 200u)
V2 f2 0 PULSE(5 0 0 100n 100n 99.8u 200u)
S1 vin a f1 0 SWIDEAL
R1 a p 5.75
S2 n b f1 0 SWIDEAL
R2 b 0 5.75
S3 n c f2 0 SWIDEAL
R3 c vin 5.75
S4 p d f2 0 SWIDEAL
R4 d sal 5.75
C1 p n 10u
C2 sal 0 10u
Rcarga sal 0 1k
.control
tran 0.5u 100m 0 0.5u uic
meas tran vsal avg v(sal) from=90m to=100m
let rsal = (10 - vsal)/(vsal/1k)
print vsal  $ => 9,52 V
print rsal  $ => 50,6 Ohm
.endc
.end
```

9,52 V, con la misma resistencia de salida de 50,6 Ω. El doblador está en sitios donde quizá no lo esperabas:

- **El bootstrap del driver de lado alto** (capítulo 8): un diodo y un condensador que se carga a 12 V cuando el MOSFET de abajo conduce y que, cuando el nodo de conmutación sube, queda «montado» encima de él. Es un doblador con un diodo en lugar de un interruptor.
- **Los chips de RS-232**, que sacan desde 5 V las tensiones positiva y negativa del puerto con un doblador seguido de un inversor, con cuatro condensadores externos.
- **Las memorias flash y las EEPROM** generan internamente, con bombas de carga integradas, las tensiones de más de 10 V que necesitan para escribir sus celdas desde una alimentación de 3,3 V.
- **El multiplicador de Dickson**: una cadena de diodos y condensadores movida por dos relojes en contrafase, que multiplica la tensión tantas veces como etapas tenga. Es la versión con diodos (y su caída en cada etapa) de las memorias, y la que se ve en los generadores de alta tensión de pequeña corriente.

## Dónde ganan y dónde pierden

La conclusión de la sección de pérdidas es la clave para decidir. Una bomba de carga de relación fija es un **transformador de continua con una resistencia en serie**: si la salida que necesitas es justo su relación natural, el rendimiento es muy alto (la hoja del ICL7660 da un 98 % típico de rendimiento de potencia con 5 kΩ de carga, y un 99,9 % de rendimiento de tensión sin carga); si necesitas otra tensión, la diferencia se pierde como en un lineal.

```python
def eta_bomba(vsal, vin, m):
    return vsal / (m * vin)

print(round(eta_bomba(9.5, 5.0, 2), 2))  # => 0.95
print(round(eta_bomba(7.5, 5.0, 2), 2))  # => 0.75
print(round(eta_bomba(5.0, 3.7, 2), 2))  # => 0.68
```

Doblar 5 V para obtener 9,5 V: 95 %. Doblar 5 V y regular a 7,5 V: 75 %, como un lineal de 10 a 7,5 V. Sacar 5 V de una celda de litio de 3,7 V con un doblador: 68 %. Un boost con bobina lo haría con más del 90 %. Por eso los chips de bomba de carga regulada tienen **varios modos** (1×, 1,5×, 2×) y eligen en cada momento el más bajo que llega a la tensión pedida, con lo que el rendimiento va a saltos.

| | Bomba de carga | Convertidor con bobina |
|---|---|---|
| Relación de tensiones | fija (cocientes de enteros pequeños) | continua, con `D` |
| Rendimiento | muy alto en su relación natural; como un lineal fuera de ella | alto en un rango amplio |
| Corriente | de microamperios a unas decenas o cientos de mA (salvo las 2:1 de potencia) | de miliamperios a decenas de amperios |
| Tamaño y coste | pequeño: condensadores cerámicos, sin bobina | la bobina ocupa y cuesta |
| Interferencias | pocas: sin campo magnético que radie | la bobina y el nodo de conmutación radian |
| Regulación | por la resistencia de salida, o con un lineal detrás | con el lazo de control, sin pérdidas |

Dos ejemplos modernos, para que veas cómo ha cambiado esto desde el ICL7660: según sus hojas de datos de Texas Instruments, el **TPS60400** es un inversor de 1,8 a 5,25 V y hasta 60 mA que conmuta a unos cientos de kilohercios y tiene una resistencia de salida de 12 Ω típica con condensadores de 1 µF; el **LM2776** conmuta a 2 MHz, da hasta 200 mA y tiene 2,5 Ω típicos con condensadores de 1 y 2,2 µF. Más frecuencia y mejores interruptores, condensadores diez veces más pequeños y una resistencia de salida veinte veces menor.

Y la excepción que confirma la regla: los **convertidores 2:1 de condensadores conmutados** de alta potencia que llevan muchos móviles para la carga rápida. Con una batería de una celda y un cargador que da el doble de su tensión, dividir entre dos con condensadores es más eficiente que un buck, porque la relación es justo la natural, y es el cargador, al otro lado del cable, el que ajusta su tensión (con USB PD) para que la salida de la bomba sea la que pide la batería. La regulación se hace fuera; la bomba solo divide.

## En la mesa

Monta el inversor con un ICL7660 a 5 V: C1 de 10 µF entre las patillas CAP+ y CAP−, C2 de 10 µF en la salida, con el positivo a masa (la salida es negativa). Mira el esquema de la primera página de su hoja de datos: la patilla LV va a masa con alimentaciones de menos de 3,5 V y se deja al aire por encima.

Medidas y valores esperados:

| Medida | Esperado | Margen |
|---|---|---|
| Salida sin carga | −5,0 V | la hoja da un 99,9 % típico de rendimiento de tensión |
| Salida con 1 kΩ | −4,76 V (simulado con 46 Ω de interruptores) | de −4,74 V (55 Ω típicos) a −4,55 V (100 Ω máximos) |
| Rizado con 1 kΩ | unos 48 mV pico a pico | depende de la frecuencia real del oscilador y de C2 |
| Frecuencia en CAP+ | onda cuadrada de unos 5 kHz | el oscilador de 10 kHz típico, dividido entre dos |

```python
for r_sal in (50.6, 55.0, 100.0):
    print(r_sal, round(-5.0 * 1000 / (1000 + r_sal), 2))
```

```text
50.6 -4.76
55.0 -4.74
100.0 -4.55
```

Prueba después con cargas de 470 Ω y 220 Ω: la caída debe crecer en proporción a la corriente, y de la recta tensión-corriente sale tu resistencia de salida. Con 220 Ω el chip disipa `I²·R_sal ≈ (22 mA)² · 55 Ω ≈ 27 mW`: ni se nota. La hoja tiene una lista de cosas que no hay que hacer que conviene leer: no unir LV a masa con más de 3,5 V de alimentación, no cortocircuitar la salida con V+ durante mucho tiempo con más de 5,5 V, poner el positivo de C2 a masa y no dejar que la salida suba por encima de masa, porque el chip se engancharía (*latch-up*); para eso recomienda un diodo tipo 1N914 en paralelo con C2, con el ánodo en la salida.

## Avería

Has montado dos inversores con ICL7660 para alimentar dos operacionales. Uno da −4,75 V con 1 kΩ; el otro, con la misma carga, da −4,16 V y su rizado es más grande, unos 64 mV pico a pico. Sin carga, los dos dan −5,0 V. Has cambiado el chip del malo por otro y sigue igual.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Sin carga los dos dan lo mismo y con carga uno cae mucho más: el malo tiene más **resistencia de salida**. De −4,16 V con 1 kΩ sale:

```python
vsal = -4.16
i = -vsal / 1000
print(round((5.0 + vsal) / i))  # => 202
```

Unos 200 Ω, cuatro veces más que el bueno. Cambiar el chip no ha servido, así que no son los interruptores. Queda la otra parte de la resistencia de salida: `1/(f·C1)`. Para pasar de 20 Ω a unos 200 Ω, C1 tendría que ser diez veces más pequeño: **1 µF en lugar de 10 µF**. Es un error típico de lectura: un cerámico marcado «105» (10·10⁵ pF = 1 µF) en lugar de «106» (10 µF), o un electrolítico de 1 µF de la misma bolsa. Simulado con C1 = 1 µF (el resto, como en el inversor de antes):

```spice
Inversor con el condensador volante de 1 uF
.include potencia.lib
Vin vin 0 5
V1 f1 0 PULSE(0 5 0 100n 100n 99.8u 200u)
V2 f2 0 PULSE(5 0 0 100n 100n 99.8u 200u)
S1 vin a f1 0 SWIDEAL
R1 a p 5.75
S2 n b f1 0 SWIDEAL
R2 b 0 5.75
S3 p c f2 0 SWIDEAL
R3 c 0 5.75
S4 n d f2 0 SWIDEAL
R4 d sal 5.75
C1 p n 1u
C2 sal 0 10u
Rcarga sal 0 1k
.control
tran 0.5u 100m 0 0.5u uic
meas tran vsal avg v(sal) from=90m to=100m
meas tran rizado pp v(sal) from=99m to=100m
print vsal  $ => -4,16 V
print rizado  $ => 64 mV ±5 %
.endc
.end
```

El rizado también ha crecido, aunque C2 sea el mismo: C1, pequeño, se descarga mucho en cada transferencia, y la salida recibe la carga en pulsos más desiguales. Comprueba C1 con el capacímetro del multímetro (fuera del circuito) o lee bien su marca. Si te faltan condensadores de 10 µF, hay otra salida: mover el chip con un reloj externo más rápido por la patilla OSC (la hoja explica cómo, con una resistencia de 1 kΩ en serie) reduce `1/(f·C1)` en la misma proporción.
</details>

## Resumen

- Una bomba de carga mueve carga entre condensadores con interruptores: el inversor carga un condensador volante a `Vin` y lo conecta al revés sobre la salida; el doblador lo monta encima de la entrada.
- Conectar dos condensadores a tensiones distintas pierde `½·C_eq·ΔV²`, sea cual sea la resistencia. Por eso el rendimiento de una bomba ideal es `Vsal/(M·Vin)`, como el de un lineal desde su tensión natural.
- La resistencia de salida tiene dos límites: `1/(f·C)` a frecuencia baja (no depende de los interruptores) y `8·R_on` a frecuencia alta (no depende de los condensadores). Combinadas, aproximadamente `√(R_SSL² + R_FSL²)`.
- El ICL7660 tiene, según su hoja, 55 Ω típicos y 100 Ω máximos con 10 µF a 5 kHz de bombeo; la simulación con 46 Ω de interruptores da 50,6 Ω y −4,76 V con 1 kΩ.
- Las bombas de carga ganan con relaciones fijas, poca corriente y poco espacio, y sin interferencias magnéticas; pierden en cuanto la salida se aleja de su relación natural o hace falta mucha corriente.
- El bootstrap de un driver, los puertos RS-232 y la escritura de las memorias flash usan bombas de carga.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con un ICL7660 a 5 V quieres alimentar un operacional que consume 8 mA y necesita al menos −4,5 V. ¿Te basta en el peor caso? ¿Qué cambiarías si no?</summary>

Con la resistencia de salida máxima a 25 °C, 100 Ω, la salida sería `−5 + 0,008 · 100 = −4,2 V`; con los 120 Ω máximos de 0 a 70 °C, −4,04 V. No basta en el peor caso, aunque con una pieza típica (55 Ω) daría −4,56 V, justo. Opciones: poner dos ICL7660 en paralelo (su hoja lo describe: comparten C2 y cada uno lleva su C1; la resistencia de salida se divide entre dos), usar un chip moderno con menos resistencia de salida (12 Ω típicos del TPS60400 darían −4,9 V) o, si el operacional lo admite, alimentarlo con −4 V.
</details>

<details class="ej" markdown="1">
<summary>2. Demuestra con la conservación de la energía que el rendimiento de un doblador ideal es Vsal/(2·Vin).</summary>

En el doblador, en régimen permanente, por cada culombio que sale por la salida entran dos por la entrada: uno carga C1 en φ1 y otro, en φ2, sale de la entrada por la placa inferior de C1, que está conectada a `Vin`. La corriente media de entrada es `2·Isal`. Por tanto:

```text
η = Psal / Pent = (Vsal · Isal) / (Vin · 2·Isal) = Vsal / (2·Vin)
```

Es independiente de las resistencias, de la frecuencia y de los condensadores: esos solo deciden **cuánto** cae `Vsal` con una corriente dada. Toda la tensión que falta para `2·Vin` se pierde en calor, multiplicada por la corriente. Es el mismo razonamiento que da el rendimiento de un regulador lineal (capítulo 5), con la entrada «virtual» de `2·Vin`. La simulación del inversor lo confirmó: rendimiento 0,9518 con una salida de −4,759 V.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA propone, para sacar 3,3 V de una celda de litio (de 3,0 a 4,2 V) con 100 mA, «una bomba de carga 1:1 / 2:1 con un LDO detrás». Calcula el rendimiento en los extremos y compáralo con un buck-boost con bobina del 90 %.</summary>

Con la celda por encima de unos 3,5 V, la bomba trabaja en 1× (la deja pasar) y el LDO baja a 3,3 V; por debajo, la bomba pasa a 2× y el LDO baja de casi el doble:

```python
vsal = 3.3
for vin in (4.2, 3.6, 3.4, 3.0):
    m = 1 if vin > 3.5 else 2
    print(vin, m, round(vsal / (m * vin), 2))
```

```text
4.2 1 0.79
3.6 1 0.92
3.4 2 0.49
3.0 2 0.55
```

Entre el 79 y el 92 % con la celda cargada, y alrededor del 50 % en la última parte de la descarga: justo cuando queda poca energía, se tira la mitad. Un buck-boost del 90 % mantiene el rendimiento en todo el rango. Para 100 mA, la diferencia de energía extraída de la batería es grande y el coste de una bobina pequeña es bajo: el buck-boost gana. La bomba de carga tendría sentido si el espacio o las interferencias mandan, o con corrientes de pocos miliamperios, donde el consumo propio del convertidor pesa más que su rendimiento.
</details>
