# Qué es una red

Escribes una URL, pulsas Intro y en unas décimas de segundo tienes la página. Entre medias, tu ordenador ha preguntado a otra máquina qué dirección corresponde a ese nombre, ha abierto una conexión con un servidor que puede estar a miles de kilómetros, ha negociado claves para cifrar, ha pedido la página y la ha recibido troceada en cientos de paquetes que han cruzado una docena de routers, cables de cobre, fibra y quizá el aire de tu casa. Nada de eso es magia, y casi todo es visible si sabes dónde mirar.

Este capítulo es el mapa a vista de pájaro: las fases de una petición web, medidas; por qué internet trocea los mensajes en paquetes; las **capas** y la **encapsulación**, la idea que organiza todo lo demás; quién decide los protocolos; y por qué la velocidad de la luz es un límite que notas cada día. Los ejemplos ejecutables usan solo `localhost`; lo que sale a internet va con la salida real de mi máquina.

## Qué pasa al escribir una URL

`curl` puede decirte cuánto tarda cada fase de una petición con la opción `-w` (*write-out*). Una petición a una página de la Wikipedia en español desde mi casa, por cable:

```bash
curl -s -o /dev/null -w 'dns:     %{time_namelookup}\ntcp:     %{time_connect}\ntls:     %{time_appconnect}\nttfb:    %{time_starttransfer}\ntotal:   %{time_total}\nip:      %{remote_ip}\nhttp:    %{http_version}\nbytes:   %{size_download}\n' https://es.wikipedia.org/wiki/Internet
```

```text
dns:     0.028891
tcp:     0.076415
tls:     0.129528
ttfb:    0.189588
total:   0.413788
ip:      185.15.58.224
http:    2
bytes:   537148
```

Los tiempos están en segundos y son **acumulados**: cada uno cuenta desde el principio. Restando, salen las fases:

| Fase | Qué ocurre | Tiempo | Capítulos |
|---|---|---|---|
| DNS | Traducir `es.wikipedia.org` a una dirección IP | 29 ms | 18 y 19 |
| TCP | Abrir una conexión fiable con el servidor (*handshake*) | 48 ms | 12 a 17 |
| TLS | Acordar claves y comprobar el certificado del servidor | 53 ms | 21 y 22 |
| Espera | Enviar la petición HTTP y esperar el primer byte | 60 ms | 20 |
| Transferencia | Recibir los 537 KB de la página | 224 ms | 14 y 15 |

Por debajo hay piezas que `curl` no mide: la tarjeta de red que pone bits en el cable (capítulo 2), los routers que pasan cada paquete de mano en mano hasta Marsella, donde está el centro de datos de la Wikimedia que me tocó (capítulos 5 a 10), y el router de casa que traduce mi dirección privada a la pública (capítulo 8).

Las tres fases del medio duran unos 50 ms cada una, y casi nada de ese tiempo es trabajo de nadie: es lo que tarda un mensaje en ir hasta Marsella y volver, el **RTT** (*round-trip time*). TCP cuesta un viaje de ida y vuelta, TLS 1.3 otro y la petición otro. Primera lección del libro: **muchas veces lo que cuesta no son los bytes sino las idas y vueltas**.

## Paquetes, no circuitos

La red telefónica clásica funcionaba por **conmutación de circuitos**: al marcar, las centrales reservaban un camino de extremo a extremo con una capacidad fija (64 kbit/s por llamada en la telefonía digital) durante toda la conversación. Es perfecto para la voz, que ocupa el canal de forma continua, y un despilfarro para los ordenadores, que hablan a ráfagas: una página web son unos cientos de milisegundos de datos y luego minutos de silencio mientras lees. Con circuitos, ese silencio tendría la línea reservada sin usarla.

