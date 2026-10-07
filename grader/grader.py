"""
Core grading logic for Verilog submissions using Icarus Verilog (iverilog + vvp).
"""

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import threading
import time


def _run_process_with_cap(cmd, cwd, timeout_sec, max_bytes=10240):
    """
    Executes a subprocess command in cwd with a time limit and output byte cap.
    
    Returns:
        tuple: (returncode: int, text_output: str)
    Raises:
        subprocess.TimeoutExpired: If execution exceeds timeout_sec.
    """
    start_time = time.monotonic()
    
    process = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=False
    )
    
    output_buffer = bytearray()
    truncated = [False]
    
    def read_stdout():
        nonlocal output_buffer
        while True:
            try:
                chunk = process.stdout.read(1024)
            except Exception:
                break
            if not chunk:
                break
            output_buffer.extend(chunk)
            if len(output_buffer) > max_bytes:
                output_buffer = output_buffer[:max_bytes]
                truncated[0] = True
                try:
                    process.kill()
                except Exception:
                    pass
                break

    reader_thread = threading.Thread(target=read_stdout, daemon=True)
    reader_thread.start()
    
    reader_thread.join(timeout=timeout_sec)
    
    if reader_thread.is_alive():
        try:
            process.kill()
            process.wait()
        except Exception:
            pass
        reader_thread.join(timeout=1.0)
        text_output = output_buffer.decode("utf-8", errors="replace")
        if truncated[0]:
            text_output += "\n... [output truncated at 10 KB]"
        raise subprocess.TimeoutExpired(cmd, timeout_sec, output=text_output)
    
    process.wait()
    text_output = output_buffer.decode("utf-8", errors="replace")
    if truncated[0]:
        text_output += "\n... [output truncated at 10 KB]"
        
    return process.returncode, text_output


