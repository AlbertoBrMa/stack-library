# Figuras de los libros

Los diagramas de los capítulos (esquemas eléctricos, diagramas de bloques, tablas de bases de datos, colas, campos de bits, mapas de memoria, secuencias de mensajes…) son **SVG generados desde Python**, no arte ASCII. Esta guía explica cómo se escribe uno y cómo se sustituye un diagrama ASCII por una figura.

## En el capítulo

Una figura es una imagen de Markdown estándar, **sola en su párrafo**:

```markdown
![Texto alternativo que describe la figura con detalle](figures/08-divider.svg "Pie de figura")
```

- La ruta es siempre `figures/<nombre>.svg`, dentro del propio libro (`books/<libro>/figures/`). Nada de `..`, de subcarpetas ni de imágenes externas (`http…`): el build falla con un mensaje que empieza por el `.md`.
- El **pie** (entre comillas) es una frase corta que sale bajo la figura. Es opcional, pero conviene ponerlo.
- El **texto alternativo** es obligatorio y es lo que reciben la búsqueda y el botón *Preguntar* en lugar de la figura (`[Figura: <texto alternativo>]`): las etiquetas sueltas de dentro del SVG no llegan a la IA. Tiene que bastar para entender el diagrama sin verlo, como bastaba el ASCII:
  - qué tipo de diagrama es (esquema eléctrico, diagrama de bloques, tablas…);
  - todos los elementos con sus nombres y valores (R1, 470 Ω, patilla 14, `cliente_id`…);
  - cómo se conectan y en qué sentido (qué va a qué patilla, qué flecha apunta adónde, qué columna referencia a cuál);
  - lo que se lee en la figura y el texto no repite (orden de los campos y sus bits, posición de la cabeza y la cola…).

  Frases completas, sin «imagen de…». Mira los del piloto: `books/computer/chapters/01-what-is-a-computer.md`, `books/digital/chapters/21-spi.md`.

La web inserta el SVG en línea dentro de `<figure class="fig">`, con `role="img"` y `aria-label`, le quita el tamaño fijo para que escale con su `viewBox`, numera sus `id` para que no choquen dos figuras de la misma página y le aplica `src/styles/figures.css`.

## Nombres y ficheros

- `books/<libro>/figures/src/NN-nombre.py`: la fuente (se versiona).
- `books/<libro>/figures/NN-nombre.svg`: la figura generada (se versiona también: el build de la web no necesita Python).
- `NN` es el número del capítulo donde sale por primera vez; `nombre`, en inglés, en minúsculas y con guiones, como los capítulos (`01-von-neumann`, `21-hc595-spi`).
- El nombre tiene que ser **único en toda la biblioteca**, no solo en el libro: mypy comprueba todas las fuentes juntas. `build.py` avisa si se repite.

## Regenerar

```bash
.venv/bin/python tools/figures/build.py              # todos los libros
.venv/bin/python tools/figures/build.py computer os  # solo esos libros
.venv/bin/python tools/figures/build.py --check      # ¿coinciden los SVG con sus fuentes? (código 1 si no)
```

`tools/tests/test_figures_schem_build.py` ejecuta el `--check`, así que el CI falla si alguien cambia una fuente y olvida regenerar. Para revisar una figura fuera del navegador: `rsvg-convert -z 2 figura.svg -o /tmp/figura.png` (los colores salen con su valor de reserva, el del modo claro).

Cada fuente define una función `draw() -> str` que devuelve el SVG; el resto lo hace `build.py`. Pasa el linter y mypy como cualquier otro Python del repositorio.

El SVG se inserta tal cual en la página, así que la web solo acepta dibujo: los elementos y atributos de la lista blanca de `src/lib/markdown/svg-allowlist.ts` (formas, texto, marcadores, degradados, recortes), sin enlaces (`href`), `<use>`, `<image>`, `<style>`, animaciones, comentarios ni entidades en los atributos, y `url(…)` solo hacia ids de la propia figura. Si una figura necesita algo más, se amplía la lista allí, con su test.

## Estilo

Todo lo comparte `style.py`:

- **Colores**: solo las variables CSS de la página, con un valor de reserva: `INK` (líneas y texto), `MUTE` (detalles, índices, notas), `BG` (fondo de las cajas), `BLUE`/`BLUE_BG` (lo destacado), `YEL`/`YEL_BG` (lo que se distingue de lo destacado). Así la figura cambia sola en modo oscuro. Nunca un color fijo.
- **Tonos de caja**: `PLAIN` (normal), `ACCENT` (azul: lo principal), `WARM` (amarillo: lo secundario o «el otro lado»), `MUTED` (gris: lo que no importa ahora), `SOLID`.
- **Letra**: la de la página (el SVG no fija la fuente: la pone el CSS); 14 px el texto normal y 12 px los detalles, nunca menos. Monoespaciada (`TextStyle(mono=True)`) para lo que es código: nombres de registros, columnas, variables, valores.
- **Tamaño**: las coordenadas son píxeles a tamaño real. La columna de texto mide unos **700 px**: diseña para un ancho de 300 a 680 px. La web nunca agranda una figura y solo la reduce hasta el 80 %; si en un móvil (unos 330 px de columna) no cabe a ese tamaño, sale con scroll horizontal dentro de su caja. Si una figura tiene dos vistas, mejor una encima de otra que al lado (mira `ring_buffer(stacked=True)`).
- Grosor de línea 1,5 px, esquinas redondeadas de 6 px en las cajas, flechas con punta rellena.

## Qué herramienta para cada figura

| Figura | Módulo | Ejemplo |
|---|---|---|
| Esquema eléctrico, chip con patillas | `schem` + `schemdraw.elements` | `books/circuits/figures/src/08-divider.py`, `books/digital/figures/src/21-hc595-spi.py` |
| Puertas lógicas, cronograma, diagrama de flujo | `schem` + `schemdraw.logic`, `schemdraw.logic.TimingDiagram`, `schemdraw.flow` | — |
| Diagrama de bloques (CPU, capas, arquitectura) | `blocks.BlockDiagram` | `books/computer/figures/src/01-von-neumann.py` |
| Campos de bits: registros, instrucciones, cabeceras | `bitfields.bitfield` | `books/computer/figures/src/08-t16-format.py` |
| Búfer circular, cola, pila | `queues.ring_buffer`, `queues.fifo`, `queues.stack` | `books/digital/figures/src/20-ring-buffer.py` |
| Tablas y relaciones de una base de datos | `er.er_diagram` | `books/sqlalchemy-pydantic/figures/src/17-many-to-many.py` |
| Mapa de memoria | `memmap.memory_map` | — |
| Secuencia de mensajes (cliente/servidor, TCP) | `sequence.sequence` | — |
| Gráfica con ejes (lineales o logarítmicos), espectro | `plot_axes.Plot` (`frame`, `curve`, `function`, `stems`) y `plot_axes.ticks`/`decades`/`db` | `books/pcb/figures/src/10-capacitor-impedance.py` |
| Bode, Nyquist, polos y ceros en los planos s y z | `sig_laplace`, `sig_discrete` (las marcas y los ejes de los dos planos, en `sig_marks`) | `books/signals/figures/src/08-pole-modes.py`, `books/signals/figures/src/13-pole-map.py` |
| Respuesta de la planta térmica con su PID | `sig_plants.thermal_run`/`thermal_loop`, `sig_plants.Pid` | `books/signals/figures/src/20-windup.py`, `books/signals/figures/src/24-windup.py` |

### Módulos de *Fiabilidad y reparación*

- `rel_stats`: papel de Weibull (`WeibullPaper` con `frame`, `point`, `hollow`, `line`), `weibull_y`, `weibull_cdf`, `weibull_hazard`, `percent_label`; `bars` (histograma entre bordes dados; también lo usa `rel_design.histogram`) y `steps` (curva en escalera); datos y ajustes: `censored_sample`, `johnson_ranks`, `weibull_mle` (lanza `NoFailuresError`/`NonPositiveTimeError`), `rank_regression`.
- `rel_design`: `bin_counts` y `histogram` (clases iguales), y piezas de árbol de fallos: `gate` (AND/OR), `event`, `basic_event`, `connect`.
- `rel_diag`: `decision` (rombo de un diagrama de flujo), `marked_board` con `Mark` y `Window` (placa de KiCad con puntos de medida y leyenda), firmas V-I de trazador de curvas: elementos `resistor`, `diode`, `open_circuit`, `parallel`, y `solve_dut`, `static_signature`, `capacitor_signature`; `caption` para títulos de viñeta.
- `rel_families`: `diagnosis_ladder` con `Rung` (escalera de preguntas y conclusiones), `ladder_height`, `box_height`.
- `rel_repair`: `procedure` con `Step` y `Loop` (pasos con notas y flechas de vuelta), `range_bars` con `Span` (intervalos sobre un eje lineal o logarítmico) y sus `*_height`.
- `rel_cell`: el modelo de celda del capítulo 23 de *Electrónica de potencia*: `SOC`, `OCV`, `ocv(química, soc)` y `Cell` (`step(corriente, dt)` devuelve la tensión en bornes). Un test compara la tabla con la del capítulo.
- `fit`: `check_fits(textos, ancho, tamaño)` (lanza `TextTooWideError`), `box_height(líneas, pad_y)` para cajas de `BlockDiagram` y `PAD_X`.

