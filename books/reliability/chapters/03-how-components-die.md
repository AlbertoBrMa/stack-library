# Cómo mueren los componentes

Los capítulos 1 y 2 trataron los fallos como sucesos con una probabilidad: cuántos, cuándo, con qué forma. Para diseñar algo que dure y para reparar algo que ha fallado hace falta lo contrario: saber **qué ha pasado dentro** de la pieza. Un electrolítico no «falla con β = 3»: pierde su electrolito por la goma del cierre, su ESR sube, el rizado lo calienta y eso acelera el secado. Una vez que conoces el mecanismo, sabes qué lo acelera (y puedes evitarlo al diseñar), qué síntoma da (y lo puedes buscar al reparar) y si avisa antes de morir o muere de golpe.

Este capítulo recorre los mecanismos que más averías explican en la electrónica de baja tensión: el **secado de los electrolíticos**, las **grietas de los cerámicos** por flexión de la placa, la **fatiga de las soldaduras**, la **electromigración** dentro de los chips, el **daño latente por descarga electrostática**, el **desgaste de los relés** y los **contactos** que se oxidan. Cada uno con su física, su síntoma en la mesa y una cifra de una hoja de datos o una nota de aplicación real. El papel del calor, la humedad y los ciclos térmicos en todos ellos, con sus ecuaciones, es el capítulo 4.

## Del mecanismo al síntoma

Antes de recorrerlos, una forma de ordenar lo que vas a ver. Cada fallo se puede describir en tres niveles, y confundirlos es la causa de muchos diagnósticos equivocados:

- **El esfuerzo** (*stress*): lo que empuja hacia el fallo. Temperatura, tensión, corriente, humedad, vibración, ciclos de encendido, flexión de la placa, descargas.
- **El mecanismo**: la física o la química que transforma el esfuerzo en daño. Evaporación, fatiga, difusión, corrosión, ruptura del dieléctrico.
- **El modo y el síntoma**: cómo se ve desde fuera. Un cortocircuito, un circuito abierto, un parámetro que deriva, un fallo intermitente.

Dos mecanismos distintos pueden dar el mismo síntoma (un abierto puede ser una soldadura agrietada o una pista quemada) y el mismo mecanismo da síntomas distintos según dónde ocurra (una grieta en un cerámico de desacoplo da un corto en la alimentación; en uno de un filtro, una deriva de frecuencia). Por eso al reparar se razona hacia atrás, del síntoma al mecanismo, como verás en la parte III. Y por eso conviene distinguir dos familias:

- **Sobreesfuerzo** (*overstress*): el esfuerzo supera de golpe lo que la pieza aguanta. Un diodo que recibe 50 A, un condensador al que se le aplica el doble de su tensión, una descarga de 8 kV. Falla en el acto, sin historia previa. Son los fallos aleatorios del fondo de la bañera, y se combaten con márgenes (capítulo 7) y protecciones (capítulo 8).
- **Desgaste** (*wear-out*): el esfuerzo está dentro de lo permitido, pero cada hora o cada ciclo deja un poco de daño que se acumula. Falla al cabo de un tiempo que se puede predecir estadísticamente. Es la parte derecha de la bañera, y se combate con componentes de más vida y esfuerzos más bajos.

![Diagrama de bloques en tres columnas, tituladas esfuerzo, mecanismo y síntoma, con siete filas; en cada fila, una flecha va del esfuerzo al mecanismo y otra del mecanismo al síntoma. Fila 1: temperatura y rizado, secado del electrolito, ESR alta y más rizado. Fila 2: flexión de la placa, grieta en el cerámico, corto o fuga en la alimentación. Fila 3: ciclos térmicos y vibración, fatiga de la soldadura, fallo intermitente con el calor o al tocar. Fila 4: densidad de corriente, electromigración, circuito abierto dentro del chip. Fila 5: descarga electrostática, daño del óxido o de la unión, fuga en una patilla o fallo semanas después. Fila 6: maniobras con carga, erosión de los contactos, contacto que no cierra, que se pega o que se calienta. Fila 7: humedad y micromovimientos, corrosión, fallo intermitente al tocar el conector.](figures/03-stress-mechanism-symptom.svg "Del esfuerzo al síntoma, pasando por el mecanismo: al diseñar se va de izquierda a derecha; al reparar, al revés")

## Electrolíticos: el electrolito que se va

Un condensador electrolítico de aluminio es una tira de aluminio con una capa finísima de óxido (el dieléctrico), enrollada con un papel empapado en un **electrolito líquido** que hace de segundo electrodo, y cerrada con un tapón de goma. El capítulo 4 de *Electrónica de potencia* contó su vida desde fuera: la hoja da unas horas a la temperatura máxima, y la vida se duplica por cada 10 °C menos. Aquí interesa lo que pasa dentro, porque explica tanto esa regla como sus excepciones.

