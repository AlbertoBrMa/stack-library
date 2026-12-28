# El control de la frecuencia

Una red de corriente alterna no almacena energía eléctrica: lo que se consume en cada instante se está generando en ese mismo instante. Cuando el equilibrio se rompe (se dispara una central, se conecta una fábrica, una nube tapa un parque solar), la diferencia sale de la energía cinética de todos los rotores síncronos a la vez, y la señal de que eso está pasando es la **frecuencia**: si falta generación, los rotores frenan y la frecuencia baja; si sobra, sube. Por eso la frecuencia es la variable que la red entera mira para saber si va bien, y su control es un lazo repartido por todo un continente, con tres niveles que actúan en segundos, en minutos y en un cuarto de hora.

El capítulo 17 de *Máquinas eléctricas y accionamientos* contó la idea: la derivada inicial de la frecuencia depende de la inercia (el RoCoF), y luego el estatismo de los reguladores de velocidad reparte el desequilibrio. Aquí vas a construir el modelo de un área de control y simularlo, a ver qué decide el punto más bajo de la frecuencia (el *nadir*), a programar la regulación secundaria de dos áreas conectadas por una línea, con su error de control de área, y a ver qué reservas exige el operador español y por qué. Al final, el apagón del 28 de abril de 2025 visto desde la frecuencia, con lo que dice el informe final de los expertos de ENTSO-E y nada más.

## Una sola frecuencia para todo un sistema

Todas las máquinas síncronas de un sistema interconectado giran a la misma frecuencia eléctrica en régimen permanente; en el capítulo 21 viste que, durante un transitorio, cada una oscila a su manera alrededor del **centro de inercia**. Para el control de frecuencia, que mira lo que pasa en segundos y minutos, esas oscilaciones se promedian y queda una sola ecuación de oscilación para todo el sistema (capítulo 20), con la energía cinética de todos los rotores:

```text
(2·Ec / f0) · d(Δf)/dt = ΔPgen − ΔPcarga          (Ec en MW·s, potencias en MW, Δf en Hz)
```

con `Ec = Σ Hi·Si`, la energía cinética almacenada. En el primer instante tras perder una central, los reguladores todavía no han hecho nada, y la pendiente de la frecuencia (el **RoCoF**, *rate of change of frequency*) solo depende del tamaño del desequilibrio y de esa energía:

```python
import math

F0 = 50.0

def rocof(perdida_mw, energia_cinetica_mws):
    """Pendiente inicial de la frecuencia (Hz/s) tras perder esa generación."""
    return -perdida_mw * F0 / (2 * energia_cinetica_mws)

EC_IBERIA = 119_474   # MW·s, estimada por ENTSO-E a las 12:30 del 28-4-2025
print(round(rocof(1000, EC_IBERIA), 3), "Hz/s")  # => -0.209 Hz/s
```

La energía cinética es la que estima el informe final de ENTSO-E para el sistema peninsular (España y Portugal) a las 12:30 del 28 de abril de 2025, justo antes del incidente: 119 474 MW·s, con una constante de inercia equivalente de entre 2,21 y 2,71 s según cuánto se atribuya a los motores de las cargas. Con esa energía, perder 1000 MW con la península **aislada** haría caer la frecuencia a 0,21 Hz/s al principio. Conectada al resto de Europa continental, la misma pérdida la absorbe la inercia de todo el sistema síncrono, muchas veces mayor, y la pendiente es mucho más suave: estar interconectado es, entre otras cosas, compartir inercia.

### La inercia en una red con inversores

Los parques eólicos y solares, las baterías y los enlaces de continua se conectan a través de inversores (capítulo 25). Un inversor que sigue a la red no tiene rotor que frene: su potencia la decide su control, no la física, así que no aporta energía cinética. El informe de ENTSO-E calcula la inercia equivalente justo así, con `H = 0` para la generación con inversores:

```text
Heq = Σ Hi·Si (máquinas síncronas) / [Σ Si (síncronas) + Σ Sj (inversores)]
```

Es decir, la energía cinética de las máquinas síncronas repartida entre toda la potencia conectada. Un ejemplo con números redondos (no son los de ningún día real):

```python
def h_equivalente(sincronas, inversores_mva):
    """sincronas: lista de (H en s, S en MVA)."""
    ec = sum(h * s for h, s in sincronas)
    return ec / (sum(s for _, s in sincronas) + inversores_mva)

base = [(4.0, 10_000), (6.0, 8_000), (3.0, 5_000)]   # ciclos combinados, nucleares, hidráulicas
print(round(h_equivalente(base, 5_000), 2), round(h_equivalente(base, 20_000), 2))  # => 3.68 2.4
```

