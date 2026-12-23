// Banco de pruebas para los ejemplos del ATmega328P: simula un .elf con simavr, saca la UART por
// la salida estándar y conecta lo que piden las opciones (entradas, ADC, puentes, I2C, SPI).
// Lo compila y lo llama tools/check_examples_avr.py; las opciones las genera él.
//
// banco -f <Hz> -l <ciclos> [-s] [-v <mV>] [-a <canal>=<mV>]... [-e <pin>=<0|1>@<ciclo>]...
//       [-p <pin>:<pin>]... [-u <texto>] [-i <dirección>] [-x eco|595:<pin latch>:<puerto>]
//       <firmware.elf>
// Sale con 0 si el programa termina (cli + sleep) o, con -s, si llega al límite de ciclos;
// 3 si llega al límite sin -s, 2 si el núcleo se cuelga y 4 si simavr registra errores.
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "avr_ioport.h"
#include "avr_uart.h"
#include "banco.h"
#include "sim_elf.h"

#define MAX_EVENTS 4096
#define MAX_BRIDGES 64

typedef struct {
    pin_t pin;
    int value;
} event_t;

avr_t *sim;
static event_t events[MAX_EVENTS];
static int event_count;
static event_t bridges[MAX_BRIDGES];
static int bridge_count;
static int simavr_errors;
static const char *uart_input;
static avr_cycle_count_t uart_gap;

void fail(const char *message, const char *value) {
    fprintf(stderr, "banco: %s: %s\n", message, value);
    exit(1);
}

static void logger(avr_t *avr, const int level, const char *format, va_list ap) {
    (void)avr;
    if (level > LOG_WARNING) {
        return;
    }
    if (level <= LOG_ERROR) {
        simavr_errors++;
    }
    vfprintf(stderr, format, ap);
}

// "D2" -> el pin 2 del puerto D.
pin_t parse_pin(const char *name) {
    if (strlen(name) != 2 || name[0] < 'B' || name[0] > 'D' || name[1] < '0' || name[1] > '7') {
        fail("pin no válido", name);
    }
    return (pin_t){name[0], name[1] - '0'};
}

avr_irq_t *pin_irq(pin_t pin) {
    return avr_io_getirq(sim, AVR_IOCTL_IOPORT_GETIRQ(pin.port), pin.bit);
}

static void on_uart(avr_irq_t *irq, uint32_t value, void *param) {
    (void)irq;
    (void)param;
    putchar((int)value);
}

static void apply_event(void *param) {
    event_t *event = param;
    drive(event->pin, event->value);
}

static avr_cycle_count_t raise_event(avr_t *avr, avr_cycle_count_t when, void *param) {
    (void)avr;
    (void)when;
    apply_event(param);
    return 0;
}

static avr_cycle_count_t feed_uart(avr_t *avr, avr_cycle_count_t when, void *param) {
    (void)param;
    if (*uart_input == '\0') {
        return 0;
    }
    avr_raise_irq(avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_INPUT),
                  (uint8_t)*uart_input++);
    return when + uart_gap;
}

static void add_event(const char *spec) {
    char pin[3] = {0};
    unsigned value = 0;
    unsigned long long cycle = 0;
    if (event_count == MAX_EVENTS || sscanf(spec, "%2[A-D0-7]=%u@%llu", pin, &value, &cycle) != 3) {
        fail("entrada no válida", spec);
    }
    event_t *event = &events[event_count++];
    event->pin = parse_pin(pin);
    event->value = value != 0;
    schedule(cycle, apply_event, event);
}

// El IRQ de un pin de salida lleva la marca AVR_IOPORT_OUTPUT: se copia solo el nivel, un ciclo
// después (simavr reescribe el registro PIN del puerto al terminar de procesar el cambio).
static void on_bridge(avr_irq_t *irq, uint32_t value, void *param) {
    (void)irq;
    event_t *bridge = param;
    bridge->value = (int)(value & 1);
    avr_cycle_timer_register(sim, 1, raise_event, bridge);
}

static void add_bridge(const char *spec) {
    char from[3] = {0};
    char to[3] = {0};
    if (bridge_count == MAX_BRIDGES || sscanf(spec, "%2[A-D0-7]:%2[A-D0-7]", from, to) != 2) {
        fail("puente no válido", spec);
    }
    event_t *target = &bridges[bridge_count++];
    target->pin = parse_pin(to);
    avr_irq_register_notify(pin_irq(parse_pin(from)), on_bridge, target);
}

