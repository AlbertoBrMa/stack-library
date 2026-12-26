# Pensar como un reparador

Un aparato que no funciona llega a la mesa con una frase: «no enciende», «a veces se reinicia», «hace un ruido raro». Delante tienes cientos de componentes y la tentación de empezar por el que más sospechoso parece: el condensador abombado, el chip que se calienta, la pieza que «siempre falla en estos». A veces aciertas. Cuando no, cambias tres piezas, levantas un pad y el aparato sigue igual, pero ahora con dos averías.

Los buenos reparadores no aciertan más porque tengan mejor olfato, sino porque tienen un **método**: convierten el síntoma en una lista de causas posibles, eligen la medida que más causas descarta por minuto de trabajo y no tocan nada hasta saber qué van a aprender de ello. Este capítulo es ese método, con las matemáticas que lo justifican: la búsqueda binaria en una cadena de bloques (cuántas medidas hacen falta, en el peor caso y de media), la probabilidad a priori de cada causa y la regla de Bayes para actualizarla con cada medida, el coste de las medidas y el cuaderno donde todo queda apuntado. Los capítulos siguientes de esta parte dan las herramientas: los instrumentos (capítulo 13), entender un aparato sin esquema (capítulo 14) y medir dentro del circuito sin que la placa te engañe (capítulo 15). El 16 lo junta todo en una placa con averías sembradas.

## El ciclo: síntoma, hipótesis, medida, conclusión

Diagnosticar es aplicar el método científico a escala de mesa. Cada vuelta tiene cuatro pasos.

**El síntoma, con precisión.** «No enciende» no es un síntoma útil: ¿el LED de encendido no luce?, ¿la fuente de laboratorio marca 0 mA, o marca el límite?, ¿hace algo al principio y luego se apaga? La primera tarea es reproducir el fallo tú mismo y describirlo con números y condiciones: con qué alimentación, después de cuánto tiempo, en frío o en caliente. Un síntoma que no puedes reproducir no lo puedes diagnosticar; lo más que puedes hacer es provocarlo (más adelante, en las averías intermitentes).

**Las hipótesis.** Una hipótesis es una causa que explicaría **todo** el síntoma, no solo una parte. Si la placa no enciende y además el adaptador se calienta, «el regulador está abierto» no vale: un regulador abierto no calienta el adaptador; un cortocircuito detrás del adaptador, sí. Escribe la lista entera, aunque alguna te parezca improbable: lo que no está en la lista no se puede descartar ni confirmar.

**La medida que discrimina.** Una medida sirve si su resultado es **distinto** según qué hipótesis sea la cierta. Medir la tensión de la pila cuando todas las hipótesis predicen que estará bien no enseña nada, por fácil que sea. La pregunta antes de cada medida es: «si sale A, descarto estas; si sale B, descarto estas otras». Si no sabes qué va a salir en cada caso, aún no estás listo para medir: vuelve al esquema, a la hoja de datos o a la placa buena.

**La conclusión, y comprobarla.** Cuando queda una hipótesis, se repara y se comprueba que el síntoma ha desaparecido **y** que la causa explica todo lo observado. Si cambias un fusible fundido y la placa funciona, no has terminado: algo fundió el fusible. Si no lo encuentras, volverá a fundirse.

![Diagrama de flujo del diagnóstico. Arriba, la caja «Síntoma: reprodúcelo y descríbelo con números». Una flecha baja a «Hipótesis: causas que explican todo el síntoma». De ahí a «Elige la medida que más discrimina por minuto», luego a «Antes de medir: qué esperas en cada hipótesis», y a «Mide y apunta en el cuaderno». Sigue un rombo con la pregunta «¿Queda una sola hipótesis?»: si la respuesta es no, una flecha vuelve a la caja de las hipótesis para tachar las descartadas y, si hace falta, añadir otras nuevas; si es sí, la flecha baja a «Repara» y luego a un segundo rombo, «¿Desaparece el síntoma y la causa lo explica todo?». Si es no, una flecha vuelve también a las hipótesis; si es sí, termina en «Cierra el cuaderno: causa, reparación y prueba».](figures/12-diagnosis-loop.svg "El ciclo del diagnóstico: cada medida se elige y se predice antes de hacerla")

El paso que más se salta es el cuarto de la figura: **predecir antes de medir**. Parece una pérdida de tiempo, pero es lo que convierte una lectura del polímetro en información. Si mides 4,7 V en un raíl de 5 V sin haber pensado qué esperabas, no sabes si es normal (un diodo de protección en serie, capítulo 8) o una pista con una soldadura resistiva. Si lo habías predicho, 4,7 V te dice algo, sea lo que sea.