A principios de los años sesenta, Paul Baran (en RAND, en Estados Unidos) y Donald Davies (en el National Physical Laboratory británico) propusieron por separado la alternativa: **trocear los mensajes en paquetes** pequeños, cada uno con la dirección de destino escrita, y que cada nodo de la red los reenvíe en cuanto pueda, compartiendo los enlaces con los paquetes de todos los demás. Davies acuñó la palabra «paquete». ARPANET, la antecesora de internet, envió sus primeros paquetes en 1969. Las ventajas son enormes:

- **Multiplexación estadística**: mientras tú lees, tu parte del cable la usa otro.
- **Robustez**: si un enlace cae, los paquetes siguientes van por otro camino.
- **Segmentación**: un paquete pequeño se reenvía antes de que llegue el resto del mensaje.

El precio también es real: como los enlaces se comparten sin reserva, los paquetes pueden **esperar en colas**, **perderse** si una cola se llena, **llegar desordenados** si toman caminos distintos o **duplicarse**. IP, el protocolo que mueve los paquetes por internet, no promete nada de eso: hace lo que puede (*best effort*). La fiabilidad la construye TCP encima, en los extremos (capítulo 14).

La segmentación merece una cuenta. Un router recibe un paquete entero antes de reenviarlo (*store and forward*). Si mandas un mensaje de 1 MB como un único bloque por tres enlaces de 100 Mbit/s, cada router espera a tenerlo entero; troceado en paquetes, el primer router ya reenvía el primer paquete mientras recibe el segundo, como una cadena de montaje:

```python
import math

def tiempo_ms(bytes_totales, enlaces, mbit_s, tam_paquete):
    """Tiempo de transmisión de extremo a extremo (sin propagación ni colas)."""
    paquetes = math.ceil(bytes_totales / tam_paquete)
    t_paquete = tam_paquete * 8 / (mbit_s * 1e6)        # segundos por paquete y enlace
    # el último paquete sale tras todos los demás y luego cruza los enlaces restantes
    return (paquetes + enlaces - 1) * t_paquete * 1000

mensaje = 1_000_000
print(f"{tiempo_ms(mensaje, 3, 100, mensaje):.1f} ms")  # => 240.0 ms
print(f"{tiempo_ms(mensaje, 3, 100, 1500):.1f} ms")  # => 80.3 ms
print(math.ceil(mensaje / 1500))  # => 667
```

Con un bloque, 240 ms (80 ms por enlace, tres veces); con 667 paquetes de 1500 bytes, poco más que un solo enlace. Por eso ningún protocolo de internet manda «el mensaje entero» de un tirón.

## Las capas

Para que tu navegador hable con un servidor hay que resolver muchos problemas distintos: convertir bits en señales eléctricas o de radio, saber a qué máquina de un cable va cada trama, encontrar un camino entre millones de redes, repartir los datos entre los programas de cada máquina, recuperarse de las pérdidas y, por fin, decir «dame esta página». Meter todo en un único protocolo sería inmanejable. La solución es la misma que en el software: **dividir en capas**, cada una con una responsabilidad, que usa los servicios de la de abajo y se los ofrece a la de arriba sin saber cómo están hechas.

El modelo que describe internet es el de **TCP/IP**. Los RFC que lo fijaron (RFC 1122, de 1989) hablan de cuatro capas; los libros de texto suelen separar la de enlace en dos, y yo usaré esas cinco:

| Capa | Problema que resuelve | Ejemplos | Dirección | Unidad |
|---|---|---|---|---|
| 5. Aplicación | Qué se dicen los programas | HTTP, DNS, SSH, SMTP | URL, nombre | mensaje |
| 4. Transporte | De proceso a proceso, fiabilidad | TCP, UDP, QUIC | puerto | segmento / datagrama |
| 3. Red | De máquina a máquina, a través de muchas redes | IPv4, IPv6, ICMP | IP | paquete |
| 2. Enlace | Entre vecinos del mismo medio | Ethernet, Wi-Fi | MAC | trama |
| 1. Física | Bits como señales | cobre, fibra, radio | — | bit |

