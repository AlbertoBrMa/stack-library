# El centro de transformación de cliente

Hasta aquí, la instalación empezaba en la caja general de protección: lo que hay antes era de la distribuidora. Un supermercado, una nave o un hospital que piden varios cientos de kilovatios no caben en una línea de baja tensión de 250 A (capítulo 3), y se conectan directamente a la red de 20 kV con un **centro de transformación de cliente** (o de abonado): el transformador, las celdas y las tierras son suyos, y con ellos sus obligaciones. Lo que regula ese centro ya no es el REBT, sino el reglamento de alta tensión. Este capítulo recorre un centro como ese, colgado del alimentador de *Sistemas eléctricos de potencia*: qué piden el Real Decreto 337/2014 y sus ITC-RAT, qué hay en cada celda, qué corrientes ve el transformador y qué fusible lo protege, cómo se compara con el reglamento europeo de diseño ecológico y, sobre todo, por qué tiene **dos tierras** separadas y a qué distancia.

El ejemplo es el centro de transformación de referencia del libro (capítulo 3): 630 kVA, 20/0,42 kV, Dyn11, con vk = 4 % y vkr = 1,0 %, conectado en el nudo B3 del alimentador de 20 kV, que tiene el neutro de su subestación a tierra a través de una reactancia de 25,4 Ω (capítulo 15 de *Sistemas eléctricos de potencia*). En el capítulo 3 era de la distribuidora y alimentaba una calle; aquí lo ponemos, idéntico, en la parcela de un cliente. Como todo el libro, esto sirve para entender y calcular: un centro de transformación lo proyecta un técnico titulado competente, lo monta una empresa instaladora de alta tensión habilitada y nadie más entra en él.

## Lo que cambia cuando el centro es tuyo

El Reglamento sobre condiciones técnicas y garantías de seguridad en instalaciones eléctricas de alta tensión (Real Decreto 337/2014, texto consolidado del BOE, última actualización de octubre de 2025) clasifica las instalaciones por tensión en su artículo 3: las de más de 1 kV y hasta 30 kV son de **tercera categoría**, y ahí está el centro. Sus ITC-RAT son el equivalente de las ITC-BT; las que importan aquí:

| ITC-RAT | Contenido | Lo que usa este capítulo |
|---|---|---|
| 07 | Transformadores | Pérdidas máximas e impedancia de cortocircuito (tabla 1) |
| 09 | Protecciones | Sobrecarga y cortocircuito del transformador (4.2.1) |
| 13 | Puesta a tierra | Tensiones de contacto admisibles, tierras de protección y de servicio |
| 14 | Instalaciones de interior | El local o la envolvente prefabricada |
| 22 | Documentación y puesta en servicio | Proyecto, certificados, contrato de mantenimiento |
| 23 | Verificaciones e inspecciones | Inspección periódica |

Para una instalación privada, el artículo 20 y la ITC-RAT 22 piden proyecto, certificado de la empresa instaladora, certificado final de obra, inspección inicial cuando proceda y, antes de ponerla en marcha, un **contrato de mantenimiento** con una empresa instaladora de alta tensión (o medios propios, si la Administración los acepta). El artículo 21 añade una **inspección periódica cada tres años** por un organismo de control, y la ITC-RAT 13 (apartado 8.2) una revisión de las tierras con la misma frecuencia. En baja tensión, el cliente con su propio centro gana algo: la ITC-BT-08 (apartado 1.4) le deja elegir el esquema de su instalación, TT, TN o IT, mientras que el que cuelga de la red pública es siempre TT.

## Del alimentador al transformador: las celdas

La red de 20 kV no entra directamente en el transformador. Las normas particulares de las distribuidoras fijan cómo se conecta un cliente; la de i-DE, el MT 2.03.20 (edición 11, mayo de 2019, publicada en la web del Ministerio), pide que las conexiones de más de 630 kVA a una línea aérea, como la del alimentador de referencia, se hagan con **entrada y salida** (la línea pasa por el cliente y sigue), y separa dos piezas:

- Un **centro de seccionamiento** con dos **celdas de línea**, la entrada y la salida del alimentador, y una **celda de alimentación al cliente**. Lo maniobra la distribuidora, que tiene que poder entrar desde la vía pública, porque desde ahí aísla un tramo de su red sin pedir permiso a nadie. Para clientes de hasta 630 kVA, la celda del cliente lleva **interruptor-seccionador con fusibles limitadores** y seccionador de puesta a tierra; por encima, solo interruptor-seccionador y seccionador de puesta a tierra.
- El **centro del cliente**, que empieza en los terminales del cable que sale de esa celda (el cable es del cliente) y tiene su propia celda de protección del transformador, con las condiciones que fija la norma de i-DE para clientes de alta tensión (MT 2.00.03) y las de la ITC-RAT 09.

![Esquema unifilar de un centro de transformación de cliente. Arriba, dentro de un recuadro discontinuo, el centro de seccionamiento que maniobra la distribuidora: dos celdas de línea con interruptor, una que llega desde el nudo B2 y otra que sigue hacia B4, unidas por las barras de 20 kV, y una celda de cliente que sale de esas barras. Un cable de 20 kV baja al centro del cliente: interruptor-seccionador, fusibles limitadores de 40 A (la celda de protección) y transformador de 630 kVA, 20/0,42 kV, Dyn11. Del transformador sale el cuadro de baja tensión a 400 V con dos salidas con fusibles hacia la instalación del cliente. Dos líneas discontinuas llevan las celdas y la cuba del transformador a la tierra de protección, a la izquierda, y el neutro del transformador a la tierra de servicio, a la derecha, separada de la otra.](figures/24-ct-oneline.svg "El centro de cliente: lo de arriba lo maniobra la distribuidora, lo de abajo es del cliente")

El interruptor-seccionador corta la corriente de carga, no la de cortocircuito; la corta el fusible limitador, que funde antes de que la corriente llegue a su pico (la idea del capítulo 15, ahora en 24 kV). En las combinaciones de interruptor y fusibles, cuando se funde uno, un percutor dispara el interruptor y abre las tres fases: sin él, el transformador seguiría con dos fases, como el motor del capítulo 20. El seccionador de puesta a tierra une los tres cables a tierra antes de que nadie toque el transformador, enclavado con el interruptor para que no se pueda cerrar sobre tensión.

## Las corrientes del transformador

La corriente asignada de cada lado sale de la potencia y de la tensión del devanado:

```python
import math

S_N = 630e3
U_MT, U_BT = 20e3, 420.0
in_mt = S_N / (math.sqrt(3) * U_MT)
in_bt = S_N / (math.sqrt(3) * U_BT)
print(f"{in_mt:.1f} A en 20 kV, {in_bt:.0f} A en 420 V")  # => 18.2 A en 20 kV, 866 A en 420 V
```

¿Y la corriente de cortocircuito en las barras de baja tensión? La red completa, desde los 132 kV, está en pandapower: es la misma del capítulo 3, con el centro colgado del nudo B3 (el cuarto nudo del alimentador, contando la barra de la subestación). El caso máximo usa c = 1,1 y el mínimo, con la tolerancia del 10 % en baja tensión, c = 0,90:

```python
import warnings
warnings.filterwarnings("ignore")
import pandapower as pp
import pandapower.shortcircuit as sc


def red_ct():
    n = pp.create_empty_network(sn_mva=10, f_hz=50)
    at = pp.create_bus(n, 132)
    b0 = pp.create_bus(n, 20)
    pp.create_ext_grid(n, at, vm_pu=1.0, s_sc_max_mva=3000, rx_max=0.1, s_sc_min_mva=2000, rx_min=0.1,
                       x0x_max=1.0, r0x0_max=0.1, x0x_min=1.0, r0x0_min=0.1)
    pp.create_transformer_from_parameters(
        n, at, b0, sn_mva=40, vn_hv_kv=132, vn_lv_kv=20, vk_percent=12, vkr_percent=0.4, pfe_kw=20,
        i0_percent=0.1, shift_degree=330, vector_group="Dyn", vk0_percent=12, vkr0_percent=0.4,
        mag0_percent=100, mag0_rx=0, si0_hv_partial=0.9, xn_ohm=25.4)
    anterior, nudos = b0, [b0]
    for _ in range(6):
        nudo = pp.create_bus(n, 20)
        pp.create_line_from_parameters(n, anterior, nudo, 2.0, r_ohm_per_km=0.35, x_ohm_per_km=0.38,
                                       c_nf_per_km=10, max_i_ka=0.3, r0_ohm_per_km=0.5,
                                       x0_ohm_per_km=1.5, c0_nf_per_km=5, endtemp_degree=80)
        pp.create_load(n, nudo, p_mw=0.4, q_mvar=0.13)
        anterior = nudo
        nudos.append(nudo)
    bt = pp.create_bus(n, 0.4, name="BT del CT")
    pp.create_transformer_from_parameters(
        n, nudos[3], bt, sn_mva=0.63, vn_hv_kv=20, vn_lv_kv=0.42, vk_percent=4, vkr_percent=1.0,
        pfe_kw=1.0, i0_percent=0.3, shift_degree=330, vector_group="Dyn", vk0_percent=4,
        vkr0_percent=1.0, mag0_percent=100, mag0_rx=0, si0_hv_partial=0.9)
    return n, bt


red, bt = red_ct()
for caso in ("max", "min"):
    for falta in ("3ph", "1ph"):
        sc.calc_sc(red, case=caso, fault=falta, lv_tol_percent=10)
        print(f"{caso} {falta}: {red.res_bus_sc.ikss_ka.at[bt]:.3f} kA")
```

