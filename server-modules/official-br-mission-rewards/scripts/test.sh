#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD="$ROOT/build/classes"
rm -rf "$ROOT/build"
mkdir -p "$BUILD"
find "$ROOT/src/main/java" "$ROOT/src/test/java" -name '*.java' -print0 | xargs -0 javac --release 21 -Xlint:all -Werror -d "$BUILD"
java -ea -cp "$BUILD" br.w1.bno.rewards.RewardModuleTest
