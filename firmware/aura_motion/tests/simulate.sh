#!/bin/sh
# Keine echten GPIOs oder USB-Geräte. Die USB-Tests verwenden Pseudoterminals.
set -eu
cd "$(dirname "$0")/../../.."
tempdir=$(mktemp -d)
trap 'rm -rf "$tempdir"' EXIT
for test in combined_test bench_test host_test; do
    c++ -std=c++17 -Ifirmware/aura_motion/tests "firmware/aura_motion/tests/$test.cpp" -o "$tempdir/$test"
    "$tempdir/$test"
done
c++ -std=c++17 -Ifirmware/einzeltests/nema17_c6_test/tests firmware/einzeltests/nema17_c6_test/tests/host_test.cpp -o "$tempdir/single"
"$tempdir/single"
AURA_HOST_SKETCH="$tempdir/host_test" python3 -m unittest discover -s firmware/aura_motion/tests -p 'test_*.py'
