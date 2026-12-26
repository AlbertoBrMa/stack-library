# Probar la primera placa

Llega el sobre del fabricante, montas los componentes (capítulo 23) y la tentación es enchufar el cable USB y ver si parpadea el LED. Si funciona, perfecto. Si no, no sabrás por qué, y puede que ya no haya arreglo: un puente de estaño entre VBUS y masa con un puerto USB que da un amperio calienta una pista hasta levantarla, un chip girado 90° se quema en segundos y un cortocircuito en el ordenador apaga el puerto, o algo peor. La primera vez que una placa recibe tensión es la única en la que no sabes nada de ella. Hay que tratarla como un experimento: medir antes, alimentar con una corriente limitada y despertar la placa por partes, sabiendo en cada paso qué número tiene que salir.

Este capítulo pone en marcha la placa con ATmega328P de los capítulos 15 y 16: USB-C, CH340C, cristal de 16 MHz, ISP y un LED en PB5. Verás qué revisar a simple vista, qué resistencia tiene que haber entre raíles y por qué el óhmetro no se queda quieto, cómo elegir el límite de la fuente de laboratorio a partir de las hojas de datos, qué le pasa al filtro de AVCC en el primer microsegundo y en qué orden se despiertan el microcontrolador, el cristal y el conversor USB-serie. Cada medida esperada sale de un cálculo o de una simulación, nunca de «lo que suele dar».

## La estrategia: un fallo cada vez

Una placa nueva puede fallar por tres motivos de naturaleza muy distinta, y conviene separarlos:

1. **La fabricación**: una pista cortada, dos pistas unidas, una vía sin metalizar. Es raro con un fabricante serio (muchos hacen una prueba eléctrica de cada placa desnuda), pero existe.
2. **El montaje**: un componente girado, un valor equivocado, un puente de estaño entre patillas, una junta fría. Es, con mucha diferencia, lo más frecuente en una placa montada a mano.
3. **El diseño**: una huella con las patillas al revés, una red que el esquema unió mal, un fusible del microcontrolador que no se tuvo en cuenta. Esto es lo que querías probar, y solo se ve cuando los dos anteriores están descartados.

El método es el de siempre en electrónica: **cambiar una sola cosa cada vez y saber de antemano qué debe pasar**. Si al añadir el CH340C el consumo sube 12 mA, has aprendido algo; si sube 200 mA, también, y la fuente con límite de corriente te ha dejado aprenderlo sin quemar nada. Si alimentas todo a la vez desde un puerto USB y no funciona, tienes una docena de sospechosos y ningún dato.

![Diagrama de flujo vertical con seis etapas de puesta en marcha, cada una con lo que se comprueba y, a la derecha, la corriente esperada. Etapa 1, placa desnuda: VBUS y masa sin continuidad entre ellos, masas unidas; sin alimentar. Etapa 2, placa montada sin alimentar: inspección con lupa y resistencia entre VCC y masa que sube mientras se cargan los condensadores; sin alimentar. Etapa 3, fuente de laboratorio a 5 V con límite de 100 mA por el conector ISP: el ATmega con sus fusibles de fábrica, a 1 MHz, consume del orden de 1 mA. Etapa 4, programador ISP: se lee la firma 1E 95 0F y se escriben los fusibles 0xF7 para el cristal; a 16 MHz, del orden de 10 mA. Etapa 5, cable USB: el CH340C aparece en el ordenador como 1a86:7523 y el consumo sube unos 12 mA típicos. Etapa 6, firmware de prueba: el LED parpadea y suma 3 mA al encenderse, y el puerto serie responde. Unas flechas unen cada etapa con la siguiente, y una nota dice que si una medida no coincide, se para y se busca antes de seguir.](figures/24-bring-up-stages.svg "La puesta en marcha por etapas: en cada una, una comprobación y una corriente esperada")

## La placa desnuda

Antes de soldar nada, la placa vacía merece cinco minutos con el multímetro en continuidad. No para comprobar todas las redes (para eso está la prueba eléctrica del fabricante, si la hace, y el DRC del capítulo 3), sino las pocas uniones cuyo fallo sería grave:

- **VBUS y masa**: sin continuidad. Un cortocircuito aquí, en la placa desnuda, es de fabricación o de diseño, y ninguna placa montada sobre él va a funcionar.
- **VCC y masa** en el conector ISP (patillas 2 y 6): sin continuidad.
- **Las masas**: la patilla de masa del USB-C, la del ISP y las almohadillas de masa del ATmega, todas unidas.

Y una mirada a contraluz: en una placa de dos capas, una vía sin metalizar o una pista cortada a veces se ven. Con la placa desnuda revisada, cualquier cortocircuito que aparezca después es del montaje, y eso acota mucho la búsqueda.

