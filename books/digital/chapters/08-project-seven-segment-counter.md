# Proyecto de mesa: contador con display de 7 segmentos

En este proyecto vas a construir, sin microcontrolador, un contador que cuenta de 0 a 9 en un display de 7 segmentos, un número por segundo más o menos, y vuelve a empezar. Cuatro chips: un 74HC14 que hace de reloj, un 74HC161 que cuenta, un 74HC00 que le dice cuándo volver a 0 y un CD74HC4511 que traduce el número binario a segmentos. Es la primera parte del libro entera en una placa de prototipos: entradas Schmitt y un oscilador RC, un contador síncrono, una máquina de estados con sus estados imposibles, lógica combinacional y LED con su resistencia. Y una decisión de diseño con consecuencias: volver a 0 de forma síncrona o asíncrona.

Repasa antes los umbrales del 74HC14 y la corriente de una salida 74HC (capítulo 6), los contadores y el tiempo de *setup* (capítulo 4), los *glitches* (capítulo 3) y los estados imposibles (capítulo 5). Del libro *Circuitos*, el LED y su resistencia (capítulo 25) y la carga de un RC (capítulo 14).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: calcula tú los valores esperados antes de medir y compáralos con lo que mides. Si algo no cuadra, el razonamiento para averiguar por qué es la parte más valiosa del proyecto.

    **Seguridad**: todo funciona a 5 V de un cargador USB o de los pines 5V y GND de tu placa con ATmega328P conectada por USB (sin usar el microcontrolador). Nada de 230 V. Monta y cambia cables **sin alimentación**. El condensador electrolítico tiene polaridad (la banda marca el negativo). Un chip que se calienta al tacto tiene algo mal conectado: desconecta y revisa.

## Lo que necesitas

- **Chips**: un 74HC14 (seis inversores Schmitt), un 74HC161 (contador síncrono de 4 bits), un 74HC00 (cuatro NAND) y un CD74HC4511 (decodificador BCD a 7 segmentos). El CD4511B, de la serie 4000, tiene la misma patilla pero otras características: los cálculos son para el HC4511 (Texas Instruments, SCHS279E).
- **Un display de 7 segmentos de cátodo común**, rojo. Los valores esperados usan el Kingbright SC56-11EWA (0,56 pulgadas): 1,9 V típicos y 2,3 V máximos por segmento a 10 mA, 30 mA de máximo absoluto. Si el tuyo es de **ánodo común**, el 4511 no sirve (sus salidas dan corriente, no la absorben).
- **Resistencias** (±5 %): siete de 680 Ω para los segmentos, cinco más de 680 Ω para los LED de control, una de 100 kΩ para el reloj y una de 10 kΩ para el *reset*.
- **Condensadores**: 10 µF electrolítico (16 V o más; tolerancia típica ±20 %) para el reloj y cuatro de 100 nF cerámicos para desacoplar cada chip.
- **Cinco LED** rojos de 5 mm (uno para el reloj, cuatro para ver las salidas del contador), un pulsador, la placa de prototipos y cables.
- **Multímetro**. El analizador lógico (capítulo 19) es opcional, y muy útil en la etapa 3.

## El circuito

El 74HC14 genera el reloj; el 74HC161 cuenta sus flancos; el 74HC00 detecta el 9 y ordena volver a 0; el 4511 convierte la cuenta en segmentos. Las conexiones, chip a chip (VCC = 5 V; cada chip, además, con su condensador de 100 nF entre VCC y masa, junto a sus patillas):

