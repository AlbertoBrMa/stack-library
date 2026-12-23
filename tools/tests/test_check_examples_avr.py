import os
import shutil
from pathlib import Path

import avr_directives
import check_examples_avr
import pytest

FENCE = "```"
SIMAVR = Path(os.environ.get("SIMAVR_DIR", Path.home() / ".local/src/simavr"))
needs_simavr = pytest.mark.skipif(
    shutil.which("avr-gcc") is None or not list((SIMAVR / "simavr").glob("obj-*/libsimavr.a")),
    reason="no están avr-gcc o simavr compilado",
)

UART = """// archivo: uart.h
#include <avr/io.h>
#include <stdio.h>
static int put(char c, FILE *s) { (void)s; while (!(UCSR0A & _BV(UDRE0))) {} UDR0 = c; return 0; }
static int get(FILE *s) { (void)s; while (!(UCSR0A & _BV(RXC0))) {} return UDR0; }
static FILE io = FDEV_SETUP_STREAM(put, get, _FDEV_SETUP_RW);
static inline void uart_init(void) {
    UBRR0 = 103;
    UCSR0B = _BV(TXEN0) | _BV(RXEN0);
    stdout = stdin = &io;
}"""

SUM = """#include "uart.h"
int main(void) {
    uart_init();
    uint8_t a = 200, b = 100;
    printf("%u\\n", (uint8_t)(a + b));  // => {expected}
}"""


def run_main(tmp_path: Path, capsys: pytest.CaptureFixture[str], *blocks: str) -> tuple[int, str]:
    chapter = tmp_path / "01-test.md"
    body = "\n".join(f"{FENCE}avr\n{block}\n{FENCE}\n" for block in (UART, *blocks))
    chapter.write_text(f"# T\n\n{body}", encoding="utf-8")
    code = check_examples_avr.main([str(SIMAVR), str(chapter)])
    return code, capsys.readouterr().out


def test_parse_block_turns_directives_into_bench_options() -> None:
    code = "\n".join(
        [
            "// adc: ADC0 = 2,5 V; ADC3 = 800 mV @ 2 ms",
            "// entrada: PD2 = 1; PD2 = 0 @ 1 ms",
            "// f_cpu: 8 MHz",
            "// puente: PD6 -> PB0",
            "// spi: 74hc595 latch=PB2 salida=PD",
            "int main(void) {}",
        ]
    )
    block = avr_directives.parse_block(0, code)
    assert block.frequency == 8_000_000
    assert block.bench == [
        *["-a", "0=2500@0", "-a", "3=800@16000"],
        *["-e", "D2=1@0", "-e", "D2=0@8000"],
        *["-p", "D6:B0", "-x", "595:B2:D"],
    ]


@pytest.mark.parametrize(
    "directive",
    ["// adc: A0 = 1 V", "// entrada: PD9 = 1", "// puente: PD6 PB0", "// spi: 595", "// pwm: 1"],
)
def test_parse_block_rejects_bad_directives(directive: str) -> None:
    with pytest.raises(ValueError, match="no válido"):
        avr_directives.parse_block(0, f"{directive}\nint main(void) {{}}")


