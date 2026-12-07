"""Registra hashes de refresh já utilizados para detecção de reuso.

Revision ID: 0002
Revises: 0001
"""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "consumed_refresh_token",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("session.id"), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_consumed_refresh_token_session_id", "consumed_refresh_token", ["session_id"])


def downgrade() -> None:
    op.drop_index("ix_consumed_refresh_token_session_id", table_name="consumed_refresh_token")
    op.drop_table("consumed_refresh_token")