**El mecanismo principal es la pérdida de electrolito.** El disolvente se difunde poco a poco a través del tapón de goma, más deprisa cuanto más caliente está. Con menos electrolito, el papel conduce peor: la **ESR sube**, y la superficie efectiva de la placa negativa baja: la **capacidad baja**. Un segundo mecanismo, más lento, es químico: el electrolito ataca el óxido y el condensador lo repara consumiendo electrolito y desprendiendo gas (por eso la **corriente de fuga** puede subir y la tapa se **abomba**: tiene unas muescas que se abren antes de que reviente).

La hoja de datos lo dice con precisión. La de la serie UHE de Nichicon, por ejemplo, da como **duración** (*endurance*) a 105 °C, con la tensión nominal y el rizado nominal aplicados, entre 6000 y 10 000 horas según el tamaño y la tensión: 6000 h para los de 6,3 y 10 V de 8 y 10 mm de diámetro, 7000 h para los de 16 a 100 V del mismo tamaño, y 8000 o 10 000 h a partir de 12,5 mm. Y define qué significa «fin de la vida»: que la capacidad haya cambiado **más de un ±25 %**, que el factor de pérdidas (tan δ) supere **el 200 %** del valor inicial especificado, o que la fuga supere su valor inicial. Es decir: **a las 7000 horas el condensador no está muerto, está fuera de especificación**. Seguirá funcionando un tiempo, peor, y el circuito decide cuándo deja de ser suficiente.

La extrapolación a otras temperaturas la dan los fabricantes en sus notas técnicas. La de Nippon Chemi-Con es especialmente honesta: la vida estimada es L = L₀·B^((T₀ − T)/10), con un factor de aceleración B que vale **aproximadamente 2 entre 60 °C y 95 °C**; avisa de que, en sentido estricto, la regla de la mitad por cada 10 °C no se cumple en todo el rango porque la relación verdadera es la de Arrhenius (capítulo 4); pide no usar en la cuenta temperaturas por debajo de 40 °C, y que, si el resultado pasa de 15 años, se tome como 15 años. Con la UHE de 470 µF y 25 V (UHE1E471MPD, 8 × 20 mm, 7000 h):

```python
import math

def vida_electrolitico(l0_h, t0_c, t_c, factor=2.0, t_min_c=40, tope_años=15):
    """Vida estimada según la fórmula de la nota de Chemi-Con, con sus límites."""
    t_c = max(t_c, t_min_c)
    horas = l0_h * factor ** ((t0_c - t_c) / 10)
    return min(horas, tope_años * 8766)

for t in (105, 85, 65, 45, 25):
    h = vida_electrolitico(7000, 105, t)
    print(f"{t:3d} °C: {h:7.0f} h = {h / 8766:4.1f} años")
print(round(vida_electrolitico(7000, 105, 65) / 8766, 1))  # => 12.8
```

```text
105 °C:    7000 h =  0.8 años
 85 °C:   28000 h =  3.2 años
 65 °C:  112000 h = 12.8 años
 45 °C:  131490 h = 15.0 años
 25 °C:  131490 h = 15.0 años
```

La temperatura de la cuenta es la **del condensador**, no la del aire: la de la caja del aparato más lo que se calienta él solo por el rizado, `P = I_rms²·ESR`. Y aquí está la trampa del mecanismo: **el fallo se realimenta**. Al secarse sube la ESR; con más ESR, el mismo rizado disipa más; con más temperatura, se seca más deprisa. Un condensador al borde del fin de su vida envejece más rápido que uno nuevo, y por eso muchos electrolíticos que llevan años bien «mueren» en pocas semanas.

**El síntoma** es el que corresponde a la función. En un filtro de salida, sube el rizado: la ESR multiplica directamente la corriente alterna que pasa por él. Una simulación con la UHE1E471MPD, cuya hoja da una impedancia máxima de 0,069 Ω a 100 kHz y 20 °C (que a esa frecuencia es casi toda ESR), recorrida por un rizado triangular de 1 A de pico a pico, como el de un buck: nuevo, al límite de la especificación (ESR doble y un 25 % menos de capacidad) y seco (ESR de 1,8 Ω y la mitad de capacidad, valores de un condensador muerto supuestos para el ejemplo):

```spice
Rizado de 1 A pico a pico a 100 kHz en un electrolitico nuevo, al limite y seco
* Tres fuentes de corriente iguales, triangulares, de -0,5 a +0,5 A
I1 0 a PULSE(-0.5 0.5 0 5u 5u 0 10u)
C1 a a1 470u
R1 a1 0 0.069
I2 0 b PULSE(-0.5 0.5 0 5u 5u 0 10u)
C2 b b1 352u
R2 b1 0 0.138
I3 0 c PULSE(-0.5 0.5 0 5u 5u 0 10u)
C3 c c1 235u
R3 c1 0 1.8
.control
tran 20n 2m 1.9m 20n
meas tran nuevo PP v(a) from=1.9m to=2m
meas tran limite PP v(b) from=1.9m to=2m
meas tran seco PP v(c) from=1.9m to=2m
print nuevo  $ => 68,9 mV
print limite  $ => 138 mV
print seco  $ => 1,8 V
.endc
.end
```

