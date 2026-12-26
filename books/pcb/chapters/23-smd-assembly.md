# Montaje y soldadura SMD

Las placas han llegado. Antes de que sean un circuito hay que poner cada componente en su sitio y unirlo al cobre con una aleación que se funde a unos doscientos grados, sin quemar la placa, sin estropear los componentes y sin dejar uniones que fallen a los tres meses. Con componentes de agujero pasante bastaba un soldador y paciencia; con montaje superficial (SMD) aparecen la pasta de soldadura, la plantilla, el horno de reflujo y una colección de fallos con nombre propio: puentes, lápidas, juntas frías, bolas de soldadura.

Este capítulo explica qué pasa en una unión soldada y por qué cada paso del proceso es como es: qué es la pasta y por qué la mitad de su volumen se va en el horno; cómo se dimensiona la plantilla con dos números de las guías de diseño; qué dice el perfil de reflujo, por qué tiene dos juegos de límites (los del componente y los de la pasta) y por qué un componente grande puede quedarse frío aunque el horno esté bien; cómo se suelda a mano con soldador y con aire caliente; y de dónde salen los fallos típicos, con una cuenta que explica por qué las lápidas son cosa de componentes pequeños. Las cifras de las aleaciones, de la pasta y de los perfiles salen de las hojas de datos de los fabricantes y de la norma J-STD-020, citadas en cada caso.

!!! nota "Seguridad"
    - **Humos.** Lo que se ve salir al soldar es, sobre todo, flux quemado. Según la autoridad británica de salud laboral (HSE), los humos del flux de colofonia son una de las causas más importantes de asma laboral en su país, y ese asma, una vez desarrollado, no tiene vuelta atrás. Suelda con un extractor o un ventilador que aleje el humo de tu cara, y no te inclines sobre la columna de humo.
    - **Plomo.** Si usas soldadura con plomo, el riesgo no es tanto respirarlo (a la temperatura de un soldador apenas se evapora) como tragarlo: lávate las manos al terminar y no comas ni bebas en la mesa de soldar.
    - **Temperatura.** La punta de un soldador está a varios cientos de grados y el aire de una estación de aire caliente sale a temperaturas parecidas. Deja siempre el soldador en su soporte, no toques una placa recién sacada del horno o de la placa calefactora, y aleja el alcohol isopropílico (inflamable) de la zona caliente.
    - **Nada de cocina.** Un horno o una placa calefactora que se haya usado para soldar no vuelve a usarse para comida.

## La soldadura por dentro

Soldar no es pegar. El estaño fundido **moja** el cobre (o el acabado del pad) y reacciona con él: en la frontera se forma una capa fina de **compuestos intermetálicos** de cobre y estaño, y es esa capa la que une el metal de la soldadura al del pad. Sin esa reacción, el estaño se queda encima como una gota sobre un cristal engrasado. Para que haya reacción, las dos superficies tienen que estar limpias de óxido, y de eso se encarga el **flux**: un ácido suave (en las pastas habituales, a base de resinas) que disuelve los óxidos al calentarse y protege el metal mientras la soldadura está líquida. Demasiado poco calor, y el flux no se activa o la soldadura no llega a mojar; demasiado tiempo en caliente, y la capa intermetálica crece más de la cuenta (Indium lo advierte en la hoja de datos de su pasta Indium5.1AT: un pico o un tiempo por encima del punto de fusión excesivos dan demasiado intermetálico y una unión menos fiable).

Dos aleaciones cubren casi todo lo que vas a encontrar:

| Aleación | Composición | Fusión | Fuente |
|---|---|---|---|
| SAC305 | 96,5 % Sn, 3,0 % Ag, 0,5 % Cu | 217 °C (sólido) a 220 °C (líquido) | Indium, hoja del Indalloy 256; AIM da 217–220 °C |
| Sn63Pb37 | 63 % Sn, 37 % Pb | 183 °C, eutéctica | AIM y Kester, en sus hojas de datos |

La Sn63Pb37 es **eutéctica**: pasa de sólido a líquido de golpe, a una sola temperatura, sin una zona pastosa intermedia en la que un movimiento de la pieza agriete la unión. La SAC305 tiene un intervalo de unos pocos grados, funde 34 °C más arriba y moja peor; a cambio, no lleva plomo, y la directiva RoHS de la Unión Europea restringe el plomo en los aparatos eléctricos y electrónicos que se venden (con excepciones). Para tus prototipos puedes usar cualquiera de las dos, pero no las mezcles en la misma unión, y ten en cuenta que todo lo que sigue sobre perfiles está escrito para la SAC305, que es lo que montan hoy los fabricantes.

Un detalle práctico que confunde al principio: una unión de SAC305 bien hecha suele quedar **mate y algo granulosa**, mientras que una de estaño-plomo queda brillante. El aspecto que en los libros antiguos delataba una unión fría es el normal en una sin plomo; lo que hay que mirar es la forma (un menisco cóncavo que sube por el terminal) y si la soldadura ha mojado el pad entero.

## La pasta de soldadura