Con la misma flota síncrona, pasar de 5 GW a 20 GW de generación con inversores baja la inercia equivalente de 3,7 a 2,4 s, y el RoCoF de un mismo desequilibrio sube en la misma proporción. No es que la red «pierda» inercia: es que la misma energía cinética tiene que sostener un sistema más grande. Lo que importa para la frecuencia es la energía cinética total frente al desequilibrio más grande que pueda ocurrir.

## La regulación primaria: el estatismo

Si nadie hiciera nada, la frecuencia seguiría cayendo mientras falte generación. Lo que la para en unos segundos es la **regulación primaria** (en la terminología europea, *Frequency Containment Reserve*, FCR): cada máquina que participa tiene un regulador de velocidad que abre la admisión de la turbina en proporción a la caída de frecuencia. La proporción es el **estatismo** `R`: con `R` = 5 %, una caída del 5 % de la frecuencia (2,5 Hz) llevaría a la máquina de 0 a su potencia nominal. En por unidad:

```text
ΔPm = −Δf / R
```

¿Por qué proporcional y no integral, que llevaría la frecuencia de vuelta a 50 Hz? Porque son miles de máquinas en paralelo. Con un integrador en cada una, la que tuviera el sensor de frecuencia un poco desviado no pararía nunca de subir o bajar, y las demás compensarían en sentido contrario: los integradores en paralelo se pelean (es el mismo problema que dos fuentes de tensión en paralelo). Con un control proporcional, cada máquina aporta según su estatismo, el reparto es automático y estable, y ninguna necesita saber qué hacen las demás. El precio es un **error en régimen permanente**: la frecuencia se queda un poco por debajo de 50 Hz, justo lo necesario para que la suma de los aumentos de todas las máquinas cubra lo que falta.

Las cargas también ayudan: los motores consumen algo menos cuando la frecuencia baja. Se modela con un coeficiente `D` (en p.u. de potencia por p.u. de frecuencia). Con las dos cosas, la respuesta del sistema es la **característica de regulación** `β = 1/R + D`, y el error permanente es:

```text
Δf = −ΔP / β
```

En Europa continental, los operadores dimensionan la reserva primaria para que el sistema aguante el **incidente de referencia**, la pérdida instantánea de 3000 MW, sin que la frecuencia se separe en régimen permanente más de 200 mHz (el incidente de referencia lo fija el artículo 153 del Reglamento (UE) 2017/1485, la *SO GL*, y los 200 mHz su anexo III; así lo recogen la nota explicativa de los operadores de Europa continental sobre el dimensionado de la FCR, de marzo de 2018, y el anexo técnico de su metodología probabilística, de noviembre de 2023). El anexo da la cuenta: 3000 MW de FCR que se activan por completo con 200 mHz son 15 000 MW/Hz.

```python
print(3000 / 0.200, "MW/Hz")  # => 15000.0 MW/Hz
```

El procedimiento de operación 1.5 de Red Eléctrica (publicado en el BOE el 6 de junio de 2024) traslada los criterios de ENTSO-E a la península: la reserva primaria tiene que activarse al menos al 50 % antes de 15 s y al 100 % antes de 30 s cuando el desvío es de 200 mHz o más, de forma al menos proporcional si es menor, y mantenerse mientras dure el desvío; la insensibilidad de los reguladores, por debajo de ±10 mHz. La reserva que pone cada país es la parte del total europeo proporcional a su energía producida el año anterior.

## El modelo de un área y su nadir

Para ver la dinámica hace falta modelar algo más que el estatismo: la turbina no responde al instante. El modelo clásico de los libros de texto para una turbina de vapor con recalentamiento tiene tres retrasos: el regulador mueve las válvulas en décimas de segundo (`Tg`), el vapor llena el cuerpo de alta presión en otras décimas (`Tch`) y el recalentador, que da el resto de la potencia, tarda varios segundos (`Trh`). Solo una fracción `F` de la potencia (la del cuerpo de alta) llega deprisa. El lazo se cierra a través de la ecuación de oscilación del sistema:

![Diagrama de bloques del control de frecuencia de un área. A la izquierda, un sumador recibe con signo más la potencia mecánica ΔPm y con signo menos el escalón de carga ΔPcarga. Su salida entra en el bloque del sistema, 1/(2H·s + D), que da la desviación de frecuencia Δf, la salida a la derecha. Δf vuelve por abajo a través del bloque del estatismo, 1/R, con signo menos, y del bloque del regulador y la turbina con recalentamiento, (1 + F·Trh·s)/((1 + Tg·s)(1 + Tch·s)(1 + Trh·s)), cuya salida es ΔPm, que entra en el sumador. Una entrada adicional, ΔPref, la consigna de la regulación secundaria, se suma antes del bloque del regulador y la turbina.](figures/22-lfc-blocks.svg "Un área de control: la ecuación de oscilación del sistema, el estatismo y los retrasos del regulador y la turbina")

Es el lazo de *Señales y control* con otra planta: el integrador de la inercia (con la pequeña realimentación de `D`) y un control proporcional con retrasos. Un área de ejemplo (no es ningún sistema real): 40 000 MW de base, `H` = 4 s, `R` = 5 %, `D` = 1, y la turbina con los valores típicos de los libros de texto, `Tg` = 0,2 s, `Tch` = 0,3 s, `Trh` = 7 s y `F` = 0,3. Se pierden 1000 MW de golpe. La simulación integra las ecuaciones con RK4 en por unidad sobre la base del área:

```python
S_AREA = 40_000.0
TG, TCH, TRH, FHP = 0.2, 0.3, 7.0, 0.3

def turbina(df, pv, pch, prh, r, pref=0.0, trh=TRH):
    """Potencia mecánica y derivadas del regulador, del cuerpo de alta y del recalentador."""
    pm = FHP * pch + (1 - FHP) * prh
    return pm, [(pref - df / r - pv) / TG, (pv - pch) / TCH, (pch - prh) / trh]

def rk4(f, x, dt, pasos):
    for _ in range(pasos):
        k1 = f(x)
        k2 = f([a + dt / 2 * b for a, b in zip(x, k1)])
        k3 = f([a + dt / 2 * b for a, b in zip(x, k2)])
        k4 = f([a + dt * b for a, b in zip(x, k3)])
        x = [a + dt / 6 * (p + 2 * q + 2 * u + v) for a, p, q, u, v in zip(x, k1, k2, k3, k4)]
        yield x

def area(h=4.0, r=0.05, d=1.0, trh=TRH, perdida=1000.0, ffr=0.0, t_fin=60.0, dt=0.01):
    """Lista de (t, Δf en Hz). ffr: MW de respuesta rápida de inversores (0,5 s) al caer 10 mHz."""
    dp, p_ffr = perdida / S_AREA, ffr / S_AREA
    def f(x):
        df, pv, pch, prh, pf = x
        pm, dturb = turbina(df, pv, pch, prh, r, trh=trh)
        objetivo = p_ffr if df * F0 < -0.010 else 0.0
        return [(pm + pf - dp - d * df) / (2 * h), *dturb, (objetivo - pf) / 0.5]
    estados = rk4(f, [0.0] * 5, dt, round(t_fin / dt))
    return [(0.0, 0.0)] + [((k + 1) * dt, x[0] * F0) for k, x in enumerate(estados)]

def resumen(tray):
    nadir = min(df for _, df in tray)
    t_nadir = next(t for t, df in tray if df == nadir)
    return round(nadir * 1000, 1), round(t_nadir, 2), round(tray[-1][1] * 1000, 1)

print(resumen(area()))  # => (-157.8, 1.89, -59.5)
print(round(-1000 / S_AREA / (1 / 0.05 + 1) * F0 * 1000, 1))  # => -59.5
```

La frecuencia cae hasta 158 mHz por debajo de 50 Hz a los 1,9 s (el nadir) y se recupera hasta quedarse a 59,5 mHz por debajo, que es justo el `ΔP/β` de la fórmula. Fíjate en lo que dice el nadir: el error permanente es pequeño, pero el transitorio es casi tres veces mayor, porque la turbina tarda en responder y, mientras tanto, solo la inercia sostiene la frecuencia. Lo que dispara los relés de deslastre de carga (a 49 Hz en la península, como se verá) o desconecta generación es el nadir, no el valor final.

### Qué decide el nadir

La inercia no cambia el valor final (no aparece en `ΔP/β`), pero sí el nadir: con menos energía cinética, la frecuencia cae más deprisa y llega más abajo antes de que la turbina reaccione.

```python
for h in (4.0, 2.0, 1.0):
    print(h, resumen(area(h=h)))
```

