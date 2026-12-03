/* probe_target.c — 可被外部读取的静止目标，用来自证"读取动作是否可被检测"
 *
 * 用法：
 *   probe_target hot    mmap 8MB + 全量 touch + mlock（页全驻留）
 *   probe_target cold   mmap 8MB，什么都不做（页未分配）
 *   probe_target touch  mmap 8MB + 全量 touch，不 mlock（驻留但可回收）
 *
 * 打印：PID= ADDR= LEN= MODE=   然后一直 pause()，不碰任何内存，
 * 这样外部测到的 min_flt / RSS 变化只可能来自外部读取动作。
 *
 * 收到 SIGTERM 退出，收到 SIGUSR1 从 /proc/self/stat 重读并打印一次
 * 自己的 min_flt/maj_flt（那是目标自己访问 /proc，与探测无关）。
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#define LEN (8u << 20)

static void touch_all(unsigned char *p, size_t n)
{
	volatile unsigned char sink = 0;
	for (size_t i = 0; i < n; i += 4096)
		sink ^= p[i];
	(void)sink;
}

static void on_usr1(int sig)
{
	char buf[512];
	int fd = open("/proc/self/stat", O_RDONLY);
	ssize_t n;
	(void)sig;
	if (fd < 0)
		return;
	n = read(fd, buf, sizeof(buf) - 1);
	close(fd);
	if (n <= 0)
		return;
	buf[n] = 0;
	/* field 10 = min_flt, 11 = cmin_flt, 12 = maj_flt, 13 = cmaj_flt */
	{
		char *p = buf, *save;
		int f = 1;
		for (; f < 10 && p; f++)
			p = strchr(p, ' ');
		if (!p)
			return;
		printf("SELFSTAT: min_flt=%s\n", strtok_r(p, " ", &save));
		fflush(stdout);
	}
}

int main(int argc, char **argv)
{
	const char *mode = (argc > 1) ? argv[1] : "hot";
	unsigned char *p;
	struct sigaction sa = { 0 };

	p = mmap(NULL, LEN, PROT_READ | PROT_WRITE,
		 MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	if (p == MAP_FAILED) {
		perror("mmap");
		return 1;
	}

	if (!strcmp(mode, "hot")) {
		touch_all(p, LEN);
		if (mlock(p, LEN))
			perror("mlock");
	} else if (!strcmp(mode, "touch")) {
		touch_all(p, LEN);
	}
	/* cold: 不 touch，保持未分配 */

	sa.sa_handler = on_usr1;
	sigaction(SIGUSR1, &sa, NULL);

	printf("PID=%d ADDR=%" PRIuPTR " LEN=%u MODE=%s\n",
	       (int)getpid(), (uintptr_t)p, LEN, mode);
	fflush(stdout);

	for (;;)
		pause();
	return 0;
}
