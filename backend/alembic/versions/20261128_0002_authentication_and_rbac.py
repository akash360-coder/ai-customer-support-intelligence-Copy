"""Add authentication fields and RBAC relationships.

Revision ID: 20261128_0002
Revises: 20261128_0001
Create Date: 2026-11-28

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261128_0002"
down_revision: Union[str, Sequence[str], None] = "20261128_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("UPDATE users SET role = 'SUPPORT_AGENT' WHERE role = 'AGENT'")
    op.execute("UPDATE users SET role = 'TEAM_LEAD' WHERE role = 'SUPERVISOR'")

    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("password_hash", sa.String(length=255), nullable=True))
        batch_op.add_column(
            sa.Column("support_team_id", postgresql.UUID(as_uuid=True), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_users_support_team_id",
            "support_teams",
            ["support_team_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index(
            "ix_users_support_team_id",
            ["support_team_id"],
        )

    with op.batch_alter_table("tickets") as batch_op:
        batch_op.add_column(
            sa.Column("assigned_user_id", postgresql.UUID(as_uuid=True), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_tickets_assigned_user_id",
            "users",
            ["assigned_user_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index(
            "ix_tickets_assigned_user_id",
            ["assigned_user_id"],
        )

    with op.batch_alter_table("audit_logs") as batch_op:
        batch_op.alter_column("ticket_id", existing_type=postgresql.UUID(as_uuid=True), nullable=True)
        batch_op.add_column(
            sa.Column("entity_type", sa.String(length=50), server_default="ticket", nullable=False)
        )
        batch_op.add_column(
            sa.Column("entity_id", postgresql.UUID(as_uuid=True), nullable=True)
        )


def downgrade() -> None:
    with op.batch_alter_table("audit_logs") as batch_op:
        batch_op.drop_column("entity_id")
        batch_op.drop_column("entity_type")
        batch_op.alter_column(
            "ticket_id",
            existing_type=postgresql.UUID(as_uuid=True),
            nullable=False,
        )

    with op.batch_alter_table("tickets") as batch_op:
        batch_op.drop_index("ix_tickets_assigned_user_id")
        batch_op.drop_constraint("fk_tickets_assigned_user_id", type_="foreignkey")
        batch_op.drop_column("assigned_user_id")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_support_team_id")
        batch_op.drop_constraint("fk_users_support_team_id", type_="foreignkey")
        batch_op.drop_column("support_team_id")
        batch_op.drop_column("password_hash")

    op.execute("UPDATE users SET role = 'AGENT' WHERE role = 'SUPPORT_AGENT'")
    op.execute("UPDATE users SET role = 'SUPERVISOR' WHERE role = 'TEAM_LEAD'")
