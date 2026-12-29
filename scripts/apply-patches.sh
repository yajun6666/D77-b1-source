#!/bin/sh
# apply-patches.sh — apply qualified patch series for a profile, fail hard on drift
# Usage: ./scripts/apply-patches.sh --profile g615-v11-csf [--mesa work/mesa]
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROFILE=""; MESA="$ROOT/work/mesa"
while [ $# -gt 0 ]; do case "$1" in
  --profile) PROFILE="$2"; shift 2;;
  --mesa) MESA="$2"; shift 2;;
  *) echo "unknown arg $1" >&2; exit 2;;
esac; done
[ -n "$PROFILE" ] || { echo "--profile required" >&2; exit 2; }
ARCH="$(python3 -c "import json;print(json.load(open('$ROOT/profiles/$PROFILE.json'))['panArch'])")"
FRONTEND="$(python3 -c "import json;print(json.load(open('$ROOT/profiles/$PROFILE.json'))['frontend'])")"
SERIES="common android kbase-common app-loader wsi"
if [ "$PROFILE" = "d8000-universal" ]; then
  SERIES="$SERIES csf csf-v11 jm-v9 jm-v7 d8000 mt6896"
elif [ "$FRONTEND" = "CSF" ]; then
  SERIES="$SERIES csf csf-v$ARCH"
elif [ "$ARCH" = "9" ]; then
  # JM v9 shares the v11 CSF implementation base before adding the JM backend.
  SERIES="$SERIES csf csf-v11 jm-v9"
else
  SERIES="$SERIES jm-v$ARCH"
fi
# Universal ICD: jm-v7 (Bifrost v6/v7 kbase unblock) follows jm-v9.
if [ "$PROFILE" = "g615-v11-csf" ]; then SERIES="$SERIES jm-v9 jm-v7"; fi
if [ "$PROFILE" = "g615-mt6897-8300-csf" ]; then SERIES="$SERIES mt6897"; fi
echo "profile=$PROFILE arch=$ARCH frontend=$FRONTEND series: $SERIES"
git -C "$MESA" status --porcelain | head -n 5
APPLIED=0
for fam in $SERIES; do
  set -- "$ROOT"/patches/"$fam"/*.patch
  # The standalone MT6897 CSF build also needs the shared Kbase release fix.
  if [ "$fam" = "mt6897" ]; then
    set -- "$ROOT/patches/jm-v9/040-kbase-android-release-submit.patch" "$@"
    for required do
      [ -f "$required" ] || { echo "Missing MT6897 patch: $required" >&2; exit 1; }
    done
  fi
  for p do
    [ -e "$p" ] || continue
    echo "APPLY [$fam] $(basename "$p")"
    RECOUNT=""
    if ! git -C "$MESA" apply --check "$p" 2>/dev/null; then
      RECOUNT="--recount"
    fi
    # git apply accepts shifted hunks silently; -v reports them, so fail on any offset.
    # shellcheck disable=SC2086
    if ! VOUT="$(git -C "$MESA" apply $RECOUNT --check -v "$p" 2>&1)"; then
      echo "$VOUT" >&2
      echo "PATCH-DRIFT: $p does not apply" >&2
      exit 1
    fi
    if echo "$VOUT" | grep -qiE 'offset|fuzz'; then
      echo "$VOUT" | grep -iE 'offset|fuzz|Checking' >&2
      echo "PATCH-DRIFT: $p applies only with offset/fuzz (refresh hunk headers)" >&2
      exit 1
    fi
    # shellcheck disable=SC2086
    git -C "$MESA" apply $RECOUNT "$p"
    APPLIED=$((APPLIED+1))
  done
  if [ -d "$ROOT/patches/$fam/files" ]; then
    echo "COPY [$fam] files/ -> mesa tree"
    (cd "$ROOT/patches/$fam/files" && find . -type f ! -name README -print0 | tar --null -cf - -T -) | (cd "$MESA" && tar -xf -)
  fi
done
echo "OK applied=$APPLIED profile=$PROFILE"
