# Proyecto de mesa: una fuente regulada de 5 V y 1 A

Vas a construir una fuente de 5 V y 1 A con un regulador LDO, el LM2940, atornillado a un disipador, y a comprobar con el multímetro y el termopar lo que los capítulos anteriores te han enseñado a calcular: cuánta potencia entra, cuánta sale, cuánta se convierte en calor y a qué temperatura llega cada punto del camino del calor. La gracia del proyecto está en hacer las cuentas **antes** de encender, apuntar lo que esperas y comparar después: si una medida se aparta del cálculo, o el cálculo estaba mal o el montaje no es el que crees, y las dos cosas valen la pena averiguarlas.

Repasa el rendimiento de un lineal (capítulo 1), el circuito térmico, los disipadores y la constante de tiempo térmica (capítulo 2), la ESR de un electrolítico (capítulo 4) y la caída mínima y la estabilidad de un LDO (capítulo 5).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: los cálculos de cada etapa caben en una calculadora, y el objetivo es que los hagas tú antes de medir. Las pistas están plegadas; ábrelas solo cuando te atasques. Seguridad: trabajas con una fuente de laboratorio de 9 V (ninguna parte del montaje se conecta a la red de 230 V), pero con 1 A y más de 4 W de calor. El disipador llega a unos 70 °C y las resistencias de carga pasan de 60 °C: no los toques en marcha ni al apagar, apóyalos sobre algo que no se derrita (no sobre la protoboard) y mide las temperaturas siempre con el termopar. Limita la corriente de la fuente a 1,3 A, usa cables de al menos 0,5 mm² para la corriente de carga y no dejes el montaje encendido sin vigilar.

## Qué vas a construir

![Esquema eléctrico de la fuente regulada. La fuente de laboratorio de 9 V alimenta, a través de un amperímetro A en serie, el nudo ent. En ent hay un voltímetro V1 a masa y un condensador cerámico de 0,47 µF a masa, y ent va a la patilla 1 (IN) del LM2940-5.0. Su patilla 2 (GND) va a masa. Su patilla 3 (OUT) es el nudo sal, con un voltímetro V2 a masa, un electrolítico de 47 µF y 25 V a masa y dos resistencias de 10 Ω y 10 W en paralelo a masa, que forman la carga de 5 Ω.](figures/06-regulated-supply.svg "La fuente del proyecto: un LM2940 de 9 a 5 V con 1 A de carga, la corriente de entrada medida en serie y las dos tensiones")

El LM2940 es un LDO bipolar de 1 A (su elemento de paso es un PNP, capítulo 5). En encapsulado TO-220, sus patillas son 1 entrada, 2 masa y 3 salida, y la **lengüeta metálica está unida a masa**, así que puedes atornillarla a un disipador sin aislante (si el disipador no toca nada más que tenga tensión). La versión de 5 V se vende como LM2940CT-5.0 o LM2940T-5.0; las dos sirven.

## Lo que necesitas

- **Regulador**: un LM2940CT-5.0 o LM2940T-5.0, en TO-220.
- **Condensador de entrada**: 0,47 µF cerámico, de 25 V o más. La hoja de datos de TI lo pide «si el regulador está lejos del filtro de la fuente»; con cables de banco de medio metro, lo está.
- **Condensador de salida**: un electrolítico de 47 µF y 25 V de baja impedancia, por ejemplo un Panasonic FR-A (EEUFR1E470), que según su hoja tiene 0,30 Ω de impedancia a 100 kHz. La hoja del LM2940 exige al menos 22 µF con una ESR entre 0,1 y 1 Ω: este cae en el centro de la ventana. **No uses un cerámico** (capítulo 5).
- **Disipador** para TO-220 con una resistencia térmica de unos 10 °C/W o menos (mira la de tu modelo en el catálogo del fabricante; los de aletas de unos 40 × 40 mm suelen rondar esa cifra), tornillo y tuerca M3, y **pasta térmica**.
- **Carga**: dos resistencias de 10 Ω y 10 W, ±5 %, de las de cápsula de aluminio, en paralelo (5 Ω, 1 A, 2,5 W cada una). Además, una de 1 kΩ y ¼ W para la carga mínima.
- **Instrumentos**: fuente de laboratorio de 0–15 V y 2 A como mínimo; dos multímetros (uno como amperímetro en la escala de 10 A); un termómetro de termopar tipo K (si tiene dos canales, mejor), con cinta de Kapton para sujetarlo; un osciloscopio; y un reloj.
- Cables cortos y gruesos para la carga y una regleta de bornes o soldadura: la protoboard no aguanta 1 A con garantías y sus contactos añaden resistencia.