```text
max 3ph: 19.214 kA
max 1ph: 20.122 kA
min 3ph: 15.885 kA
min 1ph: 16.691 kA
```

Las cifras del capítulo 3. Para ver de dónde salen, basta la falta trifásica máxima: la red de 20 kV en B3 (su impedancia, que da pandapower, pasada a 420 V con el cuadrado de la relación) en serie con el transformador, corregido con el factor KT de la IEC 60909 (capítulo 16 de *Sistemas eléctricos de potencia*):

```python
Z_RED_B3 = complex(2.153588, 3.595108)          # Ω en 20 kV, de calc_sc en B3
z_red = Z_RED_B3 * (U_BT / U_MT) ** 2
z_base = U_BT**2 / S_N
r_t = 0.010 * z_base
x_t = math.sqrt(0.04**2 - 0.010**2) * z_base
k_t = 0.95 * 1.1 / (1 + 0.6 * x_t / z_base)
z_total = z_red + k_t * complex(r_t, x_t)
ik3 = 1.1 * 400 / (math.sqrt(3) * abs(z_total))
print(f"Z = {z_total.real * 1000:.3f} + j{z_total.imag * 1000:.3f} mΩ, Ik3 = {ik3 / 1000:.2f} kA")  # => Z = 3.809 + j12.660 mΩ, Ik3 = 19.21 kA
print(f"transformador: {abs(k_t * complex(r_t, x_t)) / abs(z_total):.0%} de la impedancia")  # => transformador: 87% de la impedancia
```

El transformador pone el 87 % de la impedancia: en baja tensión, al lado del centro, la red de 20 y 132 kV casi no cuenta. Es la razón de que la impedancia de cortocircuito sea un dato fijo de la ITC-RAT 07: con el 4 % de su tabla para 630 kVA, quien diseña la instalación de baja tensión sabe de antemano cuántos kiloamperios le pueden llegar.

**El fusible de media tensión.** La ITC-RAT 09 (4.2.1) pide proteger el transformador contra cortocircuitos externos en su salida y contra los internos en su alimentación, con interruptor automático a partir de 1000 kVA, y contra sobrecargas con relés o con un dispositivo térmico (un termómetro de la cuba con contactos), salvo que la carga se vigile en tiempo real. Para el cortocircuito, el MT 2.13.40 de i-DE (edición 2, abril de 2003, que el Ministerio enlaza con sus normas particulares) da en su tabla 2, para centros particulares de 630 kVA a 20 kV, un fusible limitador de **40 A** y 24 kV, elegido con la guía UNE 21-122. La misma norma pide que el fusible de la celda del cliente en el centro de seccionamiento sea del mismo calibre que el del centro que alimenta. ¿Qué ve ese fusible cuando hay una falta en las barras de baja tensión?

