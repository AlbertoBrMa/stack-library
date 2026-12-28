# La corriente y el cuerpo

Todo lo que viene en esta parte del libro (esquemas de tierra, diferencial, toma de tierra, baños) responde a una pregunta: ¿cuánta corriente puede atravesar a una persona, y durante cuánto tiempo, sin matarla? La parte II protege a los cables y la IV, a la instalación; esta protege a quien la usa, y para eso hay que saber qué le hace la corriente al cuerpo, con números y con su procedencia.

*Circuitos* (capítulo 1) dio los órdenes de magnitud: 0,5 mA se notan, 10 mA impiden soltar y por debajo de 100 mA ya puede haber fibrilación si el contacto dura más de medio segundo. *Electrónica de potencia* (capítulo 27) añadió las clases de aislamiento de los aparatos. Aquí se va más lejos: las zonas tiempo-corriente de la IEC 60479-1, por qué el tiempo pesa tanto como la intensidad, el camino de la corriente, la impedancia del cuerpo, de dónde salen los 50 V y los 24 V del Reglamento y por qué el diferencial de una vivienda es de 30 mA.

!!! nota "Un libro para entender, no para tocar"
    Recuerda lo que dice el capítulo 1: este libro no habilita para hacer ni reparar instalaciones. Los cálculos de este capítulo describen accidentes para entender cómo se evitan; ninguno se reproduce. Ni con la mano, ni con el polímetro, ni «para ver qué se siente».

## Lo que hace daño es la corriente, durante un tiempo

Cuando una persona toca a la vez dos puntos a distinta tensión, su cuerpo cierra un circuito. La corriente que circula depende de la tensión y de la impedancia del camino (la de su cuerpo, la de su calzado, la del suelo), pero el efecto fisiológico depende de **la corriente, su duración y su recorrido**. La tensión solo importa porque empuja la corriente. Es la idea de la Nota Técnica de Prevención NTP 400 del INSST, *Corriente eléctrica: efectos al atravesar el organismo humano* (1996), y del tema de riesgo eléctrico del propio INSST (versión de enero de 2026).

La referencia técnica es la **IEC 60479-1**, *Efectos de la corriente sobre el hombre y los animales domésticos*, que en España circula como UNE 20572-1 (la cita así el apartado 4.1 de la ITC-BT-24) y, en su versión de especificación técnica, como UNE-IEC/TS 60479-1 (la cita la ITC-RAT-13 del reglamento de alta tensión). Es una norma de pago; lo que sigue sale de fuentes públicas que la resumen: la NTP 400, el tema 38 del INSST, la guía técnica de diferenciales de ABB (2015) y la propia ITC-RAT-13, que publica en el BOE una tabla derivada de ella. La norma trata cuatro efectos, de menos a más grave:

- **Contracción muscular (tetanización).** La corriente excita los músculos igual que los nervios. Por encima del **umbral de no soltar**, la mano que agarra un conductor se cierra sobre él y la persona no puede soltarlo: el contacto se alarga, y con él todo lo demás.
- **Parada respiratoria**, si la corriente atraviesa los músculos que mueven el diafragma y el tórax.
- **Fibrilación ventricular**: los ventrículos dejan de contraerse a la vez y el corazón deja de bombear. No se para sola al retirar la corriente; sin un desfibrilador, mata en minutos. Es la causa principal de muerte por electrocución.
- **Quemaduras**, por el calor que la corriente libera en la piel y en los tejidos (efecto Joule, como en un cable: capítulo 5).

## Las zonas tiempo-corriente

La IEC 60479-1 resume los ensayos (en animales, en cadáveres y en voluntarios con corrientes bajas) en un diagrama con la corriente en el eje horizontal y la duración del paso en el vertical, los dos en escala logarítmica, para corriente alterna de 15 a 100 Hz y el recorrido **mano izquierda–pies**. Cuatro curvas lo dividen en zonas:

| Zona | Límite | Efecto habitual |
|---|---|---|
| 1 | hasta la curva a | Normalmente ninguna reacción |
| 2 | de a a b | Normalmente ningún efecto fisiológico peligroso |
| 3 | de b a c1 | Normalmente sin daño orgánico; contracciones musculares, dificultad para respirar, alteraciones reversibles del ritmo del corazón, que crecen con la corriente y el tiempo |
| 4 | más allá de c1 | Además, probabilidad de fibrilación: hasta un 5 % (curva c2), hasta un 50 % (curva c3) y más del 50 % por encima de c3; paradas cardíacas y respiratorias y quemaduras graves |

