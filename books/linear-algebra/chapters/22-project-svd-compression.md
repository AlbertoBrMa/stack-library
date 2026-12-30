# Proyecto: comprimir una imagen con la SVD

Una imagen en escala de grises es una matriz: una fila por línea de píxeles, un número de 0 (negro) a 255 (blanco) por píxel. La imagen de referencia del libro, la del capítulo 20, ocupa 64 × 64 = 4096 bytes. Pero sus valores singulares caen deprisa: con los 20 primeros términos de la SVD el error relativo ya es del 4 %. Si guardas solo esos 20 términos (20 columnas de U, 20 de V y 20 valores singulares), ¿cuánto ocupa? ¿Cuánto se nota? ¿Y por qué, entonces, nadie comprime fotos así?

En este proyecto vas a escribir un compresor completo: leer y escribir la imagen en formato PGM, calcular su SVD con Jacobi de un lado, elegir el rango k para un error dado, empaquetar los factores en bytes con 8 bits por número y recuperar la imagen. Al final lo compararás con JPEG. Repasa antes los capítulos 20 (la SVD, Jacobi de un lado y Eckart-Young) y 4 (el producto como suma de productos exteriores).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`, `random`, `struct`, `os`, `tempfile`).

## Qué vas a construir

Siete funciones (la octava, `imagen_referencia`, es la del capítulo 20, que copias tal cual):

```py
img = imagen_referencia()                 # 64×64 enteros de 0 a 255
escribir_pgm("ref.pgm", img)              # P2: la cabecera y los números en texto
img == leer_pgm("ref.pgm")                # True; también lee P5 (binario) y comentarios
u, s, v = svd(img)                        # Jacobi de un lado: columnas de U y V, σ decrecientes
a20 = aproximar(u, s, v, 20)              # rango 20, redondeada y recortada a 0..255
rango_para(s, 0.05)                       # 18: el menor k con error relativo ≤ 5 %
datos = comprimir(img, 20)                # bytes: 10 + 136·20 = 2730
descomprimir(datos)                       # la imagen de rango 20, desde los bytes
```

- `escribir_pgm(ruta, imagen)` y `leer_pgm(ruta)`: el formato PGM de Netpbm. Una cabecera de texto con el «número mágico» (`P2` si los píxeles van en texto, `P5` si van en binario, un byte por píxel), el ancho, el alto y el valor máximo, separados por espacios o saltos de línea, con comentarios opcionales que empiezan por `#` y llegan hasta el final de la línea. Tras el valor máximo, en P5, un solo espacio en blanco y los bytes. `leer_pgm` lanza `ValueError` si el formato no es P2 ni P5 o si faltan píxeles.
- `svd(a)`: SVD reducida de una matriz con m ≥ n, como en el capítulo 20: devuelve `u` (lista de columnas de U), `s` (valores singulares de mayor a menor) y `v` (lista de columnas de V).
- `aproximar(u, s, v, k)`: la aproximación de rango k como imagen de enteros de 0 a 255.
- `rango_para(s, error_max)`: el menor k cuyo error relativo de Frobenius, √(σₖ₊₁² + … + σₚ²)/√(σ₁² + … + σₚ²), no pasa de `error_max`.
- `comprimir(imagen, k) -> bytes` y `descomprimir(datos)`: el formato SVDK, que defines tú en la etapa 4.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(...)` con tus ocho funciones cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella.

```python
import math
import os
import tempfile


