# Baterías y cargadores

«La batería ya no dura nada» es la queja más frecuente sobre cualquier aparato portátil, y la más mal diagnosticada. A veces la batería está gastada de verdad; a veces está sana y el problema es el cargador, el cable o un contacto; a veces la batería está bien pero su protección la ha desconectado y parece muerta; y a veces es una celda de las cuatro de un pack la que arrastra a las demás. Cambiar la batería sin saber cuál de esas es la causa sale caro, y en el caso del litio puede ser peligroso: una celda que se ha descargado de más no se «revive» a la fuerza.

Este capítulo parte de lo que ya explicaron los capítulos 23 y 24 de *Electrónica de potencia*: las tres químicas, el modelo eléctrico de una celda con su resistencia interna, el chip de protección DW01A, la carga CC/CV del TP4056, el balanceo y el contrato de USB. Aquí se mira con ojos de reparador: qué envejece dentro de una celda y cómo se nota, cómo se separa en una medida la resistencia óhmica de la polarización, por qué un pack «muerto» puede estar solo protegido, cómo se encuentra la celda débil de un pack en serie, por qué un cargador corta antes o no termina nunca, y cuándo una batería ya no se repara sino que se recicla.

!!! nota "Seguridad con las baterías de litio"
    Las normas del capítulo 23 de *Potencia* valen aquí sin excepción. **Nunca** se abre una celda, ni se cortocircuita «para ver si tiene chispa», ni se carga una hinchada, golpeada, con el envoltorio roto o descargada por debajo de su mínimo. **No se suelda** directamente a una celda: se usan portapilas o celdas con lengüetas. Una batería **hinchada** se tapa los bornes con cinta aislante, se aparta sobre una superficie no inflamable y se lleva a reciclar. Las cargas se hacen con un cargador de esa química, sobre una bandeja metálica o una baldosa y sin perderlas de vista. En este capítulo solo se mide en los bornes de las celdas, en el conector de balanceo de un pack o en un portapilas; no se abre ningún pack termosellado.

## Lo que envejece dentro de una celda

Una celda de ion de litio no se gasta como un depósito que se vacía: lo que se va perdiendo es la **capacidad de guardar** carga y la facilidad para entregarla. Los mecanismos principales los describe el capítulo 3; los dos que se notan desde fuera son estos:

- **Pérdida de litio útil.** En el primer ciclo, el electrolito reacciona con la superficie del grafito y forma una capa fina, la SEI (*solid electrolyte interphase*), que protege el electrodo pero se queda con algo de litio. Esa capa sigue creciendo despacio toda la vida de la celda, sobre todo con calor y a tensiones altas, y cada átomo de litio atrapado en ella es carga que ya no viaja. Resultado: **menos capacidad**.
- **Más resistencia.** La SEI más gruesa frena el paso de los iones, las partículas de los electrodos se agrietan con la dilatación de cada ciclo y pierden contacto, el electrolito se degrada. Resultado: **más resistencia interna**, en su parte óhmica y en su parte de polarización.

Las dos avanzan con el tiempo aunque la celda no se use (**envejecimiento de calendario**, más rápido cuanto más alta la temperatura y el estado de carga en que se guarde) y con cada ciclo (**envejecimiento por uso**, más rápido con descargas profundas, corrientes altas y cargas en frío). Es la razón de que un móvil que pasa las noches al 100 % en una mesilla caliente envejezca antes que uno que se guarda a media carga en un cajón, y de que muchos aparatos ofrezcan limitar la carga al 80 %. Muchos fabricantes dan la vida en ciclos hasta que la capacidad cae a un porcentaje de la nominal (el 80 % o el 70 %, según la hoja); el **estado de salud** (SoH, *state of health*) de una celda es su capacidad actual dividida por la nominal.

Lo que sorprende a quien repara es que la resistencia pesa **más** que la capacidad en la queja del usuario. Con el modelo de la celda del capítulo 23 de *Potencia* (la misma OCV y la red R0, R1 C1, con parámetros ilustrativos), un aparato que consume 0,5 A con picos de 3 A durante 2 s cada minuto (una radio que transmite, un flash, un motor que arranca) y se apaga cuando su tensión baja de 3,3 V:

```python
SOC = [0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1]
OCV = {
    "nimh": [1.00, 1.15, 1.20, 1.23, 1.25, 1.26, 1.27, 1.28, 1.29, 1.31, 1.34, 1.37, 1.42],
    "liion": [2.50, 3.30, 3.45, 3.55, 3.62, 3.68, 3.74, 3.82, 3.90, 3.98, 4.07, 4.12, 4.20],
}

def ocv(quimica, soc):
    """Tensión en vacío interpolada en la tabla del capítulo 23 de Potencia."""
    tabla = OCV[quimica]
    soc = min(max(soc, 0.0), 1.0)
    for i in range(len(SOC) - 1):
        if soc <= SOC[i + 1]:
            t = (soc - SOC[i]) / (SOC[i + 1] - SOC[i])
            return tabla[i] + t * (tabla[i + 1] - tabla[i])
    return tabla[-1]

class Celda:
    def __init__(self, quimica, cap_ah, r0, r1, c1, soc=1.0):
        self.quimica, self.cap = quimica, cap_ah * 3600
        self.r0, self.r1, self.c1 = r0, r1, c1
        self.soc, self.v1 = soc, 0.0

    def paso(self, i, dt):
        """Avanza dt segundos con corriente i (positiva = descarga) y da la tensión en bornes."""
        self.soc -= i * dt / self.cap
        self.v1 += dt * (i - self.v1 / self.r1) / self.c1
        return ocv(self.quimica, self.soc) - i * self.r0 - self.v1

def liion(cap=3.35, r0=0.035, r1=0.025, soc=1.0):
    return Celda("liion", cap, r0, r1, 30 / r1, soc)     # τ = R1·C1 = 30 s

def autonomia(celda, i_base=0.5, i_pico=3.0, v_corte=3.3, dt=1.0):
    """Fracción de su carga que entrega la celda y tensión en vacío que le queda al apagarse."""
    t = 0
    while True:
        i = i_pico if t % 60 < 2 else i_base
        if celda.paso(i, dt) < v_corte:
            return round(1 - celda.soc, 3), round(ocv("liion", celda.soc), 2)
        t += dt

print(autonomia(liion()))  # => (0.912, 3.42)
print(autonomia(liion(cap=3.35 * 0.85, r0=0.035 * 2.5, r1=0.025 * 2.5)))  # => (0.721, 3.61)
```

La celda nueva entrega el 91 % de su carga antes de que un pico la lleve al corte. La vieja, con un 85 % de capacidad (un SoH razonable) pero con la resistencia multiplicada por 2,5, solo entrega el 72 % de la suya: en total, `0,85 · 0,72 ≈ 61 %` de lo que daba nueva. Y se apaga con 3,61 V en vacío, una tensión que el indicador de batería traduce por «queda un 33 %». Es la queja clásica, «dice que le queda un tercio y se apaga de golpe», y su causa no es la capacidad sino la resistencia: el pico de 3 A en los 87 mΩ de la celda vieja (más su polarización) basta para tocar el corte.

Por eso la primera medida de una batería sospechosa no es su tensión en vacío, que casi no dice nada, sino **su resistencia interna**, y la segunda, si hace falta, su capacidad con una descarga completa.

![Escalera de diagnóstico de un aparato de batería. Arriba, el síntoma: dura poco, no carga o parece muerta. Primer peldaño: ¿la celda está hinchada, caliente o dañada? Si lo está, se tapan los bornes y se lleva a reciclar, sin cargarla ni probarla. Segundo peldaño: ¿hay 0 V en los bornes del pack? Si los hay, la protección ha cortado: se mide cada celda y se decide si la precarga del cargador la puede recuperar. Tercer peldaño: ¿la tensión cae mucho con un escalón de carga, medida a cuatro hilos en la celda? Si cae, la resistencia es alta: celda vieja o contacto malo. Cuarto peldaño: ¿las celdas en serie están desiguales en el conector de balanceo, con carga? Si lo están, hay una celda débil o un paralelo desconectado. Quinto peldaño: ¿el cargador corta antes o no acaba? Si es así, se mide la corriente y la tensión en la celda: hay un consumo o una resistencia entre el cargador y la celda. Si nada de eso aparece, la batería está sana y se mide el consumo del aparato con un amperímetro.](figures/18-battery-ladder.svg "La escalera de una batería: primero lo que es peligroso o engañoso, después las medidas")

## Separar la resistencia óhmica de la polarización

El capítulo 23 de *Potencia* midió la resistencia interna de una NiMH con un pulso y se quedó con la caída instantánea. Con un poco más de trabajo, la misma medida da los tres parámetros del modelo: `R0` (la caída de golpe), `R1` y `τ` (la caída lenta de la polarización). Interesan los tres porque envejecen de forma distinta: una celda con contactos internos degradados sube sobre todo `R0`; una con la química cansada, sobre todo `R1`. Y la que importa al aparato depende de cuánto duran sus picos: para un pico de un milisegundo manda `R0`; para uno de diez segundos, `R0 + R1`.

La prueba: la celda en reposo y a media carga, un **escalón** de 1 A durante 60 s (una resistencia de potencia y un interruptor, o una carga electrónica) y 180 s de reposo, leyendo la tensión **en los bornes de la celda** (a cuatro hilos: las puntas del multímetro van aparte de los cables de la corriente, como en el capítulo 22) una vez por segundo. Un multímetro con registro por USB, o un microcontrolador con un ADC y un divisor, lo hacen solos. Estas lecturas son de muestra: las genera el modelo con una celda envejecida de 60 mΩ de `R0`, 40 mΩ de `R1` y `τ` de 30 s, redondeadas al milivoltio y con medio milivoltio de ruido aleatorio con semilla fija:

```python
import math
import random

def escalon(celda, i, t_carga, t_reposo, dt=0.01, cada=1.0, ruido_mv=0.5, semilla=7):
    """Lecturas (s, V) cada `cada` segundos, redondeadas al milivoltio, con algo de ruido."""
    rng = random.Random(semilla)
    lecturas, t, siguiente = [], 0.0, 0.0
    while t < t_carga + t_reposo:
        v = celda.paso(i if t < t_carga else 0.0, dt)
        t += dt
        if t >= siguiente - 1e-9:
            lecturas.append((round(t, 2), round(v + rng.gauss(0, ruido_mv / 1000), 3)))
            siguiente += cada
    return lecturas

lecturas = escalon(liion(soc=0.5, r0=0.060, r1=0.040), 1.0, 60, 180)
v_antes = [v for t, v in lecturas if t <= 60][-1]       # última lectura con carga
v_despues = [v for t, v in lecturas if t > 60][0]       # primera sin carga, 1 s después
print(v_antes, v_despues)  # => 3.643 3.703
print(round((v_despues - v_antes) * 1000, 1))  # => 60.0
```

El salto al soltar la carga es de 60 mV: con 1 A, 60 mΩ. Pero esa primera lectura llega un segundo después del corte, y en ese segundo la polarización ya ha empezado a recuperarse; el salto mide `R0` más un poco de `R1`. Para separarlos, la recuperación lenta se ajusta a una exponencial, `v(t) = v∞ − a·e^(−t/τ)`. Tomando logaritmos, `ln(v∞ − v) = ln a − t/τ` es una recta, y una recta se ajusta por mínimos cuadrados con cuatro sumas (es el mismo ajuste del capítulo 5, con otra variable):

```python
def recta(puntos):
    """Pendiente y ordenada de la recta de mínimos cuadrados."""
    n = len(puntos)
    mx = sum(x for x, _ in puntos) / n
    my = sum(y for _, y in puntos) / n
    pendiente = sum((x - mx) * (y - my) for x, y in puntos) / sum((x - mx) ** 2 for x, _ in puntos)
    return pendiente, my - pendiente * mx

reposo = [(t - 60, v) for t, v in lecturas if t > 60]
v_inf = sum(v for _, v in reposo[-10:]) / 10            # la tensión a la que tiende
puntos = [(t, math.log(v_inf - v)) for t, v in reposo if v_inf - v > 0.004]
pendiente, ordenada = recta(puntos)
tau, a = -1 / pendiente, math.exp(ordenada)
r1 = a / (1.0 * (1 - math.exp(-60 / tau)))              # la red no llegó a cargarse del todo
r0 = (v_despues - v_antes - a * (1 - math.exp(-1 / tau))) / 1.0
print(len(puntos), round(tau, 1))  # => 67 29.8
print(round(a * 1000, 1), round(r1 * 1000, 1), round(r0 * 1000, 1))  # => 34.6 40.0 58.9
```

El ajuste devuelve `τ = 29,8 s`, `R1 = 40,0 mΩ` y `R0 = 58,9 mΩ`, frente a los 30 s, 40 y 60 mΩ con que se generaron las lecturas. Tres detalles del método:

- Solo se ajustan los puntos en que la diferencia con `v∞` es mayor de 4 mV. Más cerca, el ruido y el redondeo al milivoltio dominan y el logaritmo los amplifica: un punto a 1 mV de `v∞` con 0,5 mV de ruido puede valer la mitad o el doble.
- `R1` se corrige porque la red no se cargó del todo en los 60 s de carga: con `τ = 30 s`, llegó al `1 − e^(−2) = 86 %`. La amplitud de la recuperación, 34,6 mV, es el 86 % de `1 A · 40 mΩ`.
- `R0` se corrige restando lo que la polarización se recuperó en el primer segundo, `a·(1 − e^(−1/τ)) ≈ 1,1 mV`.

![Gráfica de las lecturas de tensión de una celda de ion de litio durante 240 s. La tensión empieza en 3,68 V con 1 A ya aplicado (60 mV por debajo de los 3,74 V en vacío), sigue bajando despacio hasta 3,643 V a los 60 s, sube de golpe a 3,703 V al quitar la carga y luego se recupera despacio hacia unos 3,737 V. Los puntos son las lecturas de muestra, una cada dos segundos; una curva continua es la exponencial ajustada a la recuperación, con τ de 29,8 s y R1 de 40 mΩ, que pasa por encima de los puntos. Un rótulo junto al salto indica R0 de unos 59 mΩ.](figures/18-step-fit.svg "Un escalón de carga separa la resistencia óhmica (el salto) de la polarización (la exponencial)")

Con la celda nueva del modelo (35 y 25 mΩ), la misma prueba daría la mitad. La regla práctica para comparar celdas: **siempre a la misma temperatura, el mismo estado de carga y la misma duración de escalón**. La resistencia sube con el frío y hacia los extremos de la carga (capítulo 23 de *Potencia*), y un escalón más corto ve menos polarización. Una celda que tiene el doble de resistencia que su gemela del mismo pack, medida en las mismas condiciones, es la sospechosa, aunque su tensión en vacío sea idéntica.

## Un pack «muerto» que solo está protegido