La curva **a** es el umbral de percepción: 0,5 mA en alterna, sea cual sea el tiempo (2 mA en continua). La **b** es la de no soltar, que la NTP 400 sitúa en unos 10 mA para contactos largos. La **c1** es el umbral de fibrilación. Las fuentes públicas dan puntos sueltos de esas curvas, y con ellos se ve la forma del diagrama sin copiar la norma:

- El tema 38 del INSST: con 50 mA se alcanza el umbral de no soltar hacia los 130 ms y el de fibrilación hacia los 900 ms.
- La guía de ABB: el punto de 100 mA y 500 ms está junto a la curva c1, y corresponde a una probabilidad de fibrilación del 0,14 %; por encima de 30 mA mano–pies, una persona puede morir si la corriente no se interrumpe en poco tiempo.
- La NTP 400: por debajo de 100 mA puede haber fibrilación si el contacto dura más de 500 ms.

![Gráfica de escala logarítmica doble con la corriente por el cuerpo en el eje horizontal, de 0,1 mA a 1000 mA, y la duración del paso en el vertical, de 10 ms a 10 s. Una línea vertical en 0,5 mA marca la curva a, el umbral de percepción; otra en 10 mA, el umbral de no soltar para contactos largos. Tres puntos de fuentes públicas: 50 mA y 130 ms, donde se alcanza el umbral de no soltar; 50 mA y 900 ms, donde se alcanza el de fibrilación; y 100 mA y 500 ms, junto a la curva c1. Encima, en escalera, el tiempo máximo de corte de un diferencial de 30 mA: 0,3 s desde 30 mA, 0,15 s desde 60 mA y 0,04 s desde 150 mA. Un último punto marca un contacto directo con 230 V y 1000 ohmios de cuerpo: 230 mA, cortado en 40 ms como mucho.](figures/10-time-current-points.svg "Puntos de las zonas tiempo-corriente que publican el INSST y ABB, y la escalera de tiempos máximos de un diferencial de 30 mA")

La figura no dibuja las curvas c1 a c3, porque su trazado exacto está en la norma, pero los puntos bastan para la idea que importa: **el umbral de fibrilación baja mucho cuando el contacto pasa de unas décimas de segundo**. Con 50 mA, un contacto de 100 ms deja a la persona en la zona 3; uno de un segundo, en la 4.

### Por qué el tiempo pesa tanto: el periodo vulnerable

El corazón late una vez por segundo, más o menos, y no es igual de sensible en todo el ciclo. La NTP 400 explica que hay un **periodo vulnerable** de alrededor del 10 % del ciclo, en la primera parte de la onda T del electrocardiograma, cuando los ventrículos se están recuperando de la contracción. Una corriente que coincide con ese instante puede desordenar la recuperación y disparar la fibrilación con mucha menos intensidad de la que haría falta en el resto del ciclo.

De ahí sale la forma del diagrama. Un choque más corto que un latido tiene una probabilidad pequeña de coincidir con el periodo vulnerable, y hace falta mucha corriente para fibrilar. Un choque que dura más de un ciclo cardíaco lo atraviesa seguro, y el umbral cae en picado. Por eso todas las protecciones de este libro hablan de tiempos de corte por debajo del segundo: 0,4 s en un esquema TN de 230 V, 0,2 s en un TT (capítulo 11) y 40 ms en un diferencial con una corriente de defecto grande. Una protección no tiene que impedir que pase la corriente, cosa imposible en un contacto directo; tiene que cortarla **antes de que el corazón entre en su periodo vulnerable con la corriente todavía pasando**.

## El camino de la corriente

El diagrama vale para el recorrido mano izquierda–pies, el habitual en un contacto indirecto (la mano toca la carcasa de un aparato, los pies están en el suelo). Otros caminos llevan una fracción distinta de la corriente por el corazón. La IEC 60479-1 lo resume en el **factor de corriente de corazón** F: una corriente Ih por un camino cualquiera es tan peligrosa como una corriente `Iref = F · Ih` por el camino de referencia. El INSST da el ejemplo mano–mano, con F = 0,4, y la NTP 400 cuenta que el camino más peligroso es pecho–mano izquierda y el menos peligroso, espalda–mano derecha.

```python
def equivalente_mano_pies(i_camino_ma, factor_corazon):
    """Corriente mano izquierda-pies con el mismo riesgo de fibrilación (IEC 60479-1)."""
    return i_camino_ma * factor_corazon


F_MANO_MANO = 0.4                      # ejemplo del INSST
print(equivalente_mano_pies(200, F_MANO_MANO))  # => 80.0
print(round(30 / F_MANO_MANO))  # => 75
```