La pasta es polvo de soldadura (esferas de unas decenas de micras) mezclado con flux, disolventes y espesantes, con la consistencia justa para imprimirse a través de una plantilla y quedarse en su sitio. La hoja de la Indium5.1AT da una carga de metal del **88,75 % en peso** con el polvo de tipo 3 y del 89 % con el de tipo 4. Parece casi todo metal, pero el metal es siete veces más denso que el flux, y en volumen la cuenta cambia:

```python
def densidad_aleacion(fracciones):
    """Densidad de una aleación por la regla de las mezclas (fracciones en peso, g/cm³)."""
    return 1 / sum(w / rho for w, rho in fracciones)


SAC305 = densidad_aleacion([(0.965, 7.29), (0.030, 10.49), (0.005, 8.96)])  # Sn, Ag, Cu
SN63PB37 = densidad_aleacion([(0.63, 7.29), (0.37, 11.34)])                 # Sn, Pb
print(round(SAC305, 2), round(SN63PB37, 2))  # => 7.36 8.4

RHO_FLUX = 1.0            # g/cm³: hipótesis, del orden de una resina con disolventes


def fraccion_volumen_metal(peso_metal, rho_metal, rho_flux=RHO_FLUX):
    v_metal = peso_metal / rho_metal
    return v_metal / (v_metal + (1 - peso_metal) / rho_flux)


print(round(fraccion_volumen_metal(0.8875, SAC305), 2))  # => 0.52
```

Las densidades de la aleación salen de las de los metales puros con la regla de las mezclas (una estimación, no un dato del fabricante), y la del flux es una hipótesis redonda; aun así, la conclusión es robusta: **la mitad del volumen de pasta es flux**, que se evapora o se queda como residuo. El depósito que imprimes se reduce a la mitad al fundirse, y por eso la plantilla se dimensiona con generosidad.

El tamaño del polvo se clasifica por **tipos** según la norma J-STD-005: según las guías de los fabricantes de plantillas, el tipo 3 tiene partículas de hasta 45 µm y el tipo 4, de hasta 38 µm. Un polvo más fino pasa por aberturas más pequeñas (paso fino) a cambio de oxidarse antes y costar más. Y la pasta caduca: Indium da seis meses en nevera por debajo de 10 °C, y pide sacarla al menos dos horas antes de usarla para que alcance la temperatura ambiente sin condensar humedad.

## La plantilla

La **plantilla** (*stencil*) es una lámina de acero inoxidable con una abertura por cada pad que lleva pasta. Se apoya sobre la placa, alineada con los fiduciales o a ojo, y una rasqueta arrastra la pasta por encima: la pasta llena las aberturas y, al levantar la plantilla, se queda sobre los pads. Las aberturas salen de la capa de pasta de la placa (`F.Paste` en KiCad, el Gerber `F_Paste.gtp` del capítulo 21), que por omisión copia la forma de cada pad SMD. En `led-demo`, que es toda de agujero pasante, esa capa sale vacía.

Que la pasta se quede en el pad o se vaya pegada a las paredes de la abertura depende de una competición entre dos superficies: el área del pad, que la sujeta, y el área de las paredes de la abertura, que la retienen. De ahí sale el número que manda en el diseño de una plantilla, la **relación de áreas** (*area ratio*), y otro más sencillo, la **relación de aspecto**:

- Relación de áreas = área de la abertura / área de sus paredes = `L·W / (2·(L + W)·t)`, con `t` el grueso de la plantilla.
- Relación de aspecto = lado menor de la abertura / grueso = `W/t`.

Las guías de diseño de plantillas (JLCPCB las resume a partir de IPC-7525) toman como punto de partida una relación de áreas de **0,66** o más y una relación de aspecto de **1,5** o más. Con los pads de las huellas de la biblioteca de KiCad 10 y tres gruesos de plantilla habituales:

```python
PADS = {                               # (largo, ancho) del pad en mm, huellas de KiCad 10
    "0402": (0.54, 0.64),              # R_0402_1005Metric
    "0201": (0.46, 0.40),              # R_0201_0603Metric
    "TQFP-32 0,8 mm": (1.475, 0.55),   # TQFP-32_7x7mm_P0.8mm
    "TQFP-32 0,5 mm": (1.475, 0.30),   # TQFP-32_5x5mm_P0.5mm
    "QFN-20 0,4 mm": (0.85, 0.20),     # QFN-20-1EP_3x3mm_P0.4mm
}


def relaciones(largo, ancho, t):
    return round(largo * ancho / (2 * (largo + ancho) * t), 2), round(min(largo, ancho) / t, 2)


def malas(t):
    return [nombre for nombre, (l, w) in PADS.items()
            if relaciones(l, w, t)[0] < 0.66 or relaciones(l, w, t)[1] < 1.5]


print(relaciones(*PADS["QFN-20 0,4 mm"], 0.12))  # => (0.67, 1.67)
print(malas(0.10), malas(0.12), malas(0.15))  # => [] [] ['QFN-20 0,4 mm']
print(relaciones(*PADS["QFN-20 0,4 mm"], 0.15))  # => (0.54, 1.33)
```