| Chip | Patillas |
|---|---|
| 74HC14 | 14 a VCC, 7 a masa. Oscilador: 100 kΩ de la 2 (1Y) a la 1 (1A), y 10 µF de la 1 a masa. La 2 va al reloj del contador y a la 3 (2A); de la 4 (2Y), un LED con 680 Ω a masa. Entradas libres 5, 9, 11 y 13 a masa. |
| 74HC161 | 16 a VCC, 8 a masa. 2 (CLK) desde la 2 del 74HC14. 1 (CLR) a VCC por 10 kΩ, y el pulsador de la 1 a masa. 3, 4, 5 y 6 (A–D, el valor que se carga) a masa. 7 (ENP) y 10 (ENT) a VCC. 9 (LOAD) desde la 3 del 74HC00. Salidas QA 14, QB 13, QC 12, QD 11; cada una con un LED y 680 Ω a masa. |
| 74HC00 | 14 a VCC, 7 a masa. 1 y 2 desde QA y QD; la salida, la 3. Entradas libres 4, 5, 9, 10, 12 y 13 a masa. |
| CD74HC4511 | 16 a VCC, 8 a masa. D0 (7) desde QA, D1 (1) desde QB, D2 (2) desde QC, D3 (6) desde QD. LT (3) y BL (4) a VCC, LE (5) a masa. Salidas a 13, b 12, c 11, d 10, e 9, f 15, g 14, cada una con 680 Ω al display. |
| SC56-11EWA | a 7, b 6, c 4, d 2, e 1, f 9, g 10; cátodos comunes 3 y 8 a masa; el punto (5), sin conectar. |

Las patillas salen de las hojas de datos de Texas Instruments (SCLS085L para el 74HC14, SCLS297D para el 74HC161, SCHS279E para el 4511) y de Kingbright para el display: compruébalas con las de tus chips, que pueden ser de otro fabricante con otra referencia.

## Las medidas esperadas

**El reloj.** El inversor Schmitt con una resistencia de su salida a su entrada y un condensador a masa oscila: con la salida a 5 V, C se carga por R hasta VT+; la salida cae a 0 y C se descarga hasta VT−; vuelta a empezar. Cada semiperiodo es un tramo de la exponencial del capítulo 14 de *Circuitos*. Con los umbrales estimados para 5 V del capítulo 6 (interpolados entre las columnas de 4,5 V y 6 V de la hoja de datos), y comprobando la fórmula contra una integración paso a paso:

```python
import math

def a_5v(v45, v6):                       # estimación entre las columnas de 4,5 V y 6 V
    return v45 + (v6 - v45) * (5 - 4.5) / (6 - 4.5)

SUBE = (a_5v(1.55, 2.1), a_5v(2.5, 3.3), a_5v(3.13, 4.2))    # VT+ mín, típ, máx
BAJA = (a_5v(0.9, 1.2), a_5v(1.6, 2.0), a_5v(2.45, 3.2))     # VT-
HIST = (a_5v(0.4, 0.5), a_5v(2.1, 2.5))                      # histéresis mín, máx

def periodo(rc, sube, baja, vcc=5.0):
    carga = math.log((vcc - baja) / (vcc - sube))     # salida a 5 V: de VT- a VT+
    descarga = math.log(sube / baja)                  # salida a 0 V: de VT+ a VT-
    return rc * (carga + descarga)

def simular(rc, sube, baja, dt=1e-5):    # la misma física, paso a paso
    v, salida, t, cruces = 0.0, 5.0, 0.0, []
    while len(cruces) < 5:
        v += (salida - v) / rc * dt
        t += dt
        if salida == 5.0 and v >= sube:
            salida = 0.0
            cruces.append(t)
        elif salida == 0.0 and v <= baja:
            salida = 5.0
    return cruces[4] - cruces[3]

RC = 100e3 * 10e-6
print(f"{periodo(RC, SUBE[1], BAJA[1]):.3f} s")  # => 0.848 s
print(f"{simular(RC, SUBE[1], BAJA[1]):.3f} s")  # => 0.848 s
print(f"{1 / periodo(RC, SUBE[1], BAJA[1]):.2f} Hz")  # => 1.18 Hz

# Peor caso: umbrales dentro de sus márgenes (con la histéresis posible), R ±5 % y C ±20 %
extremos = [periodo(1.0, s / 100, b / 100)
            for s in range(173, 350) for b in range(100, 271)
            if HIST[0] <= (s - b) / 100 <= HIST[1]]
f_min = 1 / (max(extremos) * RC * 1.05 * 1.2)
f_max = 1 / (min(extremos) * RC * 0.95 * 0.8)
print(f"{f_min:.1f} a {f_max:.1f} Hz")  # => 0.4 a 3.7 Hz
```

