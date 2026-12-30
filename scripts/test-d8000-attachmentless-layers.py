#!/usr/bin/env python3
"""Exercise the applied CSF draw path with host stubs for descriptor emission."""

import argparse
from pathlib import Path
import subprocess
import tempfile


def extract(source, start, end):
    pos = source.index(start)
    return source[pos:source.index(end, pos)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mesa", type=Path)
    root = parser.parse_args().mesa / "src/panfrost/vulkan"
    draw = (root / "csf/panvk_vX_cmd_draw.c").read_text()
    init = (root / "panvk_vX_cmd_draw.c").read_text()
    if "memset(&render->fb, 0, sizeof(render->fb));" not in init:
        raise ValueError("Verify that deferred_layer_count resets at pass begin")
    context = extract(draw, "static VkResult\nget_draw_render_ctx(",
                      "static void\nprepare_vs(")
    decision = extract(draw, "      const bool layer_zero_only =",
                       "      if (result != VK_SUCCESS)")
    code = r"""
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#define MAX_LAYERS_PER_TILER_DESC 8
#define VK_COMMAND_BUFFER_LEVEL_PRIMARY 0
#define VK_SUCCESS 0
#define VARYING_BIT_LAYER 4
#define panvk_per_arch(x) x
typedef int VkResult;
struct panvk_rendering_state {
   unsigned layer_count, bound_attachments, view_mask, flags, tiler;
   struct { unsigned gpu; } fbds;
   struct { unsigned deferred_layer_count; } fb;
};
struct panvk_cmd_buffer {
   struct { struct { struct panvk_rendering_state render; } gfx; } state;
   struct { unsigned level; } vk;
   bool kbase;
};
#define cmdbuf_skips_gpu_heap_ops(c) ((c)->kbase)
#define cmd_select_tile_size(c) ((void)0)
static unsigned splits;
static int failure;
#if PAN_ARCH == 10
static VkResult split_render_ctx(struct panvk_cmd_buffer *c)
{
   struct panvk_rendering_state *r = &c->state.gfx.render;
   assert(r->layer_count == 1);
   splits++;
   if (failure == 1) return -1;
   r->tiler = r->fbds.gpu = 0;
   return 0;
}
#endif
static VkResult get_tiler_desc(struct panvk_cmd_buffer *c)
{
   if (failure == 2) return -2;
   c->state.gfx.render.tiler = c->state.gfx.render.layer_count;
   return 0;
}
static VkResult get_fb_descs(struct panvk_cmd_buffer *c)
{
   if (failure == 3) return -3;
   c->state.gfx.render.fbds.gpu = c->state.gfx.render.layer_count;
   return 0;
}
""" + context + r"""
static int record(struct panvk_cmd_buffer *cmdbuf, unsigned outputs, bool generated)
{
   struct { struct { unsigned outputs_written; } info; } shader = {{outputs}}, *vs = &shader;
   struct { bool gpu_prerast_generated; } info = {generated}, *draw = &info;
   int result;
""" + decision + r"""
   return result;
}

int main(void)
{
   for (unsigned n = 1; n <= 256; n++) {
      for (unsigned flags = 0; flags < 512; flags++) {
         struct panvk_cmd_buffer c = {0};
         struct panvk_rendering_state *r = &c.state.gfx.render;
         r->layer_count = n;
         c.kbase = !(flags & 1);
         c.vk.level = flags & 2;
         r->bound_attachments = flags & 4;
         r->view_mask = flags & 8;
         r->flags = flags & 16;
         r->tiler = flags & 32;
         r->fbds.gpu = flags & 64;
         splits = 0;
         bool narrow = PAN_ARCH == 10 && !flags && n > 8;
         assert(record(&c, flags & 128 ? VARYING_BIT_LAYER : 1, flags & 256) == 0);
         assert(r->tiler == (narrow ? 1 : n) && r->fbds.gpu == r->tiler);
         assert(record(&c, 0, false) == 0 && splits == 0);
         assert(record(&c, VARYING_BIT_LAYER, false) == 0);
         assert(r->tiler == n && r->fbds.gpu == n && !r->fb.deferred_layer_count);
         assert(record(&c, 0, false) == 0 && r->layer_count == n);
         assert(splits == narrow);
      }
   }
   for (int error = 0; error <= 3; error++) {
      struct panvk_cmd_buffer c = {.kbase = true};
      struct panvk_rendering_state *r = &c.state.gfx.render;
      r->layer_count = 256;
      assert(record(&c, 0, false) == 0);
      failure = error;
      int ret = get_render_ctx(&c);
      failure = 0;
      if (error == 1 && PAN_ARCH == 10) {
         assert(ret == -1 && r->layer_count == 1 && r->fb.deferred_layer_count == 256);
      } else {
         assert(ret == (error == 1 ? 0 : -error) && r->layer_count == 256);
      }
   }
   printf("PASS v%d\n", PAN_ARCH);
}
"""
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / "test"
        for arch in (10, 11, 12):
            subprocess.run(["cc", "-std=c11", "-Wall", "-Werror", "-x", "c",
                            f"-DPAN_ARCH={arch}", "-", "-o", binary],
                           input=code, text=True, check=True)
            subprocess.run([binary], check=True)


if __name__ == "__main__":
    main()
