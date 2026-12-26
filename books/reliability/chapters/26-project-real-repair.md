# Proyecto de mesa final: reparar un aparato real

Este es el último proyecto del libro y el único en el que el circuito no lo diseñas tú: te lo encuentras. Vas a reparar un aparato real de baja tensión, de principio a fin, con el método de la parte III: recibirlo y anotar el síntoma, inspeccionarlo, medir, formular hipótesis y descartarlas, repararlo, probarlo y entregar un **informe de reparación** que otra persona pueda leer y comprobar. La categoría de referencia es una **lámpara LED de escritorio recargable por USB**, con una celda de ion de litio dentro: la tiene medio mundo, falla de cuatro o cinco maneras típicas y junta casi todo lo que ha salido en el libro (el cargador y la protección de la celda, los LED con sus resistencias, un conector que sufre, un interruptor que se ensucia). Si no tienes una a mano, el método vale igual para un juguete de pilas con motor o un concentrador USB, y la última sección dice qué cambia.

Repasa antes el método de diagnóstico (capítulo 12), los instrumentos (capítulo 13), los fallos de baterías y cargadores (capítulo 18), las técnicas de reparación (capítulo 23), la sustitución de componentes (capítulo 24) y, de *Electrónica de potencia*, el modelo de la celda (capítulo 23) y el cargador TP4056 (capítulo 24).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA y sin buscar «cómo arreglar la lámpara X» en internet: el objetivo es que el diagnóstico salga de tus medidas y de tu cuaderno, no de un vídeo. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas, y apunta en el cuaderno que las has abierto.

    **Seguridad.** Solo aparatos de baja tensión: de pilas, de USB o alimentados por un adaptador de red homologado que **no se abre**; si el aparato se enchufa directamente a 230 V, no es para este proyecto (capítulo 25). Con litio: **nunca** abras, perfores, dobles ni cortocircuites una celda; no cargues una celda hinchada, golpeada, con el envoltorio roto o descargada por debajo de su mínimo durante mucho tiempo (capítulo 18): se recicla; **no sueldes nunca directamente sobre una celda**: se usan celdas con lengüetas soldadas por puntos de fábrica, o un portapilas; tapa con cinta aislante los terminales de una celda suelta; trabaja sobre una superficie no inflamable y no dejes una carga sin vigilar. Al soldar: ventilación o extractor para los humos del flux, gafas, alcohol isopropílico lejos del soldador (es inflamable) y manos lavadas si usas estaño con plomo (capítulo 23).

## El aparato de referencia

La lámpara de referencia es una genérica, sin marca, del tipo más sencillo, y todas las medidas esperadas del capítulo se calculan para ella. La tuya será distinta en los detalles (más LED, otro conector, un controlador de corriente en lugar de resistencias, un regulador de brillo con microcontrolador), y parte del proyecto es **dibujar su esquema** a partir de la placa y ajustar los cálculos a lo que encuentres.

- **Entrada**: un conector USB tipo C (o micro-USB en las antiguas) que da 5 V. En un tipo C, dos resistencias de 5,1 kΩ en CC1 y CC2 le dicen al cargador que es un dispositivo y que puede darle 5 V (capítulo 15 de *Diseño de placas*); si faltan, los cargadores de tipo C a tipo C no dan nada.
- **Cargador**: un chip lineal de una celda **del tipo del TP4056** (capítulo 24 de *Potencia*): corriente constante programada con la resistencia de PROG, `I = 1200 · V_PROG / R_PROG`, con `V_PROG` = 1 V en la fase de corriente constante, y tensión final de 4,2 V ± 1,5 %; termina cuando la corriente cae a la décima parte de la programada; dos LED de estado (rojo cargando, verde o azul cargada). En la lámpara de referencia, **R_PROG = 2,4 kΩ: 0,5 A**, lo que da cualquier puerto USB.
- **Protección de la celda**: un chip del tipo del DW01A con dos MOSFET en el negativo (capítulo 23 de *Potencia*): corta la carga a 4,30 V ± 50 mV, la descarga a 2,40 V ± 100 mV y la sobrecorriente cuando la caída en los MOSFET pasa de 150 mV ± 30 mV (unos 3 A con dos MOSFET de 25 mΩ).
- **Celda**: una 18650 de ion de litio sin protección propia (la protección está en la placa), de **2,0 Ah** nominales en la referencia, con lengüetas soldadas.
- **Interruptor** deslizante o de pulsador con enclavamiento, en serie con la salida.
- **LED**: seis LED blancos de 5 mm en paralelo, cada uno con su resistencia de **47 Ω**, conectados directamente a la celda a través del interruptor. Es el circuito más barato: el brillo baja a medida que la celda se descarga, y lo vas a medir.

![Diagrama de bloques de la lámpara de referencia con sus puntos de prueba. De izquierda a derecha: el conector USB tipo C, con las resistencias de 5,1 kΩ en CC1 y CC2 y el punto de prueba TP1 en VBUS; el cargador lineal del tipo del TP4056, con R_PROG de 2,4 kΩ, el punto TP2 en la patilla PROG y dos LED de estado; la celda 18650 de 2,0 Ah con la protección del tipo del DW01A y sus dos MOSFET en el negativo, con TP3 en los bornes de la celda y TP4 en la salida protegida, entre la celda y el interruptor; el interruptor, con TP5 después de él; y seis ramas en paralelo hasta masa, cada una con una resistencia de 47 Ω y un LED blanco, con TP6 en los dos extremos de cada resistencia (marcado en la primera rama) para medir la corriente de cada rama.](figures/26-lamp-blocks.svg "La lámpara de referencia: cargador, protección, celda, interruptor y seis ramas de LED, con sus puntos de prueba")

Los puntos de prueba (TP, *test point*) de la figura no existen en la placa: son los sitios donde vas a poner las puntas, y les doy nombre para que el informe sea legible. En tu lámpara, márcalos en una foto de la placa.

## Lo que necesitas

**El aparato**: una lámpara LED recargable por USB que falle (tuya, de un familiar, de un punto limpio con permiso) y, si puedes, otra igual que funcione, para comparar. Si la que tienes funciona, la avería se puede sembrar sin peligro: un conector con una soldadura agrietada a propósito (desoldar un pad de VBUS) o una resistencia de LED levantada; nunca se «siembra» nada en la celda.

**Instrumentos**:

