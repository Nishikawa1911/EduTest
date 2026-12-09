from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    SmallInteger,
    String,
    Text,
    Boolean,
    Numeric,
    DateTime,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, autoincrement=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="student")  # student / teacher / admin
    avatar_url = Column(String(255), nullable=True)
    interface_lang = Column(String(10), nullable=False, default="kk")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    materials = relationship("Material", back_populates="user", cascade="all, delete-orphan")
    tests = relationship("Test", back_populates="user", cascade="all, delete-orphan")
    test_results = relationship("TestResult", back_populates="user", cascade="all, delete-orphan")
    history_items = relationship("History", back_populates="user", cascade="all, delete-orphan")


class Material(Base):
    __tablename__ = "materials"

    material_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(10), nullable=False)  # PDF, DOCX, PPTX, TXT
    file_size = Column(Integer, nullable=False)
    storage_path = Column(String(255), nullable=False)
    extracted_text = Column(Text, nullable=False, default="")
    uploaded_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    user = relationship("User", back_populates="materials")
    tests = relationship("Test", back_populates="material")


class Test(Base):
    __tablename__ = "tests"

    test_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    material_id = Column(Integer, ForeignKey("materials.material_id", ondelete="SET NULL"), nullable=True)
    title = Column(String(200), nullable=False)
    difficulty = Column(String(10), nullable=False, default="medium")  # easy / medium / hard
    language = Column(String(5), nullable=False, default="kk")  # kk / ru / en
    question_count = Column(SmallInteger, nullable=False, default=0)
    time_limit_min = Column(SmallInteger, nullable=False, default=15)
    topic = Column(String(200), nullable=True, default="")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    user = relationship("User", back_populates="tests")
    material = relationship("Material", back_populates="tests")
    questions = relationship(
        "Question",
        back_populates="test",
        cascade="all, delete-orphan",
        order_by="Question.order_no",
    )
    test_results = relationship("TestResult", back_populates="test", cascade="all, delete-orphan")
    shares = relationship("TestShare", back_populates="test", cascade="all, delete-orphan",
                          foreign_keys="TestShare.test_id")


class Question(Base):
    __tablename__ = "questions"

    question_id = Column(Integer, primary_key=True, autoincrement=True)
    test_id = Column(Integer, ForeignKey("tests.test_id", ondelete="CASCADE"), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    question_type = Column(String(20), nullable=False, default="single")  # single / multiple / true_false / open
    order_no = Column(SmallInteger, nullable=False, default=1)
    points = Column(SmallInteger, nullable=False, default=1)
    source_fragment = Column(Text, nullable=True, default="")
    source_page = Column(String(40), nullable=True, default="")  # «Бет 3» / «Слайд 2»
    topic = Column(String(200), nullable=True, default="")
    bloom_level = Column(String(20), nullable=True, default="")  # remember / understand / apply / analyze
    key_terms = Column(Text, nullable=True, default="")  # JSON тізімі (ашық сұрақтар үшін)
    explanation = Column(Text, nullable=True, default="")

    test = relationship("Test", back_populates="questions")
    answers = relationship(
        "Answer",
        back_populates="question",
        cascade="all, delete-orphan",
        order_by="Answer.answer_id",
    )
    user_answers = relationship("UserAnswer", back_populates="question", cascade="all, delete-orphan")


class Answer(Base):
    __tablename__ = "answers"

    answer_id = Column(Integer, primary_key=True, autoincrement=True)
    question_id = Column(Integer, ForeignKey("questions.question_id", ondelete="CASCADE"), nullable=False, index=True)
    answer_text = Column(Text, nullable=False)
    is_correct = Column(Boolean, nullable=False, default=False)

    question = relationship("Question", back_populates="answers")


class TestResult(Base):
    __tablename__ = "test_results"

    result_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    test_id = Column(Integer, ForeignKey("tests.test_id", ondelete="CASCADE"), nullable=False, index=True)
    score = Column(SmallInteger, nullable=False, default=0)
    max_score = Column(SmallInteger, nullable=False, default=0)
    percent = Column(Numeric(5, 2), nullable=False, default=0)
    duration_sec = Column(Integer, nullable=False, default=0)
    ai_recommendation = Column(Text, nullable=True, default="")
    finished_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    user = relationship("User", back_populates="test_results")
    test = relationship("Test", back_populates="test_results")
    user_answers = relationship("UserAnswer", back_populates="result", cascade="all, delete-orphan")


class UserAnswer(Base):
    __tablename__ = "user_answers"

    user_answer_id = Column(Integer, primary_key=True, autoincrement=True)
    result_id = Column(Integer, ForeignKey("test_results.result_id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.question_id", ondelete="CASCADE"), nullable=False)
    answer_id = Column(Integer, ForeignKey("answers.answer_id", ondelete="SET NULL"), nullable=True)
    open_text = Column(Text, nullable=True)
    is_correct = Column(Boolean, nullable=False, default=False)
    earned_points = Column(SmallInteger, nullable=False, default=0)
    similarity = Column(Numeric(4, 3), nullable=True)  # ашық сұрақ: мағыналық сәйкестік 0–1

    result = relationship("TestResult", back_populates="user_answers")
    question = relationship("Question", back_populates="user_answers")
    answer = relationship("Answer")


class History(Base):
    __tablename__ = "history"

    history_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    action = Column(String(50), nullable=False)
    details = Column(Text, nullable=True, default="")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    user = relationship("User", back_populates="history_items")


class GenerationJob(Base):
    """AI генерация тапсырмасының нақты прогресі (polling арқылы оқылады)."""

    __tablename__ = "generation_jobs"

    job_id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="queued")  # queued / running / done / failed
    stage = Column(SmallInteger, nullable=False, default=1)  # 1..5
    progress = Column(SmallInteger, nullable=False, default=0)  # 0..100
    test_id = Column(Integer, ForeignKey("tests.test_id", ondelete="SET NULL"), nullable=True)
    error_code = Column(String(50), nullable=True)
    error_message = Column(Text, nullable=True)
    warning_code = Column(String(50), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class TestShare(Base):
    """Тестке берілген қолжетімділік: иесі басқа пайдаланушыға тестті тапсыруға рұқсат береді."""

    __tablename__ = "test_shares"
    __table_args__ = (UniqueConstraint("test_id", "user_id", name="uq_test_shares_test_user"),)

    share_id = Column(Integer, primary_key=True, autoincrement=True)
    test_id = Column(Integer, ForeignKey("tests.test_id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    shared_by = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    test = relationship("Test", back_populates="shares", foreign_keys=[test_id])
    user = relationship("User", foreign_keys=[user_id])
    sharer = relationship("User", foreign_keys=[shared_by])
