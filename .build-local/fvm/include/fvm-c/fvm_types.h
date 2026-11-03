#ifndef SAFELOCAL_FVM_TYPES_H
#define SAFELOCAL_FVM_TYPES_H
// SAFELOCAL: shared FVM type definitions so the stubs match fvm.go exactly.
#include "ct/string.h"
typedef struct { ct_string_t buf; int _pad; } fvm_update_t;
typedef fvm_update_t fvm_output_t; /* Go treats output and update interchangeably */
#endif