## Las medidas esperadas

Todos los valores salen de las hojas de datos y de los cálculos de esta sección; ninguno está medido. Primero, la parte eléctrica, con 9 V de entrada y 1 A de carga. La hoja del LM2940 da para la versión de 5 V, a 25 °C: salida entre 4,85 y 5,15 V; corriente de reposo (la que entra por la entrada y sale por masa sin llegar a la carga) de 30 mA típicos y 45 como máximo con 1 A de salida y 10 V de entrada; y 10 mA típicos, 15 como máximo, con 5 mA de salida:

```python
import itertools

def fuente(v_ent, v_sal, r_carga, i_q):
    """Corriente de entrada, potencia en el regulador y rendimiento."""
    i_sal = v_sal / r_carga
    i_ent = i_sal + i_q
    p_ent = v_ent * i_ent
    p_sal = v_sal * i_sal
    return i_ent, p_ent - p_sal, p_sal / p_ent

i_ent, p_reg, eta = fuente(9.0, 5.0, 5.0, 0.030)
print(round(i_ent, 3), "A;", round(p_reg, 2), "W;", f"{eta:.1%}")  # => 1.03 A; 4.27 W; 53.9%
casos = [fuente(9.0, v, r, iq)
         for v, r, iq in itertools.product((4.85, 5.15), (4.75, 5.25), (0.0, 0.045))]
print(f"{min(c[2] for c in casos):.1%} a {max(c[2] for c in casos):.1%}")  # => 51.4% a 57.2%
print(f"{min(c[1] for c in casos):.2f} a {max(c[1] for c in casos):.2f} W")  # => 3.78 a 4.64 W
print(f"{min(c[0] for c in casos):.2f} a {max(c[0] for c in casos):.2f} A")  # => 0.92 a 1.13 A
# Con la carga mínima de 1 kΩ: 5 mA a la salida y unos 10 mA de reposo
print(round(fuente(9.0, 5.0, 1000, 0.010)[0] * 1000), "mA de entrada")  # => 15 mA de entrada
```

Para el margen, cada magnitud toma sus dos extremos: la salida (4,85–5,15 V), la carga (±5 %) y la corriente de reposo, entre 0 y el máximo de 45 mA (la hoja no da un mínimo). Después, el camino del calor en régimen permanente, con el circuito térmico del capítulo 2. La hoja del LM2940, en su apartado sobre disipadores para el TO-220, dice que «se puede suponer» una `RθJC` de 3 °C/W y una `RθCS` de 0,5 a 2,5 °C/W según cómo se monte (2 °C/W si no se sabe); con pasta y bien apretado, 0,5. Su tabla de información térmica da una `RθJC` más baja (1,1 °C/W, de la unión a la cara inferior de la cápsula), así que los 3 °C/W son un valor prudente:

```python
R_JC, R_CS, R_SA, T_AMB = 3.0, 0.5, 10.0, 25.0

t_s = T_AMB + p_reg * R_SA
t_c = t_s + p_reg * R_CS
t_j = t_c + p_reg * R_JC
print(round(t_s, 1), round(t_c, 1), round(t_j, 1))  # => 67.7 69.8 82.6
print(round(t_c + p_reg * 1.1, 1), "°C en la unión con 1,1 °C/W")  # => 74.5 °C en la unión con 1,1 °C/W
```

Y el transitorio: el disipador no llega a su temperatura final al instante. Con unos 30 g de aluminio (pésalo: la cuenta cambia con su masa), su capacidad térmica es de unos 27 J/°C y la constante de tiempo, `10 °C/W × 27 J/°C = 270 s`. La simulación del circuito térmico, con las tensiones como subidas sobre el ambiente:

```spice
Fuente regulada: calentamiento del LM2940 con 4,27 W y 25 C de ambiente
Ip 0 tj 4.27
Rjc tj tc 3
Rcs tc ts 0.5
Rsa ts 0 10
Cs ts 0 27
.control
tran 1 1800 0 1 uic
let ts = v(ts) + 25
let tj = v(tj) + 25
meas tran t63 when ts=51.99 rise=1
meas tran ts5 find ts at=300
meas tran ts10 find ts at=600
meas tran ts25 find ts at=1500
meas tran tj25 find tj at=1500
print t63  $ => 270 s ±2 %
print ts5  $ => 53,6 V
print ts10  $ => 63,1 V
print ts25  $ => 67,5 V
print tj25  $ => 82,5 V
.endc
.end
```

Los «voltios» son grados centígrados (capítulo 2). Todo junto, a 25 °C de ambiente:

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Salida con la carga mínima (1 kΩ) y con 1 A | 5,00 V | 4,85–5,15 V; entre las dos, menos de 50 mV de diferencia (regulación de carga, 35 mV típicos según la hoja) |
| Corriente de entrada con la carga mínima | 15 mA | hasta 20 mA (5 de la carga y hasta 15 de reposo) |
| Corriente de entrada con 1 A de carga | 1,03 A | 0,92–1,13 A |
| Corriente de reposo con 1 A (entrada menos salida) | 30 mA | hasta 45 mA |
| Potencia en el regulador | 4,27 W | 3,8–4,6 W |
| Rendimiento | 54 % | 51–57 % |
| Disipador, a los 5 / 10 / 25 minutos | 54 / 63 / 68 °C | ±10 °C: depende de tu disipador, de su masa y del aire |
| Lengüeta, en régimen permanente | 70 °C | unos 2 °C por encima del disipador |
| Unión (calculada, no medible) | 83 °C | 75–83 °C según la `RθJC` |
| Caída mínima con 1 A | 0,5 V | hasta 0,8 V a 25 °C; hasta 1 V en todo el rango de temperatura |
| Salida en el osciloscopio | continua, sin oscilación | solo ruido: nada periódico |

## Etapa 1: montaje y comprobación sin carga

Atornilla el LM2940 al disipador con una capa fina de pasta térmica: la justa para que, al apretar, salga un poco por los bordes. Monta el circuito del esquema con los condensadores **pegados a las patillas** del regulador (a menos de 2 cm), y deja las dos resistencias de 10 Ω sin conectar: de momento, la única carga es la de 1 kΩ.

Antes de alimentar, comprueba con el óhmetro que no hay cortocircuito entre la entrada y masa ni entre la salida y masa (la salida mostrará primero poca resistencia, mientras carga el electrolítico desde el multímetro, y luego subirá). Ajusta la fuente a 9 V con 1,3 A de límite, enciende y mide la salida, la entrada y la corriente de entrada.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué una carga mínima?</summary>

La hoja del LM2940 especifica la regulación entre 5 mA y 1 A de salida, y la corriente de reposo con 5 mA. Con la salida completamente en vacío, el regulador funciona, pero ya no está en las condiciones de su tabla, y si lo comparas con ella no sabrás si la diferencia es del chip o de las condiciones. Los 5 mA de la resistencia de 1 kΩ te colocan justo en el borde de lo especificado: lo que entre de más por la fuente es la corriente de reposo del regulador, unos 10 mA.
</details>

<details class="ej" markdown="1">
<summary>Pista: la salida da 5,0 V, pero la corriente de entrada es de 60 mA</summary>

Sobran unos 45 mA. Mira dónde van: ¿hay algo más conectado a la salida (un LED, el voltímetro en la escala de corriente)? ¿Está el electrolítico al revés (un electrolítico invertido deja pasar corriente, se calienta y puede abrirse)? ¿Está alguna de las resistencias de 10 Ω conectada por un lado? Toca con el termopar los componentes, uno a uno: el que se calienta es el que consume.
</details>

## Etapa 2: la carga de 1 A

Conecta las dos resistencias de 10 Ω (con la fuente apagada) y vuelve a encender. Mide enseguida, antes de que el regulador se caliente: la tensión de entrada en las patillas del regulador (no en los bornes de la fuente: los cables caen algo), la de salida y la corriente de entrada. Calcula la corriente de salida como `V2/5 Ω` y la corriente de reposo como la diferencia; calcula la potencia de entrada, la de salida, la que se queda en el regulador y el rendimiento.