Un ejemplo pequeño, para fijar las ideas. Un aparato alimentado por USB no hace nada al conectarlo. Las hipótesis: el cable (o el conector), un fusible reajustable (PTC) disparado o abierto, el regulador de 3,3 V, una soldadura o una pista rota en la alimentación, el microcontrolador. La medida «tensión en los pines de entrada del conector, en la placa» separa el cable (0 V) de todo lo demás (5 V). La medida «3,3 V a la salida del regulador» separa el microcontrolador (3,3 V presentes) de todo lo que hay antes. Cuál hacer primero no es cuestión de gusto: lo deciden la probabilidad de cada causa y lo que cuesta cada medida, como verás enseguida.

## Dividir en mitades

Muchos aparatos son, a efectos del diagnóstico, una **cadena**: la energía o la señal pasa por una serie de bloques, y si un bloque falla, todo lo que hay detrás está mal. Una cadena de alimentación (conector, protección, regulador, filtros, chip) o una de señal (sensor, amplificador, filtro, ADC, firmware, salida) se comportan así. En una cadena, cada medida en un punto intermedio responde a una pregunta de sí o no: «¿está bien la señal aquí?». Si lo está, la avería está detrás; si no, delante.

Recorrer la cadena desde el principio, punto a punto, es lo intuitivo y lo lento. Lo rápido es medir **en la mitad**: cada medida divide entre dos el trozo sospechoso, como la búsqueda binaria de una lista ordenada. Con N bloques, en el peor caso hacen falta `⌈log₂ N⌉` medidas:

```python
import math

def binaria(n):                              # medidas en el peor caso: dividir siempre en mitades
    return math.ceil(math.log2(n))

def secuencial_media(n):                     # medir la salida del bloque 1, luego la del 2...
    # si falla el bloque k < n, se ve en la medida k; si falla el último, bastan n - 1
    return (sum(range(1, n)) + (n - 1)) / n

for n in (8, 16, 64):
    print(n, binaria(n), round(secuencial_media(n), 2))
```

```text
8 3 4.38
16 4 8.44
64 6 32.48
```

Con 8 bloques la diferencia es pequeña (3 medidas frente a 4,4 de media); con 64, enorme. En la práctica las cadenas son cortas, pero cada «bloque» puede tener dentro su propia cadena, y la regla se aplica a todos los niveles: primero divides el aparato, luego el bloque sospechoso, luego la parte del bloque.

Comprobémoslo buscando de verdad: para cada posición posible de la avería, cuántas medidas hace la búsqueda binaria hasta aislarla.

```python
def buscar(n, averiado):
    """Búsqueda binaria en una cadena de n bloques; devuelve (bloque encontrado, medidas)."""
    lo, hi, medidas = 0, n - 1, 0            # la avería está en los bloques lo..hi
    while lo < hi:
        mitad = (lo + hi) // 2
        medidas += 1                         # ¿está bien la salida del bloque «mitad»?
        if averiado <= mitad:
            hi = mitad                       # no: la avería está en lo..mitad
        else:
            lo = mitad + 1                   # sí: está detrás
    return lo, medidas

resultados = [buscar(8, k) for k in range(8)]
print(all(encontrado == k for k, (encontrado, _) in enumerate(resultados)))  # => True
print(max(m for _, m in resultados))  # => 3
print(sum(m for _, m in resultados) / 8)  # => 3.0
```

![Diagrama de bloques de una cadena de ocho bloques de un aparato alimentado por USB, de izquierda a derecha: conector USB, protección (PTC y diodo), regulador de 3,3 V, filtro, microcontrolador, driver, motor y sensor de posición. La avería está en el bloque 6, el driver, marcado en amarillo. Debajo, tres puntos de medida numerados en el orden en que se hacen: la medida 1, en la salida del bloque 4 (el filtro), está bien, así que la avería está en los bloques 5 a 8; la medida 2, en la salida del bloque 6 (el driver), está mal, así que está en el 5 o el 6; la medida 3, en la salida del bloque 5 (el microcontrolador), está bien: la avería es el bloque 6. Una nota dice que tres medidas bastan para ocho bloques, porque 2³ = 8.](figures/12-halving-chain.svg "Dividir en mitades: tres medidas aíslan uno de ocho bloques")

Tres advertencias que la búsqueda binaria no hace sola:

- **Los lazos rompen la cadena.** En un circuito realimentado (un regulador conmutado con su lazo de control, un amplificador con realimentación, un firmware que apaga la potencia cuando lee algo raro) una avería en cualquier punto deja **todos** los puntos del lazo mal, y la medida en la mitad no discrimina. La solución es abrir el lazo: alimentar el bloque desde fuera, inyectar la señal de control a mano (capítulo 13) o forzar el firmware a un modo de prueba. Los capítulos 18 y 19 de *Señales y control* explican por qué un lazo cerrado esconde a sus bloques.
- **Las ramas no son cadenas.** La alimentación se reparte en árbol: un cortocircuito en una rama tira de todo el raíl. Ahí se mide rama por rama, o se separan (un puente de cero ohmios, un fusible, una pista que se corta), y el capítulo 13 enseña a seguir la corriente hasta el cortocircuito.
- **No todos los puntos cuestan lo mismo.** La mitad exacta puede estar debajo de un chip BGA; un punto un poco descentrado pero con un punto de prueba al aire es mejor. Y no todos los bloques tienen la misma probabilidad de fallar, que es lo siguiente.

## La probabilidad a priori

La búsqueda binaria supone que la avería puede estar en cualquier bloque con la misma probabilidad. No es así. La parte I de este libro lo explicó con números: los electrolíticos se secan (capítulo 3), las soldaduras se agrietan con los ciclos térmicos (capítulo 4), los conectores y los cables se doblan, y el silicio, si no se maltrata, dura décadas. Un reparador con experiencia empieza por el conector y la fuente no por intuición, sino porque su experiencia es una estimación de las **probabilidades a priori**: las de cada causa antes de medir nada.

La regla de Bayes dice cómo cambian esas probabilidades al medir. Si `P(H)` es la probabilidad de la hipótesis H antes de medir y `P(E|H)` la de observar el resultado E si H es la cierta, después de observar E:

```text
P(H|E) = P(E|H) · P(H) / P(E),    con P(E) = suma de P(E|H) · P(H) para todas las hipótesis
```

`P(E|H)` casi nunca es 0 o 1: una soldadura agrietada puede conducir a ratos, un regulador averiado puede dar tensión pero oscilar, y el propio polímetro se equivoca si la punta no hace buen contacto. Bayes lo tiene en cuenta todo. Con el aparato USB de antes y unas probabilidades **inventadas para el ejemplo** (las tuyas saldrán de tu cuaderno, al final del capítulo):

```python
a_priori = {"cable": 0.40, "ptc": 0.10, "regulador": 0.20, "soldadura": 0.15, "micro": 0.15}

def bayes(prior, verosimilitud, resultado):
    """Probabilidades después de la medida y probabilidad de su resultado."""
    sin_normalizar = {}
    for h, p in prior.items():
        p_e = verosimilitud[h] if resultado else 1 - verosimilitud[h]
        sin_normalizar[h] = p * p_e
    total = sum(sin_normalizar.values())
    return {h: v / total for h, v in sin_normalizar.items()}, total

# P(hay 5 V en el conector de la placa | cada causa)
hay_5v = {"cable": 0.05, "ptc": 0.95, "regulador": 0.95, "soldadura": 0.60, "micro": 0.95}
despues, p_si = bayes(a_priori, hay_5v, True)
print(round(p_si, 3))  # => 0.537
print({h: round(p, 3) for h, p in despues.items()})
despues, p_no = bayes(a_priori, hay_5v, False)
print({h: round(p, 3) for h, p in despues.items()})
```

```text
{'cable': 0.037, 'ptc': 0.177, 'regulador': 0.353, 'soldadura': 0.167, 'micro': 0.265}
{'cable': 0.822, 'ptc': 0.011, 'regulador': 0.022, 'soldadura': 0.13, 'micro': 0.016}
```

Si hay 5 V, el cable pasa del 40 al 4 % y el regulador sube al 35 %; si no los hay, el cable sube al 82 % y la soldadura (de la entrada, que también explicaría la falta de tensión) se queda con un 13 %. La soldadura se reparte entre los dos resultados porque su `P(E|H)` es 0,6: es la hipótesis que esta medida discrimina peor.