Un pack de una celda de litio con su protección (el DW01A y sus dos MOSFET del capítulo 23 de *Potencia*) que se ha descargado hasta 2,40 V ± 0,1 V corta la descarga, y desde fuera **mide 0 V** o casi: el MOSFET de descarga está abierto. Muchos cargadores, al ver 0 V, deciden que no hay batería y no hacen nada. El aparato parece muerto, el usuario compra otra batería y la vieja, que estaba sana, va a la basura.

Según la hoja del DW01A, la protección por sobredescarga se libera cuando la tensión de la celda vuelve a subir por encima de 3,0 V o cuando se conecta un cargador: el chip detecta la tensión del cargador en sus terminales y deja pasar la corriente de carga por el diodo interno del MOSFET de descarga hasta que la celda se recupera. Y el TP4056, si la celda está por debajo de 2,9 V, carga con una **precarga** reducida (130 mA con 1,2 kΩ en PROG, la décima parte de la corriente programada) hasta que sube. Un cargador bien hecho y una celda que **no ha bajado demasiado** se recuperan solos.

El problema es ese «demasiado». Una celda protegida a 2,4 V no se queda ahí: su propia autodescarga y la pequeña corriente del chip de protección la siguen vaciando, más deprisa cuanto más caliente se guarda. Un aparato olvidado meses en un cajón con la batería ya agotada puede llegar a tensiones muy bajas. Por debajo de cierta tensión, el colector de corriente de cobre del electrodo negativo empieza a **disolverse** en el electrolito; al volver a cargar, ese cobre se deposita en otro sitio, a veces en forma de agujas que atraviesan el separador. La celda puede cargarse aparentemente bien y desarrollar un cortocircuito interno días o ciclos después: el camino a la fuga térmica del capítulo 23 de *Potencia*. Por eso no se fuerza nunca una celda muy descargada con una fuente de laboratorio para «despertarla», aunque se pueda: se ganaría una batería y se compraría un riesgo.

El criterio práctico del reparador:

1. Medir la **celda**, no el pack. En un pack con conector de balanceo (los de varias celdas de modelismo, herramientas y algunos patinetes lo tienen), cada celda se mide ahí. En un pack de una celda sin acceso, el cargador original es la única herramienta segura: si la reconoce, la recupera con su precarga.
2. Si la celda está **por encima del umbral de precarga** de un cargador adecuado (2,9 V en el TP4056) o poco por debajo, ese cargador la recuperará. Se vigila la primera carga: si la celda se calienta más que el cargador o la carga no avanza, se para.
3. Si la celda lleva **mucho tiempo** muy descargada, o su tensión está cerca de cero, se recicla, aunque el cargador «la acepte». No hay un umbral único que valga para todas las celdas; las hojas de datos de las celdas dan su tensión mínima de descarga (2,50 V en las curvas de la NCR18650B, por ejemplo) y no garantizan nada por debajo.

Después de recuperar una celda dormida, la prueba que la rehabilita es la del escalón de la sección anterior, comparada con una gemela, y una descarga completa para medir su capacidad. Si la resistencia o la capacidad salen muy distintas, la celda no vuelve al servicio.

## La celda débil de un pack en serie

En un pack de varias celdas en serie, la corriente es la misma en todas y la capacidad del pack es la de **la peor**. El balanceo del capítulo 24 de *Potencia* corrige diferencias de estado de carga; lo que no puede corregir es una celda con menos capacidad o más resistencia que las demás. Esa celda llega antes al corte en la descarga, antes al máximo en la carga, sufre más en cada ciclo y se aleja más: es el eslabón que se rompe.

Un pack con conector de balanceo se diagnostica sin abrirlo: se mide cada celda **en vacío** y luego **con carga**, y se compara. La celda débil se delata con una tensión en vacío algo distinta al final de la descarga y una caída mucho mayor con la carga. La avería de este capítulo es un ejemplo con números.

Las celdas en **paralelo** tienen otro fallo típico. En un pack de 2S2P (dos grupos en serie, cada uno de dos celdas en paralelo), las dos celdas de un grupo se unen con una tira de níquel soldada por puntos. Si una de esas uniones se rompe (por vibración, por un golpe, por una soldadura mal hecha de fábrica), su grupo se queda con una sola celda: la mitad de capacidad y el doble de corriente por celda. El pack entero cae a la mitad de autonomía y el grupo afectado se descarga antes y cae más con carga:

```python
def grupo(celdas_activas, cap_celda=3.35, r0_celda=0.035, i_pack=4.0):
    """Capacidad del grupo en Ah y caída en su resistencia con la corriente del pack."""
    return round(celdas_activas * cap_celda, 2), round(i_pack * r0_celda / celdas_activas, 3)

print(grupo(2))  # => (6.7, 0.07)
print(grupo(1))  # => (3.35, 0.14)
```

Con 4 A, el grupo sano cae 70 mV y el que ha perdido una celda, 140 mV. En el conector de balanceo, ese grupo es el que llega primero a la tensión mínima al final de cada descarga. Lo que no tiene arreglo en casa: la unión se hace con soldadura por puntos, no con soldador (el calor de un soldador daña la celda, y está prohibido en este libro). El pack se lleva a un servicio que tenga la máquina, o se sustituye.

