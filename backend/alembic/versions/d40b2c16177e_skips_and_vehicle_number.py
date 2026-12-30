"""skips and vehicle number

Revision ID: d40b2c16177e
Revises: 1d4bad14257a
Create Date: 2026-12-30 05:54:04.023119

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd40b2c16177e'
down_revision: Union[str, Sequence[str], None] = '1d4bad14257a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('driver_skips',
    sa.Column('driver_id', sa.Integer(), nullable=False),
    sa.Column('order_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['driver_id'], ['users.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('driver_id', 'order_id')
    )
    op.add_column('users', sa.Column('vehicle_number', sa.String(length=20), server_default='', nullable=False))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('users', 'vehicle_number')
    op.drop_table('driver_skips')
