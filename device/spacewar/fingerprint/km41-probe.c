/* SPDX-License-Identifier: LGPL-2.1-or-later */
/* Is Spacewar's preloaded keymaster64 (Keymaster 4.1) reachable over qcomtee?
 * Sends two queries only: GET_VERSION and GET_HMAC_SHARING_PARAMS. It sends no
 * PIN, agrees no key, and needs no storage listener. Seed and nonce are never
 * printed, only their sizes. Connection as in phonewave's
 * services/fingerprint/goodix/gatekeeper-qcomtee.c. */
#define _GNU_SOURCE
#include "qcomtee_object.h"
#include "qcomtee_object_types.h"
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#define KM_GET_VERSION 0x200u
#define KM_NEW_GET_HMAC_SHARING_PARAMS 0x220eu
#define REPLY_SIZE 4096u

static struct qcomtee_param in(void *p, size_t n)
{ return (struct qcomtee_param){.attr = QCOMTEE_UBUF_INPUT, .ubuf = {p, n}}; }
static struct qcomtee_param out(void *p, size_t n)
{ return (struct qcomtee_param){.attr = QCOMTEE_UBUF_OUTPUT, .ubuf = {p, n}}; }
static struct qcomtee_param noobj(void)
{ return (struct qcomtee_param){.attr = QCOMTEE_OBJREF_INPUT, .object = NULL}; }
static struct qcomtee_param newobj(void)
{ return (struct qcomtee_param){.attr = QCOMTEE_OBJREF_OUTPUT}; }

static int invoke(struct qcomtee_object *o, const char *name, uint32_t op,
                  struct qcomtee_param *p, int n)
{
    qcomtee_result_t service = UINT32_MAX;
    int ret = qcomtee_object_invoke(o, op, p, n, &service);
    printf("%s: transport=%d service=%d\n", name, ret, (int32_t)service);
    return ret || service ? -1 : 0;
}

static uint32_t le32(const uint8_t *p)
{ return p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24; }

static int command(struct qcomtee_object *app, const char *name, uint32_t id, uint8_t *reply)
{
    uint8_t request[4] = {id, id >> 8, id >> 16, id >> 24}, request_out[4];
    uint32_t offsets[4] = {0}, is64 = 1;
    memset(reply, 0, REPLY_SIZE);
    struct qcomtee_param p[] = {
        in(request, sizeof(request)), in(reply, REPLY_SIZE), in(offsets, sizeof(offsets)), in(&is64, 4),
        out(request_out, sizeof(request_out)), out(reply, REPLY_SIZE), noobj(), noobj(), noobj(), noobj()
    };
    int ret = invoke(app, name, 0, p, 10);
    if (!ret) printf("  reply=%zu status=%d\n", p[5].ubuf.size, (int32_t)le32(reply));
    return ret;
}

int main(void)
{
    static uint8_t reply[REPLY_SIZE];
    struct qcomtee_object *root, *env = NULL, *loader = NULL, *app = NULL;
    int ret = 1;
    if (geteuid()) { fprintf(stderr, "needs root for /dev/tee0\n"); return 2; }
    root = qcomtee_object_root_init("/dev/tee0", ioctl, NULL, NULL);
    if (!root) { perror("/dev/tee0"); return 1; }

    uint8_t identity[] = {0xa2, 1, 0, 3, 0x6a, 'k','m','4','1','-','p','r','o','b','e'};
    struct qcomtee_param reg[] = {in(identity, sizeof(identity)), newobj()};
    if (invoke(root, "register", 1, reg, 2)) goto done;
    env = reg[1].object;
    uint32_t loader_id = 122, arch = 0;
    struct qcomtee_param open[] = {in(&loader_id, 4), newobj()};
    if (invoke(env, "open compat loader", 0, open, 2)) goto done;
    loader = open[1].object;
    /* Stock libkeymasterdeviceutils tries these names in this order; ABL starts
     * the app as "keymaster". Lookup only: the probe never loads an app. */
    static const char *const names[] = {"keymaster64", "keymaster"};
    for (unsigned i = 0; i < 2 && !app; i++) {
        char name[16], label[32];
        size_t n = strlen(names[i]);
        memcpy(name, names[i], n + 1);
        snprintf(label, sizeof(label), "lookup %s", name);
        struct qcomtee_param find[] = {in(name, n), out(&arch, 4), newobj()};
        if (!invoke(loader, label, 2, find, 3)) app = find[2].object;
    }
    if (!app) goto done;
    printf("  arch=%u\n", arch);

    if (command(app, "GET_VERSION", KM_GET_VERSION, reply)) goto done;
    printf("  version words: %u %u %u %u\n", le32(reply + 4), le32(reply + 8), le32(reply + 12), le32(reply + 16));

    if (command(app, "GET_HMAC_SHARING_PARAMS", KM_NEW_GET_HMAC_SHARING_PARAMS, reply)) goto done;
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
    ret = 0;
done:
    explicit_bzero(reply, sizeof(reply));
    /* keymaster64 is borrowed: drop our references, never unload it. */
    if (app) qcomtee_object_refs_dec(app);
    if (loader) qcomtee_object_refs_dec(loader);
    if (env) qcomtee_object_refs_dec(env);
    qcomtee_object_refs_dec(root);
    return ret;
}