def comprobar(imagen_referencia, escribir_pgm, leer_pgm, svd, aproximar, rango_para,
              comprimir, descomprimir):
    img = imagen_referencia()
    assert len(img) == 64 and all(len(f) == 64 for f in img) and sum(map(sum, img)) == 505911
    norma = math.sqrt(sum(x * x for f in img for x in f))

    def distancia(a, b):
        return math.sqrt(sum((x - y) ** 2 for fa, fb in zip(a, b) for x, y in zip(fa, fb)))

    # Etapa 1: PGM de texto (P2) y binario (P5)
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = os.path.join(carpeta, "ref.pgm")
        escribir_pgm(ruta, img)
        with open(ruta, "rb") as f:
            assert f.read(2) == b"P2"
        assert leer_pgm(ruta) == img
        binaria = os.path.join(carpeta, "bin.pgm")
        with open(binaria, "wb") as f:
            f.write(b"P5\n# un comentario\n3 2\n255\n" + bytes([0, 128, 255, 7, 8, 9]))
        assert leer_pgm(binaria) == [[0, 128, 255], [7, 8, 9]]

    # Etapa 2: la SVD
    u, s, v = svd([[3, 0], [4, 5]])
    assert abs(s[0] - math.sqrt(45)) < 1e-12 and abs(s[1] - math.sqrt(5)) < 1e-12
    u, s, v = svd(img)
    assert len(u) == len(s) == len(v) == 64 and all(x >= y for x, y in zip(s, s[1:]))
    for q in (u, v):
        assert max(abs(sum(a * b for a, b in zip(q[i], q[j])) - (i == j))
                   for i in range(64) for j in range(64)) < 1e-10

    # Etapa 3: el rango k
    assert aproximar(u, s, v, 64) == img
    a5 = aproximar(u, s, v, 5)
    assert all(isinstance(x, int) and 0 <= x <= 255 for fila in a5 for x in fila)
    eckart = math.sqrt(sum(x * x for x in s[5:]))
    assert abs(distancia(img, a5) - eckart) < 0.01 * eckart
    assert rango_para(s, 0.05) == 18 and rango_para(s, 1.0) == 0 and rango_para(s, 0.0) == 64

    # Etapa 4: comprimir y descomprimir
    for k in (1, 10, 30):
        datos = comprimir(img, k)
        assert isinstance(datos, bytes) and len(datos) == 10 + 136 * k
        recuperada = descomprimir(datos)
        assert len(recuperada) == 64 and all(len(f) == 64 for f in recuperada)
        assert distancia(recuperada, aproximar(u, s, v, k)) < 0.01 * norma
    return "todas las pruebas superadas"
```

## Etapa 1: la imagen en un fichero PGM

Copia `imagen_referencia` del capítulo 20 y escribe `escribir_pgm` y `leer_pgm`. PGM es el formato de imagen más sencillo que existe, y por eso es el que usan las herramientas de línea de órdenes (Netpbm, libjpeg) como entrada y salida intermedia: lo vas a aprovechar al final para comparar con JPEG. Escribe P2, que se puede abrir con un editor de texto para comprobar que está bien, y lee los dos, porque las herramientas suelen devolver P5.

La trampa está en la cabecera: los cuatro campos pueden estar separados por cualquier cantidad de espacios y saltos de línea, puede haber comentarios entre ellos, y en P5 los datos binarios empiezan **justo** después del único carácter blanco que sigue al valor máximo. Un byte de píxel puede valer 10 o 32 (un salto de línea o un espacio en ASCII), así que no puedes partir el fichero entero por blancos.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo leo la cabecera sin estropear los datos binarios?</summary>

Lee el fichero entero en modo binario (`rb`) y recórrelo con un índice: salta blancos, salta comentarios (de `#` al siguiente `\n`) y acumula caracteres no blancos en una palabra. Para cuando tengas cuatro palabras. El índice queda en el blanco que sigue al valor máximo, y los datos de P5 empiezan en el siguiente byte. En P2, a partir de ahí sí puedes partir el resto por blancos con `split()` y convertir cada trozo con `int`. `list(datos[inicio:inicio + ancho * alto])` convierte bytes en una lista de enteros.
</details>

## Etapa 2: la SVD de Jacobi

Escribe `svd(a)` partiendo del Jacobi de un lado del capítulo 20. Las pruebas piden que U y V sean ortogonales hasta 10⁻¹⁰ y que los valores singulares salgan ordenados. Con la imagen de 64 × 64 debería tardar menos de un segundo; si tarda mucho más, mira si estás recalculando cosas dentro de los bucles.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué V es ortogonal hasta 10⁻¹⁵ pero U solo hasta 10⁻¹²?</summary>

