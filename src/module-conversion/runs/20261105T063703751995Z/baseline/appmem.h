#ifndef APPMEM_UAPI_H
#define APPMEM_UAPI_H

#include <linux/ioctl.h>
#include <linux/types.h>

#define APPMEM_MAX_XFER (64U * 1024U)

struct appmem_bind {
    __s32 pid;
    __u32 reserved;
};

/* Explicit alignment keeps the ioctl ABI identical on ARM32 and ARM64. */
struct appmem_xfer {
    __aligned_u64 address;
    __aligned_u64 buffer;
    __u32 length;
    __u32 transferred;
};

#define APPMEM_BIND  _IOW('A', 0x40, struct appmem_bind)
#define APPMEM_READ  _IOWR('A', 0x41, struct appmem_xfer)
#define APPMEM_WRITE _IOWR('A', 0x42, struct appmem_xfer)

#endif
