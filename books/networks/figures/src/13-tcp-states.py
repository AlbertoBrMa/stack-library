"""Capítulo 13: los estados de una conexión TCP en el saludo y en el cierre (cierra el cliente)."""

from figures.networks_ladder import Arrow, Note, Step, ladder

C, S = "cliente", "servidor"


def draw() -> str:
    return ladder(
        [C, S],
        [
            Step(notes={S: "LISTEN"}),
            Step(Arrow(C, S, "SYN"), {C: "connect()  SYN_SENT", S: "SYN_RECV"}),
            Step(Arrow(S, C, "SYN+ACK"), {C: "ESTABLISHED"}),
            Step(Arrow(C, S, "ACK"), {S: "ESTABLISHED"}),
            Step(divider="datos en los dos sentidos"),
            Step(Arrow(C, S, "FIN", highlight=True), {C: "close()  FIN_WAIT_1", S: "CLOSE_WAIT"}),
            Step(Arrow(S, C, "ACK"), {C: "FIN_WAIT_2", S: Note("(la app aún no ha cerrado)",
                                                               mono=False)}),
            Step(Arrow(S, C, "FIN", highlight=True), {S: "close()  LAST_ACK"}),
            Step(Arrow(C, S, "ACK"), {C: "TIME_WAIT", S: "CLOSED"}),
            Step(notes={C: Note("(espera 2×MSL)", mono=False)}),  # noqa: RUF001
            Step(notes={C: "CLOSED"}),
        ],
        spacing=240,
    )
