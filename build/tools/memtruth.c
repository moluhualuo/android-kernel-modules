/* memtruth.c — 已知真值验证
 *
 * 步骤：
 *   1. mmap 1MB 匿名内存，用确定性 xorshift 填充
 *   2. 把整块原样写入 TRUTH 文件（真值副本）
 *   3. 打印 PID / ADDR / LEN，并进入心跳循环：
 *        每 200ms 把 offset 0 处的 u32 写成递增计数（活内存证据）
 *   4. 收到 SIGUSR1 时再打印一次当前完整 CRC（用于事后核对）
 */
#define _GNU_SOURCE
#include <fcntl.h>
#include <inttypes.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#define LEN (1024 * 1024)

static volatile sig_atomic_t g_ping = 0;
static void on_usr1(int s) { (void)s; g_ping++; }

int main(int argc, char **argv)
{
	const char *path = argc > 1 ? argv[1] : "/data/local/tmp/truth.bin";
	unsigned char *p = mmap(NULL, LEN, PROT_READ | PROT_WRITE,
				MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	if (p == MAP_FAILED) { perror("mmap"); return 1; }

	/* 确定性填充：xorshift64*，种子固定，任何一侧都能重算 */
	uint64_t s = 0x123456789abcdefULL;
	for (size_t i = 0; i < LEN; i += 8) {
		s ^= s >> 12; s ^= s << 25; s ^= s >> 27;
		uint64_t v = s * 0x2545F4914F6CDD1DULL;
		memcpy(p + i, &v, (LEN - i >= 8) ? 8 : LEN - i);
	}

	int fd = open(path, O_CREAT | O_TRUNC | O_WRONLY, 0644);
	if (fd >= 0) {
		ssize_t w = write(fd, p, LEN);
		close(fd);
		printf("TRUTH written %zd bytes to %s\n", w, path);
	} else {
		perror("open truth");
	}

	printf("PID=%d\nADDR=0x%lx\nLEN=%d\n", (int)getpid(),
	       (unsigned long)p, LEN);
	fflush(stdout);

	struct sigaction sa = { 0 };
	sa.sa_handler = on_usr1;
	sigaction(SIGUSR1, &sa, NULL);

	/* 心跳：只改 offset 0 的 4 字节，其余保持不变，真值比对不受影响 */
	uint32_t ctr = 1;
	for (int i = 0; i < 1500; i++) {	/* 约 300s */
		memcpy(p, &ctr, 4);
		ctr++;
		if (g_ping) {
			g_ping = 0;
			uint64_t h = 0;
			for (size_t k = 0; k < LEN; k++)
				h = h * 1099511628211ULL ^ p[k];
			printf("PING ctr=%u selfhash=%016" PRIx64 "\n",
			       ctr, h);
			fflush(stdout);
		}
		struct timespec ts = { 0, 200 * 1000 * 1000 };
		nanosleep(&ts, NULL);
	}
	return 0;
}