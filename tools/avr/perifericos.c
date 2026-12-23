// Periféricos del banco de pruebas: pines fijados desde fuera, el ADC, un 74HC595 o un eco en el SPI
// y una EEPROM I2C.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "avr_adc.h"
#include "avr_ioport.h"
#include "avr_spi.h"
#include "avr_twi.h"
#include "banco.h"
#include "hc595.h"
#include "i2c_eeprom.h"

#define MAX_ADC_CHANGES 1024

static uint8_t external_mask[3];
static uint8_t external_value[3];
static i2c_eeprom_t eeprom;
static hc595_t shift;
static char shift_port;

// Un circuito externo fija el nivel del pin: manda sobre la resistencia de pull-up interna,
// como un pulsador que lo lleva a masa.
void drive(pin_t pin, int value) {
    int port = pin.port - 'B';
    uint8_t bit = (uint8_t)(1u << pin.bit);
    external_mask[port] |= bit;
    external_value[port] = (uint8_t)((external_value[port] & ~bit) | (value ? bit : 0));
    avr_ioport_external_t state = {
        .name = (unsigned long)pin.port, .mask = external_mask[port], .value = external_value[port]};
    avr_ioctl(sim, AVR_IOCTL_IOPORT_SET_EXTERNAL(pin.port), &state);
    avr_raise_irq(pin_irq(pin), (uint32_t)value);
}

// Tras un reinicio, cada pin fijado desde fuera vuelve a llevar su nivel al registro PIN.
void drive_again(void) {
    for (int port = 0; port < 3; port++) {
        for (int bit = 0; bit < 8; bit++) {
            if (external_mask[port] & (1u << bit)) {
                drive((pin_t){(char)('B' + port), bit}, (external_value[port] >> bit) & 1);
            }
        }
    }
}

typedef struct {
    avr_irq_t *irq;
    uint32_t millivolts;
} adc_change_t;

static adc_change_t adc_changes[MAX_ADC_CHANGES];
static int adc_change_count;

static void change_adc(void *param) {
    adc_change_t *change = param;
    avr_raise_irq(change->irq, change->millivolts);
}

// "1=2500" fija 2,5 V en ADC1 desde el principio; "1=2800@1600000", a partir de ese ciclo.
void set_adc(avr_t *avr, const char *spec) {
    unsigned channel = 0;
    unsigned millivolts = 0;
    unsigned long long cycle = 0;
    int fields = sscanf(spec, "%u=%u@%llu", &channel, &millivolts, &cycle);
    if (fields < 2 || channel > 7 || adc_change_count == MAX_ADC_CHANGES) {
        fail("canal del ADC no válido", spec);
    }
    adc_change_t *change = &adc_changes[adc_change_count++];
    change->irq = avr_io_getirq(avr, AVR_IOCTL_ADC_GETIRQ, ADC_IRQ_ADC0 + (int)channel);
    change->millivolts = millivolts;
    schedule(cycle, change_adc, change);
}

// Las salidas del 74HC595 se cablean a las entradas de un puerto del ATmega para leerlas.
static void on_shift(avr_irq_t *irq, uint32_t value, void *param) {
    (void)irq;
    (void)param;
    for (int bit = 0; bit < 8; bit++) {
        drive((pin_t){shift_port, bit}, (int)((value >> bit) & 1));
    }
}

void set_spi(avr_t *avr, const char *spec) {
    avr_irq_t *out = avr_io_getirq(avr, AVR_IOCTL_SPI_GETIRQ(0), SPI_IRQ_OUTPUT);
    if (strcmp(spec, "eco") == 0) {
        avr_connect_irq(out, avr_io_getirq(avr, AVR_IOCTL_SPI_GETIRQ(0), SPI_IRQ_INPUT));
        return;
    }
    char latch[3] = {0};
    char port = 0;
    if (sscanf(spec, "595:%2[A-D0-7]:%c", latch, &port) != 2 || port < 'B' || port > 'D') {
        fail("SPI no válido", spec);
    }
    hc595_init(avr, &shift);
    shift_port = port;
    avr_connect_irq(out, shift.irq + IRQ_HC595_SPI_BYTE_IN);
    avr_connect_irq(pin_irq(parse_pin(latch)), shift.irq + IRQ_HC595_IN_LATCH);
    avr_irq_register_notify(shift.irq + IRQ_HC595_OUT, on_shift, NULL);
}

void set_eeprom(avr_t *avr, const char *spec) {
    unsigned address = (unsigned)strtoul(spec, NULL, 0);
    if (address == 0 || address > 0x7f) {
        fail("dirección I2C no válida", spec);
    }
    // 256 bytes: direcciones de memoria de un byte, como una 24C02.
    i2c_eeprom_init(avr, &eeprom, (uint8_t)(address << 1), 0x01, NULL, 256);
    i2c_eeprom_attach(avr, &eeprom, AVR_IOCTL_TWI_GETIRQ(0));
}
