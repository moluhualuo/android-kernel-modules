// SPDX-License-Identifier: GPL-2.0
/*
 * modhidectl - modhide 模块的用户态控制端
 *
 * 用法：
 *   modhidectl [-d /dev/modhide] status
 *   modhidectl [-d /dev/modhide] hide [--scrub]
 *   modhidectl [-d /dev/modhide] show
 *
 * 退出码：
 *   0 成功 / 2 用法错误 / 3 设备打开失败 / 4 ioctl 失败
 */
#define MODHIDE_USERSPACE 1

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "modhide.h"

static const char *opt_dev = "/dev/modhide";

static void usage(const char *prog)
{
	fprintf(stderr,
		"usage: %s [-d DEV] status\n"
		"       %s [-d DEV] hide [--scrub]\n"
		"       %s [-d DEV] show\n",
		prog, prog, prog);
}

static int open_dev(void)
{
	int fd = open(opt_dev, O_RDWR | O_CLOEXEC);

	if (fd < 0) {
		fprintf(stderr, "open %s: %s\n", opt_dev, strerror(errno));
		fprintf(stderr,
			"hint: needs root and a device node (mknod %s c <major> <minor>)\n",
			opt_dev);
	}
	return fd;
}

static int do_status(int fd)
{
	struct modhide_status st;

	memset(&st, 0, sizeof(st));
	if (ioctl(fd, MODHIDE_STATUS, &st) < 0) {
		fprintf(stderr, "ioctl STATUS: %s\n", strerror(errno));
		return 4;
	}
	printf("abi_version=%u hidden=%u module_state=%u\n",
	       st.version, st.hidden, st.state);
	printf("list_offset=%u kobj_offset=%u name_scrubbed=%u\n",
	       st.list_offset, st.kobj_offset, st.name_scrubbed);
	return 0;
}

static int do_hide(int fd, int scrub)
{
	struct modhide_opts op;

	memset(&op, 0, sizeof(op));
	op.flags = scrub ? MODHIDE_F_SCRUB_NAME : 0;
	if (ioctl(fd, MODHIDE_HIDE, &op) < 0) {
		fprintf(stderr, "ioctl HIDE: %s\n", strerror(errno));
		return 4;
	}
	printf("hidden\n");
	return 0;
}

static int do_show(int fd)
{
	if (ioctl(fd, MODHIDE_SHOW) < 0) {
		fprintf(stderr, "ioctl SHOW: %s\n", strerror(errno));
		return 4;
	}
	printf("visible\n");
	return 0;
}

int main(int argc, char **argv)
{
	const char *cmd;
	int scrub = 0;
	int fd, ret, i = 1;

	while (i < argc && argv[i][0] == '-') {
		if (!strcmp(argv[i], "-d") && i + 1 < argc) {
			opt_dev = argv[++i];
			i++;
		} else if (!strcmp(argv[i], "-h") || !strcmp(argv[i], "--help")) {
			usage(argv[0]);
			return 0;
		} else {
			usage(argv[0]);
			return 2;
		}
	}

	if (i >= argc) {
		usage(argv[0]);
		return 2;
	}
	cmd = argv[i++];

	for (; i < argc; i++) {
		if (!strcmp(argv[i], "--scrub"))
			scrub = 1;
		else {
			usage(argv[0]);
			return 2;
		}
	}

	fd = open_dev();
	if (fd < 0)
		return 3;

	if (!strcmp(cmd, "status"))
		ret = do_status(fd);
	else if (!strcmp(cmd, "hide"))
		ret = do_hide(fd, scrub);
	else if (!strcmp(cmd, "show"))
		ret = do_show(fd);
	else {
		usage(argv[0]);
		ret = 2;
	}

	close(fd);
	return ret;
}
