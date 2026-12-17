/* SPDX-License-Identifier: LGPL-2.1-or-later */
/* Full-screen black page with the fingerprint spot at its native position.
 * stdout: "ready W H", "down", "up", "closed".
 * stdin:  "spot 0|1" (dark ring or white disc), "dots N", "bar 0-100",
 *         "mark 0|1|2" (nothing, green, red), "other 0|1" (orange ring), "quit".
 * Needs wayland-scanner output for xdg-shell, viewporter and
 * idle-inhibit-unstable-v1 next to it. No fingerprint data passes here. */
#define _GNU_SOURCE
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
#include <wayland-client.h>
#include "xdg-shell.h"
#include "viewporter.h"
#include "idle-inhibit-unstable-v1.h"

enum { W = 1080, H = 2400, CX = 540, CY = 2170, R = 94 };
static struct wl_compositor *compositor;
static struct wl_shm *shm;
static struct wl_seat *seat;
static struct xdg_wm_base *shell;
static struct wp_viewporter *porter;
static struct zwp_idle_inhibit_manager_v1 *inhibit;
static struct wl_surface *surface;
static struct wp_viewport *viewport;
static struct wl_touch *touch;
static int width, height, ready, closed, spot, dots, bar, mark, other, finger = -1;

static void say(const char *s) { puts(s); fflush(stdout); }
static void buffer_release(void *d, struct wl_buffer *b)
{
    munmap(d, (size_t)W * H * 4);
    wl_buffer_destroy(b);
}
static const struct wl_buffer_listener buffer_events = { buffer_release };

static void disc(uint32_t *px, int cx, int cy, int r, int inner, uint32_t c)
{
    for (int y = cy - r; y <= cy + r; y++)
        for (int x = cx - r; x <= cx + r; x++) {
            int d = (x - cx) * (x - cx) + (y - cy) * (y - cy);
            if (d <= r * r && d >= inner * inner) px[y * W + x] = c;
        }
}
static void draw(void)
{
    size_t size = (size_t)W * H * 4;
    int fd = memfd_create("fp-spot", MFD_CLOEXEC);
    if (fd < 0 || ftruncate(fd, (off_t)size)) exit(1);
    uint32_t *px = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (px == MAP_FAILED) exit(1);
    for (int i = 0; i < W * H; i++) px[i] = 0xff000000;
    if (spot) disc(px, CX, CY, R, 0, 0xffffffff);
    else disc(px, CX, CY, R + 6, R, 0xff505050);
    for (int i = 0; i < dots; i++) disc(px, CX - 80 + 80 * i, CY - 260, 20, 0, 0xff30c060);
    if (other) disc(px, CX, CY, R + 40, R + 24, 0xffff9020);
    if (mark) disc(px, CX, CY - 260, 26, 0, mark == 1 ? 0xff30c060 : 0xffe04040);
    for (int y = CY - 360; bar && y < CY - 340; y++)
        for (int x = 0; x < 600; x++)
            px[y * W + 240 + x] = x < bar * 6 ? 0xff30c060 : 0xff404040;
    struct wl_shm_pool *pool = wl_shm_create_pool(shm, fd, (int32_t)size);
    struct wl_buffer *b = wl_shm_pool_create_buffer(pool, 0, W, H, W * 4, WL_SHM_FORMAT_XRGB8888);
    wl_shm_pool_destroy(pool);
    close(fd);
    wl_buffer_add_listener(b, &buffer_events, px);
    wp_viewport_set_destination(viewport, width, height);
    wl_surface_attach(surface, b, 0, 0);
    wl_surface_damage_buffer(surface, 0, 0, W, H);
    wl_surface_commit(surface);
}
static void xdg_configure(void *d, struct xdg_surface *x, uint32_t serial)
{
    (void)d;
    xdg_surface_ack_configure(x, serial);
    if (!width || !height) { wl_surface_commit(surface); return; }
    draw();
    if (!ready) { ready = 1; printf("ready %d %d\n", width, height); fflush(stdout); }
}
static const struct xdg_surface_listener surface_events = { xdg_configure };
static void top_configure(void *d, struct xdg_toplevel *t, int32_t w, int32_t h, struct wl_array *s)
{
    (void)d; (void)t; (void)s;
    if (w > 0 && h > 0) { width = w; height = h; }
}
static void top_close(void *d, struct xdg_toplevel *t) { (void)d; (void)t; closed = 1; }
static const struct xdg_toplevel_listener top_events = { .configure = top_configure, .close = top_close };
static void ping(void *d, struct xdg_wm_base *b, uint32_t s) { (void)d; xdg_wm_base_pong(b, s); }
static const struct xdg_wm_base_listener shell_events = { ping };

