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
_Static_assert(sizeof(struct appmem_ctrl) == 8, "ctrl ABI mismatch");
_Static_assert(APPMEM_READ == 0xc0184141U, "read ioctl ABI mismatch");

static const char *opt_dev = "/dev/mstd";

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
    fd = open(opt_dev, O_RDWR | O_CLOEXEC);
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

static int cmd_hide(int scrub)
{
    struct appmem_ctrl ctrl = { .flags = scrub ? APPMEM_F_SCRUB_NAME : 0 };
    int fd = open(opt_dev, O_RDWR | O_CLOEXEC), ret;

    if (fd == -1) {
        perror("open");
        return 3;
    }
    ret = ioctl(fd, APPMEM_HIDE, &ctrl);
    close(fd);
    if (ret) {
        perror("ioctl HIDE");
        return 4;
    }
    puts("hidden");
    return 0;
}

static int cmd_detach(void)
{
    struct appmem_ctrl ctrl = { .flags = 0 };
    int fd = open(opt_dev, O_RDWR | O_CLOEXEC), ret;

    if (fd == -1) {
        perror("open");
        return 3;
    }
    ret = ioctl(fd, APPMEM_DETACH, &ctrl);
    close(fd);
    if (ret) {
        perror("ioctl DETACH");
        return 4;
    }
    puts("device detached (open fds keep working)");
    return 0;
}

static int cmd_status(void)
{
    struct appmem_status st;
    int fd = open(opt_dev, O_RDWR | O_CLOEXEC), ret;

    if (fd == -1) {
        perror("open");
        return 3;
    }
    ret = ioctl(fd, APPMEM_STATUS, &st);
    close(fd);
    if (ret) {
        perror("ioctl STATUS");
        return 4;
    }
    printf("abi_version=%u hidden=%u dev_detached=%u name_scrubbed=%u\n",
           st.abi_version, st.hidden, st.dev_detached, st.name_scrubbed);
    printf("list_offset=%u kobj_offset=%u\n", st.list_offset, st.kobj_offset);
    return 0;
}

/*
 * dump: read an arbitrary length by chunking here, inside the process.
 *
 * This exists because Android's mksh evaluates $(( )) with 32-bit signed
 * arithmetic, so a shell loop over a 64-bit address silently wraps
 * (0x77e344d000 becomes -482029568) and every read lands on the wrong
 * address. Doing the addition in C keeps the address 64-bit and also avoids
 * one fork/exec per 64 KiB block (measured 4.4 MB/s via shell vs 8427 MB/s
 * in-process).
 */