Con umbrales típicos, 1,18 Hz; en el peor caso, cualquier cosa entre 0,4 y 3,7 Hz. Ese margen no es un error de cálculo: los umbrales del 74HC14 varían mucho de un chip a otro, y el electrolítico tiene ±20 %. El oscilador RC es para «más o menos un segundo»; para medir el tiempo hace falta un cristal (capítulo 4).

**El contador y el decodificador.** El 74HC161 cuenta en cada flanco de subida. Cuando llega a 9 (1001), QA y QD valen 1 a la vez por primera vez, la NAND pone LOAD a 0, y en el **siguiente** flanco el contador carga el 0000 de sus entradas A–D en lugar de contar. La tabla del 4511 es la tabla 7-1 de su hoja de datos (fíjate en que el 6 no tiene el segmento a y el 9 no tiene el d: sin «colas»):

```python
SEGMENTOS = {     # CD74HC4511, tabla 7-1; de 10 a 15, display apagado
    0: "abcdef", 1: "bc", 2: "abdeg", 3: "abcdg", 4: "bcfg",
    5: "acdfg", 6: "cdefg", 7: "abc", 8: "abcdefg", 9: "abcfg",
}

def contador(pulsos, q=0):
    cuentas = []
    for _ in range(pulsos):
        load = 1 - ((q & 1) & (q >> 3 & 1))      # NAND(QA, QD): 0 solo si QA = QD = 1
        q = 0 if load == 0 else (q + 1) % 16     # LOAD a 0: carga 0000 en el flanco
        cuentas.append(q)
    return cuentas

print(contador(12))  # => [1, 2, 3, 4, 5, 6, 7, 8, 9, 0, 1, 2]
print(contador(4, q=12))  # => [13, 0, 1, 2]
print([len(SEGMENTOS[n]) for n in range(10)])  # => [6, 2, 5, 5, 4, 5, 5, 3, 7, 5]
```

La segunda línea es la máquina de estados del capítulo 5 enfrentada a un estado imposible: al encender, el 74HC161 puede despertar con cualquier valor. Desde el 12 pasa al 13, donde QA = QD = 1, y vuelve al 0. Desde 10, 11, 14 o 15 pasa lo mismo: en dos pulsos como mucho el contador está en la secuencia buena, y mientras tanto el 4511 deja el display apagado.

**Las corrientes.** El 4511 garantiza al menos 3,98 V de salida alta dando 4 mA a 4,5 V y 25 °C, y 3,84 V hasta 85 °C (tabla 5.5 de su hoja de datos): una resistencia de salida equivalente de 130 y 165 Ω en el peor caso. A 5 V el transistor de salida es algo mejor, así que las corrientes reales serán algo mayores que las de este cálculo:

```python
R_SAL_25 = (4.5 - 3.98) / 0.004      # peor caso a 25 °C
R_SAL_85 = (4.5 - 3.84) / 0.004      # peor caso hasta 85 °C
print(round(R_SAL_25), round(R_SAL_85))  # => 130 165

def i_segmento(vf, r, r_sal):
    return (5.0 - vf) / (r + r_sal)

nominal = i_segmento(1.9, 680, R_SAL_25)
casos = [i_segmento(vf, r, rs) for vf in (1.9, 2.3)
         for r in (680 * 0.95, 680 * 1.05) for rs in (0, R_SAL_85)]
print(f"{nominal * 1000:.2f} mA")  # => 3.83 mA
print(f"{min(casos) * 1000:.1f} a {max(casos) * 1000:.1f} mA")  # => 3.1 a 4.8 mA
print(f"{nominal * 680:.2f} V en la resistencia")  # => 2.60 V en la resistencia
print(f"{7 * nominal * 1000:.1f} mA con el 8; {7 * max(casos) * 1000:.1f} mA como mucho")  # => 26.8 mA con el 8; 33.6 mA como mucho
print(f"{4.7 * nominal * 1000:.0f} mA de media en los segmentos")  # => 18 mA de media en los segmentos
```

