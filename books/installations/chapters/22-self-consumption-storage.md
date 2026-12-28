# Autoconsumo y almacenamiento

Hasta aquí, la energía entraba por la caja de protección y medida y fluía siempre en un sentido. Con 5 kWp de placas en el tejado eso deja de ser verdad unas horas al día: a mediodía de julio la casa produce más de lo que gasta, el contador registra energía saliente y la tensión en la acometida sube en lugar de bajar. Aparecen preguntas nuevas: quién paga lo que sobra, qué hace el inversor si cae la red, por qué se desconecta los días de más sol y qué cambia con una batería capaz de dar decenas de miles de amperios en continua.

Este capítulo añade a la vivienda de referencia (capítulo 4) una instalación fotovoltaica de 5 kWp con un inversor híbrido monofásico de 5 kW y una batería de 10 kWh. Al terminar sabrás qué modalidades de autoconsumo define hoy el Real Decreto 244/2019, cómo se calculan el balance horario y la compensación de excedentes, qué exige la ITC-BT-40 al circuito del inversor, cómo funciona un antivertido y qué riesgos trae la batería. El inversor visto desde la red está en el capítulo 25 de *Sistemas eléctricos de potencia*; la celda de litio y su cargador, en los capítulos 23 y 24 de *Electrónica de potencia*.

!!! nota "Calcular no es instalar"
    Aquí se calcula y se entiende. Diseñar, montar o legalizar una instalación de autoconsumo corresponde a una empresa instaladora habilitada, con memoria técnica de diseño o, por encima de 10 kW (ITC-BT-04, generadores y convertidores), proyecto de un técnico competente. Los paneles dan tensión en cuanto les da la luz, aunque el inversor esté apagado.

## Qué dice el Real Decreto 244/2019

El autoconsumo se regula en dos planos. El **administrativo y económico** (modalidades, contadores, facturación) está en el Real Decreto 244/2019, de 5 de abril; el **técnico y de seguridad**, en la ITC-BT-40 del REBT. Este apartado sale del texto consolidado del RD 244/2019 en el BOE (BOE-A-2019-5089), consultado el 28 de diciembre de 2026: su última modificación es el **Real Decreto 1063/2026, de 26 de noviembre** (en vigor desde el 28 de noviembre), y antes el Real Decreto-ley 7/2026 cambió la definición de instalación próxima.

El artículo 4 clasifica las modalidades:

| Modalidad | Qué la define | Consecuencia en la instalación |
|---|---|---|
| **Sin excedentes** | Un mecanismo antivertido impide inyectar energía en la red | Solo hay un sujeto, el consumidor; el antivertido tiene que cumplir el anexo I de la ITC-BT-40 |
| **Con excedentes acogida a compensación** | Fuente renovable, potencia total de producción ≤ 100 kW, contrato de compensación y sin régimen retributivo específico | Los excedentes se descuentan de la factura de energía del mes |
| **Con excedentes no acogida a compensación** | Cualquier otro caso con excedentes | El productor vende la energía vertida «de acuerdo a la normativa en vigor» |
| **Con excedentes compartidos** (nueva, del RD 1063/2026) | Autoconsumo colectivo con un **consumidor principal** en cuya red interior está la única instalación de generación | El principal autoconsume primero y reparte lo que sobra entre los demás |

Además, el autoconsumo es **individual o colectivo**, y la instalación es **próxima de red interior** (conectada a la red interior del consumidor, como las placas del tejado) o **próxima a través de la red** (en la baja tensión del mismo centro de transformación, a menos de 500 m, en la misma referencia catastral o, para fotovoltaica o eólica de hasta 5 MW, a menos de 5.000 m; artículo 3.g).

Cuatro detalles de los textos que importan para el diseño:

- **Potencia instalada.** En fotovoltaica, «la potencia instalada será la potencia máxima del inversor» (artículo 3.h): la vivienda, con 5 kWp de paneles y un inversor de 5 kW, tiene 5 kW.
- **Acceso y conexión** (artículo 7). Las instalaciones sin excedentes están exentas de pedir permisos de acceso y conexión para la generación; con excedentes, también las de hasta **15 kW** en suelo urbanizado. La vivienda de referencia entra en las dos exenciones.
- **Monofásica o trifásica.** El artículo 12.2 del Real Decreto 1699/2011, en la redacción que le dio el RD 244/2019, pide conexión trifásica por encima de 15 kW y, en autoconsumo de red interior, que la generación sea trifásica si el consumo lo es. El capítulo 27 vuelve sobre esto.
- **Almacenamiento** (artículo 5.7). Se admiten baterías con las protecciones que exija la normativa de seguridad industrial, instaladas de forma que compartan equipo de medida con la generación o con el consumidor. Mientras no haya una norma técnica propia, la disposición transitoria quinta pide que **compartan equipo de medida y protecciones con la generación**: una batería no puede ser un generador escondido detrás del contador.

