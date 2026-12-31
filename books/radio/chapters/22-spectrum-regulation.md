# Espectro, normativa y convivencia

El aire es compartido. Un mando de garaje, un sensor de temperatura y un router Wi-Fi usan a la vez la misma parte del espectro, y lo que los hace convivir no es la física, sino un conjunto de reglas: qué bandas puede usar cada uno, con cuánta potencia y durante cuánto tiempo. Este capítulo explica esas reglas para los equipos que construirás en este libro: los de **baja potencia y sin licencia**, llamados SRD (dispositivos de corto alcance) o ISM en su versión de uso industrial, científico y médico.

Esto no es un manual para instalar nada. Las cifras de este capítulo son las de la Recomendación europea que la normativa española usa como referencia, y deben leerse en su fecha. Antes de vender o publicar un equipo hay que consultar el texto vigente y, en la práctica, la hoja de interfaz correspondiente a su tipo de equipo. Repasa los decibelios del capítulo 2 de este libro, porque la normativa se escribe en dBm y en e.r.p. y e.i.r.p.

## Quién manda en el espectro

La cadena de normas tiene cuatro escalones, y conviene conocerlos porque cada uno tiene su fecha y su texto:

![Diagrama vertical de cinco cajas unidas por flechas. Arriba, la Ley 11/2022, de 28 de junio, General de Telecomunicaciones. Debajo, el Cuadro Nacional de Atribución de Frecuencias, Orden TDF/732/2026, publicada en el BOE del 17 de julio de 2026. Después, la ERC/REC 70-03 de la CEPT, con las bandas, la potencia y el ciclo de trabajo de los SRD. Después, las normas armonizadas EN 300 220 y EN 300 328 del ETSI, con los ensayos que demuestran el cumplimiento. Abajo, el propio equipo, con su declaración de conformidad y su marcado CE.](figures/22-regulation-path.svg "De la ley a tu equipo: cada escalón concreta lo que el anterior deja abierto")

- **La ley** fija el marco de gestión del espectro. La Ley 11/2022, de 28 de junio, General de Telecomunicaciones, es la que cita el CNAF como base.
- **El Cuadro Nacional de Atribución de Frecuencias (CNAF)** dice para qué servicio se reserva cada banda en España. La edición vigente es la Orden TDF/732/2026, de 10 de julio, publicada en el BOE de 17 de julio de 2026. El texto consolidado define los SRD por referencia a la Recomendación ERC 70-03 y dice que sus características técnicas armonizadas están en los anexos de esa Recomendación. Es decir, el CNAF no lista la potencia de cada banda: la remite a la CEPT.
- **La ERC/REC 70-03** de la CEPT (Conferencia Europea de Administraciones de Correos y Telecomunicaciones) es la tabla donde están, banda a banda, la potencia, el ciclo de trabajo y las condiciones de uso. La edición consultada para este capítulo es la de febrero de 2025, con las enmiendas hasta el 14 de febrero de 2025.
- **Las normas armonizadas** del ETSI, EN 300 220 para las bandas sub-GHz y EN 300 328 para 2,4 GHz, dan los métodos de medida que demuestran que un equipo cumple. La directiva europea de equipos radioeléctricos (2014/53/UE, no comprobada en esta tanda) exige ese cumplimiento para vender en la UE. No he comprobado los números de versión de esas normas: si los necesitas, búscalos en la lista de normas armonizadas.

## Las bandas que usarás

Según la edición de 2025 de la ERC/REC 70-03, las bandas de este libro para equipos sin licencia son estas (solo las filas que usa el libro):

| Banda | Potencia máxima | Ciclo de trabajo o condición | Uso típico |
|---|---|---|---|
| 433,05–434,79 MHz | 10 mW e.r.p. | ≤ 10 % | Mandos, sensores ASK de bajo coste |
| 433,05–434,79 MHz (subbanda de 1 mW) | 1 mW e.r.p. | Sin requisito | Lo mismo, con menos alcance |
| 434,04–434,79 MHz | 10 mW e.r.p. | Sin ciclo; canales de hasta 25 kHz | Telemetría de banda estrecha |
| 865–868 MHz | 25 mW e.r.p. | ≤ 1 % o LBT+AFA | LoRa, sensores en Europa |
| 868–868,6 MHz | 25 mW e.r.p. | ≤ 1 % o LBT+AFA | Sub-banda de LoRa y otros SRD |
| 868,7–869,2 MHz | 25 mW e.r.p. | ≤ 0,1 % o LBT+AFA | Sub-banda más restringida |
| 869,4–869,65 MHz | 500 mW e.r.p. | ≤ 10 % | Sub-banda de mayor potencia |
| 2400–2483,5 MHz | 10 mW e.i.r.p. | Sin requisito (fila general) | BLE, Wi-Fi, 802.15.4 |
| 2400–2483,5 MHz (banda ancha) | 100 mW e.i.r.p. | Compartición de espectro (LBT y DAA) | Sistemas de banda ancha |

