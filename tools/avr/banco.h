// Lo que comparten el núcleo del banco de pruebas (banco.c) y sus periféricos (perifericos.c).
#ifndef BANCO_H
#define BANCO_H

#include "sim_avr.h"

typedef struct {
    char port;
    int bit;
} pin_t;

extern avr_t *sim;

void fail(const char *message, const char *value);
pin_t parse_pin(const char *name);
avr_irq_t *pin_irq(pin_t pin);
void drive(pin_t pin, int value);
void drive_again(void);

void schedule(avr_cycle_count_t cycle, void (*action)(void *param), void *param);
void agenda_start(avr_t *avr);
void agenda_resume(avr_t *avr, avr_cycle_count_t elapsed);

void set_adc(avr_t *avr, const char *spec);
void set_spi(avr_t *avr, const char *spec);
void set_eeprom(avr_t *avr, const char *spec);

#endif