### Módulos de *Estructuras de datos y algoritmos*

- `dsa`: `array_row` (fila de casillas con índices, tonos por posición y punteros con nombre), árboles con `Node` (un hijo `None` conserva el lado), `tree_layout`, `tree_size` y `draw_tree`, y grafos con `Edge` (peso, sentido, `bend`) y `draw_graph`; `node_circle` para un nodo suelto, `label` para rótulos, y los estilos y constantes comunes (`HEADER_STYLE`, `HIGHLIGHT`, `FAINT`, `Cell`).
- `dsa_linear`: listas enlazadas simples y dobles, con centinela o sin él (`linked_list`, `list_node`), tablas hash con encadenamiento (`chained_table`) y `part_label`.
- `dsa_sort`: pasos sucesivos de un array (`array_steps` con `Step`, `steps_height`) y llaves sobre un tramo (`span`).
- `dsa_trees`: árboles multicamino con varias claves por nodo, para 2-3-4 y B+tree (`KeyNode`, `multiway_layout`, `multiway_size`, `draw_multiway`), `subtree` (triángulo de un subárbol) y `view_title`.
- `dsa_graphs`: cuadrículas con rótulos para laberintos y A* (`cell_grid`, `cell_center`).
- `dsa_tech`: tablas de programación dinámica (`dp_table`), el grafo de edición de Myers (`edit_graph`, `myers_levels`, `frontier`, `myers_path`) y `skip_list`.

### Módulos de *Máquinas eléctricas y accionamientos*

- `geometry`: `direction` (vector unitario de un ángulo), `polar` (punto a una distancia y un ángulo, con el ángulo matemático y el eje y del SVG hacia abajo) y `rotated` (punto de unos ejes girados: a lo largo y de través).
- `arrows`: `labelled_arrow` (flecha con el rótulo donde se le diga; no dibuja las de menos de 1 px) y `axis_arrow` (eje o vector desde un centro con un ángulo, con `back` y sin punta si hace falta), con su aspecto en `Look` y `Anchor`.
- `phasor`: diagramas fasoriales con `Phasor` (fasores encadenados con `tail`; rótulo junto a la punta, con `label_angle`, o desplazado del punto medio, con `label_at`), `PhasorFrame`, `to_px`, `draw_phasors`, `angle_arc` y `reference_axis`.
- `mach_magnetic`: núcleo en U con armadura (`UCore`, `draw_core`), bobina en corte (`coil`), `flux_path`, `gap_mark`, `force_arrow`, `turn_lines` (rayas de espiras en coordenadas de la bobina), los tonos `CORE` y `COIL`, y el modelo `Electromagnet` de los capítulos 3 y 5. Un test lo compara con los números de los capítulos.
- `mach_transformer`: núcleo de dos o tres columnas (`core`, que devuelve los centros; lanza `CoreLegsError`) y `winding`.
- `mach_induction`: el motor de inducción de referencia (`InductionMotor`, única fuente del modelo, con `at_frequency` para tensión y frecuencia variables; lanza `SlipError` con s = 0), `vector_diagram` con `Arrow` y `tip`, `radial_coil` y `slip_ticks`.
- `mach_sync`: corte de una máquina de reluctancia conmutada (`salient_section` con `Section`).
- `mach_drives`: `torque` y `torque_curve` (delegan en `InductionMotor`), `vector`, `axes_pair`, `hexagon` y `svpwm_duties`.
- `mach_foc`: `adder` (el `summer_body` de `sig_control` con «+» y dos signos), `axis`, `space_vector` y el PMSM de referencia (`Pmsm`, `PmsmState` inmutable y `pmsm_step`, que devuelve el estado nuevo).

### Módulos de *Sistemas eléctricos de potencia*

Los `grid_*` solo dibujan; los cálculos que necesitan las figuras están en los `grid_model*`, que son la única fuente de los datos de las redes del libro (si cambia un dato en un capítulo, se cambia aquí y se regeneran las figuras).