Con 0,10 o 0,12 mm todo cumple; el QFN de 0,4 mm de paso va justo con 0,12 mm (0,67) y no cumple con 0,15 mm. El grueso de la plantilla es uno para toda la placa, así que lo decide el componente más fino. Si en la misma placa hay un conector que pide mucha pasta y un QFN de paso fino, la salida es una plantilla escalonada (más fina en una zona) o reducir las aberturas del grande.

![Corte de una plantilla sobre un pad. La plantilla de acero, de grueso t, tiene una abertura de ancho W sobre un pad de cobre de la placa; la pasta llena la abertura. Abajo, la misma abertura vista desde arriba, de largo L y ancho W. Dos flechas señalan las fuerzas en juego: el área del pad, L por W, sujeta la pasta, y el área de las paredes, 2 por (L más W) por t, la retiene al levantar la plantilla. La relación de áreas es el cociente entre las dos y debe ser al menos 0,66; la relación de aspecto, W entre t, al menos 1,5.](figures/23-stencil.svg "La relación de áreas: el pad sujeta la pasta, las paredes de la abertura la retienen")

Dos ajustes habituales sobre la abertura «igual al pad», según la hoja de la Indium5.1AT: en los componentes discretos (resistencias y condensadores de chip), reducirla un 10–20 % (por ejemplo, con forma de «casa», con el pico hacia dentro) elimina casi del todo las bolitas de soldadura que aparecen a media altura del componente; en los de paso fino (0,5 mm y menos), reducir el área un 5–15 % disminuye los puentes. Y en una **almohadilla expuesta** (el pad térmico bajo un QFN, capítulo 19) no se abre una ventana entera: se divide en varias ventanas pequeñas que cubren solo una parte del pad (cuánta, lo dice la hoja de datos o la nota de montaje de cada chip; no lo generalizo aquí), para que el chip no flote sobre un charco de soldadura y para que los gases del flux tengan por dónde salir.

## Colocar los componentes

En una línea de montaje, la máquina de colocación (*pick and place*) lee el fichero de posiciones del capítulo 21, toma cada componente de su cinta con una boquilla de vacío, lo mira con una cámara para corregir su posición y lo deja sobre la pasta. A mano, con unas pinzas finas y una lupa o un microscopio, se hace lo mismo más despacio. En los dos casos la pasta, que es pegajosa, sujeta el componente hasta el horno.

No hace falta acertar a la décima de milímetro: al fundirse la soldadura, la **tensión superficial** tira de los terminales hacia el centro de sus pads, y un componente ligero que estaba algo torcido se endereza solo (el *autocentrado*). Es la misma fuerza que, mal repartida, levanta los componentes como lápidas: la sección de los fallos hace la cuenta.

Los chips en encapsulado de plástico traen otro cuidado: el plástico absorbe humedad del aire, y en el horno esa humedad se convierte en vapor de golpe y puede agrietar el encapsulado por dentro. Por eso los componentes sensibles vienen en bolsas estancas con desecante, con un **nivel de sensibilidad a la humedad** (MSL) en la etiqueta que dice cuánto tiempo pueden estar fuera de la bolsa antes de soldarlos; si se pasa, se hornean a baja temperatura antes del reflujo. La clasificación MSL es la otra mitad de la J-STD-020, la norma de la sección siguiente.

## El perfil de reflujo

En el horno de reflujo, la placa pasa por varias zonas calientes y sigue una curva de temperatura frente al tiempo, el **perfil**. Tiene cuatro tramos, y cada uno tiene su razón:

1. **Precalentamiento**: subida suave desde la temperatura ambiente. Si es demasiado rápida, los disolventes de la pasta hierven de golpe y salpican bolitas de soldadura, y la diferencia de temperatura entre componentes grandes y pequeños crece.
2. **Estabilización** (*soak*): un tramo más lento entre unos 150 y 200 °C, en el que el flux se activa y los componentes grandes alcanzan a los pequeños.
3. **Reflujo**: por encima del punto de fusión (217 °C para la SAC305), con un pico unos grados más arriba. El tiempo por encima de la fusión (TAL, *time above liquidus*) es el que deja mojar a la soldadura.
4. **Enfriamiento**: bajada rápida, que deja un grano fino en la soldadura (más resistente a la fatiga), pero no tanto que los cambios bruscos agrieten los componentes cerámicos.

Hay **dos juegos de límites**, y conviene no confundirlos:

- **Los del componente**, de la norma IPC/JEDEC J-STD-020. Es la prueba que pasa el componente para ser calificado: el fabricante del componente garantiza que soporta un perfil hasta su **temperatura de clasificación** `Tc`, y el que monta no debe pasarse de ella. Según la J-STD-020E (como la reproducen Mercury Systems y ams OSRAM, esta última citando la revisión F), para montaje sin plomo: subida de 3 °C/s como mucho; estabilización de 150 a 200 °C en 60–120 s; de 60 a 150 s por encima de 217 °C; no más de 30 s a menos de 5 °C de `Tc`; bajada de 6 °C/s como mucho; y no más de 8 minutos de 25 °C al pico. `Tc` depende del encapsulado: **260 °C** para los de menos de 1,6 mm de grueso, y baja hasta **245 °C** para los gruesos y voluminosos (más de 2,5 mm de grueso y más de 350 mm³, o entre 1,6 y 2,5 mm y más de 2000 mm³). Para estaño-plomo, la misma norma da 183 °C de fusión, estabilización de 100 a 150 °C y `Tc` de 235 o 220 °C.
- **Los de la pasta**, de su fabricante. Indium recomienda para la Indium5.1AT: subida en el precalentamiento de 0,5 a 2,5 °C/s (lo ideal, de 0,5 a 1); un pico de 12 a 50 °C por encima de la fusión (lo ideal, de 15 a 30); un TAL de 30 a 100 s (lo ideal, de 45 a 60); y un enfriamiento de 0,5 a 6 °C/s (lo ideal, de 2 a 6).

La ventana útil es la intersección. Con un componente grueso en la placa (un condensador electrolítico, un conector grande), el pico tiene que quedar por debajo de 245 °C por el componente y por encima de 217 + 12 = 229 °C por la pasta: dieciséis grados de margen para **toda** la placa. Un perfil sencillo, de los de «subida, meseta y pico», escrito como tramos rectos y comprobado contra los dos juegos de límites:

```python
PERFIL = [(0, 25), (120, 150), (210, 200), (250, 240), (270, 240), (300, 150), (340, 70)]  # (s, °C)


def temperatura(perfil, t):
    for (t0, a), (t1, b) in zip(perfil, perfil[1:]):
        if t0 <= t <= t1:
            return a + (b - a) * (t - t0) / (t1 - t0)
    return perfil[-1][1]


def muestrear(perfil, paso=0.5):
    return [(k * paso, temperatura(perfil, k * paso)) for k in range(int(perfil[-1][0] / paso) + 1)]


def metricas(curva, fusion=217.0, tc=245.0):
    paso = curva[1][0] - curva[0][0]
    t_pico, pico = max(curva, key=lambda p: p[1])
    k = int(5 / paso)                       # J-STD-020: pendientes medias en 5 s
    pendientes = [(curva[i + k][1] - curva[i][1]) / 5 for i in range(len(curva) - k)]
    return {
        "pico": round(pico, 1),
        "TAL": sum(paso for _, T in curva if T >= fusion),
        "estabilizacion": sum(paso for t, T in curva if 150 <= T <= 200 and t < t_pico),
        "subida": round(max(pendientes), 2),
        "bajada": round(-min(pendientes), 2),
        "cerca_de_tc": sum(paso for _, T in curva if T >= tc - 5),
        "hasta_pico": t_pico,
    }


placa = metricas(muestrear(PERFIL))
print(placa)  # => {'pico': 240.0, 'TAL': 51.0, 'estabilizacion': 90.5, 'subida': 1.04, 'bajada': 3.0, 'cerca_de_tc': 20.5, 'hasta_pico': 250.0}
```

Todo dentro: pico de 240 °C (23 °C sobre la fusión, en la zona ideal de Indium y por debajo de los 245 °C del componente más delicado), 51 s por encima de 217 °C, 90 s de estabilización, subida máxima de 1 °C/s, bajada de 3 °C/s, 20 s a menos de 5 °C de `Tc` (el límite es 30) y poco más de 4 minutos hasta el pico (el límite es 8). Las comprobaciones, escritas como una lista:

```python
def fuera_de_limites(m, tc=245.0):
    limites = [
        ("subida J-STD-020", m["subida"] <= 3), ("bajada J-STD-020", m["bajada"] <= 6),
        ("estabilización 60-120 s", 60 <= m["estabilizacion"] <= 120),
        ("TAL máx. J-STD-020", m["TAL"] <= 150),
        ("pico <= Tc", m["pico"] <= tc), ("30 s cerca de Tc", m["cerca_de_tc"] <= 30),
        ("8 min hasta el pico", m["hasta_pico"] <= 480),
        ("pico de la pasta", 217 + 12 <= m["pico"] <= 217 + 50),
        ("TAL de la pasta", 30 <= m["TAL"] <= 100),
    ]
    return [nombre for nombre, bien in limites if not bien]


print(fuera_de_limites(placa))  # => []
```

## La placa no está toda a la misma temperatura

El perfil se mide con un termopar pegado a la placa, pero un componente con mucha masa térmica (un inductor de potencia, un conector metálico, un condensador grande) se calienta más despacio que la placa que lo rodea. Un modelo de primer orden lo explica: el componente sigue a la placa con una constante de tiempo `τ`, la de su capacidad térmica por la resistencia térmica que lo une al aire caliente y a la placa. No tengo una cifra medida de `τ` para ningún componente concreto; tomo tres valores como **hipótesis** para ver la tendencia:

```python
def componente(curva, tau):
    """Temperatura de una pieza que sigue a la placa con constante de tiempo tau (s)."""
    paso, T, salida = curva[1][0] - curva[0][0], curva[0][1], []
    for t, T_placa in curva:
        salida.append((t, T))
        T += (T_placa - T) * paso / tau
    return salida


curva = muestrear(PERFIL)
for tau in (10, 20, 30):
    m = metricas(componente(curva, tau))
    print(tau, m["pico"], m["TAL"], fuera_de_limites(m))
```