- Multímetro con escala de 200 mV o mejor, de continuidad y de resistencia.
- Medidor USB en línea (de los que muestran tensión, corriente y miliamperios-hora acumulados): es el instrumento estrella del proyecto, porque mide la corriente de carga y la carga acumulada sin abrir nada.
- Fuente de laboratorio con límite de corriente (capítulo 13), para alimentar la placa sin la celda.
- Termómetro de contacto o cámara térmica (opcional).
- Cronómetro, y una hoja de cálculo o el propio Python para la prueba de autonomía.

**Herramientas**: destornilladores de precisión y púas de plástico para abrir sin romper los clips, soldador con punta fina y punta de pala, malla desoldadora, flux, alcohol isopropílico y un cepillo, lupa o microscopio, pinzas, cinta aislante y cinta de poliimida, termorretráctil.

**Repuestos posibles** (los que pida el diagnóstico, no antes): una celda 18650 del mismo tamaño, **con lengüetas soldadas de fábrica**, de una fuente fiable (capítulo 24); un conector USB del mismo encapsulado; un interruptor equivalente; un LED blanco y resistencias de 47 Ω.

**El cuaderno** del capítulo 12, y la plantilla de informe de la etapa 7, impresa o en un fichero.

## Las medidas esperadas

Todos los valores de esta tabla salen de los cálculos del bloque que la sigue, con el modelo de la celda del capítulo 23 de *Potencia* (la tabla de tensión en vacío frente al estado de carga que usa el capítulo 18) y un modelo lineal del LED blanco; **están calculados, no medidos**. El modelo del LED es una hipótesis que encaja con la hoja de un LED blanco de 5 mm típico (la VLHW5100 de Vishay: entre 2,8 y 3,6 V a 20 mA según el grupo de tensión, 30 mA como máximo en continua): una recta `V_F = 2,75 V + 15 Ω · I`, que da 3,05 V a 20 mA. Tus LED serán de otro grupo, y la primera medida del proyecto te dirá cuánto se apartan.

| Medida (punto) | Esperado | Margen razonable | De dónde sale |
|---|---|---|---|
| VBUS con el cargador conectado (TP1) | 5,0 V | 4,75 a 5,25 V | especificación de USB |
| PROG en la fase de corriente constante (TP2) | 1,0 V → 0,50 A | 0,475 a 0,525 A | `1200 · V_PROG / R_PROG`; ±5 % del chip |
| Corriente de entrada al cargar (medidor USB) | 0,50 A | igual que la anterior | el cargador lineal toma de la entrada lo que da a la celda |
| Tensión final de carga (TP3) | 4,20 V | 4,137 a 4,263 V | ±1,5 % del chip |
| Fin de carga: PROG (TP2) | 0,10 V → 50 mA | — | la décima parte de la programada |
| Corriente por rama, celda llena (TP6: caída en 47 Ω) | 23,4 mA (1,10 V) | ±20 % por el grupo del LED | modelo del LED |
| Corriente total, celda llena | 140 mA | ±20 % | seis ramas |
| Corriente por rama, celda a 3,7 V | 15,3 mA (0,72 V) | ±25 % | modelo del LED |
| Caída en el interruptor encendido (TP4–TP5) | < 10 mV | — | un contacto sano tiene decenas de miliohmios |
| Caída de la celda al encender (TP3, sin carga → con carga) | unos 7 mV | 5 a 15 mV | `R0` = 50 mΩ de una celda nueva (hipótesis) |
| Autonomía hasta la mitad del brillo inicial, celda nueva | unas 17,8 h | — | simulación de la descarga |
| Tiempo de carga desde ese punto, celda nueva | unas 3,5 h más el final a tensión constante | — | `capacidad · (1 − 0,12) / 0,5 A` |
| Umbrales de la protección (TP3 frente a TP4) | 4,30 V / 2,40 V | ±50 mV / ±100 mV | hoja del DW01A |

```python
SOC = [0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1]
OCV = [2.50, 3.30, 3.45, 3.55, 3.62, 3.68, 3.74, 3.82, 3.90, 3.98, 4.07, 4.12, 4.20]


def ocv(soc):
    """Tensión en vacío de la celda de ion de litio, interpolada (capítulo 23 de Potencia)."""
    soc = min(max(soc, 0.0), 1.0)
    for k in range(1, len(SOC)):
        if soc <= SOC[k]:
            f = (soc - SOC[k - 1]) / (SOC[k] - SOC[k - 1])
            return OCV[k - 1] + f * (OCV[k] - OCV[k - 1])
    return OCV[-1]


V0, RD = 2.75, 15.0          # modelo lineal del LED blanco: V_F = V0 + RD · I
R_LED, RAMAS = 47.0, 6


def i_rama(v):
    """Corriente de una rama (LED más 47 Ω) con la tensión v en sus extremos."""
    return max(v - V0, 0.0) / (R_LED + RD)


for v in (4.2, 3.7, 3.3, 3.0):
    i = i_rama(v)
    print(f"{v} V: {i * 1000:.1f} mA por rama, {i * R_LED:.2f} V en la resistencia, "
          f"{RAMAS * i * 1000:.0f} mA en total")

print(round(1200 * 1.0 / 2400, 3), round(1200 * 0.1 / 2400, 3))  # => 0.5 0.05
print(round(4.2 * 0.985, 3), round(4.2 * 1.015, 3))  # => 4.137 4.263
```

```text
4.2 V: 23.4 mA por rama, 1.10 V en la resistencia, 140 mA en total
3.7 V: 15.3 mA por rama, 0.72 V en la resistencia, 92 mA en total
3.3 V: 8.9 mA por rama, 0.42 V en la resistencia, 53 mA en total
3.0 V: 4.0 mA por rama, 0.19 V en la resistencia, 24 mA en total
```

La primera tabla ya enseña algo: con la celda llena, cada LED lleva 23,4 mA, por debajo de los 30 mA de la hoja; a 3,7 V (media carga), 15,3 mA; a 3,3 V, casi un tercio de lo inicial. La lámpara no se apaga de golpe: **se va apagando**, y el usuario dirá «dura poco» cuando lo que nota es que a las pocas horas da la mitad de luz. Por eso la autonomía se define aquí hasta que la corriente cae a la mitad de la inicial, no hasta que la protección corta.

Para la autonomía, la descarga paso a paso: en cada instante, la tensión de la celda es la de vacío menos la caída en su resistencia `R0`, y la corriente es la de las seis ramas a esa tensión. Las dos ecuaciones juntas se despejan sin iterar, porque el modelo del LED es lineal: con `g = RAMAS / (R_LED + RD)`, `v = (ocv + R0 · g · V0) / (1 + R0 · g)`.

