// Agenda del banco de pruebas: los cambios programados (entradas, tensiones del ADC) se ordenan
// por ciclo y un único temporizador de simavr los dispara. simavr solo tiene 64 temporizadores:
// uno por suceso se agotaría con un pulsador que rebota o un tacómetro.
#include <stdlib.h>

#include "banco.h"

#define MAX_ACTIONS 4096

typedef struct {
    avr_cycle_count_t cycle;
    int order;
    void (*action)(void *param);
    void *param;
} entry_t;

static entry_t entries[MAX_ACTIONS];
static int entry_count;
static int next_entry;
// Ciclos simulados antes del último reinicio: la agenda va en tiempo total, no en avr->cycle.
static avr_cycle_count_t offset;

void schedule(avr_cycle_count_t cycle, void (*action)(void *param), void *param) {
    if (entry_count == MAX_ACTIONS) {
        fail("demasiados sucesos programados", "máximo 4096");
    }
    entries[entry_count] = (entry_t){cycle, entry_count, action, param};
    entry_count++;
}

// Por ciclo y, a igualdad, en el orden en que se programaron.
static int compare(const void *a, const void *b) {
    const entry_t *x = a;
    const entry_t *y = b;
    if (x->cycle != y->cycle) {
        return x->cycle < y->cycle ? -1 : 1;
    }
    return x->order - y->order;
}

static avr_cycle_count_t run_due(avr_t *avr, avr_cycle_count_t when, void *param) {
    (void)avr;
    (void)param;
    while (next_entry < entry_count && entries[next_entry].cycle <= when + offset) {
        entries[next_entry].action(entries[next_entry].param);
        next_entry++;
    }
    return next_entry < entry_count ? entries[next_entry].cycle - offset : 0;
}

// Lo del ciclo 0 se aplica ya, antes de arrancar el núcleo; lo demás, a su hora.
void agenda_start(avr_t *avr) {
    qsort(entries, (size_t)entry_count, sizeof entries[0], compare);
    run_due(avr, 0, NULL);
    if (next_entry < entry_count) {
        avr_cycle_timer_register(avr, entries[next_entry].cycle, run_due, NULL);
    }
}

void agenda_resume(avr_t *avr, avr_cycle_count_t elapsed) {
    offset = elapsed;
    if (next_entry < entry_count) {
        avr_cycle_count_t due = entries[next_entry].cycle;
        avr_cycle_timer_register(avr, due > offset ? due - offset : 1, run_due, NULL);
    }
}