El libro elige para la vivienda la modalidad **con excedentes acogida a compensación**, individual y de red interior: un contador bidireccional en el punto frontera (artículo 10.2) mide lo que entra y lo que sale.

## El balance de un día

La cuenta que hace la distribuidora no es «cuánto has producido y cuánto has gastado», sino un **saldo neto horario** en el punto frontera: cada hora, la energía que ha salido menos la que ha entrado. Si el saldo es positivo, es energía horaria excedentaria; si es negativo, energía consumida de la red (artículo 3, letras p y q). Dentro de la hora, una entrada y una salida se compensan.

Para verlo con números hacen falta dos perfiles, aquí **sintéticos**: el consumo de la vivienda en julio, con una base de 350 W, el desayuno, el aire acondicionado por la tarde y la cena; y la producción de un día despejado de julio, una campana que llega a 4 kW en alterna a las 14:00 hora oficial (el mediodía solar en verano). Valen para razonar; un proyecto real usa datos de radiación (PVGIS, por ejemplo) y la curva de carga del contador.

```python
import math

PASO = 0.25                                      # h: cuartos de hora
INSTANTES = [k * PASO + PASO / 2 for k in range(round(24 / PASO))]


def campana(h, centro, ancho):
    return math.exp(-((h - centro) / ancho) ** 2)


def consumo_julio(h):
    """kW que consume la vivienda en julio (perfil sintético)."""
    return 0.35 + 0.9 * campana(h, 8, 1) + 1.3 * campana(h, 16, 2.5) + 2.0 * campana(h, 21.5, 1.5)


def fv_julio(h, kwp=5.0):
    """kW en alterna de 5 kWp un día despejado de julio, en hora oficial (perfil sintético)."""
    if not 6.5 < h < 21.5:
        return 0.0
    return 0.8 * kwp * math.sin(math.pi * (h - 6.5) / 15) ** 1.5


consumido = sum(consumo_julio(h) * PASO for h in INSTANTES)
producido = sum(fv_julio(h) * PASO for h in INSTANTES)
print(round(consumido, 1), round(producido, 1))  # => 21.0 33.4
print(round(max(fv_julio(h) for h in INSTANTES), 2))  # => 4.0
```

La casa gasta 21 kWh ese día y las placas producen 33,4, pero eso no significa que «sobren 12»: la producción y el consumo no coinciden en el tiempo. Cuarto de hora a cuarto de hora, lo que se consume mientras hay sol es **autoconsumo**; lo que sobra a mediodía sale a la red, y lo que falta por la noche entra:

```python
def balance(consumo, fv):
    """(autoconsumida, excedentaria, de la red) en kWh, cuarto de hora a cuarto de hora."""
    auto = exced = red = 0.0
    for h in INSTANTES:
        c, g = consumo(h), fv(h)
        auto += min(c, g) * PASO
        exced += max(g - c, 0.0) * PASO
        red += max(c - g, 0.0) * PASO
    return auto, exced, red


auto, exced, red = balance(consumo_julio, fv_julio)
print(round(auto, 1), round(exced, 1), round(red, 1))  # => 11.7 21.7 9.3
print(round(auto / producido * 100), round(auto / consumido * 100))  # => 35 56
```

Dos porcentajes resumen el día. El **índice de autoconsumo** (qué parte de lo producido se usa en casa) es del 35 %; la **autosuficiencia** (qué parte de lo consumido sale de las placas), del 56 %. Son las cifras que hay que pedirle a una oferta: el valor está en lo autoconsumido, que se deja de comprar, más que en lo excedentario, que se paga peor.

![Gráfica de la potencia frente a la hora del día, de 0 a 24 h, entre 0 y 4,5 kW. La curva de producción fotovoltaica de 5 kWp es una campana que empieza a las 6:30, llega a 4 kW a las 14:00 y acaba a las 21:30. La curva de consumo de la vivienda tiene una base de 0,35 kW, un pico de 1,25 kW a las 8:00, una loma de unos 1,7 kW a las 16:00 y el máximo de 2,35 kW a las 21:30. El área bajo las dos curvas, donde la producción cubre el consumo, está sombreada en azul y rotulada «autoconsumo, 11,7 kWh»; el área entre la producción y el consumo, a mediodía, en amarillo, «excedentes, 21,7 kWh»; y la parte del consumo por encima de la producción, por la mañana temprano y por la noche, queda en blanco con el rótulo «de la red, 9,3 kWh».](figures/22-day-balance.svg "Un día de julio en la vivienda: lo que se autoconsume, lo que sobra y lo que hay que comprar")