## Mirar antes de medir

Con la placa montada, la lupa (o un microscopio de pocos aumentos, o la cámara del móvil con buena luz) encuentra más fallos que cualquier instrumento. La lista, en el orden en que suelen aparecer:

- **Orientación**: el punto de la patilla 1 del ATmega328P-AU, que en el TQFP-32 está en una esquina (capítulo 15), y el del CH340C en su SOP-16; el cátodo del 1N4148 del reset, que va hacia VCC; el LED. Un TQFP girado 90° tiene todas sus patillas soldadas y ninguna en su sitio.
- **Puentes de estaño**: entre patillas vecinas del TQFP (0,8 mm de paso) y del SOP-16 (1,27 mm). Mira con la luz rasante: un puente fino brilla como una línea entre dos patillas.
- **Juntas frías y patillas al aire**: una patilla del TQFP que no ha bajado a su almohadilla tiene un reflejo distinto de sus vecinas. Empuja con una punta fina: si se mueve, no está soldada.
- **El USB-C**: sus patillas de señal tienen 0,5 mm de paso, el más fino de la placa. Revisa sobre todo que VBUS no toque CC ni D+ o D−.
- **Valores**: los condensadores cerámicos no llevan marcas. Un 15 pF del cristal cambiado por un 100 nF no se ve; por eso se montan los valores de uno en uno, sin mezclar tiras (capítulo 23).
- **Restos**: bolas de estaño sueltas, que se mueven y pueden puentear algo más tarde, y restos de fundente, que con algunos fundentes conducen un poco en las zonas de alta impedancia (el cristal, RESET).

## La resistencia entre raíles

La medida más útil antes de alimentar es la resistencia entre VCC y masa. Un cortocircuito da menos de un ohmio; una placa sana, algo bastante más raro de leer, porque entre los raíles no hay resistencias, sino **condensadores** y chips. El óhmetro mide inyectando una corriente pequeña y leyendo la tensión, así que con condensadores en paralelo la lectura **sube** mientras se cargan: empieza baja y trepa hacia los kilohmios o los megaohmios, o hasta que el aparato muestra que está fuera de escala. Lo que se carga en la placa del capítulo 15:

```python
# Condensadores entre VCC y masa (valores nominales; los cerámicos X5R y X7R pierden capacidad con
# la tensión, capítulo 10, pero con la poca tensión del óhmetro están casi enteros).
c_vcc = {
    "entrada USB": 10e-6,
    "VCC del ATmega (patillas 4 y 6)": 2 * 100e-9,
    "VCC del CH340C": 100e-9,
    "AVCC (100 nF y la rama de 1 µF)": 100e-9 + 1e-6,
}
c_total = sum(c_vcc.values())
print(round(c_total * 1e6, 1), "µF")  # => 11.4 µF
i_prueba = 1e-6                                   # hipótesis: un óhmetro que mide con 1 µA
print(round(c_total * 0.5 / i_prueba, 1), "s hasta medio voltio")  # => 5.7 s hasta medio voltio
```

Con una corriente de prueba del orden del microamperio (depende del aparato y de la escala), 11,4 µF tardan segundos en cargarse: la lectura sube despacio. **Eso es una buena señal**, y es la firma de una placa sin cortocircuito. Lo que preocupa es lo contrario: una lectura que se queda fija en unos pocos ohmios. Dos trucos más:

- **Invierte las puntas.** Con la punta positiva en masa y la negativa en VCC, los diodos de protección internos de los chips quedan en directa y el modo diodo del multímetro marca una caída del orden de medio voltio. Las hojas de datos no detallan esos diodos, así que no esperes un número exacto, pero sí una caída de diodo, no cero.
- **Compara con otra placa.** Si montas dos, la que se aparta de su gemela es la que tiene el problema. Esa comparación es más fiable que cualquier valor absoluto.

### Encontrar un cortocircuito

Si la lectura se queda en una fracción de ohmio, el cortocircuito está en algún sitio de una red que ocupa media placa. El cobre tiene resistencia (capítulo 7), y se puede usar para encontrarlo: se inyecta una corriente con la fuente de laboratorio, limitada y a poca tensión, y se mide con el multímetro en su escala más fina **la caída a lo largo de la red**. La corriente va del punto de inyección al cortocircuito, y la tensión baja en ese sentido; donde deja de bajar, la corriente ya no pasa. Con las referencias del libro:

```python
RHO, T_CU = 1.72e-8, 35e-6
r_cuadro = RHO / T_CU                             # Ω por cuadro de cobre de 1 oz
print(round(r_cuadro * 1e3, 3), "mΩ por cuadro")  # => 0.491 mΩ por cuadro
cuadros = 20e-3 / 0.5e-3                          # 20 mm de pista de 0,5 mm
print(round(0.5 * cuadros * r_cuadro * 1e3, 1), "mV con 0,5 A")  # => 9.8 mV con 0,5 A
print(round(0.5 * 1 * r_cuadro * 1e6), "µV por cuadro del plano")  # => 246 µV por cuadro del plano
```