```python
I_FUSIBLE = 40.0
relacion = U_BT / U_MT
ik3_mt = 19214 * relacion
ik1_mt = 20122 * relacion / math.sqrt(3)       # Dyn11: una falta fase-tierra en BT
print(f"trifásica: {ik3_mt:.0f} A ({ik3_mt / I_FUSIBLE:.1f} veces el fusible)")  # => trifásica: 403 A (10.1 veces el fusible)
print(f"fase-tierra: {ik1_mt:.0f} A ({ik1_mt / I_FUSIBLE:.1f} veces el fusible)")  # => fase-tierra: 244 A (6.1 veces el fusible)
```

La falta trifásica llega a la media tensión dividida por la relación de transformación; la fase-tierra, además, repartida entre dos fases del triángulo, con un √3 menos. Diez veces su corriente asignada no es mucho para un fusible limitador, que se elige para no fundir con la corriente de conexión del transformador (uno de los criterios de esa guía): el fusible de media tensión es la protección de las faltas internas y el respaldo de las de baja, que tienen que despejar primero los fusibles o automáticos de cada salida del cuadro de baja tensión. Es la selectividad del capítulo 17, ahora a través de un transformador.

## Las pérdidas, frente al reglamento

La ITC-RAT 07 (apartado 5) fija para los transformadores en aceite de distribución hasta 2500 kVA unas pérdidas máximas (tabla 1), y remite además a las normas de obligado cumplimiento: hoy, el Reglamento (UE) 548/2014 de diseño ecológico, modificado por el Reglamento (UE) 2019/1783, que para transformadores en líquido de hasta 24 kV y 1,1 kV fija valores más bajos desde el 1 de julio de 2021 (el «nivel 2»). Para 630 kVA, frente al transformador de referencia, en el que la pérdida debida a la carga es vkr·Sn = 6,3 kW:

| 630 kVA | Pérdidas en vacío P0 | Pérdidas debidas a la carga Pk |
|---|---|---|
| Transformador de referencia del libro | 1000 W | 6300 W |
| ITC-RAT 07, tabla 1 | 730 W | 5400 W |
| Reglamento (UE) 548/2014, nivel 2 | 540 W | 4600 W |

El transformador de referencia es un ejemplo para calcular cortocircuitos, con números redondos, y no se podría vender hoy: supera los dos límites. La diferencia se mide en energía. Las pérdidas en vacío están las 8760 horas del año, con carga o sin ella; las de carga crecen con el cuadrado del índice de carga. Con un índice medio de 0,45, que es un ejemplo:

```python
HORAS = 8760
CARGA = 0.45
TRANSFORMADORES = {"referencia": (1000, 6300), "ITC-RAT 07": (730, 5400), "UE nivel 2": (540, 4600)}
for nombre, (p0, pk) in TRANSFORMADORES.items():
    energia = (p0 + pk * CARGA**2) * HORAS / 1000
    print(f"{nombre:>11}: {energia:,.0f} kWh al año")
```

```text
 referencia: 19,936 kWh al año
 ITC-RAT 07: 15,974 kWh al año
 UE nivel 2: 12,890 kWh al año
```

Unos 7.000 kWh al año entre el de referencia y uno actual, del orden del consumo de dos viviendas, durante los treinta o cuarenta años que dura un transformador. El cliente que compra el suyo es quien paga sus pérdidas, que pasan por su contador.

## Las dos tierras del centro

La ITC-RAT 13 distingue lo que se pone a tierra **por protección** (apartado 6.1: cubas, celdas, envolventes, armaduras, todo lo metálico que no está en tensión pero puede estarlo por una avería) y lo que se pone a tierra **por servicio** (6.2: el neutro del transformador, entre otros). La regla general es una tierra común; la excepción, que es lo habitual en los centros de transformación, está en su apartado 7.7: los neutros de baja tensión «pueden conectarse a una tierra separada de la general del centro». La razón es una falta en el lado de 20 kV.

Si un terminal de un cable de 20 kV contornea contra la envolvente de su celda, la corriente vuelve a la subestación por tierra: entra al terreno por la **tierra de protección** del centro, de resistencia RE, y recorre el bucle homopolar del alimentador con la reactancia de 25,4 Ω del neutro de la subestación. Para el electrodo, el proyecto tipo MT 2.11.01 de i-DE (edición 3, de 2004, anterior al reglamento actual) propone, para su envolvente prefabricada más pequeña, un bucle de 6 × 5 m con ocho picas de 2 m, con una resistencia de 13,41 Ω en un terreno de 200 Ω·m, el de la vivienda de referencia (capítulo 13). Con la red de pandapower, la falta en B3 con esa resistencia, y el mismo cálculo a mano con las impedancias directa y homopolar del nudo (capítulo 15 de *Sistemas eléctricos de potencia*):

