# El sistema por unidad

La red de referencia tiene tres zonas de tensión (la de 220 kV y las dos de 20 kV de los generadores), y una red real tiene muchas más: 400, 220, 132, 66, 20 kV, 400 V. Una impedancia de 4 Ω es enorme a 400 V y despreciable a 400 kV. Una corriente de 1000 A es la nominal de una línea de transporte y un cortocircuito en media tensión. Si calculas en ohmios, amperios y voltios, cada transformador te obliga a multiplicar o dividir por su relación al cuadrado, y cada número suelto no te dice si es grande o pequeño.

El sistema **por unidad** (p.u.) lo arregla expresando cada magnitud como fracción de un valor base. En el capítulo 7 de *Máquinas eléctricas y accionamientos* lo viste para un transformador: su impedancia de cortocircuito en p.u. es la misma desde los dos lados y coincide con su tensión de cortocircuito uk. Aquí lo extiendes a una red entera: cómo se eligen las bases en cada zona, por qué los transformadores ideales desaparecen del esquema, cómo se pasan los datos de placa a la base del sistema y qué errores se cometen con él. Al terminar podrás convertir toda la red de referencia a p.u. y comprobar que tus números son los que pandapower usa por dentro.

## Bases: dos se eligen, las demás se deducen

En trifásica equilibrada hay cuatro magnitudes en juego: potencia, tensión, corriente e impedancia. Están ligadas por dos ecuaciones (S = √3·U·I y Z = Uf/I), así que **se eligen dos bases y las otras dos salen**:

- **Potencia base** Sb: una para toda la red, trifásica. En transporte se usa casi siempre 100 MVA; en distribución, 10 o 100 MVA.
- **Tensión base** Ub: entre fases, una por zona de tensión; normalmente la nominal de la zona.
- **Corriente base**: Ib = Sb/(√3·Ub).
- **Impedancia base**: Zb = Ub²/Sb. Y la admitancia base, Yb = 1/Zb.

```python
import cmath
import math

def bases(s_mva, u_kv):
    """Corriente base (kA) e impedancia base (Ω) de una zona, con potencia trifásica y tensión de línea."""
    i_ka = s_mva / (math.sqrt(3) * u_kv)
    z_ohm = u_kv ** 2 / s_mva
    return round(i_ka, 4), round(z_ohm, 3)

SB = 100.0                                # MVA, para toda la red de referencia
print(bases(SB, 220))  # => (0.2624, 484.0)
print(bases(SB, 20))  # => (2.8868, 4.0)
```

Con esas bases, la red de referencia queda así: en la zona de 220 kV, 1 p.u. de corriente son 262,4 A y 1 p.u. de impedancia son 484 Ω; en las de 20 kV, 2887 A y 4 Ω. Una línea de 60 km con 0,40 Ω/km tiene 24 Ω, que son 0,0496 p.u.: un número que ya dice algo, porque con 1 p.u. de corriente (unos 100 MVA) caerán en ella unos 5 puntos de tensión.

## Una base por zona de tensión

Los transformadores dividen la red en **zonas**. Dentro de una zona, la tensión base es la misma en todas partes; al cruzar un transformador, la tensión base cambia en la proporción de sus tensiones nominales. La potencia base no cambia: la potencia no cambia al pasar por un transformador ideal.

![El esquema unifilar de la red de referencia con sus tres zonas de tensión sombreadas. Una zona grande, en azul, contiene los cinco nudos de 220 kV, N1 a N5, sus seis líneas y sus tres cargas, con el rótulo «220 kV: Ub = 220 kV, Ib = 262,4 A, Zb = 484 Ω». Dos zonas pequeñas, en amarillo, contienen cada una un generador y su nudo de 20 kV: G1 y G3, con el rótulo «20 kV: Ub = 20 kV, Ib = 2887 A, Zb = 4 Ω». Los transformadores T1 y T3 están en la frontera entre la zona azul y las amarillas. La potencia base, 100 MVA, es la misma para las tres.](figures/03-base-zones.svg "Tres zonas de tensión, una sola potencia base: los transformadores marcan las fronteras")

En la red de referencia, las tensiones nominales de los transformadores (220/20 kV) coinciden con las tensiones nominales de los nudos, así que la elección es directa: 220 kV en la zona de transporte y 20 kV en las de generación. Cuando no coinciden (un transformador de 220/21 kV en un nudo de 20 kV, por ejemplo) aparece una **relación no nominal**, que se trata al final del capítulo.