Pon el osciloscopio en la salida, con acoplamiento en alterna y 10 mV/div: tiene que verse una línea con algo de ruido, no una senoide.

<details class="ej" markdown="1">
<summary>Pista: la corriente de salida calculada no cuadra con la medida en la entrada</summary>

`V2/5 Ω` supone que las resistencias valen exactamente 10 Ω, y valen 10 Ω ±5 %, y además su valor sube algo al calentarse. Para afinar, mide con el óhmetro el paralelo de las dos, con todo frío, antes de conectarlo: con ese valor, la corriente de reposo que sale por diferencia es mucho más fiable. Y mide la tensión de salida en las propias resistencias, no en el regulador: si el cable entre los dos cae 30 mV con 1 A (son 30 mΩ, unos pocos decímetros de cable fino), lo verás.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la corriente de reposo sube de 10 a 30 mA con la carga?</summary>

El elemento de paso es un PNP: para que deje pasar 1 A por su emisor y su colector, su base tiene que sacar una corriente de `1 A/β`, que va a masa. Con una β del orden de 50 a esa corriente, son unos 20 mA de base, más lo que consume el resto del chip. La hoja de TI añade un detalle: el LM2940 tiene un circuito que reduce esa corriente cuando la diferencia entre entrada y salida pasa de unos 3 V. Por debajo (cerca de la caída mínima), el PNP se acerca a la saturación, su β cae y la corriente de reposo sube mucho más. Lo comprobarás en la etapa 4.
</details>

## Etapa 3: el calentamiento

Con la carga conectada, sujeta el termopar al disipador con cinta de Kapton, lo más cerca posible del regulador pero sin tocarlo; si tienes un segundo canal, ponlo en la parte de la lengüeta que sobresale por encima del disipador. Apunta la temperatura ambiente, enciende y pon en marcha el reloj. Anota las temperaturas cada minuto durante 25 minutos.

Al terminar, dibuja la curva y compárala con la simulación: busca el minuto en que el disipador llega al 63 % de su subida final (la constante de tiempo) y la subida final. Despeja la resistencia térmica real de tu disipador (`ΔT/P`) y la de la unión entre la lengüeta y el disipador.

<details class="ej" markdown="1">
<summary>Pista: el disipador se calienta más deprisa de lo previsto, pero llega a la misma temperatura</summary>

La temperatura final la pone la resistencia térmica (`ΔT = P·RθSA`); la velocidad, la constante de tiempo (`τ = RθSA·C`). Si la final coincide y la velocidad no, la que falla es la capacidad: tu disipador pesa menos de 30 g. Pésalo y rehaz la cuenta con `C = m × 0,90 J/(g·°C)`. Al revés, si llega más alto, su `RθSA` real es mayor que la del catálogo, que suele estar medida con el disipador vertical, en aire quieto y para una subida concreta: tumbado sobre la mesa, empeora.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sé la temperatura de la unión si no la puedo medir?</summary>

La deduces de la de la lengüeta: `Tj = Tc + P·RθJC`. Con la `RθJC` de 3 °C/W que propone la hoja, son 12,8 °C más que la lengüeta; con la de 1,1 °C/W de su tabla térmica, 4,7 °C. Lo honesto es dar el resultado como un intervalo. Fíjate en que este número es el que importa para la vida del regulador y es justo el que no se puede medir: por eso se diseña con margen (capítulo 2).
</details>

## Etapa 4: la caída mínima

Con el regulador ya caliente y la carga de 1 A, baja la tensión de la fuente de 9 V hacia abajo en pasos de 0,1 V y anota la entrada (en las patillas del regulador) y la salida. Busca la entrada a la que la salida ha caído 100 mV por debajo de su valor con 9 V: la diferencia entre las dos es la caída mínima (es la convención más habitual; la hoja no detalla su criterio). Vigila la corriente de entrada mientras tanto.

<details class="ej" markdown="1">
<summary>Pista: la caída mínima sale de 0,7 V, no de 0,5 V</summary>