```text
4.0 (-157.8, 1.89, -59.5)
2.0 (-204.0, 1.14, -59.5)
1.0 (-273.0, 0.74, -59.5)
```

Con la mitad de inercia, el nadir pasa de −158 a −204 mHz y llega antes; con un cuarto, a −273 mHz. Hay dos formas de compensarlo sin rotores: más reserva primaria rápida, o **respuesta rápida de frecuencia** (*fast frequency response*, FFR) de inversores, sobre todo de baterías, que pueden dar su potencia en cientos de milisegundos en lugar de en segundos. Con 400 MW de FFR que llegan con una constante de tiempo de 0,5 s en cuanto la frecuencia cae 10 mHz:

```python
print(resumen(area(h=2.0, ffr=400)))  # => (-149.5, 0.94, -35.7)
```

Con la mitad de inercia, 400 MW de baterías rápidas dejan el nadir mejor que en el caso de partida (−150 frente a −158 mHz). El valor final también mejora, porque en este modelo sencillo las baterías se quedan inyectando; en la realidad, la FFR se mantiene unos segundos, hasta que llega la primaria, y luego se retira. Son las dos herramientas que los operadores están introduciendo a medida que baja la inercia: reserva rápida e inversores que forman la red y emulan inercia (capítulo 25).

![Gráfica de la desviación de frecuencia frente al tiempo, de 0 a 30 segundos y de −300 a 0 milihercios, tras perder 1000 MW en el área de ejemplo. Con H = 4 s, la frecuencia cae hasta −158 mHz a los 1,9 s y se recupera despacio, al ritmo del recalentador, hasta −59,5 mHz. Con H = 2 s, cae hasta −204 mHz a los 1,1 s; con H = 1 s, hasta −273 mHz a los 0,7 s. Las tres curvas acaban en el mismo valor, −59,5 mHz. Una curva discontinua muestra H = 2 s con 400 MW de respuesta rápida de inversores: su nadir se queda en −150 mHz y su valor final en −35,7 mHz, porque en el modelo las baterías siguen inyectando.](figures/22-frequency-nadir.svg "La inercia decide el nadir, no el valor final; la respuesta rápida de los inversores lo recupera")

## La regulación secundaria: el error de control de área

Tras la primaria, la frecuencia se queda baja y, además, la potencia ha salido de todas las máquinas del sistema, no solo de las del país donde se perdió la central: las líneas de interconexión llevan potencia que no estaba programada. La **regulación secundaria** (en la terminología europea, *automatic Frequency Restoration Reserve*, aFRR; el lazo que la calcula es el **AGC**, *automatic generation control*) corrige las dos cosas en minutos, y cada **área de control** (en la península, el sistema español y el portugués, cada uno con su operador) se encarga de su parte.

La señal que corrige cada área es el **error de control de área** (ACE):

```text
ACE = ΔPinterc + B · Δf
```

donde `ΔPinterc` es lo que exporta el área de más respecto a su programa (positivo si exporta de más) y `B` es el **sesgo de frecuencia** (*frequency bias*), en MW/Hz. El AGC integra el ACE y mueve las consignas de las centrales de regulación secundaria hasta anularlo. La elección de `B` es lo interesante. Si un área pierde 1000 MW, la primaria hace que todas las áreas aporten: la frecuencia baja y las áreas sanas exportan de más hacia la que tiene el problema. En el área sana, `ΔPinterc` es positivo y `B·Δf` es negativo; si `B` es justo su característica de regulación `β`, los dos términos se anulan, su ACE es cero y su AGC **no hace nada**. En el área del problema, los dos términos son negativos y suman exactamente la potencia perdida: su AGC sube su generación hasta cubrirla. Cada área arregla lo suyo sin saber nada de las demás.

Para verlo, dos áreas iguales a la de antes unidas por una línea, con el coeficiente de sincronización `T12` de la línea (la `dP/dδ` del capítulo 2 en por unidad: aquí 0,05 p.u. por radián), un AGC integral en cada una y la pérdida de 1000 MW en el área 1:

```python
R, D, H, T12 = 0.05, 1.0, 4.0, 0.05
BETA = 1 / R + D

def dos_areas(b1, b2, ki=0.05, perdida=1000.0, t_fin=300.0, dt=0.02):
    """(Δf en mHz, intercambio de 1 a 2 en MW, consignas de las dos áreas en MW) al final."""
    dp = perdida / S_AREA
    def f(x):
        df1, pv1, pch1, prh1, pr1, df2, pv2, pch2, prh2, pr2, pt = x
        pm1, d1 = turbina(df1, pv1, pch1, prh1, R, pr1)
        pm2, d2 = turbina(df2, pv2, pch2, prh2, R, pr2)
        ace1, ace2 = pt + b1 * df1, -pt + b2 * df2
        return [(pm1 - dp - pt - D * df1) / (2 * H), *d1, -ki * ace1,
                (pm2 + pt - D * df2) / (2 * H), *d2, -ki * ace2,
                2 * math.pi * F0 * T12 * (df1 - df2)]
    *_, x = rk4(f, [0.0] * 11, dt, round(t_fin / dt))
    return (round(x[0] * F0 * 1000, 1) + 0.0, round(x[10] * S_AREA) + 0, round(x[4] * S_AREA) + 0,
            round(x[9] * S_AREA) + 0)

print(dos_areas(0.0, 0.0, ki=0.0))  # => (-29.8, -500, 0, 0)
print(dos_areas(BETA, BETA))  # => (0.0, 0, 1000, 0)
```

Sin AGC (`ki` = 0), solo con la primaria, la frecuencia se queda 29,8 mHz abajo (el desequilibrio repartido entre dos áreas: la mitad de error que con una sola) y el área 2 manda 500 MW al área 1 por la interconexión. Con el AGC y `B = β` en las dos, a los cinco minutos la frecuencia está en 50 Hz, la interconexión vuelve a su programa (0 MW de más) y toda la potencia perdida la ha repuesto el área 1 (1000 MW de consigna); el área 2 ha vuelto a donde estaba. Es el principio de no intervención: cada área corrige sus propios desequilibrios, y las demás solo la ayudan con su primaria mientras tanto.

![Gráfica de dos paneles frente al tiempo, de 0 a 300 segundos, tras perder 1000 MW en el área 1. Arriba, la desviación de frecuencia: sin regulación secundaria se queda en −29,8 mHz; con el AGC y el sesgo igual a la característica de regulación, vuelve a cero en algo más de un minuto. Abajo, el intercambio del área 1 al área 2: sin secundaria se queda en −500 MW (el área 2 aporta 500 MW al área 1); con el AGC vuelve a cero.](figures/22-two-area-agc.svg "Dos áreas tras perder 1000 MW en el área 1: el AGC devuelve la frecuencia a 50 Hz y la interconexión a su programa")

El procedimiento 1.5 pone los tiempos de la secundaria en la península: tiene que empezar a actuar antes de 30 s y poder mantenerse 15 minutos, hasta que la sustituya la **regulación terciaria** (*manual Frequency Restoration Reserve*, mFRR), que es potencia que el operador moviliza en un máximo de 12,5 minutos para liberar la secundaria y dejarla disponible para el siguiente incidente. Y fija las reservas: al menos 500 MW de secundaria a subir y 400 MW a bajar, y una terciaria a subir igual, como referencia, a la mayor pérdida de producción que pueda causar el fallo de un solo elemento más un 2 % de la demanda prevista:

```python
def terciaria_subir(mayor_perdida_mw, demanda_mw):
    return mayor_perdida_mw + 0.02 * demanda_mw

print(terciaria_subir(1_000, 30_000), "MW")  # => 1600.0 MW
```

(Los 1000 MW de mayor pérdida y los 30 000 MW de demanda son de ejemplo.) Es el criterio N-1 del capítulo 10 aplicado a la potencia: el sistema siempre tiene que poder perder su mayor elemento y reponerlo.

## El deslastre de cargas por frecuencia

Si el desequilibrio es mayor que las reservas, o llega tan rápido que la frecuencia baja antes de que respondan, la última defensa es desconectar consumo: el **deslastre de cargas por subfrecuencia** (*low frequency demand disconnection*, LFDD). Relés en las subestaciones abren alimentadores enteros cuando la frecuencia cruza unos umbrales, por escalones, para que el sistema se quede con menos consumo y más pequeño, pero vivo. Lo exige a cada operador el Reglamento (UE) 2017/2196 (el código de red de emergencia y reposición) dentro de su **plan de defensa**. Es una decisión dura, porque deja sin suministro a quien esté en esos alimentadores, pero es mejor que el apagón total.

## El 28 de abril de 2025, visto desde la frecuencia

A las 12:33 del 28 de abril de 2025 (hora peninsular de verano, UTC+2), los sistemas eléctricos de la España peninsular y de Portugal continental se quedaron sin tensión. El informe final del panel de expertos de ENTSO-E, publicado el 20 de marzo de 2026, es la fuente de todo lo que sigue; se cita lo que dice y nada más.

