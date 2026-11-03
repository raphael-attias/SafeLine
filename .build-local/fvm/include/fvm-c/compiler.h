#ifndef SAFELOCAL_FVM_COMPILER_H
#define SAFELOCAL_FVM_COMPILER_H
#include "fvm-c/fvm_types.h"
#include <stddef.h>
#include <stdbool.h>
typedef struct fvm_compiler fvm_compiler_t;
fvm_compiler_t *fvm_compiler_acquire(const char *api_table);
void fvm_compiler_release(fvm_compiler_t *c);
bool fvm_compiler_load_re(fvm_compiler_t *c, const char *re, size_t len);
fvm_update_t *fvm_compile(fvm_compiler_t *c, const char *text);
bool fvm_compiler_dump_re(fvm_compiler_t *c, char **out, size_t *out_len);
#endif