## La compensación y su tope

En la modalidad acogida a compensación, el artículo 14 define un **saldo en términos económicos**: la energía consumida de la red se valora a su precio y la excedentaria al suyo (los pactados con la comercializadora o, en el PVPC, los horarios que fija el RD), y la segunda se descuenta de la primera. Con una condición que cambia el diseño: «en ningún caso, el valor económico de la energía horaria excedentaria podrá ser superior al valor económico de la energía horaria consumida de la red en el periodo de facturación, el cual no podrá ser superior a un mes». Lo que pase del tope no se cobra ni se acumula: se pierde.

Con precios redondos de ejemplo (0,14 €/kWh la energía comprada y 0,05 €/kWh la excedentaria; no son los de ninguna tarifa, y el término de potencia y los impuestos no entran en la compensación), un mes de treinta días como el de la gráfica:

```python
def factura(red_kwh, exced_kwh, precio_red=0.14, precio_exced=0.05):
    """(energía comprada, valor de los excedentes, a pagar) en euros, con el tope del artículo 14."""
    energia = red_kwh * precio_red
    compensacion = min(exced_kwh * precio_exced, energia)
    return round(energia, 2), round(exced_kwh * precio_exced, 2), round(energia - compensacion, 2)


print(factura(30 * red, 30 * exced))  # => (39.18, 32.54, 6.65)
```

Sin batería, el tope no molesta: los excedentes valen 32,54 € y la energía comprada 39,18 €, así que se descuentan enteros. El problema aparece cuando la energía comprada baja mucho, por ejemplo con una batería.

## La batería en el balance

La batería de la vivienda es de 10 kWh. El libro supone que se usa el 90 % de su capacidad, que el inversor la carga o descarga con hasta 5 kW y que cada sentido rinde el 95 % (hipótesis del orden de los sistemas de litio, no de un equipo concreto). La estrategia: lo que sobra, a la batería; lo que falta, de la batería; la red solo cuando está llena o vacía. Se repite el día tres veces para llegar al régimen:

```python
def dia(consumo, fv, bateria=0.0, soc=0.0, p_max=5.0, util=0.9, rend=0.95):
    """(excedentes, de la red, carga final) en kWh, con una batería de `bateria` kWh."""
    minimo, maximo = (1 - util) / 2 * bateria, (1 + util) / 2 * bateria
    soc = min(max(soc, minimo), maximo)
    exced = red = 0.0
    for h in INSTANTES:
        neto = fv(h) - consumo(h)                        # kW: positivo si sobra
        if neto > 0:
            p = min(neto, p_max, (maximo - soc) / PASO / rend)
            soc += p * PASO * rend
            exced += (neto - p) * PASO
        else:
            p = min(-neto, p_max, (soc - minimo) / PASO * rend)
            soc -= p * PASO / rend
            red += (-neto - p) * PASO
    return exced, red, soc


soc = 0.0
for _ in range(3):
    exced_b, red_b, soc = dia(consumo_julio, fv_julio, bateria=10.0, soc=soc)
print(round(exced_b, 1), round(red_b, 1), round(soc, 1))  # => 12.2 0.8 3.2
print(factura(30 * red_b, 30 * exced_b))  # => (3.27, 18.32, 0.0)
```

La batería hace lo que promete: la casa compra 0,8 kWh al día en lugar de 9,3, y la autosuficiencia de julio pasa del 56 % al 96 %. Pero la energía comprada vale 3,27 € al mes y los excedentes 18,32 €: el tope deja la energía a cero y **15 € de excedentes se pierden** cada mes de verano. Las «baterías virtuales» o la modalidad no acogida no cambian la física, solo quién se queda con lo que sobra; y la batería se dimensiona con el año entero, como se ve en «Con el ordenador».

!!! nota "Una hoja de cálculo que «ahorra» demasiado"
    Si una oferta, o una hoja de cálculo generada por una IA, multiplica toda la producción anual por el precio de la electricidad, está suponiendo un 100 % de autoconsumo. Pide tres cifras: energía autoconsumida, excedentaria y comprada, mes a mes, y comprueba que el valor de los excedentes nunca pasa del de la energía comprada de ese mes.

## El inversor dentro de la instalación: la ITC-BT-40