Casi 10 mV en 20 mm de pista, que cualquier multímetro ve; en el plano, cientos de microvoltios por cuadro, que un multímetro con resolución de 10 µV también distingue. La fuente, a 0,5 A y con la tensión limitada a unos cientos de milivoltios, no puede hacer daño a nada (los chips no llegan a polarizarse) y el punto caliente, si el cortocircuito es resistivo, se nota además al tacto o con unas gotas de alcohol isopropílico, que se evaporan antes sobre él. Un puente de estaño de pocos miliohmios, con 0,5 A, disipa milivatios: no se calienta, pero la caída de tensión lo encuentra igual.

## La fuente con límite de corriente

Una fuente de laboratorio tiene dos mandos: la tensión y la **corriente máxima**. Mientras la carga pide menos corriente que el límite, la fuente mantiene la tensión (modo de tensión constante, CV); si la carga pide más, la fuente baja la tensión lo que haga falta para que la corriente no pase del límite (modo de corriente constante, CC). La placa del ATmega sana es una carga de unos 200 Ω a 5 V; un cortocircuito, una de décimas de ohmio. Con la fuente a 5 V y 100 mA:

```python
V_FUENTE, I_LIMITE = 5.0, 0.100

def punto_trabajo(r_carga):
    """Corte de la recta de la carga con la característica CV/CC de la fuente."""
    i = V_FUENTE / r_carga
    if i <= I_LIMITE:
        return V_FUENTE, i, "CV"
    return I_LIMITE * r_carga, I_LIMITE, "CC"

for nombre, r in (("placa sana", 200.0), ("cortocircuito", 0.1)):
    v, i, modo = punto_trabajo(r)
    print(nombre, round(v, 3), "V", round(i * 1e3, 1), "mA", modo, round(v * i * 1e3, 1), "mW")
```

```text
placa sana 5.0 V 25.0 mA CV 125.0 mW
cortocircuito 0.01 V 100.0 mA CC 1.0 mW
```

Con el cortocircuito, la fuente da sus 100 mA a 10 mV: un milivatio en el cortocircuito. Nada se calienta, la pantalla de la fuente dice «CC» y tú sabes que algo va mal. El mismo cortocircuito en un puerto USB, que da su tensión nominal hasta que su protección actúe a una corriente que no controlas, puede disipar vatios en una pista de 0,25 mm.

![Gráfica de tensión frente a corriente. La característica de la fuente de laboratorio es una línea horizontal a 5 V desde 0 hasta 100 mA (tensión constante, CV) que baja en vertical por 100 mA hasta 0 V (corriente constante, CC). Dos rectas salen del origen: la de la placa sana, de 200 Ω, corta la característica en 5 V y 25 mA, en la zona CV; la del cortocircuito, de 0,1 Ω, casi pegada al eje horizontal, la corta en 100 mA y 10 mV, en la zona CC. Una línea discontinua marca 51 mA, el consumo máximo estimado de la placa con todo funcionando, por debajo del límite.](figures/24-bench-supply-limit.svg "Fuente con límite de corriente: la placa sana trabaja a tensión constante; el cortocircuito, a corriente constante y casi sin tensión")

### Qué límite poner

El límite tiene que estar por encima de lo que la placa consume de verdad (si no, la fuente la «ahoga» y parece que falla) y no muy por encima, para que un fallo se note. Lo que consume cada parte, según sus hojas de datos:

- **ATmega328P**: la tabla 29-8 de su hoja de datos (DS40002061B) da 5,2 mA típicos y 9 mA como máximo en activo a 8 MHz y 5 V, medidos con los periféricos apagados en el registro PRR. No da el valor a 16 MHz; el consumo de un CMOS crece casi en proporción a la frecuencia (las gráficas de características típicas de la misma hoja lo muestran), así que tomamos el doble como **estimación**.
- **CH340C**: 12 mA típicos y 30 mA como máximo trabajando a 5 V, según la hoja de datos de la familia CH340 de WCH (versión 1D, sección 6.2).
- **LED**: 3 mA con 1 kΩ, calculado en el capítulo 15.

