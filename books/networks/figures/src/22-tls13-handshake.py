"""Capítulo 22: el handshake de TLS 1.3, con una sola ida y vuelta antes de los datos."""

from figures.networks_ladder import Arrow, Step, ladder

C, S = "Cliente", "Servidor"


def draw() -> str:
    return ladder(
        [C, S],
        [
            Step(Arrow(C, S, "ClientHello",
                       "versiones, cipher suites, key_share,\nSNI, ALPN, algoritmos de firma")),
            Step(Arrow(S, C, "ServerHello", "key_share")),
            Step(divider="a partir de aquí, todo cifrado"),
            Step(Arrow(S, C, "EncryptedExtensions", "ALPN…", highlight=True)),
            Step(Arrow(S, C, "Certificate", highlight=True)),
            Step(Arrow(S, C, "CertificateVerify", highlight=True)),
            Step(Arrow(S, C, "Finished", highlight=True)),
            Step(Arrow(C, S, "Finished", highlight=True)),
            Step(Arrow(C, S, "datos de la aplicación", both=True, highlight=True, mono=False)),
        ],
        spacing=320,
    )