Este apartado sale del texto consolidado del REBT en el BOE (BOE-A-2002-18099, última actualización de 3 de septiembre de 2025, consultado el 28 de diciembre de 2026). La Guía Técnica de la ITC-BT-40 del Ministerio (2015) es anterior a los párrafos del autoconsumo que añadió el RD 244/2019.

En la clasificación del apartado 2, la vivienda es una **instalación generadora interconectada**: trabaja en paralelo con la red de distribución. Lo que eso exige, apartado por apartado:

- **Comportamiento frente a la red** (4.3). Todas las instalaciones interconectadas en baja tensión «deben disponer de dispositivos que limiten la inyección de corriente continua y la generación de sobretensiones, así como impedir el funcionamiento en isla».
- **Circuito dedicado** (4.3). Los generadores con excedentes, de cualquier potencia, y los sin excedentes de más de 800 VA se conectan «a través de un circuito independiente y dedicado desde un cuadro de mando y protección que incluya protección diferencial tipo A, que será de 30 mA en instalaciones de viviendas». El panel «de enchufar» de 800 VA en un balcón es la excepción, y aun así, si se conecta sin circuito dedicado, su corriente de fuga tiene que ser de 10 mA como mucho.
- **Cables** (apartado 5). Dimensionados para al menos el **125 %** de la intensidad máxima del generador, y con una caída de tensión entre el generador y el punto de interconexión de como mucho el **1,5 %** a la intensidad nominal.
- **Forma de onda** (apartado 6). Armónicos de orden par hasta 4/n %, el tercero hasta el 5 % y los impares desde el quinto hasta 25/n %.
- **Protecciones mínimas** (apartado 7): sobreintensidad; mínima tensión que actúe en menos de 0,5 s al llegar al 85 % de la asignada; máxima tensión, en menos de 0,5 s al 110 %; y frecuencia fuera de 49–51 Hz durante más de cinco periodos. El inversor es un módulo de tipo A del código de red europeo (capítulo 25 de *Sistemas eléctricos de potencia*) y sus ajustes los certifica el fabricante.
- **Puesta a tierra** (8.2.3). Si la red tiene el neutro a tierra, como la de la vivienda, el esquema es **TT**, con las masas a una tierra independiente de la del neutro de la red: la tierra de 10 Ω del capítulo 13 sirve para el inversor, los paneles y la batería.

El circuito del inversor de la vivienda sale de esas reglas. El inversor monofásico de 5 kW da 21,74 A a 230 V; el cable se dimensiona para 27,17 A. Con el inversor en el garaje, a 15 m del cuadro, la caída con la resistividad del cobre a 70 °C (la temperatura máxima del PVC; capítulo 7) es:

```python
RHO_CU = {20: 0.018, 70: 0.021, 90: 0.023}         # Ω·mm²/m (GUÍA-BT-ANEXO 2, tabla 2)
U0 = 230.0


def rho_cu(theta):
    return RHO_CU[theta]


def caida_mono(longitud, seccion, corriente, theta=70):
    """Caída de tensión de ida y vuelta, en % de 230 V (resistiva: cos φ = 1)."""
    return 2 * longitud * rho_cu(theta) * corriente / seccion / U0 * 100


i_inv = 5000 / U0
print(round(i_inv, 2), round(1.25 * i_inv, 2))  # => 21.74 27.17
print([round(caida_mono(15, s, i_inv), 2) for s in (4, 6)])  # => [1.49, 0.99]
```

Con 4 mm² la caída se queda justo por debajo del 1,5 %, pero la intensidad admisible de 4 mm² con dos conductores de PVC bajo tubo empotrado (método B1, tabla A de la GUÍA-BT-19, capítulo 6) es de 27 A, menos de 27,17 A: el circuito va en **6 mm²** (36 A), protegido por un magnetotérmico de 25 A (IB = 21,74 A ≤ In = 25 A ≤ Iz = 36 A, capítulo 16) y un diferencial de 30 mA de tipo A propio. El cuadro de la vivienda queda así:

![Esquema unifilar vertical de la vivienda con autoconsumo. Arriba, la red de baja tensión llega a la caja de protección y medida, con fusibles de 63 A y el contador bidireccional; a su salida, en la derivación individual (DI), una sonda de corriente para el antivertido o la gestión de energía. La DI baja al interruptor general automático de 40 A y al embarrado del cuadro general de mando y protección. Del embarrado salen tres ramas: el diferencial ID1 de 40 A y 30 mA con los circuitos C1 a C5; el ID2 de 40 A y 30 mA con C6 a C10; y el circuito dedicado del inversor, con un magnetotérmico de 25 A, un diferencial de 30 mA de tipo A y un cable de 6 mm² y 15 m hasta el inversor híbrido de 5 kW. Del inversor baja el bus de continua, que se abre en dos ramas, cada una con su protección de continua: a la izquierda, los paneles de 5 kWp; a la derecha, la batería de 10 kWh. En trazo discontinuo, la estructura de los paneles y la envolvente de la batería se unen y bajan a la tierra de 10 Ω de las masas.](figures/22-house-pv-oneline.svg "La vivienda con autoconsumo: el inversor entra por un circuito dedicado y la batería cuelga de su lado de continua")