Doscientos miliamperios de mano a mano se parecen, en riesgo de fibrilación, a 80 mA de mano a pies; y una corriente mano–mano tiene que ser 2,5 veces mayor que la de referencia para el mismo peligro. Eso no hace inofensivo el contacto mano–mano (el típico de quien sujeta un cable pelado con una mano y la caja metálica con la otra): 200 mA bastan para quemar y para impedir soltar, y la corriente sigue cruzando el pecho.

## La impedancia del cuerpo

Falta pasar de corriente a tensión, que es lo que sabemos de una instalación. El cuerpo no es una resistencia fija. La IEC 60479-1 lo modela como dos impedancias de piel, una en cada punto de contacto, y una impedancia interna entre ellas:

- La **piel** es una capa delgada y mala conductora con mucha superficie: una resistencia en paralelo con un condensador. Con la piel seca y poca tensión, manda ella y la impedancia total es de miles de ohmios. Pero la piel **se perfora**: la NTP 400 explica que su impedancia cae rápidamente por encima de unos 50 V. La humedad, el sudor, una herida, la presión y la superficie de contacto (agarrar una barandilla frente a rozarla con un dedo) la bajan también.
- La **impedancia interna** (sangre, músculo, órganos) es casi resistiva y depende sobre todo del camino. Es lo que queda cuando la piel ya no cuenta.

![Esquema equivalente del cuerpo humano para el recorrido mano-pies, de izquierda a derecha. Desde el borne de la mano, la impedancia de la piel de la mano: una resistencia Rp en paralelo con un condensador Cp. Después, la impedancia interna Zi, casi resistiva. Luego la piel de los pies, otra Rp en paralelo con otra Cp. Fuera del cuerpo, bajando hacia la tierra, dos resistencias en serie: la del calzado y la de contacto con el suelo, 3·ρs por pie. Un rótulo encima recuerda que para los cálculos el cuerpo se toma como 1000 ohmios convencionales, el valor de la ITC-RAT-13.](figures/10-body-impedance.svg "El modelo de la IEC 60479-1: dos impedancias de piel y una interna; fuera, calzado y suelo")

El efecto capacitivo de la piel explica otro dato de la NTP 400: con 220 V a 1000 Hz, la impedancia de la piel es poco más de la mitad que a 50 Hz. La reactancia de un condensador baja con la frecuencia (capítulo 22 de *Circuitos*), así que la corriente de alta frecuencia atraviesa mejor la piel, aunque sus efectos en el corazón sean menores (NTP 437).

Para los cálculos de seguridad no se usa la impedancia de cada persona, que nadie conoce, sino un valor convencional. La ITC-RAT-13 fija **1000 Ω** para el cuerpo entre la mano y los pies, y la NTP 400 usa valores de 1500 a 2500 Ω entre mano y pies. Con la tensión de la red:

```python
U_RED = 230                            # V, tensión simple
for z_cuerpo in (1000, 1500, 2500):    # Ω: ITC-RAT-13 y NTP 400
    print(z_cuerpo, round(U_RED / z_cuerpo * 1000), "mA")
print(round(U_RED / 1000 * 1000))  # => 230
print(U_RED / 2500 * 1000 > 50)  # => True
```

Doscientos treinta miliamperios con la impedancia de la ITC-RAT-13 y casi cien con la mayor de la NTP 400: en cualquier caso, muy por encima del umbral de no soltar y en la zona en que medio segundo ya puede fibrilar.

### Calzado y suelo

Entre los pies y la tierra lejana hay más resistencia: la del calzado y la de contacto de cada pie con el suelo. La ITC-RAT-13 da los valores que se usan en España para calcular instalaciones de alta tensión y que sirven aquí para entender los órdenes de magnitud:

- Cada pie se asimila a una placa de 200 cm² apretada con 250 N contra el suelo, y su resistencia de contacto es **3 ρs**, con ρs la resistividad superficial del suelo en Ω·m (el capítulo 13 explica de dónde sale).
- El calzado de suela aislante se toma como **2000 Ω** por pie, y como cero donde la gente puede ir descalza: piscinas, jardines, campings.

Los dos pies están en paralelo en un contacto mano–pies, así que la resistencia que se suma a la del cuerpo es la mitad de la de un pie con su calzado. Con 1000 Ω de cuerpo:

```python
Z_CUERPO = 1000.0                      # Ω, ITC-RAT-13
R_CALZADO = 2000.0                     # Ω por pie, ITC-RAT-13


def r_contacto_mano_pies(rho_suelo, calzado=True):
    """Resistencia en serie con el cuerpo: los dos pies, en paralelo, con su calzado y su contacto."""
    un_pie = (R_CALZADO if calzado else 0.0) + 3 * rho_suelo
    return un_pie / 2


def corriente_cuerpo_ma(u_contacto, rho_suelo, calzado=True):
    return u_contacto / (Z_CUERPO + r_contacto_mano_pies(rho_suelo, calzado)) * 1000


print(round(corriente_cuerpo_ma(230, 200)))  # => 100
print(round(corriente_cuerpo_ma(230, 50, calzado=False)))  # => 214
print(round(corriente_cuerpo_ma(50, 200)))  # => 22
```

Con zapatos y un suelo de 200 Ω·m, los mismos 230 V dejan pasar 100 mA; descalzo sobre un suelo húmedo de 50 Ω·m, 214 mA. Y 50 V con zapatos dan 22 mA, por encima del umbral de no soltar pero por debajo de los 30 mA que la guía de ABB da como frontera de lo que un contacto sostenido puede tener de mortal. Esa diferencia entre un suelo seco con zapatos y un suelo mojado descalzo es la razón de que los baños, las piscinas y las obras tengan reglas propias (capítulo 14) y una tensión límite más baja.

## De la corriente a la tensión de contacto: 50 V y 24 V

Hay tres tensiones que conviene no confundir, porque las mezclan muchos textos:

- **Tensión de defecto**: la que toma una masa (la carcasa metálica de un aparato) respecto a la tierra lejana cuando falla su aislamiento.
- **Tensión de contacto presunta**: la que aparecería entre dos partes que una persona puede tocar a la vez (la masa y el suelo, la masa y un grifo) si la persona no estuviera. Es la que se calcula en una instalación, porque no depende de quién toque.
- **Tensión de contacto** (la que la ITC-RAT-13 llama *aplicada*): la que queda entre la mano y los pies con la persona puesta. Es menor que la presunta, porque parte cae en el calzado y en el suelo.

El REBT no trabaja con corrientes por el cuerpo, sino con una **tensión de contacto límite convencional**: la tensión de contacto presunta que se puede mantener indefinidamente sin peligro. El apartado 4.1 de la ITC-BT-24 la fija en **50 V** eficaces en condiciones normales y admite valores más bajos en ciertos casos; el apartado 9 de la ITC-BT-18 pide que ninguna masa pueda dar más de **24 V en un local o emplazamiento conductor** y 50 V en los demás. Son también las tensiones de seguridad que recoge la NTP 400: 24 V en emplazamientos húmedos y 50 V en secos. La cuenta de arriba da una idea del porqué: 50 V con calzado dan del orden de 22 mA, por debajo de esos 30 mA; descalzo y con los pies mojados, la misma corriente aparece con bastante menos tensión, y por eso el límite baja a 24 V donde la persona puede estar mojada.

Si la tensión de contacto presunta puede pasar de ese límite, la instalación tiene que cortar la alimentación **pronto**, tanto más pronto cuanto mayor sea la tensión. La ITC-RAT-13 publica en el BOE la relación entre tiempo y tensión que admite para las instalaciones de alta tensión, derivada de la IEC 60479-1 con hipótesis explícitas: corriente mano–pies, solo la impedancia del cuerpo (sin calzado ni suelo), una impedancia que el 50 % de la gente no supera y una probabilidad de fibrilación del 5 % (la curva c2):

| Duración de la falta (s) | 0,05 | 0,10 | 0,20 | 0,30 | 0,40 | 0,50 | 1,00 | 2,00 | 5,00 | 10,00 | > 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Tensión de contacto aplicada admisible Uca (V) | 735 | 633 | 528 | 420 | 310 | 204 | 107 | 90 | 81 | 80 | 50 |

![Gráfica con la duración de la falta en escala logarítmica, de 0,05 s a 20 s, en el eje horizontal, y la tensión de contacto aplicada admisible de la ITC-RAT-13, de 0 a 800 V, en el vertical. La curva baja de 735 V a 0,05 s a 204 V a 0,5 s, 107 V a 1 s y 80 V a 10 s, y se queda en 50 V para más de 10 s. Dos líneas horizontales marcan los 50 V y los 24 V de la tensión límite convencional de baja tensión. Una línea vertical en 0,2 s señala el tiempo máximo de desconexión de un circuito final en esquema TT a 230 V, y otra en 0,4 s, el de un esquema TN.](figures/10-touch-voltage-time.svg "La tensión de contacto aplicada admisible de la ITC-RAT-13 frente al tiempo, con los 50 V y 24 V de baja tensión")