```python
def descarga(capacidad_ah, r0, dt=10.0):
    """Simula la lámpara encendida hasta que la corriente cae a la mitad de la inicial."""
    g = RAMAS / (R_LED + RD)
    soc, t, puntos = 1.0, 0.0, []
    while True:
        v = (ocv(soc) + r0 * g * V0) / (1 + r0 * g)
        i = g * max(v - V0, 0.0)
        puntos.append((t, v, i))
        if i < puntos[0][2] / 2:
            return puntos, soc
        soc -= i * dt / 3600 / capacidad_ah
        t += dt


nueva, soc_final = descarga(2.0, 0.05)
print(round(nueva[0][2] * 1000, 1), round(nueva[-1][0] / 3600, 1), round(soc_final, 2))  # => 139.6 17.8 0.12
print(round((ocv(1.0) - nueva[0][1]) * 1000, 1))  # => 7.0
```

Con la celda nueva de 2,0 Ah y 50 mΩ, la lámpara empieza tomando 139,6 mA, tarda 17,8 h en bajar a la mitad de esa corriente y entonces a la celda le queda un 12 % de carga. Al encenderla, la tensión de la celda baja 7,0 mV (los 140 mA por los 50 mΩ): una caída mayor dice que la resistencia de la celda ha crecido. Recargar ese 88 % a 0,5 A lleva `2,0 · 0,88 / 0,5 = 3,5 h` de corriente constante, más el final a tensión constante.

![Gráfica de la descarga simulada de la lámpara de referencia durante 20 horas, con dos curvas de corriente total: la de una celda nueva de 2,0 Ah y 50 mΩ, que empieza en 140 mA, baja poco a poco (unos 110 mA a las 5 h, unos 76 mA a las 16 h) y cruza los 70 mA, la mitad de la inicial, a las 17,8 h; y la de una celda degradada de 0,45 Ah y 350 mΩ, que empieza en 136 mA, cruza la mitad a las 4,1 h y baja de 10 mA hacia las 5,2 h, cuando la celda se acerca a su mínimo. Una línea horizontal discontinua marca la mitad de la corriente inicial, 70 mA.](figures/26-lamp-discharge.svg "La descarga simulada: la celda degradada da casi la misma luz al principio, pero la mitad de la luz llega cuatro veces antes")

## Etapa 1: recepción y síntoma

Antes de tocar un destornillador, abre una entrada en el cuaderno y una copia de la plantilla de informe (etapa 7), y rellena la recepción:

1. **Identificación**: qué es, modelo y número de serie o lote si los tiene, el marcado (CE, contenedor tachado, fabricante y dirección: capítulo 25), estado exterior con fotos de las seis caras.
2. **El síntoma en palabras del usuario**, literal: «no carga», «dura nada», «parpadea si la muevo», «se apagó y ya no enciende». Y las preguntas que convierten una queja en un síntoma (capítulo 12): ¿desde cuándo?, ¿fue de golpe o poco a poco?, ¿se cayó, se mojó, se quedó en el coche al sol?, ¿con qué cargador y qué cable se carga?, ¿cuánto duraba de nueva?, ¿la ha abierto alguien?
3. **Reproducir el síntoma** en tu mesa, con el medidor USB en línea entre un cargador conocido y la lámpara, y un cable que sepas que funciona. Apunta lo que ves: LED de carga, corriente en el medidor, si enciende, cuánta luz da.

Lo que **no** se hace en esta etapa: cargar una lámpara que llega hinchada (la carcasa deformada, una tapa que no cierra), que huele a dulzón o a quemado, o que se calienta sola en reposo. Eso es una celda para reciclar, y el diagnóstico empieza por sacarla con cuidado, no por enchufarla.

<details class="ej" markdown="1">
<summary>Pista: qué dice el medidor USB antes de abrir nada</summary>

El medidor USB en línea separa media docena de hipótesis sin abrir el aparato. Con un cargador y un cable buenos:

- **0,00 A y el LED de carga apagado**: no entra corriente. El fallo está entre la clavija y el cargador: conector, soldaduras del conector, las resistencias de CC (si es tipo C: prueba con un cargador de tipo A a tipo C, que no las necesita) o el propio chip.
- **Unos 0,5 A y el LED rojo encendido**: el cargador carga en corriente constante. Si la queja es «no carga», el problema está en otro sitio (¿la celda no guarda?).
- **Una corriente pequeña, de decenas de miliamperios, durante mucho rato**: precarga de una celda muy descargada (el cargador carga con corriente reducida por debajo de 2,9 V) o el final de la carga. Ojo: aquí se para y se mide la celda (etapa 3) antes de seguir cargando.
- **0,5 A que bajan enseguida y LED verde a los pocos minutos**: la celda «se llena» demasiado pronto: capacidad perdida o resistencia interna alta (capítulo 18).
- **Corriente que salta al mover el cable**: conector o soldadura agrietada.

El miliamperio-hora acumulado del medidor, al final de una carga completa desde que la lámpara se apaga, es una estimación de la capacidad útil de la celda: el cargador lineal toma de la entrada la misma corriente que da a la celda, más un poco para él.
</details>

## Etapa 2: inspección

Abre la lámpara: tornillos (a veces bajo las almohadillas de goma o una pegatina) y clips, con púas de plástico, nunca con un destornillador que haga palanca contra la celda. Con la carcasa abierta, **lo primero es la celda**: mírala sin moverla. Si está hinchada, abollada, con el envoltorio roto o con manchas de electrolito, para aquí: tapa sus terminales con cinta, sácala sin doblar las lengüetas contra el metal y apártala para reciclar (capítulo 18).

Si la celda está bien, desconecta la batería de la placa antes de seguir, si se puede sin soldar (un conector JST); si va soldada, trabaja con mucho cuidado de no cortocircuitar sus pistas con las puntas, y aísla con cinta de poliimida la lengüeta positiva mientras inspeccionas.

Luego, la inspección visual con lupa, en este orden (los sitios donde fallan estas lámparas, de más a menos probable, según los capítulos 12 y 17):

