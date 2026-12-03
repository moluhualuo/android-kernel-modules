#ifndef APPMEM_UAPI_H
#define APPMEM_UAPI_H

#include <linux/ioctl.h>
#include <linux/types.h>

#define APPMEM_ABI_VERSION 2
#define APPMEM_DRIVER_VERSION "2.2.0"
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

/* v2 stealth control: hide / detach / status. */
#define APPMEM_F_SCRUB_NAME 0x0001u

struct appmem_ctrl {
    __u32 flags;
    __u32 reserved;
};

struct appmem_status {
    __u32 abi_version;
    __u8 hidden;
    __u8 dev_detached;
    __u8 name_scrubbed;
    __u8 reserved;
    __u32 list_offset;
    __u32 kobj_offset;
};

#define APPMEM_BIND   _IOW('A', 0x40, struct appmem_bind)
#define APPMEM_READ   _IOWR('A', 0x41, struct appmem_xfer)
#define APPMEM_WRITE  _IOWR('A', 0x42, struct appmem_xfer)
#define APPMEM_DETACH _IOW('A', 0x43, struct appmem_ctrl)
#define APPMEM_HIDE   _IOW('A', 0x44, struct appmem_ctrl)
#define APPMEM_STATUS _IOR('A', 0x45, struct appmem_status)

#endif
