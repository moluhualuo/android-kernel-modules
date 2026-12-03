/*
 * appmemscan.c - value scan over a target process's rw memory through mstd.
 *
 * Why not a shell loop: every appmemctl invocation is one fork+exec+open+bind,
 * which is both slow and perfectly periodic. A game that watches its own
 * scheduling jitter sees that rhythm. This tool does ONE open and ONE bind,
 * then loops inside a single process with a randomized chunk size and a
 * randomized inter-chunk delay, so the only remaining signal is the ioctl
 * itself.
 *
 * Read-only by design: a write breaks COW pages, which shows up in the
 * target's own /proc/self/smaps (Private_Dirty) and in mapcount churn.
 *
 * Build (host, cross):
 *   aarch64-linux-gnu-gcc -O2 -static -Wall -Wextra -o appmemscan appmemscan.c
 *
 * Usage on device:
 *   ./appmemscan <PID> <VALUE> [-d /dev/mstd] [-r REGION] [-j MINMS-MAXMS] [-v]
 *   VALUE accepts decimal, 0x hex, and -N for signed int32.
 *   -r  only scan maps lines whose path contains REGION (e.g. libil2cpp)
 *   -j  delay range in ms (default 1-30); -j 0-0 keeps it tight on purpose
 *   -v  print every chunk as it is read (progress, noisy)
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

#include "appmem.h"

#define MAX_CHUNK APPMEM_MAX_XFER
#define MIN_CHUNK 16384

struct region {
	unsigned long long start;
	unsigned long long end;
	char perms[8];
	char path[256];
};

static int opt_fd = -1;
static int opt_verbose;
static struct timespec delay_min, delay_max;

static unsigned rnd32(void)
{
	/* xorshift32: cheap, no syscall per chunk */
	static unsigned s = 0x9e3779b9u;
	if (s == 0)
		s = 0x9e3779b9u;
	s ^= s << 13;
	s ^= s >> 17;
	s ^= s << 5;
	return s;
}

static void seed_rng(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	unsigned s = (unsigned)(t.tv_nsec ^ (t.tv_sec << 13) ^ getpid());
	if (!s)
		s = 0x9e3779b9u;
	for (int i = 0; i < 32; i++) {
		s ^= s << 13; s ^= s >> 17; s ^= s << 5;
	}
	/* rnd32 keeps its own static state; burn it into the same stream */
	for (unsigned i = 0; i < (s % 64); i++)
		(void)rnd32();
}

static void delay_once(void)
{
	long lo = delay_min.tv_sec * 1000L + delay_min.tv_nsec / 1000000L;
	long hi = delay_max.tv_sec * 1000L + delay_max.tv_nsec / 1000000L;
	long span = hi - lo;
	if (span <= 0)
		return;
	struct timespec ts;
	long ms = lo + (long)(rnd32() % (unsigned)span);
	ts.tv_sec = ms / 1000;
	ts.tv_nsec = (ms % 1000) * 1000000L;
	nanosleep(&ts, NULL);
}

static size_t parse_value(const char *text, unsigned char out[4])
{
	char *end;
	errno = 0;
	long v;
	if (text[0] == '-' && text[1]) {
		v = strtol(text, &end, 0);
	} else {
		unsigned long u = strtoul(text, &end, 0);
		if (errno || *end || u > 0xffffffffUL)
			return 0;
		v = (long)(int32_t)(uint32_t)u;
	}
	if (errno || *end)
		return 0;
	uint32_t w = (uint32_t)v;
	out[0] = w & 0xff;
	out[1] = (w >> 8) & 0xff;
	out[2] = (w >> 16) & 0xff;
	out[3] = (w >> 24) & 0xff;
	return 4;
}

static int parse_range(const char *text, struct timespec *lo, struct timespec *hi)
{
	long a, b;
	char trail;
	if (sscanf(text, "%ld-%ld%c", &a, &b, &trail) != 2)
		return -1;
	if (a < 0 || b < a)
		return -1;
	lo->tv_sec = a / 1000; lo->tv_nsec = (a % 1000) * 1000000L;
	hi->tv_sec = b / 1000; hi->tv_nsec = (b % 1000) * 1000000L;
	return 0;
}

static int read_maps(int pid, const char *filter, struct region **out, size_t *count)
{
	char path[64];
	snprintf(path, sizeof(path), "/proc/%d/maps", pid);
	FILE *f = fopen(path, "r");
	if (!f) {
		perror(path);
		return -1;
	}

	size_t cap = 256, n = 0;
	struct region *list = calloc(cap, sizeof(*list));
	if (!list) {
		fclose(f);
		return -1;
	}

	char line[1024];
	while (fgets(line, sizeof(line), f)) {
		struct region r;
		memset(&r, 0, sizeof(r));
		int consumed = 0;
		/* start-end perms offset dev inode [path] */
		if (sscanf(line, "%llx-%llx %7s %*s %*s %*s %n",
			   &r.start, &r.end, r.perms, &consumed) < 3)
			continue;
		if (strncmp(r.perms, "rw", 2) != 0)
			continue;
		if (consumed > 0) {
			char *p = line + consumed;
			while (*p == ' ' || *p == '\t')
				p++;
			size_t len = strcspn(p, "\n");
			if (len >= sizeof(r.path))
				len = sizeof(r.path) - 1;
			memcpy(r.path, p, len);
			r.path[len] = 0;
		}
		if (filter && *filter && !strstr(r.path, filter))
			continue;
		if (n == cap) {
			cap *= 2;
			struct region *grown = realloc(list, cap * sizeof(*list));
			if (!grown) {
				free(list);
				fclose(f);
				return -1;
			}
			list = grown;
		}
		list[n++] = r;
	}
	fclose(f);
	*out = list;
	*count = n;
	return 0;
}

