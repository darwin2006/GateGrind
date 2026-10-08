"""
Docker-sandboxed runner for Verilog submissions.
Runs submissions in isolated, read-only, non-networked Docker containers.
"""

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time
import uuid

from grader.grader import (
    _load_problem,
    _format_compile_error,
    _parse_sim_output,
    _run_process_with_cap,
)


def check_docker_available() -> tuple[bool, str]:
    """
    Checks if Docker executable is in PATH and Docker daemon is running.
    
    Returns:
        tuple: (available: bool, error_message: str)
    """
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return False, "Docker executable not found in system PATH. Ensure Docker Desktop is installed and in PATH."
    
    try:
        proc = subprocess.run(
            [docker_bin, "info"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if proc.returncode != 0:
            return False, "Docker daemon is not running or unreachable. Please start Docker Desktop."
        return True, ""
    except subprocess.TimeoutExpired:
        return False, "Docker status check timed out. Docker daemon may be unresponsive."
    except Exception as e:
        return False, f"Docker check failed: {str(e)}"


def ensure_sandbox_image(image_name: str = "vlsi-sandbox:latest") -> tuple[bool, str]:
    """
    Verifies that the sandboxed Docker image exists. If missing, attempts to build it.
    
    Returns:
        tuple: (success: bool, error_message: str)
    """
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return False, "Docker executable not found."

    inspect_proc = subprocess.run(
        [docker_bin, "image", "inspect", image_name],
        capture_output=True,
        text=True
    )
    if inspect_proc.returncode == 0:
        return True, ""

    workspace_dir = pathlib.Path(__file__).parent.parent
    dockerfile_path = workspace_dir / "sandbox" / "Dockerfile"
    sandbox_dir = workspace_dir / "sandbox"

    if not dockerfile_path.is_file():
        return False, f"Docker image '{image_name}' not found and '{dockerfile_path}' is missing."

    build_cmd = [docker_bin, "build", "-t", image_name, "-f", str(dockerfile_path), str(sandbox_dir)]
    build_proc = subprocess.run(build_cmd, capture_output=True, text=True)

    if build_proc.returncode != 0:
        return False, f"Failed to build Docker image '{image_name}': {build_proc.stderr or build_proc.stdout}"

    return True, ""


def run_submission_sandboxed(
    problem_id: str,
    user_code_path: str,
    problems_dir: str = None,
    image_name: str = "vlsi-sandbox:latest"
) -> dict:
    """
    Runs a Verilog submission inside a locked-down Docker container.
    
    Args:
        problem_id (str): Identifier of the problem (e.g. 'mux2to1').
        user_code_path (str): Path to the user's Verilog solution file.
        problems_dir (str, optional): Base directory for problems.
        image_name (str, optional): Docker image tag to use. Defaults to 'vlsi-sandbox:latest'.
        
    Returns:
        dict: Grading result with keys status, message, details, runtime_ms.
    """
    available, docker_err = check_docker_available()
    if not available:
        return {
            "status": "ERROR",
            "message": f"Docker is not available: {docker_err}",
            "details": docker_err,
            "runtime_ms": 0
        }

    user_file, tb_path, meta, time_limit_sec, err = _load_problem(problem_id, user_code_path, problems_dir)
    if err:
        return err

    image_ok, image_err = ensure_sandbox_image(image_name)
    if not image_ok:
        return {
            "status": "ERROR",
            "message": f"Sandbox Docker image unavailable: {image_err}",
            "details": image_err,
            "runtime_ms": 0
        }

    docker_bin = shutil.which("docker")
    container_name = f"vlsi-sandbox-{uuid.uuid4().hex[:8]}"
    start_time = time.monotonic()

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_dir_path = pathlib.Path(temp_dir)
        temp_user_code = temp_dir_path / "solution.v"
        temp_tb_code = temp_dir_path / "testbench.v"

        shutil.copy(user_file, temp_user_code)
        shutil.copy(tb_path, temp_tb_code)

        docker_cmd = [
            docker_bin, "run",
            "--name", container_name,
            "--rm",
            "--network", "none",
            "--memory", "256m",
            "--memory-swap", "256m",
            "--cpus", "0.5",
            "--pids-limit", "64",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--read-only",
            "--tmpfs", "/tmp:rw,exec,nosuid,nodev,mode=1777",
            "--tmpfs", "/work:rw,exec,nosuid,nodev,mode=1777",
            "-v", f"{temp_dir_path.resolve()}:/src:ro",
            "-w", "/work",
            image_name,
            "sh", "-c",
            "if ! iverilog -o /work/sim.vvp /src/solution.v /src/testbench.v; then echo '===COMPILE_ERROR_MARKER==='; exit 42; fi; vvp /work/sim.vvp"
        ]

        try:
            returncode, output = _run_process_with_cap(
                cmd=docker_cmd,
                cwd=temp_dir_path,
                timeout_sec=time_limit_sec + 15.0,
                max_bytes=10240
            )
        except subprocess.TimeoutExpired:
            # Kill container on timeout
            try:
                subprocess.run([docker_bin, "kill", container_name], capture_output=True, timeout=5)
            except Exception:
                pass
            try:
                subprocess.run([docker_bin, "rm", "-f", container_name], capture_output=True, timeout=5)
            except Exception:
                pass

            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            return {
                "status": "TIMEOUT",
                "message": f"Simulation timed out after {time_limit_sec} seconds.",
                "details": f"Execution exceeded time limit of {time_limit_sec}s.",
                "runtime_ms": elapsed_ms
            }
        except Exception as e:
            try:
                subprocess.run([docker_bin, "rm", "-f", container_name], capture_output=True, timeout=5)
            except Exception:
                pass
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            return {
                "status": "ERROR",
                "message": f"Sandbox process execution error: {str(e)}",
                "details": str(e),
                "runtime_ms": elapsed_ms
            }
        finally:
            # Ensure container cleanup in case container remained
            try:
                subprocess.run([docker_bin, "rm", "-f", container_name], capture_output=True, timeout=5)
            except Exception:
                pass

        elapsed_ms = int((time.monotonic() - start_time) * 1000)

        # Parse compile error vs sim output
        if "===COMPILE_ERROR_MARKER===" in output or returncode == 42:
            cleaned_output = output.replace("===COMPILE_ERROR_MARKER===\n", "").replace("===COMPILE_ERROR_MARKER===", "")
            return _format_compile_error(cleaned_output, elapsed_ms)

        return _parse_sim_output(output, elapsed_ms)
