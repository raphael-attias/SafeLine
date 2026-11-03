#ifndef SAFELOCAL_FVM_FRAMEWORK_H
#define SAFELOCAL_FVM_FRAMEWORK_H
#include <stddef.h>
#include <stdbool.h>
#include "fvm-c/fvm_types.h"
#include "fvm-c/plot.h"
typedef struct fvm_framework fvm_framework_t;
fvm_framework_t *fvm_framework_acquire(void *opt);
void fvm_framework_release(fvm_framework_t *fw);
bool fvm_update(fvm_framework_t *fw, fvm_update_t *upd);
char *fvm_api_table(void);
fvm_update_t *fvm_dump(fvm_framework_t *fw);
fvm_update_t *fvm_serialize(fvm_update_t *out, bool diff, long base, long target);
void fvm_output_destroy(fvm_update_t *out);
#endif
