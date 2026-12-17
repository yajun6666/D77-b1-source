#!/usr/bin/env python3
"""Fault-inject submit allocation and flush failures into Mesa QueueWaitIdle."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile

STUB = r"""
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>

#define MESA_TRACE_FUNC() ((void)0)
#define VKAPI_ATTR
#define VKAPI_CALL
#define VK_FROM_HANDLE(type, name, handle) struct type *name = handle
#define unlikely(x) (x)
#define UNREACHABLE(msg) abort()
#define vk_error(queue, result) (result)

enum { VK_SUCCESS, VK_ERROR_OUT_OF_HOST_MEMORY, VK_ERROR_DEVICE_LOST };
enum { VK_SYNC_FEATURE_BINARY = 1, VK_SYNC_FEATURE_CPU_WAIT = 2 };
enum { VK_SYNC_WAIT_COMPLETE = 1 };
enum { VK_QUEUE_SUBMIT_MODE_IMMEDIATE, VK_QUEUE_SUBMIT_MODE_DEFERRED,
       VK_QUEUE_SUBMIT_MODE_THREADED, VK_QUEUE_SUBMIT_MODE_THREADED_ON_DEMAND };
typedef int VkResult;
typedef struct vk_queue *VkQueue;
struct vk_sync_type { unsigned features; };
struct vk_sync { bool live; };
struct vk_physical_device { const struct vk_sync_type *const *supported_sync_types; };
struct vk_device { struct vk_physical_device *physical; };
struct vk_queue { struct { struct vk_device *device; } base; struct { int mode; } submit; };
struct vk_queue_submit { struct vk_sync *signal; };
static struct vk_sync idle_sync;
static struct vk_queue_submit submission;
static bool create_oom, submit_oom, flush_fails, pending;
static unsigned allocs, destroys, waits;

