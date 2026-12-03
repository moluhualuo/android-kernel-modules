/* SPDX-License-Identifier: GPL-2.0 */
#ifndef MODHIDE_UAPI_H
#define MODHIDE_UAPI_H

/*
 * 内核态与用户态同源包含：用户态编译时定义 MODHIDE_USERSPACE。
 * 两侧字段宽度完全一致（固定宽度整型），arm64 / armv7 ABI 相同。
 */
#if defined(MODHIDE_USERSPACE)
#include <stdint.h>
#include <sys/ioctl.h>
typedef uint32_t mh_u32;
#else
#include <linux/ioctl.h>
#include <linux/types.h>
typedef __u32 mh_u32;
#endif

#define MODHIDE_ABI_VERSION 1

struct modhide_status {
	mh_u32 version;
	mh_u32 hidden;
	mh_u32 state;
	mh_u32 list_offset;	/* 命中偏移，未隐藏时为 0 */
	mh_u32 kobj_offset;
	mh_u32 name_scrubbed;
	mh_u32 reserved[2];
};

struct modhide_opts {
	mh_u32 flags;
	mh_u32 reserved;
};

/* hide 时的可选动作：把 struct module 内联的 name[] 清零 */
#define MODHIDE_F_SCRUB_NAME	0x0001u
#define MODHIDE_F_ALL		(MODHIDE_F_SCRUB_NAME)

#define MODHIDE_STATUS	_IOR('H', 0x01, struct modhide_status)
#define MODHIDE_HIDE	_IOW('H', 0x02, struct modhide_opts)
#define MODHIDE_SHOW	_IO('H', 0x03)

#endif /* MODHIDE_UAPI_H */