El rizado pasa de 69 mV a 138 mV en el límite de la especificación, y a 1,8 V cuando está seco: la contribución de la capacidad (ΔI/(8·f·C) = 2,7 mV para el nuevo) es despreciable frente a la de la ESR. Por eso **un capacímetro no detecta un electrolítico seco**: puede marcar el 80 % de su capacidad (dentro de tolerancia para muchos usos) mientras su ESR es veinte veces la original. El instrumento adecuado es un **medidor de ESR**, que mide a unos 100 kHz con una tensión tan pequeña que suele funcionar con el condensador soldado (capítulo 13). Los otros síntomas: la tapa abombada o con las muescas abiertas, restos marrones de electrolito en la base, y un aparato que falla más en verano o cuanto más tiempo lleva encendido.

![Gráfica de 30 microsegundos con la tensión alterna en bornes del condensador. Una curva fina azul, casi una onda triangular de 69 mV de pico a pico, es la del condensador nuevo. Una curva amarilla de 138 mV es la del condensador en el límite de su especificación. Una curva gruesa negra, triangular de 1,8 V de pico a pico, es la del condensador seco. Las tres tienen la misma forma triangular porque la ESR domina: la tensión sigue a la corriente.](figures/03-electrolytic-ripple.svg "El mismo rizado de corriente en tres estados del mismo condensador: la ESR manda")

!!! nota "Condensadores grandes: descárgalos antes de tocarlos"
    Un electrolítico de un aparato de baja tensión no es peligroso para ti, pero sí para tus herramientas y tus placas: un condensador de 1000 µF cargado a 24 V descargado con un destornillador hace una chispa que pica la punta y puede levantar una pista fina. Descárgalo con una resistencia (100 Ω y 1 W, unos segundos) antes de desoldarlo o de medirlo. Los condensadores del lado de red de una fuente, en cambio, sí son peligrosos y no se tocan: ese lado no se abre en este libro (capítulo 27 de *Electrónica de potencia*).

## Cerámicos: la grieta que no se ve

Un condensador cerámico multicapa (MLCC) es un bloque de cerámica con decenas o cientos de electrodos intercalados, unidos a dos terminales metálicos. La cerámica es dura y **frágil**: no se dobla, se rompe. Y como el MLCC está soldado rígidamente a la placa por sus dos extremos, cualquier flexión de la placa le llega entera.

**El mecanismo**: la placa se dobla después de soldar (al separar las placas de un panel, al atornillarla a una caja, al apoyarla en la cama de agujas de una prueba, al insertar un conector a presión) y la cerámica se agrieta. La grieta típica nace en el borde del terminal, en la cara de abajo, y sube en diagonal, unos 45°, hacia el interior. Si cruza electrodos de polaridad opuesta, crea un camino entre ellos.

**El síntoma es traicionero.** La nota técnica de Knowles sobre ensayos de flexión lo explica: una grieta mecánica, según su gravedad, puede no causar ningún fallo en la prueba final, y con el tiempo la humedad que entra en la grieta reduce la resistencia de aislamiento hasta romper el dieléctrico, y el condensador falla ya en el campo. Un MLCC agrietado puede pasar todas las pruebas de fábrica y convertirse meses después en un **cortocircuito** en una alimentación, a veces con la suficiente corriente para quemar la placa a su alrededor. Otras veces el síntoma es una **fuga** que varía con la humedad o con la presión de un dedo sobre la placa.

![Corte transversal de un condensador cerámico multicapa soldado sobre una placa que se dobla hacia abajo por los extremos. El condensador es un bloque rectangular con electrodos horizontales intercalados, unos unidos al terminal izquierdo y otros al derecho. Debajo de cada terminal hay un filete de soldadura que lo une a una almohadilla de la placa. Una flecha curva indica la flexión de la placa. Desde el borde del terminal izquierdo, en la cara inferior, nace una grieta que sube en diagonal unos 45 grados hacia el centro del bloque y cruza varios electrodos de las dos polaridades. Un rótulo indica que la grieta comunica electrodos opuestos y que la humedad que entra por ella crea fugas y, al final, un corto.](figures/03-mlcc-flex-crack.svg "La grieta por flexión nace en el borde del terminal y sube en diagonal: puede pasar la prueba final y fallar meses después")

