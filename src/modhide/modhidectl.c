// SPDX-License-Identifier: GPL-2.0
/*
 * modhidectl - modhide 模块的用户态控制端（v2）
 *
 * 用法：
 *   modhidectl [-d DEV] [-P PIDFILE] [-F FD] status
 *   modhidectl [-d DEV] hide [--scrub] [--detach] [--no-daemon]
 *   modhidectl [-d DEV] show
 *   modhidectl [-d DEV] daemon FD      （内部命令：接管已打开 fd 进入守护）
 *
 * --detach 语义：hide 时模块侧 misc_deregister 摘走 /proc/misc、
 * /sys/class/misc/modhide、/dev/modhide 三个通道；已打开的 fd 因
 * file->f_op 与 .owner 在 open 时绑定而继续可用。因此 hide --detach
 * 默认 fork 一个守护进程持有 fd：之后任何 `modhidectl show` 在设备节点
 * 不存在时经 pidfile 找到守护，SIGUSR1 通知它用持有的 fd 执行 SHOW。
 * 守护进程是 detach 模式的唯一钥匙——被杀则模块只能保持隐藏直到重启。
 *
 * 退出码：
 *   0 成功 / 2 用法错误 / 3 设备打开失败 / 4 ioctl 失败 / 5 守护操作失败
 */
#define MODHIDE_USERSPACE 1

#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#include "modhide.h"

static const char *opt_dev = "/dev/modhide";
static const char *opt_pidfile = "/data/local/tmp/.modhide-daemon.pid";
static long opt_fd = -1;	/* -F：直接使用调用方传入的已打开 fd */

static void usage(const char *prog)
{
	fprintf(stderr,
		"usage: %s [-d DEV] [-P PIDFILE] [-F FD] status\n"
		"       %s [-d DEV] hide [--scrub] [--detach] [--no-daemon]\n"
		"       %s [-d DEV] show\n"
		"       %s [-d DEV] daemon FD   (internal: take over an open fd)\n"
		"defaults: DEV=%s PIDFILE=%s\n",
		prog, prog, prog, prog, opt_dev, opt_pidfile);
}

static int open_dev(void)
{
	int fd;

	if (opt_fd >= 0)
		return (int)opt_fd;	/* 调用方持有：close 由调用方决定 */

	fd = open(opt_dev, O_RDWR | O_CLOEXEC);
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
	printf("list_offset=%u kobj_offset=%u name_scrubbed=%u dev_detached=%u\n",
	       st.list_offset, st.kobj_offset, st.name_scrubbed,
	       st.dev_detached);
	return 0;
}

static int do_hide(int fd, int scrub, int detach)
{
	struct modhide_opts op;

	memset(&op, 0, sizeof(op));
	op.flags = (scrub ? MODHIDE_F_SCRUB_NAME : 0) |
		   (detach ? MODHIDE_F_DETACH_DEV : 0);
	if (ioctl(fd, MODHIDE_HIDE, &op) < 0) {
		fprintf(stderr, "ioctl HIDE: %s\n", strerror(errno));
		return 4;
	}
	printf("hidden%s\n", detach ? " (device detached)" : "");
	return 0;
}

static int do_show_fd(int fd)
{
	if (ioctl(fd, MODHIDE_SHOW) < 0) {
		fprintf(stderr, "ioctl SHOW: %s\n", strerror(errno));
		return 4;
	}
	printf("visible\n");
	return 0;
}

/* ---------------- 守护进程（detach 模式的控制钥匙） ---------------- */

static volatile sig_atomic_t g_show_req;
static int g_daemon_fd = -1;
static const char *g_pidfile;

static void on_usr1(int sig)
{
	(void)sig;
	g_show_req = 1;
}

static pid_t read_pidfile(void)
{
	FILE *f = fopen(g_pidfile, "r");
	long pid;

	if (!f)
		return -1;
	if (fscanf(f, "%ld", &pid) != 1 || pid <= 1) {
		fclose(f);
		return -1;
	}
	fclose(f);
	return (pid_t)pid;
}

/*
 * 守护主循环：持 fd 睡眠，SIGUSR1 到来时用 fd 执行 SHOW、删 pidfile、退出。
 * ioctl 不在 async-signal-safe 列表内，所以 handler 只置标志，主循环干活。
 */
static int daemon_loop(int fd)
{
	struct sigaction sa;

	g_daemon_fd = fd;
	memset(&sa, 0, sizeof(sa));
	sa.sa_handler = on_usr1;
	sigemptyset(&sa.sa_mask);
	if (sigaction(SIGUSR1, &sa, NULL) < 0) {
		perror("sigaction");
		return 5;
	}
	if (setsid() < 0)
		perror("setsid (continuing)");

	for (;;) {
		pause();
		if (!g_show_req)
			continue;
		{
			int ret = ioctl(g_daemon_fd, MODHIDE_SHOW);
			unlink(g_pidfile);
			_exit(ret == 0 ? 0 : 4);
		}
	}
}