El modelo **OSI** de la ISO (1984) tiene siete: añade **sesión** y **presentación** entre transporte y aplicación. Sus protocolos perdieron frente a TCP/IP, pero su numeración sobrevive en el vocabulario: un «balanceador de capa 4» reparte conexiones TCP sin mirar su contenido y uno «de capa 7» lee las peticiones HTTP (capítulo 24). Las capas 5 y 6 no tienen equivalente limpio en internet: TLS hace cosas de las dos.

¿Por qué separar? Porque cada capa puede cambiar sin tocar las demás. Tu código de FastAPI funciona igual por Wi-Fi, por cable o por 5G, y HTTP/3 cambió TCP por QUIC sin cambiar la semántica de HTTP. La idea clave de diseño de internet es que **la capa de red es la cintura estrecha**: por encima y por debajo hay decenas de protocolos, pero todos pasan por IP, que es mínimo y no promete casi nada. A esa idea se le llama a menudo «principio de extremo a extremo»: la inteligencia (fiabilidad, cifrado, control de congestión) va en las máquinas de los extremos, y los routers del medio solo reenvían.

Como toda abstracción, tiene fugas: la MTU de la capa de enlace condiciona cuánto mete TCP en cada segmento (capítulo 2) y el NAT de la capa de red rompe las conexiones entrantes (capítulo 8).

## La encapsulación

Las capas se componen **envolviendo**: cada una toma lo que le da la de arriba como una carga opaca de bytes, le pone delante su **cabecera** (a veces también una cola detrás) y se lo pasa a la de abajo. En el receptor se hace al revés: cada capa lee su cabecera, la quita y entrega el resto a la de arriba que indica un campo de la cabecera (el EtherType de Ethernet dice «esto es IPv4», el campo protocolo de IPv4 dice «esto es TCP», el puerto de TCP dice «esto es para el proceso que escucha en el 443»).

Una trama Ethernet que lleva un trozo de respuesta HTTPS, con los tamaños típicos en Linux:

![Diagrama de una trama Ethernet que lleva un trozo de respuesta HTTPS, como una fila de casillas de izquierda a derecha: cabecera Ethernet (14 B: MAC y tipo), cabecera IPv4 (20 B: direcciones IP, TTL…), cabecera TCP (32 B: puertos, números de secuencia y ACK…), cabecera de registro TLS (5 B: tipo y longitud), datos de la aplicación (HTTP cifrado más 17 B de TLS) y FCS (4 B, el CRC32). Una llave bajo las casillas que van de IPv4 a los datos de la aplicación marca el paquete IP: hasta 1500 B, la MTU.](figures/01-encapsulation.svg "Cada capa envuelve la carga de la de arriba")

La cabecera TCP mide 20 bytes más opciones; Linux manda por defecto la opción de marcas de tiempo, que ocupa 12, de ahí los 32 (capítulo 13). Los 17 bytes de TLS 1.3 son un byte con el tipo real del registro y 16 de la etiqueta de autenticación (capítulo 22). Y en el cable, además, cada trama va precedida por 8 bytes de preámbulo y seguida de un silencio obligatorio equivalente a 12 bytes (capítulo 2). ¿Cuánto de lo que circula por el cable son datos tuyos?

```python
MTU = 1500                    # carga máxima de una trama Ethernet: el paquete IP
ip, tcp, tls = 20, 32, 5 + 17
ethernet = 14 + 4             # cabecera + FCS
en_el_cable = 8 + 12          # preámbulo + hueco entre tramas

datos = MTU - ip - tcp - tls
total = MTU + ethernet + en_el_cable
print(datos)  # => 1426
print(f"{datos / total:.1%}")  # => 92.7%
```

Con paquetes llenos, algo más del 7 % del cable se va en sobres. Con paquetes pequeños, la proporción se dispara: un ACK de TCP sin datos ocupa 90 bytes de cable (una trama de 70 más preámbulo y hueco) para no llevar ni un byte de aplicación. En el capítulo 4 construirás y leerás estas cabeceras byte a byte.

## Quién decide los protocolos