```python
atmega_tip, atmega_max = 2 * 5.2e-3, 2 * 9e-3     # estimación a 16 MHz desde la tabla a 8 MHz
ch340_tip, ch340_max = 12e-3, 30e-3
led = 3e-3
total_tip = atmega_tip + ch340_tip + led
total_max = atmega_max + ch340_max + led
print(round(total_tip * 1e3, 1), "mA típicos")  # => 25.4 mA típicos
print(round(total_max * 1e3, 1), "mA como mucho")  # => 51.0 mA como mucho
print(round(c_total * 5.0 / I_LIMITE * 1e3, 2), "ms para cargar los condensadores")  # => 0.57 ms para cargar los condensadores
```

Unos 25 mA típicos y 51 mA en el peor caso de las hojas de datos: un límite de 100 mA deja margen para lo que no está en la cuenta y corta enseguida si algo consume diez veces más. Mientras se cargan los 11,4 µF de la placa, la fuente trabaja medio milisegundo en modo CC; es normal ver ese parpadeo del indicador al encender.

Por dónde entra la alimentación: en esta placa, lo más cómodo es el conector ISP, cuyas patillas 2 (VCC) y 6 (GND) dan acceso directo al raíl de 5 V sin pasar por el USB-C. Así la fuente alimenta la placa sin que haya un ordenador al otro lado hasta que llegue su momento.

## El primer microsegundo: AVCC al encender

El filtro de AVCC (capítulo 20) es una bobina de 10 µH y un condensador de 100 nF con una rama de amortiguamiento de 10 Ω y 1 µF. El capítulo 20 lo analizó en frecuencia, para el ruido. Al encender, lo que le llega es un **escalón**, y un LC responde a un escalón con una oscilación que puede pasar del valor final. La hoja de datos del ATmega328P (sección 24.2) pide que AVCC no se aparte más de ±0,3 V de VCC, y su máximo absoluto para cualquier patilla salvo RESET es VCC + 0,5 V. Lo que pasa depende de lo deprisa que suba VCC; sin carga en AVCC, que es el peor caso:

```spice
AVCC al encender: VCC sube a 5 V en 1 us, filtro sin y con amortiguamiento
Vcc vcc 0 pwl(0 0 1u 5)
L1 vcc a1 10u
Rl1 a1 b1 0.2
C1 b1 e1 100n
Re1 e1 0 30m
L2 vcc a2 10u
Rl2 a2 b2 0.2
C2 b2 e2 100n
Re2 e2 0 30m
Rd b2 d2 10
Cd d2 0 1u
.control
tran 10n 200u
meas tran pico_sin max v(b1)
meas tran pico_con max v(b2)
print pico_sin  $ => 9,62 V
print pico_con  $ => 6,11 V
.endc
.end
```

```spice
AVCC al encender: VCC sube a 5 V en 30 us
Vcc vcc 0 pwl(0 0 30u 5)
L1 vcc a1 10u
Rl1 a1 b1 0.2
C1 b1 e1 100n
Re1 e1 0 30m
L2 vcc a2 10u
Rl2 a2 b2 0.2
C2 b2 e2 100n
Re2 e2 0 30m
Rd b2 d2 10
Cd d2 0 1u
.control
tran 10n 400u
meas tran pico_sin max v(b1)
meas tran pico_con max v(b2)
print pico_sin  $ => 5,19 V
print pico_con  $ => 5,17 V
.endc
.end
```

Con una subida de 1 µs, casi un escalón, el filtro sin amortiguar lleva AVCC a 9,6 V: casi el doble, como cualquier LC de poca resistencia. El amortiguado lo deja en 6,1 V, mucho mejor pero todavía más de 0,3 V por encima de VCC. Con una subida de 30 µs, cinco veces el periodo de la resonancia de 159 kHz, los dos se quedan en 5,2 V: el filtro sigue a VCC casi sin oscilar.

¿Cómo de deprisa sube VCC? Lo decide la fuente: si da una corriente `I` a una capacidad `C`, la tensión sube a `I/C` voltios por segundo. Con la fuente limitada a 100 mA y los 11,4 µF de la placa, 0,57 ms: no hay ningún pico. Con un puerto USB, que puede dar mucha más corriente durante el arranque y tiene la inductancia del cable delante, la subida es más rápida y no la conoces. Por eso, en la primera conexión por USB, merece la pena disparar el osciloscopio una sola vez (modo *single*) en AVCC y mirar el pico. Si se acerca a esos 6 V, la rama de amortiguamiento puede llevar una resistencia algo menor o un condensador mayor (ejercicio 2), o la bobina puede cambiarse por una ferrita, que amortigua sola (capítulo 20). Es exactamente el tipo de cosa que una placa nueva enseña y que ningún esquema avisa.

## Encendido por etapas

### Etapa 3: la fuente y el ATmega con sus fusibles de fábrica