## Por qué el transformador desaparece

Un transformador real es un transformador ideal de relación a = U1/U2 más su impedancia de cortocircuito (y la rama de vacío, que en la red de referencia no tiene). En ohmios, la impedancia se puede poner en cualquiera de los dos lados, multiplicada o dividida por a² (capítulo 6 de *Máquinas*). En p.u., si las tensiones base de los dos lados están en la misma relación que el transformador, **la impedancia vale lo mismo desde los dos lados** y el transformador ideal se convierte en un cable: una relación 1:1.

![Arriba, el transformador en magnitudes reales: un transformador ideal de relación 220 a 20 kV con la impedancia de cortocircuito Zcc en ohmios a su derecha, en el lado de 20 kV, con valor 0,0024 más j0,0960 ohmios; una nota indica que, pasada al lado de 220 kV, sería 121 veces mayor. Abajo, el mismo transformador por unidad: ya no hay transformador ideal, solo una impedancia de 0,0006 más j0,0240 por unidad entre los dos nudos, la misma vista desde cualquier lado.](figures/03-transformer-pu.svg "En p.u., con bases en la relación del transformador, el transformador ideal se vuelve 1:1")

Compruébalo con T1 (500 MVA, 220/20 kV, vk = 12 %, vkr = 0,3 %):

```python
S_T1, U_AT, U_BT = 500.0, 220.0, 20.0
VK, VKR = 0.12, 0.003

# Impedancia de cortocircuito en ohmios, en cada lado (capítulo 7 de Máquinas).
z_at = U_AT ** 2 / S_T1 * complex(VKR, math.sqrt(VK ** 2 - VKR ** 2))
z_bt = U_BT ** 2 / S_T1 * complex(VKR, math.sqrt(VK ** 2 - VKR ** 2))
print(round(z_at.real, 4), round(z_at.imag, 4))  # => 0.2904 11.6124
print(round(z_bt.real, 4), round(z_bt.imag, 4))  # => 0.0024 0.096
print(round(abs(z_at / z_bt), 1), round((U_AT / U_BT) ** 2, 1))  # => 121.0 121.0

# En p.u. con la base de la red (100 MVA) y la tensión base de cada lado, sale lo mismo:
pu_desde_at = z_at / (U_AT ** 2 / SB)
pu_desde_bt = z_bt / (U_BT ** 2 / SB)
print(abs(pu_desde_at - pu_desde_bt) < 1e-15)  # => True
print(round(pu_desde_at.real, 6), round(pu_desde_at.imag, 6))  # => 0.0006 0.023992
```

Las dos impedancias en ohmios se diferencian en un factor 121 = (220/20)², y las dos en p.u. son iguales. Es el gran regalo del sistema por unidad: **la red se convierte en un único circuito, sin transformadores ideales**, en el que todas las tensiones están cerca de 1 y las impedancias de cada elemento son números pequeños y comparables. Así es como la ven todos los programas de flujo de cargas y de cortocircuito.

## Datos de placa y cambio de base

Los fabricantes dan las impedancias de sus equipos en p.u. o en % **de su propia base**: la potencia y la tensión nominales del equipo. Un transformador de 500 MVA con vk = 12 % tiene 0,12 p.u. en base 500 MVA; un generador de 250 MVA con X″d = 0,20 p.u., en base 250 MVA. Para usarlos en la red hay que pasarlos a la base del sistema. Como la impedancia en ohmios no cambia, la conversión es:

**z_nueva = z_vieja · (Sb_nueva / Sb_vieja) · (Ub_vieja / Ub_nueva)²**

```python
def cambio_base(z_pu, s_vieja, s_nueva, u_vieja=1.0, u_nueva=1.0):
    """Impedancia en p.u. de una base (s_vieja, u_vieja) a otra (s_nueva, u_nueva)."""
    return z_pu * (s_nueva / s_vieja) * (u_vieja / u_nueva) ** 2

def trafo_pu(vk, vkr, s_mva):
    """Impedancia de cortocircuito de un transformador en p.u. de la base del sistema."""
    z = cambio_base(vk, s_mva, SB)
    r = cambio_base(vkr, s_mva, SB)
    return complex(r, math.sqrt(z ** 2 - r ** 2))

t1, t3 = trafo_pu(VK, VKR, 500), trafo_pu(VK, VKR, 250)
print(round(t1.real, 6), round(t1.imag, 6))  # => 0.0006 0.023992
print(round(t3.real, 6), round(t3.imag, 6))  # => 0.0012 0.047985
print(round(cambio_base(0.20, 500, SB), 3), round(cambio_base(0.20, 250, SB), 3))  # => 0.04 0.08
```

