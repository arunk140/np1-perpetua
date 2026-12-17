/* SPDX-License-Identifier: LGPL-2.1-or-later */
/* Is Spacewar's preloaded keymaster (Keymaster 4.x) reachable over
 * /dev/qseecom_app? Looks the app up by both stock names, then sends two
 * queries: GET_VERSION and GET_HMAC_SHARING_PARAMS. It sends no PIN, agrees no
 * key, registers no listener and loads nothing. Seed and nonce are never
 * printed, only their sizes. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/qcom_qseecom.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#define KM_GET_VERSION 0x200u
#define KM_NEW_GET_HMAC_SHARING_PARAMS 0x220eu
#define REPLY_SIZE 4096u

static uint32_t le32(const uint8_t *p)
{ return p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24; }

static int command(int fd, uint32_t app, const char *name, uint32_t id, uint8_t *reply)
{
    uint8_t request[4] = {id, id >> 8, id >> 16, id >> 24};
    struct qcom_qseecom_send s = {.app_id = app, .req_len = sizeof(request), .rsp_len = REPLY_SIZE,
        .req_ptr = (uintptr_t)request, .rsp_ptr = (uintptr_t)reply};
    memset(reply, 0, REPLY_SIZE);
    if (ioctl(fd, QCOM_QSEECOM_IOC_SEND, &s)) { printf("%s: %s\n", name, strerror(errno)); return -1; }
    printf("%s: status=%d\n", name, (int32_t)le32(reply));
    return 0;
}

int main(void)
{
    static const char *const names[] = {"keymaster64", "keymaster"};
    static uint8_t reply[REPLY_SIZE];
    uint32_t app = 0;
    int fd = open("/dev/qseecom_app", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("/dev/qseecom_app"); return 2; }
    for (unsigned i = 0; i < 2; i++) {
        struct qcom_qseecom_lookup lk = {0};
        strcpy(lk.name, names[i]);
        if (ioctl(fd, QCOM_QSEECOM_IOC_LOOKUP, &lk)) { printf("lookup %s: %s\n", names[i], strerror(errno)); continue; }
        printf("lookup %s: app id %u\n", names[i], lk.app_id);
        if (!app) app = lk.app_id;
    }
    if (!app) return 1;

    if (command(fd, app, "GET_VERSION", KM_GET_VERSION, reply)) return 1;
    printf("  version words: %u %u %u %u\n", le32(reply + 4), le32(reply + 8), le32(reply + 12), le32(reply + 16));

    if (command(fd, app, "GET_HMAC_SHARING_PARAMS", KM_NEW_GET_HMAC_SHARING_PARAMS, reply)) return 1;
    uint32_t length = le32(reply + 4);
    printf("  cbor length=%u\n", length);
    /* Expected: {41: bstr seed, 42: bstr nonce(32)}; print heads only. */
    const uint8_t *p = reply + 8, *end = p + (length <= REPLY_SIZE - 8 ? length : 0);
    if (p < end) printf("  map head=%#x\n", *p++);
    while (end - p >= 4) {
        unsigned label = p[0] == 0x18 ? p[1] : p[0]; p += p[0] == 0x18 ? 2 : 1;
        unsigned head = *p++, size = head & 31;
        if (head >> 5 != 2 || size > 24) { printf("  label %u: unexpected head %#x\n", label, head); break; }
        if (size == 24) size = *p++;
        printf("  label %u: %u bytes\n", label, size);
        if (size > (size_t)(end - p)) break;
        p += size;
    }
    explicit_bzero(reply, sizeof(reply));
    close(fd);
    return 0;
}
