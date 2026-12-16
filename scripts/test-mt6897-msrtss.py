#!/usr/bin/env python3
"""Exercise the applied PanVK MSRTSS policy with stubbed Android properties."""

import argparse
from pathlib import Path
import re
import subprocess
import tempfile


STUB = r"""
#include <assert.h>
#include <stdbool.h>
#include <string.h>
#define PROP_VALUE_MAX 92
struct chip { struct { unsigned gpu_id; } props; };
struct panvk_physical_device {
   char kbase_node_path[32];
   struct { struct chip *dev; } kmod;
};
struct panvk_instance {
   struct { struct { const char *engine_name; } app_info; } vk;
};
static const char *platform;
int __system_property_get(const char *key, char *value) {
   assert(!strcmp(key, "ro.board.platform"));
   strcpy(value, platform);
   return strlen(platform);
}
"""

CASES = r"""
int main(void) {
   struct chip chip = { .props.gpu_id = 0xb8a31030 };
   struct panvk_physical_device dev = {
      .kbase_node_path = "/dev/mali0", .kmod.dev = &chip,
   };
   struct panvk_instance inst = { .vk.app_info.engine_name = "mesa zink" };
   platform = "mt6897";
   bool enabled = panvk_mt6897_has_msrtss(&dev, &inst);
#if defined(__ANDROID__) && PAN_ARCH == 11
   assert(!enabled);
#else
   assert(enabled);
#endif
   platform = "mt6878";
   assert(panvk_mt6897_has_msrtss(&dev, &inst));
   platform = "";
   assert(panvk_mt6897_has_msrtss(&dev, &inst));
   platform = "mt6897";
   inst.vk.app_info.engine_name = "DXVK";
   assert(panvk_mt6897_has_msrtss(&dev, &inst));
   inst.vk.app_info.engine_name = NULL;
   assert(panvk_mt6897_has_msrtss(&dev, &inst));
   inst.vk.app_info.engine_name = "mesa zink";
   chip.props.gpu_id++;
   assert(panvk_mt6897_has_msrtss(&dev, &inst));
   chip.props.gpu_id--;
   dev.kbase_node_path[0] = 0;
   assert(panvk_mt6897_has_msrtss(&dev, &inst));
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesa", type=Path)
    root = parser.parse_args().mesa
    source = (root / "src/panfrost/vulkan/panvk_vX_physical_device.c").read_text()
    for field in ("EXT_multisampled_render_to_single_sampled",
                  "multisampledRenderToSingleSampled"):
        if not re.search(r"\." + field + r"\s*=\s*panvk_mt6897_has_msrtss\(device, instance\),", source):
            raise RuntimeError(f"Missing MSRTSS policy on {field}")
    start = source.index("static bool\npanvk_mt6897_has_msrtss(")
    policy = source[start:source.index("\n}", start) + 2]
    with tempfile.TemporaryDirectory() as temp:
        exe = Path(temp) / "test-msrtss"
        for flags in (["-D__ANDROID__", "-DPAN_ARCH=11"],
                      ["-D__ANDROID__", "-DPAN_ARCH=10"], ["-DPAN_ARCH=11"]):
            subprocess.run(["cc", "-std=c11", *flags, "-x", "c", "-", "-o", exe],
                           input=STUB + policy + CASES, check=True, text=True)
            subprocess.run([exe], check=True, timeout=10)
    print("MSRTSS feature, extension and platform checks passed")


if __name__ == "__main__":
    main()
