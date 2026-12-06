from datetime import datetime, timezone
from sqlalchemy import (JSON, Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index,
                        Integer, String, Text, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


def _now():
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class User(Base, TimestampMixin):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(120), default="")


class CandidateProfile(Base, TimestampMixin):
    __tablename__ = "candidate_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    # Approved, user-edited structured profile (education, experience, projects, goals...)
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    approved: Mapped[bool] = mapped_column(Boolean, default=False)
    resume_hash: Mapped[str] = mapped_column(String(64), default="")  # avoids re-sending same resume to LLM
    skills = relationship("CandidateSkill", cascade="all, delete-orphan")


class CandidateSkill(Base):
    __tablename__ = "candidate_skills"
    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("candidate_profiles.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(20), default="skill")  # skill | language
    __table_args__ = (UniqueConstraint("profile_id", "name"),)


class Startup(Base, TimestampMixin):
    __tablename__ = "startups"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    website: Mapped[str] = mapped_column(String(255), default="unknown")
    description: Mapped[str] = mapped_column(Text, default="unknown")
    industry: Mapped[str] = mapped_column(String(80), default="unknown", index=True)
    location: Mapped[str] = mapped_column(String(80), default="unknown", index=True)
    stage: Mapped[str] = mapped_column(String(40), default="unknown", index=True)
    funding_info: Mapped[str] = mapped_column(String(255), default="unknown")
    tech_stack: Mapped[list] = mapped_column(JSON, default=list)  # only if sourced
    source_url: Mapped[str] = mapped_column(String(500))
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    founders = relationship("Founder", back_populates="startup", cascade="all, delete-orphan")
    sources = relationship("StartupSource", cascade="all, delete-orphan")


class Founder(Base, TimestampMixin):
    __tablename__ = "founders"
    id: Mapped[int] = mapped_column(primary_key=True)
    startup_id: Mapped[int] = mapped_column(ForeignKey("startups.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    designation: Mapped[str] = mapped_column(String(80), default="Founder")
    linkedin_url: Mapped[str] = mapped_column(String(300), default="unknown")
    background: Mapped[str] = mapped_column(Text, default="unknown")
    public_email: Mapped[str] = mapped_column(String(255), default="unknown")
    # unknown | published (found on an official page) | syntax_ok | mx_ok | verified
    email_status: Mapped[str] = mapped_column(String(20), default="unknown")
    source_url: Mapped[str] = mapped_column(String(500))
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    startup = relationship("Startup", back_populates="founders")
    sources = relationship("FounderSource", cascade="all, delete-orphan")
    __table_args__ = (UniqueConstraint("startup_id", "name"),)


class StartupSource(Base):
    __tablename__ = "startup_sources"
    id: Mapped[int] = mapped_column(primary_key=True)
    startup_id: Mapped[int] = mapped_column(ForeignKey("startups.id", ondelete="CASCADE"), index=True)
    url: Mapped[str] = mapped_column(String(500))
    note: Mapped[str] = mapped_column(String(200), default="")


class FounderSource(Base):
    __tablename__ = "founder_sources"
    id: Mapped[int] = mapped_column(primary_key=True)
    founder_id: Mapped[int] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"), index=True)
    url: Mapped[str] = mapped_column(String(500))
    note: Mapped[str] = mapped_column(String(200), default="")


class SavedStartup(Base, TimestampMixin):
    __tablename__ = "saved_startups"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    startup_id: Mapped[int] = mapped_column(ForeignKey("startups.id", ondelete="CASCADE"))
    __table_args__ = (UniqueConstraint("user_id", "startup_id"),)


class MatchResult(Base, TimestampMixin):
    __tablename__ = "match_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    founder_id: Mapped[int] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"))
    score: Mapped[float] = mapped_column(Float)
    factors: Mapped[list] = mapped_column(JSON, default=list)
    explanation: Mapped[str] = mapped_column(Text, default="")
    __table_args__ = (UniqueConstraint("user_id", "founder_id"),
                      CheckConstraint("score >= 0 AND score <= 100"))


class EmailDraft(Base, TimestampMixin):
    __tablename__ = "email_drafts"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    founder_id: Mapped[int] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"))
    subject: Mapped[str] = mapped_column(String(200), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    generated_by: Mapped[str] = mapped_column(String(20), default="template")  # ollama|groq|template
    status: Mapped[str] = mapped_column(String(20), default="drafted", index=True)
    # drafted | test_sent | contacted | replied | archived  (contacted/replied are MANUAL)


class OutreachEvent(Base):
    __tablename__ = "outreach_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    draft_id: Mapped[int] = mapped_column(ForeignKey("email_drafts.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(30))
    detail: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


Index("ix_match_user_score", MatchResult.user_id, MatchResult.score)