![Gráfica de barras de las probabilidades de las cinco hipótesis del aparato USB: cable, PTC, regulador, soldadura y microcontrolador. Para cada una, tres barras: a priori (0,40; 0,10; 0,20; 0,15; 0,15), después de medir 5 V en el conector (0,04; 0,18; 0,35; 0,17; 0,27) y después de no encontrarlos (0,82; 0,01; 0,02; 0,13; 0,02). El cable domina si no hay tensión; si la hay, la probabilidad se reparte entre el regulador, el microcontrolador, la soldadura y el PTC.](figures/12-bayes-update.svg "Cómo cambia la probabilidad de cada causa con el resultado de una medida")

### Qué medir primero

Ya sabes cuánto cambia una medida las probabilidades; falta compararlas entre sí. La teoría de la información da una vara de medir: la **entropía** de una distribución, `H = −Σ p·log₂ p`, mide en bits cuánta incertidumbre queda (con cinco causas igual de probables, log₂ 5 = 2,32 bits; con una segura, 0). Una medida vale lo que reduce la entropía **de media**, ponderando cada resultado por su probabilidad. Y como cada medida cuesta un tiempo distinto, lo que interesa es la ganancia por minuto:

```python
import math

def entropia(p):
    return -sum(x * math.log2(x) for x in p.values() if x > 0)

def ganancia(prior, verosimilitud):
    """Bits que la medida quita de media."""
    media = 0.0
    for resultado in (True, False):
        despues, p = bayes(prior, verosimilitud, resultado)
        media += p * entropia(despues)
    return entropia(prior) - media

medidas = {                                  # P(resultado «bien» | causa) y minutos
    "5 V en el conector": (hay_5v, 2),
    "3,3 V tras el regulador": ({"cable": 0.02, "ptc": 0.02, "regulador": 0.05,
                                 "soldadura": 0.40, "micro": 0.95}, 3),
    "probar con otro cable": ({"cable": 0.95, "ptc": 0.02, "regulador": 0.02,
                               "soldadura": 0.05, "micro": 0.02}, 1),
}
print(round(entropia(a_priori), 3))  # => 2.146
for nombre, (v, minutos) in medidas.items():
    g = ganancia(a_priori, v)
    print(f"{nombre}: {g:.3f} bits, {g / minutos:.3f} bits/min")
```

```text
5 V en el conector: 0.607 bits, 0.303 bits/min
3,3 V tras el regulador: 0.448 bits, 0.149 bits/min
probar con otro cable: 0.748 bits, 0.748 bits/min
```

Probar con otro cable gana de calle: es la que más información da, porque el cable es la causa más probable, y además es la más barata. Medir los 3,3 V, que es lo que muchos harían primero porque «es lo técnico», da menos información y cuesta más. Después de cada medida se recalculan las probabilidades y se vuelve a elegir: la mejor segunda medida depende del resultado de la primera.

No hace falta hacer estas cuentas en la mesa. Lo que hay que llevarse es la intuición que las sostiene: **la mejor medida es la que parte la probabilidad (no el número de bloques) en dos mitades parecidas, y cuesta poco**. Dividir en mitades es el caso particular de bloques igual de probables y medidas igual de caras.

## El coste de cada medida

El tiempo no es el único coste. Las medidas de un diagnóstico se pueden ordenar por lo que arriesgan:

1. **Mirar, oler y escuchar**, sin alimentar: la lupa encuentra puentes de estaño, componentes girados o quemados, condensadores abombados, corrosión, conectores mal encajados. Cuesta un minuto y no arriesga nada. Es la medida más infravalorada.
2. **Medir sin alimentar**: resistencia entre raíles, continuidad, prueba de diodo (capítulo 15). Riesgo casi nulo.
3. **Alimentar con límite de corriente** y medir tensiones y consumos (capítulos 13 y 24 de *Diseño de placas*). Riesgo bajo si el límite está bien elegido.
4. **Medidas invasivas con tensión**: inyectar señal, puentear, forzar un pin. El riesgo sube: un cortocircuito con la punta entre dos patillas puede romper lo que estaba sano.
5. **Desoldar** para medir fuera del circuito o para sustituir. Calienta los pads, que se levantan (capítulo 23), y en placas multicapa puede romper una vía. Es la medida más cara y la que más averías nuevas introduce.

Cuando cada medida comprueba directamente una causa (sí o no, sin errores), hay un resultado clásico: el orden que minimiza el coste esperado es el de mayor **probabilidad dividida por coste** primero. La razón se ve intercambiando dos medidas vecinas: hacer antes la A que la B ahorra `p_A·c_B − p_B·c_A`, positivo si `p_A/c_A > p_B/c_B`. Compruébalo contra todas las ordenaciones posibles:

```python
from itertools import permutations

causas = {                                   # probabilidad y minutos para comprobarla
    "cable": (0.40, 1),
    "ptc": (0.10, 4),
    "regulador": (0.20, 6),
    "soldadura": (0.15, 10),
    "micro": (0.15, 25),
}

def coste_esperado(orden):
    coste, p_sin_encontrar = 0.0, 1.0
    for causa in orden:
        p, c = causas[causa]
        coste += p_sin_encontrar * c         # esta medida solo se hace si aún no se ha encontrado
        p_sin_encontrar -= p
    return coste

mejor = min(permutations(causas), key=coste_esperado)
regla = sorted(causas, key=lambda h: causas[h][0] / causas[h][1], reverse=True)
print(list(mejor) == regla)  # => True
print(regla)  # => ['cable', 'regulador', 'ptc', 'soldadura', 'micro']
print(round(coste_esperado(regla), 2), round(coste_esperado(list(causas)[::-1]), 2))  # => 12.95 40.1
```

Comprobar en orden de p/c cuesta 12,95 minutos de media; hacerlo al revés (empezar por el microcontrolador, que es lo más «interesante»), 40,1. El regulador pasa por delante del PTC aunque cueste más, porque es el doble de probable.

## No cambiar piezas a ciegas

«Cambia el condensador, que en estos siempre es el condensador». A veces funciona, y por eso la costumbre sobrevive. Tiene tres problemas:

- **Cada sustitución es una medida carísima.** Desoldar y soldar cuesta tiempo, una pieza y un riesgo para la placa (el escalón 5 de la lista). Con la regla p/c de la sección anterior, una sustitución solo es la siguiente medida razonable si la causa es muy probable y no hay una forma más barata de comprobarla.
- **Introduce averías nuevas.** Un pad levantado, un puente de estaño, una pieza de otro valor o una falsificación (capítulo 24), un chip dañado por ESD al manipularlo. Si después de cambiar la pieza el aparato sigue igual, ya no sabes si la avería es la original o una nueva.
- **No dice por qué falló.** Muchas piezas mueren asesinadas por otra: el MOSFET que se quemó porque el driver lo dejaba a medio encender, el fusible que fundió un cortocircuito más adelante, el regulador que se calentó porque un condensador de la salida estaba en corto. Cambiar la víctima sin encontrar al culpable da una reparación que dura minutos.

Hay que distinguir la sustitución a ciegas de la **sustitución como medida**, que es legítima: cambiar el cable por uno que sabes que funciona, el adaptador por otro, la placa entera por su gemela, o un chip con zócalo por uno probado. Es una medida con un resultado previsto («si es el cable, con el otro funciona») y casi sin riesgo. La diferencia está en el último paso del ciclo: tras la sustitución como medida, sabes qué has aprendido.

!!! nota "Cuando cambiar sí es lo razonable"
    Si una pieza es barata, está en zócalo o es fácil de cambiar, su probabilidad es alta y comprobarla de otra forma es más caro que cambiarla, sustituirla es la medida de menor coste esperado. Un ejemplo: un electrolítico de entrada abombado en una fuente de baja tensión. Pero incluso entonces, antes de cambiarla mide lo que puedas de la vieja (ESR, capacidad, capítulo 13) y apúntalo: confirma la hipótesis y alimenta tus probabilidades para la próxima vez.

## Averías intermitentes

Las averías que vienen y van son las más difíciles, porque el ciclo necesita reproducir el síntoma. Casi siempre tienen una causa física que depende de algo que cambia: la **temperatura** (una soldadura agrietada que se abre al dilatarse, capítulo 4; un oscilador sin margen, que arranca en caliente y no en frío), la **vibración o la flexión** (un cable roto por dentro, un MLCC agrietado, un conector flojo), la **humedad** (fugas en una placa sucia) o la **tensión de alimentación** (un circuito que falla cuando la pila está baja). El método es convertir la intermitencia en un síntoma reproducible **forzando la variable**: calentar con aire caliente a baja temperatura o enfriar con espray (capítulo 13), golpear suavemente con el mango de un destornillador de plástico, flexionar la placa con cuidado, bajar la tensión de la fuente de laboratorio poco a poco.

Cuando se consigue, la búsqueda en mitades vuelve a funcionar, pero sobre la variable: si el fallo aparece al enfriar la placa entera, se enfría solo la mitad izquierda, luego un cuarto, hasta llegar a un componente. Y si no se consigue reproducir, el cuaderno es lo único que tienes: apuntar cuándo falla (la hora, la temperatura de la habitación, qué estaba haciendo el aparato) acaba mostrando la variable.

