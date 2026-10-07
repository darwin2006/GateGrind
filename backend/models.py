import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, ForeignKey
from sqlalchemy.orm import DeclarativeBase, mapped_column, relationship


class Base(DeclarativeBase):
    pass


def utc_now():
    return datetime.now(timezone.utc)


class Problem(Base):
    __tablename__ = "problems"

    id = mapped_column(String(64), primary_key=True, index=True)
    title = mapped_column(String(255), nullable=False)
    description = mapped_column(Text, nullable=False)
    difficulty = mapped_column(String(32), nullable=False)
    starter_code = mapped_column(Text, nullable=False)
    created_at = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    submissions = relationship("Submission", back_populates="problem", cascade="all, delete-orphan")


class Submission(Base):
    __tablename__ = "submissions"

    id = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    problem_id = mapped_column(String(64), ForeignKey("problems.id"), nullable=False, index=True)
    code = mapped_column(Text, nullable=False)
    status = mapped_column(String(32), nullable=False)
    message = mapped_column(Text, nullable=True)
    details = mapped_column(Text, nullable=True)
    submitted_at = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    problem = relationship("Problem", back_populates="submissions")