Con el 8, el 4511 da como mucho 34 mA por su VCC, por debajo de los ±50 mA de su máximo absoluto (tabla 5.1), y cada segmento queda muy lejos de los 30 mA del display. Los 4,7 segmentos de media salen de la última lista del bloque anterior. Los chips sin carga gastan como mucho 0,2 mA entre todos (I_CC máxima de 20, 80, 20 y 80 µA), y cada LED de control, unos 4 mA cuando luce: en total, unos 25–35 mA, nada para un puerto USB.

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Frecuencia del reloj (cuenta los destellos en 30 s) | 1,18 Hz (35 en 30 s) | 0,4–3,7 Hz |
| Tensión en C del reloj (multímetro, valor medio) | entre 1,7 y 2,8 V, oscilando | sube y baja entre VT− y VT+ de tu chip |
| Secuencia en el display | 0, 1, …, 9, 0 | sin cifras de más ni huecos |
| LOAD (patilla 9 del 74HC161) | 0 V mientras se ve el 9; 5 V en las demás | por debajo de 0,1 V y por encima de 4,9 V |
| Corriente por segmento | 3,8 mA | 3,1–4,8 mA |
| Tensión en la resistencia de un segmento encendido | 2,6 V | 2,2–3,1 V |
| Tensión en un segmento encendido | algo menos de 1,9 V | hasta 2,3 V (la hoja da 1,9 y 2,3 V a 10 mA; a 4 mA, menos) |
| Corriente total con el 8 en el display | unos 27 mA más los LED de control | hasta 34 mA en el 4511 |

## Etapa 1: el reloj

Monta solo el 74HC14 con su desacoplo, la resistencia de 100 kΩ, el condensador de 10 µF y el LED de 2Y. El LED parpadea más o menos una vez por segundo: cuenta los destellos durante 30 s. Con el multímetro en el condensador verás la tensión subir y bajar entre los umbrales de tu chip (el multímetro tarda en reaccionar: no esperes leer los extremos exactos). El LED va en la segunda puerta para que la salida del oscilador, 1Y, solo mueva entradas y la resistencia: poca carga y flancos limpios.

<details class="ej" markdown="1">
<summary>Pista: por qué tiene que ser un 74HC14 y no un 74HC04</summary>

El oscilador funciona gracias a la histéresis: la entrada tiene que llegar hasta VT+ para que la salida caiga, y bajar hasta VT− para que suba. Con un solo umbral (74HC04), la entrada se quedaría en el umbral, con la salida a medias, y el chip oscilaría a alta frecuencia y de forma errática, o se quedaría consumiendo en la zona lineal (capítulo 2). Además, la entrada recibe una rampa de cientos de milisegundos, y el 74HC04 pide flancos de menos de 500 ns (capítulo 6). La salida del 74HC14, en cambio, tiene flancos rápidos (15 ns como máximo a 4,5 V, tabla 5.7): un reloj limpio para el contador.
</details>

## Etapa 2: un contador hasta 15

Añade el 74HC161 con su desacoplo y los cuatro LED de las salidas QA–QD, pero **conecta LOAD (patilla 9) a VCC** de momento: sin carga, cuenta de 0 a 15 y vuelve a 0 solo, porque es un contador de 4 bits. Las entradas de habilitación ENP y ENT a VCC, A–D a masa y CLR a VCC por la resistencia de 10 kΩ, con el pulsador a masa.

Lee los LED como un número binario (QA es el bit de menos peso): 0000, 0001, 0010… Pulsa el botón: todo a 0 en el acto, sin esperar al reloj. CLR es una entrada **asíncrona** (descripción del 74HC161: «*the clear function […] is asynchronous*»): manda sobre todo lo demás. Para un *reset* manual es perfecta; en la etapa 3 verás por qué no lo es para volver a 0 desde el 10.

<details class="ej" markdown="1">
<summary>Pista: el contador cuenta de dos en dos o hace cosas raras</summary>