- `grid_oneline`: símbolos de esquema unifilar, todos en vertical salvo el transformador, que también va en horizontal: `bus`, `generator`, `transformer` (y `transformer_length`), `breaker`, `load`, `grid` (red exterior), `inverter`, `feeder`, `terminal` (rótulo arriba, abajo o a la derecha), `ground` y `fault_mark`.
- `grid_lines`: elementos de circuito por fase: `series`, `shunt` y `pi_section` (con `PiLabels`).
- `grid_basics`: la red de referencia dibujada con sus zonas de tensión (`reference_network`) y patrones de matrices dispersas (`matrix_pattern`, `pattern_from_edges`).
- `grid_flow`: la red de referencia con flujos, líneas abiertas y resaltados (`reference_network`), `grouped_bars` y `legend`.
- `grid_faults`: redes de secuencia (`sequence_network`), `impedance`, `voltage_source` y `wire`.
- `grid_protection`: `relay` y `tc_plot` (curvas tiempo-corriente en escala logarítmica).
- `grid_stability`: `traces`, `marker`, `sample` y `shade_between` (lanza `EmptySpanError`).
- `grid_renewables`: el alimentador de media tensión (`reference_feeder`, con `pv_extra` y `capacitor_extra`), `capacitor_bank` y `shade`.
- `grid_model`: frecuencias (50 Hz y los 60 Hz del caso de 9 nudos), bases, la línea de 220 kV (`abcd`, `LINE_ZC`, `line_pu`), el transformador elevador y la topología de la red de referencia (`REF_LINES`, `REF_UNITS`, `REF_LOADS`, `line_label`).
- `grid_model_flow`: el flujo de cargas del capítulo 11 (`ybus`, `solve`, `newton`, `pv_curve`).
- `grid_model_feeder`: el alimentador de 20 kV (`feeder_flow`, que devuelve `FeederFlow`).
- `grid_model_nine`: la red de 9 nudos de Anderson y Fouad (`kron`, `nine_bus_swing`, `nine_bus_stable`).
- `grid_model_relays`: curvas IEC 60255-151 (`IecCurve`, `iec_time`) y los relés R0, R1 y R2 del alimentador (`Relay`).

### Módulos de *Instalaciones eléctricas y protecciones*

Como en *Sistemas*, los `inst_*` solo dibujan y los `inst_model_*` son la única fuente de los datos del libro (la red de BT, la vivienda, el local, la tierra, el CT). Los unifilares reutilizan `grid_oneline` (rótulos, `bus`, `transformer`, `ground`) y las gráficas tiempo-corriente, `grid_protection.tc_plot`.

- `inst_symbols`: aparamenta de BT en vertical, que entra por `(x, y)` y devuelve la salida: `switch`, `breaker`, `rcd`, `fuse`, `meter`, `surge_protector`, `ct_ring`, `open_contact`, `junction` y `bond` (puente de tierra discontinuo).
- `inst_loads`: receptores y aparamenta de motores (`motor`, `contactor`, `thermal_relay`, `drive`, `capacitor`, `reactor`, `current_transformer`).
- `inst_cables`: cortes de cables (`insulated_core`, `sheathed_cable`, `core_centres`) y barras de márgenes (`margin_bars`, `limit_line`).
- `inst_earth`: esquemas TT, TN e IT (`earthing_scheme`), terreno, electrodos y elevación de potencial (`soil`, `electrode`, `rise`, `zone`, `span`).
- `inst_protection`: bandas de disparo (`band`, `breaker_edges`), puntos de fusibles (`fuse_points`) y cadenas de protecciones (`chain`).
- `inst_renewables`: paneles, batería, punto de recarga, sensor de corriente y la cabecera de la vivienda (`service_entrance`, que devuelve `Entrance`, y `house_panel`).
- `inst_plot`: rellenos de gráfica con opacidad (`fill_area`, `level_band`).
- Modelos: `inst_model_common` (400/230 V, `U0_SC` = 400/√3 de IEC 60909, factores c), `inst_model_supply` (CT, red de BT y bucle hasta la CPM), `inst_model_house` (circuitos de la vivienda: `HOUSE_CIRCUITS` con las secciones de la ITC-BT-25 y `DESIGNED_CIRCUITS` con C7 a 4 mm²), `inst_model_cables` y `inst_model_cable_heat` (cables, Iz, caída, cortocircuito adiabático), `inst_model_faults` (cortocircuitos de la vivienda y del local), `inst_model_earth` y `inst_model_electrodes` (cuerpo, diferenciales, tierras), `inst_model_protection` (curvas B/C/D, gG, varistores), `inst_model_neutral` (neutro cortado), `inst_model_loads` (motor y LED), `inst_model_renewables`, `inst_model_ev` (control piloto y gestión dinámica) y `inst_model_substation` (CT de cliente).

