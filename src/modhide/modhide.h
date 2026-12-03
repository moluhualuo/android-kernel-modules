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

#define MODHIDE_ABI_VERSION 2

struct modhide_status {
	mh_u32 version;
	mh_u32 hidden;
	mh_u32 state;
	mh_u32 list_offset;	/* 命中偏移，未隐藏时为 0 */
	mh_u32 kobj_offset;
	mh_u32 name_scrubbed;
	mh_u32 dev_detached;	/* v2：misc 设备已被摘走（控制走已打开 fd） */
	mh_u32 reserved;
};

struct modhide_opts {
	mh_u32 flags;
	mh_u32 reserved;
};

/* hide 时的可选动作 */
#define MODHIDE_F_SCRUB_NAME	0x0001u	/* 清零 struct module 内联 name[] */
#define MODHIDE_F_DETACH_DEV	0x0002u	/* misc_deregister 摘设备三通道；
					 * show 时自动 misc_register 恢复。
					 * hide 后控制只能走 hide 前打开的 fd */
#define MODHIDE_F_ALL		(MODHIDE_F_SCRUB_NAME | MODHIDE_F_DETACH_DEV)

#define MODHIDE_STATUS	_IOR('H', 0x01, struct modhide_status)
#define MODHIDE_HIDE	_IOW('H', 0x02, struct modhide_opts)
#define MODHIDE_SHOW	_IO('H', 0x03)

#endif /* MODHIDE_UAPI_H */