Los 0,5 V son típicos a 25 °C en la unión, y tu unión está a unos 80 °C: la hoja garantiza como máximo 0,8 V a 25 °C y 1 V en todo el rango de temperatura, y su figura de la caída frente a la temperatura muestra que crece al calentarse. Además, si mides la entrada en los bornes de la fuente y no en las patillas, los cables añaden su caída con 1 A. Y verás la corriente de entrada subir: por debajo de unos 3 V de diferencia, la corriente de reposo crece (pista de la etapa 2).
</details>

## Avería

Un compañero ha montado la misma fuente. Ha puesto entre el regulador y el disipador una lámina de mica que tenía por casa, sin pasta, y el tornillo, sin arandela, se ha quedado algo flojo. Funciona bien durante unos minutos; a los ocho o nueve, la salida empieza a caer a cero y volver, una y otra vez, con unos segundos entre cada corte. Justo antes del primer corte, su termopar marca 61 °C en el disipador y 137 °C en la parte de la lengüeta que sobresale. El regulador, una vez frío, vuelve a funcionar como el primer día. ¿Qué pasa, y qué dicen sus dos temperaturas?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Es el **apagado térmico** del regulador, y sus dos temperaturas dicen dónde está el atasco del calor. Con 4,27 W, la diferencia entre la lengüeta y el disipador es de 76 °C, cuando con pasta debería ser de unos 2:

```python
p = 4.27
r_cs = (137 - 61) / p
print(round(r_cs, 1), "°C/W entre la lengüeta y el disipador")  # => 17.8 °C/W entre la lengüeta y el disipador
print(round(137 + p * 3.0), "°C en la unión")  # => 150 °C en la unión
print(round(25 + p * (3.0 + r_cs + 10.0)), "°C si llegara al equilibrio")  # => 157 °C si llegara al equilibrio
```

Casi 18 °C/W en lugar de 0,5: la mica seca y mal apretada solo toca la lengüeta y el disipador en unos pocos puntos, y el resto es aire. Con esa resistencia, la unión querría estabilizarse en 157 °C; antes, al llegar a unos 150 °C, la protección térmica corta la salida, el chip se enfría unos grados y vuelve a arrancar. Los minutos que tarda en empezar son los del disipador calentándose: la unión está siempre `P·(RθJC + RθCS)` ≈ 89 °C por encima de él, así que se apaga cuando el disipador llega a unos 61 °C, y con la constante de 270 s, eso ocurre hacia los 8,5 minutos (`−270·ln(1 − 36,2/42,7)` ≈ 508 s).

La cura: **quitar la mica**, que aquí no hace falta, porque la lengüeta del LM2940 está a masa (solo haría falta un aislante si el disipador tocara la caja u otro componente con otra tensión, y entonces, con su pasta o su lámina térmica y su casquillo). Pasta en capa fina y tornillo bien apretado, con arandela. Moraleja del capítulo 2: un disipador mal montado es peor que uno pequeño bien montado, y dos termopares, uno a cada lado de la unión, lo delatan en un minuto.
</details>

## Para ir más allá

- **Sube la entrada a 12 V.** Antes de hacerlo, calcula la potencia y la temperatura de la unión: unos 7,4 W y unos 124 °C con tu disipador de 10 °C/W, rozando los 125 °C del rango de funcionamiento de la hoja. Busca la tensión de entrada máxima para no pasar de 110 °C en la unión con 40 °C de ambiente (dentro de una caja): sale algo menos de 10 V.
- **Compara con un conmutado.** Sustituye el LM2940 por un módulo buck de 5 V con la misma carga y mide su rendimiento con 9 y con 12 V. Mide también su rizado de salida con el osciloscopio y compáralo con el del LM2940: es el precio del rendimiento (capítulo 12).
- **Un buck seguido del LM2940.** Ajusta un buck a 6 V y pon el LM2940 detrás: el regulador disipa ahora `1 V × 1 A` más su reposo, y limpia buena parte del rizado del buck. Mide el rendimiento del conjunto.
- **Mide la ESR que tolera.** Pon una resistencia de 2,2 Ω en serie con el electrolítico de salida (una ESR artificial, por encima de la ventana de 0,1–1 Ω) y mira la salida con el osciloscopio al conectar y desconectar la carga.

## Solución

<details class="ej" markdown="1">
<summary>Cálculos, simulación y por qué sale cada valor</summary>