Lo primero que deja claro el informe es que **el fenómeno clave no fue de frecuencia, sino de tensión**: una subida rápida e incontrolada de la tensión, con generación que se desconectó por sobretensión en cascada, en un sistema en el que el control de tensión no fue eficaz. Eso es materia del capítulo 23. La frecuencia entra al final: cuando la cascada de desconexiones ya había quitado al sistema varios gigavatios de generación, la frecuencia cayó y actuaron las defensas de este capítulo. La secuencia final, según el informe:

| Hora | Suceso |
|---|---|
| 12:32:57 y siguientes | Disparos por sobretensión de generación en el sur y el suroeste de España (355 MW en Granada; 727 MW en Badajoz a las 12:33:16; 928 MW más hasta las 12:33:18) |
| 12:33:19 | Los sistemas de España y Portugal empiezan a perder el sincronismo con el resto de Europa |
| 12:33:20,473 | Dispara por subfrecuencia la interconexión en alterna con Marruecos |
| 12:33:20,600 | La frecuencia baja de 49,0 Hz: primer escalón del deslastre de cargas en España |
| 12:33:21,535 | Las protecciones abren las líneas de alterna entre Francia y España por pérdida de sincronismo; la península queda en isla |
| 12:33:22,040 | La frecuencia baja de 48,0 Hz: sexto y último escalón del deslastre |
| 12:33:23,960 | Disparan los enlaces de continua con Francia; colapsan todas las magnitudes del sistema |

Tres datos del informe se entienden con lo de este capítulo.

**El RoCoF.** El informe señala que el RoCoF se mantuvo dentro de 1 Hz/s hasta las 12:33:20,560, cuando la frecuencia ya estaba alrededor de 49 Hz, y solo después lo superó. Con las horas de los escalones del deslastre se puede sacar la pendiente media del último tramo:

```python
t_49, t_48 = 20.600, 22.040            # segundos después de las 12:33
print(round(-1.0 / (t_48 - t_49), 2), "Hz/s")  # => -0.69 Hz/s
```

Un hercio en 1,44 s, mientras se desconectaban carga y generación a la vez. Para comparar: con la energía cinética que estimó ENTSO-E, esa pendiente media corresponde a un desequilibrio de unos 3300 MW a la vez, aunque la energía cinética real en ese momento ya era menor (se habían desconectado máquinas), así que es una cota, no una medida:

```python
print(round(0.69 * 2 * EC_IBERIA / F0), "MW")  # => 3297 MW
```

**El deslastre.** En España, los seis escalones del plan de defensa actuaron entre 49,0 y 48,0 Hz, como estaban diseñados, y desconectaron 8504,9 MW, aproximadamente el 29 % de los 29 631 MW de consumo de las 12:30; el plan prevé como mínimo el 38 %. En Portugal se desconectó el 37,1 %, también por debajo del mínimo del 38 %. El informe concluye que el deslastre funcionó según su diseño, pero que su contribución no bastó para evitar el colapso.

```python
print(round(8504.9 / 29631 * 100, 1), "%")  # => 28.7 %
```

**La inercia.** Es la pregunta que se hizo todo el mundo en los días siguientes: ¿había poca inercia por haber mucha fotovoltaica? El informe da la inercia estimada (la de arriba: entre 2,21 y 2,71 s para la península) y simula qué habría pasado con un 20 % más de inercia en todo el sistema: el resultado es casi idéntico al caso base, con un ligero retraso de la pérdida de sincronismo. Su conclusión es que, con la secuencia de sucesos de ese día, ni siquiera con una inercia bastante mayor se habría evitado la pérdida de sincronismo, porque el par sincronizante de la península se redujo muy deprisa por los disparos de generación en cascada. La inercia frena la caída de frecuencia, pero no resuelve un problema de tensión.

La reposición, según el mismo informe, terminó en Portugal a las 00:22 del 29 de abril, y la red de transporte española estaba completamente repuesta a las 04:00 de ese día.

## Con el ordenador

En el área de ejemplo, prueba qué pasa si el estatismo es del 4 % en vez del 5 % y, por separado, si el recalentador de la turbina es más lento (`Trh` = 10 s en vez de 7 s). Antes de simular, apuesta: ¿qué cambia el valor final y qué cambia solo el nadir?

<details class="ej" markdown="1">
<summary>Resultado esperado</summary>

