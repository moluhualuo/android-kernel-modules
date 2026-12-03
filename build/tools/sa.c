#include <linux/module.h>
_Static_assert(sizeof(struct module) == 1088, "SZ1088");
_Static_assert(sizeof(struct module) == 1024, "SZ1024");
char probe_sz[sizeof(struct module)];