Con la fuente a 5 V y 100 mA en el ISP, el ATmega arranca con su configuración de fábrica. Según la hoja de datos (sección 9.2.1), sale con el oscilador RC interno de 8 MHz y el fusible CKDIV8 programado, que divide el reloj por ocho: **1 MHz**. El cristal, que todavía no se usa, no oscila. La tabla 29-8 no da el consumo a 1 MHz y 5 V; escalando la cifra de 8 MHz con la frecuencia:

```python
print(round(5.2e-3 / 8 * 1e3, 2), "mA a 1 MHz (estimación)")  # => 0.65 mA a 1 MHz (estimación)
```

Del orden de un miliamperio, más lo que se pierda por las patillas sin configurar. Si la fuente marca 0 mA, el chip no recibe tensión (una patilla de VCC al aire); si marca decenas de miliamperios, algo conduce donde no debe (un chip girado, un puente). Mide también la tensión de **RESET**: 5 V, por la resistencia de 10 kΩ. Si está a 0 V, el chip está en reset permanente y nada de lo siguiente va a funcionar.

### Etapa 4: el programador ISP y los fusibles

El primer contacto con el chip es leer su **firma**: tres bytes que identifican el modelo. Según la tabla de firmas de la hoja de datos (sección 28.3), el ATmega328P responde `0x1E 0x95 0x0F`. Si el programador lee esos tres bytes, la alimentación, la masa, RESET, MOSI, MISO y SCK funcionan a la vez: es la mejor prueba individual de la placa.

Un detalle que hace fallar esta etapa a mucha gente: la programación serie exige, según la misma hoja (sección 28.8), que los niveles alto y bajo de SCK duren más de 2 ciclos de reloj de la CPU cuando el reloj es de menos de 12 MHz (más de 3 por encima). A 1 MHz, eso deja SCK por debajo de 250 kHz. Los programadores tienen una opción para bajar la velocidad (en avrdude, `-B`); si el programador usa por defecto un SCK más rápido, la firma sale como basura o como ceros y parece un fallo de la placa.

Después, los **fusibles** del reloj. La placa usa el cristal de 16 MHz con el oscilador de oscilación completa (capítulo 15), sin dividir. El byte bajo de fusibles se compone según la tabla 28-9, recordando que en los fusibles del AVR un bit a **0 está programado**:

```python
def fusible_bajo(ckdiv8, ckout, sut, cksel):
    """Byte bajo de fusibles del ATmega328P (tabla 28-9); cada campo, en bits programados = 0."""
    return (ckdiv8 << 7) | (ckout << 6) | (sut << 4) | cksel

fabrica = fusible_bajo(ckdiv8=0, ckout=1, sut=0b10, cksel=0b0010)   # RC de 8 MHz, dividido por 8
cristal = fusible_bajo(ckdiv8=1, ckout=1, sut=0b11, cksel=0b0111)   # cristal, oscilación completa
con_ckout = fusible_bajo(ckdiv8=1, ckout=0, sut=0b11, cksel=0b0111) # y el reloj sale por PB0
print(hex(fabrica), hex(cristal), hex(con_ckout))  # => 0x62 0xf7 0xb7
```

`0x62` es el valor de fábrica que debería leer el programador; `0xF7` selecciona el cristal con oscilación completa (CKSEL3…1 = 011, tabla 9-5) y el arranque más lento, el de «alimentación que sube despacio» (CKSEL0 = 1 y SUT = 11, tabla 9-6), que es el prudente cuando no sabes cómo sube tu fuente. Tras escribirlo, el consumo sube de un miliamperio a una decena (la estimación de antes). Si el cristal no oscila, el chip **deja de responder** al programador, porque ya no tiene reloj: es el fallo más temido de esta etapa, y por eso el cristal se revisa con la lupa antes.

¿Cómo comprobar que el cristal oscila a 16 MHz? La tentación es poner la sonda del osciloscopio en XTAL2, pero la sonda añade su capacidad (del orden de 10 pF en una sonda ×10, mira la tuya) a un condensador de 15 pF y a una carga de 12,5 pF: cambia la frecuencia y, con un cristal justo de ganancia, puede pararlo. Es mejor el fusible **CKOUT**, que según la sección 9.9 de la hoja de datos saca el reloj del sistema por la patilla PB0 (la 12 del TQFP-32): con `0xB7`, mides 16 MHz en una patilla de salida, sin tocar el oscilador. Después vuelves a `0xF7`.

### Etapa 5: el USB y el CH340C

Con el chip ya en su reloj, toca el cable USB. Quita antes la fuente de laboratorio (dos fuentes en paralelo en el mismo raíl pelean entre sí) o, mejor, conecta la placa al ordenador a través de un medidor USB de corriente, que hace de amperímetro en el cable. El consumo debe subir del orden de los 12 mA típicos del CH340C. En Linux, `lsusb` debe mostrar un dispositivo nuevo con el identificador `1a86:7523` de WCH, y el núcleo lo convierte en un puerto serie `/dev/ttyUSB0`; en otros sistemas, el administrador de dispositivos o el informe del sistema hacen lo mismo.