Un detalle: una falta en el cable del inversor la alimentan a la vez la red, por el magnetotérmico, y el inversor, por el otro extremo, con poco más de su corriente nominal. La que hay que despejar es la de la red, que se calcula como en el capítulo 8.

## Antivertido: corregir en menos de dos segundos

En la modalidad sin excedentes, la energía no puede salir. El anexo I de la ITC-BT-40 describe los dos principios posibles: cortar o limitar la generación, o regular el balance actuando sobre las cargas, la generación o un almacenamiento. En los dos casos hace falta una **medida** del intercambio con la red aguas arriba de la generación y de las cargas (la sonda de la figura anterior, una pinza o un vatímetro junto al contador) y un **elemento de control** que puede ir dentro del propio inversor.

Los requisitos son medibles. Con medida en el punto de intercambio, la potencia tiene que mantenerse importando mientras haya consumo por encima de la tolerancia de la medida, y «cualquier valor que incumpla el requisito anterior deberá de ser corregido en un tiempo inferior a 2 segundos». Si se pierde la comunicación con la sonda, el inversor deja de generar en menos de 2 s. Los ensayos miden cada **50 ms** durante 2 minutos, con escalones de carga como del 90–100 % al 0 % de la potencia del generador, en un laboratorio acreditado (UNE-EN ISO/IEC 17025).

El caso difícil es el de la tabla 2 del anexo: la carga cae de golpe. Si la casa consume 3 kW, el inversor está dando 2,9 kW (deja 100 W de margen importando) y se apaga el horno, durante un instante sale a la red todo lo que el inversor sigue produciendo. Un lazo sencillo: la sonda mide cada 50 ms, el control corrige la consigna en proporción al error, y el inversor sigue la consigna con un retraso de primer orden de 0,3 s (una hipótesis del capítulo; cada fabricante tiene el suyo):

```python
DT = 0.05                                          # s: una medida cada 50 ms, como en los ensayos


def antivertido(k=0.4, tau=0.3, t_fin=6.0, t_escalon=1.0, antes=3.0, despues=0.4,
                disponible=4.5, objetivo=0.1):
    """[(t, potencia de red en kW)], positiva si se importa, con un escalón de carga en t_escalon."""
    p_inv = consigna = antes - objetivo
    medida = antes - p_inv
    trazas = []
    for n in range(round(t_fin / DT)):
        t = n * DT
        carga = antes if t < t_escalon else despues
        consigna = min(max(consigna + k * (medida - objetivo), 0.0), disponible)
        p_inv += (consigna - p_inv) * DT / tau      # el inversor sigue la consigna con retraso
        trazas.append((round(t + DT, 2), carga - p_inv))
        medida = carga - p_inv                      # la sonda la manda al ciclo siguiente
    return trazas


def tiempo_vertiendo(trazas, t_escalon=1.0):
    """Segundos desde el escalón hasta la última muestra que vierte."""
    return round(max(t for t, p in trazas if p < 0) - t_escalon, 2)


rapido = antivertido()
print(round(min(p for _, p in rapido), 2), tiempo_vertiendo(rapido))  # => -2.5 0.6
lento = antivertido(k=0.05)
print(tiempo_vertiendo(lento))  # => 2.45
```

Con ganancia 0,4, el pico de vertido es de 2,5 kW (todo lo que sobra en el primer instante) y se corrige en 0,6 s: cumple. Con una ganancia ocho veces menor, el mismo equipo tarda 2,45 s y no pasaría el ensayo, aunque en la factura no se note. La regla es de red, no contable: la distribuidora cuenta con que una instalación sin excedentes no inyecte.

![Gráfica de la potencia intercambiada con la red frente al tiempo, de 0 a 6 s, entre −3 y 3 kW, con una línea horizontal en cero y una franja que marca el plazo de 2 s desde el escalón de carga en t = 1 s. Antes del escalón, las dos curvas están en +0,1 kW (importando). En t = 1 s caen las dos a −2,5 kW. La curva del lazo rápido, de ganancia 0,4, vuelve por encima de cero en 0,6 s y se asienta en +0,1 kW antes de los 3 s. La curva del lazo lento, de ganancia 0,05, en trazo discontinuo, sube despacio y sigue por debajo de cero cuando termina la franja de 2 s; cruza el cero a los 3,45 s.](figures/22-export-limit.svg "Un escalón de carga con dos antivertidos: el rápido corrige en 0,6 s; el lento vierte 2,45 s y no cumple el anexo I")