La tabla dice dos cosas. Para más de 10 s, el límite es **50 V**: el mismo número que la baja tensión adopta como límite convencional para un contacto de duración indefinida. Y para tiempos cortos se tolera mucho más: 528 V durante 0,2 s. La baja tensión no aprovecha esa curva punto a punto; en su lugar, la UNE-HD 60364-4-41 (que recoge la GUÍA-BT-24) fija **tiempos máximos de desconexión** para los circuitos finales: 0,4 s en TN y 0,2 s en TT para 230 V. Con esos tiempos, una tensión de contacto presunta de 115 V (la típica de un defecto en un esquema TN, capítulo 11) queda muy por debajo de lo admisible.

La tabla se puede usar para saber qué tiempo de corte tolera una tensión dada. Entre dos puntos se interpola; aquí, linealmente en el logaritmo del tiempo, que es como está dibujada la curva:

```python
import bisect
import math

T_RAT = [0.05, 0.10, 0.20, 0.30, 0.40, 0.50, 1.00, 2.00, 5.00, 10.00]
UCA_RAT = [735, 633, 528, 420, 310, 204, 107, 90, 81, 80]


def uca_admisible(t):
    """Tensión de contacto aplicada admisible (V) para una falta de t segundos (ITC-RAT-13, tabla 1)."""
    if t > T_RAT[-1]:
        return 50.0
    t = max(t, T_RAT[0])
    k = min(bisect.bisect_left(T_RAT, t), len(T_RAT) - 1)
    if T_RAT[k] == t:
        return float(UCA_RAT[k])
    x0, x1 = math.log(T_RAT[k - 1]), math.log(T_RAT[k])
    f = (math.log(t) - x0) / (x1 - x0)
    return UCA_RAT[k - 1] + f * (UCA_RAT[k] - UCA_RAT[k - 1])


print(uca_admisible(0.2))  # => 528.0
print(round(uca_admisible(0.04 * 2)))  # => 666
print(uca_admisible(30))  # => 50.0
```

## Por qué 30 mA

Llegamos al aparato que más vidas salva en una vivienda. La ITC-BT-25 (apartado 2.1) exige en el cuadro de toda vivienda uno o varios interruptores diferenciales con una sensibilidad de **30 mA como máximo** para todos los circuitos, y la ITC-BT-24 (apartado 3.5) reconoce los de 30 mA o menos como **protección complementaria contra contactos directos**: si falla el aislamiento o alguien hace una imprudencia y toca una parte activa.

La primera idea que hay que desmontar es la más extendida: **un diferencial de 30 mA no limita a 30 mA la corriente que te atraviesa**. Nada en él limita la corriente; el capítulo 12 explica que solo la mide. Si una persona toca la fase con los pies en el suelo, la corriente es la que fijan la tensión y su impedancia, 230 mA en la cuenta convencional, y el diferencial lo que hace es **cortarla deprisa**. Las normas de producto (UNE-EN 61008-1 y 61009-1, según la GUÍA-BT-24) fijan los tiempos máximos de corte de un diferencial de tipo general:

| Corriente diferencial | IΔn | 2 IΔn | 5 IΔn |
|---|---|---|---|
| Tiempo máximo de corte (s) | 0,3 | 0,15 | 0,04 |

Y el umbral de disparo está entre 0,5 IΔn y IΔn: uno de 30 mA dispara en algún punto entre 15 y 30 mA, nunca por encima de 30 mA, y puede no hacerlo por debajo de 15 mA.

```python
def t_max_corte(i_ma, i_dn_ma=30):
    """Tiempo máximo de corte (s) de un diferencial de tipo general; None si no está obligado a disparar."""
    if i_ma < i_dn_ma:
        return None
    if i_ma < 2 * i_dn_ma:
        return 0.3
    if i_ma < 5 * i_dn_ma:
        return 0.15
    return 0.04


casos = {"contacto directo, 1000 Ω": 230, "con zapatos y suelo seco": 100, "50 V con zapatos": 22}
for caso, i_ma in casos.items():
    print(caso, i_ma, "mA:", t_max_corte(i_ma))
print(t_max_corte(230))  # => 0.04
print(t_max_corte(100))  # => 0.15
print(t_max_corte(22))  # => None
```