static void shuffle(struct region *list, size_t n)
{
	for (size_t i = n; i > 1; i--) {
		size_t j = rnd32() % i;
		struct region t = list[i - 1];
		list[i - 1] = list[j];
		list[j] = t;
	}
}

int main(int argc, char **argv)
{
	const char *dev = "/dev/mstd";
	const char *filter = NULL;
	int pid = 0;
	unsigned char needle[4];
	size_t needle_len = 0;
	int have_value = 0;

	delay_min.tv_sec = 0; delay_min.tv_nsec = 1 * 1000000L;
	delay_max.tv_sec = 0; delay_max.tv_nsec = 30 * 1000000L;

	int i = 1;
	for (; i < argc; i++) {
		if (!strcmp(argv[i], "-d") && i + 1 < argc) {
			dev = argv[++i];
		} else if (!strcmp(argv[i], "-r") && i + 1 < argc) {
			filter = argv[++i];
		} else if (!strcmp(argv[i], "-j") && i + 1 < argc) {
			if (parse_range(argv[++i], &delay_min, &delay_max)) {
				fprintf(stderr, "bad -j range (expected MINMS-MAXMS)\n");
				return 2;
			}
		} else if (!strcmp(argv[i], "-v")) {
			opt_verbose = 1;
		} else if (!pid) {
			pid = atoi(argv[i]);
		} else if (!have_value) {
			needle_len = parse_value(argv[i], needle);
			if (!needle_len) {
				fprintf(stderr, "bad value: %s\n", argv[i]);
				return 2;
			}
			have_value = 1;
		} else {
			fprintf(stderr, "unexpected argument: %s\n", argv[i]);
			return 2;
		}
	}
	if (pid <= 0 || !have_value) {
		fprintf(stderr,
			"usage: %s PID VALUE [-d /dev/mstd] [-r REGION] [-j MINMS-MAXMS] [-v]\n",
			argv[0]);
		return 2;
	}

	struct region *regions = NULL;
	size_t nregions = 0;
	if (read_maps(pid, filter, &regions, &nregions)) {
		fprintf(stderr, "cannot read maps for pid %d\n", pid);
		return 3;
	}
	if (!nregions) {
		fprintf(stderr, "no rw regions matched (filter=%s)\n",
			filter ? filter : "none");
		free(regions);
		return 3;
	}

	seed_rng();
	shuffle(regions, nregions);

	opt_fd = open(dev, O_RDWR | O_CLOEXEC);
	if (opt_fd == -1) {
		perror(dev);
		free(regions);
		return 3;
	}

	struct appmem_bind bind_req = { .pid = pid, .reserved = 0 };
	if (ioctl(opt_fd, APPMEM_BIND, &bind_req)) {
		perror("ioctl BIND");
		close(opt_fd);
		free(regions);
		return 4;
	}

	unsigned char *buf = malloc(MAX_CHUNK);
	if (!buf) {
		close(opt_fd);
		free(regions);
		return 4;
	}

	unsigned long long scanned = 0;
	unsigned long long hits = 0;

	for (size_t ri = 0; ri < nregions; ri++) {
		unsigned long long size = regions[ri].end - regions[ri].start;
		unsigned long long off = 0;
		while (off < size) {
			unsigned span = (unsigned)(MAX_CHUNK - MIN_CHUNK);
			unsigned long long n = MIN_CHUNK + (rnd32() % (span ? span : 1));
			if (off + n > size)
				n = size - off;

			struct appmem_xfer xfer = {
				.address = regions[ri].start + off,
				.buffer = (uint64_t)(uintptr_t)buf,
				.length = (uint32_t)n,
				.transferred = 0,
			};
			if (ioctl(opt_fd, APPMEM_READ, &xfer)) {
				/* region vanished or is unreadable: skip it, keep going */
				if (errno == ESRCH || errno == EFAULT || errno == EIO)
					break;
				perror("ioctl READ");
				break;
			}
			scanned += xfer.transferred;

			for (uint32_t k = 0; k + needle_len <= xfer.transferred; k++) {
				if (memcmp(buf + k, needle, needle_len) == 0) {
					hits++;
					printf("FOUND 0x%llx  (maps %llx-%llx %s%s)\n",
					       regions[ri].start + off + k,
					       regions[ri].start, regions[ri].end,
					       regions[ri].perms,
					       regions[ri].path[0] ? " " : "");
					if (regions[ri].path[0])
						printf("             path %s\n", regions[ri].path);
				}
			}
			if (opt_verbose)
				fprintf(stderr, "\r0x%llx / %zu regions, %llu B scanned",
					regions[ri].start + off, nregions, scanned);

			off += xfer.transferred ? xfer.transferred : n;
			delay_once();
		}
	}
	if (opt_verbose)
		fputc('\n', stderr);

	printf("done: %zu regions, %llu bytes read, %llu hit(s)\n",
	       nregions, scanned, hits);

	free(buf);
	close(opt_fd);       /* one open, one bind, one close */
	free(regions);
	return 0;
}