V es un producto de giros, cada uno ortogonal hasta el redondeo, así que se mantiene ortogonal a la precisión de la máquina. U, en cambio, sale de normalizar las columnas de A·V, que se dan por ortogonales cuando el coseno de su ángulo baja de la tolerancia de parada `tol`. Con `tol=1e-12`, U es ortogonal hasta unos 10⁻¹²: es el error que eliges al parar, no el redondeo (capítulo 20).
</details>

<details class="ej" markdown="1">
<summary>Pista: aplicar el mismo giro a las columnas y a V sin repetir código</summary>

Las dos actualizaciones son iguales: `xp, xq = c·xp − s·xq, s·xp + c·xq`. Recorre las dos listas de columnas en un bucle, `for mat in (cols, v)`, y actualiza `mat[p]` y `mat[q]`. Cuidado con no usar `mat[p]` ya actualizado al calcular `mat[q]`: guarda las dos antiguas antes.
</details>

## Etapa 3: el rango k y el error

Escribe `aproximar(u, s, v, k)`: la suma de los k primeros σᵢ·**u**ᵢ·**v**ᵢᵀ, redondeada al entero más cercano y recortada a 0..255, que es como se guardaría la imagen. Y `rango_para(s, error_max)`, que no necesita reconstruir nada: por Eckart-Young, el error relativo de Frobenius de la aproximación de rango k sale de los valores singulares que se tiran.

La figura muestra cómo se ve la imagen con distintos k. Fíjate en lo que aparece antes y después: las franjas horizontales están casi perfectas con k = 5, el disco necesita unos 10 términos y la raya diagonal no se ve limpia hasta k = 20.

![Seis imágenes en escala de grises de 64 por 64 píxeles en dos filas de tres. La primera es la imagen de referencia original: un fondo con un degradado en diagonal, más oscuro arriba a la izquierda; arriba a la derecha, un rectángulo de franjas horizontales oscuras; abajo a la izquierda, un disco claro; abajo a la derecha, una raya diagonal oscura que baja hacia la derecha; y una textura granulada por toda la imagen. Las demás son las aproximaciones de rango k con su error relativo: con k igual a 1, 23,6 por ciento, solo manchas rectangulares en forma de cruz; con k igual a 5, 13,1 por ciento, las franjas ya son nítidas y el disco es un cuadrado redondeado y borroso; con k igual a 10, 8,9 por ciento, el disco ya es redondo y la raya diagonal aparece como una mancha difusa; con k igual a 20, 4,2 por ciento, la raya se ve y solo falta la textura fina; con k igual a 40, 0,8 por ciento, la imagen no se distingue de la original.](figures/22-reconstructions.svg "La imagen de referencia y sus aproximaciones de rango k")

La razón está en las piezas: cada σᵢ·**u**ᵢ·**v**ᵢᵀ es una matriz de rango 1, una tabla de multiplicar con **u**ᵢ en las filas y **v**ᵢ en las columnas, y solo puede dibujar patrones de «cruces»: rectángulos alineados con los ejes. Un rectángulo de franjas horizontales es casi de rango 1 (todas sus columnas son iguales) y cuesta poco; una raya diagonal, que en cada fila cae en una columna distinta, es lo peor posible: una diagonal perfecta de 64 píxeles tiene rango 64.

![Cuatro imágenes de 64 por 64 píxeles en una fila: las cuatro primeras piezas de rango 1 de la SVD de la imagen de referencia, de sigma1 por u1 por v1 traspuesta a sigma4 por u4 por v4 traspuesta. La primera es toda positiva y se parece a una versión borrosa de la imagen, hecha de bandas horizontales y verticales que se cruzan. Las otras tres tienen signo y se dibujan con el cero en gris medio: son cuadrículas de bandas horizontales y verticales más claras y más oscuras, sin ninguna forma diagonal ni redonda.](figures/22-rank-one-pieces.svg "Las cuatro primeras piezas de rango 1: solo saben dibujar cruces de bandas horizontales y verticales")

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el error de la imagen redondeada no es exactamente el de Eckart-Young?</summary>

