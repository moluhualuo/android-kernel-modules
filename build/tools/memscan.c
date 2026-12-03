/* memscan.c — 用 /dev/mstd 扫目标进程内存并按关键字命中（证明读到的是真实可识别内容）
 * 编译：aarch64-linux-gnu-gcc -static -O2 -o memscan memscan.c
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

struct appmem_bind { int32_t pid; uint32_t reserved; };
struct appmem_xfer {
	uint64_t address; uint64_t buffer; uint32_t length; uint32_t transferred;
};
#define APPMEM_BIND _IOW('A', 0x40, struct appmem_bind)
#define APPMEM_READ _IOWR('A', 0x41, struct appmem_xfer)

#define CHUNK (64 * 1024)

static double now_ms(void)
{
	struct timespec ts;
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}

static void dump(const unsigned char *p, int n)
{
	for (int i = 0; i < n; i++) {
		printf("%02x", p[i]);
		if (i % 16 == 15) {
			printf("  ");
			for (int j = i - 15; j <= i; j++)
				putchar(p[j] >= 32 && p[j] < 127 ? p[j] : '.');
			if (i + 1 < n) printf("\n");
		}
	}
	printf("\n");
}

int main(int argc, char **argv)
{
	if (argc < 6) {
		fprintf(stderr, "usage: %s DEV PID START SIZE PATTERN [MAXHITS]\n", argv[0]);
		return 2;
	}
	const char *dev = argv[1];
	int32_t pid = (int32_t)strtol(argv[2], NULL, 0);
	uint64_t start = strtoull(argv[3], NULL, 0);
	uint64_t size = strtoull(argv[4], NULL, 0);
	const char *pat = argv[5];
	int maxhits = argc > 6 ? atoi(argv[6]) : 8;
	size_t plen = strlen(pat);

	int fd = open(dev, O_RDWR | O_CLOEXEC);
	if (fd < 0) { perror("open"); return 1; }
	struct appmem_bind b = { .pid = pid, .reserved = 0 };
	if (ioctl(fd, APPMEM_BIND, &b)) { perror("bind"); return 1; }

	unsigned char *buf = malloc(CHUNK);
	if (!buf) { perror("malloc"); return 1; }

	uint64_t cur = start, end = start + size;
	int hits = 0, blocks = 0, faults = 0;
	double t0 = now_ms();
	while (cur < end && hits < maxhits) {
		uint32_t len = (end - cur < CHUNK) ? (uint32_t)(end - cur) : CHUNK;
		struct appmem_xfer r = { .address = cur, .buffer = (uintptr_t)buf,
					 .length = len, .transferred = 0 };
		if (ioctl(fd, APPMEM_READ, &r) || r.transferred != len) {
			faults++;
		} else {
			blocks++;
			unsigned char *p = buf, *lim = buf + len;
			while (p + plen <= lim) {
				unsigned char *m = memmem(p, lim - p, pat, plen);
				if (!m) break;
				printf("HIT 0x%" PRIx64 " (+0x%lx)  %s\n",
				       cur + (uint64_t)(m - buf), (long)(m - buf), pat);
				dump(m > buf + 32 ? m - 32 : buf, 96);
				printf("\n");
				if (++hits >= maxhits) break;
				p = m + 1;
			}
		}
		cur += len;
	}
	double ms = now_ms() - t0;
	printf("scanned %.2f MB in %.3f ms (%.0f MB/s)  blocks=%d faults=%d hits=%d\n",
	       (double)(cur - start) / 1048576.0, ms,
	       (double)(cur - start) / ms / 1000.0, blocks, faults, hits);
	close(fd);
	free(buf);
	return 0;
}