static int cmd_dump(pid_t pid, uint64_t address, uint64_t length,
                    const char *outpath)
{
    unsigned char *buffer;
    FILE *fp = NULL;
    int fd, result = 1;
    uint64_t off = 0;

    buffer = malloc(APPMEM_MAX_XFER);
    if (!buffer) {
        perror("malloc");
        return 1;
    }
    if (outpath) {
        fp = fopen(outpath, "wb");
        if (!fp) {
            perror("fopen");
            free(buffer);
            return 1;
        }
    }

    fd = open(opt_dev, O_RDWR | O_CLOEXEC);
    if (fd == -1) {
        perror("open");
        goto out;
    }
    if (bind_target(fd, pid)) {
        perror("bind");
        goto out_fd;
    }

    while (off < length) {
        uint32_t n = APPMEM_MAX_XFER;
        if (length - off < n)
            n = (uint32_t)(length - off);
        if (transfer(fd, 0, address + off, buffer, n)) {
            fprintf(stderr,
                    "dump stopped at offset %" PRIu64 " (0x%" PRIx64
                    "); %" PRIu64 " of %" PRIu64 " bytes already written\n",
                    off, address + off, off, length);
            goto out_fd;
        }
        if (fp) {
            if (fwrite(buffer, 1, n, fp) != n) {
                perror("fwrite");
                goto out_fd;
            }
        } else {
            for (uint32_t j = 0; j < n; ++j)
                printf("%02x", buffer[j]);
        }
        off += n;
    }

    if (fp) {
        if (fflush(fp)) {
            perror("fflush");
            goto out_fd;
        }
        printf("dumped %" PRIu64 " bytes  0x%" PRIx64 " .. 0x%" PRIx64
               " -> %s\n", length, address, address + length, outpath);
    } else {
        putchar('\n');
    }
    result = 0;

out_fd:
    close(fd);
out:
    if (fp)
        fclose(fp);
    free(buffer);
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

static void usage(const char *prog)
{
    fprintf(stderr,
        "usage: %s [-d DEV] selftest\n"
        "       %s [-d DEV] PID read ADDRESS LENGTH\n"
        "       %s [-d DEV] PID write ADDRESS HEX\n"
        "       %s [-d DEV] PID dump ADDRESS LENGTH [-o FILE]\n"
        "       %s [-d DEV] hide [--scrub] | detach | status\n"
        "defaults: DEV=%s\n"
        "note: dump chunks the transfer in 64 KiB pieces inside this process;\n"
        "      do not loop over addresses in the device shell, whose $(( ))\n"
        "      is 32-bit and wraps above 0x7fffffff.\n",
        prog, prog, prog, prog, prog, opt_dev);
}

int main(int argc, char **argv)
{
    uint64_t pid, address, length;
    unsigned char *buffer;
    int fd, writing, result = 1;
    int i = 1;

    /* -d DEV before the subcommand. */
    while (i < argc && argv[i][0] == '-') {
        if (!strcmp(argv[i], "-d") && i + 1 < argc) {
            opt_dev = argv[i + 1];
            i += 2;
        } else {
            usage(argv[0]);
            return 2;
        }
    }
    if (i >= argc) {
        usage(argv[0]);
        return 2;
    }

    if (!strcmp(argv[i], "selftest") && i + 1 == argc)
        return selftest();
    if (!strcmp(argv[i], "hide")) {
        if (i + 1 < argc && strcmp(argv[i + 1], "--scrub")) {
            usage(argv[0]);
            return 2;
        }
        if (i + 2 < argc) {
            usage(argv[0]);
            return 2;
        }
        return cmd_hide(i + 1 < argc);
    }
    if (!strcmp(argv[i], "detach") && i + 1 == argc)
        return cmd_detach();
    if (!strcmp(argv[i], "status") && i + 1 == argc)
        return cmd_status();

    if (i + 1 < argc && !strcmp(argv[i + 1], "dump")) {
        /* PID dump ADDRESS LENGTH [-o FILE] */
        int rest = argc - i;
        const char *outpath = NULL;

        if (rest == 6 && !strcmp(argv[i + 4], "-o")) {
            outpath = argv[i + 5];
        } else if (rest != 4) {
            usage(argv[0]);
            return 2;
        }
        if (parse_number(argv[i], INT_MAX, &pid) || !pid ||
            parse_number(argv[i + 2], UINTPTR_MAX, &address) ||
            parse_number(argv[i + 3], UINT32_MAX, &length) || !length) {
            fputs("Invalid PID/address/length (LENGTH 1..4294967295)\n", stderr);
            return 2;
        }
        return cmd_dump((pid_t)pid, address, length, outpath);
    }

    if (argc - i != 4 || (strcmp(argv[i + 1], "read") && strcmp(argv[i + 1], "write"))) {
        usage(argv[0]);
        return 2;
    }
    writing = !strcmp(argv[i + 1], "write");
    if (parse_number(argv[i], INT_MAX, &pid) || !pid ||
        parse_number(argv[i + 2], UINTPTR_MAX, &address)) {
        fputs("Invalid PID/address\n", stderr);
        return 2;
    }
    if (writing) {
        size_t count = strlen(argv[i + 3]);
        if (!count || count % 2 || count / 2 > APPMEM_MAX_XFER) {
            fputs("HEX must contain 1..65536 complete bytes\n", stderr);
            return 2;
        }
        length = count / 2;
    } else if (parse_number(argv[i + 3], APPMEM_MAX_XFER, &length) || !length) {
        fputs("LENGTH must be 1..65536\n", stderr);
        return 2;
    }
    buffer = calloc((size_t)length, 1);
    if (!buffer) { perror("calloc"); return 1; }
    if (writing) {
        for (size_t j = 0; j < length; ++j) {
            int a = hex_digit((unsigned char)argv[i + 3][2 * j]);
            int b = hex_digit((unsigned char)argv[i + 3][2 * j + 1]);
            if (a < 0 || b < 0) {
                fputs("Invalid HEX\n", stderr);
                free(buffer);
                return 2;
            }
            buffer[j] = (unsigned char)((a << 4) | b);
        }
    }
    fd = open(opt_dev, O_RDWR | O_CLOEXEC);
    if (fd == -1) { perror("open"); goto out; }
    if (bind_target(fd, (pid_t)pid)) { perror("bind"); goto out_fd; }
    if (transfer(fd, writing, address, buffer, (uint32_t)length)) {
        perror(writing ? "write (may have partially applied)" : "read");
        goto out_fd;
    }
    if (writing)
        printf("wrote %" PRIu64 " bytes\n", length);
    else {
        for (size_t j = 0; j < length; ++j)
            printf("%02x", buffer[j]);
        putchar('\n');
    }
    result = 0;
out_fd:
    close(fd);
out:
    free(buffer);
    return result;
}