```python
print(resumen(area(r=0.04)), resumen(area(trh=10.0)))  # => (-139.7, 1.61, -48.1) (-162.2, 2.01, -59.5)
```

Un estatismo del 4 % hace a las máquinas más «agresivas»: cada mHz de caída pide más potencia. Baja el error permanente (de −59,5 a −48,1 mHz, el `ΔP/β` con `β` = 26) y también el nadir (−140 mHz), porque la turbina empieza a responder antes con más fuerza. Un recalentador más lento no cambia el valor final (el estatismo es el mismo), pero la potencia tarda más en llegar y el nadir empeora hasta −162 mHz, algo más tarde.

La lección: el valor final lo decide el estatismo (la ganancia del lazo); el nadir, la carrera entre la inercia (que frena la caída) y la velocidad de la respuesta (que la detiene). Un estatismo muy pequeño no se usa porque haría al lazo menos estable y a las máquinas demasiado sensibles a las variaciones normales de la frecuencia; por eso el procedimiento pide además que la respuesta sea lineal y sin banda muerta voluntaria, y que la insensibilidad del regulador sea pequeña.
</details>

## Avería

Un operador de un sistema de dos áreas ha puesto en marcha un AGC nuevo en el área 2. Desde entonces, cada vez que se dispara un grupo en el área 1, el AGC del área 2 también mueve sus centrales, en sentido contrario a lo esperado al principio, y tarda varios minutos en volver. Revisando la configuración, el sesgo del área 2 está en 42 p.u. (el doble de su característica de regulación, 21 p.u.) porque «más sesgo da una respuesta más fuerte a la frecuencia». En el área 1 está bien, en 21 p.u.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Con `B` = `β`, el ACE del área sana es cero en régimen permanente y su AGC no hace nada: el exceso de exportación (positivo) y el término de frecuencia (negativo) se anulan. Con `B` = 2`β`, el término de frecuencia pesa el doble: el ACE del área 2 sale negativo, como si a ella le faltara generación, y su AGC sube consignas para ayudar a recuperar la frecuencia. Solo cuando el área 1 ha repuesto su pérdida y la frecuencia vuelve a 50 Hz desaparece el error, y el área 2 tiene que deshacer lo que había subido. Se ve en la simulación mirando la consigna del área 2 a los pocos segundos:

```python
def consigna_area2(b2, t):
    return dos_areas(BETA, b2, t_fin=t)[3]

print(consigna_area2(BETA, 20), consigna_area2(2 * BETA, 20))  # => 11 166
```

A los 20 s, con el sesgo bien puesto, el área 2 apenas ha movido su consigna (11 MW, mientras dura el transitorio); con el doble, ha subido 166 MW que luego tendrá que retirar. No es grave (ayuda a la frecuencia al principio), pero rompe el principio de no intervención: el área 2 gasta su reserva secundaria en un problema ajeno y la tiene menos disponible si le pasa algo a ella, y sus centrales hacen maniobras de ida y vuelta que nadie le paga. La regla es que el sesgo sea lo más parecido posible a la característica de regulación real del área; ENTSO-E y cada operador la estiman cada año.
</details>

## Resumen

- La frecuencia es el termómetro del equilibrio entre generación y consumo. Tras un desequilibrio, su pendiente inicial (RoCoF) es `−ΔP·f0/(2·Ec)`: solo depende de la energía cinética de las máquinas síncronas. La península tenía unos 119 GW·s a las 12:30 del 28-4-2025, según ENTSO-E.
- Los inversores no aportan energía cinética: con más generación por inversores y la misma flota síncrona, la inercia equivalente baja y el RoCoF sube.
- La regulación primaria (FCR) es un control proporcional repartido: el estatismo `R` reparte el desequilibrio entre todas las máquinas sin comunicación y deja un error permanente `−ΔP/(1/R + D)`. En Europa continental se dimensiona para 3000 MW con 200 mHz; en la península, el PO 1.5 pide el 50 % en 15 s y el 100 % en 30 s.
- El nadir, que es lo que dispara las protecciones, depende de la carrera entre la inercia y la velocidad de las turbinas. La respuesta rápida de inversores (FFR) lo recupera.
- La regulación secundaria (AGC) integra el error de control de área, `ACE = ΔPinterc + B·Δf`. Con `B` igual a la característica de regulación, cada área repone sus propias pérdidas y las demás no intervienen. La terciaria libera la secundaria en minutos.
- El deslastre de cargas por subfrecuencia es la última defensa. El 28 de abril de 2025 actuó como estaba diseñado entre 49 y 48 Hz y desconectó el 29 % de la demanda española, sin evitar el colapso.
- Según el informe final de ENTSO-E, el fenómeno clave del apagón fue la falta de control de tensión; con un 20 % más de inercia la pérdida de sincronismo apenas se habría retrasado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Dos máquinas de 500 MVA y 200 MVA, con estatismos del 5 % y del 4 % sobre su propia potencia, están en el mismo sistema. Se pierden 70 MW. ¿Cuánto aporta cada una en régimen permanente y cuánto baja la frecuencia, si solo regulan ellas y no se cuenta la carga?</summary>