## La batería: lo que cambia

La batería se puede conectar **en alterna**, con su propio inversor-cargador en un circuito dedicado, o **en continua**, en el bus de un inversor híbrido junto a los paneles, como en la vivienda. La segunda ahorra una conversión cuando se carga con sol y cumple de forma natural la disposición transitoria quinta: comparte medida y protecciones con la generación porque está detrás del mismo inversor.

Lo que cambia de verdad está en el lado de continua, en tres cosas.

**La corriente de cortocircuito.** En alterna, la corriente de falta la limita la impedancia de la red (en la caja de protección y medida de la vivienda, 3,40 kA como mucho, capítulo 8). En una batería la limita su resistencia interna, que es pequeñísima. Para tener un número comprobado: si la batería de 10 kWh estuviera hecha con las celdas LFP ANR26650M1-B del capítulo 23 de *Electrónica de potencia* (3,3 V, 2,5 Ah y unos 6 mΩ según su hoja), harían falta 16 en serie (52,8 V) y 78 ramas en paralelo:

```python
serie, ramas, r_celda = 16, 78, 0.006               # celdas ANR26650M1-B: 3,3 V, 2,5 Ah, 6 mΩ
e_kwh = serie * 3.3 * ramas * 2.5 / 1000
r_bateria = serie * r_celda / ramas
icc = serie * 3.3 / r_bateria
print(round(e_kwh, 1), round(r_bateria * 1000, 2), round(icc / 1000, 1))  # => 10.3 1.23 42.9
r_cables = 2 * 2 * rho_cu(20) / 35                  # 2 m de ida y 2 de vuelta en 35 mm²
print(round(icc * r_bateria / (r_bateria + r_cables) / 1000, 1))  # => 16.1
```

Casi 43 kA en bornes y todavía 16,1 kA tras dos metros de cable de 35 mm², a solo 53 V. La protección junto a la batería (fusible o interruptor de continua) tiene que tener un **poder de corte en continua** adecuado, y el cable entre la batería y esa protección no lo protege nada.

**El arco en continua.** Un interruptor de alterna apaga el arco aprovechando que la corriente pasa por cero cien veces por segundo (capítulo 15). En continua no hay paso por cero: el arco se mantiene mientras la tensión alcance para sostenerlo. Por eso un magnetotérmico de alterna no vale en el lado de continua aunque su calibre en amperios encaje, y por eso los paneles y la batería llevan aparamenta marcada para corriente continua, con su tensión asignada en continua.

**El modo isla.** Muchos inversores híbridos dan respaldo: si cae la red, abren un contactor y alimentan la casa desde la batería. La ITC-BT-40 lo trata en el 8.2.3: cuando la instalación se alimenta solo de la generación, el interruptor de interconexión lleva «un polo auxiliar que desconectará el neutro de la Red de Distribución Pública y conectará a tierra el neutro de la generación». Sin ese polo, en isla la casa queda en un IT accidental: un primer defecto a masa no hace circular corriente por el diferencial. Y el magnetotérmico no despeja la falta, porque el inversor no da corriente suficiente:

```python
print(round(1.1 * i_inv, 1), 5 * 16, 10 * 16)  # => 23.9 80 160
```

Si el inversor aporta a una falta 1,1 veces su nominal (el modelo del capítulo 25 de *Sistemas eléctricos de potencia*), son 23,9 A, y un magnetotérmico de 16 A de curva C necesita entre 80 y 160 A para disparar en su zona magnética (capítulo 15). En isla, quien despeja una falta a masa es el **diferencial**, y solo si el neutro de la generación está puesto a tierra. Al revisar la memoria de una instalación con respaldo, la pregunta es dónde está ese polo y si el inversor lo trae integrado.

!!! nota "Lo que añade la reforma en tramitación"
    El proyecto de reforma del REBT notificado a la Comisión Europea (TRIS 2025/0417/ES) incluye una ITC-BT-53 para las instalaciones de corriente continua, que regularía el tramo entre paneles, baterías e inversores, y cambios en la ITC-BT-40. A 28 de diciembre de 2026 no está publicado en el BOE: este capítulo sigue el texto vigente y no da por hechos sus cambios.