```python
R_E = 13.41
B3 = 4
sc.calc_sc(red, case="max", fault="1ph", lv_tol_percent=10, r_fault_ohm=R_E)
print(f"pandapower: {red.res_bus_sc.ikss_ka.at[B3] * 1000:.0f} A")  # => pandapower: 363 A

Z0_B3 = complex(3.046385, 86.502815)            # homopolar en B3, con los 3·25,4 Ω del neutro
u0 = 1.1 * U_MT / math.sqrt(3)
i_e = abs(3 * u0 / (2 * Z_RED_B3 + Z0_B3 + 3 * R_E))
u_e = i_e * R_E
print(f"a mano: {i_e:.0f} A, UE = {u_e:.0f} V")  # => a mano: 363 A, UE = 4863 V
```

Durante la falta, la tierra de protección y todo lo que está unido a ella suben **4,86 kV** respecto a la tierra lejana. Si el neutro de baja tensión estuviera unido a esa tierra, esos 4,86 kV viajarían por el neutro a todas las instalaciones que alimenta el centro: en un esquema TT, cuyas masas están en su propia tierra, aparecerían entre el neutro (y las fases) y las masas de cada receptor. Por eso el MT 2.11.01 une las dos tierras solo cuando la tensión del electrodo no pasa de 1000 V, y si no, las separa. Aquí no hay duda: separadas.

**¿A qué distancia?** Separar no es poner dos electrodos: el terreno alrededor del de protección también sube de potencial, y lo hace menos cuanto más lejos. Visto desde unos metros, el electrodo se comporta como una semiesfera, y el potencial del terreno a una distancia D es ρ·IE/(2π·D). La ITC-BT-18 (apartado 11) usa esa misma fórmula para la separación entre la tierra de protección de un centro y las tomas de tierra de una instalación de utilización: D = ρ·Id/(2π·U), con U = 1200 V en un esquema TT si la falta de alta tensión se despeja en 5 s o menos. Para el neutro, con el límite de 1000 V:

```python
RHO = 200.0


def separacion(i, limite, rho=RHO):
    return rho * i / (2 * math.pi * limite)


print(f"neutro (1000 V): {separacion(i_e, 1000):.1f} m")  # => neutro (1000 V): 11.5 m
print(f"masas de un TT (1200 V): {separacion(i_e, 1200):.1f} m")  # => masas de un TT (1200 V): 9.6 m
```

![Gráfica del potencial del terreno frente a la distancia al centro del electrodo de protección, de 0 a 40 m, con el eje vertical de 0 a 6000 V. Desde el electrodo hasta unos 2,4 m, el potencial es el de la tierra, UE = 4,86 kV, con 363 A por 13,4 Ω; luego cae como una hipérbola. Una línea discontinua amarilla a 1200 V, el límite de la ITC-BT-18 para las masas de una instalación TT, corta la curva a 9,6 m; una azul a 1000 V, el límite para la tierra del neutro, la corta a 11,5 m. Una línea vertical gris a 21,6 m marca la distancia que da la tabla del proyecto tipo de i-DE para este terreno y esta corriente.](figures/24-earth-separation.svg "Lejos del electrodo, el terreno sube menos: la distancia de separación sale de ahí")

La tabla 3 del MT 2.11.01, para un terreno de 100 a 200 Ω·m y hasta 500 A, da **21,6 m**, casi el doble. El proyecto tipo no explica cómo la obtiene; la semiesfera es una aproximación que ignora la forma real del bucle y las capas del terreno, y una tabla de proyecto tipo cubre de una vez todo un intervalo de resistividades y de corrientes, así que quedarse del lado largo es lo esperable. La línea de tierra del neutro, además, tiene que ir aislada (cable de 0,6/1 kV) mientras cruce la zona de influencia de la tierra de protección (ITC-RAT 13, 7.7.2), y el cuadro de baja tensión tiene que aguantar entre sus partes unidas al neutro y su envolvente la diferencia de tensión entre las dos tierras.