### Módulos de *Electromagnetismo y ondas*

Como en *Sistemas*, los `em_*` dibujan y los `em_model_*` son la única fuente de los números del libro (si cambia un dato en un capítulo, se cambia aquí y se regeneran las figuras). Las constantes físicas salen siempre de `em_model_constants` y el coaxial de referencia, de `em_model_coax`: ninguna fuente los reescribe.

- `em_fields`: campos en el plano (`Vec`, `VectorField`, `ScalarField`): rejillas de flechas (`arrow_grid`), isolíneas por cuadrados en marcha (`Grid`, `contour`, `join`, `draw_contour`), líneas de campo con RK4 de paso fijo (`field_line`, `draw_line`), cargas (`charge`, `tag`) y `current_mark` (corriente que entra o sale del papel, que también usa `mach_magnetic`).
- `em_vectors`: perspectiva caballera para vectores y coordenadas (`Oblique`, `Vec3`, `axes3`, `arrow3`, `arc_arrow`, `path3`, `circle_points`, `label3`).
- `em_electro`: líneas de campo sembradas alrededor de las cargas (`Seeds`, `Tracing`, `seeded_lines`, `draw_seeded`) con sus condiciones de parada (`outside`, `near`, `either`).
- `em_laplace`: equipotenciales de una solución en rejilla (`equipotentials`), plano a masa (`ground_plane`) y nodos (`node`).
- `em_magneto`: líneas de B cerradas y bobinados en corte (`Section`, `full_line`, `closed_line`, `draw_lines`, `winding`, `axis`).
- `em_induction`: símbolos de circuito para dibujar con el campo alrededor (`resistor`, `capacitor`, `coil`, `meter`, `wire`, `label`) y rejillas de marcas de un campo perpendicular (`field_marks`). El condensador lleva su tamaño en `Plates`: `CIRCUIT_PLATES` en los esquemas de campo y `NETWORK_PLATES` en las redes de los capítulos 10 y 11.
- `em_waves`: frecuencias con prefijo (`frequency_label`, `frequency_ticks`).
- `em_radiation`: diagramas de radiación polares (`PolarFrame`, `Pattern`, `normalized`).
- Modelos: `em_model_constants` (c, e y k_B exactas, μ0, ε0 de CODATA 2022, η0 y k), `em_model_coax` (el Belden 8240: datos de la hoja, hipótesis del libro y valores calculados, cada grupo con su nombre), `em_model_electro` (cargas puntuales y la hoja conductora del capítulo 7), `em_model_laplace` y `em_model_laplace_net` (relajación en la caja, la microstrip y la pista en L; las figuras fijan el número de pasadas con `sweeps` para que el corte por tolerancia no dependa de la libm), `em_model_magneto` (espiras, Helmholtz, solenoides, el coaxial con corriente), `em_model_induction` (la transferencia inalámbrica de los capítulos 16 a 19), `em_model_waves` y `em_model_waves_coax` (ondas en materiales, guías, pérdidas del coaxial y carta de Smith), `em_model_radiation` (el dipolo con corriente senoidal), `em_model_radiation_fdtd` (el FDTD del capítulo 25) y `em_model_radiation_mom` (el método de los momentos del capítulo 28).
- `linalg`: `solve` (eliminación de Gauss con pivote parcial, real o compleja; lanza `SingularMatrixError`), común con `grid_model_flow` y las placas del capítulo 8. Las operaciones con listas de *Álgebra lineal* (`dot`, `norm`, `unit`, `mat_vec`, `mat_mat`, `transpose`, y los tipos `Vector` y `Matrix`) también están aquí, añadidas sin tocar `solve`.

### Módulos de *Cálculo*

Como en *Sistemas*, los `calc_*` dibujan y los modelos son la única fuente de los números del libro: el RC de referencia, en `calc_model_rc`; la celda de juguete, la senoidal de la red y kT/q, en `calc_func_model`; la placa, el cuenco y el reparto de corriente, en `calc_multi_model`; el ajuste del capítulo 26, en `calc_vector_fit`. Si cambia un dato en un capítulo, se cambia allí y se regeneran las figuras; un rótulo con una cifra que sale de un modelo se formatea a partir de él (`decimal`, `calc_labels.grouped`), nunca se escribe a mano. Las constantes físicas salen de `em_model_constants`.

