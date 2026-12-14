#!/bin/sh
set -eu
cd "$(dirname "$0")"
ndk=${ANDROID_NDK_ROOT:?set ANDROID_NDK_ROOT}
out=../../build/g77-probe
mkdir -p "$out"
for stage in vert frag; do
    "$ndk/shader-tools/linux-x86_64/glslc" -mfmt=c "probe.$stage" -o "$out/$stage.inc"
done
"$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android29-clang" \
    -O2 -Wall -Werror -I "$out" probe.c -ldl -o "$out/probe"