En la base del sistema, T1 tiene la mitad de impedancia que T3 y G1 la mitad que G3: el equipo más grande tiene, en la misma base, una impedancia menor, porque deja pasar más potencia con la misma caída relativa. Fíjate en la belleza del dato de placa: los transformadores de potencia de todos los tamaños tienen vk entre el 4 y el 20 %, más o menos, y los alternadores X″d entre 0,1 y 0,3. Un valor de placa fuera de esos márgenes es casi siempre un error de transcripción.

El cambio de tensión base hace falta cuando el equipo se diseñó para una tensión distinta de la de la zona. Un generador de 21 kV con X″d = 0,20 p.u. (en su base de 250 MVA y 21 kV) conectado a una zona de base 20 kV tiene, en la base del sistema:

```python
print(round(cambio_base(0.20, 250, SB, 21, 20), 4))  # => 0.0882
```

Un 10 % más que si su tensión nominal fuera 20 kV. pandapower hace esta cuenta cuando le das `vn_kv` en un generador o `vn_hv_kv` y `vn_lv_kv` en un transformador distintos de los de sus nudos; si se los das mal, el error se cuela en silencio.

## Trifásica y monofásica: el √3 desaparece

En p.u., las tensiones de fase y de línea valen lo mismo: si la tensión de línea es 1,02 veces la base de línea, la de fase es 1,02 veces la base de fase (que es Ub/√3). Y la potencia trifásica en p.u. de la base trifásica es igual que la monofásica en p.u. de la base monofásica (Sb/3). Así que en p.u. las fórmulas trifásicas pierden el 3 y el √3:

```python
U_LINEA, I_A, COS_PHI = 224.95, 0.5, 0.92              # kV, kA y factor de potencia de un ejemplo
s_mva = math.sqrt(3) * U_LINEA * I_A                    # trifásica, en magnitudes reales
ib = SB / (math.sqrt(3) * 220)                          # kA, sin redondear
v_pu = U_LINEA / 220
i_pu = I_A / ib
print(round(s_mva, 2), round(s_mva / SB, 4))  # => 194.81 1.9481
print(round(v_pu * i_pu, 4))  # => 1.9481
print(round((U_LINEA / math.sqrt(3)) / (220 / math.sqrt(3)), 4), round(v_pu, 4))  # => 1.0225 1.0225
```

S = V·I en p.u., sin raíces. Esto es lo que hace que los capítulos de este libro escriban P12 = V1·V2·sen δ/X (capítulo 2) sin preocuparse de si V es de fase o de línea.

## La red de referencia en p.u.

Con todo lo anterior puedes convertir la red entera. Las líneas: r, x en Ω por km por la longitud, divididos por Zb; la susceptancia total B = ω·C·l, multiplicada por Zb (es una admitancia).

```python
F = 50.0
ZB_AT = 220 ** 2 / SB
LINEAS = [("L12", 1, 2, 60), ("L13", 1, 3, 80), ("L24", 2, 4, 50),
          ("L34", 3, 4, 40), ("L35", 3, 5, 70), ("L45", 4, 5, 30)]
R_KM, X_KM, C_KM = 0.06, 0.40, 9.0e-9

def linea_pu(km):
    """Impedancia serie y susceptancia total de una línea de la red de referencia, en p.u."""
    z = complex(R_KM * km, X_KM * km) / ZB_AT
    b = 2 * math.pi * F * C_KM * km * ZB_AT
    return z, b

for nombre, _, _, km in LINEAS:
    z, b = linea_pu(km)
    print(nombre, round(z.real, 6), round(z.imag, 6), round(b, 6))
z12, b12 = linea_pu(60)
print(round(z12.imag, 6), round(b12, 6))  # => 0.049587 0.082109
```