Que una máquina en Japón y otra en España se entiendan exige que las dos implementen exactamente lo mismo. Eso lo escriben, sobre todo, tres tipos de organizaciones:

- El **IETF** (*Internet Engineering Task Force*) se ocupa de la capa de red hacia arriba: IP, TCP, UDP, DNS, TLS, HTTP, QUIC. No tiene socios: cualquiera puede participar en sus listas de correo y reuniones. Sus documentos son los **RFC** (*Request for Comments*), numerados y publicados por el RFC Editor. El RFC 1 es de abril de 1969; hoy pasan de nueve mil.
- El **IEEE** estandariza la capa de enlace y la física: Ethernet es la familia 802.3 y Wi-Fi la 802.11.

El lema del IETF lo resumió David Clark en 1992: *«We reject: kings, presidents and voting. We believe in: rough consensus and running code»*: se decide por **consenso aproximado**, no por votación, y cuentan las implementaciones que interoperan. 

Dos detalles para leerlos bien. Primero, **un RFC publicado nunca cambia**: si hay que corregirlo, sale otro que lo deja obsoleto. TCP se definió en el RFC 793 (1981) y en 2022 el RFC 9293 lo sustituyó, recogiendo cuarenta años de correcciones. Segundo, **no todo RFC es un estándar** (los hay informativos, experimentales y hasta de broma cada 1 de abril); lo normativo se escribe con **MUST**, **SHOULD** y **MAY** (RFC 2119). En el libro distinguiré lo que exige un RFC (una garantía), lo que hace Linux (documentado en `man 7 tcp` y similares; puede cambiar con la versión) y lo que pasa en mi máquina (un ejemplo).

## Latencia y ancho de banda

Hay dos números que describen un enlace y se confunden constantemente:

- **Ancho de banda** (*bandwidth*): cuántos bits por segundo caben. Es lo que anuncian las operadoras («1 Gbit/s»).
- **Latencia**: cuánto tarda un bit en llegar. Se suele medir como RTT, el tiempo de ida y vuelta.

La latencia de un paquete es la suma de cuatro retardos: **propagación** (lo que tarda la señal en recorrer la distancia), **transmisión** (poner todos los bits del paquete en el cable: 1500 bytes a 1 Gbit/s son 12 µs), **cola** (esperar detrás de otros paquetes en cada router) y **procesamiento** (decidir adónde va: microsegundos). En distancias largas manda la propagación, y esa tiene un suelo físico. La luz en la fibra óptica no va a 300 000 km/s sino a unos dos tercios de esa velocidad, alrededor de **200 000 km/s**, porque el vidrio tiene un índice de refracción de aproximadamente 1,5. Calcula el mínimo entre Madrid y Nueva York por el camino más corto sobre la esfera:

```python
import math

def distancia_km(lat1, lon1, lat2, lon2):
    """Distancia por la superficie de la Tierra (fórmula del semiverseno)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))

km = distancia_km(40.4168, -3.7038, 40.7128, -74.0060)   # Madrid → Nueva York
FIBRA = 200_000                                           # km/s
print(f"{km:.0f} km")  # => 5768 km
print(f"RTT mínimo: {2 * km / FIBRA * 1000:.1f} ms")  # => RTT mínimo: 57.7 ms
```

Casi 58 ms de ida y vuelta que ningún avance técnico va a quitar, y en la realidad son más: los cables no siguen la línea recta y se suman colas y routers. Lo puedes medir. La Wikimedia tiene un centro de datos en Marsella y otro en Ashburn (Virginia, cerca de Washington). Forzando con `--resolve` la dirección de cada uno, tres peticiones a cada uno desde mi casa:

```bash
curl -s -o /dev/null --resolve es.wikipedia.org:443:208.80.154.224 \
     -w 'tcp=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer}\n' \
     https://es.wikipedia.org/wiki/Internet
```

