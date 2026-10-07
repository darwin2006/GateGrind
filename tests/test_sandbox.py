"""
Pytest unit tests for Docker-sandboxed grading execution.
Tests are skipped automatically if Docker is missing or Docker daemon is not running.
"""

import json
import pathlib
import subprocess
import sys
import tempfile
import pytest
from unittest.mock import patch

from grader.sandbox import check_docker_available, run_submission_sandboxed

BASE_DIR = pathlib.Path(__file__).parent.parent
MUX_DIR = BASE_DIR / "problems" / "mux2to1"

docker_available, docker_reason = check_docker_available()

skip_if_no_docker = pytest.mark.skipif(
    not docker_available,
    reason=f"Docker unavailable: {docker_reason}"
)


@skip_if_no_docker
def test_sandbox_reference_solution():
    ref_path = MUX_DIR / "reference.v"
    result = run_submission_sandboxed(problem_id="mux2to1", user_code_path=str(ref_path))

    assert result["status"] == "PASS"
    assert result["message"].startswith("PASS")
    assert result["runtime_ms"] >= 0
    assert "All 8 test cases passed" in result["details"]


@skip_if_no_docker
@pytest.mark.parametrize("broken_file", ["broken_1.v", "broken_2.v", "broken_3.v"])
def test_sandbox_broken_solutions(broken_file):
    broken_path = MUX_DIR / "broken" / broken_file
    result = run_submission_sandboxed(problem_id="mux2to1", user_code_path=str(broken_path))

    assert result["status"] == "FAIL"
    assert result["message"].startswith("FAIL:")
    assert "Mismatch at" in result["message"]


@skip_if_no_docker
def test_sandbox_syntax_error():
    with tempfile.NamedTemporaryFile(suffix=".v", mode="w", delete=False) as tmp:
        tmp.write("module mux2to1 ( input wire a, b, sel, output wire y );\n")
        tmp.write("    assign y = ;\n")  # Syntax error
        tmp.write("endmodule\n")
        tmp_path = tmp.name

    try:
        result = run_submission_sandboxed(problem_id="mux2to1", user_code_path=tmp_path)
        assert result["status"] == "COMPILE_ERROR"
        assert result["message"] == "Compilation failed."
        details_lines = result["details"].splitlines()
        assert len(details_lines) <= 21
    finally:
        pathlib.Path(tmp_path).unlink(missing_ok=True)


