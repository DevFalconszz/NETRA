"""Trilha de execução de ações em equipamentos.

Revision ID: 0005
Revises: 0004
"""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "action_execution",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("actor_id", sa.String(36), sa.ForeignKey("user.id")),
        sa.Column("action_id", sa.String(64), nullable=False),
        sa.Column("target_id", sa.String(64)),
        sa.Column("target_label", sa.String(160), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("detail", sa.String(240)),
        sa.Column("idempotency_key", sa.String(64), nullable=False, unique=True),
        sa.Column("trace_id", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_action_execution_target_time", "action_execution", ["action_id", "target_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_action_execution_target_time", table_name="action_execution")
    op.drop_table("action_execution")