Eckart-Young da el error de la matriz Aₖ de números reales. Redondear a enteros y recortar a 0..255 cambia cada píxel en menos de 0,5 (o lo acerca al valor real, si se salía del rango), así que la distancia cambia muy poco: las pruebas admiten un 1 % de diferencia. El recorte, de hecho, solo puede **reducir** el error, porque la imagen original está dentro de 0..255.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo cuento en rango_para sin errores por uno?</summary>

Empieza con el resto igual a la suma de todos los σᵢ² (que es el error de k = 0, aproximar por la matriz nula: error relativo 1) y, para k = 0, 1, 2…, comprueba si √(resto/total) ≤ error_max; si no, resta σₖ₊₁² (en Python, `s[k]`) y pasa al siguiente k. Con error_max = 0 tiene que llegar a k = 64, donde el resto es 0 (o algo del orden del redondeo: compara con `<=`, y si el resto sale ligeramente negativo por el redondeo, también vale).
</details>

## Etapa 4: los bytes

La aproximación de rango k guarda k·(64 + 64 + 1) números. Con `float64` serían 8 bytes cada uno: 1032·k bytes, y con k = 4 ya ocupa más que la imagen original. Con `float32`, 516·k: compensa hasta k = 7. Para que la SVD comprima algo hay que guardar menos bits por número, y ahí está la etapa.

El formato SVDK que vas a escribir guarda, por cada término, los vectores **a**ᵢ = √σᵢ·**u**ᵢ y **b**ᵢ = √σᵢ·**v**ᵢ (así σᵢ·**u**ᵢ·**v**ᵢᵀ = **a**ᵢ·**b**ᵢᵀ y no hace falta guardar σᵢ aparte), cada uno **cuantizado a 8 bits con signo**: se divide por una escala e = máx|xⱼ|/127, se redondea a un entero de −127 a 127 y se guarda como un byte; la escala va delante como `float32`. El fichero completo:

- 4 bytes: `SVDK`.
- 6 bytes: m, n y k como enteros sin signo de 16 bits, *little-endian* (`struct.pack("<HHH", ...)`).
- Por cada término: las escalas de **a** y **b** (`"<ff"`, 8 bytes), los m bytes de **a** y los n bytes de **b**.

Total: 10 + k·(8 + m + n) bytes, 10 + 136·k para la imagen de referencia. Compensa hasta k = 30.

![Dos gráficas una encima de otra con el rango k de 0 a 64 en horizontal. Arriba, el error relativo de Frobenius en tanto por ciento, de 0 a 25: los puntos empiezan en 23,6 por ciento para k igual a 1, bajan deprisa hasta un 9 por ciento en k igual a 10 y un 4 por ciento en k igual a 20, y se acercan a 0 a partir de k igual a 40. Abajo, los bytes guardados, de 0 a 9000: una recta amarilla que sube desde 10 bytes con pendiente 136 bytes por término, y una línea horizontal discontinua gris en 4096 bytes, la imagen original. La recta cruza la horizontal entre k igual a 29 y k igual a 30.](figures/22-error-bytes.svg "El error baja deprisa al principio; los bytes crecen en línea recta y pasan a la imagen original en k = 30")

<details class="ej" markdown="1">
<summary>Pista: ¿por qué repartir √σᵢ a cada lado en vez de cuantizar σᵢ·uᵢ y vᵢ?</summary>

Cuantizar con 8 bits introduce un error relativo al mayor valor del vector, del orden de 1/254 de ese máximo. Si un vector lleva todo el tamaño (σᵢ·**u**ᵢ) y el otro es unitario, los dos errores relativos son iguales, y daría igual. La ventaja de √σᵢ a cada lado es práctica: los dos vectores tienen escalas parecidas, y si algún día decides guardarlos en un formato de coma fija sin escala por vector (como hacen los aceleradores de redes neuronales), ninguno de los dos se sale del rango. Lo que sí importa es **una escala por vector**: con una sola escala para todos los términos, los últimos, mucho más pequeños, quedarían cuantizados a casi cero.
</details>