¿Cuánta flexión aguantan? La misma nota de Knowles resume los requisitos de las normas: el ensayo de flexión de AEC-Q200 (método 005) pide como mínimo **2 mm** de flexión, y 3 mm para los cerámicos de clase I (C0G/NP0); la especificación QC 32100-A001:2007 pide 3 mm para la clase I, 2 mm para X7R con terminación flexible y solo **1 mm para X7R con terminación normal**. En sus propios ensayos (una placa de unos 100 × 40 × 1,6 mm doblada hasta que la capacidad cambia más de un 10 %), los de clase I fallaron de media hacia los 7 mm y los de clase II hacia los 4 mm. Un milímetro sobre 90 mm de luz es una flexión que no ves a simple vista y que una placa atornillada sobre un apoyo desigual alcanza con facilidad.

Las defensas son de diseño y de montaje:

- **Orientación y posición**: los MLCC grandes, lejos de los bordes de corte del panel, de los tornillos y de los conectores, y con su eje paralelo a la línea de doblado previsible (así la flexión estira los dos terminales por igual en lugar de tirar de uno respecto al otro).
- **Tamaño**: a igualdad de flexión, los encapsulados grandes (1206, 1812) sufren más que los pequeños, porque la distancia entre terminales es mayor.
- **Terminación flexible** (o «blanda»): una capa de resina conductora entre la cerámica y el metal del terminal que absorbe la deformación. Knowles garantiza 5 mm en las suyas; la nota de TDK sobre su versión explica la ventaja principal, que la grieta, si se produce, queda en la terminación y no cruza electrodos de polaridad opuesta, así que no hay corto.
- **Montaje**: separar paneles con herramienta, no a mano; apoyar la placa por debajo al atornillar o al insertar conectores.

Un aviso para no confundir: los cerámicos de clase II (X7R, X5R) pierden capacidad con la tensión continua y con el tiempo (se llama envejecimiento, y es una propiedad del material, no un fallo), como contó el capítulo 10 de *Diseño de placas*. Una medida de capacidad baja en un X7R no indica una grieta; una fuga o un corto, sí.

## Soldaduras: fatiga por ciclos

Una soldadura une materiales que se dilatan de forma distinta con la temperatura: el componente (cerámica, silicio en su encapsulado), la aleación de estaño y la placa de FR-4. Cada vez que el aparato se calienta y se enfría (encenderlo, apagarlo, el sol de la tarde, el motor de un coche), la soldadura se deforma un poco y vuelve. Esa deformación repetida es **fatiga**: aparecen microgrietas que crecen ciclo a ciclo hasta que la unión se rompe. Las soldaduras más castigadas son las de componentes grandes y rígidos (conectores, transformadores, bobinas pesadas, BGA grandes), las que soportan peso o vibración y las de componentes que se calientan mucho y se enfrían en cada ciclo de uso.

**El síntoma clásico es el fallo intermitente**: el aparato funciona en frío y falla al calentarse (la grieta se abre al dilatarse), o al revés, o falla al tocar la placa o golpear la caja. En las soldaduras de agujero pasante, la grieta se ve con lupa como un **anillo** oscuro alrededor de la patilla; en las de montaje superficial, a menudo hace falta una sección o rayos X. Los ensayos para encontrarla en la mesa (calentar con un secador, enfriar con espray, presionar con un palillo de plástico) están en el capítulo 13. Cuántos ciclos aguanta una soldadura según el salto de temperatura, con la ecuación de Coffin-Manson y su versión de Norris-Landzberg, es el capítulo 4.

## Electromigración: el viento de electrones

Dentro de un chip, las pistas de metal miden fracciones de micra y llevan densidades de corriente enormes: del orden de 10⁵ a 10⁶ A/cm², mil veces lo que admite una pista de una placa. A esas densidades, los electrones que chocan con los átomos del metal les transfieren el impulso suficiente para **arrastrarlos** poco a poco en el sentido de la corriente de electrones. Es la **electromigración**. Donde se van átomos se forman **huecos** (*voids*) que estrechan la pista hasta abrirla; donde se acumulan se forman **montículos** (*hillocks*) que pueden tocar la pista de al lado.

El modelo empírico clásico es la **ecuación de Black** (J. R. Black, 1969): el tiempo medio hasta el fallo es

MTTF = A · J^(−n) · exp(Ea / kT)

donde J es la densidad de corriente, n un exponente (Black obtuvo n = 2; en la práctica se ajusta entre 1 y 2 según el mecanismo dominante), Ea la energía de activación y k la constante de Boltzmann. La nota de Renesas sobre el cálculo de tasas de fallos (capítulo 2) da una tabla de energías de activación por mecanismo: **0,6 eV** para la electromigración en pistas de aluminio y **0,9 eV** en contactos y vías. Lo que importa al diseñador del chip, y a ti al leer su hoja, son los cocientes:

```python
K = 8.617e-5   # eV/K

def black_relativo(j_rel, t_c, t_ref_c, ea=0.6, n=2):
    """MTTF relativo a una referencia, al multiplicar J por j_rel y pasar de t_ref a t."""
    t, t_ref = t_c + 273.15, t_ref_c + 273.15
    return j_rel ** (-n) * math.exp(ea / K * (1 / t - 1 / t_ref))

print(round(black_relativo(2, 85, 85), 2))  # => 0.25
print(round(black_relativo(1, 105, 85), 2))  # => 0.36
print(round(black_relativo(1.5, 105, 85), 3))  # => 0.159
```

Doblar la densidad de corriente divide la vida por cuatro; subir 20 °C la unión, por 2,8; las dos cosas a la vez (un 50 % más de corriente y 20 °C más), por más de 6. Es una de las razones por las que las hojas de datos limitan la corriente por patilla y por puerto (el ATmega328P, por ejemplo, limita la suma de corrientes por grupos de patillas además de la corriente de cada una, capítulo 12 de *Electrónica digital*) y por las que los máximos absolutos no son un sitio para trabajar. Los tiempos de fallo por electromigración se suelen describir con una distribución **lognormal** (capítulo 2).

**El síntoma** es un circuito abierto o un corto dentro del chip, normalmente tras años de funcionamiento con mucha corriente y mucha temperatura: una salida que deja de funcionar, un chip que deja de arrancar. No se repara: se cambia el chip, y se revisa por qué trabajaba tan cargado.

## Descarga electrostática: el daño que espera

El capítulo 18 de *Diseño de placas* trató la descarga electrostática que llega a un aparato montado y cómo protegerlo. Aquí interesa lo que le pasa al **componente suelto o recién montado**, porque explica buena parte de la mortalidad infantil.

Los fabricantes clasifican la robustez de sus chips con el **modelo del cuerpo humano** (HBM, de la norma ANSI/ESDA/JEDEC JS-001): una persona cargada se representa como un condensador de 100 pF que se descarga a través de 1,5 kΩ sobre la patilla. Un chip con «HBM de 2 kV» aguanta, en ese ensayo, la descarga de un condensador cargado a 2 kV. Lo que eso supone para el silicio:

```python
C_HBM, R_HBM = 100e-12, 1500

def descarga_hbm(v):
    """Pico de corriente, constante de tiempo y energía de una descarga HBM."""
    return v / R_HBM, R_HBM * C_HBM, 0.5 * C_HBM * v**2

pico, tau, energia = descarga_hbm(2000)
print(round(pico, 2), "A;", round(tau * 1e9), "ns;", round(energia * 1e6), "µJ")  # => 1.33 A; 150 ns; 200 µJ
```

Más de un amperio durante unos cientos de nanosegundos, concentrado en una estructura de protección de unas micras. Doscientos microjulios no calientan un componente, pero sí funden un punto microscópico del silicio o perforan un óxido de puerta de unos nanómetros. Y tú puedes cargarte a varios kilovoltios caminando sobre una moqueta sin notar nada: por debajo de unos pocos kilovoltios la descarga ni se siente.

El daño tiene tres grados:

- **Catastrófico**: la patilla queda en corto, abierta o con una fuga enorme. Se detecta en la prueba final y no llega al cliente.
- **Latente**: el óxido o la unión quedan **debilitados** pero dentro de especificación. El chip pasa todas las pruebas; semanas o meses después, con el esfuerzo normal de funcionamiento, el punto débil termina de romperse. Es mortalidad infantil pura (β < 1, capítulo 2), y la más difícil de atribuir: nadie relaciona el fallo de hoy con la descarga del día del montaje.
- **Paramétrico**: la patilla funciona, pero con una fuga mayor o una tensión umbral desplazada. En una entrada de alta impedancia (un divisor de 1 MΩ hacia el ADC, un integrador, un amplificador de un sensor) eso es un error de medida.

**El síntoma** en la mesa: una patilla con más fuga que sus hermanas. Se ve comparando su curva tensión-corriente con la de la misma patilla en un chip bueno, con el trazador de curvas del capítulo 7 de *Electrónica analógica* o con la fuente y el multímetro (capítulo 15). Cuánto molesta una fuga en una entrada de alta impedancia es una cuenta sencilla: 1 µA de fuga en un divisor de 1 MΩ y 1 MΩ (500 kΩ de Thévenin) son 0,5 V de error. La defensa es el control de ESD en el montaje: pulsera y alfombrilla conectadas a tierra, bolsas antiestáticas, no tocar las patillas.

## Relés: contactos que se gastan

Un relé tiene dos vidas distintas, y su hoja de datos da las dos. La del relé de potencia G5LE de Omron (hoja K100-E1), por ejemplo:

- **Vida mecánica**: 10 000 000 de maniobras como mínimo, a 18 000 maniobras por hora, **sin carga**. Mide el desgaste de la mecánica: el muelle, el eje de la armadura.
- **Vida eléctrica**: 100 000 maniobras como mínimo, a 1800 por hora, **con la carga nominal** (para el modelo normal, 10 A a 120 V de alterna o 8 A a 30 V de continua, con carga resistiva). Mide el desgaste de los contactos.

Cien veces menos con carga que sin ella. **El mecanismo** es el arco: al abrir (y en menor medida al cerrar con rebotes) un contacto que lleva corriente, salta una chispa que funde y vaporiza un poco de metal de las superficies. Ciclo a ciclo, los contactos se erosionan, el material se transfiere de uno a otro (en continua, siempre en el mismo sentido), la resistencia de contacto sube y, al final, o el contacto deja de cerrar bien o los cráteres y picos se **sueldan** entre sí y el relé se queda cerrado. Con cargas inductivas (motores, solenoides, otras bobinas de relé) el arco es mucho peor, porque la bobina mantiene la corriente al abrir (capítulo 10 de *Electrónica de potencia*); la hoja da una curva de vida frente a corriente para cargas resistivas e inductivas, y la carga inductiva de la tabla del G5LE (cos φ = 0,4) es la mitad que la resistiva.

```python
def años_de_vida(maniobras, por_hora, horas_dia=24):
    return maniobras / (por_hora * horas_dia * 365.25)

# Un termostato que conmuta una resistencia cada 5 minutos, día y noche
print(round(años_de_vida(100_000, 12), 2), "años con la carga nominal")  # => 0.95 años con la carga nominal
print(round(años_de_vida(10_000_000, 12), 1), "años de vida mecánica")  # => 95.1 años de vida mecánica
```

Un relé que conmuta su carga nominal cada cinco minutos agota su vida eléctrica garantizada en menos de un año. Un **relé es un componente de desgaste** y el diseño tiene que contar sus maniobras: bajar la carga (la curva de la hoja da muchas más maniobras a la mitad de corriente), añadir un apagachispas o un diodo en la carga inductiva, o cambiarlo por un interruptor de estado sólido cuando conmuta mucho.

El extremo opuesto también falla: con **corrientes muy pequeñas** (señales, entradas lógicas) no hay arco que limpie las superficies, y una película de óxido o de suciedad puede impedir el contacto. Por eso las hojas dan una carga mínima; la del G5LE da como tasa de fallos de referencia (nivel P) 100 mA a 5 V de continua. Para conmutar señales de miliamperios se usan relés con contactos dorados.

**Los síntomas**: un relé que «castañetea» o que tarda en cerrar (bobina con poca tensión o un contacto sucio); un contacto con caída de tensión apreciable con carga (mídela: con 1 A, 100 mΩ, el máximo inicial de la hoja del G5LE, son 0,1 V; si mides un voltio, el contacto está gastado); una carga que no se apaga (contacto soldado). La bobina, en cambio, casi nunca falla sola, salvo por sobretensión o por un cable roto.

## Conectores y contactos: la corrosión por rozamiento

Un conector no se gasta solo con las inserciones (las hojas dan un número de ciclos de inserción, a menudo modesto: decenas para muchos conectores de placa). Se gasta también **sin moverlo**, por un mecanismo llamado **corrosión por rozamiento** (*fretting corrosion*): las vibraciones y los ciclos térmicos producen micromovimientos de unas micras entre las superficies del contacto. En contactos estañados, cada micromovimiento rompe la película de óxido de estaño y deja metal nuevo expuesto, que se oxida a su vez; los restos de óxido se acumulan en la zona de contacto y la resistencia sube, primero de forma intermitente y luego permanente. Los contactos dorados no se oxidan y lo sufren mucho menos (por eso un conector barato estañado y uno caro dorado parecen iguales en la tienda y no en el campo).

**El síntoma** es el más odiado del taller: el fallo intermitente que desaparece al tocar el conector, porque al moverlo se rompe la película de óxido y el contacto vuelve a cerrar... durante un tiempo. Cómo encontrarlos y cómo repararlos de verdad (no basta con sacar y meter) es el capítulo 22.

## En la mesa

Compara electrolíticos viejos con nuevos. Rescata cuatro o cinco electrolíticos de aparatos de baja tensión que hayas desmontado o retirado (placas de juguetes, adaptadores de baja tensión ya abiertos por otro, placas de pruebas viejas; nada del lado de red de una fuente) y compra dos o tres nuevos de valores parecidos. Descarga cada uno con una resistencia de 100 Ω antes de medirlo. Mide:

1. **La capacidad**, con la escala de capacidad del multímetro.
2. **La ESR**, con un medidor de ESR si tienes uno, o con el método del generador y el osciloscopio: el generador, con su salida de 50 Ω, da una onda cuadrada de 100 kHz y 2 V de pico a pico en vacío directamente sobre el condensador; el osciloscopio, en paralelo con el condensador. Lo que ves no es una cuadrada: es un **escalón** en cada flanco seguido de una rampa muy suave. El escalón es la ESR (forma un divisor con los 50 Ω del generador) y la rampa, la carga de la capacidad.

Lo que esperar, calculado para un condensador de 470 µF con la ESR de la UHE nueva y con una ESR diez veces mayor:

```python
def escalon_y_rampa(esr, c, v_pp=2.0, r_gen=50.0, f=100e3):
    """Escalón de tensión en cada flanco y subida de la rampa en medio periodo."""
    escalon = v_pp * esr / (r_gen + esr)
    corriente = v_pp / 2 / r_gen          # aproximadamente: el condensador casi no sube
    rampa = corriente * (1 / f / 2) / c
    return escalon, rampa

for esr in (0.069, 0.69):
    escalon, rampa = escalon_y_rampa(esr, 470e-6)
    print(f"ESR {esr} Ω: escalón de {escalon * 1e3:.1f} mV, rampa de {rampa * 1e3:.2f} mV")
print(round(escalon_y_rampa(0.69, 470e-6)[0] * 1e3, 1))  # => 27.2
```

```text
ESR 0.069 Ω: escalón de 2.8 mV, rampa de 0.21 mV
ESR 0.69 Ω: escalón de 27.2 mV, rampa de 0.21 mV
```

Unos pocos milivoltios de escalón en un condensador nuevo, decenas en uno degradado: en la escala de 10 mV por división se distinguen sin dificultad. La rampa casi no se ve: confirma que la capacidad no influye en esta medida, y que el escalón es la ESR. Mira la sonda: con 2,8 mV, una pinza de masa larga recoge más ruido que señal; usa el muelle de masa corto (capítulo 25 de *Diseño de placas*). Compara después con la tabla del fabricante, si encuentras la serie de cada condensador, y con los nuevos. Lo habitual es encontrar condensadores viejos con la capacidad dentro de tolerancia y la ESR varias veces la de un nuevo: el mismo resultado que la simulación.

## Avería

Una placa con un ATmega se alimenta de un adaptador homologado de 12 V a través de un pequeño módulo buck de 12 V a 5 V, montado en una caja junto a una tira de LED que calienta. Lleva cuatro años instalada. Desde hace unas semanas, se reinicia sola varias veces al día, sobre todo por la tarde. Al revisarla:

- La tensión de 5 V, con el multímetro: 5,02 V. Correcta.
- Con el osciloscopio en la salida del buck: un rizado triangular de unos 400 mV de pico a pico a la frecuencia de conmutación, con picos más altos cuando el ATmega enciende un relé.
- El electrolítico de salida del buck (470 µF, 10 V): la tapa ligeramente abombada. Desoldado, el capacímetro marca 388 µF; el medidor de ESR, 1,6 Ω. Uno nuevo de la misma serie marca 0,08 Ω.
- El registro de la causa del último reset en la EEPROM (capítulo 26 de *Electrónica digital*) dice *brown-out*.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El electrolítico de salida está **seco**: su capacidad está aún dentro de una tolerancia del −20 % (388 µF de 470), pero su ESR es veinte veces la de uno nuevo. El rizado de 400 mV es la ESR multiplicada por la corriente de rizado de la bobina del buck (unos 0,25 A de pico a pico bastan con 1,6 Ω), y el multímetro no lo ve porque mide la media. Cuando el relé arranca, el pico de corriente de su bobina se suma, la tensión baja por debajo del umbral del *brown-out* durante unos microsegundos y el ATmega se reinicia: lo confirma la causa del reset guardada.

El mecanismo encaja con todo lo demás: cuatro años junto a una tira de LED que calienta (la temperatura acelera el secado, capítulo 4), por la tarde más calor y más fallos, y la tapa abombada. La reparación es cambiar el condensador por uno de la misma capacidad y una serie de más vida (más horas a 105 °C y menos ESR), y alejar el módulo de la fuente de calor o ventilar la caja. Y la lección de medida: **ante un electrolítico sospechoso, mide la ESR, no la capacidad**, y mira el rizado con el osciloscopio, no la media con el multímetro.
</details>

## Resumen

