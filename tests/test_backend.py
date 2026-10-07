import os
import pathlib
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from backend.database import get_db, sync_problems
from backend.models import Base, Problem, Submission
from backend.services.grading_service import grade_submission

# Create isolated in-memory SQLite database for testing backend logic cleanly
TEST_SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    TEST_SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

BASE_DIR = pathlib.Path(__file__).parent.parent
MUX_DIR = BASE_DIR / "problems" / "mux2to1"


@pytest.fixture(autouse=True)
def setup_test_database():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        sync_problems(db, problems_dir=str(BASE_DIR / "problems"))
    finally:
        db.close()
    yield
    Base.metadata.drop_all(bind=engine)


# 1. GET /
def test_get_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "VLSI Practice API"}


# 2. GET /api/health
def test_get_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


# 3. GET /api/problems
def test_get_problems():
    response = client.get("/api/problems")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    prob = next((p for p in data if p["id"] == "mux2to1"), None)
    assert prob is not None
    assert prob["title"] == "2-to-1 Multiplexer"
    assert prob["difficulty"] == "Easy"
    # Ensure reference solution or testbench are not present in summary
    assert "reference" not in prob
    assert "testbench" not in prob


# 4. GET /api/problems/mux2to1
def test_get_problem_detail():
    response = client.get("/api/problems/mux2to1")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "mux2to1"
    assert data["title"] == "2-to-1 Multiplexer"
    assert "description" in data
    assert "starter_code" in data


# 5. Unknown problem returns 404
def test_unknown_problem_404():
    response = client.get("/api/problems/non_existent_problem_xyz")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


# 6. Empty submission is rejected
def test_empty_submission_rejected():
    response = client.post("/api/problems/mux2to1/submit", json={"code": "   "})
    assert response.status_code == 400
    assert "cannot be empty" in response.json()["detail"].lower()


# 7. Valid MUX Verilog returns PASS
def test_valid_mux_pass():
    ref_code = (MUX_DIR / "reference.v").read_text(encoding="utf-8")
    response = client.post("/api/problems/mux2to1/submit", json={"code": ref_code})
    assert response.status_code == 201
    data = response.json()
    assert data["problem_id"] == "mux2to1"
    assert data["status"] == "PASS"
    assert "PASS" in data["message"]


# 8. Broken MUX Verilog returns FAIL
def test_broken_mux_fail():
    broken_code = (MUX_DIR / "broken" / "broken_1.v").read_text(encoding="utf-8")
    response = client.post("/api/problems/mux2to1/submit", json={"code": broken_code})
    assert response.status_code == 201
    data = response.json()
    assert data["problem_id"] == "mux2to1"
    assert data["status"] == "FAIL"
    assert "FAIL:" in data["message"]


# 9. Syntax error returns COMPILE_ERROR
def test_syntax_error_compile_error():
    syntax_error_code = "module mux2to1 ( input wire a, b, sel, output wire y ); assign y = ; endmodule"
    response = client.post("/api/problems/mux2to1/submit", json={"code": syntax_error_code})
    assert response.status_code == 201
    data = response.json()
    assert data["problem_id"] == "mux2to1"
    assert data["status"] == "COMPILE_ERROR"
    assert "Compilation failed" in data["message"]


# 10. Submission is stored in PostgreSQL / DB
def test_submission_stored_in_db():
    ref_code = (MUX_DIR / "reference.v").read_text(encoding="utf-8")
    response = client.post("/api/problems/mux2to1/submit", json={"code": ref_code})
    assert response.status_code == 201
    sub_id = response.json()["id"]

    db = TestingSessionLocal()
    try:
        stored = db.query(Submission).filter(Submission.id == sub_id).first()
        assert stored is not None
        assert stored.problem_id == "mux2to1"
        assert stored.status == "PASS"
    finally:
        db.close()


# 11. Stored submission can be retrieved
def test_get_stored_submission():
    ref_code = (MUX_DIR / "reference.v").read_text(encoding="utf-8")
    submit_res = client.post("/api/problems/mux2to1/submit", json={"code": ref_code})
    sub_id = submit_res.json()["id"]

    response = client.get(f"/api/submissions/{sub_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sub_id
    assert data["problem_id"] == "mux2to1"
    assert data["status"] == "PASS"


# 12. Reference solution is never returned
def test_reference_solution_not_returned():
    detail_res = client.get("/api/problems/mux2to1")
    assert detail_res.status_code == 200
    detail_data = detail_res.json()

    ref_code = (MUX_DIR / "reference.v").read_text(encoding="utf-8").strip()
    assert detail_data["starter_code"].strip() != ref_code
    assert "assign y = sel ? b : a;" not in detail_data["starter_code"]


# 13. Hidden testbench is never returned
def test_hidden_testbench_not_returned():
    detail_res = client.get("/api/problems/mux2to1")
    assert detail_res.status_code == 200
    detail_json = detail_res.text
    tb_code = (MUX_DIR / "testbench.v").read_text(encoding="utf-8")

    assert "$display" not in detail_json
    assert "testbench" not in detail_json.lower()


# 14. Submission size limit works
def test_submission_size_limit():
    large_code = "// Large submission\n" + "module test; endmodule\n" * 5000  # > 100 KB
    response = client.post("/api/problems/mux2to1/submit", json={"code": large_code})
    assert response.status_code == 400
    assert "exceeds maximum limit" in response.json()["detail"]


# 15. Database connection failure is handled safely
def test_db_connection_failure_handled():
    def broken_db_override():
        class BrokenSession:
            def query(self, *args, **kwargs):
                from sqlalchemy.exc import OperationalError
                raise OperationalError("Could not connect to database", params=None, orig=None)
        yield BrokenSession()

    app.dependency_overrides[get_db] = broken_db_override
    try:
        response = client.get("/api/problems")
        assert response.status_code == 503
        assert "Database connection unavailable" in response.json()["detail"]
    finally:
        app.dependency_overrides[get_db] = override_get_db
