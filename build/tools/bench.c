/* bench.c — 精确测量 /dev/mstd 读吞吐（单进程内循环，排除 exec/open 开销）
 * 编译：aarch64-linux-gnu-gcc -static -O2 -o bench bench.c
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
#include <sys/types.h>
#include <time.h>
#include <unistd.h>

struct appmem_bind { int32_t pid; uint32_t reserved; };
struct appmem_xfer {
	uint64_t address;
	uint64_t buffer;
	uint32_t length;
	uint32_t transferred;
};
#define APPMEM_BIND   _IOW('A', 0x40, struct appmem_bind)
#define APPMEM_READ   _IOWR('A', 0x41, struct appmem_xfer)

static double now_ms(void)
{
	struct timespec ts;
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}

int main(int argc, char **argv)
{
	if (argc < 5) {
		fprintf(stderr, "usage: %s DEV PID ADDR LENGTH [ITERS] [STRIDE]\n", argv[0]);
		return 2;
	}
	const char *dev = argv[1];
	pid_t pid = (pid_t)strtol(argv[2], NULL, 0);
	uint64_t addr = strtoull(argv[3], NULL, 0);
	uint32_t len = (uint32_t)strtoul(argv[4], NULL, 0);
	int iters = argc > 5 ? atoi(argv[5]) : 200;
	uint64_t stride = argc > 6 ? strtoull(argv[6], NULL, 0) : 0;

	int fd = open(dev, O_RDWR | O_CLOEXEC);
	if (fd < 0) { perror("open"); return 1; }
	struct appmem_bind b = { .pid = (int32_t)pid, .reserved = 0 };
	if (ioctl(fd, APPMEM_BIND, &b)) { perror("bind"); return 1; }

	void *buf = malloc(len);
	if (!buf) { perror("malloc"); return 1; }

	/* warm-up */
	struct appmem_xfer r = { .address = addr, .buffer = (uintptr_t)buf, .length = len };
	if (ioctl(fd, APPMEM_READ, &r)) { perror("read warmup"); return 1; }
	if (r.transferred != len) { fprintf(stderr, "short read %u/%u\n", r.transferred, len); return 1; }

	uint64_t sum = 0;
	uint64_t cur = addr;
	int ok = 0, fail = 0;
	double t0 = now_ms();
	for (int i = 0; i < iters; i++) {
		r.address = cur; r.buffer = (uintptr_t)buf;
		r.length = len; r.transferred = 0;
		if (ioctl(fd, APPMEM_READ, &r)) {
			/* 未驻留 / 未映射页会 EFAULT，扫描时应跳过继续 */
			if (errno == EFAULT || errno == EIO) { fail++; }
			else { perror("read"); return 1; }
		} else if (r.transferred != len) {
			fail++;
		} else {
			ok++;
			sum += ((uint64_t *)buf)[0];
		}
		if (stride) cur += stride;
	}
	double t1 = now_ms();

	double total = (double)len * iters;
	double ms = t1 - t0;
	printf("dev=%s pid=%d addr=0x%" PRIx64 " len=%u iters=%d stride=%" PRIu64 "\n",
	       dev, pid, addr, len, iters, stride);
	printf("time=%.3f ms  per-call=%.4f ms  ok=%d fail=%d  throughput=%.2f MB/s  (checksum=%" PRIu64 ")\n",
	       ms, ms / iters, ok, fail, total / ms / 1000.0, sum);
	close(fd);
	free(buf);
	return 0;
}