#!/usr/bin/env python3
"""Fault-inject DeviceWaitIdle failures into PanVK's Android present on a POSIX host.

Requires a host C compiler (CC, default cc). For --baseline on a Windows-linked
worktree from WSL, use GIT=git.exe so Git can resolve the Windows gitdir.
"""

import argparse
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile

SOURCE = "src/panfrost/vulkan/panvk_wsi.c"
BASELINE_PATCH = "patches/wsi/016-android-surface-swapchain.patch"
PRESENT = "panvk_android_swapchain_queue_present"

STUB = r"""
#include <assert.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef enum {
   VK_SUCCESS = 0,
   VK_ERROR_OUT_OF_HOST_MEMORY = -1,
   VK_ERROR_DEVICE_LOST = -4,
   VK_ERROR_OUT_OF_DATE_KHR = -1000001004,
} VkResult;
typedef struct vk_device *VkDevice;
typedef struct VkPresentRegionKHR VkPresentRegionKHR;
struct vk_device {
   struct { VkResult (*DeviceWaitIdle)(VkDevice); } dispatch_table;
};
#define VK_FROM_HANDLE(type, name, handle) struct type *name = (handle)
#define MAX2(a, b) ((a) > (b) ? (a) : (b))
#define AHARDWAREBUFFER_USAGE_CPU_READ_OFTEN UINT64_C(3)

typedef struct { int width, height, stride; void *bits; } ANativeWindow_Buffer;
typedef struct { uint32_t width, height, stride; } AHardwareBuffer_Desc;
typedef struct { ANativeWindow_Buffer buffer; } ANativeWindow;
typedef struct { AHardwareBuffer_Desc desc; void *bits; } AHardwareBuffer;
struct wsi_swapchain { VkDevice device; uint32_t image_count; };
struct panvk_android_swapchain {
   struct wsi_swapchain base;
   ANativeWindow *window;
   uint64_t completed_present_id;
   struct { AHardwareBuffer *ahb; } images[4];
};

/* Trace idle, Window lock, Describe, AHB Lock, Copy, AHB Unlock, Post. */
static char events[32];
static size_t event_count;
static VkResult injected_idle_result;
static struct vk_device device;
static ANativeWindow window;
static AHardwareBuffer ahb;

static void record(char event)
{
   assert(event_count + 1 < sizeof(events));
   events[event_count++] = event;
   events[event_count] = '\0';
}

static VkResult wait_idle(VkDevice handle)
{
   assert(handle == &device);
   record('I');
   return injected_idle_result;
}

static int ANativeWindow_lock(ANativeWindow *target, ANativeWindow_Buffer *out,
                              void *dirty_bounds)
{
   assert(target == &window && !dirty_bounds);
   record('W');
   *out = target->buffer;
   return 0;
}

static int ANativeWindow_unlockAndPost(ANativeWindow *target)
{
   assert(target == &window);
   record('P');
   return 0;
}

static void AHardwareBuffer_describe(const AHardwareBuffer *buffer,
                                     AHardwareBuffer_Desc *out)
{
   assert(buffer == &ahb);
   record('D');
   *out = buffer->desc;
}

static int AHardwareBuffer_lock(AHardwareBuffer *buffer, uint64_t usage, int fence,
                                const void *rect, void **out)
{
   assert(buffer == &ahb && usage == AHARDWAREBUFFER_USAGE_CPU_READ_OFTEN);
   assert(fence == -1 && !rect);
   record('L');
   *out = buffer->bits;
   return 0;
}

static int AHardwareBuffer_unlock(AHardwareBuffer *buffer, int *fence)
{
   assert(buffer == &ahb && !fence);
   record('U');
   return 0;
}

static void *copy_pixels(void *dest, const void *src, size_t bytes)
{
   record('C');
   return memcpy(dest, src, bytes);
}

#define memcpy copy_pixels
"""