Revisa primero las entradas sin conectar: ENP, ENT, LOAD, CLR y A–D tienen que estar todas unidas a algo. Una entrada CMOS al aire lee lo que quiere (capítulo 6), y la hoja de datos lo dice expresamente en la nota de las condiciones recomendadas: todas las entradas sin usar, a VCC o a masa. Después, el desacoplo: sin el condensador de 100 nF junto al chip, cada flanco de las salidas mueve la alimentación, y el reloj puede verlo como un flanco más. Si usas un pulsador como reloj en lugar del oscilador, sus rebotes son flancos de verdad (capítulo 4): necesita su antirrebote (capítulo 6).
</details>

## Etapa 3: de 0 a 9, la vuelta síncrona

Quita el cable de LOAD a VCC, monta el 74HC00 y lleva su salida (patilla 3) a LOAD. Sus entradas, QA y QD. Ahora el contador da 0, 1, …, 9 y vuelve al 0. Con el multímetro en la patilla 9 verás 5 V casi todo el rato y 0 V mientras los LED muestran 1001.

Hay otra forma muy extendida de hacerlo, y es la que verás en muchos esquemas: detectar el 10 (1010) con una NAND de QB y QD y llevarla a **CLR**. También cuenta de 0 a 9. Pero su funcionamiento depende de una carrera:

- En el flanco del 9 al 10, las salidas cambian y, tras el retardo de la NAND (9 ns típicos y 23 ns máximos a 4,5 V en el 74HC00, SCLS181H, tabla 6.7), CLR baja.
- CLR pone a 0 los biestables, y en cuanto QB o QD llegan a 0 (21 ns típicos, hasta 53 ns, de CLR a Q en el 74HC161), la NAND vuelve a subir y **termina su propio pulso**.
- El 74HC161 exige que CLR esté a 0 al menos 20 ns (tabla de tiempos, de −40 a 85 °C). Y la duración del pulso es la suma de dos retardos de los que la hoja de datos solo da típicos y máximos, **nunca mínimos**. Con chips rápidos, el pulso puede salir más corto de lo que el chip necesita, y algún biestable no se borra: el contador salta, por ejemplo, del 10 al 8.

Además, el contador pasa unos nanosegundos por el 10, y cualquier cosa que mire sus salidas lo verá: con el 4511 no se nota (apaga el display para los códigos de 10 a 15), pero si esas salidas fueran a otro circuito síncrono o a una interrupción, sería un *glitch* de los que no se pueden ignorar (capítulos 3 y 7).

La versión síncrona no tiene carrera: LOAD baja durante todo el 9 (casi un segundo), y el contador carga el 0 en un flanco de reloj, como cualquier otro cambio de estado. Solo tiene que cumplirse el *setup* de LOAD antes del flanco: 34 ns como mínimo a 4,5 V (tabla de tiempos del 74HC161), frente a casi un segundo de margen.

<details class="ej" markdown="1">
<summary>Pista: por qué se detecta el 9 con solo dos bits</summary>

Porque el contador nunca pasa de 9: de los números de 0 a 9, el único con QA = 1 y QD = 1 a la vez es el 9 (1001). Los otros que lo cumplen (11, 13 y 15) no deberían aparecer nunca, y si aparecen al encender, la misma NAND los manda a 0 en uno o dos pulsos (el bloque de Python de «Las medidas esperadas»). Es la técnica de los estados «indiferentes» del mapa de Karnaugh (capítulo 3), pero comprobando que los estados indiferentes no se quedan atrapados (capítulo 5).
</details>

## Etapa 4: el decodificador y el display

Monta el CD74HC4511 con su desacoplo, las siete resistencias de 680 Ω y el display. LT y BL son entradas activas a nivel bajo: a VCC, no hacen nada. LE a masa deja el *latch* transparente: la salida sigue a la entrada. El display muestra la cuenta.

Comprueba la tabla de medidas: la corriente de un segmento (abre el cable entre la resistencia y el display y pon el amperímetro en serie, con la cuenta parada en el 8; para pararla, quita el cable del reloj), la tensión en su resistencia y en el segmento. Luego lleva LT a masa un momento: deben encenderse los siete segmentos, sea cual sea la cuenta. Es la **prueba de lámparas** que el 4511 trae para eso, y la usarás en la avería.