static bool vk_device_is_lost(struct vk_device *dev) { (void)dev; return false; }
static VkResult vk_device_check_status(struct vk_device *dev) { (void)dev; return VK_SUCCESS; }
static VkResult vk_sync_create(struct vk_device *dev, const struct vk_sync_type *type,
                              unsigned flags, uint64_t value, struct vk_sync **out)
{
   assert(type == dev->physical->supported_sync_types[0] && flags == 0 && value == 0);
   if (create_oom) return VK_ERROR_OUT_OF_HOST_MEMORY;
   assert(!idle_sync.live);
   idle_sync.live = true;
   *out = &idle_sync;
   return VK_SUCCESS;
}
static void vk_sync_destroy(struct vk_device *dev, struct vk_sync *sync)
{
   (void)dev;
   assert(sync == &idle_sync && sync->live && !pending);
   sync->live = false;
   destroys++;
}
static VkResult vk_sync_wait(struct vk_device *dev, struct vk_sync *sync, uint64_t value,
                             unsigned flags, uint64_t timeout)
{
   (void)dev;
   assert(sync == &idle_sync && sync->live && !pending);
   assert(value == 0 && flags == VK_SYNC_WAIT_COMPLETE && timeout == UINT64_MAX);
   waits++;
   return VK_SUCCESS;
}
static struct vk_queue_submit *vk_queue_submit_alloc(struct vk_queue *q, unsigned a,
     unsigned b, unsigned c, unsigned d, unsigned e, unsigned f, unsigned g,
     unsigned signals, bool is_protected)
{
   (void)q;
   assert((a | b | c | d | e | f | g) == 0 && signals == 1 && !is_protected);
   allocs++;
   return submit_oom ? NULL : &submission;
}
static void vk_queue_submit_add_sync_signal(struct vk_queue *q, struct vk_queue_submit *s,
                                             struct vk_sync *sync, uint32_t value)
{
   (void)q;
   assert(s == &submission && !s->signal && sync->live && value == 0);
   s->signal = sync;
}
static VkResult vk_queue_submit_final(struct vk_queue *q, struct vk_queue_submit *s)
{
   (void)q;
   assert(s == &submission && s->signal && s->signal->live);
   return VK_SUCCESS;
}
static void vk_queue_submit_destroy(struct vk_queue *q, struct vk_queue_submit *s)
{
   (void)q;
   s->signal = NULL;
}
static void vk_queue_push_submit(struct vk_queue *q, struct vk_queue_submit *s)
{
   (void)q;
   assert(s == &submission && s->signal && s->signal->live && !pending);
   pending = true;
}
static VkResult vk_device_flush(struct vk_device *dev)
{
   (void)dev;
   assert(pending && submission.signal && submission.signal->live);
   if (flush_fails) return VK_ERROR_DEVICE_LOST;
   pending = false;
   submission.signal = NULL;
   return VK_SUCCESS;
}
"""

CASES = r"""
int main(void)
{
   const struct vk_sync_type type = { VK_SYNC_FEATURE_BINARY | VK_SYNC_FEATURE_CPU_WAIT };
   const struct vk_sync_type *types[] = { &type, NULL };
   struct vk_physical_device phys = { types };
   struct vk_device dev = { &phys };
   struct vk_queue queue = { { &dev }, { VK_QUEUE_SUBMIT_MODE_DEFERRED } };

   create_oom = true;
   assert(vk_common_QueueWaitIdle(&queue) == VK_ERROR_OUT_OF_HOST_MEMORY);
   assert(!idle_sync.live && !allocs && !destroys && !waits && !pending);
   create_oom = false;

   submit_oom = true;
   assert(vk_common_QueueWaitIdle(&queue) == VK_ERROR_OUT_OF_HOST_MEMORY);
   assert(!idle_sync.live && allocs == 1 && destroys == 1 && !waits && !pending);
   struct vk_sync external = { true };
   assert(vk_queue_signal_sync(&queue, &external, 0) == VK_ERROR_OUT_OF_HOST_MEMORY);
   assert(external.live && allocs == 2 && destroys == 1 && !pending);
   submit_oom = false;

   assert(vk_queue_signal_sync(&queue, &external, 0) == VK_SUCCESS);
   assert(external.live && !pending && !submission.signal && destroys == 1);
   assert(vk_common_QueueWaitIdle(&queue) == VK_SUCCESS);
   assert(!idle_sync.live && !pending && destroys == 2 && waits == 1);

   flush_fails = true;
   assert(vk_common_QueueWaitIdle(&queue) == VK_ERROR_DEVICE_LOST);
   assert(idle_sync.live && pending && submission.signal == &idle_sync);
   assert(destroys == 2 && waits == 1);
   return 0;
}
"""


def definition(source, name):
    signature = re.search(rf"(?m)^{name}\(", source)
    if not signature:
        return None
    start = source.rindex("\n", 0, signature.start() - 1) + 1
    stop = source.index("\n}", signature.start()) + 2
    return source[start:stop]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesa", type=Path)
    root = parser.parse_args().mesa
    source = (root / "src/vulkan/runtime/vk_queue.c").read_text(encoding="utf-8")
    names = ["vk_queue_signal_sync", "get_cpu_wait_type", "vk_common_QueueWaitIdle"]
    if definition(source, "vk_queue_alloc_signal_submit"):
        names[0:0] = ["vk_queue_alloc_signal_submit", "vk_queue_submit_signal_sync"]
    functions = [definition(source, name) for name in names]
    if not all(functions):
        raise RuntimeError("Unable to extract required Mesa functions")
    with tempfile.TemporaryDirectory() as temp:
        exe = Path(temp) / "test-idle-oom"
        subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-Wall", "-Wextra",
                        "-Werror", "-x", "c", "-", "-o", exe],
                       input="\n".join([STUB, *functions, CASES]), check=True, text=True)
        subprocess.run([exe], cwd=temp, check=True, timeout=10)
    print("Idle OOM cleanup, borrowed sync, normal wait and deferred flush failure checks passed")


if __name__ == "__main__":
    main()