@needs_simavr
def test_main_accepts_a_correct_value(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run_main(tmp_path, capsys, SUM.replace("{expected}", "44"))
    assert code == 0, out


@needs_simavr
def test_main_reports_a_wrong_value(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run_main(tmp_path, capsys, SUM.replace("{expected}", "300"))
    assert code == 1
    assert "esperado: '300' | obtenido: '44'" in out


@needs_simavr
def test_main_reports_compile_errors(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run_main(tmp_path, capsys, "int main(void) { int sin_usar; }")
    assert code == 1
    assert "ERROR AL COMPILAR bloque 1" in out


@needs_simavr
def test_main_fails_when_the_program_never_ends(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    forever = "#include <avr/interrupt.h>\nint main(void) { sei(); for (;;) {} }"
    code, out = run_main(tmp_path, capsys, forever)
    assert code == 1
    assert "no termina" in out
    code, out = run_main(tmp_path, capsys, f"// simular: 5 ms\n{forever}")
    assert code == 0, out


@needs_simavr
def test_main_wires_inputs_adc_and_uart(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    program = """// entrada: PD2 = 0; PD2 = 1 @ 1 ms
// adc: ADC1 = 1 V; ADC1 = 2 V @ 1 ms
// uart-entrada: hola\\n
#include "uart.h"
#include <util/delay.h>
int main(void) {
    uart_init();
    PORTD |= _BV(PD2);
    printf("%d\\n", !!(PIND & _BV(PD2)));  // => 0
    _delay_ms(2);
    printf("%d\\n", !!(PIND & _BV(PD2)));  // => 1
    ADMUX = _BV(REFS0) | 1;
    ADCSRA = _BV(ADEN) | _BV(ADSC) | 7;
    while (ADCSRA & _BV(ADSC)) {}
    printf("%u\\n", ADC);  // => 409
    char text[8];
    printf("%s", fgets(text, sizeof text, stdin));  // => hola
}"""
    code, out = run_main(tmp_path, capsys, program)
    assert code == 0, out


@needs_simavr
def test_main_wires_bridges_spi_and_i2c(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    program = """// puente: PB2 -> PD7
// spi: eco
// i2c-eeprom: 0x50
#include "uart.h"
#include <util/twi.h>
static uint8_t twi(uint8_t control) {
    TWCR = control | _BV(TWINT) | _BV(TWEN);
    while (!(TWCR & _BV(TWINT))) {}
    return TW_STATUS;
}
int main(void) {
    uart_init();
    DDRB = _BV(PB2) | _BV(PB3) | _BV(PB5);
    PORTB |= _BV(PB2);
    __asm__ volatile("nop\\n nop");
    printf("%d\\n", !!(PIND & _BV(PD7)));  // => 1
    SPCR = _BV(SPE) | _BV(MSTR);
    SPDR = 0xA5;
    while (!(SPSR & _BV(SPIF))) {}
    printf("%02X\\n", SPDR);  // => A5
    TWBR = 72;
    twi(_BV(TWSTA));
    TWDR = 0x50 << 1;
    printf("%02X\\n", twi(0));  // => 18
    TWCR = _BV(TWINT) | _BV(TWEN) | _BV(TWSTO);  // tras STOP, TWINT no vuelve a activarse
}"""
    code, out = run_main(tmp_path, capsys, program)
    assert code == 0, out


@needs_simavr
def test_main_accepts_many_timed_inputs(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # simavr solo tiene 64 temporizadores: la agenda del banco usa uno para todos los sucesos.
    toggles = "; ".join(f"PD2 = {n % 2} @ {n * 10} us" for n in range(1, 201))
    program = f"""// entrada: PD2 = 0; {toggles}
#include "uart.h"
int main(void) {{
    uart_init();
    uint8_t last = 0;
    uint16_t changes = 0;
    for (uint16_t i = 0; i < 20000; i++) {{
        uint8_t now = PIND & _BV(PD2);
        if (now != last) {{
            changes++;
            last = now;
        }}
    }}
    printf("%u\\n", changes);  // => 200
}}"""
    code, out = run_main(tmp_path, capsys, program)
    assert code == 0, out


@needs_simavr
def test_main_survives_a_watchdog_reset(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # Tras el reinicio siguen llegando las entradas programadas y // simular: sigue contando.
    program = """// simular: 100 ms
// entrada: PD2 = 0; PD2 = 1 @ 60 ms
#include "uart.h"
#include <avr/wdt.h>
int main(void) {
    uint8_t reset_by_watchdog = MCUSR & _BV(WDRF);
    MCUSR = 0;
    wdt_disable();
    uart_init();
    if (!reset_by_watchdog) {
        printf("arranque\\n");  // => arranque
        wdt_enable(WDTO_15MS);
        for (;;) {
            __asm__ volatile("nop");
        }
    }
    printf("reinicio\\n");  // => reinicio
    while (!(PIND & _BV(PD2))) {}
    printf("PD2 alto\\n");  // => PD2 alto
    for (;;) {
        __asm__ volatile("nop");
    }
}"""
    code, out = run_main(tmp_path, capsys, program)
    assert code == 0, out


@needs_simavr
def test_main_checks_aux_sources_with_f_cpu(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Un .c auxiliar que incluye uart.h (y con él util/setbaud.h) necesita F_CPU.
    aux = '// archivo: saludo.c\n#include "uart.h"\nvoid saludar(void) { printf("hola\\n"); }'
    program = """// con: saludo.c
#include "uart.h"
void saludar(void);
int main(void) {
    uart_init();
    saludar();  // => hola
}"""
    code, out = run_main(tmp_path, capsys, aux, program)
    assert code == 0, out
