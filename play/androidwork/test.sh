#!/usr/bin/env bash
set -euo pipefail
work=$(cd "$(dirname "$0")" && pwd)
mobile="$work/../mobile"
libs="${1:?pasta com lzma.jar}"
apk="${2:?APK Play 1.3.21}"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
unzip -q "$apk" 'assets/mods/kaguya/*' -d "$tmp"
for test in "$mobile"/resource-tests/*.mjs; do node "$test"; done
mapfile -t sources < <(find "$mobile/test-stubs" "$mobile/transport-src" "$mobile/transport-tests" -name '*.java')
java -m jdk.compiler/com.sun.tools.javac.Main -cp "$libs/lzma.jar" -d "$tmp/classes" \
    "$work"/{Decoder,PlayModule,PlayTrace,PlayTest}.java "${sources[@]}"
for name in AudioResourceLogTest TransportTest KaguyaCacheTest; do
    timeout 60 java -Xmx24m -cp "$libs/lzma.jar:$tmp/classes" br.davi.narutoair.portal."$name" "$tmp/assets"
done
java -Xmx320m -cp "$libs/lzma.jar:$tmp/classes" br.davi.narutoair.portal.PlayTest "${@:3}"
