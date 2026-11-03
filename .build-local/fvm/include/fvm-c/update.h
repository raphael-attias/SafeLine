#ifndef SAFELOCAL_FVM_UPDATE_H
#define SAFELOCAL_FVM_UPDATE_H
#include "fvm-c/fvm_types.h"
fvm_update_t *fvm_update_create(ct_string_t s);
fvm_update_t *fvm_update_merge(fvm_update_t *a, fvm_update_t *b);
void fvm_update_destroy(fvm_update_t *u);
#endif
