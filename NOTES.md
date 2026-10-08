# Development Notes & Progress Log

## Technology Stack
- **Core Language**: Python 3.10+ (Standard library: `subprocess`, `pathlib`, `tempfile`, `json`, `argparse`, `threading`, `time`, `shutil`, `uuid`)
- **Verilog Toolchain**: Icarus Verilog (`iverilog` compiler v12+ and `vvp` simulation runner)
- **Container Sandbox**: Docker Desktop (Debian Bookworm slim container base)
- **Unit Testing Framework**: `pytest`

---

## Directory Architecture

```
vlsi-platform/
  grader/
    __init__.py        # Grader package initialization
    grader.py          # Direct submission runner & shared parsing/formatting helpers
    sandbox.py         # Docker-sandboxed runner (run_submission_sandboxed)
    cli.py             # CLI parser supporting --problem, --file, and --sandbox
  sandbox/
    Dockerfile         # Lightweight iverilog sandbox image definition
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
    test_grader.py     # Pytest test suite for direct runner
    test_sandbox.py    # Pytest test suite for Docker sandboxed runner
  README.md            # Installation setup, Docker Desktop guide, usage instructions & contracts
  NOTES.md             # Architecture overview, design details & progress log
```

---

## Implementation Details & Contract Handling

1. **`run_submission` & `run_submission_sandboxed` Return Contract**:
   Both functions return a dictionary with exact identical structure:
   - `status`: `"PASS"` | `"FAIL"` | `"COMPILE_ERROR"` | `"TIMEOUT"` | `"ERROR"`
   - `message`: Short string summarizing result.
   - `details`: Full or trimmed log output.
   - `runtime_ms`: Total execution time in milliseconds.

2. **Parsing & Formatting Logic Reuse**:
   `grader/grader.py` exports `_load_problem`, `_format_compile_error`, and `_parse_sim_output`.
   `run_submission_sandboxed` in `grader/sandbox.py` reuses these exact parsing functions without code duplication.

3. **Container Security Bounds**:
   - `--network none`: No network access inside container.
   - `--memory 256m --memory-swap 256m`: Capped at 256 MB RAM with swap disabled.
   - `--cpus 0.5`: Restricted to 50% CPU allocation.
   - `--pids-limit 64`: Fork bomb protection.
   - `--cap-drop ALL --security-opt no-new-privileges`: Linux capabilities dropped and privilege escalation disabled.
   - `--read-only`: Root filesystem is read-only.
   - `--tmpfs /tmp` and `--tmpfs /work`: Writable in-memory execution directories for temporary files and compiled binaries.
   - Non-root user: Executes under `sandboxuser` (UID 1000).
   - Source mounting: `-v <temp_dir>:/src:ro` mounts user code and testbench read-only.

4. **Output Capping (10 KB Limit)**:
   Process output is monitored and read in binary chunks via `_run_process_with_cap`. If stdout/stderr exceeds 10,240 bytes (10 KB), reading halts, the process is terminated, and container cleanup is triggered.

5. **Timeout & Cleanup Guarantees**:
   Subprocess timeout enforces `meta.json` limit. On timeout, `docker kill <container_name>` and `docker rm -f <container_name>` are executed to ensure zero lingering containers.

6. **Missing Docker Handling**:
   `check_docker_available()` verifies Docker CLI presence and daemon status. If Docker is missing or stopped, returns status `"ERROR"` with a descriptive error message. Tests in `test_sandbox.py` are conditionally skipped using `@skip_if_no_docker` if Docker is unavailable.

---

## Progress Log

- [x] Installed and configured Icarus Verilog (`iverilog` + `vvp`) and `pytest`.
- [x] Implemented `grader/grader.py` with `run_submission`, 10 KB output capping, timeout handling, and tempdir isolation.
- [x] Built CLI interface in `grader/cli.py` supporting `grade` subcommand.
- [x] Designed `mux2to1` problem with `meta.json`, `spec.md`, `starter.v`, `reference.v`, `testbench.v`, and 3 broken variants (`broken_1.v`, `broken_2.v`, `broken_3.v`).
- [x] Implemented pytest test suite in `tests/test_grader.py` covering PASS, FAIL, COMPILE_ERROR, TIMEOUT, missing contract indicator, and CLI execution.
- [x] Created `sandbox/Dockerfile` with Debian Bookworm slim base, non-root user `sandboxuser`, `/work` directory, and `iverilog` toolchain.
- [x] Refactored `grader/grader.py` to extract `_load_problem`, `_format_compile_error`, and `_parse_sim_output` for reuse.
- [x] Created `grader/sandbox.py` with `run_submission_sandboxed` implementing all required Docker container security flags (`--network none`, `--memory 256m`, `--pids-limit 64`, `--cap-drop ALL`, `--read-only`, `--tmpfs`, etc.), output capping, external timeout, and container kill/cleanup guarantees.
- [x] Updated `grader/cli.py` to add `--sandbox` flag for sandboxed execution.
- [x] Implemented comprehensive unit tests in `tests/test_sandbox.py` for reference PASS, broken FAILs, syntax COMPILE_ERROR, infinite loop TIMEOUT & container cleanup, output flooding cap, read-only write attempts, memory hog, and missing Docker daemon status error.
- [x] Updated `README.md` and `NOTES.md` with Docker Desktop setup for Windows, container security details, and CLI usage.
- [x] Phase 3: Built FastAPI backend (`backend/main.py`), Pydantic schemas (`backend/schemas.py`), SQLAlchemy models (`backend/models.py`), database layer (`backend/database.py`), and grading service abstraction (`backend/services/grading_service.py`).
- [x] Phase 3: Configured Supabase PostgreSQL integration via SQLAlchemy 2.x and `.env` environment variables without exposing secret credentials.
- [x] Phase 3: Added problem synchronization from `problems/` directory into database records on startup (`sync_problems`).
- [x] Phase 3: Created 15 backend tests in `tests/test_backend.py` covering health, problems API, submission grading, storage/retrieval, security bounds (100 KB limit, path sanitization, reference/testbench hiding), and database failure handling.
- [x] Phase 4: Extracted Google Stitch frontend HTML files (`index.html`, `problems.html`, `problem.html`) into `frontend/` directory.
- [x] Phase 4: Created `frontend/js/api.js`, `frontend/js/problems.js`, and `frontend/js/problem.js` for API integration and client-side problem listing/filtering.
- [x] Phase 4: Integrated Monaco Editor CDN with light theme `vs`, Verilog syntax highlighting, and starter code loading without build tools or npm.
- [x] Phase 4: Wired Run and Submit buttons to `POST /api/problems/{problem_id}/submit` with loading state, button disabling, duplicate submission prevention, and result rendering for PASS (Accepted), FAIL (Wrong Answer), COMPILE_ERROR (Compilation Error), and TIMEOUT (Time Limit Exceeded).
- [x] Phase 4: Kept Get Hint button visible and disabled with 'Coming soon' tooltip for future phases.
- [x] Phase 4: Mounted static frontend serving in FastAPI `backend/main.py` allowing single-server operation.
- [x] Phase 4: Maintained existing Google Stitch visual design, layout, colors, typography, and Tailwind CSS classes without redesigning the UI.
- [x] Phase 4: Verified all 33 unit tests pass cleanly in `pytest` and confirmed runtime integration over HTTP.