```text
185.15.58.224 tcp=0.045366 tls=0.095060 ttfb=0.149076   (Marsella)
185.15.58.224 tcp=0.049592 tls=0.098859 ttfb=0.154778
185.15.58.224 tcp=0.043911 tls=0.095009 ttfb=0.151541
208.80.154.224 tcp=0.115928 tls=0.231077 ttfb=0.363831  (Ashburn)
208.80.154.224 tcp=0.118937 tls=0.238161 ttfb=0.371643
208.80.154.224 tcp=0.115122 tls=0.235950 ttfb=0.367971
```

(He añadido la dirección delante de cada línea y el nombre de la ciudad.) El patrón es exacto: TCP termina tras **un RTT** (unos 45 ms a Marsella, 116 ms a Virginia), TLS tras **dos** y el primer byte llega tras **tres**, más un poco de trabajo del servidor. Con el servidor al otro lado del Atlántico, la misma página tarda 220 ms más en empezar a llegar sin que haya cambiado ni un bit del ancho de banda. `ping` da la misma cifra: 117 ms de media a Ashburn y 44 ms a Marsella. Por esto existen las CDN, que ponen copias del contenido cerca de los usuarios (capítulo 24), y por esto TLS 1.3 y QUIC se diseñaron para ahorrar idas y vueltas (capítulos 20 y 22).

El ancho de banda no arregla la latencia. Una respuesta de 100 KB con tres RTT antes del primer byte:

```python
def carga_ms(kb, rtt_ms, mbit_s, rtts=3):
    return rtts * rtt_ms + kb * 8 / (mbit_s * 1000) * 1000

for mbit_s in (100, 1000):
    print(mbit_s, f"{carga_ms(100, 116, mbit_s):.1f} ms")
```

```text
100 356.0 ms
1000 348.8 ms
```

Multiplicar por diez la velocidad de la conexión ahorra un 2 %. (Y es optimista: el *slow start* de TCP añade más RTT, capítulo 15.) Un último concepto une los dos números: el **producto ancho de banda por retardo**, los bits que hay «en vuelo» dentro del cable en cada instante. A 1 Gbit/s y 116 ms de RTT son unos 14,5 MB: para aprovechar el enlace, el emisor tiene que poder tener esos bytes enviados y sin confirmar. De eso tratan las ventanas de TCP (capítulos 14 y 15).

## El mapa del libro

Este libro sigue el recorrido de la primera sección, de abajo arriba:

- **I. Los cimientos.** Ethernet y Wi-Fi, los *sockets* y cómo leer paquetes.
- **II. IP.** Direcciones, ARP y DHCP, enrutamiento, NAT, IPv6 y BGP. Proyecto: un router de juguete.
- **III. Transporte.** UDP y TCP: conexión, fiabilidad, congestión y programación con sockets. Proyecto: TCP fiable sobre UDP.
- **IV. Las aplicaciones.** DNS (con un resolutor propio), HTTP visto desde la red, la criptografía de TLS y TLS 1.3.
- **V. Redes en la práctica.** Las redes de Linux bajo Docker, proxies y CDN, diagnóstico, y un proyecto final que recorre una URL midiendo cada fase, como `curl -w`.

Doy por sabido lo de *Cómo funciona un ordenador* (orden de bytes y operaciones con bits, capítulos 2 y 5) y *Sistemas operativos* (llamadas al sistema, descriptores y `epoll`, capítulos 2, 17 y 20). La semántica de HTTP queda para el libro previsto *HTTP y APIs*, y Docker como herramienta para *Docker y contenedores*.

## Resumen