**Tensión de salida.** El LM2940-5.0 ajusta su salida en fábrica: entre 4,85 y 5,15 V a 25 °C, y entre 4,75 y 5,25 V en todo el rango de temperatura y de carga, según su hoja. Entre la carga mínima y 1 A, la salida baja la regulación de carga: 35 mV típicos, 50 mV como máximo a 25 °C. Si con el regulador caliente baja algo más, es la deriva con la temperatura (la hoja la muestra en su figura de la salida frente a la temperatura).

**Corrientes y potencias.** Con 1 A de salida, la corriente de entrada es la de la carga más la de reposo: 1,03 A con los 30 mA típicos. La potencia de entrada es de 9,27 W, la de salida de 5 W, y la diferencia, 4,27 W, se queda en el regulador: `(9 − 5) V × 1 A` en el PNP más `9 V × 30 mA` = 0,27 W en el resto del chip. El rendimiento, 54 %, es casi el `Vsal/Vent` = 55,6 % de cualquier lineal; la corriente de reposo le quita un 3 % de lo que queda. Con la carga mínima, la corriente de reposo es de unos 10 mA, el doble de lo que consume la carga: a poca corriente, un regulador con mucho reposo tiene un rendimiento malísimo (capítulo 5).

**Temperaturas.** Es el circuito térmico del capítulo 2: tres resistencias en serie con 4,27 W. El disipador sube `4,27 × 10` = 42,7 °C sobre el ambiente; la lengüeta, `4,27 × 0,5` = 2,1 °C más; y la unión, entre `4,27 × 1,1` = 4,7 y `4,27 × 3` = 12,8 °C más. La simulación da el mismo régimen permanente (67,5 °C a los 25 minutos, a 0,2 °C del final) y la constante de tiempo de 270 s: a los 5 minutos, el disipador ha hecho el 67 % de su subida (53,6 °C), y a los 10, el 89 %. Por eso hay que esperar más de 20 minutos antes de dar por buena una temperatura «final».

La unión, a unos 83 °C en el peor caso, queda lejos de los 125 °C del rango recomendado y de los 150 °C de su máximo absoluto. Con 40 °C de ambiente, todo sube 15 °C: 98 °C, todavía bien. Con 12 V de entrada no: la potencia sube a 7,4 W y la unión, a unos 124 °C con 25 °C de ambiente.

**Caída mínima.** 0,5 V típicos con 1 A y 25 °C en la unión, 0,8 V como máximo a esa temperatura y 1 V en todo el rango, según la hoja. Con el regulador caliente, espera un valor algo mayor que el típico. Con 9 V de entrada, el margen es de 4 V: el regulador está muy lejos de quedarse sin margen, y además por encima de los 3 V a partir de los cuales su hoja dice que reduce la corriente de reposo.

**Estabilidad.** El FR-A de 47 µF y 25 V tiene 0,30 Ω de impedancia a 100 kHz, según la hoja de Panasonic: dentro de la ventana de ESR de 0,1 a 1 Ω que pide el LM2940, con margen por los dos lados (a −40 °C, la ESR de un electrolítico se multiplica, y la hoja del LM2940 lo advierte). Con 47 µF, el cero de la ESR queda en `1/(2π·0,3·47 µF)` ≈ 11 kHz.

**El diseño, revisado.** Esta fuente funciona, pero tira casi la mitad de la energía. Es un buen diseño si la entrada es de 6 o 7 V (el LM2940 necesita unos 6,25 V para garantizar la regulación con 1 A, según su hoja), si la corriente es pequeña o si hace falta una salida limpia; con 9 V y 1 A, un buck perdería menos de 1 W en lugar de más de 4. Es lo que hacen los capítulos 12 y 13.

### Detalles que merece la pena mirar

- La diferencia entre la lengüeta y el disipador es el indicador más barato de un montaje térmico: unos 2 °C con pasta, decenas de grados si algo va mal.
- La temperatura que importa (la de la unión) no se mide: se deduce, y con un intervalo, porque depende de una `RθJC` que la hoja da de dos maneras distintas.
- El rendimiento de un lineal lo fija casi entero el cociente de tensiones: ninguna mejora del circuito lo arregla.
</details>
