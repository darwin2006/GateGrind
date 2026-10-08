import json
import logging
from pathlib import Path
from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError

from backend.config import settings
from backend.models import Base, Problem

logger = logging.getLogger("vlsi_backend.database")


def normalize_db_url(url: str) -> str:
    """
    Normalizes Postgres URLs to explicitly use psycopg2 driver if unspecified,
    and encodes unescaped '@' characters in passwords.
    """
    if not url:
        return url

    # Standardize scheme
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    elif url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://"):]

    # Handle unescaped '@' in passwords (e.g. user:pass@word@host)
    scheme_sep = "://"
    if scheme_sep in url:
        scheme, rest = url.split(scheme_sep, 1)
        if "@" in rest:
            last_at_idx = rest.rfind("@")
            user_info = rest[:last_at_idx]
            host_info = rest[last_at_idx + 1:]

            if ":" in user_info:
                username, password = user_info.split(":", 1)
                if "@" in password:
                    # Encode unescaped @ symbols in password
                    password = password.replace("@", "%40")
                user_info = f"{username}:{password}"
            url = f"{scheme}://{user_info}@{host_info}"

    return url


def get_safe_db_info(db_url: str = None) -> dict:
    """
    Parses a database URL and returns a safe summary dictionary
    WITHOUT exposing passwords or sensitive tokens.
    """
    raw_url = db_url or settings.database_url
    url_str = normalize_db_url(raw_url)
    try:
        url_obj = make_url(url_str)
        return {
            "driver": url_obj.drivername,
            "host": url_obj.host or "local_file",
            "port": url_obj.port or (5432 if "postgres" in url_obj.drivername else None),
            "database": url_obj.database or "default",
            "is_postgres": "postgres" in url_obj.drivername,
            "is_sqlite": "sqlite" in url_obj.drivername,
        }
    except Exception as e:
        return {
            "driver": "unknown",
            "host": "invalid_url",
            "port": None,
            "database": "unknown",
            "is_postgres": False,
            "is_sqlite": False,
            "error": str(e)
        }


def get_engine(db_url: str = None):
    raw_url = db_url or settings.database_url
    url = normalize_db_url(raw_url)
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


def verify_db_connection(db_url: str = None) -> tuple[bool, str]:
    """
    Safely tests database connectivity and returns a status string
    without exposing passwords or credentials.
    """
    info = get_safe_db_info(db_url)
    target_engine = get_engine(db_url) if db_url else engine
    try:
        with target_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        info_str = f"Dialect: {info['driver']}, Host: {info['host']}, Port: {info['port']}, Database: {info['database']}"
        return True, info_str
    except Exception as e:
        safe_err = str(e)
        url_str = db_url or settings.database_url
        if url_str and "@" in url_str:
            try:
                url_obj = make_url(url_str)
                if url_obj.password:
                    safe_err = safe_err.replace(url_obj.password, "*****")
            except Exception:
                pass
        return False, f"Connection failed ({safe_err})"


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


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    info = get_safe_db_info()
    print("=== VLSI Database Verification & Initialization ===")
    print(f"Target Database Type : {'PostgreSQL' if info['is_postgres'] else 'SQLite' if info['is_sqlite'] else info['driver']}")
    print(f"Target Host          : {info['host']}")
    print(f"Target Database Name : {info['database']}")

    print("\nTesting database connection...")
    success, msg = verify_db_connection()
    if not success:
        print(f"FAILED: {msg}")
        exit(1)

    print(f"SUCCESS: {msg}")
    print("\nInitializing schema tables and syncing problems...")
    if init_db():
        print("Database initialization and problem synchronization completed successfully.")
    else:
        print("Database initialization failed.")
        exit(1)