```text
10 238.8 49.0 []
20 233.6 43.5 []
30 227.4 36.0 ['pico de la pasta']
```

Con 30 s de constante de tiempo, el componente grande llega a 227 °C: se funde la soldadura (supera los 217), pero queda por debajo del pico mínimo que pide la pasta y con poco tiempo para mojar. Es el origen de muchas **juntas frías** en componentes grandes: el horno está bien para la placa y mal para esa pieza. La solución no es subir el pico de toda la placa, que tiene el techo de los 245 °C, sino alargar la estabilización para que los grandes alcancen a los pequeños antes del pico, o un perfil más largo en el tramo de reflujo. Los fabricantes de hornos y de pastas miden el perfil con varios termopares, uno de ellos en el componente más pesado, precisamente por esto.

![Gráfica de temperatura frente al tiempo, de 0 a 340 s y de 0 a 280 °C. En azul, el perfil de la placa: sube de 25 a 150 °C en 120 s, más despacio hasta 200 °C a los 210 s, sube a 240 °C a los 250 s, se mantiene hasta los 270 s y baja a 70 °C a los 340 s. En línea discontinua, un componente con una constante de tiempo de 30 s, que va retrasado y solo llega a 227 °C. Líneas horizontales marcan la fusión de la SAC305 a 217 °C, el pico mínimo de la pasta a 229 °C y las temperaturas de clasificación de 245 °C y 260 °C de la J-STD-020; una franja sombreada entre 150 y 200 °C marca la zona de estabilización.](figures/23-reflow-profile.svg "El perfil de la placa y el de un componente lento, frente a los límites de la pasta y de la J-STD-020")

## Soldar a mano

Con un soldador de punta fina, flux en gel o en rotulador, hilo de soldadura fino, pinzas, malla desoldadora y una lupa, se sueldan sin horno todos los encapsulados con patillas visibles: chips de 0402 en adelante, SOIC, TQFP de 0,8 y de 0,5 mm de paso, SOT-23. Lo que no se puede soldar con soldador son los componentes con los terminales debajo (QFN con almohadilla expuesta, BGA): para esos hace falta aire caliente u horno.

La temperatura de la punta es mayor que la de fusión de la aleación, porque la punta tiene que dar calor a un pad que se lo lleva hacia el cobre de alrededor; un documento de seguridad de la Universidad de Cambridge habla de unos 380 °C para un soldador normal. Más temperatura no es mejor: el flux se quema antes de hacer su trabajo y la punta se oxida. Si un pad conectado a un plano no llega a fundir, es mejor una punta más gruesa (más masa, más calor almacenado) que más grados. Es el mismo problema que el de los alivios térmicos del capítulo 19, visto desde el soldador.

El método para un chip de dos terminales: estaña uno de los dos pads, sujeta el componente con las pinzas, funde ese estaño para fijar el primer terminal, suelda el otro y, por último, repasa el primero. Para un TQFP: alinea el chip con todas las patillas sobre sus pads (con la lupa, mirando las cuatro esquinas), suelda dos patillas de esquinas opuestas para fijarlo, vuelve a comprobar la alineación y suelda el resto. Con flux abundante, se puede **arrastrar** una gota de soldadura en la punta a lo largo de una fila de patillas: la tensión superficial reparte el estaño por cada patilla y lo retira de los huecos, porque el estaño moja el metal y no la máscara. Si queda un puente, flux y malla desoldadora: la malla absorbe el sobrante por capilaridad.

## Aire caliente y placa calefactora

Una **estación de aire caliente** sopla aire a temperatura controlada por una boquilla. Sirve para soldar y desoldar componentes con los terminales ocultos, y para quitar un componente entero calentando todos sus terminales a la vez. Con pasta en los pads y el componente encima, el aire funde la pasta y el componente se autocentra. Los riesgos son los de un horno sin control: calentar demasiado tiempo un punto, soplar componentes pequeños vecinos fuera de su sitio (empieza con poco caudal) y fundir lo que no debe (conectores de plástico); la cinta de poliimida protege lo que está cerca.

Una **placa calefactora** de reflujo calienta la placa desde abajo y sirve para placas pequeñas con componentes en una sola cara. Con un termopar sobre la placa y un controlador se puede seguir un perfil razonable; sin él, el perfil es «enciende y mira cuándo brilla la soldadura», que funciona en una placa pequeña pero no controla nada de lo de la sección anterior. Y el truco de combinar: precalentar la placa desde abajo y rematar con aire caliente por arriba reduce el tiempo que el aire tiene que calentar cada punto.

## Los fallos típicos

**Puentes.** Soldadura que une dos pads vecinos. Causas: demasiada pasta (plantilla gruesa o aberturas sin reducir en paso fino), la franja de máscara entre pads que ha desaparecido (capítulo 21), componente mal alineado o aplastado contra la pasta. Se ven con lupa, pero no siempre: un puente bajo un QFN solo lo encuentra el polímetro. Se quitan con flux y malla, o arrastrando la punta limpia entre las patillas.