- `plot_axes.spaced` y `plot_axes.sample`: abscisas y puntos (x, f(x)) en tramos iguales (lanzan `SampleError` sin un tramo o con a ≥ b). Todas las figuras muestrean con ellas.
- `calc_common`: puntos marcados (`dot`, `dot_px`, `dots`), rectas recortadas al rango vertical (`straight`, `through`; `EmptySegmentError`), curvas cortadas donde se salen (`visible_runs`, `clipped`; una asíntota se muestrea rama a rama), áreas bajo una curva (`shade_under`, con `inst_plot.fill_area`), arcos en coordenadas de los datos (`arc_points`) y `decade_points`, abscisas logarítmicas sin la libm para las figuras de ruido de redondeo.
- `calc_labels`: marcas en potencias de diez (`pow10_label`, `power_ticks`; 10⁰ es «1»), números con punto de millares (`grouped`) y la leyenda de curvas (`legend`).
- `calc_func`: ejes por el origen (`origin_axes`, `AxisNames`), `guides` y `title`.
- `calc_integ`: trozos de sumas de Riemann y de reglas numéricas (`pieces`, `height`, `extreme`; `UnknownRuleError`, `OddPiecesError`). `calc_apply_adaptive`: los integradores adaptativos del capítulo 16.
- `calc_series`: sumas parciales, polinomios de Taylor y la cota de Lagrange. `calc_series_complex`: el plano complejo (`ComplexPlane`, un `Plot` con la misma escala en los dos ejes).
- `calc_multi`: superficies y prismas en perspectiva (`View`, `Scene`, `draw_scene`, `surface`, `prism`). `calc_vector`: flechas de giro (`loop_arrow`), curvas paramétricas y polilíneas; `calc_vector_ode`: el método de Euler.

### Módulos de *Álgebra lineal*

Como en *Cálculo*, los `la_*` dibujan y los `la_*_model` son la única fuente de los números del libro: si cambia un dato en un capítulo, se cambia en su modelo y se regeneran las figuras; un rótulo con una cifra que sale de un modelo se formatea a partir de él (`la_matrix.entry`, `pair_text`, `la_sys.short`), nunca se escribe a mano. Las cuentas con listas son las de `linalg` (ninguna fuente ni modelo escribe otro producto escalar o matricial) y lo que pasa por la libm (senos, cosenos, exponenciales, `random.gauss`) se redondea en el propio modelo, para que las figuras no dependan del último bit.

- `la_plane`: `VectorPlane`, un plano con la misma escala en los dos ejes que habla en pares (x, y): ejes con otros nombres (`axes(names=...)`), flechas, rótulos, rectas recortadas a la parte visible y la imagen por una matriz de 2 por 2 de la rejilla, el cuadrado y la circunferencia unidad. También las cuentas de 2 por 2 (`apply`, `compose`, `project`) y lo que comparte con `la_vec`: `clip_to_window`, `integer_ticks` y `rounded_arc` (arcos redondeados a `DIGITS`).
- `la_vec`: `FramedPlane`, un `VectorPlane` con una ventana que no es simétrica (solo cambia la parte visible); marcas de ángulo recto, arcos de ángulo y la letra F transformada (`shape_image`, `shape_outline`).
- `la_space`: flechas encadenadas (`chain`), un vector como suma de pasos a lo largo de una base.
- `la_matrix`: matrices escritas con corchetes, resaltados por celda, filas y columnas (`matrix`, `row_marks`, `column_marks`, `operator`) y el formato de los números (`entry`, `entries`, `pair_text`).
- `la_sys`: la matriz ampliada, los patrones de no nulos y los números exactos redondeados (`short`, `short_rows`); `la_sys_sparse`, la eliminación simbólica (relleno y grado mínimo).
- `la_logplot`: ejes lineales en el exponente, con los logaritmos redondeados a `DIGITS` y las marcas de `calc_labels.pow10_label` (`exponent`, `log_points`, `log_series`, `series_line`, `decade_ticks`, `rate_line`). Todas las gráficas logarítmicas del libro van con él.
- `la_eig`: el bucle de un nodo sobre sí mismo para los diagramas de estados (`self_loop`). `la_svd_image`: imágenes en grises con rectángulos.
- Modelos: `la_sys_model` (el puente de referencia y Hilbert, con `Fraction`; su `Matrix` es de `Fraction`, no la de `linalg`; `bridge_conductances` la da en `float`), `la_space_model` (la Pt100 y los ajustes), `la_eig_model` (la matriz de referencia, la cadena LC, la forma cuadrática y la hessiana de la placa, que sale de `calc_multi_model.temperature_hessian`), `la_eig_qr_model` (el QR sobre la G del puente), `la_eig_iir_model` (el resonador), `la_eig_markov_model` (las cadenas de Markov, su reparto estacionario y PageRank), `la_svd_model` (la imagen de referencia y la SVD por Jacobi), `la_svd_pca_model` (los sensores del capítulo 21), `la_svd_rlc_model` (el RLC del capítulo 23) y `la_svd_iter_model` (la caja de Laplace del capítulo 24).