CASES = r"""
#undef memcpy

static int run_case(const char *name, uint32_t image_index, VkResult idle_result,
                    VkResult expected_result, const char *expected_events,
                    bool expect_frame)
{
   const uint64_t previous_id = UINT64_C(0x100000005);
   const uint64_t present_id = previous_id + 7;
   const uint64_t expected_id = expect_frame ? present_id : previous_id;
   /* Two rows, different pitches, and a window narrower than the AHB. */
   unsigned char source[2 * 4 * 4], pixels[2 * 3 * 4], expected[sizeof(pixels)];
   for (size_t i = 0; i < sizeof(source); i++)
      source[i] = (unsigned char)(i + 1);
   memset(pixels, 0xa5, sizeof(pixels));
   memset(expected, 0xa5, sizeof(expected));
   if (expect_frame) {
      memcpy(expected, source, 8);
      memcpy(expected + 12, source + 16, 8);
   }

   injected_idle_result = idle_result;
   event_count = 0;
   events[0] = '\0';
   device.dispatch_table.DeviceWaitIdle = wait_idle;
   window.buffer = (ANativeWindow_Buffer){ .width = 2, .height = 2, .stride = 3,
                                          .bits = pixels };
   ahb = (AHardwareBuffer){ .desc = { .width = 3, .height = 2, .stride = 4 },
                            .bits = source };
   struct panvk_android_swapchain chain = {
      .base = { .device = &device, .image_count = 2 },
      .window = &window,
      .completed_present_id = previous_id,
      .images = { [1] = { .ahb = &ahb } },
   };
   VkResult result = panvk_android_swapchain_queue_present(&chain.base, image_index,
                                                          present_id, NULL);
   bool pixels_ok = memcmp(pixels, expected, sizeof(pixels)) == 0;
   if (result != expected_result || strcmp(events, expected_events) ||
       chain.completed_present_id != expected_id || !pixels_ok) {
      fprintf(stderr, "FAIL %s: VkResult %d (want %d); calls '%s' (want '%s'); "
              "completed_present_id=%" PRIu64 " (want %" PRIu64 "); pixels %s\n",
              name, (int)result, (int)expected_result, events, expected_events,
              chain.completed_present_id, expected_id, pixels_ok ? "match" : "differ");
      return 1;
   }
   printf("PASS %s\n", name);
   return 0;
}

int main(void)
{
   int failed = 0;
   failed |= run_case("DEVICE_LOST", 1, VK_ERROR_DEVICE_LOST,
                      VK_ERROR_DEVICE_LOST, "I", false);
   failed |= run_case("OUT_OF_HOST_MEMORY", 1, VK_ERROR_OUT_OF_HOST_MEMORY,
                      VK_ERROR_OUT_OF_HOST_MEMORY, "I", false);
   failed |= run_case("successful present", 1, VK_SUCCESS,
                      VK_SUCCESS, "IWDLCCUP", true);
   failed |= run_case("invalid index", 2, VK_ERROR_DEVICE_LOST,
                      VK_ERROR_OUT_OF_DATE_KHR, "", false);
   return failed;
}
"""


def baseline_source():
    """Read the tracked patch's postimage, not a hand-written negative control."""
    repo = Path(__file__).resolve().parents[1]
    patch = subprocess.check_output(
        [os.environ.get("GIT", "git"), "show", f"HEAD:{BASELINE_PATCH}"], cwd=repo, encoding="utf-8"
    )
    _, marker, postimage = patch.partition(f"\n+++ b/{SOURCE}\n")
    if not marker:
        raise ValueError(f"{SOURCE} missing from HEAD:{BASELINE_PATCH}")
    section = postimage.split("\ndiff --git ", 1)[0]
    return "\n".join(line[1:] for line in section.splitlines()
                     if line.startswith(("+", " ")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("mesa", nargs="?", type=Path,
                        help="patched Mesa checkout or its panvk_wsi.c")
    inputs.add_argument("--baseline", action="store_true",
                        help="run against HEAD's WSI 016 patch (unfixed baseline fails)")
    args = parser.parse_args()
    try:
        if args.baseline:
            source = baseline_source()
        else:
            path = args.mesa / SOURCE if args.mesa.is_dir() else args.mesa
            source = path.read_text(encoding="utf-8")
        definition = re.search(rf"^static VkResult\s*\n{PRESENT}\(.*?^\}}",
                               source, re.MULTILINE | re.DOTALL)
        if not definition:
            raise ValueError(f"cannot extract {PRESENT} from the input; use Android WSI Mesa source")
        cc = shlex.split(os.environ.get("CC", "cc"))
        if not cc:
            raise ValueError("CC must name a host C compiler")
        with tempfile.TemporaryDirectory() as temp:
            exe = Path(temp) / "test-android-present-idle"
            subprocess.run(
                [*cc, "-std=c11", "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter",
                 "-x", "c", "-", "-o", exe],
                input="\n".join((STUB, definition[0], CASES)), cwd=temp,
                check=True, text=True, timeout=30,
            )
            result = subprocess.run([exe], cwd=temp, timeout=10)
            if result.returncode < 0:
                raise ValueError(f"test terminated by signal {-result.returncode}")
            return result.returncode
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