def _find_binary(name: str) -> str:
    path = shutil.which(name)
    if path:
        return path
    candidates = [
        pathlib.Path.home() / "iverilog" / "bin" / f"{name}.exe",
        pathlib.Path(r"C:\iverilog\bin") / f"{name}.exe",
        pathlib.Path(r"C:\Program Files\Icarus Verilog\bin") / f"{name}.exe",
        pathlib.Path(r"C:\Program Files (x86)\Icarus Verilog\bin") / f"{name}.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return name


def _load_problem(problem_id: str, user_code_path: str, problems_dir: str = None):
    """
    Validates user file and problem setup.
    
    Returns:
        tuple: (user_file: Path, tb_path: Path, meta: dict, time_limit_sec: float, error_dict: dict|None)
    """
    user_file = pathlib.Path(user_code_path).resolve()
    if not user_file.is_file():
        return None, None, None, 0.0, {
            "status": "ERROR",
            "message": f"User code file not found: {user_code_path}",
            "details": "",
            "runtime_ms": 0
        }
        
    if problems_dir is None:
        base_problems = pathlib.Path(__file__).parent.parent / "problems"
    else:
        base_problems = pathlib.Path(problems_dir).resolve()
        
    problem_path = base_problems / problem_id
    if not problem_path.is_dir():
        return None, None, None, 0.0, {
            "status": "ERROR",
            "message": f"Problem '{problem_id}' not found at {problem_path}",
            "details": "",
            "runtime_ms": 0
        }
        
    meta_path = problem_path / "meta.json"
    tb_path = problem_path / "testbench.v"
    
    if not meta_path.is_file():
        return None, None, None, 0.0, {
            "status": "ERROR",
            "message": f"Problem metadata file missing: {meta_path}",
            "details": "",
            "runtime_ms": 0
        }
        
    if not tb_path.is_file():
        return None, None, None, 0.0, {
            "status": "ERROR",
            "message": f"Problem testbench file missing: {tb_path}",
            "details": "",
            "runtime_ms": 0
        }
        
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            meta = json.load(f)
    except Exception as e:
        return None, None, None, 0.0, {
            "status": "ERROR",
            "message": f"Failed to parse meta.json: {str(e)}",
            "details": "",
            "runtime_ms": 0
        }
        
    time_limit_sec = float(meta.get("time_limit_sec", 5))
    return user_file, tb_path, meta, time_limit_sec, None


def _format_compile_error(compile_output: str, elapsed_ms: int) -> dict:
    lines = compile_output.strip().splitlines()
    trimmed_lines = lines[:20]
    if len(lines) > 20:
        trimmed_lines.append(f"... [trimmed remaining {len(lines) - 20} lines of compiler output]")
    trimmed_details = "\n".join(trimmed_lines)
    return {
        "status": "COMPILE_ERROR",
        "message": "Compilation failed.",
        "details": trimmed_details,
        "runtime_ms": elapsed_ms
    }


def _parse_sim_output(sim_output: str, elapsed_ms: int) -> dict:
    pass_line = None
    fail_line = None
    
    for line in sim_output.splitlines():
        s_line = line.strip()
        if s_line.startswith("PASS"):
            pass_line = s_line
            break
        elif s_line.startswith("FAIL:"):
            fail_line = s_line
            break
            
    if pass_line is not None:
        return {
            "status": "PASS",
            "message": pass_line,
            "details": sim_output,
            "runtime_ms": elapsed_ms
        }
    elif fail_line is not None:
        return {
            "status": "FAIL",
            "message": fail_line,
            "details": sim_output,
            "runtime_ms": elapsed_ms
        }
    else:
        return {
            "status": "ERROR",
            "message": "Neither PASS nor FAIL: indicator found in testbench output.",
            "details": sim_output if sim_output.strip() else "No output produced by simulator.",
            "runtime_ms": elapsed_ms
        }


def run_submission(problem_id: str, user_code_path: str, problems_dir: str = None) -> dict:
    """
    Grading function for Verilog code submissions.
    
    Args:
        problem_id (str): Identifier of the problem (e.g., 'mux2to1').
        user_code_path (str): Path to the user's Verilog file.
        problems_dir (str, optional): Base directory for problems. Defaults to 'problems' relative to workspace root.
        
    Returns:
        dict: Result containing status, message, details, and runtime_ms.
    """
    user_file, tb_path, meta, time_limit_sec, err = _load_problem(problem_id, user_code_path, problems_dir)
    if err:
        return err
        
    start_time = time.monotonic()
    
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_dir_path = pathlib.Path(temp_dir)
        temp_user_code = temp_dir_path / "solution.v"
        temp_tb_code = temp_dir_path / "testbench.v"
        sim_executable = temp_dir_path / "sim.vvp"
        
        shutil.copy(user_file, temp_user_code)
        shutil.copy(tb_path, temp_tb_code)
        
        iverilog_bin = _find_binary("iverilog")
        vvp_bin = _find_binary("vvp")
        
        # Step 1: Compile with iverilog
        compile_cmd = [iverilog_bin, "-o", str(sim_executable), str(temp_user_code), str(temp_tb_code)]
        
        try:
            compile_code, compile_output = _run_process_with_cap(
                cmd=compile_cmd,
                cwd=temp_dir_path,
                timeout_sec=time_limit_sec,
                max_bytes=10240
            )
        except subprocess.TimeoutExpired:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            return {
                "status": "TIMEOUT",
                "message": f"Compilation timed out after {time_limit_sec} seconds.",
                "details": f"Compilation exceeded time limit of {time_limit_sec}s.",
                "runtime_ms": elapsed_ms
            }
        except FileNotFoundError:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            return {
                "status": "ERROR",
                "message": "Icarus Verilog compiler (iverilog) not found in system PATH.",
                "details": "Ensure iverilog is installed and accessible in system PATH.",
                "runtime_ms": elapsed_ms
            }
        except Exception as e:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            return {
                "status": "ERROR",
                "message": f"Compilation process execution error: {str(e)}",
                "details": str(e),
                "runtime_ms": elapsed_ms
            }
            
        if compile_code != 0:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            return _format_compile_error(compile_output, elapsed_ms)
            
        # Step 2: Run simulation with vvp
        elapsed_compilation = time.monotonic() - start_time
        remaining_time = max(0.1, time_limit_sec - elapsed_compilation)
        
        run_cmd = [vvp_bin, str(sim_executable)]
        
        try:
            run_code, sim_output = _run_process_with_cap(
                cmd=run_cmd,
                cwd=temp_dir_path,
                timeout_sec=remaining_time,
                max_bytes=10240
            )
        except subprocess.TimeoutExpired:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            return {
                "status": "TIMEOUT",
                "message": f"Simulation timed out after {time_limit_sec} seconds.",
                "details": f"Simulation execution exceeded time limit of {time_limit_sec}s.",
                "runtime_ms": elapsed_ms
            }
        except FileNotFoundError:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            return {
                "status": "ERROR",
                "message": "Icarus Verilog simulator runtime (vvp) not found in system PATH.",
                "details": "Ensure vvp is installed and accessible in system PATH.",
                "runtime_ms": elapsed_ms
            }
        except Exception as e:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            return {
                "status": "ERROR",
                "message": f"Simulation execution error: {str(e)}",
                "details": str(e),
                "runtime_ms": elapsed_ms
            }
            
        elapsed_ms = int((time.monotonic() - start_time) * 1000)
        return _parse_sim_output(sim_output, elapsed_ms)