Si no aparece, hay que mirar el par USB y las resistencias de CC. Con un cable USB-C a USB-C, la fuente del ordenador anuncia su presencia con una resistencia de *pull-up* en CC (56 kΩ ± 20 % a 5 V para la potencia USB por defecto, según la nota de Infineon sobre las resistencias de terminación del USB-C; otras fuentes usan una fuente de corriente de 80 µA) y la placa responde con sus 5,1 kΩ a masa:

```python
print(round(5.0 * 5.1e3 / (56e3 + 5.1e3), 3), "V en CC")  # => 0.417 V en CC
print(round(80e-6 * 5.1e3, 3), "V con la fuente de 80 µA")  # => 0.408 V con la fuente de 80 µA
```

Unos 0,4 V en la patilla CC que esté conectada (la otra queda a 0 V: el conector solo une una de las dos según el sentido del enchufe). Si la placa no recibe VBUS con un cable C a C pero sí con uno de tipo A a C, que no negocia nada, las resistencias de CC son las sospechosas: faltan, tienen otro valor o no están soldadas.

### Etapa 6: el firmware de prueba

El primer programa no tiene que ser el de la aplicación, sino uno que pruebe la placa: hacer parpadear el LED una vez por segundo e imprimir un contador por el puerto serie. El LED, con sus 3 mA, se ve en la pantalla de la fuente o del medidor USB: el consumo sube y baja al ritmo del parpadeo. El puerto serie prueba a la vez el CH340C, las pistas TXD y RXD y la frecuencia del reloj, porque la velocidad de la UART sale de él. Y el auto-reset por DTR (capítulo 15) se prueba solo: al abrir el puerto, el programa debe reiniciarse y el contador volver a cero.

## Las medidas esperadas

| Medida | Esperado | De dónde sale |
|---|---|---|
| VBUS–GND y VCC–GND, placa desnuda | sin continuidad | diseño |
| VCC–GND, placa montada | sube mientras se cargan 11,4 µF; nunca se queda en ohmios | cálculo |
| Corriente con fusibles de fábrica (1 MHz) | del orden de 1 mA | estimación desde la tabla 29-8 |
| RESET en reposo | 5 V | 10 kΩ a VCC |
| Firma por ISP | `0x1E 0x95 0x0F` | hoja de datos, sección 28.3 |
| Byte bajo de fusibles de fábrica / para el cristal | `0x62` / `0xF7` | tablas 9-5, 9-6 y 28-9 |
| Corriente a 16 MHz, sin USB | del orden de 10 mA (hasta unos 18) | estimación desde la tabla 29-8 |
| Reloj en PB0 con CKOUT (`0xB7`) | 16 MHz | cristal |
| Aumento al conectar el USB | 12 mA típicos (hasta 30) | hoja del CH340 |
| CC con un cable C a C | unos 0,4 V en una, 0 V en la otra | 56 kΩ o 80 µA con 5,1 kΩ |
| Corriente total con el LED encendido | unos 25 mA (hasta 51) | suma de las hojas de datos |
| Pico de AVCC al encender, con la fuente a 100 mA | 5 V, sin pico | subida de 0,57 ms; simulación |

## En la mesa

Si has fabricado la placa del capítulo 16, este capítulo es su protocolo. Si no, haz lo mismo con la placa del ATmega328P de *Electrónica digital* en su protoboard: las etapas, los fusibles y el consumo son los mismos, aunque sin USB-C ni filtro LC. Necesitas la fuente de laboratorio con límite de corriente, el multímetro, el programador ISP y, para la última prueba, el osciloscopio.

1. Con la placa sin alimentar, mide la resistencia entre VCC y masa en el ISP y observa cómo sube. Repite con las puntas invertidas, en modo diodo.
2. Pon la fuente a 5 V y 100 mA **antes** de conectarla, conéctala al ISP y anota la corriente. Mide RESET.
3. Lee la firma y los fusibles con el programador (con SCK lento). Escribe `0xF7` en el byte bajo y anota la corriente nueva.
4. Escribe `0xB7`, mide la frecuencia en PB0 con el osciloscopio y vuelve a `0xF7`.
5. Desconecta la fuente y conecta el USB a través de un medidor USB. Anota la corriente y comprueba que el ordenador ve el CH340C.
6. En la placa del capítulo 16: con el osciloscopio en AVCC (punta de masa corta, a la masa del ADC), disparo único en flanco de subida a unos 5,5 V, desconecta y vuelve a conectar el cable USB varias veces. Anota el pico más alto.

