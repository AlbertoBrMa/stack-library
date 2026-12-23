from pathlib import Path

import avr_directives
import check_examples_avr
import pytest
from test_check_examples_avr import needs_simavr, run_main


def test_uart_text_translates_escapes() -> None:
    assert avr_directives.uart_text("hola\\r\\n") == "hola\r\n"


@pytest.mark.parametrize("value", ["café", "a\\x00b", "\\xe9"])
def test_uart_text_rejects_what_argv_cannot_carry(value: str) -> None:
    # El banco recibe el texto por argv: ni bytes nulos ni caracteres fuera de ASCII.
    with pytest.raises(ValueError, match="no válido"):
        avr_directives.uart_text(value)


def test_cycles_accepts_greek_mu() -> None:
    micro = avr_directives.cycles(16_000_000, "500 \u03bcs")
    assert micro == avr_directives.cycles(16_000_000, "500 us")


def test_strip_directives_removes_every_leading_directive() -> None:
    code = "// cc: -DX=1\n// archivo: a.h\n// otra cosa\nint x;"
    assert check_examples_avr.strip_directives(code) == "// otra cosa\nint x;"


@needs_simavr
def test_main_keeps_driven_pins_after_a_watchdog_reset(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # El reinicio pone a cero PIND, pero el circuito externo sigue fijando PD2 a 1.
    program = """// simular: 60 ms
// entrada: PD2 = 1
#include "uart.h"
#include <avr/wdt.h>
int main(void) {
    uint8_t reset_by_watchdog = MCUSR & _BV(WDRF);
    MCUSR = 0;
    wdt_disable();
    uart_init();
    if (!reset_by_watchdog) {
        printf("%d\\n", (PIND >> PD2) & 1);  // => 1
        wdt_enable(WDTO_15MS);
        for (;;) {
            __asm__ volatile("nop");
        }
    }
    printf("%d\\n", (PIND >> PD2) & 1);  // => 1
    for (;;) {
        __asm__ volatile("nop");
    }
}"""
    code, out = run_main(tmp_path, capsys, program)
    assert code == 0, out
