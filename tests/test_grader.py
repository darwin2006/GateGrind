"""
Unit tests for the VLSI Grader platform using pytest.
"""

import json
import pathlib
import subprocess
import sys
import tempfile
import pytest
from grader.grader import run_submission


BASE_DIR = pathlib.Path(__file__).parent.parent
MUX_DIR = BASE_DIR / "problems" / "mux2to1"


def test_reference_solution():
    ref_path = MUX_DIR / "reference.v"
    result = run_submission(problem_id="mux2to1", user_code_path=str(ref_path))
    
    assert result["status"] == "PASS"
    assert result["message"].startswith("PASS")
    assert result["runtime_ms"] >= 0
    assert "All 8 test cases passed" in result["details"]


@pytest.mark.parametrize("broken_file", ["broken_1.v", "broken_2.v", "broken_3.v"])
def test_broken_solutions(broken_file):
    broken_path = MUX_DIR / "broken" / broken_file
    result = run_submission(problem_id="mux2to1", user_code_path=str(broken_path))
    
    assert result["status"] == "FAIL"
    assert result["message"].startswith("FAIL:")
    assert "Mismatch at" in result["message"]


def test_syntax_error():
    with tempfile.NamedTemporaryFile(suffix=".v", mode="w", delete=False) as tmp:
        tmp.write("module mux2to1 ( input wire a, b, sel, output wire y );\n")
        tmp.write("    assign y = ;\n")  # Syntax error
        tmp.write("endmodule\n")
        tmp_path = tmp.name

    try:
        result = run_submission(problem_id="mux2to1", user_code_path=tmp_path)
        assert result["status"] == "COMPILE_ERROR"
        assert result["message"] == "Compilation failed."
        details_lines = result["details"].splitlines()
        assert len(details_lines) <= 21  # 20 lines max + optional truncation line
    finally:
        pathlib.Path(tmp_path).unlink(missing_ok=True)


def test_timeout():
    # Create a temporary problem with a 1-second time limit for fast testing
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
            result = run_submission(
                problem_id="timeout_prob",
                user_code_path=tmp_code_path,
                problems_dir=tmp_problems_dir
            )
            assert result["status"] == "TIMEOUT"
            assert "timed out" in result["message"].lower()
        finally:
            pathlib.Path(tmp_code_path).unlink(missing_ok=True)


def test_missing_pass_fail_indicator():
    with tempfile.TemporaryDirectory() as tmp_problems_dir:
        tmp_prob = pathlib.Path(tmp_problems_dir) / "no_indicator_prob"
        tmp_prob.mkdir(parents=True)
        
        meta = {
            "id": "no_indicator_prob",
            "title": "No Indicator Test",
            "difficulty": "Easy",
            "top_module": "mux2to1",
            "time_limit_sec": 5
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
                $display("Hello world with no PASS or FAIL label");
                $finish;
            end
        endmodule
        """
        with open(tmp_prob / "testbench.v", "w", encoding="utf-8") as f:
            f.write(tb_code)

        ref_path = MUX_DIR / "reference.v"
        result = run_submission(
            problem_id="no_indicator_prob",
            user_code_path=str(ref_path),
            problems_dir=tmp_problems_dir
        )
        assert result["status"] == "ERROR"
        assert "Neither PASS nor FAIL:" in result["message"]


def test_cli():
    ref_path = MUX_DIR / "reference.v"
    cmd = [sys.executable, "-m", "grader.cli", "grade", "--problem", "mux2to1", "--file", str(ref_path)]
    proc = subprocess.run(cmd, cwd=str(BASE_DIR), capture_output=True, text=True)
    
    assert proc.returncode == 0
    assert "Status:     PASS" in proc.stdout
    assert "GRADER RESULT: mux2to1" in proc.stdout