```text
L12 0.007438 0.049587 0.082109
L13 0.009917 0.066116 0.109478
L24 0.006198 0.041322 0.068424
L34 0.004959 0.033058 0.054739
L35 0.008678 0.057851 0.095793
L45 0.003719 0.024793 0.041054
```

Resumido en una tabla, con lo que ya calculaste de transformadores y generadores:

| Elemento | En su base | En la base del sistema (100 MVA) |
|---|---|---|
| L12 (60 km) | 3,6 + j24 Ω; 170 µS | 0,00744 + j0,04959 p.u.; B = 0,0821 p.u. |
| T1 (500 MVA) | vk 12 %, vkr 0,3 % | 0,0006 + j0,02399 p.u. |
| T3 (250 MVA) | vk 12 %, vkr 0,3 % | 0,0012 + j0,04799 p.u. |
| G1 (500 MVA) | X″d 0,20 p.u. | X″d 0,04 p.u. |
| G3 (250 MVA) | X″d 0,20 p.u. | X″d 0,08 p.u. |
| C2 | 200 MW + 80 Mvar | 2,0 + j0,8 p.u. |

Fíjate en la última fila: en p.u., la potencia de las cargas es directamente MW/100. Y la susceptancia de una línea de 220 kV es pequeña pero no despreciable: los 0,082 p.u. de L12 son 8,2 Mvar a tensión nominal, la reactiva que genera la línea (capítulo 2).

## Con el ordenador

pandapower trabaja por dentro en p.u., con la potencia base de la red (`sn_mva=100` en `red_referencia`) y la tensión nominal de cada nudo como tensión base. Tras un flujo de cargas, guarda el modelo interno en `net._ppc`, con el formato de MATPOWER: la tabla `branch` tiene una fila por rama, con los nudos de origen y destino en las columnas 0 y 1 y r, x y b en p.u. en las columnas 2, 3 y 4. Es un atributo interno (empieza por `_`), así que puede cambiar de una versión a otra, pero es la mejor forma de ver qué números usa realmente.

```python
import warnings
warnings.filterwarnings("ignore")
import pandapower as pp

def red_referencia():
    net = pp.create_empty_network(sn_mva=100, f_hz=50)
    n = [pp.create_bus(net, 220, name=f"N{i}") for i in range(1, 6)]
    g1 = pp.create_bus(net, 20, name="G1")
    g3 = pp.create_bus(net, 20, name="G3")
    linea = dict(r_ohm_per_km=0.06, x_ohm_per_km=0.40, c_nf_per_km=9.0, max_i_ka=1.0,
                 r0_ohm_per_km=0.18, x0_ohm_per_km=1.20, c0_nf_per_km=5.0)
    for i, j, km in [(1, 2, 60), (1, 3, 80), (2, 4, 50), (3, 4, 40), (3, 5, 70), (4, 5, 30)]:
        pp.create_line_from_parameters(net, n[i - 1], n[j - 1], km, **linea, name=f"L{i}{j}")
    for lado_bt, lado_at, s in [(g1, n[0], 500), (g3, n[2], 250)]:
        pp.create_transformer_from_parameters(
            net, lado_at, lado_bt, sn_mva=s, vn_hv_kv=220, vn_lv_kv=20, vk_percent=12, vkr_percent=0.3,
            pfe_kw=0, i0_percent=0, shift_degree=0, vector_group="YNd", vk0_percent=12, vkr0_percent=0.3,
            mag0_percent=100, mag0_rx=0, si0_hv_partial=0.9)
    pp.create_gen(net, g1, p_mw=0, vm_pu=1.05, slack=True, sn_mva=500, vn_kv=20, xdss_pu=0.20,
                  rdss_ohm=0.011, cos_phi=0.85, name="G1")
    pp.create_gen(net, g3, p_mw=150, vm_pu=1.04, sn_mva=250, vn_kv=20, xdss_pu=0.20,
                  rdss_ohm=0.022, cos_phi=0.85, name="G3")
    for k, p, q in [(2, 200, 80), (4, 150, 50), (5, 100, 40)]:
        pp.create_load(net, n[k - 1], p_mw=p, q_mvar=q, name=f"C{k}")
    return net

net = red_referencia()
pp.runpp(net, numba=False)
ramas = net._ppc["branch"]
print(ramas.shape[0], net._ppc["baseMVA"])  # => 8 100
mis_ramas = [linea_pu(km) for *_, km in LINEAS] + [(t1, 0.0), (t3, 0.0)]
error = max(abs(complex(f[2].real, f[3].real) - z) + abs(f[4].real - b)
            for f, (z, b) in zip(ramas, mis_ramas))
print(error < 1e-12)  # => True
```

