# VLSI Platform Grader (Phase 4 Full-Stack Single-Server Application)

A lightweight, secure auto-grading platform for Verilog HDL submissions, powered by Icarus Verilog (`iverilog` + `vvp`), Docker container isolation, FastAPI backend with Supabase/SQLite database storage, and a Google Stitch plain HTML/Tailwind/Vanilla JS frontend with Monaco Editor.

---

## Technical Stack
- **Frontend**: Plain HTML5, Tailwind CSS (CDN), Vanilla JavaScript (No React, No npm, No build step)
- **Code Editor**: Monaco Editor (Light theme `vs`, Verilog syntax highlighting)
- **Backend Framework**: FastAPI & Uvicorn
- **Database & ORM**: PostgreSQL / SQLite & SQLAlchemy 2.x
- **Configuration & Validation**: Pydantic v2 & `pydantic-settings`
- **Language & Runtime**: Python 3.10+
- **HDL Simulator**: Icarus Verilog (`iverilog` compiler + `vvp` simulation runtime)
- **Container Sandbox**: Docker (Debian Bookworm slim image)
- **Testing**: `pytest` & HTTPX `TestClient`

---

## Project Structure

```text
vlsi-platform/
  frontend/            # Google Stitch visual design frontend
    index.html         # Landing page
    problems.html      # Problem catalog listing page
    problem.html       # Problem solving workspace page with Monaco Editor
    js/
      api.js           # API client for backend communication
      problems.js      # Problems listing & client-side filtering logic
      problem.js       # Workspace state, Monaco initialization & submission logic
  backend/
    __init__.py
    config.py          # Environment settings loader (.env, DATABASE_URL)
    database.py        # SQLAlchemy engine, session maker, DB init & problem sync
    models.py          # SQLAlchemy models (Problem, Submission)
    schemas.py         # Pydantic schemas (ProblemSummary, ProblemDetail, SubmissionCreate, SubmissionResponse)
    main.py            # FastAPI application, CORS, static frontend mount, and API routes
    services/
      __init__.py
      grading_service.py # Service layer wrapping the Verilog grader
  grader/
    __init__.py
    grader.py          # Core host grading logic & output parsing
    sandbox.py         # Docker sandboxed runner & container manager
    cli.py             # CLI entry point supporting --sandbox
  sandbox/
    Dockerfile         # Debian Bookworm minimal iverilog sandbox image
  problems/
    mux2to1/
      meta.json        # Problem metadata (ID, title, difficulty, time limit)
      spec.md          # Problem specification & port list
      starter.v        # Template starter code
      testbench.v      # Hidden exhaustive testbench
      reference.v      # Correct solution
      broken/          # Deliberately flawed solutions
  tests/
    __init__.py
    test_backend.py    # Pytest suite for FastAPI endpoints & database integration
    test_grader.py     # Pytest suite for direct host grader
    test_sandbox.py    # Pytest suite for Docker sandboxed grader
  requirements.txt     # Python dependencies
  README.md            # Documentation
  NOTES.md             # Development notes
```

---

## Environment & Database Setup

1. **Install Dependencies**:
   ```bash
   python -m pip install -r requirements.txt
   ```

2. **Configure `.env`**:
   Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
   Set your Supabase PostgreSQL connection string in `.env`:
   ```env
   DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@db.YOUR_SUPABASE_HOST.supabase.co:5432/postgres
   ```

---

## Running the Single-Server Application

Start the FastAPI server:

```bash
python -m uvicorn backend.main:app --reload
```

The application will run locally at `http://127.0.0.1:8000`.

### Opening the Website
- **Landing Page**: `http://127.0.0.1:8000/` or `http://127.0.0.1:8000/index.html`
- **Problems List**: `http://127.0.0.1:8000/problems.html`
- **Problem Workspace**: `http://127.0.0.1:8000/problem.html?id=mux2to1`

### Interactive API Documentation (Swagger)
- **Swagger UI**: `http://127.0.0.1:8000/docs`
- **OpenAPI Schema**: `http://127.0.0.1:8000/openapi.json`

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Root status endpoint (`{"status": "ok", "service": "VLSI Practice API"}`) |
| `GET` | `/api/health` | Application health check endpoint (`{"status": "healthy"}`) |
| `GET` | `/api/problems` | List all available public problems (`ProblemSummary`) |
| `GET` | `/api/problems/{problem_id}` | Get problem details and starter code (`ProblemDetail`) |
| `POST` | `/api/problems/{problem_id}/submit` | Submit Verilog code for grading and save result to PostgreSQL |
| `GET` | `/api/submissions/{submission_id}` | Retrieve stored submission result by submission ID |

---

## Database Schema (PostgreSQL)

### `problems`
- `id` (String, Primary Key) - e.g., `"mux2to1"`
- `title` (String) - e.g., `"2-to-1 Multiplexer"`
- `description` (Text) - Problem instructions & truth table
- `difficulty` (String) - e.g., `"Easy"`
- `starter_code` (Text) - Initial Verilog code template
- `created_at` (DateTime) - Timestamp of creation

### `submissions`
- `id` (String / UUID, Primary Key)
- `problem_id` (String, Foreign Key -> `problems.id`)
- `code` (Text) - Submitted Verilog code
- `status` (String) - `PASS`, `FAIL`, `COMPILE_ERROR`, `TIMEOUT`, `ERROR`
- `message` (Text) - Summary result message
- `details` (Text) - Full simulation output log
- `submitted_at` (DateTime) - Submission timestamp

---

## CLI Usage

### Direct Host Grader
```bash
python -m grader.cli grade --problem mux2to1 --file problems/mux2to1/reference.v
```

### Docker Sandboxed Grader
```bash
python -m grader.cli grade --problem mux2to1 --file problems/mux2to1/reference.v --sandbox
```

---

## Running Unit Tests

Execute the full test suite (backend API tests, database tests, host grader tests, and sandbox tests):

```bash
python -m pytest
```

If Docker is not running on the system, Docker sandbox tests are automatically skipped without failing the test suite.
