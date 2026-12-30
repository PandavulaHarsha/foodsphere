"""timeline opening and coupon limits

Revision ID: 864350e87e6f
Revises: 83bb7e78276a
Create Date: 2026-12-30 05:19:50.251733

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '864350e87e6f'
down_revision: Union[str, Sequence[str], None] = '83bb7e78276a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('order_events',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('order_id', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_order_events_order_id'), 'order_events', ['order_id'], unique=False)
    op.add_column('coupons', sa.Column('once_per_customer', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('coupons', sa.Column('expires_on', sa.Date(), nullable=True))
    op.add_column('restaurants', sa.Column('is_open', sa.Boolean(), server_default='true', nullable=False))


    # Older orders know only when they were placed.
    op.execute(
        "INSERT INTO order_events (order_id, status, created_at) SELECT id, 'PLACED', created_at FROM orders"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('restaurants', 'is_open')
    op.drop_column('coupons', 'expires_on')
    op.drop_column('coupons', 'once_per_customer')
    op.drop_index(op.f('ix_order_events_order_id'), table_name='order_events')
    op.drop_table('order_events')
