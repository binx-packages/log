#!/bin/sh
# Runs the package's tests with coverage: ./test.sh [binx test arguments]
#
# Every line must run (100%). Some tests build and run small programs from
# tests/data/, to see what's left in a file when a program ends in every way.
set -eu
cd "$(dirname "$0")"

# (The programs are built one by one, which can take long on a busy machine.)
binx test --coverage --min 100 --timeout 120 "$@"