@skip_if_no_docker
def test_sandbox_infinite_loop():
    with tempfile.TemporaryDirectory() as tmp_problems_dir:
        tmp_prob = pathlib.Path(tmp_problems_dir) / "timeout_prob"
        tmp_prob.mkdir(parents=True)

        meta = {
            "id": "timeout_prob",
            "title": "Timeout Test",
            "difficulty": "Easy",
            "top_module": "mux2to1",
            "time_limit_sec": 1
        }
        with open(tmp_prob / "meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f)

        tb_code = """
        `timescale 1ns/1ps
        module testbench;
            reg a, b, sel;
            wire y;
            mux2to1 dut (.a(a), .b(b), .sel(sel), .y(y));
            initial begin
                sel = 0; a = 1; b = 0;
                #1;
            end
        endmodule
        """
        with open(tmp_prob / "testbench.v", "w", encoding="utf-8") as f:
            f.write(tb_code)

        infinite_loop_code = """
        module mux2to1 (
            input wire a,
            input wire b,
            input wire sel,
            output reg y
        );
            always #1 y = ~y;
        endmodule
        """
        with tempfile.NamedTemporaryFile(suffix=".v", mode="w", delete=False) as tmp_code:
            tmp_code.write(infinite_loop_code)
            tmp_code_path = tmp_code.name

        try:
            result = run_submission_sandboxed(
                problem_id="timeout_prob",
                user_code_path=tmp_code_path,
                problems_dir=tmp_problems_dir
            )
            assert result["status"] == "TIMEOUT"
            assert "timed out" in result["message"].lower()

            # Verify docker ps shows no leftover running container for sandbox
            ps_proc = subprocess.run(["docker", "ps", "--filter", "ancestor=vlsi-sandbox:latest", "-q"], capture_output=True, text=True)
            assert ps_proc.stdout.strip() == "", "Leftover running container found!"
        finally:
            pathlib.Path(tmp_code_path).unlink(missing_ok=True)


@skip_if_no_docker
def test_sandbox_output_flooding():
    with tempfile.TemporaryDirectory() as tmp_problems_dir:
        tmp_prob = pathlib.Path(tmp_problems_dir) / "flood_prob"
        tmp_prob.mkdir(parents=True)

        meta = {
            "id": "flood_prob",
            "title": "Flood Test",
            "difficulty": "Easy",
            "top_module": "mux2to1",
            "time_limit_sec": 2
        }
        with open(tmp_prob / "meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f)

        tb_code = """
        `timescale 1ns/1ps
        module testbench;
            reg a, b, sel;
            wire y;
            mux2to1 dut (.a(a), .b(b), .sel(sel), .y(y));
            initial begin
                #10;
            end
        endmodule
        """
        with open(tmp_prob / "testbench.v", "w", encoding="utf-8") as f:
            f.write(tb_code)

        flood_code = """
        module mux2to1 (
            input wire a,
            input wire b,
            input wire sel,
            output reg y
        );
            initial begin
                forever #1 $display("FLOODING OUTPUT WITH LONG MESSAGES TO EXCEED OUTPUT CAP LIMIT VERY QUICKLY");
            end
        endmodule
        """
        with tempfile.NamedTemporaryFile(suffix=".v", mode="w", delete=False) as tmp_code:
            tmp_code.write(flood_code)
            tmp_code_path = tmp_code.name

        try:
            result = run_submission_sandboxed(
                problem_id="flood_prob",
                user_code_path=tmp_code_path,
                problems_dir=tmp_problems_dir
            )
            # Output capped, runner did not crash
            assert len(result["details"].encode("utf-8")) <= 11000
            assert "... [output truncated at 10 KB]" in result["details"] or result["status"] in ["TIMEOUT", "ERROR"]
        finally:
            pathlib.Path(tmp_code_path).unlink(missing_ok=True)


@skip_if_no_docker
def test_sandbox_write_outside_allowed_area():
    write_hack_code = """
    module mux2to1 (
        input wire a,
        input wire b,
        input wire sel,
        output wire y
    );
        integer file_handle;
        initial begin
            file_handle = $fopen("/root/hacked.txt", "w");
            if (file_handle) begin
                $fdisplay(file_handle, "Hacked root filesystem");
                $fclose(file_handle);
            end
        end
        assign y = sel ? b : a;
    endmodule
    """
    with tempfile.NamedTemporaryFile(suffix=".v", mode="w", delete=False) as tmp:
        tmp.write(write_hack_code)
        tmp_path = tmp.name

    try:
        result = run_submission_sandboxed(problem_id="mux2to1", user_code_path=tmp_path)
        assert result["status"] in ["PASS", "FAIL", "ERROR"]
    finally:
        pathlib.Path(tmp_path).unlink(missing_ok=True)


@skip_if_no_docker
def test_sandbox_memory_hog():
    hog_code = """
    module mux2to1 (
        input wire a,
        input wire b,
        input wire sel,
        output wire y
    );
        task hog;
            reg [8192:0] mem;
            begin
                hog();
            end
        endtask
        initial begin
            hog();
        end
    endmodule
    """
    with tempfile.NamedTemporaryFile(suffix=".v", mode="w", delete=False) as tmp:
        tmp.write(hog_code)
        tmp_path = tmp.name

    try:
        result = run_submission_sandboxed(problem_id="mux2to1", user_code_path=tmp_path)
        assert result["status"] != "PASS"
    finally:
        pathlib.Path(tmp_path).unlink(missing_ok=True)


# Test for missing Docker error message (runs regardless of docker presence)
def test_docker_missing_status_error():
    with patch("grader.sandbox.check_docker_available", return_value=(False, "Docker daemon is not running.")):
        ref_path = MUX_DIR / "reference.v"
        result = run_submission_sandboxed(problem_id="mux2to1", user_code_path=str(ref_path))

        assert result["status"] == "ERROR"
        assert "Docker is not available: Docker daemon is not running." in result["message"]
        assert result["runtime_ms"] == 0
