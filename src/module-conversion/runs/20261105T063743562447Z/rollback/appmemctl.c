#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <limits.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
#include "appmem.h"

_Static_assert(sizeof(struct appmem_bind) == 8, "bind ABI mismatch");
_Static_assert(sizeof(struct appmem_xfer) == 24, "xfer ABI mismatch");
_Static_assert(APPMEM_READ == 0xc0184141U, "read ioctl ABI mismatch");

static int bind_target(int fd, pid_t pid)
{
    struct appmem_bind req = { .pid = pid };
    return ioctl(fd, APPMEM_BIND, &req);
}

static int transfer(int fd, int writing, uint64_t address, void *buffer,
                    uint32_t length)
{
    struct appmem_xfer req = {
        .address = address, .buffer = (uintptr_t)buffer, .length = length
    };
    if (ioctl(fd, writing ? APPMEM_WRITE : APPMEM_READ, &req) == -1)
        return -1;
    if (req.transferred != length) {
        fprintf(stderr, "Short %s: %u/%u bytes; operation is not atomic\n",
                writing ? "write" : "read", req.transferred, length);
        errno = EIO;
        return -1;
    }
    return 0;
}

static int pipe_io(int fd, void *data, size_t length, int writing)
{
    unsigned char *p = data;
    while (length) {
        ssize_t n = writing ? write(fd, p, length) : read(fd, p, length);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0) {
            if (!n)
                errno = EPIPE;
            return -1;
        }
        p += n;
        length -= (size_t)n;
    }
    return 0;
}

static int selftest(void)
{
    int ready[2], command[2], fd = -1, status = 0, result = 1;
    int saved = 0, dirty = 0;
    pid_t child;
    uint64_t address;
    uint32_t original = 0, observed = 0, changed = 0xaabbccddU;
    unsigned char byte = 1;

    signal(SIGPIPE, SIG_IGN);
    if (pipe(ready)) {
        perror("pipe");
        return 1;
    }
    if (pipe(command)) {
        perror("pipe");
        close(ready[0]); close(ready[1]);
        return 1;
    }
    child = fork();
    if (child == -1) {
        perror("fork");
        close(ready[0]); close(ready[1]);
        close(command[0]); close(command[1]);
        return 1;
    }
    if (!child) {
        volatile uint32_t value = 0x11223344U;
        uint64_t remote = (uintptr_t)&value;
        uint32_t report;
        close(ready[0]); close(command[1]);
        if (pipe_io(ready[1], &remote, sizeof(remote), 1))
            _exit(2);
        for (int i = 0; i < 2; ++i) {
            if (pipe_io(command[0], &byte, 1, 0))
                _exit(2);
            report = value;
            if (pipe_io(ready[1], &report, sizeof(report), 1))
                _exit(2);
        }
        _exit(0);
    }
    close(ready[1]); close(command[0]);
    if (pipe_io(ready[0], &address, sizeof(address), 0))
        goto fail;
    fd = open("/dev/appmem", O_RDWR | O_CLOEXEC);
    if (fd == -1 || bind_target(fd, child))
        goto fail;
    if (transfer(fd, 0, address, &original, sizeof(original)))
        goto fail;
    saved = 1;
    if (original != 0x11223344U) {
        errno = EIO;
        goto fail;
    }
    printf("BASELINE: pid=%ld address=0x%" PRIx64 " value=0x%08" PRIx32 "\n",
           (long)child, address, original);
    dirty = 1;
    if (transfer(fd, 1, address, &changed, sizeof(changed)) ||
        transfer(fd, 0, address, &observed, sizeof(observed)))
        goto fail;
    if (observed != changed) {
        errno = EIO;
        goto fail;
    }
    if (pipe_io(command[1], &byte, 1, 1) ||
        pipe_io(ready[0], &observed, sizeof(observed), 0))
        goto fail;
    if (observed != changed) {
        errno = EIO;
        goto fail;
    }
    printf("MODIFIED: child observed=0x%08" PRIx32 "\n", observed);
    if (transfer(fd, 1, address, &original, sizeof(original)))
        goto fail;
    dirty = 0;
    if (transfer(fd, 0, address, &observed, sizeof(observed)))
        goto fail;
    if (observed != original) {
        errno = EIO;
        goto fail;
    }
    if (pipe_io(command[1], &byte, 1, 1) ||
        pipe_io(ready[0], &observed, sizeof(observed), 0))
        goto fail;
    if (observed != original) {
        errno = EIO;
        goto fail;
    }
    printf("ROLLBACK: child observed=0x%08" PRIx32 "\n", observed);
    result = 0;
    goto cleanup;
fail:
    perror("selftest");
cleanup:
    /* A failed write may already have changed some bytes. Restore even then. */
    if (saved && dirty && transfer(fd, 1, address, &original, sizeof(original)))
        perror("ROLLBACK FAILED");
    if (fd != -1)
        close(fd);
    close(command[1]); close(ready[0]);
    pid_t waited;
    do { waited = waitpid(child, &status, 0); } while (waited < 0 && errno == EINTR);
    if (waited < 0 || !WIFEXITED(status) || WEXITSTATUS(status))
        result = 1;
    if (!result)
        puts("PASS: cross-process read/write/restore");
    return result;
}

