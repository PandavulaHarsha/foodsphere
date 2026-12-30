"""delivery and photos

Revision ID: 83bb7e78276a
Revises: 44ab4bbdb2ef
Create Date: 2026-12-30 04:17:58.234133

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '83bb7e78276a'
down_revision: Union[str, Sequence[str], None] = '44ab4bbdb2ef'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('photos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('data', sa.LargeBinary(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.add_column('orders', sa.Column('driver_id', sa.Integer(), nullable=True))
    op.add_column('orders', sa.Column('delivery_code', sa.String(length=4), server_default='', nullable=False))
    op.create_index(op.f('ix_orders_driver_id'), 'orders', ['driver_id'], unique=False)
    op.create_foreign_key('orders_driver_id_fkey', 'orders', 'users', ['driver_id'], ['id'])
    op.add_column('users', sa.Column('phone', sa.String(length=20), server_default='', nullable=False))
    op.add_column('users', sa.Column('status', sa.String(length=20), server_default='approved', nullable=False))


    # Orders that used to move on a timer are finished by now.
    op.execute("UPDATE orders SET status = 'DELIVERED' WHERE status = 'AUTO'")


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("UPDATE orders SET status = 'ACCEPTED' WHERE status = 'READY'")
    op.drop_column('users', 'status')
    op.drop_column('users', 'phone')
    op.drop_constraint('orders_driver_id_fkey', 'orders', type_='foreignkey')
    op.drop_index(op.f('ix_orders_driver_id'), table_name='orders')
    op.drop_column('orders', 'delivery_code')
    op.drop_column('orders', 'driver_id')
    op.drop_table('photos')
