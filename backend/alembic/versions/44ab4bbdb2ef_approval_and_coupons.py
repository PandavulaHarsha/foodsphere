"""approval and coupons

Revision ID: 44ab4bbdb2ef
Revises: 6987f0e950ab
Create Date: 2026-12-30 02:42:36.423197

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '44ab4bbdb2ef'
down_revision: Union[str, Sequence[str], None] = '6987f0e950ab'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('coupons',
    sa.Column('code', sa.String(length=20), nullable=False),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('minimum_paise', sa.Integer(), nullable=False),
    sa.Column('flat_paise', sa.Integer(), nullable=False),
    sa.Column('percent', sa.Integer(), nullable=False),
    sa.Column('maximum_paise', sa.Integer(), nullable=False),
    sa.Column('first_order_only', sa.Boolean(), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.PrimaryKeyConstraint('code')
    )
    op.add_column('restaurants', sa.Column('status', sa.String(length=20), server_default='approved', nullable=False))
    op.add_column('restaurants', sa.Column('reject_reason', sa.String(length=300), server_default='', nullable=False))
    op.add_column('restaurants', sa.Column('address', sa.String(length=500), server_default='', nullable=False))
    op.add_column('restaurants', sa.Column('phone', sa.String(length=20), server_default='', nullable=False))
    op.create_unique_constraint('restaurants_name_key', 'restaurants', ['name'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('restaurants_name_key', 'restaurants', type_='unique')
    op.drop_column('restaurants', 'phone')
    op.drop_column('restaurants', 'address')
    op.drop_column('restaurants', 'reject_reason')
    op.drop_column('restaurants', 'status')
    op.drop_table('coupons')
