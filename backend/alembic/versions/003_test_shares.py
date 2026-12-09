"""Тесттермен бөлісу: test_shares кестесі

Иесі тестті басқа пайдаланушыларға (email арқылы) ашады; олар тестті тапсыра алады.
Миграция идемпотентті.

Revision ID: 003_test_shares
Revises: 002_features
Create Date: 2026-12-09
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "003_test_shares"
down_revision: Union[str, None] = "002_features"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if insp.has_table("test_shares"):
        return
    op.create_table(
        "test_shares",
        sa.Column("share_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("test_id", sa.Integer(), sa.ForeignKey("tests.test_id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("shared_by", sa.Integer(), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("test_id", "user_id", name="uq_test_shares_test_user"),
    )
    op.create_index("ix_test_shares_test_id", "test_shares", ["test_id"])
    op.create_index("ix_test_shares_user_id", "test_shares", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_test_shares_user_id", table_name="test_shares")
    op.drop_index("ix_test_shares_test_id", table_name="test_shares")
    op.drop_table("test_shares")