static avr_t *load(const char *path, uint32_t frequency, uint32_t avcc) {
    elf_firmware_t firmware = {0};
    if (elf_read_firmware(path, &firmware) != 0) {
        fail("no se puede leer el firmware", path);
    }
    avr_t *avr = avr_make_mcu_by_name("atmega328p");
    if (avr == NULL || avr_init(avr) != 0) {
        fail("no se puede crear el núcleo", "atmega328p");
    }
    firmware.frequency = frequency;
    firmware.vcc = firmware.avcc = firmware.aref = avcc;
    avr_load_firmware(avr, &firmware);
    uint32_t flags = 0;
    avr_ioctl(avr, AVR_IOCTL_UART_GET_FLAGS('0'), &flags);
    flags &= ~(uint32_t)AVR_UART_FLAG_STDIO;
    avr_ioctl(avr, AVR_IOCTL_UART_SET_FLAGS('0'), &flags);
    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_OUTPUT),
                            on_uart, NULL);
    return avr;
}

// Un reinicio (watchdog) pone a cero el contador de ciclos y borra los temporizadores de simavr:
// el tiempo se cuenta aparte, los pines fijados desde fuera se vuelven a leer (el reinicio pone
// a cero los registros PIN) y la agenda y la entrada de la UART se vuelven a programar.
static void resume_after_reset(avr_t *avr, avr_cycle_count_t elapsed) {
    drive_again();
    agenda_resume(avr, elapsed);
    if (uart_input != NULL && *uart_input != '\0') {
        avr_cycle_timer_register(avr, uart_gap, feed_uart, NULL);
    }
}

static int simulate(avr_t *avr, avr_cycle_count_t limit, int limit_is_ok) {
    int state = cpu_Running;
    avr_cycle_count_t before_reset = 0;
    avr_cycle_count_t last = 0;
    while (state != cpu_Done && state != cpu_Crashed && before_reset + avr->cycle < limit) {
        state = avr_run(avr);
        if (avr->cycle < last) {
            before_reset += last;
            resume_after_reset(avr, before_reset);
        }
        last = avr->cycle;
    }
    fflush(stdout);
    if (state == cpu_Crashed) {
        fprintf(stderr, "banco: el núcleo se ha colgado en el ciclo %llu\n",
                (unsigned long long)avr->cycle);
        return 2;
    }
    if (simavr_errors > 0) {
        return 4;
    }
    if (state != cpu_Done && !limit_is_ok) {
        fprintf(stderr, "banco: no termina en %llu ciclos\n", (unsigned long long)limit);
        return 3;
    }
    return 0;
}

int main(int argc, char **argv) {
    uint32_t frequency = 16000000;
    uint32_t avcc = 5000;
    unsigned long long limit = 0;
    int limit_is_ok = 0;
    int option;
    // Primera pasada: lo que hace falta para crear el núcleo.
    while ((option = getopt(argc, argv, "f:l:sv:a:e:p:u:i:x:")) != -1) {
        if (option == 'f') {
            frequency = (uint32_t)strtoul(optarg, NULL, 10);
        } else if (option == 'l') {
            limit = strtoull(optarg, NULL, 10);
        } else if (option == 's') {
            limit_is_ok = 1;
        } else if (option == 'v') {
            avcc = (uint32_t)strtoul(optarg, NULL, 10);
        } else if (option == '?') {
            return 1;
        }
    }
    if (optind != argc - 1 || limit == 0 || frequency == 0) {
        fail("uso", "banco -f <Hz> -l <ciclos> [opciones] <firmware.elf>");
    }
    avr_global_logger_set(logger);
    avr_t *avr = load(argv[optind], frequency, avcc);
    sim = avr;
    avr->log = LOG_WARNING;
    optind = 1;
    while ((option = getopt(argc, argv, "f:l:sv:a:e:p:u:i:x:")) != -1) {
        if (option == 'a') {
            set_adc(avr, optarg);
        } else if (option == 'e') {
            add_event(optarg);
        } else if (option == 'p') {
            add_bridge(optarg);
        } else if (option == 'i') {
            set_eeprom(avr, optarg);
        } else if (option == 'x') {
            set_spi(avr, optarg);
        } else if (option == 'u') {
            uart_input = optarg;
            uart_gap = frequency / 1000;
            avr_cycle_timer_register(avr, uart_gap, feed_uart, NULL);
        }
    }
    agenda_start(avr);
    return simulate(avr, (avr_cycle_count_t)limit, limit_is_ok);
}