## NiMH en serie: la celda que se invierte

La avería del capítulo 23 de *Potencia* mostró una NiMH con 750 mΩ entre otras tres sanas. Lo que pasa después, si nadie la saca, es peor: la **inversión**. Cuando la celda débil se vacía antes que las demás, las otras siguen empujando la misma corriente a través de ella, y su tensión pasa por cero y se hace negativa: se está cargando al revés. En esa situación, el electrodo positivo produce hidrógeno, la presión interna sube, la válvula de seguridad puede abrirse y la celda pierde electrolito para siempre (el manual de Energizer sobre NiMH pide evitarlo, como recuerda el capítulo 23 de *Potencia*).

Lo que decide si llega a pasar es la tensión de corte del aparato, que mira el total. Cuatro celdas con una débil, de 1,2 Ah frente a 1,9 Ah, descargando a 1 A:

```python
def nimh(cap=1.9, r0=0.025, soc=1.0):
    return Celda("nimh", cap, r0, 0.020, 1500, soc)

def hasta_vaciar_la_debil(celdas, i, dt=1.0):
    """Minutos y tensiones de cada celda cuando la más débil llega a carga cero."""
    t = 0.0
    while min(c.soc for c in celdas) > 0:
        tensiones = [c.paso(i, dt) for c in celdas]
        t += dt
    return round(t / 60), [round(v, 2) for v in tensiones]

pack = [nimh(), nimh(), nimh(), nimh(cap=1.2, r0=0.15)]
minutos, v = hasta_vaciar_la_debil(pack, 1.0)
print(minutos, v)  # => 72 [1.21, 1.21, 1.21, 0.83]
print(round(sum(v[:3]), 2))  # => 3.63
```

A los 72 minutos la débil está vacía (el modelo pone su tensión en vacío en 1,0 V al llegar a cero, y su resistencia de 150 mΩ la baja a 0,83 V con carga; una celda real se desploma más deprisa en ese tramo). Las otras tres suman todavía 3,63 V. Un aparato con un corte de 0,9 V por celda, 3,6 V para cuatro (el valor que da el manual de Energizer como habitual), **no se para**: sigue pidiendo 1 A hasta que el total baja de 3,6 V, y para eso la débil tiene que caer a cero e invertirse unas décimas. Con 0,7 Ah de diferencia entre la débil y las sanas, puede pasar más de media hora así si el aparato se deja encendido.

![Gráfica de la tensión de cada una de cuatro celdas NiMH en serie durante una descarga a 1 A. Tres celdas sanas de 1,9 Ah empiezan en unos 1,40 V y bajan despacio por una meseta de 1,2 a 1,3 V; a los 72 minutos siguen en 1,21 V. La celda débil, de 1,2 Ah y 150 mΩ, empieza más abajo, en unos 1,27 V, baja más deprisa y a los 72 minutos llega a su carga cero, en 0,83 V con carga en el modelo. Una línea horizontal discontinua marca 0,9 V, el corte por celda de muchos aparatos, y una nota indica que las otras tres suman todavía 3,63 V, por encima de los 3,6 V del corte del pack, de modo que la débil seguirá hacia la inversión.](figures/18-nimh-reversal.svg "Cuatro NiMH en serie con una débil: cuando se vacía, las sanas aún superan el corte del aparato y la empujan hacia la inversión")

Cómo se confirma: con el aparato encendido, se mide cada celda (con puntas finas en los contactos del portapilas). Una con mucha menos tensión que las otras, o negativa, es la culpable. Al sacarla, se nota a veces más caliente que las otras, y una celda que se ha invertido muchas veces tiene la resistencia interna muy alta y la capacidad hundida. La reparación es sustituir el **juego completo** por celdas iguales, de la misma edad, y cargarlas en un cargador que las trate por separado (los de cuatro canales independientes), no en uno que las cargue en serie.

## El cargador que corta antes o no termina

Un cargador CC/CV termina cuando la corriente baja de un umbral (C/10 en el TP4056). Todo lo que se interponga entre lo que el cargador mide y lo que pasa en la celda cambia ese final, y da los dos síntomas opuestos.

**No termina nunca.** El caso del capítulo 24 de *Potencia*: el aparato está conectado a la celda mientras carga y consume más que el umbral de fin de carga, así que el chip ve siempre una corriente por encima de C/10. La celda se queda en flotación a 4,2 V indefinidamente, que es justo lo que una celda de litio no debe sufrir. La medida que lo confirma es la de entonces: la corriente del cargador (por la tensión de PROG) frente a la del aparato.

**Corta antes o tarda una eternidad.** Lo contrario aparece cuando hay **resistencia en el camino**: un portapilas con muelles oxidados, un conector flojo, un cable fino. El cargador regula 4,2 V en **su** salida; la celda ve 4,2 V menos la caída en esa resistencia. En la fase CV, la corriente baja más despacio (la resistencia de más actúa como una resistencia interna mayor) y termina con la celda menos llena. Con el modelo y el cargador del capítulo 24 de *Potencia* (1 A, 4,20 V, fin a 100 mA), desde el 20 %:

```python
def cargar(celda, i_cc, v_cv, i_fin, r_serie=0.0, dt=1.0):
    """Carga CC/CV regulando v_cv en el cargador, con r_serie hasta la celda.

    Devuelve los minutos, el estado de carga final y la tensión interna de la celda."""
    t = 0.0
    while True:
        e = ocv(celda.quimica, celda.soc) - celda.v1          # v1 < 0 al cargar
        i = min(i_cc, (v_cv - e) / (celda.r0 + r_serie))
        if i < i_fin:
            return round(t / 60), round(celda.soc, 3), round(e, 3)
        celda.paso(-i, dt)
        t += dt

for r in (0.0, 0.3, 0.5):
    print(r, cargar(liion(soc=0.2), 1.0, 4.20, 0.1, r))
```

```text
0.0 (171, 0.996, 4.197)
0.3 (244, 0.977, 4.167)
0.5 (313, 0.965, 4.147)
```

Con 0,3 Ω de más (unos muelles oxidados), la carga tarda 244 minutos en lugar de 171 y termina en el 97,7 %; con 0,5 Ω, más de cinco horas y el 96,5 %. No es peligroso (la celda nunca pasa de 4,2 V: al contrario), pero el usuario ve «tarda muchísimo en cargar» o «nunca llega al 100 %». Se confirma midiendo con carga la tensión **en el cargador** y **en los bornes de la celda** a la vez: la diferencia, dividida por la corriente, es la resistencia del camino. Se arregla limpiando o cambiando el contacto (capítulo 22).

**NiMH: el final que no se detecta.** Los cargadores rápidos de NiMH detectan el final por la pequeña caída de tensión (−ΔV) o la subida de temperatura (capítulo 24 de *Potencia*). Con celdas viejas, el pico de tensión es más plano y la caída más pequeña, y a corrientes bajas también: el detector no la encuentra. Entonces solo queda el temporizador de seguridad, y las celdas pasan el final de la carga sobrecargándose y calentándose. El síntoma: un cargador que «tarda lo mismo con pilas vacías que con pilas medio llenas» y pilas que salen calientes. La reparación no es del cargador: son las celdas, que conviene comprobar con el escalón y, si están cansadas, sustituir.

## Cuándo se recicla

Una batería no se repara: se diagnostica, se recupera si solo estaba protegida o desequilibrada, y se sustituye si no. La lista de lo que manda una celda o un pack al punto de recogida, sin pruebas ni cargas:

- **Hinchada**, por poco que sea: el gas de la descomposición del electrolito la ha deformado por dentro. Un pack de bolsa (*pouch*) que levanta la tapa del móvil o que ya no queda plano está aquí.
- **Golpeada, abollada, pinchada o con el envoltorio roto**: el separador puede estar dañado.
- **Que se calienta sola** en reposo o mucho más que sus gemelas al cargar: tiene un cortocircuito interno incipiente.
- **Con fugas** (en NiMH y alcalinas, cristales blancos en los bornes; en litio, olor dulzón).
- **Descargada por debajo de su mínimo durante mucho tiempo**, por lo dicho de la disolución del cobre.
- **Con el SoH o la resistencia fuera de lo útil para el aparato**: no es peligrosa, pero tampoco vale. Puede servir en algo que pida menos (una linterna en lugar de una herramienta), con criterio.

Antes de llevarla, se tapan los bornes con cinta aislante (una celda suelta contra otra en el contenedor puede cortocircuitarse) y se guarda en un sitio fresco, sobre algo no inflamable, hasta llevarla. Las pilas y baterías no van a la basura ni al contenedor de envases: tienen su recogida propia por ley, que explica el capítulo 25 con el reglamento europeo de baterías.

## En la mesa

Vas a comparar dos pilas NiMH AA con el escalón de carga y el ajuste de este capítulo: una nueva o poco usada y una vieja (si no tienes ninguna vieja, una alcalina usada sirve para ver la diferencia, aunque su química sea otra). Material: las dos pilas cargadas y en reposo de una hora, un portapilas para una AA, una resistencia de 2,2 Ω y 5 W (se calienta: no la toques), un interruptor, el multímetro y un reloj. Mide **a cuatro hilos**: las puntas del multímetro directamente sobre los extremos de la pila, aparte de los cables de la resistencia, para que la resistencia del portapilas no entre en la medida.

1. Anota la tensión en vacío.
2. Cierra el interruptor y lee la tensión a los 2 s, y luego cada 5 s hasta los 60 s.
3. Abre el interruptor y lee al instante y cada 5 s durante 2 minutos.
4. Calcula `R0` con el salto al soltar (dividido por la corriente, que es la tensión con carga entre 2,2 Ω) y, si tus lecturas tienen resolución suficiente, ajusta la recuperación con la función `recta` de este capítulo.
5. Repite con la otra pila.

Lo que dice el modelo para una NiMH sana (R0 de 25 mΩ, R1 de 20 mΩ, τ de 30 s) al 90 % y con 2,2 Ω:

```python
pila = nimh(soc=0.9)
v0 = pila.paso(0, 0.01)
i = v0 / (2.2 + pila.r0)
for _ in range(6000):                       # 60 s de carga, la corriente sigue a la tensión
    v = pila.paso(i, 0.01)
    i = v / 2.2
v_suelta = pila.paso(0, 0.01)
print(round(v0, 3), round(v, 3), round(i, 3))  # => 1.34 1.313 0.597
print(round((v_suelta - v) / i * 1000))  # => 25
```

Unos 0,6 A, una caída total de 27 mV en el minuto de carga y un salto al soltar de unos 15 mV, que da los 25 mΩ del modelo (el primer paso, de 10 ms, apenas ve recuperarse la polarización). Con un multímetro de 1 mV de resolución, el salto de la pila sana se mide con un ±7 % de error y la exponencial apenas se distingue del ruido; la de una pila vieja, con varias veces más resistencia, se ve bien. Espera 20–50 mΩ en la pila sana (25 mΩ a 1 kHz según la hoja de la Eneloop; menos de 50 mΩ según el manual de Energizer, capítulo 23 de *Potencia*) y bastante más en la vieja. Si las dos salen iguales y altas, revisa la medida: probablemente estás midiendo en el portapilas.

## Avería

Un altavoz portátil con un pack 2S de ion de litio (dos celdas en serie, 7,2 V nominales, con conector de balanceo de tres hilos accesible al quitar una tapa) se apaga con el volumen alto cuando su indicador dice que queda un 40 %. Recién cargado, el pack da 8,38 V. Al final de una sesión, justo después de apagarse, mides en el conector de balanceo, primero en vacío y luego con el altavoz encendido a volumen medio (1,2 A medidos con una pinza amperimétrica de continua en el cable):

| Celda | En vacío | Con 1,2 A |
|---|---|---|
| A | 3,86 V | 3,80 V |
| B | 3,38 V | 3,02 V |

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Primero, la resistencia de cada celda con la caída:

```python
for nombre, vacio, carga in (("A", 3.86, 3.80), ("B", 3.38, 3.02)):
    print(nombre, round((vacio - carga) / 1.2 * 1000))
```

```text
A 50
B 300
```

La celda A tiene 50 mΩ (contando su parte del conector y las tiras); la B, 300 mΩ: seis veces más. Y además está mucho más descargada: 3,38 V frente a 3,86 V en vacío, casi medio voltio. Las dos cosas son la firma de una **celda débil**: tiene menos capacidad (se vacía antes con la misma corriente) y más resistencia (cae más con carga). A volumen alto, con picos de varios amperios, la celda B cae por debajo del umbral de sobredescarga de la protección (2,4 V en un DW01A, o el que tenga el chip del pack) y el pack se corta, aunque la A esté a media carga. El indicador, que mira la tensión total (`3,86 + 3,38 = 7,24 V`), cree que queda un 40 %.

Que el pack recién cargado dé 8,38 V (y no 8,40) no dice nada: el cargador del pack mira el total. Si no balancea, la B puede estar sobrecargada al final de la carga, porque tiene menos capacidad y llega antes, mientras la A se queda corta (el efecto que calcula el capítulo 24 de *Potencia*); la medida que lo confirmaría es cada celda en el conector de balanceo justo al terminar una carga.

No tiene arreglo cambiando solo la celda B: las celdas de un pack tienen que ser iguales y de la misma edad, y las uniones se sueldan por puntos. Se sustituye el pack por uno nuevo del fabricante o de un proveedor serio, y el viejo, con los bornes del conector tapados, va al punto de recogida. Si la B se hubiera hinchado o se calentara, lo mismo, con más prisa.
</details>

## Resumen

- Una celda de litio envejece perdiendo litio útil (menos capacidad) y ganando resistencia; con calor, cargas altas y ciclos profundos, más deprisa. El estado de salud es la capacidad actual entre la nominal.
- La resistencia pesa más que la capacidad en la queja del usuario: en el modelo, una celda con un 85 % de capacidad y 2,5 veces la resistencia da el 61 % de la autonomía con picos de 3 A y se apaga con 3,61 V en vacío, cuando el indicador dice «un tercio».
- Un escalón de carga separa `R0` (el salto) de la polarización (`R1` y `τ`, ajustando la recuperación a una exponencial con una recta en escala logarítmica): 58,9 mΩ, 40,0 mΩ y 29,8 s frente a 60, 40 y 30 del modelo. Se mide a cuatro hilos, a la misma temperatura, carga y duración.
- Un pack con 0 V puede estar solo protegido (DW01A a 2,40 V; se libera por encima de 3,0 V o con el cargador). El cargador lo recupera con su precarga (2,9 V y C/10 en el TP4056) si la celda no ha bajado demasiado; muy descargada mucho tiempo, el cobre del negativo se disuelve y se recicla. No se fuerza nunca con una fuente.
- En serie manda la peor celda; en paralelo, una unión rota deja el grupo con la mitad de capacidad y el doble de caída. Se diagnostica en el conector de balanceo, en vacío y con carga.
- En NiMH en serie, cuando la débil se vacía las otras aún suman más que el corte del aparato (3,63 V frente a 3,6 V) y la invierten. Se sustituye el juego completo.
- Un cargador no termina si el aparato consume más que su umbral, y tarda o corta antes si hay resistencia en el camino (0,3 Ω: 244 minutos en lugar de 171 y el 97,7 %). Las NiMH viejas no dan un −ΔV que el cargador detecte.
- Hinchada, golpeada, caliente, con fugas o muy descargada mucho tiempo: al punto de recogida, con los bornes tapados.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Dos celdas 18650 del mismo modelo marcan 3,92 V en vacío. Con un escalón de 2 A, una cae a 3,84 V y la otra a 3,70 V, leyendo a los 2 s. ¿Cuál montarías en una linterna que pide 2 A y cuál en un mando a distancia? ¿Qué te falta saber?</summary>

