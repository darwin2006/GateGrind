from contextlib import asynccontextmanager
from typing import List, Union
from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from backend.config import settings
from backend.database import get_db, init_db, sync_problems
from backend.models import Problem, Submission
from backend.schemas import (
    RootResponse,
    HealthResponse,
    ProblemSummary,
    ProblemDetail,
    SubmissionCreate,
    SubmissionResponse,
)
from backend.services.grading_service import grade_submission


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Synchronize database tables and problem records on startup
    init_db()
    yield


app = FastAPI(
    title="VLSI Practice Platform API",
    description="FastAPI backend for grading Verilog HDL code submissions against problem testbenches.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    openapi_url="/openapi.json"
)

# Configurable CORS origins via FRONTEND_ORIGINS environment variable
origins = [o.strip() for o in settings.frontend_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", summary="Root Endpoint")
def get_root(request: Request):
    """
    Returns basic service status for API requests or serves index.html for browser navigation.
    """
    accept = request.headers.get("accept", "")
    if "text/html" in accept:
        return FileResponse("frontend/index.html")
    return {
        "status": "ok",
        "service": "VLSI Practice API"
    }


@app.get("/api/health", response_model=HealthResponse, summary="Health Check")
def get_health(db: Session = Depends(get_db)):
    """
    Verifies overall API health status and database connectivity without executing Verilog grading.
    """
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connectivity health check failed."
        )
    return {
        "status": "healthy"
    }


@app.get(
    "/api/problems",
    response_model=List[ProblemSummary],
    summary="List Public Problems"
)
def list_problems(db: Session = Depends(get_db)):
    """
    Retrieves all available public problems from the database.
    """
    try:
        problems = db.query(Problem).all()
        return problems
    except SQLAlchemyError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection unavailable."
        )


@app.get(
    "/api/problems/{problem_id}",
    response_model=ProblemDetail,
    summary="Get Problem Detail"
)
def get_problem_detail(problem_id: str, db: Session = Depends(get_db)):
    """
    Retrieves detailed problem information including starter code, excluding reference solution and testbench.
    """
    try:
        problem = db.query(Problem).filter(Problem.id == problem_id).first()
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection unavailable."
        )

    if not problem:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Problem '{problem_id}' not found."
        )

    return problem


@app.post(
    "/api/problems/{problem_id}/submit",
    response_model=SubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit Verilog Code Solution"
)
def submit_solution(
    problem_id: str,
    payload: SubmissionCreate,
    db: Session = Depends(get_db)
):
    """
    Validates and grades a Verilog code submission, saving the result to PostgreSQL.
    """
    # Grade the submission using the grading service
    grade_result = grade_submission(problem_id=problem_id, code=payload.code)

    # Store submission and result in database
    submission = Submission(
        problem_id=problem_id,
        code=payload.code,
        status=grade_result["status"],
        message=grade_result.get("message"),
        details=grade_result.get("details"),
    )

    try:
        db.add(submission)
        db.commit()
        db.refresh(submission)
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Failed to save submission to database."
        )

    return submission


@app.get(
    "/api/submissions/{submission_id}",
    response_model=SubmissionResponse,
    summary="Get Submission Result"
)
def get_submission(submission_id: str, db: Session = Depends(get_db)):
    """
    Retrieves the stored grading result for a submission by ID.
    """
    try:
        submission = db.query(Submission).filter(Submission.id == submission_id).first()
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection unavailable."
        )

    if not submission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Submission '{submission_id}' not found."
        )

    return submission


# Mount static frontend directory to serve plain HTML, CSS, and JS assets from single FastAPI server
app.mount("/", StaticFiles(directory="frontend", html=True), name="static")