static void t_down(void *d, struct wl_touch *t, uint32_t serial, uint32_t time,
                   struct wl_surface *s, int32_t id, wl_fixed_t fx, wl_fixed_t fy)
{
    (void)d; (void)t; (void)serial; (void)time; (void)s;
    double x = wl_fixed_to_double(fx) * W / width - CX, y = wl_fixed_to_double(fy) * H / height - CY;
    if (finger < 0 && x * x + y * y <= (R + 40) * (R + 40)) { finger = id; say("down"); }
}
static void t_up(void *d, struct wl_touch *t, uint32_t serial, uint32_t time, int32_t id)
{
    (void)d; (void)t; (void)serial; (void)time;
    if (id == finger) { finger = -1; say("up"); }
}
static void t_motion(void *d, struct wl_touch *t, uint32_t time, int32_t id, wl_fixed_t x, wl_fixed_t y)
{ (void)d; (void)t; (void)time; (void)id; (void)x; (void)y; }
static void t_frame(void *d, struct wl_touch *t) { (void)d; (void)t; }
static void t_cancel(void *d, struct wl_touch *t)
{ (void)d; (void)t; if (finger >= 0) { finger = -1; say("up"); } }
static void t_shape(void *d, struct wl_touch *t, int32_t id, wl_fixed_t a, wl_fixed_t b)
{ (void)d; (void)t; (void)id; (void)a; (void)b; }
static void t_orient(void *d, struct wl_touch *t, int32_t id, wl_fixed_t a)
{ (void)d; (void)t; (void)id; (void)a; }
static const struct wl_touch_listener touch_events = {
    t_down, t_up, t_motion, t_frame, t_cancel, t_shape, t_orient };

static void caps(void *d, struct wl_seat *s, uint32_t c)
{
    (void)d;
    if ((c & WL_SEAT_CAPABILITY_TOUCH) && !touch) {
        touch = wl_seat_get_touch(s);
        wl_touch_add_listener(touch, &touch_events, NULL);
    }
}
static void seat_name(void *d, struct wl_seat *s, const char *n) { (void)d; (void)s; (void)n; }
static const struct wl_seat_listener seat_events = { caps, seat_name };

static void global(void *d, struct wl_registry *r, uint32_t name, const char *i, uint32_t v)
{
    (void)d;
#define BIND(var, iface, max) if (!strcmp(i, iface.name)) var = wl_registry_bind(r, name, &iface, v < max ? v : max)
    BIND(compositor, wl_compositor_interface, 4);
    BIND(shm, wl_shm_interface, 1);
    BIND(shell, xdg_wm_base_interface, 1);
    BIND(porter, wp_viewporter_interface, 1);
    BIND(inhibit, zwp_idle_inhibit_manager_v1_interface, 1);
    BIND(seat, wl_seat_interface, 5);
}
static void gone(void *d, struct wl_registry *r, uint32_t n) { (void)d; (void)r; (void)n; }
static const struct wl_registry_listener registry_events = { global, gone };

static int order(void)
{
    char line[64];
    int n;
    if (!fgets(line, sizeof(line), stdin) || !strncmp(line, "quit", 4)) return 0;
    if (sscanf(line, "spot %d", &n) == 1) spot = n != 0;
    if (sscanf(line, "dots %d", &n) == 1 && n >= 0 && n <= 3) dots = n;
    if (sscanf(line, "bar %d", &n) == 1 && n >= 0 && n <= 100) bar = n;
    if (sscanf(line, "mark %d", &n) == 1) mark = n;
    if (sscanf(line, "other %d", &n) == 1) other = n != 0;
    if (ready) draw();
    return 1;
}
int main(void)
{
    setvbuf(stdin, NULL, _IONBF, 0);
    struct wl_display *display = wl_display_connect(NULL);
    if (!display) { fputs("no Wayland display\n", stderr); return 1; }
    struct wl_registry *registry = wl_display_get_registry(display);
    wl_registry_add_listener(registry, &registry_events, NULL);
    wl_display_roundtrip(display);
    if (!compositor || !shm || !shell || !porter || !seat) {
        fputs("compositor lacks a needed interface\n", stderr);
        return 1;
    }
    wl_seat_add_listener(seat, &seat_events, NULL);
    xdg_wm_base_add_listener(shell, &shell_events, NULL);
    surface = wl_compositor_create_surface(compositor);
    viewport = wp_viewporter_get_viewport(porter, surface);
    if (inhibit) zwp_idle_inhibit_manager_v1_create_inhibitor(inhibit, surface);
    struct xdg_surface *x = xdg_wm_base_get_xdg_surface(shell, surface);
    xdg_surface_add_listener(x, &surface_events, NULL);
    struct xdg_toplevel *top = xdg_surface_get_toplevel(x);
    xdg_toplevel_add_listener(top, &top_events, NULL);
    xdg_toplevel_set_title(top, "Fingerprint test");
    xdg_toplevel_set_app_id(top, "fp-spot");
    xdg_toplevel_set_fullscreen(top, NULL);
    wl_surface_commit(surface);
    struct pollfd p[2] = { { .fd = wl_display_get_fd(display), .events = POLLIN },
                           { .fd = 0, .events = POLLIN } };
    while (!closed) {
        while (wl_display_prepare_read(display)) wl_display_dispatch_pending(display);
        wl_display_flush(display);
        if (poll(p, 2, -1) < 0) { wl_display_cancel_read(display); break; }
        if (p[0].revents) { if (wl_display_read_events(display) < 0) break; }
        else wl_display_cancel_read(display);
        if (wl_display_dispatch_pending(display) < 0) break;
        if (p[1].revents && !order()) break;
    }
    say("closed");
    wl_display_disconnect(display);
    return 0;
}