Tres cosas de la tabla. La primera: la banda de 433 MHz tiene **dos potencias distintas** según la subbanda, y la de 10 mW que se suele citar lleva un ciclo de trabajo del 10 %. La segunda: en 868 MHz, la sub-banda manda: la misma banda de 865 a 868 MHz admite 25 mW con un 1 % de ciclo, y la de 868,7 a 869,2 MHz solo con un 0,1 %. La tercera: en la fila general de 2,4 GHz no hay requisito de ciclo, y en la de banda ancha la compartición se hace con LBT y DAA, no con un porcentaje; ahí el método de medida lo fija la norma EN 300 328.

El término **LBT+AFA** significa escuchar antes de transmitir (LBT, *listen before talk*) y cambiar de frecuencia de forma adaptativa (AFA, *adaptive frequency agility*). Un equipo que lo cumple puede emitir sin el límite de ciclo, siempre que compruebe que el canal está libre y cambie de canal si lo ocupa otro.

## Potencia: de vatios a dBm

La potencia se escribe en dBm (decibelios respecto a 1 mW) y, para antenas, en e.r.p. o e.i.r.p.:

- **e.i.r.p.** (potencia isótropa radiada equivalente) es la potencia que tendría una antena ideal que radia igual en todas las direcciones, la isótropa, para producir la misma densidad en la dirección de máximo.
- **e.r.p.** (potencia radiada aparente) es la misma idea, pero referida a un dipolo de media onda, que tiene 2,15 dBi de ganancia sobre la isótropa. Por eso, `e.i.r.p. = e.r.p. + 2,15 dB`.

```python
import math

def dbm(mw):
    return round(10 * math.log10(mw), 2)

print(dbm(25))  # => 13.98
print(dbm(10))  # => 10.0
print(dbm(500))  # => 26.99
print(round(10 * math.log10(10) + 2.15, 2))  # => 12.15
```

Así, 10 mW e.r.p. son 12,15 dBm e.i.r.p., y 25 mW e.r.p. son 16,15 dBm e.i.r.p. Cuando un fabricante dice «14 dBm», pregunta si es la potencia del transmisor (en el conector) o la radiada (e.r.p. o e.i.r.p.): las dos cifras pueden diferir en varios decibelios, y el capítulo 24 usa esa diferencia en el presupuesto de enlace.

## El ciclo de trabajo: el tiempo en el aire

El **ciclo de trabajo** (*duty cycle*) es la fracción de tiempo en la que el equipo emite, medida sobre una ventana de observación. La ERC/REC 70-03 fija esa ventana en **una hora continua**, salvo que un anexo diga otra cosa. Tres categorías de la tabla de la norma sirven de referencia:

- ≤ 0,1 %: 5 transmisiones de 0,72 s dentro de una hora, es decir 3,6 s en total.
- ≤ 1 %: 100 transmisiones de 360 ms dentro de una hora, es decir 36 s en total.
- ≤ 10 %: 100 transmisiones de 3,6 s dentro de una hora, es decir 360 s en total.

Con el tiempo en el aire del capítulo 23 (un mensaje LoRa de 20 bytes con SF 7 dura 56,6 ms, y con SF 12, 1318,9 ms), el ciclo del 1 % deja cuántas transmisiones por hora:

```python
presupuesto_s = 0.01 * 3600
print(int(presupuesto_s / 1.3189))  # => 27
print(int(presupuesto_s / 0.0566))  # => 636
```

Con SF 12 caben 27 mensajes por hora, uno cada 2 minutos y 13 segundos; con SF 7, 636. Esa es la razón por la que LoRa con SF alto y un sensor que envía cada minuto incumple el 1 % aunque el mensaje sea corto: el tiempo en el aire, no el número de mensajes, es lo que se cuenta.

## Convivencia: por qué importa a los demás

Un equipo que emite por encima de su límite no solo se incumple a sí mismo: ocupa el canal de los demás. En una banda compartida, el que transmite sin escuchar primero (sin LBT) y sin límite de ciclo bloquea a todos los que están en la misma frecuencia. Por eso el límite de ciclo existe: es la forma más simple de dejar sitio. La compartición con escucha (LBT y AFA) es la forma más sofisticada, y la que se exige cuando el ciclo no basta.

Esto aplica a los proyectos de este libro: el capítulo 23 cuenta el tiempo en el aire para que el sensor de 868 MHz no pase del 1 %, y el capítulo 16 tiene que hacer lo mismo en 433 MHz. El capítulo 24 hace el presupuesto de enlace, y el margen que resulta debe compararse con la potencia y la sensibilidad permitidas, no con la potencia que se quiera.

## Resumen