La tierra de servicio, con 20 m de conductor desnudo en ese terreno, tiene 2·200/20 = 20 Ω (la fórmula del conductor enterrado de la ITC-BT-18, capítulo 13): es la RB que usa el libro en el bucle TT del capítulo 11. Si el cliente eligiera un esquema TN para su instalación, la ITC-BT-08 (apartado 2) pediría a la red que la alimenta bastante más: la tierra del neutro no puede pasar de 5 Ω junto al centro, ni el conjunto de tomas del neutro de 2 Ω.

**¿Y quien está al lado durante la falta?** Lo admisible lo fija la tabla 1 de la ITC-RAT 13: la tensión de contacto aplicada al cuerpo, Uca, depende del tiempo que dure la falta, que no se toma por debajo de 0,1 s. El MT 2.11.01 diseña con 0,2 s para corrientes de 100 A o más: 528 V. A esa tensión en el cuerpo se suman el calzado (2000 Ω por pie) y la resistencia del contacto de cada pie con el suelo (3·ρs), de modo que la tensión de contacto admisible en la instalación es mayor que Uca, y tanto más cuanto más resistivo sea el suelo superficial:

```python
U_CA_02 = 528.0                 # V, tabla 1 de la ITC-RAT 13, tF = 0,2 s
R_CALZADO, Z_CUERPO = 2000.0, 1000.0


def contacto_admisible(rho_s):
    return U_CA_02 * (1 + (R_CALZADO / 2 + 1.5 * rho_s) / Z_CUERPO)


print(f"terreno de 200 Ω·m: {contacto_admisible(200):.0f} V")  # => terreno de 200 Ω·m: 1214 V
print(f"acera de hormigón seco (3000 Ω·m): {contacto_admisible(3000):.0f} V")  # => acera de hormigón seco (3000 Ω·m): 3432 V
```

Con 4,86 kV en el electrodo, alguien que toque la puerta del centro desde el terreno natural podría quedar por encima de 1,2 kV: depende de la geometría, y por eso el proyecto la calcula con un método sancionado por la práctica y el director de obra la mide (ITC-RAT 13, apartados 1.1 y 8.1). La solución del proyecto tipo es la **acera perimetral** de hormigón seco, de 1,5 m de ancho, que sube el límite a 3,4 kV; dentro, la unión equipotencial del suelo con la tierra de protección (una de las medidas del apartado 2.2 de la ITC-RAT 13) deja el pie y la mano al mismo potencial.

## Con el ordenador

La decisión de separar o unir las tierras depende del terreno, porque de él dependen la resistencia del electrodo y la corriente. Recorre resistividades de 25 a 400 Ω·m con el mismo electrodo (su resistencia es proporcional a ρ) y calcula la corriente de falta, la tensión del electrodo, si se podrían unir las tierras y, si no, la separación por la fórmula de la semiesfera.

```python
K_ELECTRODO = R_E / RHO
for rho in (25, 50, 75, 100, 200, 400):
    r = K_ELECTRODO * rho
    i = abs(3 * u0 / (2 * Z_RED_B3 + Z0_B3 + 3 * r))
    ue = i * r
    decision = "unidas" if ue <= 1000 else f"separadas {separacion(i, 1000, rho):4.1f} m"
    print(f"{rho:3d} Ω·m: R {r:5.2f} Ω, I {i:3.0f} A, UE {ue:5.0f} V -> {decision}")
```

```text
 25 Ω·m: R  1.68 Ω, I 403 A, UE   676 V -> unidas
 50 Ω·m: R  3.35 Ω, I 400 A, UE  1341 V -> separadas  3.2 m
 75 Ω·m: R  5.03 Ω, I 396 A, UE  1989 V -> separadas  4.7 m
100 Ω·m: R  6.71 Ω, I 390 A, UE  2617 V -> separadas  6.2 m
200 Ω·m: R 13.41 Ω, I 363 A, UE  4863 V -> separadas 11.5 m
400 Ω·m: R 26.82 Ω, I 297 A, UE  7959 V -> separadas 18.9 m
```