### Módulos de *Ecuaciones diferenciales*

La misma regla: los `ode_*` dibujan o integran y los `ode_*_model` guardan los números. Los sistemas compartidos por varios capítulos (RLC, planta térmica, péndulo con y sin rozamiento, Van der Pol, Lorenz, Lotka-Volterra, SIR y SEIR, Robertson) están solo en `ode_model_ref`; el RC sale de `calc_model_rc`. Todo lo que pasa por la libm se redondea con `ode_plot.steady` antes de dibujarse, y lo caótico se integra solo con sumas y productos (`poly_sin`, `poly_exp`) para que salga igual bit a bit en cualquier máquina.

- `ode_plot`: lo común. `rk4_step` y `rk4` (sistemas con tuplas), `axpy` y `combine` (las combinaciones de etapas de cualquier tabla de Butcher), `bisect`, `steady`, trayectorias recortadas en los dos ejes con flecha (`window_runs`, `trajectory`), campos de pendientes y de direcciones (`slope_field`, `direction_field`) y puntos de equilibrio (`equilibrium`).
- `ode_first`, `ode_first_rk`: línea de fases y estabilidad; tablas de Butcher de paso fijo (Euler, Heun, punto medio, RK4 por `rk4_step`, 3/8).
- `ode_osc_model`, `ode_osc_ident`: segundo orden normalizado (libre, escalón, impulso, frecuencia, `rlc_labels`), conformador ZV, retardo, el electrolítico; la función de Green variable y la identificación con una MLS.
- `ode_phase`, `ode_phase_model`: retratos de fase (órbitas, jacobiano numérico, separatrices, rectas propias) y los sistemas de la parte III.
- `ode_num_rk` (Fehlberg y Dormand-Prince, `EmbeddedTableau`), `ode_num_stiff` (regiones de estabilidad), `ode_num_symplectic`, `ode_num_chaos`, `ode_num_bdf` (el BDF de paso variable del capítulo 19) y `ode_num_plot` (aspas y pasos en escala logarítmica, sobre `la_logplot`).
- `ode_pde_numeric` (FTCS, Thomas, método θ), `ode_pde_plot`, y los modelos `ode_pde_model` (la aleta y la cuerda), `ode_pde_bvp_model` (disparo y pozo cuántico) y `ode_pde_board_model` (la placa del capítulo 24, con gradiente conjugado y `steady_state`).

### Módulos de *Probabilidad y procesos aleatorios*

Los `prob_*_model` (y `prob_basic_rng`, `prob_est_sim`, `prob_limit_mc`, `prob_limit_clt`) guardan los números y los sorteos; los `*_plot`, el dibujo. Todo lo aleatorio sale de `prob_plot.rng()` (`random.Random(2026)`) u otra semilla fija, y los sorteos se guardan crudos: lo que se redondea con `steady` es lo dibujado (`scatter`, `indexed`, `density_heights`) y lo que pasa por la libm. Las constantes compartidas se importan, no se copian: el divisor de `prob_limit_model`, el motor de `sig_realworld`, el AR(1) de `prob_proc_model` y el servicio de `prob_est_queue_model` (`MEAN_SERVICE`). Las nubes de puntos van en un solo `<path>` con `svg.Canvas.dots` (un subtrazo de longitud cero por punto, extremos redondeados), unos 15 B por punto en vez de 100.

