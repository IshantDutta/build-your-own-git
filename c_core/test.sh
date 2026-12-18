
#!/usr/bin/env bash
set -euo pipefail

echo "=================================="
echo "       Mini Git C Test Suite"
echo "=================================="

TESTS=(
    "c_core/tests/test_buffer.exe"
    "c_core/tests/test_sha1.exe"
    "c_core/tests/test_object.exe"
    "c_core/tests/test_object_store.exe"
)

for test in "${TESTS[@]}"; do
    if [[ ! -f "$test" ]]; then
        echo "ERROR: Missing test executable: $test"
        echo "Run bash c_core/build.sh first."
        exit 1
    fi

    echo ""
    echo "Running $test..."
    "$test"
done

echo ""
echo "=================================="
echo "All C test suites passed!"
echo "=================================="