Pon esos puntos en la figura de las zonas. El contacto directo convencional, 230 mA durante 40 ms como mucho, queda muy por debajo del punto de 100 mA y 500 ms que la guía de ABB sitúa junto a la curva c1: la corriente es grande, pero dura menos que un latido. El contacto con zapatos, 100 mA durante 0,15 s como mucho, dura menos de un tercio de esos 500 ms. Con 50 mA el diferencial tendría hasta 0,3 s, y el ejemplo del INSST necesitaba unos 900 ms para llegar al umbral de fibrilación con esa corriente. Y por debajo de 30 mA, donde el diferencial puede no disparar, la corriente está en la zona 2 o 3: molesta, puede asustar y provocar una caída, pero no fibrila.

Ese es el porqué del número. Treinta miliamperios es una sensibilidad lo bastante baja para que, con la curva de tiempos de la norma, cualquier corriente que el diferencial deje pasar sin cortar esté por debajo del umbral de fibrilación, y cualquier corriente mayor se corte antes de que pueda llegar a él. Uno de 300 mA no lo consigue: podría no disparar con 200 mA, que en un segundo están de lleno en la zona 4. Por eso los de 300 mA protegen contra contactos indirectos (si la toma de tierra es buena, capítulo 11) y contra incendios por fugas a tierra (GUÍA-BT-24, anexo I), pero no contra contactos directos.

Con dos límites. Si la persona toca fase y neutro sin tocar tierra, la corriente vuelve por el neutro y para el diferencial es un consumo más (la corriente que sale por la fase vuelve entera por el neutro: Kirchhoff, *Circuitos*, capítulo 7); 230 mA son una carga ridícula para un automático de 16 A. Y cortar en 40 ms no evita la sacudida ni la caída de una escalera.

## Continua y otras frecuencias

Los cargadores de coche, los inversores fotovoltaicos y las baterías del capítulo 22 traen corriente continua a la vivienda, así que conviene saber que el cuerpo la soporta algo mejor:

- El umbral de percepción en continua es de **2 mA** (frente a 0,5 mA en alterna), y solo se nota al conectar y al desconectar, no mientras pasa (NTP 400 y tema 38 del INSST).
- El umbral de no soltar en continua es difícil de establecer, porque no hay contracción sostenida.
- El de fibrilación depende de la polaridad: con el negativo en los pies (corriente descendente) es del orden del **doble** que con el positivo en los pies (corriente ascendente), según el INSST.
- Con frecuencias por encima de unos cientos de hercios, los umbrales suben, y por encima de 100 kHz no hay valores experimentales (NTP 400; la NTP 437 se dedica a esas frecuencias).

Que sea algo menos peligrosa no la hace segura: los paneles de un tejado dan cientos de voltios de continua y no se apagan mientras haya luz.

## Con el ordenador: una persona y una lavadora averiada

Junta todo en la vivienda de referencia del capítulo 1, que es un esquema TT (capítulo 11). La toma de tierra de la vivienda tiene RA = 10 Ω (la calcula el capítulo 13) y el neutro de la red está unido a tierra en el centro de transformación con RB = 20 Ω. Falla el aislamiento de la resistencia de una lavadora y su carcasa queda unida a la fase. Una persona con zapatos, en el lavadero, toca la carcasa; el suelo tiene 200 Ω·m. Hay dos situaciones: con el conductor de protección bien conectado y con el conductor de protección cortado (un enchufe sin toma de tierra, un adaptador, un borne suelto).

La netlist modela la red de 230 V como una fuente ideal (los pocos décimos de ohmio de la red y de la derivación individual no cambian nada al lado de RA y RB) y la persona como su cuerpo en serie con sus dos pies en paralelo, de calzado y suelo, hacia la tierra lejana. Con `alter` se rompe el conductor de protección (una resistencia de 1 MΩ en lugar de 1 mΩ):

```spice
Persona que toca la carcasa de una lavadora en defecto, esquema TT
VRED f 0 230
RB 0 tierra 20
RDEF f masa 1m
RPE masa pe 1m
RA pe tierra 10
RCUERPO masa pies 1000
RPIES pies tierra 1300
.control
op
let ud_bien = v(masa) - v(tierra)
let ic_bien = (v(masa) - v(pies)) / 1000
print ud_bien  $ => 76,6 V
print ic_bien  $ => 33,3 mA
alter RPE 1meg
op
let ud_mal = v(masa) - v(tierra)
let ic_mal = (v(masa) - v(pies)) / 1000
print ud_mal  $ => 228 V
print ic_mal  $ => 99,1 mA
.endc
.end
```

