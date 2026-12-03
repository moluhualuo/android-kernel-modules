/* dirp — app 视角的目录枚举探针：readdir 能否列出 misc/sysfs 里的模块节点 */
#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <dirent.h>

static void L(const char *p)
{
	DIR *d;
	struct dirent *e;
	int n = 0, hit = 0;

	errno = 0;
	d = opendir(p);
	if (!d) {
		printf("opendir %-30s FAIL errno=%d %s\n", p, errno,
		       strerror(errno));
		return;
	}
	while ((e = readdir(d))) {
		if (!strcmp(e->d_name, ".") || !strcmp(e->d_name, ".."))
			continue;
		n++;
		if (strstr(e->d_name, "mstd") || strstr(e->d_name, "modhide")) {
			hit = 1;
			printf("  >>> HIT entry: %s\n", e->d_name);
		}
	}
	closedir(d);
	printf("opendir %-30s OK entries=%d hit=%d\n", p, n, hit);
}

static void S(const char *p)
{
	struct stat st;

	errno = 0;
	if (stat(p, &st))
		printf("stat    %-30s FAIL errno=%d %s\n", p, errno,
		       strerror(errno));
	else
		printf("stat    %-30s OK mode=%07o\n", p, st.st_mode);
}

static int set_con(const char *dom)
{
	char buf[128];
	int fd, n, ret;

	n = snprintf(buf, sizeof(buf), "%s", dom);
	fd = open("/proc/self/attr/current", O_WRONLY);
	if (fd < 0)
		return -1;
	ret = write(fd, buf, n);
	close(fd);
	return ret == n ? 0 : -1;
}

int main(int argc, char **argv)
{
	uid_t uid = (uid_t)-1;
	const char *con = NULL;

	for (int i = 1; i < argc; i++) {
		if (!strcmp(argv[i], "--uid") && i + 1 < argc)
			uid = (uid_t)strtoul(argv[++i], NULL, 10);
		else if (!strcmp(argv[i], "--con") && i + 1 < argc)
			con = argv[++i];
	}
	if (uid != (uid_t)-1 &&
	    (setresgid(uid, uid, uid) || setresuid(uid, uid, uid))) {
		perror("setresuid");
		return 1;
	}
	if (con && set_con(con))
		printf("setcon failed: %s\n", strerror(errno));

	printf("=== uid=%d ===\n", getuid());
	L("/sys/class/misc");
	L("/sys/module");
	L("/dev");
	L("/proc");
	L("/sys/class");
	S("/sys/class/misc/mstd");
	S("/sys/class/misc/modhide");
	S("/sys/module/mstd");
	S("/sys/module/modhide");
	S("/dev/mstd");
	return 0;
}