1. **Las soldaduras del conector USB**: las patillas de VBUS y GND y las orejetas de anclaje mecánico. Una soldadura agrietada en anillo alrededor de la patilla, o un conector que se mueve al empujarlo, es el fallo número uno de los aparatos que se enchufan cada día.
2. **Las lengüetas de la celda** y sus soldaduras a la placa, y los cables si los hay (un cable pellizcado por la carcasa).
3. **El interruptor**: suciedad, óxido, una patilla rota.
4. **Los LED y sus resistencias**: un LED con la cápsula oscurecida, una resistencia agrietada o levantada.
5. **Restos de humedad o corrosión** (cristales verdes o blancos) y de flux (capítulo 23).
6. **El chip cargador**: marcas de calor en la placa a su alrededor.

Fotografía la placa por las dos caras, con buena luz, antes de desoldar nada, y marca en la foto los puntos de prueba de la figura del aparato de referencia. Si la placa de tu lámpara es distinta, **dibuja su esquema** a partir de las pistas: es la mejor inversión de tiempo de todo el proyecto, porque sin él las medidas no tienen un valor esperado.

<details class="ej" markdown="1">
<summary>Pista: cómo reconocer el chip cargador y la protección sin hoja de datos</summary>

Los cargadores lineales de una celda suelen venir en un SOP-8 o un SOT-23-5. La resistencia de PROG está junto al chip, con uno de sus extremos a masa; su valor (código impreso o medido sin alimentación) te da la corriente de carga con la fórmula de su familia. La entrada (VCC) va a VBUS a través de una pista corta, con un condensador cerca; la salida (BAT) va a la lengüeta positiva de la celda. Si encuentras el marcado del chip, busca su hoja en la web del fabricante (capítulo 2 de *Diseño de placas*), no en un agregador.

La protección es un SOT-23-6 pequeño junto a un SOT-23-6 o un TSSOP-8 un poco mayor (los dos MOSFET), cerca de la lengüeta **negativa**: la protección corta el negativo, así que la masa de la placa (TP4 en negativo) **no** es el negativo de la celda. Medir la celda con la punta negra en la masa de la placa en lugar de en la lengüeta negativa da una lectura que incluye los MOSFET, y si la protección ha cortado, da cero. Por eso TP3 está en los bornes de la celda y TP4 en la salida protegida.
</details>

## Etapa 3: medidas

Mide en orden, de lo que no necesita alimentación a lo que sí, y apunta cada valor con su punto, su instrumento y lo que esperabas (la tabla de las medidas esperadas):

1. **Sin alimentación y con la celda desconectada** (o con la placa alimentada desde la fuente, ver 4): continuidad desde la patilla VBUS del conector hasta la patilla VCC del cargador, y desde GND hasta la masa; resistencia de cada rama de LED (resistencia de 47 Ω más LED en directo, que el multímetro en continuidad o en diodo puede iluminar débilmente); resistencia del interruptor cerrado (menos de 0,1 Ω, quitando la de las puntas).
2. **La celda en sus bornes (TP3)**, en reposo. Por encima de 3,0 V, normal; entre 2,5 y 3,0 V, muy descargada pero recuperable con la precarga del cargador; por debajo de su mínimo (2,50 V para una celda como la NCR18650B, capítulo 18), y más si lleva así mucho tiempo, no se carga: se recicla.
3. **La carga** con el medidor USB: VBUS en el conector (TP1), PROG (TP2, de donde sale la corriente: `I = 1200 · V_PROG / R_PROG`), tensión de la celda cada diez minutos y la tensión final cuando el LED cambie de color. Si algo se calienta más que el chip cargador (que sí se calienta, unos cuantos grados: disipa la diferencia entre 5 V y la celda por la corriente), desconecta.
4. **Si necesitas la placa encendida sin la celda** (para buscar un cortocircuito, para medir el interruptor y los LED con una tensión conocida), conecta la fuente de laboratorio a las pistas de la celda (B+ y B−), **a 3,7 V con un límite de 300 mA** y con la celda desconectada. Nunca la conectes con la celda puesta, y nunca por encima de 4,2 V.
5. **Encendida**: la tensión de la celda antes y después de encender (TP3: la caída es `I · R0`), la caída en el interruptor (TP4–TP5), y la tensión en cada resistencia de 47 Ω (TP6): dividida entre 47, la corriente de esa rama. Seis lecturas parecidas dicen que las ramas están sanas; una muy distinta, que esa rama tiene un problema.
6. **La prueba de autonomía**, si el síntoma es «dura poco»: carga completa, enciende, y cada media hora, la tensión de la celda y la de una resistencia de LED, hasta que la corriente baje a la mitad. Es larga, pero es la única que mide de verdad lo que el usuario se queja que falta.

<details class="ej" markdown="1">
<summary>Pista: el cálculo de lo que cuesta un interruptor sucio</summary>

El interruptor está en serie con las seis ramas. Si su contacto, sucio u oxidado, tiene una resistencia `Rs`, toda la corriente pasa por él, y la tensión que llega a los LED baja `I · Rs`. Con el modelo del LED, la corriente total se despeja igual que en la descarga:

```python
def i_total(v_celda, r_serie):
    g = RAMAS / (R_LED + RD)
    return g * (v_celda - V0) / (1 + g * r_serie)


for rs in (0.05, 0.5, 1.5, 5.0):
    print(f"{rs} Ω: {i_total(4.2, rs) * 1000:.1f} mA, caída de {i_total(4.2, rs) * rs * 1000:.0f} mV")
```

```text
0.05 Ω: 139.6 mA, caída de 7 mV
0.5 Ω: 133.8 mA, caída de 67 mV
1.5 Ω: 122.5 mA, caída de 184 mV
5.0 Ω: 94.6 mA, caída de 473 mV
```

Un contacto de 1,5 Ω quita un 12 % de la luz con la celda llena, y más con la celda a media carga, porque entonces la diferencia `v − V0` es menor. La caída en el interruptor, que en un contacto sano no llega a 10 mV, la delata. Y si la lámpara parpadea al tocar el interruptor, la resistencia del contacto cambia con la presión: es intermitente, y la medida hay que hacerla moviéndolo (capítulo 12).
</details>

## Etapa 4: hipótesis y diagnóstico

Con el síntoma y las medidas, escribe en el cuaderno la lista de hipótesis y su estado, como en el capítulo 12: abiertas, descartadas (con la medida que las descartó) o confirmadas. La lista típica de esta categoría, de más a menos frecuente según los capítulos 12, 17 y 18:

| Hipótesis | Medida que la confirma | Medida que la descarta |
|---|---|---|
| Soldadura agrietada o conector roto | VBUS en el conector (TP1) bien, pero 0 V o intermitente en VCC del chip | continuidad conector–VCC con menos de 1 Ω al mover el conector |
| Celda degradada (capacidad o resistencia) | carga en menos de una hora; caída al encender mucho mayor de 7 mV; autonomía corta | capacidad medida (mAh de carga) cercana a la nominal |
| Celda en sobredescarga, protección cortada | 0 V en la salida protegida (TP4), celda en TP3 por debajo de 2,4 V | celda por encima de 3 V |
| Interruptor sucio | más de 10 mV de caída entre TP4 y TP5 con la lámpara encendida | caída de pocos milivoltios moviéndolo |
| Rama de LED abierta | 0 V en una resistencia de 47 Ω y las otras cinco normales | seis caídas parecidas |
| Cargador averiado | VCC bien, celda sana, PROG a 0 V o tensión final fuera de 4,14–4,26 V | PROG a 1 V y tensión final en margen |

Ordena las medidas por la relación entre lo que separan y lo que cuestan (capítulo 12): el medidor USB y la tensión de la celda primero (no hay que desoldar nada); la prueba de autonomía, que dura horas, la última, cuando las demás ya han estrechado la lista.

![Diagrama de flujo vertical del método de reparación del proyecto, en siete pasos. 1, recepción: identificación, síntoma literal, preguntas, reproducirlo con el medidor USB. 2, inspección: la celda primero (hinchada o dañada, se recicla), luego conector, lengüetas, interruptor, LED, corrosión y fotos. 3, medidas: de lo que no necesita alimentación a lo que sí, cada una con su valor esperado. 4, hipótesis: lista con su estado, la medida que la confirma y la que la descarta. 5, reparación: la causa, no el síntoma; sustitución con criterio. 6, prueba: carga completa, autonomía, temperatura y la prueba del síntoma original. 7, informe. Dos flechas de vuelta a la izquierda: de hipótesis a medidas, rotulada «hace falta otra medida», y de prueba a hipótesis, rotulada «el síntoma sigue».](figures/26-repair-method.svg "El método del proyecto: siete pasos y dos vueltas atrás")

<details class="ej" markdown="1">
<summary>Pista: una celda que se carga muy deprisa</summary>

Una celda de 2,0 Ah que se carga desde «apagada» en 50 minutos a 0,5 A ha guardado, como mucho, `0,5 A · 50/60 h ≈ 0,42 Ah`. O la celda ha perdido capacidad, o el cargador termina antes de tiempo (capítulo 18). Las dos se separan con dos medidas: la tensión final de la celda al terminar (si es de 4,2 V dentro del margen, el cargador hace lo que debe) y la tensión de PROG justo antes de terminar (0,1 V con 2,4 kΩ: el umbral de la décima parte). Si el cargador termina con 4,2 V y 0,1 V en PROG, la celda está llena: es pequeña, no está a medio cargar.

La resistencia interna alta también acorta la fase de corriente constante, porque la tensión en bornes llega antes a 4,2 V (es la de vacío más `I · R`) y el resto de la carga se hace, más despacio, a tensión constante. Por eso la cuenta de los miliamperios-hora es más fiable que el tiempo: mide lo que entró, no cómo.
</details>

## Etapa 5: reparación

Repara la causa, no el síntoma (capítulo 12), y con las técnicas del capítulo 23:

- **Conector**: limpieza del flux viejo, flux nuevo y repaso de las soldaduras, incluidas las orejetas mecánicas, que son las que aguantan el esfuerzo del cable. Si el conector está roto o tiene pads levantados, se sustituye por uno del mismo encapsulado, con aire caliente y precalentamiento, y los pads levantados se rehacen con hilo (capítulo 23). Comprueba después las resistencias de CC si es tipo C.
- **Interruptor**: limpiador de contactos si es accesible, o sustitución por uno equivalente (mismo paso de patillas, misma corriente o más).
- **Rama de LED**: el LED o la resistencia que esté abierto, por uno equivalente; un LED blanco de otro grupo de tensión dará algo más o menos de luz que sus vecinos (capítulo 24).
- **Celda**: se sustituye, no se repara. La nueva, del mismo tamaño y química (ion de litio, 3,6–3,7 V nominales, carga a 4,2 V), con lengüetas soldadas por puntos de fábrica, de una fuente fiable: una 18650 que anuncia una capacidad muy por encima de las mejores del mercado (la NCR18650B de referencia de *Potencia* tiene 3,35 Ah) es falsa (capítulo 24). Si tu placa ya tiene protección, la celda puede ser sin protección (es más corta y cabe donde cabía la vieja); una celda con protección propia es unos milímetros más larga. Antes de soldarla, mide su tensión (debe venir a media carga, en torno a 3,6–3,7 V). Suelda las lengüetas a la placa **lejos de la celda**, rápido, con punta de pala y flux, y aísla las lengüetas con cinta de poliimida o termorretráctil para que no toquen nada al cerrar. La vieja: terminales tapados con cinta y al punto de recogida.

Antes de cerrar, una inspección de lo que has tocado: sin puentes de estaño, sin restos de flux (alcohol y cepillo), sin cables pellizcados en el recorrido de la carcasa.

<details class="ej" markdown="1">
<summary>Pista: por qué no se suelda directamente sobre una celda</summary>

Para soldar estaño sobre el fondo de acero niquelado de una celda hace falta calentar mucho, y durante segundos: la superficie es grande y el acero conduce el calor hacia la celda, que es una masa térmica enorme. El calor llega al separador y al electrolito de dentro, que no lo toleran, y puede dañar la junta del terminal positivo, donde está el dispositivo de seguridad de la celda. Las lengüetas de níquel se sueldan por puntos (resistencia, un pulso de milisegundos) justamente para no calentar la celda. Al soldar la lengüeta a la placa, el calor fluye por la lengüeta hacia la celda; por eso se suelda en el extremo lejano, deprisa y con una punta con masa térmica suficiente para no tener que insistir (capítulo 23).
</details>

## Etapa 6: prueba

La reparación no está terminada hasta que la prueba lo diga, y la prueba tiene que **reproducir el síntoma original** además de comprobar lo que has tocado:

1. **Carga completa** desde la celda descargada, con el medidor USB: corriente de carga en margen (0,475 a 0,525 A), tensión final entre 4,137 y 4,263 V, fin de carga con PROG en 0,1 V, nada que se caliente más que el chip cargador. Los miliamperios-hora acumulados, apuntados.
2. **Corrientes de las ramas** con la celda llena: seis caídas parecidas en las resistencias de 47 Ω, en torno a 1,10 V (±20 %).
3. **Caída de la celda al encender** y caída en el interruptor, como en la etapa 3.
4. **Prueba del síntoma**: si era «no carga», diez conexiones y desconexiones moviendo el cable en todas las direcciones con el medidor mirando; si era «dura poco», la prueba de autonomía, al menos hasta la mitad de la corriente; si era un parpadeo, el aparato encendido una hora moviéndolo de vez en cuando.
5. **Una carga más, al día siguiente**: una celda nueva o una soldadura nueva que fallen suelen hacerlo pronto (capítulo 2).

## Etapa 7: el informe de reparación

El informe es lo que queda: para el dueño del aparato, para quien lo vuelva a abrir dentro de dos años (puedes ser tú) y para tu tabla de probabilidades del capítulo 12. Tiene que poder leerlo alguien que no estaba y llegar a la misma conclusión con los mismos números. La plantilla:

```text
INFORME DE REPARACIÓN                                         N.º: ____   Fecha: __________

1. APARATO
   Tipo / modelo / n.º de serie o lote: _______________________________________________
   Marcado: CE [ ]  contenedor tachado [ ]  fabricante y dirección: __________________
   Estado a la recepción (fotos n.º ___): _____________________________________________
   Accesorios recibidos (cable, cargador): ____________________________________________

2. SÍNTOMA
   Según el usuario (literal): ________________________________________________________
   Historia: desde cuándo / de golpe o poco a poco / golpes, agua, calor: _____________
   Reproducido en la mesa: sí [ ] no [ ]   Cómo: __________________________________
   Condiciones (cargador, cable, temperatura): ________________________________________

3. INSPECCIÓN
   Celda: tipo ______  estado (hinchada, golpeada, envoltorio): ______  tensión: ____ V
   Hallazgos visuales (conector, soldaduras, interruptor, LED, corrosión): ____________
   Esquema dibujado: sí [ ] no [ ]   Fotos de la placa n.º ___

4. MEDIDAS
   N.º | Punto | Instrumento | Condición | Esperado | Medido | Conclusión
   ----+-------+-------------+-----------+----------+--------+---------------------------
   1   |       |             |           |          |        |
   2   |       |             |           |          |        |

5. HIPÓTESIS
   Hipótesis | Estado (abierta / descartada / confirmada) | Medida que decide
   ----------+--------------------------------------------+-----------------------------

6. DIAGNÓSTICO
   Causa de la avería: ________________________________________________________________
   Causa raíz, si se conoce (por qué falló): __________________________________________

7. REPARACIÓN
   Qué se hizo: _______________________________________________________________________
   Piezas: referencia, fabricante, procedencia, lote: _________________________________
   Piezas retiradas y su destino (celda → punto de recogida): _________________________

8. PRUEBA FINAL
   Prueba | Criterio | Resultado
   -------+----------+---------------------------------------------------------------
   Carga completa (corriente, tensión final, mAh)   |  |
   Corrientes de las ramas                          |  |
   Prueba del síntoma original                      |  |
   Temperatura                                      |  |

9. OBSERVACIONES Y RECOMENDACIONES AL USUARIO
   ____________________________________________________________________________________

Reparado por: __________________   Tiempo empleado: _______   Pistas consultadas: _____
```

Tres reglas para rellenarlo:

- **Cada medida con su valor esperado** y de dónde sale: «1,10 V (23,4 mA, modelo del LED)», no solo «bien». Una medida sin valor esperado no es un dato.
- **Las hipótesis descartadas también** cuentan, con la medida que las descartó: son lo que demuestra que el diagnóstico no fue una corazonada.
- **La causa raíz**, si se conoce, separada de la causa: «celda degradada» es la causa; «guardada meses a plena carga junto a un radiador», si el usuario lo cuenta, es la causa raíz, y la recomendación al usuario sale de ella.

## Avería

Esta avería es el caso de referencia del proyecto: si tu lámpara no falla, hazla en papel con estos datos; si falla de otra manera, úsala de ejemplo de cómo se razona. Una lámpara como la de referencia llega con la queja «antes duraba toda la tarde y ahora se apaga enseguida; y además carga muy rápido». No tiene golpes, no está hinchada y la celda no huele a nada. Tus medidas:

- Medidor USB, carga desde la lámpara «apagada» (luz muy débil): 0,50 A durante unos 40 minutos, luego bajando hasta que el LED pasa a verde a los 56 minutos; **400 mAh** acumulados en total.
- Celda (TP3) al terminar la carga: 4,19 V. PROG justo antes del cambio de LED: 0,10 V.
- VBUS (TP1): 5,04 V. Continuidad conector–VCC: 0,2 Ω moviendo el conector.
- Celda (TP3) en reposo, llena: 4,15 V; con la lámpara encendida: 4,10 V a los pocos segundos.
- Caída en el interruptor (TP4–TP5), encendida: 4 mV.
- Caídas en las seis resistencias de 47 Ω: entre 1,02 y 1,09 V.
- Prueba de autonomía: la caída en una resistencia de 47 Ω pasa de 1,06 V a la mitad, 0,53 V, a las 4 h 5 min.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Recorre las hipótesis de la etapa 4 con las medidas:

- **Conector y soldaduras**: VBUS 5,04 V en margen, continuidad de 0,2 Ω moviéndolo, y la carga arranca a 0,50 A. **Descartado.**
- **Cargador**: corriente de 0,50 A (PROG a 1 V), fin de carga con 0,10 V en PROG y tensión final de 4,19 V, dentro de 4,137–4,263 V. Hace lo que debe. **Descartado.**
- **Interruptor**: 4 mV de caída con unos 135 mA, unos 30 mΩ. **Descartado.**
- **Ramas de LED**: seis caídas entre 1,02 y 1,09 V, todas parecidas y cerca de los 1,10 V esperados. **Descartado.**
- **Celda degradada**: los 400 mAh que entraron desde «luz muy débil» (donde, según la simulación, a la celda le queda en torno al 12 %) hasta llena dan una capacidad útil de unos `0,40 / 0,88 ≈ 0,45 Ah`, y la de referencia tiene 2,0 Ah: le queda menos de una cuarta parte. Y la caída al encender, de 4,15 a 4,10 V, son unos 50 mV con unos 136 mA: del orden de 0,35 Ω, siete veces los 50 mΩ de una celda nueva (la lectura a los pocos segundos incluye algo de polarización, así que la resistencia óhmica es algo menor). **Confirmado.**

