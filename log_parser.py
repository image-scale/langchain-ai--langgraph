import re


def parse_log(log: str) -> dict[str, str]:
    """Parse test runner output into per-test results.

    Args:
        log: Full stdout+stderr output of `bash run_test.sh 2>&1`.

    Returns:
        Dict mapping test_id to status.
        - test_id: pytest native format (e.g. "tests/foo.py::TestClass::test_func[param]")
        - status: one of "PASSED", "FAILED", "SKIPPED", "ERROR"
        - Must include ALL tests that appear in the output, not just failures.
    """
    results = {}
    # Strip ANSI escape codes
    log = re.sub(r'\x1b\[[0-9;]*m', '', log)

    for line in log.splitlines():
        line = line.strip()

        # Standard pytest verbose output format:
        # tests/test_foo.py::test_bar PASSED [ 50%]
        # tests/test_foo.py::TestClass::test_bar[param] FAILED [ 75%]
        # tests/test_foo.py::test_baz SKIPPED (reason...) [ 80%]
        m = re.match(
            r'^(\S+::\S+?)\s+(PASSED|FAILED|SKIPPED|ERROR)',
            line,
        )
        if m:
            test_id = m.group(1)
            status = m.group(2)
            results.setdefault(test_id, status)
            continue

        # Handle collection errors: "ERROR tests/foo.py" (no ::)
        m = re.match(r'^ERROR\s+(tests/\S+\.py)\s*', line)
        if m and '::' not in m.group(1):
            results.setdefault(m.group(1), 'ERROR')

    return results

