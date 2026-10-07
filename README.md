# VLSI Platform Grader (Phase 1)

A lightweight command-line auto-grader for Verilog HDL submissions, powered by Icarus Verilog (`iverilog` + `vvp`).

---

## Technical Stack
- **Python**: 3.10+ (Standard library only: `subprocess`, `pathlib`, `tempfile`, `json`, `argparse`)
- **Simulator**: Icarus Verilog (`iverilog` compiler + `vvp` simulation runtime)
- **Testing**: `pytest`

---

## Installation & Setup

### 1. Icarus Verilog Setup

#### Windows
Choose one of the following methods:
- **Chocolatey** (Admin Command Prompt):
  ```cmd
  choco install iverilog -y
  ```
- **Scoop**:
  ```cmd
  scoop install iverilog
  ```
- **Installer (Recommended)**:
  Download the installer from [bleyer.org/icarus](http://bleyer.org/icarus/). Run the setup wizard and ensure **"Add to PATH"** is selected.

Verify installation in terminal:
```cmd
iverilog -v
vvp -v
```

#### macOS
Install via Homebrew:
```bash
brew install icarus-verilog
```

Verify installation:
```bash
iverilog -v
vvp -v
```

#### Linux (Ubuntu / Debian / RHEL / Fedora)
- **Ubuntu/Debian**:
  ```bash
  sudo apt-get update && sudo apt-get install -y iverilog
  ```
- **Fedora/RHEL**:
  ```bash
  sudo dnf install -y iverilog
  ```

---

## Project Structure

```
vlsi-platform/
  grader/
    __init__.py
    grader.py          # Core grading logic
    cli.py             # CLI entry point
  problems/
    mux2to1/
      meta.json        # Metadata (ID, title, time limit)
      spec.md          # Problem specification & port list
      starter.v        # Template starter code
      testbench.v      # Exhaustive testbench
      reference.v      # Correct solution
      broken/          # 3 deliberately wrong solutions
        broken_1.v
        broken_2.v
        broken_3.v
  tests/
    __init__.py
    test_grader.py     # Pytest suite
  README.md            # Setup and usage guide
  NOTES.md             # Stack notes, design details & progress log
```

---

## CLI Usage

Run the grader on any Verilog solution file using python:

```bash
python -m grader.cli grade --problem mux2to1 --file problems/mux2to1/reference.v
```

Example Output:
```text
============================================================
GRADER RESULT: mux2to1
============================================================
Status:     PASS
Message:    PASS: All 8 test cases passed.
Runtime:    24 ms
------------------------------------------------------------
Details:
PASS: All 8 test cases passed.
============================================================
```

Testing a broken solution:
```bash
python -m grader.cli grade --problem mux2to1 --file problems/mux2to1/broken/broken_1.v
```

---

## Testbench Contract

Every testbench must adhere to the following output contract:
1. Print exactly one result line starting with `"PASS"` (on success) or `"FAIL:"` (followed by failure details on mismatch).
2. The grader captures stdout and parses for the `"PASS"` or `"FAIL:"` prefix.

---

## Running Unit Tests

Run `pytest` to execute all tests:

```bash
python -m pytest
```