## Con el ordenador

Un día de julio no basta para decidir la batería. Repite la cuenta con un día de enero: la bomba de calor añade 1,5 kW de 6 a 9 h y de 18 a 23 h, y las placas dan una campana entre las 9:00 y las 18:30 que llega a 2,5 kW (perfiles sintéticos, como los de julio):

```python
def consumo_enero(h):
    calefaccion = 1.5 if 6 <= h < 9 or 18 <= h < 23 else 0.0
    return 0.35 + calefaccion + 0.6 * campana(h, 14, 1)


def fv_enero(h):
    return 2.5 * math.sin(math.pi * (h - 9) / 9.5) ** 1.5 if 9 < h < 18.5 else 0.0


exced_e, red_e, _ = dia(consumo_enero, fv_enero)
print(round(exced_e, 1), round(red_e, 1), factura(31 * red_e, 31 * exced_e))  # => 9.2 17.4 (75.6, 14.21, 61.38)
soc = 0.0
for _ in range(3):
    exced_eb, red_eb, soc = dia(consumo_enero, fv_enero, bateria=10.0, soc=soc)
print(round(exced_eb, 1), round(red_eb, 1), factura(31 * red_eb, 31 * exced_eb))  # => 0.0 9.1 (39.68, 0.0, 39.68)
```

En enero la batería se come todos los excedentes y baja la factura de energía de 61,38 € a 39,68 €: ahorra 21,70 € al mes. En julio ahorraba solo 6,65 € (de 6,65 € a cero), porque el resto lo devoraba el tope. Prueba tú con un día de abril: el tamaño de batería que «se paga» lo deciden los meses de entretiempo e invierno, no el verano.

## Avería

**El inversor se desconecta a mediodía.** Una vivienda como la de referencia, con el inversor en un garaje a 25 m del cuadro y cable de 4 mm²; la derivación individual es la de la vivienda, 16 mm² y 20 m (capítulo 7). Los días despejados de verano, entre las 13:00 y las 16:00, el inversor se desconecta por «sobretensión de red», se reconecta a los pocos minutos y vuelve a caer. La distribuidora mide en la caja de protección y medida, con la casa sin exportar, 246 V (dentro del ± 7 % del RD 1955/2000); la resistencia del bucle hasta la caja es la de la red de referencia, 0,0634 Ω (capítulo 8). El inversor dispara al 110 % de 230 V, 253 V.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El inversor ve en sus bornes la tensión de la red **más** la subida que provoca su propia corriente al salir por los cables. Con cos φ = 1, la subida es R·I en cada tramo, ida y vuelta:

```python
def u_inversor(u_cpm, r_red, tramos, i):
    """Tensión en bornes del inversor: la de la CPM sin exportar más R·I de la red y de cada tramo."""
    r = r_red + sum(2 * largo * rho_cu(70) / seccion for largo, seccion in tramos)
    return u_cpm + r * i


print(round(u_inversor(246, 0.0634, [(20, 16), (25, 4)], i_inv), 1))  # => 254.2
print(round(caida_mono(25, 4, i_inv), 2), round(caida_mono(25, 10, i_inv), 2))  # => 2.48 0.99
print(round(u_inversor(246, 0.0634, [(20, 16), (25, 10)], i_inv), 1))  # => 250.8
```

A plena potencia, el inversor ve 254,2 V y dispara por encima de 253 V; al desconectarse, la tensión baja a 246 V, se reconecta y vuelve a subir. No hay nada roto: el cable del inversor incumple el apartado 5 de la ITC-BT-40 (una caída del 2,48 % a la intensidad nominal, cuando el límite es el 1,5 %), y esa regla existe precisamente para esto. Con 10 mm² la caída baja al 0,99 % y el inversor ve 250,8 V: sigue cerca, pero dentro.

La red, en cambio, está bien: el artículo 12.3 del Real Decreto 1699/2011 limita la contribución de los generadores a la subida de tensión entre el centro de transformación y el punto de conexión al 2,5 % en el peor escenario, y la de esta casa en la caja de protección y medida es 21,74 A × 0,0634 Ω = 1,38 V, un 0,6 %. El problema está dentro de la parcela.

Lo que no lo arregla: subir el ajuste de sobretensión (lo fija el fabricante según la normativa y protege al resto de la red) o pedir que baje la tensión (está dentro de margen y es la de toda la calle). Lo que ayuda, además de la sección: que el inversor absorba reactiva o limite su potencia cuando sube la tensión (curvas Q(U) y P(U)), si su certificado lo permite; en baja tensión, con R/X alto, la reactiva ayuda poco.
</details>