Lo que debes ver: las corrientes de la tabla, con su margen; 16 MHz en PB0; y en AVCC, un pico que depende de tu puerto y tu cable, entre los 5,2 V de una subida lenta y los 6,1 V de un escalón casi ideal según la simulación. Si ves más, la rama de amortiguamiento no está montada o tiene otro valor.

## Avería

La placa pasa todas las etapas hasta la 6. El firmware de prueba, compilado con `F_CPU=16000000`, debería hacer parpadear el LED una vez por segundo e imprimir un contador a 9600 baudios. Mides:

- El LED cambia de estado cada 16 s, no cada medio segundo.
- El terminal serie, a 9600 baudios, muestra caracteres sin sentido; a 600 baudios, se lee el contador.
- La corriente de la placa con el LED apagado es de unos 13 mA, pocos miliamperios por encima del CH340C solo.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Todo va dieciséis veces más despacio de lo previsto: el programa cree que el reloj es de 16 MHz y en realidad es de 1 MHz. El LED, que tenía que cambiar cada 0,5 s, cambia cada 8 o 16 s según cómo esté escrito el retardo; la UART, cuyo divisor se calculó para 16 MHz, sale dieciséis veces más lenta:

```python
F_SUPUESTO, BAUD = 16_000_000, 9600
ubrr = round(F_SUPUESTO / (16 * BAUD)) - 1        # lo que calcula util/setbaud.h
print(ubrr)  # => 103
for f in (16e6, 1e6):
    print(int(f), "Hz ->", round(f / (16 * (ubrr + 1))), "baudios")
```

```text
16000000 Hz -> 9615 baudios
1000000 Hz -> 601 baudios
```

601 baudios, que el terminal a 600 lee sin problema (un 0,16 % de error). Y el consumo lo confirma: unos 13 mA son los 12 del CH340C y casi nada del ATmega, que a 16 MHz consumiría del orden de 10 mA más. El chip sigue con su reloj de fábrica: el RC interno de 8 MHz dividido por 8. Los fusibles no llegaron a escribirse (se escribió el byte alto en lugar del bajo, o el programador falló y nadie leyó el resultado), o se escribieron en otro chip.

La solución es leer los fusibles (`0x62` en el byte bajo confirma el diagnóstico) y escribir `0xF7`. La lección para la próxima placa: después de escribir un fusible, se vuelve a leer, y la etapa 4 no se da por buena hasta que la corriente sube a lo esperado.
</details>

## Resumen

- Una placa nueva se pone en marcha como un experimento: una cosa cada vez y sabiendo antes qué tiene que salir. Los fallos de montaje son los más frecuentes; los de diseño solo se ven cuando los otros están descartados.
- Antes de alimentar: continuidad en la placa desnuda (VBUS y VCC sin unión con masa), lupa para la orientación y los puentes, y la resistencia entre raíles, que en una placa sana **sube** mientras se cargan los condensadores (11,4 µF en la placa del ATmega).
- Un cortocircuito se localiza por la caída de tensión en el cobre: 0,49 mΩ por cuadro, cientos de microvoltios por cuadro con medio amperio.
- La fuente de laboratorio con límite de corriente convierte un cortocircuito en un milivatio inofensivo. El límite sale de las hojas de datos: unos 25 mA típicos y 51 mA como mucho en esta placa, así que 100 mA.
- Un filtro LC en AVCC responde al encendido como un circuito resonante: con un escalón de 1 µs, 9,6 V sin amortiguar y 6,1 V con la rama de 10 Ω y 1 µF; con una subida de 30 µs o más, sin pico. La fuente limitada sube VCC en medio milisegundo.
- El ATmega328P sale de fábrica a 1 MHz (RC interno y CKDIV8): el ISP tiene que ir por debajo de 250 kHz, y la firma `0x1E 0x95 0x0F` prueba media placa de una vez. El cristal se activa con el byte bajo `0xF7` y se comprueba por PB0 con CKOUT, no con la sonda en XTAL2.
- El USB se prueba con el consumo (12 mA típicos del CH340C), la enumeración (`1a86:7523`) y los 0,4 V de CC con un cable C a C.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Al medir la resistencia entre VCC y masa de una placa recién montada, el multímetro marca 0,8 Ω y no cambia. En su gemela, la lectura sube hasta salirse de escala. ¿Qué haces, en orden, antes de alimentarla?</summary>

0,8 Ω fijos son un cortocircuito (o algo que se le parece mucho: un condensador de tántalo al revés, un chip dañado). Lo primero, descartar lo trivial: que las puntas estén en VCC y masa y no en dos puntos de la misma red, comparando con la gemela en los mismos puntos.

