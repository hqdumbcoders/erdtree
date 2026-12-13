"""create master_clients table

Revision ID: 0002_create_master_clients
Revises: 0001_create_products
Create Date: 2026-12-12 00:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002_create_master_clients"
down_revision: str | Sequence[str] | None = "0001_create_products"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the master_clients table."""
    op.create_table(
        "master_clients",
        sa.Column("master_id", sa.Uuid(), nullable=False),
        sa.Column("client_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("master_id", "client_id"),
    )


def downgrade() -> None:
    """Drop the master_clients table."""
    op.drop_table("master_clients")
