"""add booking idempotency

Revision ID: 780329eb49c7
Revises: c97d39979e8f
Create Date: 2026-12-19 00:01:47.108853

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '780329eb49c7'
down_revision: Union[str, Sequence[str], None] = 'c97d39979e8f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "bookings",
        sa.Column("idempotency_key", sa.String(36), nullable=True)
    )

    op.add_column(
        "bookings",
        sa.Column("request_hash", sa.String(64), nullable=True)
    )

    op.add_column(
        "bookings",
        sa.Column("response_snapshot", sa.JSON(), nullable=True)
    )

    op.create_unique_constraint(
        "uq_booking_idempotency",
        "bookings",
        ["user_id", "idempotency_key"]
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_booking_idempotency",
        "bookings",
        type_="unique"
    )

    op.drop_column("bookings", "response_snapshot")
    op.drop_column("bookings", "request_hash")
    op.drop_column("bookings", "idempotency_key")