static int parse_number(const char *text, uint64_t maximum, uint64_t *value)
{
    char *end;
    if (!*text || *text == '-' || *text == '+' || *text == ' ' || *text == '\t')
        return -1;
    errno = 0;
    unsigned long long n = strtoull(text, &end, 0);
    if (errno || *end || n > maximum)
        return -1;
    *value = n;
    return 0;
}

static int hex_digit(unsigned char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

int main(int argc, char **argv)
{
    uint64_t pid, address, length;
    unsigned char *buffer;
    int fd, writing, result = 1;

    if (argc == 2 && !strcmp(argv[1], "selftest"))
        return selftest();
    if (argc != 5 || (strcmp(argv[2], "read") && strcmp(argv[2], "write"))) {
        fprintf(stderr, "Usage: %s selftest | PID read ADDRESS LENGTH | PID write ADDRESS HEX\n", argv[0]);
        return 2;
    }
    writing = !strcmp(argv[2], "write");
    if (parse_number(argv[1], INT_MAX, &pid) || !pid ||
        parse_number(argv[3], UINTPTR_MAX, &address)) {
        fputs("Invalid PID/address\n", stderr);
        return 2;
    }
    if (writing) {
        size_t count = strlen(argv[4]);
        if (!count || count % 2 || count / 2 > APPMEM_MAX_XFER) {
            fputs("HEX must contain 1..65536 complete bytes\n", stderr);
            return 2;
        }
        length = count / 2;
    } else if (parse_number(argv[4], APPMEM_MAX_XFER, &length) || !length) {
        fputs("LENGTH must be 1..65536\n", stderr);
        return 2;
    }
    buffer = calloc((size_t)length, 1);
    if (!buffer) { perror("calloc"); return 1; }
    if (writing) {
        for (size_t i = 0; i < length; ++i) {
            int a = hex_digit((unsigned char)argv[4][2 * i]);
            int b = hex_digit((unsigned char)argv[4][2 * i + 1]);
            if (a < 0 || b < 0) {
                fputs("Invalid HEX\n", stderr);
                free(buffer);
                return 2;
            }
            buffer[i] = (unsigned char)((a << 4) | b);
        }
    }
    fd = open("/dev/appmem", O_RDWR | O_CLOEXEC);
    if (fd == -1) { perror("open /dev/appmem"); goto out; }
    if (bind_target(fd, (pid_t)pid)) { perror("bind"); goto out_fd; }
    if (transfer(fd, writing, address, buffer, (uint32_t)length)) {
        perror(writing ? "write (may have partially applied)" : "read");
        goto out_fd;
    }
    if (writing)
        printf("wrote %" PRIu64 " bytes\n", length);
    else {
        for (size_t i = 0; i < length; ++i)
            printf("%02x", buffer[i]);
        putchar('\n');
    }
    result = 0;
out_fd:
    close(fd);
out:
    free(buffer);
    return result;
}