## El cuaderno de reparación

Todo lo anterior descansa en apuntar. No por orden ni por burocracia: la memoria es mala justo en lo que el diagnóstico necesita, que son los números concretos («¿el raíl daba 4,92 o 4,97?»), lo que ya descartaste y por qué, y el estado de la placa antes de tocarla. Una entrada de cuaderno útil tiene:

- **El aparato y el síntoma literal**, con las condiciones en que se reproduce.
- **Fotos antes de desmontar o desoldar**: la orientación de los conectores, de los diodos y de los chips, y por qué agujero pasaba cada cable.
- **Cada medida con su punto, su instrumento, su valor y lo que esperabas**. El valor esperado es lo que la convierte en un dato.
- **Las hipótesis y su estado**: abiertas, descartadas (con la medida que las descartó) o confirmadas.
- **La reparación, la prueba final y la causa raíz**, si se encontró.

Un fragmento:

```text
2026-11-14  Lámpara USB de escritorio. No enciende. Adaptador 5 V 2 A homologado.
  Síntoma: LED de la base apagado; medidor USB en línea: 0,00 A.
  H: cable/conector · PTC · regulador 3,3 V · soldadura · micro
  1. Otro cable (probado en el móvil): igual, 0,00 A.       esperado si cable: funciona → descarto cable
  2. 5 V en pines VBUS-GND del conector, en placa: 5,02 V. esperado: 5 V salvo conector → conector bien
  3. Tras el PTC: 0,00 V. Resistencia del PTC sin alimentar: abierto (OL).
     → PTC abierto. ¿Por qué? Resistencia 3,3 V-GND sin alimentar: 0,4 Ω (corto detrás).
  4. Fuente 3,3 V con límite 0,5 A en el raíl: punto caliente con alcohol en C12 (MLCC 10 µF). ...
```

Fíjate en el paso 3: el PTC abierto no era la causa, sino la víctima. Sin el cuaderno, la tentación es cambiarlo y dar la reparación por buena.

El cuaderno tiene además un premio a largo plazo: **es tu tabla de probabilidades a priori**. Si apuntas la causa de cada reparación, al cabo de unas decenas sabes con qué frecuencia falla cada cosa en el tipo de aparato que reparas. Con pocos casos, la frecuencia observada engaña (una causa que no has visto nunca no tiene probabilidad cero), y se corrige con el **estimador de Laplace**: sumar uno a cada cuenta antes de dividir.

```python
reparaciones = {"cable/conector": 9, "fuente/regulador": 5, "electrolítico": 4,
                "soldadura": 3, "micro/firmware": 1, "otro": 0}
total, k = sum(reparaciones.values()), len(reparaciones)
laplace = {c: (n + 1) / (total + k) for c, n in reparaciones.items()}
print(total)  # => 22
print(round(laplace["cable/conector"], 3), round(laplace["otro"], 3))  # => 0.357 0.036
print(round(sum(laplace.values()), 6))  # => 1.0
```

Con 22 reparaciones, «otro» no tiene probabilidad cero sino un 3,6 %: la que corresponde a no haberlo visto todavía. Es el mismo problema de estimar con pocos datos del capítulo 2, visto desde el banco de trabajo.

## En la mesa

Necesitas a otra persona y una placa que conozcas bien: la del ATmega328P de *Diseño de placas* o, si no la has fabricado, el ATmega328P en placa de prototipos de *Electrónica digital*, con su LED en PB5 y su conversor USB-serie. También la fuente de laboratorio con límite de corriente y el polímetro.

1. Escribe tú, antes de empezar, la cadena de bloques de la placa (alimentación, reset, reloj, programa, LED, puerto serie) y, para cada bloque, qué medirías para saber si está bien y qué valor esperas. Usa los valores del capítulo 24 de *Diseño de placas*: RESET a 5 V, unos 25 mA típicos con todo funcionando.
2. La otra persona siembra, sin que lo veas, **una** avería reversible de una lista que hayáis pactado: un cable de la protoboard fuera de su sitio, el LED al revés, la resistencia de *pull-up* de RESET quitada, un condensador del cristal quitado, un puente de cable entre dos patillas que no sean de alimentación. Nada que una VCC con masa.
3. Diagnostica con el ciclo: síntoma, hipótesis, medida con su predicción, en el cuaderno. Cuenta las medidas.
4. Repetid con cinco averías y comparad el número de medidas con `⌈log₂ N⌉` para tu cadena.