<details class="ej" markdown="1">
<summary>Pista: un byte con signo en Python</summary>

`bytes(...)` solo admite enteros de 0 a 255. Para guardar −5 se guarda su complemento a dos, −5 & 0xFF = 251 (capítulo 2 de *Cómo funciona un ordenador*). Al leer, `struct.unpack_from(f"<{m}b", datos, pos)` interpreta m bytes como enteros con signo y te devuelve −5. Y para que la escala que usas al cuantizar sea la misma que leerás, redondéala a `float32` antes de usarla: `struct.unpack("<f", struct.pack("<f", e))[0]`.
</details>

## El límite de la idea: JPEG

Cuando tengas el compresor terminado, estas son las cifras que da con la imagen de referencia (las tuyas deberían coincidir), comparadas con JPEG. Las de JPEG salen de comprimir el mismo PGM con `cjpeg` (libjpeg-turbo 3.2.1, `-grayscale -optimize`) a varias calidades, descomprimirlo con `djpeg` y medir el error con `leer_pgm`:

```text
método          bytes   error relativo
SVD k = 10       1370   8,92 %
SVD k = 18       2458   4,91 %
SVD k = 20       2730   4,23 %
SVD k = 30       4090   1,61 %
JPEG q = 25       493   7,42 %
JPEG q = 50       663   5,85 %
JPEG q = 75       953   4,27 %
JPEG q = 90      1514   2,30 %
```

Para el mismo error que la SVD con k = 20, JPEG ocupa casi tres veces menos (953 bytes frente a 2730), y eso que sus 953 bytes incluyen unos cientos de cabecera y tablas. No es mala suerte, es la diferencia entre las dos ideas:

- **La SVD tiene que guardar su propia base.** Los vectores **u**ᵢ y **v**ᵢ son distintos para cada imagen, y son la mayor parte de los bytes: 128 por término frente a uno solo para σᵢ. JPEG usa una base **fija**, la transformada discreta del coseno (DCT), conocida de antemano por el compresor y el descompresor, y solo guarda los coeficientes. La DCT es una prima real de la DFT del capítulo 5 de *Señales y control*: descompone cada bloque en cosenos de frecuencias crecientes en horizontal y en vertical.
- **JPEG trabaja por bloques de 8 × 8.** Una raya diagonal estropea solo los bloques por los que pasa; en la SVD de la imagen entera, la raya obliga a añadir términos que ocupan toda la imagen.
- **JPEG aprovecha cómo ve el ojo**: cuantiza mucho más las frecuencias altas, que se notan menos, y después comprime los coeficientes, casi todos cero, con un código de longitud variable (Huffman). La SVD no sabe nada del ojo: minimiza el error cuadrático, que no es lo que nota una persona.

Eckart-Young dice que la SVD es la **mejor** aproximación de rango k, pero el rango no es lo que cuesta guardar. Donde la SVD sí gana es cuando la base se aprovecha muchas veces: muchas imágenes parecidas que comparten la misma base (las «caras propias» de los primeros sistemas de reconocimiento facial, que son el PCA del capítulo 21 de miles de fotos), matrices que no son imágenes y no tienen una base natural (los pesos de una red neuronal, una tabla de usuarios por productos), o cuando lo que interesa no es ocupar poco sino entender la estructura: qué dirección pesa más y cuánto.

## Para ir más allá

- **Elegir k por calidad, no por bytes.** Añade `comprimir_hasta(imagen, error_max)` que use `rango_para` y guarde el k necesario. ¿Cuántos bytes hacen falta para un 2 % de error?
- **Bits variables.** Los últimos términos aportan poco: guárdalos con 4 bits en vez de 8. Mide el error y los bytes: ¿mejora la curva de la figura?
- **Por bloques.** Divide la imagen en bloques de 16 × 16 y comprime cada uno con su propia SVD y su propio k. La raya diagonal deja de estropear las zonas lisas, que se conforman con k = 1 o 2. Es el primer paso hacia lo que hace JPEG.
- **Color.** Una imagen en color son tres matrices. Comprímelas por separado, o pasa antes de RGB a luminancia y crominancia (otro cambio de base, como los del capítulo 10) y guarda la crominancia con menos términos: el ojo es menos sensible a ella.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa (ábrela solo al terminar)</summary>

