/* memdump.c — 经 /dev/mstd 把目标进程一段内存原样 dump 到文件 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

struct appmem_bind { int32_t pid; uint32_t reserved; };
struct appmem_xfer {
	uint64_t address; uint64_t buffer; uint32_t length; uint32_t transferred;
};
#define APPMEM_BIND _IOW('A', 0x40, struct appmem_bind)
#define APPMEM_READ _IOWR('A', 0x41, struct appmem_xfer)
#define CHUNK (64 * 1024)

int main(int argc, char **argv)
{
	if (argc < 6) {
		fprintf(stderr, "usage: %s DEV PID ADDR LEN OUTFILE\n", argv[0]);
		return 2;
	}
	int fd = open(argv[1], O_RDWR | O_CLOEXEC);
	if (fd < 0) { perror("open dev"); return 1; }
	struct appmem_bind b = { .pid = (int32_t)strtol(argv[2], NULL, 0), .reserved = 0 };
	if (ioctl(fd, APPMEM_BIND, &b)) { perror("bind"); return 1; }

	uint64_t addr = strtoull(argv[3], NULL, 0);
	uint64_t len = strtoull(argv[4], NULL, 0);
	FILE *out = fopen(argv[5], "wb");
	if (!out) { perror("fopen out"); return 1; }

	unsigned char *buf = malloc(CHUNK);
	if (!buf) { perror("malloc"); return 1; }

	uint64_t done = 0;
	int calls = 0, faults = 0;
	while (done < len) {
		uint32_t n = (len - done < CHUNK) ? (uint32_t)(len - done) : CHUNK;
		struct appmem_xfer r = { .address = addr + done, .buffer = (uintptr_t)buf,
					 .length = n, .transferred = 0 };
		if (ioctl(fd, APPMEM_READ, &r) || r.transferred != n) {
			faults++;
			break;		/* 不写出半块，避免污染比对 */
		}
		fwrite(buf, 1, n, out);
		done += n;
		calls++;
	}
	fclose(out);
	printf("dumped %" PRIu64 " bytes in %d calls, faults=%d -> %s\n",
	       done, calls, faults, argv[5]);
	close(fd);
	free(buf);
	return faults ? 1 : 0;
}