Después, acotar: ¿estaba ya en la placa desnuda? Si revisaste la placa desnuda, no; el cortocircuito es del montaje. La lupa sobre los sitios probables: las patillas de VCC y GND del TQFP (la 3 con la 4, la 5 con la 6, que son vecinas a propósito, capítulo 15), las del USB-C, los condensadores de desacoplo.

Si la lupa no lo encuentra, la caída de tensión: la fuente limitada a 0,5 A y unos 0,5 V entre VCC y masa, y el multímetro en milivoltios midiendo entre el punto de inyección y distintos puntos de la red de VCC. La tensión baja hacia el cortocircuito y deja de bajar pasado él. Con 0,49 mΩ por cuadro, cada centímetro de pista de 0,5 mm son 20 cuadros y casi 5 mV con 0,5 A: se sigue sin dificultad. Cuando lo tengas acotado a un componente, levántalo: si la resistencia sube, era él.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres que el pico de AVCC al encender, con el escalón de 1 µs, quede por debajo de 5,3 V (VCC más 0,3 V). Prueba en la simulación la rama de amortiguamiento con 4,7 Ω y 4,7 µF. ¿Mejora? ¿Qué pierdes?</summary>

Basta con cambiar dos líneas de la primera simulación (`Rd b2 d2 4.7` y `Cd d2 0 4.7u`) y comparar:

```spice
AVCC al encender: rama de amortiguamiento de 4,7 ohmios y 4,7 uF
Vcc vcc 0 pwl(0 0 1u 5)
L2 vcc a2 10u
Rl2 a2 b2 0.2
C2 b2 e2 100n
Re2 e2 0 30m
Rd b2 d2 4.7
Cd d2 0 4.7u
.control
tran 10n 300u
meas tran pico max v(b2)
print pico  $ => 5,20 V
.endc
.end
```

Mejora mucho: de 6,11 a 5,20 V, por debajo del objetivo. La rama amortigua mejor porque su condensador, casi cincuenta veces mayor que el de 100 nF, hace que en la resonancia del filtro la rama sea prácticamente una resistencia de 4,7 Ω en paralelo con el condensador, del orden de la impedancia característica `√(L/C)` = 10 Ω del LC: la energía que la bobina entrega en el arranque se disipa en ella en lugar de rebotar.

Lo que pierdes es poco y conviene saberlo: un condensador de 4,7 µF ocupa más (o es un X5R pequeño que pierde capacidad con la tensión, capítulo 10, y amortigua algo menos de lo simulado), y en el arranque hay que cargar 3,7 µF más, que con la fuente limitada a 100 mA son 0,19 ms adicionales. A alta frecuencia el filtro atenúa lo mismo, porque allí manda el condensador de 100 nF. Compruébalo con el análisis en alterna del capítulo 20: el pico de la respuesta en frecuencia también baja.

Y una alternativa que no toca el filtro: asegurarse de que VCC no sube en un microsegundo. Con el condensador de entrada de 10 µF y la inductancia del cable, la subida real por USB es más lenta; se mide en la mesa.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el procedimiento de puesta en marcha que ha escrito un compañero para una placa con un ATmega328P y un regulador de 3,3 V alimentado desde 12 V. Dice: «Conectar 12 V, cargar el firmware por ISP a 1 MHz, comprobar que el LED parpadea». ¿Qué le falta?</summary>

Casi todo lo que protege la placa y lo que permite diagnosticar:

1. **Nada antes de alimentar**: ni la continuidad en la placa desnuda, ni la inspección, ni la resistencia entre raíles. En esta placa, la resistencia hay que medirla en los dos raíles, 12 V y 3,3 V, porque un cortocircuito en la salida del regulador lo calienta sin que se note en la entrada.
2. **Sin límite de corriente**: «conectar 12 V» sin decir con qué límite. La cuenta de consumo, con las hojas de datos del ATmega (a 3,3 V y su frecuencia), del regulador (su corriente de reposo) y de lo demás, da el límite.
3. **Todo a la vez**: la primera etapa debería ser solo el regulador, comprobando que su salida da 3,3 V y que el consumo es su corriente de reposo, antes de que el ATmega reciba nada.
4. **«ISP a 1 MHz» confunde dos cosas**: 1 MHz es el reloj de fábrica del chip; el SCK del programador tiene que ir por debajo de 250 kHz. Y no dice qué fusibles se escriben ni que se vuelvan a leer. Además, a 3,3 V, el ATmega328P no puede ir a 16 MHz (la hoja de datos da una frecuencia máxima que depende de la tensión): hay que comprobar qué cristal lleva la placa y si es compatible.
5. **«El LED parpadea» no basta**: hay que comprobar que parpadea **al ritmo previsto**, que es la prueba del reloj, y el puerto serie si lo hay.

Un buen procedimiento tiene en cada paso una medida y su valor esperado, como la tabla de este capítulo.
</details>