Los 1300 Ω de los pies son la mitad de 2000 + 3·200. Con la tierra bien hecha, la carcasa sube a 76,6 V respecto a la tierra lejana y por la persona pasan 33,3 mA: más de la sensibilidad del diferencial, que tiene que disparar en 0,3 s como mucho. Pero el diferencial no espera a la persona: la corriente de defecto, 7,7 A por RA y RB, ya lo había hecho disparar antes de que nadie tocara la lavadora. Esa es la ventaja de la toma de tierra: el defecto se descubre **solo**, sin víctima.

Sin conductor de protección, la carcasa se queda a casi toda la tensión de la red y el único camino a tierra es la persona: 99 mA. El diferencial disparará en 0,15 s como mucho, pero solo **cuando alguien toque**; y con un suelo más aislante la corriente podría quedar por debajo de 15 mA: sacudida sin disparo, y la carcasa seguiría en tensión.

## Avería

En una vivienda antigua reformada hace años, la usuaria cuenta que la lavadora «da calambre» cuando la toca a la vez que el grifo metálico del fregadero, y que el diferencial de 30 mA, que el botón de prueba demuestra que funciona, no salta. Una empresa instaladora visita la vivienda y anota:

- La lavadora está enchufada a una base de toma de corriente sin contacto de tierra (un modelo antiguo de dos alveolos).
- Con la lavadora desenchufada y llevada al taller, el técnico mide entre la fase de la clavija y la carcasa una resistencia de aislamiento de unos 10 kΩ (lo normal es del orden de megaohmios), por humedad en la resistencia calefactora.
- La tubería del agua es metálica y llega enterrada desde la calle.

Calcula qué pasa en el contacto y por qué el diferencial no salta.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La carcasa no está unida a tierra, así que con la lavadora sola no hay corriente de defecto y el diferencial no ve nada: la carcasa flota a la tensión que le dé el divisor entre su fuga y las capacidades parásitas. Cuando la usuaria toca a la vez la carcasa y el grifo, cierra el circuito fase → 10 kΩ de aislamiento → mano → cuerpo → mano → grifo → tubería enterrada → tierra → RB → neutro. El camino mano–mano tiene del orden de 1000 Ω, y la tubería y RB son despreciables al lado de 10 kΩ:

```python
i_ma = 230 / (10_000 + 1000 + 20) * 1000
print(round(i_ma, 1))  # => 20.9
print(15 <= i_ma <= 30)  # => True
```

Veintiún miliamperios: un calambre fuerte, por encima del umbral de no soltar, en la franja de 15 a 30 mA en la que el diferencial **puede** disparar o no. No está averiado; trabaja dentro de su norma. Fallan la instalación y el aparato: falta el conductor de protección y hay una fuga de aislamiento. Con la base de tierra conectada, los 23 mA de fuga circularían siempre por RA y el diferencial dispararía al enchufar la lavadora, sin víctima. La solución es que una empresa instaladora habilitada lleve el conductor de protección a esa base (y a las demás) y que la lavadora se repare; mientras tanto, desenchufada. Un adaptador «con tierra» sobre una base sin ella no arregla nada.
</details>

## Resumen

- El daño lo hace la corriente por el cuerpo, según su intensidad, su duración y su recorrido; la tensión solo la empuja. La referencia es la IEC 60479-1 (UNE 20572-1), de pago, resumida en la NTP 400, el tema 38 del INSST y las guías de fabricantes.
- Las zonas tiempo-corriente (mano izquierda–pies, 15–100 Hz): percepción en 0,5 mA (curva a), no soltar hacia los 10 mA en contactos largos (b), umbral de fibrilación (c1) y probabilidades de fibrilación del 5 % (c2) y el 50 % (c3). Con 50 mA, no soltar hacia los 130 ms y fibrilación hacia los 900 ms (INSST); 100 mA y 500 ms está junto a c1 (ABB).
- El umbral de fibrilación cae cuando el contacto dura más de un latido, por el periodo vulnerable del ciclo cardíaco: las protecciones cortan en décimas de segundo.
- El factor de corriente de corazón traduce otros caminos al de referencia (mano–mano, F = 0,4).
- La impedancia del cuerpo es la de la piel (que se perfora por encima de unos 50 V) más la interna. Para calcular se usa 1000 Ω (ITC-RAT-13); el calzado aporta 2000 Ω por pie y el contacto de cada pie con el suelo, 3 ρs.
- La tensión límite convencional es 50 V (ITC-BT-24) y 24 V en locales conductores (ITC-BT-18); la ITC-RAT-13 publica la curva tiempo-tensión, que vale 50 V para más de 10 s.
- El diferencial de 30 mA no limita la corriente: la corta en 0,3, 0,15 o 0,04 s según sea 1, 2 o 5 veces IΔn, y dispara entre 15 y 30 mA. Con esa curva, lo que deja pasar queda por debajo del umbral de fibrilación. No ve un contacto entre fase y neutro.
- La continua tiene umbrales más altos (2 mA de percepción) y depende de la polaridad; no por eso es segura.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que «con un diferencial de 30 mA, por tu cuerpo nunca pueden pasar más de 30 mA». ¿Qué tiene de verdad y qué no?</summary>