Las ocho ramas (seis líneas y dos transformadores, en ese orden) coinciden con tus cuentas hasta el último decimal. La tabla de pandapower usa números complejos para todas las columnas (por eso el `.real`), y la susceptancia de los transformadores es cero porque la red de referencia los modela sin rama de vacío.

La segunda comprobación es al revés: las tensiones que da pandapower en `res_bus.vm_pu` están en p.u. de la tensión nominal de cada nudo. La de N1, 1,0225 p.u., son 224,96 kV, y la de G1, 1,05 p.u., son 21 kV. Y las corrientes de `res_line.i_ka` están en kA: para pasarlas a p.u. divide por la corriente base de su zona.

```python
print(round(net.res_bus.vm_pu.iloc[0] * 220, 2), round(net.res_bus.vm_pu.iloc[5] * 20, 2))  # => 224.96 21.0
i_l12_pu = net.res_line.i_from_ka.iloc[0] / (SB / (math.sqrt(3) * 220))
s_l12_pu = abs(complex(net.res_line.p_from_mw.iloc[0], net.res_line.q_from_mvar.iloc[0])) / SB
print(round(i_l12_pu, 4))  # => 2.246
print(abs(i_l12_pu - s_l12_pu / net.res_bus.vm_pu.iloc[0]) < 1e-9)  # => True
```

La corriente de L12 en p.u. es exactamente su potencia aparente en p.u. dividida por la tensión en p.u. (I = S/V, sin √3): 2,246 p.u., que son 589 A.

## Cuando la relación del transformador no coincide con las bases

Si un transformador tiene tensiones nominales que no están en la relación de las bases de sus dos zonas, ya no desaparece del todo. Pasa con transformadores de 220/21 kV o 132/20,5 kV en redes de nominal 220/20 o 132/20, y siempre que un transformador tiene **tomas** (capítulos 7 y 11): al cambiar de toma, su relación cambia un pequeño porcentaje y deja de coincidir con la de las bases.

Lo que queda en p.u. es un transformador ideal de relación **t**, la relación real dividida por la relación de las bases, cerca de 1:

```python
def relacion_no_nominal(u1_trafo, u2_trafo, u1_base, u2_base):
    """Relación del transformador ideal que queda en p.u. (1 si coincide con las bases)."""
    return (u1_trafo / u2_trafo) / (u1_base / u2_base)

print(round(relacion_no_nominal(220, 21, 220, 20), 4))  # => 0.9524
print(round(relacion_no_nominal(132 * 1.05, 20, 132, 20), 4))  # => 1.05
```

Un transformador de 220/21 kV en una red de bases 220/20 kV queda como un ideal de relación 0,952: visto desde el lado de 20 kV, eleva un 5 % la tensión. Y un 132/20 kV con la toma al +5 % en alta queda con t = 1,05. Este ideal no se puede quitar, pero se mete en la matriz de admitancias de la red con una pequeña modificación (el modelo en π del transformador con tomas, capítulo 7). pandapower lo guarda en la columna 8 de `branch` (`TAP`); en la red de referencia vale 1 para los dos transformadores.

## Errores típicos

El sistema por unidad es sencillo, pero se presta a cinco errores que aparecen una y otra vez, también en el código generado por IA:

1. **Usar la impedancia de placa sin cambiarla de base.** vk = 12 % de un transformador de 500 MVA son 0,024 p.u. en base 100 MVA, no 0,12. El error es de un factor Sb_equipo/Sb_sistema, aquí 5. Es el más frecuente y el más grave (lo verás en la avería).
2. **Mezclar potencias monofásicas y trifásicas.** Si tomas Sb = 100 MVA trifásicos y luego divides una potencia por fase entre ella, te sale un tercio de lo que es.
3. **Mezclar tensiones de fase y de línea.** Zb = Ub²/Sb usa la tensión de línea con la potencia trifásica, o la de fase con la monofásica. Mezcladas, Zb sale tres veces mayor o menor.
4. **Olvidar el cambio de tensión base.** Un equipo de 21 kV en una zona de 20 kV, o un transformador con tomas: un 10 % de error en la impedancia (el cuadrado de un 5 %).
5. **Confundir % y p.u.** Un 12 % es 0,12 p.u. Parece trivial, hasta que un script mete `vk_percent=0.12` y el transformador queda con una impedancia cien veces menor.