```python
import math
import random
import struct

ESCALA_8_BITS = 127


def imagen_referencia():
    """64×64 píxeles de 0 (negro) a 255 (blanco): degradado, franjas, disco, raya y textura."""
    rng = random.Random(2026)
    imagen = []
    for i in range(64):
        fila = []
        for j in range(64):
            gris = 40 + 160 * (i + j) // 126                   # degradado en diagonal
            if 8 <= i < 28 and 34 <= j < 58:
                gris = 30 if (i // 4) % 2 == 0 else 70         # franjas horizontales
            if (i - 42) ** 2 + (j - 20) ** 2 <= 13 ** 2:
                gris = 235                                     # disco claro
            if abs(i - j - 6) <= 1 and 36 <= j < 58:
                gris = 10                                      # raya diagonal
            gris += rng.randint(-6, 6)                         # textura
            fila.append(min(255, max(0, gris)))
        imagen.append(fila)
    return imagen


def escribir_pgm(ruta, imagen, maximo=255):
    alto, ancho = len(imagen), len(imagen[0])
    lineas = [f"P2\n{ancho} {alto}\n{maximo}"] + [" ".join(map(str, fila)) for fila in imagen]
    with open(ruta, "w", encoding="ascii") as f:
        f.write("\n".join(lineas) + "\n")


def _cabecera(datos):
    """Las cuatro palabras de la cabecera (sin comentarios) y dónde empiezan los píxeles."""
    palabras, i = [], 0
    while len(palabras) < 4:
        if i >= len(datos):
            raise ValueError("cabecera PGM incompleta")
        if datos[i:i + 1] == b"#":
            i = datos.find(b"\n", i) + 1 or len(datos)
        elif datos[i:i + 1].isspace():
            i += 1
        else:
            fin = i
            while fin < len(datos) and not datos[fin:fin + 1].isspace():
                fin += 1
            palabras.append(datos[i:fin])
            i = fin
    return palabras, i + 1


def leer_pgm(ruta):
    with open(ruta, "rb") as f:
        datos = f.read()
    (magia, ancho, alto, maximo), inicio = _cabecera(datos)
    ancho, alto = int(ancho), int(alto)
    if magia == b"P5" and int(maximo) < 256:
        valores = list(datos[inicio:inicio + ancho * alto])
    elif magia == b"P2":
        valores = [int(t) for t in datos[inicio:].split()]
    else:
        raise ValueError(f"formato PGM no admitido: {magia!r}")
    if len(valores) != ancho * alto:
        raise ValueError("faltan o sobran píxeles")
    return [valores[i * ancho:(i + 1) * ancho] for i in range(alto)]


def svd(a, tol=1e-12, max_barridos=40):
    m, n = len(a), len(a[0])
    cols = [[float(a[i][j]) for i in range(m)] for j in range(n)]
    v = [[float(i == j) for i in range(n)] for j in range(n)]
    for _ in range(max_barridos):
        giros = 0
        for p in range(n - 1):
            for q in range(p + 1, n):
                x, y = cols[p], cols[q]
                alfa, beta = sum(t * t for t in x), sum(t * t for t in y)
                gamma = sum(e * f for e, f in zip(x, y))
                if abs(gamma) <= tol * math.sqrt(alfa * beta):
                    continue
                zeta = (beta - alfa) / (2 * gamma)
                t = math.copysign(1.0, zeta) / (abs(zeta) + math.sqrt(1 + zeta * zeta))
                c = 1 / math.sqrt(1 + t * t)
                s = c * t
                for mat in (cols, v):
                    xp, xq = mat[p], mat[q]
                    mat[p] = [c * e - s * f for e, f in zip(xp, xq)]
                    mat[q] = [s * e + c * f for e, f in zip(xp, xq)]
                giros += 1
        if giros == 0:
            break
    else:
        raise ArithmeticError("Jacobi no ha convergido")
    sigma = [math.sqrt(sum(t * t for t in col)) for col in cols]
    orden = sorted(range(n), key=lambda j: -sigma[j])
    u = [[x / sigma[j] for x in cols[j]] for j in orden]
    return u, [sigma[j] for j in orden], [v[j] for j in orden]


def _suma_de_productos(columnas, filas, m, n):
    """Σ columnaᵢ·filaᵢᵀ, redondeada y recortada a píxeles de 0 a 255."""
    salida = [[0.0] * n for _ in range(m)]
    for a, b in zip(columnas, filas):
        for i in range(m):
            fila, ai = salida[i], a[i]
            for j in range(n):
                fila[j] += ai * b[j]
    return [[min(255, max(0, round(x))) for x in fila] for fila in salida]


def aproximar(u, s, v, k):
    escaladas = [[sk * x for x in uk] for uk, sk in zip(u[:k], s[:k])]
    return _suma_de_productos(escaladas, v[:k], len(u[0]), len(v[0]))


def rango_para(s, error_max):
    total = sum(x * x for x in s)
    resto = total
    for k in range(len(s)):
        if math.sqrt(max(resto, 0.0) / total) <= error_max:
            return k
        resto -= s[k] * s[k]
    return len(s)


def _cuantizar(vector):
    escala = max(abs(x) for x in vector) / ESCALA_8_BITS or 1.0
    escala = struct.unpack("<f", struct.pack("<f", escala))[0]
    return escala, bytes(round(x / escala) & 0xFF for x in vector)


def comprimir(imagen, k):
    u, s, v = svd(imagen)
    partes = [b"SVDK", struct.pack("<HHH", len(imagen), len(imagen[0]), k)]
    for uk, sk, vk in zip(u[:k], s[:k], v[:k]):
        raiz = math.sqrt(sk)
        ea, qa = _cuantizar([raiz * x for x in uk])
        eb, qb = _cuantizar([raiz * x for x in vk])
        partes += [struct.pack("<ff", ea, eb), qa, qb]
    return b"".join(partes)


def descomprimir(datos):
    if datos[:4] != b"SVDK":
        raise ValueError("no es un fichero SVDK")
    m, n, k = struct.unpack_from("<HHH", datos, 4)
    pos, columnas, filas = 10, [], []
    for _ in range(k):
        ea, eb = struct.unpack_from("<ff", datos, pos)
        columnas.append([ea * x for x in struct.unpack_from(f"<{m}b", datos, pos + 8)])
        filas.append([eb * x for x in struct.unpack_from(f"<{n}b", datos, pos + 8 + m)])
        pos += 8 + m + n
    return _suma_de_productos(columnas, filas, m, n)


print(comprobar(imagen_referencia, escribir_pgm, leer_pgm, svd, aproximar, rango_para, comprimir, descomprimir))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **La cabecera se recorre byte a byte** y el fichero se lee en binario. Partir por blancos con `split()` funciona con P2, pero en P5 un píxel que valga 32 es un espacio y desplazaría todos los demás. `datos[i:i + 1]` (un trozo) en vez de `datos[i]` (un entero) permite usar `isspace()` y comparar con `b"#"`.
- **`aproximar` es la suma de productos exteriores** (capítulo 4): k·m·n multiplicaciones, 82.000 para k = 20. Calcular la matriz entera U·Σ·Vᵀ con k = 64 y luego tirar columnas sería más caro y no tendría sentido.
- **`rango_para` usa `max(resto, 0.0)`**: al restar los σᵢ² uno a uno, el resto final puede salir −10⁻¹² en vez de 0 por el redondeo, y `math.sqrt` de un negativo lanza una excepción.
- **La cuantización casi no se nota hasta k = 30**: con 8 bits, el error de cada término es del orden de 1/254 de su mayor valor, mucho menor que lo que se tira al truncar la SVD. A partir de k = 40 empieza a pesar (0,97 % de error frente al 0,84 % sin cuantizar), porque la suma de muchos términos pequeños acumula sus errores de redondeo.

</details>
