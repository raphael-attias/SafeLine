#ifndef SAFELOCAL_FVM_PLOT_H
#define SAFELOCAL_FVM_PLOT_H
#include "fvm-c/fvm_types.h"
typedef struct fvm_framework fvm_framework_t;
typedef struct { ct_string_t buf; int _pad; } fvm_plot_t;
fvm_plot_t *fvm_plot(fvm_framework_t *framework);
void fvm_plot_destroy(fvm_plot_t *p);
#endif