Con el estatismo sobre su propia potencia, cada máquina aporta `ΔPi = −(Δf/f0)·Si/Ri`. Las dos ven la misma `Δf`, así que la suma de sus aportaciones tiene que ser 70 MW:

```python
maquinas = [(500, 0.05), (200, 0.04)]
k = sum(s / r for s, r in maquinas)            # MW por p.u. de frecuencia
df_pu = -70 / k
print(round(df_pu * F0 * 1000, 1), "mHz", [round(-df_pu * s / r, 1) for s, r in maquinas])  # => -233.3 mHz [46.7, 23.3]
```

La frecuencia baja 233 mHz y la máquina grande aporta 46,7 MW y la pequeña 23,3 MW. El reparto es proporcional a `S/R`: la máquina de 200 MVA con un 4 % «pesa» como una de 250 MVA con un 5 %. Por eso se habla de estatismo sobre la potencia propia: si todas tienen el mismo, se reparten el desequilibrio en proporción a su tamaño, sin que nadie se lo diga.
</details>

<details class="ej" markdown="1">
<summary>2. En el área de ejemplo, ¿cuánto tarda la frecuencia en bajar de 49,8 Hz (−200 mHz) tras perder 1000 MW con H = 2 s? ¿Y sin regulación primaria? ¿Para qué te sirve ese número si diseñas un sistema de respuesta rápida con baterías?</summary>

Basta con buscar el primer instante de la simulación en que se cruza −200 mHz; sin primaria, un estatismo enorme hace que las turbinas no respondan:

```python
def cruce(tray, umbral_hz=-0.200):
    return next(round(t, 2) for t, df in tray if df <= umbral_hz)

print(cruce(area(h=2.0)), cruce(area(h=2.0, r=1e9)))  # => 0.98 0.7
```

Con primaria, 0,98 s; sin ella, 0,70 s: en el primer segundo la primaria apenas ha empezado y casi todo es inercia. Es el tiempo del que dispone una respuesta rápida para evitar que la frecuencia cruce un umbral: un sistema de baterías que tarde un segundo en detectar y responder llega tarde para ese umbral en este sistema. Por eso los requisitos de la FFR se escriben en cientos de milisegundos y por eso la medida de frecuencia de esos equipos tiene que ser rápida y robusta (una medida de frecuencia en una ventana de varios ciclos ya consume parte de ese tiempo; el capítulo 25 habla del PLL que la hace).
</details>

<details class="ej" markdown="1">
<summary>3. Un artículo de divulgación generado con IA afirma que «el apagón del 28 de abril se debió a la falta de inercia por el exceso de renovables, como confirmó el informe de ENTSO-E». ¿Qué le corregirías, con lo que dice el informe?</summary>

El informe final de ENTSO-E (20 de marzo de 2026) no dice eso. Su conclusión es que el incidente fue el resultado de muchos factores que interactuaron, y que el fenómeno clave fue la falta de eficacia del control de tensión en el sistema español: una subida rápida de la tensión y desconexiones de generación en cascada por sobretensión. Sobre la inercia, el informe la estima (entre 2,21 y 2,71 s para la península a las 12:30) y la simula: con un 20 % más de inercia en todo el sistema, la evolución es casi la misma y la pérdida de sincronismo solo se retrasa ligeramente; concluye que, con esa secuencia de sucesos, ni siquiera bastante más inercia la habría evitado.

Sí aparecen las renovables, pero por otro motivo: el día del incidente, las instalaciones renovables seguían un factor de potencia fijo y no contribuían de forma eficaz al control de la tensión, y algunas tenían ajustes de protección de sobretensión por debajo de los límites que les correspondían. Es una cuestión de cómo se les pedía que controlaran la reactiva, no de su falta de inercia. El artículo mezcla dos problemas distintos, frecuencia y tensión, que es justo lo que este capítulo y el siguiente separan.
</details>