```python
# Error 3: la impedancia base con la tensión de fase y la potencia trifásica.
zb_bien = 220 ** 2 / SB
zb_mal = (220 / math.sqrt(3)) ** 2 / SB
print(round(zb_bien, 2), round(zb_mal, 2), round(zb_bien / zb_mal, 1))  # => 484.0 161.33 3.0
```

La defensa es la misma que en el capítulo 1: los órdenes de magnitud. En p.u. de la base del sistema, una línea de transporte de decenas de kilómetros tiene centésimas; un transformador grande, unas centésimas; un generador grande, X″d de unas pocas centésimas a una décima; y las tensiones del flujo de cargas tienen que quedar entre 0,9 y 1,1. Un número que se sale de esto merece que lo mires dos veces.

## Avería

Un estudio de cortocircuito simplificado, hecho con una hoja de cálculo, concluye que la aportación de G1 a una falta trifásica en N1 es de solo 0,82 kA. Con esa cifra se propone usar en la subestación de N1 un interruptor de poder de corte pequeño. Los datos de la hoja para el camino G1 → T1 → N1 son: X″d de G1 = 0,20 p.u., X de T1 = 0,12 p.u., tensión previa 1 p.u., potencia base 100 MVA y tensión base 220 kV. La cuenta es I = 1/(0,20 + 0,12) p.u. ¿Qué está mal y cuánto vale la aportación de verdad (con la misma simplificación: sin resistencias ni factores de la norma)?

<details class="ej" markdown="1">
<summary>Solución</summary>

La hoja ha usado las impedancias de placa (en base 500 MVA) como si estuvieran en la base del sistema (100 MVA). Las dos son cinco veces más pequeñas en la base de 100 MVA:

```python
ib_at = bases(SB, 220)[0]
mal = 1 / (0.20 + 0.12) * ib_at
bien = 1 / (cambio_base(0.20, 500, SB) + cambio_base(0.12, 500, SB)) * ib_at
print(round(mal, 2), round(bien, 2), round(bien / mal, 1))  # => 0.82 4.1 5.0
```

La aportación de G1 son unos 4,1 kA, cinco veces lo que dice la hoja. Con el dato malo, el interruptor elegido podría no ser capaz de cortar la corriente de una falta real: un error de seguridad, no de precisión. La cifra completa con la IEC 60909 (capítulo 16) es aún mayor: pandapower da 6,27 kA de corriente total en N1, porque también aporta G3 por la red y la norma añade el factor c = 1,1. La señal de alarma estaba en los datos: una suma de reactancias de 0,32 p.u. en base 100 MVA para un generador de 500 MVA y su transformador es demasiado; en esa base, las impedancias de los equipos grandes son de centésimas.
</details>

## Resumen

- En p.u., cada magnitud se divide por su base. **Se eligen la potencia base** (una para toda la red, trifásica; en transporte, 100 MVA) **y la tensión base** de cada zona (la de línea); la corriente base es Sb/(√3·Ub) y la impedancia base, Ub²/Sb.
- Los transformadores separan zonas; si las tensiones base de los dos lados están en la relación del transformador, **el transformador ideal desaparece** y su impedancia vale lo mismo desde los dos lados.
- Los datos de placa están en la base del equipo: **z_nueva = z_vieja · (Sb_nueva/Sb_vieja) · (Ub_vieja/Ub_nueva)²**. En base 100 MVA, T1 tiene 0,024 p.u. y G1, X″d = 0,04 p.u.
- En p.u., tensiones de fase y de línea valen lo mismo y **S = V·I**, sin √3.
- pandapower trabaja en p.u. por dentro; su tabla interna `net._ppc["branch"]` coincide con lo calculado a mano para la red de referencia.
- Si la relación de un transformador no coincide con las bases (tomas, tensiones nominales distintas), queda un transformador ideal de relación t cercana a 1.
- Errores típicos: no cambiar de base, mezclar fase y línea o mono y trifásica, olvidar la tensión base del equipo y confundir % con p.u. Los órdenes de magnitud los delatan.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un transformador de distribución de 630 kVA, 20/0,42 kV, tiene vk = 4 %. Expresa su impedancia en p.u. en base 100 MVA y 0,4 kV en el lado de baja, y en ohmios desde el lado de baja.</summary>