Sin el 4511, cada segmento es una función lógica de cuatro entradas. Con los códigos de 10 a 15 como indiferentes, salen siete expresiones (por mapas de Karnaugh, capítulo 3); comprobarlas con la tabla de la hoja de datos cuesta cinco líneas:

```python
def segmentos_con_puertas(n):
    a_, b_, c_, d_ = n & 1, n >> 1 & 1, n >> 2 & 1, n >> 3 & 1   # A = QA ... D = QD
    na, nb, nc = 1 - a_, 1 - b_, 1 - c_
    activos = {
        "a": d_ | (nc & na) | (b_ & a_) | (c_ & a_),
        "b": nc | (nb & na) | (b_ & a_),
        "c": nb | a_ | c_,
        "d": (nc & na) | (b_ & na) | (nc & b_) | (c_ & nb & a_),
        "e": na & (nc | b_),
        "f": d_ | (nb & na) | (c_ & nb) | (c_ & na),
        "g": d_ | (nc & b_) | (c_ & nb) | (b_ & na),
    }
    return "".join(s for s, v in activos.items() if v)

print(all(segmentos_con_puertas(n) == SEGMENTOS[n] for n in range(10)))  # => True
```

Unas veinte puertas y cuatro inversores: tres o cuatro chips 74HC más. Por eso existe el 4511, que además da corriente suficiente para un segmento.

<details class="ej" markdown="1">
<summary>Pista: por qué una resistencia por segmento y no una sola en el cátodo</summary>

Cada segmento es un LED, y la corriente de un LED la fija su resistencia en serie (capítulo 25 de *Circuitos*). Con una sola resistencia en el cátodo común, la corriente total es casi la misma tenga el número los segmentos que tenga, y se reparte entre los encendidos: el 1 brilla mucho y el 8, poco. Y se reparte mal: el segmento con menor V_F se lleva más. Es una de las averías de este proyecto.
</details>

## Avería

Tres montajes, tres síntomas. Antes de abrir la solución de cada uno, decide qué medirías y qué valor esperarías.

**A.** El segmento e no se enciende nunca: al 0, al 2, al 6 y al 8 les falta el trazo inferior izquierdo. Con LT a masa, se encienden seis segmentos: el e sigue apagado.

**B.** El display cuenta de 0 a 9, se queda **apagado seis pulsos** y vuelve al 0. Los LED de control muestran 1010, 1011… hasta 1111 durante el apagón. El multímetro en la patilla 9 del 74HC161 marca 5,0 V todo el rato, también durante el 9.

**C.** El 1 se ve bien; el 8, muy tenue, y unos segmentos del 8 más que otros. El amperímetro en el cátodo común marca casi lo mismo con el 8 que con el 1, algo más de 4 mA.

<details class="ej" markdown="1">
<summary>Solución de la avería A</summary>

Con LT a masa, el 4511 pone todas sus salidas a 1: si el e sigue apagado, el fallo está **después** de la lógica (salida, resistencia, cable o segmento). Mide con LT a masa: en la patilla 9 del 4511, casi 5 V; en el lado del display de la resistencia, menos de 2,3 V. Con 5 V en los dos extremos no pasa corriente: el cable al display está suelto o en otra patilla (la e del SC56-11EWA es la 1, en la esquina; es fácil desplazarse una fila). Con 0 V en la patilla 9, la salida del 4511 está dañada o en cortocircuito. Si todo está bien, prueba el segmento con el multímetro en modo diodo en sus patillas: puede haberse quemado por un error anterior sin resistencia.
</details>

<details class="ej" markdown="1">
<summary>Solución de la avería B</summary>

El contador llega a 15: no carga el 0 al pasar por el 9. El 4511 apaga el display para los códigos 10–15 (tabla 7-1), por eso el apagón dura seis pulsos. LOAD a 5 V durante el 9 dice que la orden de carga no llega. Mide la salida de la NAND (patilla 3 del 74HC00) durante el 9: si está a 0 V, el cable de la 3 a la 9 está mal; si está a 5 V, mira sus entradas (1 y 2), que deberían estar las dos a 5 V con 1001. En este montaje, LOAD estaba unido a VCC: es el puente de la etapa 2, que se quedó puesto, o el de ENT (patilla 10, justo al lado) que se pinchó una fila más allá. Con LOAD a VCC y la salida de la NAND también conectada a él, la NAND habría peleado contra la alimentación durante el 9: una salida *push-pull* contra VCC (capítulo 6). Quita el puente y la NAND manda.
</details>

