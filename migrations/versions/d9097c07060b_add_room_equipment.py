"""add room equipment

Revision ID: d9097c07060b
Revises: 780329eb49c7
Create Date: 2026-12-19 02:00:48.172485

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "d9097c07060b"
down_revision: Union[str, Sequence[str], None] = "780329eb49c7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "equipment",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("resource_id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(50), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["resource_id"], ["resources.id"]),
        sa.UniqueConstraint("resource_id", "name", name="uq_resource_equipment"),
    )

    op.create_index("ix_equipment_name", "equipment", ["name"])


def downgrade() -> None:
    op.drop_index("ix_equipment_name", table_name="equipment")
    op.drop_table("equipment")
