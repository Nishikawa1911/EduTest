"""Аватар, AI генерация метадеректері, генерация тапсырмалары

- questions: source_page, topic, bloom_level, key_terms
- tests: topic
- user_answers: similarity (ашық сұрақ мағыналық сәйкестігі 0–1)
- generation_jobs: нақты прогресті сақтайтын кесте
- users.avatar_url / interface_lang бұрыннан бар (001), қажет болса қосылады

Миграция идемпотентті: database/schema.sql арқылы құрылған базада да қателіксіз өтеді.

Revision ID: 002_features
Revises: 001_initial_schema
Create Date: 2026-12-09
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "002_features"
down_revision: Union[str, None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(table: str, column: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return any(c["name"] == column for c in insp.get_columns(table))


def _add_column(table: str, column: sa.Column) -> None:
    if not _has_column(table, column.name):
        op.add_column(table, column)


def upgrade() -> None:
    _add_column("users", sa.Column("avatar_url", sa.String(length=255), nullable=True))
    _add_column("users", sa.Column("interface_lang", sa.String(length=10), nullable=False, server_default="kk"))

    _add_column("tests", sa.Column("topic", sa.String(length=200), nullable=True, server_default=""))

    _add_column("questions", sa.Column("source_page", sa.String(length=40), nullable=True, server_default=""))
    _add_column("questions", sa.Column("topic", sa.String(length=200), nullable=True, server_default=""))
    _add_column("questions", sa.Column("bloom_level", sa.String(length=20), nullable=True, server_default=""))
    _add_column("questions", sa.Column("key_terms", sa.Text(), nullable=True, server_default=""))

    _add_column("user_answers", sa.Column("similarity", sa.Numeric(4, 3), nullable=True))

    insp = sa.inspect(op.get_bind())
    if not insp.has_table("generation_jobs"):
        op.create_table(
            "generation_jobs",
            sa.Column("job_id", sa.String(length=36), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="queued"),
            sa.Column("stage", sa.SmallInteger(), nullable=False, server_default="1"),
            sa.Column("progress", sa.SmallInteger(), nullable=False, server_default="0"),
            sa.Column("test_id", sa.Integer(), sa.ForeignKey("tests.test_id", ondelete="SET NULL"), nullable=True),
            sa.Column("error_code", sa.String(length=50), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("warning_code", sa.String(length=50), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        )
        op.create_index("idx_generation_jobs_user_id", "generation_jobs", ["user_id"])


def downgrade() -> None:
    op.drop_table("generation_jobs")
    op.drop_column("user_answers", "similarity")
    op.drop_column("questions", "key_terms")
    op.drop_column("questions", "bloom_level")
    op.drop_column("questions", "topic")
    op.drop_column("questions", "source_page")
    op.drop_column("tests", "topic")