**Lápidas** (*tombstoning*). Un componente de dos terminales que se queda de pie sobre uno de ellos, como una lápida. La causa es la misma tensión superficial que lo autocentra: si un extremo se funde antes que el otro, el menisco del extremo fundido abraza la cara exterior de su terminal y tira de ella hacia abajo y hacia fuera; el componente gira sobre ese extremo, y el otro, sujeto solo por la pegajosidad de una pasta que aún no ha fundido, se despega y sube. El componente acaba de pie sobre el extremo que fundió primero. Una cuenta de órdenes de magnitud muestra por qué es un fallo de componentes pequeños. Las medidas de largo y ancho salen del código de tamaño (0402 son 1,0 × 0,5 mm; 1206, 3,2 × 1,6 mm); el grueso y la densidad son **hipótesis** redondas, y la tensión superficial, la de una aleación de estaño y plata parecida, 0,43 N/m en aire según la base de datos de propiedades de soldaduras del NIST:

```python
GAMMA = 0.43          # N/m: Sn-3,5Ag en aire, base de datos del NIST
RHO = 4000.0          # kg/m³: hipótesis, del orden de la alúmina del cuerpo del chip
G = 9.81


def palanca(largo, ancho, grueso):
    """Momento de la tensión superficial frente al del peso, girando sobre el extremo fundido."""
    peso = RHO * largo * ancho * grueso * G
    momento_peso = peso * largo / 2
    momento_menisco = GAMMA * ancho * grueso   # fuerza en el borde del terminal, brazo ≈ grueso
    return momento_menisco / momento_peso


print(round(palanca(1.0e-3, 0.5e-3, 0.35e-3), 1))  # => 21.9
print(round(palanca(3.2e-3, 1.6e-3, 0.55e-3), 1))  # => 2.1
```

En un 0402, la tensión superficial de un solo menisco puede hacer un momento veinte veces mayor que el peso del componente; en un 1206, solo dos. El modelo es tosco (la fuerza real depende de la forma del menisco y del ángulo de mojado), pero el escalado no: el peso crece con el cubo del tamaño y la tensión superficial con el cuadrado, así que cuanto más pequeño el componente, más manda la tensión superficial y más importa que los dos extremos se fundan a la vez. Las causas prácticas son las que desequilibran los dos extremos: un pad conectado a un plano sin alivio térmico y el otro a una pista fina (uno tarda más en calentarse), pads de distinto tamaño, más pasta en un lado o una subida muy brusca justo al cruzar la fusión. Indium, en la hoja de su pasta, recomienda contra las lápidas una meseta corta, de 20 a 30 s, justo por debajo de la fusión, para que los dos extremos lleguen igualados.

**Juntas frías y falta de mojado.** La soldadura no ha mojado el pad o el terminal: queda una bola que no sube por el terminal, o una unión con aspecto de arena. Causas: poco calor (el componente lento de la sección anterior), flux agotado (pasta caducada o calentada demasiado tiempo antes de fundir), superficies oxidadas. Recuerda que en SAC305 mate no significa frío: la forma del menisco es lo que cuenta.

**Bolitas de soldadura.** Esferas sueltas junto a los componentes, a veces a media altura de los chips. Vienen de pasta que se ha salido del pad (exceso, mala impresión) o de disolventes que hierven en una subida demasiado rápida. Una bolita suelta puede moverse y hacer un corto más adelante.

**Huecos** (*voids*). Burbujas de gas atrapadas dentro de la unión, sobre todo bajo almohadillas expuestas grandes. Empeoran la conducción térmica (capítulo 19). Las ventanas divididas en la plantilla y un tiempo de reflujo suficiente ayudan; un porcentaje pequeño de huecos es normal y las normas de aceptación fijan cuánto se admite en cada tipo de unión.

![Dos dibujos en corte de un chip de dos terminales sobre sus pads. A la izquierda, montado bien: los dos extremos funden a la vez y los dos meniscos tiran por igual, hacia abajo y hacia fuera. A la derecha, una lápida: el extremo izquierdo ha fundido primero y su menisco tira de la cara exterior del terminal hacia abajo y hacia fuera; el componente gira sobre ese extremo y el derecho se levanta y se separa de su pad, donde la pasta aún sólida solo lo sujetaba por su pegajosidad. Una nota dice que el peso crece con el cubo del tamaño y la tensión superficial con el cuadrado, así que el desequilibrio manda más cuanto más pequeño es el chip.](figures/23-tombstone.svg "La lápida: un menisco tira antes que el otro y el chip se pone de pie sobre el extremo que fundió primero")

## En la mesa

Una práctica de soldadura a mano, con una placa de prácticas de componentes SMD (las hay baratas, con resistencias de 1206 a 0402, SOIC y TQFP) o, si no, una placa adaptadora de TQFP-32 de 0,8 mm de paso a tira de pines y unas cuantas resistencias de 0805 y 0603 sobre una placa perforada con islas cuadradas. Necesitas soldador de punta fina, flux, hilo de 0,5 mm o menos, malla, pinzas, lupa o microscopio, alcohol isopropílico, el extractor de humos de la nota de seguridad y un polímetro.