- Distingue esfuerzo, mecanismo y síntoma; y sobreesfuerzo (falla de golpe) de desgaste (acumula daño).
- Electrolíticos: el electrolito se difunde por el tapón; sube la ESR, baja la capacidad, y el fallo se realimenta con el rizado. La UHE de Nichicon da 6000–10 000 h a 105 °C, con fin de vida en ±25 % de capacidad o el doble de tan δ. Mide la ESR, no la capacidad.
- MLCC: la cerámica es frágil y se agrieta si la placa se dobla; la grieta puede pasar la prueba y dar un corto meses después. Normas: 1 a 3 mm de flexión según el tipo. Defensas: posición, orientación, terminación flexible, montaje cuidadoso.
- Soldaduras: fatiga por ciclos térmicos; síntoma intermitente con la temperatura o al tocar.
- Electromigración: el viento de electrones mueve el metal; la ecuación de Black (J^−n, exp(Ea/kT)) dice que doblar la corriente divide la vida por cuatro.
- ESD: un HBM de 2 kV son 1,3 A durante 150 ns; el daño latente pasa las pruebas y falla después (mortalidad infantil); el paramétrico aparece como fuga.
- Relés: vida mecánica (10⁷ maniobras en el G5LE) y eléctrica con carga (10⁵): un relé es un componente de desgaste. Y necesitan una carga mínima para limpiar sus contactos.
- Conectores: la corrosión por rozamiento da fallos intermitentes que desaparecen al tocarlos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un electrolítico de 2000 h a 105 °C y otro de 10 000 h a 105 °C trabajan a 70 °C dentro de una caja. ¿Cuántos años dura cada uno según la fórmula de Chemi-Con? ¿Y si la caja sube a 80 °C en verano?</summary>

```python
for l0 in (2000, 10_000):
    print(l0, "h:", round(vida_electrolitico(l0, 105, 70) / 8766, 1), "y", round(vida_electrolitico(l0, 105, 80) / 8766, 1), "años")
print(round(vida_electrolitico(2000, 105, 70) / 8766, 1))  # => 2.6
```

```text
2000 h: 2.6 y 1.3 años
10000 h: 12.9 y 6.5 años
```

El de 2000 h dura 2,6 años a 70 °C y la mitad a 80 °C; el de 10 000 h, cinco veces más. La diferencia de precio entre las dos series es pequeña frente a una reparación: por eso en una fuente que tiene que durar se elige la serie de más vida. Y diez grados más de caja cuestan la mitad de la vida: la ventilación es parte del diseño. (Recuerda que la cuenta usa la temperatura **del condensador**, que con rizado está por encima de la del aire, y que la fórmula es una estimación, no una garantía.)
</details>

<details class="ej" markdown="1">
<summary>2. En la simulación del rizado, ¿qué parte del rizado del condensador nuevo se debe a la capacidad y qué parte a la ESR? Compruébalo con una cuenta.</summary>

Para una corriente triangular de ΔI de pico a pico, la capacidad aporta una tensión de pico a pico de ΔI/(8·f·C) (la integral de la triangular) y la ESR, ΔI·ESR, en fase con la corriente. Como están desfasadas (una sigue a la corriente y la otra a su integral), sus picos no coinciden y el total no es exactamente la suma, pero cuando una domina, se parece mucho a ella:

```python
dI, f = 1.0, 100e3
for c, esr in ((470e-6, 0.069), (235e-6, 1.8)):
    print(round(dI / (8 * f * c) * 1e3, 1), "mV por la capacidad,", round(dI * esr * 1e3), "mV por la ESR")
print(round(dI / (8 * f * 470e-6) * 1e3, 1))  # => 2.7
```

En el nuevo, 2,7 mV por la capacidad y 69 mV por la ESR: la simulación da 69 mV, prácticamente lo de la ESR sola: la parte de la capacidad está desfasada (es máxima cuando la de la ESR pasa por cero) y apenas cambia el pico a pico. En el seco, 5,3 mV frente a 1800: la capacidad no pinta nada. A 100 kHz, en un electrolítico, **el rizado es la ESR**.
</details>

<details class="ej" markdown="1">
<summary>3. Un cliente te devuelve diez placas con un MLCC de 1206 en corto, todos en la misma posición, junto al agujero de un tornillo de fijación. Las placas habían pasado la prueba final. ¿Qué ha pasado y qué cambiarías?</summary>

El patrón (siempre la misma posición, junto a un tornillo, placas que pasaron la prueba) señala una **grieta por flexión**: al atornillar la placa a la caja, la zona del tornillo se dobla y el condensador más cercano se agrieta. La grieta no daba corto en la prueba final; con los meses, la humedad entró por ella y el aislamiento cedió. Para confirmarlo, una sección del condensador mostraría la grieta diagonal desde el borde del terminal.

Cambios, de más barato a más caro: mover el condensador lejos del tornillo y orientarlo paralelo a la línea de flexión; poner un apoyo o un separador que reparta la fuerza al atornillar; usar un 0805 o un 0603 si la capacidad lo permite; o un MLCC con terminación flexible, que, si se agrieta, no da corto. Y revisar el proceso de montaje: el par de apriete de los tornillos y cómo se separan las placas del panel.
</details>