- La cadena normativa tiene cuatro escalones: la Ley 11/2022, el CNAF (Orden TDF/732/2026), la ERC/REC 70-03 de la CEPT y las normas armonizadas del ETSI.
- El CNAF no fija potencias: remite a la ERC/REC 70-03, y es ahí donde están las cifras de cada banda.
- En 433 MHz, 10 mW e.r.p. van con un ciclo del 10 %; en 868 MHz, la subbanda manda: 25 mW con 1 % o con LBT+AFA, o 0,1 % en 868,7–869,2 MHz.
- En 2,4 GHz, la norma usa técnicas de compartición (LBT y DAA), no un porcentaje fijo.
- El ciclo de trabajo se mide sobre una hora: con SF 7 caben 636 mensajes de 20 bytes al 1 %; con SF 12, 27.
- e.i.r.p. = e.r.p. + 2,15 dB. Un dBm sin decir cuál es no basta para comparar dos equipos.

## Ejercicios

1. **Comprensión.** Un fabricante anuncia 10 mW e.r.p. a 433 MHz y no dice el ciclo. Según la tabla de la ERC/REC 70-03, ¿qué ciclo máximo le corresponde, y cuántos segundos de emisión por hora son?

<details class="ej" markdown="1">
<summary>Solución</summary>

En la subbanda de 433,05–434,79 MHz, los 10 mW e.r.p. llevan un ciclo de trabajo de como mucho el 10 %, es decir, 360 s de emisión por cada hora. Si el fabricante no lo dice, no puedes suponer que su equipo lo cumple: pídele la declaración de conformidad o la medida. Y si el equipo usa la subbanda de 434,04 a 434,79 MHz, la misma potencia no tiene ciclo, pero exige canales de 25 kHz como máximo. La banda y la subbanda, y no solo el número de milivatios, determinan la regla.

</details>

2. **Práctico.** Un sensor de 433 MHz envía un mensaje de 100 ms cada vez. ¿Cuántos mensajes por hora puede enviar con el ciclo del 10 %?

<details class="ej" markdown="1">
<summary>Solución</summary>

El presupuesto es 0,10 · 3600 s = 360 s por hora. Cada mensaje ocupa 0,1 s, así que caben 360 / 0,1 = 3600 mensajes por hora, es decir, uno por segundo. Es un número alto y el ciclo lo admite, pero hay que recordar que la norma cuenta el tiempo de emisión y no la separación entre mensajes: 3600 mensajes de 100 ms ocupan la hora entera en el reparto, y eso choca con otros equipos de la misma banda. Por eso, en la práctica, se escucha antes de transmitir o se reparten los envíos.

</details>

3. **Conectado con un caso real.** Un sensor LoRa a 868 MHz, en la subbanda del 1 %, usa SF 12 (1,3189 s en el aire) y quiere enviar cada 10 minutos. ¿Cumple? ¿Y si envía cada minuto?

<details class="ej" markdown="1">
<summary>Solución</summary>

Cada 10 minutos (600 s), el ciclo es 1,3189 / 600 = 0,22 %, que cumple el 1 %. Cada minuto (60 s), el ciclo sube a 1,3189 / 60 = 2,2 %, que no cumple. El sensor debe enviar más despacio, usar un SF más bajo o usar LBT+AFA si la subbanda lo permite. El caso real muestra por qué el número de transmisiones no basta: el sensor que envía cada minuto con SF 12 supera el límite aunque cada mensaje sea corto.

</details>

```python
print(round(100 * 1.3189 / 600, 2))  # => 0.22
print(round(100 * 1.3189 / 60, 2))  # => 2.2
```

## Referencias

- Ley 11/2022, de 28 de junio, General de Telecomunicaciones: nombre y fecha, comprobados en el texto consolidado del CNAF.
- Orden TDF/732/2026, de 10 de julio, Cuadro Nacional de Atribución de Frecuencias (BOE-A-2026-15661, BOE de 17 de julio de 2026): comprobado el texto consolidado; la remisión a la ERC/REC 70-03 para los SRD está en la definición de la norma.
- ERC Recommendation 70-03, edición de febrero de 2025 (enmiendas hasta el 14 de febrero de 2025): todas las cifras de la tabla de bandas, el ciclo de trabajo de una hora y las categorías del ciclo, comprobadas en el texto de la CEPT.
- Hojas de interfaz radioeléctrica de la administración española: no las he consultado; puede haber condiciones adicionales por tipo de equipo que hay que verificar allí.
- ETSI EN 300 220 y EN 300 328: nombres y función según la propia ERC/REC 70-03; sus versiones vigentes no las he comprobado. La directiva 2014/53/UE no está comprobada en esta tanda.
- Las cifras de tiempo en el aire (56,6 ms y 1318,9 ms) son las del cálculo del capítulo 23, a partir de la fórmula de la hoja de datos del SX1276.
