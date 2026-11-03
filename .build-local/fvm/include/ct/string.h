#ifndef SAFELOCAL_CT_STRING_H
#define SAFELOCAL_CT_STRING_H
// SAFELOCAL stub for chaitin libct ct/string.h. No-op, no network.
#include <stddef.h>
typedef struct {
    char  *ptr;
    size_t length;
} ct_string_t;

#define CT_STRING_FROM_PTR_LENGTH(p, l) ((ct_string_t){(char *)(p), (size_t)(l)})
#endif