- Una petición web pasa por **DNS, TCP, TLS y HTTP**, y debajo por IP, los routers del camino y la red local. `curl -w` mide cada fase; sus tiempos son acumulados.
- Internet usa **conmutación de paquetes**: los mensajes se trocean y los enlaces se comparten sin reservas. Gana en eficiencia y robustez, y a cambio los paquetes pueden retrasarse, perderse, desordenarse o duplicarse. IP no promete nada; TCP añade la fiabilidad en los extremos.
- Las **capas** (física, enlace, red, transporte, aplicación en el modelo TCP/IP; siete en OSI) separan problemas y permiten cambiar cada una sin tocar las demás. IP es la cintura estrecha.
- **Encapsulación**: cada capa añade su cabecera y trata lo de arriba como carga. Con una MTU de 1500, una trama llena lleva unos 1426 bytes de datos de una conexión HTTPS.
- Los protocolos de internet los escribe el **IETF** en **RFC** (por consenso aproximado y código que funciona); Ethernet y Wi-Fi, el **IEEE**. Un RFC no cambia nunca: se sustituye por otro.
- **Latencia** y **ancho de banda** son cosas distintas. La propagación en fibra (≈ 200 000 km/s) pone un suelo: unos 58 ms de RTT entre Madrid y Nueva York. Cada fase de una conexión nueva cuesta al menos un RTT, y más ancho de banda no lo arregla.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que, si la operadora le sube la fibra de 300 Mbit/s a 1 Gbit/s, su API alojada en Estados Unidos responderá el triple de rápido a los usuarios españoles. ¿Tiene razón?</summary>

Casi nunca. Una petición típica a una API devuelve pocos kilobytes: el tiempo de transmisión es despreciable (10 KB a 300 Mbit/s son 0,27 ms) y lo que domina son los RTT. Con una conexión nueva hacen falta al menos tres viajes de ida y vuelta antes del primer byte (TCP, TLS 1.3 y la petición) y, entre España y la costa este de Estados Unidos, cada uno cuesta del orden de 100 ms o más (116 ms en la medida del capítulo). Además, la velocidad de su fibra solo afecta a su tramo; la de los usuarios es la que es.

Lo que ayuda: acercar el servidor (o una CDN) a los usuarios y **reutilizar conexiones** para no pagar TCP y TLS en cada petición (capítulo 16).
</details>

<details class="ej" markdown="1">
<summary>2. Calcula qué parte del cable son datos de la aplicación cuando se envían mensajes de 100 bytes por HTTPS, cada uno en su propia trama, con las mismas cabeceras del capítulo. Recuerda que una trama Ethernet mide como mínimo 64 bytes (FCS incluida).</summary>

```python
def eficiencia(carga):
    tam_trama = max(14 + ip + tcp + tls + carga + 4, 64)   # se rellena hasta 64
    return carga / (tam_trama + en_el_cable)

print(f"{eficiencia(100):.1%}")  # => 47.2%
print(f"{eficiencia(datos):.1%}")  # => 92.7%
```

Con mensajes de 100 bytes, menos de la mitad del cable son tus datos: los 92 bytes de sobres (Ethernet, IP, TCP, TLS) más los 20 de preámbulo y hueco pesan casi tanto como el mensaje. Con tramas llenas, el 92,7 %. Por eso los protocolos agrupan: TCP junta escrituras pequeñas (el algoritmo de Nagle, capítulo 14) y HTTP/2 mete varias respuestas en una conexión.
</details>

<details class="ej" markdown="1">
<summary>3. Los usuarios de tu web en Australia se quejan de que la primera carga tarda más de un segundo, aunque el servidor (en Fráncfort) responde en 20 ms. Sydney está a unos 16 500 km de Fráncfort en línea recta. Estima el tiempo mínimo antes del primer byte con una conexión nueva y di qué harías.</summary>

```python
rtt_min = 2 * 16_500 / FIBRA * 1000
print(f"{rtt_min:.0f} ms")  # => 165 ms
print(f"{3 * rtt_min + 20:.0f} ms")  # => 515 ms
```

El RTT mínimo físico ronda los 165 ms (en la práctica, más: los cables no van en línea recta). Con tres RTT más 20 ms de servidor, el primer byte tarda como poco medio segundo, y la página necesita luego más idas y vueltas. El problema es la distancia, no el servidor.

Soluciones: servir desde una región cercana o una **CDN** con nodos en Australia, que termina TCP y TLS cerca del usuario (capítulo 24), y usar HTTP/3 o la reanudación de TLS para ahorrar un RTT (capítulos 20 y 22).
</details>
