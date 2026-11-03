#include <stdlib.h>
#include <stdbool.h>
#include "fvm-c/fvm_types.h"
#include "fvm-c/update.h"
#include "fvm-c/plot.h"
#include "fvm-c/compiler.h"
#include "fvm-c/framework.h"

static int g_framework;
static int g_compiler;

char *fvm_api_table(void) { return (char *)""; }
fvm_framework_t *fvm_framework_acquire(void *opt) { (void)opt; return (fvm_framework_t *)&g_framework; }
void fvm_framework_release(fvm_framework_t *fw) { (void)fw; }
bool fvm_update(fvm_framework_t *fw, fvm_update_t *upd) { (void)fw; (void)upd; return false; }
fvm_update_t *fvm_dump(fvm_framework_t *fw) { (void)fw; return NULL; }
fvm_update_t *fvm_update_create(ct_string_t s) { (void)s; return NULL; }
fvm_update_t *fvm_update_merge(fvm_update_t *a, fvm_update_t *b) { (void)a; (void)b; return NULL; }
void fvm_update_destroy(fvm_update_t *u) { if (u) free(u); }
fvm_update_t *fvm_serialize(fvm_update_t *out, bool diff, long base, long target) { (void)out; (void)diff; (void)base; (void)target; return NULL; }
void fvm_output_destroy(fvm_update_t *out) { (void)out; }
fvm_compiler_t *fvm_compiler_acquire(const char *api_table) { (void)api_table; return (fvm_compiler_t *)&g_compiler; }
void fvm_compiler_release(fvm_compiler_t *c) { (void)c; }
bool fvm_compiler_load_re(fvm_compiler_t *c, const char *re, size_t len) { (void)c; (void)re; (void)len; return true; }
fvm_update_t *fvm_compile(fvm_compiler_t *c, const char *text) { (void)c; (void)text; return NULL; }
bool fvm_compiler_dump_re(fvm_compiler_t *c, char **out, size_t *out_len) { (void)c; if (out) *out = NULL; if (out_len) *out_len = 0; return false; }
fvm_plot_t *fvm_plot(fvm_framework_t *framework) {
    (void)framework;
    fvm_plot_t *p = (fvm_plot_t *)calloc(1, sizeof(fvm_plot_t));
    p->buf.ptr = NULL;
    p->buf.length = 0;
    return p;
}
void fvm_plot_destroy(fvm_plot_t *p) { free(p); }
