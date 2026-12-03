/*
 * statprobe - reproduce exactly what an app process can see.
 *
 * --uid N      switch DAC identity (setresgid/setresuid)
 * --con DOMAIN switch SELinux domain via /proc/self/attr/current
 * Both       closest to a real untrusted_app process. setuid MUST come
 *             before setcon: after dropping to an app domain there is no
 *             CAP_SETUID left.
 *
 * Build: aarch64-linux-gnu-gcc -O2 -static -o statprobe-aarch64 statprobe.c
 */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

static const char *paths[] = {
	"/system/bin/su",
	"/system/xbin/su",
	"/sbin/su",
	"/su/bin/su",
	"/data/local/tmp",
	"/data/adb",
	"/dev/mstd",
	"/dev/z8k2vq",
	"/proc/misc",
	"/proc/modules",
	"/proc/sys/kernel/tainted",
	"/proc/vmstat",
	"/sys/class/misc/mstd",
	"/sys/class/misc/modhide",
	"/sys/devices/virtual/misc/mstd",
	/* real (randomised) device name: proves enumeration is the barrier,
	 * not SELinux - a caller that already knows the name does get a hit */
	"/sys/class/misc/z8k2vq",
	"/sys/devices/virtual/misc/z8k2vq",
	"/data/adb/mstd",
	"/data/adb/mstd/mstd.ko",
	"/data/adb/mstd/tools/appmemctl",
};

static void probe_one(const char *p)
{
	struct stat st;
	int rc, e;

	errno = 0;
	rc = stat(p, &st);
	e = errno;
	printf("  stat   %-36s %s", p, rc ? "FAIL " : "OK   ");
	if (rc)
		printf("errno=%-3d %s\n", e, strerror(e));
	else
		printf("mode=%07o size=%lld\n", st.st_mode, (long long)st.st_size);

	errno = 0;
	rc = access(p, F_OK);
	e = errno;
	printf("  access %-36s %s", p, rc ? "FAIL " : "OK   ");
	if (rc)
		printf("errno=%-3d %s\n", e, strerror(e));
	else
		printf("\n");

	errno = 0;
	rc = open(p, O_RDONLY);
	e = errno;
	printf("  open   %-36s %s", p, rc < 0 ? "FAIL " : "OK   ");
	if (rc < 0)
		printf("errno=%-3d %s\n", e, strerror(e));
	else {
		printf("\n");
		close(rc);
	}
}

/* Full opendir -> readdir -> per-entry stat chain. */
static void probe_dir(const char *p)
{
	DIR *d;
	struct dirent *de;
	struct stat st;
	int n = 0, ok = 0, ko = 0;
	char buf[512];

	errno = 0;
	d = opendir(p);
	if (!d) {
		printf("  opendir %-35s FAIL errno=%-3d %s\n", p, errno,
		       strerror(errno));
		return;
	}
	printf("  opendir %-35s OK\n", p);
	while ((de = readdir(d))) {
		if (!strcmp(de->d_name, ".") || !strcmp(de->d_name, ".."))
			continue;
		n++;
		snprintf(buf, sizeof(buf), "%s/%s", p, de->d_name);
		if (stat(buf, &st) == 0)
			ok++;
		if (strstr(de->d_name, ".ko"))
			ko++;
	}
	closedir(d);
	printf("  readdir %-35s entries=%d stat_ok=%d ko=%d\n", p, n, ok, ko);
}

/* Hard-coded names: what an anti-cheat with a name list would try. */
static void probe_known(const char *dir)
{
	static const char *names[] = {
		"modhide.ko", "mstd.ko", "appmemctl", "memtool.sh",
		"gate-ladder.sh", "hello.ko", "appmemscan", "statprobe",
		"mstd", "z8k2vq",
	};
	struct stat st;
	char buf[512];
	int hits = 0;

	printf("  -- hard-coded names under %s --\n", dir);
	for (size_t i = 0; i < sizeof(names) / sizeof(names[0]); i++) {
		snprintf(buf, sizeof(buf), "%s/%s", dir, names[i]);
		errno = 0;
		if (stat(buf, &st) == 0) {
			printf("  stat   %-36s OK  <-- EXPOSED\n", buf);
			hits++;
		} else {
			printf("  stat   %-36s FAIL errno=%d\n", buf, errno);
		}
	}
	printf("  hard-coded hits: %d\n", hits);
}

static int set_con(const char *dom)
{
	char buf[128];
	int fd, n, ret;

	n = snprintf(buf, sizeof(buf), "%s", dom);
	fd = open("/proc/self/attr/current", O_WRONLY);
	if (fd < 0) {
		printf("setcon: open: %s\n", strerror(errno));
		return -1;
	}
	ret = write(fd, buf, n);
	close(fd);
	if (ret != n) {
		printf("setcon: write: %s\n", strerror(errno));
		return -1;
	}
	return 0;
}

static void show_con(void)
{
	char buf[256];
	int fd = open("/proc/self/attr/current", O_RDONLY);
	ssize_t n;

	if (fd < 0) {
		printf("con=?");
		return;
	}
	n = read(fd, buf, sizeof(buf) - 1);
	close(fd);
	if (n > 0) {
		buf[n] = '\0';
		if (buf[n - 1] == '\n')
			buf[n - 1] = '\0';
		printf("con=%s", buf);
	}
}

int main(int argc, char **argv)
{
	uid_t want_uid = (uid_t)-1;
	const char *want_con = NULL;

	for (int i = 1; i < argc; i++) {
		if (!strcmp(argv[i], "--uid") && i + 1 < argc)
			want_uid = (uid_t)strtoul(argv[++i], NULL, 10);
		else if (!strcmp(argv[i], "--con") && i + 1 < argc)
			want_con = argv[++i];
	}

	if (want_uid != (uid_t)-1) {
		if (setresgid(want_uid, want_uid, want_uid) ||
		    setresuid(want_uid, want_uid, want_uid)) {
			perror("setresuid");
			return 1;
		}
	}
	if (want_con && set_con(want_con))
		return 2;

	printf("=== uid=%d gid=%d ", getuid(), getgid());
	show_con();
	printf(" ===\n");

	for (size_t i = 0; i < sizeof(paths) / sizeof(paths[0]); i++)
		probe_one(paths[i]);

	probe_dir("/sys/class/misc");
	probe_dir("/dev");
	probe_dir("/data/local/tmp");
	probe_dir("/data/adb");
	probe_dir("/data/adb/mstd");
	probe_known("/data/local/tmp");
	probe_known("/data/adb/mstd/tools");
	return 0;
}