Solo en un terreno muy conductor se pueden unir las tierras con esta red: la reactancia de la subestación limita la corriente a unos 400 A, y en cuanto el electrodo pasa de unos 2,5 Ω, la tensión supera los 1000 V. Fíjate en que la corriente baja al subir la resistencia, pero la tensión sube: la resistencia del electrodo pesa más que la reactancia en la corriente. En un terreno muy malo, la separación crece hasta hacerse incómoda en una parcela pequeña, y la tabla del proyecto tipo deja de dar solución por encima de 500 Ω·m: «situaciones a estudiar en cada caso».

## Avería

En la revisión trienal de las tierras de un centro de cliente como el de referencia, la empresa mantenedora mide 13,2 Ω en la tierra de protección y 19,6 Ω en la de servicio, cada una con su puente de comprobación abierto. Pero el informe añade una nota: «resistencia entre las líneas de tierra de protección y de servicio: 0,3 Ω». Hace dos años se cambió el cuadro de baja tensión por otro con la envolvente metálica. ¿Qué ha pasado y qué supone durante una falta en 20 kV?

<details class="ej" markdown="1">
<summary>Solución</summary>

Dos tierras separadas a más de 20 m no pueden tener 0,3 Ω entre ellas: hay una unión metálica. Las medidas individuales salen bien porque cada una se hace con el puente abierto, pero en servicio las dos tierras están unidas. El sospechoso es el cuadro nuevo: si su envolvente metálica va a la tierra de protección (como pide la ITC-RAT 13 en 7.7.2 cuando el aislamiento del cuadro es suficiente) y alguien unió además la pletina del neutro a esa envolvente, como en un cuadro de baja tensión corriente, el neutro queda en la tierra de protección.

Con las dos tierras en paralelo, la resistencia vista por la falta baja y la corriente sube un poco, pero el neutro de toda la red de baja tensión del centro queda en el potencial del electrodo:

```python
r_unidas = 13.2 * 19.6 / (13.2 + 19.6)
i_unidas = abs(3 * u0 / (2 * Z_RED_B3 + Z0_B3 + 3 * r_unidas))
print(f"{r_unidas:.2f} Ω, {i_unidas:.0f} A, neutro a {i_unidas * r_unidas:.0f} V")  # => 7.89 Ω, 386 A, neutro a 3045 V
```

Unos 3,0 kV en el neutro durante la falta, que llegan por él a cada instalación que alimenta el centro: entre el neutro y las masas de los receptores de un esquema TT, en sus fuentes de alimentación, en sus protecciones contra sobretensiones. Lo que hay que buscar está en la nota del informe y en la ITC-RAT 13 (7.7.2): separar la pletina del neutro de la envolvente, comprobar que el cuadro tiene el aislamiento que exige la diferencia de tensión entre las dos tierras y repetir la medida de la resistencia entre ellas. Es trabajo de la empresa mantenedora, con el centro fuera de servicio.
</details>

## Resumen

- Un centro de transformación de cliente es una instalación de tercera categoría del Real Decreto 337/2014: proyecto, empresa instaladora de alta tensión, contrato de mantenimiento, inspección cada tres años y revisión de las tierras con la misma frecuencia. En baja tensión, el cliente puede elegir TT, TN o IT.
- La conexión típica (MT 2.03.20 de i-DE) separa un centro de seccionamiento, con las celdas de línea y la del cliente, que maniobra la distribuidora, del centro del cliente, que protege su transformador de 630 kVA con interruptor-seccionador y fusibles limitadores (40 A a 20 kV según el MT 2.13.40).
- El transformador de 630 kVA tiene 18,2 A en 20 kV y 866 A en 420 V; en sus barras de baja tensión, 19,2 kA trifásicos y 20,1 kA fase-tierra como máximo, y el 87 % de esa impedancia es suya.
- El transformador de referencia del libro (P0 = 1,0 kW, Pk = 6,3 kW) supera las pérdidas de la ITC-RAT 07 (730 y 5400 W) y las del Reglamento (UE) 548/2014 (540 y 4600 W): no se podría vender nuevo.
- Una falta a tierra en 20 kV en el centro (363 A con 13,4 Ω de tierra) sube la tierra de protección 4,86 kV. Por eso el neutro de baja tensión va a una tierra de servicio separada, a una distancia en la que el terreno suba menos de unos 1000 V (11,5 m con la semiesfera, 21,6 m según la tabla del proyecto tipo).
- Las tensiones de contacto admisibles salen de la tabla 1 de la ITC-RAT 13 (528 V en el cuerpo con 0,2 s) y de las resistencias del calzado y del suelo; la acera de hormigón seco sube el límite de 1,2 a 3,4 kV.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Se funde uno de los tres fusibles de 40 A del centro. El MT 2.13.40 pide cambiar siempre los tres. ¿Por qué, si los otros dos parecen intactos?</summary>

