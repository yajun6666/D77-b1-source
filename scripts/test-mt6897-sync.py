#!/usr/bin/env python3
"""Test an applied Mesa tree's Kbase sync-file ownership on Linux without a GPU."""

import argparse
from pathlib import Path
import subprocess
import tempfile


# Supply only the Vulkan runtime and platform glue needed by the extracted block.
PREAMBLE = r"""
#include <assert.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <sched.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <threads.h>
#include <unistd.h>
#include <vulkan/vulkan_core.h>

#define UNUSED
#define container_of(p, T, m) ((T*)((char*)(p) - offsetof(T, m)))
#define vk_errorf(device, result, ...) (result)
#define MIN2(a, b) ((a) < (b) ? (a) : (b))
struct vk_device;
enum vk_sync_wait_flags { VK_SYNC_WAIT_ANY = 1, VK_SYNC_WAIT_PENDING = 2 };
struct vk_sync { const struct vk_sync_type *type; };
struct vk_sync_wait { struct vk_sync *sync; };
struct vk_sync_type {
   VkResult (*wait_many)(struct vk_device *, uint32_t, const struct vk_sync_wait *,
                         enum vk_sync_wait_flags, uint64_t);
};
static uint64_t os_time_get_nano(void) {
   struct timespec ts;
   clock_gettime(CLOCK_MONOTONIC, &ts);
   return (uint64_t)ts.tv_sec * 1000000000 + ts.tv_nsec;
}
static void timespec_from_nsec(struct timespec *ts, uint64_t ns) {
   *ts = (struct timespec){ns / 1000000000, ns % 1000000000};
}
struct u_cnd_monotonic { cnd_t cond; };
#define u_cnd_monotonic_init(c) cnd_init(&(c)->cond)
#define u_cnd_monotonic_destroy(c) cnd_destroy(&(c)->cond)
#define u_cnd_monotonic_broadcast(c) cnd_broadcast(&(c)->cond)
/* No test waits on an unsubmitted or concurrently waited payload. */
#define u_cnd_monotonic_timedwait(c, m, ts) (abort(), thrd_error)
"""

