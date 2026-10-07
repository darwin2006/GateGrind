import json
import logging
from pathlib import Path
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError

from backend.config import settings
from backend.models import Base, Problem

logger = logging.getLogger("vlsi_backend.database")


def get_engine(db_url: str = None):
    url = db_url or settings.database_url
    connect_args = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(url, connect_args=connect_args, pool_pre_ping=True)


engine = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def sync_problems(db: Session, problems_dir: str = None) -> None:
    p_dir = Path(problems_dir or settings.problems_dir)
    if not p_dir.is_dir():
        logger.warning(f"Problems directory not found at: {p_dir}")
        return

    for item in p_dir.iterdir():
        if not item.is_dir():
            continue

        meta_file = item / "meta.json"
        if not meta_file.is_file():
            continue

        try:
            with open(meta_file, "r", encoding="utf-8") as f:
                meta = json.load(f)

            prob_id = meta.get("id", item.name)
            title = meta.get("title", prob_id)
            difficulty = meta.get("difficulty", "Easy")

            spec_file = item / "spec.md"
            description = ""
            if spec_file.is_file():
                with open(spec_file, "r", encoding="utf-8") as f:
                    description = f.read()

            starter_file = item / "starter.v"
            starter_code = ""
            if starter_file.is_file():
                with open(starter_file, "r", encoding="utf-8") as f:
                    starter_code = f.read()

            existing = db.query(Problem).filter(Problem.id == prob_id).first()
            if existing:
                existing.title = title
                existing.description = description
                existing.difficulty = difficulty
                existing.starter_code = starter_code
            else:
                new_prob = Problem(
                    id=prob_id,
                    title=title,
                    description=description,
                    difficulty=difficulty,
                    starter_code=starter_code
                )
                db.add(new_prob)

            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to sync problem '{item.name}': {str(e)}")


def init_db(db_url: str = None) -> bool:
    target_engine = get_engine(db_url) if db_url else engine
    try:
        Base.metadata.create_all(bind=target_engine)
        with sessionmaker(autocommit=False, autoflush=False, bind=target_engine)() as db:
            sync_problems(db)
        logger.info("Database initialized and problems synchronized successfully.")
        return True
    except SQLAlchemyError as e:
        logger.error(f"Database connection/initialization error: {type(e).__name__} - {str(e)}")
        return False