1. Suelda diez resistencias de 1 kΩ al 1 %: cuatro de 0805 y seis de 0603. Mide cada una sobre la placa.
2. Suelda un TQFP-32 (sirve uno estropeado o un ATmega328P-AU) en la placa adaptadora, con el método de las dos esquinas y arrastrando. Comprueba con el polímetro, en la escala de continuidad, que no hay ninguna patilla unida a sus vecinas. Provoca un puente a propósito y quítalo con flux y malla.
3. Si tienes pasta en jeringa y aire caliente, suelda un 0603 con pasta. ¿Cuánta pasta por pad? La misma que dejaría una plantilla de 0,12 mm sobre el pad de la huella `R_0603_1608Metric` (0,8 × 0,95 mm):

```python
volumen = 0.8 * 0.95 * 0.12                  # mm³ de pasta en un pad
diametro = (6 * volumen / 3.14159) ** (1 / 3)  # una gota esférica con ese volumen
print(round(volumen, 4), "mm³ y una gota de", round(diametro, 2), "mm")  # => 0.0912 mm³ y una gota de 0.56 mm
tolerancia = 0.01
print(round(1000 * (1 - tolerancia)), "a", round(1000 * (1 + tolerancia)), "Ω")  # => 990 a 1010 Ω
```

Una gota de algo más de medio milímetro por pad: menos de lo que parece. El error típico del principiante con jeringa es poner el triple y fabricar puentes y bolitas.

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Cada resistencia de 1 kΩ al 1 %, soldada | 990 a 1010 Ω | tolerancia, más unos mΩ de las puntas del polímetro |
| Continuidad entre patillas vecinas del TQFP | ninguna | si pita, hay un puente |
| Pasta por pad de 0603 con jeringa | una gota de unos 0,56 mm | volumen de una plantilla de 0,12 mm |
| Unión de SAC305 bien mojada | mate, con menisco cóncavo | aspecto normal sin plomo |

Una resistencia que mide de más o que «baila» al apretarla con las puntas tiene una unión que no ha mojado; una que mide de menos en la placa puede estar en paralelo con un puente o con restos de flux húmedo (límpialo con alcohol y deja secar antes de medir).

## Avería

Una placa con el ATmega328P-AU del capítulo 15, soldada a mano. El LED de PB5 no parpadea y el programador ISP no consigue leer la firma del chip (la lee como `0x000000`). Las medidas, con la placa sin alimentar:

- Entre VCC y GND: no hay corto (el polímetro marca un valor alto que va subiendo mientras se cargan los condensadores).
- Entre la patilla 17 (SCK, PB5) y la 18 (AVCC): 0,2 Ω.
- Entre la patilla 17 y el pin SCK del conector ISP: 0,1 Ω.
- Con la lupa, la fila de patillas de la derecha del TQFP se ve bien soldada; entre la 17 y la 18 hay un brillo continuo.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Un puente de soldadura entre las patillas 17 y 18. Las dos son vecinas en el lado derecho del TQFP-32 (capítulo 15), y 0,2 Ω entre dos patillas que no tienen nada que ver es un cortocircuito, no un camino por dentro del chip: entre una patilla de E/S y AVCC, el polímetro solo debería ver los diodos de protección (circuito abierto en la escala de resistencia, o una caída de diodo en un sentido en la escala de diodos).

El puente explica los dos síntomas a la vez. SCK es la patilla del reloj del ISP: atada a AVCC, que está unida a VCC a través del filtro de AVCC, queda clavada en alto, el programador no puede mover el reloj y lee ceros. Y PB5 es la patilla del LED: el firmware no puede bajarla, así que el LED no parpadea (si es que el programa llegó a grabarse alguna vez).

Se arregla con flux sobre las dos patillas y la malla desoldadora, o pasando la punta limpia con flux entre ellas. Después, la misma medida: entre la 17 y la 18 tiene que salir circuito abierto. Y, ya que hay un puente, conviene revisar con el polímetro todas las parejas de patillas vecinas: los puentes se hacen en tandas, cuando la punta llevaba demasiada soldadura. El capítulo 24 convierte estas comprobaciones en un procedimiento antes de encender una placa por primera vez.
</details>

## Resumen