TEST = r"""
#define CHECK(expr) do { if (!(expr)) { \
   fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #expr); failures++; \
} } while (0)
static int failures;

static int count_fds(void) {
   DIR *d = opendir("/proc/self/fd");
   assert(d);
   int n = 0;
   while (readdir(d)) n++;
   closedir(d);
   return n;
}

static int import_fd(struct kbase_cpu_sync *ks, int fd) {
   assert(kbase_cpu_sync_import_sync_file(NULL, &ks->sync, fd) == VK_SUCCESS);
   int copy = ((struct kbase_sync_file_waiter *)ks->pending_data)->fd;
   assert(copy >= 0 && copy != fd);
   return copy;
}

static bool closed(int fd) {
   return fcntl(fd, F_GETFD) == -1 && errno == EBADF;
}

static VkResult queue_wait(void *owner, const uint64_t *targets, uint64_t deadline) {
   return owner && targets[0] == 17 ? VK_SUCCESS : VK_ERROR_UNKNOWN;
}

static int wait_thread(void *arg) {
   return kbase_cpu_sync_wait_one(NULL, arg, 0, UINT64_MAX);
}

int main(void) {
   static const struct vk_sync_type type = { .wait_many = kbase_cpu_sync_wait_many };
   struct kbase_cpu_sync a = {.sync.type = &type}, b = {.sync.type = &type};
   int p[2];
   assert(pipe(p) == 0);
   int baseline = count_fds();
   assert(kbase_cpu_sync_init(NULL, &a.sync, 0) == VK_SUCCESS);
   assert(kbase_cpu_sync_init(NULL, &b.sync, 0) == VK_SUCCESS);

   int fd = import_fd(&a, p[0]);
   CHECK(kbase_cpu_sync_wait_one(NULL, &a, VK_SYNC_WAIT_PENDING, 0) == VK_SUCCESS);
   CHECK(kbase_cpu_sync_wait_one(NULL, &a, 0, 0) == VK_TIMEOUT);
   CHECK(!closed(fd));
   assert(write(p[1], "x", 1) == 1);
   CHECK(kbase_cpu_sync_wait_one(NULL, &a, 0, 0) == VK_SUCCESS);
   CHECK(closed(fd));
   CHECK(!closed(p[0]));

   fd = import_fd(&a, p[0]);
   CHECK(kbase_cpu_sync_reset(NULL, &a.sync) == VK_SUCCESS);
   CHECK(closed(fd));

   fd = import_fd(&a, p[0]);
   CHECK(kbase_cpu_sync_signal(NULL, &a.sync, 0) == VK_SUCCESS);
   CHECK(closed(fd));

   /* Wait until the callback has taken ownership outside the mutex. */
   int blocked[2], status;
   thrd_t worker;
   assert(pipe(blocked) == 0);
   fd = import_fd(&a, blocked[0]);
   assert(thrd_create(&worker, wait_thread, &a) == thrd_success);
   for (;;) {
      mtx_lock(&a.mutex);
      bool waiting = a.state == KBASE_CPU_SYNC_WAITING;
      mtx_unlock(&a.mutex);
      if (waiting) break;
      thrd_yield();
   }
   CHECK(kbase_cpu_sync_signal(NULL, &a.sync, 0) == VK_ERROR_UNKNOWN);
   CHECK(!closed(fd));
   close(blocked[1]); /* POLLHUP is a terminal wait failure. */
   assert(thrd_join(worker, &status) == thrd_success);
   CHECK(status == VK_ERROR_DEVICE_LOST && closed(fd));
   CHECK(kbase_cpu_sync_wait_one(NULL, &a, 0, 0) == VK_ERROR_DEVICE_LOST);
   close(blocked[0]);

   int dst = import_fd(&b, p[0]);
   int src = import_fd(&a, p[0]);
   CHECK(kbase_cpu_sync_move(NULL, &b.sync, &a.sync) == VK_SUCCESS);
   CHECK(closed(dst) && !closed(src));
   CHECK(kbase_cpu_sync_reset(NULL, &a.sync) == VK_SUCCESS && !closed(src));
   CHECK(kbase_cpu_sync_wait_one(NULL, &b, 0, 0) == VK_SUCCESS);
   CHECK(closed(src));

   fd = import_fd(&a, p[0]);
   uint64_t targets[PANVK_KBASE_SYNC_TARGET_COUNT] = {17};
   panvk_kbase_sync_set_pending(&a.sync, &a, queue_wait, targets, NULL);
   CHECK(closed(fd));
   CHECK(kbase_cpu_sync_wait_one(NULL, &a, 0, 0) == VK_SUCCESS);

   struct kbase_sync_file_waiter invalid = {.fd = dup(p[0])};
   assert(invalid.fd >= 0);
   close(invalid.fd);
   CHECK(kbase_sync_file_wait_func(&invalid, targets, 0) == VK_ERROR_INVALID_EXTERNAL_HANDLE);

   for (int i = 0; i < 128; ++i) {
      import_fd(&a, p[0]);
      assert(kbase_cpu_sync_wait_one(NULL, &a, 0, UINT64_MAX) == VK_SUCCESS);
   }
   fd = import_fd(&b, p[0]);
   kbase_cpu_sync_finish(NULL, &b.sync);
   kbase_cpu_sync_finish(NULL, &a.sync);
   CHECK(closed(fd));
   int delta = count_fds() - baseline;
   printf("Kbase sync-file checks: %d failures, fd delta %+d\n", failures, delta);
   close(p[0]);
   close(p[1]);
   return failures || delta;
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesa", type=Path, help="Mesa source tree after applying patches")
    root = parser.parse_args().mesa.resolve()
    vulkan = root / "src/panfrost/vulkan"
    header = (vulkan / "panvk_physical_device.h").read_text()
    source = (vulkan / "panvk_physical_device.c").read_text()
    types = header[header.index("#define PANVK_KBASE_SYNC_TARGET_COUNT"):
                   header.index("void panvk_kbase_sync_set_pending(")]
    impl = source[source.index("enum kbase_cpu_sync_state {"):
                  source.index("static VkResult\nkbase_cpu_sync_export_sync_file(")]
    with tempfile.TemporaryDirectory() as temp:
        exe = Path(temp) / "test-sync"
        subprocess.run(["cc", "-std=gnu11", "-pthread", "-I", root / "include",
                        "-x", "c", "-", "-o", exe], check=True, text=True,
                       input=PREAMBLE + types + impl + TEST)
        return subprocess.run([exe], timeout=10).returncode


if __name__ == "__main__":
    raise SystemExit(main())