<details class="ej" markdown="1">
<summary>Solución de la avería C</summary>

El montaje tiene **una sola resistencia** de 680 Ω entre los cátodos y masa, y los segmentos van directos del 4511 al display. La corriente total la fija esa resistencia, y apenas depende de cuántos segmentos haya encendidos:

```python
R_COMUN = 680
for n in (2, 7):                                   # el 1 y el 8
    total = (5.0 - 1.9) / (R_COMUN + R_SAL_25 / n)
    print(f"{n} segmentos: {total * 1000:.2f} mA en total, {total / n * 1000:.2f} mA cada uno")
```

```text
2 segmentos: 4.16 mA en total, 2.08 mA cada uno
7 segmentos: 4.44 mA en total, 0.63 mA cada uno
```

Con el 8, cada segmento recibe un tercio de lo que recibe con el 1, y además el reparto no es igual: los segmentos en paralelo se reparten según su V_F, y el de V_F más baja se lleva más (por eso unos brillan más que otros). Es lo que marca el amperímetro: casi la misma corriente total para dos y para siete segmentos. La solución es la de la etapa 4: una resistencia por segmento.
</details>

## Para ir más allá

- **Dos cifras**: un segundo 74HC161, 4511 y display, con el mismo reloj; la salida de la NAND, invertida, habilita el ENT del segundo durante el 9. ¿Por qué no deberías usarla como reloj del segundo contador?
- **Decodificador con puertas**: monta uno o dos segmentos con las ecuaciones de la etapa 4.
- **De 0 a 5**: cambia la lógica de carga (las decenas de un reloj de minutos).
- **Con el analizador lógico** (capítulo 19): captura QA, QD, LOAD y el reloj, y mide el *setup* real de LOAD.

## Solución

<details class="ej" markdown="1">
<summary>Cálculos, decisiones y por qué cada valor</summary>

- **Reloj**: 100 kΩ y 10 µF dan RC = 1 s; con los umbrales típicos estimados para 5 V (VT+ ≈ 2,77 V, VT− ≈ 1,73 V), cada ciclo carga C de 1,73 a 2,77 V hacia 5 V (0,38 RC) y lo descarga de 2,77 a 1,73 V hacia 0 V (0,47 RC): 0,848 s, 1,18 Hz. La integración paso a paso da lo mismo, lo que confirma la fórmula. El margen de 0,4 a 3,7 Hz sale de recorrer todos los umbrales que permite la hoja de datos (con la histéresis entre su mínimo y su máximo) y de las tolerancias de R y C. Si tu chip da 2 Hz, está bien.
- **Vuelta a 0 síncrona** con LOAD y NAND(QA, QD): el cambio ocurre en un flanco, con casi un segundo de *setup*. La asíncrona con CLR depende de la duración de un pulso que la hoja de datos no garantiza, y pasa por el estado 10.
- **Estados imposibles**: cualquier valor de 10 a 15 al encender vuelve a la secuencia en dos pulsos como mucho, comprobado con el modelo en Python. El 4511 los muestra en blanco.
- **680 Ω por segmento**: con el VOH garantizado del 4511 a 4 mA (resistencia de salida de 130–165 Ω en el peor caso) y la V_F del display, 3,8 mA nominales y de 3,1 a 4,8 mA en el peor caso. Es la corriente para la que el 4511 garantiza su tensión de salida; más corriente da más brillo pero deja de estar garantizada (la hoja solo promete hasta 10 mA a 6 V). Siete segmentos, 34 mA como mucho, por debajo de los 50 mA del VCC del chip.
- **LED de control con 680 Ω**, los mismos 4 mA desde salidas 74HC; **desacoplo** de 100 nF por chip, para que los flancos no muevan la alimentación; y **ninguna entrada al aire** (capítulo 6).
</details>
