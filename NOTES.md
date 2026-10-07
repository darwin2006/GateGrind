# Development Notes & Progress Log

## Technology Stack
- **Core Language**: Python 3.10+ (Standard library only: `subprocess`, `pathlib`, `tempfile`, `json`, `argparse`, `threading`, `time`, `shutil`)
- **Verilog Toolchain**: Icarus Verilog (`iverilog` compiler v12+ and `vvp` simulation runner)
- **Unit Testing Framework**: `pytest`

---

## Directory Architecture

```
vlsi-platform/
  grader/
    __init__.py        # Grader package initialization
    grader.py          # Core run_submission logic, process management, output capping, timeout handling
    cli.py             # CLI parser (argparse) and formatted output printer
  problems/
    mux2to1/
      meta.json        # Problem configuration (id, title, difficulty, top_module, time_limit_sec)
      spec.md          # Detailed problem specification and port interfaces
      starter.v        # Starter template for student editing
      testbench.v      # Exhaustive testbench covering all 8 input combinations
      reference.v      # Reference passing implementation (assign y = sel ? b : a)
      broken/
        broken_1.v     # Inverted select logic bug (assign y = sel ? a : b)
        broken_2.v     # Constant output bug (assign y = a)
        broken_3.v     # Incorrect operator bug (assign y = a & b & sel)
  tests/
    __init__.py        # Tests package initialization
    test_grader.py     # Pytest test suite (PASS, FAIL, COMPILE_ERROR, TIMEOUT, missing indicator, CLI)
  README.md            # Installation setup, usage instructions, platform contracts
  NOTES.md             # Architecture overview, stack details, and progress log
```

---

## Implementation Details & Contract Handling

1. **`run_submission` Return Contract**:
   Returns a dictionary with keys:
   - `status`: `"PASS"` | `"FAIL"` | `"COMPILE_ERROR"` | `"TIMEOUT"` | `"ERROR"`
   - `message`: Short string summarizing result.
   - `details`: Full or trimmed log output.
   - `runtime_ms`: Total execution time in milliseconds.

2. **Temporary Directory Lifecycle**:
   Uses `tempfile.TemporaryDirectory()` context manager. Copies student code and testbench into the isolated directory, compiles with `iverilog`, runs with `vvp`, and guarantees total cleanup upon exit or exception.

3. **Output Capping (10 KB Limit)**:
   Process output is monitored and read in binary chunks. If total stdout/stderr exceeds 10,240 bytes (10 KB), reading stops, the subprocess is killed immediately to prevent runaway `$display` loops, and a truncation footer is appended.

4. **Timeout Enforcement**:
   Enforces problem-specific time limits from `meta.json` (default 5s) using thread-joined process termination and `subprocess.TimeoutExpired`.

5. **Compiler Error Handling**:
   On non-zero `iverilog` exit code, output is trimmed to the first 20 lines and returned with `"COMPILE_ERROR"`.

6. **Testbench Result Contract**:
   Testbench stdout is scanned for lines starting with `"PASS"` or `"FAIL:"`. If neither is found, returns `"ERROR"`.

---

## Progress Log

- [x] Installed and configured Icarus Verilog (`iverilog` + `vvp`) and `pytest`.
- [x] Implemented `grader/grader.py` with `run_submission`, 10 KB output capping, timeout handling, and tempdir isolation.
- [x] Built CLI interface in `grader/cli.py` supporting `grade` subcommand.
- [x] Designed `mux2to1` problem with `meta.json`, `spec.md`, `starter.v`, `reference.v`, `testbench.v`, and 3 broken variants (`broken_1.v`, `broken_2.v`, `broken_3.v`).
- [x] Implemented pytest test suite in `tests/test_grader.py` covering PASS, FAIL, COMPILE_ERROR, TIMEOUT, missing contract indicator, and CLI execution.
- [x] Created `README.md` and `NOTES.md`.