/* fork 守护：父进程负责写 pidfile（拿到子 pid）后返回；子进程永不返回。 */
static pid_t spawn_daemon(int fd)
{
	pid_t pid = fork();
	FILE *f;

	if (pid < 0) {
		perror("fork");
		return -1;
	}
	if (pid == 0)
		daemon_loop(fd);	/* 不返回 */

	f = fopen(g_pidfile, "w");
	if (!f) {
		fprintf(stderr, "write pidfile %s: %s\n",
			g_pidfile, strerror(errno));
		kill(pid, SIGKILL);
		return -1;
	}
	fprintf(f, "%d\n", (int)pid);
	fclose(f);
	return pid;
}

/* 经守护执行 SHOW：SIGUSR1 → 轮询守护退出（≤5s，PID 复用窗口极小）。 */
static int do_show_via_daemon(void)
{
	pid_t pid = read_pidfile();
	int i;

	if (pid < 0) {
		fprintf(stderr,
			"show: device node gone and no daemon pidfile at %s\n",
			g_pidfile);
		fprintf(stderr,
			"module stays hidden until reboot (daemon is the only key)\n");
		return 5;
	}
	if (kill(pid, SIGUSR1) < 0) {
		fprintf(stderr, "kill daemon %d: %s\n",
			(int)pid, strerror(errno));
		return 5;
	}
	for (i = 0; i < 50; i++) {	/* 50 x 100ms */
		if (kill(pid, 0) < 0 && errno == ESRCH) {
			printf("visible\n");
			return 0;
		}
		usleep(100 * 1000);
	}
	fprintf(stderr, "daemon %d did not exit within 5s\n", (int)pid);
	return 5;
}

static int do_show(void)
{
	int fd, ret;

	/* 场景 A：设备未被 detach（老行为或 show 已恢复），直接 open。 */
	fd = open_dev();
	if (fd >= 0) {
		ret = do_show_fd(fd);
		if (fd != (int)opt_fd)
			close(fd);
		return ret;
	}
	/* 场景 B：设备被 detach——控制钥匙在守护手里。 */
	return do_show_via_daemon();
}

int main(int argc, char **argv)
{
	const char *cmd;
	int scrub = 0, detach = 0, no_daemon = 0;
	int fd, ret, i = 1;

	while (i < argc && argv[i][0] == '-') {
		if (!strcmp(argv[i], "-d") && i + 1 < argc) {
			opt_dev = argv[++i];
			i++;
		} else if (!strcmp(argv[i], "-P") && i + 1 < argc) {
			opt_pidfile = argv[++i];
			i++;
		} else if (!strcmp(argv[i], "-F") && i + 1 < argc) {
			opt_fd = strtol(argv[++i], NULL, 10);
			if (opt_fd < 0) {
				usage(argv[0]);
				return 2;
			}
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
		else if (!strcmp(argv[i], "--detach"))
			detach = 1;
		else if (!strcmp(argv[i], "--no-daemon"))
			no_daemon = 1;
		else {
			usage(argv[0]);
			return 2;
		}
	}

	/* 内部命令：daemon FD —— 由 hide --detach 的 fork 调用方使用，
	 * 也可手动接管一个已打开的 fd。 */
	if (!strcmp(cmd, "daemon")) {
		if (i >= argc) {
			usage(argv[0]);
			return 2;
		}
		g_pidfile = opt_pidfile;
		return daemon_loop(atoi(argv[i]));
	}

	fd = open_dev();
	if (fd < 0)
		return 3;
	g_pidfile = opt_pidfile;

	if (!strcmp(cmd, "status")) {
		ret = do_status(fd);
	} else if (!strcmp(cmd, "hide")) {
		ret = do_hide(fd, scrub, detach);
		if (ret == 0 && detach && !no_daemon) {
			pid_t dpid = spawn_daemon(fd);
			if (dpid > 0) {
				printf("daemon pid=%d holds the control fd (pidfile %s)\n",
				       (int)dpid, opt_pidfile);
				printf("show with: %s show   (daemon does the ioctl)\n",
				       argv[0]);
			} else {
				fprintf(stderr,
					"warning: daemon spawn failed; module hidden and device detached,\n"
					"control only via an fd you hold yourself (see -F)\n");
				ret = 5;
			}
		}
	} else if (!strcmp(cmd, "show")) {
		ret = do_show();
		goto out;	/* do_show 自管 fd 生命周期 */
	} else {
		usage(argv[0]);
		ret = 2;
	}

	if (fd != (int)opt_fd)
		close(fd);
out:
	return ret;
}
