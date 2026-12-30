"""settings and settlement

Revision ID: 37014ec22131
Revises: d40b2c16177e
Create Date: 2026-12-30 05:58:56.154425

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '37014ec22131'
down_revision: Union[str, Sequence[str], None] = 'd40b2c16177e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('settings',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('delivery_fee_paise', sa.Integer(), nullable=False),
    sa.Column('free_delivery_from_paise', sa.Integer(), nullable=False),
    sa.Column('driver_pay_paise', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.add_column('orders', sa.Column('driver_pay_paise', sa.Integer(), server_default='0', nullable=False))
    op.add_column('orders', sa.Column('cash_settled', sa.Boolean(), server_default='false', nullable=False))


    # Deliveries made before this were paid at the fixed 40 rupees.
    op.execute("UPDATE orders SET driver_pay_paise = 4000 WHERE status = 'DELIVERED' AND driver_id IS NOT NULL")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('orders', 'cash_settled')
    op.drop_column('orders', 'driver_pay_paise')
    op.drop_table('settings')
