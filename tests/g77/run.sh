#!/bin/sh
# Isolated offscreen test. Only the explicit MT6893 handset receives files.
set -eu
here=$(dirname "$0")
serial=${1:?usage: run.sh device-serial path-to-arm64-so}
so=${2:?provide the arm64 driver library}
expect_off=true
case "${3:-release}" in
    msrtss-off) expect_off='export G77_EXPECT_NO_MSRTSS=1'
        extra='timeout 20 ./probe ./driver.so release' ;;
    release) extra='timeout 20 ./probe ./driver.so release' ;;
    legacy) extra=true ;;
    *) echo 'expected release, msrtss-off or legacy' >&2; exit 2 ;;
esac
adb_cmd=${ADB:-adb}
device() { "$adb_cmd" -s "$serial" "$@"; }
test "$(device shell getprop ro.product.model | tr -d '\r')" = V2282A
test "$(device shell getprop ro.board.platform | tr -d '\r')" = mt6893
test -f "$so"
so=$(realpath "$so")
case "$adb_cmd" in *.exe) so=$(wslpath -w "$so") ;; esac
cd "$here"
./build.sh
remote=$(device shell 'mktemp -d /data/local/tmp/ruta-g77.XXXXXXXX' | tr -d '\r')
case "$remote" in /data/local/tmp/ruta-g77.????????) ;; *) exit 1 ;; esac
trap 'device shell "rm -f $remote/probe $remote/driver.so && rmdir $remote"' EXIT
device push ../../build/g77-probe/probe "$remote/probe"
device push "$so" "$remote/driver.so"
device shell "cd $remote && chmod 755 probe && export MESA_SHADER_CACHE_DISABLE=true &&
    ${expect_off:-true} &&
    timeout 20 ./probe ./driver.so native &&
    timeout 20 ./probe ./driver.so rgba &&
    timeout 20 ./probe ./driver.so sync-fd &&
    $extra &&
    export PANVK_G77_FINITE_HDR=1 &&
    timeout 20 ./probe ./driver.so finite &&
    timeout 20 ./probe ./driver.so rgba"