La simulación lo cierra. Con una celda de 0,45 Ah y 350 mΩ en el mismo modelo:

```python
degradada, soc_d = descarga(0.45, 0.35)
print(round(degradada[0][2] * 1000, 1), round(degradada[-1][0] / 3600, 1))  # => 135.7 4.1
print(round(ocv(1.0) - degradada[0][1], 3))  # => 0.048
print(round(0.45 * (1 - soc_d) / 0.5 * 60))  # => 47
```

El modelo da 135,7 mA al encender (frente a 139,6 mA de la nueva: al principio, la diferencia de luz casi no se ve), una caída de 48 mV y 4,1 h hasta la mitad de la corriente: lo medido. Y recargar lo gastado, unos 0,40 Ah, llevaría 47 minutos si todo fuera a 0,5 A; en realidad, la parte final va a tensión constante, con la corriente bajando, y la carga termina a los 56 minutos observados. Fíjate en que la luz inicial es casi la misma: por eso el usuario no nota nada al encenderla y sí nota que «se apaga enseguida».

La reparación: sustituir la celda por una de 2,0 Ah o más, del mismo tamaño, con lengüetas, de una fuente fiable, y llevar la vieja al punto de recogida con los terminales tapados. La prueba final: una carga completa (unos 2 Ah en el medidor USB, si la nueva es de 2 Ah y venía a media carga, algo menos), la caída al encender de unos 7 mV, y la prueba de autonomía hasta la mitad de la corriente (unas 17,8 h con la celda de referencia; menos o más según su capacidad real).

La causa raíz, si el usuario la sabe: una celda pierde capacidad con los ciclos y con el tiempo, más deprisa si se guarda llena y caliente (capítulo 18). La recomendación: no dejarla cargando siempre enchufada al sol de la ventana; si va a pasar meses sin usarse, guardarla a media carga.
</details>

## Para ir más allá

- **Un controlador de corriente constante**: sustituye las seis resistencias por un regulador de corriente para LED (o un transistor con una referencia de tensión: capítulos 4 y 5 de *Analógica*) y calcula la autonomía con el mismo modelo: la luz es constante hasta que la tensión de la celda ya no da para el LED y su resistencia de medida, y luego cae de golpe. ¿Qué prefiere el usuario?
- **Un indicador de batería**: con un ATmega328P y su ADC, mide la tensión de la celda con la lámpara apagada y estima el estado de carga con la tabla de tensión en vacío (capítulo 16 de *Digital*). ¿Por qué la lectura con la lámpara encendida engaña, y cuánto?
- **Otro aparato de la misma familia**: un juguete de pilas con motor de escobillas tiene sus propios fallos típicos (escobillas, conmutador, engranajes, capítulo 19) y su propia tabla de medidas esperadas: la corriente de arranque y la de vacío del motor. Un concentrador USB, los suyos (el conector de entrada, los fusibles reiniciables de cada puerto, el regulador). Haz su plantilla de medidas esperadas antes de abrirlo.
- **Tu tabla a priori**: apunta la causa de cada reparación que hagas en una hoja con los mismos campos del informe y, al cabo de unas decenas, calcula las probabilidades con el estimador de Laplace del capítulo 12.

## Solución

<details class="ej" markdown="1">
<summary>Los cálculos de las medidas esperadas, por qué cada valor y el informe del caso de referencia</summary>

**Por qué cada valor de la tabla**:

- **VBUS 5,0 V (4,75–5,25 V)**: es el margen que la especificación de USB da a la tensión del puerto en un dispositivo de 5 V. Por debajo de 4,75 V, sospecha del cable (caída en sus conductores con 0,5 A) antes que del cargador.
- **PROG y corriente de carga**: la fórmula de la familia, `I = 1200 · V_PROG / R_PROG`, con 1 V en la fase de corriente constante y 2,4 kΩ: 0,50 A. El margen de ±5 % es el del TP4056 con 1,2 kΩ que da el capítulo 24 de *Potencia* (de 950 a 1050 mA), aplicado a 2,4 kΩ, más el 1 % de la resistencia: tu chip «del tipo del» puede tener otro, mira su hoja. Si PROG está por debajo de 1 V con la celda a media carga y el chip muy caliente, es la regulación térmica: el chip limita la corriente para no pasar de su temperatura (capítulo 24 de *Potencia*).
- **Tensión final de 4,137 a 4,263 V**: 4,2 V ± 1,5 %. Una tensión final por encima de 4,263 V es un cargador averiado y peligroso para la celda (la protección a 4,30 V es la última línea); por debajo de 4,137 V, la celda queda a medio llenar.
- **Fin de carga con 0,10 V en PROG**: la décima parte de 1 V, 50 mA con 2,4 kΩ.
- **Corrientes de las ramas**: el modelo lineal del LED con la resistencia de 47 Ω: 23,4 mA a 4,2 V (1,10 V en la resistencia), 15,3 mA a 3,7 V. El margen de ±20 % recoge que tus LED serán de otro grupo de tensión: un LED del grupo de 3,2–3,4 V a 20 mA lleva bastante menos corriente con la misma resistencia que uno del grupo de 2,8–3,0 V. Lo que importa para el diagnóstico es que las seis ramas den parecido, no el valor absoluto.
- **Caída al encender de unos 7 mV**: 140 mA por los 50 mΩ supuestos para la celda nueva. El valor de `R0` es una hipótesis del orden de las celdas 18650 sanas (el modelo de *Potencia* usa 35 mΩ de `R0` y 25 mΩ de `R1`); por eso el margen es amplio (5 a 15 mV) y lo útil es comparar con una celda gemela o con la medida de cuando la lámpara era nueva.
- **Autonomía de 17,8 h hasta la mitad de la corriente**: la simulación de la descarga con 2,0 Ah y 50 mΩ. Es un orden de magnitud, no una promesa: la capacidad real de la celda, la tabla de tensión en vacío de tu celda y el grupo de tus LED la mueven. La definición «hasta la mitad de la corriente» es una elección: el flujo luminoso de un LED blanco es casi proporcional a la corriente en esta zona, así que es «hasta la mitad de la luz».
- **Umbrales de la protección**: los de la hoja del DW01A (capítulo 23 de *Potencia*). Están en la tabla para interpretar lo que mides (una salida protegida a 0 V con la celda a 2,3 V es la protección haciendo su trabajo), no para comprobarlos: nunca se provocan con la celda. Si hiciera falta verificar el chip, se haría con la fuente de laboratorio en lugar de la celda y siguiendo el circuito de prueba de su hoja de datos.