- Soldar es mojar: el estaño fundido reacciona con el cobre y forma una capa intermetálica fina que une los dos metales. El flux limpia los óxidos para que esa reacción pueda ocurrir.
- La SAC305 funde entre 217 y 220 °C; la Sn63Pb37, eutéctica, a 183 °C. Una unión sin plomo bien hecha suele quedar mate: lo que se mira es la forma del menisco y el mojado.
- La pasta es polvo de soldadura y flux: un 88,75 % de metal en peso es, aproximadamente, la mitad en volumen. Caduca y se guarda en nevera.
- La plantilla se dimensiona con la relación de áreas (al menos 0,66) y la de aspecto (al menos 1,5). El componente más fino decide el grueso: un QFN de 0,4 mm de paso va justo con 0,12 mm y no cumple con 0,15.
- El perfil de reflujo tiene dos juegos de límites: los del componente (J-STD-020: `Tc` de 260 a 245 °C según el encapsulado, 3 °C/s de subida, 6 de bajada, 60–150 s sobre 217 °C) y los de la pasta (para la Indium5.1AT, pico de 229 a 267 °C, TAL de 30 a 100 s). La ventana útil es la intersección.
- Los componentes con mucha masa térmica van retrasados respecto a la placa y pueden quedarse sin llegar al pico que pide la pasta: juntas frías. Se arregla con una estabilización más larga, no con más pico.
- A mano: punta adecuada, flux abundante, fijar por una esquina y arrastrar; malla para los puentes. Aire caliente para los terminales ocultos.
- Las lápidas son cosa de componentes pequeños: la tensión superficial crece con el cuadrado del tamaño y el peso con el cubo. Se evitan igualando los dos extremos (pads y conexiones térmicas simétricas).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero rechaza unas placas sin plomo porque «todas las uniones están mates, como frías». ¿Qué le dirías y qué mirarías tú?</summary>

Que el aspecto mate y algo granuloso es el normal en la SAC305: la aleación solidifica con una superficie menos lisa que la del estaño-plomo eutéctico, que pasa de líquido a sólido de golpe y queda brillante. El criterio del brillo viene de la época del estaño-plomo y no sirve para las aleaciones sin plomo.

Lo que hay que mirar es si la soldadura ha **mojado**: un menisco cóncavo que sube por el terminal y se extiende por todo el pad, con un ángulo de contacto pequeño en los bordes. Una unión que no ha mojado se ve como una bola con el borde redondeado que no se une al pad, o deja el pad parcialmente al descubierto. Y, si hay dudas sobre una unión concreta, la medida eléctrica (una resistencia que mide bien y no cambia al presionar el componente) o una inspección con más aumentos. Las guías de inspección de montajes (la referencia del sector es IPC-A-610) enseñan ejemplos propios de uniones sin plomo precisamente por esto.
</details>

<details class="ej" markdown="1">
<summary>2. En una placa hay un QFN-20 de 0,4 mm de paso y un conector USB-C cuyas patillas de anclaje piden mucha pasta. El montador ofrece plantillas de 0,10, 0,12 y 0,15 mm. ¿Cuál eliges, y qué harías con el conector?</summary>

El QFN decide. Con las funciones de la sección de la plantilla:

```python
for t in (0.10, 0.12, 0.15):
    print(t, relaciones(*PADS["QFN-20 0,4 mm"], t))
```

```text
0.1 (0.81, 2.0)
0.12 (0.67, 1.67)
0.15 (0.54, 1.33)
```

Con 0,15 mm no se cumplen ni la relación de áreas ni la de aspecto: la pasta se quedaría pegada a las paredes y habría pads del QFN casi sin soldadura. Con 0,12 mm se cumple por los pelos (0,67 frente a 0,66), y cualquier reducción de la abertura (la que se suele hacer en paso fino contra los puentes) la dejaría por debajo. La elección prudente es **0,10 mm**, que deja margen (0,81).

El conector recibe así menos pasta de la que querría. Las salidas: agrandar sus aberturas más allá del pad (la pasta se recoge sobre el pad al fundirse), una plantilla escalonada con más grueso solo en la zona del conector, o reforzar a mano esas patillas con soldadura después del horno. Lo que no se hace es elegir la plantilla por el componente grande y sacrificar el pequeño.
</details>

<details class="ej" markdown="1">
<summary>3. En una placa montada en un taller, uno de cada veinte condensadores de desacoplo de 0402 aparece de pie. Todos tienen un pad unido a una pista de 0,25 mm y el otro unido al plano de masa sin alivio térmico. ¿Qué cambiarías en el diseño?</summary>

El desequilibrio térmico: el pad de la pista fina se calienta y funde antes, porque la pista apenas se lleva calor; el pad unido al plano tiene detrás una lámina de cobre que hace de disipador (capítulo 19) y tarda más. Durante esos segundos, el menisco del lado fundido tira solo, y la cuenta de la sección de fallos dice que en un 0402 ese momento puede ser decenas de veces el del peso del componente.

En el diseño, se igualan los dos extremos: el pad de masa se une al plano con un **alivio térmico** (dos o cuatro radios finos) en lugar de cobre macizo, o se une con una pista corta del mismo ancho que la del otro pad que baja a una vía cercana al plano. El capítulo 19 recomendaba cobre macizo en los pads que tienen que disipar; un condensador de desacoplo no disipa nada, así que aquí manda el montaje. Hay que vigilar que el alivio no añada inductancia de más al desacoplo (capítulo 10): con radios cortos y la vía cerca, la diferencia es pequeña frente a la de la propia vía.

En el proceso, la pasta y el perfil también ayudan (pads del mismo tamaño, la misma cantidad de pasta en los dos y una estabilización que iguale temperaturas antes de la fusión), pero el arreglo que se hace una vez y vale para todas las placas es el del diseño.
</details>