Lo que debes ver: las averías que se ven con la lupa se encuentran con una medida (la vista); las demás, con dos o tres si mides en la mitad y con más si recorres la cadena desde la alimentación. Y la más difícil será la del condensador del cristal, porque es la única que puede funcionar a ratos.

## Avería

Te llega la placa del ATmega328P de *Diseño de placas* (USB-C, CH340C, cristal de 16 MHz, LED en PB5). Su dueño dice que «está muerta». Mides:

- Con un cable USB-C a USB-C conectado al portátil, el medidor USB en línea marca 0,00 A y 0,00 V. El LED no se enciende y el ordenador no ve el CH340C.
- Con la fuente de laboratorio a 5 V y 100 mA por el conector ISP, la placa consume del orden de 25 mA, el LED parpadea y, si después conectas el USB, el ordenador ve el CH340C.
- Con un cable USB-A a USB-C, también funciona.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La placa funciona en cuanto recibe 5 V, por cualquier camino que no dependa de la negociación USB-C: el ISP o un cable que viene de un conector USB-A. Lo que falla es que el portátil no da tensión por el cable C a C. Las hipótesis que explican **todo** el síntoma son pocas, porque el cable A a C funciona: el cable C a C (que puede ser solo de carga, sin los hilos de CC) o las resistencias de 5,1 kΩ de CC1 y CC2.

Un puerto USB-C de una fuente no pone tensión en VBUS hasta que ve una resistencia *pull-down* de 5,1 kΩ en CC (el capítulo 24 de *Diseño de placas* calculó la tensión en CC: unos 0,4 V con el *pull-up* de 56 kΩ de la fuente). Un cable USB-A a USB-C lleva su propio *pull-up* dentro y un puerto USB-A da tensión siempre, así que con él la placa no necesita sus resistencias de CC. Por eso esa prueba no discriminaba entre las dos causas, pero sí descartaba todo lo demás.

La medida que discrimina: sin alimentar, la resistencia entre CC1 y masa y entre CC2 y masa, en los pads de R1 y R2. Si es 5,1 kΩ en las dos, prueba el cable C a C con otro aparato. Si una da circuito abierto, mira esa resistencia con la lupa: lo más probable es una soldadura sin mojar en un 0603 (capítulo 23 de *Diseño de placas*) o una resistencia que nunca se montó. Basta con que falte la de la cara del conector que queda activa: según la orientación del cable, la placa funciona en una posición del enchufe y no en la otra, un síntoma que conviene preguntar al dueño.
</details>

## Resumen

- Diagnosticar es un ciclo: síntoma reproducido y con números, hipótesis que expliquen **todo** el síntoma, una medida que discrimine entre ellas (con su resultado predicho antes de medir) y una conclusión que se comprueba: el síntoma desaparece y la causa lo explica todo.
- En una cadena de bloques, medir en la mitad aísla la avería en `⌈log₂ N⌉` medidas (3 para 8 bloques, 6 para 64), frente a unas N/2 recorriendo la cadena. Los lazos de realimentación se abren antes de dividir; las ramas se separan.
- Las causas no son igual de probables. La regla de Bayes actualiza las probabilidades con cada resultado, y la mejor medida es la que más incertidumbre quita por minuto: la que parte la **probabilidad** en dos, no los bloques.
- Si cada medida comprueba una causa, el orden de menor coste esperado es el de mayor probabilidad dividida por coste.
- El riesgo de cada medida crece desde mirar hasta desoldar. Cambiar piezas a ciegas es la medida más cara, introduce averías y no encuentra al culpable; la sustitución por algo que se sabe bueno, con un resultado predicho, sí es una medida.
- Las averías intermitentes se reproducen forzando la variable que las causa: temperatura, vibración, tensión.
- El cuaderno guarda los números, lo descartado y el estado de la placa, y con los años se convierte en tu tabla de probabilidades a priori (con el estimador de Laplace para no dar probabilidad cero a lo no visto).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una cadena de señal tiene 12 bloques. ¿Cuántas medidas necesitas en el peor caso dividiendo en mitades? Si dos de los bloques tienen, entre los dos, la mitad de la probabilidad de fallar, ¿dónde harías la primera medida?</summary>

Con bloques igual de probables, `⌈log₂ 12⌉` = 4 medidas, porque 2³ = 8 no basta y 2⁴ = 16 sí:

```python
import math
print(math.ceil(math.log2(12)))  # => 4
```

Si dos bloques concentran la mitad de la probabilidad, la primera medida tiene que dejar esos dos a un lado y los otros diez al otro: así cada resultado tiene probabilidad 1/2 y la medida da un bit entero, el máximo posible para un sí o no. Si esos dos bloques están juntos en la cadena (por ejemplo, los dos primeros, la entrada y la protección), se mide a la salida del segundo. Si están separados, ninguna medida única de la cadena los aísla y conviene elegir la que más se acerque al reparto mitad y mitad. La búsqueda binaria es el caso particular en que los bloques son igual de probables: lo que se divide en mitades es la probabilidad.
</details>

<details class="ej" markdown="1">
<summary>2. Con las probabilidades a priori del ejemplo del aparato USB, mides 5 V en el conector. ¿Cuál es ahora la mejor medida de las tres del capítulo, en bits por minuto?</summary>

Se recalcula con las probabilidades nuevas, las que dejó el resultado «hay 5 V»:

```python
import math

def bayes(prior, v, resultado):
    s = {h: p * (v[h] if resultado else 1 - v[h]) for h, p in prior.items()}
    t = sum(s.values())
    return {h: x / t for h, x in s.items()}, t

def entropia(p):
    return -sum(x * math.log2(x) for x in p.values() if x > 0)

def ganancia(prior, v):
    media = sum(p * entropia(d) for d, p in (bayes(prior, v, r) for r in (True, False)))
    return entropia(prior) - media

a_priori = {"cable": 0.40, "ptc": 0.10, "regulador": 0.20, "soldadura": 0.15, "micro": 0.15}
hay_5v = {"cable": 0.05, "ptc": 0.95, "regulador": 0.95, "soldadura": 0.60, "micro": 0.95}
ahora, _ = bayes(a_priori, hay_5v, True)
v33 = {"cable": 0.02, "ptc": 0.02, "regulador": 0.05, "soldadura": 0.40, "micro": 0.95}
cable = {"cable": 0.95, "ptc": 0.02, "regulador": 0.02, "soldadura": 0.05, "micro": 0.02}
print(round(ganancia(ahora, v33) / 3, 3), round(ganancia(ahora, cable) / 1, 3))  # => 0.185 0.155
```

Ahora gana la medida de los 3,3 V (0,19 bits por minuto frente a 0,16 del cable), aunque cueste el triple. Con 5 V en el conector, el cable ya casi está descartado (un 4 %), así que probar otro enseña poco, por barato que sea; en cambio, los 3,3 V parten casi en dos lo que queda: el microcontrolador (27 %) frente al regulador, el PTC y parte de la soldadura. La lección: la mejor medida no es una lista fija, depende de lo que ya sabes.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero repara un patinete eléctrico de juguete (batería de 2 celdas de litio, motor de continua): «no anda; he cambiado el MOSFET del motor, que estaba en corto, y a los diez segundos se ha vuelto a quemar». ¿Qué le dirías, y qué mediría antes de poner el tercero?</summary>

Que el MOSFET es la víctima, no el culpable: si muere dos veces igual, algo lo mata, y un tercero morirá también. Hay que buscar qué lo sobrecarga, con la placa sin el MOSFET (o con la fuente de laboratorio con límite en lugar de la batería, que nunca se cortocircuita ni se abre, como recuerda el capítulo 18):

- **El driver de puerta**: con el MOSFET quitado, la tensión de la puerta en el pad al mandar avanzar. Si se queda a medio camino (unos pocos voltios en un MOSFET que necesita 10), el transistor trabaja en zona lineal y se calienta (capítulo 8 de *Electrónica de potencia*).
- **El diodo de libre circulación del motor**: abierto o ausente, cada apagado lleva al MOSFET a la avalancha (capítulo 10 de *Electrónica de potencia*). Se prueba con el modo diodo, sin alimentar.
- **El motor**: un bobinado en corto o unas escobillas pegadas piden mucha más corriente; su resistencia en frío y la corriente con la fuente limitada lo dicen (capítulo 19).
- **El firmware**: un PWM al 100 % permanente, o a una frecuencia distinta de la prevista, cambia las pérdidas.

Cada una de esas medidas cuesta menos que un MOSFET quemado, y la del diodo y la de la puerta son baratas y discriminan mucho. Solo cuando la causa esté encontrada y corregida, se pone el tercer MOSFET, y la primera prueba se hace con la fuente con límite de corriente, no con la batería.
</details>