**Las simulaciones**: la descarga se resuelve en pasos de 10 s con la tabla de tensión en vacío del capítulo 23 de *Potencia* y solo la resistencia óhmica `R0` de la celda; ignorar la polarización (`R1` y su condensador) adelanta un poco el final, porque la polarización resta algo más de tensión a lo largo de la descarga, pero con 140 mA la diferencia son milivoltios. El cálculo del tiempo de recarga ignora la fase de tensión constante, que con una corriente de carga de 0,25C (0,5 A en 2,0 Ah) es corta.

**El informe del caso de referencia**, relleno:

```text
INFORME DE REPARACIÓN                                         N.º: 001   Fecha: (la del día)

1. APARATO
   Tipo / modelo / n.º de serie o lote: lámpara LED de escritorio recargable por USB, genérica
   Marcado: CE [x]  contenedor tachado [x]  fabricante y dirección: en la base
   Estado a la recepción (fotos n.º 1-6): sin golpes, carcasa plana, sin olores
   Accesorios recibidos (cable, cargador): cable USB A-C

2. SÍNTOMA
   Según el usuario (literal): "antes duraba toda la tarde y ahora se apaga enseguida;
   y además carga muy rápido"
   Historia: poco a poco, a lo largo de meses; sin golpes ni agua
   Reproducido en la mesa: sí [x]   Cómo: carga completa en 56 min; luz a la mitad en 4 h 5 min
   Condiciones (cargador, cable, temperatura): cargador USB conocido, cable propio, 22 °C

3. INSPECCIÓN
   Celda: 18650 sin protección, lengüetas soldadas  estado: bien  tensión: 3,41 V al recibirla
   Hallazgos visuales: soldaduras del conector brillantes; interruptor limpio; LED sin marcas
   Esquema dibujado: sí [x]   Fotos de la placa n.º 7-8

4. MEDIDAS
   N.º | Punto      | Instrumento   | Condición        | Esperado        | Medido      | Conclusión
   ----+------------+---------------+------------------+-----------------+-------------+-----------------
   1   | TP1        | multímetro    | cargando         | 4,75-5,25 V     | 5,04 V      | entrada bien
   2   | conector-VCC| multímetro   | sin alimentar    | < 1 Ω moviendo  | 0,2 Ω       | conector bien
   3   | medidor USB| medidor USB   | carga CC         | 0,475-0,525 A   | 0,50 A      | cargador bien
   4   | TP3        | multímetro    | fin de carga     | 4,137-4,263 V   | 4,19 V      | cargador bien
   5   | TP2        | multímetro    | antes del verde  | 0,10 V          | 0,10 V      | fin de carga bien
   6   | medidor USB| medidor USB   | carga completa   | ~1,8 Ah (2,0 Ah)| 400 mAh     | capacidad baja
   7   | TP3        | multímetro    | encender         | ~7 mV de caída  | 50 mV       | R interna alta
   8   | TP4-TP5    | multímetro    | encendida        | < 10 mV         | 4 mV        | interruptor bien
   9   | TP6 (x6)   | multímetro    | llena, encendida | 1,10 V ±20 %    | 1,02-1,09 V | ramas bien
   10  | TP6        | multímetro    | autonomía        | ~17,8 h a 1/2   | 4 h 5 min   | autonomía baja

5. HIPÓTESIS
   Hipótesis              | Estado      | Medida que decide
   -----------------------+-------------+---------------------------------------------
   conector / soldaduras  | descartada  | 1, 2, 3
   cargador               | descartada  | 3, 4, 5
   interruptor            | descartada  | 8
   rama de LED            | descartada  | 9
   celda degradada        | confirmada  | 6, 7, 10; simulación con 0,45 Ah y 0,35 Ω: 4,1 h

6. DIAGNÓSTICO
   Causa de la avería: celda degradada: 0,45 Ah útiles de 2,0 Ah y unos 0,35 Ω de resistencia
   Causa raíz, si se conoce: envejecimiento; el usuario la dejaba siempre enchufada junto a la ventana

7. REPARACIÓN
   Qué se hizo: sustitución de la celda; lengüetas soldadas a la placa lejos de la celda,
   aisladas con poliimida
   Piezas: 18650 de ion de litio de 2,0 Ah con lengüetas, de distribuidor autorizado; lote anotado
   Piezas retiradas y su destino: celda vieja, terminales tapados, al punto de recogida

8. PRUEBA FINAL
   Prueba                                         | Criterio             | Resultado
   -----------------------------------------------+----------------------+--------------------
   Carga completa (corriente, tensión final, mAh) | 0,5 A; 4,14-4,26 V   | (los valores medidos)
   Corrientes de las ramas                        | 1,10 V ±20 %, parejas| (los valores medidos)
   Prueba del síntoma original                    | ~17,8 h a 1/2 luz    | (los valores medidos)
   Temperatura                                    | nada más caliente que el chip | (lo observado)

9. OBSERVACIONES Y RECOMENDACIONES AL USUARIO
   La celda pierde capacidad con el tiempo, más deprisa llena y caliente: no dejarla
   enchufada al sol; si va a estar meses sin usarse, guardarla a media carga.

Reparado por: (tu nombre)   Tiempo empleado: (el tuyo)   Pistas consultadas: (las abiertas)
```

**Detalles que merece la pena mirar**:

- La medida 6 es la que decide, y no necesita abrir nada: el medidor USB contando miliamperios-hora durante una carga completa. Muchas reparaciones de aparatos con batería se diagnostican así antes de quitar un tornillo.
- La luz inicial de la lámpara con la celda degradada es casi la misma que con la nueva (135,7 frente a 139,6 mA): el usuario no se queja de poca luz sino de poca duración. Un diagnóstico que solo mire si «enciende bien» se pierde la avería.
- La hipótesis del cargador se descarta con dos medidas (tensión final y PROG al terminar), no con «carga»: un cargador que cortara a 4,0 V daría también «carga rápido y dura poco», con una celda sana. Es la avería del capítulo 18 que se confunde con esta.
- Las pruebas finales se rellenan con lo medido, no con lo esperado: en esta solución quedan en blanco porque son tuyas.
</details>
