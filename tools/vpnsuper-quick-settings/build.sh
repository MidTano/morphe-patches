#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
set -euo pipefail
if [[ $# != 3 ]]; then echo "Usage: $0 input.apk output.apk signing-keystore" >&2; exit 2; fi
source_dir=$(cd -- "$(dirname -- "$0")" && pwd)
: "${ANDROID_JAR:?Set ANDROID_JAR to API 34 or newer android.jar}"
: "${BUILD_TOOLS:?Set BUILD_TOOLS to SDK build-tools 34.0.0 or newer}"
input=$(realpath "$1")
output=$(realpath -m "$2")
[[ "$input" != "$output" ]] || { echo 'Input and output must be different files' >&2; exit 2; }
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/classes" "$work/dex"
javac --release 8 -cp "$ANDROID_JAR" -d "$work/classes" "$source_dir/VpnQuickTile.java"
jar cf "$work/service.jar" -C "$work/classes" .
"$BUILD_TOOLS/d8" --min-api 24 --lib "$ANDROID_JAR" --output "$work/dex" "$work/service.jar"
python3 "$source_dir/overlay.py" "$input" "$work/dex/classes.dex" "$work/unsigned.apk"
"$BUILD_TOOLS/zipalign" -f -p 4 "$work/unsigned.apk" "$work/aligned.apk"
"$BUILD_TOOLS/apksigner" sign --ks "$3" --v4-signing-enabled false --out "$output" "$work/aligned.apk"
"$BUILD_TOOLS/apksigner" verify "$output"