- `prob_plot`: lo común. `rng`, densidades (`density`, `normal_pdf`, `normal_cdf`, `pmf`), histogramas normalizados (`density_heights`, `density_histogram`), `ecdf`, `scatter`, `indexed` (los puntos k, x[k] de una serie) y `vline`.
- `prob_basic_model` (binomial, Poisson, hipergeométrica, geométrica, `cumulative`) y `prob_basic_rng` (LCG, RANDU, PCG32, Box-Muller del proyecto 6).
- `prob_limit_model` (sensores, divisor, cadenas, el armario), `prob_limit_clt` (distancias de Kolmogórov exactas), `prob_limit_mc` (Halton, antitéticas, frontera de fallo del proyecto 11) y `prob_limit_plot` (Irwin-Hall).
- `prob_stat_model`, `prob_stat_ci_model` (t de Student, Wald, Wilson, bootstrap), `prob_stat_test_model` (potencia y *peeking*; usa `binomialvariate`, cuya secuencia la biblioteca no garantiza entre versiones: comprobado en 3.14 y 3.15), `prob_stat_reg_model` (la Pt100 y su covarianza) y `prob_stat_bayes_model` (beta, Metropolis).
- `prob_proc_model` (blanco, AR(1), paseos, rosa, Allan, Ornstein-Uhlenbeck), `prob_proc_spectrum` (FFT, periodograma, Welch; `ShortSeriesError`) y `prob_proc_plot` (ejes log-log, `thinned`, `collinear_free` para quitar vértices de tramos rectos, `side_histogram`, `bands`).
- `prob_est_queue_model` (M/M/1 por la recursión de Lindley; el simulador por eventos de `prob_est_sim` sortea en otro orden y da otra muestra, así que cada figura usa la de su capítulo), `prob_est_wiener_model`, `prob_est_kalman_model` (sobre `sig_realworld.Motor`) y `prob_est_pendulum_model` (el EKF).

Si ninguno encaja, dibuja con `svg.Canvas` (rectángulos, líneas, flechas, texto) usando los mismos colores y tamaños; si el patrón se va a repetir, añade un módulo nuevo con sus tests en `tools/tests/` (≤ 250 líneas, tipado).

### schemdraw

```python
"""Capítulo 8: el divisor de tensión."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceV().up().length(d.unit * 2).label("V")
        ...
    return schem.to_svg(d)
```

- Abre siempre el dibujo con `schem.drawing()` (estilo común: letra de 14, línea de 1,5, sin fondo) y devuélvelo con `schem.to_svg(d)`, que cambia los colores por las variables CSS, quita la fuente fija y acorta los números.
- Para colorear, usa las constantes de `schem` (`schem.BLUE_LINE`, `schem.GRAY`, `schem.BLUE_FILL`…), que son nombres de color que `to_svg` sabe traducir. Otro color se quedaría fijo.
- La línea `# mypy: disable-error-code="no-untyped-call"` hace falta en todas las fuentes con schemdraw. Pon la dirección antes de `.at(...)` (`elm.Line().right(1).at(p)`, no al revés): `.at()` devuelve un `Element` genérico y mypy no deja pasarle la longitud.
- `elm.Ground().theta(0)` y `elm.Vdd().theta(0)`: sin el `theta(0)` heredan la dirección del último elemento y salen girados.
- En `elm.Ic`, las patillas de los lados izquierdo y derecho se colocan **de abajo arriba** en el orden de la lista; pasa `plblsize=12` para que los números de patilla no bajen de 12 px. Los nombres de patilla de las hojas de datos, tal cual; las activas a nivel bajo, con `invert=True`.
- Valores con su unidad y espacio (`470 Ω`, `100 nF`, `+5 V`), con coma decimal (`3,3 V`).

## Cuándo un diagrama ASCII se queda como texto

Solo se convierten los **dibujos**: circuitos, cajas y flechas, tablas relacionadas, colas, bits, memoria, mensajes en el tiempo. Se quedan en su bloque ```` ```text ````:

- salidas de programas y herramientas (`strace`, `EXPLAIN`, `ip addr`, `tcpdump`, la consola de un ejemplo);
- tablas de verdad, tablas de valores y trazas paso a paso (mejor como tabla de Markdown si caben);
- árboles de directorios y de llamadas, listados de ensamblador, volcados hexadecimales;
- fórmulas y cuentas alineadas.

En la duda: si cambiar una línea de sitio cambia el significado (porque es una conexión o una posición), es un diagrama; si es texto que se lee de arriba abajo, se queda como texto.

## Al convertir un capítulo

1. Escribe la fuente en `books/<libro>/figures/src/` y regenera con `build.py <libro>`.
2. Sustituye el bloque ```` ```text ```` por la figura, con su texto alternativo y su pie. El resto del capítulo no se toca (si una frase anunciaba el diagrama con dos puntos, sigue valiendo).
3. Revísala en la web (`npm run build` y `npx astro preview`) en escritorio y en un móvil de 360 px, en modo claro y oscuro: que nada se solape, que el texto se lea y que no queden colores fijos.
4. `ruff`, `mypy` y `pytest` en verde, y el comprobador de ejemplos del capítulo si tiene código.
