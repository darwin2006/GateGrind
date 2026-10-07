import os
import pathlib
import tempfile
from fastapi import HTTPException
from grader.grader import run_submission
from backend.config import settings


def sanitize_text(text: str | None) -> str | None:
    if not text:
        return text
    # Sanitize any potential absolute directory paths that might appear in compiler/error output
    # Example: replace temp directory paths or user profile paths with relative placeholders
    lines = text.splitlines()
    sanitized_lines = []
    for line in lines:
        # Avoid leaking home directory paths
        if "C:\\Users\\" in line or "/home/" in line or "/tmp/" in line:
            # Simple path sanitizer: replace windows temp paths or user home paths
            parts = line.split()
            sanitized_parts = []
            for part in parts:
                if "\\" in part or "/" in part:
                    p = pathlib.Path(part)
                    if p.is_absolute():
                        sanitized_parts.append(p.name)
                    else:
                        sanitized_parts.append(part)
                else:
                    sanitized_parts.append(part)
            sanitized_lines.append(" ".join(sanitized_parts))
        else:
            sanitized_lines.append(line)
    return "\n".join(sanitized_lines)


def grade_submission(problem_id: str, code: str) -> dict:
    """
    Grades a Verilog submission by validating inputs and delegating to the existing grader.
    """
    if not code or not code.strip():
        raise HTTPException(status_code=400, detail="Submission code cannot be empty.")

    code_bytes = code.encode("utf-8")
    if len(code_bytes) > settings.max_submission_size_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"Submission size exceeds maximum limit of {settings.max_submission_size_bytes // 1024} KB."
        )

    # Validate problem_id format to prevent directory traversal
    if ".." in problem_id or "/" in problem_id or "\\" in problem_id:
        raise HTTPException(status_code=400, detail="Invalid problem ID format.")

    # Check if problem directory exists
    problem_path = pathlib.Path(settings.problems_dir) / problem_id
    if not problem_path.is_dir():
        raise HTTPException(status_code=404, detail=f"Problem '{problem_id}' not found.")

    # Write code to a safe temporary file
    with tempfile.NamedTemporaryFile(suffix=".v", mode="w", encoding="utf-8", delete=False) as tmp_file:
        tmp_file.write(code)
        temp_file_path = tmp_file.name

    try:
        raw_result = run_submission(
            problem_id=problem_id,
            user_code_path=temp_file_path,
            problems_dir=settings.problems_dir
        )
    finally:
        if os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except Exception:
                pass

    status = raw_result.get("status", "ERROR")
    message = sanitize_text(raw_result.get("message", ""))
    details = sanitize_text(raw_result.get("details", ""))
    runtime_ms = raw_result.get("runtime_ms", 0)

    return {
        "status": status,
        "message": message,
        "details": details,
        "runtime_ms": runtime_ms
    }