Porque en un cortocircuito entre fases la corriente pasa por dos o tres fusibles a la vez, y el primero que funde corta el circuito antes de que los demás terminen de fundirse. Los otros han recibido una buena parte de la energía (el I²t de los capítulos 15 y 16) que los calienta casi hasta fundir, y su elemento puede haber cambiado: ya no siguen su curva y pueden fundir más tarde con la corriente de conexión del transformador o con una sobrecarga que antes aguantaban. La norma lo dice así: los no fundidos «pueden haber perdido el calibre». Un fusible no avisa de que está dañado, así que se cambian los tres, del mismo calibre en las tres fases.
</details>

<details class="ej" markdown="1">
<summary>2. En el cuadro de baja tensión del centro, una fase toca la envolvente metálica, que está unida a la tierra de protección (13,41 Ω). El neutro está en la tierra de servicio (20 Ω). ¿Qué corriente circula, a qué tensión queda la envolvente y qué protección actúa?</summary>

```python
i_bt = 230 / (R_E + 20.0)
print(f"{i_bt:.1f} A, envolvente a {i_bt * R_E:.0f} V")  # => 6.9 A, envolvente a 92 V
```

Es el bucle TT del capítulo 11, pero dentro del centro: la corriente vuelve por el terreno entre las dos tierras y se queda en 6,9 A, que no funden ningún fusible de las salidas (de cientos de amperios) ni el de media tensión. La envolvente queda a 92 V mientras dure el defecto. Por eso la ITC-RAT 13 (7.7.2) pide que el equipo de baja tensión tenga un aislamiento propio suficiente o vaya montado sobre aisladores, y por eso dentro del centro el suelo es equipotencial y solo entra personal formado con sus medios de protección (banqueta, guantes). Si el defecto fuera en una salida, la ITC-BT del esquema elegido por el cliente (diferencial en TT, magnetotérmico en TN) sería la que lo despejase.
</details>

<details class="ej" markdown="1">
<summary>3. El cliente quiere cambiar el transformador por uno de 1250 kVA. ¿Qué cambia en la protección de media tensión y en la corriente de cortocircuito de baja?</summary>

```python
s2 = 1250e3
print(f"{s2 / (math.sqrt(3) * U_MT):.1f} A en 20 kV, {s2 / (math.sqrt(3) * U_BT):.0f} A en 420 V")  # => 36.1 A en 20 kV, 1718 A en 420 V
z_t2 = 0.06 * U_BT**2 / s2                      # Zcc del 6 % para 1250 kVA, tabla 1 de la ITC-RAT 07
print(f"solo el transformador: {1.1 * 400 / (math.sqrt(3) * z_t2) / 1000:.1f} kA")  # => solo el transformador: 30.0 kA
```

Con más de 1000 kVA, la ITC-RAT 09 (4.2.1 b) obliga a proteger el transformador contra cortocircuitos con **interruptor automático**, y el MT 2.13.40 dice lo mismo para los centros particulares: relés de sobreintensidad de fase y de tierra que mandan un interruptor, ajustados según la norma de la distribuidora para clientes de alta tensión. La celda de fusibles desaparece. En baja tensión, la tabla 1 de la ITC-RAT 07 sube la impedancia de cortocircuito del 4 al 6 % a partir de 800 kVA, justo para que la corriente no crezca tanto como la potencia: aun así pasa de unos 23 kA con el de 630 kVA (solo el transformador) a 30 kA, algo menos con la red y el factor KT, así que el poder de corte de todo el cuadro de baja tensión y de los aparatos más cercanos tiene que revisarse (capítulo 15). Y la corriente asignada de 1718 A pide otro cuadro de baja tensión y otras barras: una ampliación de potencia en un centro de cliente es un proyecto nuevo, con su inspección.
</details>