No tiene nada de verdad en lo que afirma y algo de verdad en lo que intuye. El diferencial no está en serie con la persona limitando nada: mide la diferencia entre la corriente que sale por la fase y la que vuelve por el neutro y, si pasa del umbral, abre sus contactos. La corriente por el cuerpo la fijan la tensión y la impedancia del camino; con 230 V y 1000 Ω, 230 mA. Lo que sí hace el diferencial es limitar el **tiempo**: con 230 mA, más de cinco veces su sensibilidad, tiene que cortar en 40 ms como mucho, menos que un latido, y eso deja el contacto lejos del umbral de fibrilación. Lo que intuye tu compañero es que el diferencial convierte un contacto mortal en uno que casi nunca lo es. Y dos matices: no protege de un contacto entre fase y neutro sin paso a tierra, y no evita la sacudida, solo la acorta.
</details>

<details class="ej" markdown="1">
<summary>2. En una terraza, una persona descalza sobre baldosa mojada (toma ρs = 50 Ω·m) toca una luminaria con un defecto que la pone a 120 V respecto a la tierra lejana. Calcula la corriente por su cuerpo, el tiempo máximo en que la cortaría un diferencial de 30 mA y la tensión que queda en su cuerpo. ¿Está dentro de lo que admite la tabla de la ITC-RAT-13 para ese tiempo?</summary>

Descalza, sin calzado: cada pie aporta 3·50 = 150 Ω, los dos en paralelo 75 Ω, y el cuerpo 1000 Ω.

```python
r_pies = 3 * 50 / 2
i_ma = 120 / (1000 + r_pies) * 1000
u_cuerpo = i_ma / 1000 * 1000
print(round(i_ma, 1))  # => 111.6
print(round(u_cuerpo))  # => 112
```

Son 111,6 mA, entre 2 y 5 veces IΔn, así que el diferencial tiene que cortar en 0,15 s como mucho. La tensión en el cuerpo (la tensión de contacto aplicada) es de 112 V. La tabla de la ITC-RAT-13 admite, para 0,15 s, un valor entre los 633 V de 0,1 s y los 528 V de 0,2 s: muy por encima. Está dentro, con margen. Sin diferencial, en cambio, un magnetotérmico de 10 A no vería esos 112 mA, el contacto duraría lo que la persona tardara en soltarse (y 111 mA está por encima del umbral de no soltar) y la tabla, para más de 10 s, solo admite 50 V. Es el porqué de que la ITC-BT-25 exija diferencial de 30 mA en todos los circuitos de una vivienda, también en los de la terraza, y de que la tensión límite sea menor en los locales mojados (capítulo 14).
</details>

<details class="ej" markdown="1">
<summary>3. Revisas la memoria técnica de una reforma, generada con un asistente de IA, que dice: «La tensión de contacto máxima admisible es de 50 V según la ITC-BT-18, por lo que en el baño basta con que la resistencia de tierra cumpla RA · 0,03 A ≤ 50 V, es decir, RA ≤ 1667 Ω». ¿Qué falla?</summary>

Dos cosas. La primera: un baño es un local en el que la persona puede estar mojada y descalza, y la ITC-BT-18 (apartado 9) pide 24 V en los locales o emplazamientos conductores; con el criterio del propio texto saldría RA ≤ 800 Ω. La segunda, más de fondo: en un baño la protección no descansa solo en la toma de tierra. La ITC-BT-27 (capítulo 14) exige además una conexión equipotencial suplementaria entre las partes metálicas y limita qué aparatos van en cada volumen. Y un electrodo de cientos de ohmios no garantiza nada «a lo largo del tiempo», como pide la ITC-BT-18; la GUÍA-BT-26 da 37 Ω como referencia práctica para un edificio sin pararrayos. Es el error típico de un texto generado: una fórmula correcta con el dato del caso general donde rige uno particular.
</details>