```python
for v_carga in (3.84, 3.70):
    print(round((3.92 - v_carga) / 2 * 1000))
```

```text
40
110
```

40 mΩ y 110 mΩ (a los 2 s, la medida incluye `R0` y algo de polarización). En la linterna, con 2 A, la primera cae 80 mV y la segunda 220 mV: la segunda llegará antes al corte del driver de la linterna y dará menos luz al final, así que la linterna se queda la primera. El mando, que consume miliamperios, no nota la diferencia: ahí la segunda trabaja sin problema.

Lo que falta saber es la **capacidad**: la resistencia no la mide. Una celda con poca resistencia y poca capacidad duraría poco en la linterna igual. La prueba completa es una descarga controlada (por ejemplo, a 0,5 A hasta 2,5 V, con un medidor de capacidad o contando el tiempo) y su comparación con la hoja de datos. Y falta comprobar que las dos están en el mismo estado de carga y a la misma temperatura, porque si no la comparación no vale: con la misma tensión en vacío, es probable que sí lo estén.
</details>

<details class="ej" markdown="1">
<summary>2. Con las lecturas de muestra de este capítulo, ¿qué `R0` sale si en lugar de la lectura de 1 s después usas una de 10 s después, sin corregir? ¿Y qué error se comete?</summary>

A los 10 s de soltar, la polarización ya se ha recuperado una buena parte, y el salto aparente es mucho mayor que el óhmico:

```python
v_10 = [v for t, v in lecturas if t > 60][9]           # la décima lectura sin carga
r0_10 = (v_10 - v_antes) / 1.0
print(round(r0_10 * 1000, 1))  # => 70.0
print(round(a * (1 - math.exp(-10 / tau)) * 1000, 1))  # => 9.9
```

Saldrían unos 70 mΩ en lugar de 59: un 19 % de más. La diferencia es casi exactamente lo que la exponencial ajustada dice que se recupera en 10 s, `a·(1 − e^(−10/τ)) ≈ 9,9 mV`. Por eso, sin un registrador rápido, la lectura «al instante» con el multímetro tiende a exagerar la resistencia óhmica, y por eso conviene medir siempre con el mismo retraso al comparar celdas (o corregir con el ajuste, como en el capítulo). Las hojas de datos dan la resistencia a 1 kHz precisamente para no ver nada de la polarización.
</details>

<details class="ej" markdown="1">
<summary>3. Un cliente trae una bicicleta eléctrica cuya batería «no carga»: el cargador enciende su luz verde (carga terminada) a los pocos segundos de conectarlo, y la bicicleta no arranca. El pack tiene 10 grupos en serie y un conector de balanceo de servicio. ¿Qué mides, en qué orden, y qué no haces?</summary>

Lo que **no** haces: abrir el pack termosellado, puentear la protección para que el cargador «entre», o cargar con una fuente de laboratorio. Un pack de 10S de bicicleta guarda cientos de vatios-hora; un error se paga con un incendio. Si el pack está hinchado, golpeado o huele, ni lo mides: se aparta y va a un servicio técnico o a reciclar.

Lo que sí:

1. La tensión en los bornes del pack: si es cero o casi, la protección (el BMS) ha cortado. El cargador ve 0 V, decide que no hay batería o que está llena y enciende el verde.
2. Cada grupo en el conector de balanceo. Si todos están algo por debajo de su mínimo y parecidos entre sí, el pack se descargó entero y la protección actuó: muchos BMS se rearman al conectar el cargador, otros piden un procedimiento del fabricante. Si **un** grupo está muy por debajo de los demás y el resto está bien, ese grupo es débil o tiene una celda desconectada: el BMS corta por él.
3. Con el cargador conectado, si el BMS se rearma, la corriente de carga y la evolución de cada grupo durante los primeros minutos, vigilando la temperatura.

Un grupo muy por debajo de los demás no se recupera con cargas: es una reparación de taller (sustituir el grupo con celdas iguales y soldadura por puntos, y rebalancear) o un pack nuevo. Y si el pack lleva meses con algún grupo cerca de cero, se recicla.
</details>