## Resumen

- El RD 244/2019 (última modificación: RD 1063/2026, en vigor desde el 28 de noviembre de 2026) define las modalidades sin excedentes, con excedentes acogida a compensación (renovable, ≤ 100 kW), no acogida y, desde 2026, con excedentes compartidos. La potencia instalada fotovoltaica es la del inversor.
- La energía se liquida por saldo neto horario en el punto frontera. Lo que vale es la energía autoconsumida; la excedentaria se paga mucho peor y, con compensación, nunca por encima del valor de la energía comprada en el mes.
- Una batería sube la autosuficiencia, pero en verano puede dejar la compra tan baja que el tope del artículo 14 haga perder excedentes: se dimensiona con el año, no con un día.
- La ITC-BT-40 pide circuito dedicado con diferencial de tipo A (30 mA en viviendas), cables para el 125 % de la intensidad del generador con caída ≤ 1,5 %, protecciones de tensión (85 % y 110 % en menos de 0,5 s) y frecuencia (49–51 Hz), antiisla y esquema TT con tierra propia.
- El antivertido tiene que corregir cualquier vertido en menos de 2 s y dejar de generar en menos de 2 s si pierde la comunicación con su sonda.
- En el lado de continua, la batería da corrientes de cortocircuito de decenas de kiloamperios y el arco no se apaga solo: aparamenta de continua con su poder de corte. En isla, el neutro de la generación tiene que ir a tierra para que el diferencial funcione.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el RD 244/2019 define la potencia instalada fotovoltaica como la del inversor y no como la de los paneles? ¿Qué consecuencia tiene para unos paneles de 6 kWp con un inversor de 5 kW?</summary>

Porque lo que ve la red es lo que el inversor puede entregar en alterna: los paneles de más dan continua que el inversor no convierte, y el exceso se queda en su lado (se aleja del punto de máxima potencia, capítulo 28 de *Electrónica de potencia*). Con 6 kWp y 5 kW, la instalación es de 5 kW: sigue dentro de la exención de 15 kW y del límite de 100 kW de la compensación. Por eso es habitual un «ratio DC/AC» algo mayor que 1: recorta unas horas de pico en verano y produce más en las horas flojas sin cambiar la potencia legal.
</details>

<details class="ej" markdown="1">
<summary>2. Con los perfiles del capítulo, calcula la batería mínima que deja la compra de julio por debajo de 2 kWh al día y el dinero que se pierde por el tope con esa batería.</summary>

Basta un bucle con `dia` sobre varias capacidades, repitiendo el día para llegar al régimen:

```python
def regimen(bateria):
    soc = 0.0
    for _ in range(3):
        exced_r, red_r, soc = dia(consumo_julio, fv_julio, bateria=bateria, soc=soc)
    return exced_r, red_r


minima = next(b for b in range(1, 21) if regimen(b)[1] < 2.0)
exced_m, red_m = regimen(minima)
energia, valor, _ = factura(30 * red_m, 30 * exced_m)
print(minima, round(red_m, 2), round(valor - energia, 2))  # => 9 1.63 12.89
```

Con 9 kWh la compra baja a 1,63 kWh al día, y por el tope se pierden 12,89 € al mes: casi lo mismo que con 10 kWh. Lo que se pierde por el tope lo marca la diferencia entre excedentes y compras, y en julio ambas se mueven a la vez. La lección es la del capítulo: el verano no decide el tamaño de la batería.
</details>

<details class="ej" markdown="1">
<summary>3. Una memoria técnica de una instalación de autoconsumo de 5 kW con batería y respaldo dice: «El inversor híbrido se conecta a una base de enchufe del circuito C2 del garaje. En caso de corte de red, el inversor alimenta la vivienda en isla; la protección contra contactos indirectos la proporciona el interruptor automático de 16 A del circuito». Señala lo que incumple y por qué.</summary>

Primera: con excedentes, el inversor va en un **circuito independiente y dedicado** con su diferencial de tipo A de 30 mA (ITC-BT-40, 4.3); un enchufe del C2 no lo es, y el C2 (2,5 mm², 16 A) llevaría los 21,74 A del inversor más sus cargas, con una parte entrando por el otro extremo, que su automático no ve. Segunda: en isla, un magnetotérmico de 16 A no despeja una falta alimentada por el inversor (unos 24 A, cuando la curva C pide 80–160 A); la protección es el diferencial. Tercera: para que el diferencial funcione en isla, el neutro de la generación tiene que ir a tierra con el polo auxiliar del 8.2.3, que la memoria no menciona. Falta también la protección de la batería en continua.
</details>
