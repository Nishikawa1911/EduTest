"""Initial 8-table schema for AI Quiz Generator (EduTest)

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-12-08
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _create_if_missing(name: str, *columns) -> None:
    """Docker-та database/schema.sql бұрын кестелерді құрған болса, қайта құруға әрекет жасамайды."""
    if not sa.inspect(op.get_bind()).has_table(name):
        op.create_table(name, *columns)


def upgrade() -> None:
    _create_if_missing(
        "users",
        sa.Column("user_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("full_name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=120), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="student"),
        sa.Column("avatar_url", sa.String(length=255), nullable=True),
        sa.Column("interface_lang", sa.String(length=10), nullable=False, server_default="kk"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    _create_if_missing(
        "materials",
        sa.Column("material_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("file_type", sa.String(length=10), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("storage_path", sa.String(length=255), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("uploaded_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    _create_if_missing(
        "tests",
        sa.Column("test_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("material_id", sa.Integer(), sa.ForeignKey("materials.material_id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("difficulty", sa.String(length=10), nullable=False, server_default="medium"),
        sa.Column("language", sa.String(length=5), nullable=False, server_default="kk"),
        sa.Column("question_count", sa.SmallInteger(), nullable=False, server_default="0"),
        sa.Column("time_limit_min", sa.SmallInteger(), nullable=False, server_default="15"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    _create_if_missing(
        "questions",
        sa.Column("question_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("test_id", sa.Integer(), sa.ForeignKey("tests.test_id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("question_type", sa.String(length=20), nullable=False, server_default="single"),
        sa.Column("order_no", sa.SmallInteger(), nullable=False, server_default="1"),
        sa.Column("points", sa.SmallInteger(), nullable=False, server_default="1"),
        sa.Column("source_fragment", sa.Text(), nullable=True, server_default=""),
        sa.Column("explanation", sa.Text(), nullable=True, server_default=""),
    )

    _create_if_missing(
        "answers",
        sa.Column("answer_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.question_id", ondelete="CASCADE"), nullable=False),
        sa.Column("answer_text", sa.Text(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )

    _create_if_missing(
        "test_results",
        sa.Column("result_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("test_id", sa.Integer(), sa.ForeignKey("tests.test_id", ondelete="CASCADE"), nullable=False),
        sa.Column("score", sa.SmallInteger(), nullable=False, server_default="0"),
        sa.Column("max_score", sa.SmallInteger(), nullable=False, server_default="0"),
        sa.Column("percent", sa.Numeric(5, 2), nullable=False, server_default="0"),
        sa.Column("duration_sec", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ai_recommendation", sa.Text(), nullable=True, server_default=""),
        sa.Column("finished_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    _create_if_missing(
        "user_answers",
        sa.Column("user_answer_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("result_id", sa.Integer(), sa.ForeignKey("test_results.result_id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.question_id", ondelete="CASCADE"), nullable=False),
        sa.Column("answer_id", sa.Integer(), sa.ForeignKey("answers.answer_id", ondelete="SET NULL"), nullable=True),
        sa.Column("open_text", sa.Text(), nullable=True),
        sa.Column("is_correct", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("earned_points", sa.SmallInteger(), nullable=False, server_default="0"),
    )

    _create_if_missing(
        "history",
        sa.Column("history_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(length=50), nullable=False),
        sa.Column("details", sa.Text(), nullable=True, server_default=""),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("history")
    op.drop_table("user_answers")
    op.drop_table("test_results")
    op.drop_table("answers")
    op.drop_table("questions")
    op.drop_table("tests")
    op.drop_table("materials")
    op.drop_table("users")
