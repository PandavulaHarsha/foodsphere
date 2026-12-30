"""user roles

Revision ID: 6987f0e950ab
Revises: c6ecfac19b68
Create Date: 2026-12-30 02:28:50.223049

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6987f0e950ab'
down_revision: Union[str, Sequence[str], None] = 'c6ecfac19b68'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("users", sa.Column("role", sa.String(length=20), server_default="customer", nullable=False))
    op.add_column("users", sa.Column("restaurant_id", sa.Integer(), nullable=True))
    op.create_unique_constraint("users_restaurant_id_key", "users", ["restaurant_id"])
    op.create_foreign_key("users_restaurant_id_fkey", "users", "restaurants", ["restaurant_id"], ["id"])
    # Orders placed before restaurants could handle them keep moving with time.
    op.execute("UPDATE orders SET status = 'AUTO' WHERE status = 'PLACED'")


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("UPDATE orders SET status = 'PLACED' WHERE status IN ('AUTO', 'ACCEPTED', 'OUT', 'DELIVERED')")
    op.execute("UPDATE orders SET status = 'CANCELLED' WHERE status = 'REJECTED'")
    op.drop_constraint("users_restaurant_id_fkey", "users", type_="foreignkey")
    op.drop_constraint("users_restaurant_id_key", "users", type_="unique")
    op.drop_column("users", "restaurant_id")
    op.drop_column("users", "role")