Dos cambios: de 0,63 a 100 MVA, y de 0,42 a 0,4 kV de tensión base.

```python
z_sistema = cambio_base(0.04, 0.63, 100, 0.42, 0.4)
z_ohm_bt = 0.04 * 0.42 ** 2 / 0.63
print(round(z_sistema, 3), round(z_ohm_bt * 1000, 2))  # => 7.0 11.2
print(round(z_sistema * 0.4 ** 2 / 100 * 1000, 2))  # => 11.2
```

En base 100 MVA, el transformador tiene 7 p.u.: un número enorme, porque 100 MVA es 160 veces su potencia nominal. No es un error: en una red de transporte con base 100 MVA, un transformador de distribución es una impedancia muy grande. Por eso los estudios de distribución usan bases más pequeñas (1 o 10 MVA), para que los números queden cerca de los de placa. En ohmios desde baja son 11,2 mΩ, y la última línea comprueba que las dos cuentas son la misma: 7 p.u. por la impedancia base de 0,4 kV y 100 MVA (1,6 mΩ).
</details>

<details class="ej" markdown="1">
<summary>2. En la red de referencia, ¿cuál es la impedancia total, en p.u. y en ohmios vistos desde 220 kV, del camino G1 → T1 → L12 → N2 (con la X″d del generador)? ¿Y en ohmios vistos desde 20 kV?</summary>

En p.u. se suman sin más, porque el transformador ideal ha desaparecido:

```python
g1 = complex(0, cambio_base(0.20, 500, SB))
camino = g1 + t1 + z12
print(round(camino.real, 5), round(camino.imag, 5))  # => 0.00804 0.11358
print(round(abs(camino) * 484, 2), round(abs(camino) * 4, 4))  # => 55.11 0.4555
```

0,0080 + j0,1136 p.u.; en módulo, 55,1 Ω vistos desde 220 kV o 0,456 Ω vistos desde 20 kV. Para sumar en ohmios tendrías que haber pasado antes cada elemento a un mismo lado (la X″d del generador, de 20 a 220 kV, multiplicándola por 121). En p.u. ese paso no existe. Fíjate también en el reparto: el generador pone 0,04, el transformador 0,024 y la línea 0,050. En un cortocircuito cerca de N2, los tres pesan parecido.
</details>

<details class="ej" markdown="1">
<summary>3. Un script crea el transformador T3 en pandapower con `vk_percent=0.12` (en lugar de 12). ¿Qué esperas que pase en el flujo de cargas de la red de referencia? Compruébalo.</summary>

Con vk = 0,12 %, la impedancia de T3 es cien veces menor. Con vkr = 0,3 % el transformador sería imposible (la parte resistiva mayor que el módulo), así que, para aislar el efecto del error en vk, reduce vkr en la misma proporción:

```python
mala = red_referencia()
mala.trafo.loc[1, ["vk_percent", "vkr_percent"]] = [0.12, 0.003]
pp.runpp(mala, numba=False)
bien = red_referencia()
pp.runpp(bien, numba=False)
print(round(bien.res_bus.va_degree.iloc[6] - bien.res_bus.va_degree.iloc[2], 2))  # => 3.91
print(round(mala.res_bus.va_degree.iloc[6] - mala.res_bus.va_degree.iloc[2], 2))  # => 0.04
print(round(bien.res_bus.vm_pu.iloc[2], 4), round(mala.res_bus.vm_pu.iloc[2], 4))  # => 1.0011 1.0394
```

El flujo converge, y las potencias apenas cambian (G3 sigue dando sus 150 MW). Lo que cambia es lo que depende de la impedancia del transformador: el ángulo a través de T3 pasa de 3,9° a 0,04°, y como el transformador ya no tiene caída, la tensión de N3 queda casi igual a la que G3 regula en su nudo de 20 kV (1,039 frente a 1,04). Es un error peligroso porque el flujo de cargas parece razonable; donde estallaría es en el estudio de cortocircuito, con una aportación de G3 a una falta en N3 muy exagerada. La comprobación barata: el desfase entre los dos lados de un transformador grande a plena carga es de unos grados, nunca de centésimas de grado.
</details>
